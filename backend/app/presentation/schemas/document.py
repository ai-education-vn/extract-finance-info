from pydantic import BaseModel
from datetime import datetime
from typing import Optional, Dict, Any, List

class DocumentResponse(BaseModel):
    id: str
    filename: str
    status: str
    total_pages: Optional[int] = None
    created_at: datetime
    error_message: Optional[str] = None
    md5: Optional[str] = None
    organization_name: Optional[str] = None
    credit_rating: Optional[str] = None

class ExtractionResponse(BaseModel):
    document_id: str
    status: str
    analysis_types: Optional[List[str]] = None  # NEW
    camel_ratios: Optional[Dict[str, float]] = None
    basel_ii_ratios: Optional[Dict[str, float]] = None  # NEW
    extracted_data: Optional[Dict[str, Any]] = None
    processing_time: Optional[float] = None
    credit_rating: Optional[Dict[str, Any]] = None
    data_quality_scores: Optional[Dict[str, float]] = None  # NEW

class AnalysisTypeRequest(BaseModel):
    """Request schema for specifying analysis types"""
    analysis_types: List[str] = ["camel"]  # Default to CAMEL only
    include_validation: bool = True
    include_quality_scores: bool = True