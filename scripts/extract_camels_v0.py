import json
import os
import time
import asyncio
import concurrent.futures
from datetime import datetime
import re
from google import genai
from google.genai import types
import threading

# --- KHỞI TẠO VÀ CẤU HÌNH ---
try:
    client = genai.Client(api_key="AIzaSyBjv0HuFL4mEPw6Rez1HNPDW4s8iY2aKh0")
except Exception as e:
    print(f"Lỗi khởi tạo Gemini Client: {e}")
    exit()

# API throttling
API_DELAY = .0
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

def extract_years_from_data(data_text):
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

def build_dynamic_prompt(data_text, years):
    """Xây dựng prompt động dựa trên các năm phát hiện được"""
    current_year, previous_year = years[0], years[1]
    
    system_prompt = (
        "Bạn là một chuyên gia phân tích tài chính ngân hàng. "
        "Nhiệm vụ của bạn là trích xuất các chỉ tiêu tài chính quan trọng phục vụ cho việc tính toán hệ số CAMEL. "
        "Tự động phát hiện và trích xuất dữ liệu cho các năm có trong báo cáo. "
        "LƯU Ý: Tất cả các giá trị số phải được làm sạch và chuyển đổi sang kiểu số nguyên. "
        "Đơn vị tính là Triệu đồng. "
        "Nếu không tìm thấy dữ liệu cho một chỉ tiêu nào đó, hãy trả về 0."
    )
    
    extraction_request = f"""
Hãy trích xuất các chỉ tiêu tài chính sau từ DỮ LIỆU BÁO CÁO TÀI CHÍNH cho năm hiện tại ({current_year}) và năm trước ({previous_year}):

A. Báo cáo Tình hình Tài chính (Bảng Cân đối Kế toán):
1. TỔNG TÀI SẢN CÓ
2. Cho vay khách hàng (Tổng)
3. Dự phòng rủi ro cho vay khách hàng
4. Tiền gửi của khách hàng
5. Vốn và các quỹ (Tổng nguồn vốn chủ sở hữu)
6. Tiền mặt, vàng bạc, đá quý
7. Tiền gửi tại NHNN
8. Chứng khoán kinh doanh

B. Báo cáo Kết quả Hoạt động:
9. Thu nhập lãi và các khoản thu nhập tương tự
10. Chi phí lãi và các khoản chi phí tương tự 
11. Lãi Thuần từ HĐ Dịch vụ
12. Lãi/Lỗ Thuần từ HĐ Kinh doanh ngoại hối
13. Chi phí Hoạt động (Tổng)
14. Chi phí Dự phòng Rủi ro Tín dụng 
15. Tổng lợi nhuận trước thuế
16. Lợi nhuận sau thuế TNDN

C. Phân loại Nợ - Nợ xấu:
17. Nợ dưới tiêu chuẩn (Nhóm 3)
18. Nợ nghi ngờ (Nhóm 4)
19. Nợ có khả năng mất vốn (Nhóm 5)

DỮ LIỆU: {data_text}
"""
    
    return system_prompt, extraction_request, current_year, previous_year

def build_standardized_schema():
    """Xây dựng schema cố định với current_year và previous_year"""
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

