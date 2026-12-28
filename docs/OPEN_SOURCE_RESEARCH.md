# Nghiên cứu Hệ sinh thái Mã nguồn mở GEOINT / OSINT (2025–2027)

Tài liệu này tổng hợp các công nghệ mã nguồn mở uy tín được khảo sát để xây dựng kiến trúc **ICTC GEOINT AI VIETNAM PROFESSIONAL 2027**, ưu tiên khả năng **tự chủ cục bộ (self-hosted)**, **không lệ thuộc API đóng** và **bảo vệ quyền riêng tư**.

## 1. Các Nhóm Công nghệ Cốt lõi

| Hạng mục | Công nghệ Mã nguồn mở | Giấy phép | Vai trò trong Hệ thống | Trạng thái ở MVP |
| :--- | :--- | :--- | :--- | :--- |
| **Pháp y Ảnh & EXIF** | Pillow, ExifTool, NumPy (ELA, dHash, SHA-256) | MIT / BSD / GPL | Trích xuất EXIF/GPS, phát hiện phần mềm chỉnh sửa, phân tích ELA & sắc độ | **Đã hoạt động thực tế (Live)** |
| **Nhận dạng Chữ (OCR)** | PaddleOCR (PP-OCRv4/v5/v6), Tesseract OCR (`vie`), EasyOCR | Apache-2.0 | Đọc biển hiệu, tên đường, số điện thoại, biển số xe tiếng Việt | **Tự động phát hiện plugin (Hybrid)** |
| **Định vị Thị giác (VGL)** | GeoCLIP (Random Fourier Features GPS), StreetCLIP, Qwen2.5-VL (Ollama) | MIT / Apache-2.0 | Dự đoán tọa độ WGS84 và suy luận ngữ cảnh toàn cầu/Việt Nam từ pixel | **Cổng Plugin Ready (A16)** |
| **Thiên văn & Hướng nắng** | NOAA Solar Position Equations (Pure Python) | Public Domain | Tính góc cao mặt trời, phương vị mặt trời, góc bóng đổ & tỷ lệ L/H | **Đã hoạt động thực tế (Live)** |
| **GIS & Bản đồ** | OpenStreetMap, Overpass QL, Nominatim, Leaflet | ODbL / BSD-2 | Hiển thị bản đồ tương tác không cần API key; sinh Overpass QL & reverse geocode opt-in | **Bản đồ & Overpass QL Live; Nominatim Opt-in** |
| **CSDL Không gian & Vector** | SQLite (MVP) → PostgreSQL 16 + PostGIS + pgvector (Production) | PostgreSQL / GPL | Lưu hồ sơ, truy vấn không gian 63 tỉnh/thành, tìm kiếm vector embedding 512-dim | **SQLite Live; PostGIS Schema sẵn sàng** |
| **Web & API** | Python FastAPI + Next.js (App Router) + Tailwind CSS v4 | MIT | Pipeline 20 AI Agent bất đồng bộ & giao diện phân tích tiếng Việt | **Đã hoạt động thực tế (Live)** |

## 2. Tại sao chọn Kiến trúc Đa Tác tử + Vietnam Geo Brain?
1. **Ảnh mạng xã hội tại Việt Nam (Zalo, Facebook, TikTok) hầu hết bị xóa EXIF:** Việc kết hợp nhiều tín hiệu yếu/mạnh (biển số 11–99, mã vùng 02x, ký hiệu điện lực/cấp nước EVN/SAWACO/HAWACO, tuyến Quốc lộ/Cao tốc, chỉ số đất đỏ bazan Tây Nguyên, hướng bóng nắng NOAA) giúp thu hẹp khu vực mà không phụ thuộc duy nhất vào GPS.
2. **Tránh ảo giác AI (Hallucination):** Khi tách rời từng tác tử và buộc mọi kết luận phải đi qua `A18` (Evidence Fusion) và `A19` (Cross-Verification Auditor), hệ thống sẽ phát hiện ngay xung đột (ví dụ ảnh bị sửa EXIF GPS hoặc sai giờ chụp) thay vì kết luận sai tự tin.
