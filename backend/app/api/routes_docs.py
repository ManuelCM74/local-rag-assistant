from fastapi import APIRouter, HTTPException, UploadFile

import json
from app.rag.pipelines.indexing import build_full_index
from app.rag.pipelines.paths import raw_dir, indices_dir, processed_dir, chunks_dir
from app.schemas.docs import DocumentInfo, DocumentListResponse, UploadResponse

router = APIRouter()


@router.post("/upload", response_model=UploadResponse)
async def upload_doc(file: UploadFile, reindex: bool = True) -> UploadResponse:
    raw_root = raw_dir()
    raw_root.mkdir(parents=True, exist_ok=True)
    target_path = raw_root / (file.filename or "uploaded_file")

    content = await file.read()
    target_path.write_bytes(content)

    if reindex:
        build_full_index()

    return UploadResponse(filename=target_path.name, status="indexed")


@router.get("", response_model=DocumentListResponse)
def list_docs() -> DocumentListResponse:
    docs: list[DocumentInfo] = []
    processed_root = processed_dir()
    if processed_root.exists():
        for path in sorted(processed_root.glob("*.json")):
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                continue
            file_name = payload.get("file_name", path.stem)
            if file_name == "smoke_test_document.txt":
                continue
            summary = payload.get("extraction_summary") or {}
            docs.append(
                DocumentInfo(
                    document_id=payload.get("document_id", path.stem),
                    file_name=file_name,
                    extracted_at_utc=payload.get("extracted_at_utc"),
                    total_pages=summary.get("total_pages"),
                    total_chars=summary.get("total_chars"),
                )
            )
    return DocumentListResponse(documents=docs)


@router.delete("/{document_id}")
def delete_doc(document_id: str, reindex: bool = True) -> dict:
    processed_root = processed_dir()
    processed_path = processed_root / f"{document_id}.json"
    if not processed_path.exists():
        raise HTTPException(status_code=404, detail="Document not found.")

    payload = json.loads(processed_path.read_text(encoding="utf-8"))
    file_name = payload.get("file_name")

    raw_root = raw_dir()
    if file_name:
        raw_path = raw_root / file_name
        if raw_path.exists():
            raw_path.unlink()

    chunks_path = chunks_dir() / f"{document_id}.jsonl"
    if chunks_path.exists():
        chunks_path.unlink()

    processed_path.unlink(missing_ok=True)

    if reindex:
        build_full_index()

    return {"status": "deleted", "document_id": document_id}


@router.get("/status")
def index_status() -> dict:
    index_meta = indices_dir() / "faiss_default" / "index_meta.json"
    if index_meta.exists():
        return {"status": "ready", "index": json.loads(index_meta.read_text(encoding="utf-8"))}
    return {"status": "not_ready"}
