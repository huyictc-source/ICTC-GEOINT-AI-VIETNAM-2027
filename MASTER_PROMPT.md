# MASTER_PROMPT — ICTC GEOINT AI VIETNAM PROFESSIONAL 2027

> **Mục đích:** Tài liệu điều phối chuẩn để tiếp tục phát triển, nâng cấp và kiểm thử dự án **ICTC GEOINT AI VIETNAM PROFESSIONAL 2027** bằng **Antigravity**, **Codex**, hoặc các coding agent tương thích.

---

## 1. Bối cảnh & Tầm nhìn Dự án

**ICTC GEOINT AI VIETNAM PROFESSIONAL 2027** là nền tảng phân tích và định vị thông tin địa không gian từ hình ảnh (Image GEOINT / OSINT) chuyên biệt cho lãnh thổ Việt Nam, ưu tiên **100% mã nguồn mở**, **bảo vệ quyền riêng tư theo thiết kế (Privacy-by-Design)** và **trung thực tuyệt đối về năng lực (No Fake Features)**.

### Nguyên tắc Bất biến (Hard Constraints)
1. **KHÔNG TẠO CHỨC NĂNG GIẢ (Zero Mock / Zero Hallucination):**
   - Không bao giờ sinh tọa độ GPS ngẫu nhiên, văn bản OCR giả lập hoặc điểm tin cậy ảo khi thiếu mô hình/dữ liệu.
   - Mọi tác tử phải khai báo rõ `capability_mode`: `live` (thuật toán chạy thật), `hybrid` (chạy thuật toán cục bộ + cổng mở rộng ML/VLM), hoặc `plugin_ready` (chờ nạp trọng số/API opt-in).
2. **BẢO VỆ QUYỀN RIÊNG TƯ (Privacy-First):**
   - Mặc định `privacy_mode = True`: **không lưu tệp ảnh gốc** xuống đĩa/CSDL, **không gửi ảnh hay truy vấn ra dịch vụ bên ngoài** trừ khi chuyên viên chủ động bật opt-in (`enable_live_osint = True`).
   - Hỗ trợ công cụ xóa sạch EXIF (`/api/v1/tools/strip-exif`) và cảnh báo PII (số điện thoại di động cá nhân, chuỗi 12 số CCCD).
3. **ƯU TIÊN MÃ NGUỒN MỞ:**
   - Backend: Python 3.12+, FastAPI, Pillow, NumPy, SQLAlchemy, PaddleOCR/Tesseract (tùy chọn), GeoCLIP/StreetCLIP/Ollama Qwen2.5-VL (tùy chọn), PostGIS + pgvector (production).
   - Frontend: Next.js (App Router, TypeScript), Tailwind CSS v4, Leaflet + OpenStreetMap (WGS84, không yêu cầu API key thương mại).
4. **GIAO DIỆN & BÁO CÁO TIẾNG VIỆT CHUYÊN NGHIỆP:**
   - Thuật ngữ địa lý, hành chính, pháp y ảnh và báo cáo Markdown chuẩn tiếng Việt rõ ràng, dễ kiểm toán.

---

## 2. Cấu trúc Kho mã nguồn Hiện tại

```text
.
├── backend/
│   ├── app/
│   │   ├── main.py                     # FastAPI endpoints (/health, /agents, /analyze, /geo-brain, /tools/solar, /tools/strip-exif, /cases)
│   │   ├── core/config.py              # Cấu hình Pydantic Settings (prefix GEOINT_)
│   │   ├── data/vietnam_geo_brain.py   # Vietnam Geo Brain (63 tỉnh/thành, biển số 11-99, mã vùng 02x, quốc lộ, sinh thái)
│   │   ├── models/schemas.py           # Pydantic v2 contracts
│   │   ├── services/
│   │   │   ├── image_forensics.py      # EXIF/GPS, SHA-256, dHash, ELA, ExG vegetation, basalt soil, skyline, haze
│   │   │   ├── solar_math.py           # Phương trình thiên văn NOAA thuần Python
│   │   │   ├── ocr_service.py          # Bộ nhận diện OCR tự động (PaddleOCR -> Tesseract -> EasyOCR)
│   │   │   └── database.py             # SQLAlchemy Async SQLite (mở rộng sang PostgreSQL/PostGIS)
│   │   └── agents/                     # Kiến trúc 20 AI Agent (4 tầng)
│   └── tests/                          # Bộ kiểm thử pytest
├── frontend/                           # Next.js 15 + TypeScript + Tailwind v4 + Leaflet OSM
├── database/schema.sql                 # Schema PostgreSQL + PostGIS + pgvector cho bản Production
├── rules/                              # Bộ quy tắc kỹ thuật & quyền riêng tư cho AI coding agent
├── docs/                               # Nghiên cứu mã nguồn mở, kiến trúc 20 agent, hướng dẫn cài đặt
├── SKILL.md                            # Kỹ năng vận hành cho Antigravity / Codex
└── MASTER_PROMPT.md                    # Tài liệu này
```

---

## 3. Lộ trình Nâng cấp Tiếp theo (Prompt Tasks cho Antigravity / Codex)

Khi giao việc cho Antigravity hoặc Codex, hãy chọn từng hạng mục độc lập dưới đây và yêu cầu giữ nguyên quy tắc `rules/geoint-integrity.md` và vượt qua toàn bộ `pytest` + `npm run build`:

1. **P1 — Nâng cấp OCR cục bộ (Agent A05):** Tích hợp Docker image cài sẵn `paddleocr` (mô hình `vi`) và `tesseract-ocr-vie`, bổ sung tiền xử lý ảnh (deskew, contrast CLAHE) và tọa độ bounding box của từng dòng chữ.
2. **P2 — Nâng cấp Định vị Thị giác (Agent A16):** Triển khai adapter chạy thật cho `GeoCLIP` (PyTorch) và `Ollama Qwen2.5-VL` cục bộ, có timeout, kiểm tra health endpoint, và trả về top-K tọa độ kèm điểm cosine similarity thực tế.
3. **P3 — Nâng cấp Cơ sở dữ liệu Production (PostGIS + pgvector):** Chuyển từ SQLite mặc định sang PostgreSQL 16 + PostGIS + pgvector bằng `database/schema.sql`, nạp dữ liệu OpenStreetMap Vietnam PBF (cấp xã/phường, mạng đường bộ, POI).
4. **P4 — Nâng cấp Pháp y & Ẩn danh (Agents A01 & A03):** Tích hợp mô hình phát hiện khuôn mặt & biển số mã nguồn mở (RetinaFace/YOLOv8) để tự động làm mờ (blur) khi xuất ảnh chia sẻ; bổ sung bản đồ nhiệt ELA (ELA heatmap PNG) hiển thị trực quan trên UI.
5. **P5 — Đối chiếu Địa hình & Thời tiết Lịch sử (Agents A10 & A14):** Kết nối dữ liệu độ cao DEM SRTM 30m cục bộ và Open-Meteo Historical Weather API (chế độ opt-in) để đối chiếu thời tiết theo tọa độ + ngày giờ EXIF.

---

## 4. Lệnh Kiểm tra Bắt buộc trước khi Kết thúc Mọi Phiên Nâng cấp

```powershell
# 1. Kiểm thử Backend (pytest)
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -v

# 2. Kiểm tra TypeScript & Build Production Frontend
cd frontend
npm run typecheck
npm run build
```
