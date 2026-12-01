from datetime import datetime, timezone
from typing import Any
from uuid import UUID

import httpx
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from openai import AsyncOpenAI
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    supabase_url: str = ""
    supabase_anon_key: str = ""
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"
    api_cors_origins: str = "https://michael-seven-nu.vercel.app,http://localhost:3000"


settings = Settings()
app = FastAPI(title="MICHAEL API", version="0.2.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.api_cors_origins.split(",") if origin.strip()],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=20000)
    conversation_id: UUID | None = None


async def require_user(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    if not settings.supabase_url or not settings.supabase_anon_key:
        raise HTTPException(status_code=503, detail="Supabase authentication is not configured.")
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="A valid sign-in session is required.")
    token = authorization.split(" ", 1)[1].strip()
    if not token:
        raise HTTPException(status_code=401, detail="A valid sign-in session is required.")
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.get(
            f"{settings.supabase_url.rstrip('/')}/auth/v1/user",
            headers={"apikey": settings.supabase_anon_key, "Authorization": f"Bearer {token}"},
        )
    if response.status_code != 200:
        raise HTTPException(status_code=401, detail="Your session is invalid or expired.")
    return response.json()


def supabase_headers(user_token: str) -> dict[str, str]:
    return {
        "apikey": settings.supabase_anon_key,
        "Authorization": f"Bearer {user_token}",
        "Content-Type": "application/json",
        "Prefer": "return=representation",
    }


async def rest_request(method: str, table: str, user_token: str, **kwargs: Any) -> Any:
    url = f"{settings.supabase_url.rstrip('/')}/rest/v1/{table}"
    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.request(method, url, headers=supabase_headers(user_token), **kwargs)
    if response.status_code >= 400:
        # Do not leak database details or SQL errors to clients.
        raise HTTPException(status_code=502, detail=f"Database operation failed ({response.status_code}).")
    if not response.content:
        return None
    return response.json()


@app.get("/health")
async def health():
    return {"status": "ok", "service": "michael-api", "version": "0.2.0"}


@app.post("/v1/chat")
async def chat(body: ChatRequest, user: dict[str, Any] = Depends(require_user), authorization: str = Header()):
    if not settings.openai_api_key:
        raise HTTPException(status_code=503, detail="The AI provider is not configured on the API service.")
    token = authorization.split(" ", 1)[1].strip()
    user_id = user["id"]

    if body.conversation_id:
        rows = await rest_request(
            "GET", "michael_conversations", token,
            params={"id": f"eq.{body.conversation_id}", "user_id": f"eq.{user_id}", "select": "id", "limit": "1"},
        )
        if not rows:
            raise HTTPException(status_code=404, detail="Conversation not found.")
        conversation_id = str(body.conversation_id)
    else:
        created = await rest_request(
            "POST", "michael_conversations", token,
            json={"user_id": user_id, "title": body.message[:72]},
        )
        conversation_id = created[0]["id"]

    history = await rest_request(
        "GET", "michael_messages", token,
        params={
            "conversation_id": f"eq.{conversation_id}",
            "user_id": f"eq.{user_id}",
            "select": "role,content",
            "order": "created_at.desc",
            "limit": "20",
        },
    )
    history = list(reversed(history or []))
    await rest_request(
        "POST", "michael_messages", token,
        json={"conversation_id": conversation_id, "user_id": user_id, "role": "user", "content": body.message},
    )

    try:
        client = AsyncOpenAI(api_key=settings.openai_api_key)
        embedding_result = await client.embeddings.create(
            model=settings.openai_embedding_model,
            input=body.message,
        )
        embedding = embedding_result.data[0].embedding
        memories = await rest_request(
            "POST", "rpc/michael_match_memories", token,
            json={"query_embedding": "[" + ",".join(str(value) for value in embedding) + "]", "match_count": 5},
        )
        memory_context = ""
        if memories:
            memory_context = "Relevant saved memories (use only when relevant):\n" + "\n".join(
                "- " + item["content"] for item in memories
            )
        result = await client.chat.completions.create(
            model=settings.openai_model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are MICHAEL, a capable, clear, thoughtful personal AI assistant. "
                        "Be practical, explain uncertainty, and never claim to have performed "
                        "an action unless a connected tool actually confirms it."
                    ),
                },
                *([{"role": "system", "content": memory_context}] if memory_context else []),
                *[{"role": item["role"], "content": item["content"]} for item in history],
                {"role": "user", "content": body.message},
            ],
        )
        reply = result.choices[0].message.content or ""
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Model provider request failed: {type(exc).__name__}") from exc

    await rest_request(
        "POST", "michael_messages", token,
        json={"conversation_id": conversation_id, "user_id": user_id, "role": "assistant", "content": reply},
    )
    await rest_request(
        "PATCH", "michael_conversations", token,
        params={"id": f"eq.{conversation_id}", "user_id": f"eq.{user_id}"},
        json={"updated_at": datetime.now(timezone.utc).isoformat()},
    )
    return {"reply": reply, "conversation_id": conversation_id, "model": settings.openai_model}


