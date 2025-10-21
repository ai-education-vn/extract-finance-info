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
    
    async def execute(self, document_id: str) -> ExtractionResult:
        """Extract CAMEL data from OCR data stored in database"""
        # Load document
        document = await self.repository.get_by_id(document_id)
        if not document:
            raise ValueError(f"Document {document_id} not found")
        
        # Check if document has OCR data in database
        ocr_data = await self.repository.get_ocr_data_for_document(document_id)
        if not ocr_data:
            raise ValueError(f"No OCR data found for document {document_id}")
        
        # Allow extraction if document is PROCESSED, COMPLETED, or previously FAILED (retry)
        current_status = self._normalize_status(document.status)
        if current_status not in (DocumentStatus.PROCESSED, DocumentStatus.COMPLETED, DocumentStatus.FAILED):
            raise ValueError(f"Document {document_id} is not ready for extraction. Current status: {current_status.value}")
        
        # Check if extraction already exists and document is COMPLETED
        if current_status == DocumentStatus.COMPLETED:
            existing_result = await self.repository.get_extraction_result(document_id)
            if existing_result:
                print(f"Document {document_id} already extracted, returning existing result")
                print(f"Extracted result: ", existing_result)
                return existing_result
        
        if existing_result and "metadata" in existing_result:
            org_name = existing_result["metadata"].get("organization_name")
            if org_name:
                await self.repository.update_organization_name(document_id, org_name)

        # Mark extracting
        await self.repository.update_status(
            document_id,
            DocumentStatus.EXTRACTING.value,
            {
                "current_step": "Starting CAMEL extraction",
                "progress_percentage": 0,
                "ocr_chunks_to_process": len(ocr_data)
            }
        )
        
        # Progress callback used by GeminiExtractionService - CAP AT 90% during extraction
        async def extraction_progress_cb(current_index: int, total: int, message: str):
            try:
                # compute base pct
                pct = int((current_index / total) * 100) if total else 0

                # CAP at 90% during extraction phase - never allow 100% until COMPLETED
                pct = min(pct, 90)

                # If message is about merging / calculating CAMEL ratios, keep it at 85%
                m = (message or "").lower()
                if ("merge" in m or "merg" in m or "calculat" in m or "calculating" in m):
                    pct = min(pct, 85)

                await self.repository.update_status(
                    document_id,
                    DocumentStatus.EXTRACTING.value,
                    {
                        "current_step": message,
                        "progress_percentage": pct,
                        "processed_chunks": current_index,
                        "total_chunks": total
                    }
                )
            except Exception as e:
                print(f"Progress callback error: {e}")
        
        start = time.perf_counter()
        try:
            # Extract CAMEL data from OCR data stored in database
            extracted_data = await self.gemini_service.extract_camel_data_from_db(
                ocr_data,
                progress_callback=extraction_progress_cb
            )

            # Before saving results, send a "finalizing" progress update (95%)
            await self.repository.update_status(
                document_id,
                DocumentStatus.EXTRACTING.value,
                {
                    "current_step": "Finalizing extraction and saving results",
                    "progress_percentage": 95,
                    "processing_time_so_far": time.perf_counter() - start
                }
            )

            duration = time.perf_counter() - start
            
            # Build ExtractionResult
            result = ExtractionResult.create(
                document_id=document.id,
                extracted_data=extracted_data,
                camel_ratios=extracted_data.get("CAMEL_RATIOS", {}),
                processing_time=duration
            )
            
            # Persist extraction result
            saved_result = await self.repository.save_extraction_result(result)
            
            # Update document status -> completed
            document.status = DocumentStatus.COMPLETED
            document.updated_at = datetime.utcnow()
            await self.repository.save(document)
            
            # ONLY NOW send 100% with COMPLETED status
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
            # Mark document failed
            document.status = DocumentStatus.FAILED
            document.error_message = str(e)
            document.updated_at = datetime.utcnow()
            await self.repository.save(document)
            
            # Send failed progress update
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
            
            raise