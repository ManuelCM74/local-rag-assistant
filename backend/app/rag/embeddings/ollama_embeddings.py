from __future__ import annotations

import json
import os
import urllib.request
from typing import List

import numpy as np


def _embed_single(text: str, model: str) -> list[float]:
    ollama_host = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    url = f"{ollama_host.rstrip('/')}/api/embeddings"
    payload = {"model": model, "prompt": text}
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = json.loads(resp.read().decode("utf-8"))
        embedding = data.get("embedding")
        if not embedding:
            raise RuntimeError("Ollama returned empty embedding.")
        return embedding


def embed_texts(texts: List[str], model: str) -> np.ndarray:
    vectors = [_embed_single(t, model) for t in texts]
    return np.asarray(vectors, dtype=np.float32)


def embed_query(query: str, model: str) -> np.ndarray:
    return np.asarray(_embed_single(query, model), dtype=np.float32)
