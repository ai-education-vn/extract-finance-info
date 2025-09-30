import os
import json
import pathlib
from google import genai
from google.genai import types

os.environ["GOOGLE_API_KEY"] 
client = genai.Client()

def pdf_to_json(pdf_path, output_path=None):
    """
    Convert PDF to JSON using Gemini API
    
    Args:
        pdf_path (str): Path to PDF file
        output_path (str): Path to save JSON output (optional)
    
    Returns:
        dict: Extracted data in JSON format
    """
    try:
        # Đọc file PDF
        filepath = pathlib.Path(pdf_path)
        if not filepath.exists():
            raise FileNotFoundError(f"File không tồn tại: {pdf_path}")
        
        # Prompt để extract dữ liệu thành JSON
        prompt = """
        Chuyển toàn bộ nội dung trong báo cáo sang cấu trúc định JSON. Hầu hết dữ liệu trong đó là ảnh nên hãy cố gắng extract toàn bộ
        """
        
        # Gọi Gemini API
        print("Đang xử lý PDF với Gemini API...")
        response = client.models.generate_content(
            model="gemini-2.5-flash",  # Sử dụng model mới nhất
            contents=[
                types.Part.from_bytes(
                    data=filepath.read_bytes(),
                    mime_type='application/pdf',
                ),
                prompt
            ]
        )
        
        # Parse response thành JSON
        try:
            # Lấy text response và parse JSON
            response_text = response.text.strip()
            
            # Loại bỏ markdown formatting nếu có
            if response_text.startswith('```json'):
                response_text = response_text[7:-3]
            elif response_text.startswith('```'):
                response_text = response_text[3:-3]
            
            json_data = json.loads(response_text)
            
            # Lưu file JSON nếu có output_path
            if output_path:
                with open(output_path, 'w', encoding='utf-8') as f:
                    json.dump(json_data, f, ensure_ascii=False, indent=2)
                print(f"JSON đã được lưu tại: {output_path}")
            
            return json_data
            
        except json.JSONDecodeError as e:
            print(f"Lỗi parse JSON: {e}")
            print(f"Response text: {response.text}")
            return {"error": "Cannot parse response as JSON", "raw_response": response.text}
        
    except Exception as e:
        print(f"Lỗi xử lý PDF: {e}")
        return {"error": str(e)}

def test_pdf_conversion():
    """Test function để thử nghiệm"""
    # Thay đổi đường dẫn file PDF của bạn
    pdf_file = "demo.pdf"  # Đổi thành demo.pdf
    json_file = "output.json"
    
    print("=== Test PDF to JSON Conversion ===")
    
    # Kiểm tra file tồn tại
    if not pathlib.Path(pdf_file).exists():
        print(f"Vui lòng đặt file PDF có tên '{pdf_file}' vào thư mục hiện tại")
        return
    
    # Convert PDF to JSON
    result = pdf_to_json(pdf_file, json_file)
    
    # Hiển thị kết quả
    print("\n=== Kết quả JSON ===")
    print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    test_pdf_conversion()