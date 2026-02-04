from __future__ import annotations

import json
import os
import subprocess
import urllib.request
from typing import Any, Dict


def run_ollama(prompt: str, *, model: str = "llama3.2", max_tokens: int = 256, temperature: float = 0.1) -> str:
    payload: Dict[str, Any] = {
        "prompt": prompt,
        "temperature": temperature,
        "num_predict": max_tokens,
    }

    command = ["ollama", "run", model]

    try:
        result = subprocess.run(
            command,
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            check=False,
        )

        if result.returncode == 0 and result.stdout.strip() != "":
            return result.stdout.strip()
    except FileNotFoundError:
        result = None

    ollama_host = os.getenv("OLLAMA_HOST")
    if not ollama_host:
        stderr = result.stderr.strip() if result is not None else "ollama CLI not found"
        return f"[RUNTIME ERROR]\n{stderr}"

    url = f"{ollama_host.rstrip('/')}/api/generate"
    http_payload = {
        "model": model,
        "prompt": prompt,
        "temperature": temperature,
        "num_predict": max_tokens,
        "stream": False,
    }

    req = urllib.request.Request(
        url,
        data=json.dumps(http_payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=600) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            text = data.get("response", "") or ""
            return text.strip() if text.strip() else "[EMPTY MODEL OUTPUT]"
    except Exception as e:
        return f"[RUNTIME ERROR]\n{type(e).__name__}: {e}"
