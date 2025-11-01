from typing import List, Dict, Any, Optional
from ...domain.repositories.document_repository import DocumentRepository
from ...domain.services.unified_financial_analysis_service import UnifiedFinancialAnalysisService
from ...domain.entities.extraction_result import ExtractionResult
import logging

logger = logging.getLogger(__name__)

class RecalculateCreditRatingUseCase:
    def __init__(self, document_repository: DocumentRepository):
        self.document_repository = document_repository
        self.analysis_service = UnifiedFinancialAnalysisService()
    
    async def execute(self, document_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Tính lại credit rating cho một document cụ thể hoặc tất cả documents
        """
        try:
            if document_id:
                # Tính lại cho một document
                result = await self._recalculate_single_document(document_id)
                return {
                    "success": True,
                    "updated_count": 1 if result else 0,
                    "document_id": document_id,
                    "credit_rating": result
                }
            else:
                # Tính lại cho tất cả documents
                documents = await self.document_repository.get_all()
                logger.info(f"Found {len(documents)} documents for recalculation.")
                updated_count = 0
                results = []
                for doc in documents:
                    # normalize status (handle Enum or plain str)
                    status_obj = getattr(doc, "status", None)
                    status_name = status_obj.value if hasattr(status_obj, "value") else str(status_obj)
                    logger.info(f"Checking document {getattr(doc, 'id', None)} with status '{status_name}'")
                    if str(status_name).lower() == "completed":
                        result = await self._recalculate_single_document(doc.id)
                        if result:
                            updated_count += 1
                            results.append({
                                "document_id": doc.id,
                                "credit_rating": result
                            })
                            logger.info(f"Updated credit rating for document {doc.id}: {result.get('grade', 'N/A')}")
                        else:
                            logger.warning(f"Failed to update credit rating for document {doc.id} (calculation returned None)")
                    else:
                        logger.info(f"Skipping document {getattr(doc, 'id', None)} with status '{status_name}'")
                return {
                    "success": True,
                    "updated_count": updated_count,
                    "total_documents": len(documents),
                    "results": results
                }
                
        except Exception as e:
            logger.exception(f"Error recalculating credit rating: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def _recalculate_single_document(self, document_id: str) -> Optional[Dict[str, Any]]:
        """Tính lại credit rating cho một document"""
        try:
            # Lấy extraction result hiện tại
            extraction_result = await self.document_repository.get_extraction_result(document_id)
            if not extraction_result:
                logger.warning(f"No extraction result found for document {document_id}")
                return None

            # Log thông tin cơ bản của extraction_result để debug
            has_extracted = bool(getattr(extraction_result, "extracted_data", None))
            logger.debug(f"Document {document_id} extraction present: {has_extracted}")
            if has_extracted:
                keys = list(extraction_result.extracted_data.keys())
                logger.debug(f"Document {document_id} extracted_data keys: {keys}")

            # Tính lại ratios bao gồm credit rating
            try:
                new_ratios = self.analysis_service.calculate_ratios(extraction_result.extracted_data or {})
            except Exception as calc_err:
                logger.exception(f"Error during calculate_ratios for document {document_id}: {calc_err}")
                return None

            logger.debug(f"Document {document_id} new_ratios keys: {list(new_ratios.keys())}")

            credit_rating = new_ratios.get("CREDIT_RATING") or new_ratios.get("credit_rating")
            
            if not credit_rating:
                logger.warning(f"Could not calculate credit rating for document {document_id}. new_ratios: {new_ratios}")
                return None
            
            # Cập nhật extraction result với credit rating mới
            if not getattr(extraction_result, "camel_ratios", None):
                extraction_result.camel_ratios = {}
            extraction_result.camel_ratios.update(new_ratios.get("CAMEL_RATIOS", {}) or {})
            if not getattr(extraction_result, "metadata", None):
                extraction_result.metadata = {}
            extraction_result.metadata["credit_rating"] = credit_rating
            
            # Lưu lại kết quả
            await self.document_repository.save_extraction_result(extraction_result)
            
            logger.info(f"Updated credit rating for document {document_id}: {credit_rating.get('grade', 'N/A')}")
            return credit_rating
            
        except Exception as e:
            logger.exception(f"Error recalculating for document {document_id}: {str(e)}")
            return None