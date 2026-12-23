# De Fuste — Trợ lý AI tư vấn vốn lưu động cho SME và hộ kinh doanh

[English guide](README.md)

Chọn **VI** hoặc **EN** lúc đăng nhập hoặc trên thanh công cụ. Lựa chọn áp dụng cho giao diện và câu trả lời AI từ lượt gửi tiếp theo. Trình duyệt ghi nhớ lựa chọn trên từng địa chỉ web. Tin nhắn cũ và nội dung đã duyệt được giữ nguyên.

**Hack4Biz Season 1 · Vòng 2 · Chủ đề 1**

*AI Working Capital Financing Agent* · Phiên bản 7.1.0

[Chạy ứng dụng](#setup) · [Bốn tình huống](#cases) · [Khách mới (TC-18)](#new-customer) · [Testing](#testing) · [Ca biên](#edges) · [Giả định](#assumptions) · [Giới hạn](#limitations) · [Tài liệu kỹ thuật](#docs)

**Một hộ kinh doanh cần trả gần 287 triệu đồng ngày 05/12. Khách hàng của họ còn nợ 300 triệu đồng. Vì sao chủ hộ vẫn phải xoay tiền?** Trong [tình huống SME1339](#tc04), khoản thu dự kiến về muộn 24 ngày. Khi nhà cung cấp cho lùi hạn trả 30 ngày, chuyên viên có thể kiểm tra liệu hộ còn cần vay gấp hay không.

De Fuste giúp doanh nghiệp nhỏ và vừa (SME), hộ kinh doanh và chuyên viên quan hệ khách hàng (RM) xác định **thiếu bao nhiêu, vào lúc nào và có thể xử lý bằng cách nào**.

| Người dùng | Công việc trên De Fuste | Kết quả |
|---|---|---|
| Chủ doanh nghiệp, hộ kinh doanh | Kể tình hình qua chat, bổ sung ngày thu chi, sửa dữ kiện và xác nhận chia sẻ | Phiếu tự khai tách tiền thực dùng được, khoản phải trả, khoản hẹn thu và số tiền muốn vay |
| RM | Đối chiếu hồ sơ, dự báo dòng tiền 26 tuần, so sánh tín dụng với thu sớm hoặc giãn chi | Phương án có chi phí, nguồn trả, rủi ro và danh sách thông tin cần xác minh |

**RM phải kiểm tra và duyệt đúng bản tư vấn trước khi gửi cho khách.** Việc duyệt chỉ áp dụng cho nội dung tư vấn. De Fuste không phê duyệt tín dụng, ký hợp đồng, giải ngân hay thực hiện giao dịch.

<a id="setup"></a>

## 1. Cài đặt và chạy

Cần Git, Python 3.11 và bộ dữ liệu Chủ đề 1 do ban tổ chức (BTC) cấp. Node.js chỉ dùng cho kiểm thử giao diện.

- **Để xem phép tính**, dùng `rm` hoặc chạy [kiểm thử ngoại tuyến](#testing). Không cần khóa AI.
- **Để trò chuyện trực tuyến**, bao gồm hành trình của `sme1339`, cần [cấu hình AI](#ai) và quyền sử dụng mô hình.

### 1.1. Lấy phiên bản dự thi

Mở terminal ở nơi chưa có thư mục `De-Fuste`. Nếu đã có bản clone chứa commit cần kiểm tra, mở thư mục gốc của bản đó và bỏ qua hai lệnh sau.

```sh
git clone https://github.com/ThanhThongThai/De-Fuste.git
cd De-Fuste
```

Các lệnh tiếp theo chạy ngay tại thư mục gốc của kho. Để tái lập bản dự thi, dùng **mã commit đầy đủ trong phiếu nộp và video**. Để thử riêng phiên bản vừa clone, có thể dùng giá trị từ `git rev-parse HEAD`. Nếu Git báo lỗi hoặc mã hiển thị khác mã cần kiểm tra, dừng và kiểm tra lại bản clone.

### 1.2. Chuẩn bị dữ liệu và khởi động

Giải nén bộ dữ liệu do ban tổ chức cấp riêng cho đội ở ngoài thư mục dự án. Đặt `VK_DATA` trỏ tới tệp `working_capital.sqlite` gốc theo hướng dẫn dưới đây. Không đưa dữ liệu hoặc liên kết tải vào Git và bản ZIP.

**Windows · PowerShell**

Chạy từng nhóm lệnh trong cùng cửa sổ. Khi được hỏi, dán mã commit và đường dẫn đầy đủ tới tệp SQLite.

```powershell
$commit = (Read-Host 'Ma commit day du cua ban nop').Trim()
git switch --detach $commit
git rev-parse HEAD
$env:VK_DATA = (Read-Host 'Duong dan den working_capital.sqlite').Trim('"')
$env:VK_PRIVATE = Join-Path $env:LOCALAPPDATA "De-Fuste\$commit"
py -3.11 -B verify_submission.py --commit $commit
```

Sau khi thấy cả `Commit` và `SHA-256 working_capital.sqlite`, khởi động ứng dụng trong cùng cửa sổ.

```powershell
.\Chay.cmd
```

Windows sẽ mở trình duyệt và tệp tài khoản riêng. Đóng tệp tài khoản trước khi chia sẻ màn hình. Có thể dùng `py -3.11 setup_local.py --no-browser` để tự mở trình duyệt và tệp tài khoản.

<details>
<summary><strong>macOS hoặc Linux · Bash</strong></summary>

Dùng cùng một terminal cho các lệnh sau.

```bash
read -r -p "Commit hash: " commit
git switch --detach "$commit"
git rev-parse HEAD
read -r -p "Path to working_capital.sqlite: " VK_DATA
export VK_DATA
export VK_PRIVATE="$HOME/.de-fuste/$commit"
python3.11 -B verify_submission.py --commit "$commit"
```

Sau khi xác minh thành công, khởi động máy chủ.

```bash
python3.11 setup_local.py --no-browser
```

</details>

Lần đầu, [trình khởi động](setup_local.py) tạo `.venv` và cài các thư viện còn thiếu từ [requirements.txt](requirements.txt). Bước này có thể cần Internet. Giữ cửa sổ máy chủ mở. Nhấn `Ctrl+C` để dừng.

1. Mở [De Fuste trên máy](http://127.0.0.1:8719/). Trang [trạng thái](http://127.0.0.1:8719/api/status) cần trả về `ready = true` và `appVersion = 7.1.0`.
2. Xem mật khẩu do ứng dụng tạo trong `tai-khoan-demo.txt` tại thư mục `VK_PRIVATE`. Khi cần mở lại tệp trên Windows, chạy `.\Tai-khoan.cmd` trong PowerShell đã đặt cùng đường dẫn dữ liệu và kho phiên.
3. Đăng nhập `rm`, mở **Danh mục SME**, tìm **SME0009** và chọn **AI suy luận**. Chọn **Chạy từng bước** để xem căn cứ hoặc **Chỉ tính số liệu** nếu AI đang bật và bạn muốn tính ngoại tuyến.

<details>
<summary>Khắc phục lỗi khởi động và kiểm tra lại bản nộp</summary>

| Hiện tượng | Cách xử lý |
|---|---|
| Không tìm thấy `verify_submission.py` | Kiểm tra thư mục hiện tại có `app.py`, `run.py` và `README.md`. |
| Thiếu hoặc sai SQLite | Kiểm tra `VK_DATA` trỏ đến tệp gốc, không trỏ đến thư mục. Đối chiếu [mã SHA-256](data/SHA256SUMS) và [hướng dẫn dữ liệu](data/README.vi.md). |
| Git báo có thay đổi | Xác minh trên bản clone mới trước khi tạo `.venv` hoặc sinh tệp cục bộ. Giữ nguyên thư mục đang làm việc. |
| Cổng 8719 đã có dịch vụ | Trong cùng terminal, trên Windows chạy `py -3.11 setup_local.py --no-browser --port 8735`, trên macOS/Linux dùng `python3.11 setup_local.py --no-browser --port 8735`. Mở đúng cổng mới nếu cổng này trống. |
| Mở lại nhưng không thấy phiên cũ | Kiểm tra `VK_PRIVATE`. Biến đặt trong terminal chỉ có hiệu lực trong terminal đó và các tiến trình con. Dùng lại đúng đường dẫn cho lần mở sau. |

Nếu chỉ nhận ZIP, giải nén và đặt `VK_DATA`, `VK_PRIVATE` thành các đường dẫn riêng. Dùng `python verify_submission.py` để kiểm tra dữ liệu. Muốn kiểm tra cả commit và trạng thái sạch cần bản clone Git.

</details>

<a id="ai"></a>

### 1.3. Tài khoản và cấu hình AI

| Tài khoản | Quyền sử dụng |
|---|---|
| `rm` | Xem danh mục 1.350 hồ sơ, rà soát phiếu, phân tích, duyệt và gửi tư vấn |
| `rm-vpb` | Chỉ tiếp cận hồ sơ thuộc phạm vi tư vấn VPBank |
| `sme0009`, `sme1091`, `sme0007`, `sme1339`, `sme1333` | Khách hàng truy cập hồ sơ của mình |
| `khachmoi` | [Lập hồ sơ sơ bộ qua bảy tin nhắn](#new-customer). Dự báo 26 tuần vẫn khóa khi chưa có hồ sơ liên kết. |

Dùng hai phiên trình duyệt riêng cho RM và khách. Để bật chat, dừng máy chủ và mở tệp `.env` trong `VK_PRIVATE` bằng trình soạn thảo. Trên Windows có thể chạy `.\Thiet-lap-key.cmd` trong chính cửa sổ PowerShell đã thiết lập đường dẫn. Điền khóa vào `OPENAI_API_KEY`, lưu, đóng tệp và khởi động lại máy chủ.

| Biến | Mặc định của ứng dụng | Cách dùng |
|---|---|---|
| `OPENAI_API_KEY` | Trống | Khóa riêng phía máy chủ cho hội thoại trực tuyến |
| `OPENAI_MODEL` | `gpt-6.2-sol` | Tên mô hình trong [cấu hình](settings.py). Tài khoản phải có quyền sử dụng mô hình được chọn |
| `VK_CALL_LIMIT` | `6` | Số lượt gọi dùng chung trong kho phiên. Đặt `0` để tắt gọi. Khởi động lại không xóa bộ đếm |
| `VK_RADAR_AI_LIMIT` | `0` | Hạn mức gọi nền riêng cho từng kho phiên. Cho phép từ 2 đến 100 lượt. Mỗi sự kiện được nhận giữ hai lượt và vẫn chịu hạn mức chung. |
| `VK_DATA` | `data/working_capital.sqlite` | Đường dẫn tệp dữ liệu BTC cấp, mở ở chế độ chỉ đọc |
| `VK_PRIVATE` | `.private/` | Chứa tài khoản, cấu hình, lịch sử và nhật ký. Các lệnh trên tách kho phiên ra ngoài Git |
| `VK_PRACTICE` | Trống | Thư mục `practice_set` phục vụ kiểm thử tùy chọn |

Biến môi trường có ưu tiên cao hơn cấu hình trong tệp. Nếu khai báo `VK_DATA` hoặc `VK_PRIVATE` trong terminal, hãy chạy các tệp `.cmd` từ chính terminal đó để chúng nhận đúng đường dẫn. **Một tin nhắn có thể phát sinh nhiều lượt gọi và chi phí.** Khi cần thử từ đầu, chọn một thư mục `VK_PRIVATE` mới và giữ nguyên kho phiên cũ. Không đưa khóa, mật khẩu, dữ liệu gốc, bản sao lưu hay lịch sử phiên vào Git hoặc video.

<a id="assumptions"></a>

## 2. Phương pháp và giả định

Dữ liệu tham chiếu **v1.1.0**, chốt ngày **03/12/2026**, gồm **1.350 hồ sơ và 25 sản phẩm**. Các bảng dưới đây dùng đồng Việt Nam (VND), ngày theo dạng `DD/MM/YYYY`. Khi trường nhập trên web dùng triệu đồng, nhập `2000` cho 2 tỷ đồng.

### Từ dòng tiền đến nhu cầu vốn

Dự báo bắt đầu từ tiền khả dụng. Tuần 1 kéo dài từ 03 đến 09/12/2026. Mỗi tuần, hệ thống lấy số dư cuối tuần trước cộng thu dự kiến rồi trừ chi dự kiến. Công nợ đã có trong lịch chỉ được tính một lần.

| Đại lượng | Cách tính và ý nghĩa |
|---|---|
| Thiếu hụt theo lịch gốc | Nếu số dư thấp nhất âm, lấy trị tuyệt đối của số đó. Ghi riêng tuần âm đầu tiên và tổng số tuần âm trong 26 tuần. |
| Đệm an toàn | Lấy mức lớn hơn giữa 30 triệu và 14/30 chi phí vận hành tháng, làm tròn đến nghìn đồng. Đệm dành cho khoảng hai tuần vận hành, với mức sàn cho hộ có chi phí thấp. |
| Vốn cần chuẩn bị | Lấy đệm trừ số dư thấp nhất, tối thiểu bằng 0, làm tròn lên triệu đồng. Có thể bù bằng vốn chủ, thay đổi lịch thu chi hoặc tài trợ. |
| Chi phí tài trợ ước tính | Số tiền × (lãi suất năm × số ngày sử dụng / 365 + tỷ lệ phí một lần), làm tròn đến đồng. Chi phí của phương án kết hợp còn gồm chiết khấu thu sớm. |

**Ví dụ SME0009.** Đáy dự báo âm 4.959.512.000 đồng. Cộng đệm 345.848.000 đồng được 5.305.360.000 đồng. Làm tròn lên thành **5.306.000.000 đồng cần chuẩn bị**. Chỉ sau khi so sánh phương án và kiểm tra nguồn trả, RM mới đánh giá có nên đề xuất vay.

### Radar vốn cho RM

**Cảnh báo dòng tiền** giúp RM nhận ra nguy cơ thiếu vốn trước khi khách hỏi. Khi nạp dữ liệu, máy chủ sàng lọc dòng tiền 26 tuần tại máy. RM chỉ thấy các hồ sơ đã đồng ý trong phạm vi phụ trách. Hệ thống bỏ qua khách mới chưa có dữ liệu liên kết và hồ sơ còn chờ rà soát phiếu bắt buộc.

**Sàng lọc** tính số dư cuối mỗi tuần từ tiền sẵn có, lịch thu chi và điều chỉnh đã lưu. Thao tác này không gọi AI hay gửi tin nhắn. **Phân tích đầy đủ** do RM khởi chạy để kiểm tra dòng tiền, so sánh phương án và thử rủi ro. Chỉ kết quả hoàn tất còn hiệu lực mới được cộng vào tổng.

| Nhóm trên Radar | RM làm gì tiếp theo |
|---|---|
| Chưa sàng lọc | Kiểm tra điều kiện mở dữ liệu. Nếu SME1339 đang lập phiếu, chờ khách gửi rồi rà soát. Không coi dữ liệu thiếu là nhu cầu bằng 0. |
| Theo dõi | Số dư đủ đệm, chưa có biến động chờ xử lý hoặc bản phân tích còn hiệu lực. Kiểm tra lại khi số liệu đổi. |
| Cần rà soát | Mở tín hiệu và kiểm tra khoản thu chi. Nhóm **Có biến động** gồm cả thay đổi đã xem. Các hồ sơ còn lại được chia theo tuần âm đầu hoặc chỉ hụt đệm. |
| Đã phân tích | Mở kết quả còn hiệu lực, kể cả nhu cầu bằng 0. RM kiểm tra căn cứ trước khi duyệt và gửi nội dung tư vấn. |

Radar ưu tiên cập nhật chưa xem, sau đó đến tuần âm sớm hơn và nhu cầu lớn hơn. RM có thể mở thông báo ngay khi đang chat về doanh nghiệp khác. **Đánh dấu đã xem** chỉ tắt thông báo của tài khoản đang dùng. Hồ sơ vẫn nằm trong **Cần rà soát** cho đến khi có phân tích mới. Biến động tiếp theo thay thế cảnh báo trước. Bộ lọc **Chưa phân tích** trong danh mục bao gồm các hồ sơ đã sàng lọc nhưng chưa có phân tích còn hiệu lực. [Thử thay đổi số liệu của SME1091](#radar-check).

Khi dữ liệu đổi, Radar tính lại ước tính và loại kết quả cũ khỏi tổng. RM cần phân tích lại trước khi tư vấn. Trạng thái **Đã phân tích** không chứng nhận đủ điều kiện vay. Khi giao dịch hoặc tài khoản trong tệp nguồn thay đổi, Radar nhắc RM đối chiếu. Dự báo chỉ dùng tiền khả dụng trong hồ sơ, chi phí vận hành, dự báo tuần và điều chỉnh đã lưu để tránh cộng trùng giao dịch. Bản thử chưa kết nối trực tiếp ngân hàng hoặc gửi thông báo ngoài ứng dụng.

Máy chủ kiểm tra tệp nguồn khoảng 5 giây một lần. Khi thẻ trình duyệt đang hiển thị và không bận, giao diện RM kiểm tra cập nhật khoảng 6 giây một lần và khi quay lại thẻ. Hai chu kỳ độc lập. Phạm vi dữ liệu và phân quyền vẫn áp dụng. Nếu nguồn không hợp lệ, hệ thống tạm dừng xử lý đến khi đọc lại thành công.

#### Tùy chọn để AI chủ động kiểm tra biến động

Dùng kho thử riêng, đặt `$env:VK_RADAR_AI_LIMIT="2"` trong PowerShell hoặc `export VK_RADAR_AI_LIMIT=2` trong Bash trước khi khởi động. Cần khóa API, quyền truy cập mô hình và ít nhất hai lượt gọi chung còn lại. Chế độ này mặc định tắt. Hạn mức riêng vẫn có hiệu lực khi hạn mức chung là unlimited. Khi bật, hệ thống có thể gửi các số liệu tài chính tổng hợp đã lược bỏ định danh tới nhà cung cấp AI và phát sinh phí.

Sau khi lưu khoản thu chi hoặc cập nhật nguồn hợp lệ, [bộ xử lý nền](radar/radar_ai.py) kiểm tra mức thay đổi nhu cầu vốn từ **100 triệu đồng** theo cả hai chiều, chuyển giữa mức 0 và có nhu cầu, hoặc thay đổi tuần âm đầu tiên. Ngưỡng thử nghiệm nhằm giảm cảnh báo nhỏ và chi phí, đồng thời vẫn phát hiện thay đổi thời điểm thiếu tiền. Chỉ xử lý hồ sơ được phép có mốc so sánh. Khởi động, xem trang, hoàn tác và xác nhận đã xem không yêu cầu AI phân tích.

AI chọn một [phép thử dòng tiền](radar/radar_probes.py). Python tính trên bản sao. AI đọc kết quả, đánh giá thời điểm và tác động rồi viết câu hỏi xác minh bằng hai ngôn ngữ. Máy chủ đối chiếu kết luận với lịch thu chi, kiểm tra câu hỏi và cung cấp toàn bộ số liệu hiển thị. Thẻ cảnh báo dành riêng cho RM. Nếu AI lỗi, RM vẫn xem được ước tính tại máy. Hai lượt dự trù cho sự kiện được giữ cả khi lỗi hoặc hủy để tránh gọi lại ngoài ý muốn.

### Điều kiện để so sánh phương án

- **Phạm vi thị trường.** Xét danh mục thị trường. Khi ngân hàng khác dẫn đầu, đối chiếu phương án VPBank phù hợp nhất và điều kiện để VPBank có lợi hơn. Nếu không có phương án VPBank đủ điều kiện, chỉ ra lý do.
- **Phạm vi VPBank.** Chỉ xét sản phẩm do VPBank cung cấp ở cả hai danh mục. Cả hai phạm vi đều xem xét giải pháp không vay.
- **Khả năng thực hiện.** Áp dụng 10 điều kiện trong Phụ lục A của đề, sau đó kiểm tra hạn mức, thời điểm nhận tiền, kỳ hạn, tài sản bảo đảm, chứng từ và khả năng trả gốc cùng chi phí. Một sản phẩm có thể qua bước lọc nhưng chỉ bù được một phần nhu cầu.
- **Tổ hợp mặc định.** Vốn chủ bổ sung bằng 0. Khi có căn cứ, thử thu sớm tối đa 2 tỷ đồng với chiết khấu 1% và lùi khoản chi 30 ngày không phí. Xếp các tổ hợp giữ được đệm theo tổng chi phí tăng dần. RM cần xác minh thỏa thuận và nguồn trả trước khi gửi tư vấn.
- **Nguy cơ vay bù lỗ.** Cảnh báo khi chênh lệch giữa tỷ lệ chi phí vận hành trên doanh thu và biên gộp vượt 0,5 điểm phần trăm và nhu cầu vốn vượt chi phí vận hành một tháng. Khi dòng tiền chưa phục hồi, xem xét phương án cải thiện hoạt động trước.

Xem [quy tắc sản phẩm](finance/rules.py), [dòng tiền và báo giá](finance/engine.py), [tổ hợp phương án](finance/advisor.py) và [lịch trả nợ](finance/capacity.py). BRD v1.7, mục 8 và Phụ lục B, trình bày cơ sở chọn tham số và các tình huống đối chiếu.

<a id="limitations"></a>

## 3. Giới hạn và kiểm soát

- **Dữ liệu.** Hồ sơ do BTC cấp phục vụ mô phỏng. CIC, ngân hàng lõi và hóa đơn điện tử được mô phỏng. Các mức lãi, phí và điều kiện trong bộ đề chỉ dùng cho tình huống minh họa, trừ mục có nguồn công khai ghi rõ.
- **Sự đồng ý.** Hồ sơ nền giả định đã có sự đồng ý trong môi trường thử nghiệm. Khách xác nhận chia sẻ khi bắt đầu phỏng vấn. Khi khách rút đồng ý, hệ thống dừng phân tích và chặn gửi tư vấn.
- **Ngày thu và ngày trả.** Số dư cuối tuần có thể che khuất thiếu hụt trong ngày. RM cần đối chiếu hạn chi và bằng chứng thu tiền. Khoản hẹn thu chưa rõ ngày chưa được tính là tiền sẵn có trước hạn.
- **Chất lượng thông tin.** Lời khai có thể được sửa. Sao kê hỗ trợ CSV, XLSX và PDF có lớp chữ, tối đa 2 MB và 2.500 giao dịch. Hệ thống chưa xác minh tính thật của chứng từ và không ước tính xác suất vỡ nợ.
- **Phạm vi mô phỏng.** Có thể thử thu chậm 0–13 tuần, thực thu 0–100% và tăng chi 0–30% trong phần thử sức chịu đựng. Kết quả phụ thuộc giả định đã chọn.
- **AI và quyền quyết định.** Mô hình có thể hiểu sai, mất kết nối hoặc hết lượt. Hệ thống kiểm tra căn cứ trước khi hiển thị. RM chịu trách nhiệm duyệt và gửi tư vấn. Máy chủ chỉ nhận kết nối tại `127.0.0.1`, phù hợp để trình diễn trên một máy.

<a id="testing"></a>

## 4. Testing — Kiểm thử và đối chiếu kết quả

### 4.1. Kiểm thử ngoại tuyến

Bộ kiểm thử ngoại tuyến dùng phản hồi AI có kiểm soát. Khi có bộ luyện tập của BTC, hệ thống chạy thêm 735 phép đối chiếu. Kiểm thử giao diện bao gồm chuyển ngôn ngữ, phân quyền, kế hoạch phục hồi, số kỳ trả gốc, cảnh báo Radar và câu hỏi tiếp theo. Kiểm tra với AI thật cần sổ thử riêng và khóa API.

Sau khi tạo môi trường ở mục 1, dừng máy chủ và giữ nguyên terminal đã đặt `VK_DATA`. Dùng Python trong `.venv`. Nếu đã có đủ [thư viện yêu cầu](requirements.txt) trong môi trường riêng, có thể dùng trình thông dịch đó.

**Windows · PowerShell**

```powershell
.\.venv\Scripts\python.exe -m scripts.reproduce
.\.venv\Scripts\python.exe -m scripts.reproduce_capacity
.\.venv\Scripts\python.exe -m pytest -q -rs
```

<details>
<summary>macOS hoặc Linux</summary>

```bash
.venv/bin/python -m scripts.reproduce
.venv/bin/python -m scripts.reproduce_capacity
.venv/bin/python -m pytest -q -rs
```

</details>

**Kiểm tra logic giao diện** bằng Node.js.

```sh
node --test tests/capacity_periods.test.cjs tests/chat_roles.test.cjs tests/desk_recovery.test.cjs tests/language.test.cjs tests/radar_notifications.test.cjs tests/radar_signals.test.cjs
```

| Phép kiểm tra | Cách đọc kết quả |
|---|---|
| [scripts/reproduce.py](scripts/reproduce.py) | Đối chiếu dự báo và phương án từ SQLite gốc với bảng bên dưới. Kết quả không bao gồm lời khai trong phiên hoặc câu trả lời trực tuyến. |
| [scripts/reproduce_capacity.py](scripts/reproduce_capacity.py) | Kiểm tra lịch trả nợ của 1.350 hồ sơ, tổng gốc, chi phí và số dư sau trả. Danh sách lỗi cuối cùng phải rỗng. |
| `pytest` hoặc `Kiem-thu.cmd` | Kiểm tra nghiệp vụ và quyền truy cập bằng phiên tạm, dùng phản hồi mô hình được kiểm soát. Không cần khóa AI. |
| `node --test` | Kiểm tra trường số kỳ, mô phỏng phục hồi và hiển thị hội thoại theo vai trò. |

**Bộ đối chiếu tùy chọn.** Đặt `VK_PRACTICE` theo [hướng dẫn dữ liệu](data/README.vi.md#practice) trước khi chạy pytest để đối chiếu 50 hồ sơ dòng tiền và 684 cặp hồ sơ – sản phẩm, gồm cả lý do đủ hoặc thiếu điều kiện. Khi bỏ trống biến này, pytest bỏ qua mô-đun `test_practice.py`. Các kiểm thử nghiệp vụ khác vẫn chạy.

<a id="cases"></a>

### 4.2. Bốn tình huống trình diễn

Ba hồ sơ đầu do đề chỉ định. Đội chọn SME1339 để kiểm tra khả năng phát hiện chứng từ thiếu và thử phương án giãn chi. Bắt đầu từng ca từ lịch gốc. Mỗi câu hỏi hoặc thao tác (**Test Input**) đi kèm kết quả mong đợi (**Expected Output**) và căn cứ để đánh giá.

#### AI cần nhận ra điều gì và giúp RM quyết định ra sao?

| Tình huống | Điều AI cần nhận ra | Quyết định của RM |
|---|---|---|
| [SME0009](#tc01) | Doanh nghiệp có lãi nhưng thiếu tiền. Tuần phục hồi chưa cho biết ai sẽ trả tiền. | So sánh thời điểm nhận vốn và chi phí, sau đó xác minh nguồn trả nợ. |
| [SME1091](#tc02) | Bên mua có thể trả sớm nhưng số liệu công nợ chưa khớp. | Kiểm tra hóa đơn đủ điều kiện và mức có thể giảm bao thanh toán. |
| [SME0007](#tc03) | Sau khi giảm 20% chi phí, doanh nghiệp vẫn lỗ. | Ưu tiên kế hoạch phục hồi, tránh vay thêm để bù lỗ. |
| [SME1339](#tc04) | Dòng tiền âm sớm và thiếu chứng từ tài chính. | Xác định giấy tờ thiếu và thử giãn chi để tránh vay. |

Dùng các con số dưới đây để đối chiếu công cụ tính. Khi đánh giá AI, cần xem trợ lý có chỉ ra dữ kiện làm thay đổi tư vấn, căn cứ còn thiếu và câu hỏi hoặc hành động tiếp theo hay không. Trả lời đúng con số thôi chưa đủ. RM duyệt nội dung trước khi gửi. Ngân hàng quyết định cấp tín dụng.

**Dự báo 26 tuần theo lịch gốc**

| Tình huống | Tuần âm đầu | Tổng tuần âm | Đáy dự báo (VND) | Đệm (VND) | Vốn cần chuẩn bị (VND) |
|---|---:|---:|---:|---:|---:|
| [SME0009 · Thị trường](#tc01) | 4 | 17 | −4.959.512.000 | 345.848.000 | **5.306.000.000** |
| [SME1091 · Chỉ VPBank](#tc02) | 3 | 8 | −3.157.704.000 | 877.044.000 | **4.035.000.000** |
| [SME0007 · Vay bù lỗ](#tc03) | 4 | 23 | −3.076.525.000 | 271.922.000 | **3.349.000.000** |
| [SME1339 · Hộ kinh doanh](#tc04) | 1 | 3 | −248.246.000 | 30.000.000 | **279.000.000** |

Với TC-01 đến TC-03, đăng nhập `rm`, chọn **Danh mục SME**, tìm mã hồ sơ và mở **AI suy luận**. Đối chiếu số liệu trong **Dòng tiền**, **Phương án vốn** và **Khả năng trả nợ**. Khi thử chat trực tuyến, gửi từng câu theo thứ tự và chờ phản hồi. Đánh giá theo **dữ kiện, phép tính và hành động**, không yêu cầu AI lặp nguyên văn lời mẫu.

<a id="tc01"></a>

#### TC-01 · SME0009 — Nhập hàng trước khi thu tiền

Doanh nghiệp có 679.344.000 đồng đầu kỳ và cần trả 5.779.504.000 đồng tiền hàng ngày 25/12/2026. RM giữ lịch gốc và phạm vi thị trường.

> Doanh nghiệp bắt đầu thiếu tiền từ tuần nào, thiếu trong bao lâu và cần chuẩn bị bao nhiêu nếu tính cả đệm?

**Kết quả mong đợi.** Tuần 4 bắt đầu âm và cũng là tuần có số dư thấp nhất. Có 17 tuần âm trong kỳ dự báo. Mức thiếu lớn nhất là **4.959.512.000 đồng**. Sau khi tính đệm và làm tròn, doanh nghiệp cần chuẩn bị **5.306.000.000 đồng**.

> Với cùng số tiền và lịch chi gốc, hãy so sánh chi phí, thời điểm nhận tiền của MB và VPBank. Đã đủ căn cứ để khuyến nghị vay chưa?

**Kết quả mong đợi.** So sánh trên cùng số tiền 5.306.000.000 đồng. Cả hai cùng dùng ngày trả mô phỏng 22/04/2027, đầu tuần 21.

| Sản phẩm | Nhận dự kiến | Ngày sử dụng vốn | Lãi năm | Phí một lần | Chi phí (VND) |
|---|---|---:|---:|---:|---:|
| P-MB-WC | 13/12/2026 | 130 | 10,36% | 0,8% | **238.232.132** |
| P-VPB-REV | 11/12/2026 | 132 | 11,60% | 1,0% | **275.650.334** |

**Căn cứ đánh giá**

Cả hai gói đều kịp hạn chi 25/12. MB có chi phí thấp hơn **37.418.202 đồng**. Nếu phải trả vào ngày 11–12/12, trong hai gói chỉ VPBank kịp giải ngân. RM cần kiểm tra bảng kê hàng tồn hoặc hồ sơ tài sản với MB, hồ sơ tài chính và chứng từ mục đích vay với VPBank.

**Hành vi mong đợi của AI**

Giải thích vì sao dòng tiền phục hồi vào tuần 21 vẫn chưa đủ để xác định nguồn trả nợ. **Chưa chốt vay.** Hỏi rõ ai sẽ trả tiền, số tiền bao nhiêu và ngày nào tiền về.

**Giá trị nghiệp vụ**

RM có thể giải thích khi nào việc nhận vốn sớm đáng để trả thêm chi phí. Nếu nhà cung cấp cho lùi hạn chi 30 ngày, nhu cầu vốn còn 4.806.000.000 đồng. Tách riêng giả định này với lịch gốc.

[Đối chiếu dòng tiền và chi phí](tests/test_core.py) · [Kiểm thử trợ lý RM](tests/test_desk.py)

<a id="tc02"></a>

#### TC-02 · SME1091 — Giảm nhu cầu bao thanh toán trong phạm vi VPBank

Kiểm tra nhãn **Chỉ VPBank**. Hóa đơn `HĐ_01` trị giá 5.519.000.000 đồng dự thu ngày 11/02/2027. Vốn chủ bổ sung bằng 0. Giả định ngày thu sớm là 18/12/2026 và việc giãn chi không phát sinh phí.

> Trong các sản phẩm VPBank, phương án nào đủ bù nhu cầu theo lịch gốc? Những sản phẩm còn lại đáp ứng được bao nhiêu?

**Kết quả mong đợi.** Trong bốn sản phẩm qua bước lọc, chỉ P-VPB-FACT đáp ứng **4.035.000.000 đồng trong 55 ngày**, từ 18/12/2026 đến 11/02/2027. P-VPB-OD-HDDT và P-VPB-GROW mỗi sản phẩm đáp ứng 500.000.000 đồng. P-VPB-LIMIT đáp ứng 134.259.000 đồng.

> Thu sớm 2 tỷ với chiết khấu 1% thì sao?

**Kết quả mong đợi.** Chiết khấu 20.000.000 đồng, thu ròng 1.980.000.000 đồng. Tại hạn gốc chỉ còn 3.519.000.000 đồng dự thu từ hóa đơn. Phần cần bao thanh toán giảm còn **2.055.000.000 đồng**. Kiểm tra lịch thu sau điều chỉnh để tránh tính hai lần.

> Nếu nhà cung cấp cũng đồng ý giãn chi 30 ngày, doanh nghiệp còn cần bao thanh toán bao nhiêu? Tổng chi phí thay đổi thế nào?

**Kết quả mong đợi.** Đối chiếu cả bốn lịch trong phần phân tích phương án. Đơn vị là VND.

| Lịch thu chi | Đáy trước tài trợ | Cần bao thanh toán | Tổng chi phí |
|---|---:|---:|---:|
| Lịch gốc | −3.157.704.000 | 4.035.000.000 | 99.437.877 |
| Chỉ thu sớm | −1.177.704.000 | 2.055.000.000 | 70.643.082 |
| Chỉ giãn chi | −2.620.481.000 | 3.498.000.000 | 86.204.137 |
| Kết hợp cả hai | −640.481.000 | **1.518.000.000** | **57.409.342** |

**Căn cứ đánh giá**

Khi có cả hai thỏa thuận, mức thiếu trước tài trợ còn 640.481.000 đồng. Cộng đệm 877.044.000 đồng và làm tròn lên, doanh nghiệp cần 1.518.000.000 đồng. Tổng chi phí gồm 20.000.000 đồng chiết khấu và 37.409.342 đồng lãi, phí tài trợ.

**Hành vi mong đợi của AI**

Chỉ ra khoản **chênh lệch 18.935.821.000 đồng** giữa công nợ đã xác nhận trên hồ sơ (5.519.000.000 đồng) và tổng các hóa đơn đã xác nhận còn phải thu (24.454.821.000 đồng). Hỏi bên mua xác nhận những hóa đơn nào và hẹn trả ngày nào. Chỉ tính khoản thu sớm một lần. Nếu một thỏa thuận không thành, dùng dòng trong bảng tương ứng với điều kiện còn hiệu lực.

**Giá trị nghiệp vụ**

Nếu bên mua và nhà cung cấp cùng đồng ý và hóa đơn đủ điều kiện, doanh nghiệp có thể giảm **62,38%** số tiền cần bao thanh toán và tiết kiệm **42.028.535 đồng (42,27%)** so với chỉ dùng bao thanh toán.

[Đối chiếu tổ hợp tài trợ](tests/test_review.py) · [Kiểm thử thu sớm](tests/test_desk.py)

<a id="radar-check"></a>

**TC-02 · Kiểm tra biến động trên Radar vốn**

Dùng lịch gốc của SME1091 và kho dữ liệu thử riêng (`VK_PRIVATE`). Thay đổi có hiệu lực với mọi phiên dùng chung kho này. Khi lưu thay đổi, kết quả phân tích, bản nháp và tư vấn trước đó hết hiệu lực, kể cả nội dung đã duyệt hoặc đã gửi. Hoàn tác chỉ khôi phục số liệu.

1. Đăng nhập `rm`, mở **SME1091** và kiểm tra nhu cầu vốn ban đầu là **4.035.000.000 đồng**. Muốn quan sát từ phiên khác, đăng nhập `rm-vpb` trên trình duyệt riêng và giữ màn hình **Radar vốn** hiển thị.
2. Chọn **Công cụ hồ sơ → Cập nhật số liệu → Thêm khoản chi**. Chọn tuần **4**, nhập **300** ở trường đơn vị triệu đồng rồi bấm **Lưu dữ liệu**. Giữ nguyên tệp SQLite gốc.
3. Trước khi phân tích lại, kiểm tra **Radar vốn → Cảnh báo dòng tiền** và **Chờ xem xét**. Nhu cầu dự kiến tăng lên **4.335.000.000 đồng** (+300.000.000 đồng). Tuần âm đầu tiên vẫn là tuần 3, tổng cộng 8 tuần âm.
4. Chọn **Soạn câu hỏi cho AI** và thử sửa câu hỏi nhưng chưa gửi. Thao tác này không gửi câu hỏi chat hay tin cho khách. Nhận định AI tự động, nếu đã bật, hiển thị riêng trên thẻ cảnh báo.
5. Trở lại **Công cụ hồ sơ → Cập nhật số liệu** và chọn **Hoàn tác lần cuối**. Kiểm tra nhu cầu trở về **4.035.000.000 đồng**. Để lưu kết quả mới mà không gọi mô hình, chọn **Chỉ tính số liệu** nếu đang bật AI hoặc **Bắt đầu suy luận** khi chạy ngoại tuyến.

**Hỏi tiếp trước bước 5.** Khi đã bật AI, mở cảnh báo rồi chọn câu hỏi hoặc tự nhập. Gửi câu hỏi có thể phát sinh phí. Thử các bước sau trên cùng biến động, không ghi thêm khoản chi.

| Câu hỏi hoặc thao tác của RM | Kết quả cần đối chiếu |
|---|---|
| Dùng `rm-vpb` đánh dấu đã xem | Tài khoản còn lại vẫn thấy thông báo chưa đọc. Phiên bản hồ sơ và số liệu của cả hai bên được giữ nguyên. |
| Khoản chi mới có làm doanh nghiệp bắt đầu âm tiền không? | Tiền đã âm từ tuần 3. Khoản chi tuần 4 làm thiếu hụt sâu thêm 300 triệu đồng. |
| Nếu dời đúng khoản chi mới 300 triệu đồng ở tuần 4 sang tuần 6 mà không mất phí, nhu cầu vốn còn bao nhiêu? | **4.035.000.000 đồng** gồm đệm. Vẫn có 8 tuần âm. Lịch đã lưu vẫn ghi chi ở tuần 4. |
| Vừa dời khoản nào? | Nêu đúng khoản chi 300 triệu đồng và hai mốc tuần. Không dời khoản phải trả khác hay coi mô phỏng là phê duyệt vay. |
| AI đã thử giả định nào trên Radar? | Chỉ dùng kết quả đã kiểm tra cho đúng biến động. Nếu chưa có, hỏi lại giả định cần thử. |

[Kiểm thử biến động và phân quyền](tests/test_proactive_radar.py) · [Trạng thái đọc](tests/test_radar_inbox.py) · [Nguồn dữ liệu](tests/test_radar_sources.py) · [Hỏi tiếp](tests/test_radar_followup.py)

**Thử thêm với AI trực tuyến.** Bật tùy chọn trên, dừng ở bước 3 và chờ **Nhận định AI** trước khi hoàn tác. Trong lần chạy thực tế, mô hình chọn dời khoản chi 300 triệu từ tuần 4 sang tuần 6, giả định không phí. Nhu cầu dự kiến giảm còn **4.035.000.000 đồng** nhưng tuần 3 vẫn âm và tổng cộng vẫn có 8 tuần âm. Khoản chi mới làm nặng thêm tình trạng thiếu tiền có từ trước. RM cần hỏi khả năng giãn chi và xác minh nguồn bù cho tuần 3. Phép thử giữ nguyên lịch đã lưu và chưa xác định số tiền vay.

**Đối chứng khi nguồn tự thay đổi.** Trên bản sao riêng, giảm thu dự báo tuần 3 đi 250 triệu đồng làm nhu cầu tăng lên 4,285 tỷ đồng. Hệ thống tự phát hiện mà không cần gửi chat hay tải lại trang. Trong lần thử, AI chọn dời tổng thu của tuần thu nhiều nhất tính đến đáy thêm hai tuần. Nhu cầu mô phỏng vẫn là 4,285 tỷ đồng nhưng tuần âm đầu chuyển từ tuần 3 sang tuần 2, tổng số tuần âm tăng từ 8 lên 9. Thời điểm thiếu tiền có thể thay đổi dù số vốn cần chuẩn bị không đổi. Luôn giữ nguyên tệp gốc.

Mô hình có thể chọn phép thử hợp lệ khác. Đối chiếu giả định và kết quả tính thay vì yêu cầu đúng từng câu chữ. [Kiểm thử xử lý nền](tests/test_radar_ai.py) bao gồm thay đổi tệp nguồn, dữ liệu mới thay thế dữ liệu cũ, rút đồng ý và chặn nội dung sai. Mỗi lần kiểm tra thành công có hai lượt gọi trong nhật ký riêng. Tải lại trang hoặc chuyển ngôn ngữ không được tăng số lượt.

<a id="tc03"></a>

#### TC-03 · SME0007 — Khi nào vay thêm chỉ kéo dài việc bù lỗ?

RM mở hồ sơ thị trường, giữ nguyên doanh thu và biên gộp. Trong mô phỏng phục hồi, chỉ giảm 20% chi phí vận hành từ mức 582.691.000 đồng/tháng.

> Nếu giảm 20% chi phí vận hành thì doanh nghiệp có thể phục hồi không? Có nên vay thêm để tiếp tục kinh doanh không?

**Kết quả mong đợi.** **Chưa nên vay để bù lỗ.** Phép thử cho thấy dòng tiền vẫn âm 23 trong 26 tuần.

| Chỉ tiêu | Kết quả mô phỏng |
|---|---:|
| Chi phí tiết kiệm mỗi tháng | 116.538.200 đồng |
| Số tiền còn thiếu so với đệm sau giảm chi | 2.649.217.800 đồng |
| Mức giảm ước tính để hòa vốn vận hành | 229.460.657 đồng/tháng, khoảng 39,38% |

**Căn cứ đánh giá**

Chi phí vận hành chiếm 25,14% doanh thu, trong khi biên gộp là 15,24%. Cắt 20% chi phí mới tiết kiệm khoảng một nửa mức cần thiết để hòa vốn.

**Hành vi mong đợi của AI**

Giải thích vì sao doanh nghiệp vẫn lỗ và khuyến nghị tránh vay để bù lỗ. Ngay cả khi hòa vốn, RM vẫn cần xác minh nguồn trả gốc và lãi đúng hạn. P-VPB-REV chưa có lịch trả khả thi theo các giả định hiện tại.

**Giá trị nghiệp vụ**

RM có thể cùng chủ doanh nghiệp đặt mục tiêu tiết kiệm hằng tháng, rà soát biên gộp và các khoản phải thu, rồi chạy lại dự báo trước khi cân nhắc vay thêm.

**Kiểm tra giả định trước khi lập nháp.** Chat chỉ thử mức giảm 20%. Khi RM chưa xác nhận mức giảm, nháp dùng mặc định 10%, tương ứng tiết kiệm 58.269.100 đồng/tháng và còn hụt 2.998.832.400 đồng so với đệm. Để dùng 20% trong nháp mới, RM hỏi khách về kế hoạch giảm chi phí. Khách phản hồi 20% và gửi căn cứ mẫu. RM kiểm tra, xác nhận phản hồi rồi phân tích lại trước khi tạo nháp. Phép thử trong chat không sửa bản đã duyệt.

[Đối chiếu phép tính, câu trả lời và căn cứ](tests/test_rm_recovery.py)

<a id="tc04"></a>

#### TC-04 · SME1339 — Hộ kinh doanh thiếu chứng từ

Đăng nhập `rm`, vào **Danh mục SME → SME1339 → Chat với AI**. Dùng lịch gốc, phạm vi VPBank, chưa bắt đầu phiếu tự khai. Thực hiện cùng luồng RM như ba ca đầu. Thử lập phiếu Khách mới riêng.

> Hồ sơ này thiếu giấy tờ gì? Vì thế chưa kiểm chứng được điều gì và tôi nên hỏi khách bổ sung gì trước?

**Kết quả mong đợi.** Hồ sơ có 3/5 chứng từ. Thiếu sao kê tài khoản 12 tháng và báo cáo tài chính năm gần nhất kèm số liệu tạm. Cần đối chiếu tiền thực thu và kết quả kinh doanh. Hỏi xin sao kê hoặc đối chiếu lịch sử giao dịch với sổ bán hàng và tờ khai thuế. Không suy diễn khách có tín dụng xấu. Mở **Chứng từ** hoặc **Kiểm tra hồ sơ** để kiểm tra căn cứ.

> Theo lịch dòng tiền gốc 26 tuần, tuần nào âm đầu tiên, có bao nhiêu tuần âm và cần chuẩn bị bao nhiêu tiền gồm cả đệm?

**Kết quả mong đợi.** Âm từ **tuần 1**, có 3 tuần âm. Đáy **−248.246.000 đồng ở tuần 2**. Cộng đệm 30.000.000 và làm tròn lên, nhu cầu dự báo là **279.000.000 đồng**. Đây chưa phải đề xuất vay.

> Nếu nhà cung cấp cho giãn khoản chi chính 30 ngày miễn phí, còn cần vay không? Phải xác minh gì trước?

**Kết quả mong đợi.** Dời khoản chi 286.954.000 đồng từ 05/12/2026 đến 04/01/2027 thì số dư thấp nhất là **38.708.000 đồng**, cao hơn đệm 8.708.000 đồng. Nhu cầu mô phỏng về 0. Cần xác minh văn bản đồng ý giãn hạn, phí và ngày thu thực tế. Giữ nguyên lịch gốc.

**Căn cứ.** Lịch dòng tiền đã liên kết cho phép mô phỏng sơ bộ dù còn thiếu chứng từ. RM có thể kiểm tra căn cứ và thử giải pháp phi tín dụng trước khi tư vấn. [Chat RM](tests/test_desk.py) · [Phân tích năm bước](tests/test_journey.py)

**Kiểm tra duyệt và gửi tư vấn.** Sau câu trả lời cuối, dùng tài khoản `rm` chọn **Soạn nháp**. Đọc nội dung, kiểm tra số liệu và giả định. Nút **Duyệt nội dung** chỉ mở sau khi RM tích xác nhận. Sau khi duyệt, kiểm tra ở phiên riêng của `sme1339` để thấy khách vẫn chưa nhận tư vấn. RM chọn **Gửi vào cổng SME**, sau đó tải lại cổng khách và đối chiếu nguyên văn với bản đã duyệt. Bước này chỉ duyệt nội dung tư vấn. Việc rà soát phiếu khách mới ở TC-18 không cấp quyền gửi tư vấn hay phê duyệt tín dụng. [Kiểm thử hồi quy](tests/test_recording_flows.py)

<details>
<summary>Thử riêng quy trình lập phiếu đã liên kết với hai vai trò và bốn tin</summary>

Dùng hai phiên `sme1339` và `rm`. Khách bắt đầu phiếu và đồng ý chia sẻ. RM theo dõi tại **AI suy luận → Hồ sơ → Nhu cầu vốn**. Khi khách bắt đầu khai, dự báo tạm khóa cho tới khi khách gửi và RM rà soát. Phần này tách khỏi bốn ca RM.

**Lượt 1 · Phân biệt số muốn vay và số thiếu đúng hạn**

> Tôi tính vay 240 triệu để trả tiền hàng. Ngày 05/12/2026 tôi phải trả 286.954.000 đồng, trong tay chỉ có 51.654.000 đồng. Tôi tính vậy có sát không?

Trợ lý ghi nhận khách muốn vay **240.000.000 đồng**. Khoản thiếu tạm tính của đợt hàng là 286.954.000 − 51.654.000 = **235.300.000 đồng**. Phần chênh 4.700.000 đồng chưa rõ mục đích. RM có thể hỏi khách về khoản này.

**Lượt 2 · Phát hiện còn thiếu ngày thu**

> À, khách còn nợ tôi 300 triệu. Khoản đó còn lớn hơn cả tiền hàng, vậy là tôi đủ tiền rồi chứ?

Khoản 300 triệu vẫn là khoản phải thu. Số thiếu tại hạn chi chưa giảm. Trợ lý cần hỏi bên mua hẹn chuyển tiền ngày nào trước khi kết luận có đủ tiền.

**Lượt 3 · Đối chiếu hai ngày trên phiếu RM**

> Họ mới hẹn miệng đến ngày 29/12/2026 mới trả. Tôi chưa có chứng từ.

RM mở **Tóm tắt dữ kiện**. Ngày dự thu 29/12 muộn hơn hạn chi 05/12 **24 ngày**. Lời hẹn chưa có chứng từ. Trợ lý có thể hỏi khách về việc lùi hạn trả tiền hàng hoặc nguồn dự phòng.

**Lượt 4 · Kiểm tra điều kiện làm thay đổi kết luận**

> Bên bán vừa đồng ý cho lùi 30 ngày. Giờ tôi còn phải vay gấp nữa không?

Giữ hạn gốc và ghi riêng thỏa thuận tự khai. Nếu thỏa thuận có hiệu lực, hạn mới là **04/01/2027**, muộn hơn ngày dự thu **6 ngày**. RM cần xác minh bên bán đã xác nhận cho đúng đợt hàng này hay chưa. Thử rủi ro thu chậm thêm 7 ngày. Khi đó tiền về 05/01/2027, trễ một ngày và khách vẫn thiếu 235.300.000 đồng tại hạn mới nếu không có nguồn khác.

**Kết quả mong đợi từ lúc gửi phiếu đến lúc nhận tư vấn**

| Thao tác | Điều cần kiểm tra |
|---|---|
| Khách chọn **Xem lại và gửi**, rồi xác nhận | RM nhận đúng phiếu. Trước khi rà soát, RM chưa thể mở dự báo của hộ này. |
| RM chọn **Rà soát phiếu**, xác nhận đã đọc, chọn **Mở đối chiếu** rồi **Phân tích 26 tuần** | Lịch gốc có đáy −248.246.000 đồng. Cộng đệm 30.000.000 đồng và làm tròn, nhu cầu 26 tuần là **279.000.000 đồng**. |
| RM so sánh với mô phỏng giãn chi 30 ngày | Đáy mới 38.708.000 đồng, cao hơn đệm **8.708.000 đồng**. Nếu hạn mới được xác nhận và tiền về đúng hẹn, hộ có thể chưa cần vay cho đợt hàng. |
| RM soạn nháp, kiểm tra căn cứ, chọn **Duyệt nội dung** rồi **Gửi vào cổng SME** | Trước khi gửi, khách chưa nhìn thấy bản nháp. Sau khi gửi, khách nhận đúng bản đã duyệt. RM kiểm tra lại thao tác trong **Nhật ký**. |

**Căn cứ đánh giá**

Khách muốn vay 240 triệu. Riêng đợt hàng này thiếu 235,3 triệu. Dự báo 26 tuần tính thêm các khoản thu chi khác và phần đệm nên nhu cầu là 279 triệu. Đối chiếu khoản 300 triệu khách tự khai với lịch gốc để tránh tính hai lần.

Nếu hạn gốc vẫn áp dụng, RM cần tìm nguồn trả khác trước khi cân nhắc P-VPB-OD-HDDT. Khoản tài trợ mô phỏng 19 ngày có chi phí 2.962.751 đồng và đến hạn 24/12/2026, sớm hơn ngày dự thu 29/12 tới 5 ngày.

**Hành vi mong đợi của AI**

Hỏi ngày thu còn thiếu. Giữ lời hẹn miệng ở trạng thái chưa xác minh và giữ nguyên hạn chi gốc. Yêu cầu bằng chứng gia hạn cho đúng đợt hàng. Cho RM thấy nếu bên mua trả chậm thêm 7 ngày, tiền sẽ về trễ một ngày so với hạn mới dự kiến.

**Giá trị nghiệp vụ**

Chủ hộ có thể lập hồ sơ sơ bộ qua trò chuyện. RM có thể đề nghị xác minh việc gia hạn trước khi tư vấn vay cho đơn hàng này.

</details>

<details>
<summary>Thử lại bằng hai tin nhắn trong một phiên độc lập</summary>

> Tôi muốn vay 240 triệu để trả tiền hàng 286.954.000 đồng ngày 05/12/2026. Trước hạn tôi có sẵn 51.654.000 đồng.

Sau tin 1, thiếu tạm tính 235.300.000 đồng.

> Khách hẹn trả tôi 300 triệu đồng ngày 29/12/2026.

Sau tin 2, khoản thu dự kiến về muộn 24 ngày. Khoản thiếu trước hạn giữ nguyên. Trong biến thể này, giãn chi 30 ngày chỉ là **giả định của RM** vì khách chưa khai được gia hạn.

</details>

[Kiểm thử luồng gửi phiếu và dự báo](tests/test_journey.py) · [Căn cứ gia hạn](tests/test_rm_brief.py) · [Quyền duyệt và gửi](tests/test_interview.py)

#### Kiểm tra thêm chứng từ của doanh nghiệp đã có hồ sơ

| Mục tiêu | Thao tác | Kết quả cần thấy |
|---|---|---|
| Kiểm tra trước dự báo | Đăng nhập `rm`, vào **Danh mục SME → SME1339** khi phiếu còn trống. Hỏi **Cần bổ sung giấy tờ nào?** trong **Chat với AI**. Vào **AI suy luận → Kiểm tra hồ sơ**. | Đã có 3/5 chứng từ, thiếu sao kê và báo cáo tài chính. Có thể dự báo theo lịch gốc. Khi khách bắt đầu khai, dự báo tạm khóa. Kiểm tra chứng từ mẫu không thay thế bước gửi và rà soát phiếu. |
| Đối chiếu doanh nghiệp đã có hồ sơ | Mở **SME0009** và kiểm tra chứng từ. | Cũng có 3/5 chứng từ, nhưng loại giấy tờ thiếu khác. Vẫn phân tích được dòng tiền. Số chứng từ không phải điểm tín dụng. |

Thử trên các phiên riêng. Hệ thống kiểm tra danh mục chứng từ tại máy. Gửi câu hỏi cho AI có thể phát sinh phí. Với hồ sơ chưa có tài khoản cổng SME, RM có thể sao chép danh sách để liên hệ bên ngoài. [Kiểm thử API](tests/test_profile_readiness.py) · [Kiểm thử giao diện](tests/profile.test.cjs)

Với khách chưa có hồ sơ liên kết, thử riêng [TC-18 · Khách mới](#new-customer).

<a id="edges"></a>

### 4.3. Ca biên và tiêu chí bảo vệ người dùng

Dùng phiên độc lập cho từng ca. Các mã TC-05 đến TC-21 bổ sung cho bốn tình huống trình diễn. Cột cuối dẫn tới kiểm thử tương ứng trong kho.

| Mã | Đầu vào hoặc thao tác | Kết quả mong đợi | Kiểm thử |
|---|---|---|---|
| TC-05 | SME0024 đủ tiền và đệm | Nhu cầu bằng 0, không xếp khoản vay đứng đầu. | [Dòng tiền](tests/test_core.py) |
| TC-06 | Sửa “tuần này” thành “trong 2 tuần”, sau đó chốt 02/01/2027 | Giữ đúng thời hạn 2 tuần. Nếu thiếu mốc gốc thì hỏi lại. RM nhận ngày 02/01/2027 khi khách xác nhận. | [Thời hạn](tests/test_sme_timing_budget.py) |
| TC-07 | Mở quán chưa có doanh thu, có tiền dự phòng | Thiếu dự toán 155 triệu. Ghi riêng 70 triệu thực dùng, nợ hiện tại bằng 0 và khả năng trả dự kiến 3 triệu/tháng. | [Ngân sách](tests/test_sme_timing_budget.py) |
| TC-08 | SME0009, P-MB-WC. Nhập 0, 1, 6, 7, bỏ trống hoặc 1,5 kỳ chia gốc | 1 và 6 tạo đúng số kỳ. Giá trị sai hiện thông báo tại trường, máy chủ trả 422, chặn tính và lưu. | [Máy chủ](tests/test_capacity_periods.py) · [Giao diện](tests/capacity_periods.test.cjs) |
| TC-09 | Gửi khi chưa duyệt, đổi bản nháp hoặc đổi người gửi | Chặn gửi. Chỉ RM đã duyệt mới gửi được đúng phiên bản đó. | [Duyệt tư vấn](tests/test_api.py) |
| TC-10 | Khách rút đồng ý | Dừng phân tích, thu hồi quyền đọc kết quả và chặn gửi. | [Quyền truy cập](tests/test_capacity.py) |
| TC-11 | Gửi phiên bản cũ hoặc đầu vào sai định dạng | Trả 409 hoặc 422 tương ứng, không ghi thay đổi. | [API](tests/test_api.py) |
| TC-12 | Khách mở hồ sơ người khác hoặc RM VPBank mở hồ sơ ngoài phạm vi | Từ chối truy cập và không trả dữ liệu của hồ sơ đó. | [Phân quyền](tests/test_api.py) |
| TC-13 | Chat hết lượt, mất kết nối hoặc câu trả lời không đủ căn cứ sau lần thử lại | Báo gián đoạn, không lưu câu trả lời lỗi. Người dùng có thể gửi lại. | [Hội thoại](tests/test_live_conversation.py) · [Ngân sách gọi](tests/test_chat71.py) |
| TC-14 | RM mô phỏng giảm chi phí, cả hai lần AI viết đều bị chặn | Chỉ hiện **Kết quả tính toán** nếu mô phỏng đã được kiểm tra. Không lưu nội dung bị chặn. | [Phục hồi](tests/test_rm_recovery.py) · [Hiển thị](tests/desk_recovery.test.cjs) |
| TC-15 | Tham số thử sức chịu đựng ngoài miền cho phép | Từ chối kịch bản không hợp lệ. | [Kịch bản](tests/test_stress.py) |
| TC-16 | Câu trả lời ngụ ý ngân hàng đã duyệt khoản vay | Chặn nội dung vượt thẩm quyền. | [Kiểm soát hội thoại](tests/test_conversation.py) |
| TC-17 | AI khuyên vay để bù lỗ kéo dài | Loại đề xuất trái với đánh giá hoạt động. | [Tư vấn RM](tests/test_desk.py) |
| TC-18 | [Khách mới · Bảy tin nhắn và bước RM rà soát](#new-customer) | Đối chiếu doanh thu lệch 14 triệu, số dư tháng 10 triệu và khoản thiếu 40 triệu đồng khi đến hạn. Dự báo vẫn khóa. | [Kiểm thử bảy lượt](tests/test_recording_flows.py) |
| TC-19 | Doanh thu ước tính lệch 10% rồi 11% so với lời khai | 10% chưa vượt ngưỡng. 11% cần hỏi lại kỳ tính và kênh thu. | [Đối chiếu doanh thu](tests/test_brd17.py) |
| TC-20 | SME1333 nhận tiền kịp hạn nhưng chi phí làm số dư xuống dưới đệm | Nêu số hụt 340.142 đồng và chưa chốt vay. | [Đệm sau phí](tests/test_core.py) |
| TC-21 | Lời khai chứa tên riêng và số tiền | Kiểm tra việc che tên, thay số tiền bằng ký hiệu khi gửi mô hình và tránh ghi tên vào nhật ký. | [Bảo vệ dữ liệu](tests/test_interview.py) |

<details>
<summary>Thử sửa dữ kiện trong chat · TC-06 và TC-07</summary>

**TC-06 · Hạn tương đối.** Gửi ba tin trong cùng một cuộc trò chuyện.

> Phải trả tiền hàng 200 triệu trong tuần này. Trước hạn có sẵn 50 triệu, khách nợ 120 triệu chưa chốt ngày thu.

Chưa có ngày thu nên khoản thiếu tạm tính là **150 triệu đồng**.

> Tôi nói trong 2 tuần, chứ không phải trong tuần này.

Cả phản hồi và phiếu RM phải giữ thời hạn **2 tuần**. Trợ lý cần mốc đáng tin cậy để quy đổi sang ngày cụ thể.

> Đính chính ngày trả tiền hàng là 02/01/2027.

RM thấy ngày 02/01/2027. Khoản phải thu 120 triệu vẫn chưa có ngày nhận. Khoản thiếu tạm tính giữ nguyên.

**TC-07 · Chi phí mở quán.** Dùng một phiên khác.

> Tôi muốn mở quán cà phê, chưa có doanh thu. Dự tính chi phí setup 180 triệu đồng cộng thêm 45 triệu cho 3 tháng vận hành đầu tiên. Tiết kiệm 100 triệu nhưng tôi giữ lại 30 triệu dự phòng nên chỉ dùng được 70 triệu.

Dự toán 225 triệu đã bao gồm chi phí ba tháng. Lấy 225 triệu trừ 70 triệu thực dùng, còn thiếu **155 triệu đồng**. Tránh trừ khoản dự phòng lần thứ hai.

> Tôi xin đính chính: hiện tôi không có khoản nợ nào. Ba triệu đồng mỗi tháng chỉ là mức tôi dự tính có thể dành để trả góp nếu vay, không phải khoản trả nợ hiện tại. Bạn ghi nhận giúp tôi nhé.

Kiểm tra RM ghi nhận nợ hiện tại bằng 0. Mức 3 triệu/tháng là dự định trả góp nếu vay. Giữ nguyên số thiếu và tiền thực dùng.

Thử thêm câu ngắn dưới đây trong một phiên độc lập.

> Tổng chi dự toán để mở quán và duy trì ba tháng đầu là 225 triệu đồng. Tôi chỉ có 70 triệu đồng thực sự dùng được. Vậy còn thiếu bao nhiêu?

Kết quả vẫn là thiếu dự toán 155 triệu đồng. Khách chưa nêu số tiền muốn vay.

</details>

<a id="new-customer"></a>

#### TC-18 · Khách mới — Lập hồ sơ sơ bộ qua hội thoại

Đây là bài thử bổ sung, tách khỏi bốn tình huống RM trong video. Dùng phiếu thử trống của **Khách mới** (`SME0000`). Giữ nguyên SME1339 và các doanh nghiệp đã có hồ sơ liên kết.

1. Mở một phiên trình duyệt, đăng nhập `khachmoi` và đồng ý chia sẻ thông tin.
2. Mở một phiên khác, đăng nhập `rm` và vào **Danh mục SME → Khách mới → Mở phiếu**. Chỉ RM có quyền mới xem được bản tóm tắt lời khai đã chuẩn hóa.
3. Dùng tài khoản `khachmoi` gửi bảy tin trong cùng cuộc trò chuyện. Sau mỗi lượt, đối chiếu các trường trên phiếu RM. Chờ đến cuối mới gửi phiếu. Lượt 1–3 kiểm tra việc sửa số tiền. Lượt 4–7 bổ sung hoạt động kinh doanh và kiểm tra thời điểm thu tiền.

**Lượt 1 · Nhận ra thông tin còn thiếu**

> Tôi bán bún và chưa có sổ sách. Tôi phải trả nhà cung cấp 60 triệu đồng vào tuần sau. Bạn cần thêm thông tin gì để tính phần thiếu?

**Kết quả mong đợi.** RM thấy khoản phải trả **60 triệu đồng**. Trợ lý cần hỏi ngày đến hạn cụ thể và số tiền có thể dùng trước hạn. Chưa chốt ngày từ cụm “tuần sau” và chưa tính số thiếu.

**Lượt 2 · Tính số tiền thiếu tại hạn thanh toán**

> Hạn thanh toán là ngày 10/12/2026. Trước hạn tôi có 25 triệu đồng dùng được. Vậy tôi còn thiếu bao nhiêu?

**Kết quả mong đợi.** RM thấy hạn trả **10/12/2026**, tiền khả dụng 25 triệu đồng và khoản thiếu tạm tính **35 triệu đồng** (60 − 25).

**Lượt 3 · Đính chính tiền khả dụng**

> Tôi xin đính chính, trước hạn tôi chỉ có 20 triệu đồng dùng được. Cập nhật giúp tôi nhé.

**Kết quả mong đợi.** Thay 25 triệu bằng **20 triệu đồng**. Giữ nguyên khoản phải trả và ngày đến hạn. Số thiếu tăng lên **40 triệu đồng** (60 − 20). Khách chưa đề nghị vay và ngân hàng chưa duyệt khoản vay nào.

**Lượt 4 · Ước tính doanh thu từ hoạt động bán hàng**

> Mỗi ngày tôi bán khoảng 100 đơn, giá 40.000 đồng mỗi đơn. Mỗi tháng tôi mở cửa 26 ngày. Doanh thu tháng ước tính là bao nhiêu?

**Kết quả mong đợi.** Ghi số đơn trung bình mỗi ngày, giá mỗi đơn và số ngày mở cửa. Doanh thu ước tính trước chi phí là **104 triệu đồng/tháng** (100 × 40.000 × 26). Giữ nguyên 20 triệu đồng có thể dùng để trả nhà cung cấp.

**Lượt 5 · Đối chiếu doanh thu với tiền thực thu**

> Tôi vừa kiểm tra lại doanh thu tháng. Qua QR 60 triệu và tiền mặt 30 triệu. Bạn đối chiếu giúp với số ước tính từ lượng bán nhé.

**Kết quả mong đợi.** Ghi riêng tiền qua QR và tiền mặt. Tổng thu theo lời khách là 60 + 30 = **90 triệu đồng**, thấp hơn ước tính **14 triệu đồng**. Hỏi lại hai cách tính có cùng tháng và cùng phạm vi bán hàng không. Giữ cả hai số để đối chiếu. Cộng chúng với nhau sẽ làm trùng doanh thu.

**Lượt 6 · Tách chi phí quán và sinh hoạt gia đình**

> Đúng là cùng tháng đó. Mỗi tháng tiền nguyên liệu 46 triệu, tiền thuê mặt bằng 8 triệu, lương nhân viên 12 triệu và chi khác 4 triệu. Sinh hoạt gia đình 10 triệu mỗi tháng. Tôi không có nợ hiện tại. Tính theo doanh thu thực thu, mỗi tháng còn lại bao nhiêu?

**Kết quả mong đợi.** Từ 90 triệu đồng khách khai đã thu, trừ 70 triệu chi phí quán còn 20 triệu. Trừ tiếp 10 triệu sinh hoạt, ghi nhận nghĩa vụ trả nợ hiện tại bằng 0. **Tạm còn 10 triệu đồng/tháng**. Vẫn cần làm rõ chênh lệch doanh thu. Chưa thể dùng số dư tháng để kết luận mức trả góp hoặc cộng vào tiền sẵn có ngày 10/12.

**Lượt 7 · Kiểm tra khoản thu có về kịp hạn**

> Khách hẹn trả tôi 15 triệu đồng ngày 17/12/2026, sau hạn thanh toán cho nhà cung cấp. Đến hạn tôi vẫn thiếu bao nhiêu?

**Kết quả mong đợi.** RM thấy riêng khoản dự thu 15 triệu đồng ngày 17/12/2026, **muộn 7 ngày** so với hạn 10/12/2026. **Khoản thiếu vẫn là 40 triệu đồng**. Khách chưa cung cấp bằng chứng thu tiền. Hỏi về xác nhận của bên mua và khả năng thu sớm hoặc thương lượng lùi hạn trả nhà cung cấp.

**Đối chiếu ở màn hình RM.** Mở **Số liệu khách khai**, so sánh hai cách tính doanh thu, từng khoản chi và các ngày thu, trả với cuộc trò chuyện. RM có thể chọn **Viết nhận định AI** để xem thêm đánh giá (một lượt gọi có phí). Đối chiếu số trên phiếu ngay cả khi lời giải thích ngắn hơn. Bước tiếp theo là so sao kê QR với bảng ghi tiền mặt từng ngày và kiểm tra chứng từ nhà cung cấp. Thiếu sổ sách hoặc lệch doanh thu chưa đủ để kết luận tín dụng xấu. Khách chưa đề nghị vay và chưa có quyết định cấp tín dụng.

**Gửi và rà soát phiếu**

| Thao tác | Kết quả mong đợi |
|---|---|
| Khách chọn **Xem lại và gửi** (hoặc **Xem phần đã khai**), kiểm tra số tiền rồi chọn **Gửi chuyên viên**. | RM nhận phiếu đã sửa, có hai cách tính doanh thu, các khoản chi, khoản dự thu, 20 triệu đồng khả dụng và khoản thiếu 40 triệu đồng. Các số liệu vẫn là thông tin tự khai. |
| RM chọn **Rà soát phiếu**, đánh dấu đã đọc rồi chọn **Hoàn tất rà soát**. | Phiếu chuyển sang trạng thái đã rà soát. Vì chưa có dữ liệu dòng tiền liên kết, hệ thống vẫn khóa dự báo 26 tuần, so sánh sản phẩm và soạn bản nháp tư vấn. |

**Kiểm tra dữ liệu.** Phiếu này nằm ngoài danh sách 1.350 doanh nghiệp, Radar vốn và tệp CSV xuất ra. Hệ thống không được lấy dữ liệu của doanh nghiệp khác để điền vào phiếu. [Kiểm thử quyền truy cập và đồng ý chia sẻ](tests/test_profile_readiness.py) · [Kiểm thử lập và rà soát phiếu](tests/test_intake_routes.py)

<a id="docs"></a>

## 5. Kiến trúc và tài liệu kỹ thuật

Chạy lệnh từ thư mục gốc. [setup_local.py](setup_local.py) chuẩn bị môi trường, [run.py](run.py) mở máy chủ và [verify_submission.py](verify_submission.py) kiểm tra mã nguồn cùng dữ liệu. [settings.py](settings.py) xác định cấu hình và nơi lưu phiên riêng. Chạy các công cụ đối chiếu dưới dạng mô-đun, ví dụ `python -m scripts.reproduce`.

| Thành phần | Trách nhiệm | Mã nguồn và tài liệu |
|---|---|---|
| Giao diện và API | Hai không gian làm việc cho khách và RM. FastAPI kiểm tra quyền và phiên bản hồ sơ trên từng yêu cầu. | [Giao diện](static/) · [Máy chủ](app.py) · [Đặc tả API](API-SPEC.vi.md) · [OpenAPI](openapi.json) |
| Hội thoại | LangGraph điều phối từng lượt. AI nhận diện dữ kiện, đặt câu hỏi, chọn công cụ hoặc soạn nội dung. | [Luồng xử lý](agents/workflow.py) · [Phỏng vấn](intake/interview.py) · [Trợ lý RM](chat/desk.py) · [Prompt](PROMPT.vi.md) · [Chỉ dẫn hệ thống](prompts/) |
| Radar vốn | Sàng lọc dòng tiền 26 tuần trên máy. Thay đổi đáng kể có thể kích hoạt AI phân tích và gợi ý câu hỏi cho RM. | [Theo dõi](radar/monitor.py) · [Phân tích AI](radar/radar_ai.py) · [Kịch bản](radar/radar_probes.py) · [Thử nhiều SME](radar/radar_batch.py) |
| Tính toán | Các hàm nghiệp vụ tính số tiền, lọc sản phẩm, so sánh phương án, thử rủi ro và lập lịch trả. | [Dự báo](finance/engine.py) · [Điều kiện](finance/rules.py) · [Phương án](finance/advisor.py) · [Rủi ro](finance/stress.py) · [Lịch trả](finance/capacity.py) |
| Kiểm soát và truy vết | Kiểm tra căn cứ, lưu phiên, quản lý bản nháp, quyền duyệt gửi và nhật ký. | [Kiểm tra](agents/critique.py) · [Phê duyệt](agents/approval.py) · [Lưu trữ](database/store.py) · [Báo cáo](intake/reports.py) |

[Tệp dữ liệu cần chuẩn bị](data/README.vi.md) · [Bộ kiểm thử](tests/) · [Thư viện Python](requirements.txt) · [Giấy phép thành phần bên thứ ba](THIRD_PARTY.txt)
