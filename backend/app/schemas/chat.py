from pydantic import BaseModel


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    query: str
    top_k: int | None = None
    min_score: float | None = None
    messages: list[ChatMessage] | None = None


class ChatSource(BaseModel):
    title: str
    snippet: str
    source_id: str


class ChatResponse(BaseModel):
    answer: str
    sources: list[ChatSource]


class SummaryRequest(BaseModel):
    messages: list[ChatMessage]


class SummaryResponse(BaseModel):
    summary: str
