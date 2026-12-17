# API De Fuste

Máy chủ mặc định tại `http://127.0.0.1:8719`. Bản khai máy đọc được ở [openapi.json](openapi.json). Tất cả đường dẫn dưới đây bắt đầu bằng `/api/`. Gửi JSON cho POST, kèm header `X-Von-Kip: 1`. Nếu có Origin thì máy chủ kiểm tra cùng host. Dùng cookie phiên `vk` nhận khi đăng nhập. Giao diện trình duyệt quản lý cookie tự động.

| Phương thức và đường dẫn | Dữ liệu vào | Dữ liệu trả về |
|---|---|---|
| GET status | Công khai | app, ready, version của prompt và appVersion của ứng dụng |
| POST interview | Hồ sơ đang mở, id, rev, action và trường theo thao tác | Trạng thái mới kèm intake, có thêm nhận định nếu là RM |
| POST analysis/step | RM, id, rev, step, live, ticket, limits ở bước đầu tùy chọn | step, ms, data, ticket và current khi hoàn tất |
| POST analysis/cancel | RM, id và rev của phiên đang chạy | ok, hủy dữ liệu tạm của lượt phân tích |
| POST login | login, secret | login, role, active, usage và cookie HttpOnly |
| GET me, POST logout | Phiên hiện tại | Vai trò và trạng thái sử dụng hoặc ok |
| GET portfolio, GET export.csv | RM, query `group=demo` hoặc `group=all` | Chỉ đọc dự báo đã lưu còn hiệu lực. Hồ sơ chưa phân tích có `cat=pending`, `need=null` và `cash=[]`. |
| POST open, GET current | Mã id cho open | RM mở hồ sơ có quyền nhận đầu vào và `pendingAnalysis=true`. Lấy `current` không tự chạy. RM chỉ thấy dự báo và phương án sau khi chạy hoặc chủ động mở bản còn hiệu lực trong phiên này. |
| GET analysis/history | RM | Tối đa 8 bản chỉ số trong `reviews` của hồ sơ đang chọn |
| POST analysis/restore | RM, V | Đọc bản chi tiết gần nhất nếu còn hiệu lực. Trả 409 nếu chỉ còn chỉ số lịch sử. |
| POST interview/report | RM, hồ sơ đang mở, id, rev và version | Chi tiết một bản tổng hợp nội bộ. Có thể yêu cầu in. |
| GET history | RM | Tối đa 60 sự kiện gần nhất của hồ sơ hiện tại |
| POST consent | V và give dạng boolean, chỉ SME | Trạng thái sau thay đổi |
| POST exchange | V, topic, action, reply và cờ kiểm tra tùy thao tác | Trạng thái mới kèm trao đổi trong cổng và danh sách chứng từ ưu tiên. Chỉ RM thấy phân tích. |
| POST documents | V, code, action theo vai trò | Trạng thái mới sau request, submit hoặc verify |
| POST scenario | V, kind, value, chỉ RM | Dự báo 26 tuần mới và description. delay từ 1–26 tuần, short từ 0–100%, extend từ 1–90 ngày, owner từ 0–100.000 triệu. |
| POST early | V và early, chỉ RM | cut, net, gross, cap, cost, total, minimum, draw, repay, ok, bufferOK |
| GET updates | RM | Mã và phiên bản các hồ sơ đã đồng ý trong phạm vi |
| POST adjust | V và kind là income hoặc expense, week 1–26, amount 1–100.000 triệu đồng. kind bằng undo để hoàn tác lần cuối. Chỉ RM | Tăng phiên bản và phát cảnh báo. Hủy hiệu lực phân tích, chờ lượt mới. Gỡ bản nháp và tư vấn đã gửi đang hiển thị. |
| POST ack | V, chỉ RM | Đánh dấu đã xem biến động, không duyệt tư vấn |
| POST review | V, live mặc định false, limits tùy chọn, chỉ RM | Trạng thái có run, board gồm best, baseline, curve, ranked, risks, joint nếu áp dụng, số lượng và lý do loại. Phản hồi GPT hợp lệ có thêm sequence và critique. |
| POST chat | V, question từ 1–450 ký tự, live mặc định false | text, mode, tool, evidence, bảng nếu có, transfer nếu cần RM |
| POST forward | V, SME có giả định đang chờ | Trạng thái mới kèm request |
| POST draft | V, tùy chọn early hoặc mix=true theo tổ hợp đã phân tích, chỉ RM | Bản nháp chứa text, hash, status, created |
| POST decision | V, action là approve, reject hoặc send. approve cần checked bằng true | Trạng thái mới, chỉ RM đã duyệt bản đó mới có thể gửi |

