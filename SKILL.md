---
name: ictc-geoint-vietnam-2027
description: Hướng dẫn phát triển, vận hành, kiểm thử và mở rộng hệ thống ICTC GEOINT AI VIETNAM PROFESSIONAL 2027 (FastAPI 20 AI Agents + Next.js + Vietnam Geo Brain + PostGIS).
---

# SKILL: ICTC GEOINT AI VIETNAM PROFESSIONAL 2027

## Khi nào áp dụng
Kích hoạt skill này khi làm việc trong kho mã nguồn **ICTC GEOINT AI VIETNAM PROFESSIONAL 2027** để:
- Bổ sung hoặc nâng cấp bất kỳ tác tử nào trong hệ thống 20 AI Agent (`A01`–`A20`).
- Mở rộng cơ sở tri thức `Vietnam Geo Brain` (địa danh, biển số, mã vùng, tuyến đường, địa hình, sinh thái).
- Tích hợp mô hình mã nguồn mở cục bộ (PaddleOCR, Tesseract, GeoCLIP, StreetCLIP, Qwen2.5-VL via Ollama, SRTM DEM, PostGIS).
- Cập nhật giao diện Next.js tiếng Việt hoặc viết thêm bài kiểm thử tự động.

## Quy trình Làm việc Chuẩn
1. **Đọc Quy tắc bắt buộc:** Luôn tuân thủ `rules/geoint-integrity.md` và `rules/privacy-and-osint-ethics.md`.
2. **Kiểm tra phân loại năng lực tác tử:**
   - Nếu tác tử chạy thuật toán/thư viện thật trên máy → `capability_mode = "live"`.
   - Nếu tác tử chạy heuristic thật + có nhánh mở rộng ML/API → `capability_mode = "hybrid"`.
   - Nếu tác tử cần mô hình nặng/API chưa cài đặt → `capability_mode = "plugin_ready"` và `status = "plugin_required"` (tuyệt đối không trả dữ liệu giả).
3. **Tuân thủ hợp đồng dữ liệu (Contract):**
   - Backend schemas nằm tại `backend/app/models/schemas.py`.
   - Frontend types tương ứng nằm tại `frontend/src/types/geoint.ts`.
   - Mọi thay đổi API phải đồng bộ cả hai phía và cập nhật `backend/tests/`.
4. **Kiểm chứng thực nghiệm trước khi hoàn tất:**
   - Chạy `pytest backend/tests -v` — yêu cầu 100% pass.
   - Chạy `npm run typecheck` và `npm run build` trong `frontend/` — yêu cầu 0 lỗi.
   - Nếu có thay đổi hành vi phân tích, ghi rõ vào `docs/CAPABILITY_MATRIX.md` và `README.md`.

## Hướng dẫn Cắm Plugin ML / OCR
- **OCR cục bộ (A05):** Cài `paddleocr` hoặc `pytesseract` + binary `tesseract` (`vie`). `backend/app/services/ocr_service.py` tự động phát hiện mà không cần sửa code.
- **GeoCLIP / VLM (A16):** Hiện thực hóa hàm suy luận trong `backend/app/agents/environment_gis.py -> A16VisualGeolocationModelAgent`, trả `EvidenceItem` với `category="visual_geoclip"` và `weight=2.0`, giữ nguyên cơ chế fallback trung thực khi thiếu GPU/trọng số.
