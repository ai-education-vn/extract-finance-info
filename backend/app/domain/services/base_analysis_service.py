from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional, Callable, Awaitable
from google.genai import types

class BaseFinancialAnalysisService(ABC):
    """Base class cho tất cả financial analysis services"""
    
    @abstractmethod
    def get_system_prompt(self) -> str:
        """Return system prompt specific cho service này"""
        pass
    
    @abstractmethod
    def build_extraction_prompt(self, data_text: str, **kwargs) -> str:
        """Build extraction prompt với context cụ thể"""
        pass
    
    @abstractmethod
    def get_response_schema(self) -> types.Schema:
        """Return response schema cho extraction"""
        pass
    
    @abstractmethod
    def calculate_ratios(self, extracted_data: Dict[str, Any]) -> Dict[str, float]:
        """Calculate ratios from extracted data"""
        pass
    
    @abstractmethod
    def validate_extracted_data(self, data: Dict[str, Any]) -> bool:
        """Validate extracted data"""
        pass
    
    def preprocess_text(self, text: str) -> str:
        """Common text preprocessing - có thể override"""
        import re
        # Basic cleaning
        text = re.sub(r'\s+', ' ', text)
        text = re.sub(r'(\d{1,3}(?:\.\d{3})+)', lambda m: m.group(1).replace('.', ''), text)
        return text