# API Specification Doc

**(De Fuste – Trợ lý vốn lưu động, MVP 7.1.0)**

| Phiên bản | Ngày | Người soạn | Mô tả |
|---|---|---|---|
| Radar vốn | 22-Dec-2026 | Nhóm De Fuste | Sàng lọc cho RM, cảnh báo thay đổi và đơn vị điều chỉnh |
| 1.1 | 21-Dec-2026 | Nhóm De Fuste | Làm rõ quyền chat, chuyển giả định và gửi phiếu trong v6 |
| 1.0 | 20-Dec-2026 | Nhóm De Fuste | Bản đầu, đối chiếu `app.py` và `openapi.json` của MVP 7.1.0 |

## Mục lục

1. Đăng nhập
2. Mở hồ sơ
3. Ghi nhận hoặc rút đồng ý
4. Trò chuyện lập phiếu (Chức năng 1)
5. Đọc trước sao kê (Chức năng 1)
6. Phân tích từng bước (Chức năng 2)
7. Thử kịch bản (Chức năng 2)
8. Khả năng trả nợ theo ngày (Chức năng 2)
9. Hỏi trợ lý RM (Chức năng 2)
10. Tạo bản nháp tư vấn
11. Duyệt và gửi tư vấn
12. Các endpoint khác
13. Quy ước
14. Mã trạng thái

Đặc tả của 37 đường dẫn gồm trang chủ và 36 API nằm trong `openapi.json` của repo. Ví dụ trong tài liệu này lấy từ phản hồi thật của MVP trên dữ liệu giả lập, đã rút gọn các mảng dài.

## Các phương thức

### 1. Đăng nhập

Đăng nhập bằng tài khoản demo và nhận cookie phiên.

**Request**

| Method | URL |
|---|---|
| POST | `/api/login` |

| Loại | Tham số | Kiểu | Bắt buộc | Mô tả |
|---|---|---|---|---|
| Header | X-Von-Kip | string | Có | Luôn bằng `1`. |
| Body | login | string (1–30) | Có | Tên tài khoản, ví dụ `rm`, `rm-vpb`, `sme1339`, `khachmoi`. |
| Body | secret | string (1–128) | Có | Mật khẩu sinh riêng cho máy, xem `Tai-khoan.cmd`. |

**Response**

| Status | Response |
|---|---|
| 200 | Thông tin người dùng. Đặt cookie `vk` (HttpOnly, SameSite=Strict, 8 giờ). |
| 401 | Sai thông tin đăng nhập. |
| 422 | Thiếu trường hoặc có trường lạ. |
| 429 | Quá 18 lần đăng nhập trong một phút từ cùng máy. |

Ví dụ 200:

```json
{
  "login": "rm",
  "role": "rm",
  "active": "SME1091",
  "usage": { "calls": 0, "tokensIn": 0, "tokensOut": 0, "limit": 0, "configured": false, "model": "gpt-6.2-sol" },
  "chatScope": "90c858dc890bc056fd0a4460"
}
```

Ví dụ 401:

```json
{ "detail": "Sai thông tin đăng nhập." }
```

| Trường | Kiểu | Bắt buộc | Mô tả |
|---|---|---|---|
| login | string | Có | Tên tài khoản. |
| role | string | Có | `rm` hoặc `sme`. |
| active | string | Có | Mã hồ sơ đang mở, dạng `SME` + 4 chữ số. |
| usage | object | Có | Lượt gọi AI đã dùng và trần `limit` (RM). Với khách chỉ có `configured`, `available`. `limit` bằng `null` khi không đặt trần. |
| chatScope | string | Có | Mã tách bản chữ chat theo phiên. Không cấp quyền truy cập. |

### 2. Mở hồ sơ

Chọn hồ sơ làm việc và đọc trạng thái hiện tại. Khi mở hồ sơ, RM có thể xem ước tính dòng tiền sơ bộ mà chưa cần chạy phân tích đầy đủ.

**Request**

| Method | URL |
|---|---|
| POST | `/api/open` |

| Loại | Tham số | Kiểu | Bắt buộc | Mô tả |
|---|---|---|---|---|
| Body | id | string, mẫu `^SME[0-9]{4}$` | Có | Mã hồ sơ. Khách mới dùng `SME0000`. |

**Response**

| Status | Response |
|---|---|
| 200 | Trạng thái hồ sơ theo quyền của người gọi. |
| 401 | Chưa đăng nhập hoặc phiên hết hạn. |
| 404 | Không tìm thấy hồ sơ, hoặc hồ sơ ngoài phạm vi của người gọi. |
| 422 | Mã hồ sơ sai định dạng. |

Ví dụ 200 (RM mở SME0009, rút gọn):

