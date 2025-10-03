from pydantic import BaseModel
from typing import Generic, TypeVar, Optional, Dict, Any
from enum import Enum

T = TypeVar('T')

class ProcessingStatus(str, Enum):
    UPLOADED = "uploaded"
    PROCESSING = "processing" 
    PROCESSED = "processed"
    EXTRACTING = "extracting"
    COMPLETED = "completed"
    FAILED = "failed"

class ProgressInfo(BaseModel):
    current_step: str
    progress_percentage: Optional[int] = None
    estimated_time_remaining: Optional[int] = None
    processed_pages: Optional[int] = None
    total_pages: Optional[int] = None

class APIResponse(BaseModel, Generic[T]):
    data: T
    message: Optional[str] = None
    progress: Optional[ProgressInfo] = None

class ErrorResponse(BaseModel):
    detail: str
    error_code: Optional[str] = None
    timestamp: str

class StandardResponse(BaseModel, Generic[T]):
    success: bool
    message: Optional[str] = None
    data: Optional[T] = None
    error: Optional[str] = None