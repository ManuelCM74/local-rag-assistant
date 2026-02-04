from __future__ import annotations

from pathlib import Path
from typing import Dict, List

from app.rag.vectorstore.faiss_store import load_faiss_index, search


def retrieve(
    query: str,
    top_k: int = 5,
    min_score: float | None = None,
    index_dir: Path | None = None,
) -> List[Dict]:
    index, metadata = load_faiss_index(index_dir=index_dir)
    return search(index, metadata, query, top_k=top_k, min_score=min_score)
