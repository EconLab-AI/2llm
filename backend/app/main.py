import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import convert, search, documents
from app.config import settings
from app.deps import storage


@asynccontextmanager
async def lifespan(app: FastAPI):
    logging.basicConfig(level=getattr(logging, settings.log_level))
    storage.init_db()
    try:
        yield
    finally:
        storage.close()


app = FastAPI(title="MarkItDown Pro", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(convert.router)
app.include_router(search.router)
app.include_router(documents.router)


@app.get("/api/health")
async def health():
    return {"status": "ok"}
