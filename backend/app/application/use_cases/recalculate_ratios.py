from typing import Dict, Any, List, Optional
from datetime import datetime
from ...domain.entities.extraction_result import ExtractionResult
from ...domain.repositories.document_repository import DocumentRepository
from ...domain.services.camel_analysis_service import CAMELAnalysisService  
from ...domain.services.basel_ii_analysis_service import BaselIIAnalysisService

class RecalculateRatiosUseCase:
    def __init__(self, 
                 repository: DocumentRepository,
                 camel_service: CAMELAnalysisService,
                 basel_service: BaselIIAnalysisService):
        self.repository = repository
        self.camel_service = camel_service
        self.basel_service = basel_service
    
    async def execute(self, document_id: str, analysis_types: List[str]) -> ExtractionResult:
        """Recalculate ratios for specified analysis types using existing extracted data"""
        
        # Get existing extraction result
        existing_result = await self.repository.get_extraction_result(document_id)
        if not existing_result:
            raise ValueError(f"No extraction result found for document {document_id}")
        
        # Get the extracted financial data
        extracted_data = existing_result.extracted_data
        if not extracted_data:
            raise ValueError("No extracted financial data available for recalculation")
        
        print(f"🔄 Recalculating ratios for: {analysis_types}")
        
        # Initialize new ratios
        new_camel_ratios = existing_result.camel_ratios or {}
        new_basel_ratios = existing_result.metadata.get("basel_ii_ratios", {}) if existing_result.metadata else {}
        
        # Recalculate CAMEL ratios if requested
        if "camel" in analysis_types:
            print("📊 Recalculating CAMEL ratios...")
            try:
                new_camel_ratios = self.camel_service.calculate_ratios(extracted_data)
                extracted_data["CAMEL_RATIOS"] = new_camel_ratios
                print(f"✅ CAMEL ratios updated: {new_camel_ratios}")
            except Exception as e:
                print(f"❌ Error recalculating CAMEL ratios: {e}")
    
        # Recalculate Basel II ratios if requested  
        if "basel_ii" in analysis_types:
            print("🏦 Recalculating Basel II ratios...")
            try:
                new_basel_ratios = self.basel_service.calculate_ratios(extracted_data)
                extracted_data["BASEL_II_RATIOS"] = new_basel_ratios
                print(f"✅ Basel II ratios updated: {new_basel_ratios}")
            except Exception as e:
                print(f"❌ Error recalculating Basel II ratios: {e}")
    
        # ✅ THÊM: Tính credit rating
        from ...domain.services.unified_financial_analysis_service import UnifiedFinancialAnalysisService
        unified_service = UnifiedFinancialAnalysisService()
        credit_rating = unified_service.compute_credit_rating(new_camel_ratios, extracted_data)
        
        # Update metadata
        metadata = extracted_data.get("metadata", {})
        metadata.update({
            "last_recalculation": datetime.utcnow().isoformat(),
            "recalculated_types": analysis_types,
            "analysis_types": list(set((metadata.get("analysis_types", []) + analysis_types))),
            "basel_ii_ratios": new_basel_ratios,
            "credit_rating": credit_rating  # ✅ THÊM MỚI
        })
        extracted_data["metadata"] = metadata
        
        # Create updated extraction result
        updated_result = ExtractionResult.create(
            document_id=document_id,
            extracted_data=extracted_data,
            camel_ratios=new_camel_ratios,
            processing_time=0.0
        )
        
        # Add metadata for backward compatibility
        updated_result.metadata = metadata
        
        # Save updated result to database
        saved_result = await self.repository.save_extraction_result(updated_result)
        
        print(f"💾 Updated extraction result saved for document {document_id}")
        print(f"🏆 Credit Rating: {credit_rating['grade']} ({credit_rating['score']}/100)")
        return saved_result