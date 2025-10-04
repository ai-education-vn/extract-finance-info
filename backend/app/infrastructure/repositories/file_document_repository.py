import json
import os
from typing import Optional, List
from datetime import datetime
from ...domain.repositories.document_repository import DocumentRepository
from ...domain.entities.document import Document, DocumentStatus
from ...domain.entities.extraction_result import ExtractionResult
from ...core.config import settings
from ..websocket.connection_manager import manager

class FileDocumentRepository(DocumentRepository):
    def __init__(self):
        # remove global index files - only per-document storage
        os.makedirs(settings.PROCESSED_DIR, exist_ok=True)
    
    def _get_document_dir(self, document_id: str) -> str:
        return os.path.join(settings.PROCESSED_DIR, document_id)
    
    def _get_document_file(self, document_id: str) -> str:
        return os.path.join(self._get_document_dir(document_id), "document.json")
    
    def _get_progress_file(self, document_id: str) -> str:
        return os.path.join(self._get_document_dir(document_id), "progress.json")
    
    def _get_result_file(self, document_id: str) -> str:
        return os.path.join(self._get_document_dir(document_id), "extraction_result.json")
    
    async def save(self, document: Document) -> Document:
        """Save per-document file only (single source of truth)."""
        document_dir = self._get_document_dir(document.id)
        os.makedirs(document_dir, exist_ok=True)
        data = {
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
        with open(self._get_document_file(document.id), "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return document
    
    async def get_by_id(self, document_id: str) -> Optional[Document]:
        doc_file = self._get_document_file(document_id)
        if not os.path.exists(doc_file):
            return None
        with open(doc_file, "r", encoding="utf-8") as f:
            data = json.load(f)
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
    
    async def update_status(self, document_id: str, status: str, progress_data: dict = None) -> None:
        doc_file = self._get_document_file(document_id)
        if not os.path.exists(doc_file):
            # nothing to update
            return
        with open(doc_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        data["status"] = status
        data["updated_at"] = datetime.utcnow().isoformat()
        # if progress_data present, store under progress.json (keeps document.json lean)
        with open(doc_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        if progress_data:
            await self._save_progress(document_id, status, progress_data)
        # push websocket update (best-effort)
        try:
            await manager.send_progress_update(document_id, status, progress_data)
        except Exception as e:
            print(f"WebSocket update failed: {e}")
    
    async def save_extraction_result(self, result: ExtractionResult) -> ExtractionResult:
        document_dir = self._get_document_dir(result.document_id)
        os.makedirs(document_dir, exist_ok=True)
        result_data = {
            "document_id": result.document_id,
            "extracted_data": result.extracted_data,
            "camel_ratios": result.camel_ratios,
            "metadata": result.metadata,
            "processing_time": result.processing_time,
            "created_at": result.created_at.isoformat()
        }
        with open(self._get_result_file(result.document_id), "w", encoding="utf-8") as f:
            json.dump(result_data, f, indent=2, ensure_ascii=False)
        return result
    
    async def get_extraction_result(self, document_id: str) -> Optional[ExtractionResult]:
        result_file = self._get_result_file(document_id)
        if not os.path.exists(result_file):
            return None
        with open(result_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        return ExtractionResult(
            document_id=data["document_id"],
            extracted_data=data["extracted_data"],
            camel_ratios=data.get("camel_ratios", {}),
            metadata=data.get("metadata", {}),
            processing_time=data.get("processing_time", 0.0),
            created_at=datetime.fromisoformat(data["created_at"])
        )
    
    async def _save_progress(self, document_id: str, status: str, progress_data: dict):
        progress_file = self._get_progress_file(document_id)
        os.makedirs(os.path.dirname(progress_file), exist_ok=True)
        payload = {
            "status": status,
            "progress_data": progress_data,
            "updated_at": datetime.utcnow().isoformat()
        }
        with open(progress_file, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, ensure_ascii=False)
    
    async def get_progress(self, document_id: str) -> Optional[dict]:
        progress_file = self._get_progress_file(document_id)
        if not os.path.exists(progress_file):
            return None
        with open(progress_file, "r", encoding="utf-8") as f:
            return json.load(f)
    
    async def get_all(self) -> List[Document]:
        docs: List[Document] = []
        try:
            # iterate directories under PROCESSED_DIR
            for entry in os.listdir(settings.PROCESSED_DIR):
                doc_dir = os.path.join(settings.PROCESSED_DIR, entry)
                if not os.path.isdir(doc_dir):
                    continue
                doc_file = os.path.join(doc_dir, "document.json")
                if not os.path.exists(doc_file):
                    continue
                try:
                    with open(doc_file, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    docs.append(
                        Document(
                            id=data["id"],
                            filename=data.get("filename", ""),
                            file_path=data.get("file_path", ""),
                            mime_type=data.get("mime_type", "application/pdf"),
                            file_size=data.get("file_size", 0),
                            status=DocumentStatus(data.get("status", DocumentStatus.UPLOADED.value)),
                            created_at=datetime.fromisoformat(data.get("created_at")),
                            updated_at=datetime.fromisoformat(data.get("updated_at")),
                            total_pages=data.get("total_pages"),
                            processed_files=data.get("processed_files"),
                            error_message=data.get("error_message")
                        )
                    )
                except Exception as e:
                    print(f"Skipping invalid document file {doc_file}: {e}")
                    continue
        except FileNotFoundError:
            # PROCESSED_DIR may not exist yet
            return []
        return docs