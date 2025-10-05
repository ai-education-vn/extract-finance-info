from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional, List, Dict, Any
import uuid

class DocumentStatus(Enum):
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    PROCESSED = "processed"
    EXTRACTING = "extracting"
    COMPLETED = "completed"
    FAILED = "failed"

@dataclass
class Document:
    id: str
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
    md5: Optional[str] = None  # Thêm field md5
    
    @classmethod
    def create(cls, filename: str, file_path: str, mime_type: str, file_size: int, md5: Optional[str] = None) -> "Document":
        now = datetime.utcnow()
        return cls(
            id=str(uuid.uuid4()),
            filename=filename,
            file_path=file_path,
            mime_type=mime_type,
            file_size=file_size,
            status=DocumentStatus.UPLOADED,
            created_at=now,
            updated_at=now,
            md5=md5
        )