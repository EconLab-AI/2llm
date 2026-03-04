import os
import tempfile
import shutil
from pathlib import Path
from fastapi import APIRouter, UploadFile, File
from app.models import ConvertUrlRequest, ConvertResponse
from app.services.converter import Converter
from app.services.chunker import Chunker
from app.services.storage import Storage

router = APIRouter(prefix="/api/convert", tags=["convert"])
converter = Converter()
chunker = Chunker()
storage = Storage()

@router.post("/url", response_model=ConvertResponse)
async def convert_url(req: ConvertUrlRequest):
    result = await converter.convert_url(req.url)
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
    return ConvertResponse(
        document_id=doc_id, title=result["title"],
        chunk_count=len(chunks), message="Converted and stored",
    )

@router.post("/file", response_model=ConvertResponse)
async def convert_file(file: UploadFile = File(...)):
    original_filename = file.filename or "unknown"
    with tempfile.NamedTemporaryFile(delete=False, suffix=f"_{original_filename}") as tmp:
        shutil.copyfileobj(file.file, tmp)
        tmp_path = tmp.name
    result = converter.convert_file(tmp_path)
    # If the converter derived the title from the temp path stem, override with original filename stem
    title = result["title"]
    if title and title.startswith("tmp") and "_" in title:
        title = Path(original_filename).stem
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
    os.unlink(tmp_path)
    return ConvertResponse(
        document_id=doc_id, title=title,
        chunk_count=len(chunks), message="Converted and stored",
    )
