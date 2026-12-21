# Dữ liệu đầu vào

[Dataset chính thức của Hack4Biz · Vòng 2 · Chủ đề 1](https://drive.google.com/file/d/1PkbwqXbcDRku2k7hSyFzLYdfKkKtBGZr/view?usp=sharing) chứa dữ liệu giả lập v1.1.0 chốt ngày 03/12/2026. Dùng gói BTC cấp cho đội. Giải nén bên ngoài kho mã.

## Tệp cần để chạy ứng dụng

Lấy `ai-working-capital-financing/data/working_capital.sqlite` (73.723.904 byte, 1.350 hồ sơ và 25 sản phẩm). Chép tệp đó vào thư mục này hoặc đặt biến môi trường `VK_DATA` trỏ tới tệp gốc. Nếu có cả hai, ứng dụng ưu tiên `VK_DATA`.

Ví dụ trong PowerShell, tại thư mục có `app.py`, dùng Python 3.11 trở lên và thay đường dẫn mẫu bằng thư mục đã giải nén.

```powershell
$dataset = 'D:\Hack4Biz\ai-working-capital-financing'
$env:VK_DATA = Join-Path $dataset 'data\working_capital.sqlite'
python verify_submission.py
```

Trên macOS/Linux có thể dùng `export VK_DATA="/path/to/ai-working-capital-financing/data/working_capital.sqlite"` trong terminal khởi chạy. Nếu đặt biến ở terminal thì chạy ứng dụng trong cùng terminal đó.

Bộ kiểm tra chỉ đọc tệp và đối chiếu [SHA-256](SHA256SUMS). Nếu thiếu hoặc sai tệp, kiểm tra lại đường dẫn và lấy lại bản gốc. Không sửa mã đối chiếu. Ứng dụng không ghi vào SQLite đầu vào. Để chạy với kho phiên mới, đặt `VK_PRIVATE` trỏ tới thư mục trống riêng trước khi khởi động.

<a id="practice"></a>
## Tập luyện tập tùy chọn

BTC cung cấp hai CSV để đội tự đối chiếu. Giữ chúng trong thư mục `practice_set` gốc. Không chép vào `tests/`, đưa vào Git hay đóng gói cùng bài nộp.

Sau khi thiết lập môi trường Python theo [README chính](../README.md#testing), có thể kiểm tra thêm trong cùng cửa sổ PowerShell.

```powershell
$env:VK_PRACTICE = Join-Path $dataset 'practice_set'
python -m pytest -q tests/test_practice.py
```

Trên macOS/Linux dùng `VK_PRACTICE="/path/to/ai-working-capital-financing/practice_set" python -m pytest -q tests/test_practice.py`.

| Tệp trong thư mục đã chọn | Đối chiếu |
| --- | --- |
| `practice_t1_cashflow.csv` | 50 hồ sơ với số dư thấp nhất, tuần đáy và tuần âm đầu tiên |
| `practice_t1_eligibility.csv` | 684 cặp hồ sơ – sản phẩm với kết quả và lý do đủ điều kiện |

Khi không đặt biến, `python -m pytest -q -rs` bỏ qua mô-đun này. Khi đã đặt biến, đường dẫn sai, thiếu tệp hoặc tập tham chiếu không đầy đủ sẽ báo lỗi. Đặt `$env:VK_PRACTICE = ''` trong PowerShell hoặc `unset VK_PRACTICE` trên macOS/Linux để trở lại chế độ mặc định.

Chỉ chia sẻ mã, tài liệu hướng dẫn và mã đối chiếu. Giữ riêng dữ liệu gốc, khóa, tài khoản, lịch sử, nhật ký và bản sao lưu của từng môi trường.

