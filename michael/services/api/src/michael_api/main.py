from typing import Literal
import httpx
from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from supabase import create_client, Client
from .settings import settings

supabase: Client = create_client(settings.supabase_url, settings.supabase_service_role_key)
app = FastAPI(title="MICHAEL API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[x.strip() for x in settings.cors_origins.split(",") if x.strip()],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)

async def current_user(authorization: str | None = Header(default=None)):
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Bearer token required")
    token = authorization.split(" ", 1)[1]
    try:
        user_response = supabase.auth.get_user(token)
        if not user_response.user:
            raise ValueError("No user")
        return user_response.user
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired access token")

class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=30000)

class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1, max_length=40)

@app.get("/health")
async def health():
    return {"ok": True, "service": "michael-api"}

@app.post("/v1/chat")
async def chat(body: ChatRequest, user=Depends(current_user)):
    if not settings.model_api_key or not settings.model_name:
        raise HTTPException(status_code=503, detail="Model provider is not configured")
    payload = {
        "model": settings.model_name,
        "messages": [{"role": m.role, "content": m.content} for m in body.messages],
        "temperature": 0.7,
    }
    async with httpx.AsyncClient(timeout=90) as client:
        response = await client.post(
            f"{settings.model_base_url.rstrip('/')}/chat/completions",
            headers={"Authorization": f"Bearer {settings.model_api_key}"},
            json=payload,
        )
    if response.is_error:
        raise HTTPException(status_code=502, detail="Model provider request failed")
    data = response.json()
    try:
        content = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        raise HTTPException(status_code=502, detail="Unexpected model provider response")
    return {"content": content, "user_id": str(user.id)}
