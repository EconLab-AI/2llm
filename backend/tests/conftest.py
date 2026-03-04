import pytest
from app.services.storage import Storage


@pytest.fixture(scope="session", autouse=True)
def init_test_db():
    """Initialize the default database before any tests run."""
    Storage().init_db()
