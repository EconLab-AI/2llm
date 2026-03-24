import logging
from fastapi import APIRouter, HTTPException
from app.deps import storage

router = APIRouter(prefix="/api/documents", tags=["documents"])
logger = logging.getLogger(__name__)


@router.get("")
async def list_documents():
    try:
        return storage.list_documents()
    except Exception:
        logger.exception("Failed to list documents")
        raise HTTPException(500, "Failed to list documents")


@router.get("/{doc_id}")
async def get_document(doc_id: str):
    doc = storage.get_document(doc_id)
    if not doc:
        raise HTTPException(404, "Document not found")
    return doc


@router.get("/{doc_id}/chunks")
async def get_chunks(doc_id: str):
    try:
        return storage.get_chunks_for_document(doc_id)
    except Exception:
        logger.exception("Failed to get chunks for document %s", doc_id)
        raise HTTPException(500, "Failed to get chunks")


@router.delete("/{doc_id}")
async def delete_document(doc_id: str):
    doc = storage.get_document(doc_id)
    if not doc:
        raise HTTPException(404, "Document not found")
    storage.delete_document(doc_id)
    return {"message": "Deleted"}
