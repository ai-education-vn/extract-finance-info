from datetime import datetime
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
        """Extract CAMEL data from processed document. Allow retry if previous run failed."""
        # Load document
        document = await self.repository.get_by_id(document_id)
        if not document:
            raise ValueError(f"Document {document_id} not found")
        
        # If no processed files -> cannot extract
        if not document.processed_files:
            raise ValueError(f"No processed files found for document {document_id}")
        
        # Allow extraction if document is PROCESSED or previously FAILED (retry)
        if document.status not in (DocumentStatus.PROCESSED, DocumentStatus.FAILED):
            raise ValueError(f"Document {document_id} is not ready for extraction. Current status: {document.status.value}")
        
        # mark extracting
        await self.repository.update_status(
            document_id,
            DocumentStatus.EXTRACTING.value,
            {
                "current_step": "Starting CAMEL extraction",
                "progress_percentage": 0,
                "files_to_process": len(document.processed_files)
            }
        )
        
        # progress callback used by GeminiExtractionService
        async def extraction_progress_cb(current_index: int, total: int, message: str):
            try:
                pct = int((current_index / total) * 100) if total else 0
                await self.repository.update_status(
                    document_id,
                    DocumentStatus.EXTRACTING.value,
                    {
                        "current_step": message,
                        "progress_percentage": pct,
                        "processed_files": current_index,
                        "total_files": total
                    }
                )
            except Exception as e:
                # best-effort: log but don't fail extraction on progress update error
                print(f"Progress callback error: {e}")
        
        start = time.perf_counter()
        try:
            extracted_data = await self.gemini_service.extract_camel_data(
                document.processed_files,
                progress_callback=extraction_progress_cb
            )
            duration = time.perf_counter() - start
            
            # build ExtractionResult
            result = ExtractionResult.create(
                document_id=document.id,
                extracted_data=extracted_data,
                camel_ratios=extracted_data.get("CAMEL_RATIOS", {}),
                processing_time=duration
            )
            
            # persist extraction result (per-document)
            saved_result = await self.repository.save_extraction_result(result)
            
            # update document status -> completed
            document.status = DocumentStatus.COMPLETED
            document.updated_at = datetime.utcnow()
            await self.repository.save(document)
            
            await self.repository.update_status(
                document_id,
                DocumentStatus.COMPLETED.value,
                {
                    "current_step": "CAMEL extraction completed",
                    "progress_percentage": 100,
                    "processing_time": duration,
                    "camel_ratios_count": len(result.camel_ratios or {})
                }
            )
            
            return saved_result
        
        except Exception as e:
            # mark document failed but keep processed_files for retry
            document.status = DocumentStatus.FAILED
            document.error_message = str(e)
            document.updated_at = datetime.utcnow()
            await self.repository.save(document)
            
            # send failed progress update
            try:
                await self.repository.update_status(
                    document_id,
                    DocumentStatus.FAILED.value,
                    {
                        "current_step": "CAMEL extraction failed",
                        "progress_percentage": 0,
                        "error": str(e)
                    }
                )
            except Exception as exc:
                print(f"Failed to update progress after extraction error: {exc}")
            
            # re-raise so background task logs/handlers know it failed
            raise