def load_and_preprocess_file(file_path):
    """Đọc và tiền xử lý file JSON"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Chuyển đổi thành text và giới hạn kích thước để tránh quá tải API
        data_text = json.dumps(data, ensure_ascii=False, indent=2)
        
        # Nếu dữ liệu quá lớn, cắt bớt (giữ lại 150KB đầu)
        if len(data_text) > 150000:
            data_text = data_text[:150000] + "..."
            
        return data_text, os.path.basename(file_path)
    except Exception as e:
        print(f"Lỗi đọc file {file_path}: {e}")
        return None, None

def process_single_file(file_path):
    """Xử lý một file đơn lẻ với rate limiting"""
    print(f"Đang xử lý file: {os.path.basename(file_path)}")
    
    # Đọc và tiền xử lý
    data_text, filename = load_and_preprocess_file(file_path)
    if not data_text:
        return None
    
    # Phát hiện năm và xây dựng prompt động
    years = extract_years_from_data(data_text)
    system_prompt, extraction_request, current_year, previous_year = build_dynamic_prompt(data_text, years)
    response_schema = build_standardized_schema()
    
    try:
        # API Rate Limiting - đảm bảo khoảng cách 30s giữa các requests
        global _last_api_call_time
        with _api_lock:
            now = time.monotonic()
            elapsed = now - _last_api_call_time
            if elapsed < API_DELAY:
                wait_time = API_DELAY - elapsed
                print(f"⏳ Đợi {wait_time:.1f}s để tránh rate limit...")
                time.sleep(wait_time)
            _last_api_call_time = time.monotonic()
        
        # Gọi API
        response = client.models.generate_content(
            model='gemini-2.5-pro',
            contents=extraction_request,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                response_mime_type="application/json",
                response_schema=response_schema
            )
        )
        
        # Parse kết quả
        extracted_data = json.loads(response.text)
        
        # Thêm metadata chuẩn
        extracted_data["metadata"] = {
            "current_year": current_year,
            "previous_year": previous_year,
            "extraction_date": datetime.now().isoformat(),
            "file_source": filename
        }
        
        print(f"✅ Hoàn thành xử lý file: {filename}")
        return extracted_data
        
    except Exception as e:
        print(f"❌ Lỗi xử lý file {filename}: {e}")
        return None

def merge_extracted_data(results):
    """Ghép dữ liệu từ nhiều file với schema chuẩn"""
    merged_data = {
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
    
    for result in results:
        if result and "metadata" in result:
            # Thêm thông tin file nguồn
            merged_data["metadata"]["merged_files"].append(result["metadata"]["file_source"])
            
            # Lấy năm từ file đầu tiên
            if merged_data["metadata"]["current_year"] is None:
                merged_data["metadata"]["current_year"] = result["metadata"]["current_year"]
                merged_data["metadata"]["previous_year"] = result["metadata"]["previous_year"]
            
            # Ghép dữ liệu từ từng section
            for section in ["BCTC_COBAN", "THANH_KHOAN", "KET_QUA_KD", "NO_XAU"]:
                if section in result:
                    merged_data[section].update(result[section])
    
    return merged_data

def calculate_camel_ratios(data):
    """Tính toán các chỉ số CAMEL từ dữ liệu đã trích xuất"""
    ratios = {}
    
    bctc = data.get("BCTC_COBAN", {})
    kqkd = data.get("KET_QUA_KD", {})
    no_xau = data.get("NO_XAU", {})
    
    try:
        # NPL Ratio (Asset Quality)
        total_npl = (no_xau.get("no_duoi_tieu_chuan_current", 0) + 
                    no_xau.get("no_nghi_ngo_current", 0) + 
                    no_xau.get("no_mat_von_current", 0))
        cho_vay = bctc.get("cho_vay_kh_current", 0)
        if cho_vay > 0:
            ratios["NPL_Ratio"] = round((total_npl / cho_vay) * 100, 2)
        
        # LLCR (Asset Quality)
        du_phong = bctc.get("du_phong_rrtc_current", 0)
        if total_npl > 0:
            ratios["LLCR"] = round((du_phong / total_npl) * 100, 2)
        
        # ROA (Earnings)
        ln_sau_thue = kqkd.get("ln_sau_thue_current", 0)
        avg_assets = (bctc.get("tong_tai_san_current", 0) + 
                     bctc.get("tong_tai_san_previous", 0)) / 2
        if avg_assets > 0:
            ratios["ROA"] = round((ln_sau_thue / avg_assets) * 100, 2)
        
        # ROE (Earnings)
        avg_equity = (bctc.get("vcs_huu_current", 0) + 
                     bctc.get("vcs_huu_previous", 0)) / 2
        if avg_equity > 0:
            ratios["ROE"] = round((ln_sau_thue / avg_equity) * 100, 2)
        
        # LDR (Liquidity)
        tien_gui = bctc.get("tien_gui_kh_current", 0)
        if tien_gui > 0:
            ratios["LDR"] = round((cho_vay / tien_gui) * 100, 2)
            
    except Exception as e:
        print(f"Lỗi tính toán chỉ số CAMEL: {e}")
    
    return ratios

# --- MAIN EXECUTION ---
print("🚀 Bắt đầu xử lý tuần tự 4 file (với rate limiting)...")

# Xử lý tuần tự để tránh rate limit
file_paths = [os.path.join(BASE_DIR, f) for f in FILES_TO_PROCESS if os.path.exists(os.path.join(BASE_DIR, f))]

if not file_paths:
    print("❌ Không tìm thấy file nào để xử lý!")
    exit()

api_start = time.perf_counter()

# Xử lý tuần tự thay vì song song để tránh rate limit
results = []
for file_path in file_paths:
    result = process_single_file(file_path)
    results.append(result)

api_end = time.perf_counter()

# Lọc kết quả hợp lệ
valid_results = [r for r in results if r is not None]

if not valid_results:
    print("❌ Không có dữ liệu nào được trích xuất thành công!")
    exit()

print(f"\n✅ Đã xử lý thành công {len(valid_results)}/{len(file_paths)} file")

# Ghép dữ liệu
print("🔗 Đang ghép dữ liệu từ các file...")
merged_data = merge_extracted_data(valid_results)

# Tính toán chỉ số CAMEL
print("📊 Đang tính toán chỉ số CAMEL...")
camel_ratios = calculate_camel_ratios(merged_data)
merged_data["CAMEL_RATIOS"] = camel_ratios

# Hiển thị kết quả
total_end = time.perf_counter()

print("\n" + "="*80)
print("📋 KẾT QUẢ TRÍCH XUẤT VÀ TÍNH TOÁN CAMEL")
print("="*80)

print(f"\n🗂️  Metadata:")
print(f"   • Các file đã xử lý: {', '.join(merged_data['metadata']['merged_files'])}")
print(f"   • Năm hiện tại: {merged_data['metadata']['current_year']}")
print(f"   • Năm trước: {merged_data['metadata']['previous_year']}")

print(f"\n📊 Chỉ số CAMEL:")
for ratio_name, value in camel_ratios.items():
    print(f"   • {ratio_name}: {value}%")

print(f"\n⏱️  Báo cáo thời gian:")
print(f"   • Thời gian xử lý API: {api_end - api_start:.3f} giây")
print(f"   • Tổng thời gian: {total_end - start_time:.3f} giây")

# Lưu kết quả
output_file = os.path.join(BASE_DIR, "camel_analysis_result.json")
try:
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(merged_data, f, indent=4, ensure_ascii=False)
    print(f"\n💾 Đã lưu kết quả vào: {output_file}")
except Exception as e:
    print(f"❌ Lỗi lưu file: {e}")

print("\n🎯 Hoàn thành!")