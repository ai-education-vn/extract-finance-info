import re
import os
import json
import time
import threading
from google import genai
from datetime import datetime
from google.genai import types
from typing import Dict, Any, List, Optional, Callable, Awaitable
from decimal import Decimal, getcontext

from ...core.config import settings

getcontext().prec = 2

class GeminiExtractionService:
    def __init__(self):
        self.client = genai.Client(api_key=settings.GEMINI_API_KEY)
        self._api_lock = threading.Lock()
        self._last_api_call_time = 0.0
    
    async def extract_camel_data(
        self,
        json_files: List[str],
        progress_callback: Optional[Callable[[int, int, str], Awaitable[None]]] = None
    ) -> Dict[str, Any]:
        """Extract CAMEL data from processed JSON files.
        Accepts an optional async progress_callback(current_file_idx, total_files, message).
        """
        
        # Load and process files
        results = []
        total_files = len(json_files)
        
        for idx, file_path in enumerate(json_files, start=1):
            try:
                # report starting this file
                if progress_callback:
                    try:
                        await progress_callback(idx - 1, total_files, f"Starting file {idx}/{total_files}: {os.path.basename(file_path)}")
                    except Exception as e:
                        print(f"Progress callback (start) failed: {e}")
                
                result = self._process_single_file(file_path)
                if result:
                    results.append(result)
                    if progress_callback:
                        try:
                            await progress_callback(idx, total_files, f"Completed file {idx}/{total_files}: {os.path.basename(file_path)}")
                        except Exception as e:
                            print(f"Progress callback (complete) failed: {e}")
                else:
                    print(f"⚠️ No data extracted from file {file_path}")
                    if progress_callback:
                        try:
                            await progress_callback(idx, total_files, f"No data extracted from file {idx}/{total_files}")
                        except Exception as e:
                            print(f"Progress callback (nodata) failed: {e}")
                    
            except Exception as e:
                print(f"❌ Error processing file {file_path}: {e}")
                # continue with next file but notify progress
                if progress_callback:
                    try:
                        await progress_callback(idx, total_files, f"Error processing file {idx}/{total_files}: {e}")
                    except Exception as e2:
                        print(f"Progress callback (error) failed: {e2}")
                continue
        
        if not results:
            raise Exception("No data extracted successfully")
        
        # notify merging
        if progress_callback:
            try:
                await progress_callback(total_files, total_files, "Merging extracted data and calculating CAMEL ratios")
            except Exception as e:
                print(f"Progress callback (merge) failed: {e}")
        
        # Merge data
        merged_data = self._merge_extracted_data(results)
        
        # Calculate CAMEL ratios
        camel_ratios = self._calculate_camel_ratios(merged_data)
        merged_data["CAMEL_RATIOS"] = camel_ratios
        
        return merged_data
    
    async def extract_camel_data_from_db(
        self,
        ocr_data_list: List[dict],
        progress_callback: Optional[Callable[[int, int, str], Awaitable[None]]] = None
    ) -> Dict[str, Any]:
        """Extract CAMEL data from OCR data stored in database"""
        
        # Process each OCR chunk
        results = []
        total_chunks = len(ocr_data_list)
        
        for idx, ocr_data in enumerate(ocr_data_list, start=1):
            if progress_callback:
                await progress_callback(
                    idx, 
                    total_chunks, 
                    f"Processing OCR chunk {ocr_data['page_range']}"
                )
            
            # Extract text from OCR structured_data (not raw_text)
            structured_data = ocr_data.get("structured_data", {})
            raw_text = structured_data.get("text", "") if isinstance(structured_data, dict) else ""
            
            if not raw_text:
                continue
            
            # Process this chunk
            result = self._process_single_ocr_chunk(raw_text, ocr_data["page_range"])
            if result:
                results.append(result)
        
        if not results:
            raise Exception("No financial data could be extracted from OCR data")
        
        # notify merging
        if progress_callback:
            await progress_callback(
                total_chunks, 
                total_chunks, 
                "Merging extracted data and calculating CAMEL ratios"
            )
        
        # Merge data
        merged_data = self._merge_extracted_data(results)
        
        # Calculate CAMEL ratios - sử dụng method mới với tên chuẩn
        camel_ratios = self._calculate_camel_ratios_standard(merged_data)
        merged_data["CAMEL_RATIOS"] = camel_ratios
        
        return merged_data
    
    def _process_single_file(self, file_path: str) -> Dict[str, Any]:
        """Process a single JSON file - equivalent to process_single_file from extract_camels_v3_parallel.py"""
        
        # Load and preprocess file
        data_text, filename = self._load_and_preprocess_file(file_path)
        if not data_text:
            return None
        
        # Extract years and build prompt
        years = self._extract_years_from_data(data_text)
        system_prompt, extraction_request, current_year, previous_year = self._build_precise_extraction_prompt(data_text, years)
        response_schema = self._build_standardized_schema()
        
        try:
            # Rate limiting
            with self._api_lock:
                now = time.monotonic()
                elapsed = now - self._last_api_call_time
                if elapsed < settings.API_DELAY:
                    wait_time = settings.API_DELAY - elapsed
                    time.sleep(wait_time)
                self._last_api_call_time = time.monotonic()
            
            # Call Gemini API
            response = self.client.models.generate_content(
                model='gemini-2.5-flash',
                contents=extraction_request,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    response_mime_type="application/json",
                    response_schema=response_schema,
                    temperature=0.0
                )
            )
            
            # Parse result
            extracted_data = json.loads(response.text)
            
            # Add metadata
            extracted_data["metadata"] = {
                "current_year": current_year,
                "previous_year": previous_year,
                "extraction_date": time.time(),
                "file_source": filename
            }
            
            return extracted_data
            
        except Exception as e:
            print(f"❌ Error processing file {filename}: {e}")
            return None
    
    def _process_single_ocr_chunk(self, raw_text: str, page_range: str) -> Dict[str, Any]:
        """Process a single OCR chunk - equivalent to process_single_file from extract_camels_v3_parallel.py"""
        
        # Preprocess text
        data_text = self._preprocess_ocr_data(raw_text)
        
        # Extract years and build prompt
        years = self._extract_years_from_data(data_text)
        system_prompt, extraction_request, current_year, previous_year = self._build_precise_extraction_prompt(data_text, years)
        response_schema = self._build_standardized_schema()
        
        try:
            # Rate limiting
            with self._api_lock:
                current_time = time.time()
                time_since_last = current_time - self._last_api_call_time
                if time_since_last < settings.API_DELAY:
                    time.sleep(settings.API_DELAY - time_since_last)
                self._last_api_call_time = time.time()
            
            # Call Gemini API
            response = self.client.models.generate_content(
                model='gemini-2.5-flash',
                contents=extraction_request,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    response_mime_type="application/json",
                    response_schema=response_schema,
                    temperature=0.0
                )
            )
            
            # Parse result
            extracted_data = json.loads(response.text)
            
            # Add metadata
            extracted_data["metadata"] = {
                "current_year": current_year,
                "previous_year": previous_year,
                "extraction_date": datetime.now().isoformat(),
                "source_page_range": page_range
            }
            
            print(f"✅ Completed processing OCR chunk: {page_range}")
            return extracted_data
            
        except Exception as e:
            print(f"❌ Error processing OCR chunk {page_range}: {e}")
            return None
    
    def _load_and_preprocess_file(self, file_path: str):
        """Load and preprocess JSON file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            data_text = json.dumps(data, ensure_ascii=False, indent=2)
            data_text = self._preprocess_ocr_data(data_text)
            
            return data_text, os.path.basename(file_path)
        except Exception as e:
            print(f"Error reading file {file_path}: {e}")
            return None, None
    
    def _extract_years_from_data(self, data_text):
        """Tự động phát hiện các năm có trong dữ liệu báo cáo"""
        current_year = datetime.now().year
        years = []
        
        # Tìm các năm trong khoảng hợp lý (10 năm gần đây)
        for year in range(current_year - 10, current_year + 2):
            if str(year) in data_text:
                years.append(year)
        
        # Sắp xếp và lấy 2 năm gần nhất
        years = sorted(list(set(years)), reverse=True)[:2]
        return years if len(years) >= 2 else [current_year, current_year - 1]

    def _build_precise_extraction_prompt(self, data_text, years):
        """Xây dựng prompt siêu chi tiết để extract chính xác từ OCR data"""
        current_year, previous_year = years[0], years[1]
        
        system_prompt = (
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
        
        extraction_request = f"""
    TRÍCH XUẤT DỮ LIỆU TÀI CHÍNH CHÍNH XÁC CHO {current_year} và {previous_year}:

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
        
        return system_prompt, extraction_request, current_year, previous_year

    def _build_standardized_schema(self):
        """Schema chuẩn hóa với current/previous"""
        return types.Schema(
            type=types.Type.OBJECT,
            properties={
                "metadata": types.Schema(
                    type=types.Type.OBJECT,
                    properties={
                        "current_year": types.Schema(type=types.Type.INTEGER),
                        "previous_year": types.Schema(type=types.Type.INTEGER),
                        "extraction_date": types.Schema(type=types.Type.STRING),
                        "file_source": types.Schema(type=types.Type.STRING)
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

    def _preprocess_ocr_data(self, data_text):
        """Tiền xử lý dữ liệu OCR để cải thiện độ chính xác"""
        # Loại bỏ các ký tự đặc biệt và chuẩn hóa
        data_text = re.sub(r'\s+', ' ', data_text)  # Normalize whitespace
        
        # Cải thiện định dạng số: remove dots used as thousands separators
        data_text = re.sub(r'(\d{1,3}(?:\.\d{3})+)', lambda m: m.group(1).replace('.', ''), data_text)
        
        # Tìm và highlight các phần quan trọng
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
            data_text = data_text.replace(section, f"\n*** {section} ***\n")
        
        return data_text
    
    def _merge_extracted_data(self, results):
        """Đơn giản: ghép dữ liệu, ưu tiên giá trị != 0, xác định current/previous year từ consensus."""
        sections = ["BCTC_COBAN", "THANH_KHOAN", "KET_QUA_KD", "NO_XAU"]
        merged = {
            "metadata": {
                "merged_files": [],
                "merge_date": datetime.now().isoformat(),
                "current_year": None,
                "previous_year": None
            },
            "BCTC_COBAN": {},
            "THANH_KHOAN": {},
            "KET_QUA_KD": {},
            "NO_XAU": {}
        }

        years_seen = set()

        for res in results:
            if not res or "metadata" not in res:
                continue
            md = res["metadata"]
            merged["metadata"]["merged_files"].append(md.get("file_source"))
            for y_key in ("current_year", "previous_year"):
                y = md.get(y_key)
                if isinstance(y, int):
                    years_seen.add(y)

            for sec in sections:
                src = res.get(sec, {})
                tgt = merged[sec]
                for k, v in src.items():
                    # ưu tiên giá trị khác 0; nếu chưa có thì gán luôn
                    if k not in tgt or (tgt.get(k, 0) == 0 and v != 0):
                        tgt[k] = v

        # Xác định current/previous year từ years_seen
        now_year = datetime.now().year
        valid_years = sorted([y for y in years_seen if isinstance(y, int) and 1900 <= y <= now_year], reverse=True)

        if valid_years:
            current = valid_years[0]
            # previous ưu tiên current-1 nếu có, else lấy next lớn nhất nhỏ hơn current, else fallback current-1
            if (current - 1) in valid_years:
                previous = current - 1
            else:
                smaller = [y for y in valid_years if y < current]
                previous = smaller[0] if smaller else current - 1
        else:
            current = now_year
            previous = now_year - 1

        merged["metadata"]["current_year"] = current
        merged["metadata"]["previous_year"] = previous

        if previous not in years_seen:
            print(f"⚠️ Lưu ý: previous_year = {previous} không xuất hiện rõ ràng trong dữ liệu; dùng fallback.")

        return merged

    def _calculate_camel_ratios_standard(self, data):
        """Tính toán các chỉ số CAMEL: KHÔNG làm tròn, dùng Decimal để giữ độ chính xác."""
        ratios = {}
        
        bctc = data.get("BCTC_COBAN", {}) or {}
        kqkd = data.get("KET_QUA_KD", {}) or {}
        no_xau = data.get("NO_XAU", {}) or {}
        thanh_khoan = data.get("THANH_KHOAN", {}) or {}
        
        try:
            # Convert inputs to Decimal (fallback 0)
            def D(v):
                try:
                    return Decimal(v)
                except Exception:
                    return Decimal(0)
            
            total_loans = D(bctc.get('cho_vay_kh_current', 0))
            bad_loans = D(no_xau.get('no_duoi_tieu_chuan_current', 0)) \
                        + D(no_xau.get('no_nghi_ngo_current', 0)) \
                        + D(no_xau.get('no_mat_von_current', 0))
            provision = D(bctc.get('du_phong_rrtc_current', 0))
            net_income = D(kqkd.get('ln_sau_thue_current', 0))
            total_assets = D(bctc.get('tong_tai_san_current', 0))
            equity = D(bctc.get('vcs_huu_current', 0))
            deposits = D(bctc.get('tien_gui_kh_current', 0))

            # 1. NPL_Ratio - tỷ lệ nợ xấu (%) — không làm tròn
            if total_loans != 0:
                npl = (bad_loans / total_loans) * Decimal(100)
                ratios['NPL_Ratio'] = float(npl)  # lưu raw number, không round
            
            # 2. LLCR - Loan Loss Coverage Ratio (%) — không làm tròn
            if total_loans != 0:
                llcr = (abs(provision) / total_loans) * Decimal(100)
                ratios['LLCR'] = float(llcr)
            
            # 3. ROA - Return on Assets (%) — không làm tròn
            if total_assets != 0:
                roa = (net_income / total_assets) * Decimal(100)
                ratios['ROA'] = float(roa)
            
            # 4. ROE - Return on Equity (%) — không làm tròn
            if equity != 0:
                roe = (net_income / equity) * Decimal(100)
                ratios['ROE'] = float(roe)
            
            # 5. LDR - Loan to Deposit Ratio (%) — không làm tròn
            if deposits != 0:
                ldr = (total_loans / deposits) * Decimal(100)
                ratios['LDR'] = float(ldr)
            
            # 6. CAR_Estimate - Capital Adequacy Ratio (%) — không làm tròn
            if total_assets != 0:
                car = (equity / total_assets) * Decimal(100)
                ratios['CAR_Estimate'] = float(car)
                
        except Exception as e:
            print(f"Error calculating CAMEL ratios: {e}")
        
        return ratios

    # Giữ lại method cũ cho backward compatibility
    def _calculate_camel_ratios(self, data):
        """Legacy method - redirect to standard calculation"""
        return self._calculate_camel_ratios_standard(data)

    def _validate_extracted_data(self, data):
        """Validate dữ liệu đã trích xuất"""
        print("\n🔍 KIỂM TRA DỮ LIỆU TRÍCH XUẤT:")
        
        current_year = data["metadata"]["current_year"]
        previous_year = data["metadata"]["previous_year"]
        
        bctc = data.get("BCTC_COBAN", {})
        no_xau = data.get("NO_XAU", {})
        
        # Kiểm tra một số giá trị quan trọng
        print(f"\n📊 Dữ liệu chính:")
        print(f"   • Tổng tài sản {current_year}: {bctc.get('tong_tai_san_current', 0):,}")
        print(f"   • Tổng tài sản {previous_year}: {bctc.get('tong_tai_san_previous', 0):,}")
        print(f"   • Cho vay KH {current_year}: {bctc.get('cho_vay_kh_current', 0):,}")
        print(f"   • Nợ dưới tiêu chuẩn {current_year}: {no_xau.get('no_duoi_tieu_chuan_current', 0):,}")
        print(f"   • Nợ dưới tiêu chuẩn {previous_year}: {no_xau.get('no_duoi_tieu_chuan_previous', 0):,}")
        
        # Cảnh báo nếu có giá trị bất thường
        if bctc.get('tong_tai_san_current', 0) < 1000000:  # < 1 tỷ triệu đồng
            print("⚠️  CẢNH BÁO: Tổng tài sản current có vẻ quá nhỏ!")
        
        if no_xau.get('no_duoi_tieu_chuan_current', 0) == 0:
            print("⚠️  CẢNH BÁO: Nợ dưới tiêu chuẩn = 0, có thể chưa trích xuất được!")