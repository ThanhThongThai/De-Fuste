# Bàn giao De Fuste 4.9.0

Cập nhật ngày 16/12/2026 · Hack4Biz Season 1, vòng 2, chủ đề 1

De Fuste là ứng dụng tư vấn vốn lưu động cho chuyên viên quan hệ khách hàng (RM) và chủ doanh nghiệp. Mục tiêu của bản này là giúp chủ hộ giải thích khoản chi bằng lời của mình và giúp RM nhận ra chi tiết nào còn thiếu bằng chứng. Hồ sơ và giao dịch trong ứng dụng đều dùng dữ liệu giả lập của cuộc thi. Ứng dụng không cấp tín dụng, thực hiện giao dịch hoặc kết nối CIC thật.

## Mở bản tóm tắt

`static/report.js` và `static/report.css` dùng chung cho lượt tự chạy, lượt từng bước và bản khôi phục. Mở hồ sơ vẫn chỉ hiển thị dữ liệu đầu vào. Sau bước 5 hoặc khi mở lại bản lưu, giao diện lấy số liệu từ đúng lần phân tích. Ứng dụng phiên bản 4.9.0 giữ nguyên phiên bản Agent `vk-4.8`.

- Chọn **Đọc phân tích đầy đủ** để kiểm tra căn cứ. **Soạn câu hỏi** chỉ giữ văn bản trong phiên xem. Đổi hồ sơ hoặc phân tích lại sẽ xóa nội dung này. Câu hỏi gửi vào cổng SME vẫn qua **Trao đổi hồ sơ**.
- Bấm cột biểu đồ hoặc nút trước/sau để xem tổng thu, chi và số dư tuần. **So sánh phương án** cho phép mở từng dòng. Với SME0009, nếu chỉ giãn chi 30 ngày, số dư bắt đầu âm ở tuần 8 và xuống thấp nhất ở tuần 9.
- **Thử rủi ro** sử dụng 26 số dư do máy chủ trả ở đúng lần chạy. Bản lưu cũ có thể thiếu chuỗi số liệu của một số tình huống. Cần chủ động chạy lại để xem biểu đồ mới. Chuyển mục và soạn câu hỏi không gọi thêm API.
- [Ảnh tóm tắt](docs/images/v49-main.png) · [Điện thoại](docs/images/v49-mobile.png) · [So sánh](docs/images/v49-options.png) · [Rủi ro](docs/images/v49-risk.png)

## Thử rủi ro trên hồ sơ

Bước 4 thể hiện hai lần thử. Trong bản tóm tắt, chọn **Thử rủi ro** rồi một tình huống để xem tác động và việc RM cần làm. Chọn **So sánh hai lần thử và xem cách tìm kịch bản nặng nhất** để xem từng phép tính. [Thông số thử GPT của 4.8](LIVE-TEST.md).

- `agent.risk_loop` dùng chung cho luồng một lần và năm bước. `stress.Ledger` chỉ làm việc trên dữ liệu của lượt đã được phép. Trước khi gửi yêu cầu tiếp theo và khi nhận phản hồi, kiểm tra lại quyền, phiên và phiên bản dữ liệu. Bước 5 mới ghi hồ sơ. Hủy lượt không thu hồi phí của yêu cầu đã gửi.
- Mỗi phép thử lưu tham số, chế độ và kết quả trong `run.board.stress`. Sự kiện audit lưu các nhóm nguồn/tuần/trễ/tỷ lệ thu/tăng chi/điều kiện. Bản lịch sử có trước 4.8 chỉ tính mức hụt theo nhóm chuẩn. Tránh so trực tiếp với mức cực đoan mở rộng của 4.8.
- Khi không có khóa, hết lượt, tham số sai hoặc lần hai trùng lần đầu, máy chủ chọn phép thử cục bộ và gắn nhãn **Tại máy**. Thử lại bằng `python -m pytest -q tests/test_stress.py`. Xem [chi tiết thuật toán](docs/PHAN-TICH.md).

## Mở doanh nghiệp và chạy Agent

