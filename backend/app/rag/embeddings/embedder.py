from __future__ import annotations

from app.core.config import settings


def embed_texts(texts: list[str]):
    provider = settings.embeddings_provider
    if provider == "ollama":
        from app.rag.embeddings.ollama_embeddings import embed_texts as _embed_texts

        return _embed_texts(texts, model=settings.embeddings_model)
    if provider == "sentence-transformers":
        from app.rag.embeddings.sentence_transformers import embed_texts as _embed_texts

        return _embed_texts(texts, model_name=settings.embeddings_model)
    raise ValueError(f"Unknown embeddings provider: {provider}")


def embed_query(query: str):
    provider = settings.embeddings_provider
    if provider == "ollama":
        from app.rag.embeddings.ollama_embeddings import embed_query as _embed_query

        return _embed_query(query, model=settings.embeddings_model)
    if provider == "sentence-transformers":
        from app.rag.embeddings.sentence_transformers import embed_query as _embed_query

        return _embed_query(query, model_name=settings.embeddings_model)
    raise ValueError(f"Unknown embeddings provider: {provider}")
