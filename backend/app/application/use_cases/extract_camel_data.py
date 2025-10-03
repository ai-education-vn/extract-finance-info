import time
from ...domain.entities.document import Document, DocumentStatus
from ...domain.entities.extraction_result import ExtractionResult
from ...domain.repositories.document_repository import DocumentRepository
from ...infrastructure.external.gemini_client import GeminiExtractionService

class ExtractCamelDataUseCase:
    def __init__(self, repository: DocumentRepository, gemini_service: GeminiExtractionService):
        self.repository = repository
        self.gemini_service = gemini_service
    
    async def execute(self, document_id: str) -> ExtractionResult:
        """Extract CAMEL data from processed document"""
        
        # Get document
        document = await self.repository.get_by_id(document_id)
        if not document:
            raise ValueError(f"Document {document_id} not found")
        
        if document.status != DocumentStatus.PROCESSED:
            raise ValueError(f"Document {document_id} is not processed yet")
        
        if not document.processed_files:
            raise ValueError(f"No processed files found for document {document_id}")
        
        try:
            # Update status to extracting
            await self.repository.update_status(document_id, DocumentStatus.EXTRACTING.value)
            
            # Extract CAMEL data
            start_time = time.perf_counter()
            extracted_data = await self.gemini_service.extract_camel_data(document.processed_files)
            processing_time = time.perf_counter() - start_time
            
            # Create extraction result
            result = ExtractionResult.create(
                document_id=document_id,
                extracted_data=extracted_data,
                camel_ratios=extracted_data.get("CAMEL_RATIOS", {}),
                processing_time=processing_time
            )
            
            # Save result
            saved_result = await self.repository.save_extraction_result(result)
            
            # Update document status to completed
            await self.repository.update_status(document_id, DocumentStatus.COMPLETED.value)
            
            return saved_result
            
        except Exception as e:
            # Update status to failed
            document.status = DocumentStatus.FAILED
            document.error_message = str(e)
            await self.repository.save(document)
            raise