V gồm `id` dạng SME và bốn chữ số, `rev` là phiên bản do GET current trả về. Sau thay đổi lấy lại phiên bản mới. Máy chủ đối chiếu vai trò, hồ sơ đang mở, quyền đồng ý và phiên bản trước khi ghi. Tiền trả về tính bằng đồng. Đối tượng `early` nhận `amount` theo triệu đồng, `discount` theo điểm cơ bản từ 0–300, `upfront` biểu thị thu phí trước.

Ví dụ POST chat sau khi mở hồ sơ, thay rev bằng phiên bản hiện tại

```json
{"id":"SME1091","rev":1,"question":"Vì sao tuần 4 thiếu tiền?","live":false}
```

Kết quả có `mode=LOCAL`, `tool=week`, bảng đầu tuần, tiền vào, tiền ra, cuối tuần và nguồn weekly_cashflow_forecast. Dòng cuối tương ứng âm 3.157.704.000 đồng.

Trong phản hồi RM, mỗi phần tử của products có reserve khi tính được số dư giả định chỉ dùng khoản vay đủ mức và kỳ hạn. minimum là đáy sau vay, week là tuần đáy và gap là phần thiếu so với đệm. Trường này bằng null khi chưa thể đánh giá. fit chỉ phản ánh bước lọc và khả năng đáp ứng số tiền, thời hạn. RM cần đọc thêm reserve và nguồn trả.

## Tính lại tổ hợp

POST review chấp nhận các trần giả định trong limits. owner và early theo triệu đồng từ 0 đến 100.000, defer từ 0 đến 90 ngày, discount từ 0 đến 300 điểm cơ bản. Khi bỏ cả trường limits, máy chủ dùng giả định của lần phân tích gần nhất, nếu có. Mẫu chạy không tốn lượt GPT sau khi thay rev bằng phiên bản đang mở

~~~json
{"id":"SME1091","rev":1,"live":false,"limits":{"early":2000,"discount":100,"owner":0,"defer":30}}
~~~

Trên dữ liệu ban đầu, bộ tính thử 50 tổ hợp, 10 tổ hợp giữ đủ đệm. Chi phí thấp nhất là 57.409.342 đ. Khi gọi POST chat về “tổ hợp” từ vai RM, máy chủ chỉ dùng tổ hợp của kết quả RM đang xem. GET updates phục vụ việc làm mới danh mục tự động. Khi nguồn SQLite thay đổi, máy chủ so dấu vân tay từng hồ sơ và đánh dấu bản cũ hết hiệu lực. HTTP 503 tạm dừng các thao tác dùng dữ liệu khi không đọc được nguồn hợp lệ.

## Xử lý lỗi

HTTP 401 khi sai tài khoản hoặc hết phiên, 403 khi sai vai trò, sai nguồn hay thiếu đồng ý, 404 khi hồ sơ không thuộc phạm vi, 409 khi đổi hồ sơ, sai phiên bản hoặc thiếu bước duyệt, 422 khi đầu vào không hợp lệ và 429 khi đăng nhập sai quá nhiều lần. Phản hồi lỗi dùng trường `detail`. Lỗi GPT có thể trả HTTP 200 với `mode` báo NO_KEY, LIMIT, FORMAT, UNAVAILABLE hoặc HTTP kèm mã lỗi. Khi đó nội dung do bộ tính nội bộ tạo. GUARD báo câu hỏi bị chặn trước khi gọi mô hình.

