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

# API throttling cho Flash model (có thể xử lý song song)
API_DELAY = 0.0  # Flash model có rate limit cao hơn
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

def build_enhanced_prompt(data_text, years):
    """Xây dựng prompt chi tiết để extract chính xác dữ liệu"""
    current_year, previous_year = years[0], years[1]
    
    system_prompt = (
        "Bạn là một chuyên gia phân tích báo cáo tài chính ngân hàng Việt Nam. "
        "Nhiệm vụ của bạn là trích xuất CHÍNH XÁC các chỉ tiêu tài chính từ dữ liệu được gửi lên, không bịa giá trị."
        "QUAN TRỌNG: "
        "- Trong đây là dữ liệu được DocumentAI đọc từ 1 loạt ảnh gồm nhiều bảng biểu và nén lại 1 đoạn text lưu json có nhiều cột bảng biểu yêu cầu trích xuất dữ liệu chính xác từng cột "
        "- Tất cả giá trị phải được chuyển đổi sang Triệu đồng (loại bỏ 3 số 0 cuối nếu có) "
        "- Giá trị âm (trong ngoặc đơn) giữ nguyên dấu âm "
        "- Nếu không tìm thấy dữ liệu, trả về 0 "
        "- Làm sạch tất cả ký tự không phải số và chuyển thành integer"
    )
    
    extraction_request = f"""
Hãy trích xuất CHÍNH XÁC các chỉ tiêu tài chính sau từ báo cáo cho 2 kỳ: {current_year} và {previous_year}:

A. BÁO CÁO TÌNH HÌNH TÀI CHÍNH (Bảng cân đối kế toán):
1. TỔNG TÀI SẢN CÓ (Tổng cộng tài sản)
2. Cho vay khách hàng (Tổng) - tìm trong mục "Cho vay khách hàng"  
3. Dự phòng rủi ro cho vay khách hàng (giá trị âm trong ngoặc đơn)
4. Tiền gửi của Khách hàng (trong mục Nợ phải trả)
5. Tổng Nguồn Vốn Chủ Sở Hữu (Vốn và các quỹ)
6. Tiền mặt, vàng bạc, đá quý
7. Tiền gửi tại NHNN
8. Chứng khoán kinh doanh

B. BÁO CÁO KẾT QUẢ HOẠT ĐỘNG (theo quý/giai đoạn):
9. Thu nhập lãi và các khoản thu nhập tương tự
10. Chi phí lãi và các khoản chi phí tương tự
11. Lãi Thuần từ Hoạt động dịch vụ
12. Lãi/Lỗ Thuần từ Hoạt động kinh doanh ngoại hối
13. Chi phí Hoạt động (Tổng)
14. Chi phí Dự phòng Rủi ro Tín dụng
15. Lợi nhuận Kế toán trước thuế
16. Lợi nhuận sau thuế TNDN

C. PHÂN TÍCH CHẤT LƯỢNG NỢ (theo nhóm nợ):
17. Nợ dưới tiêu chuẩn (Nhóm 3)
18. Nợ nghi ngờ (Nhóm 4)  
19. Nợ có khả năng mất vốn (Nhóm 5)

VÍ DỤ ĐỊNH DẠNG DỮ LIỆU MONG MUỐN:
- Tổng Tài sản: 2.469.863.401 triệu đồng → 2469863401
- Dự phòng: (38.269.013) triệu đồng → -38269013
- Chi phí lãi: (17.208.997) triệu đồng → -17208997

DỮ LIỆU BÁO CÁO: {data_text}
"""
    
    return system_prompt, extraction_request, current_year, previous_year

def build_standardized_schema():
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

