from __future__ import annotations

from pathlib import Path


def _looks_like_backend_root(path: Path) -> bool:
    return (path / "app").exists() and (path / "data").exists() and (path / "pyproject.toml").exists()


def find_repo_root(start: Path | None = None) -> Path:
    """
    Find repo root by walking up until we see the backend and frontend folders.
    """
    if start is None:
        start = Path(__file__).resolve()

    cur = start.resolve()
    for parent in [cur] + list(cur.parents):
        if (parent / "backend").exists() and (parent / "frontend").exists():
            return parent
        if _looks_like_backend_root(parent):
            return parent
    return Path(__file__).resolve().parents[4]


def backend_dir() -> Path:
    root = find_repo_root()
    if _looks_like_backend_root(root):
        return root
    return root / "backend"


def data_dir() -> Path:
    return backend_dir() / "data"


def raw_dir() -> Path:
    return data_dir() / "raw"


def processed_dir() -> Path:
    return data_dir() / "processed"


def chunks_dir() -> Path:
    return data_dir() / "chunks"


def indices_dir() -> Path:
    return data_dir() / "indices"
