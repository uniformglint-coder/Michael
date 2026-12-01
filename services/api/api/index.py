"""Vercel serverless entrypoint for the MICHAEL FastAPI service."""
from app.main import app

__all__ = ["app"]
