# Bộ cài Windows

Workflow **Windows Setup** tạo `CungHocCungVui-Setup-<phiên-bản>.exe` bằng Python 3.12 x64, Nuitka và Inno Setup 6. Tải file từ mục **Artifacts** của lượt chạy thành công trong GitHub Actions.

Để build trên Windows từ gốc dự án:

```powershell
py -3.12 -m pip install -r setup/requirements.txt
$iscc = Join-Path ${env:ProgramFiles(x86)} 'Inno Setup 6\ISCC.exe'
py -3.12 setup/build_windows.py --version 1.0.0 --iscc $iscc
```

Bộ cài xuất ra `setup/output/1.0.0/`. Nuitka biên dịch mã ứng dụng thành mã máy. JSON và media học liệu được đóng gói dưới dạng file thông thường. Hồ sơ và SQLite được tạo khi mở ứng dụng, dưới `%LOCALAPPDATA%\TuHocBeta`.

Để cập nhật, chạy workflow với phiên bản cao hơn rồi cài file EXE mới vào thư mục cài hiện có. Inno Setup dùng cùng AppId. Bản cập nhật là bộ cài đầy đủ, dữ liệu hồ sơ nằm ngoài thư mục cài. Các file học liệu thiếu được bổ sung khi mở môn. Các file học liệu đã có trong hồ sơ được giữ để bảo toàn chỉnh sửa của người dùng.