## Chat theo ngữ cảnh · vk-chat-2.0

POST chat dùng cookie, id và rev như các thao tác khác. Cùng phiên, hồ sơ và phiên bản cho phép giữ thông số lượt trước. Mở lại hồ sơ hoặc đổi phiên bản sẽ xóa ngữ cảnh này. Một số trường chỉ có nếu tác vụ tương ứng chạy thành công.

| Trường trả về | Ý nghĩa |
|---|---|
| text, table, grid | Kết luận và số liệu từ máy chủ. grid chứa columns và rows để so sánh các kịch bản. |
| analysis | Các cặp body và basis cho RM. Nhận xét từ GPT đi cùng dữ kiện hỗ trợ. |
| verification, experiment | Câu hỏi cần xác minh với khách và kết quả phép thử bổ sung nếu có. |
| important, evidence | Chênh lệch, ngưỡng cần lưu ý và nguồn số liệu. |
| simulation | Thông số để RM mở lại mô phỏng thu sớm. Thao tác mở không tạo bản nháp. |
| transfer, followups | Giả định SME có thể chủ động chuyển cho RM và các câu hỏi gợi ý. |
| mode, model, version | Phân biệt kết quả GPT, cục bộ, kiểm soát nội dung hoặc lỗi dịch vụ. |

Bộ tính thực hiện mô phỏng kết hợp thu trễ và thu một phần trong chat của RM. Endpoint scenario tiếp tục dùng từng giả định độc lập. Mỗi câu hỏi đủ điều kiện có nhiều nhất một lượt gọi API.

## Từ phân tích đến cổng khách hàng

Đăng nhập bằng POST login, giữ cookie phiên và mở SME1091 bằng POST open. Ví dụ sau giả định hồ sơ mới có rev bằng 1. Trong phiên thực, dùng rev từ lần trả về gần nhất và cùng id. Giữ nguyên mã người duyệt đến khi gửi.

| Thao tác RM | Trường bổ sung ngoài id và rev | Kết quả |
|---|---|---|
| POST review | live=false | run.board.best.total bằng 57409342 trên dữ liệu gốc |
| POST draft | mix=true | draft.status bằng pending, có hash và text, cổng SME chưa nhận |
| POST decision | action=approve, checked=true | draft.status bằng approved, lưu reviewer |
| POST decision | action=send | draft.status bằng sent, sent.hash trùng draft.hash |
| POST adjust | kind=expense, week=4, amount=500 | need bằng 4535000000, run.auto=true, draft và sent trở về null |

Nếu phiên bản đã thay đổi, máy chủ có thể trả HTTP 409 với nội dung sau. Tải lại GET current và kiểm tra số liệu trước khi tiếp tục, không tự gửi lại lệnh duyệt.

~~~json
{"detail":"Hồ sơ đã thay đổi. Hãy tải lại trước khi tiếp tục."}
~~~

Đường dẫn history trả các sự kiện thuộc hồ sơ đang mở. Cổng khách hàng không được truy cập history, portfolio, updates, export.csv, review, adjust, ack, draft, decision, early hoặc scenario.

## Trao đổi hồ sơ

Sau lần phân tích đầu tiên, `POST /api/exchange` nhận `id` và `rev` cùng `topic` thuộc source, early, owner, defer, cut. Mỗi hồ sơ chỉ mở một câu hỏi cùng lúc. Trường `exchange` trong phản hồi gồm topics, active, thread, priorities, enabled. Chỉ RM nhận thêm assessment, limits và locked. Chủ đề chỉ được dùng khi có trong topics của hồ sơ. Cổng trao đổi được bật cho bốn hồ sơ có tài khoản SME mẫu.

