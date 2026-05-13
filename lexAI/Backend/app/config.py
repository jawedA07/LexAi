from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    DATABASE_URL: str = "mysql+pymysql://root:password@localhost:3306/lexai"
    GROQ_API_KEY: str = ""
    UPLOAD_DIR: str = "uploads"
    CHROMA_DIR: str = "chroma_db"
    MAX_FILE_SIZE_MB: int = 50
    LOG_LEVEL: str = "INFO"

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
