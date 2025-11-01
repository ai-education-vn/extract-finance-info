from datetime import datetime
import time
import logging
from typing import List, Optional
from ...domain.entities.document import Document, DocumentStatus
from ...domain.entities.extraction_result import ExtractionResult
from ...domain.repositories.document_repository import DocumentRepository
from ...domain.services.financial_data_extractor import FinancialDataExtractor
from ...infrastructure.websocket.connection_manager import manager

logger = logging.getLogger(__name__)

class ExtractFinancialDataUseCase:
    def __init__(self, repository: DocumentRepository, financial_extractor: FinancialDataExtractor):
        self.repository = repository
        self.financial_extractor = financial_extractor
    
    async def extract_camel_data(self, document_id: str) -> ExtractionResult:
        """Extract CAMEL data only"""
        return await self._execute_extraction(document_id, ["camel"])
    
    async def extract_basel_ii_data(self, document_id: str) -> ExtractionResult:
        """Extract Basel II data only"""
        return await self._execute_extraction(document_id, ["basel_ii"])
    
    async def extract_comprehensive_data(self, document_id: str) -> ExtractionResult:
        """Extract both CAMEL and Basel II data"""
        return await self._execute_extraction(document_id, ["camel", "basel_ii"])
    
    async def _execute_extraction(self, document_id: str, analysis_types: List[str]) -> ExtractionResult:
        """Execute extraction with specified analysis types"""
        start_time = time.perf_counter()
        
        # Load and validate document
        document = await self.repository.get_by_id(document_id)
        if not document:
            raise ValueError(f"Document {document_id} not found")
        
        ocr_data = await self.repository.get_ocr_data_for_document(document_id)
        if not ocr_data:
            raise ValueError(f"No OCR data found for document {document_id}")
        
        # Check document status
        current_status = self._normalize_status(document.status)
        if current_status not in (DocumentStatus.PROCESSED, DocumentStatus.COMPLETED, DocumentStatus.FAILED):
            raise ValueError(f"Document {document_id} is not ready for extraction. Current status: {current_status.value}")
        
        # Check existing results
        if current_status == DocumentStatus.COMPLETED:
            existing_result = await self.repository.get_extraction_result(document_id)
            if existing_result and self._has_required_analysis_types(existing_result, analysis_types):
                print(f"Document {document_id} already has required analysis types: {analysis_types}")
                return existing_result
        
        # Progress callback - using old manager's send_progress_update
        async def progress_callback(current: int, total: int, message: str):
            try:
                pct = min(int((current / total) * 95), 95)  # Cap at 95%
                
                await self.repository.update_status(
                    document_id,
                    DocumentStatus.EXTRACTING.value,
                    {
                        "current_step": message,
                        "progress_percentage": pct,
                        "analysis_types": analysis_types,
                        "processing_time_so_far": time.perf_counter() - start_time
                    }
                )
                
                # WebSocket update using old manager's send_progress_update
                progress_data = {
                    "current_step": message,
                    "progress_percentage": pct,
                    "analysis_types": analysis_types,
                    "processing_time": time.perf_counter() - start_time,
                    "processed_chunks": current,
                    "total_chunks": total
                }
                await manager.send_progress_update(document_id, "extracting", progress_data)
                
            except Exception as e:
                print(f"Progress callback error: {e}")
        
        try:
            # Mark as extracting
            await self.repository.update_status(
                document_id,
                DocumentStatus.EXTRACTING.value,
                {
                    "current_step": f"Starting {', '.join(analysis_types).upper()} extraction",
                    "progress_percentage": 0,
                    "analysis_types": analysis_types
                }
            )
            
            # WebSocket start notification
            start_data = {
                "current_step": f"Starting {', '.join(analysis_types).upper()} extraction",
                "progress_percentage": 0,
                "analysis_types": analysis_types
            }
            await manager.send_progress_update(document_id, "extracting", start_data)
            
            # Extract data using new financial extractor
            extracted_data = await self.financial_extractor.extract_comprehensive_data(
                ocr_data,
                analysis_types=analysis_types,
                progress_callback=progress_callback
            )
            if extracted_data and "metadata" in extracted_data:
                org_name = extracted_data["metadata"].get("organization_name")
                if org_name:
                    await self.repository.update_organization_name(document_id, org_name)
            # Finalize
            duration = time.perf_counter() - start_time
            
            # Create enhanced result
            result = self._create_enhanced_extraction_result(
                document_id=document.id,
                extracted_data=extracted_data,
                analysis_types=analysis_types,
                processing_time=duration
            )
            
            # Save result
            saved_result = await self.repository.save_extraction_result(result)
            
            # Update status to completed
            document.status = DocumentStatus.COMPLETED
            document.updated_at = datetime.utcnow()
            await self.repository.save(document)
            
            await self.repository.update_status(
                document_id,
                DocumentStatus.COMPLETED.value,
                {
                    "current_step": "Trích xuất dữ liệu thành công",
                    "progress_percentage": 100,
                    "processing_time": duration,
                    "analysis_types": analysis_types
                }
            )
            
            # WebSocket completion using old manager's send_progress_update
            completion_data = {
                "current_step": "Trích xuất dữ liệu thành công",
                "progress_percentage": 100,
                "processing_time": duration,
                "analysis_types": analysis_types,
                "camel_ratios": extracted_data.get("CAMEL_RATIOS", {}),
                "basel_ii_ratios": extracted_data.get("BASEL_II_RATIOS", {}) if "basel_ii" in analysis_types else {}
            }
            await manager.send_progress_update(document_id, "completed", completion_data)
            
            return saved_result
            
        except Exception as e:
            await self.repository.update_status(
                document_id,
                DocumentStatus.FAILED.value,
                {
                    "current_step": f"Extraction failed: {str(e)}",
                    "error_message": str(e),
                    "processing_time": time.perf_counter() - start_time
                }
            )
            
            # WebSocket error using old manager's send_progress_update
            error_data = {
                "current_step": f"Extraction failed: {str(e)}",
                "error_message": str(e),
                "analysis_types": analysis_types,
                "processing_time": time.perf_counter() - start_time
            }
            await manager.send_progress_update(document_id, "failed", error_data)
            
            raise e
    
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
    
    def _has_required_analysis_types(self, result: ExtractionResult, required_types: List[str]) -> bool:
        """Check if existing result has required analysis types"""
        if not result.metadata:
            return False
        
        existing_types = result.metadata.get("analysis_types", [])
        return all(req_type in existing_types for req_type in required_types)
    
    def _create_enhanced_extraction_result(self, document_id: str, extracted_data: dict, 
                                         analysis_types: List[str], processing_time: float) -> ExtractionResult:
        """Create enhanced extraction result with multiple analysis types"""
        
        # Extract ratios by type
        camel_ratios = extracted_data.get("CAMEL_RATIOS", {}) if "camel" in analysis_types else {}
        basel_ratios = extracted_data.get("BASEL_II_RATIOS", {}) if "basel_ii" in analysis_types else {}
        
        # Enhanced metadata
        enhanced_metadata = extracted_data.get("metadata", {})
        enhanced_metadata.update({
            "analysis_types": analysis_types,
            "extraction_version": "2.0",
            "includes_camel": "camel" in analysis_types,
            "includes_basel_ii": "basel_ii" in analysis_types,
            "data_quality_scores": {
                analysis_type: extracted_data.get(f"{analysis_type.upper()}_VALIDATION", {}).get("data_quality_score", 0)
                for analysis_type in analysis_types
            }
        })
        
        # Create result
        result = ExtractionResult.create(
            document_id=document_id,
            extracted_data=extracted_data,
            camel_ratios=camel_ratios,
            processing_time=processing_time
        )
        
        # Add Basel II ratios to metadata (backward compatibility)
        result.metadata.update(enhanced_metadata)
        result.metadata["basel_ii_ratios"] = basel_ratios
        
        return result