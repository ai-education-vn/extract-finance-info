from datetime import datetime
from typing import Dict, Any, List
from decimal import Decimal, getcontext
from google.genai import types
from .base_analysis_service import BaseFinancialAnalysisService
import re

getcontext().prec = 28

def detect_years_from_text(data_text: str) -> List[int]:
    # Tìm tất cả các năm có 4 chữ số từ 2000 đến 2099
    years = re.findall(r'20\d{2}', data_text)
    years = sorted(set(map(int, years)), reverse=True)
    return years[:2] if len(years) >= 2 else [datetime.now().year, datetime.now().year - 1]

class UnifiedFinancialAnalysisService(BaseFinancialAnalysisService):
    """Service trích xuất cả CAMEL và Basel II trong một lần gọi"""
    
    def get_system_prompt(self) -> str:
        return (
            "Bạn là chuyên gia phân tích báo cáo tài chính ngân hàng Việt Nam với khả năng trích xuất "
            "ĐỒNG THỜI cả chỉ số CAMEL và Basel II từ dữ liệu OCR. "
            "Dữ liệu được cung cấp là kết quả OCR từ Google Document AI, chứa nhiều bảng biểu, số liệu. "
            "NHIỆM VỤ: Trích xuất CHÍNH XÁC từng con số từ các bảng cụ thể cho CẢ HAI framework. "
            "QUAN TRỌNG: "
            "- Tìm ĐÚNG bảng, ĐÚNG dòng, ĐÚNG cột theo năm "
            "- Giá trị âm (trong ngoặc đơn) giữ nguyên dấu âm "
            "- Đơn vị: Triệu đồng "
            "- Nếu không tìm thấy chính xác, trả về 0 "
            "- Loại bỏ dấu phẩy, dấu chấm phân cách hàng nghìn "
            "- Trích xuất đồng thời cho cả CAMEL và Basel II từ cùng một nguồn dữ liệu"
            "- Nếu text KHÔNG chứa bảng số liệu tài chính cần thiết -> trả về 0 "
        )
    
    def build_extraction_prompt(self, data_text: str, **kwargs) -> str:
        # years = detect_years_from_text(data_text)
        # current_year, previous_year = years[0], years[1]
        
        return f"""
TRÍCH XUẤT ĐỒNG THỜI DỮ LIỆU CAMEL VÀ BASEL II:

QUAN TRỌNG - NHẬN DIỆN NĂM:
- TỰ ĐỘNG xác định hai năm gần nhất xuất hiện trong bảng số liệu để so sánh
- Tìm các năm trong tiêu đề cột, dòng tổng cộng, hoặc phần đầu báo cáo
- Ưu tiên năm xuất hiện trong bảng số liệu chính (không phải footnote hay phụ lục)
- Trả về current_year (năm mới nhất) và previous_year (năm trước đó)

NHẬN DIỆN TỔ CHỨC TÍN DỤNG:
- Xác định tên ngân hàng/tổ chức tín dụng từ tiêu đề báo cáo
- Tìm các từ khóa: "Ngân hàng", "Vietinbank", "Agribank", "VCB", "BIDV", "Techcombank", v.v.
- Trả về tên đầy đủ

=== PHẦN A: DỮ LIỆU CAMEL ===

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
                        31/03/xxxx    31/12/xxxx
                        triệu đồng    triệu đồng
Nợ đủ tiêu chuẩn        1.748.752.987  1.677.704.259
Nợ cần chú ý            23.735.068     22.898.528
Nợ dưới tiêu chuẩn      6.431.018      2.817.030
Nợ nghi ngờ             5.461.389      4.824.119
Nợ có khả năng mất vốn  16.078.780     13.710.778
```

Thì: 
- no_duoi_tieu_chuan_current = 6431018 
- no_duoi_tieu_chuan_previous = 2817030

=== PHẦN B: DỮ LIỆU BASEL II ===

IV. TÌNH HÌNH NGOẠI BẢNG (Off-balance sheet):
18. Bảo lãnh vay vốn
19. Cam kết trong nghiệp vụ L/C
20. Bảo lãnh khác
21. Các cam kết khác
22. Cam kết giao dịch hối đoái
23. Công cụ tài chính phái sinh

V. VỐN CHỦ SỞ HỮU CHI TIẾT (Capital Structure):
24. Vốn điều lệ
25. Thặng dư vốn cổ phần
26. Các quỹ dự trữ
27. Lợi nhuận chưa phân phối
28. Lợi ích cổ đông không kiểm soát

VI. RỦI RO TÍN DỤNG (Credit Risk):
29. Tổng dư nợ cho vay theo phân loại rủi ro
30. Nợ khó đòi đã xử lý
31. Tiền thu từ xử lý nợ
32. Dự phòng rủi ro tín dụng cụ thể
33. Dự phòng rủi ro tín dụng chung

VII. RỦI RO THỊ TRƯỜNG (Market Risk):
34. Danh mục kinh doanh chứng khoán
35. Giao dịch ngoại hối
36. Công cụ tài chính phái sinh
37. Đầu tư nắm giữ đến ngày đáo hạn

VIII. TÀI SẢN CÓ RỦI RO (Risk-weighted Assets):
38. Cho vay chính phủ/NHNN
39. Cho vay ngân hàng
40. Cho vay doanh nghiệp
41. Cho vay cá nhân
42. Cho vay bất động sản
43. Các khoản đầu tư khác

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
                        "analysis_types": types.Schema(
                            type=types.Type.ARRAY,
                            items=types.Schema(type=types.Type.STRING)
                        ),
                        "organization_name": types.Schema(type=types.Type.STRING),
                        "credit_rating": types.Schema(
                            type=types.Type.OBJECT,
                            properties={
                                "grade": types.Schema(type=types.Type.STRING),
                                "score": types.Schema(type=types.Type.NUMBER),
                                "description": types.Schema(type=types.Type.STRING),
                                "details": types.Schema(
                                    type=types.Type.OBJECT,
                                    properties={
                                        "ROE": types.Schema(type=types.Type.NUMBER),
                                        "CAR": types.Schema(type=types.Type.NUMBER),
                                        "NPL": types.Schema(type=types.Type.NUMBER),
                                        "CIR": types.Schema(type=types.Type.NUMBER)
                                    }
                                )
                            }
                        )
                    }
                ),
                # CAMEL Data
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
                # Basel II Data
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
    
    def calculate_ratios(self, extracted_data: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate both CAMEL and Basel II ratios"""
        from .camel_analysis_service import CAMELAnalysisService
        from .basel_ii_analysis_service import BaselIIAnalysisService
        
        camel_service = CAMELAnalysisService()
        basel_service = BaselIIAnalysisService()
        
        camel_ratios = camel_service.calculate_ratios(extracted_data)
        basel_ratios = basel_service.calculate_ratios(extracted_data)
        
        # Tính credit rating
        credit_rating = self.compute_credit_rating(camel_ratios, extracted_data)
        
        # Đưa credit_rating vào metadata
        if "metadata" not in extracted_data:
            extracted_data["metadata"] = {}
        extracted_data["metadata"]["credit_rating"] = credit_rating
        
        return {
            "CAMEL_RATIOS": camel_ratios,
            "BASEL_II_RATIOS": basel_ratios,
            "CREDIT_RATING": credit_rating
        }
    
    def validate_extracted_data(self, data: Dict[str, Any]) -> bool:
        """Validate both CAMEL and Basel II data"""
        from .camel_analysis_service import CAMELAnalysisService
        from .basel_ii_analysis_service import BaselIIAnalysisService
        
        camel_service = CAMELAnalysisService()
        basel_service = BaselIIAnalysisService()
        
        camel_valid = camel_service.validate_extracted_data(data)
        basel_valid = basel_service.validate_extracted_data(data)
        
        return camel_valid and basel_valid
    
    def _compute_cir(self, extracted_data: Dict[str, Any]) -> float:
        """Tính CIR (Cost-to-Income Ratio) %"""
        try:
            kd = extracted_data.get("KET_QUA_KD", {})
            thu_nhap = float(kd.get("thu_nhap_lai_current", 0) or 0)
            chi_phi_lai = float(kd.get("chi_phi_lai_current", 0) or 0)
            chi_phi_hd = float(kd.get("chi_phi_hoat_dong_current", 0) or 0)
            
            net_income = thu_nhap 
            if net_income <= 0:
                return 100  # Worst case
            return abs((chi_phi_hd / net_income)) * 100
        except Exception:
            return 100

    def _compute_npl_ratio(self, extracted_data: Dict[str, Any]) -> float:
        """Tính tỷ lệ nợ xấu %"""
        try:
            bctc = extracted_data.get("BCTC_COBAN", {})
            no_xau = extracted_data.get("NO_XAU", {})
            
            cho_vay = float(bctc.get("cho_vay_kh_current", 0) or 0)
            no_duoi_tc = float(no_xau.get("no_duoi_tieu_chuan_current", 0) or 0)
            no_nghi_ngo = float(no_xau.get("no_nghi_ngo_current", 0) or 0)
            no_mat_von = float(no_xau.get("no_mat_von_current", 0) or 0)
            
            total_npl = no_duoi_tc + no_nghi_ngo + no_mat_von
            if cho_vay <= 0:
                return 100  # Worst case
            return (total_npl / cho_vay) * 100
        except Exception:
            return 100

    def get_weighted_score(self, roe, car, npl, cir) -> float:
        # 1. Định nghĩa Trọng số
        WEIGHTS = {"ROE": 0.25, "CAR": 0.30, "NPL": 0.30, "CIR": 0.15} # Tổng = 1.00
        
        # 2. Gán điểm cho từng chỉ số (Hàm ánh xạ)
        def score_car(val): # CAR: Càng cao càng tốt
            if val >= 12: return 100
            if val >= 8.5: return 80
            if val >= 7: return 60
            if val >= 5: return 40
            return 0

        def score_npl(val): # NPL: Càng thấp càng tốt
            if val <= 1.0: return 100
            if val <= 1.5: return 80
            if val <= 2.5: return 60
            if val <= 3.5: return 40
            return 0
        
        def score_roe(val): # ROE: Càng cao càng tốt
            if val >= 18: return 100
            if val >= 15: return 80
            if val >= 12: return 60
            if val >= 10: return 40
            return 0

        def score_cir(val): # CIR: Càng thấp càng tốt
            if val <= 35: return 100
            if val <= 40: return 80
            if val <= 50: return 60
            if val <= 55: return 40
            return 0
            
        # 3. Tính điểm tổng hợp
        score = (score_roe(roe) * WEIGHTS["ROE"]) + \
                (score_car(car) * WEIGHTS["CAR"]) + \
                (score_npl(npl) * WEIGHTS["NPL"]) + \
                (score_cir(cir) * WEIGHTS["CIR"])
                
        return score

    def compute_credit_rating(self, camel_ratios: Dict[str, Any], extracted_data: Dict[str, Any]) -> Dict[str, Any]:
        """Tính xếp hạng tín dụng dựa trên CAMEL ratios và dữ liệu thô"""
        try:
            # Lấy các chỉ số từ CAMEL ratios
            roe = float(camel_ratios.get("ROE", 0) or 0)
            car = float(camel_ratios.get("CAR_Estimate", 0) or 0)
            npl_from_camel = float(camel_ratios.get("NPL_Ratio", 0) or 0)
            
            # Tính CIR và NPL từ dữ liệu thô
            cir = self._compute_cir(extracted_data)
            npl = self._compute_npl_ratio(extracted_data) if npl_from_camel == 0 else npl_from_camel
            
            total_score = self.get_weighted_score(roe, car, npl, cir)
    
            # 4. Gán xếp hạng dựa trên tổng điểm
            if total_score >= 85:
                grade, desc = "AAA", "Hoạt động quản trị rất tốt, uy tín vượt trội."
            elif total_score >= 75:
                grade, desc = "AA", "Hoạt động quản trị mạnh, có khả năng chống chịu cao."
            elif total_score >= 65:
                grade, desc = "A", "Hoạt động quản trị ổn định, có thể có điểm yếu nhỏ."
            elif total_score >= 55:
                grade, desc = "BBB", "Hoạt động quản trị trung bình, cần chú ý theo dõi."
            else:
                grade, desc = "BB", "Hoạt động quản trị yếu, rủi ro cao."
                
            return {
                "grade": grade,
                "score": round(total_score, 0),
                "description": desc,
                "details": {
                    "ROE": round(roe, 2),
                    "CAR": round(car, 2),
                    "NPL": round(npl, 2),
                    "CIR": round(cir, 2)
                }
            }
        except Exception as e:
            # Fallback rating
            return {
                "grade": "N/A",
                "score": 0,
                "description": "Không đủ dữ liệu để đánh giá",
                "details": {"ROE": 0, "CAR": 0, "NPL": 0, "CIR": 0}
            }