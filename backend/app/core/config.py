from pydantic_settings import BaseSettings
from typing import Optional
import os

class Settings(BaseSettings):
    # API Settings
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "Finance Document Extraction API"
    
    # Database Settings
    DATABASE_URL: str

    # Google Cloud Settings
    GOOGLE_CLOUD_PROJECT_ID: str 
    GOOGLE_CLOUD_LOCATION: str 
    DOCUMENT_AI_PROCESSOR_ID: str
    
    # Gemini API
    GEMINI_API_KEY: str
    GOOGLE_APPLICATION_CREDENTIALS: str
    PYTHONUNBUFFERED: int = 1
    
    # File Storage
    UPLOAD_DIR: str = "uploads"
    PROCESSED_DIR: str = "processed"
    MAX_FILE_SIZE: int = 20 * 1024 * 1024  # 20MB
    
    # Processing Settings
    MAX_PAGES_PER_REQUEST: int = 15
    API_DELAY: float = 2.0
    MAX_WORKERS: int = 4

    ALLOW_ORIGINS: str

    @property
    def allow_origins_list(self):
        return [origin.strip() for origin in self.ALLOW_ORIGINS.split(",") if origin.strip()]
    
    class Config:
        env_file = ".env"

settings = Settings()