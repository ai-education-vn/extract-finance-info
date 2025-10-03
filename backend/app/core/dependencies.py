from fastapi import Depends
from ..infrastructure.repositories.file_document_repository import FileDocumentRepository
from ..infrastructure.external.google_document_ai import GoogleDocumentAIService
from ..infrastructure.external.gemini_client import GeminiExtractionService
from ..application.use_cases.upload_document import UploadDocumentUseCase
from ..application.use_cases.process_document import ProcessDocumentUseCase
from ..application.use_cases.extract_camel_data import ExtractCamelDataUseCase
from ..domain.repositories.document_repository import DocumentRepository

def get_document_repository() -> DocumentRepository:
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