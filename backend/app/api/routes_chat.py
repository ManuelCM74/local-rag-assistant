from fastapi import APIRouter, HTTPException

from app.schemas.chat import ChatRequest, ChatResponse, SummaryRequest, SummaryResponse
from app.rag.pipelines.qa import answer_question
from app.rag.pipelines.paths import indices_dir
from app.rag.llm.ollama_client import run_ollama
from app.core.config import settings


def index_ready() -> bool:
    index_dir = indices_dir() / "faiss_default"
    return (index_dir / "index.faiss").exists() and (index_dir / "metadata.json").exists()

router = APIRouter()


@router.post("/", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    if not index_ready():
        raise HTTPException(status_code=400, detail="No index available. Upload documents and reindex.")

    messages = [m.model_dump() for m in (req.messages or [])]
    result = answer_question(
        req.query,
        top_k=req.top_k or 5,
        min_score=req.min_score,
        messages=messages,
    )
    sources = []
    for c in result["sources"]:
        title = c.get("source_file_name") or "Unknown"
        page = c.get("page_number_start")
        snippet = (c.get("text") or "").strip().replace("\n", " ")[:240]
        source_id = f"{title}:{page}:{c.get('chunk_id')}"
        sources.append({"title": title, "snippet": snippet, "source_id": source_id})

    return ChatResponse(answer=result["answer"], sources=sources)


@router.post("/summarize", response_model=SummaryResponse)
def summarize(req: SummaryRequest) -> SummaryResponse:
    messages = [m.model_dump() for m in req.messages]
    convo = "\n".join(f"{m['role'].upper()}: {m['content']}" for m in messages)
    prompt = f"""
Resume la conversación en español en menos de 120 palabras.
Incluye hechos clave, decisiones y preferencias del usuario.
No inventes información.

CONVERSATION:
{convo}
""".strip()
    summary = run_ollama(
        prompt,
        model=settings.llm_model,
        max_tokens=180,
        temperature=0.2,
    )
    return SummaryResponse(summary=summary.strip())
