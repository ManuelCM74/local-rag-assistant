from __future__ import annotations

import hashlib
import json
import math
import os
import tempfile
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Tuple

from app.rag.pipelines.paths import chunks_dir, processed_dir

MAX_CHUNK_CHARS = 1200
MIN_CHUNK_CHARS = 200
CHUNK_OVERLAP_CHARS = 150

PARAGRAPH_SEPARATOR = "\n\n"


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def normalize_whitespace(text: str) -> str:
    return text


def count_words(text: str) -> int:
    return len(text.split())


def approx_token_count(char_count: int) -> int:
    return math.ceil(char_count / 4)


def make_chunk_id(document_id: str, page_index: int, start_char: int, end_char: int) -> str:
    base = f"{document_id}_p{page_index}_c{start_char}_{end_char}"
    return hashlib.sha1(base.encode("utf-8")).hexdigest()


def split_into_paragraphs(text: str) -> List[Tuple[str, int]]:
    paragraphs: List[Tuple[str, int]] = []
    cursor = 0
    sep = PARAGRAPH_SEPARATOR
    sep_len = len(sep)

    while True:
        idx = text.find(sep, cursor)
        if idx == -1:
            if cursor < len(text):
                paragraphs.append((text[cursor:], cursor))
            break
        end = idx + sep_len
        paragraphs.append((text[cursor:end], cursor))
        cursor = end

    return paragraphs


def split_long_text_by_sentences(text: str, start_char: int, max_chars: int) -> List[Tuple[str, int]]:
    import bisect
    import re

    boundaries = [m.end() for m in re.finditer(r"\. |\? |! ", text)]
    if not boundaries or boundaries[-1] != len(text):
        boundaries.append(len(text))

    chunks: List[Tuple[str, int]] = []
    cursor = 0

    while cursor < len(text):
        max_end = min(len(text), cursor + max_chars)
        j = bisect.bisect_right(boundaries, max_end) - 1
        if j >= 0 and boundaries[j] > cursor:
            end = boundaries[j]
        else:
            end = max_end

        chunks.append((text[cursor:end], start_char + cursor))
        cursor = end

    return chunks


def chunk_page(
    *,
    document_id: str,
    source_file_name: str,
    page_index: int,
    page_number: int,
    page_text: str,
    chunk_index_offset: int,
) -> List[Dict]:
    chunks: List[Dict] = []
    created_at = utc_now_iso()
    page_text = normalize_whitespace(page_text)
    page_len = len(page_text)

    paragraphs = split_into_paragraphs(page_text)

    current_start: int | None = None
    current_end: int | None = None

    def emit_chunk(
        start_char: int,
        end_char: int,
        forced_split: bool = False,
        reason: str | None = None,
        overlap: bool = False,
    ) -> None:
        assert 0 <= start_char < end_char <= page_len, (
            f"Invalid offsets on page {page_number}: {start_char}-{end_char} (len={page_len})"
        )
        text = page_text[start_char:end_char]
        char_count = len(text)
        chunk = {
            "chunk_id": make_chunk_id(document_id, page_index, start_char, end_char),
            "document_id": document_id,
            "source_file_name": source_file_name,
            "text": text,
            "char_count": char_count,
            "word_count": count_words(text),
            "approx_token_count": approx_token_count(char_count),
            "page_number_start": page_number,
            "page_number_end": page_number,
            "page_index_start": page_index,
            "page_index_end": page_index,
            "page_offsets": [
                {"page_index": page_index, "start_char": start_char, "end_char": end_char}
            ],
            "is_short_chunk": char_count < MIN_CHUNK_CHARS,
            "forced_split": forced_split,
            "forced_split_reason": reason,
            "overlap_applied": overlap,
            "chunk_index_in_document": chunk_index_offset + len(chunks),
            "created_at_utc": created_at,
        }
        chunks.append(chunk)

    for para_text, para_start in paragraphs:
        para_end = para_start + len(para_text)

        if len(para_text) > MAX_CHUNK_CHARS:
            if current_start is not None:
                emit_chunk(current_start, current_end)  # type: ignore[arg-type]
                current_start = current_end = None

            parts = split_long_text_by_sentences(para_text, para_start, MAX_CHUNK_CHARS)
            for part_text, part_start in parts:
                part_end = part_start + len(part_text)
                emit_chunk(part_start, part_end, forced_split=True, reason="paragraph_too_large")
            continue

        if current_start is None:
            current_start, current_end = para_start, para_end
        else:
            candidate_len = para_end - current_start
            if candidate_len <= MAX_CHUNK_CHARS:
                current_end = para_end
            else:
                emit_chunk(current_start, current_end)  # type: ignore[arg-type]
                current_start, current_end = para_start, para_end

    if current_start is not None:
        emit_chunk(current_start, current_end)  # type: ignore[arg-type]

    if CHUNK_OVERLAP_CHARS > 0 and len(chunks) > 1:
        for i in range(1, len(chunks)):
            ch = chunks[i]
            start_char = ch["page_offsets"][0]["start_char"]
            end_char = ch["page_offsets"][0]["end_char"]
            overlapped_start = max(0, start_char - CHUNK_OVERLAP_CHARS)
            if overlapped_start < start_char:
                ch["page_offsets"][0]["start_char"] = overlapped_start
                ch["text"] = page_text[overlapped_start:end_char]
                ch["char_count"] = len(ch["text"])
                ch["word_count"] = count_words(ch["text"])
                ch["approx_token_count"] = approx_token_count(ch["char_count"])
                ch["is_short_chunk"] = ch["char_count"] < MIN_CHUNK_CHARS
                ch["overlap_applied"] = True
                ch["chunk_id"] = make_chunk_id(document_id, page_index, overlapped_start, end_char)

    return chunks


