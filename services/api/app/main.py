from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from openai import AsyncOpenAI

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    api_cors_origins: str = "http://localhost:3000"

settings = Settings()
app = FastAPI(title="MICHAEL API", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=[x.strip() for x in settings.api_cors_origins.split(",")], allow_credentials=True, allow_methods=["GET","POST"], allow_headers=["*"])

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=20000)

@app.get("/health")
async def health():
    return {"status":"ok","service":"michael-api","version":"0.1.0"}

@app.post("/v1/chat")
async def chat(body: ChatRequest):
    if not settings.openai_api_key:
        raise HTTPException(status_code=503, detail="AI provider is not configured. Set OPENAI_API_KEY on the API service.")
    try:
        client = AsyncOpenAI(api_key=settings.openai_api_key)
        result = await client.chat.completions.create(model=settings.openai_model, messages=[{"role":"system","content":"You are MICHAEL, a capable, clear, thoughtful personal AI assistant. Be honest about limitations and never claim actions you did not perform."},{"role":"user","content":body.message}])
        return {"reply":result.choices[0].message.content or "", "model":settings.openai_model}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Model provider request failed: {type(exc).__name__}") from exc
