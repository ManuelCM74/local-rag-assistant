from __future__ import annotations

from functools import lru_cache
from typing import Iterable, List

import numpy as np

from app.core.config import settings


@lru_cache(maxsize=2)
def _get_model(model_name: str):
    try:
        from sentence_transformers import SentenceTransformer
    except ModuleNotFoundError as e:
        raise ModuleNotFoundError(
            "sentence-transformers is not installed. "
            "Install it in your backend venv: pip install sentence-transformers"
        ) from e

    return SentenceTransformer(model_name)


def embed_texts(texts: List[str], model_name: str | None = None) -> np.ndarray:
    model_name = model_name or settings.embeddings_model
    model = _get_model(model_name)
    vectors = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
    return np.asarray(vectors, dtype=np.float32)


def embed_query(text: str, model_name: str | None = None) -> np.ndarray:
    vec = embed_texts([text], model_name=model_name)[0]
    vec = np.asarray(vec, dtype=np.float32)
    norm = np.linalg.norm(vec)
    return vec / max(norm, 1e-12)
