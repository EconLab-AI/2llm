from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    db_path: str = "data.db"
    cors_origins: list[str] = ["http://localhost:5173"]
    max_upload_mb: int = 50
    log_level: str = "INFO"

    model_config = {"env_prefix": "MARKITDOWN_"}


settings = Settings()
