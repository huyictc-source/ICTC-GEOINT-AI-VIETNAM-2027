# Kiến trúc 20 AI Agent — ICTC GEOINT AI VIETNAM PROFESSIONAL 2027

Hệ thống được tổ chức thành **4 tầng xử lý tuần tự trên cùng một bảng đen ngữ cảnh (`AgentContext`)**, đảm bảo mọi tác tử đều minh bạch nguồn dữ liệu, thời gian thực thi (ms), cảnh báo và giới hạn kỹ thuật.

## Bảng Ma trận 20 AI Agent

| Mã | Tên Tác tử | Tầng | Trạng thái MVP | Mô tả Thực thi |
| :--- | :--- | :--- | :--- | :--- |
| **A01** | Bảo vệ Quyền riêng tư & Tiếp nhận Ảnh | Tầng 1 | `LIVE` | SHA-256, dHash, kiểm tra kích thước, cảnh báo PII, đảm bảo không lưu ảnh gốc |
| **A02** | Phân tích EXIF, GPS & Siêu dữ liệu | Tầng 1 | `LIVE` | Giải mã EXIF/GPS DMS→Decimal, độ cao, hướng camera, phần mềm chỉnh sửa, kiểm tra biên lãnh thổ VN |
| **A03** | Pháp y Ảnh & Kiểm tra Chỉnh sửa (ELA) | Tầng 1 | `LIVE` | Nén lại JPEG Q90 tính chênh lệch ELA (mean, std, p99, anomaly ratio) |
| **A04** | Phân tích Cảnh quan & Sắc độ Quang học | Tầng 1 | `LIVE` | Độ sáng, độ tương phản, nhiệt độ màu (K), tỷ lệ bầu trời, pha chiếu sáng ngày/đêm |
| **A05** | Nhận dạng Chữ trên Ảnh (OCR) | Tầng 2 | `HYBRID` | Tự động chạy PaddleOCR/Tesseract/EasyOCR nếu cài; kết hợp manh mối chữ chuyên viên nhập |
| **A06** | Truy vết Biển số Xe Việt Nam | Tầng 2 | `LIVE` | Regex chuẩn hóa biển số VN (mã 11–99) ánh xạ về 63 tỉnh/thành |
| **A07** | Mã vùng Điện thoại & Hạ tầng Địa phương | Tầng 2 | `LIVE` | Nhận diện mã vùng 02x (63 tỉnh) và đơn vị điện lực/cấp nước (EVNHANOI, EVNHCMC, SAWACO...) |
| **A08** | Vietnam Geo Brain — Địa danh & Hành chính | Tầng 2 | `LIVE` | Đối chiếu địa danh, tỉnh/thành, địa điểm nổi bật không dấu/có dấu trong 8 vùng địa lý |
| **A09** | Hướng nắng & Góc bóng đổ (NOAA Solar) | Tầng 3 | `LIVE` | Phương trình thiên văn NOAA tính góc cao, phương vị mặt trời, góc bóng kỳ vọng và kiểm chứng bóng quan sát |
| **A10** | Địa hình & Đường chân trời (Terrain) | Tầng 3 | `HYBRID` | Đo độ gồ ghề biên dọc đường chân trời (đồng bằng vs đồi núi); chờ tích hợp SRTM DEM 30m |
| **A11** | Thực vật, Đất & Sinh thái Việt Nam | Tầng 3 | `HYBRID` | Tính chỉ số phủ xanh ExG (`2G-R-B`) và chỉ số đất đỏ bazan từ điểm ảnh |
| **A12** | Kiến trúc & Hình thái Đô thị | Tầng 3 | `HYBRID` | Mật độ biên cấu trúc (đô thị/nông thôn) + từ vựng kiến trúc VN; cổng mở rộng VLM |
| **A13** | Giao thông, Quốc lộ & Biển báo | Tầng 3 | `HYBRID` | Trích xuất tuyến QL/CT/DT và đối chiếu danh sách tỉnh thành tuyến đường đi qua |
| **A14** | Thời tiết, Sương mù & Khí quyển | Tầng 3 | `LIVE` | Chỉ số sương mù Dark Channel Proxy & nhiệt độ màu khí quyển |
| **A15** | Truy vấn GIS OpenStreetMap & Overpass QL | Tầng 3 | `PLUGIN_READY` | Sinh câu lệnh Overpass QL sẵn sàng dùng; gọi Nominatim trực tuyến chỉ khi bật opt-in |
| **A16** | Định vị Thị giác (GeoCLIP / StreetCLIP / VLM) | Tầng 3 | `PLUGIN_READY` | Cổng plugin chuẩn chờ cài đặt `geoclip`/`torch` hoặc `Ollama qwen2.5vl:7b` |
| **A17** | Kiểm tra Nhất quán Thời gian & Ánh sáng | Tầng 4 | `LIVE` | Đối chiếu giờ EXIF với pha sáng thực tế ảnh & phát hiện thời gian tương lai |
| **A18** | Tổng hợp Bằng chứng (Bayesian Fusion) | Tầng 4 | `LIVE` | Hợp nhất Noisy-OR có trọng số tạo bảng xếp hạng Top-5 tỉnh/tọa độ ứng viên |
| **A19** | Kiểm chứng Chéo & Phát hiện Mâu thuẫn | Tầng 4 | `LIVE` | Bắt xung đột GPS vs Địa danh/Mã vùng, ELA cao, sai hướng bóng, ra phán quyết cuối |
| **A20** | Tổng hợp Báo cáo GEOINT & Kiểm toán | Tầng 4 | `LIVE` | Xuất báo cáo Markdown tiếng Việt + khuyến nghị bước xác minh tiếp theo |
