import hashlib
import logging
import math
import re
from typing import Protocol

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)

_DEFAULT_DASHSCOPE_EMBEDDING_BASE = "https://dashscope.aliyuncs.com/compatible-mode/v1"
_TOKEN_RE = re.compile(r"[\u4e00-\u9fff]|[a-z0-9]+", re.IGNORECASE)


class EmbeddingAPIError(RuntimeError):
    """Raised when the embedding API fails and zero-vector fallback is disabled."""


class DenseEmbedder(Protocol):
    """Shared async dense embedding interface."""

    async def aembed_documents(self, texts: list[str]) -> list[list[float]]: ...

    async def aembed_query(self, text: str) -> list[float]: ...


class QwenEmbeddings:
    """OpenAI-compatible embedding API adapter (DashScope / OpenAI / etc.)."""

    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        dimensions: int,
        *,
        timeout: float = 30.0,
        allow_zero_fallback: bool = False,
        send_dimensions: bool = True,
    ):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.dimensions = dimensions
        self.timeout = timeout
        self.allow_zero_fallback = allow_zero_fallback
        # Some hosts (e.g. SiliconFlow BAAI/bge-*) reject OpenAI-style ``dimensions``.
        self.send_dimensions = send_dimensions
        self._cache: dict[str, list[float]] = {}

    def _cache_key(self, text: str) -> str:
        return hashlib.sha256(text.encode()).hexdigest()

    async def aembed_documents(self, texts: list[str]) -> list[list[float]]:
        results: list[list[float]] = []
        uncached_texts: list[str] = []
        uncached_indices: list[int] = []

        for idx, text in enumerate(texts):
            key = self._cache_key(text)
            if key in self._cache:
                results.append(self._cache[key])
            else:
                results.append([])
                uncached_texts.append(text)
                uncached_indices.append(idx)

        if uncached_texts:
            if not self.api_key.strip():
                msg = (
                    "Embedding API key is empty. Set DASHSCOPE_API_KEY or "
                    "EMBEDDING_API_KEY (DeepSeek OPENAI_BASE_URL has no embeddings)."
                )
                if self.allow_zero_fallback:
                    logger.warning("%s Returning zero vectors.", msg)
                    for idx in uncached_indices:
                        results[idx] = [0.0] * self.dimensions
                    return results
                raise EmbeddingAPIError(msg)

            async with httpx.AsyncClient() as client:
                try:
                    response = await client.post(
                        f"{self.base_url}/embeddings",
                        headers={
                            "Authorization": f"Bearer {self.api_key}",
                            "Content-Type": "application/json",
                        },
                        json=(
                            {
                                "model": self.model,
                                "input": uncached_texts,
                                "dimensions": self.dimensions,
                            }
                            if self.send_dimensions
                            else {
                                "model": self.model,
                                "input": uncached_texts,
                            }
                        ),
                        timeout=self.timeout,
                    )
                    response.raise_for_status()
                    data = response.json()
                    embeddings = [item["embedding"] for item in data["data"]]
                    for text, emb, idx in zip(
                        uncached_texts, embeddings, uncached_indices, strict=True
                    ):
                        results[idx] = emb
                        self._cache[self._cache_key(text)] = emb
                except (httpx.HTTPError, OSError, KeyError, TypeError) as exc:
                    if self.allow_zero_fallback:
                        logger.warning(
                            "Embedding API call failed or timed out, returning zero vectors: %s",
                            exc,
                        )
                        for idx in uncached_indices:
                            results[idx] = [0.0] * self.dimensions
                    else:
                        raise EmbeddingAPIError(
                            f"Embedding API call failed ({self.base_url}): {exc}"
                        ) from exc

        return results

    async def aembed_query(self, text: str) -> list[float]:
        results = await self.aembed_documents([text])
        return results[0]