1. Đăng nhập RM, chọn SME1091. Kiểm tra hai mục **Tổng quan** và **Hồ sơ**. Mở hồ sơ, chờ đồng bộ hoặc xem danh mục đều không chạy công cụ dự báo.
2. Chọn **Chạy từng bước**. Bước một chọn công cụ và dự báo, hai bước tiếp theo kiểm tra điều kiện và so sánh vốn. Ở bước bốn, Agent nhận số liệu đã lọc để chọn kịch bản và nêu nhận định. Bước năm mới ghi kết quả. Dùng **Bắt đầu suy luận** để chạy liền mạch.
3. Chế độ trực tuyến dùng tối đa ba yêu cầu API mỗi lượt. Bước một chọn công cụ. Bước bốn lập giả định, tính tại máy rồi gửi kết quả đã rút gọn để AI gọi công cụ lần nữa. Chat tính riêng. Lựa chọn công cụ hiện bên cạnh bằng chứng. Khi dùng tại máy, quy tắc chọn công cụ. Khi có lỗi trực tuyến, xem nhãn dự phòng của từng bước.
4. Mở lại doanh nghiệp để bắt đầu lượt mới. **Lịch sử phân tích** hiển thị tối đa tám bản chỉ số. **Mở bản đã lưu** chỉ khả dụng khi còn bản chi tiết có dữ liệu từ 4.7. Các bản cũ chỉ giữ chỉ số trong lịch sử.
5. Thêm khoản chi 500 triệu ở tuần 4, bấm **Lưu dữ liệu**, rồi **Bắt đầu suy luận**. Trên dữ liệu gốc, mức cần chuẩn bị thay đổi từ 4,035 lên 4,535 tỷ đồng. Hoàn tác và chạy lại để kiểm tra. Khi xác nhận phản hồi của khách cũng cần chủ động chạy lại.

Mã liên quan gồm [công cụ](analysis_tools.py), [điều phối](journey.py), [quyền xem kết quả](app.py) và [kiểm thử](tests/test_on_demand.py). Chạy [bộ kiểm thử](Kiem-thu.cmd) với dữ liệu giả lập. Không đưa thư mục chứa thông tin đăng nhập, khóa hoặc cơ sở dữ liệu phiên vào bản nộp.

## Bắt đầu trong vài phút

