# Từ cảnh báo thiếu tiền đến bản tư vấn của SME1091

[← Tổng quan](../README.md) · [Bốn tình huống](../README.md#testing) · [Prompt và kiểm soát đầu ra](../PROMPT.md)

Một doanh nghiệp cơ khí có EBITDA 12 tháng dương 4.123.980.000 đồng. Ngày 19/12/2026 công ty có khoản chi lớn. Hóa đơn có thể dùng làm nguồn trả lại dự kiến đến ngày 11/02/2027 mới thu được. RM cần tìm cách bù khoảng trống này với chi phí phù hợp.

Các ảnh dưới đây chụp từ ứng dụng với hồ sơ giả lập. Ảnh phân tích hiển thị gợi ý GPT đã lưu ở đợt thử đầu. Mô phỏng và kiểm tra hai tài khoản chạy cục bộ. Ảnh chat của khách ở mục 5 dùng bộ tính nội bộ. Ảnh phân tích ở mục 6 hiển thị lại phản hồi GPT đã lưu trong đợt kiểm thử riêng.

## 1. Vì sao hoạt động có lãi mà vẫn thiếu tiền?

Từ [Radar vốn](images/radar.png), RM mở SME1091, một hồ sơ chỉ được tư vấn sản phẩm VPBank. Số dư bắt đầu âm tuần 3, chạm đáy tuần 4 rồi trở lại không âm tuần 11. Dòng tiền bị âm 8 tuần.

![Biểu đồ 26 tuần và câu hỏi GPT gợi ý về phạm vi tài trợ của SME1091](images/sme1091.png)

Có thể kiểm tra số dư **tuần 4, từ 24 đến 30/12/2026**, bằng bốn con số sau.

| Khoản mục | Đồng | Nguồn |
|---|---:|---|
| Số dư đầu tuần | −2.687.395.000 | Số dư cuối tuần 3 |
| Tiền vào | +1.982.820.000 | `weekly_cashflow_forecast.thu_ky_vong_vnd` |
| Tiền ra | −2.453.129.000 | `weekly_cashflow_forecast.chi_ky_vong_vnd` |
| Số dư cuối tuần | **−3.157.704.000** | Đầu tuần + thu − chi |

Cộng phần thiếu 3.157.704.000 đồng với đệm 877.044.000 đồng được 4.034.748.000 đồng. Làm tròn lên triệu đồng cho nhu cầu **4.035.000.000 đồng**. Đệm là giả định dự phòng của nhóm. [Công thức và dữ liệu tuần](../engine.py#L75).

## 2. Hỏi gì trước khi chọn sản phẩm?

Hồ sơ ghi công nợ xác nhận 5.519.000.000 đồng. Tổng 10 hóa đơn xác nhận còn dư là 24.454.821.000 đồng. HĐ_01 khớp chính xác số ghi trên hồ sơ và rơi vào tuần phục hồi. Đây là căn cứ để hỏi bên mua về hóa đơn đủ điều kiện, chưa đủ để dùng toàn bộ 24,455 tỷ đồng làm nguồn tài trợ.

Trong lượt thử thứ hai, GPT đề nghị xác minh phạm vi hóa đơn và ngày bên mua trả tiền. Mô hình chọn tình huống **thu trễ**. Máy chủ dùng tham số mặc định hai tuần và dời dòng tiền của HĐ_01. Kết quả là **10 tuần âm thay vì 8**, trong khi mức thiếu lớn nhất vẫn ở tuần 4. Điều cần xem lại là ngày trả nợ và thời gian sử dụng vốn.

Lượt đầu mô hình diễn giải chưa chuẩn về khoản phải thu. Nhóm sửa chỉ dẫn để tách khoản khách hàng còn nợ doanh nghiệp khỏi nghĩa vụ doanh nghiệp phải trả. [Nhật ký hai lần thử](../LIVE-TEST.md) · [Chỉ dẫn và định dạng JSON](../PROMPT.md) · [Phép thử của bộ tính](../engine.py#L246).

<a id="chi-phi"></a>

## 3. Nếu bên mua trả sớm 2 tỷ đồng thì sao?

P-VPB-OD-HDDT chỉ đáp ứng 500 triệu đồng. P-VPB-FACT có thể bù đủ nhu cầu theo giả định nhận tiền ngày 18/12/2026 và trả ngày 11/02/2027. Trước khi ứng đủ, RM thử thương lượng với bên mua.

![Mô phỏng trả sớm 2 tỷ, chiết khấu 1% và ứng phần còn thiếu](images/thu-som.png)

| Phép tính | Ứng toàn bộ | Thu sớm rồi ứng phần thiếu |
|---|---:|---:|
| Thu sớm sau khi trừ chiết khấu | 0 đ | 1.980.000.000 đ |
| Vốn ứng | 4.035.000.000 đ | 2.055.000.000 đ |
| Chi phí chiết khấu | 0 đ | 20.000.000 đ |
| Lãi và phí bao thanh toán | 99.437.877 đ | 50.643.082 đ |
| **Tổng chi phí** | **99.437.877 đ** | **70.643.082 đ** |

Hai phương án dùng cùng giả định 55 ngày và thu phí cuối kỳ. Lãi và phí bằng vốn ứng × (13,7% × 55 / 365 + 0,4%). Phần ứng 2,055 tỷ đồng thấp hơn trần ứng còn lại 2.815.200.000 đồng. Bộ tính trừ phần đã thu sớm khỏi khoản đến hạn để tránh đếm hai lần. Số dư thấp nhất sau mô phỏng là 877.296.000 đồng, chỉ cao hơn đệm 252.000 đồng.

Nếu điều kiện được xác nhận, chi phí có thể giảm **28.794.795 đồng**. Vì khoảng cách đến đệm rất nhỏ, RM cần xác nhận ngày nhận tiền, cách thu phí và kiểm tra lại nếu lịch thanh toán thay đổi. [Cách tính trên phần hóa đơn còn lại](../engine.py#L278).

<a id="duyet"></a>

## 4. Ai quyết định khách được đọc nội dung nào?

RM kiểm tra nguồn trả, điều kiện, chi phí và chứng từ, sau đó có thể trả lại hoặc duyệt nội dung. Ở bước tiếp theo, chính RM đã duyệt phải bấm gửi. Hai ảnh dưới đây cho thấy cùng mã phiên bản ở hai thời điểm.

| RM xác nhận đã kiểm tra | RM đã duyệt, chưa gửi |
|---|---|
| ![Bản nháp chờ kiểm tra, có nút trả lại và duyệt nội dung](images/rm-duyet.png) | ![Bản đã duyệt có nút gửi vào cổng SME](images/rm-gui.png) |

**Khi RM đã duyệt nhưng chưa gửi**, tài khoản SME vẫn thấy màn hình chờ.

![Tài khoản SME chưa có bản tư vấn được gửi](images/sme-cho.png)

**Sau khi RM gửi**, doanh nghiệp đọc được bản tư vấn dưới đây. Máy chủ kiểm tra mã băm, người duyệt và phiên bản. Nếu có người đổi hồ sơ trong lúc xử lý, máy chủ từ chối thao tác trên bản cũ. [Trạng thái phía máy chủ](../app.py#L282) · [Kiểm thử gửi trước duyệt](../tests/test_api.py#L37-L59).

![Bản tư vấn đã gửi hiển thị trên cổng SME](images/sme-nhan.png)

## 5. Doanh nghiệp hỏi lại và chuyển giả định mới

Khách có thể hỏi vì sao tuần 4 thiếu tiền. Bộ tính trả về bảng thu chi có thể cộng lại để kiểm tra. Ảnh này là một lần chạy cục bộ, không phải bản ghi cuộc trò chuyện GPT.

![Câu hỏi của chủ doanh nghiệp và bảng đối chiếu số dư tuần 4](images/sme-chat.png)

Nếu doanh nghiệp hỏi xin giãn nợ 30 ngày, trợ lý đề nghị chuyển giả định cho RM. Sau khi khách đồng ý chuyển, RM thấy yêu cầu bên dưới. Việc chuyển câu hỏi không thay đổi nghĩa vụ thanh toán hay hợp đồng.

![Yêu cầu giãn hạn 30 ngày đã được chuyển cho RM xem xét](images/rm-yeu-cau.png)

## 6. Nếu bên mua yêu cầu chiết khấu cao hơn?

RM thử thu sớm 2 tỷ đồng ở mức 1%, sau đó hỏi “Nếu họ đòi 2,5% thì sao? So với lúc trước tôi nên thương lượng thế nào?”. Chat giữ nguyên số tiền, tính lại chi phí và đối chiếu với cả hai mốc. Chi phí tăng 30.739.315 đồng so với lượt trước và cao hơn 1.944.520 đồng so với ứng toàn bộ. Ngưỡng 2,4% phụ thuộc vào các giả định đang dùng.

![Phản hồi GPT ở lượt nối tiếp, được hiển thị lại từ kết quả kiểm thử](images/chat-gpt.png)

Với câu hỏi “Nếu vừa trễ 2 tuần vừa chỉ thu 70%?”, bộ tính tách hai yếu tố và tính trên cùng một hóa đơn. Nhìn vào cột cuối có thể thấy phần thiếu hụt cuối kỳ đến từ việc thu không đủ, còn thời gian bị âm tăng vì thu trễ.

![Bảng thử tác động riêng và chung trong chế độ cục bộ](images/chat-stress.png)

[Trở lại bốn tình huống](../README.md#testing) · [Kiểm thử phân quyền và đồng ý](../tests/test_api.py) · [Đặc tả API](../API.md)

## 7. Điều gì làm tổ hợp chi phí thấp nhất thất bại?

Đăng nhập RM, mở SME1091 và chọn **Phân tích AI**. Giữ các giả định mặc định và chọn tính cục bộ. Bộ tính lọc 50 tổ hợp xuống 10 tổ hợp có đủ đệm ở mọi tuần. Nếu được giãn chi miễn phí 30 ngày, thu sớm 2 tỷ với chiết khấu 1% và ứng 1,518 tỷ, tổng chi phí trực tiếp là 57.409.342 đồng.

![So sánh tổ hợp và tác động khi hai đối tác cùng từ chối](images/analysis-v3.png)

Khi cả hai đối tác từ chối, tuần 4 hụt đệm 2.516.748.000 đồng nếu chỉ giữ nguyên khoản ứng 1,518 tỷ. Phương án dự phòng quay lại mức ứng 4,035 tỷ với chi phí 99.437.877 đồng và vẫn cần kiểm chứng nguồn trả. **Hỏi AI về kết quả** mở chat với câu hỏi gợi ý, chỉ gửi khi RM chủ động chọn gửi.

Đặt giãn chi về 0 và tính lại. Chọn **Cập nhật số liệu**, thêm khoản chi 500 triệu ở tuần 4. Nhu cầu tăng từ 4,035 lên 4,535 tỷ. Tư vấn trước đó hết hiệu lực, hồ sơ vào hàng chờ. Chọn **Đã xem** để ghi nhận kiểm tra cảnh báo. Mở **Cập nhật số liệu → Hoàn tác lần cuối** để trở về mức cũ.

![Cảnh báo sau khi cập nhật khoản chi](images/changed-v3.png)

Hai ảnh ở mục này chụp từ ứng dụng chạy cục bộ với tài khoản thử nghiệm. [Kiểm thử phân tích và thay đổi dữ liệu](../tests/test_review.py) bao gồm cả cập nhật trên bản sao SQLite, chặn gửi bản cũ và kiểm tra phân quyền.
