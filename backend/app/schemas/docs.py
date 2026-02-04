from pydantic import BaseModel


class UploadResponse(BaseModel):
    filename: str
    status: str


class DocumentInfo(BaseModel):
    document_id: str
    file_name: str
    extracted_at_utc: str | None = None
    total_pages: int | None = None
    total_chars: int | None = None


class DocumentListResponse(BaseModel):
    documents: list[DocumentInfo]
