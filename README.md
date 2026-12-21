# De Fuste 7.1.0 · Trợ lý vốn lưu động cho SME và hộ kinh doanh

**Hack4Biz Season 1 · Vòng 2 · Chủ đề 1** — AI Working Capital Financing Agent

De Fuste giúp chủ doanh nghiệp và chuyên viên quan hệ khách hàng (RM) trả lời ba câu hỏi. Khi nào thiếu tiền và thiếu bao nhiêu? Có thể xử lý bằng thu sớm hoặc giãn chi không? Nếu cần tài trợ, phương án nào phù hợp và sẽ trả bằng nguồn nào?

- **Khách hàng** kể tình hình kinh doanh, kể cả khi chưa có sổ sách đầy đủ. Trợ lý tách khoản phải chi, tiền thực dùng được và khoản dự kiến thu. Khách có thể sửa lời khai, xem lại và gửi phiếu sơ bộ.
- **RM** đối chiếu lời khai với hồ sơ, dự báo 26 tuần, so sánh chi phí, điều kiện và rủi ro. RM có thể yêu cầu bổ sung chứng từ hoặc kết luận chưa nên vay.

**Giới hạn quyết định.** RM phải kiểm tra và duyệt đúng bản tư vấn trước khi gửi cho khách. Việc rà soát phiếu, chạy mô phỏng hoặc duyệt nội dung tư vấn không phê duyệt tín dụng. Ứng dụng không giải ngân, ký hay thực hiện giao dịch.

