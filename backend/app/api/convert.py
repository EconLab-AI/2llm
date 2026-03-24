import logging
import os
import tempfile
import shutil
from pathlib import Path
from fastapi import APIRouter, HTTPException, UploadFile, File
from app.models import ConvertUrlRequest, ConvertResponse
from app.deps import storage, chunker, converter
from app.config import settings

router = APIRouter(prefix="/api/convert", tags=["convert"])
logger = logging.getLogger(__name__)


@router.post("/url", response_model=ConvertResponse)
async def convert_url(req: ConvertUrlRequest):
    try:
        result = await converter.convert_url(str(req.url))
        doc_id = storage.insert_document(
            source_type=result["source_type"],
            source=result["source"],
            title=result["title"],
            full_markdown=result["markdown"],
        )
        chunks = chunker.split_text(result["markdown"])
        texts = [c["content"] for c in chunks]
        embeddings = chunker.embed_batch(texts)
        for chunk, emb in zip(chunks, embeddings):
            storage.insert_chunk(doc_id, chunk["content"], chunk["index"], chunk["token_count"], emb)
        logger.info("Converted url: %s (%d chunks)", result["source"], len(chunks))
        return ConvertResponse(
            document_id=doc_id, title=result["title"],
            chunk_count=len(chunks), message="Converted and stored",
        )
    except HTTPException:
        raise
    except Exception:
        logger.exception("Failed to convert URL %s", req.url)
        raise HTTPException(500, "Conversion failed")


@router.post("/file", response_model=ConvertResponse)
async def convert_file(file: UploadFile = File(...)):
    if file.size and file.size > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(413, "File too large")
    original_filename = file.filename or "unknown"
    with tempfile.NamedTemporaryFile(delete=False, suffix=f"_{original_filename}") as tmp:
        shutil.copyfileobj(file.file, tmp)
        tmp_path = tmp.name
    try:
        result = converter.convert_file(tmp_path)
        # Default to original filename stem; override only if converter found a real title
        title = Path(original_filename).stem
        converter_title = result.get("title", "")
        if converter_title and converter_title != Path(tmp_path).stem:
            title = converter_title
        doc_id = storage.insert_document(
            source_type=result["source_type"],
            source=original_filename,
            title=title,
            full_markdown=result["markdown"],
        )
        chunks = chunker.split_text(result["markdown"])
        texts = [c["content"] for c in chunks]
        embeddings = chunker.embed_batch(texts)
        for chunk, emb in zip(chunks, embeddings):
            storage.insert_chunk(doc_id, chunk["content"], chunk["index"], chunk["token_count"], emb)
        logger.info("Converted file: %s (%d chunks)", original_filename, len(chunks))
        return ConvertResponse(
            document_id=doc_id, title=title,
            chunk_count=len(chunks), message="Converted and stored",
        )
    except HTTPException:
        raise
    except Exception:
        logger.exception("Failed to convert file %s", original_filename)
        raise HTTPException(500, "Conversion failed")
    finally:
        os.unlink(tmp_path)
