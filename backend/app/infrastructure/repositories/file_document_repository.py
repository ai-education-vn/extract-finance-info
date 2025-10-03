import json
import os
from typing import Optional, List
from datetime import datetime
from ...domain.repositories.document_repository import DocumentRepository
from ...domain.entities.document import Document, DocumentStatus
from ...domain.entities.extraction_result import ExtractionResult
from ...core.config import settings

class FileDocumentRepository(DocumentRepository):
    def __init__(self):
        self.documents_file = os.path.join(settings.PROCESSED_DIR, "documents.json")
        self.results_file = os.path.join(settings.PROCESSED_DIR, "extraction_results.json")
        os.makedirs(settings.PROCESSED_DIR, exist_ok=True)
        
    async def save(self, document: Document) -> Document:
        documents = self._load_documents()
        documents[document.id] = {
            "id": document.id,
            "filename": document.filename,
            "file_path": document.file_path,
            "mime_type": document.mime_type,
            "file_size": document.file_size,
            "status": document.status.value,
            "created_at": document.created_at.isoformat(),
            "updated_at": document.updated_at.isoformat(),
            "total_pages": document.total_pages,
            "processed_files": document.processed_files,
            "error_message": document.error_message
        }
        self._save_documents(documents)
        return document
    
    async def get_by_id(self, document_id: str) -> Optional[Document]:
        documents = self._load_documents()
        data = documents.get(document_id)
        if not data:
            return None
            
        return Document(
            id=data["id"],
            filename=data["filename"],
            file_path=data["file_path"],
            mime_type=data["mime_type"],
            file_size=data["file_size"],
            status=DocumentStatus(data["status"]),
            created_at=datetime.fromisoformat(data["created_at"]),
            updated_at=datetime.fromisoformat(data["updated_at"]),
            total_pages=data.get("total_pages"),
            processed_files=data.get("processed_files"),
            error_message=data.get("error_message")
        )
    
    async def update_status(self, document_id: str, status: str) -> None:
        documents = self._load_documents()
        if document_id in documents:
            documents[document_id]["status"] = status
            documents[document_id]["updated_at"] = datetime.utcnow().isoformat()
            self._save_documents(documents)
    
    async def save_extraction_result(self, result: ExtractionResult) -> ExtractionResult:
        results = self._load_results()
        results[result.document_id] = {
            "document_id": result.document_id,
            "extracted_data": result.extracted_data,
            "camel_ratios": result.camel_ratios,
            "metadata": result.metadata,
            "processing_time": result.processing_time,
            "created_at": result.created_at.isoformat()
        }
        self._save_results(results)
        return result
    
    async def get_extraction_result(self, document_id: str) -> Optional[ExtractionResult]:
        results = self._load_results()
        data = results.get(document_id)
        if not data:
            return None
            
        return ExtractionResult(
            document_id=data["document_id"],
            extracted_data=data["extracted_data"],
            camel_ratios=data["camel_ratios"],
            metadata=data["metadata"],
            processing_time=data["processing_time"],
            created_at=datetime.fromisoformat(data["created_at"])
        )
    
    def _load_documents(self) -> dict:
        if os.path.exists(self.documents_file):
            with open(self.documents_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {}
    
    def _save_documents(self, documents: dict) -> None:
        with open(self.documents_file, 'w', encoding='utf-8') as f:
            json.dump(documents, f, indent=2, ensure_ascii=False)
    
    def _load_results(self) -> dict:
        if os.path.exists(self.results_file):
            with open(self.results_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {}
    
    def _save_results(self, results: dict) -> None:
        with open(self.results_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)