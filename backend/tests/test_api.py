import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app


@pytest.mark.asyncio
async def test_health():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.get("/api/health")
        assert r.status_code == 200


@pytest.mark.asyncio
async def test_convert_url():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.post("/api/convert/url", json={"url": "https://example.com"})
        assert r.status_code == 200
        data = r.json()
        assert "document_id" in data
        assert data["chunk_count"] > 0


@pytest.mark.asyncio
async def test_list_documents():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.get("/api/documents")
        assert r.status_code == 200
        assert isinstance(r.json(), list)


@pytest.mark.asyncio
async def test_search():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        await client.post("/api/convert/url", json={"url": "https://example.com"})
        r = await client.post("/api/search", json={"query": "example domain", "top_k": 2})
        assert r.status_code == 200
        assert isinstance(r.json(), list)
