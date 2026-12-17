# De Fuste · Nhật ký thử API trên dữ liệu giả lập

## 4.8.0 · Phản hồi hai lượt thử rủi ro SME0009 ngày 16/12/2026

Một phiên `agent.review` trực tuyến dùng ba yêu cầu thật, tổng 2.806 token vào và 260 token ra theo bảng `calls`. Cả ba thành công. Kiểm thử dùng hồ sơ mẫu mặc định trong bộ nhớ. Dữ liệu hồ sơ của RM không bị ghi đè.

| Phép thử | Tuần thu | Trễ | Thu | Tăng chi | Điều kiện | Tuần đầu âm | Số tuần âm | Đáy | Hụt đệm |
|---|---|---|---|---|---|---|---|---|---|
| AI đề xuất | 21 | 1 tuần | 100% | 0% | Giữ hạn chi cũ | 4 | 2 | −5.668.028.816 đ | 6.013.876.816 đ |
| AI gọi `stress_cashflow` sau khi nhận kết quả | 21 | 1 tuần | 100% | 0% | Vẫn giãn được chi | 21 | 1 | −5.668.028.816 đ | 6.013.876.816 đ |

Hai đáy trùng nhau ở tuần 21. Mất giãn chi làm xuất hiện thêm một tuần âm ngay từ tuần 4. Máy chủ kiểm tra 104 trường hợp cực đoan, mức thiếu thực tế lớn nhất là 15.552.793.816 đồng, cần 15.898.641.816 đồng để đủ đệm. Giả định này kết hợp mất tiền thu tuần 21, tăng chi 30% suốt kỳ, giữ hạn chi cũ và vốn vay về muộn một tuần.

[Ảnh máy tính](docs/images/v48-stress.png) và [ảnh điện thoại](docs/images/v48-phone.png) chụp khi phát lại hai bộ tham số thật trên giao diện với tài khoản tạm. Trình duyệt tính lại ở máy chủ và không gọi thêm API. Xem `test_replay_real_parameters` trong [bộ kiểm thử](tests/test_stress.py).

## 4.7.0 · Chọn công cụ cho SME1091 ngày 15/12/2026

Thử trực tiếp hàm `agent.review` ở chế độ trực tuyến với bản ghi giả lập mặc định trong bộ nhớ. Hai yêu cầu thật dùng tổng cộng 1.497 token đầu vào và 184 token đầu ra. Không ghi kết quả thử vào hồ sơ đang làm việc.

- GPT gọi `forecast_collections`. Công cụ ghi nhận khoản phải thu lớn nhất 5.519.000.000 đ trong tổng 25.159.472.000 đ.
- Bộ tính xác định nhu cầu gồm đệm 4.035.000.000 đ, thử 50 tổ hợp. Chi phí trực tiếp của phương án dẫn đầu là 57.409.342 đ.
- GPT ưu tiên kiểm tra thu chậm, thu thiếu và vốn về trễ. Câu hỏi trả về là “Hóa đơn nào thuộc phạm vi tài trợ và khớp với nguồn trả nợ đã xác định?”

Đã kiểm tra trình duyệt riêng bằng tài khoản tạm và chế độ tại máy. Xem [trước khi chạy](docs/images/v47-start.png), [khi hoàn tất](docs/images/v47-done.png) và [sau khi mở lại trên màn hình hẹp](docs/images/v47-mobile.png). Hai lần chạy đều gửi đúng năm bước. Mở hồ sơ, xem chứng từ, mở lại kết quả cũ và lưu điều chỉnh không gửi bước phân tích nào.

Ngày 15/12/2026 đã thử 3 yêu cầu API thật trên dữ liệu giả lập trong bộ nhớ. Câu “mình cần mở quán cafe” ở lần đầu chuyển sang phương án tại máy do đầu ra không qua kiểm tra. Câu tiếp theo sau khi xác nhận mở thêm được GPT hỏi đúng mục đích chi. Khi lặp lại câu đầu trong phiên tách biệt, GPT hỏi “Mình định mở thêm quán cà phê hay chuyển hẳn từ dịch vụ cho doanh nghiệp sang kinh doanh quán ạ?”. Tổng cộng 10.742 token đầu vào và 228 token đầu ra.

Thử trình duyệt riêng ở chế độ tại máy với hai tài khoản giả lập, phiên 10 lượt có 5 dữ kiện. Kiểm tra [mở lại phiếu đã gửi](docs/images/v46-reopen.png), [ngành khác hồ sơ](docs/images/v46-sector.png), [hỏi về quán](docs/images/v46-coffee.png) và tạo phiên bản thứ hai.

## De Fuste 4.5 · Truy vết khi tổng hợp

