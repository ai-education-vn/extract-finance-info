import os
from typing import List
from ...domain.entities.document import Document, DocumentStatus
from ...domain.repositories.document_repository import DocumentRepository
from ...infrastructure.external.google_document_ai import GoogleDocumentAIService

class ProcessDocumentUseCase:
    def __init__(self, repository: DocumentRepository, document_ai_service: GoogleDocumentAIService):
        self.repository = repository
        self.document_ai_service = document_ai_service
    
    async def execute(self, document_id: str) -> List[str]:
        """Process document with Document AI and return list of processed file paths"""
        
        # Get document
        document = await self.repository.get_by_id(document_id)
        if not document:
            raise ValueError(f"Document {document_id} not found")
        
        if document.status != DocumentStatus.UPLOADED:
            raise ValueError(f"Document {document_id} is not in uploaded status")
        
        try:
            # Update status to processing
            await self.repository.update_status(document_id, DocumentStatus.PROCESSING.value)
            
            # Process document in chunks
            processed_files = await self.document_ai_service.process_document_in_chunks(
                file_path=document.file_path,
                total_pages=document.total_pages
            )
            
            # Update document with processed files
            document.processed_files = processed_files
            document.status = DocumentStatus.PROCESSED
            await self.repository.save(document)
            
            return processed_files
            
        except Exception as e:
            # Update status to failed
            document.status = DocumentStatus.FAILED
            document.error_message = str(e)
            await self.repository.save(document)
            raise