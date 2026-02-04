from __future__ import annotations

from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import hashlib
import json
import logging
import re
import unicodedata

from pypdf import PdfReader

logger = logging.getLogger("pdf_ingestion")

NORMALIZE_UNICODE = True
REMOVE_NULL_BYTES = True
STRIP_CONTROL_CHARS = True
COLLAPSE_WHITESPACE = True

_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]")
_WHITESPACE_RE = re.compile(r"[ \t]+")
_MULTI_NEWLINE_RE = re.compile(r"\n{3,}")


@dataclass
class ExtractedPage:
    page_index: int
    page_number: int
    text: str
    status: str
    error: Optional[str]
    char_count: int
    preview: str


@dataclass
class PDFDocument:
    document_id: str
    source_path: str
    file_name: str
    sha256: str
    file_size_bytes: int
    extracted_at_utc: str
    load_status: str
    load_error: Optional[str]
    num_pages_reported: Optional[int]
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


def safe_load_pdf(path: Path) -> tuple[Optional[PdfReader], dict]:
    diagnostics: dict = {
        "source_path": str(path),
        "file_name": path.name,
        "file_size_bytes": None,
        "sha256": None,
        "load_status": "unknown",
        "load_error": None,
        "is_encrypted": None,
        "num_pages_reported": None,
    }

    try:
        diagnostics["file_size_bytes"] = path.stat().st_size
        diagnostics["sha256"] = compute_sha256(path)
    except Exception as e:
        diagnostics["load_status"] = "failed"
        diagnostics["load_error"] = f"hash_or_stat_failed: {type(e).__name__}: {e}"
        return None, diagnostics

    try:
        reader = PdfReader(str(path))
        is_encrypted = bool(getattr(reader, "is_encrypted", False))
        diagnostics["is_encrypted"] = is_encrypted

        if is_encrypted:
            diagnostics["load_status"] = "encrypted"
            try:
                diagnostics["num_pages_reported"] = len(reader.pages)
            except Exception:
                diagnostics["num_pages_reported"] = None
            return None, diagnostics

        diagnostics["num_pages_reported"] = len(reader.pages)
        diagnostics["load_status"] = "ok"
        return reader, diagnostics

    except Exception as e:
        diagnostics["load_status"] = "failed"
        diagnostics["load_error"] = f"{type(e).__name__}: {e}"
        return None, diagnostics


def extract_pages_from_reader(reader: PdfReader, preview_chars: int = 200) -> List[ExtractedPage]:
    extracted_pages: List[ExtractedPage] = []
    num_pages = len(reader.pages)

    for page_index in range(num_pages):
        page_number = page_index + 1
        try:
            page = reader.pages[page_index]
            text = page.extract_text() or ""
            text_stripped = text.strip()
            status = "ok" if text_stripped else "empty"
            extracted_pages.append(
                ExtractedPage(
                    page_index=page_index,
                    page_number=page_number,
                    text=text,
                    status=status,
                    error=None,
                    char_count=len(text),
                    preview=text[:preview_chars].replace("\n", "\\n"),
                )
            )
        except Exception as e:
            extracted_pages.append(
                ExtractedPage(
                    page_index=page_index,
                    page_number=page_number,
                    text="",
                    status="failed",
                    error=f"{type(e).__name__}: {e}",
                    char_count=0,
                    preview="",
                )
            )
    return extracted_pages


def normalize_text_minimal(text: str) -> str:
    if not text:
        return ""

    out = text

    if REMOVE_NULL_BYTES:
        out = out.replace("\x00", "")

    if NORMALIZE_UNICODE:
        out = unicodedata.normalize("NFKC", out)

    if STRIP_CONTROL_CHARS:
        out = _CONTROL_CHARS_RE.sub("", out)

    if COLLAPSE_WHITESPACE:
        out = _WHITESPACE_RE.sub(" ", out)
        out = _MULTI_NEWLINE_RE.sub("\n\n", out)

    out = "\n".join(line.rstrip() for line in out.splitlines())
    return out.strip()


def normalize_pages(pages: List[ExtractedPage]) -> List[Dict[str, Any]]:
    normalized_pages: List[Dict[str, Any]] = []
    for p in pages:
        normalized_text = normalize_text_minimal(p.text)
        normalized_pages.append(
            {
                "page_index": p.page_index,
                "page_number": p.page_number,
                "status": p.status,
                "error": p.error,
                "raw_text": p.text,
                "normalized_text": normalized_text,
                "raw_char_count": len(p.text),
                "normalized_char_count": len(normalized_text),
            }
        )
    return normalized_pages


def summarize_page_status(pages: List[ExtractedPage]) -> Dict[str, Any]:
    total = len(pages)
    ok_count = sum(1 for p in pages if p.status == "ok")
    empty_count = sum(1 for p in pages if p.status == "empty")
    failed_count = sum(1 for p in pages if p.status == "failed")
    total_chars = sum(p.char_count for p in pages)
    avg_chars = (total_chars / total) if total else 0.0
    return {
        "total_pages": total,
        "ok_pages": ok_count,
        "empty_pages": empty_count,
        "failed_pages": failed_count,
        "total_chars": total_chars,
        "avg_chars": avg_chars,
    }


def make_document_id(file_name: str, sha256_hex: str) -> str:
    safe_name = re.sub(r"[^a-zA-Z0-9._-]+", "_", file_name)
    hash_prefix = sha256_hex[:12]
    return f"{safe_name}__{hash_prefix}"


def build_pdf_document(
    *,
    source_path: Path,
    load_info: dict,
    extraction_summary: Dict[str, Any],
    normalized_pages: List[Dict[str, Any]],
) -> PDFDocument:
    document_id = make_document_id(
        file_name=source_path.name,
        sha256_hex=load_info["sha256"],
    )

    return PDFDocument(
        document_id=document_id,
        source_path=str(source_path),
        file_name=source_path.name,
        sha256=load_info["sha256"],
        file_size_bytes=load_info["file_size_bytes"],
        extracted_at_utc=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        load_status=load_info["load_status"],
        load_error=load_info["load_error"],
        num_pages_reported=load_info["num_pages_reported"],
        extraction_summary=extraction_summary,
        pages=normalized_pages,
    )


def persist_pdf_document(doc: PDFDocument, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{doc.document_id}.json"
    with output_path.open("w", encoding="utf-8") as f:
        json.dump(asdict(doc), f, ensure_ascii=False, indent=2)
    return output_path


def ingest_pdf(path: Path, output_dir: Path) -> Path:
    reader, load_info = safe_load_pdf(path)
    if reader is None:
        doc = PDFDocument(
            document_id=make_document_id(path.name, load_info["sha256"] or ""),
            source_path=str(path),
            file_name=path.name,
            sha256=load_info.get("sha256") or "",
            file_size_bytes=load_info.get("file_size_bytes") or 0,
            extracted_at_utc=datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            load_status=load_info["load_status"],
            load_error=load_info["load_error"],
            num_pages_reported=load_info.get("num_pages_reported"),
            extraction_summary={
                "total_pages": 0,
                "ok_pages": 0,
                "empty_pages": 0,
                "failed_pages": 0,
                "total_chars": 0,
                "avg_chars": 0.0,
            },
            pages=[],
        )
        return persist_pdf_document(doc, output_dir)

    pages = extract_pages_from_reader(reader)
    extraction_summary = summarize_page_status(pages)
    normalized_pages = normalize_pages(pages)

    doc = build_pdf_document(
        source_path=path,
        load_info=load_info,
        extraction_summary=extraction_summary,
        normalized_pages=normalized_pages,
    )
    return persist_pdf_document(doc, output_dir)
