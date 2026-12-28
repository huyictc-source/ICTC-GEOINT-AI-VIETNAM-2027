# RULE 02 — Bảo vệ Quyền riêng tư & Đạo đức OSINT/GEOINT

1. **Privacy-by-Design (Mặc định Riêng tư):**
   - `privacy_mode = True` là cấu hình mặc định ở cả Backend và Frontend.
   - Không lưu tệp ảnh gốc tải lên xuống ổ cứng hoặc cơ sở dữ liệu trừ khi triển khai kho lưu trữ mã hóa có sự đồng ý rõ ràng. Chỉ lưu hàm băm `SHA-256`, `dHash` và siêu dữ liệu kết quả điều tra.

2. **Không rò rỉ dữ liệu ra bên ngoài (Zero Silent Exfiltration):**
   - Không tự động gửi ảnh hoặc tọa độ sang bất kỳ API thương mại/bên thứ ba nào.
   - Truy vấn OpenStreetMap Nominatim / Overpass (`A15`) chỉ được thực thi khi người dùng tắt chế độ riêng tư nghiêm ngặt VÀ chủ động bật `enable_live_osint = True`.

3. **Cảnh báo thông tin định danh cá nhân (PII):**
   - Hệ thống phải cảnh báo khi phát hiện số điện thoại di động cá nhân hoặc chuỗi 12 số dạng CCCD trong manh mối chữ.
   - Luôn cung cấp tính năng xóa sạch EXIF (`/api/v1/tools/strip-exif`) trước khi người dùng chia sẻ ảnh ra ngoài.

4. **Phạm vi sử dụng hợp pháp:**
   - Công cụ phục vụ nghiên cứu, báo chí điều tra, kiểm chứng thông tin (fact-checking), tìm kiếm cứu nạn và an toàn thông tin hợp pháp. Không sử dụng để theo dõi trái phép hoặc xâm phạm đời tư cá nhân (doxxing/stalking).