| Người dùng | action | Điều kiện |
|---|---|---|
| RM | ask, cancel, return | Mở câu hỏi, đóng yêu cầu hoặc yêu cầu trả lời lại. |
| SME | reply | Gửi các trường cấu trúc. Có thể bắt đầu chủ đề mới khi chưa có câu hỏi. `sample` xác nhận nộp mẫu. |
| SME | attach | Nộp mẫu cho phản hồi còn thiếu. |
| RM | accept | Nếu có chứng từ, cần mẫu đã nộp và `checked=true`. Lưu thông tin đối chiếu. Gọi phân tích riêng để tính lại. |

Trong `reply`, dùng `choice` và đúng các trường tương ứng. invoice hoặc order cần `amount` theo triệu đồng và `date` dạng YYYY-MM-DD. early cần `amount` và `discount` theo điểm cơ bản (100 = 1%). owner cần `amount`, defer cần `days`, cut cần `percent`. Chọn none khi chưa thể xác nhận, không gửi thêm trường. Không chấp nhận nội dung văn bản tùy ý hay tệp thật.

~~~json
{"id":"SME0009","rev":2,"topic":"source","action":"reply","reply":{"choice":"invoice","amount":6000,"date":"2027-04-22"},"sample":true}
~~~

Dùng phiên bản mới từ máy chủ thay cho rev minh họa. Sai vai trò nhận 403, ngoài quyền nhận 404, sai phiên bản hay thiếu mẫu khi kiểm tra nhận 409, sai dữ liệu nhận 422. Mọi thay đổi của trao đổi làm hết hiệu lực tư vấn cũ. Khi còn câu hỏi mở, máy chủ chặn lập nháp, duyệt và gửi. Rút quyền hoặc đổi dự báo sẽ xóa trao đổi của kỳ đó. `POST /api/decision` vẫn là bước riêng bắt buộc trước khi khách nhận tư vấn.

## Phân tích từng bước

Mỗi lần bấm gửi một yêu cầu. Nút **Bắt đầu suy luận** gửi tuần tự năm yêu cầu. Giao diện giữ kết quả mỗi bước khoảng 2 giây để người dùng đọc rồi mới chuyển bước. **Xem nhanh** bỏ khoảng nghỉ mà vẫn chờ phản hồi thật. Thời gian hiển thị này không nằm trong `ms` của máy chủ. **Chạy từng bước** chỉ chạy một bước cho mỗi lần bấm. Khi người dùng bấm **Dừng suy luận** ở bước 1–4, giao diện ngắt yêu cầu đang chờ và gọi `POST analysis/cancel` với `id` và `rev`. Máy chủ loại lượt đang xử lý. Lượt API ngoài đã gửi vẫn có thể tính phí. Bước 5 ghi kết quả nên không cho dừng giữa chừng. Ví dụ yêu cầu đầu tiên trong phiên RM ở đúng hồ sơ và phiên bản hiện tại.

```json
{"id":"SME1091","rev":1,"step":1,"live":false}
```

Dùng đúng `ticket` từ phản hồi gần nhất trong yêu cầu tiếp theo, tăng `step` thêm 1. Giữ nguyên `id`, `rev` và `live`. Chỉ bước 1 nhận `limits` tùy chọn với cùng định dạng như `POST review`. Nếu bật `live`, bước 1 có tối đa một yêu cầu GPT và bước 4 tối đa hai yêu cầu. `POST review` cũng dùng tối đa ba lượt. Phản hồi từng bước có thời gian máy chủ `ms`.

