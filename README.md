# personal-rag-assistant

Personal RAG assistant with a FastAPI backend and a Vite + React frontend. Ingest PDFs/TXT, build a FAISS index, retrieve evidence, and answer with citations. Fully local with Ollama (LLM + embeddings).

## Requirements
- Docker + Docker Compose
- Ollama installed on the host (models stored locally)

## Quick start
1) Pull models on your host:
```bash
ollama pull llama3.1:8b
ollama pull nomic-embed-text:latest
```

2) Start everything:
```bash
docker compose up -d --build
```

3) Build the index:
```bash
curl -X POST http://localhost:8000/admin/reindex
```

4) Open:
- Frontend: `http://localhost:5173/`
- Backend health: `http://localhost:8000/health`
- Swagger: `http://localhost:8000/api/docs`

## How it works
1) Upload documents in the UI (PDF/TXT).
2) The backend ingests, chunks, and builds embeddings.
3) Queries run retrieval (FAISS) and answer with citations.
4) A short conversation summary is used for memory.

## Main endpoints
- `POST /chat/` Ask a question with conversational context.
- `POST /chat/summarize` Summarize conversation into a short memory.
- `POST /docs/upload` Upload a document (PDF/TXT).
- `GET /docs` List indexed documents.
- `DELETE /docs/{document_id}` Delete a document and reindex.
- `POST /admin/reindex` Rebuild the index.

## Data layout
- `backend/data/raw` Original documents.
- `backend/data/processed` Extracted text and metadata.
- `backend/data/chunks` JSONL chunks per document.
- `backend/data/indices` FAISS index and metadata.
- `backend/` FastAPI + RAG pipeline.
- `frontend/` Vite + React UI.
- `notebooks/` experiments and evaluations.

## Configuration
`.env` is read by the backend. The defaults are:
```
LLM_PROVIDER=ollama
LLM_MODEL=llama3.1:8b
EMBEDDINGS_PROVIDER=ollama
EMBEDDINGS_MODEL=nomic-embed-text:latest
```

Frontend uses `frontend/.env` with:
```
VITE_API_URL=http://localhost:8000
```

## Troubleshooting
- **`Failed to fetch` in the UI**
  - Confirm backend is up: `http://localhost:8000/health`
  - Rebuild frontend: `docker compose up -d --build frontend`

- **`I don't know based on the provided documents.`**
  - Ensure the index is built: `POST /admin/reindex`
  - Try a lower `min_score` in the UI.

- **Embeddings 404 / Ollama errors**
  - Verify models on host: `ollama list`
  - Pull missing models and restart the stack.

## Notes
- No Hugging Face downloads. Embeddings are local via Ollama.
- First query is slower due to model warm-up.
