from pydantic import BaseModel
from datetime import datetime
from typing import Optional, Dict, Any

class DocumentResponse(BaseModel):
    id: str
    filename: str
    status: str
    total_pages: Optional[int] = None
    created_at: datetime
    error_message: Optional[str] = None
    md5: Optional[str] = None  # Thêm md5

class ExtractionResponse(BaseModel):
    document_id: str
    status: str
    camel_ratios: Optional[Dict[str, float]] = None
    extracted_data: Optional[Dict[str, Any]] = None
    processing_time: Optional[float] = None