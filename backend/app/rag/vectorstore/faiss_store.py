from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

from app.rag.embeddings.embedder import embed_texts, embed_query
from app.rag.pipelines.paths import indices_dir


INDEX_FILE = "index.faiss"
METADATA_FILE = "metadata.json"
INDEX_META_FILE = "index_meta.json"


def build_faiss_index(chunks: List[Dict[str, Any]], out_dir: Path) -> Dict[str, Any]:
    try:
        import faiss
    except ModuleNotFoundError as e:
        raise ModuleNotFoundError(
            "faiss-cpu is not installed. Install it in your backend venv: pip install faiss-cpu"
        ) from e

    out_dir.mkdir(parents=True, exist_ok=True)

    texts = [c["text"] for c in chunks]
    embeddings = embed_texts(texts)

    embedding_dim = embeddings.shape[1]
    index = faiss.IndexFlatIP(embedding_dim)
    index.add(embeddings)

    faiss.write_index(index, str(out_dir / INDEX_FILE))

    metadata: List[Dict[str, Any]] = []
    for c in chunks:
        metadata.append(
            {
                "chunk_id": c.get("chunk_id"),
                "document_id": c.get("document_id"),
                "source_file_name": c.get("source_file_name"),
                "page_number_start": c.get("page_number_start"),
                "page_number_end": c.get("page_number_end"),
                "text": c.get("text"),
            }
        )

    (out_dir / METADATA_FILE).write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    meta = {
        "num_vectors": int(index.ntotal),
        "embedding_dim": int(embedding_dim),
    }
    (out_dir / INDEX_META_FILE).write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    return meta


def load_faiss_index(index_dir: Path | None = None):
    try:
        import faiss
    except ModuleNotFoundError as e:
        raise ModuleNotFoundError(
            "faiss-cpu is not installed. Install it in your backend venv: pip install faiss-cpu"
        ) from e

    index_dir = index_dir or indices_dir() / "faiss_default"

    index_path = index_dir / INDEX_FILE
    metadata_path = index_dir / METADATA_FILE

    if not index_path.exists() or not metadata_path.exists():
        raise FileNotFoundError(
            f"FAISS index not found. Expected {index_path} and {metadata_path}."
        )

    index = faiss.read_index(str(index_path))
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    return index, metadata


def search(
    index,
    metadata: List[Dict[str, Any]],
    query: str,
    top_k: int = 5,
    min_score: float | None = None,
) -> List[Dict[str, Any]]:
    q = embed_query(query)
    scores, indices = index.search(np.asarray([q], dtype=np.float32), top_k)

    results: List[Dict[str, Any]] = []
    for score, idx in zip(scores[0], indices[0]):
        if idx == -1:
            continue
        if min_score is not None and float(score) < min_score:
            continue
        chunk = metadata[idx]
        results.append(
            {
                "score": float(score),
                "chunk_id": chunk.get("chunk_id"),
                "document_id": chunk.get("document_id"),
                "source_file_name": chunk.get("source_file_name"),
                "page_number_start": chunk.get("page_number_start"),
                "page_number_end": chunk.get("page_number_end"),
                "text": chunk.get("text"),
            }
        )

    return results
