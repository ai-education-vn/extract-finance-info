import json
import os
import time
import concurrent.futures
from datetime import datetime
import re
from google import genai
from google.genai import types
import threading
import random

# --- KHỞI TẠO VÀ CẤU HÌNH ---
try:
    client = genai.Client(api_key="AIzaSyBjv0HuFL4mEPw6Rez1HNPDW4s8iY2aKh0")
except Exception as e:
    print(f"Lỗi khởi tạo Gemini Client: {e}")
    exit()

# API throttling
API_DELAY = 2.0  # 2 seconds delay
_api_lock = threading.Lock()
_last_api_call_time = 0.0

start_time = time.perf_counter()

# Đường dẫn thư mục chứa các file (relative path)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES_TO_PROCESS = [
    "extracted_document_001-015.json",
    "extracted_document_016-030.json", 
    "extracted_document_031-045.json",
    "extracted_document_046-060.json"
]

def build_intelligent_extraction_prompt(data_text):
    """Xây dựng prompt để AI tự động phát hiện năm và extract dữ liệu"""
    
    system_prompt = (
        "Bạn là chuyên gia phân tích báo cáo tài chính ngân hàng Việt Nam với khả năng đọc hiểu dữ liệu OCR. "
        "Dữ liệu được cung cấp là kết quả OCR từ Google Document AI, chứa nhiều bảng biểu, số liệu được trích từ PDF báo cáo tài chính. "
        "NHIỆM VỤ: "
        "1. TỰ ĐỘNG PHÁT HIỆN các năm báo cáo (thường là 2 năm gần nhất) không có thì thôi không cần lấy"
        "2. TRÍCH XUẤT CHÍNH XÁC từng con số từ các bảng cụ thể "
        "QUAN TRỌNG: "
        "- Tìm ĐÚNG bảng, ĐÚNG dòng, ĐÚNG cột theo năm "
        "- Giá trị âm (trong ngoặc đơn) giữ nguyên dấu âm "
        "- Đơn vị: Triệu đồng "
        "- Nếu không tìm thấy chính xác, trả về 0 "
        "- Loại bỏ dấu phẩy, dấu chấm phân cách hàng nghìn"
    )
    
    extraction_request = f"""
PHÂN TÍCH VÀ TRÍCH XUẤT DỮ LIỆU TÀI CHÍNH:

BƯỚC 1: TỰ ĐỘNG PHÁT HIỆN NĂM BÁO CÁO (Không có thì thôi)
- Tìm các năm xuất hiện trong tiêu đề bảng (VD: "31/03/2025", "31/12/2024")
- Xác định năm hiện tại (current_year) và năm trước (previous_year)
- Ưu tiên năm gần nhất làm current_year

BƯỚC 2: TRÍCH XUẤT DỮ LIỆU THEO CẤU TRÚC SAU:

I. TÌM BẢNG "BÁO CÁO TÌNH HÌNH TÀI CHÍNH HỢP NHẤT":
1. TỔNG TÀI SẢN CÓ (dòng cuối cùng của phần Tài sản)
2. Cho vay khách hàng (mục "VI. Cho vay khách hàng")
3. Dự phòng rủi ro cho vay khách hàng (số âm)
4. Tiền gửi của khách hàng ("III. Tiền gửi của khách hàng")
5. Vốn chủ sở hữu ("VIII. Vốn và các quỹ")
6. Tài sản thanh khoản cao:
   - Tiền mặt, vàng bạc ("I. Tiền mặt, vàng bạc, đá quý")
   - Tiền gửi tại NHNN ("II. Tiền gửi tại NHNN")
   - Chứng khoán kinh doanh ("IV. Chứng khoán kinh doanh")

II. TÌM BẢNG "BÁO CÁO KẾT QUẢ HOẠT ĐỘNG":
7. Thu nhập lãi ("Thu nhập lãi và các khoản thu nhập tương tự")
8. Chi phí lãi ("Chi phí lãi và các chi phí tương tự")
9. Lãi thuần dịch vụ ("Lãi thuần từ hoạt động dịch vụ")
10. Lãi thuần ngoại hối ("Lãi thuần từ hoạt động kinh doanh ngoại hối")
11. Chi phí hoạt động ("Chi phí hoạt động")
12. Chi phí dự phòng ("Chi phí dự phòng rủi ro tín dụng")
13. Lợi nhuận trước thuế ("Tổng lợi nhuận trước thuế")
14. Lợi nhuận sau thuế ("Lợi nhuận sau thuế TNDN")

III. TÌM BẢNG "PHÂN TÍCH CHẤT LƯỢNG NỢ CHO VAY":
15. Nợ dưới tiêu chuẩn
16. Nợ nghi ngờ
17. Nợ có khả năng mất vốn

VÍ DỤ LOGIC PHÁT HIỆN NĂM:
Nếu thấy tiêu đề bảng:
```
                        31/03/2025    31/12/2024
                        triệu đồng    triệu đồng
```
Thì: current_year = 2025, previous_year = 2024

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

DỮ LIỆU OCR: {data_text}
"""
    
    return system_prompt, extraction_request

