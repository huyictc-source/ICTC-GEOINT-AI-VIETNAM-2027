# RULE 01 — Tính Trung thực Khoa học & Không Tạo Chức năng Giả (GEOINT Integrity)

1. **Cấm tuyệt đối dữ liệu giả lập (Zero Fake/Mock Outputs):**
   - Không bao giờ trả về tọa độ GPS ngẫu nhiên, tên tỉnh ngẫu nhiên, văn bản OCR bịa đặt, hay tỷ lệ tin cậy cứng (hardcoded) khi không có bằng chứng tính toán thực tế từ ảnh hoặc manh mối đầu vào.
   - Khi thiếu dữ liệu định vị, phán quyết bắt buộc là `INSUFFICIENT_EVIDENCE` với `overall_confidence = 0.0`.

2. **Minh bạch năng lực từng tác tử (Capability Disclosure):**
   - Mọi tác tử trong danh sách `A01`–`A20` phải khai báo rõ `capability_mode` (`live` | `hybrid` | `plugin_ready`) và trường `limitations` giải thích rõ giới hạn kỹ thuật bằng tiếng Việt.

3. **Kiểm chứng chéo bắt buộc:**
   - Mọi mâu thuẫn giữa các tác tử (ví dụ: EXIF GPS thuộc TP.HCM nhưng mã vùng/địa danh thuộc Hà Nội; hoặc thời gian ban đêm nhưng bầu trời sáng ban ngày; hoặc sai lệch hướng bóng nắng > 35°) phải được ghi nhận ở `A19` và hạ độ tin cậy tổng hợp xuống trạng thái `CONFLICT_DETECTED`.

4. **Kiểm thử hồi quy:**
   - Mọi thay đổi đối với công thức NOAA Solar, EXIF parser, Vietnam Geo Brain hoặc Evidence Fusion đều phải có unit test tự động trong `backend/tests/`.
