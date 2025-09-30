# extract-finance-info — Hướng dẫn chạy

Mục tiêu: chuyển đổi PDF sang JSON bằng model Gemini (trong `main.py`) và/hoặc sử dụng Google Document AI (trong `ocr.py`, `process_document_sample.py`, `batch_process_documents_sample.py`).

Yêu cầu
- Python 3.8+ (khuyến nghị 3.10+)
- pip
- Tài khoản Google Cloud và project đã bật Document AI
- (Tuỳ dùng Gemini API) API key cho Google GenAI (GOOGLE_API_KEY) hoặc credential hợp lệ

1) Tạo và kích hoạt virtualenv
```bash
python -m venv .venv
# macOS / Linux
source .venv/bin/activate
# Windows (cmd)
.venv\Scripts\activate
```

2) Cài đặt package Python

```bash
pip install -r requirements.txt
pip install google-genai
```

3) Cài đặt Google Cloud SDK (gcloud) & đăng nhập
- Tải và cài theo hướng dẫn chính thức: https://cloud.google.com/sdk/docs/install
- Sau khi cài, đăng nhập:
```
gcloud auth application-default login
```

main.py — Gemini PDF -> JSON (main.pdf_to_json, main.test_pdf_conversion)
ocr.py — Document AI single-file (ocr.process_document_sample)
process_document_sample.py — Document AI single-file sample (process_document_sample.process_document_sample)
batch_process_documents_sample.py — Batch processing via GCS (batch_process_documents_sample.batch_process_documents, batch_process_documents_sample.upload_to_gcs)
requirements.txt — thư viện cần cài
.env.example — mẫu khóa môi trường
demo.pdf — file demo để test
