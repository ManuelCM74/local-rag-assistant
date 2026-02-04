from fastapi import APIRouter

from app.rag.pipelines.indexing import build_full_index

router = APIRouter()


@router.post("/reindex")
def reindex() -> dict:
    stats = build_full_index()
    return {"status": "ok", "stats": stats}
