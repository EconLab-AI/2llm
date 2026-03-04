from fastapi import APIRouter
from app.models import SearchRequest, ChunkResult
from app.services.chunker import Chunker
from app.services.storage import Storage

router = APIRouter(prefix="/api", tags=["search"])
chunker = Chunker()
storage = Storage()

@router.post("/search", response_model=list[ChunkResult])
async def search(req: SearchRequest):
    query_emb = chunker.embed(req.query)
    results = storage.search_chunks(query_emb, top_k=req.top_k)
    return [ChunkResult(**r) for r in results]