| Bước | Tác vụ và kết quả |
|---|---|
| 1 | Gọi công cụ đã chọn, trả `diagnostic` cùng số dư 26 tuần, mức thiếu, đệm và nhu cầu |
| 2 | Đối chiếu nguồn trả và điều kiện sản phẩm trong phạm vi |
| 3 | Lọc tổ hợp, so chi phí, trả các lý do loại, lãi suất và phí |
| 4 | Trả `data.trials` gồm hai phép thử, nguồn thực hiện, tham số, tác động, thứ tự kiểm tra và nhận xét |
| 5 | Trả `data.boundaryCount` cho số trường hợp ở biên, `riskCount` cho nhóm chuẩn và `current.run.board.stress` cho kết quả mới |

Ở bản 4.9.0, RM có `business.months` và `business.staff` sau khi xem kết quả. `board.risks[].cash` và `board.stress.trials[].cash` chứa 26 số dư tuần. Khi áp dụng được, `board.deferOnly` mô phỏng chỉ giãn chi trên dự báo gốc. `first` là tuần bắt đầu âm, `low` là tuần chạm đáy. Các giá trị bổ sung này có thể thiếu trên bản lưu cũ.

`stress.trials` theo trình tự thời gian. `priority` là chỉ số từ 0 của phép thử nặng hơn. `threshold` thử từng yếu tố độc lập. `worst.cash` gồm 26 số dư cuối tuần theo kịch bản nặng nhất trong miền kiểm tra. `checked` đếm số cặp tuần và tổ hợp điều kiện vốn được tính ở biên. `backup` có thể rỗng. Mọi số tiền tính bằng đồng. `deficit` bù đến 0, `gap` bù đến đệm. Hai đại lượng này không cộng với nhau.

Tham số `week`, `delay`, `collect`, `expense`, `failure` của công cụ do máy chủ kiểm soát. Trình duyệt không gửi số tiền, lịch thay thế hoặc lệnh thực thi. Thiếu `stress` trên bản cũ thì mở lượt mới để tính. Phần kiểm tra này chỉ dành cho RM.

Mã bước gắn với phiên đăng nhập, hồ sơ và phiên bản, chỉ dùng một lần. Một phiên có một lượt đang chạy. Hết hiệu lực sau 15 phút không thao tác. Dừng, đăng xuất, đổi hồ sơ hoặc rút đồng ý sẽ hủy mã. Sai vai trò hoặc mất quyền nhận 403, đổi hồ sơ, sai thứ tự hoặc phiên bản cũ nhận 409. Dữ liệu sai định dạng trả 422. Tối đa 32 lượt tạm, trả 429 nếu đã đầy. Lượt hoàn tất giữ tối đa 8 bản chỉ số trong `reviews` của hồ sơ, chỉ dành cho RM. Rút đồng ý xóa các bản chỉ số. Xem [kiểm thử](tests/test_journey.py).

## Nhóm hồ sơ trong bản 4.1

`GET portfolio`, `GET updates` và `GET export.csv` nhận cùng tham số `group`. Giao diện khởi tạo với `group=demo` để hiển thị SME0009, SME1091, SME0007 và SME1339. Khi gọi API trực tiếp không truyền tham số, máy chủ giữ mặc định `all` để tương thích. Cả hai lựa chọn chỉ trả hồ sơ theo quyền và sự đồng ý. Tài khoản `rm-vpb` chỉ xem được SME1091 và SME1339 trong nhóm demo. Giá trị nhóm không hợp lệ trả 422. Không thay đổi điều kiện truy cập hồ sơ hoặc đầu vào bộ tính.

## POST /api/interview

Dùng hai phiên riêng của chủ hộ `sme1339` và chuyên viên `rm` đang mở SME1339. Đọc `GET current` để lấy `id` và `rev` mới nhất. Sau mỗi thao tác dùng phiên bản vừa trả về. Ví dụ mở và trả lời trên phiên khách, giả định phiên bản hiện tại lần lượt là 1 và 2.

```json
{"id":"SME1339","rev":1,"action":"start","checked":true}
```

```json
{"id":"SME1339","rev":2,"action":"answer","text":"Tôi cần vay 240 triệu để trả tiền hàng ngày 05/12. Tôi có sẵn 52 triệu.","live":false}
```

