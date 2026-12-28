# ICTC GEOINT AI VIETNAM PROFESSIONAL 2027

Nền tảng điều tra, pháp y và định vị thông tin địa không gian từ hình ảnh (Image GEOINT / OSINT) chuyên biệt cho Việt Nam, xây dựng theo kiến trúc **20 AI Agents**, **Vietnam Geo Brain (63 tỉnh/thành)**, ưu tiên **mã nguồn mở**, **bảo vệ quyền riêng tư** và **tuyệt đối không tạo chức năng giả**.

---

## Chức năng ĐÃ HOẠT ĐỘNG THỰC TẾ (MVP Live)

1. **Backend FastAPI + Pipeline 20 AI Agent hoàn chỉnh:**
   - **A01 — Bảo vệ Quyền riêng tư:** Tính `SHA-256`, `dHash` (64-bit), kiểm tra dung lượng/định dạng, cảnh báo PII (số điện thoại di động, chuỗi 12 số CCCD), không lưu ảnh gốc xuống ổ đĩa/CSDL.
   - **A02 — Pháp y EXIF & GPS:** Giải mã trực tiếp thẻ EXIF, máy ảnh, phần mềm chỉnh sửa, thời gian chụp, tọa độ GPS DMS → thập phân (WGS84), kiểm tra biên lãnh thổ Việt Nam và tính khoảng cách Haversine đến tỉnh gần nhất.
   - **A03 — Pháp y Ảnh ELA + Bản đồ Nhiệt Trực quan:** Tính toán thực tế sai số nén lại JPEG (`mean`, `std`, `p99`, `anomaly_ratio`) và xuất **Bản đồ nhiệt ELA PNG** hiển thị trực tiếp trên giao diện để soi vùng cắt ghép/chèn chữ.
   - **A04 — Quang học & Sắc độ:** Đo độ sáng, tương phản, nhiệt độ màu Kelvin ước lượng, tỷ lệ bầu trời, phân loại ngày/chạng vạng/đêm.
   - **A06, A07, A08 — Vietnam Geo Brain v2:** Cơ sở tri thức đầy đủ **63 tỉnh/thành phố, 8 vùng địa lý & 37+ địa danh biểu tượng Việt Nam** (Hồ Gươm, Cầu Rồng, Bến Thành, Chợ nổi Cái Răng, Đồi chè Cầu Đất...), tự động bắt biển số xe (11–99), mã vùng điện thoại cố định (`024`, `028`, `0236`...), ký hiệu điện lực/cấp nước địa phương và tuyến `QL/CT/DT` (`A13`).
   - **A09 — Thiên văn & Hướng nắng NOAA:** Tính toán góc cao mặt trời, phương vị mặt trời, hướng bóng đổ kỳ vọng và tỷ lệ chiều dài bóng `L/H` bằng phương trình thiên văn NOAA thuần Python; kiểm chứng độ lệch với góc bóng quan sát.
   - **A10, A11, A12, A14 — Môi trường, Địa hình DEM & Thời tiết:** Tính chỉ số phủ xanh thực vật `ExG = 2G - R - B`, chỉ số đất đỏ bazan, độ gồ ghề đường chân trời, mật độ biên đô thị và chỉ số sương mù; hỗ trợ **opt-in** tra cứu độ cao DEM thực tế (Open-Meteo Elevation) và lịch sử thời tiết theo ngày chụp (Open-Meteo Archive).
   - **A15 — GIS OpenStreetMap Overpass QL:** Tự động sinh câu truy vấn Overpass QL động theo tọa độ/từ khóa OCR kèm liên kết mở nhanh **Overpass Turbo**; hỗ trợ gọi Nominatim reverse-geocode trực tuyến theo cơ chế **opt-in**.
   - **A16 — Cổng VLM Cục bộ (Ollama Qwen2.5-VL / LLaVA):** Tự động kiểm tra Ollama chạy cục bộ và gửi ảnh phân tích khi người dùng bật tùy chọn VLM cục bộ; tự động hạ cấp trung thực sang `plugin_required` khi không có Ollama/GeoCLIP.
   - **A17, A18, A19, A20 — Hợp nhất Bằng chứng & Kiểm chứng Chéo:** Hợp nhất xác suất có trọng số (Noisy-OR) ra Top-5 ứng viên, tự động bắt mâu thuẫn, xuất báo cáo Markdown tiếng Việt, lưu lịch sử SQLite và **mở lại đầy đủ báo cáo hồ sơ cũ** chỉ bằng 1 bấm chuột.
   - **Công cụ Xóa sạch EXIF (`/api/v1/tools/strip-exif`):** Tạo và tải về bản ảnh đã loại bỏ toàn bộ siêu dữ liệu nhạy cảm.
