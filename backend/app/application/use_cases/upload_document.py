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
            raise ValueError(f"File size exceeds limit of {settings.MAX_FILE_SIZE} byte (20 MB)")
        
        if not file.content_type.startswith('application/pdf'):
            raise ValueError("Only PDF files are supported")
        
        # Create directories
        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
        
        # Save file temporarily to calculate MD5
        temp_file_path = os.path.join(settings.UPLOAD_DIR, f"temp_{file.filename}")
        with open(temp_file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Calculate MD5 - this will be the document ID
        file_md5 = Document.calculate_md5(temp_file_path)
        
        # Check if document with same MD5 already exists
        existing_document = await self.repository.get_by_md5(file_md5)
        if existing_document:
            # Remove temp file and return existing document
            os.remove(temp_file_path)
            return existing_document, existing_document.total_pages or 0
        
        # Create final file path using MD5 as filename
        final_file_path = os.path.join(settings.UPLOAD_DIR, f"{file_md5}_{file.filename}")
        shutil.move(temp_file_path, final_file_path)
        
        # Count pages
        try:
            reader = PdfReader(final_file_path)
            total_pages = len(reader.pages)
        except Exception as e:
            os.remove(final_file_path)
            raise ValueError(f"Error reading PDF: {str(e)}")
        
        # Create document entity with MD5 as ID
        document = Document.create(
            filename=file.filename,
            file_path=final_file_path,
            mime_type=file.content_type,
            file_size=file.size,
            md5=file_md5
        )
        document.total_pages = total_pages
        
        # Save to repository
        saved_document = await self.repository.save(document)
        
        return saved_document, total_pages