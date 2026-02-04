from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import hashlib
import json
import re

from app.rag.ingestion.pdf_ingestion import normalize_text_minimal, make_document_id


@dataclass
class TextDocument:
    document_id: str
    source_path: str
    file_name: str
    sha256: str
    file_size_bytes: int
    extracted_at_utc: str
    load_status: str
    load_error: str | None
    num_pages_reported: int
    extraction_summary: Dict[str, Any]
    pages: List[Dict[str, Any]]


def compute_sha256(path: Path, chunk_size: int = 1024 * 1024) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def ingest_txt(path: Path, output_dir: Path) -> Path:
    raw_text = path.read_text(encoding="utf-8", errors="ignore")
    normalized_text = normalize_text_minimal(raw_text)

    sha256 = compute_sha256(path)
    document_id = make_document_id(path.name, sha256)

    status = "ok" if normalized_text.strip() else "empty"

    doc = TextDocument(
        document_id=document_id,
        source_path=str(path),
        file_name=path.name,
        sha256=sha256,
        file_size_bytes=path.stat().st_size,
        extracted_at_utc=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        load_status="ok",
        load_error=None,
        num_pages_reported=1,
        extraction_summary={
            "total_pages": 1,
            "ok_pages": 1 if status == "ok" else 0,
            "empty_pages": 1 if status == "empty" else 0,
            "failed_pages": 0,
            "total_chars": len(raw_text),
            "avg_chars": float(len(raw_text)),
        },
        pages=[
            {
                "page_index": 0,
                "page_number": 1,
                "status": status,
                "error": None,
                "raw_text": raw_text,
                "normalized_text": normalized_text,
                "raw_char_count": len(raw_text),
                "normalized_char_count": len(normalized_text),
            }
        ],
    )

    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{doc.document_id}.json"
    with output_path.open("w", encoding="utf-8") as f:
        json.dump(asdict(doc), f, ensure_ascii=False, indent=2)
    return output_path
