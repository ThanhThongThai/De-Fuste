# De Fuste 3.1 · Hỏi đúng thông tin trước khi tư vấn

**Doanh nghiệp cần chuẩn bị 362 triệu đồng có nhất thiết phải vay 362 triệu?** Với hồ sơ SME1333, một triệu đồng vốn tự có ngay đầu kỳ làm thay đổi phương án. Bước đầu tiên là xác nhận khoản tiền đó có sẵn trong cả kỳ và kiểm tra nguồn trả dự kiến.

## Thử hai vai trong vài phút

Mở [De Fuste trên máy](http://127.0.0.1:8719/) sau khi chạy `Chay.cmd`. Xem mật khẩu tại `Tai-khoan.cmd`. Dùng một cửa sổ thường và một cửa sổ ẩn danh để hai tài khoản có phiên riêng. Khi đổi cửa sổ, bấm biểu tượng làm mới **Cập nhật** hoặc **Cập nhật hồ sơ**. Các ví dụ bên dưới dùng hồ sơ mẫu chưa chỉnh sửa.

1. **Chuyên viên** đăng nhập `rm`, mở SME1333, bấm **Bắt đầu suy luận** rồi chọn **Hồ sơ → Trao đổi hồ sơ**. Chọn **Vốn tự có** nếu có nhiều câu hỏi. Kiểm tra nội dung và bấm **Gửi câu hỏi vào cổng SME**. Khách cũng có thể tự mở **Trao đổi** để cung cấp thông tin.
2. **Khách** đăng nhập `sme1333`, mở **Chat với AI** và hỏi “Tôi nên vay bao nhiêu?”. Khách có thể thấy 331.675.000 đ thiếu hụt lớn nhất, 30.000.000 đ dự phòng và mức cần chuẩn bị làm tròn 362 triệu. Đây là dự báo trước khi xét các nguồn tiền khác.
3. **Khách** gõ “Tôi góp thêm 1 triệu” khi có câu hỏi về vốn tự có. Trợ lý điền trước câu trả lời. Kiểm tra số tiền, điều kiện giữ vốn trong 26 tuần và lý do cần xác nhận góp vốn. Tích **Nộp kèm chứng từ mẫu** rồi **Gửi phản hồi**. Nếu chưa có căn cứ, chọn **Chưa thể xác nhận**. Có thể bổ sung mẫu ở lần sau.
4. **Chuyên viên** mở lại **Trao đổi**, đối chiếu phản hồi. Chọn **Hỏi lại** nếu còn sai lệch. Khi đã đủ thông tin, đánh dấu đã kiểm tra và bấm **Xác nhận phản hồi** → **Mở phân tích** → **Bắt đầu suy luận** → **Xem kết quả chi tiết**. Kịch bản góp vốn đưa phần vốn vay mô phỏng xuống 361 triệu, chi phí trực tiếp khoảng 3,83 triệu. Đáy số dư là 30.325.000 đ. Nguồn trả tuần 4 vẫn cần xác minh.
5. **Chuyên viên** chọn **Tạo nháp theo tổ hợp**, đọc giả định, kiểm tra và chọn **Duyệt nội dung**. Thử làm mới phía khách lúc này. Khách vẫn chưa thấy bản nháp. Chỉ khi chuyên viên chọn **Gửi vào cổng SME**, khách mới đọc được nội dung đó. Việc duyệt bản tư vấn không cấp hạn mức, phê duyệt tín dụng hay giải ngân.

![Khách xác nhận góp vốn và xem loại chứng từ cần ưu tiên](images/exchange-owner.png)

[Xem trên điện thoại](images/exchange-owner-mobile.png) · [Xem bản tư vấn đã gửi cho SME1333](images/exchange-sent.png)

## Bốn cách câu trả lời làm thay đổi quyết định

| Hồ sơ và câu trả lời mẫu | Giấy tờ cần ưu tiên và mục đích | Điều cần kiểm tra sau khi tính lại |
|---|---|---|
| SME0009 · “Hóa đơn 6 tỷ ngày 22/04/2027” | Hóa đơn và xác nhận công nợ để biết số tiền còn phải thu. Nếu nguồn thu là đơn hàng, cần hợp đồng và lịch thanh toán sau tạm ứng. | So với gốc và phí đến hạn 22/04. Hãy thử đổi thành 23/04. Hệ thống loại phương án cần trả trước khi tiền về. Khoản thu đã có trong dự báo nên không được cộng thêm. |
| SME1091 · “Thu sớm 2 tỷ chiết khấu 1%” | Xác nhận hóa đơn và điều khoản trả sớm để tính số tiền thực nhận và phần còn được tài trợ. | [Chi phí trực tiếp 57.409.342 đ](images/exchange-early-analysis.png) còn giả định nhà cung cấp đồng ý giãn 30 ngày miễn phí. Hỏi tiếp về hạn thanh toán. Nếu cả hai bên từ chối, phép so sánh dùng 99.437.877 đ. |
| SME0007 · “Giảm 20% chi phí” | Bảng chi phí và kế hoạch tiết giảm để phân biệt khoản cắt được với chi phí cố định. | [Mô phỏng phục hồi](images/exchange-cut-analysis.png) cho thấy tiết kiệm 116.538.200 đ/tháng, còn dưới mức xấp xỉ 229.460.657 đ/tháng để hòa vốn hoạt động nếu giữ doanh thu và biên gộp. Ưu tiên xem lại hoạt động kinh doanh. |
| SME1333 · “Tôi góp thêm 1 triệu” | Xác nhận góp vốn và lịch tiền về để kiểm tra tiền có từ đầu kỳ. | Mức 361 triệu chỉ đúng trong kịch bản có vốn chủ. Thử rủi ro thu chậm và kiểm tra chứng từ nguồn trả trước khi cân nhắc vay. |

Trong 1.350 hồ sơ, ba hộ có nhu cầu ngay tuần đầu vừa hụt đệm sau khi hoàn trả phương án cơ sở vừa chưa có tổ hợp mặc định giữ được đệm là SME1333, SME1336 và SME1344 theo bộ lọc trong [reproduce.py](../reproduce.py). Chọn SME1333 vì phần hụt 340.142 đ nhỏ hơn một triệu đồng. Tình huống này cho thấy một câu hỏi ngắn có thể thay đổi kết quả kiểm tra đệm.

## Ví dụ về bảo mật và quyền quyết định

**Trước khi gửi tư vấn**, khách thấy dự báo và câu hỏi cần làm rõ. Hạng sản phẩm, điều kiện nội bộ và bản nháp ở phía chuyên viên.

![Khách hỏi số tiền nên vay khi chuyên viên chưa gửi tư vấn](images/exchange-chat.png)

**Khi khách trả lời**, có thể dùng ô điền nhanh hoặc biểu mẫu. Hệ thống chọn loại bằng chứng theo nguồn thu, chỉ yêu cầu thông tin tương ứng và giải thích lý do. Tài liệu đang có trong danh sách hồ sơ chung được bỏ qua khi xác định phần còn thiếu.

![Chọn hóa đơn hoặc đơn hàng để chứng minh nguồn thu](images/exchange-source.png)

[Phiên bản điện thoại](images/exchange-source-mobile.png)

**Khi chuyên viên kiểm tra**, hệ thống đối chiếu cả thời điểm nhận, nghĩa vụ trả và tổng thu của tuần. Thông tin chưa xác nhận được ghi rõ là giả định.

![Chuyên viên xem lý do chọn bằng chứng và phương án sau khi kiểm tra](images/exchange-rm.png)

## Phạm vi thử nghiệm

- Bốn tài khoản khách mẫu là `sme0009`, `sme1091`, `sme0007` và `sme1333`. Mỗi tài khoản chỉ trao đổi trong hồ sơ của mình. Câu hỏi chỉ xuất hiện trong cổng De Fuste. Ứng dụng không nhắn SMS, Zalo hay email.
- Phần điền nhanh nhận các mẫu câu và con số cục bộ. Khách xác nhận trường dữ liệu trước khi chia sẻ với chuyên viên. GPT không bắt buộc cho luồng này. Không nhập dữ liệu cá nhân. Chứng từ là mẫu giả lập, chưa có tải tệp, OCR hay xác thực giấy tờ thật.
- Khi mở câu hỏi mới, bản tư vấn cũ hết hiệu lực. Hệ thống chặn lập nháp, duyệt và gửi khi trao đổi còn chờ xử lý. Đổi dự báo hoặc rút quyền sử dụng dữ liệu làm mất hiệu lực trao đổi của kỳ đó.
- Cơ chế tách duyệt và gửi thực hiện yêu cầu có người kiểm tra trước khi khuyến nghị đến khách tại mục 6.4 của đề. [Kiểm thử quyền và trạng thái](../tests/test_exchange.py) · [Đặc tả API](../API.md) · [Trở về trang chính](../README.md)