Ngày 15/12/2026, thử một lượt GPT với phiên khách mới giả lập trong bộ nhớ. Khách nói “Chị mới mở quán bún bò được 6 tháng. Chị muốn nhập thêm nguyên liệu.” Trợ lý hỏi “Đợt này chị tính chi khoảng bao nhiêu để nhập thêm nguyên liệu nấu bún bò ạ?” Mã lượt đối chiếu được với một bản ghi thành công trong bảng `calls`, 3.203 token đầu vào và 79 token đầu ra. Khi gửi phiếu và đọc báo cáo, số lượt gọi thêm bằng 0. Ưu tiên đầu tiên là kiểm tra tổng khoản phải trả.

Kiểm thử trình duyệt tách biệt dùng chế độ tại máy với hai tài khoản. Ảnh và PDF từ phiên này minh họa [lần gửi đầu](docs/images/v45-submit.png), [bản sửa](docs/images/v45-update.png), [phiếu in](docs/Tong-hop-phong-van-SME1339.pdf) và [nhật ký](docs/images/v45-history.png). Phiên thử không dùng dữ liệu hội thoại của người dùng.

## De Fuste 4.4 · Hai nhóm khách, cùng một tin

Ngày 15/12/2026, hai yêu cầu API sử dụng cùng câu “Chị bán bún bò, muốn vay vốn.” với dữ liệu giả lập. Tổng 6.413 token đầu vào và 134 token đầu ra. [Dữ liệu đã lọc và câu trả lời](docs/kiem-thu-api-44.json) cho thấy phiên mới chỉ có lời khai nên hỏi mục đích. Hồ sơ đã ghi nhận dịch vụ cho doanh nghiệp nên yêu cầu làm rõ khác biệt ngành. Hai phản hồi được phát lại bằng trình duyệt với quyền khách và RM. Mỗi lần chạy trực tuyến có thể cho lời thoại khác.

## De Fuste 4.3 · Thử hội thoại theo hồ sơ ngày 15/12/2026

Đã chạy 11 yêu cầu có phí qua `interview.response` trên các phiên giả lập tách biệt với phiên đang sử dụng. Tất cả nội dung dùng dữ liệu giả lập. Tổng theo bộ đếm trong đợt thử là 30.251 token đầu vào và 884 token đầu ra.

- Lần đầu, cả bốn kết quả phải chuyển dự phòng. Bộ lọc chặn dấu chấm phẩy trong phần giải thích cho RM. Một lời thoại còn nhắc email. Đã chuẩn hóa dấu câu, giữ bộ lọc dữ liệu nhạy cảm và chỉnh prompt để hỏi ngắn, tránh nhắc kênh liên lạc.
- Lần tiếp theo, cả bốn câu qua kiểm tra. Hai lượt đầu làm rõ nghề phụ bán bún và khoản cần chi. Hai lượt sau hỏi nghiệm thu của dịch vụ vệ sinh rồi hỏi khi nào bên thuê trả tiền.
- Ba lượt bổ sung là các nhánh độc lập. “Cho quán bún” dẫn tới câu hỏi chi khoản gì. “Chưa ạ” được hiểu là chưa có xác nhận nghiệm thu. Khi nghe nhà máy hẹn trả 300 triệu ngày 29/12, AI hỏi bên thầu phụ có thể cho lùi hạn hay không. Các nhánh dùng lại trạng thái đã phát lại, không gọi lại API cho bước trước.

[Bảy phản hồi đã dùng](docs/kiem-thu-api-43.json) gồm `turns` và `branches`. Trong `branches`, `after` là số thứ tự tính từ một trong danh sách `turns`. Ảnh [khách](docs/images/v43-khach.png), [RM](docs/images/v43-doi-chieu.png) và [điện thoại](docs/images/v43-mobile.png) phát lại phản hồi trên giao diện, không tiêu thêm lượt. Đây là kiểm tra một số kịch bản, chưa đo tỷ lệ chính xác ngoài thực tế.

## Lịch sử 4.2 · Phỏng vấn trực tuyến ngày 15/12/2026

Hai yêu cầu thật dùng dữ liệu giả lập đã qua kiểm tra đầu ra. Tổng là 3.551 token đầu vào và 202 token đầu ra. Không gọi thêm API khi chạy lại bộ kiểm thử và dựng ảnh.

1. Tin chỉ có chữ về việc nhập thêm nguyên liệu bún bò dịp Tết. GPT hỏi khoản chi của đợt nhập này trong 6,05 giây.
2. Tin khai ba giá trị, gồm tiền hàng, ngày trả và tiền có sẵn. GPT hỏi tiền có thể thu trước hạn trong 4,82 giây. Hệ thống tính 85 triệu trừ 25 triệu còn thiếu 60 triệu cho riêng khoản chi.

[Đầu vào đã lọc và đầu ra từng lượt](docs/kiem-thu-api-42.json) · [Giao diện khách](docs/images/v42-khach.png) · [Màn hình RM](docs/images/v42-rm.png) · [Cách phát lại trong kiểm thử](tests/test_interview_ai.py)

Hai lượt này dùng hàm `interview.response`. Ảnh được chụp khi phát lại kết quả thật qua giao diện với hai tài khoản tạm. Thời gian và nội dung của các lần gọi sau có thể thay đổi.

