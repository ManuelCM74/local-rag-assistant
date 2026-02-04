from __future__ import annotations

from pathlib import Path
from typing import List

from app.rag.ingestion.pdf_ingestion import ingest_pdf
from app.rag.ingestion.text_ingestion import ingest_txt
from app.rag.pipelines.paths import raw_dir, processed_dir


SUPPORTED_SUFFIXES = {".pdf", ".txt"}
IGNORED_FILENAMES = {"smoke_test_document.txt"}


def discover_raw_files(data_dir: Path) -> List[Path]:
    if not data_dir.exists():
        data_dir.mkdir(parents=True, exist_ok=True)
        return []

    files: List[Path] = []
    for path in data_dir.rglob("*"):
        if (
            path.is_file()
            and path.suffix.lower() in SUPPORTED_SUFFIXES
            and path.name not in IGNORED_FILENAMES
        ):
            files.append(path)

    files.sort(key=lambda p: str(p).lower())
    return files


def ingest_all_raw(*, force: bool = False, raw_root: Path | None = None, processed_root: Path | None = None) -> List[Path]:
    raw_root = raw_root or raw_dir()
    processed_root = processed_root or processed_dir()
    processed_root.mkdir(parents=True, exist_ok=True)

    written: List[Path] = []

    raw_files = discover_raw_files(raw_root)
    for path in raw_files:
        if path.suffix.lower() == ".pdf":
            if force:
                written.append(ingest_pdf(path, processed_root))
            else:
                written.append(ingest_pdf(path, processed_root))
        elif path.suffix.lower() == ".txt":
            if force:
                written.append(ingest_txt(path, processed_root))
            else:
                written.append(ingest_txt(path, processed_root))

    return written
