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
            # Update status to processing with initial progress
            await self.repository.update_status(
                document_id, 
                DocumentStatus.PROCESSING.value,
                {
                    "current_step": "Starting document processing",
                    "progress_percentage": 0,
                    "processed_pages": 0,
                    "total_pages": document.total_pages
                }
            )
            
            # Create progress callback
            async def progress_callback(progress_data: dict):
                await self.repository.update_status(
                    document_id,
                    DocumentStatus.PROCESSING.value,
                    progress_data
                )
            
            # ✅ Pass document_id to ensure consistent folder structure
            processed_files = await self.document_ai_service.process_document_in_chunks(
                document_id=document_id,  # ✅ Add this parameter
                file_path=document.file_path,
                total_pages=document.total_pages,
                progress_callback=progress_callback
            )
            
            # Update document with processed files and completed status
            document.processed_files = processed_files
            document.status = DocumentStatus.PROCESSED
            await self.repository.save(document)
            
            # Final progress update
            await self.repository.update_status(
                document_id,
                DocumentStatus.PROCESSED.value,
                {
                    "current_step": "Document processing completed",
                    "progress_percentage": 100,
                    "processed_pages": document.total_pages,
                    "total_pages": document.total_pages,
                    "processed_files_count": len(processed_files)
                }
            )
            
            return processed_files
            
        except Exception as e:
            # Update status to failed
            document.status = DocumentStatus.FAILED
            document.error_message = str(e)
            await self.repository.save(document)
            
            # Send failure update
            await self.repository.update_status(
                document_id,
                DocumentStatus.FAILED.value,
                {
                    "current_step": "Processing failed",
                    "progress_percentage": 0,
                    "error": str(e)
                }
            )
            raise