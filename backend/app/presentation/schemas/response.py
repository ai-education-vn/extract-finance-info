from pydantic import BaseModel
from typing import Generic, TypeVar, Optional

T = TypeVar('T')

class StandardResponse(BaseModel, Generic[T]):
    success: bool
    message: Optional[str] = None
    data: Optional[T] = None
    error: Optional[str] = None