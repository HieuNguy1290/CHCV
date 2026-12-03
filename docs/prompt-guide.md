# Hướng dẫn gửi yêu cầu TuHoc

Cho mỗi lỗi, hãy nêu **màn hình hoặc tính năng → thao tác gây lỗi → kết quả hiện tại → kết quả mong muốn**. Codex sẽ dựa vào màn hình và hành vi để chọn hướng dẫn trong [AGENTS.md](../AGENTS.md). Nếu chưa biết tên màn hình, ghi đường đi từ Trang chủ hoặc gửi ảnh chụp đúng trạng thái lỗi.

> Sửa ở [màn hình hoặc tính năng]. Khi tôi [các bước], app [hiện tượng]. Tôi muốn [kết quả]. Lỗi xảy ra [luôn/thỉnh thoảng, nếu biết].

## Mẫu theo từng phần

| Phần | Chi tiết giúp khoanh vùng | Prompt mẫu |
| --- | --- | --- |
| **Studio / Canvas câu hỏi** | Chế độ Chỉnh bố cục, Xem thử hoặc làm bài. Thêm phiên bản layout và mức zoom nếu biết. | “Studio → Chỉnh bố cục v4. Cuộn xuống cuối thì nút Hoàn thành bị che. Sửa để nút vẫn nhìn thấy và bấm được.” |
| **Bài luyện Lesson / Level** | Môn, Lesson hoặc Level, dạng bài và thao tác trả lời. | “Tiếng Việt → Level 2 → bài kéo thả. Thả vào đúng ô nhưng ô chưa nhận. Sửa để ô nhận khi thả đúng vùng, giữ cách chấm hiện tại.” |
| **Màn Học / Bản đồ bài học** | Lesson nào, màn xem hay trình soạn, thao tác trước khi lỗi. | “Màn Học → Hình + nội dung, ở màn xem. Zoom rồi cuộn thì vùng tô sáng lệch khỏi chữ. Sửa để vùng tô bám vào chữ.” |
| **Bài đọc / Chính tả / Âm thanh** | Tên bài, màn xem hay trình soạn, nút phát và thời điểm lỗi. | “Chính tả → bài X. Bấm Nghe lại sau khi dừng thì không có tiếng. Sửa để phát lại từ đầu câu hiện tại.” |
| **Kiểm tra / Bộ đề** | Bộ đề cuộn dọc hay đề M1–M5 từng câu. Nêu lỗi xảy ra lúc soạn, làm, nộp hay xem kết quả. | “Bộ đề cuộn dọc. Đã trả lời tất cả câu nhưng bộ đếm vẫn báo thiếu một câu. Sửa để số câu đã làm cập nhật ngay khi chọn đáp án.” |
| **Trang chủ / Chọn môn / Giao diện** | Màn hình, giao diện Sáng/Tối, phím hoặc nút đang dùng. Với lỗi DPI/IME, thêm mức thu phóng Windows hoặc bộ gõ nếu biết. | “Trình soạn Bộ đề, giao diện Tối. Chữ trong ô nhập khó đọc. Sửa màu chữ bằng token giao diện hiện có.” |
| **Hồ sơ / Tiến trình / Lưu học liệu** | Thao tác lưu và trạng thái sau khi mở lại app hoặc đổi hồ sơ. | “Đổi tên hồ sơ, đóng rồi mở lại thì tên cũ xuất hiện. Sửa để tên mới được lưu và kiểm tra bằng hồ sơ tạm.” |
| **Dựng hoặc nhập bài từ ảnh** | Thư mục nguồn, môn, mã chủ đề, Level, Lesson, và muốn dựng nháp hay nhập vào kho. | “Dựng nháp từ thư mục [đường dẫn] cho Tiếng Anh, mã VioeduEng, Level 1, Lesson 6. Đối chiếu đáp án với result.png.” |
| **Khởi động / Đóng gói** | Chạy từ mã nguồn hay bản đóng gói, lệnh đã dùng, traceback đầu tiên nếu có. | “Bản đóng gói trên Windows mở lên rồi thoát ngay. Chạy từ mã nguồn vẫn vào được Trang chủ. Tìm nguyên nhân và sửa để bản đóng gói mở được.” |

## Khi muốn tiết kiệm usage

- Gửi traceback, một ảnh chụp hoặc mã câu hỏi nếu chúng xác định được điểm lỗi. Với lỗi thỉnh thoảng xảy ra, ghi thao tác ngay trước khi lỗi xuất hiện.
- Giữ cùng cuộc trò chuyện cho các lần thử lại của cùng một lỗi. Mở cuộc trò chuyện mới cho vấn đề độc lập.
- Nêu rõ hành vi cần đổi nếu mục tiêu dễ hiểu theo nhiều cách. Ví dụ, “Chỉ sửa bộ đếm câu đã làm; giữ cách chấm và lưu kết quả.”
- Thêm “Ưu tiên kiểm thử phần bị ảnh hưởng” nếu bạn muốn nhấn mạnh phạm vi. Codex vẫn mở rộng kiểm thử khi thay đổi chạm mã dùng chung hoặc kết quả cho thấy ảnh hưởng rộng hơn.
