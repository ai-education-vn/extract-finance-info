from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from enum import Enum

class WebSocketMessageType(str, Enum):
    PROGRESS = "progress"
    ERROR = "error"
    COMPLETE = "complete"
    STATUS = "status"
    HEARTBEAT = "heartbeat"

class ProgressData(BaseModel):
    current: int
    total: int
    percentage: float
    message: str
    stage: str
    analysis_types: Optional[List[str]] = None
    processing_time: Optional[float] = None

class CompletionData(BaseModel):
    status: str = "completed"
    result_summary: Dict[str, Any]
    download_ready: bool = True
    analysis_types: List[str]

class WebSocketResponse(BaseModel):
    type: WebSocketMessageType
    data: Dict[str, Any]
    document_id: Optional[str] = None
    correlation_id: str
    timestamp: float