## Kiểm tra phiên bản 4.0 ngày 15/12/2026

Đã chạy hai lượt nối tiếp với dữ liệu giả lập qua `interview.response` và `agent.plan` dùng API thật. Tổng cộng 947 token đầu vào và 83 token đầu ra. [Kết quả đã lọc](docs/kiem-thu-api-4.json) ghi lại các giá trị máy chủ ghép sau khi nhận ánh xạ, chủ đề hỏi tiếp và phép tính. Không lưu khóa API. Mẫu câu hỏi giao diện được bổ sung ngữ cảnh sau lần thử.

| Lượt | Vai trò của AI | Kết quả tại máy |
|---|---|---|
| 1 | Nhận diện số muốn vay, ngày cần, tiền sẵn có và chọn hỏi tổng phải trả. | 240 triệu, 05/12/2026, 52 triệu. |
| 2 | Nhận diện tổng phải trả, số thu, ngày thu và chọn hỏi căn cứ khoản thu. | 287 triệu, 300 triệu, 29/12/2026. Thiếu riêng 235 triệu trong 24 ngày. |

Hai ví dụ chưa đủ đo độ chính xác chung. Kiểm tra giao diện hai vai và kiểm thử hồi quy chạy riêng ở chế độ không phát sinh phí.

## Lịch sử kiểm tra phiên bản trước

### Kiểm tra OpenAI Responses API ngày 14/12/2026

Sáu yêu cầu tuần tự với gpt-6.2-sol, dữ liệu giả lập. Token lấy từ phản hồi trong bảng calls và tác vụ từ nhật ký ứng dụng. Giá [Standard](https://developers.openai.com/api/docs/pricing) 2 USD trên một triệu token vào và 10 USD trên một triệu token ra, không áp dụng giảm giá. Các số tiền là ước tính.

| Lượt | Giờ GMT+7 | Mã giả lập | Thao tác | Prompt | Vào | Ra | USD |
|---|---|---|---|---|---:|---:|---:|
| 1 | 01:28:31 | SME1091 | Phân tích | vk-1.0 | 647 | 130 | 0,002594 |
| 2 | 01:29:00 | SME1091 | Phân tích lại | vk-1.1 | 796 | 104 | 0,002632 |
| 3 | 01:29:03 | SME0009 | Chat RM, nguồn trả nợ | vk-1.1 | 788 | 118 | 0,002756 |
| 4 | 01:29:06 | SME0007 | Phân tích | vk-1.1 | 768 | 114 | 0,002676 |
| 5 | 01:29:09 | SME1333 | Phân tích | vk-1.1 | 781 | 117 | 0,002732 |
| 6 | 01:29:14 | SME1091 | Chat SME, tuần 4 | vk-1.1 | 704 | 57 | 0,001978 |
| Tổng | | | | | 4.484 | 640 | 0,015368 |

Cả sáu phản hồi được xử lý ở chế độ GPT. Lượt đầu diễn giải chưa chuẩn về khoản phải thu. Bản vk-1.1 nêu rõ đây là tiền bên mua phải trả cho doanh nghiệp, và cần hỏi phạm vi hóa đơn. Lượt hai đã đặt đúng câu hỏi. Mô hình đưa ra nhận xét và kế hoạch, các số tiền do bộ tính xác định. Chỉ kết quả phân tích mới nhất của từng hồ sơ được lưu. Hệ thống không lưu nguyên văn hội thoại. Không có dữ liệu hóa đơn thanh toán OpenAI hay số dư tài khoản trong báo cáo.

## Kiểm thử chat nhiều lượt · vk-chat-2.0

Đợt thử riêng trên SME1091 sử dụng hai yêu cầu API qua POST chat. Đây không phải toàn bộ lịch sử sử dụng trên máy.

| Câu hỏi | Token vào / ra | Kết quả quan sát được |
|---|---:|---|
| Thu sớm 2 tỷ đồng với chiết khấu 1% | 1.494 / 294 | Phản hồi không qua kiểm tra định dạng hoặc nội dung. Hệ thống ghi FORMAT và trả kết quả cục bộ 70.643.082 đ. Không tự gọi lại. |
| Nếu bên mua đòi 2,5% thì sao? | 1.433 / 247 | Sau khi giới hạn mã căn cứ và phép thử theo từng lượt, đã tái tạo lượt đầu bằng bộ tính cục bộ rồi gửi câu hỏi tiếp nối cho GPT. Hệ thống giữ tham số 2 tỷ đồng, tính 101.382.397 đ và hiển thị ba nhận xét cùng một câu xác minh. |

[Ảnh giao diện hiển thị lại phản hồi thứ hai](docs/images/chat-gpt.png) dùng kết quả kiểm thử giả lập đã lưu riêng để kiểm tra giao diện, không phát sinh thêm yêu cầu GPT. Chưa kiểm thử lại câu hỏi đầu với phiên bản mới bằng API thật. Kết quả thử có phạm vi giới hạn, không phải tỷ lệ chính xác của mô hình.
