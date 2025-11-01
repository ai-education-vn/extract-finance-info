import re
from datetime import datetime
from typing import Dict, Any, List
from decimal import Decimal, getcontext
from google.genai import types
from .base_analysis_service import BaseFinancialAnalysisService

getcontext().prec = 28

class CAMELAnalysisService(BaseFinancialAnalysisService):
    """Service chuyên về CAMEL analysis"""
    
    def get_system_prompt(self) -> str:
        return (
        "Bạn là chuyên gia phân tích báo cáo tài chính ngân hàng Việt Nam với khả năng đọc hiểu dữ liệu OCR. "
            "Dữ liệu được cung cấp là kết quả OCR từ Google Document AI, chứa nhiều bảng biểu, số liệu được trích từ PDF báo cáo tài chính. "
            "NHIỆM VỤ: Trích xuất CHÍNH XÁC từng con số từ các bảng cụ thể, KHÔNG ước đoán hay tính toán. "
            "QUAN TRỌNG: "
            "- Tìm ĐÚNG bảng, ĐÚNG dòng, ĐÚNG cột theo năm "
            "- Giá trị âm (trong ngoặc đơn) giữ nguyên dấu âm "
            "- Đơn vị: Triệu đồng "
            "- Nếu không tìm thấy chính xác, trả về 0 "
            "- Loại bỏ dấu phẩy, dấu chấm phân cách hàng nghìn"
        )
    
    def build_extraction_prompt(self, data_text: str, **kwargs) -> str:
        years = kwargs.get('years', [datetime.now().year, datetime.now().year - 1])
        current_year, previous_year = years[0], years[1]
        
        return f"""
TRÍCH XUẤT DỮ LIỆU CAMEL CHO {current_year} và {previous_year}:

I. TÌM BẢNG "BÁO CÁO TÌNH HÌNH TÀI CHÍNH HỢP NHẤT":
1. TỔNG TÀI SẢN CÓ (dòng cuối cùng của phần Tài sản)
- Tìm dòng "TỔNG TÀI SẢN CÓ" 
- Lấy 2 số cuối dòng tương ứng 2 năm

2. Cho vay khách hàng:
- Tìm mục "VI. Cho vay khách hàng"
- Lấy số ở dòng "Cho vay khách hàng" (không phải dòng con)

3. Dự phòng rủi ro cho vay khách hàng:
- Tìm dòng "Dự phòng rủi ro cho vay khách hàng"
- Số âm (có dấu âm hoặc trong ngoặc)

4. Tiền gửi của khách hàng:
- Tìm "III. Tiền gửi của khách hàng"

5. Vốn chủ sở hữu:
- Tìm "VIII. Vốn và các quỹ" hoặc tương tự

6. Tài sản thanh khoản cao:
- Tiền mặt, vàng bạc: tìm "I. Tiền mặt, vàng bạc, đá quý"  
    - Tiền gửi tại NHNN: tìm "II. Tiền gửi tại NHNN"
    - Chứng khoán kinh doanh: tìm "IV. Chứng khoán kinh doanh"
    - VÍ DỤ: nếu thấy "IV. Chứng khoán kinh doanh    4.066.934    4.798.875"
    - Thì: ck_kinh_doanh_current = 4066934, ck_kinh_doanh_previous = 4798875

II. TÌM BẢNG "BÁO CÁO KẾT QUẢ HOẠT ĐỘNG":
7. Thu nhập lãi: tìm "Thu nhập lãi và các khoản thu nhập tương tự"
8. Chi phí lãi: tìm "Chi phí lãi và các chi phí tương tự" 
9. Lãi thuần dịch vụ: tìm "Lãi thuần từ hoạt động dịch vụ"
10. Lãi thuần ngoại hối: tìm "Lãi thuần từ hoạt động kinh doanh ngoại hối"
11. Chi phí hoạt động: tìm "Chi phí hoạt động"
12. Chi phí dự phòng: tìm "Chi phí dự phòng rủi ro tín dụng"
13. Lợi nhuận trước thuế: tìm "Tổng lợi nhuận trước thuế"
14. Lợi nhuận sau thuế: tìm "Lợi nhuận sau thuế TNDN"

III. TÌM BẢNG "PHÂN TÍCH CHẤT LƯỢNG NỢ CHO VAY":
15. Nợ dưới tiêu chuẩn: tìm dòng chính xác "Nợ dưới tiêu chuẩn"
16. Nợ nghi ngờ: tìm dòng "Nợ nghi ngờ"  
17. Nợ có khả năng mất vốn: tìm dòng "Nợ có khả năng mất vốn"


    VÍ DỤ CÁCH ĐỌC:
    Nếu thấy bảng:
    ```
                            31/03/2025    31/12/2024
                            triệu đồng    triệu đồng
    Nợ đủ tiêu chuẩn        1.748.752.987  1.677.704.259
    Nợ cần chú ý            23.735.068     22.898.528
    Nợ dưới tiêu chuẩn      6.431.018      2.817.030
    Nợ nghi ngờ             5.461.389      4.824.119
    Nợ có khả năng mất vốn  16.078.780     13.710.778
    ```

    Thì: 
    - no_duoi_tieu_chuan_current = 6431018 (cột {current_year})
    - no_duoi_tieu_chuan_previous = 2817030 (cột {previous_year})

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
                "BCTC_COBAN": types.Schema(
                    type=types.Type.OBJECT,
                    properties={
                        "tong_tai_san_current": types.Schema(type=types.Type.INTEGER),
                        "tong_tai_san_previous": types.Schema(type=types.Type.INTEGER),
                        "cho_vay_kh_current": types.Schema(type=types.Type.INTEGER),
                        "cho_vay_kh_previous": types.Schema(type=types.Type.INTEGER),
                        "du_phong_rrtc_current": types.Schema(type=types.Type.INTEGER),
                        "du_phong_rrtc_previous": types.Schema(type=types.Type.INTEGER),
                        "tien_gui_kh_current": types.Schema(type=types.Type.INTEGER),
                        "tien_gui_kh_previous": types.Schema(type=types.Type.INTEGER),
                        "vcs_huu_current": types.Schema(type=types.Type.INTEGER),
                        "vcs_huu_previous": types.Schema(type=types.Type.INTEGER),
                    }
                ),
                "THANH_KHOAN": types.Schema(
                    type=types.Type.OBJECT,
                    properties={
                        "tm_vang_bac_current": types.Schema(type=types.Type.INTEGER),
                        "tm_vang_bac_previous": types.Schema(type=types.Type.INTEGER),
                        "tg_nhnn_current": types.Schema(type=types.Type.INTEGER),
                        "tg_nhnn_previous": types.Schema(type=types.Type.INTEGER),
                        "ck_kinh_doanh_current": types.Schema(type=types.Type.INTEGER),
                        "ck_kinh_doanh_previous": types.Schema(type=types.Type.INTEGER),
                    }
                ),
                "KET_QUA_KD": types.Schema(
                    type=types.Type.OBJECT,
                    properties={
                        "thu_nhap_lai_current": types.Schema(type=types.Type.INTEGER),
                        "thu_nhap_lai_previous": types.Schema(type=types.Type.INTEGER),
                        "chi_phi_lai_current": types.Schema(type=types.Type.INTEGER),
                        "chi_phi_lai_previous": types.Schema(type=types.Type.INTEGER),
                        "lai_thuan_dv_current": types.Schema(type=types.Type.INTEGER),
                        "lai_thuan_dv_previous": types.Schema(type=types.Type.INTEGER),
                        "lai_thuan_ngoai_hoi_current": types.Schema(type=types.Type.INTEGER),
                        "lai_thuan_ngoai_hoi_previous": types.Schema(type=types.Type.INTEGER),
                        "chi_phi_hoat_dong_current": types.Schema(type=types.Type.INTEGER),
                        "chi_phi_hoat_dong_previous": types.Schema(type=types.Type.INTEGER),
                        "chi_phi_du_phong_rrtc_current": types.Schema(type=types.Type.INTEGER),
                        "chi_phi_du_phong_rrtc_previous": types.Schema(type=types.Type.INTEGER),
                        "ln_truoc_thue_current": types.Schema(type=types.Type.INTEGER),
                        "ln_truoc_thue_previous": types.Schema(type=types.Type.INTEGER),
                        "ln_sau_thue_current": types.Schema(type=types.Type.INTEGER),
                        "ln_sau_thue_previous": types.Schema(type=types.Type.INTEGER),
                    }
                ),
                "NO_XAU": types.Schema(
                    type=types.Type.OBJECT,
                    properties={
                        "no_duoi_tieu_chuan_current": types.Schema(type=types.Type.INTEGER),
                        "no_duoi_tieu_chuan_previous": types.Schema(type=types.Type.INTEGER),
                        "no_nghi_ngo_current": types.Schema(type=types.Type.INTEGER),
                        "no_nghi_ngo_previous": types.Schema(type=types.Type.INTEGER),
                        "no_mat_von_current": types.Schema(type=types.Type.INTEGER),
                        "no_mat_von_previous": types.Schema(type=types.Type.INTEGER),
                    }
                ),
            }
        )
    
    def calculate_ratios(self, extracted_data: Dict[str, Any]) -> Dict[str, float]:
        """Calculate CAMEL ratios"""
        ratios = {}
        
        bctc = extracted_data.get("BCTC_COBAN", {}) or {}
        kqkd = extracted_data.get("KET_QUA_KD", {}) or {}
        no_xau = extracted_data.get("NO_XAU", {}) or {}
        thanh_khoan = extracted_data.get("THANH_KHOAN", {}) or {}
        rwa_data = extracted_data.get("RISK_WEIGHTED_ASSETS", {}) or {}
        cap_str = extracted_data.get("CAPITAL_STRUCTURE", {}) or {} 
        
        try:
            def D(v):
                try:
                    return Decimal(str(v)) if v else Decimal('0')
                except:
                    return Decimal('0')
            
            # Core metrics
            total_loans = D(bctc.get('cho_vay_kh_current', 0))
            bad_loans = (D(no_xau.get('no_duoi_tieu_chuan_current', 0)) + 
                        D(no_xau.get('no_nghi_ngo_current', 0)) + 
                        D(no_xau.get('no_mat_von_current', 0)))
            provision = D(bctc.get('du_phong_rrtc_current', 0))
            net_income = D(kqkd.get('ln_sau_thue_current', 0))
            total_assets = D(bctc.get('tong_tai_san_current', 0))
            equity = D(bctc.get('vcs_huu_current', 0))
            deposits = D(bctc.get('tien_gui_kh_current', 0))

            rwa = (D(rwa_data.get('sovereign_exposure_current', 0)) +
            D(rwa_data.get('bank_exposure_current', 0)) +
            D(rwa_data.get('corporate_exposure_current', 0)) +
            D(rwa_data.get('retail_exposure_current', 0)) +
            D(rwa_data.get('real_estate_exposure_current', 0)) +
            D(rwa_data.get('other_investments_current', 0)))

            tier_1_capital = D(cap_str.get('charter_capital_current', 0)) + \
                 D(cap_str.get('share_premium_current', 0)) + \
                 D(cap_str.get('retained_earnings_current', 0)) + \
                 D(cap_str.get('reserves_current', 0)) + \
                 D(cap_str.get('minority_interest_current', 0))
            
            general_provision = D(extracted_data.get("CREDIT_RISK", {}).get('general_provisions_current', 0))
            max_t2_provision = rwa * D('0.0125') 
            tier_2_capital = min(general_provision, max_t2_provision) 

            total_capital = tier_1_capital + tier_2_capital

            print("total_capital:", total_capital)
            print("tong tai san:", total_assets)
            print("rwa", rwa)

            # 1. NPL Ratio (Asset Quality)
            if total_loans > 0:
                ratios['NPL_Ratio'] = float((bad_loans / total_loans) * 100)
            
            # 2. Loan Loss Coverage Ratio
            if total_loans > 0:
                ratios['LLCR'] = float((abs(provision) / total_loans) * 100)
            
            # 3. Return on Assets
            if total_assets > 0:
                ratios['ROA'] = float((net_income / total_assets) * 100)
            
            # 4. Return on Equity
            if equity > 0:
                ratios['ROE'] = float((net_income / equity) * 100)
            
            # 5. Loan to Deposit Ratio
            if deposits > 0:
                ratios['LDR'] = float((total_loans / deposits) * 100)
            
            # 6. Capital Adequacy Ratio (Estimate)
            if total_capital > 0:
                ratios['CAR_Estimate'] = float((total_capital / rwa) * 100)
                
        except Exception as e:
            print(f"Error calculating CAMEL ratios: {e}")
        
        return ratios
    
    def validate_extracted_data(self, data: Dict[str, Any]) -> bool:
        """Validate CAMEL data"""
        bctc = data.get("BCTC_COBAN", {})
        no_xau = data.get("NO_XAU", {})
        
        # Basic validation
        if bctc.get('tong_tai_san_current', 0) < 1000000:  # < 1 tỷ triệu đồng
            print("⚠️ CẢNH BÁO: Tổng tài sản current có vẻ quá nhỏ!")
            return False
        
        if no_xau.get('no_duoi_tieu_chuan_current', 0) == 0:
            print("⚠️ CẢNH BÁO: Nợ dưới tiêu chuẩn = 0, có thể chưa trích xuất được!")
            return False
        
        return True
    
    def preprocess_text(self, text: str) -> str:
        """CAMEL-specific preprocessing"""
        text = super().preprocess_text(text)
        
        # Highlight important sections for CAMEL
        important_sections = [
            "BÁO CÁO TÌNH HÌNH TÀI CHÍNH",
            "BÁO CÁO KẾT QUẢ HOẠT ĐỘNG", 
            "PHÂN TÍCH CHẤT LƯỢNG NỢ",
            "TỔNG TÀI SẢN CÓ",
            "Cho vay khách hàng",
            "Nợ dưới tiêu chuẩn",
            "Nợ nghi ngờ"
        ]
        
        for section in important_sections:
            text = text.replace(section, f"\n*** {section} ***\n")
        
        return text