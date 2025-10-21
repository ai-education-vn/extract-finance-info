from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional, List, Dict, Any
import hashlib

class DocumentStatus(Enum):
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    PROCESSED = "processed"
    EXTRACTING = "extracting"
    COMPLETED = "completed"
    FAILED = "failed"

@dataclass
class Document:
    id: str  # MD5 hash
    filename: str
    file_path: str
    mime_type: str
    file_size: int
    status: DocumentStatus
    created_at: datetime
    updated_at: datetime
    total_pages: Optional[int] = None
    processed_files: Optional[List[str]] = None
    error_message: Optional[str] = None
    md5: Optional[str] = None  # Same as id, kept for backward compatibility
    organization_name: Optional[str] = None
    
    @classmethod
    def create(cls, filename: str, file_path: str, mime_type: str, file_size: int, md5: str) -> "Document":
        now = datetime.utcnow()
        return cls(
            id=md5,  # Use MD5 as primary ID
            filename=filename,
            file_path=file_path,
            mime_type=mime_type,
            file_size=file_size,
            status=DocumentStatus.UPLOADED,
            created_at=now,
            updated_at=now,
            md5=md5
        )
    
    @classmethod
    def calculate_md5(cls, file_path: str) -> str:
        """Calculate MD5 hash of file"""
        hash_md5 = hashlib.md5()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()