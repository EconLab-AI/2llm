from pydantic import BaseModel


class ConvertUrlRequest(BaseModel):
    url: str

class SearchRequest(BaseModel):
    query: str
    top_k: int = 3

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
