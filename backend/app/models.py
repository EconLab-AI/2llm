from pydantic import BaseModel, HttpUrl, Field


class ConvertUrlRequest(BaseModel):
    url: HttpUrl


class SearchRequest(BaseModel):
    query: str = Field(min_length=1)
    top_k: int = Field(default=3, ge=1, le=20)


class DocumentSummary(BaseModel):
    id: str
    source_type: str
    source: str
    title: str | None
    chunk_count: int
    created_at: str


class ChunkResult(BaseModel):
    id: str
    document_id: str
    content: str
    chunk_index: int
    token_count: int | None
    distance: float | None = None


class ConvertResponse(BaseModel):
    document_id: str
    title: str
    chunk_count: int
    message: str
