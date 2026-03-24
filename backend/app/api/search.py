import logging
from fastapi import APIRouter, HTTPException
from app.models import SearchRequest, ChunkResult
from app.deps import storage, chunker

router = APIRouter(prefix="/api", tags=["search"])
logger = logging.getLogger(__name__)


@router.post("/search", response_model=list[ChunkResult])
async def search(req: SearchRequest):
    if not req.query.strip():
        raise HTTPException(400, "Query must not be empty")
    try:
        query_emb = chunker.embed(req.query)
        results = storage.search_chunks(query_emb, top_k=req.top_k)
        return [ChunkResult(**r) for r in results]
    except HTTPException:
        raise
    except Exception:
        logger.exception("Failed to search for query: %s", req.query)
        raise HTTPException(500, "Search failed")
