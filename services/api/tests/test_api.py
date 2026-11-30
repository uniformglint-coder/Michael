import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.main import app, settings, ChatRequest

client = TestClient(app)


def test_health_is_public():
    response = client.get('/health')
    assert response.status_code == 200
    assert response.json()['status'] == 'ok'


def test_chat_requires_supabase_configuration(monkeypatch):
    monkeypatch.setattr(settings, 'supabase_url', '')
    response = client.post('/v1/chat', json={'message': 'hello'})
    assert response.status_code == 503


def test_chat_requires_bearer_token(monkeypatch):
    monkeypatch.setattr(settings, 'supabase_url', 'https://example.supabase.co')
    monkeypatch.setattr(settings, 'supabase_anon_key', 'test-key')
    response = client.post('/v1/chat', json={'message': 'hello'})
    assert response.status_code == 401


def test_chat_request_rejects_empty_message():
    with pytest.raises(ValidationError):
        ChatRequest(message='')
