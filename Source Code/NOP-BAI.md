# Chốt và chạy lại De Fuste từ mã commit

Mục 7 và 8 của đề yêu cầu mã nguồn chạy được trên GitHub, README có kiểm thử bốn tình huống và video 3–5 phút quay từ đúng commit đã nộp, có nêu mã commit. Nhóm nên kiểm tra thêm bản giải đáp mới nhất của ban tổ chức về quyền truy cập và chia sẻ dữ liệu.

## 1. Tách ba phần

| Phần | Lưu ở đâu | Cách đối chiếu |
| --- | --- | --- |
| Mã nguồn, giao diện, prompt, tệp khóa phiên bản thư viện, đặc tả API, kiểm thử và README | GitHub của đội | Mã commit đầy đủ và đường dẫn đến thư mục có `app.py` |
| Dữ liệu gốc của đề | Bản được cấp, đặt tại `data/working_capital.sqlite` hoặc trỏ `VK_DATA` đến tệp | SHA-256 trong [data/SHA256SUMS](data/SHA256SUMS) |
| Khóa, tài khoản, phiên, CIC mô phỏng đã đồng ý, phiếu, bản nháp, nhật ký | Kho riêng từng môi trường, mặc định `.private/` ở bản mới hoặc đường dẫn `VK_PRIVATE` | Khởi tạo riêng khi chạy lại. Không chia sẻ kho này. |

Mã commit xác định phiên bản trong Git. SHA-256 của SQLite đối chiếu nội dung tệp được cấp. Cả hai đều không phải bản sao dữ liệu. Giữ bản gốc được phép sử dụng ở nơi nhóm có thể lấy lại. Nếu ban tổ chức yêu cầu chuyển dữ liệu, theo kênh và quyền chia sẻ họ quy định.

## 2. Chốt bản trên GitHub

1. Xác định đúng kho của đội và đúng thư mục mã. Dùng một nhánh riêng từ kho đó, ví dụ `codex/de-fuste-submit`. Nếu máy đang có lịch sử Git khác, dùng bản clone riêng của kho đội để tích hợp. Giữ nguyên bản đang làm và các phần của đồng đội.
2. Giữ một đường dẫn chạy chính. README ở gốc kho cần dẫn tới thư mục này nếu mã nằm trong thư mục con. Soát lại bốn mã hồ sơ, chi phí, ngày giả định và phiên bản trên GitHub, BRD và video. Tránh để hai README chỉ hai kết quả khác nhau cho cùng kịch bản.
3. Chọn đúng tệp khi đưa vào Git. Giữ `prompts/`, `tests/`, các JSON mà kiểm thử đọc trong `docs/`, tệp sao kê mẫu, `requirements.txt`, `THIRD_PARTY.txt` và `data/SHA256SUMS`. Không đưa thư mục Git khác, bản ZIP, kho phiên, khóa, tệp sao lưu hay SQLite vào phần nộp mã. Kiểm tra cả tệp đã được theo dõi từ trước vì `.gitignore` không xóa chúng.
4. Xem `git status --short`, `git diff --cached --stat` và `git diff --cached` trong phiên riêng trước khi commit. Sau khi nhóm hợp nhất thay đổi và đẩy lên GitHub, chọn commit cuối thực sự có trên GitHub. Nếu dùng squash hoặc merge, lấy mã sau bước đó.
5. Ghi kết quả `git rev-parse HEAD` ở bản đã chốt vào phiếu nộp và video. Lưu đường dẫn theo mẫu `https://github.com/OWNER/REPO/tree/SHA` với giá trị thật. Kiểm tra người chấm có quyền mở liên kết. Không sửa README để chèn mã của chính commit đó vì lần commit tiếp theo sẽ tạo mã mới.

## 3. Thử lại ở thư mục trống

