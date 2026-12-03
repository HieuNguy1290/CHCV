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
- Sau khi hoàn thành, hỏi người dùng có muốn push các tệp của tác vụ lên `https://github.com/HieuNguy1290/CHCV` không. Chỉ push khi người dùng đồng ý.
- Có thể tra cứu thêm khi cần. Xin đồng ý trước nếu cách sửa làm mất tính năng khác.

## Hướng dẫn theo tác vụ

- Studio và Canvas câu hỏi (bố cục, kéo, zoom, cuộn, vùng bấm, xem thử): đọc [skill Canvas](agents/skills/tuhoc-canvas/SKILL.md), [ma trận Canvas](docs/canvas-matrix.md) và [báo cáo kiểm tra Canvas](docs/canvas-auto-report.md). Với lỗi khu trú, xem các mục liên quan và dùng kiểm tra theo tác vụ. Dùng quy trình P0–P6 cho công việc theo giai đoạn.
- Dựng nháp hoặc nhập câu hỏi từ ảnh: dùng [skill nhập bài từ ảnh](agents/skills/tuhoc-image-quiz-import/SKILL.md).
- Các tác vụ khác: mở [skill phát triển](agents/skills/tuhoc-development/SKILL.md), rồi tra đúng mục dưới đây trong [tài liệu kỹ thuật](agents/skills/tuhoc-development/references/tuhoc-reference.md).
  - Bài luyện Lesson/Level: **Danh mục dạng bài và bố cục**. Nếu lỗi nằm ở layout câu hỏi hoặc vùng bấm, dùng thêm nhánh Canvas.
  - Màn Học, bản đồ bài học, Bài đọc, Chính tả, âm thanh học liệu: **Bản đồ tệp theo trách nhiệm**. Phân biệt màn xem với trình soạn.
  - Kiểm tra và Bộ đề: **Dạng câu trong Exam Mode** và dòng liên quan đến chấm, chọn đề hoặc trạng thái phiên trong bảng kiểm thử.
  - Trang chủ, chọn môn, giao diện, bàn phím: **Bản đồ tệp theo trách nhiệm** và dòng liên quan đến chuỗi, token hoặc phím tắt trong bảng kiểm thử.
  - Hồ sơ, tiến trình, lưu học liệu: **Kiến trúc và luồng dữ liệu** và dòng **Lưu JSON, sao lưu** trong bảng kiểm thử.
  - Khởi động và đóng gói: **Cài đặt và chạy từ mã nguồn**.
- Tra bảng **Tác vụ → tệp cần đọc → kiểm thử tối thiểu** trong mục **Làm việc tiết kiệm usage**. Tìm điểm vào thực tế bằng `rg`, đọc đoạn liên quan và mở rộng phạm vi đọc hoặc kiểm thử khi thay đổi chạm mã dùng chung hoặc kết quả cho thấy ảnh hưởng rộng hơn.
- Tra [Bản đồ tệp TuHoc](docs/app-file-map.md) theo tên màn hình để chọn tệp đầu tiên. Xem [Hướng dẫn gửi yêu cầu](docs/prompt-guide.md) để biết cách mô tả lỗi theo từng phần.
