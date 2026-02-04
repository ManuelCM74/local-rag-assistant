from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes_chat import router as chat_router
from app.api.routes_docs import router as docs_router
from app.api.routes_admin import router as admin_router

app = FastAPI(title="Personal RAG Assistant", docs_url="/api/docs", redoc_url="/api/redoc")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat_router, prefix="/chat", tags=["chat"])
app.include_router(docs_router, prefix="/docs", tags=["docs"])
app.include_router(admin_router, prefix="/admin", tags=["admin"])


@app.get("/health")
def health_check() -> dict:
    return {"status": "ok"}
