from datetime import datetime
from typing import Dict, Any
from decimal import Decimal, getcontext
from google.genai import types
from .base_analysis_service import BaseFinancialAnalysisService

getcontext().prec = 28

class BaselIIAnalysisService(BaseFinancialAnalysisService):
    """Service chuyên về Basel II analysis"""
    
    def get_system_prompt(self) -> str:
        return (
            "Bạn là chuyên gia Basel II với khả năng phân tích báo cáo tài chính ngân hàng. "
            "Trích xuất CHÍNH XÁC các thông tin cần thiết để tính toán Basel II từ dữ liệu OCR. "
            "Tập trung vào: Risk-weighted assets, Off-balance sheet items, Capital components, "
            "Credit risk indicators, Market risk factors. "
            "QUAN TRỌNG: "
            "- Tìm ĐÚNG bảng, ĐÚNG dòng theo cấu trúc Basel II "
            "- Phân biệt rõ on-balance và off-balance sheet items "
            "- Xác định đúng tier 1, tier 2 capital components "
            "- Đơn vị: Triệu đồng "
        )
    
    def build_extraction_prompt(self, data_text: str, **kwargs) -> str:
        years = kwargs.get('years', [datetime.now().year, datetime.now().year - 1])
        current_year, previous_year = years[0], years[1]
        
        return f"""
TRÍCH XUẤT DỮ LIỆU BASEL II CHO {current_year} và {previous_year}:

I. TÌNH HÌNH NGOẠI BẢNG (Off-balance sheet):
1. Bảo lãnh vay vốn
2. Cam kết trong nghiệp vụ L/C  
3. Bảo lãnh khác
4. Các cam kết khác
5. Cam kết giao dịch hối đoái
6. Công cụ tài chính phái sinh

II. VỐN CHỦ SỞ HỮU CHI TIẾT (Capital Structure):
7. Vốn điều lệ
8. Thặng dư vốn cổ phần
9. Các quỹ dự trữ
10. Lợi nhuận chưa phân phối
11. Lợi ích cổ đông không kiểm soát

III. RỦI RO TÍN DỤNG (Credit Risk):
12. Tổng dư nợ cho vay theo phân loại rủi ro
13. Nợ khó đòi đã xử lý
14. Tiền thu từ xử lý nợ
15. Dự phòng rủi ro tín dụng cụ thể
16. Dự phòng rủi ro tín dụng chung

IV. RỦI RO THỊ TRƯỜNG (Market Risk):
17. Danh mục kinh doanh chứng khoán
18. Giao dịch ngoại hối
19. Công cụ tài chính phái sinh
20. Đầu tư nắm giữ đến ngày đáo hạn

V. TÀI SẢN CÓ RỦI RO (Risk-weighted Assets):
21. Cho vay chính phủ/NHNN
22. Cho vay ngân hàng
23. Cho vay doanh nghiệp
24. Cho vay cá nhân
25. Cho vay bất động sản
26. Các khoản đầu tư khác

DỮ LIỆU OCR: {data_text}
"""
    
    def get_response_schema(self) -> types.Schema:
        return types.Schema(
            type=types.Type.OBJECT,
            properties={
                "metadata": types.Schema(
                    type=types.Type.OBJECT,
                    properties={
                        "current_year": types.Schema(type=types.Type.INTEGER),
                        "previous_year": types.Schema(type=types.Type.INTEGER),
                        "extraction_date": types.Schema(type=types.Type.STRING),
                        "analysis_type": types.Schema(type=types.Type.STRING)
                    }
                ),
                "OFF_BALANCE_SHEET": types.Schema(
                    type=types.Type.OBJECT,
                    properties={
                        "guarantees_issued_current": types.Schema(type=types.Type.INTEGER),
                        "guarantees_issued_previous": types.Schema(type=types.Type.INTEGER),
                        "letters_of_credit_current": types.Schema(type=types.Type.INTEGER),
                        "letters_of_credit_previous": types.Schema(type=types.Type.INTEGER),
                        "other_guarantees_current": types.Schema(type=types.Type.INTEGER),
                        "other_guarantees_previous": types.Schema(type=types.Type.INTEGER),
                        "other_commitments_current": types.Schema(type=types.Type.INTEGER),
                        "other_commitments_previous": types.Schema(type=types.Type.INTEGER),
                        "fx_commitments_current": types.Schema(type=types.Type.INTEGER),
                        "fx_commitments_previous": types.Schema(type=types.Type.INTEGER),
                        "derivatives_current": types.Schema(type=types.Type.INTEGER),
                        "derivatives_previous": types.Schema(type=types.Type.INTEGER),
                    }
                ),
                "CAPITAL_STRUCTURE": types.Schema(
                    type=types.Type.OBJECT,
                    properties={
                        "charter_capital_current": types.Schema(type=types.Type.INTEGER),
                        "charter_capital_previous": types.Schema(type=types.Type.INTEGER),
                        "share_premium_current": types.Schema(type=types.Type.INTEGER),
                        "share_premium_previous": types.Schema(type=types.Type.INTEGER),
                        "reserves_current": types.Schema(type=types.Type.INTEGER),
                        "reserves_previous": types.Schema(type=types.Type.INTEGER),
                        "retained_earnings_current": types.Schema(type=types.Type.INTEGER),
                        "retained_earnings_previous": types.Schema(type=types.Type.INTEGER),
                        "minority_interest_current": types.Schema(type=types.Type.INTEGER),
                        "minority_interest_previous": types.Schema(type=types.Type.INTEGER),
                    }
                ),
                "CREDIT_RISK": types.Schema(
                    type=types.Type.OBJECT,
                    properties={
                        "loans_by_risk_grade_current": types.Schema(type=types.Type.INTEGER),
                        "loans_by_risk_grade_previous": types.Schema(type=types.Type.INTEGER),
                        "written_off_loans_current": types.Schema(type=types.Type.INTEGER),
                        "written_off_loans_previous": types.Schema(type=types.Type.INTEGER),
                        "recoveries_current": types.Schema(type=types.Type.INTEGER),
                        "recoveries_previous": types.Schema(type=types.Type.INTEGER),
                        "specific_provisions_current": types.Schema(type=types.Type.INTEGER),
                        "specific_provisions_previous": types.Schema(type=types.Type.INTEGER),
                        "general_provisions_current": types.Schema(type=types.Type.INTEGER),
                        "general_provisions_previous": types.Schema(type=types.Type.INTEGER),
                    }
                ),
                "MARKET_RISK": types.Schema(
                    type=types.Type.OBJECT,
                    properties={
                        "trading_securities_current": types.Schema(type=types.Type.INTEGER),
                        "trading_securities_previous": types.Schema(type=types.Type.INTEGER),
                        "fx_trading_current": types.Schema(type=types.Type.INTEGER),
                        "fx_trading_previous": types.Schema(type=types.Type.INTEGER),
                        "derivatives_trading_current": types.Schema(type=types.Type.INTEGER),
                        "derivatives_trading_previous": types.Schema(type=types.Type.INTEGER),
                        "held_to_maturity_current": types.Schema(type=types.Type.INTEGER),
                        "held_to_maturity_previous": types.Schema(type=types.Type.INTEGER),
                    }
                ),
                "RISK_WEIGHTED_ASSETS": types.Schema(
                    type=types.Type.OBJECT,
                    properties={
                        "sovereign_exposure_current": types.Schema(type=types.Type.INTEGER),
                        "sovereign_exposure_previous": types.Schema(type=types.Type.INTEGER),
                        "bank_exposure_current": types.Schema(type=types.Type.INTEGER),
                        "bank_exposure_previous": types.Schema(type=types.Type.INTEGER),
                        "corporate_exposure_current": types.Schema(type=types.Type.INTEGER),
                        "corporate_exposure_previous": types.Schema(type=types.Type.INTEGER),
                        "retail_exposure_current": types.Schema(type=types.Type.INTEGER),
                        "retail_exposure_previous": types.Schema(type=types.Type.INTEGER),
                        "real_estate_exposure_current": types.Schema(type=types.Type.INTEGER),
                        "real_estate_exposure_previous": types.Schema(type=types.Type.INTEGER),
                        "other_investments_current": types.Schema(type=types.Type.INTEGER),
                        "other_investments_previous": types.Schema(type=types.Type.INTEGER),
                    }
                ),
            }
        )
    
    def calculate_ratios(self, extracted_data: Dict[str, Any]) -> Dict[str, float]:
        """Calculate Basel II ratios - 4 core indicators"""
        ratios = {}
        
        try:
            # Lấy dữ liệu từ các section
            bctc = extracted_data.get("BCTC_COBAN", {}) or {}
            credit_risk = extracted_data.get("CREDIT_RISK", {}) or {}
            no_xau = extracted_data.get("NO_XAU", {}) or {}
            off_balance = extracted_data.get("OFF_BALANCE_SHEET", {}) or {}
            
            # 1. PROBABILITY OF DEFAULT (PD) - Xác suất vỡ nợ
            # PD = (Nợ xấu) / (Tổng dư nợ) * 100
            total_loans = float(bctc.get('cho_vay_kh_current', 0))
            bad_loans = (float(no_xau.get('no_duoi_tieu_chuan_current', 0)) + 
                        float(no_xau.get('no_nghi_ngo_current', 0)) + 
                        float(no_xau.get('no_mat_von_current', 0)))
            
            if total_loans > 0:
                pd_estimate = (bad_loans / total_loans) * 100
                ratios['PD'] = max(0, min(pd_estimate, 15))  # Cap tại 15%
            else:
                ratios['PD'] = 2.0  # Default 2%
            
            # 2. LOSS GIVEN DEFAULT (LGD) - Tỷ lệ tổn thất nếu vỡ nợ
            # LGD = 1 - Recovery Rate = (Dự phòng cụ thể) / (Nợ xấu) * 100
            specific_provisions = abs(float(credit_risk.get('specific_provisions_current', 0)))
            
            if bad_loans > 0:
                lgd_estimate = (specific_provisions / bad_loans) * 100
                ratios['LGD'] = max(20, min(lgd_estimate, 80))  # 20-80%
            else:
                ratios['LGD'] = 45.0  # Default 45%
            
            # 3. EXPOSURE AT DEFAULT (EAD) - Giá trị khoản vay tại thời điểm vỡ nợ
            # EAD = On-balance exposure + Off-balance exposure * Credit Conversion Factor
            on_balance_exposure = total_loans
            
            # Off-balance sheet exposure (simplified CCF = 50%)
            guarantees = float(off_balance.get('guarantees_issued_current', 0))
            letters_of_credit = float(off_balance.get('letters_of_credit_current', 0))
            other_commitments = float(off_balance.get('other_commitments_current', 0))
            
            off_balance_exposure = (guarantees + letters_of_credit + other_commitments) * 0.5
            
            total_ead = on_balance_exposure + off_balance_exposure
            
            # EAD as percentage of total assets
            total_assets = float(bctc.get('tong_tai_san_current', 0))
            if total_assets > 0:
                ead_ratio = (total_ead / total_assets) * 100
                ratios['EAD'] = max(50, min(ead_ratio, 95))  # 50-95%
            else:
                ratios['EAD'] = 75.0  # Default 75%
            
            # 4. RECOVERY RATE - Tỷ lệ thu hồi sau vỡ nợ
            # Recovery Rate = (Thu hồi nợ) / (Nợ đã xóa) * 100
            written_off = float(credit_risk.get('written_off_loans_current', 0))
            recoveries = float(credit_risk.get('recoveries_current', 0))
            
            if written_off > 0:
                recovery_rate = (recoveries / written_off) * 100
                ratios['Recovery_Rate'] = max(15, min(recovery_rate, 70))  # 15-70%
            else:
                # Alternative calculation: 100% - LGD
                ratios['Recovery_Rate'] = max(20, min(100 - ratios['LGD'], 80))
            
            print(f"📊 Basel II Core Indicators Debug:")
            print(f"   Total Loans: {total_loans:,.0f}")
            print(f"   Bad Loans: {bad_loans:,.0f}")
            print(f"   PD: {ratios.get('PD', 0):.2f}%")
            print(f"   LGD: {ratios.get('LGD', 0):.2f}%")
            print(f"   EAD: {ratios.get('EAD', 0):.2f}%")
            print(f"   Recovery Rate: {ratios.get('Recovery_Rate', 0):.2f}%")
            
            # Validation check
            if ratios['Recovery_Rate'] + ratios['LGD'] > 100:
                # Adjust to ensure Recovery + LGD <= 100%
                ratios['Recovery_Rate'] = 100 - ratios['LGD']
                print(f"   ⚠️ Adjusted Recovery Rate to {ratios['Recovery_Rate']:.2f}%")
        
        except Exception as e:
            print(f"❌ Error calculating Basel II ratios: {e}")
            # Fallback values
            ratios = {
                'PD': 2.5,           # Probability of Default: 2.5%
                'LGD': 45.0,         # Loss Given Default: 45%
                'EAD': 75.0,         # Exposure at Default: 75%
                'Recovery_Rate': 55.0 # Recovery Rate: 55%
            }
        
        return ratios
    
    def validate_extracted_data(self, data: Dict[str, Any]) -> bool:
        """Validate Basel II data for core indicators"""
        bctc = data.get("BCTC_COBAN", {})
        credit_risk = data.get("CREDIT_RISK", {})
        no_xau = data.get("NO_XAU", {})
        
        # Check if we have basic loan data
        total_loans = float(bctc.get('cho_vay_kh_current', 0))
        if total_loans <= 0:
            print("⚠️ CẢNH BÁO: Tổng dư nợ cho vay = 0, không thể tính Basel II!")
            return False
        
        # Check if we have bad loan data for PD calculation
        bad_loans = (float(no_xau.get('no_duoi_tieu_chuan_current', 0)) + 
                    float(no_xau.get('no_nghi_ngo_current', 0)) + 
                    float(no_xau.get('no_mat_von_current', 0)))
        
        if bad_loans <= 0:
            print("⚠️ CẢNH BÁO: Không có dữ liệu nợ xấu, PD có thể không chính xác!")
        
        # Check provisions for LGD calculation
        provisions = abs(float(credit_risk.get('specific_provisions_current', 0)))
        if provisions <= 0:
            print("⚠️ CẢNH BÁO: Không có dữ liệu dự phòng, LGD có thể không chính xác!")
        
        return True
    
    def preprocess_text(self, text: str) -> str:
        """Basel II-specific preprocessing"""
        text = super().preprocess_text(text)
        
        # Highlight important sections for Basel II
        important_sections = [
            "CAM KẾT NGOÀI BẢNG CÂN ĐỐI KẾ TOÁN",
            "BẢO LÃNH",
            "CAM KẾT TÍN DỤNG",
            "VỐN CHỦ SỞ HỮU",
            "TÌNH HÌNH NỢ THEO NHÓM",
            "TÀI SẢN CÓ RỦI RO",
            "HỆ SỐ AN TOÀN VỐN"
        ]
        
        for section in important_sections:
            text = text.replace(section, f"\n*** {section} ***\n")
        
        return text