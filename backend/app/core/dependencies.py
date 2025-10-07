from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from ..infrastructure.repositories.file_document_repository import FileDocumentRepository
from ..infrastructure.repositories.document_repository import DocumentRepository as PgDocumentRepository
from ..infrastructure.external.google_document_ai import GoogleDocumentAIService
from ..infrastructure.external.gemini_client import GeminiExtractionService
from ..infrastructure.database.connection import get_async_db
from ..application.use_cases.upload_document import UploadDocumentUseCase
from ..application.use_cases.process_document import ProcessDocumentUseCase
from ..application.use_cases.extract_camel_data import ExtractCamelDataUseCase
from ..domain.repositories.document_repository import DocumentRepository
from .config import settings
import os

def get_document_repository(session: AsyncSession = Depends(get_async_db)) -> DocumentRepository:
    """Get document repository - use DB if available, fallback to file system"""
    # Kiểm tra nếu có DATABASE_URL thì dùng DB, không thì dùng file
    if hasattr(settings, 'DATABASE_URL') and settings.DATABASE_URL:
        return PgDocumentRepository(session)
    else:
        return FileDocumentRepository()

def get_document_ai_service() -> GoogleDocumentAIService:
    return GoogleDocumentAIService()

def get_gemini_service() -> GeminiExtractionService:
    return GeminiExtractionService()

def get_upload_use_case(
    repository: DocumentRepository = Depends(get_document_repository)
) -> UploadDocumentUseCase:
    return UploadDocumentUseCase(repository)

def get_process_use_case(
    repository: DocumentRepository = Depends(get_document_repository),
    document_ai_service: GoogleDocumentAIService = Depends(get_document_ai_service)
) -> ProcessDocumentUseCase:
    return ProcessDocumentUseCase(repository, document_ai_service)

def get_extract_use_case(
    repository: DocumentRepository = Depends(get_document_repository),
    gemini_service: GeminiExtractionService = Depends(get_gemini_service)
) -> ExtractCamelDataUseCase:
    return ExtractCamelDataUseCase(repository, gemini_service)