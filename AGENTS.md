# Quy tắc bắt buộc cho TuHoc

- Làm việc từ thư mục chứa `main.py`; dùng checkout hiện có, chỉ tạo worktree khi người dùng yêu cầu. Đọc `docs/STATE.md` nếu có.
- Chạy ứng dụng bằng `python -B main.py`; mục tiêu là Python 3.12, giữ UTF-8 và tiếng Việt có dấu.
- Bảo vệ dữ liệu người dùng: kiểm thử bằng fixture hoặc bản sao và hồ sơ tạm; không ghi dữ liệu thật khi chưa được yêu cầu. Dùng cơ chế lưu hiện có, `safe_storage.commit_json` cho JSON nhiều tệp; thao tác hàng loạt cần sao lưu và đường khôi phục.
- Giữ API, callback, dữ liệu câu hỏi, đáp án, thứ tự và kiểu trả về; chỉ đổi chấm điểm, tiến trình, schema hoặc định dạng khi được yêu cầu. Giữ các thay đổi có sẵn và phạm vi tác vụ.
- Tk thuộc luồng giao diện: chuyển kết quả nền bằng `after`, hủy callback khi widget đóng. Giữ quyền sở hữu và dọn SDL trên luồng phiên, dùng API đóng phiên hiện có.
- Với UI, dùng token và thành phần chung khi phù hợp; giữ phím nhập, điều hướng bàn phím và tùy chọn giảm chuyển động.
- Với Canvas, giữ tương thích layout legacy, v2, v3, v4 và câu không có layout; geometry và hitbox phải thống nhất, áp cuộn đúng một lần; không biến nút Hoàn thành và bộ đếm thành phần tử chỉnh sửa.
- Kiểm thử theo phần ảnh hưởng, dùng dữ liệu tạm; báo rõ số ca đạt, lỗi, bỏ qua, xfail và phần chưa kiểm. Các thay đổi DPI, IME, âm thanh và quản lý cửa sổ cần nghiệm thu Windows thực tế.
- Nếu sửa lỗi có `xfail(strict=True)`, cập nhật đánh dấu sau khi ca đạt. Không thêm phụ thuộc runtime hay dịch vụ mạng chỉ để kiểm thử.
- Khi cập nhật `docs/STATE.md`, ghi đè và giữ tối đa ba mục ngắn: Đang làm, Quyết định đã chốt, Việc còn lại.
- Khi làm xong việc được giao, sẽ hỏi lại bạn có cần push các file mới lên github không. Nếu người dùng trả lời là có thì sẽ cập nhật các file mới update vào "https://github.com/HieuNguy1290/CHCV".
- Khi điều chỉnh/nâng cấp có thể tìm kiếm thêm thông tin các vấn đề liên quan công việc để có thể hoàn thành tốt, không được hoàn thành công việc mà làm mất các chức năng tính năng khác khi chưa được sự đồng ý của người dùng.
## Hướng dẫn theo tác vụ

- Canvas / Studio / layout: đọc `agents/skills/tuhoc-canvas/SKILL.md`, `docs/canvas-matrix.md` và `docs/canvas-auto-report.md`.
- Dựng hoặc nhập bài tập từ ảnh: đọc `agents/skills/tuhoc-image-quiz-import/SKILL.md` và thực hiện workflow tại đó.
- Các tác vụ phát triển, vận hành và kiểm thử TuHoc khác: đọc `agents/skills/tuhoc-development/SKILL.md`, rồi chọn phần tham khảo cần thiết.
