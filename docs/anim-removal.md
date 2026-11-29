# Gỡ animation chuyển trang cũ

## Đã gỡ

- Luồng tài khoản → môn: card hiển thị ngay ở vị trí cuối; bỏ stagger/tween và các lời gọi morph cũ.
- Luồng môn → loading: bỏ độ trễ 120 ms và chuyển card vào vị trí cuối.
- Shell: không khởi chạy intro/veil khi mount; sidebar và nội dung xuất hiện ngay.
- Shell page layout: canvas được đặt tại `(0, 0)` với màu nền cố định; không còn page morph/sidebar slide.
- Dashboard: bỏ entrance slide của các section.

## Giữ lại

- Hover, dialog micro-feedback, vòng/thanh tiến độ, scroll và `reduce_motion`.
- `AnchorMorph` và API của nó cho các transition Stage/fixed-card còn dùng; các key legacy trong luồng này bị bỏ qua.
- Các animation menu, donate, account panel, đọc và Pygame ngoài phạm vi.

## Kiểm tra

Đã chạy `python -B -m compileall -q tuhoc main.py`. Smoke GUI cần chạy trên môi trường có Tk display; chưa thực hiện được trong lượt này.