| Người dùng | action | Điều kiện và kết quả |
|---|---|---|
| Chủ hộ | start | `checked=true` sau khi đọc và chấp nhận chia sẻ. Mở từ idle hoặc stopped. |
| Chủ hộ | answer | Khi active, `text` từ 1 đến 450 ký tự. `live` mặc định false. Tối đa một lượt API khi đủ điều kiện. Trả câu hỏi tiếp hoặc chuyển ready. |
| Chủ hộ | edit, stop | edit cho phép sửa khi ready và còn lượt. stop xóa nội dung phiên đang active hoặc ready. |
| Chủ hộ | submit | `checked=true`, đã có dữ kiện và đang active hoặc ready, đã trả lời hoặc bỏ qua yêu cầu bổ sung. Chuyển submitted và tự lưu một bản tổng hợp mới. |
| Chuyên viên | follow | `topic` từ danh sách câu hỏi trên phiếu. Khi còn lượt, yêu cầu bổ sung một nội dung từ active, ready hoặc submitted. |
| Chuyên viên | review | Sau submitted và `checked=true`, chuyển reviewed và mở dữ liệu tham chiếu nếu đã liên kết. Không duyệt tư vấn hoặc tín dụng. |
| Chủ hộ | reset | Sau reviewed, xóa phiếu hiện hành để bắt đầu lại và đồng ý lại. |

Khi `live=true`, mỗi tin thường có thể dùng một lượt GPT, kể cả tin không có số. `intake.origin` và `events[].origin` cho biết nguồn của câu hỏi tương ứng. `opening` là lời mở đầu theo ngành, `profile` là phản hồi lấy tại máy về hồ sơ, `online` là câu được GPT soạn và đã qua kiểm tra, `local` là mẫu tại máy, `fallback` là mẫu thay thế khi có lỗi, `rm` là yêu cầu bổ sung của chuyên viên. Khi chuyển sang dự phòng, phản hồi lần đó có thể có `notice`. Chỉ phía RM nhận `intake.basis` giải thích vì sao cần hỏi. Không lưu tin nhắn gốc trên máy chủ của ứng dụng. [Prompt](prompts/interview.vi.md) và [bài kiểm thử](tests/test_interview_ai.py).

Bản 4.4 bổ sung phiên khách mới giả lập `SME0000` tách khỏi bộ dữ liệu thi. Tài khoản `khachmoi` và RM toàn danh mục được phép mở phiên này. Bắt đầu bằng `POST /api/interview` với `action=start`, `checked=true` và phiên bản hiện tại của chủ tài khoản. Dừng, rút quyền hay bắt đầu lại sẽ xóa nội dung theo luồng xác nhận. Phiếu luôn có `unlinked=true` ở cấp hồ sơ và `intake.locked=true`, kể cả sau bước rà soát. Phiên này không được dùng API phân tích, giao dịch hồ sơ hay lập tư vấn. Không nhận `route` từ trình duyệt.

RM nhận `intake.route` là `new`, `partial` hoặc `known` và `intake.link` là `unlinked`, `account` hoặc `unknown` khi có dữ liệu phỏng vấn được phép hiển thị. Phiếu mới chưa liên kết chỉ có các mục tự khai và không có `profile` hay số tham chiếu.

Từ 4.3, với một phiên phỏng vấn có đồng ý và chưa dừng, RM nhận thêm `intake.profile` và `intake.checks`. Mỗi mục đối chiếu gồm `field`, `label`, `status`, `detail`. Trạng thái `match`, `near`, `declared`, `unknown` và `conflict` được giải thích ở [tài liệu bàn giao](HANDOFF.md). Khách không nhận hai trường này hoặc `basis`. Câu hỏi trực tiếp về ngành và quy mô có thể được giải đáp từ hồ sơ tại máy. API chat phân tích vẫn bị khóa đối với SME1339 trước rà soát.

