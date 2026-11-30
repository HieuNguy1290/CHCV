# Bộ cài Windows

Workflow **Windows Setup** tạo `CungHocCungVui-Setup-<phiên-bản>.exe` bằng Python 3.12 x64, Nuitka và Inno Setup 6. Tải file từ mục **Artifacts** của lượt chạy thành công trong GitHub Actions.

## Tạo bộ cài mới bằng CMD

Cần Windows 64-bit, Python 3.12 x64, Git và Inno Setup 6. Đặt bản checkout dùng để build ở đường dẫn không dấu, ví dụ `E:\Hieu\TuHocBuild`. Nếu sao chép dự án hiện có, giữ thư mục ẩn `.git` và bỏ qua `setup\output`. Đường dẫn có dấu có thể làm linker của Nuitka báo `LNK1104`.

```cmd
cd /d E:\Hieu\TuHocBuild
dir "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
py -3.12 -m pip install -r .\setup\requirements.txt
py -3.12 .\setup\build_windows.py --version 1.0.0 --iscc "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
```

Nếu Inno Setup được cài ở nơi khác, thay đường dẫn sau `--iscc` bằng đường dẫn thực tế đến `ISCC.exe`. Sau khi build thành công, gửi file `setup\output\1.0.0\CungHocCungVui-Setup-1.0.0.exe` cho máy cần cài. Giữ lại thư mục `setup\output\1.0.0\main.dist` để tạo patch về sau.

Nếu build lỗi và cần chạy lại cùng phiên bản, đổi tên thư mục kết quả dở trước, ví dụ `ren setup\output\1.0.0 1.0.0-failed`. Giữ nguyên thư mục của các bản đã phát hành.

### Nếu dùng PowerShell ở thư mục gốc dự án

Chạy từ checkout có đường dẫn không dấu. Cú pháp `$iscc` dưới đây chỉ dùng trong PowerShell.

```powershell
py -3.12 -m pip install -r setup/requirements.txt
$iscc = Join-Path ${env:ProgramFiles(x86)} 'Inno Setup 6\ISCC.exe'
py -3.12 setup/build_windows.py --version 1.0.0 --iscc $iscc
```

Bộ cài xuất ra `setup/output/1.0.0/`. Nuitka biên dịch mã ứng dụng thành mã máy. JSON và media học liệu được đóng gói dưới dạng file thông thường. Hồ sơ và SQLite được tạo khi mở ứng dụng, dưới `%LOCALAPPDATA%\TuHocBeta`.

Để cập nhật, chạy workflow với phiên bản cao hơn rồi cài file EXE mới vào thư mục cài hiện có. Inno Setup dùng cùng AppId. Bản cập nhật là bộ cài đầy đủ, dữ liệu hồ sơ nằm ngoài thư mục cài. Các file học liệu thiếu được bổ sung khi mở môn. Các file học liệu đã có trong hồ sơ được giữ để bảo toàn chỉnh sửa của người dùng.

## Tạo bộ cập nhật chênh lệch

Giữ nguyên hai thư mục `setup/output/1.0.0/main.dist` và `setup/output/1.0.1/main.dist` sau khi build hai bộ cài đầy đủ. Dùng chính thư mục của bản cũ đã phát hành. Build lại cùng số phiên bản có thể tạo file khác với file đã cài trên máy người dùng.

Chạy từ CMD đang ở thư mục `setup`:

```cmd
py -3.12 build_patch.py --from-version 1.0.0 --to-version 1.0.1 --iscc "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
```

Kết quả nằm trong `setup/output/1.0.0-to-1.0.1/CungHocCungVui-Update-1.0.0-to-1.0.1.exe`.
Gói chứa file mới và file có SHA-256 khác, cùng danh sách chính xác các file cần bỏ. Đóng ứng dụng trước khi chạy. Bộ cập nhật tìm thư mục cài qua Inno Setup và kiểm tra cả phiên bản lẫn SHA-256 của bản gốc. Nếu máy chưa cài app, đang ở phiên bản khác hoặc đã sửa file trong thư mục cài, dùng bộ cài đầy đủ.

Dữ liệu tại `%LOCALAPPDATA%\TuHocBeta` nằm ngoài phạm vi của patch, gồm cả bản sao học liệu trong hồ sơ.
