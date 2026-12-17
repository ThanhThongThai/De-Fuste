# De Fuste 4.9.0 · Trợ lý vốn lưu động

[Bàn giao dự án và hướng dẫn vận hành](HANDOFF.md) · [Bảy phản hồi GPT đã kiểm tra](docs/kiem-thu-api-43.json) · [Ảnh điện thoại](docs/images/v43-mobile.png)

**Chủ hộ muốn vay 240 triệu đồng. Vì sao chuyên viên cần hỏi thêm khi thấy mức thiếu trước mắt chỉ là 235 triệu?** De Fuste hỏi về khoản phải chi, tiền sẵn có và thời điểm thu tiền. Chuyên viên quan hệ khách hàng (RM) theo dõi câu trả lời, phép tính, chênh lệch và những điểm cần xác minh ngay trong lúc khách đang gõ từng lượt.

[Ý tưởng và BRD](docs/Y-TUONG.md) · [Bản Word](docs/De-Fuste-Y-tuong-va-BRD.docx) · [Quy trình, sơ đồ và kịch bản demo](docs/LUONG-4.md) · [Bốn ca kiểm thử](#testing) · [Cài đặt](#setup)

## Màn hình tóm tắt cho chuyên viên

**Chọn SME0009 → Chạy từng bước** hoặc **Bắt đầu suy luận**. Sau bước 5, chuyên viên thấy nhu cầu, nhận định và hai việc cần xác minh. Bấm **Soạn câu hỏi** để chỉnh và sao chép nháp tạm. Mục **Trao đổi hồ sơ** dùng các câu hỏi đã được kiểm soát và cần thao tác gửi riêng.

![Bản tóm tắt của chuyên viên trên hồ sơ giả lập](docs/images/v49-main.png)

- **Dự báo 26 tuần** cho phép bấm vào từng cột để xem phép tính tuần đó.
- [So sánh phương án](docs/images/v49-options.png) hiển thị chi phí trực tiếp và điều kiện áp dụng. Mở dòng phương án để xem chi tiết.
- [Thử rủi ro](docs/images/v49-risk.png) đối chiếu các lần thử với phương án ban đầu và trường hợp cực đoan. Mở biểu đồ để xem số dư từng tuần.

[Ảnh điện thoại](docs/images/v49-mobile.png) · [Cách đọc kết quả](docs/PHAN-TICH.md). Các ảnh này dùng dữ liệu mẫu, chế độ tại máy.

## Điều gì có thể làm phương án vốn thất bại?

Đăng nhập RM, chọn **SME0009 → Bắt đầu suy luận → Thử rủi ro**. Bước 4 cho Agent chọn thời điểm và mức độ rủi ro, quan sát kết quả rồi thử lại. Bước 5 tính ngưỡng giữ đệm và tìm kịch bản nặng nhất trong phạm vi đã định. Hỏi **Kịch bản nào tệ nhất?** trong chat để lấy lại số đã tính. Bản lưu trước 4.8 cần chạy lại nếu muốn có phần này.

Trong [lần gọi API thật](LIVE-TEST.md), cả hai kịch bản đều có đáy âm 5.668.028.816 đồng ở tuần 21. Nếu nhà cung cấp giữ hạn cũ, tiền bắt đầu âm ngay tuần 4. RM cần xác minh lịch trả trước tuần đó. Đây là hai giả định trên dữ liệu cuộc thi. Không có kết luận về khả năng xảy ra hay hạn mức được duyệt.

[Ảnh phát lại hai lựa chọn của AI](docs/images/v48-stress.png) · [Bản điện thoại](docs/images/v48-phone.png) · [Phương pháp và giới hạn](docs/PHAN-TICH.md) · [Công cụ tính](stress.py) · [Kiểm thử](tests/test_stress.py)

## Khi khách cần vốn cho một hoạt động khác ngành

Với `sme1339`, nhập “Mình cần mở quán cafe”. Trợ lý thấy hồ sơ là dịch vụ cho doanh nghiệp, [hỏi mở thêm hay chuyển ngành](docs/images/v46-sector.png), sau đó [tách chi phí của quán](docs/images/v46-coffee.png). Khi khách chỉ có xác nhận bằng lời, RM được cảnh báo để kiểm chứng. Dữ liệu ngành cũ vẫn giữ nguyên.

Chọn **Tiếp tục trao đổi** nếu phiếu đang tạm dừng. Nếu đã gửi, có thể chọn [Bổ sung thông tin](docs/images/v46-reopen.png) trước khi RM rà soát. Lần xác nhận tiếp theo sẽ tạo bản mới.

## Từ hai tin nhắn đến phiếu RM

Khách xác nhận gửi, RM nhận [bản tổng hợp](docs/images/v45-submit.png) kèm câu cần xác minh trước. Chọn **Xem bản tổng hợp** để xem nguồn theo lượt, phép tính, chứng từ và [bản PDF mẫu](docs/Tong-hop-phong-van-SME1339.pdf). Khi khách sửa tiền sẵn có từ 52 xuống 47 triệu, [bản thứ hai](docs/images/v45-update.png) cho biết phần thiếu tăng lên 240 triệu. RM xem lại được bản đầu và [nhật ký](docs/images/v45-history.png). [Khách mới](docs/images/v45-new-report.png) chỉ có lời khai. Việc rà soát phiếu và việc duyệt tư vấn là hai thao tác riêng biệt.

## Thử AI suy luận trên SME1091

Đăng nhập `rm`, chọn **SME1091** trên bảng tổng hợp rồi bấm **Bắt đầu suy luận**. Khi đã chọn hồ sơ, mục **AI suy luận** trên thanh bên đưa bạn về màn hình này. Khi mở hồ sơ, RM chỉ thấy đầu vào. Danh mục hiển thị các dự báo đã lưu còn hiệu lực. Hồ sơ chưa chạy có dấu gạch ngang ở cột nhu cầu vốn.

**Điều gì xảy ra sau khi bấm nút?** Ở chế độ trực tuyến, GPT chọn một [công cụ dự báo](analysis_tools.py) để kiểm tra thêm mức tập trung công nợ, áp lực thanh toán hoặc biên lợi nhuận. Máy chủ tính lại 26 tuần, đối chiếu điều kiện sản phẩm và so sánh các tổ hợp vốn. GPT đọc kết quả đã lọc, chọn phép thử ưu tiên và viết nhận định cho RM. Máy chủ thực hiện kiểm tra rủi ro rồi mới mở **Dòng tiền**, **Phương án vốn** và **Kết quả**.

Mỗi lượt bắt đầu lại từ dữ liệu hiện tại. Cùng dữ liệu và giả định sẽ cho cùng số dư và chi phí. Góc phân tích, thứ tự thử rủi ro và câu hỏi có thể thay đổi. [Xem lần chạy GPT thật](LIVE-TEST.md) hoặc [màn hình điện thoại](docs/images/v47-mobile.png).

![Màn hình tổng quan của hồ sơ](docs/images/v47-start.png)

- **Bắt đầu suy luận** lần lượt hiển thị từ bước 1 đến bước 5. Mỗi kết quả được giữ khoảng 2 giây để đọc. Chọn **Xem nhanh** để bỏ khoảng nghỉ cho phần còn lại của lượt này. Mỗi dấu tích và số liệu bên cạnh chỉ xuất hiện khi máy chủ đã trả kết quả. Có thể dừng trước khi máy chủ lưu ở bước 5. Yêu cầu AI đã gửi có thể vẫn tính phí.
- **Chạy từng bước** dừng ở từng kết quả để mở căn cứ và phép tính. Chọn **Chạy đến cuối** nếu muốn tự chuyển qua những bước còn lại.
- **Hồ sơ** mở phỏng vấn, trao đổi và chứng từ theo quyền của hồ sơ. **Chat với AI** ở cạnh tên doanh nghiệp. Nút ba chấm mở cập nhật số liệu, lịch sử và bảng 26 tuần.
- **Kết quả** hiện khi đã có phân tích. Trong bài thử có thể thay giả định, tính lại, tạo nháp, duyệt nội dung tư vấn rồi gửi cho khách.

[Xem tiến độ trên máy tính](docs/images/step-s1.png) · [Điện thoại](docs/images/step-phone.png) · [Menu hồ sơ](docs/images/v41-files.png) · [Kết quả](docs/images/v41-result.png)

## Một câu nói, hai cách hỏi

Gõ “Chị bán bún bò, muốn vay vốn.” trong hai phiên độc lập. Máy chủ quyết định cách hỏi theo mức thông tin đã liên kết và được phép dùng. Đề bài có sẵn hồ sơ cho tất cả 1.350 khách hàng. Tài khoản khách mới là tình huống tiếp nhận bổ sung của nhóm.

| Cổng khách | Cách AI hỏi trong lần thử | Phía chuyên viên |
|---|---|---|
| [khachmoi](docs/images/v44-khach-moi.png) | Chị đang cần vốn để chi khoản gì cho quán bún bò ạ? | Đăng nhập `rm` và chọn [Khách mới](docs/images/v44-rm-khach-moi.png) trên thanh bên. Chỉ có thông tin tự khai. |
| [sme1339](docs/images/v44-co-ho-so.png) | Chị bán bún bò song song với dịch vụ cho doanh nghiệp hay đã chuyển hẳn sang bán bún bò rồi ạ? | Chọn [SME1339](docs/images/v44-rm-co-ho-so.png). Cần làm rõ hoạt động mới. |

Với hồ sơ đã có đủ nhóm giấy tờ chung, thử `sme0007` vào **Phỏng vấn** để thấy câu mở đầu tập trung vào biến động thu chi. Xem [hai lượt API](docs/kiem-thu-api-44.json), [quy tắc và giới hạn](HANDOFF.md) cùng [kiểm thử phân luồng](tests/test_intake_routes.py). Màn hình ví dụ dùng bản phát lại của hai phản hồi API thật.

## AI hỏi theo hồ sơ và lời khai

Sau khi chủ hộ SME1339 đồng ý, trợ lý được biết ngành dịch vụ cho doanh nghiệp, thời gian hoạt động 10 tháng, hai nhân sự và tình trạng chứng từ. Hồ sơ đã có lịch sử giao dịch nhưng thiếu sao kê và báo cáo tài chính trong danh mục hồ sơ tín dụng. Hệ thống giữ riêng thông tin khách bổ sung.

**Thử khai khác ngành.** Gõ “Chị bán bún bò, muốn vay vốn.” Trợ lý sẽ làm rõ đây là công việc làm thêm hay chuyển ngành. Khi khách giải thích đang làm thêm, trợ lý có thể hỏi khoản vốn này dành cho hoạt động nào. [Xem hội thoại phía khách](docs/images/v43-khach.png).

![RM thấy ngành gốc, hoạt động khách vừa khai và lý do hỏi lại](docs/images/v43-khac-nganh.png)

**Thử đúng ngành trong phiên riêng.** Khách làm vệ sinh công nghiệp cho nhà máy, phải trả thầu phụ 287 triệu ngày 05/12 và hiện có 52 triệu. Xem [đối chiếu tại màn hình RM](docs/images/v43-doi-chieu.png) và [các câu thử đầy đủ](HANDOFF.md). Công việc cụ thể và kỳ nghiệm thu là dữ liệu tự khai trong ví dụ.

Ảnh giao diện phát lại phản hồi đã lưu từ API trên hai tài khoản thử. Câu mở đầu theo hồ sơ được tạo tại máy. **AI trực tuyến** cho biết GPT viết câu hỏi. **Từ hồ sơ**, **Tại máy** và **Mẫu dự phòng** cho biết hệ thống dùng dữ liệu và quy tắc cục bộ. Lời thoại có thể thay đổi theo từng lần chạy. Xem [prompt](prompts/interview.vi.md) và [kiểm tra đầu ra](interview_ai.py).

## Thử cuộc phỏng vấn với hai cửa sổ

1. Sau khi [khởi động](#setup), đăng nhập `rm`. Chọn **SME1339** từ nhóm hồ sơ demo. Chưa có lời khai thì màn hình chờ khách chia sẻ.
2. Mở [trang ứng dụng](http://127.0.0.1:8719/) bằng cửa sổ ẩn danh hoặc trình duyệt khác. Đăng nhập `sme1339`, đọc phạm vi chia sẻ, tích đồng ý và chọn **Bắt đầu trò chuyện**. Để cả hai cửa sổ cùng hiện trên màn hình.
3. Gửi lần lượt hai câu dưới đây. Khách có thể dùng cách nói khác, sửa một khoản hoặc bỏ qua câu chưa rõ.

> Tôi làm dịch vụ vệ sinh, cần vay 240 triệu để trả tiền hàng ngày 05/12. Tôi có sẵn 52 triệu.

> Tôi phải trả 287 triệu, khách sẽ trả 300 triệu ngày 29/12.

![Chuyên viên thấy các khoản tự khai, phép tính và câu cần xác minh](docs/images/v4-rm.png)

**RM thấy ngay** 287 triệu trừ 52 triệu còn thiếu **235 triệu**, thấp hơn mức muốn vay **5 triệu**. Tiền về sau ngày chi **24 ngày**. RM có thể hỏi thêm về bằng chứng khoản thu. Thử nhắn “Tôi nói nhầm, tiền có sẵn là 60 triệu” và kiểm tra phần thiếu giảm còn 227 triệu.

4. Khách chọn **Xem lại và gửi → Gửi chuyên viên**. RM chọn **Rà soát phiếu → Mở đối chiếu → Phân tích 26 tuần**. Với dữ liệu gốc, mức cần chuẩn bị là **279 triệu** sau đệm. Ba con số 240, 235 và 279 trả lời ba câu hỏi khác nhau. Lời khai được giữ riêng để tránh cộng hai lần.
5. Kiểm tra giả định giãn chi 30 ngày, thử trường hợp nhà cung cấp từ chối. RM kiểm tra nguồn trả, duyệt nội dung và **gửi** thì khách mới thấy tư vấn. Quyết định tín dụng nằm ngoài ứng dụng.

[Hội thoại trên điện thoại](docs/images/v4-talk.png) · [Đối chiếu](docs/images/v4-compare.png) · [Dự báo](docs/images/v4-forecast.png) · [Sau khi gửi](docs/images/v4-sent.png) · [Hai lượt thử GPT thật](docs/kiem-thu-api-4.json)

Ảnh phiên bản 4 lấy từ lần chạy hai vai bằng dữ liệu giả lập tại máy. Hai lượt gọi API thật được kiểm tra riêng tại hàm xử lý phỏng vấn. Câu hỏi trên giao diện có thể thêm ngày và số tiền để khách dễ kiểm tra. Bản 4.3 cho phép đối chiếu một phần ngay khi khách đồng ý. Dự báo 26 tuần của SME1339 chỉ hiện sau khi RM rà soát.

## Bốn hồ sơ trên một màn hình

Đăng nhập `rm` để mở **Hồ sơ demo**. Ba hồ sơ bắt buộc là SME0009, SME1091 và SME0007. Ca tự chọn là **SME1339**, hộ kinh doanh thiếu sao kê và báo cáo tài chính. SME1333 vẫn có trong toàn bộ danh mục. Chọn **Toàn bộ danh mục** để tìm trong 1.350 doanh nghiệp giả lập theo quyền và sự đồng ý hiện tại. Radar, danh sách chờ, hộp chọn hồ sơ và báo cáo CSV dùng chung nhóm. Bộ lọc tìm kiếm chỉ thu hẹp các hàng đang xem. Khi tải lại trang, giao diện trở về nhóm demo.

![Radar chỉ hiển thị bốn tình huống trình diễn](docs/images/v41-home.png)

## Phân tích ba hồ sơ bắt buộc

Đăng nhập `rm` rồi chọn **Danh mục SME → SME1091**. Màn hình mở đầu hiển thị nguồn dữ liệu và phạm vi sản phẩm. Chọn **Chạy từng bước**. **Bắt đầu suy luận** thực hiện cùng năm yêu cầu theo thứ tự. [Xem hướng dẫn và ảnh từng bước](docs/PHAN-TICH.md).

![Nhận định và câu hỏi dành cho RM](docs/images/v47-done.png)

Trong **Chat với AI**, câu trả lời chính và số liệu được in đậm. Khi có lập luận bổ sung, chọn **Xem căn cứ** dưới từng ý để đối chiếu.

![Trao đổi giữa RM và De Fuste](docs/images/analysis33-chat.png)

- Chọn một tuần để kiểm tra dòng tiền. Mở điều kiện của sản phẩm hoặc lý do loại một tổ hợp. Ở bước 4, GPT chọn giả định và có thể gọi thêm công cụ dựa trên kết quả lần đầu. Máy chủ tính mọi con số. Mở **Tùy chọn trợ lý** ở góc trên bên phải để xem chế độ đang dùng.
- Chọn **Lịch sử phân tích** để so sánh tối đa 8 bản đã lưu. Chọn **Mở bản đã lưu** nếu cần xem lại kết quả chi tiết còn hiệu lực từ phiên bản 4.7. Thử thêm một khoản chi 500 triệu đồng vào tuần 4 rồi hoàn tác. Chỉ số dư giả lập thay đổi. Cập nhật dự báo làm hết hiệu lực các trao đổi, nháp và tư vấn của kỳ cũ.
- **Kết quả** mở lại kết quả hoàn tất, cho phép nhập trần nguồn vốn, xem các phương án dự phòng và soạn tư vấn. Chưa có lượt hoàn tất thì có thể bắt đầu tại **AI suy luận**.

## Hỏi khách trước khi chốt tư vấn

Sau khi hoàn tất phân tích, mở **Hồ sơ → Trao đổi hồ sơ** để xem câu hỏi theo từng hồ sơ, chứng từ cần ưu tiên và lý do. Chọn **Gửi câu hỏi vào cổng SME**. Khách cũng có thể chủ động cung cấp dữ kiện. Chỉ dữ liệu được xác nhận trên biểu mẫu mới được chuyển sang chuyên viên. Chuyên viên kiểm tra mẫu, tính lại, duyệt nội dung và gửi. Xem [hướng dẫn có ảnh và kịch bản thử cho bốn ca](docs/TRAO-DOI.md).

Sau lần phân tích đầu tiên, khách thấy số dư, mức thiếu tiền, phần dự phòng và giấy tờ cần bổ sung. Số tiền cần chuẩn bị sau đệm có thể khác số tiền vay. Khuyến nghị cụ thể chỉ xuất hiện khi chuyên viên đã duyệt **và** gửi đúng bản tư vấn. Ngân hàng vẫn phải thẩm định riêng.

## Hồ sơ dự án

**Bản 4.0** · [BRD và bảng đối chiếu 11 mục nộp bài](docs/Y-TUONG.md) · [Quy trình và tiêu chí nghiệm thu](docs/LUONG-4.md) · [Ảnh hai vai](docs/images/v4-rm.png)

**Tài liệu lịch sử** · Các tệp Vốn Kịp dưới đây mô tả bản cũ. Khi nộp bài, dùng phần đối chiếu ở cuối BRD 4.0.

[BRD](docs/ho-so/02-BRD-Von-Kip.docx) · [Quy trình trước và sau](docs/ho-so/03-Quy-trinh-As-Is-To-Be.pdf) · [Use case và tiêu chí nghiệm thu](docs/ho-so/04-Use-Cases-User-Stories.docx) · [11 màn hình](docs/ho-so/05-Giao-dien-va-hanh-trinh.pdf) · [Sơ đồ tuần tự](docs/ho-so/06-So-do-tuan-tu.pdf)

[Đặc tả API](API.md) · [Hướng dẫn và mẫu prompt](PROMPT.md) · [Lược đồ OpenAPI](openapi.json)

**Đối chiếu kết quả** bằng cách chạy lệnh dưới đây từ thư mục có dữ liệu đề. Lệnh đọc dữ liệu gốc, in số liệu từng tình huống, độ nhạy của đệm và mô hình lợi ích ngân hàng. Không đọc phiên đăng nhập hay gọi GPT.

~~~powershell
py -3.11 reproduce.py
~~~

[Mã tái lập](reproduce.py) và [báo cáo kiểm chứng](docs/DOI-CHIEU.md) tách kết quả giả lập khỏi các giả định kinh tế. [Sơ đồ quy trình và tương tác](docs/LUONG-4.md) chỉ rõ trách nhiệm của RM, AI và máy chủ.

## Có cần ứng đủ 4,035 tỷ đồng?

SME1091 là một doanh nghiệp cơ khí có lãi. Công ty phải chi ngày 19/12/2026 nhưng dự kiến đến 11/02/2027 mới thu được hóa đơn HĐ_01. Từ tuần 3, số dư dự báo chuyển sang âm.

![SME1091 bắt đầu thiếu ở tuần 3, thiếu lớn nhất 3,158 tỷ, âm 8 tuần và cần 4,035 tỷ sau đệm](docs/images/nhu-cau.png)

| Phương án minh họa trong 55 ngày | Tiền cần ứng | Tổng chi phí |
|---|---:|---:|
| Bao thanh toán toàn bộ nhu cầu qua P-VPB-FACT | 4.035.000.000 đ | 99.437.877 đ |
| Thu sớm 2 tỷ với chiết khấu 1%, ứng phần còn thiếu | 2.055.000.000 đ | 70.643.082 đ |

**Chênh lệch 28.794.795 đồng** đã tính cả chiết khấu. Phương án thứ hai phụ thuộc vào việc bên mua đồng ý trả sớm và phần hóa đơn còn lại đủ điều kiện tài trợ. [Xem cách tính và điều kiện](docs/DEMO.md#chi-phi).

**Điểm RM cần xác minh** là hồ sơ ghi 5,519 tỷ đồng công nợ đã xác nhận, trong khi 10 hóa đơn xác nhận còn dư tổng cộng khoảng 24,455 tỷ đồng. Hai số có thể khác phạm vi. GPT gợi ý hỏi lại bên mua và chọn thử kịch bản tiền về chậm. Bộ tính cho thấy chậm hai tuần làm số tuần âm tăng từ 8 lên 10.

> “Những hóa đơn nào thuộc phạm vi tài trợ và bên mua dự kiến thanh toán các hóa đơn đó khi nào?”
>
> [Câu hỏi GPT gợi ý cho RM trong lần thử SME1091](docs/images/sme1091.png)

**Doanh nghiệp** có thể hỏi nguyên nhân thiếu tiền từng tuần, xem chứng từ cần bổ sung và nhận tư vấn đã được kiểm tra. **Ngân hàng** có thể dùng [Radar vốn](docs/images/radar.png) để chọn hồ sơ cần liên hệ, nhận diện nguồn trả chưa rõ và theo dõi việc kiểm tra hồ sơ. Thời gian RM tiết kiệm được và tỷ lệ hồ sơ đầy đủ ngay lần đầu là hai chỉ số cần đo khi thí điểm.

Dữ liệu Hack4Biz vòng 2, chủ đề 1 gồm 1.350 hồ sơ giả lập, dự báo 26 tuần và 25 sản phẩm. Mốc đánh giá là 03/12/2026. Tên trên giao diện chỉ để minh họa. Lãi, phí và điều kiện trong các ví dụ dùng cho bài thi.

## Nếu nhà cung cấp cũng cho giãn chi thì sao?

Mở **SME1091 → Chạy tại máy → So sánh phương án**. Mô phỏng thu sớm tối đa 2 tỷ với chiết khấu 1%, giãn khoản chi 4.797.033.000 đồng thêm 30 ngày miễn phí, không bổ sung vốn chủ. Bộ tính thử 50 tổ hợp. Chỉ 10 giữ được đệm trong cả 26 tuần, kể cả sau khi hoàn trả gốc và phí.

| Điều kiện thực sự đạt được | Vốn ứng | Chi phí trực tiếp |
|---|---:|---:|
| Thu sớm và giãn chi | 1.518.000.000 đ | **57.409.342 đ** |
| Bên mua không trả sớm, vẫn giãn chi | 3.498.000.000 đ | 86.204.137 đ |
| Nhà cung cấp không giãn chi, vẫn thu sớm | 2.055.000.000 đ | 70.643.082 đ |
| Cả hai từ chối | 4.035.000.000 đ | 99.437.877 đ |

![Kết quả sàng lọc, đồ thị sau tổ hợp và phương án dự phòng của SME1091 ở chế độ cục bộ](docs/images/analysis-v3.png)

**Phân tích trực tuyến · Có phí** dùng tối đa ba yêu cầu. Sau bước chọn công cụ, GPT nhận dữ kiện đã lọc và kết quả sàng lọc, chọn thứ tự kiểm tra, nêu điều có thể khiến phương án thất bại và soạn câu hỏi xác minh. Máy chủ chạy các phép thử, kết hợp hai rủi ro độc lập đầu tiên nếu có và tìm phương án thay thế. **Hỏi AI về kết quả** điền một câu hỏi vào chat để RM sửa trước khi gửi. Ảnh trên dùng bộ tính cục bộ. Kiểm thử GPT phiên bản 3 dùng mô phỏng ở ranh giới SDK.

**Thử dữ liệu mới** bằng cách đặt giãn chi về 0, tính lại, chọn **Cập nhật số liệu → Thêm khoản chi → Tuần 4 → 500 triệu → Lưu dữ liệu**. Mục Chờ xem xét sẽ có cảnh báo. Bấm **Bắt đầu suy luận** để tính với dữ liệu mới. Chọn **Hoàn tác lần cuối** trong cùng cửa sổ để phục hồi số liệu. Việc hoàn tác vẫn cần RM tạo và duyệt tư vấn mới.

![Phát sinh chi làm nhu cầu chuyển từ 4,035 lên 4,535 tỷ đồng](docs/images/changed-v3.png)

**Giới hạn phép tìm kiếm** · Mỗi tổ hợp có tối đa một khoản vay đủ điều kiện và đúng phạm vi. Vốn chủ thử ở mức 0, một nửa trần, trần và mức cần nếu thấp hơn trần. Vốn chủ giữ hết kỳ. Giãn chi thử 0 hoặc số ngày nhập, giới hạn trong 26 tuần. Thu sớm thử 0, 25%, 50%, 75% và 100% trần trên hóa đơn khớp với dự báo, giảm tương ứng số tiền đến hạn và tài sản dùng cho bao thanh toán. Chỉ xếp hạng trong các mức đã thử. Ưu tiên tổng lãi, phí cuối kỳ và chiết khấu thấp nhất, sau đó vốn chủ và khoản vay nhỏ hơn. Chưa tính chi phí cơ hội vốn chủ hoặc phí giãn chi. Số dư tuần không chứng minh khả năng thanh toán đúng giờ trong ngày. Nguồn trả chưa khớp phải xác minh riêng.

[Bộ tìm tổ hợp và kiểm tra rủi ro](advisor.py) · [Theo dõi nguồn](monitor.py) · [Kiểm thử cập nhật và thu hồi bản cũ](tests/test_review.py)

## Hỏi tiếp để thử xem kết luận có thay đổi

Đăng nhập RM, mở SME1091 rồi vào **Chat với AI**. Dùng hai câu hỏi liên tiếp trong cùng một hồ sơ.

1. “Nếu thu sớm 2 tỷ với chiết khấu 1% thì có lợi không? Phân tích rủi ro và cách đàm phán với bên mua.”
2. “Nếu họ đòi 2,5% thì sao? So với lúc trước tôi nên thương lượng thế nào?”

Trợ lý giữ số tiền 2 tỷ từ lượt trước và tính lại. Tổng chi phí mới là **101.382.397 đ**, cao hơn ứng toàn bộ 1.944.520 đ. Với phí thu cuối kỳ và các giả định trên, mức chiết khấu cao nhất còn rẻ hơn trong dải thử 0–3% là **2,40%**, bước 0,01 điểm phần trăm. Xem từng căn cứ bằng **Xem căn cứ** và kiểm tra trực tiếp thanh trượt bằng **Mở mô phỏng này**.

[Ảnh hiển thị phản hồi GPT đã lưu từ kiểm thử](docs/images/chat-gpt.png) · [Hai biến cố xảy ra đồng thời](docs/images/chat-stress.png) · [Kiểm thử ngưỡng và hội thoại](tests/test_dialogue.py)

Khi RM hỏi “Nếu vừa trễ 2 tuần vừa chỉ thu được 70%?”, hệ thống tách riêng từng thay đổi rồi tính cả hai trên cùng một khoản thu. Ngày thu đổi một lần, phần tiền về chỉ tính một lần. Kết quả trên SME1091 là 10 tuần âm và số dư cuối kỳ 801.949.000 đ. Đây là phép thử riêng trên dự báo gốc.

## Testing

Ba hồ sơ đầu do đề quy định. Nhóm chọn thêm SME1339 để thử tiếp nhận hộ kinh doanh ít chứng từ, cần vốn ngay tuần đầu. Bấm vào mã để xem ảnh kết quả. Các con số là dự báo và mô phỏng trên dữ liệu mẫu.

| Đầu vào và vấn đề | Kết quả tính | Hành động và căn cứ |
|---|---|---|
| [SME0009](docs/images/v4-SME0009.png) · Thị trường. Doanh nghiệp phân phối phải nhập hàng trước khi thu tiền. | Âm 17 tuần từ tuần 4. Mức thiếu lớn nhất 4.959.512.000 đ, cần 5.306.000.000 đ sau đệm. P-MB-WC tốn 238.232.132 đ trong 130 ngày. P-VPB-REV tốn 275.650.334 đ trong 132 ngày. | MB rẻ hơn 37.418.202 đ. VPBank dự kiến sẵn tiền sớm hơn hai ngày, cần giảm phí và lãi hơn mức chênh để rẻ hơn nếu giữ các điều kiện khác. Cần xác minh nguồn trả cụ thể tuần 21. Giãn chi 30 ngày có thể giảm nhu cầu còn 4.806.000.000 đ. |
| [SME1091](docs/images/v4-SME1091.png) · Chỉ VPBank. Hóa đơn dự kiến thu muộn hơn hạn chi. | Tuần 4 âm 3.157.704.000 đ. Sau đệm cần 4.035.000.000 đ. P-VPB-FACT có thể bù đủ từ 18/12/2026. P-VPB-OD-HDDT chỉ bù 500 triệu đồng. | Kiểm tra HĐ_01 và ngày thu 11/02/2027. Thử thu sớm 2 tỷ đồng để giảm chi phí như ví dụ trên. Nếu chưa xác nhận được thì chưa chốt phương án. |
| [SME0007](docs/images/v4-SME0007.png) · Thị trường. Biên gộp 15,24% thấp hơn chi phí vận hành 25,14% doanh thu. | EBITDA âm cả 12 tháng. Dòng tiền âm 23 tuần, chưa hồi phục đến tuần 26. Nhu cầu sau đệm là 3.349.000.000 đ. | **Chưa nên vay để bù lỗ.** Khoản vay sẽ phát sinh thêm chi phí khi hoạt động chưa tạo đủ tiền trả. Rà soát giá vốn, giảm chi phí và lập lại lịch thu nợ trước khi đánh giá lại. |
| [SME1339](docs/images/v4-compare.png) · Chỉ VPBank. Khoản chi 287 triệu, có sẵn 52 triệu theo lời khai. | Thiếu riêng 235 triệu trong 24 ngày. Dự báo gốc âm 3 tuần từ tuần 1, cần 279 triệu sau đệm. | Có thể giữ đệm nếu giãn chi 286.954.000 đ thêm 30 ngày miễn phí. Nếu bị từ chối, kiểm tra thấu chi 279 triệu trong 19 ngày, chi phí 2.962.751 đ và nguồn trả tuần 4. |

### Ví dụ bổ sung về trao đổi chứng từ, gồm cả hồ sơ cũ SME1333

Các câu trả lời bên dưới là giả định bổ sung của nhóm. Chạy `python -m pytest -q tests/test_exchange.py` để kiểm tra cả phần phân quyền. Chạy `python reproduce.py` để đối chiếu ca tự chọn trên 1.350 hồ sơ.

| Hồ sơ | Đầu vào trong trao đổi | Kết quả cần kiểm tra |
|---|---|---|
| SME0009 | Khai một hóa đơn 6 tỷ đã nằm trong dự báo ngày 22/04/2027. | Với giả định được giãn chi 30 ngày, gốc và phí của phương án kết hợp là 5.021.782.816 đ. Không cộng thêm 6 tỷ. Đổi ngày thu sang 23/04 thì loại khoản vay dự kiến đáo hạn 22/04. |
| SME1091 | Thử thu sớm 2 tỷ với chiết khấu 1%, giãn chi 30 ngày miễn phí, sau đó từ chối từng điều kiện. | Chi phí thấp nhất trong các mức đã thử là 57.409.342 đ. Nếu không thể thu sớm lẫn giãn chi, mức này lên 99.437.877 đ. Chỉ xét VPBank. |
| SME0007 | Thử tiết giảm 20% chi phí hoạt động. | Tiết kiệm 116.538.200 đ/tháng, vẫn dưới mức giảm ước tính 229.460.657 đ/tháng để lãi gộp bù chi phí. Không khuyến nghị vay bù lỗ. |
| SME1333 | Hộ kinh doanh xác nhận góp thêm 1 triệu đầu kỳ. | Từ 0 tổ hợp giữ được đệm sang phương án 361 triệu, phí 3.833.523 đ. Đáy mới 30.325.000 đ. Nguồn trả tuần 4 vẫn cần chứng từ. |

### Các trường hợp dễ tư vấn sai

- **Không cần vốn** · SME0024 có số dư thấp nhất 1.550.232.000 đ, cao hơn đệm 149.793.000 đ. Nhu cầu bằng 0, ứng dụng tiếp tục theo dõi.
- **Thiếu dữ liệu hoặc thu không đủ** · Bộ tính từ chối chuỗi thiếu tuần. Nếu SME1091 chỉ thu 70% hóa đơn đã đối chiếu, số dư cuối tuần 26 còn 801.949.000 đ, dưới đệm.
- **Chưa được phép gửi** · Máy chủ chặn gửi trước duyệt, duyệt lại bản cũ, truy cập hồ sơ ngoài quyền và việc dùng kết quả nếu khách rút đồng ý khi đang phân tích.
- **GPT trả lời sai hoặc không khả dụng** · Loại câu hứa cấp tín dụng, chứng cứ ngoài dữ liệu và phép thử ngoài danh sách. Khi lỗi API, thiếu khóa hay hết lượt, giao diện ghi rõ chế độ cục bộ.

**922 kiểm thử tự động đã đạt** trên bộ dữ liệu được cung cấp. Trong đó có 50 trường hợp dòng tiền và 684 cặp hồ sơ – sản phẩm so với đáp án luyện tập, gồm cả lý do loại. 188 kiểm thử còn lại gồm [34 bài kiểm tra rủi ro và tính lại độc lập](tests/test_stress.py), [5 bài kiểm tra thời điểm gọi công cụ](tests/test_on_demand.py), [16 trường hợp nhận diện hoạt động và bổ sung phiếu](tests/test_resume.py), [15 trường hợp tổng hợp và truy vết](tests/test_reports.py), [7 bài phân luồng và nâng cấp](tests/test_intake_routes.py), [10 bài về bối cảnh hồ sơ](tests/test_business_context.py), [19 bài phỏng vấn](tests/test_interview.py), [29 trường hợp về hội thoại và kiểm tra đầu ra](tests/test_interview_ai.py) cùng các bài kiểm tra toàn bộ 1.350 hồ sơ, các ca minh họa, quyền truy cập, phép thử nhiều lượt, định dạng và nội dung phản hồi GPT. Các bài này không đánh giá đáp án ẩn, độ chính xác tư vấn thực tế hay hiệu quả kinh doanh.

[Kiểm thử dòng tiền và sản phẩm](tests/test_core.py) · [Kiểm thử API và phân quyền](tests/test_api.py) · [Kiểm thử phản hồi GPT giả lập](tests/test_planner.py) · [Các đợt kiểm tra API thật](LIVE-TEST.md)

<a id="ai"></a>

## AI, bộ tính và chuyên viên làm gì?

| Bước | Trách nhiệm | Bằng chứng |
|---|---|---|
| 1. Kiểm tra quyền | Máy chủ kiểm tra vai trò, hồ sơ đang mở, đồng ý sử dụng dữ liệu và phiên bản hồ sơ. | [Phân quyền](store.py#L49) · [Rút đồng ý](app.py#L182) |
| 1b. Phỏng vấn hộ kinh doanh | Nhận lời khai tự do, tách số và ngày, dùng GPT viết câu hỏi khi bật trực tuyến và giải thích riêng cho RM. | [Phỏng vấn](interview.py) · [Bằng chứng API](docs/kiem-thu-api-43.json) |
| 2. Dự báo | Python cộng thu, trừ chi từng tuần, tách số tiền thiếu khỏi đệm rồi tìm khoản thu có thể trả nợ. | [Dòng tiền](engine.py#L75) · [Nguồn trả](engine.py#L124) |
| 3. So sánh | Bộ quy tắc lọc đúng phạm vi, áp 10 điều kiện ở Phụ lục A rồi xét số tiền, ngày nhận, kỳ hạn và chi phí. | [Điều kiện](rules.py) · [Xếp hạng](engine.py#L164) |
| 4. Xác minh | Khi bật GPT, mô hình nhận dữ kiện đã lọc, đề xuất câu hỏi cho RM, chọn phép thử và hướng tư vấn. Máy chủ kiểm tra đầu ra rồi chạy phép tính. Chat ưu tiên thông số tuần, số tiền và tỷ lệ đã nhận diện từ câu hỏi. | [Prompt](PROMPT.md) · [Phân tích](agent.py#L125) · [Chat](dialogue.py#L288) |
| 5. Duyệt và gửi | RM kiểm tra nguồn, duyệt nội dung rồi gửi đúng phiên bản vào cổng SME. Khách có thể chuyển giả định mới để RM xem lại. | [Luồng bằng ảnh](docs/DEMO.md#duyet) · [Kiểm soát gửi](app.py#L282) · [Kiểm thử hai vai trò](tests/test_api.py#L37-L59) |

**RM duyệt nội dung tư vấn.** Ứng dụng không phê duyệt tín dụng, ký hợp đồng, chuyển tiền hay giải ngân.

<a id="setup"></a>

## Cài đặt và chạy trên Windows

1. Nếu dùng ZIP, giải nén cả thư mục trước khi chạy. Nếu lấy từ Git, đặt dữ liệu theo [hướng dẫn](data/README.md) trước khi khởi động. Máy cần Python 3.11, trình duyệt hiện đại và Internet trong lần đầu tải thư viện. Bản đã thử dùng Python 3.11.
2. Mở `Chay.cmd`. Trình khởi động tạo môi trường Python riêng khi cần, mở danh sách tài khoản bằng Notepad và mở [giao diện](http://127.0.0.1:8719/). Giữ cửa sổ máy chủ chạy trong lúc sử dụng. Dừng bằng Ctrl+C.
3. Nếu máy chủ đã chạy, mở `Tai-khoan.cmd` để xem mật khẩu sinh riêng trên máy. Dùng `rm` xem toàn danh mục, `rm-vpb` xem nhóm chỉ VPBank. Mở cửa sổ ẩn danh hoặc hồ sơ trình duyệt khác nếu đăng nhập thêm `sme1091`, `sme0009`, `sme0007`, `sme1339` hoặc `sme1333`. Các tab cùng trình duyệt dùng chung phiên.
4. Khi có khóa API và còn lượt, giao diện tự chọn **AI trực tuyến** cho RM và SME. Có thể chọn **Tùy chọn trợ lý → Dùng tại máy** để dùng bộ tính và chat theo quy tắc mà không gọi OpenAI. Trình duyệt ghi nhớ lựa chọn theo tài khoản trong tab hiện tại. Nếu chưa có khóa hoặc đã hết lượt, ứng dụng dùng chế độ cục bộ.
5. Mở `Kiem-thu.cmd` để chạy bộ kiểm thử cục bộ. Dữ liệu kiểm thử tách riêng khỏi phiên làm việc.

Dòng lệnh thay thế, chạy từ thư mục dự án

```powershell
py -3.11 setup_local.py --no-browser
py -3.11 setup_local.py --accounts
py -3.11 setup_local.py --tests
```

Chạy trên macOS/Linux bằng Python 3.11, tạo môi trường với `python3 -m venv .venv`, cài bằng `.venv/bin/python -m pip install -r requirements.txt`, sau đó dùng `.venv/bin/python run.py --no-browser`. Mở danh sách tài khoản bằng trình soạn thảo cục bộ. Tùy chọn mở Notepad dành cho Windows. Chỉ bản Windows đã được kiểm tra trên trình duyệt.

## Thử luồng tư vấn

- Đăng nhập RM, tìm **SME1091**, xem **Dòng tiền → Xem bằng chứng**. Chọn **Thu trễ 2 tuần** và so với dự báo gốc.
- Vào **Phương án vốn**, thử thu sớm 2 tỷ đồng, chiết khấu 1%. Xem trần ứng còn lại và chi phí. Tạo nháp theo mô phỏng. Kiểm tra nội dung và chứng cứ, đánh dấu đã kiểm tra, duyệt rồi gửi vào cổng SME. Có thể trả lại bản nháp.
- Đăng nhập **sme1091** ở phiên thứ hai. Trước khi gửi, khách chỉ thấy thông tin tài chính của mình và giấy tờ. Sau khi gửi, làm mới để đọc bản đã duyệt. Khách thử hỏi “Vì sao tuần 4 thiếu tiền?” rồi “Nếu xin giãn nợ thì sao?”. Chuyển giả định cho RM để kiểm tra, mở lại ở mục **Chờ xem xét**.
- Để thử quyền dữ liệu, khách có thể rút đồng ý. Hành động này xóa kết quả phân tích, yêu cầu đang chờ, bản nháp và bản tư vấn đã gửi cho hồ sơ đó. Cấp lại quyền sẽ cần tạo tư vấn mới.

## GPT, chi phí và quyền riêng tư

Chỉ cần một khóa OpenAI API cho tính năng GPT. **Không đặt khóa trong JavaScript, Git, ảnh chụp hoặc chat.** Mở `Thiet-lap-key.cmd` để sửa tệp riêng trên máy. Mẫu không chứa bí mật nằm trong `.env.example`. Biến môi trường của tiến trình có độ ưu tiên cao nhất.

- `OPENAI_API_KEY` để trống khi dùng cục bộ. `OPENAI_MODEL` mặc định là `gpt-6.2-sol`. Xem [mô hình](https://developers.openai.com/api/docs/models/gpt-6.2-sol) và [giá API](https://developers.openai.com/api/docs/pricing).
- `VK_CALL_LIMIT` là tổng số lượt được phép trong cơ sở dữ liệu phiên hiện tại, mặc định 6, đặt 0 để khóa. Đây là số lượt, không phải ngân sách tiền tệ. Một yêu cầu lỗi đã giữ lượt vẫn được tính để tránh tự động thử lại. Đóng rồi mở lại ứng dụng vẫn giữ số lượt. Thay cơ sở dữ liệu phiên tạo một bộ đếm riêng.
- Tài khoản RM xem số lượt còn lại trong **Tùy chọn trợ lý** ở góc trên bên phải. Khi kiểm tra kết nối, ứng dụng nhắc RM nếu còn tối đa năm lượt. Đây là giới hạn cài trong ứng dụng và độc lập với số dư OpenAI. Muốn bật lại, chọn **Dùng AI trực tuyến**. Một phiên phân tích đầy đủ có tối đa ba yêu cầu API. Mỗi tin chat đủ điều kiện có tối đa một yêu cầu. Đọc lại kịch bản nặng nhất dùng kết quả nội bộ. Mở kết quả đã lưu, xem báo cáo hoặc chạy kiểm thử thông thường không gọi GPT. Khi hết lượt ứng dụng dùng bộ tính nội bộ. Phân tích lại sẽ thay thế kết quả đang lưu trên hồ sơ và xóa bản nháp.
- Đợt thử đầu ngày 14/12/2026 đã dùng 6 lượt. 4.484 token vào và 640 token ra, giá Standard 2 và 10 USD/triệu token tương ứng, ước tính 0,015368 USD. Xem [nhật ký thử](LIVE-TEST.md). Hạn mức trên máy phát triển được cấu hình riêng. Không có khóa, phiên làm việc, mật khẩu hay kết quả riêng trong bản ZIP. Trên máy mới bộ đếm bắt đầu từ 0.
- `Kiem-thu.cmd` dùng dữ liệu kiểm thử tách biệt. Riêng `live_check.py` là công cụ thử **có tính phí** theo yêu cầu thủ công, có thể ghi đè kết quả phân tích và dùng lượt. Không cần chạy công cụ đó để sử dụng dự án.

Bản cài mới lưu tài khoản demo, khóa cấu hình và trạng thái tại `.private/`, có thể chỉ định thư mục khác qua `VK_PRIVATE`. Bản phát triển tại máy đã thiết lập dùng thư mục riêng `work/vonkip-private` ngoài dự án. Không chia sẻ thư mục này. Mật khẩu demo và khóa cấu hình trong tệp riêng là văn bản rõ trên máy. Dữ liệu đăng nhập trong SQLite được băm scrypt, cookie phiên HttpOnly, SameSite Strict hết hạn sau 8 giờ. Ứng dụng chỉ lắng nghe trên 127.0.0.1. Không công khai máy chủ lên Internet.

## Phương pháp và giả định

- Mỗi số dư cuối tuần bằng số dư trước cộng thu trừ chi từ `weekly_cashflow_forecast`. Số dư ban đầu lấy từ `tien_kha_dung_vnd`. Không cộng lại từng hóa đơn hoặc hạn mức chưa rút vào dự báo gốc. Đếm tất cả các tuần âm trong 26 tuần, lấy tuần đầu tiên có số dư không âm sau khi âm làm mốc phục hồi ban đầu.
- Thiếu hụt thực tế theo dự báo bằng phần âm của số dư thấp nhất. Đệm bằng 14/30 chi phí vận hành tháng, làm tròn nghìn, tối thiểu 30 triệu đồng. Hai tuần dự trữ giúp chịu chậm thu ngắn hạn, mức sàn bảo vệ hồ sơ có chi phí tháng thấp. Nhu cầu bằng đệm trừ số dư thấp nhất, chặn dưới tại 0 và làm tròn lên triệu đồng. Đệm là giả định của nhóm.
- Dấu hiệu lỗ cơ cấu khi tỷ lệ chi phí vận hành vượt biên gộp trên 0,5 điểm phần trăm và nhu cầu lớn hơn chi phí vận hành một tháng. Ngưỡng này tránh phản ứng với chênh lệch nhỏ. Khi có dấu hiệu này hoặc chưa thấy phục hồi, ứng dụng ưu tiên kiểm tra hoạt động và nguồn tiền. Nhu cầu dự báo không đồng nghĩa với số tiền nên vay.
- `rules.py` áp phạm vi ở mục 5 và 10 nhóm điều kiện Phụ lục A. Hồ sơ thị trường so danh mục thị trường có phương án VPBank. Hồ sơ chỉ VPBank lấy mọi sản phẩm của VPBank trong hai danh mục. Danh sách loại có lý do. Xếp phương án đủ tiền, đúng hạn chi và trong kỳ hạn trước, sau đó theo tổng chi phí và số ngày xử lý. Khoản chỉ đủ bù một phần hiện riêng.
- Lãi phí ước tính bằng số tiền nhân với tổng của phí một lần và lãi năm theo số ngày thực dùng chia 365. Dùng lãi hạn mức sẵn có nếu áp dụng. Sản phẩm khác nội suy trong dải lãi ở mức 15%, 55%, 85%, 100%, 100% theo nhóm CIC 1–5, cộng 10 điểm phần trăm nếu dưới 36 tháng hoạt động, tối đa 100%. Đây là giả định so sánh rủi ro, không phải bảng giá khách hàng. Giả định nhận tiền khi có thể, riêng khoản phải thu và chuỗi cung ứng chờ tới ít nhất một ngày trước hạn chi nếu xử lý kịp.
- Nguồn trả được tìm theo hóa đơn, đơn hàng, vụ mùa trong tuần phục hồi. Ưu tiên hóa đơn đã xác nhận khớp giá trị hồ sơ. Nếu chưa xác định được nguồn, mốc đầu tuần phục hồi chỉ dùng để so sánh chi phí. Cần chứng từ và kiểm tra đủ gốc, chi phí trước khi đề xuất. Khi mô phỏng trễ thu, dùng hóa đơn khớp hoặc toàn bộ thu tuần phục hồi và ghi rõ giả định.
- Thu sớm trừ chiết khấu, trừ phần đã thu khỏi hóa đơn đến hạn, kiểm tra mức ứng theo phần còn lại và xem lại đệm sau khi trả. Giãn chi giả định không phí, vốn chủ không rút lại trong kỳ. Các kịch bản trên trang Dòng tiền độc lập. Trong chat, RM có thể kết hợp thu trễ và thu một phần trên cùng khoản thu. Chỉ phương án thu sớm có nút đưa trực tiếp vào bản nháp.

## Kiến trúc và giới hạn

Giao diện HTML/CSS/JavaScript trong `static/` gọi FastAPI trong `app.py`. `engine.py` đọc SQLite gốc ở chế độ chỉ đọc. `store.py` lưu trạng thái phiên, đồng ý, nhật ký và các lượt gọi. `agent.py` lọc đầu vào, nhận kế hoạch JSON, chọn công cụ và ghép số liệu từ bộ tính. Xem [đặc tả API](API.md), [OpenAPI](openapi.json) và [tài liệu prompt](PROMPT.md).

Máy chủ kiểm tra thay đổi tệp SQLite mỗi 5 giây và khi truy cập API có xác thực. Giao diện đang mở kiểm tra phiên bản mỗi 6 giây. Các điều chỉnh dùng sổ riêng của sandbox, lưu qua lần khởi động sau. Khi nguồn thay đổi, hệ thống đánh dấu các hồ sơ bị ảnh hưởng để RM phân tích lại. Thay đổi danh mục sản phẩm khiến các phân tích liên quan hết hiệu lực. Chỉ khi RM yêu cầu, Agent mới chạy bộ công cụ. Giữ nguyên bộ mã, phạm vi và kỳ đánh giá khi cập nhật nguồn. Không tự tiêu lượt GPT. Bản nháp, tư vấn cũ trong cổng và ngữ cảnh chat hết hiệu lực khi số liệu đổi. Rút đồng ý cũng xóa điều chỉnh giả lập của hồ sơ. Hệ thống chưa tự nhận giao dịch mới từ ngân hàng. Mô phỏng trong chat chạy theo câu hỏi và hồ sơ đang mở. Trợ lý chỉ giữ thông số và từ khóa đã lọc của lượt liền trước để giải quyết câu hỏi nối tiếp. Trợ lý có thể hiểu sai câu phức tạp, vì vậy cần đối chiếu giả định và nguồn dữ liệu. Trong phần Phỏng vấn, mô hình có thể soạn câu hỏi trực tiếp cho khách sau khi qua kiểm tra. Lý do hỏi chỉ hiển thị cho RM.

Đây là MVP cho dữ liệu giả lập. CIC, việc nộp chứng từ và kênh gửi tư vấn được mô phỏng. Chưa tích hợp hệ thống ngân hàng, chưa có tải tệp thật, nhận dạng chứng từ hay giao dịch. Các ca dữ liệu sẵn có giả định đã có quyền truy cập ban đầu. Phỏng vấn yêu cầu khách đồng ý chia sẻ trước khi nhận câu trả lời. Người dùng có thể rút quyền. Duyệt nội dung tư vấn là bước riêng của RM. Không phê duyệt tín dụng, ký hợp đồng hoặc chuyển tiền. Trước triển khai thực cần quản lý danh tính, bảo mật khóa, mã hóa lưu trữ, quy trình đồng ý thực tế, kiểm soát nhà cung cấp và thẩm định mô hình.
