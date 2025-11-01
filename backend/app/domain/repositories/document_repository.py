from abc import ABC, abstractmethod
from typing import Optional, List
from ..entities.document import Document
from ..entities.extraction_result import ExtractionResult

class DocumentRepository(ABC):
    @abstractmethod
    async def save(self, document: Document) -> Document:
        pass
    
    @abstractmethod
    async def get_by_id(self, document_id: str) -> Optional[Document]:
        pass
    
    @abstractmethod
    async def update_status(self, document_id: str, status: str, progress_data: dict = None) -> None:
        pass
    
    @abstractmethod
    async def save_extraction_result(self, result: ExtractionResult) -> ExtractionResult:
        pass
    
    @abstractmethod
    async def get_extraction_result(self, document_id: str) -> Optional[ExtractionResult]:
        pass
    
    @abstractmethod
    async def get_progress(self, document_id: str) -> Optional[dict]:
        pass

    @abstractmethod
    async def get_all(self, sort_by: str = "created_at", order: str = "desc", organization_filter: Optional[str] = None) -> List[Document]:
        pass
    
    @abstractmethod
    async def get_by_md5(self, md5: str) -> Optional[Document]:
        pass
    
    @abstractmethod
    async def get_ocr_data_for_document(self, document_id: str) -> List[dict]:
        pass

    @abstractmethod
    async def update_organization_name(self, document_id: str, organization_name) -> List[dict]:
        pass

    @abstractmethod
    async def get_all_with_extraction(
        self,
        sort_by: str = "created_at",
        order: str = "desc",
        organization_filter: Optional[str] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[tuple]:
        """Return list of (Document, ExtractionResult|None) with pagination to avoid N+1"""
        pass