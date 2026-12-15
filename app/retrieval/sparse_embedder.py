import asyncio
import logging
import re
from collections import Counter
from typing import Any

from qdrant_client import models

from app.core.config import settings

logger = logging.getLogger(__name__)

# Chinese characters + Latin/digit tokens; good enough for IDF-modifier BM25.
_TOKEN_RE = re.compile(r"[\u4e00-\u9fff]|[a-z0-9]+", re.IGNORECASE)


def _tokenize(text: str) -> list[str]:
    return [m.group(0).lower() for m in _TOKEN_RE.finditer(text)]


def _hash_sparse_embed(texts: list[str]) -> list[models.SparseVector]:
    """Pure-Python sparse vectors compatible with Qdrant ``Modifier.IDF``.

    Used when ``fastembed`` / ``onnxruntime`` cannot load (common on some Windows
    setups). Indices are stable mmh3 hashes; values are raw term frequencies.
    """
    import mmh3

    results: list[models.SparseVector] = []
    for text in texts:
        tf = Counter(_tokenize(text))
        if not tf:
            results.append(models.SparseVector(indices=[0], values=[1.0]))
            continue
        indices: list[int] = []
        values: list[float] = []
        for term, count in tf.items():
            # Match common BM25 sparse practice: unsigned 32-bit hash space.
            indices.append(mmh3.hash(term) & 0x7FFFFFFF)
            values.append(float(count))
        results.append(models.SparseVector(indices=indices, values=values))
    return results


class SparseTextEmbedder:
    """Sparse/BM25 embedder with fastembed primary and hash fallback."""

    def __init__(self, model_name: str = "Qdrant/bm25"):
        self.model_name = model_name
        self._model: Any | None = None
        self.backend = "hash"

        try:
            # Lazy-import so package import does not fail app boot.
            from fastembed import SparseTextEmbedding

            kwargs: dict[str, Any] = {}
            if settings.FASTEMBED_CACHE_PATH:
                kwargs["cache_dir"] = settings.FASTEMBED_CACHE_PATH
            self._model = SparseTextEmbedding(model_name=self.model_name, **kwargs)
            self.backend = "fastembed"
        except Exception as exc:
            # ImportError / onnxruntime DLL failures on Windows, missing cache, etc.
            logger.warning(
                "fastembed SparseTextEmbedding unavailable (%s); using hash BM25 fallback",
                exc,
            )
            self._model = None
            self.backend = "hash"

    def _embed_sync(self, texts: list[str]) -> list[models.SparseVector]:
        if self._model is None:
            return _hash_sparse_embed(texts)

        raw_embeddings = list(self._model.embed(texts))
        results = []
        for emb in raw_embeddings:
            indices = emb.indices.tolist()
            values = emb.values.tolist()
            results.append(models.SparseVector(indices=indices, values=values))
        return results

    async def aembed(self, texts: list[str]) -> list[models.SparseVector]:
        return await asyncio.to_thread(self._embed_sync, texts)
