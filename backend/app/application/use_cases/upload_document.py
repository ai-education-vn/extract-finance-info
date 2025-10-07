import os
import shutil
import hashlib
from typing import Tuple
from fastapi import UploadFile
from pypdf import PdfReader
from ...domain.entities.document import Document
from ...domain.repositories.document_repository import DocumentRepository
from ...core.config import settings

class UploadDocumentUseCase:
    def __init__(self, repository: DocumentRepository):
        self.repository = repository
    
    def _calculate_md5(self, file_path: str) -> str:
        """Calculate MD5 hash of file"""
        hash_md5 = hashlib.md5()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    
    async def execute(self, file: UploadFile) -> Tuple[Document, int]:
        """Upload document and return document entity with total pages"""
        
        # Validate file
        if file.size > settings.MAX_FILE_SIZE:
            raise ValueError(f"File size exceeds limit of {settings.MAX_FILE_SIZE} byte (20 MB)")
        
        if not file.content_type.startswith('application/pdf'):
            raise ValueError("Only PDF files are supported")
        
        # Create directories
        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
        
        # Save file temporarily to calculate MD5
        temp_file_path = os.path.join(settings.UPLOAD_DIR, f"temp_{file.filename}")
        with open(temp_file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Calculate MD5
        file_md5 = self._calculate_md5(temp_file_path)
        
        # Check if document with same MD5 already exists
        existing_document = await self.repository.get_by_md5(file_md5)
        if existing_document:
            # Remove temp file and return existing document
            os.remove(temp_file_path)
            return existing_document, existing_document.total_pages or 0
        
        # Create new document entity
        document = Document.create(
            filename=file.filename,
            file_path="",  # Will be set after saving
            mime_type=file.content_type,
            file_size=file.size,
            md5=file_md5
        )
        
        # Move temp file to final location
        final_file_path = os.path.join(settings.UPLOAD_DIR, f"{document.id}_{file.filename}")
        shutil.move(temp_file_path, final_file_path)
        document.file_path = final_file_path
        
        # Count pages
        try:
            reader = PdfReader(final_file_path)
            total_pages = len(reader.pages)
            document.total_pages = total_pages
        except Exception as e:
            raise ValueError(f"Error reading PDF: {str(e)}")
        
        # Save to repository
        saved_document = await self.repository.save(document)
        
        return saved_document, total_pages