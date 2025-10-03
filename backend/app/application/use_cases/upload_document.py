import os
import shutil
from typing import Tuple
from fastapi import UploadFile
from pypdf import PdfReader
from ...domain.entities.document import Document
from ...domain.repositories.document_repository import DocumentRepository
from ...core.config import settings

class UploadDocumentUseCase:
    def __init__(self, repository: DocumentRepository):
        self.repository = repository
    
    async def execute(self, file: UploadFile) -> Tuple[Document, int]:
        """Upload document and return document entity with total pages"""
        
        # Validate file
        if file.size > settings.MAX_FILE_SIZE:
            raise ValueError(f"File size exceeds limit of {settings.MAX_FILE_SIZE} bytes")
        
        if not file.content_type.startswith('application/pdf'):
            raise ValueError("Only PDF files are supported")
        
        # Create directories
        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
        
        # Create document entity
        document = Document.create(
            filename=file.filename,
            file_path="",  # Will be set after saving
            mime_type=file.content_type,
            file_size=file.size
        )
        
        # Save file
        file_path = os.path.join(settings.UPLOAD_DIR, f"{document.id}_{file.filename}")
        document.file_path = file_path
        
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Count pages
        try:
            reader = PdfReader(file_path)
            total_pages = len(reader.pages)
            document.total_pages = total_pages
        except Exception as e:
            raise ValueError(f"Error reading PDF: {str(e)}")
        
        # Save to repository
        saved_document = await self.repository.save(document)
        
        return saved_document, total_pages