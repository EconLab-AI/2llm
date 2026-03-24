from app.config import settings
from app.services.storage import Storage
from app.services.chunker import Chunker
from app.services.converter import Converter

storage = Storage(db_path=settings.db_path)
chunker = Chunker()
converter = Converter()
