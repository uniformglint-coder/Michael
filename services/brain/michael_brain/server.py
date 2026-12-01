import os
import secrets
from contextlib import asynccontextmanager
from pathlib import Path

import torch
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from .config import ModelConfig
from .model import MichaelTransformer
from .tokenizer import ByteTokenizer

MODEL_PATH = Path(os.getenv("MICHAEL_MODEL_PATH", "artifacts/michael.pt"))
INTERNAL_TOKEN = os.getenv("MICHAEL_BRAIN_TOKEN", "")
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
model: MichaelTransformer | None = None
tokenizer = ByteTokenizer()


@asynccontextmanager
async def lifespan(_: FastAPI):
    global model
    if MODEL_PATH.is_file():
        checkpoint = torch.load(MODEL_PATH, map_location=DEVICE, weights_only=True)
        config = ModelConfig(**checkpoint["config"])
        model = MichaelTransformer(config).to(DEVICE)
        model.load_state_dict(checkpoint["state_dict"])
        model.eval()
    yield
    model = None


app = FastAPI(title="MICHAEL Brain", version="0.1.0", lifespan=lifespan)


class Message(BaseModel):
    role: str = Field(pattern="^(system|user|assistant)$")
    content: str = Field(max_length=20000)


class GenerateRequest(BaseModel):
    messages: list[Message] = Field(min_length=1, max_length=40)
    max_new_tokens: int = Field(default=256, ge=1, le=1024)
    temperature: float = Field(default=0.8, ge=0.1, le=2.0)
    top_k: int = Field(default=40, ge=0, le=258)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "michael-brain", "model_loaded": model is not None,
            "device": DEVICE, "model_path": str(MODEL_PATH)}


@app.post("/v1/generate")
async def generate(body: GenerateRequest, x_michael_brain_token: str | None = Header(default=None)):
    if not INTERNAL_TOKEN:
        raise HTTPException(status_code=503, detail="MICHAEL Brain internal authentication is not configured.")
    if not x_michael_brain_token or not secrets.compare_digest(x_michael_brain_token, INTERNAL_TOKEN):
        raise HTTPException(status_code=401, detail="Invalid internal service credential.")
    if model is None:
        raise HTTPException(status_code=503, detail="MICHAEL has no trained checkpoint loaded yet.")
    prompt = "\n".join(f"<|{item.role}|>\n{item.content}" for item in body.messages) + "\n<|assistant|>\n"
    input_ids = torch.tensor([tokenizer.encode(prompt)], dtype=torch.long, device=DEVICE)
    output_ids = model.generate(input_ids, max_new_tokens=body.max_new_tokens,
                                temperature=body.temperature, top_k=body.top_k,
                                eos_id=tokenizer.eos_id)
    generated = output_ids[0, input_ids.shape[1]:].tolist()
    return {"reply": tokenizer.decode(generated).strip(), "model": "michael-transformer", "device": DEVICE}
