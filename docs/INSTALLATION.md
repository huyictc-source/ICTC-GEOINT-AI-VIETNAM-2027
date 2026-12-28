# Hướng dẫn Cài đặt & Vận hành — ICTC GEOINT AI VIETNAM PROFESSIONAL 2027

## 1. Yêu cầu Hệ thống
- **Python:** 3.11 hoặc 3.12+
- **Node.js:** 20+ (khuyên dùng Node 22+ / npm 10+)
- **Hệ điều hành:** Windows 10/11, Linux (Ubuntu 22.04+/24.04+), hoặc macOS.

---

## 2. Cài đặt & Chạy Backend (Python FastAPI)

### Trên Windows (PowerShell)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### Trên Linux / macOS
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Kiểm tra API đang chạy: mở `http://127.0.0.1:8000/docs` (Swagger UI) hoặc `http://127.0.0.1:8000/api/v1/health`.

---

## 3. Cài đặt & Chạy Frontend (Next.js)

Mở một cửa sổ terminal thứ hai:
```powershell
cd frontend
Copy-Item .env.example .env.local
npm install
npm run dev
```

Truy cập giao diện web tiếng Việt tại: **http://localhost:3000**

---

## 4. Cài đặt Tùy chọn (OCR Cục bộ & Mô hình AI Định vị)

### Bật OCR tự động (Agent A05)
Chọn **một** trong hai phương án mã nguồn mở:
- **Phương án A (Khuyên dùng cho tiếng Việt — PaddleOCR):**
  ```bash
  pip install paddlepaddle paddleocr
  ```
- **Phương án B (Nhẹ — Tesseract OCR):**
  Cài phần mềm `Tesseract OCR` kèm gói ngôn ngữ `vie`, sau đó:
  ```bash
  pip install pytesseract
  ```
Sau khi cài, khởi động lại Backend — `GET /api/v1/health` sẽ tự động hiển thị `ocr_engine_detected: "paddleocr"` hoặc `"pytesseract"`.

### Nâng cấp CSDL lên PostgreSQL + PostGIS + pgvector
Chạy tệp `database/schema.sql` trên máy chủ PostgreSQL 16 có cài sẵn extension `postgis` và `vector`, sau đó cập nhật biến môi trường `GEOINT_DATABASE_URL` trong `backend/.env`.

---

## 5. Chạy Bộ Kiểm thử Tự động

```powershell
# Kiểm thử Backend (pytest)
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -v

# Kiểm thử kiểu dữ liệu & Build Production Frontend
cd frontend
npm run typecheck
npm run build
```
