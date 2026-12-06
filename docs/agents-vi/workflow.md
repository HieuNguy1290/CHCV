# Hướng dẫn làm việc với CHCV

## Quy tắc chung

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

## Ngôn ngữ trong ứng dụng

- Dùng tiếng Việt miền Nam tự nhiên, có dấu, cho nội dung CHCV soạn để hiển thị trong ứng dụng, gồm nhãn, hướng dẫn, thông báo, lỗi, phản hồi và lời dẫn học liệu. Dùng từ ngữ nhất quán và tái sử dụng chuỗi chung phù hợp.
- Giữ nguyên tiếng nước ngoài khi đó là nội dung đang học, câu trích dẫn hoặc tên riêng. Dùng tiếng Việt miền Nam cho phần hướng dẫn của ứng dụng đi kèm.

## Bản vận hành và bản tham khảo

- Dùng bản tiếng Anh của quy trình, cấu hình agent và các role để vận hành. Bản tiếng Việt trong [thư mục tham khảo](README.md) dành để đọc và góp ý.
- Cập nhật bản tiếng Việt tương ứng trong cùng thay đổi khi sửa hành vi, phạm vi hoặc bước bàn giao của agent hay role.

## Điều phối agent

Dùng [danh mục role](roles/README.md) để phân tuyến theo chức năng và thao tác người dùng yêu cầu. Agent chính giữ cuộc trao đổi với người dùng và gọi các agent con theo vai trò đã khai báo trong [.codex/agents](../../.codex/agents). Agent điều hướng quản lý danh mục và hướng dẫn chuyên môn trong `agents/roles/`.

1. Gọi `router` với yêu cầu của người dùng. Nhận role chính, role phối hợp nếu cần, phạm vi công việc và tiêu chí nghiệm thu.
2. Giao phạm vi người dùng đã yêu cầu hoặc xác nhận cho `implementer`. Nếu nhiệm vụ ban đầu là tư vấn nội dung, chuyển phần cần tư vấn tới `content_strategist` để bắt đầu thảo luận.
3. Giao kết quả và tiêu chí cho `reviewer` để kiểm tra độc lập. Chuyển lỗi kỹ thuật trong phạm vi đã duyệt về `implementer`. Chuyển nhận xét nội dung cần đề xuất tới `content_strategist`. Nếu sai phạm vi chuyên môn, gọi lại `router`.
4. Với **mỗi đề xuất nội dung** của `content_strategist`, agent chính đưa đề xuất cho người dùng thảo luận và giữ trạng thái chờ duyệt. Sau khi người dùng xác nhận rõ phiên bản hiện tại, agent chính tự giao nội dung đã duyệt cho `implementer`, rồi gọi `reviewer` lại.
5. Sau khi `reviewer` đạt, nếu tác vụ thay đổi hành vi hoặc nội dung người dùng sử dụng, tự giao bản hiện tại, tiêu chí và kết quả kiểm tra cho [`tester`](agents/tester.md). Tester chạy sản phẩm qua các luồng sử dụng và gửi báo cáo nghiệm thu cho agent chính.
6. Nếu Tester phát hiện lỗi kỹ thuật thuộc phạm vi đã duyệt, giao lại cho `implementer`, sau đó gọi `reviewer` và `tester` trên bản sửa. Chuyển phát hiện cần đề xuất nội dung qua bước 4. Kết thúc khi các tiêu chí bắt buộc đã đạt, kể cả nghiệm thu sản phẩm nếu áp dụng. Agent chính gửi người dùng kết quả nghiệm thu và nêu rõ ca chưa chạy hoặc điều kiện còn thiếu. Ý tưởng mở rộng ngoài yêu cầu là tùy chọn.

### Duyệt nội dung

- Mỗi đề xuất có mã và phiên bản trong task, ví dụ `CT-01 v1`. Nêu mục tiêu, bằng chứng từ kiểm tra, nội dung cụ thể sẽ đổi và tiêu chí xác nhận sau khi sửa.
- Agent chính chuyển góp ý của người dùng cho `content_strategist`. Khi nội dung hoặc phạm vi đổi, giữ mã, tăng phiên bản và xin xác nhận cho bản mới.
- Chỉ lời xác nhận rõ ràng của người dùng cho đề xuất hiện tại mới mở bước thực hiện. Câu hỏi, góp ý, im lặng, đồng ý mơ hồ hoặc xác nhận bản cũ giữ trạng thái chờ. Nếu người dùng chỉ duyệt một phần, chỉ giao phần đã xác định rõ.
- Giữ mã, phiên bản, nội dung chốt và trạng thái trong cuộc trao đổi để tiếp tục ở lượt sau. Khi giao việc, ghi kèm đề xuất đã duyệt và tiêu chí kiểm tra. Phần mới phát sinh sau khi triển khai phải qua lượt duyệt riêng.
- Khi nền tảng thiếu khả năng gọi agent con, agent chính áp dụng các hướng dẫn vai trò theo thứ tự và báo giới hạn. Quy tắc duyệt vẫn áp dụng.

Dùng [bản đồ tệp](../app-file-map.md) để xác định điểm gọi thực tế. Tra [hướng dẫn phát triển](../../agents/skills/tuhoc-development/SKILL.md) và mục **Làm việc tiết kiệm usage** trong [tài liệu kỹ thuật](../../agents/skills/tuhoc-development/references/tuhoc-reference.md) để chọn kiểm thử.
