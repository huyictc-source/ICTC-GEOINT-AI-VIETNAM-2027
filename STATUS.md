# STATUS — ICTC GEOINT AI VIETNAM PROFESSIONAL 2027 (v1.4.0)

Báo cáo minh bạch trạng thái triển khai thực tế của từng phân hệ theo nguyên tắc **Zero Fake Features** và **Privacy-by-Design**.

## 1. Các chức năng ĐÃ HOẠT ĐỘNG THỰC TẾ (LIVE)
- **Giao diện thương mại Desktop Windows (Electron + Next.js Static Export):** Bố cục 2 cột gọn gàng, 5 phân hệ chuyên sâu (Tổng quan & Bản đồ, Bằng chứng & OCR/GIS, Pháp y EXIF/ELA, Ma trận 20 Agent, Báo cáo Kiểm toán JSON/MD), đáp ứng WCAG (focus ring, tương phản, thông báo lỗi rõ), tích hợp Auto-Update qua GitHub Releases.
- **A01 — Bảo vệ Quyền riêng tư & Tiếp nhận:** Tính `SHA-256`, `dHash`, kiểm tra kích thước/định dạng, không lưu ảnh gốc xuống ổ đĩa/CSDL, cảnh báo PII (SĐT di động, 12 số CCCD), công cụ tải bản ảnh đã xóa sạch EXIF (`/api/v1/tools/strip-exif`).
- **A02 — Pháp y EXIF & GPS:** Đọc trực tiếp thẻ EXIF, phần mềm chỉnh sửa, tọa độ GPS WGS84, đối chiếu hệ 55 điểm neo đa tâm giáp ranh (34 tỉnh/thành 2025).
- **A03 — Pháp y Ảnh ELA:** Tính toán sai số nén lại JPEG (`mean`, `std`, `p99`, `anomaly_ratio`) và xuất bản đồ nhiệt ELA PNG hiển thị song song ảnh gốc.
- **A04 — Quang học & Sắc độ:** Đo độ sáng, tương phản, nhiệt độ màu Kelvin, tỷ lệ bầu trời, phân loại pha sáng.
- **A05 — OCR Offline Cục bộ (`RapidOCR ONNX Runtime`):** Tiền xử lý LAB-CLAHE + làm nét + quét 2 lượt chia vùng trên ảnh độ phân giải cao, cache singleton, trả về dòng chữ + độ tin cậy + bounding box.
- **A06, A07, A08, A13 — Vietnam Geo Brain 2025 (34 tỉnh/thành phố):** Tương thích 100% tên 63 tỉnh cũ, biển số `11–99`, mã vùng điện thoại `02x`, đơn vị điện/nước địa phương, địa danh biểu tượng và tuyến `QL/CT/DT`.
- **A09 — Thiên văn Hướng nắng NOAA:** Tính góc cao/phương vị mặt trời & đối chiếu góc bóng đổ thuần Python.
- **A10, A11, A12, A14 — Môi trường, Địa hình & Thời tiết:** Chỉ số phủ xanh `ExG`, đất đỏ bazan, đường chân trời, sương mù; opt-in tra cứu DEM & lịch sử thời tiết Open-Meteo theo ứng viên.
- **A15 — Đa nguồn GIS Geocoding (opt-in):** ArcGIS World Geocoder (`langCode=vi`) + OSM Nominatim dự phòng (hỗ trợ cả Reverse Geocode ra số nhà/đường/phường và Forward Geocode từ chữ OCR) + sinh truy vấn Overpass QL.
- **A16 — Cổng VLM Thị giác (opt-in):** Hỗ trợ Ollama cục bộ (`qwen2.5vl:7b` / `llava`) và Gemini 2.5 Flash Vision (BYOK — không lưu key xuống đĩa).
- **A17, A18, A19, A20 — Hợp nhất Bayesian + Kiểm chứng Mâu thuẫn + Xuất Báo cáo JSON/Markdown:** Tái trọng số sinh thái Bayesian, phát hiện mâu thuẫn đa nguồn, lưu lịch sử SQLite cục bộ.

## 2. Các chức năng CHƯA TRIỂN KHAI / ĐANG Ở MỨC PLUGIN (Chưa bật mặc định)
- **Tự động phát hiện & làm mờ khuôn mặt / biển số trên pixel (A01):** Chưa đóng gói trọng số YuNet/YOLOv8-face; hiện mới hỗ trợ xóa sạch EXIF và cảnh báo PII dạng văn bản.
- **Định vị thị giác bằng mô hình GeoCLIP / StreetCLIP PyTorch cục bộ (A16):** Cần môi trường GPU/PyTorch nặng nhiều GB; hệ thống báo rõ trạng thái `plugin_required` khi chưa cài.
- **CSDL Production PostgreSQL + PostGIS + pgvector + OSM Vietnam PBF cấp xã/phường:** Đã có schema mẫu tại `database/schema.sql`, bản Desktop mặc định chạy SQLite cục bộ không cần cài đặt server CSDL.
- **Hiệu chỉnh xác suất trên bộ dữ liệu kiểm định chuẩn hóa toàn quốc:** Điểm hợp nhất hiện là chỉ số hỗ trợ định lượng nội bộ (Noisy-OR + Bayesian sinh thái), chưa hiệu chỉnh thống kê trên tập benchmark độc lập.
