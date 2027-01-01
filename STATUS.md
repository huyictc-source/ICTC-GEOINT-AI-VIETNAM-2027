# STATUS — ICTC GEOINT AI VIETNAM PROFESSIONAL 2027 (v2.0.0)

Báo cáo minh bạch trạng thái triển khai thực tế của từng phân hệ theo nguyên tắc **Zero Fake Features** và **Privacy-by-Design**.

## 1. Các chức năng ĐÃ HOẠT ĐỘNG THỰC TẾ (LIVE trong v2.0.0)
- **Kiến trúc song song đa tầng (`orchestrator.py`):** Thực thi song song Tầng 1 (`A01`–`A05`), Tầng 2 (`A06`/`A07`/`A08`/`A13`), Tầng 3 (`A09`–`A16`) qua `asyncio.gather` + `asyncio.to_thread()` cho tác vụ CPU nặng, giữ nguyên thứ tự chuẩn `A01`–`A20`.
- **A01 — Bảo vệ Quyền riêng tư & Ẩn danh Khuôn mặt Offline (`OpenCV YuNet ONNX`, 227 KB, MIT):** Xóa sạch EXIF (`/api/v1/tools/strip-exif`) và tự động phát hiện + làm mờ khuôn mặt offline (`/api/v1/tools/anonymize-image`).
- **A02 — Pháp y EXIF & GPS + 55 Điểm neo đa tâm giáp ranh (34 tỉnh/thành 2025):** Khắc phục triệt để lỗi định vị vùng giáp ranh (ví dụ Thủ Dầu Một → TP. Hồ Chí Minh).
- **A03 — Pháp y Ảnh ELA + Bản đồ nhiệt trực quan PNG.**
- **A05 — RapidOCR CLAHE 2-Pass Offline (ONNX Runtime):** Tự động tiền xử lý LAB-CLAHE + làm nét + quét 2 lượt chia vùng, hiển thị số vùng chữ OCR & bbox.
- **A06, A07, A08, A13 — Vietnam Geo Brain 2025 (34 tỉnh/thành phố theo Nghị quyết 202/2025/QH15):** Tương thích 100% 63 tên tỉnh cũ, biển số `11–99`, mã vùng `02x`, điện/nước địa phương và quốc lộ.
- **A09 — Thiên văn Hướng nắng NOAA + La bàn đo hướng bóng tương tác (Interactive SVG Compass).**
- **A10 — Bản đồ Độ sâu 3D Offline (`Depth Anything V2 Small ONNX`, 26 MB) + cổng Apple Depth Pro 2 (GPU):** Tách biệt công trình đô thị gần với đồi núi xa, hiển thị 3 cột trực quan **Ảnh gốc · ELA · Độ sâu 3D**.
- **A15 — Đa nguồn GIS Geocoding (ArcGIS World Geocoder + OSM Nominatim dự phòng, opt-in) + Xuất GeoJSON (.geojson) & KML (.kml) cho QGIS / Google Earth Pro.**
- **A16 — Structured JSON VLM (chống Prompt Injection) + Cổng chạy thật GeoCLIP (MIT):** Hỗ trợ GeoCLIP PyTorch cục bộ (khi cài), Gemini 2.5 Flash Structured JSON (BYOK opt-in) và Ollama VLM cục bộ.
- **Hạ tầng mở rộng & Kiểm định:** `docker-compose.yml` (PostgreSQL 16 + PostGIS + pgvector + Backend + Frontend) và công cụ Benchmark (`backend/scripts/run_benchmark.py`).
- **Kiểm thử tự động:** `17/17` bài `pytest` (gồm kiểm thử đối kháng ảnh rỗng/hỏng, chống prompt injection, YuNet ẩn danh, RapidOCR, Depth 3D ONNX và Benchmark Harness).

## 2. Các hạng mục cần tài nguyên/dữ liệu bổ sung ngoài bản Desktop CPU
- **Chạy GeoCLIP & Apple Depth Pro 2 cục bộ:** Đã có code thực thi thật trong `environment_gis.py` và `depth_service.py`, tự động kích hoạt khi cài PyTorch + `geoclip` / `depth_pro` trên máy trạm có GPU.
- **Bộ dữ liệu 500+ ảnh thực tế Việt Nam có nhãn để hiệu chỉnh độ tin cậy số:** Công cụ `backend/scripts/run_benchmark.py` đã sẵn sàng; cần người dùng nạp bộ ảnh thực địa riêng để chạy kiểm định.
- **Ký số chứng chỉ Windows (Code Signing):** Bản cài đặt NSIS chưa kèm chứng chỉ ký số thương mại nên Windows SmartScreen có thể hiển thị cảnh báo lần đầu.
