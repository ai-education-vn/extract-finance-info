import json
import os
import re

# 1. Định nghĩa tên tệp
file_name = "extracted_document_001-015.json"

def process_financial_report(file_path):
    """
    Đọc JSON, làm sạch ký tự \\n, và cố gắng định dạng lại các bảng dữ liệu.
    """
    if not os.path.exists(file_path):
        return f"Lỗi: Không tìm thấy tệp {file_path}. Vui lòng kiểm tra lại đường dẫn."

    try:
        # Đọc nội dung tệp JSON
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        raw_text = data.get("text")
        if not raw_text:
            return "Lỗi: Không tìm thấy khóa 'text' trong tệp JSON. Vui lòng kiểm tra cấu trúc tệp."

        # 2. Bước 1: Làm sạch cơ bản các ký tự mã hóa xuống dòng và thừa
        cleaned_text = raw_text.replace('\\n', '\n').replace('\\"', '').replace('\r\n', '\n').strip()
        
        # Tách văn bản thành các dòng riêng biệt
        lines = cleaned_text.split('\n')
        
        formatted_output = []
        is_in_table_section = False
        
        # Tiêu đề giả định cho các bảng tài chính (giúp định hướng đầu ra)
        TABLE_HEADERS = "| CHỈ TIÊU | STT | TM | 31/03/2025 | 31/12/2024 (Kiểm toán) |"
        
        # 3. Bước 2: Phân tích từng dòng để định dạng lại
        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Heuristics (Quy tắc gợi ý) để phát hiện BẮT ĐẦU khu vực Bảng Tài chính
            # Tên các bảng luôn đứng đầu
            if "BÁO CÁO TÌNH HÌNH TÀI CHÍNH HỢP NHẤT" in line or \
               "BÁO CÁO KẾT QUẢ HOẠT ĐỘNG HỢP NHẤT" in line or \
               "BÁO CÁO LƯU CHUYỂN TIỀN TỆ HỢP NHẤT" in line:
                
                is_in_table_section = True
                formatted_output.append("\n" + "=" * 80)
                formatted_output.append(f"## {line.upper()}")
                formatted_output.append("=" * 80 + "\n")
                formatted_output.append(" *Định dạng này là kết quả của việc phân tách tự động, có thể không hoàn toàn chính xác.*")
                formatted_output.append(TABLE_HEADERS)
                formatted_output.append("-" * 80)
                continue
            
            # Heuristics để phát hiện KẾT THÚC khu vực Bảng Tài chính
            if "*****" in line or "THUYẾT MINH BÁO CÁO TÀI CHÍNH" in line:
                is_in_table_section = False
                formatted_output.append("-" * 80)
                formatted_output.append(f"\n## {line}\n")
                continue
            
            
            # Xử lý khi đang ở trong khu vực bảng
            if is_in_table_section:
                # Cố gắng tách dòng bảng bằng regex: tìm chuỗi chữ + số + số lớn (triệu đồng)
                # Dữ liệu tài chính thường có format: [Tên chỉ tiêu] [Số liệu 1] [Số liệu 2]
                
                # Regex cơ bản tìm các nhóm số (có dấu chấm hoặc dấu phẩy phân cách hàng nghìn)
                # Sẽ tách ra các cột chỉ tiêu và cột số liệu
                match = re.split(r'(\d[\d\.\,]{3,})', line)
                
                # Lọc và ghép các phần lại, cố gắng tạo ra định dạng bảng
                processed_parts = [part.strip() for part in match if part.strip()]
                
                if len(processed_parts) > 1:
                    # Nếu tìm thấy ít nhất 1 số lớn, định dạng thành hàng bảng (tối đa 5 cột)
                    # Mục tiêu: [Chỉ tiêu] | [STT/TM] | [Giai đoạn 1] | [Giai đoạn 2]
                    
                    # Cố gắng căn chỉnh cột Chỉ tiêu (thường là cột dài nhất)
                    item = processed_parts[0]
                    # Ghép các số liệu còn lại
                    data_columns = " | ".join(processed_parts[1:])
                    
                    # Thêm vào đầu ra với ký tự phân cách |
                    formatted_output.append(f"| {item:<45} | {data_columns}")
                    
                else:
                    # Nếu không tìm thấy số liệu, đây có thể là tiêu đề hoặc dòng phụ
                    formatted_output.append(line)
            
            # Xử lý khi đang ở khu vực văn bản thuyết minh
            else:
                formatted_output.append(line)


        return '\n'.join(formatted_output)
    except Exception as e:
        return f"Lỗi khi xử lý tệp {file_path}: {e}"

# Thực thi hàm và in ra kết quả
result_text = process_financial_report(file_name)

# In kết quả đã được làm sạch và định dạng sơ bộ
print(result_text)