def write_chunks_jsonl(document_id: str, chunks: list[dict], out_dir: Path) -> Path:
    output_path = out_dir / f"{document_id}.jsonl"

    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        delete=False,
        dir=out_dir,
        suffix=".tmp",
    ) as tmp_file:
        for chunk in chunks:
            tmp_file.write(json.dumps(chunk, ensure_ascii=False))
            tmp_file.write("\n")
        tmp_path = Path(tmp_file.name)

    os.replace(tmp_path, output_path)
    return output_path


def validate_chunks_for_document(*, document: dict, chunks: list[dict]) -> None:
    doc_id = document["document_id"]
    pages = document["pages"]

    expected_chunk_pages = [
        p for p in pages
        if p["status"] == "ok" and (p.get("normalized_text") or "").strip()
    ]

    if not expected_chunk_pages:
        assert len(chunks) == 0, f"[{doc_id}] No chunkable pages but chunks were produced"
        return

    assert len(chunks) > 0, f"[{doc_id}] Chunkable pages exist but no chunks produced"

    indices = [c["chunk_index_in_document"] for c in chunks]
    assert indices == sorted(indices), f"[{doc_id}] Chunks not ordered by chunk_index_in_document"

    offsets_by_page: dict[int, list[tuple[int, int]]] = defaultdict(list)

    for c in chunks:
        assert c["text"], f"[{doc_id}] Empty chunk text in chunk {c.get('chunk_id')}"
        assert c["char_count"] == len(c["text"]), f"[{doc_id}] char_count mismatch in {c.get('chunk_id')}"
        assert c["word_count"] == len(c["text"].split()), f"[{doc_id}] word_count mismatch in {c.get('chunk_id')}"
        assert isinstance(c.get("page_offsets"), list) and c["page_offsets"], f"[{doc_id}] Missing page_offsets"

        for po in c["page_offsets"]:
            pi = po["page_index"]
            offsets_by_page[pi].append((po["start_char"], po["end_char"]))

    for p in expected_chunk_pages:
        pi = p["page_index"]
        pn = p["page_number"]
        text = p.get("normalized_text") or ""
        page_len = len(text)

        assert pi in offsets_by_page, f"[{doc_id}] Page {pn} has text but no chunk offsets recorded"

        covered = [False] * page_len

        for start, end in offsets_by_page[pi]:
            assert 0 <= start < end <= page_len, (
                f"[{doc_id}] Invalid offsets on page {pn}: {start}-{end} (len={page_len})"
            )
            for i in range(start, end):
                covered[i] = True

        if not all(covered):
            first_gap = next(i for i, ok in enumerate(covered) if not ok)
            raise AssertionError(
                f"[{doc_id}] Page {pn} has uncovered text. First gap at char {first_gap} (len={page_len})"
            )


def chunk_document(document: dict) -> tuple[list[dict], dict]:
    document_id = document["document_id"]
    source_file_name = document.get("file_name", "")
    pages = document["pages"]

    chunks: list[dict] = []
    report = {
        "document_id": document_id,
        "source_file_name": source_file_name,
        "total_pages": len(pages),
        "chunked_pages": 0,
        "skipped_pages": [],
        "short_pages": [],
        "forced_splits": 0,
        "total_chunks": 0,
    }

    chunk_index_offset = 0

    for page in pages:
        page_index = page["page_index"]
        page_number = page["page_number"]
        status = page["status"]
        page_text = (page.get("normalized_text") or "")

        if status != "ok" or not page_text.strip():
            report["skipped_pages"].append({
                "page_index": page_index,
                "page_number": page_number,
                "status": status,
                "reason": "non_ok_status_or_empty_text",
            })
            continue

        if len(page_text.strip()) < MIN_CHUNK_CHARS:
            report["short_pages"].append({
                "page_index": page_index,
                "page_number": page_number,
                "char_count": len(page_text.strip()),
            })

        page_chunks = chunk_page(
            document_id=document_id,
            source_file_name=source_file_name,
            page_index=page_index,
            page_number=page_number,
            page_text=page_text,
            chunk_index_offset=chunk_index_offset,
        )

        report["forced_splits"] += sum(1 for c in page_chunks if c.get("forced_split"))
        chunks.extend(page_chunks)
        chunk_index_offset += len(page_chunks)
        report["chunked_pages"] += 1

    report["total_chunks"] = len(chunks)
    return chunks, report


def process_all_documents(*, processed_root: Path | None = None, chunks_root: Path | None = None) -> list[dict]:
    processed_root = processed_root or processed_dir()
    chunks_root = chunks_root or chunks_dir()
    chunks_root.mkdir(parents=True, exist_ok=True)

    processed_files = sorted(processed_root.glob("*.json"))
    if not processed_files:
        raise FileNotFoundError(f"No processed JSON files found in: {processed_root}")

    reports: list[dict] = []

    for fp in processed_files:
        document = json.loads(fp.read_text(encoding="utf-8"))
        chunks, report = chunk_document(document)
        validate_chunks_for_document(document=document, chunks=chunks)
        write_chunks_jsonl(document["document_id"], chunks, chunks_root)
        reports.append(report)

    return reports
