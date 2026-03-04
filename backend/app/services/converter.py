import asyncio
from pathlib import Path

from markitdown import MarkItDown
from crawl4ai import AsyncWebCrawler


class Converter:
    def __init__(self):
        self._md = MarkItDown()

    def convert_file(self, file_path: str) -> dict:
        result = self._md.convert(file_path)
        # result.markdown is the canonical field; text_content is a deprecated alias
        markdown = result.markdown or ""
        title = Path(file_path).stem
        # Try to extract title from first markdown heading
        for line in markdown.split("\n"):
            if line.startswith("# "):
                title = line[2:].strip()
                break
        return {
            "markdown": markdown,
            "title": title,
            "source": Path(file_path).name,
            "source_type": "file",
        }

    async def convert_url(self, url: str) -> dict:
        async with AsyncWebCrawler() as crawler:
            result = await crawler.arun(url=url)
        # result.markdown is a StringCompatibleMarkdown that behaves as a string
        markdown = str(result.markdown) if result.markdown is not None else ""
        title = url
        for line in markdown.split("\n"):
            if line.startswith("# "):
                title = line[2:].strip()
                break
        return {
            "markdown": markdown,
            "title": title,
            "source": url,
            "source_type": "url",
        }
