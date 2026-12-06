# Danh mục role CHCV

Agent `router` quản lý danh mục này. Chọn role chính theo hành vi người dùng yêu cầu. Khi một thay đổi đi qua nhiều phần, bổ sung role phối hợp và ghi rõ tệp hoặc hành vi giao nhau. Dùng [bản đồ tệp](../../app-file-map.md) để tìm điểm gọi và [tài liệu kỹ thuật](../../../agents/skills/tuhoc-development/references/tuhoc-reference.md) để chọn kiểm thử.

| Role | Phạm vi |
| --- | --- |
| [Giao diện ứng dụng](app-ui.md) | Hồ sơ, chọn môn, trang chủ, điều hướng, theme và phím tắt. |
| [Bài học](lessons.md) | Bản đồ bài học, màn Học, Lesson/Level và tiến độ bài học. |
| [Bài luyện](exercises.md) | Dạng bài, điền hoặc kéo đáp án, phản hồi, kết quả và khôi phục phiên. |
| [Studio và Canvas](studio-canvas.md) | Soạn bài, chỉnh bố cục, vùng bấm, kéo, zoom, cuộn và xem thử. |
| [Thư viện](library.md) | Thư viện của tôi, bài đọc, chính tả và luyện viết. |
| [Flashcard](flashcards.md) | Bộ thẻ, phiên học, từ vựng nổi và đồng bộ. |
| [Kiểm tra và Bộ đề](exams.md) | Ngân hàng câu hỏi, rút đề, Bộ đề cố định, phiên thi, chấm điểm và lịch sử. |
| [Dữ liệu và học liệu](storage.md) | SQLite, JSON, sao lưu, khôi phục, di trú và gói học liệu. |
| [Media và cửa sổ](media-runtime.md) | Âm thanh, ảnh, thu âm, cửa sổ Tk/SDL, DPI và IME. |
| [Trò chơi](games.md) | Trò chơi học tập và điểm tích hợp vào ứng dụng. |
| [Môi trường và phát hành](setup-release.md) | Khởi động, môi trường phát triển, đóng gói và cập nhật Windows. |
| [Nhập câu hỏi từ ảnh](image-import.md) | Dựng nháp, đối chiếu và nhập câu hỏi từ ảnh. |

Ví dụ, lỗi kéo đáp án bắt đầu ở Bài luyện và dùng thêm Studio và Canvas nếu tọa độ lệch sau cuộn. Lỗi lưu Bộ đề bắt đầu ở Kiểm tra và Bộ đề và dùng thêm Dữ liệu và học liệu nếu liên quan ghi hoặc khôi phục. Yêu cầu dựng câu hỏi từ ảnh bắt đầu ở Nhập câu hỏi từ ảnh và phối hợp với role phụ trách định dạng đích.

Xem [quy trình bàn giao và duyệt nội dung](../workflow.md#điều-phối-agent) trước khi giao việc.
