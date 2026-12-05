---
name: tuhoc-development
description: Phát triển, kiểm thử hoặc vận hành ứng dụng desktop TuHoc; tra kiến trúc, môi trường, dữ liệu, các dạng bài và kiểm thử theo tác vụ. Với Canvas hoặc nhập câu hỏi từ ảnh, dùng hướng dẫn chuyên biệt tương ứng.
---

# Phát triển TuHoc

Đọc quy tắc bắt buộc trong `AGENTS.md` và trạng thái tại `docs/STATE.md`. Xác định luồng và điểm gọi thực tế trước khi sửa; dùng `rg` để đọc đúng phần của các tệp lớn.

Với Toán thủ (`Games/Toán Thủ`), dùng tiếng Việt miền Nam tự nhiên và nhất quán trong nhãn, hướng dẫn và thông báo. Dùng **lụm đồ** cho thao tác lấy đồ rơi, ví dụ **Tự lụm đồ và kim cương**, **Chạm vô đồ trên sân để lụm nghen!**. Cập nhật chuỗi nguồn rồi dựng lại `main.html` bằng `python -X utf8 -B build.py` trong thư mục game và đồng bộ `assets/toan_thu/main.html`.

Tra [tuhoc-reference.md](references/tuhoc-reference.md) theo mục liên quan, không cần đọc toàn bộ:

- **Công nghệ và phụ thuộc**, **Kiến trúc và luồng dữ liệu**, **Bản đồ tệp theo trách nhiệm**: tìm thành phần và đường dữ liệu.
- **Danh mục dạng bài và bố cục**: tra renderer, vùng chỉnh sửa và hợp đồng bài luyện hoặc Exam Mode; xác minh dispatch trong mã.
- **Cài đặt và chạy từ mã nguồn**: thiết lập Windows/Linux, tách hồ sơ và học liệu, di trú và bộ đề lớp 2.
- **Làm việc tiết kiệm usage**: chọn kiểm thử theo tác vụ, thang kiểm thử, môi trường GUI và baseline lịch sử. Baseline ghi ngày 22/11/2026, không giả định vẫn đúng nếu chưa kiểm chứng.

Các bảng tham khảo phản ánh mốc tài liệu, không thay thế mã hiện hành. Các quy tắc cứng tại `AGENTS.md` ưu tiên hơn nội dung tham khảo. Những dòng về dừng, xin phép và báo cáo trong tài liệu cũ chỉ là lịch sử; làm theo yêu cầu người dùng và quy tắc hiện hành.