class LocalHashEmbeddings:
    """Offline dense embedder via hashed bag-of-tokens (no API / onnxruntime).

    Quality is weaker than DashScope ``text-embedding-v3``, but combined with
    sparse BM25 it is enough to bootstrap local RAG when no embedding key exists.
    """

    def __init__(self, dimensions: int):
        self.dimensions = dimensions
        self.model = "local-hash"

    def _embed_one(self, text: str) -> list[float]:
        vec = [0.0] * self.dimensions
        tokens = [m.group(0).lower() for m in _TOKEN_RE.finditer(text)]
        if not tokens:
            vec[0] = 1.0
            return vec

        for token in tokens:
            digest = hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest()
            idx = int.from_bytes(digest[:4], "little") % self.dimensions
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vec[idx] += sign

        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]

    async def aembed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed_one(text) for text in texts]

    async def aembed_query(self, text: str) -> list[float]:
        return self._embed_one(text)


def resolve_embedding_credentials() -> tuple[str, str]:
    """Resolve embedding base URL and API key.

    Preference order:
    1. Explicit ``EMBEDDING_BASE_URL`` (+ ``EMBEDDING_API_KEY`` / DashScope / OpenAI key)
    2. DashScope compatible-mode when ``DASHSCOPE_API_KEY`` is set
    3. ``OPENAI_BASE_URL`` / ``OPENAI_API_KEY`` (only valid if that host serves embeddings)
    """
    explicit_base = settings.EMBEDDING_BASE_URL.strip()
    explicit_key = settings.EMBEDDING_API_KEY.get_secret_value().strip()
    dashscope_key = settings.DASHSCOPE_API_KEY.get_secret_value().strip()
    openai_key = settings.OPENAI_API_KEY.get_secret_value().strip()

    if explicit_base:
        return explicit_base, (explicit_key or dashscope_key or openai_key)

    if dashscope_key:
        return _DEFAULT_DASHSCOPE_EMBEDDING_BASE, dashscope_key

    return settings.OPENAI_BASE_URL, openai_key


def _should_use_local_embeddings() -> bool:
    provider = settings.EMBEDDING_PROVIDER.strip().lower()
    if provider == "local":
        return True
    if provider == "api":
        return False
    # auto
    if settings.EMBEDDING_BASE_URL.strip():
        return False
    if settings.DASHSCOPE_API_KEY.get_secret_value().strip():
        return False
    if settings.EMBEDDING_API_KEY.get_secret_value().strip():
        return False
    base = settings.OPENAI_BASE_URL.lower()
    return "deepseek.com" in base or not settings.OPENAI_API_KEY.get_secret_value().strip()


def create_embedding_model(*, allow_zero_fallback: bool = False) -> DenseEmbedder:
    """Create the shared dense embedding client.

    Args:
        allow_zero_fallback: When True, API failures return zero vectors (legacy
            soft-fail for online paths). ETL / seed scripts should leave this False
            so empty vectors are never written to Qdrant.
    """
    if _should_use_local_embeddings():
        logger.warning(
            "Using LocalHashEmbeddings (no DashScope/OpenAI embedding endpoint configured). "
            "Set DASHSCOPE_API_KEY for production-quality vectors."
        )
        return LocalHashEmbeddings(dimensions=settings.EMBEDDING_DIM)

    base_url, api_key = resolve_embedding_credentials()
    if "deepseek.com" in base_url.lower() and not allow_zero_fallback:
        raise EmbeddingAPIError(
            "Embedding resolved to DeepSeek, which has no /embeddings API. "
            "Set DASHSCOPE_API_KEY, EMBEDDING_BASE_URL + EMBEDDING_API_KEY, "
            "or EMBEDDING_PROVIDER=local."
        )
    model = settings.EMBEDDING_MODEL
    # OpenAI text-embedding-3-* accepts dimensions; most SiliconFlow / BGE models do not.
    send_dimensions = (
        "openai.com" in base_url.lower()
        or model.startswith("text-embedding-3")
        or model.startswith("text-embedding-ada")
    )
    return QwenEmbeddings(
        base_url=base_url,
        api_key=api_key,
        model=model,
        dimensions=settings.EMBEDDING_DIM,
        timeout=settings.EMBEDDING_TIMEOUT,
        allow_zero_fallback=allow_zero_fallback,
        send_dimensions=send_dimensions,
    )
