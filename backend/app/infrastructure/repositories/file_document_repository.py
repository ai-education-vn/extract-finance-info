import json
import os
from typing import Optional, List
from datetime import datetime
from datetime import timezone
from zoneinfo import ZoneInfo
from ...domain.repositories.document_repository import DocumentRepository
from ...domain.entities.document import Document, DocumentStatus
from ...domain.entities.extraction_result import ExtractionResult
from ...core.config import settings
from ..websocket.connection_manager import manager
import hashlib

class FileDocumentRepository(DocumentRepository):
    def __init__(self):
        # remove global index files - only per-document storage
        os.makedirs(settings.PROCESSED_DIR, exist_ok=True)
    
    def _to_vn_iso(self, dt: datetime) -> str:
        """Convert a datetime (naive assumed UTC) to Asia/Ho_Chi_Minh ISO string."""
        # Support environments without tzdata (Windows). Try ZoneInfo, else fallback to fixed UTC+7.
        try:
            tz = ZoneInfo("Asia/Ho_Chi_Minh")
        except Exception:
            from datetime import timedelta
            tz = timezone(timedelta(hours=7))

        if dt is None:
            now = datetime.utcnow().replace(tzinfo=timezone.utc)
            return now.astimezone(tz).isoformat()
        # if naive, assume UTC
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(tz).isoformat()
    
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
            "created_at": self._to_vn_iso(document.created_at),
            "updated_at": self._to_vn_iso(document.updated_at),
            "total_pages": document.total_pages,
            "processed_files": document.processed_files,
            "error_message": document.error_message,
            "md5": document.md5  # Lưu md5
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
            error_message=data.get("error_message"),
            md5=data.get("md5")  # Đọc md5
        )

    async def get_by_md5(self, md5: str) -> Optional[Document]:
        """Tìm document theo MD5 hash"""
        try:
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
                    if data.get("md5") == md5:
                        return Document(
                            id=data["id"],
                            filename=data.get("filename", ""),
                            file_path=data.get("file_path", ""),
                            mime_type=data.get("mime_type", "application/pdf"),
                            file_size=data.get("file_size", 0),
                            status=DocumentStatus(data.get("status", DocumentStatus.UPLOADED.value)),
                            created_at=datetime.fromisoformat(data["created_at"]),
                            updated_at=datetime.fromisoformat(data["updated_at"]),
                            total_pages=data.get("total_pages"),
                            processed_files=data.get("processed_files"),
                            error_message=data.get("error_message"),
                            md5=data.get("md5")
                        )
                except Exception:
                    continue
        except FileNotFoundError:
            return None
        return None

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
            "created_at": self._to_vn_iso(result.created_at)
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
            # store updated_at in UTC+7
            "updated_at": self._to_vn_iso(datetime.utcnow())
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
                            # parse ISO stored in UTC+7 -> datetime with tzinfo
                            created_at=datetime.fromisoformat(data.get("created_at")),
                            updated_at=datetime.fromisoformat(data.get("updated_at")),
                            total_pages=data.get("total_pages"),
                            processed_files=data.get("processed_files"),
                            error_message=data.get("error_message"),
                            md5=data.get("md5")  # Thêm md5
                        )
                    )
                except Exception as e:
                    print(f"Skipping invalid document file {doc_file}: {e}")
                    continue
        except FileNotFoundError:
            # PROCESSED_DIR may not exist yet
            return []
        # sort newest first by created_at (documents have timezone-aware created_at)
        try:
            docs.sort(key=lambda d: d.created_at, reverse=True)
        except Exception:
            pass
        return docs
    
    async def has_extraction_result(self, document_id: str) -> bool:
        """Check if extraction result exists for document"""
        result_file = self._get_result_file(document_id)
        return os.path.exists(result_file)