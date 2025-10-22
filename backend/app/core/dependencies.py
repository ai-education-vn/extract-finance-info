from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from ..infrastructure.repositories.file_document_repository import FileDocumentRepository
from ..infrastructure.repositories.document_repository import DocumentRepository as PgDocumentRepository
from ..infrastructure.external.google_document_ai import GoogleDocumentAIService
from ..infrastructure.external.gemini_client import GeminiExtractionService
from ..infrastructure.external.ai_clients.gemini_client import GeminiAIClient
from ..domain.services.financial_data_extractor import FinancialDataExtractor
from ..domain.services.unified_financial_analysis_service import UnifiedFinancialAnalysisService
from ..infrastructure.database.connection import get_async_db
from ..application.use_cases.upload_document import UploadDocumentUseCase
from ..application.use_cases.process_document import ProcessDocumentUseCase
from ..application.use_cases.extract_camel_data import ExtractCamelDataUseCase
from ..application.use_cases.extract_financial_data import ExtractFinancialDataUseCase
from ..application.use_cases.recalculate_credit_rating_use_case import RecalculateCreditRatingUseCase
from ..application.use_cases.recalculate_ratios import RecalculateRatiosUseCase
from ..domain.services.camel_analysis_service import CAMELAnalysisService
from ..domain.services.basel_ii_analysis_service import BaselIIAnalysisService
from ..domain.repositories.document_repository import DocumentRepository
from .config import settings
import os

def get_document_repository(session: AsyncSession = Depends(get_async_db)) -> DocumentRepository:
    """Get document repository - use DB if available, fallback to file system"""
    if hasattr(settings, 'DATABASE_URL') and settings.DATABASE_URL:
        return PgDocumentRepository(session)
    else:
        return FileDocumentRepository()

def get_document_ai_service() -> GoogleDocumentAIService:
    return GoogleDocumentAIService()

def get_gemini_service() -> GeminiExtractionService:
    return GeminiExtractionService()

def get_ai_client() -> GeminiAIClient:
    return GeminiAIClient()

def get_financial_extractor(
    ai_client: GeminiAIClient = Depends(get_ai_client)
) -> FinancialDataExtractor:
    return FinancialDataExtractor(ai_client)

def get_upload_use_case(
    repository: DocumentRepository = Depends(get_document_repository)
) -> UploadDocumentUseCase:
    return UploadDocumentUseCase(repository)

def get_process_use_case(
    repository: DocumentRepository = Depends(get_document_repository),
    document_ai_service: GoogleDocumentAIService = Depends(get_document_ai_service)
) -> ProcessDocumentUseCase:
    return ProcessDocumentUseCase(repository, document_ai_service)

# LEGACY - for backward compatibility
# def get_extract_use_case(
#     repository: DocumentRepository = Depends(get_document_repository),
#     gemini_service: GeminiExtractionService = Depends(get_gemini_service)
# ) -> ExtractCamelDataUseCase:
#     return ExtractCamelDataUseCase(repository, gemini_service)

async def get_unified_financial_service() -> UnifiedFinancialAnalysisService:
    return UnifiedFinancialAnalysisService()
# NEW - for enhanced financial extraction
def get_extract_financial_use_case(
    repository: DocumentRepository = Depends(get_document_repository),
    financial_extractor: FinancialDataExtractor = Depends(get_financial_extractor)
) -> ExtractFinancialDataUseCase:
    return ExtractFinancialDataUseCase(repository, financial_extractor)

def get_extract_use_case(
    repository: DocumentRepository = Depends(get_document_repository),
) -> ExtractFinancialDataUseCase:
    ai_client = GeminiAIClient()
    financial_extractor = FinancialDataExtractor(ai_client)
    return ExtractFinancialDataUseCase(repository, financial_extractor)

def get_camel_analysis_service() -> CAMELAnalysisService:
    return CAMELAnalysisService()

def get_basel_analysis_service() -> BaselIIAnalysisService:
    return BaselIIAnalysisService()

def get_recalculate_use_case(
    repository: DocumentRepository = Depends(get_document_repository),
    camel_service: CAMELAnalysisService = Depends(get_camel_analysis_service),
    basel_service: BaselIIAnalysisService = Depends(get_basel_analysis_service)
) -> RecalculateRatiosUseCase:
    return RecalculateRatiosUseCase(repository, camel_service, basel_service)

async def get_recalculate_credit_rating_use_case(
    repository: DocumentRepository = Depends(get_document_repository)
) -> RecalculateCreditRatingUseCase:
    return RecalculateCreditRatingUseCase(repository)