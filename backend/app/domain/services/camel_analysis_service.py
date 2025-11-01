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
        """Calculate CAMEL ratios using only current-year fields.

        Uses the exact fields requested (current only). Returns percentages
        rounded to 2 decimals. Also provides CAR_Estimate for compatibility.
        """
        from decimal import Decimal, InvalidOperation

        def to_decimal(v) -> Decimal:
            if v is None:
                return Decimal("0")
            if isinstance(v, Decimal):
                return v
            try:
                return Decimal(str(v))
            except (InvalidOperation, ValueError, TypeError):
                return Decimal("0")

        ratios: Dict[str, float] = {}

        # Sections where fields live
        bctc = extracted_data.get("BCTC_COBAN", {}) or {}
        kqkd = extracted_data.get("KET_QUA_KD", {}) or {}
        no_xau = extracted_data.get("NO_XAU", {}) or {}
        thanh_khoan = extracted_data.get("THANH_KHOAN", {}) or {}
        mr = extracted_data.get("MARKET_RISK", {}) or {}
        rwa = extracted_data.get("RISK_WEIGHTED_ASSETS", {}) or {}
        cap = extracted_data.get("CAPITAL_STRUCTURE", {}) or {}
        off = extracted_data.get("OFF_BALANCE_SHEET", {}) or {}

        # Read required current fields (prefer VN-style keys)
        total_assets = to_decimal(bctc.get("tong_tai_san_current"))
        equity = to_decimal(bctc.get("vcs_huu_current"))
        loans = to_decimal(bctc.get("cho_vay_kh_current"))
        deposits = to_decimal(bctc.get("tien_gui_kh_current"))
        net_income = to_decimal(kqkd.get("ln_sau_thue_current"))

        # thu_nhap_lai_thuan_current fallback: thu_nhap_lai_current - chi_phi_lai_current
        nim_val = to_decimal(kqkd.get("thu_nhap_lai_thuan_current"))
        if nim_val == Decimal("0"):
            thu = to_decimal(kqkd.get("thu_nhap_lai_current"))
            chi = to_decimal(kqkd.get("chi_phi_lai_current"))
            nim_val = thu - chi

        # NPL components (current)
        no3 = to_decimal(no_xau.get("no_duoi_tieu_chuan_current"))
        no4 = to_decimal(no_xau.get("no_nghi_ngo_current"))
        no5 = to_decimal(no_xau.get("no_mat_von_current"))

        # Capital components (current)
        von_dieu_le = to_decimal(cap.get("von_dieu_le_current") or cap.get("charter_capital_current"))
        cac_quy_du_tru = to_decimal(cap.get("cac_quy_du_tru_current") or cap.get("reserves_current"))
        loi_nhuan_chua_phan_phoi = to_decimal(cap.get("loi_nhuan_chua_phan_phoi_current") or cap.get("retained_earnings_current"))

        # Investment securities and guarantees (current)
        chung_khoan_dau_tu = to_decimal(
            thanh_khoan.get("chung_khoan_dau_tu_current")
            or mr.get("chung_khoan_dau_tu_current")
            or mr.get("held_to_maturity_current")
            or mr.get("trading_securities_current")
        )
        bao_lanh_khac = to_decimal(
            rwa.get("bao_lanh_khac_current")
            or off.get("other_guarantees_current")
            or rwa.get("bao_lanh_khac_current")
        )

        # Formulas (percentages)
        try:
            # ROA = ln_sau_thue_current / tong_tai_san_current
            roa = (net_income / total_assets * Decimal("100")) if total_assets > 0 else Decimal("0")

            # ROE = ln_sau_thue_current / vcs_huu_current
            roe = (net_income / equity * Decimal("100")) if equity > 0 else Decimal("0")

            # NII = thu_nhap_lai_thuan_current / tong_tai_san_current
            nim = (nim_val / total_assets * Decimal("100")) if total_assets > 0 else Decimal("0")

            # CAR = (vốn điều lệ + các quỹ dự trữ + lợi nhuận chưa phân phối) /
            #       (cho vay khách hàng + chứng khoán đầu tư + bảo lãnh khác)
            capital_num = von_dieu_le + cac_quy_du_tru + loi_nhuan_chua_phan_phoi
            capital_den = loans + chung_khoan_dau_tu + bao_lanh_khac
            car = (capital_num / capital_den * Decimal("100")) if capital_den > 0 else Decimal("0")

            # NPL = (nợ 3 + nợ 4 + nợ 5) / cho_vay_kh
            total_npl = no3 + no4 + no5
            npl = (total_npl / loans * Decimal("100")) if loans > 0 else Decimal("0")

            # LDR = cho_vay_kh / tien_gui_kh
            ldr = (loans / deposits * Decimal("100")) if deposits > 0 else Decimal("0")

        except Exception:
            roa = roe = nim = car = npl = ldr = Decimal("0")

        # Helper to convert and round
        def f(d: Decimal) -> float:
            try:
                return float(round(d, 2))
            except Exception:
                return 0.0

        ratios["ROA"] = f(roa)
        ratios["ROE"] = f(roe)
        ratios["NIM"] = f(nim)
        # ratios["CAR"] = f(car)
        ratios["CAR_Estimate"] = f(car)  # compatibility
        ratios["NPL_Ratio"] = f(npl)
        ratios["LDR"] = f(ldr)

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