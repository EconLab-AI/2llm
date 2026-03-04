import pytest
from app.services.converter import Converter


@pytest.fixture
def converter():
    return Converter()


def test_convert_local_file(converter, tmp_path):
    """Convert a plain text file to markdown."""
    f = tmp_path / "test.txt"
    f.write_text("Hello World\nThis is a test file.")
    result = converter.convert_file(str(f))
    assert result["markdown"]
    assert result["title"]
    assert result["source_type"] == "file"


def test_convert_local_file_with_heading(converter, tmp_path):
    """Title is extracted from first markdown heading when present."""
    f = tmp_path / "doc.md"
    f.write_text("# My Document\n\nSome content here.")
    result = converter.convert_file(str(f))
    assert result["title"] == "My Document"
    assert result["source_type"] == "file"
    assert result["source"] == "doc.md"


def test_convert_local_file_no_heading_uses_stem(converter, tmp_path):
    """Falls back to filename stem when no heading found."""
    f = tmp_path / "my_report.txt"
    f.write_text("No heading in this file.")
    result = converter.convert_file(str(f))
    assert result["title"] == "my_report"
    assert result["source"] == "my_report.txt"


@pytest.mark.asyncio
async def test_convert_url(converter):
    """Convert a simple URL to markdown."""
    result = await converter.convert_url("https://example.com")
    assert result["markdown"]
    assert (
        "Example Domain" in result["markdown"]
        or "example" in result["markdown"].lower()
    )
    assert result["source_type"] == "url"
    assert result["source"] == "https://example.com"


@pytest.mark.asyncio
async def test_convert_url_returns_string_markdown(converter):
    """markdown field must be a plain str, not a special object."""
    result = await converter.convert_url("https://example.com")
    assert isinstance(result["markdown"], str)
