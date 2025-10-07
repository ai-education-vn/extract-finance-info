import os
from typing import List
from ...domain.entities.document import Document, DocumentStatus
from ...domain.repositories.document_repository import DocumentRepository
from ...infrastructure.external.google_document_ai import GoogleDocumentAIService

class ProcessDocumentUseCase:
    def __init__(self, repository: DocumentRepository, document_ai_service: GoogleDocumentAIService):
        self.repository = repository
        self.document_ai_service = document_ai_service
    
    def _normalize_status(self, status) -> DocumentStatus:
        """Normalize any status to DocumentStatus enum"""
        if isinstance(status, DocumentStatus):
            return status
        elif hasattr(status, 'value'):
            try:
                return DocumentStatus(status.value)
            except ValueError:
                return DocumentStatus.UPLOADED
        else:
            try:
                return DocumentStatus(str(status).lower())
            except ValueError:
                return DocumentStatus.UPLOADED
    
    async def execute(self, document_id: str) -> bool:
        """Process document with Document AI and save OCR data to database"""
        
        # Get document
        document = await self.repository.get_by_id(document_id)
        if not document:
            raise ValueError(f"Document {document_id} not found")
        
        # Normalize status and check if it's ready for processing
        current_status = self._normalize_status(document.status)
        
        # Allow processing if status is UPLOADED or FAILED (retry)
        if current_status not in (DocumentStatus.UPLOADED, DocumentStatus.FAILED):
            # If already PROCESSED, check if we have OCR data
            if current_status == DocumentStatus.PROCESSED:
                ocr_data = await self.repository.get_ocr_data_for_document(document_id)
                if ocr_data:
                    print(f"Document {document_id} already processed with {len(ocr_data)} OCR chunks")
                    return True
            elif current_status == DocumentStatus.PROCESSING:
                raise ValueError(f"Document {document_id} is currently being processed")
            else:
                raise ValueError(f"Document {document_id} is not ready for processing. Current status: {current_status.value}")
        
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
            
            # Create progress callback - CAP AT 95% during processing
            async def progress_callback(progress_data: dict):
                # Clamp progress to max 95% during processing phase
                if "progress_percentage" in progress_data:
                    progress_data["progress_percentage"] = min(progress_data["progress_percentage"], 95)
                
                await self.repository.update_status(
                    document_id,
                    DocumentStatus.PROCESSING.value,
                    progress_data
                )
            
            # Process document and save OCR data to database
            success = await self.document_ai_service.process_document_and_save_to_db(
                document_id=document_id,
                file_path=document.file_path,
                total_pages=document.total_pages,
                repository=self.repository,
                progress_callback=progress_callback
            )
            
            if success:
                # Before updating status, send a finalizing progress
                await self.repository.update_status(
                    document_id,
                    DocumentStatus.PROCESSING.value,
                    {
                        "current_step": "Finalizing document processing",
                        "progress_percentage": 98,
                        "processed_pages": document.total_pages,
                        "total_pages": document.total_pages
                    }
                )
                
                # Update document status to processed
                document.status = DocumentStatus.PROCESSED
                await self.repository.save(document)
                
                # ONLY NOW send 100% with PROCESSED status
                await self.repository.update_status(
                    document_id,
                    DocumentStatus.PROCESSED.value,
                    {
                        "current_step": "Document processing completed",
                        "progress_percentage": 100,
                        "processed_pages": document.total_pages,
                        "total_pages": document.total_pages
                    }
                )
            
            return success
            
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