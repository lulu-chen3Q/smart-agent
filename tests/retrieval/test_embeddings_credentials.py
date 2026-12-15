from pydantic import SecretStr

from app.core.config import settings
from app.retrieval.embeddings import (
    _DEFAULT_DASHSCOPE_EMBEDDING_BASE,
    resolve_embedding_credentials,
)


def test_resolve_embedding_credentials_prefers_dashscope_when_set(monkeypatch):
    monkeypatch.setattr(settings, "EMBEDDING_BASE_URL", "")
    monkeypatch.setattr(settings, "EMBEDDING_API_KEY", SecretStr(""))
    monkeypatch.setattr(settings, "DASHSCOPE_API_KEY", SecretStr("sk-dash"))
    monkeypatch.setattr(settings, "OPENAI_BASE_URL", "https://api.deepseek.com")
    monkeypatch.setattr(settings, "OPENAI_API_KEY", SecretStr("sk-deep"))

    base, key = resolve_embedding_credentials()
    assert base == _DEFAULT_DASHSCOPE_EMBEDDING_BASE
    assert key == "sk-dash"


def test_resolve_embedding_credentials_uses_explicit_base(monkeypatch):
    monkeypatch.setattr(settings, "EMBEDDING_BASE_URL", "https://embed.example/v1")
    monkeypatch.setattr(settings, "EMBEDDING_API_KEY", SecretStr("sk-embed"))
    monkeypatch.setattr(settings, "DASHSCOPE_API_KEY", SecretStr("sk-dash"))

    base, key = resolve_embedding_credentials()
    assert base == "https://embed.example/v1"
    assert key == "sk-embed"
