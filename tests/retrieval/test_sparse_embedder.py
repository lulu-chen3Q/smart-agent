import pytest
from qdrant_client import models

from app.retrieval.sparse_embedder import SparseTextEmbedder, _hash_sparse_embed


@pytest.mark.asyncio
async def test_sparse_embedder_produces_qdrant_sparse_vectors():
    embedder = SparseTextEmbedder()
    texts = ["hello world", "电商退换货政策"]
    results = await embedder.aembed(texts)

    assert len(results) == 2
    assert embedder.backend in {"fastembed", "hash"}
    for vec in results:
        assert isinstance(vec, models.SparseVector)
        assert len(vec.indices) > 0
        assert len(vec.values) > 0
        assert len(vec.indices) == len(vec.values)


def test_hash_sparse_embed_is_deterministic_for_same_text():
    once = _hash_sparse_embed(["退货政策 7天无理由"])
    twice = _hash_sparse_embed(["退货政策 7天无理由"])
    assert once[0].indices == twice[0].indices
    assert once[0].values == twice[0].values