def load_and_preprocess_file(file_path):
    """Đọc và tiền xử lý file JSON"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Chuyển đổi thành text 
        data_text = json.dumps(data, ensure_ascii=False, indent=2)
        
            
        return data_text, os.path.basename(file_path)
    except Exception as e:
        print(f"Lỗi đọc file {file_path}: {e}")
        return None, None

def process_single_file(file_path):
    """Xử lý một file với rate limiting nhẹ cho Flash model"""
    print(f"🔄 Đang xử lý file: {os.path.basename(file_path)}")
    
    # Đọc và tiền xử lý
    data_text, filename = load_and_preprocess_file(file_path)
    if not data_text:
        return None
    
    # Phát hiện năm và xây dựng prompt
    years = extract_years_from_data(data_text)
    system_prompt, extraction_request, current_year, previous_year = build_enhanced_prompt(data_text, years)
    response_schema = build_standardized_schema()
    
    try:
        # Rate limiting nhẹ cho Flash model
        global _last_api_call_time
        with _api_lock:
            now = time.monotonic()
            elapsed = now - _last_api_call_time
            if elapsed < API_DELAY:
                wait_time = API_DELAY - elapsed
                time.sleep(wait_time)
            _last_api_call_time = time.monotonic()
        
        # Gọi API Flash
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=extraction_request,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                response_mime_type="application/json",
                response_schema=response_schema,
                temperature=0.1  # Giảm temperature để kết quả ổn định hơn
            )
        )
        
        # Parse kết quả
        extracted_data = json.loads(response.text)
        
        # Thêm metadata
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
    """Ghép dữ liệu từ nhiều file"""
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
            merged_data["metadata"]["merged_files"].append(result["metadata"]["file_source"])
            
            # Lấy năm từ file đầu tiên
            if merged_data["metadata"]["current_year"] is None:
                merged_data["metadata"]["current_year"] = result["metadata"]["current_year"]
                merged_data["metadata"]["previous_year"] = result["metadata"]["previous_year"]
            
            # Ghép dữ liệu từ từng section (ưu tiên giá trị khác 0)
            for section in ["BCTC_COBAN", "THANH_KHOAN", "KET_QUA_KD", "NO_XAU"]:
                if section in result:
                    for key, value in result[section].items():
                        # Chỉ cập nhật nếu giá trị mới khác 0 hoặc chưa có giá trị
                        if value != 0 or key not in merged_data[section]:
                            merged_data[section][key] = value
    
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
        du_phong = abs(bctc.get("du_phong_rrtc_current", 0))  # Chuyển thành giá trị dương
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
        
        # CAR (Capital Adequacy) - ước tính đơn giản
        if cho_vay > 0 and avg_equity > 0:
            ratios["CAR_Estimate"] = round((avg_equity / cho_vay) * 100, 2)
            
    except Exception as e:
        print(f"Lỗi tính toán chỉ số CAMEL: {e}")
    
    return ratios

# --- MAIN EXECUTION ---
print("🚀 Bắt đầu xử lý SONG SONG 4 file với Gemini Flash...")

file_paths = [os.path.join(BASE_DIR, f) for f in FILES_TO_PROCESS if os.path.exists(os.path.join(BASE_DIR, f))]

if not file_paths:
    print("❌ Không tìm thấy file nào để xử lý!")
    exit()

api_start = time.perf_counter()

# Xử lý SONG SONG với ThreadPoolExecutor
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
    results = list(executor.map(process_single_file, file_paths))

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

# Hiển thị dữ liệu quan trọng
print(f"\n💰 Dữ liệu tài chính chính:")
current_year = merged_data['metadata']['current_year']
previous_year = merged_data['metadata']['previous_year']

bctc = merged_data.get("BCTC_COBAN", {})
print(f"   • Tổng tài sản {current_year}: {bctc.get('tong_tai_san_current', 0):,} triệu đồng")
print(f"   • Tổng tài sản {previous_year}: {bctc.get('tong_tai_san_previous', 0):,} triệu đồng")
print(f"   • Cho vay KH {current_year}: {bctc.get('cho_vay_kh_current', 0):,} triệu đồng")
print(f"   • Vốn chủ sở hữu {current_year}: {bctc.get('vcs_huu_current', 0):,} triệu đồng")

print(f"\n📊 Chỉ số CAMEL:")
for ratio_name, value in camel_ratios.items():
    print(f"   • {ratio_name}: {value}%")

print(f"\n⏱️  Báo cáo thời gian:")
print(f"   • Thời gian xử lý API: {api_end - api_start:.3f} giây")
print(f"   • Tổng thời gian: {total_end - start_time:.3f} giây")

# Lưu kết quả
output_file = os.path.join(BASE_DIR, "camel_analysis_result_2.5_flash.json")
try:
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(merged_data, f, indent=4, ensure_ascii=False)
    print(f"\n💾 Đã lưu kết quả vào: {output_file}")
except Exception as e:
    print(f"❌ Lỗi lưu file: {e}")

print("\n🎯 Hoàn thành!")