```json
{
  "id": "SME0009", "name": "Phân phối An Phát", "industry": "Phân phối hàng tiêu dùng",
  "house": false, "scope": "thi_truong", "open": 679344000,
  "asof": "2026-12-03", "date": "2026-12-25", "weeks": 26,
  "rev": 1, "consent": true, "grantedBy": "[ĐẠI_DIỆN_01]",
  "intake": { "status": "idle", "locked": false, "facts": {} },
  "docs": [ { "code": "dk_kd", "name": "Giấy chứng nhận đăng ký doanh nghiệp" } ],
  "run": null, "draft": null
}
```

| Trường | Kiểu | Bắt buộc | Mô tả |
|---|---|---|---|
| id, name, industry | string | Có | Mã, tên giả lập và ngành. |
| rev | integer | Có | Phiên bản hồ sơ. Gửi lại trong mọi thao tác ghi. |
| consent | boolean | Có | Khách đã đồng ý dùng dữ liệu và tra CIC giả lập. |
| scope | string | Không | `thi_truong` hoặc `chi_vpbank`. |
| house | boolean | Không | Hộ kinh doanh. |
| open | integer (đồng) | Không | Tiền khả dụng đầu kỳ. |
| date | string (YYYY-MM-DD) | Không | Ngày phải chi quan trọng. |
| intake | object | Không | Trạng thái phiếu phỏng vấn (mục 4). |
| docs | array | Không | Chứng từ và trạng thái. |
| run, draft | object hoặc null | Không | Lần phân tích còn hiệu lực và bản nháp tư vấn. |
| signal | object hoặc null | Không | [Ước tính dòng tiền sơ bộ cho RM](#radar). |
| radarAI | boolean | Không | Chỉ dành cho RM có quyền. Đã bật kiểm tra tự động, còn phụ thuộc vào ngân sách thực tế. |

Khi hồ sơ chưa đồng ý, phản hồi chỉ có `id`, `rev`, `consent`, `grantedBy`, `grantedAt`. Khi phiếu chưa được RM rà soát, dữ liệu tài chính bị ẩn.

<a id="radar"></a>

#### 2.1. Cảnh báo dòng tiền cho RM

Với hồ sơ đã đồng ý, thuộc phạm vi của RM và có lịch 26 tuần được phép sử dụng, `GET /api/portfolio` trả về `signal` ở dòng tương ứng. RM cũng nhận đối tượng này trong trạng thái hồ sơ đang mở, bao gồm `GET /api/current`. Khi thiếu trường hoặc giá trị là null, chưa có kết quả sàng lọc. Khách hàng không nhận trường này.

Hồ sơ có thể có `signal.need` khi dòng danh mục vẫn ghi `cat="pending"` và `need=null`. Tổng nhu cầu và số hồ sơ đã phân tích trên danh mục chỉ tính các kết quả đã lưu còn hiệu lực. Bước sàng lọc tại máy không gọi mô hình hay phê duyệt khuyến nghị.

| Trường trong signal | Ý nghĩa |
|---|---|
| `asof`, `when` | Ngày tham chiếu dự báo (YYYY-MM-DD) và thời điểm thay đổi (UTC, null với lịch gốc). |
| `first`, `negative` | Tuần âm đầu tiên (1–26 hoặc null) và tổng số tuần âm (0–26). |
| `deficit`, `buffer`, `need` | Mức thiếu thực tế, đệm an toàn và nhu cầu đã làm tròn lên triệu đồng. Cả ba trường trả về đơn vị đồng. |
| `previousNeed`, `delta` | Nhu cầu dự kiến trước thay đổi và chênh lệch có dấu, tính bằng đồng (`need − previousNeed`). Cả hai là null nếu thiếu mốc đối chiếu. |
| `cat` | Nhóm sàng lọc (`urgent`, `soon`, `loss` hoặc `stable`). |
| `kind`, `entryKind` | Nguồn thay đổi (`baseline`, `source`, `expense`, `income` hoặc `undo`) và loại điều chỉnh liên quan (`expense`, `income` hoặc null). |
| `week`, `amount` | Tuần điều chỉnh và số tiền dương tính bằng đồng. Cả hai là null khi không có điều chỉnh riêng lẻ. |
| `sourceChange` | Khi đối chiếu được một thay đổi tuần duy nhất, trả `kind` (income hoặc expense), `week` và `delta` có dấu theo đồng. Đây là chênh lệch thu hoặc chi dự báo. `signal.delta` là chênh lệch nhu cầu vốn. |
| `previousFirst` | Tuần âm đầu tiên trước thay đổi. Giá trị null nếu lịch cũ không có tuần âm. Bỏ qua nếu thiếu mốc so sánh. |
| `bankChange` | Hai cờ `transactions` và `accounts` khi cần đối chiếu dữ liệu ngân hàng với dự báo. Không trả mã tài khoản hay từng giao dịch. |
| `productChange` | True nếu thay đổi của sản phẩm yêu cầu RM rà soát điều khoản. |
| `autoReview` | Kết quả kiểm tra nền tùy chọn dành riêng cho RM. |

**Kiểm tra biến động.** Đọc `signal.autoReview.status` từ hồ sơ hoặc danh mục. Các trạng thái gồm `pending` (đang chờ), `ready` (đã kiểm tra), `budget` (hết lượt), `unavailable` (chưa có kết quả đủ căn cứ). Nếu thiếu trường này, sự kiện không có nhận định tự động. Lỗi AI không đổi mã HTTP của giao dịch lưu thành công. Khi đang chờ, đọc lại hồ sơ hoặc danh mục vì hoàn thành nhận định không tăng `rev` hay bộ đếm `/api/updates`.

Chỉ `ready` có `previousFirst` (tuần hoặc null), `timing` (pre_existing, earlier, later, same_start, buffer_only hoặc closed), `effect` (lower, higher hoặc unchanged), `questions.vi`, `questions.en` và `trial`. Phép thử trả về `tool`, `need` theo đồng, `first` và `negative`. Khi dời hai tuần còn có `amount` theo đồng, `fromWeek` và `toWeek`. Công cụ gồm `shift_entry`, `late_receipt` và `without_buffer`. [Hạn mức và điều kiện](README.vi.md#radar-check) độc lập với chat. Giao diện không tự gửi các trường này hay chọn hàm.

**Ví dụ · SME1091 phát sinh khoản chi ở tuần 4**

Gửi `POST /api/adjust` với `id` và `rev` hiện hành, `kind="expense"`, `week=4` và `amount=300`. Yêu cầu dùng **triệu đồng**. Trích đoạn phản hồi sau dùng **đồng**.

```json
{
  "pendingAnalysis": true,
  "signal": {
    "kind": "expense",
    "entryKind": "expense",
    "week": 4,
    "amount": 300000000,
    "previousNeed": 4035000000,
    "need": 4335000000,
    "delta": 300000000,
    "first": 3,
    "negative": 8
  }
}
```

Thay đổi làm mất hiệu lực kết quả phân tích, bản nháp và tư vấn đã duyệt hoặc đã gửi. Để hoàn tác, gửi `POST /api/adjust` với `id`, `rev` mới nhất và `kind="undo"`. Hoàn tác chỉ khôi phục số liệu. Phiên bản cũ hoặc không còn điều chỉnh để hoàn tác trả về 409.

**Thông báo theo tài khoản.** `GET /api/updates` mặc định giữ bảng phiên bản. Khi thêm `notify=true`, kết quả có dạng rút gọn `{"versions":{"SME1091":2},"unread":["SME1091"]}`. Cả hai trường đều giới hạn theo nhóm, quyền và sự đồng ý. `POST /api/ack` chỉ đánh dấu đã xem cho tài khoản RM đang dùng, giữ nguyên phiên bản tài chính, giả định và chat. Gửi lại yêu cầu đã xem hoặc dùng phiên bản cũ trả về 409.

**Sau phân tích.** RM vừa phân tích thấy mốc tính mới và còn có thể hỏi tiếp từ `radarContext` của hồ sơ đang mở. RM khác vẫn thấy biến động chưa đọc trong `signal`. Biến động tiếp theo thay ngữ cảnh cũ. Khi khách rút đồng ý, ngữ cảnh được xóa. Phía SME không nhận hai trường này.

### 3. Ghi nhận hoặc rút đồng ý

Khách đồng ý hoặc rút đồng ý cho việc dùng dữ liệu và tra CIC giả lập.

**Request**

| Method | URL |
|---|---|
| POST | `/api/consent` |

| Loại | Tham số | Kiểu | Bắt buộc | Mô tả |
|---|---|---|---|---|
| Body | id | string | Có | Mã hồ sơ của khách. |
| Body | rev | integer ≥ 1 | Có | Phiên bản hiện tại. |
| Body | give | boolean | Có | `true` để đồng ý, `false` để rút. |

**Response**

| Status | Response |
|---|---|
| 200 | Trạng thái hồ sơ mới. Khi rút, phân tích, bản nháp, bản đã gửi và phiếu bị xóa. |
| 403 | Người gọi không phải chủ hồ sơ. |
| 409 | Trạng thái đồng ý không đổi, hoặc `rev` cũ. |
| 422 | Khách mới (`SME0000`) phải đồng ý ở màn hình phỏng vấn. |

### 4. Trò chuyện lập phiếu

Chức năng 1. Khách kể bằng lời; Agent hỏi tiếp, tính thử và lập phiếu. RM chỉ dùng hai hành động `follow` và `review`.

**Request**

| Method | URL |
|---|---|
| POST | `/api/v6/interview` |

| Loại | Tham số | Kiểu | Bắt buộc | Mô tả |
|---|---|---|---|---|
| Body | id, rev | string, integer | Có | Hồ sơ và phiên bản. |
| Body | action | string | Có | Khách: `start`, `answer`, `stop`, `submit`, `edit`, `reset`, `resume`, `quick`, `statement`. RM: `follow`, `review`. |
| Body | text | string (≤ 450) | Không | Lời khách, dùng với `answer`. |
| Body | live | boolean | Không | Phải là `true` khi `answer`; ứng dụng không có chế độ trả lời theo kịch bản. |
| Body | checked | boolean | Không | Khách xác nhận khi `start` và `submit`. |
| Body | topic | string (≤ 32) | Không | Mục RM hỏi thêm khi `follow`. |
| Body | reason | object | Không | Lý do RM hỏi thêm, chỉ dùng với `follow`. |
| Body | receipt | string | Không | Biên nhận từ mục 5, dùng với `statement`. |

**Response**

| Status | Response |
|---|---|
| 200 | Trạng thái hồ sơ, trong đó `intake` là phiếu đang lập. |
| 403 | Sai vai trò cho hành động. |
| 404 | Chưa có tài khoản phỏng vấn cho hồ sơ. |
| 409 | Chưa mở lượt trả lời, hoặc trạng thái cuộc trao đổi đã đổi. |
| 422 | Thiếu `live`, sai định dạng, hoặc `reason` dùng ngoài `follow`. |
| 503 | Dịch vụ AI lỗi, hết lượt hoặc chưa cấu hình. Lượt chưa được lưu; khách gửi lại được. |

Ví dụ 200 sau `start` (SME1339, rút gọn):

```json
{
  "id": "SME1339", "rev": 2, "consent": true, "name": "Dịch vụ Bình Minh", "house": true, "scope": "chi_vpbank",
  "intake": {
    "status": "active", "locked": true, "facts": {}, "canContinue": true,
    "missing": ["Mục đích sử dụng vốn", "Phải thanh toán", "Ngày cần tiền", "Tiền sẵn có", "Số tiền muốn vay",
                "Khoản thu dự kiến", "Ngày dự kiến thu", "Căn cứ khoản thu", "Nợ phải trả hằng tháng"],
    "attention": [],
    "identity": { "kind": "Hộ kinh doanh", "industry": "Dịch vụ B2B" }
  }
}
```

Ví dụ 503:

```json
{ "detail": "Trợ lý đang tạm ngừng phục vụ. Chưa lưu lượt này. Bạn có thể gửi lại." }
```

| Trường của `intake` | Kiểu | Bắt buộc | Mô tả |
|---|---|---|---|
| status | string | Có | `idle`, `active`, `stopped`, `ready`, `submitted`, `reviewed`. |
| locked | boolean | Có | `true` khi RM chưa rà soát, dữ liệu tài chính còn khóa. |
| facts | object | Có | Dữ kiện đã ghi, mỗi mục kèm nguồn (tự khai, dữ liệu có sẵn, chứng từ). |
| missing | array of string | Không | Mục chính còn thiếu. |
| attention | array | Không | Cờ cần xác minh, ví dụ doanh thu lệch quá 10%. |
| readiness | object | Không | Còn thiếu, cần xác minh, tạm dừng hay có thể gửi. |

Lời khai được che tên và số tiền trước khi gửi mô hình. Mục chưa biết không bị ghi thành 0.

### 5. Đọc trước sao kê

Khách tải sao kê để xem bản tổng hợp trước khi chia sẻ. Bản tổng hợp chỉ được ghi vào hồ sơ khi khách xác nhận bằng `statement` ở mục 4 trong 5 phút.

**Request**

| Method | URL |
|---|---|
| POST | `/api/interview/statement` |

| Loại | Tham số | Kiểu | Bắt buộc | Mô tả |
|---|---|---|---|---|
| Header | X-Case-Id | string | Có | Mã hồ sơ. |
| Header | X-Case-Rev | integer | Có | Phiên bản hiện tại. |
| Header | X-Statement-Type | string | Có | `csv`, `xlsx` hoặc `pdf` (PDF có lớp chữ). |
| Header | X-Preview-Consent | string | Có | Bằng `1`. |
| Body | (tệp) | bytes | Có | Nội dung tệp, tối đa 2 MB. |

**Response**

| Status | Response |
|---|---|
| 200 | `{ "summary": {...}, "receipt": "<chuỗi ký>" }` |
| 409 | `rev` cũ. |
| 413 | Tệp vượt 2 MB. |
| 422 | Thiếu xác nhận, sai loại tệp hoặc bộ đọc không hoàn tất. |
| 429 | Bộ đọc đang bận. |

### 6. Phân tích từng bước

Chức năng 2. RM chạy năm bước; mỗi bước trả `ticket` dùng cho bước sau.

**Request**

| Method | URL |
|---|---|
| POST | `/api/analysis/step` |

| Loại | Tham số | Kiểu | Bắt buộc | Mô tả |
|---|---|---|---|---|
| Body | id, rev | string, integer | Có | Hồ sơ và phiên bản. |
| Body | step | integer 1–5 | Có | 1 dòng tiền 26 tuần · 2 sàng lọc sản phẩm · 3 tổ hợp vay và không vay · 4 phép thử tình huống xấu · 5 lưu kết quả. |
| Body | ticket | string (32 ký tự hex) | Không | Bắt buộc từ bước 2. |
| Body | live | boolean | Không | Cho phép Agent chọn phép thử ở bước 4. |
| Body | limits | object | Không | `early` thu sớm tối đa (triệu, mặc định 2000), `discount` chiết khấu (phần vạn, mặc định 100), `owner` vốn chủ (triệu, mặc định 0), `defer` giãn chi (ngày, mặc định 30). |

**Response**

| Status | Response |
|---|---|
| 200 | `{ step, ms, ticket, data }`. Bước 5 có thêm `current` là trạng thái hồ sơ. |
| 403 | Người gọi không phải RM. |
| 409 | `rev` cũ, ticket hết hiệu lực, phiếu chưa được rà soát, hoặc khách mới chưa có dữ liệu nền. |
| 429 | Quá nhiều lượt phân tích cùng lúc. |

Ví dụ 200, bước 2 trên SME0009 (rút gọn):

```json
{
  "step": 2, "ms": 1.1, "ticket": "67fac1eb6a861d2b0b95e1e2f152e958",
  "data": {
    "need": 5306000000, "loss": false, "grossMargin": 0.2282, "opexRatio": 0.148,
    "comparison": "P-VPB-REV chênh 37.418.202 đ so với P-MB-WC. Cần giảm tổng chi phí nhiều hơn mức chênh để rẻ hơn, nếu các điều kiện còn lại giữ nguyên.",
    "products": [
      { "code": "P-MB-WC", "bank": "MB", "ok": true, "fit": true, "issues": [], "cost": 238232132, "cap": 6064000000, "days": 130 },
      { "code": "P-VPB-REV", "bank": "VPBank", "ok": true, "fit": true, "issues": [], "cost": 275650334, "cap": 8000000000, "days": 132 }
    ]
  }
}
```

Trạng thái hồ sơ sau bước 5 có thêm các trường dự báo:

| Trường | Kiểu | Mô tả |
|---|---|---|
| cash | array of integer (26) | Số dư cuối mỗi tuần, đồng. |
| first, negative, low, back | integer hoặc null | Tuần âm đầu tiên, số tuần âm, tuần thấp nhất, tuần hồi phục. |
| minimum, deficit | integer | Số dư thấp nhất và mức thiếu thực tế. |
| buffer, need | integer | Mức dự phòng và vốn cần chuẩn bị (làm tròn lên triệu). |
| products | array | Sản phẩm trong phạm vi, `ok` là qua 10 điều kiện, `issues` là lý do loại. |
| best, vp | object | Phương án đứng đầu và phương án VPBank đối chiếu. |
| decision | string | Kết luận sơ bộ, ví dụ “Chưa chốt vay…”. |
| loss | boolean | Cảnh báo vay để bù lỗ. |

### 7. Thử kịch bản

Dự báo lại theo một giả định, không ghi đè dự báo gốc.

**Request**

| Method | URL |
|---|---|
| POST | `/api/scenario` |

| Loại | Tham số | Kiểu | Bắt buộc | Mô tả |
|---|---|---|---|---|
| Body | id, rev | string, integer | Có | Hồ sơ và phiên bản. |
| Body | kind | string | Có | `extend` giãn khoản chi (ngày, 1–90) · `delay` khoản thu về trễ (tuần, 1–26) · `short` chỉ thu được (%, 0–100) · `owner` vốn chủ bổ sung (triệu). |
| Body | value | integer 0–100000 | Có | Giá trị theo `kind`. |

**Response**

| Status | Response |
|---|---|
| 200 | `{ cash, first, low, minimum, back, negative, deficit, need, description }` |
| 403 | Người gọi không phải RM. |
| 409 | `rev` cũ. |
| 422 | Giá trị ngoài miền hoặc chưa có khoản phù hợp để mô phỏng. |

Ví dụ 200, SME0009 giãn chi 30 ngày (rút gọn): `{"first": 8, "negative": 13, "minimum": -4460055000, "need": 4806000000, "description": "Giãn 5.779.504.000 đ thêm 30 ngày, giả định không phí."}`

### 8. Khả năng trả nợ theo ngày

Kiểm tra tiền có trước lúc chi, lịch vay 1–6 kỳ, nợ cũ và chi gia đình.

**Request**

| Method | URL |
|---|---|
| POST | `/api/capacity` |

| Loại | Tham số | Kiểu | Bắt buộc | Mô tả |
|---|---|---|---|---|
| Body | id, rev | string, integer | Có | Hồ sơ và phiên bản. |
| Body | terms | object | Không | Bỏ trống để đọc giả định đã lưu. Gồm `amount`, `product`, `draw`, `repay` (YYYY-MM-DD), `periods` 1–6, `owner`, `old` (nợ cũ: `day`, `principal`, `interest`, `included`), `household`, `delay`, `shock`… |
| Body | save | boolean | Không | Lưu giả định nội bộ, nhận `rev` mới. Không tự đưa vào bản tư vấn. |
| Body | intakeOnly | boolean | Không | Chỉ xem thông tin phỏng vấn. |

**Response**

| Status | Response |
|---|---|
| 200 | Kết quả theo ngày chi; `locked: true` khi chưa có dữ liệu nền. |
| 403 | Người gọi không phải RM, hoặc chưa có đồng ý. |
| 409 | `rev` cũ, gửi `terms` khi đang khóa, chưa có phương án để lưu, hoặc đang có bản nháp. |
| 422 | Dữ liệu sai định dạng hoặc `save` mà chưa chạy mô phỏng. |

Ví dụ 200, SME1333 (rút gọn): `{"locked": false, "due": "2026-12-05", "open": 42156000, "critical": 437196000, "need": 362000000, "buffer": 30000000, "deficit": 331675000}`

### 9. Hỏi trợ lý RM

RM hỏi bằng câu tự nhiên trên hồ sơ đang mở. Agent chọn công cụ và lấy số liệu từ kết quả tính.

Nút **Soạn câu hỏi cho AI** mở câu hỏi có thể chỉnh sửa. Chỉ khi RM bấm gửi, giao diện mới gọi `/api/desk`. Máy chủ kiểm tra hồ sơ đang mở và `rev`, sau đó cung cấp số liệu [Radar](#radar) hiện có cho công cụ liên quan. Thân yêu cầu không nhận `signal` hay số liệu so sánh do trình duyệt tự tính. Khi chưa có phân tích hiện hành cho RM, hệ thống có thể lưu kết quả phân tích mới sau khi trả lời thành công câu hỏi tài chính.

**Request**

| Method | URL |
|---|---|
| POST | `/api/desk` |

| Loại | Tham số | Kiểu | Bắt buộc | Mô tả |
|---|---|---|---|---|
| Body | id, rev | string, integer | Có | Hồ sơ và phiên bản. |
| Body | question | string (1–450) | Có | Câu hỏi. |
| Body | live | boolean | Có | Phải là `true`. |
| Body | deep | boolean | Không | Cho phép thêm phép thử độc lập. |
| Body | reset | boolean | Không | Bắt đầu ngữ cảnh mới. |

**Response**

| Status | Response |
|---|---|
| 200 | Luồng `application/x-ndjson`, mỗi dòng là một sự kiện: công cụ đang chạy, kết quả, câu trả lời kèm `facts` và nguồn. Lỗi trong luồng có dạng `{"kind": "error", "status": 503, "text": "..."}`. |
| 403 | Người gọi không phải RM. |
| 409 | `rev` cũ hoặc phiếu chưa được rà soát. |
| 422 | Thiếu `live` hoặc câu hỏi sai định dạng. |

Cả RM và khách có thể gọi `POST /api/v6/chat` với `id`, `rev`, `question`, `live=true`. Phản hồi JSON trả một lần. Khách chỉ đọc số liệu của mình. RM truy vấn hồ sơ trong phạm vi được cấp. Chat tài chính của RM dùng `/api/desk` để nhận từng sự kiện.

**Kiểm tra trước dự báo**. Với quyền RM và hồ sơ đã liên kết, có đồng ý, `GET /api/current` có `profileCheck` gồm loại chứng từ thiếu, trạng thái phiếu và bước được phép. Khi dự báo bị khóa, RM gửi `POST /api/v6/chat` với `id, rev, question, live=true, profileOnly=true`. Kết quả gồm `rev` và `checks` (một hoặc hai mã). Khách không được gọi chế độ này (403). Dữ liệu cũ trả 409, yêu cầu sai trả 422, AI không khả dụng hoặc kết quả không đạt trả 503. `POST /api/documents` cho phép yêu cầu, nhận và đối chiếu mẫu theo vai trò trước khi dự báo. Không thay thế việc gửi và rà soát phiếu.

Chỉ RM toàn quyền nhận `newCustomer` gồm `id` và `phase` trong `/api/me`, kết quả đăng nhập và `/api/updates?notify=true`. Phiếu chưa liên kết tách khỏi tập doanh nghiệp và CSV.

### 10. Tạo bản nháp tư vấn

Soạn bản tư vấn từ kết quả phân tích còn hiệu lực. Bản nháp không được gửi cho khách.

**Request**

| Method | URL |
|---|---|
| POST | `/api/draft` |

| Loại | Tham số | Kiểu | Bắt buộc | Mô tả |
|---|---|---|---|---|
| Body | id, rev | string, integer | Có | Hồ sơ và phiên bản. |
| Body | mix | boolean | Không | Dùng tổ hợp vay và không vay thay cho khoản vay đơn. |
| Body | early | object | Không | Thu sớm: `amount` (triệu), `discount` (phần vạn), `upfront`. |

**Response**

| Status | Response |
|---|---|
| 200 | Trạng thái hồ sơ, `draft.status` bằng `pending`. |
| 403 | Người gọi không phải RM. |
| 409 | Chưa rà soát phiếu, còn câu hỏi chưa xử lý, chưa chạy phân tích, hoặc mô phỏng khác điều khoản khách đã xác nhận. |

| Trường của `draft` | Kiểu | Mô tả |
|---|---|---|
| text | string | Nội dung tư vấn, ghi rõ là tư vấn sơ bộ, không phải quyết định tín dụng. |
| hash | string | Mã băm nội dung, dùng để chặn sửa sau khi duyệt. |
| status | string | `pending`, `approved`, `rejected`, `sent`. |
| mode | string | `GPT` hoặc `LOCAL`. |
| reviewer, approved | string | Người duyệt và thời điểm, có sau khi duyệt. |

### 11. Duyệt và gửi tư vấn

Điểm con người quyết định. Chỉ RM đã duyệt mới gửi được đúng bản đã duyệt.

**Request**

| Method | URL |
|---|---|
| POST | `/api/decision` |

| Loại | Tham số | Kiểu | Bắt buộc | Mô tả |
|---|---|---|---|---|
| Body | id, rev | string, integer | Có | Hồ sơ và phiên bản. |
| Body | action | string | Có | `approve`, `reject` hoặc `send`. |
| Body | checked | boolean | Không | Bắt buộc `true` khi `approve`: RM xác nhận đã kiểm tra. |

**Response**

| Status | Response |
|---|---|
| 200 | Trạng thái hồ sơ. Sau `send` có `sent: { text, when, hash }` và khách nhìn thấy nội dung. |
| 403 | Người gọi không phải RM. |
| 409 | Gửi khi chưa duyệt, người gửi khác người duyệt, bản nháp hoặc phiếu đã đổi, còn phản hồi cần kiểm tra. |

Ví dụ 409:

```json
{ "detail": "Cần kiểm tra và duyệt đúng phiên bản trước khi gửi." }
```

### 12. Các endpoint khác

| Method | URL | Ai gọi | Đầu vào | Đầu ra |
|---|---|---|---|---|
| GET | `/` | Mọi người | — | Giao diện web. |
| GET | `/api/status` | Mọi người | — | `{ app, ready, version, appVersion }` |
| POST | `/api/logout` | Đã đăng nhập | — | `{ ok: true }`, xóa cookie. |
| GET | `/api/me` | Đã đăng nhập | — | Như mục 1. |
| GET | `/api/current` | Đã đăng nhập | — | Trạng thái hồ sơ đang mở, như mục 2. |
| GET | `/api/portfolio` | RM | `group` = `all` hoặc `demo` | Hồ sơ đã đồng ý trong phạm vi, gồm `id, name, cat, need, first, negative, rev, phase, waiting, alert` và [signal](#radar) nếu có. |
| GET | `/api/updates` | RM | `group`, `notify` | Mặc định trả bảng phiên bản. Khi `notify=true`, trả phiên bản và mã hồ sơ chưa đọc. |
| GET | `/api/export.csv` | RM | `group` | CSV đã che: mã, nhóm, tuần âm, số tuần âm, nhu cầu. |
| GET | `/api/history` | RM | — | Nhật ký: người, thời điểm, sự kiện, mã băm. |
| POST | `/api/interview/brief` | RM | `id, rev, live` | Nhận định AI về phiếu đã gửi. |
| POST | `/api/interview/report` | RM | `id, rev, version, printing` | Bản tổng hợp phiếu theo phiên bản. |
| POST | `/api/documents` | RM (`request`, `verify`), khách (`submit`) | `id, rev, code, action` | Chứng từ: thiếu → đã yêu cầu → đã nhận → đã kiểm tra. |
| POST | `/api/review` | RM | `id, rev, live, limits` | Phân tích đầy đủ trong một lần gọi. |
| GET | `/api/analysis/history` | RM | — | Các bản phân tích đã lưu. |
| POST | `/api/analysis/restore` | RM | `id, rev` | Mở lại bản phân tích đã lưu. |
| POST | `/api/analysis/cancel` | RM | `id, rev` | Dừng lượt phân tích. |
| POST | `/api/early` | RM | `id, rev, early` | Chi phí và tác động của thu sớm. |
| POST | `/api/adjust` | RM | `id, rev, kind` (`income`, `expense`, `undo`). Với khoản thu hoặc chi, gửi thêm `week` 1–26 và `amount` 1–100.000 triệu đồng. | Trạng thái hồ sơ kèm [ước tính mới](#radar). |
| POST | `/api/ack` | RM | `id, rev` | Đánh dấu đã xem cảnh báo biến động. |
| POST | `/api/exchange` | RM, khách | `id, rev, action` (`ask`, `reply`, `attach`, `accept`, `return`, `cancel`), `topic` (`source`, `early`, `defer`, `owner`, `cut`) | Hỏi khách xác nhận giả định và nhận phản hồi. |
| POST | `/api/v6/chat` | Cả hai | `id, rev, question, live=true` | Câu trả lời chỉ đọc, công cụ đã dùng, nguồn. |
| POST | `/api/forward` | Khách | `id, rev` | Cần `transfer` đã có trong phiên, nếu thiếu trả 403. Chat v6 không tạo `transfer`. Khách gửi phiếu qua `/api/v6/interview` với `action=submit` và `checked=true`. |

## Quy ước

- **Client:** giao diện web trong thư mục `static/`, gọi API trên cùng máy chủ `http://127.0.0.1:8719`.
- **Xác thực:** cookie `vk` từ mục 1. Mọi yêu cầu không phải GET phải có header `X-Von-Kip: 1` và cùng nguồn (Origin), nếu không trả 403.
- **Vai trò:** `rm` (phạm vi toàn thị trường hoặc chỉ VPBank) và `sme` (chỉ hồ sơ của mình). Gọi sai vai trò trả 403.
- **Phiên bản:** mọi thao tác ghi gửi `id` và `rev` hiện tại. Lệch `rev` trả 409; đọc lại bằng `GET /api/current` rồi gửi lại.
- Mỗi yêu cầu chỉ nhận một trong các phản hồi đã liệt kê ở mục “Response”.
- Dữ liệu vào và ra là JSON UTF-8, trừ `/api/export.csv` (CSV), `/api/desk` (NDJSON) và thân tệp của `/api/interview/statement`.
- Cột “Bắt buộc” cho biết tham số nào phải gửi. Trường không khai báo bị từ chối (422).
- Tên trường dùng `camelCase` như trong code. Tiền là số nguyên đồng; một số tham số ghi rõ đơn vị triệu đồng hoặc phần vạn. Ngày theo dạng YYYY-MM-DD; thời điểm theo ISO 8601 UTC. Tuần đánh số từ 1 đến 26, tuần 1 là 03–09/12/2026.
- **Lỗi** có dạng `{ "detail": "<thông báo tiếng Việt>" }`, `Content-Type: application/json`. Ứng dụng chưa dùng định dạng Problem Details (RFC 9457).
- Khóa OpenAI chỉ ở máy chủ. Câu trả lời của mô hình phải đúng lược đồ JSON; sai lược đồ thì bị bỏ và trả 503, không thay bằng văn bản mẫu.

## Mã trạng thái

| Mã | Mô tả |
|---|---|
| 200 | Thành công. |
| 401 | Sai thông tin đăng nhập hoặc phiên hết hạn. |
| 403 | Thiếu header `X-Von-Kip`, khác nguồn, sai vai trò, chưa có đồng ý (`CONSENT_REQUIRED`), hoặc chuyển trạng thái không hợp lệ. |
| 404 | Không tìm thấy hồ sơ hoặc tài nguyên, kể cả hồ sơ ngoài phạm vi của người gọi. |
| 409 | Xung đột trạng thái: `rev` cũ, đã đổi hồ sơ, phiếu chưa rà soát, gửi khi chưa duyệt, bản nháp đã đổi. |
| 413 | Tệp vượt 2 MB. |
| 422 | Dữ liệu sai định dạng, có trường lạ hoặc ngoài miền cho phép. |
| 429 | Quá nhiều yêu cầu: đăng nhập, bộ đọc sao kê hoặc lượt phân tích. |
| 500 | Lỗi máy chủ không lường trước. |
| 503 | Nguồn dữ liệu đang thay đổi, hoặc dịch vụ AI lỗi, hết lượt hay chưa cấu hình. |
