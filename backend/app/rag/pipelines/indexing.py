from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List

from app.rag.ingestion.pipeline import ingest_all_raw
from app.rag.pipelines.chunking import process_all_documents
from app.rag.pipelines.paths import chunks_dir, indices_dir, processed_dir, raw_dir
from app.rag.vectorstore.faiss_store import build_faiss_index


def clear_dir(path: Path, pattern: str) -> None:
    for fp in path.glob(pattern):
        if fp.is_file():
            fp.unlink()


def load_all_chunks(chunks_root: Path) -> List[Dict]:
    chunks: List[Dict] = []
    for path in sorted(chunks_root.glob("*.jsonl")):
        with path.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                chunks.append(json.loads(line))
    return chunks


def build_full_index(
    *,
    raw_root: Path | None = None,
    processed_root: Path | None = None,
    chunks_root: Path | None = None,
    index_root: Path | None = None,
) -> Dict[str, int]:
    raw_root = raw_root or raw_dir()
    processed_root = processed_root or processed_dir()
    chunks_root = chunks_root or chunks_dir()
    index_root = index_root or (indices_dir() / "faiss_default")

    chunks_root.mkdir(parents=True, exist_ok=True)
    index_root.mkdir(parents=True, exist_ok=True)

    # Clean stale outputs to avoid mixing dummy/old chunks
    clear_dir(chunks_root, "*.jsonl")
    clear_dir(index_root, "*.faiss")
    clear_dir(index_root, "*.json")

    ingest_all_raw(raw_root=raw_root, processed_root=processed_root)
    processed_files = list(processed_root.glob("*.json"))
    if not processed_files:
        # No processed documents: clear outputs and return empty stats
        clear_dir(chunks_root, "*.jsonl")
        clear_dir(index_root, "*.faiss")
        clear_dir(index_root, "*.json")
        return {"documents": 0, "chunks": 0, "vectors": 0}

    process_all_documents(processed_root=processed_root, chunks_root=chunks_root)

    chunks = load_all_chunks(chunks_root)
    if not chunks:
        raise RuntimeError("No chunks available to index. Run ingestion/chunking first.")

    meta = build_faiss_index(chunks, index_root)

    return {
        "documents": len(processed_files),
        "chunks": len(chunks),
        "vectors": meta.get("num_vectors", 0),
    }