@app.get("/v1/conversations")
async def list_conversations(user: dict[str, Any] = Depends(require_user), authorization: str = Header()):
    token = authorization.split(" ", 1)[1].strip()
    return await rest_request(
        "GET", "michael_conversations", token,
        params={"user_id": f"eq.{user['id']}", "select": "id,title,created_at,updated_at", "order": "updated_at.desc", "limit": "50"},
    )


@app.get("/v1/conversations/{conversation_id}/messages")
async def get_conversation_messages(
    conversation_id: UUID,
    user: dict[str, Any] = Depends(require_user),
    authorization: str = Header(),
):
    token = authorization.split(" ", 1)[1].strip()
    owned = await rest_request(
        "GET", "michael_conversations", token,
        params={"id": f"eq.{conversation_id}", "user_id": f"eq.{user['id']}", "select": "id", "limit": "1"},
    )
    if not owned:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return await rest_request(
        "GET", "michael_messages", token,
        params={
            "conversation_id": f"eq.{conversation_id}",
            "user_id": f"eq.{user['id']}",
            "select": "id,role,content,created_at",
            "order": "created_at.asc",
            "limit": "100",
        },
    )


class MemoryRequest(BaseModel):
    content: str = Field(min_length=1, max_length=4000)
    metadata: dict[str, Any] = Field(default_factory=dict)


class JobRequest(BaseModel):
    kind: str = Field(min_length=1, max_length=80)
    payload: dict[str, Any] = Field(default_factory=dict)
    idempotency_key: str | None = Field(default=None, max_length=200)


@app.post("/v1/memories")
async def save_memory(
    body: MemoryRequest,
    user: dict[str, Any] = Depends(require_user),
    authorization: str = Header(),
):
    token = authorization.split(" ", 1)[1].strip()
    if not settings.openai_api_key:
        raise HTTPException(status_code=503, detail="The AI provider is not configured on the API service.")
    client = AsyncOpenAI(api_key=settings.openai_api_key)
    embedded = await client.embeddings.create(model=settings.openai_embedding_model, input=body.content)
    vector = embedded.data[0].embedding
    rows = await rest_request(
        "POST", "michael_memories", token,
        json={
            "user_id": user["id"],
            "content": body.content,
            "metadata": body.metadata,
            "embedding": "[" + ",".join(str(value) for value in vector) + "]",
        },
    )
    return {"id": rows[0]["id"], "content": rows[0]["content"], "created_at": rows[0]["created_at"]}


@app.get("/v1/memories")
async def list_memories(user: dict[str, Any] = Depends(require_user), authorization: str = Header()):
    token = authorization.split(" ", 1)[1].strip()
    return await rest_request(
        "GET", "michael_memories", token,
        params={"user_id": f"eq.{user['id']}", "select": "id,content,metadata,created_at", "order": "created_at.desc", "limit": "50"},
    )


@app.post("/v1/jobs")
async def enqueue_job(
    body: JobRequest,
    user: dict[str, Any] = Depends(require_user),
    authorization: str = Header(),
):
    token = authorization.split(" ", 1)[1].strip()
    if body.idempotency_key:
        existing = await rest_request(
            "GET", "michael_jobs", token,
            params={
                "user_id": f"eq.{user['id']}",
                "idempotency_key": f"eq.{body.idempotency_key}",
                "select": "id,status",
                "limit": "1",
            },
        )
        if existing:
            return {"id": existing[0]["id"], "status": existing[0]["status"], "deduplicated": True}
    rows = await rest_request(
        "POST", "michael_jobs", token,
        json={
            "user_id": user["id"],
            "kind": body.kind,
            "payload": body.payload,
            "idempotency_key": body.idempotency_key,
        },
    )
    return {"id": rows[0]["id"], "status": rows[0]["status"], "deduplicated": False}