def build_enhanced_schema():
    """Schema được mở rộng để AI có thể tự động xác định năm"""
    return types.Schema(
        type=types.Type.OBJECT,
        properties={
            "metadata": types.Schema(
                type=types.Type.OBJECT,
                properties={
                    "detected_years": types.Schema(
                        type=types.Type.ARRAY,
                        items=types.Schema(type=types.Type.INTEGER)
                    ),
                    "current_year": types.Schema(type=types.Type.INTEGER),
                    "previous_year": types.Schema(type=types.Type.INTEGER),
                    "extraction_date": types.Schema(type=types.Type.STRING),
                    "file_source": types.Schema(type=types.Type.STRING),
                    "confidence_level": types.Schema(type=types.Type.STRING)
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

def preprocess_ocr_data(data_text):
    """Tiền xử lý dữ liệu OCR để cải thiện độ chính xác"""
    # Loại bỏ các ký tự đặc biệt và chuẩn hóa
    data_text = re.sub(r'\s+', ' ', data_text)  # Normalize whitespace
    
    # Cải thiện định dạng số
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

def load_and_preprocess_file(file_path):
    """Đọc và tiền xử lý file JSON"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Chuyển đổi thành text và tiền xử lý OCR
        data_text = json.dumps(data, ensure_ascii=False, indent=2)
        data_text = preprocess_ocr_data(data_text)
        
        return data_text, os.path.basename(file_path)
    except Exception as e:
        print(f"Lỗi đọc file {file_path}: {e}")
        return None, None

def process_single_file(file_path):
    """Xử lý một file với AI tự động phát hiện năm"""
    print(f"🔄 Đang xử lý file: {os.path.basename(file_path)}")
    
    # Đọc và tiền xử lý
    data_text, filename = load_and_preprocess_file(file_path)
    if not data_text:
        return None
    
    # Xây dựng prompt intelligent
    system_prompt, extraction_request = build_intelligent_extraction_prompt(data_text)
    response_schema = build_enhanced_schema()
    
    try:
        # Stagger nhỏ để tránh gửi 4 request đồng thời 100%
        time.sleep(random.uniform(0, API_DELAY))
        
        # Gọi API Flash với temperature thấp để đảm bảo chính xác
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=extraction_request,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                response_mime_type="application/json",
                response_schema=response_schema,
                temperature=0.1  # Tăng một chút để AI linh hoạt hơn trong việc phát hiện năm
            )
        )
        
        # Parse kết quả
        extracted_data = json.loads(response.text)
        
        # Đảm bảo metadata có đầy đủ thông tin
        if "metadata" not in extracted_data:
            extracted_data["metadata"] = {}
        
        extracted_data["metadata"]["extraction_date"] = datetime.now().isoformat()
        extracted_data["metadata"]["file_source"] = filename
        
        # Validate năm được phát hiện
        current_year = extracted_data["metadata"].get("current_year")
        previous_year = extracted_data["metadata"].get("previous_year")
        
        if not current_year or not previous_year:
            print(f"⚠️ Cảnh báo: AI không phát hiện được năm rõ ràng từ {filename}")
            # Fallback logic
            now_year = datetime.now().year
            extracted_data["metadata"]["current_year"] = now_year
            extracted_data["metadata"]["previous_year"] = now_year - 1
            extracted_data["metadata"]["confidence_level"] = "LOW"
        else:
            extracted_data["metadata"]["confidence_level"] = "HIGH"
        
        print(f"✅ Hoàn thành xử lý file: {filename}")
        print(f"   📅 Năm phát hiện: {extracted_data['metadata']['current_year']} / {extracted_data['metadata']['previous_year']}")
        return extracted_data
        
    except Exception as e:
        print(f"❌ Lỗi xử lý file {filename}: {e}")
        return None

def merge_extracted_data(results):
    """Ghép dữ liệu từ nhiều file với ưu tiên giá trị khác 0"""
    merged_data = {
        "metadata": {
            "merged_files": [],
            "merge_date": datetime.now().isoformat(),
            "current_year": None,
            "previous_year": None,
            "all_detected_years": [],
            "confidence_summary": []
        },
        "BCTC_COBAN": {},
        "THANH_KHOAN": {},
        "KET_QUA_KD": {},
        "NO_XAU": {}
    }
    
    years_seen = set()
    confidence_levels = []
    
    for result in results:
        if result and "metadata" in result:
            merged_data["metadata"]["merged_files"].append(result["metadata"]["file_source"])
            
            # Thu thập thông tin năm
            cy = result["metadata"].get("current_year")
            py = result["metadata"].get("previous_year")
            confidence = result["metadata"].get("confidence_level", "UNKNOWN")
            
            confidence_levels.append(confidence)
            
            if isinstance(cy, int):
                years_seen.add(cy)
            if isinstance(py, int):
                years_seen.add(py)
            
            # Thu thập tất cả năm được phát hiện
            detected_years = result["metadata"].get("detected_years", [])
            if detected_years:
                merged_data["metadata"]["all_detected_years"].extend(detected_years)
            
            # Ghép dữ liệu - ưu tiên giá trị khác 0
            for section in ["BCTC_COBAN", "THANH_KHOAN", "KET_QUA_KD", "NO_XAU"]:
                if section in result:
                    for key, value in result[section].items():
                        if key not in merged_data[section] or (value != 0 and merged_data[section][key] == 0):
                            merged_data[section][key] = value
    
    # Xác định năm cuối cùng từ consensus
    now_year = datetime.now().year
    valid_years = sorted([y for y in years_seen if isinstance(y, int) and 1900 <= y <= now_year], reverse=True)
    
    if valid_years:
        current = valid_years[0]
        previous = valid_years[1] if len(valid_years) > 1 else current - 1
    else:
        current = now_year
        previous = now_year - 1
    
    merged_data["metadata"]["current_year"] = current
    merged_data["metadata"]["previous_year"] = previous
    merged_data["metadata"]["confidence_summary"] = confidence_levels
    
    # Loại bỏ duplicate years
    merged_data["metadata"]["all_detected_years"] = list(set(merged_data["metadata"]["all_detected_years"]))
    
    print(f"\n📊 Tổng hợp phát hiện năm:")
    print(f"   • Tất cả năm phát hiện: {sorted(merged_data['metadata']['all_detected_years'], reverse=True)}")
    print(f"   • Năm cuối cùng chọn: {current} / {previous}")
    print(f"   • Độ tin cậy: {confidence_levels}")
    
    return merged_data

def calculate_camel_ratios(data):
    """Tính toán các chỉ số CAMEL"""
    ratios = {}
    
    bctc = data.get("BCTC_COBAN", {})
    kqkd = data.get("KET_QUA_KD", {})
    no_xau = data.get("NO_XAU", {})
    
    try:
        # NPL Ratio (Asset Quality) - %
        total_npl = (no_xau.get("no_duoi_tieu_chuan_current", 0) + 
                    no_xau.get("no_nghi_ngo_current", 0) + 
                    no_xau.get("no_mat_von_current", 0))
        cho_vay = bctc.get("cho_vay_kh_current", 0)
        if cho_vay > 0:
            ratios["NPL_Ratio"] = round((total_npl / cho_vay) * 100, 2)
        
        # Loan Loss Coverage Ratio (Asset Quality) - %
        du_phong = abs(bctc.get("du_phong_rrtc_current", 0))
        if total_npl > 0:
            ratios["LLCR"] = round((du_phong / total_npl) * 100, 2)
        
        # ROA (Earnings) - %
        ln_sau_thue = kqkd.get("ln_sau_thue_current", 0)
        avg_assets = (bctc.get("tong_tai_san_current", 0) + 
                     bctc.get("tong_tai_san_previous", 0)) / 2
        if avg_assets > 0:
            ratios["ROA"] = round((ln_sau_thue / avg_assets) * 100, 4)
        
        # ROE (Earnings) - %
        avg_equity = (bctc.get("vcs_huu_current", 0) + 
                     bctc.get("vcs_huu_previous", 0)) / 2
        if avg_equity > 0:
            ratios["ROE"] = round((ln_sau_thue / avg_equity) * 100, 2)
        
        # LDR (Liquidity) - %
        tien_gui = bctc.get("tien_gui_kh_current", 0)
        if tien_gui > 0:
            ratios["LDR"] = round((cho_vay / tien_gui) * 100, 2)
        
        # CAR (Capital Adequacy) - ước tính
        if cho_vay > 0 and avg_equity > 0:
            ratios["CAR_Estimate"] = round((avg_equity / cho_vay) * 100, 2)
            
    except Exception as e:
        print(f"Lỗi tính toán chỉ số CAMEL: {e}")
    
    return ratios

def validate_extracted_data(data):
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

# --- MAIN EXECUTION ---
print("🚀 Bắt đầu xử lý SONG SONG với AI TỰ ĐỘNG PHÁT HIỆN NĂM...")

file_paths = [os.path.join(BASE_DIR, f) for f in FILES_TO_PROCESS if os.path.exists(os.path.join(BASE_DIR, f))]

if not file_paths:
    print("❌ Không tìm thấy file nào để xử lý!")
    exit()

api_start = time.perf_counter()

# Xử lý SONG SONG với ThreadPoolExecutor (4 workers)
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
    future_to_file = {executor.submit(process_single_file, fp): fp for fp in file_paths}
    results = []
    for fut in concurrent.futures.as_completed(future_to_file):
        res = fut.result()
        if res:
            results.append(res)

api_end = time.perf_counter()

if not results:
    print("❌ Không có dữ liệu nào được trích xuất thành công!")
    exit()

print(f"\n✅ Đã xử lý thành công {len(results)}/{len(file_paths)} file")

# Ghép dữ liệu
print("🔗 Đang ghép dữ liệu từ các file...")
merged_data = merge_extracted_data(results)

# Validate dữ liệu
validate_extracted_data(merged_data)

# Tính toán chỉ số CAMEL
print("\n📊 Đang tính toán chỉ số CAMEL...")
camel_ratios = calculate_camel_ratios(merged_data)
merged_data["CAMEL_RATIOS"] = camel_ratios

# Hiển thị kết quả
total_end = time.perf_counter()

print("\n" + "="*80)
print("📋 KẾT QUẢ TRÍCH XUẤT VỚI AI TỰ ĐỘNG PHÁT HIỆN NĂM")
print("="*80)

print(f"\n📊 Chỉ số CAMEL:")
for ratio_name, value in camel_ratios.items():
    print(f"   • {ratio_name}: {value}%")

print(f"\n⏱️  Báo cáo thời gian:")
print(f"   • Thời gian xử lý API: {api_end - api_start:.3f} giây")
print(f"   • Tổng thời gian: {total_end - start_time:.3f} giây")

# Lưu kết quả
output_file = os.path.join(BASE_DIR, "camel_analysis_result_v4_parallel.json")
try:
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(merged_data, f, indent=4, ensure_ascii=False)
    print(f"\n💾 Đã lưu kết quả vào: {output_file}")
except Exception as e:
    print(f"❌ Lỗi lưu file: {e}")

print("\n🎯 Hoàn thành!")