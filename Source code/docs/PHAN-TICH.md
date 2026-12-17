# De Fuste 4.9 · Từ dữ liệu đến phương án vốn

[Mở ứng dụng cục bộ](http://127.0.0.1:8719/) và đăng nhập `rm`. Vào **Danh mục SME**, tìm **SME1091** rồi chọn doanh nghiệp. Nếu đang mở bản cũ, nhấn **Ctrl + F5**. Mở hồ sơ không gọi GPT. Ảnh dưới đây được chụp trên Chrome, dùng dữ liệu giả lập và bộ tính cục bộ.

![Trang mở hồ sơ với nguồn dữ liệu ban đầu](images/v47-start.png)

## Bản tóm tắt sau bước 5

![Màn hình RM](images/v49-main.png)

Mở **Đọc phân tích đầy đủ** để xem giả định và điều kiện. Xem từng tuần bằng cách chọn cột biểu đồ. Mở [So sánh phương án](images/v49-options.png) để đối chiếu phần chi phí và [Thử rủi ro](images/v49-risk.png) để xem kết quả từng tình huống. [Giao diện điện thoại](images/v49-mobile.png). Các minh họa 4.8 và cũ hơn phía dưới lưu lại các phép tính của những phiên bản trước.

## Chọn cách chạy

- **Chạy từng bước** dừng sau từng phản hồi của máy chủ. Dùng **Tùy chọn trợ lý → Dùng tại máy** để bỏ qua GPT. Có thể bấm lại một bước đã hoàn tất để xem bằng chứng mà không tính lại.
- **Bắt đầu suy luận** lần lượt hiển thị năm bước và kết quả của từng bước. Mỗi kết quả được giữ trên màn hình khoảng 2 giây. Chọn **Xem nhanh** để bỏ khoảng nghỉ cho phần còn lại của lượt này. Chế độ trực tuyến có thể phát sinh tối đa ba yêu cầu API. Bước 1 chọn công cụ, bước 4 chọn giả định và dùng kết quả để kiểm tra lần hai. Kiểm tra chế độ trong **Tùy chọn trợ lý** ở góc phải trước khi chạy. Hỏi thêm trong chat được tính riêng.
- **Giả định** cho phép đổi trần vốn chủ, giãn chi, thu sớm và chiết khấu. Phản hồi đã được chuyên viên xác minh sẽ khóa thông số liên quan. Mỗi phiên chỉ có một lượt đang chạy. Bắt đầu lại nếu hồ sơ thay đổi hoặc dừng quá 15 phút.
- **Kết quả** cho xem lượt hoàn tất gần nhất. **Lịch sử phân tích** so sánh các chỉ số đã lưu. Khi chạy lại, bản nháp cũ hết hiệu lực lúc hoàn tất bước 5.

## Kiểm tra ngưỡng và trường hợp cực đoan

![Hai giả định của AI được phát lại trên SME0009](images/v48-stress.png)

1. Bắt đầu với số dư sau tổ hợp dẫn đầu, gồm tiền ứng trước, chiết khấu, giãn chi, vốn chủ, gốc và phí. Nếu không có tổ hợp đạt, dùng dự báo gốc và ghi rõ cơ sở. Không chạy lúc mở hồ sơ.
2. Agent chọn một tuần có tiền chờ thu, thời gian chậm từ 0 đến 13 tuần, tỷ lệ thu từ 0 đến 100%, chi tăng từ 0 đến 30% và điều kiện vốn có thể thay đổi. Tác động trên một tuần thu, chi tăng trên cả 26 tuần. Trừ khoản thu một lần tại tuần gốc, cộng phần thực nhận vào tuần mới nếu còn trong kỳ. Nếu đã ứng trước, trừ mệnh giá đã ứng khỏi khoản bị thử. Nếu bị từ chối ứng, hoàn lại dòng tiền gốc trước khi thử. Tính bằng đồng, làm tròn nửa đồng lên tại từng khoản.
3. Máy chủ gửi lại các ngưỡng, tuần âm, tuần đáy và trạng thái hụt đệm. Agent có thể tách riêng nguyên nhân hoặc thử tổ hợp khác. So sánh hai lần theo số dư thấp nhất, sau đó theo số tuần âm và thời điểm vi phạm đệm. Thiếu thực tế là phần cần để đưa đáy về 0. Hụt đệm là phần đưa đáy lên mức dự phòng.
4. Chọn tuần nhạy nhất khi chậm thu một tuần. Tìm số tuần trễ đầu tiên làm hụt đệm, tỷ lệ nguyên tối thiểu cần thu khi đúng hạn và mức tăng chi nguyên đầu tiên làm hụt đệm. Mỗi lần chỉ đổi một yếu tố. Nếu dự báo gốc đã hụt đệm, hiển thị tuần vi phạm thay vì gán một ngưỡng giả.
5. Xét lần lượt mọi tuần có thu và mọi nhóm điều kiện vốn bị mất có thể áp dụng. Giữ nguyên một nhóm và tuần, thu 0% và chi tăng 30% làm số dư mỗi tuần nhỏ hơn hoặc bằng mọi mức thu và tăng chi còn lại. Vì vậy tính tại hai biên này đủ để tìm đáy toàn miền. SME0009 có 26 tuần và 4 nhóm điều kiện, tổng cộng 104 trường hợp ở biên. Cách đếm không bao gồm các phép thử ngưỡng. Tìm lại tổ hợp đủ đệm, bỏ những tổ hợp phụ thuộc điều kiện vừa mất hoặc chưa rõ nguồn trả.

Giới hạn 13 tuần và 30% là lựa chọn của bản mẫu. Miền kiểm tra chỉ thay đổi khoản thu của một tuần mỗi lần. Chưa xét việc mất nhiều tuần thu liên tiếp, biến động trong ngày, xác suất hay tương quan từ dữ liệu thực. Đáy cực đoan không dùng để tự động nâng hạn mức vay. [Đối chiếu bằng cách dựng lại thu chi từ dữ liệu gốc](../tests/test_stress.py).

## Theo dõi lúc máy chủ xử lý

Đây là năm màn hình liên tiếp của một lượt chạy tại máy trên SME0009. Sau bước 5, ứng dụng mở bản phân tích chi tiết để RM kiểm tra từng căn cứ.

[Bước 1 · Dòng tiền](images/step-s1.png) → [Bước 2 · Hồ sơ](images/step-s2.png) → [Bước 3 · Tổ hợp vốn](images/step-s3.png) → [Bước 4 · Kế hoạch](images/step-s4.png) → [Bước 5 · Rủi ro](images/step-s5.png)

[Xem bản điện thoại](images/step-phone.png).

![Tiến độ tại bước 4](images/v41-running.png)

Đồng hồ hiển thị tổng thời gian từ khi bấm chạy, gồm cả thời gian đọc. Số liệu trong danh sách đến từ phản hồi của từng bước. Ở ảnh trên, trình kiểm thử giữ yêu cầu bước 4 để chụp trạng thái chờ. Khi đang chờ máy chủ, vòng xoay tiếp tục chạy. Khi nhận được phản hồi, giao diện hiện dấu tích và kết quả trước khi gửi yêu cầu tiếp theo. [Giao diện điện thoại](images/v41-phonebusy.png).

Có thể chọn **Dừng suy luận** đến hết bước 4. Máy chủ hủy phiên xử lý và từ chối kết quả đến muộn của lượt đã hủy. Thành phần AI bên ngoài có thể vẫn tính phí cho yêu cầu đã nhận. Bước cuối lưu kết quả. Lỗi kết nối sẽ cho biết bước chưa hoàn thành, không tự gửi yêu cầu mới.

Trong **AI suy luận**, mở **Hồ sơ** để phỏng vấn, trao đổi hoặc kiểm tra giấy tờ. **Chat với AI** nằm cạnh tên doanh nghiệp. Các lần tính lại có thay đổi giả định cũng chạy qua năm bước.

## Một lần phân tích SME1091

Một số ảnh chi tiết bên dưới từ phiên bản trước minh họa phép tính. Trong bản 4.8, các tab kết quả chỉ mở sau bước 5 hoặc khi RM chủ động mở lại bản đã lưu.

Ví dụ sử dụng dữ liệu ban đầu, giả định thu sớm tối đa 2 tỷ đồng, chiết khấu 1%, giãn chi 30 ngày miễn phí và không thêm vốn chủ.

### 1. Thiếu bao nhiêu và từ khi nào?

Dự báo âm từ tuần 3, thấp nhất ở tuần 4. Chọn ô **Tuần 4** dưới biểu đồ để kiểm tra số dư đầu tuần, tiền vào và tiền ra. Mức thấp nhất là âm 3.157.704.000 đ. Cộng đệm 877.044.000 đ rồi làm tròn lên triệu, cần chuẩn bị 4.035.000.000 đ.

![Dòng tiền và phép cộng trừ từng tuần](images/analysis32-step1.png)

[Xem giao diện điện thoại](images/analysis32-mobile1.png)

### 2. Có thể dựa vào hóa đơn nào?

Hồ sơ ghi 5,519 tỷ đồng công nợ xác nhận. Tổng hóa đơn xác nhận còn dư lớn hơn. Cần đối chiếu phạm vi và ngày chốt trước khi sử dụng. Chỉ xem sản phẩm VPBank trong ca này. Mở danh sách điều kiện để xem lý do bị loại.

![Đối chiếu hồ sơ và sản phẩm](images/analysis32-step2.png)

### 3. Tổ hợp nào có chi phí trực tiếp thấp nhất?

Trong 50 tổ hợp đã xét, 10 tổ hợp giữ đủ đệm. Nếu bên mua trả sớm 2 tỷ với chiết khấu 1% và nhà cung cấp cho giãn 30 ngày miễn phí, số vốn cần ứng theo kịch bản còn 1,518 tỷ đồng. Lãi và phí 37.409.342 đ cộng chiết khấu 20.000.000 đ cho chi phí 57.409.342 đ. So với chỉ ứng vốn, giảm 42.028.535 đ. Các bên cần xác nhận lại hai giả định này.

![Mở công thức chi phí trong bước 3](images/analysis32-cost.png)

### 4. Rủi ro nào cần thử trước?

Khi bật GPT, mô hình nhận chỉ số đã chọn và danh sách phép thử hợp lệ. GPT có thể nêu điểm cần kiểm tra, chọn thứ tự thử và gợi ý câu hỏi cho chuyên viên. Hệ thống kiểm tra phản hồi, bổ sung các phép thử còn lại. Nếu dùng cục bộ, thứ tự theo quy tắc.

![Danh sách phép thử cục bộ](images/analysis33-risk.png)

### 5. Nếu một bên thay đổi ý định thì sao?

Thử chọn **Nhà cung cấp giữ hạn cũ**. Phương án có thể cần nhiều tiền hơn để giữ đệm. So sánh phương án thay thế, chọn **Xem kết quả chi tiết** để xem hai rủi ro đồng thời, hoặc **Trao đổi hồ sơ** để hỏi lại khách.

![Kết quả và câu hỏi cần xác minh](images/v41-done.png)

[Xem trường hợp nhà cung cấp giữ hạn cũ](images/analysis32-due.png) · [Thử quy trình hai tài khoản](TRAO-DOI.md)

## Kiểm chứng bằng cách đổi đúng một dữ kiện

Trong phiên thử riêng, mở nút ba chấm rồi bấm **Cập nhật số liệu → Thêm khoản chi → Tuần 4**, nhập **500** triệu rồi bấm **Lưu dữ liệu** rồi **Bắt đầu suy luận**. Mở **Lịch sử phân tích**. Kết quả dự kiến trên giả định ban đầu như sau.

| Chỉ số | Ban đầu | Sau khi phát sinh chi |
|---|---:|---:|
| Mức cần chuẩn bị | 4.035.000.000 đ | 4.535.000.000 đ |
| Số tổ hợp giữ đủ đệm | 10/50 | 8/50 |
| Vốn ứng trong tổ hợp | 1.518.000.000 đ | 2.018.000.000 đ |
| Chi phí trực tiếp | 57.409.342 đ | 69.731.260 đ |

![Chỉ số hai lượt chạy cạnh nhau](images/analysis32-history.png)

Thay đổi đầu vào làm hết hiệu lực kết quả cũ. Hãy chạy lượt mới để thấy kết quả. Chọn **Cập nhật số liệu → Hoàn tác lần cuối** để khôi phục dòng tiền trước đó. Việc hoàn tác không khôi phục trao đổi, bản nháp hay tư vấn đã hết hiệu lực. Dùng hồ sơ thử chưa có trao đổi cần giữ.

## Những điểm nên dừng khi giới thiệu từng ca

| Hồ sơ | Thao tác nên cho người xem thấy |
|---|---|
| [SME0009](images/analysis32-bank.png) | Mở bước 2 để so chi phí MB với VPBank và giải thích vì sao vẫn cần chứng từ cho nguồn trả. |
| [SME1091](images/analysis32-step3.png) | Đối chiếu phép tính tuần 4, lý do loại tổ hợp, kế hoạch thử và thay đổi chi phí khi giãn chi không thành. |
| [SME0007](images/analysis32-recovery.png) | Cho thấy lỗ hoạt động, mức giảm chi cần để hòa vốn và lý do chưa nên vay. |
| [SME1339](images/v4-rm.png) | Khách tự khai trong cửa sổ riêng. RM kiểm tra khoản chênh 5 triệu, đối chiếu ngày thu rồi rà soát phiếu để mở dữ liệu dự báo. |

Kiểm thử thêm [SME0024](images/analysis32-SME0024.png) để thấy trường hợp không cần huy động vốn. Bản tư vấn chỉ đến cổng khách sau khi chuyên viên duyệt và gửi. Ứng dụng không phê duyệt tín dụng.

[Quay về README](../README.md) · [Giao thức từng bước](../API.md) · [Kiểm thử](../tests/test_journey.py)
