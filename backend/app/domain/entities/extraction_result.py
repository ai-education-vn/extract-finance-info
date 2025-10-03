from dataclasses import dataclass
from datetime import datetime
from typing import Dict, Any, List

@dataclass
class ExtractionResult:
    document_id: str
    extracted_data: Dict[str, Any]
    camel_ratios: Dict[str, float]
    metadata: Dict[str, Any]
    processing_time: float
    created_at: datetime
    
    @classmethod
    def create(
        cls,
        document_id: str,
        extracted_data: Dict[str, Any],
        camel_ratios: Dict[str, float],
        processing_time: float
    ) -> "ExtractionResult":
        return cls(
            document_id=document_id,
            extracted_data=extracted_data,
            camel_ratios=camel_ratios,
            metadata=extracted_data.get("metadata", {}),
            processing_time=processing_time,
            created_at=datetime.utcnow()
        )