1. Giải nén bản ZIP cục bộ. Nếu nhận mã qua Git, xem [hướng dẫn dữ liệu](data/README.md) để đặt đúng tệp SQLite của ban tổ chức. Kiểm tra có thư mục `prompts` bên cạnh `app.py`.
2. Trên Windows có Python 3.11, mở `Chay.cmd`. Máy mới cần mạng để cài thư viện. Mở [De Fuste](http://127.0.0.1:8719/) và giữ tiến trình máy chủ chạy. `Tai-khoan.cmd` mở tài khoản demo riêng của máy. Dùng `rm` ở cửa sổ thường và `sme1339` ở cửa sổ riêng tư. Hai tab cùng phiên có thể dùng chung cookie.
3. Trong cửa sổ RM chọn SME1339. Ở cổng khách chọn **Phỏng vấn**, đồng ý chia sẻ rồi bắt đầu. Nếu đã có phiên đang chờ xác nhận, có thể gửi phiếu để RM đọc. **Làm lại → Dừng và xóa** sẽ xóa phiếu cũ sau khi xác nhận. Nếu đã rà soát, **Phỏng vấn mới** làm hết hiệu lực tư vấn hiện tại và yêu cầu đồng ý lại.
4. Có thể chạy toàn bộ thủ tục bằng quy tắc tại máy. Để thử GPT, mở `Thiet-lap-key.cmd` trên máy chạy ứng dụng, cấu hình `OPENAI_API_KEY`, `OPENAI_MODEL` và `VK_CALL_LIMIT`. Chọn **Tùy chọn trợ lý → Dùng AI trực tuyến** ngay trên tài khoản đang gửi tin. Xem số lượt còn lại trong tùy chọn của RM.
5. Kiểm tra [trạng thái](http://127.0.0.1:8719/api/status) có `ready=true` và `appVersion=4.9.0`. `version` là phiên bản bộ phân tích. Sau khi thay code Python hoặc prompt hãy khởi động lại máy chủ. Nếu giao diện chưa đổi, bấm Ctrl + F5.

Trên máy phát triển ban đầu, dấu `.workspace-local` trỏ đến kho riêng `work/vonkip-private` của workspace. Bản giải nén trên máy mới tự tạo `.private`. Biến `VK_PRIVATE` có thể chọn vị trí khác. Không sao chép tệp khóa, phiên, mật khẩu, cơ sở dữ liệu người dùng hoặc dấu cấu hình máy phát triển vào bản nộp. Số lượt là trần tích lũy của kho riêng. Một lượt API đã gửi có thể bị tính dù kết quả phải chuyển sang dự phòng. Trần của ứng dụng độc lập với hạn mức của nhà cung cấp.

## Tiếp tục cuộc trao đổi từ 4.6

- Tại tài khoản khách, **Tiếp tục trao đổi** mở lại phiếu tạm dừng. Nếu đã gửi bản có lưu phiên bản và RM chưa rà soát, chọn **Bổ sung thông tin → Tiếp tục trao đổi**. Sau khi khách xác nhận gửi, RM nhận thêm một bản. Trong lúc bổ sung, bản cũ chỉ dùng để tham chiếu. Hệ thống từ chối thao tác trên phiên bản đã thay đổi.
- Phiếu nêu rõ mục còn thiếu. Sau ba lượt liên tiếp không ghi nhận thêm trường hoặc một lượt RM hỏi bổ sung, khách được mời xem lại. Có thể gửi phần đã khai để RM xem. Phiên cũ chỉ giữ dữ kiện đã chuẩn hóa. Cần nhập lại phần trước đó chưa nhận diện được.
- [Hồ sơ SME1339](docs/images/v46-sector.png) dùng tên minh họa Dịch vụ Bình Minh xuyên suốt cuộc trao đổi. Hỏi “Tôi là doanh nghiệp nào?” để nhận câu trả lời tại máy. Không truyền tên hay mã khách cho mô hình. Khách mới không nhận dữ liệu của hồ sơ mẫu.
- Kịch bản kiểm tra mới dùng câu “Mình cần mở quán cafe. Khoản thu mới được xác nhận bằng lời.” Khách xác nhận mở thêm hay chuyển ngành. [Câu kế tiếp](docs/images/v46-coffee.png) tập trung vào hoạt động cần vốn. Chuyên viên cần tách khoản đầu tư và vận hành, kiểm tra nguồn trả, tránh dùng dự báo của ngành cũ cho dự định mới.

## Bản tổng hợp phỏng vấn cho RM từ 4.5

**Thử với hai cửa sổ.** Trong phiên `sme1339`, chủ hộ trả lời rồi chọn **Xem lại và gửi → Gửi chuyên viên**. Nếu phiên đã đến bước xác nhận, chọn **Xác nhận và gửi**. Ở màn hình phỏng vấn của RM, thẻ **Tổng hợp phỏng vấn** tự xuất hiện. Mở **Xem bản tổng hợp** để xem thông tin tự khai, công thức, các lượt đã dùng, chênh lệch với hồ sơ, chứng từ và rủi ro. Chưa cần dùng GPT để lập phiếu.

1. Khai “Tôi làm dịch vụ vệ sinh công nghiệp, cần vay 240 triệu để trả tiền hàng ngày 05/12. Tôi có sẵn 52 triệu.” Sau đó khai “Tôi phải trả 287 triệu, khách sẽ trả 300 triệu ngày 29/12.” Gửi cho RM. [Bản 1](docs/images/v45-submit.png) cho biết còn thiếu riêng cho đợt chi 235 triệu, số muốn vay cao hơn 5 triệu. Dự kiến thu sau hạn chi 24 ngày. Đây là dữ liệu giả lập theo ngày của bộ đề.
2. RM chọn **Hỏi bổ sung**. Câu hỏi ưu tiên xuất hiện đầu danh sách. Để thử sửa số, chọn câu về tiền sẵn có. Khách nhập “Tôi nhầm, có sẵn 47 triệu.” và gửi lại. [Bản 2](docs/images/v45-update.png) ghi rõ thay đổi tại lượt 3. Tiền sẵn có lệch hồ sơ, cần xác nhận khả năng sử dụng thực tế. Có thể chọn Bản 1 để xem lại. Khi đang bổ sung, bản cũ chỉ dùng để tham chiếu.
3. **In / Lưu PDF** dùng hộp thoại in của trình duyệt. Kiểm tra nơi lưu bản nội bộ. [PDF mẫu](docs/Tong-hop-phong-van-SME1339.pdf) được xuất từ dữ liệu giả lập trong phiên kiểm thử. **Nhật ký** hiển thị [thao tác và phiên bản](docs/images/v45-history.png). **Rà soát phiếu** mở bước đối chiếu cho SME1339. Sau phân tích, RM phải duyệt tư vấn và gửi riêng.
4. Với `khachmoi`, thử bán bún bò sáu tháng, nhập nguyên liệu 80 triệu và có sẵn 25 triệu. [Phiếu tiếp nhận](docs/images/v45-new-report.png) tách phần thiếu 55 triệu và hỏi cách thu tiền. Chưa liên kết dữ liệu nên không có dự báo hay tư vấn vay.

**Truy vết và giới hạn.** Bản tổng hợp chỉ tạo khi khách xác nhận. Hệ thống lưu phiên bản và sự kiện cùng giao dịch SQLite. Mỗi phiên bản có SHA-256 của dữ liệu có cấu trúc, tham chiếu bản trước và các lượt khai. Mã rút gọn giúp đối chiếu với sự kiện. Dấu này không phải chữ ký điện tử, không bảo vệ trước người có toàn quyền sửa cả kho. Lưu giờ UTC và hiển thị giờ trình duyệt. Nhật ký giao diện có tối đa 60 sự kiện gần nhất của hồ sơ. Với lượt AI trực tuyến, đối chiếu mã API trong nhật ký với `calls.seq` để tra model, số token và trạng thái kỹ thuật. Dấu kiểm prompt dùng SHA-256. Không lưu câu khách gõ nguyên văn hay yêu cầu mô hình công khai suy nghĩ nội bộ.

**Khi dữ liệu thay đổi.** Đối chiếu tại thời điểm gửi được giữ trong phiên bản. Khi thông tin tham chiếu dùng để đối chiếu thay đổi, RM thấy cảnh báo và mục đối chiếu hiện tại. Chỉ so số tiền phải trả khi trùng ngày chi trọng yếu. Phiếu cũ đã gửi trước 4.5 được dựng lại từ lời khai và hồ sơ hiện tại, ghi rõ thiếu mốc gửi. Phiên còn đang hỏi tiếp tục bình thường. Nếu dấu kiểm không khớp, máy chủ từ chối mở hoặc rà soát bản tổng hợp. Kiểm tra nhật ký và bản sao hợp lệ của kho riêng trước khi xử lý, tránh ghi đè lên trạng thái mới hơn. Dừng và xóa, phỏng vấn mới hoặc rút quyền sẽ gỡ phiếu và các phiên bản trong ứng dụng. Bản in hoặc tệp đã lưu riêng vẫn nằm ngoài ứng dụng.

## Tiếp nhận và phân loại từ bản 4.4

Mở tài khoản `rm` và chọn **Khách mới** ở thanh bên. Dùng cửa sổ riêng tư đăng nhập `khachmoi`. Đây là tài khoản thử riêng có mật khẩu tạo ngẫu nhiên tại máy, không dùng chung phiên `sme1339`. Với bản cài sẵn, máy chủ chỉ thêm tài khoản còn thiếu vào danh sách đăng nhập.

| Nhóm do máy chủ xác định | Cách hỏi | Kịch bản thử |
|---|---|---|
| `new` | Chưa liên kết hồ sơ. Hỏi nghề, khoản cần chi, hạn chi, tiền sẵn có, cách thu tiền. Không giả định lịch sử giao dịch. | `khachmoi` |
| `partial` | Đã có hồ sơ nhưng thiếu ngành hoặc giấy tờ chung, hay còn giấy tờ chờ kiểm tra. Hỏi dữ kiện có thể thay đổi đánh giá, làm rõ nếu khai khác ngành. | `sme1339` |
| `known` | Đã có ngành và đủ nhóm giấy tờ chung. Hỏi biến động mới, xác nhận lịch chi và nguồn thu. Chứng từ riêng cho sản phẩm vẫn cần đối chiếu. | `sme0007` chọn Phỏng vấn |

**So sánh nhanh.** Gõ “Chị bán bún bò, muốn vay vốn.” ở hai tài khoản đầu. Xem [phía khách mới](docs/images/v44-khach-moi.png), [khách đã có hồ sơ](docs/images/v44-co-ho-so.png), [RM tiếp nhận](docs/images/v44-rm-khach-moi.png), [RM đối chiếu](docs/images/v44-rm-co-ho-so.png) và [hai phản hồi GPT](docs/kiem-thu-api-44.json).

**Giới hạn dữ liệu.** Cả 1.350 hồ sơ thi đều có dữ liệu. Trên bản gốc, 906 hồ sơ cần bổ sung, 444 hồ sơ có đủ nhóm chứng từ chung theo quy tắc trên. Có 433 hồ sơ có tài khoản VPBank trong bảng `bank_accounts`. Với 917 hồ sơ còn lại, quan hệ VPBank ở trạng thái chưa xác định. Tuổi kinh doanh, phạm vi sản phẩm và quan hệ ngân hàng được xử lý độc lập. Một hộ kinh doanh mười tháng vẫn có thể đã có tài khoản.

**Giới hạn phiên mới.** Mã `SME0000` chỉ đại diện cho một phiên khách mới trong kho demo. Máy chủ tự chọn nhóm theo liên kết của tài khoản và dữ liệu đã được phép dùng. Không có bộ dò trùng khách ngoài đời hay kết nối hệ thống quản lý khách hàng thật. Khách mới chỉ có lời khai. Khi khách đồng ý, RM xem phiếu, tính chênh lệch sơ bộ, hỏi thêm rồi rà soát. Không mở dự báo 26 tuần hoặc gửi đề xuất vay khi chưa có dữ liệu tham chiếu. Khách mới không xuất hiện trong danh mục thi hoặc CSV. Tài khoản `rm-vpb` không có quyền xem phiếu này.

Bộ [kiểm thử phân luồng](tests/test_intake_routes.py) kiểm tra phân quyền, rút đồng ý, nạp lại tài khoản, hai phản hồi mẫu, giới hạn truy cập sau khi rà soát và tính độc lập của danh mục.

## Luồng cần trình diễn

| Hồ sơ | Điểm cần giải thích |
|---|---|
| SME0009 | Phạm vi thị trường. So sánh các phương án, chỉ ra khi nào lựa chọn VPBank tốt hơn hoặc bị chặn. |
| SME1091 | Chỉ VPBank. So sánh sản phẩm và khả năng thu sớm, đối chiếu nguồn trả nợ. |
| SME0007 | Xem xét lỗ kéo dài và phương án phục hồi trước khi tiếp tục vay. |
| SME1339 | Ca nhóm chọn. Chủ hộ cung cấp dịch vụ cho doanh nghiệp, hoạt động 10 tháng, hai nhân sự. Hồ sơ thiếu sao kê và báo cáo tài chính trong danh mục chứng từ, dù bộ dữ liệu đã có lịch sử giao dịch. |

Ba hồ sơ đầu có thể chạy phân tích ngay. Với SME1339, trước khi RM rà soát, màn hình cho phép đối chiếu có giới hạn và tính theo lời khai. Dự báo 26 tuần và các phương án tài trợ vẫn bị khóa. Sau **Xem lại và gửi → Rà soát phiếu → Mở đối chiếu**, RM chạy phân tích, kiểm tra rủi ro, tạo nháp, duyệt nội dung rồi gửi riêng. Trạng thái duyệt chỉ áp dụng cho nội dung tư vấn.

### Hai tình huống phỏng vấn độc lập

**Khác ngành.** Nhắn “Chị bán bún bò, muốn vay vốn.” Trợ lý cần làm rõ bán thêm hay đã chuyển nghề. Trả lời “Chị bán bún là làm thêm thôi, vẫn làm dịch vụ cho doanh nghiệp.” Trợ lý hỏi vốn cho quán hay dịch vụ. Tiếp tục “Cho quán bún.” RM vẫn thấy ngành trên hồ sơ là Dịch vụ B2B. Phần bán bún chỉ là lời khai. Xem [phía RM](docs/images/v43-khac-nganh.png) và [phía khách](docs/images/v43-khach.png).

**Đúng nhóm ngành.** Trong phiên riêng, nhắn “Tôi làm vệ sinh công nghiệp cho các nhà máy. Tôi phải trả cho thầu phụ 287 triệu ngày 05/12, có sẵn 52 triệu.” Tiếp tục “Bên thuê dịch vụ thường thanh toán sau 30 ngày kể từ ngày nghiệm thu. Tôi chưa có biên bản nghiệm thu.” Thử “Bên nhà máy hẹn trả 300 triệu ngày 29/12.” Trợ lý có thể hỏi về lùi hạn chi. Tên công việc, kỳ trả, nhà thầu và khoản thu này do khách giả lập cung cấp. Xem [đối chiếu](docs/images/v43-doi-chieu.png) và [màn hình điện thoại](docs/images/v43-mobile.png).

**Đọc đúng các con số.** Theo ngày mẫu 03/12/2026, lời khai 287 triệu trừ 52 triệu còn thiếu riêng 235 triệu. Dữ liệu gốc cho kết quả 286.954.000 trừ 51.654.000 còn 235.300.000 đồng. Đáy của toàn bộ dự báo là âm 248.246.000 đồng. Cộng đệm 30 triệu rồi làm tròn lên triệu đồng cho ra nhu cầu chuẩn bị 279 triệu. Không dùng các số này như hạn mức đã duyệt.

## Cấu trúc mã nguồn

| Nơi cần đọc | Trách nhiệm |
|---|---|
| [app.py](app.py), [store.py](store.py) | Kiểm tra vai trò, hồ sơ đang mở, đồng ý và phiên bản trước khi ghi. Kiểm tra lại sau khi gọi API. Tách thông tin trả cho RM và khách. |
| [business_context.py](business_context.py) | Gói thông tin ngành, quy mô, tình trạng chứng từ và đối chiếu. `reference` chỉ dùng tại máy. `for_model` là phần được phép đưa vào ngữ cảnh. |
| [reports.py](reports.py), [giao diện](static/reports.js) | Lập bản tổng hợp khi gửi phiếu, đối chiếu nguồn, hiển thị thay đổi và in nội bộ. |
| [interview.py](interview.py) | Quản lý lượt, tách số và ngày, đối chiếu, xử lý hỏi bổ sung, chuyển trạng thái, tính riêng phiếu. |
| [Prompt phỏng vấn](prompts/interview.vi.md), [interview_ai.py](interview_ai.py) | Soạn câu hỏi, lý do ngắn cho RM, kiểm tra chủ đề, ký hiệu và an toàn trước khi hiển thị. |
| [dialogue.py](dialogue.py), [agent.py](agent.py) | Chat theo vai trò sau khi mở hồ sơ, giới hạn lượt và kết nối API. Câu hỏi trực tiếp về ngành được trả lời tại máy. |
| [engine.py](engine.py), [rules.py](rules.py), [advisor.py](advisor.py), [journey.py](journey.py) | Tính dòng tiền, điều kiện sản phẩm, phối hợp nguồn vốn và kiểm tra tình huống bất lợi. |
| [monitor.py](monitor.py), [inquiry.py](inquiry.py) | Cập nhật nguồn, kiểm soát điều chỉnh và trao đổi chứng từ. |
| [static/interview.js](static/interview.js), [static/interview.css](static/interview.css) | Màn hình khách, bảng đối chiếu RM, nhãn nguồn, trạng thái đang chờ và xác nhận. |
| [API.md](API.md), [openapi.json](openapi.json) | Hợp đồng API và trạng thái phiên. |

### Quy tắc cần giữ khi sửa

- Sau khi có quyền, lấy đúng hồ sơ đang mở. Không chuyển toàn bộ bản ghi, địa chỉ, mã khách, thông tin CIC, số tiền gốc hay ngày gốc vào prompt phỏng vấn. Dữ kiện tự khai dạng số được thay bằng ký hiệu. Chat phân tích sau rà soát có thể nhận số tài chính đã lọc theo vai trò.
- `match` nghĩa là cùng nhóm hoặc cùng giá trị. `near` chỉ áp dụng cho số dương khai tròn triệu lệch không quá 500.000 đồng. Với tiền phải trả cần trùng ngày chi trọng yếu để đối chiếu. `conflict` cần làm rõ, `declared` là khách tự khai, `unknown` là chưa đủ căn cứ. Đây là quy tắc demo, không tự xác minh chứng từ.
- `sectorCheck` ưu tiên khi hoạt động khác ngành. Khách có thể bỏ qua, điểm khác biệt vẫn hiện cho RM. Sau tối đa hai lần hỏi cùng điểm này, hệ thống tiếp tục phần khác. Việc nói “làm thêm” hoặc “chuyển ngành” không cập nhật hồ sơ gốc. Chỉ số ngày chờ thu không được điền vào số ngày làm trong tháng.
- Tối đa 40 tin trả lời mỗi phiên. Đây là giới hạn lưu trữ của bản demo. Từ lượt 10 khách vẫn có thể tiếp tục trả lời. Mở màn hình, bỏ qua, xử lý câu hỏi trực tiếp của RM và đồng bộ không gọi GPT. `origin` phân biệt mở đầu, tra hồ sơ, AI trực tuyến, quy tắc tại máy, dự phòng và RM. Không tự động gửi khuyến nghị cho khách.
- Bản mới đọc được phiếu cũ. Các lượt cũ không được gửi lại cho mô hình. Chỉ dữ kiện đã được chuẩn hóa mới có thể dùng lại. Khi rút quyền, trạng thái nội dung được xóa theo luồng ứng dụng.

## Cập nhật từ bản cũ

Dùng 4.4.1 hoặc mới hơn. Bản 4.4.0 từng tính lại hồ sơ khi thêm chỉ báo có tài khoản VPBank do thay đổi dấu kiểm dữ liệu. Bản 4.4.1 tách chỉ báo này khỏi dữ liệu tài chính. Lần nạp đầu tương thích dấu kiểm của cả 4.3 và 4.4.0 khi các số liệu tài chính giữ nguyên. Khi nâng cấp máy khác, sao lưu kho riêng trước khi khởi động. Các nhận xét đã bị ghi đè từ trước chỉ có thể khôi phục chính xác nếu còn bản sao. Bộ kiểm thử bao gồm thay đổi thông tin liên kết và thay đổi dữ liệu dòng tiền thực sự.

## Kiểm thử và vận hành

Từ thư mục có `app.py`, dùng `Kiem-thu.cmd` hoặc chạy trong môi trường Python 3.11 đã cài `requirements.txt`.

```powershell
python -m pytest -q tests/test_intake_routes.py tests/test_business_context.py tests/test_interview.py tests/test_interview_ai.py
python -m pytest -q -p no:cacheprovider
python reproduce.py
```

Bản 4.9.0 có 922 kiểm thử tự động, gồm [34 trường hợp kiểm tra rủi ro](tests/test_stress.py), [16 trường hợp nhận diện hoạt động và tiếp tục hỏi](tests/test_resume.py) và [15 trường hợp tổng hợp và truy vết](tests/test_reports.py). [Kiểm thử bối cảnh](tests/test_business_context.py) phát lại [bảy phản hồi đã lưu](docs/kiem-thu-api-43.json) trên hai hội thoại và ba nhánh. Chạy kiểm thử tự động không gọi API trả phí. [Nhật ký kiểm tra](LIVE-TEST.md) phân biệt lần gọi thật và lần phát lại. Nếu thay nội dung ngữ cảnh, kiểm tra lý do khác biệt trước khi thay mẫu kiểm thử. Không sửa kết quả cũ để làm bài kiểm thử vượt qua.

| Triệu chứng | Cách kiểm tra |
|---|---|
| Chỉ thấy “Tại máy” | Kiểm tra cài đặt riêng của tài khoản, kho cấu hình và hạn mức. Không in khóa ra màn hình. |
| Thấy “Mẫu dự phòng” | Kiểm tra thông báo. Phân biệt lỗi nhà cung cấp, hết trần và kết quả không qua kiểm tra. Dùng bộ phát lại để kiểm tra `prose` và `allowed`. |
| Không thấy ô trả lời | Kiểm tra trạng thái phiếu. Đủ lượt thì gửi phiếu hoặc chủ động làm lại. Nếu đã gửi, chờ RM yêu cầu bổ sung hoặc rà soát. |
| Mã 409 | Làm mới đúng hồ sơ. Nếu là SME1339, kiểm tra bước rà soát trước khi dùng phân tích hay chat. |
| Mã 403 | Kiểm tra vai trò, quyền trên hồ sơ và trạng thái đồng ý. Không bỏ qua bước phân quyền. |

## Giới hạn và việc tiếp theo

Đây là MVP chạy cục bộ cho dữ liệu giả lập. Nhận diện hiện dựa vào nhóm từ khóa tiếng Việt và danh sách ngành hữu hạn. Câu nhiều nghĩa, ngành phụ ít gặp và cách đọc tiền bằng chữ có thể bị hiểu sai. RM cần đối chiếu trước khi dùng. Bộ kiểm thử chỉ phản ánh dữ liệu công khai và các kịch bản đã thử. Trước khi triển khai cho khách thực cần kiểm định với RM, rà soát quy trình bảo mật và tích hợp dữ liệu có thẩm quyền. Xem thêm [hướng dẫn demo](README.md) và [luồng nghiệp vụ](docs/LUONG-4.md).