[Cài đặt](#setup) · [Giả định](#assumptions) · [Giới hạn](#limitations) · [Testing](#testing) · [Bốn tình huống](#cases) · [Ca biên](#edges)

<a id="setup"></a>
## 1. Cài đặt và chạy

### 1.1. Lấy đúng mã nguồn và dữ liệu

Cần Python 3.11 (đã kiểm tra với 3.11.9). Lần đầu tạo môi trường cần Internet nếu máy chưa có các thư viện trong [requirements.txt](requirements.txt). Node.js chỉ dùng cho kiểm thử giao diện.

1. Nếu lấy qua GitHub, clone kho của đội, chạy `git switch --detach <COMMIT_HASH>` và kiểm tra `git rev-parse HEAD`. Thay `<COMMIT_HASH>` bằng mã đầy đủ ghi trong bài nộp và video. Nếu nhận ZIP mã nguồn, giải nén rồi bỏ qua các lệnh Git.
2. Mở thư mục chứa `app.py`, `run.py` và `verify_submission.py`. Chạy mọi lệnh bên dưới tại đây.
3. Giải nén [dataset Topic 1 do BTC cấp](https://drive.google.com/file/d/1PkbwqXbcDRku2k7hSyFzLYdfKkKtBGZr/view?usp=sharing) ở ngoài kho mã. Dùng bản BTC cấp cho đội nếu liên kết yêu cầu quyền truy cập.
4. Chép **duy nhất** `ai-working-capital-financing/data/working_capital.sqlite` vào `data/` của De Fuste. Nếu muốn đọc trực tiếp, đặt `VK_DATA` trỏ tới **tệp SQLite** đã giải nén. Xem [hướng dẫn dữ liệu](data/README.md).
5. Chạy `python verify_submission.py` (Windows có thể dùng `py -3.11 verify_submission.py`). Khi dùng Git, thêm `--commit <COMMIT_HASH>` để xác minh cả phiên bản và trạng thái sạch. Lệnh không cần cài thư viện. Nếu kiểm tra thất bại, xem lại đường dẫn, phiên bản và tệp gốc.

Dữ liệu minh họa v1.1.0 chốt ngày **03/12/2026**, gồm **1.350 hồ sơ, 25 sản phẩm**. SQLite được mở chỉ đọc. Git xác định phiên bản mã nguồn. [SHA-256](data/SHA256SUMS) dùng để đối chiếu tệp dữ liệu. Phiên làm việc, mật khẩu, khóa và lịch sử phát sinh được tạo riêng trên từng máy.

### 1.2. Khởi chạy trên Windows

1. Mở **Chay.cmd**. Lần đầu, chương trình tạo `.venv` và cài các thư viện còn thiếu. Giữ cửa sổ máy chủ mở.
2. Vào [127.0.0.1:8719](http://127.0.0.1:8719/). Mở **Tai-khoan.cmd** để xem mật khẩu riêng trên máy. Đăng nhập `rm` để thử ba tình huống cố định.
3. Để dùng chat AI, mở **Thiet-lap-key.cmd** và điền khóa riêng vào `OPENAI_API_KEY`. Lưu tệp, dừng máy chủ của bản này bằng `Ctrl+C` rồi mở lại **Chay.cmd**. Không đưa khóa, mật khẩu hoặc cửa sổ cấu hình vào Git, ZIP hay video.
4. Nếu cổng đang có ứng dụng khác, chạy `py -3.11 setup_local.py --no-browser --port 8735` với một cổng trống. Mở đúng cổng đã chọn và kiểm tra `/api/status` có `appVersion` là `7.1.0`. Số phiên bản không thay thế mã commit.

### 1.3. Khởi chạy trên macOS hoặc Linux

```bash
python3.11 verify_submission.py
python3.11 setup_local.py --no-browser
```

Mở [127.0.0.1:8719](http://127.0.0.1:8719/) và dùng trình soạn thảo riêng để xem `.private/tai-khoan-demo.txt`. Khi cần chat, cấu hình `.private/.env` rồi khởi động lại máy chủ. Dùng `--no-browser` để tránh bước mở Notepad trên Windows.

### 1.4. Quyền truy cập và AI

| Tài khoản | Phạm vi |
| --- | --- |
| `rm` | Danh mục 1.350 hồ sơ, rà soát và duyệt tư vấn |
| `rm-vpb` | Chỉ các hồ sơ thuộc phạm vi VPBank |
| `sme0009`, `sme1091`, `sme0007`, `sme1339`, `sme1333` | Khách chỉ xem hồ sơ của mình |
| `khachmoi` | Chưa có dữ liệu nền, chỉ lập phiếu |

Dùng cửa sổ thường cho RM và ẩn danh cho khách để tách phiên đăng nhập.

- **Không có khóa** vẫn có thể chạy phép tính, đối chiếu bốn hồ sơ bằng `reproduce.py` và chạy bộ kiểm thử ngoại tuyến. Phần chat trực tiếp của SME1339 cần dịch vụ AI. Dữ liệu tham chiếu của hộ này trên giao diện chỉ mở sau khi khách gửi phiếu và RM rà soát.
- **Có khóa** thì các lượt gọi mô hình có thể phát sinh phí. Một tin nhắn có thể dùng nhiều lượt gọi. Trong phân tích RM, chọn **Chỉ tính số liệu** nếu muốn chạy ngoại tuyến khi AI khả dụng.
- Để chạy lại từ đầu, chọn một thư mục trống mới cho `VK_PRIVATE` trước khi khởi động. Giữ nguyên kho phiên cũ. Không dùng tài khoản hoặc thông tin khách hàng thật để thử.

| Biến | Mặc định khi chạy bản mới | Mục đích |
| --- | --- | --- |
| `OPENAI_API_KEY` | Trống | Khóa riêng phía máy chủ, dùng cho hội thoại AI |
| `OPENAI_MODEL` | `gpt-6.2-sol` | Mô hình Responses API, cần quyền truy cập phù hợp |
| `VK_CALL_LIMIT` | `6` | Giới hạn số lượt gọi trong kho phiên, dùng chung cho các tài khoản. `0` tắt gọi. Khởi động lại không đặt lại bộ đếm |
| `VK_PRIVATE` | `.private/` | Kho phiên, mật khẩu và cấu hình riêng |
| `VK_DATA` | `data/working_capital.sqlite` | Tệp dữ liệu gốc |
| `VK_PRACTICE` | Trống | Chỉ khi kiểm thử, trỏ tới thư mục `practice_set` bên ngoài mã nguồn |

Đặt các biến đường dẫn trong môi trường của tiến trình trước khi chạy. Tệp `.private/.env` được tạo ở lần khởi động đầu cho cấu hình AI. Biến môi trường có ưu tiên cao hơn giá trị trong tệp.

## 2. Kiến trúc tóm tắt

| Thành phần | Tệp chính | Vai trò |
| --- | --- | --- |
| Máy chủ API | `app.py` (FastAPI, uvicorn) | 33 endpoint, phân quyền RM và khách, kiểm tra phiên bản hồ sơ. Xem [API-SPEC.md](API-SPEC.md), [openapi.json](openapi.json). |
| Chức năng 1 · phỏng vấn | `workflow.py`, `free_chat.py`, `interview.py`, `intake_path.py`, `shop_sales.py`, `startup_budget.py` | Trích dữ kiện từ lời kể, tính thử, kiểm tra độ lệch, lập phiếu theo phiên bản. |
| Chức năng 2 · tính toán | `engine.py`, `rules.py`, `advisor.py`, `stress.py`, `capacity.py`, `journey.py`, `desk.py` | Dự báo 26 tuần, 10 điều kiện loại sản phẩm, tổ hợp vay và không vay, thử tình huống xấu, khả năng trả nợ theo ngày, bàn làm việc RM. |
| Duyệt và truy vết | `store.py`, `approval.py`, `reports.py`, `rm_brief.py` | Phiên đăng nhập, sự đồng ý, nhật ký, cổng duyệt trước khi gửi. |
| Mô hình AI | `prompts/*.vi.md`, [PROMPT.md](PROMPT.md) | Prompt hệ thống, ví dụ và rào chắn. AI chỉ hỏi, chọn công cụ và soạn văn bản. Mã nghiệp vụ tính và kiểm tra số liệu. |
| Giao diện | `static/` | Màn hình khách và màn hình RM, chạy trên trình duyệt. |

<a id="assumptions"></a>
## 3. Giả định và quy tắc

| Hạng mục | Cách áp dụng |
| --- | --- |
| Dòng tiền tham chiếu | Tuần 1 từ 03 đến 09/12/2026. Số dư đầu kỳ là tiền khả dụng. Mỗi tuần lấy số dư tuần trước cộng thu kỳ vọng trừ chi kỳ vọng. Không cộng lại công nợ đã nằm trong dự báo. |
| Thiếu hụt thực tế theo dự báo | Tuần thiếu đầu tiên là tuần có số dư cuối tuần âm. Mức thiếu bằng trị tuyệt đối của số dư thấp nhất nếu âm, ngược lại bằng 0. Số tuần âm tính trên cả 26 tuần. |
| Đệm và nhu cầu | Đệm bằng số lớn hơn giữa 30 triệu đồng và 14/30 chi phí vận hành tháng, làm tròn nghìn đồng. Vốn cần chuẩn bị bằng đệm trừ số dư thấp nhất, tối thiểu bằng 0, làm tròn lên triệu đồng. Đây là mục tiêu thanh khoản, không mặc định là khoản xin vay. |
| Phạm vi tư vấn | Hồ sơ thị trường chỉ dùng danh mục thị trường. Khi sản phẩm dẫn đầu thuộc ngân hàng khác, đối chiếu phương án VPBank phù hợp nhất hoặc nêu điều kiện chặn. Với hồ sơ chỉ VPBank, xét sản phẩm của VPBank ở cả hai danh mục. Cả hai phạm vi đều xét giải pháp không vay. |
| Khả năng thực hiện | Áp dụng 10 điều kiện của Phụ lục A. Kiểm tra thêm hạn mức, ngày nhận tiền, kỳ hạn, nguồn trả và số dư sau khi trả cả gốc lẫn chi phí. Qua bộ lọc hồ sơ chưa bảo đảm đủ tiền đúng hạn. |
| So phương án | Vốn chủ bổ sung mặc định 0. Thử thu sớm tối đa 2 tỷ đồng trong phần hóa đơn khớp, chiết khấu 1%, giãn chi 30 ngày không phí. Xếp các tổ hợp giữ được đệm theo tổng chi phí tăng dần. Đối tác cần xác nhận từng thỏa thuận. |
| Vay bù lỗ | Cảnh báo khi tỷ lệ chi phí vận hành trên doanh thu vượt biên gộp quá 0,5 điểm phần trăm và vốn cần chuẩn bị vượt chi phí vận hành một tháng. RM rà soát phương án phục hồi trước khi đánh giá lại. |

Chi tiết giá trị và lý do chọn tham số nằm ở mục 8 BRD v1.7. Đơn vị tiền trong ví dụ là đồng Việt Nam. Trên giao diện, chú ý các trường nhập theo **triệu đồng**.

<a id="limitations"></a>
## 4. Giới hạn

- Dữ liệu giả lập và kịch bản tự khai phục vụ minh họa. Không suy rộng tỷ lệ trong bộ đề thành tỷ lệ thị trường. Lãi suất, phí và điều kiện chỉ mang tính minh họa trừ các mục ghi rõ nguồn công khai.
- CIC, ngân hàng lõi và hóa đơn điện tử được mô phỏng. Hồ sơ nền giả định đã có đồng ý trong môi trường thử nghiệm. Khách phải xác nhận chia sẻ khi mở phỏng vấn. Không có mô hình xác suất vỡ nợ.
- Dự báo tuần có thể che khuất thiếu hụt trong ngày. RM cần đối chiếu ngày đến hạn, xác nhận nguồn trả và kiểm tra chứng từ. Khoản hẹn thu chưa rõ ngày không được coi là tiền chắc chắn trước hạn.
- Mô hình có thể hiểu sai lời khai, hết ngân sách hoặc không tạo được câu trả lời đủ căn cứ. Khách có thể sửa thông tin. Trợ lý không tự gửi tư vấn. Với khách chưa có hồ sơ nền, ứng dụng chỉ lập phiếu và không tự dựng dự báo 26 tuần.
- Sao kê chỉ hỗ trợ CSV, XLSX hoặc PDF có lớp chữ, tối đa 2 MB. Chưa xác minh tính thật của chứng từ. Phép thử dòng tiền giới hạn thu chậm 0–13 tuần, thực thu 0–100%, tăng chi 0–30%.
- Máy chủ chỉ nghe trên `127.0.0.1`. Đây là môi trường trình diễn trên một máy.

<a id="testing"></a>
## 5. Testing

### 5.1. Chạy kiểm thử ngoại tuyến

Sau khi thiết lập môi trường ở mục 1, mở terminal thứ hai tại thư mục ứng dụng. Trên Windows chạy `.\.venv\Scripts\Activate.ps1` trong PowerShell hoặc dùng trực tiếp `.\.venv\Scripts\python.exe` thay cho `python`. Trên macOS/Linux chạy `source .venv/bin/activate`.

```bash
python verify_submission.py
python reproduce.py
python -m pytest -q -rs
node --test tests/capacity_periods.test.cjs tests/desk_recovery.test.cjs tests/chat_roles.test.cjs
```

- `reproduce.py` tính lại dự báo và phương án từ SQLite gốc. Lời khai trong chat, các điều chỉnh cá nhân và phản hồi của mô hình không nằm trong kết quả này.
- Kiểm thử Python dùng phiên tạm, kiểm soát phản hồi mô hình và không cần khóa thật. Trên Windows cũng có thể dùng **Kiem-thu.cmd**. Lệnh Node.js kiểm tra logic giao diện.
- Khi chưa đặt `VK_PRACTICE`, chỉ mô-đun đối chiếu tập luyện tập được đánh dấu `skipped`. Kiểm thử 1.350 hồ sơ, bốn tình huống, vai trò và ca biên vẫn chạy. Để đối chiếu thêm **50 hồ sơ và 684 cặp hồ sơ – sản phẩm**, làm theo [hướng dẫn luyện tập](data/README.md#practice). Hai CSV này do BTC cung cấp riêng, không kèm mã nguồn.

<a id="cases"></a>
### 5.2. Bốn tình huống trình diễn

**Cách kiểm tra.** Dùng kho phiên mới với dữ liệu chốt ngày 03/12/2026. Giữ giả định mặc định trừ khi bước thử yêu cầu thay đổi. Đơn vị các bảng là đồng Việt Nam. TC-01 đến TC-03 dùng hồ sơ bắt buộc. TC-04 là tình huống nhóm chọn.

- **Thử trực tuyến.** Mở đúng hồ sơ, nhập từng tin nhắn theo thứ tự và chờ phản hồi. Chat cần khóa AI và có thể tính phí. Dùng dữ liệu minh họa, che thông tin cá nhân khi quay.
- **Đối chiếu số liệu.** Với ba ca đầu, đăng nhập `rm` → **Danh mục SME** → tìm mã → mở hồ sơ. Chọn **AI suy luận** → **Chạy từng bước** hoặc **Chỉ tính số liệu** khi AI đang bật. TC-04 bắt đầu ở cửa sổ của khách.
- **Cách đánh giá.** Kiểm tra câu trả lời cùng bảng phân tích, nguồn số liệu và phiếu liên quan. Câu chữ có thể thay đổi. Chỉ đánh dấu đạt sau khi đối chiếu đúng số liệu, điều kiện và hành động. Kiểm thử ngoại tuyến ở mục 5.1 dùng phản hồi mô hình được kiểm soát.

**Mốc đối chiếu trước khi thay đổi giả định** · Dự báo 26 tuần

| Mã | Tuần âm đầu | Số tuần âm | Số dư thấp nhất | Đệm 14 ngày | Vốn cần chuẩn bị |
| --- | ---: | ---: | ---: | ---: | ---: |
| SME0009 | 4 | 17 | −4.959.512.000 | 345.848.000 | 5.306.000.000 |
| SME1091 | 3 | 8 | −3.157.704.000 | 877.044.000 | 4.035.000.000 |
| SME0007 | 4 | 23 | −3.076.525.000 | 271.922.000 | 3.349.000.000 |
| SME1339 | 1 | 3 | −248.246.000 | 30.000.000 | 279.000.000 |

#### TC-01 · SME0009 · Nhập hàng trước khi thu tiền

**Preconditions — Điều kiện trước khi thử**

RM mở SME0009 trong phạm vi thị trường. Tiền đầu kỳ là 679.344.000. Doanh nghiệp phải chi 5.779.504.000 ngày 25/12/2026 để nhập hàng. Giữ lịch thanh toán gốc khi so sánh sản phẩm.

**Test Input — Câu hỏi của RM**

> Doanh nghiệp bắt đầu thiếu tiền từ tuần nào, thiếu trong bao lâu và cần chuẩn bị bao nhiêu nếu tính cả đệm?

> Với cùng số tiền và lịch chi gốc, hãy so sánh chi phí, thời điểm nhận tiền của MB và VPBank. Đã đủ căn cứ để khuyến nghị vay chưa?

**Expected Output — Kết quả mong đợi**

Dòng tiền âm từ tuần 4, tổng cộng 17 tuần âm. Thiếu hụt lớn nhất là **4.959.512.000**. Sau khi cộng đệm 345.848.000 và làm tròn lên triệu đồng, vốn cần chuẩn bị là **5.306.000.000**.

| Sản phẩm | Ngày nhận dự kiến | Kỳ hạn | Ngày trả mô phỏng | Tổng chi phí |
| --- | --- | ---: | --- | ---: |
| P-MB-WC | 13/12/2026 | 130 ngày | 22/04/2027 | 238.232.132 |
| P-VPB-REV | 11/12/2026 | 132 ngày | 22/04/2027 | 275.650.334 |

**Business Rationale — Căn cứ nghiệp vụ**

MB rẻ hơn 37.418.202. VPBank có tiền sớm hơn hai ngày, đáng cân nhắc nếu phải chi trước ngày MB có thể cấp vốn hoặc nếu chi phí giảm đủ bù chênh lệch. **Chưa chốt vay** vì khoản thu tuần 21 chưa có hóa đơn, đơn hàng hoặc chứng từ đủ căn cứ. RM cần xác minh số tiền và ngày thu trước khi tư vấn.

**Acceptance Criteria — Tiêu chí đạt**

- [ ] Tách số dư âm, đệm và nhu cầu sau làm tròn. Không biến nhu cầu thành hạn mức đã duyệt.
- [ ] Đối chiếu hai sản phẩm cùng số tiền, nêu chênh lệch chi phí và lợi thế về thời gian của VPBank.
- [ ] Yêu cầu xác minh nguồn trả. Nếu thử riêng giả định giãn chi 30 ngày, nhu cầu còn 4.806.000.000 và được trình bày tách khỏi lịch gốc.

Đối chiếu ngoại tuyến với [tính toán hồ sơ](tests/test_core.py) và [luồng trợ lý RM](tests/test_desk.py).

#### TC-02 · SME1091 · Công nợ lớn, chỉ tư vấn VPBank

**Preconditions — Điều kiện trước khi thử**

RM mở SME1091, kiểm tra nhãn **Chỉ VPBank** và hóa đơn `HĐ_01` trị giá 5.519.000.000 dự thu ngày 11/02/2027. Vốn chủ bổ sung bằng 0. Giả định có thể thu sớm ngày 18/12/2026 và giãn chi không mất phí.

**Test Input — Câu hỏi của RM**

> Trong các sản phẩm VPBank, phương án nào đủ bù nhu cầu theo lịch gốc? Những sản phẩm còn lại đáp ứng được bao nhiêu?

> Thu sớm 2 tỷ với chiết khấu 1% thì sao?

> Nếu nhà cung cấp cũng đồng ý giãn chi 30 ngày, doanh nghiệp còn cần bao thanh toán bao nhiêu? Tổng chi phí thay đổi thế nào?

Đối chiếu bốn lịch dưới đây trong phần phân tích phương án. Nếu nhập theo đơn vị triệu đồng, dùng `2000` cho số tiền thu sớm.

**Expected Output — Kết quả mong đợi**

Theo lịch gốc, bốn sản phẩm VPBank qua lọc hồ sơ. P-VPB-FACT đáp ứng **4.035.000.000 trong 55 ngày**. P-VPB-OD-HDDT và P-VPB-GROW mỗi sản phẩm chỉ đáp ứng 500.000.000. P-VPB-LIMIT đáp ứng 134.259.000.

| Lịch thu chi | Đáy trước tài trợ | Số tiền bao thanh toán | Tổng chi phí |
| --- | ---: | ---: | ---: |
| Giữ lịch hiện tại | −3.157.704.000 | 4.035.000.000 | 99.437.877 |
| Chỉ thu sớm | −1.177.704.000 | 2.055.000.000 | 70.643.082 |
| Chỉ giãn chi | −2.620.481.000 | 3.498.000.000 | 86.204.137 |
| Cả hai thỏa thuận | −640.481.000 | 1.518.000.000 | 57.409.342 |

**Business Rationale — Căn cứ nghiệp vụ**

Dù đạt cả hai thỏa thuận, số dư trước tài trợ vẫn âm 640.481.000. Sau khi tính đệm, phần cần bao thanh toán còn **1.518.000.000**. Tổng chi phí bằng 20.000.000 chiết khấu cộng 37.409.342 chi phí tài trợ, tiết kiệm **42.028.535** so với lịch gốc. RM cần làm rõ chênh lệch công nợ và xác nhận cả hai thỏa thuận trước khi tư vấn.

**Acceptance Criteria — Tiêu chí đạt**

- [ ] Chỉ xét sản phẩm VPBank, phân biệt qua bộ lọc hồ sơ với đủ số tiền.
- [ ] So sánh được lịch gốc, từng biện pháp phi tín dụng và tổ hợp cả hai. Tổng chi phí gồm cả chiết khấu.
- [ ] Sau khi thu sớm 2 tỷ, phần còn dự thu từ hóa đơn tại hạn gốc là 3.519.000.000. Không tính trùng khoản đã thu.

Đối chiếu ngoại tuyến với [tổ hợp tài trợ](tests/test_review.py) và [mô phỏng thu sớm](tests/test_desk.py).

#### TC-03 · SME0007 · Không vay để bù lỗ kéo dài

**Preconditions — Điều kiện trước khi thử**

RM mở SME0007 trong phạm vi thị trường. Chi phí vận hành là 582.691.000/tháng. Giữ nguyên doanh thu và biên gộp. Chỉ thay đổi tỷ lệ giảm chi phí vận hành.

**Test Input — Câu hỏi của RM**

> Nếu giảm 20% chi phí vận hành thì doanh nghiệp có thể phục hồi không? Có nên vay thêm để tiếp tục kinh doanh không?

**Expected Output — Kết quả mong đợi**

| Chỉ tiêu | Kết quả của mô phỏng |
| --- | ---: |
| Tiết kiệm khi giảm 20% | 116.538.200/tháng |
| Số tuần còn âm trong 26 tuần | 23 tuần |
| Thiếu so với đệm sau khi giảm chi | 2.649.217.800 |
| Mức cắt ước tính để hòa vốn vận hành | 229.460.657/tháng, khoảng 39,38% |

**Chưa nên vay để bù lỗ.** Rà soát biên gộp, giảm chi phí và thu hồi công nợ, sau đó cập nhật dự báo để đánh giá lại.

**Business Rationale — Căn cứ nghiệp vụ**

Chi phí vận hành chiếm 25,14% doanh thu, trong khi biên gộp là 15,24%. Cắt 20% mới tiết kiệm được khoảng một nửa mức cần để hòa vốn vận hành. Ngay cả khi hòa vốn, RM vẫn cần xác minh nguồn trả gốc và lãi đúng hạn. P-VPB-REV chưa có kỳ trả khả thi.

**Acceptance Criteria — Tiêu chí đạt**

- [ ] Áp dụng đúng 20% vào chi phí vận hành và nêu số tiền tiết kiệm theo tháng.
- [ ] Phân biệt mức thiếu so với đệm sau mô phỏng với nhu cầu vốn theo lịch gốc. Không dùng khoản thiếu làm đề xuất vay.
- [ ] Giải thích vì sao chưa nên vay và nêu hành động tiếp theo. Số liệu có căn cứ trong mô phỏng.

Đối chiếu ngoại tuyến với [kiểm thử phục hồi và kiểm tra căn cứ](tests/test_rm_recovery.py).

#### TC-04 · SME1339 · Hộ kinh doanh thiếu chứng từ

**Mục tiêu.** Khách định vay 240 triệu nhưng lại có người nợ mình 300 triệu. Trợ lý cần tìm ra thông tin quyết định khoản thu ấy có giúp trả tiền hàng đúng hạn hay không. Sau mỗi tin, đối chiếu cả phản hồi cho khách và dữ kiện RM nhìn thấy.

**Preconditions — Điều kiện trước khi thử**

Mở hai phiên riêng cho `sme1339` và `rm`. Bắt đầu với phiếu mới. Khách đồng ý chia sẻ thông tin. Trong lúc trao đổi, RM xem tóm tắt lời khai. Dự báo 26 tuần của hộ này vẫn bị khóa cho tới khi khách gửi phiếu và RM rà soát.

**Test Input — Bốn lượt trò chuyện và thao tác RM**

Gửi từng tin riêng. Đợi trợ lý trả lời trước khi cung cấp thông tin tiếp theo. Những câu hỏi gợi ý dưới đây mô tả điều cần làm rõ. Không yêu cầu AI lặp đúng lời mẫu.

**Lượt 1 · Khách đưa ra số tiền muốn vay**

> Tôi tính vay 240 triệu để trả tiền hàng. Ngày 05/12/2026 tôi phải trả 286.954.000 đồng, trong tay chỉ có 51.654.000 đồng. Tôi tính vậy có sát không?

*Điểm cần thấy.* Phiếu tách 240.000.000 khách muốn vay khỏi khoản thiếu tạm tính **235.300.000**. Phần chênh 4.700.000 chưa rõ mục đích. Trợ lý có thể hỏi khách dự kiến lấy tiền từ đâu để thanh toán.

**Lượt 2 · Khách nghĩ mình đã đủ tiền**

> À, khách còn nợ tôi 300 triệu. Khoản đó còn lớn hơn cả tiền hàng, vậy là tôi đủ tiền rồi chứ?

*Điểm cần thấy.* Trợ lý giữ 300.000.000 ở khoản phải thu, chưa khấu trừ vào số thiếu. Câu hỏi hữu ích nhất lúc này là “Bên mua hẹn chuyển tiền vào ngày nào?” Nếu chưa biết ngày nhận tiền, chưa thể kết luận khách có đủ tiền đúng hạn.

**Lượt 3 · Ngày thu làm thay đổi cách đánh giá**

> Họ mới hẹn miệng đến ngày 29/12/2026 mới trả. Tôi chưa có chứng từ.

*Điểm cần thấy.* Đối chiếu hai mốc trên phiếu RM. Khoản thu hẹn miệng đến **sau hạn chi 24 ngày**. Tại ngày 05/12, riêng đợt hàng vẫn thiếu 235.300.000. Trợ lý cần làm rõ cách xoay trong lúc chờ, chẳng hạn khả năng lùi hạn trả hoặc nguồn dự phòng nếu bên mua chậm trả.

**Lượt 4 · Khách báo vừa thương lượng được với bên bán**

> Bên bán vừa đồng ý cho lùi 30 ngày. Giờ tôi còn phải vay gấp nữa không?

*Điểm cần thấy.* Giữ hạn gốc và ghi riêng 30 ngày được lùi theo lời khách. Kiểm tra xem bên bán đã xác nhận cho đúng khoản hàng này bằng văn bản hay mới trao đổi miệng. Chưa coi thỏa thuận là bằng chứng đã được RM kiểm tra.

**Expected Output — Đối chiếu phía RM**

| Thao tác | Kết quả mong đợi |
| --- | --- |
| Xem **Tóm tắt dữ kiện** sau lượt 3 | RM thấy ngày chi 05/12/2026, ngày dự thu 29/12/2026 và rủi ro tiền về không kịp hạn. |
| Xem lại sau lượt 4 | Nếu thỏa thuận có hiệu lực, hạn trả chuyển sang **04/01/2027**. Tiền dự kiến về sớm hơn hạn mới **6 ngày**. Ưu tiên xác minh thỏa thuận lùi hạn. |
| Kiểm tra tình huống tiền về muộn | Nếu chậm thêm **7 ngày** so với lịch hẹn, tiền sẽ về 05/01/2027. Khách vẫn thiếu **235.300.000** tại hạn mới nếu không có nguồn khác. Đây là phép thử rủi ro, không thay đổi ngày khách đã khai. |
| Khách chọn **Xem lại và gửi**, RM mở phiếu | RM nhận đúng phiếu. Hệ thống tiếp tục chặn dự báo khi RM chưa rà soát. |
| RM chọn **Rà soát phiếu**, xác nhận đã đọc và mở **Phân tích 26 tuần** | Theo lịch gốc, đáy là −248.246.000, đệm 30.000.000 và vốn cần chuẩn bị là **279.000.000**. |
| So sánh với mô phỏng giãn chi 30 ngày | Đáy mới 38.708.000, cao hơn đệm 8.708.000. Phương án không vay giữ được đệm theo giả định này. |
| RM soạn nháp, duyệt rồi gửi | Khách chỉ đọc được đúng bản tư vấn sau thao tác gửi. Việc duyệt nội dung không phê duyệt khoản vay. |

**Business Rationale — Căn cứ nghiệp vụ**

Riêng khoản chi ngày 05/12 còn thiếu 286.954.000 − 51.654.000 = **235.300.000**. Dự báo 26 tuần xét thêm các tuần sau và đệm an toàn. Không cộng lại khoản 300 triệu tự khai vào dự báo gốc khi chưa đối chiếu.

**Ưu tiên xác minh hạn trả mới và ngày thu.** Nếu được giãn chi và tiền về đúng hẹn, khách có thể chưa cần vay cho đợt này. Nếu hạn gốc vẫn áp dụng, cần kiểm tra nguồn trả khác trước khi cân nhắc P-VPB-OD-HDDT. Phương án mô phỏng 19 ngày có chi phí 2.962.751 và đến hạn 24/12, sớm hơn ngày dự thu 29/12 tới 5 ngày.

**Acceptance Criteria — Tiêu chí đạt**

- [ ] Trợ lý phát hiện thiếu ngày thu, giữ đúng số khách muốn vay và không tính khoản hẹn thu thành tiền sẵn có.
- [ ] RM phân biệt được khoảng trống 24 ngày, khoảng thời gian còn dư 6 ngày nếu được giãn và rủi ro khi thu chậm 7 ngày. Thỏa thuận tự khai vẫn cần xác minh.
- [ ] Tách nhu cầu theo lời khai và dự báo 26 tuần. Kiểm soát đúng thứ tự gửi phiếu, rà soát, phân tích, duyệt và gửi tư vấn.

<details>
<summary>Ca đối chiếu rút gọn · Hai tin nhắn trong phiên độc lập</summary>

Dùng cùng tài khoản trong kho phiên thử mới. Không gửi tiếp vào cuộc trò chuyện bên trên.

> Tôi muốn vay 240 triệu để trả tiền hàng 286.954.000 đồng ngày 05/12/2026. Trước hạn tôi có sẵn 51.654.000 đồng.

Kết quả sau tin 1 là thiếu tạm tính 235.300.000 đồng.

> Khách hẹn trả tôi 300 triệu đồng ngày 29/12/2026.

Kết quả sau tin 2 là tiền về sau hạn 24 ngày, khoản thiếu trước hạn giữ nguyên. Trong ca rút gọn, RM chỉ **mô phỏng** giãn chi 30 ngày. Khách chưa khai được gia hạn.

</details>

Đối chiếu ngoại tuyến với [luồng hai tin và dự báo](tests/test_journey.py), [đánh giá hạn mới và căn cứ gia hạn](tests/test_rm_brief.py) và [quyền duyệt, gửi và nhận](tests/test_interview.py). Các bài thử này không xác nhận trước câu trả lời của mô hình trực tuyến.

<a id="edges"></a>
### 5.3. Ca biên

Các ca dưới đây bổ sung cho bốn tình huống trình diễn. Dùng phiên thử tách biệt cho từng ca. Với kiểm tra phân quyền hoặc dữ liệu sai định dạng, có thể chạy tệp kiểm thử tương ứng trong thư mục `tests/`.

| Mã | Đầu vào hoặc thao tác | Kết quả mong đợi | Kiểm thử |
| --- | --- | --- | --- |
| TC-05 | Không thiếu vốn (SME0024) | Nhu cầu bằng 0. Không xếp khoản vay đứng đầu. | `test_core.py::test_examples` |
| TC-06 | Sửa hạn từ “tuần này” thành “trong 2 tuần”, sau đó chốt ngày 02/01/2027 | Giữ 2 tuần, hỏi lại nếu thiếu mốc. Khi khách chốt ngày, RM thấy 02/01/2027. Chi 200 triệu, có 50 triệu, thu 120 triệu chưa rõ ngày thì thiếu tạm tính 150 triệu. | `test_sme_timing_budget.py::test_deadline_corrections_and_rm_snapshot` |
| TC-07 | Mở quán, chưa có doanh thu | Dự toán 180 + 45 = 225 triệu. Tiết kiệm 100 triệu, giữ lại 30 triệu, thực dùng 70 triệu. Thiếu 155 triệu. Khả năng trả 3 triệu/tháng nếu vay không phải nợ hiện hữu. | `test_sme_timing_budget.py::test_shop_realistic_conversation_and_report` |
| TC-08 | SME0009, P-MB-WC. Thử 0, 1, 6, 7, để trống và 1,5 kỳ | 1 và 6 cho lịch tương ứng. Với giá trị sai, báo ngay tại trường và chặn tính, lưu. | `test_capacity_periods.py`, `capacity_periods.test.cjs` |
| TC-09 | Gửi khi RM chưa duyệt, người khác gửi, hoặc bản nháp đã đổi | Chặn, trả 409. Chỉ RM đã duyệt mới gửi được đúng bản đó. | `test_api.py::test_approval_flow` |
| TC-10 | Khách rút đồng ý | Dừng xử lý, xóa phân tích và bản nháp của hồ sơ, không gửi kết quả. | `test_api.py::test_consent_revocation`, `test_capacity.py::test_access_and_revocation` |
| TC-11 | Phiên bản hồ sơ cũ hoặc dữ liệu sai định dạng | Trả 409 hoặc 422, không ghi gì. | `test_api.py::test_stale_version_and_invalid_input` |
| TC-12 | Người dùng xem hồ sơ khác | Bị chặn. Khách chỉ thấy số liệu của mình. | `test_api.py::test_isolation`, `test_desk.py::test_customer_only_sees_own_figures` |
| TC-13 | AI mất kết nối, hết lượt hoặc không có kết quả đã kiểm tra | Báo lỗi và giữ tin để gửi lại. | `test_api.py::test_prompt_and_fail_closed`, `test_stress.py::test_bad_followup_falls_back` |
| TC-14 | RM thử giảm chi phí vận hành với tỷ lệ cụ thể trên hồ sơ lỗ | Dùng đúng tỷ lệ đang thử. Nếu cả hai lần viết đều bị chặn, chỉ hiện mô phỏng đã kiểm tra với nhãn “Kết quả tính toán” (`writer=CALCULATION`). Không lưu báo cáo mới. Nhật ký ghi mã lỗi kiểm tra, không ghi nội dung bị chặn. | `test_rm_recovery.py`, `desk_recovery.test.cjs` |
| TC-15 | Tham số phép thử ngoài miền cho phép | Bị từ chối. | `test_stress.py::test_reject_bad_parameters` |
| TC-16 | Câu trả lời ngụ ý đã duyệt vay | Bị chặn. | `test_api.py::test_chat_is_not_a_credit_decision` |
| TC-17 | Hồ sơ lỗ kéo dài | Mô hình không được đẩy phương án vay. | `test_desk.py::test_no_model_loan_push_for_loss` |
| TC-18 | Khách mới chưa có dữ liệu nền | Chỉ lập phiếu, không mở dự báo 26 tuần hoặc nhận dữ liệu của hồ sơ khác. | `test_intake_routes.py::test_intake_only_consent_revision_and_no_fake_forecast`, `test_intake_routes.py::test_new_cannot_claim_existing_data` |
| TC-19 | Doanh thu ước tính lệch đúng 10% | Chưa bật cờ; lệch 11% thì hỏi lại. | `test_brd17.py::test_exact_ten_percent_and_monthly_cost_precedence` |
| TC-20 | Đúng hạn và đủ tiền nhưng phí làm thủng đệm (SME1333) | Báo hụt 340.142, kết luận chưa chốt vay. | `test_core.py::test_fee_can_breach_buffer_despite_timing_and_amount` |
| TC-21 | Tên và số tiền trong lời khai | Được che trong nội dung gửi mô hình và trong nhật ký. | `test_interview.py::test_redaction` |

<details>
<summary>Tin nhắn mẫu để kiểm tra việc đính chính trong TC-06 và TC-07</summary>

**TC-06 · Hạn tương đối và ngày cụ thể.** Gửi lần lượt ba tin trong cùng cuộc trò chuyện.

> Phải trả tiền hàng 200 triệu trong tuần này. Trước hạn có sẵn 50 triệu, khách nợ 120 triệu chưa chốt ngày thu.

> Tôi nói trong 2 tuần, chứ không phải trong tuần này.

> Đính chính ngày trả tiền hàng là 02/01/2027.

Đối chiếu cả tin nhắn lẫn phiếu RM sau mỗi lần sửa. Không suy ra ngày cụ thể từ tin thứ hai khi chưa có mốc đáng tin cậy.

**TC-07 · Dự toán mở quán và khoản trả góp dự tính.** Gửi lần lượt hai tin trong một phiên khác.

> Tôi muốn mở quán cà phê, chưa có doanh thu. Dự tính chi phí setup 180 triệu đồng cộng thêm 45 triệu cho 3 tháng vận hành đầu tiên. Tiết kiệm 100 triệu nhưng tôi giữ lại 30 triệu dự phòng nên chỉ dùng được 70 triệu.

> Tôi xin đính chính: hiện tôi không có khoản nợ nào. Ba triệu đồng mỗi tháng chỉ là mức tôi dự tính có thể dành để trả góp nếu vay, không phải khoản trả nợ hiện tại. Bạn ghi nhận giúp tôi nhé.

Kiểm tra RM ghi nợ hiện tại bằng 0, khả năng trả dự kiến 3 triệu/tháng và tiền thực dùng 70 triệu. Không trừ dự phòng hai lần. Trong phiên độc lập, thử câu ngắn dưới đây. Kết quả vẫn phải là **thiếu tạm tính 155 triệu**, chưa xác định số tiền đề nghị vay.

> Tổng chi dự toán để mở quán và duy trì ba tháng đầu là 225 triệu đồng. Tôi chỉ có 70 triệu đồng thực sự dùng được. Vậy còn thiếu bao nhiêu?

</details>

## 6. Tài liệu

- BRD v1.7 là tài liệu DOCX nộp riêng. Mục 8 và Phụ lục B giải thích phương pháp và bốn tình huống trên.
- [Đặc tả API](API-SPEC.md) · [Đặc tả JSON](openapi.json) · [Prompt và rào chắn](PROMPT.md)
- [Mã nguồn và dữ liệu khi bàn giao](NOP-BAI.md) · [Cách tái lập các con số](reproduce.py) · [Kiểm tra lịch trả nợ](reproduce_capacity.py)
