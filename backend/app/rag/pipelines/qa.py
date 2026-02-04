from __future__ import annotations

from typing import Dict, List

import logging
import time

from app.rag.llm.prompting import build_prompt
from app.core.config import settings
from app.rag.llm.ollama_client import run_ollama
from app.rag.retrieval.retriever import retrieve


def answer_question(
    query: str,
    top_k: int = 5,
    min_score: float | None = None,
    messages: List[Dict] | None = None,
) -> Dict[str, List[Dict]]:
    logger = logging.getLogger("rag_qa")
    start = time.time()
    chunks = retrieve(query, top_k=top_k, min_score=min_score)
    if not chunks:
        return {"answer": "I don't know based on the provided documents.", "sources": [], "prompt": ""}

    prompt = build_prompt(chunks, query, messages=messages)
    answer = run_ollama(
        prompt,
        model=settings.llm_model,
        max_tokens=256,
        temperature=0.1,
    )
    # Enforce citations: if missing, retry once with stronger instruction
    normalized = answer.lower()
    if "[" not in answer or "p." not in normalized:
        retry_prompt = (
            prompt
            + "\n\nIMPORTANT: Your previous answer lacked citations. "
            "Answer again with citations in the format [DocumentName, p. X] "
            "at the end of every factual sentence. If not possible, reply exactly: "
            '"I don\'t know based on the provided documents."'
        )
        answer = run_ollama(
            retry_prompt,
            model=settings.llm_model,
            max_tokens=256,
            temperature=0.1,
        )
        normalized = answer.lower()
        if "[" not in answer or "p." not in normalized:
            answer = "I don't know based on the provided documents."

    elapsed = time.time() - start
    logger.info(
        "qa_done query_len=%s chunks=%s top_k=%s min_score=%s latency_s=%.2f",
        len(query),
        len(chunks),
        top_k,
        min_score,
        elapsed,
    )
    return {
        "answer": answer,
        "sources": chunks,
        "prompt": prompt,
    }
