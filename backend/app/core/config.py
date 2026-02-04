import os


class Settings:
    def __init__(self) -> None:
        self.backend_host = os.getenv("BACKEND_HOST", "0.0.0.0")
        self.backend_port = int(os.getenv("BACKEND_PORT", "8000"))
        self.log_level = os.getenv("LOG_LEVEL", "info")
        self.api_key = os.getenv("API_KEY", "")
        self.vectorstore_path = os.getenv("VECTORSTORE_PATH", "./backend/data/indices")
        self.llm_provider = os.getenv("LLM_PROVIDER", "ollama")
        self.llm_model = os.getenv("LLM_MODEL", "llama3.2")
        self.openai_api_key = os.getenv("OPENAI_API_KEY", "")
        self.embeddings_provider = os.getenv("EMBEDDINGS_PROVIDER", "sentence-transformers")
        self.embeddings_model = os.getenv("EMBEDDINGS_MODEL", "sentence-transformers/all-MiniLM-L6-v2")


settings = Settings()