Từ bản 4.6, `ready` là bước tạm dừng để xem lại. `missing` nêu các mục còn thiếu. `canContinue` phản ánh dung lượng còn lại của phiên, giới hạn 40 lượt trả lời. `identity` mô tả loại hình và ngành của hồ sơ đã liên kết khi khách đồng ý. Tên minh họa nằm trong `name` của hồ sơ.

Chủ hồ sơ có thể gọi `POST /api/interview` với `action=resume` từ `ready`. Nếu `submitted` và `canReopen=true`, cần thêm `checked=true`. Máy chủ đưa phiên về `active`, giữ nguyên các lượt và phiên bản trước. `awaitingUpdate=true` khi cần có thêm lượt mới trước khi xác nhận gửi lại. RM không thể rà soát khi khách đang bổ sung. Sau `reviewed`, yêu cầu mở lại theo cách này trả 409.

`intake` trả trạng thái, câu hỏi, các trường đã ghi nhận và lịch sử chuẩn hóa. RM có thêm `metrics`, `notes`, `questions` và `compare` khi có phiếu, trong đó `compare` chỉ có số liệu sau rà soát. Với SME1339, dự báo và kết quả tài chính bị ẩn trước reviewed. Dữ liệu tự khai nằm ngoài mô hình dự báo. Mỗi thay đổi làm hết hiệu lực bản nháp và nội dung đã gửi trước đó. Trên giao diện đang mở phiếu, việc kiểm tra định kỳ không sử dụng GPT.

Sai vai trò hoặc thiếu quyền trả 403. Hồ sơ chưa hỗ trợ phỏng vấn trả 404. Sai trạng thái hoặc phiên bản cũ trả 409. Văn bản không hợp lệ hoặc thông tin chưa thể tách trả 422. Khi xử lý tại máy sau lỗi AI, `intake.fallback` có thể xuất hiện. [Kiểm thử phân quyền và chuyển trạng thái](tests/test_interview.py).

## POST /api/interview/report

Đọc `intake.report` của `GET /api/current` trên tài khoản RM. `version` của báo cáo độc lập với `rev` của hồ sơ. Ví dụ lấy bản thứ nhất khi hồ sơ đang ở lần cập nhật 5.

```json
{"id":"SME1339","rev":5,"version":1,"printing":false}
```

- Chỉ RM được phép mở hồ sơ, có quyền đồng ý còn hiệu lực và phiên bản hồ sơ hiện tại. Phản hồi có `fields` với số lượt nguồn, `metrics` với phép tính và đầu vào, `trail` với hội thoại chuẩn hóa, `steps`, `checks`, `notes`, `changes` và thông tin kiểm tra phiên bản. `live` cho biết bản hiện hành. `changed` cho biết dữ liệu tham chiếu dùng trong đối chiếu đã thay đổi.
- `version=0` dành cho phiếu đã chốt trước 4.5, dựng lại khi đọc, không có mã băm hay giờ gửi giả định. Bản mới đánh số từ 1 theo từng phiên, tối đa 40 lượt trả lời. Khách phải xác nhận gửi lại sau yêu cầu bổ sung. Hệ thống mở lại đúng bản đã lưu và không tự áp dụng bản cũ cho tư vấn mới.
- `printing=true` ghi nhận yêu cầu in và trả cùng nội dung. Máy chủ không xác nhận tệp đã được lưu. Xem hoặc in không tăng `rev`. Không có đường dẫn tải công khai. Phiếu mới không chứa số tham chiếu trước khi rà soát. Báo cáo không gửi về cổng khách hàng.
- Sai vai trò hoặc rút quyền trả 403, ngoài phạm vi hoặc không tồn tại bản trả 404, sai phiên bản hồ sơ hoặc dấu kiểm không khớp trả 409. Xem [kiểm thử](tests/test_reports.py).