2. **Frontend Next.js 15 + TypeScript + Tailwind CSS v4 + Bản đồ OpenStreetMap (Leaflet):**
   - Giao diện tiếng Việt chuyên nghiệp với 4 phân hệ: **Phân tích Ảnh & 20 Agent**, **Tra cứu Vietnam Geo Brain (63 tỉnh)**, **Công cụ Hướng nắng NOAA**, **Kiến trúc 20 Agent & Lịch sử Hồ sơ**.
   - Bản đồ tương tác OpenStreetMap hoàn toàn miễn phí, không cần khóa API thương mại.
3. **Bộ Tài liệu Tiếp tục Nâng cấp bằng Antigravity / Codex:**
   - `MASTER_PROMPT.md`, `SKILL.md`, `rules/geoint-integrity.md`, `rules/privacy-and-osint-ethics.md`, `database/schema.sql` (PostgreSQL + PostGIS + pgvector), `docs/INSTALLATION.md`, `docs/ARCHITECTURE_20_AGENTS.md`, `docs/OPEN_SOURCE_RESEARCH.md` và bộ kiểm thử tự động `backend/tests/`.

---

## Giới hạn CHƯA TRIỂN KHAI / Cần Cài Thêm Gói Tùy chọn (Minh bạch)

- **OCR tự động (A05):** Ở bản cài đặt MVP nhẹ mặc định chưa kèm trọng số nặng của PaddleOCR/Tesseract nên A05 sẽ báo trạng thái `degraded` và **không tạo chữ giả**. Chỉ cần cài `paddleocr` hoặc `tesseract-ocr` (`vie`) là A05 tự động kích hoạt, hoặc chuyên viên có thể nhập manh mối chữ quan sát được.
- **Định vị thị giác bằng Deep Learning (A16 — GeoCLIP / StreetCLIP / Qwen2.5-VL):** Đã có cổng plugin chuẩn nhưng chưa tải sẵn trọng số GPU nhiều GB; hệ thống báo rõ `plugin_required` và không sinh tọa độ ảo.
- **Dữ liệu địa hình DEM SRTM 30m & Lịch sử Thời tiết ERA5/Open-Meteo (A10, A14):** Chưa tải bộ raster DEM toàn quốc; hiện phân tích đường chân trời và khí quyển dựa trên chỉ số quang học từ ảnh.
- **Làm mờ khuôn mặt / biển số tự động bằng AI (A01):** Hiện mới có công cụ xóa sạch EXIF và cảnh báo PII dạng văn bản; nhận diện/làm mờ khuôn mặt trên pixel nằm trong lộ trình P4 tại `MASTER_PROMPT.md`.
- **CSDL Production PostGIS + dữ liệu OSM PBF cấp xã/phường:** Bản MVP chạy ngay bằng SQLite cục bộ; lược đồ PostgreSQL + PostGIS + pgvector đã sẵn sàng tại `database/schema.sql`.

---

## Khởi chạy Nhanh
Xem chi tiết tại [docs/INSTALLATION.md](docs/INSTALLATION.md).
