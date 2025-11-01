from typing import Dict, Any, List, Optional, Callable, Awaitable
from datetime import datetime
import asyncio
import logging
from .camel_analysis_service import CAMELAnalysisService
from .basel_ii_analysis_service import BaselIIAnalysisService
from .unified_financial_analysis_service import UnifiedFinancialAnalysisService
from ...infrastructure.external.ai_clients.gemini_client import GeminiAIClient

logger = logging.getLogger(__name__)

class FinancialDataExtractor:
    """Orchestrator service - điều phối việc trích xuất data từ nhiều analysis services"""
    
    def __init__(self, ai_client: GeminiAIClient):
        self.ai_client = ai_client
        self.camel_service = CAMELAnalysisService()
        self.basel_service = BaselIIAnalysisService()
        self.unified_service = UnifiedFinancialAnalysisService()  # New unified service
    
    async def extract_comprehensive_data(
        self,
        ocr_data_list: List[dict],
        analysis_types: List[str] = ["camel", "basel_ii"],
        progress_callback: Optional[Callable[[int, int, str], Awaitable[None]]] = None
    ) -> Dict[str, Any]:
        """Extract comprehensive financial data using unified approach"""
        
        # If both CAMEL and Basel II requested, use unified service
        if len(analysis_types) > 1 and all(t in ["camel", "basel_ii"] for t in analysis_types):
            return await self._extract_unified_data(ocr_data_list, progress_callback)
        
        # Otherwise use individual services (backward compatibility)
        return await self._extract_individual_data(ocr_data_list, analysis_types, progress_callback)
    
    async def _extract_unified_data(
        self,
        ocr_data_list: List[dict],
        progress_callback: Optional[Callable[[int, int, str], Awaitable[None]]] = None
    ) -> Dict[str, Any]:
        """Extract both CAMEL and Basel II using unified service (50% fewer AI calls)"""
        
        results = {
            "metadata": {
                "extraction_date": datetime.now().isoformat(),
                "analysis_types": ["camel", "basel_ii"],
                "total_chunks_processed": len(ocr_data_list),
                "extraction_mode": "unified"
            }
        }
        
        analysis_results = []
        total_steps = len(ocr_data_list)
        
        for idx, ocr_data in enumerate(ocr_data_list, 1):
            if progress_callback:
                await progress_callback(
                    idx, 
                    total_steps, 
                    f"Đang trích xuất dữ liệu {idx}/{len(ocr_data_list)}"
                )
            
            # Extract text
            structured_data = ocr_data.get("structured_data", {})
            raw_text = structured_data.get("text", "") if isinstance(structured_data, dict) else ""
            
            if not raw_text:
                continue
            
            # Process with unified service (single AI call per chunk)
            result = await self._extract_from_chunk(
                self.unified_service, 
                raw_text, 
                ocr_data.get("page_range", f"chunk_{idx}")
            )
            
            if result:
                analysis_results.append(result)
        
        # Merge results for unified data
        if analysis_results:
            merged_data = self._merge_unified_results(analysis_results)
            
            # Calculate ratios using unified service
            all_ratios = self.unified_service.calculate_ratios(merged_data)
            
            # Store results
            results.update(merged_data)
            results.update(all_ratios)  # Contains both CAMEL_RATIOS and BASEL_II_RATIOS
            
            # Validate
            is_valid = self.unified_service.validate_extracted_data(merged_data)
            results["VALIDATION"] = {
                "is_valid": is_valid,
                "data_quality_score": self._calculate_quality_score(merged_data),
                "camel_valid": True,
                "basel_ii_valid": True
            }
        
        return results
    
    async def _extract_individual_data(
        self,
        ocr_data_list: List[dict],
        analysis_types: List[str],
        progress_callback: Optional[Callable[[int, int, str], Awaitable[None]]] = None
    ) -> Dict[str, Any]:
        """Extract data using individual services (original method)"""
        
        results = {
            "metadata": {
                "extraction_date": datetime.now().isoformat(),
                "analysis_types": analysis_types,
                "total_chunks_processed": len(ocr_data_list),
                "extraction_mode": "individual"
            }
        }
        
        total_steps = len(ocr_data_list) * len(analysis_types)
        current_step = 0
        
        for analysis_type in analysis_types:
            service = self._get_service(analysis_type)
            if not service:
                continue
                
            analysis_results = []
            
            for idx, ocr_data in enumerate(ocr_data_list, 1):
                current_step += 1
                
                if progress_callback:
                    await progress_callback(
                        current_step, 
                        total_steps, 
                        f"Extracting {analysis_type.upper()} data from chunk {idx}/{len(ocr_data_list)}"
                    )
                
                # Extract text
                structured_data = ocr_data.get("structured_data", {})
                raw_text = structured_data.get("text", "") if isinstance(structured_data, dict) else ""
                
                if not raw_text:
                    continue
                
                # Process with specific service
                result = await self._extract_from_chunk(
                    service, 
                    raw_text, 
                    ocr_data.get("page_range", f"chunk_{idx}")
                )
                
                if result:
                    analysis_results.append(result)
            
            # Merge results for this analysis type
            if analysis_results:
                merged_data = self._merge_analysis_results(analysis_results, analysis_type)
                
                # Calculate ratios
                ratios = service.calculate_ratios(merged_data)
                
                # Store results
                results[f"{analysis_type.upper()}_DATA"] = merged_data
                results[f"{analysis_type.upper()}_RATIOS"] = ratios
                
                # Validate
                is_valid = service.validate_extracted_data(merged_data)
                results[f"{analysis_type.upper()}_VALIDATION"] = {
                    "is_valid": is_valid,
                    "data_quality_score": self._calculate_quality_score(merged_data)
                }
        
        return results
    
    async def extract_camel_data(
        self,
        ocr_data_list: List[dict],
        progress_callback: Optional[Callable[[int, int, str], Awaitable[None]]] = None
    ) -> Dict[str, Any]:
        """Extract only CAMEL data"""
        return await self.extract_comprehensive_data(
            ocr_data_list, 
            ["camel"], 
            progress_callback
        )
    
    async def extract_basel_ii_data(
        self,
        ocr_data_list: List[dict],
        progress_callback: Optional[Callable[[int, int, str], Awaitable[None]]] = None
    ) -> Dict[str, Any]:
        """Extract only Basel II data"""
        return await self.extract_comprehensive_data(
            ocr_data_list, 
            ["basel_ii"], 
            progress_callback
        )
    
    async def _extract_from_chunk(
        self, 
        service, 
        raw_text: str, 
        page_range: str,
        max_retries: int = 3
    ) -> Optional[Dict[str, Any]]:
        """Extract data from single chunk với retry logic"""
        
        for attempt in range(max_retries):
            try:
                # Preprocess text
                processed_text = service.preprocess_text(raw_text)
                
                # Build prompts
                system_prompt = service.get_system_prompt()
                user_prompt = service.build_extraction_prompt(processed_text)
                response_schema = service.get_response_schema()
                
                # Call AI với retry built-in
                result = await self.ai_client.generate_structured_content(
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    response_schema=response_schema,
                    max_retries=3  # Retry trong AI client
                )
                
                # Add metadata
                if "metadata" not in result:
                    result["metadata"] = {}
                
                result["metadata"].update({
                    "page_range": page_range,
                    "analysis_type": service.__class__.__name__.replace("AnalysisService", "").lower(),
                    "retry_attempts": attempt
                })
                
                return result
                
            except Exception as e:
                error_msg = str(e).lower()
                
                # Retry cho các lỗi server
                if any(keyword in error_msg for keyword in [
                    'overloaded', 'unavailable', '503', '429'
                ]) and attempt < max_retries - 1:
                    
                    wait_time = (attempt + 1) * 10  # 10s, 20s, 30s
                    print(f"🔄 Retrying chunk {page_range} in {wait_time}s (attempt {attempt + 1}/{max_retries})")
                    await asyncio.sleep(wait_time)
                    continue
                
                print(f"❌ Error extracting from chunk {page_range} after {attempt + 1} attempts: {e}")
                return None
        
        return None
    
    def _get_service(self, analysis_type: str):
        """Get appropriate service for analysis type"""
        if analysis_type.lower() == "camel":
            return self.camel_service
        elif analysis_type.lower() == "basel_ii":
            return self.basel_service
        else:
            return None
    
    def _merge_analysis_results(self, results: List[Dict[str, Any]], analysis_type: str) -> Dict[str, Any]:
        """Merge results from multiple chunks for specific analysis type"""
        if analysis_type.lower() == "camel":
            sections = ["BCTC_COBAN", "THANH_KHOAN", "KET_QUA_KD", "NO_XAU"]
        elif analysis_type.lower() == "basel_ii":
            sections = ["OFF_BALANCE_SHEET", "CAPITAL_STRUCTURE", "CREDIT_RISK", "MARKET_RISK", "RISK_WEIGHTED_ASSETS"]
        else:
            return {}
        
        merged = {
            "metadata": {
                "merged_chunks": len(results),
                "analysis_type": analysis_type
            }
        }
        
        # Initialize sections
        for section in sections:
            merged[section] = {}
        
        # Merge data - prioritize non-zero values
        years_from_ai = {}  # Track years from AI responses
        
        for result in results:
            if not result or "metadata" not in result:
                continue
                
            # Extract years from AI response metadata
            result_metadata = result.get("metadata", {})
            if "current_year" in result_metadata:
                years_from_ai["current_year"] = result_metadata["current_year"]
            if "previous_year" in result_metadata:
                years_from_ai["previous_year"] = result_metadata["previous_year"]
            
            # Merge sections
            for section in sections:
                src_data = result.get(section, {})
                target_data = merged[section]
                
                for key, value in src_data.items():
                    # Prioritize non-zero values
                    if key not in target_data or (target_data.get(key, 0) == 0 and value != 0):
                        target_data[key] = value
        
        # Use years from AI response, fallback to current year if not found
        merged["metadata"]["current_year"] = years_from_ai.get("current_year", datetime.now().year)
        merged["metadata"]["previous_year"] = years_from_ai.get("previous_year", datetime.now().year - 1)
        
        return merged
    
    def _merge_unified_results(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Merge results from unified extraction"""
        camel_sections = ["BCTC_COBAN", "THANH_KHOAN", "KET_QUA_KD", "NO_XAU"]
        basel_sections = ["OFF_BALANCE_SHEET", "CAPITAL_STRUCTURE", "CREDIT_RISK", "MARKET_RISK", "RISK_WEIGHTED_ASSETS"]
        all_sections = camel_sections + basel_sections
        
        merged = {
            "metadata": {
                "merged_chunks": len(results),
                "analysis_types": ["camel", "basel_ii"]
            }
        }
        
        # Initialize sections
        for section in all_sections:
            merged[section] = {}
        
        # Merge data - prioritize non-zero values
        years_from_ai = {}  # Track years from AI responses
        
        for result in results:
            if not result or "metadata" not in result:
                continue
                
            # Extract years from AI response metadata
            result_metadata = result.get("metadata", {})
            if "current_year" in result_metadata:
                years_from_ai["current_year"] = result_metadata["current_year"]
            if "previous_year" in result_metadata:
                years_from_ai["previous_year"] = result_metadata["previous_year"]
            
            # Merge sections
            for section in all_sections:
                src_data = result.get(section, {})
                target_data = merged[section]
                
                for key, value in src_data.items():
                    # Prioritize non-zero values
                    if key not in target_data or (target_data.get(key, 0) == 0 and value != 0):
                        target_data[key] = value
        
        # Use years from AI response, fallback to current year if not found
        merged["metadata"]["current_year"] = years_from_ai.get("current_year", datetime.now().year)
        merged["metadata"]["previous_year"] = years_from_ai.get("previous_year", datetime.now().year - 1)
        
        # Merge organization_name - ưu tiên tên không null/empty  
        organization_name = None
        for result in results:
            if not result or "metadata" not in result:
                continue
            org_name = result.get("metadata", {}).get("organization_name")
            print(f"🔍 Found org_name in chunk: '{org_name}'")  # DEBUG
            if org_name and org_name.strip() and not organization_name:
                organization_name = org_name.strip()
        
        print(f"🎯 Final merged organization_name: '{organization_name}'")  # DEBUG
        merged["metadata"]["organization_name"] = organization_name
        
        return merged
    
    def _calculate_quality_score(self, data: Dict[str, Any]) -> float:
        """Calculate data quality score based on completeness"""
        total_fields = 0
        filled_fields = 0
        
        for section_name, section_data in data.items():
            if section_name == "metadata":
                continue
                
            if isinstance(section_data, dict):
                for key, value in section_data.items():
                    total_fields += 1
                    if value != 0 and value is not None:
                        filled_fields += 1
        
        return (filled_fields / total_fields) * 100 if total_fields > 0 else 0.0