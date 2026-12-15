from app.core.config import settings
from app.core.llm_factory import create_openai_llm
from app.retrieval.client import QdrantKnowledgeClient
from app.retrieval.embeddings import create_embedding_model
from app.retrieval.reranker import QwenReranker
from app.retrieval.retriever import HybridRetriever
from app.retrieval.rewriter import QueryRewriter


def create_retriever(llm, redis_client=None, cache_manager=None) -> HybridRetriever:
    """Create the hybrid retriever.

    Sparse embedder is imported lazily so ``onnxruntime`` / ``fastembed`` DLL
    failures do not block unrelated app imports (API boot, Celery base).
    """
    from app.retrieval.sparse_embedder import SparseTextEmbedder

    _ = llm
    return HybridRetriever(
        qdrant_client=QdrantKnowledgeClient(
            url=settings.QDRANT_URL,
            collection_name=settings.QDRANT_COLLECTION_NAME,
            api_key=settings.QDRANT_API_KEY.get_secret_value(),
        ),
        dense_embedder=create_embedding_model(allow_zero_fallback=True),
        sparse_embedder=SparseTextEmbedder(),
        reranker=QwenReranker(
            api_key=(
                settings.DASHSCOPE_API_KEY.get_secret_value()
                or settings.OPENAI_API_KEY.get_secret_value()
            ),
            base_url=settings.RERANK_BASE_URL,
            model=settings.RERANK_MODEL,
            timeout=settings.RERANK_TIMEOUT,
        ),
        rewriter=QueryRewriter(
            llm=create_openai_llm(
                model=settings.REWRITE_MODEL,
                timeout=settings.REWRITE_TIMEOUT,
            ),
            redis_client=redis_client,
        ),
        use_multi_query=settings.RETRIEVER_MULTI_QUERY,
        cache_manager=cache_manager,
    )