Ví dụ PowerShell dưới đây dùng một thư mục mới, một bản dữ liệu đã được cấp và Python 3.11 có sẵn các thư viện trong `requirements.txt`. Nếu máy chưa có môi trường, xem [README](README.md). Không gõ khóa API hay mật khẩu khi đang quay.

```powershell
$repo = Read-Host 'URL kho GitHub đã nộp'
$sha = Read-Host 'Mã commit đầy đủ đã nộp'
$folder = Join-Path $env:TEMP ('de-fuste-' + [guid]::NewGuid().ToString('N'))
git clone --no-checkout $repo $folder
if ($LASTEXITCODE) { throw 'Không lấy được kho' }
Set-Location -LiteralPath $folder
git switch --detach $sha
if ($LASTEXITCODE) { throw 'Không tìm thấy commit đã nộp' }
git rev-parse HEAD
git status --short
```

Nếu ứng dụng nằm trong thư mục con, chuyển đến thư mục chứa `app.py` và `verify_submission.py`. Sau đó chạy trong cùng cửa sổ.

```powershell
$env:VK_DATA = (Resolve-Path -LiteralPath (Read-Host 'Đường dẫn working_capital.sqlite gốc') -ErrorAction Stop).Path
$env:VK_PRIVATE = Join-Path $env:TEMP ('de-fuste-state-' + [guid]::NewGuid().ToString('N'))
python verify_submission.py --commit $sha
if ($LASTEXITCODE) { throw 'Kiểm tra lại mã nguồn hoặc dữ liệu' }
python -B -m pytest -q -p no:cacheprovider
if ($LASTEXITCODE) { throw 'Kiểm thử chưa đạt' }
python -B reproduce.py
if ($LASTEXITCODE) { throw 'Chưa tái lập được kết quả' }
```

Chạy thêm bộ kiểm thử giao diện nêu trong README nếu máy có Node.js. Dùng `python -B run.py --no-browser --port 8735` khi cổng 8735 còn trống. Mở `http://127.0.0.1:8735/`. Nếu cổng đã có dịch vụ, chọn một cổng trống khác để tránh mở nhầm bản cũ. Chỉ xem thông tin đăng nhập ở tệp riêng `tai-khoan-demo.txt` ngoài khung hình. Để quay hội thoại trực tuyến, cấu hình riêng khóa và ngân sách được cấp trong môi trường demo trước khi chạy, không chép cả kho phiên cũ.

`verify_submission.py` chỉ đọc dữ liệu. Khi có `--commit`, công cụ kiểm tra mã đầy đủ, trạng thái Git, một số tệp bắt buộc và tên tệp riêng thường gặp. Đây là kiểm tra cục bộ. Vẫn cần kiểm tra quyền xem trên GitHub, nội dung tệp, lịch sử kho và phiên bản mà máy chủ thực sự chạy.

## 4. Trước khi quay

- Đối chiếu bốn tình huống trong [README](README.md). SME0009 so sản phẩm thị trường và VPBank. SME1091 chỉ xét VPBank và cách không vay. SME0007 kiểm tra việc vay bù lỗ. SME1339 đi từ lời khai, rà soát của RM đến phương án có điều kiện.
- Dùng dữ liệu minh họa, che định danh cá nhân, cho thấy bước đồng ý, nguồn số liệu, RM duyệt nội dung trước khi gửi và nhật ký. Không diễn đạt thành phê duyệt tín dụng.
- Lưu bên ngoài Git một phiếu ghi URL, thư mục chạy, mã commit đầy đủ, SHA-256 của dữ liệu, phiên bản Python, mô hình, kết quả kiểm thử và tên video. Không ghi bí mật. Câu chữ của AI có thể khác giữa các lần chạy. Dùng số liệu, điều kiện và quyền truy cập làm căn cứ đối chiếu.
- Nếu thay đổi mã sau khi quay, kiểm tra lại commit được chọn và quay lại từ đúng bản nộp. Đừng dùng mã của nhánh cũ hay SHA-256 của ZIP thay cho mã commit.
