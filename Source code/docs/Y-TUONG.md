# De Fuste và hành trình tư vấn vốn lưu động

**Hack4Biz Season 1, vòng 2, chủ đề 1**. Đặc tả ý tưởng và yêu cầu nghiệp vụ cho bản 4.0, ngày 15/12/2026. Dữ liệu giao dịch, hồ sơ và điều kiện sản phẩm trong kịch bản đều là giả lập.

## 1. Hộ kinh doanh muốn vay 240 triệu. Cần hỏi gì trước?

Một chủ hộ cần thanh toán 287 triệu đồng cho nhà cung cấp vào ngày 05/12. Họ có sẵn 52 triệu và dự kiến thu 300 triệu ngày 29/12. Phần thiếu cho lần thanh toán này là 235 triệu. Khoảng cách giữa ngày chi và ngày thu là 24 ngày. Vì sao khách muốn vay thêm 5 triệu? Khoản thu có căn cứ nào và liệu có về đúng hạn?

De Fuste giúp chuyên viên quan hệ khách hàng (RM) nhận ra các câu hỏi trên trong lúc chủ hộ đang trò chuyện. Khách có thể kể công việc kinh doanh bằng tiếng Việt, nêu các khoản tiền theo cách quen dùng, sửa số hoặc bỏ qua điều chưa rõ. RM nhận phiếu tự khai cập nhật sau mỗi lượt và kiểm tra trước khi gửi tư vấn.

## Vì sao tập trung vào hộ kinh doanh ít giấy tờ?

[Niên giám thống kê TP.HCM 2024, trang 183](https://thongkehochiminh.gso.gov.vn/Niengiam/2024/Gui%20duyet_NIEN%20GIAM%20TPHCM%2025.7.25_In-171-252.pdf#page=13) ghi nhận 432.025 cơ sở cá thể phi nông nghiệp, trong đó 80.221 cơ sở lưu trú và ăn uống. Đây là bối cảnh địa phương. Số cơ sở không cho biết bao nhiêu hộ có nhu cầu vay hay thiếu giấy tờ.

[IFC và SECO, 17/03/2025](https://www.ifc.org/en/pressroom/2025/ifc-seco-strengthen-partnership-to-bolster-supply-chain-finance-market-in-viet-nam) đề cập độ trễ thu tiền 30–60 ngày của nhà cung cấp và nhà xuất khẩu Việt Nam. De Fuste hỏi ngày thu thực tế từng hồ sơ, không gán khoảng thời gian này cho mọi hộ.

## Điều bộ đề cho phép thử nghiệm

Trong 50 hộ kinh doanh giả lập, 33 hộ thiếu ít nhất một loại hồ sơ, 16 hộ thiếu sao kê hoặc báo cáo tài chính, 4 hộ thiếu cả hai. Ba trong bốn hộ sau có ít nhất một tuần dự báo âm. Các thống kê này chỉ mô tả bộ mẫu.

Chọn SME1339 làm ca thứ tư vì hộ dịch vụ này mới hoạt động 10 tháng, có hai nhân sự và thiếu cả sao kê lẫn báo cáo tài chính trong danh mục chứng từ. Ba hồ sơ bắt buộc vẫn dùng đầy đủ luồng phân tích của RM.

# 2. Một cuộc trò chuyện, hai góc nhìn

**Hiện trạng cần kiểm chứng.** Với hồ sơ chưa đầy đủ, RM có thể phải hỏi về lịch thanh toán, tự ghi lại các khoản thu chi và liên hệ thêm khi thiếu bằng chứng. Thời gian phỏng vấn và số lần liên hệ là chỉ số cần đo tại đơn vị thí điểm.

## Luồng đề xuất

|Bước|Chủ hộ và trợ lý|Chuyên viên|
|---|---|---|
|1. Đồng ý|Khách đọc phạm vi sử dụng dữ liệu và đồng ý chia sẻ tóm tắt từng lượt.|Thấy trạng thái chờ. Với SME1339, số liệu tham chiếu còn ẩn.|
|2. Nêu nhu cầu|Khách gõ tự do số tiền, mục đích, ngày cần. Trợ lý bỏ qua dữ kiện đã rõ.|Thấy số tiền khách muốn vay, ngày cần và tiền sẵn có.|
|3. Hỏi chéo|Trợ lý hỏi tổng phải trả, nguồn thu, ngày thu, chi phí hoặc nghĩa vụ nợ còn thiếu.|Thấy phép tính, thay đổi và điểm cần xác minh. Có thể chủ động gửi một câu hỏi bổ sung.|
|4. Xem lại|Khách mở phiếu, sửa theo tên khoản hoặc chuyển cho RM.|Rà soát phiếu. Trước bước này RM đã có đối chiếu định tính theo ngành. Sau bước này RM được mở đầy đủ dự báo SME1339.|
|5. So sánh|Khách bổ sung chứng từ mẫu nếu được yêu cầu.|Đối chiếu, chạy dự báo, so phương án và thử rủi ro.|
|6. Tư vấn|Khách chỉ nhận bản đã được duyệt và gửi.|RM đọc bản nháp, xác nhận kiểm tra, duyệt nội dung rồi gửi riêng.|

## Quyết định thiết kế

Màn hình khách có một ô nhập chính. Câu hỏi ưu tiên những gì có thể đổi số tiền hoặc thời điểm cần vốn. Hộ không cần biết các khái niệm phân tích tài chính. RM có thể mở nhiều hồ sơ lần lượt và dùng danh sách chờ để quay lại phiên cần xử lý.

Màn hình RM chia hai cột. Cột trái đặt câu hỏi cạnh lời khai đã chuẩn hóa. Cột phải hiển thị phép tính và hai nhận định ưu tiên, phần căn cứ và lịch sử nằm trong mục mở rộng. Khi chủ hộ sửa một khoản, giá trị cũ và mới giúp RM kiểm tra nguyên nhân thay đổi.

# 3. Cách Agent hỏi và kiểm tra câu trả lời

**Phạm vi hội thoại.** Khách gõ tự do trong chủ đề vốn lưu động. Hệ thống nhận những cách diễn đạt như “240 triệu”, “40 nghìn”, “300 củ” hoặc “ngày 05/12”. Ngày ghi thiếu năm được hiểu theo kỳ giả lập bắt đầu 03/12/2026. Ngày không chắc chắn cần được làm rõ.

## Ví dụ tái dựng hoạt động của một quán cơm

|Dữ kiện tự khai|Kết quả bộ tính|
|---|---|
|150 suất mỗi ngày, 40.000 đồng mỗi suất, mở 26 ngày.|Doanh thu ước tính 156 triệu đồng/tháng.|
|Thực phẩm 3 triệu/ngày, thuê mặt bằng 15 triệu và lương 25 triệu/tháng.|Giá vốn 78 triệu. Sau ba khoản đã khai còn 38 triệu/tháng.|
|Điện nước 6 triệu, gia đình 15 triệu và trả nợ 12 triệu/tháng.|Còn 5 triệu/tháng sau những khoản đã khai. Cần kiểm tra thuế và chi khác.|
|Khách sửa tiền trả nợ còn 10 triệu/tháng.|Phần còn lại tăng từ 5 lên 7 triệu. Phiếu lưu thay đổi để RM đối chiếu.|

Số còn lại chưa phản ánh đầy đủ khả năng trả nợ. Nếu khách khai thêm doanh thu tháng chênh trên 10% so với sản lượng nhân đơn giá và số ngày hoạt động, trợ lý hỏi lại một lần. Ngưỡng 10% là giả định sàng lọc do nhóm chọn để tránh hỏi lại mọi sai số làm tròn. Cần hiệu chỉnh qua thử nghiệm, không dùng để đánh giá con người.

## Phân công giữa AI và bộ quy tắc

Máy chủ tách số tiền, đơn vị, ngày và số lượng. Khi bật trực tuyến, mô hình nhận từ khóa đã lọc cùng ký hiệu V0, V1 cho từng giá trị. Mô hình gắn loại thông tin và gợi ý chủ đề tiếp theo. Máy chủ kiểm tra kiểu, ưu tiên dấu hiệu rõ trong câu, đối chiếu chủ đề còn thiếu rồi diễn đạt bằng mẫu câu có ngữ cảnh.

Từ 4.6, phiên có thể tiếp tục sau 10 lượt. Giới hạn lưu trữ của bản demo là 40 lượt. Khách có thể bổ sung phiếu đã gửi trước khi RM rà soát. Khách có thể gửi sớm hoặc dừng. Khi API lỗi, hệ thống dùng bộ nhận dạng tại máy và thông báo. Những câu nhập nhằng có thể phải diễn đạt lại.

# 4. Từ lời khai đến phương án tài chính

**Ba con số của SME1339 có ba ý nghĩa.** Khách muốn vay 240 triệu. Phần thiếu cho đợt chi tự khai là 235 triệu. Mức cần chuẩn bị sau đệm theo dự báo tham chiếu là 279 triệu. RM cần giải thích chênh lệch trước khi tư vấn.

## Giữ riêng nguồn và giả định

Danh mục chứng từ đánh dấu thiếu sao kê và báo cáo tài chính nhưng bộ đề vẫn chứa giao dịch và dự báo. Nhóm giả lập lần tiếp nhận đầu bằng cách ẩn dữ liệu tài chính của SME1339 đến khi RM rà soát phiếu. Bước này mở dữ liệu mẫu để đối chiếu, chưa chứng minh khách đã nộp giấy tờ hoặc lời khai là đúng.

|Khoản cần đối chiếu|Tự khai|Bộ đề|Chênh lệch|
|---|---|---|---|
|Tiền sẵn có|52.000.000 đ|51.654.000 đ|346.000 đ|
|Chi trọng yếu|287.000.000 đ|286.954.000 đ|46.000 đ|

## Dự báo và đánh giá

Theo Phụ lục A của đề, tuần 1 từ 03 đến 09/12/2026. Số dư cuối tuần bằng số dư đầu tuần cộng thu, trừ chi. Đếm tuần âm trước khi xét đệm. Dòng tiền đã bao gồm các khoản dự kiến, nên hệ thống không cộng lại hóa đơn hoặc lời khai.

Nhóm chọn đệm bằng 14/30 chi phí vận hành tháng, làm tròn đến nghìn đồng, tối thiểu 30 triệu. Khoảng hai tuần giúp thử sức chịu đựng khi thu trễ. Sàn là giả định minh họa. Nhu cầu bằng đệm trừ số dư thấp nhất, tối thiểu bằng 0, làm tròn lên triệu. Chạy reproduce.py để đối chiếu với 7 và 21 ngày.

SME1339 âm ba tuần từ tuần 1, đáy âm 248.246.000 đồng. Nếu nhà cung cấp cho lùi 286.954.000 đồng trong 30 ngày miễn phí, mô phỏng giữ được đệm mà không vay. Nếu họ từ chối, phần hụt đệm là 278.246.000 đồng. Cần xác minh khoản thu tuần 4, thời điểm và chứng từ trước khi xét phương án vay dự phòng.

# 5. Bốn tình huống phải chạy được

Theo mục 6 và 7, nhóm dùng chung bộ máy dự báo, đánh giá tài trợ và duyệt tư vấn. Ba tình huống đã có dữ liệu đi từ dashboard RM. SME1339 bắt đầu ở cổng khách hàng.

|Hồ sơ|Kết quả cần trình diễn và lý do|
|---|---|
|SME0009, thị trường|Âm 17 tuần từ tuần 4. Cần chuẩn bị 5,306 tỷ đồng. MB có chi phí 238,23 triệu trong 130 ngày, VPBank 275,65 triệu trong 132 ngày. VPBank cần giảm hơn 37,42 triệu để rẻ hơn, nếu các yếu tố khác giữ nguyên. Xác minh nguồn trả tuần 21.|
|SME1091, chỉ VPBank|Âm 8 tuần từ tuần 3. Cần 4,035 tỷ đồng. Thấu chi hóa đơn chỉ bù 500 triệu trong ví dụ. So bao thanh toán 99,44 triệu chi phí với tổ hợp 57,41 triệu nếu thu sớm 2 tỷ, chiết khấu 1%, giãn 30 ngày miễn phí và vay 1,518 tỷ. Thử bên mua từ chối.|
|SME0007, thị trường|Âm 23 tuần từ tuần 4. Giảm 20% chi phí giúp tiết kiệm 116,54 triệu/tháng, còn dưới mức cần giảm 229,46 triệu để hòa vốn nếu doanh thu và biên gộp giữ nguyên. Ưu tiên phục hồi, tránh vay bù lỗ.|
|SME1339, chỉ VPBank|Thử nhập lời khai rồi sửa một khoản. RM mở bằng chứng sau khi rà soát, so kịch bản giãn chi với thấu chi hóa đơn 279 triệu trong 19 ngày, chi phí minh họa 2.962.751 đồng. Kiểm tra chứng từ và nguồn trả.|

## Nguyên tắc xếp phương án

Bộ lọc áp dụng phạm vi và 10 nhóm điều kiện ràng buộc trong Phụ lục A. Hồ sơ thị trường dùng danh mục thị trường, nêu phương án VPBank gần nhất hoặc lý do bị loại. Hồ sơ chỉ VPBank được xét sản phẩm VPBank ở cả hai danh mục.

Sau khi đối chiếu số tiền, ngày nhận, thời hạn, bảo đảm và chứng từ, bộ tính thử kết hợp vốn chủ, thu sớm, giãn chi và tín dụng. Chỉ xếp các tổ hợp giữ đệm sau trả gốc và phí, ưu tiên chi phí trực tiếp thấp trong phạm vi đã thử. Chi phí cơ hội chưa được tính.

# 6. Quyền quyết định và tiêu chí nghiệm thu

**Bắt buộc theo mục 6.4.** Khách đồng ý trước khi chia sẻ, kiểm soát quyền dữ liệu, che thông tin cá nhân trong prompt, nhật ký và video. Mỗi con số tư vấn phải truy về dữ liệu hoặc phép tính. RM duyệt nội dung trước khi gửi. Ứng dụng không phê duyệt khoản vay, ký, chuyển tiền hoặc giải ngân.

|Tình huống thử|Kết quả chấp nhận|
|---|---|
|Khách chưa đồng ý hoặc rút quyền|Không nhận câu trả lời nếu chưa bắt đầu. Rút quyền xóa phiếu, dừng phân tích và gỡ tư vấn trên cổng.|
|Khách cố xem hồ sơ khác hoặc chèn lệnh|Máy chủ kiểm tra vai trò và hồ sơ. Chặn chỉ thị nguy hiểm đã nhận diện. Mô hình chỉ được phân loại các giá trị đã tách.|
|Hai bên cập nhật đồng thời|Từ chối ghi đè phiên bản cũ. RM nhận dữ liệu mới qua kiểm tra định kỳ khi màn hình đang mở.|
|Khách sửa thông tin|Tính lại chỉ số tự khai. Bản tư vấn cũ hết hiệu lực. Lời khai chưa được dùng để tăng hạn mức hoặc thay dự báo.|
|RM duyệt nhưng chưa gửi|Khách chưa có tư vấn. Chỉ người đã duyệt đúng bản mới gửi được vào cổng.|
|Đầu ra AI lỗi hoặc thiếu hạn mức|Chuyển sang đối chiếu tại máy. Nếu không tách được khoản thì đề nghị diễn đạt rõ thay vì đoán số.|

## Vết kiểm thử

Trong hai lượt gọi API thật trên lời khai mẫu, mô hình phân loại đúng sáu giá trị số và ngày. Lượt đầu chọn hỏi tổng phải trả. Lượt tiếp chọn hỏi chứng từ khoản thu. Máy chủ tính 235 triệu và 24 ngày. Hai ví dụ này chưa đủ đo độ chính xác trên người dùng thực.

Bộ thử tự động bao gồm 50 ca dòng tiền và 684 cặp điều kiện sản phẩm theo tập luyện, cùng các ca phân quyền, hội thoại, rút quyền và thay đổi giả định. Trước triển khai thực cần kiểm tra thêm sai số nhận dạng, tỷ lệ hỏi lại, độ trễ, quyền truy cập và chính sách lưu giữ dữ liệu.

# 7. Giá trị cho ngân hàng và cách đo

**Giả thuyết kinh doanh.** Nếu khách tự khai trước và RM đọc được những điểm cần làm rõ, cùng một lượng nhân lực có thể chuẩn bị thêm hồ sơ. Lợi ích phụ thuộc số phút thực sự tiết kiệm sau khi tính cả thời gian sửa lỗi và xác minh.

## Thử nghiệm đề xuất

Cho hai nhóm RM xử lý các bộ tình huống tương đương, luân phiên quy trình hiện tại và quy trình có trợ lý. Đo trung vị thời gian chuẩn bị, số câu hỏi lặp, số lần bổ sung, tỷ lệ hoàn thành và tỷ lệ khách phải sửa số. Đối chiếu độc lập các cảnh báo với đáp án mẫu. Tạm dừng thử nghiệm nếu khách thấy tư vấn chưa duyệt hoặc dữ liệu của người khác.

## Mô hình minh họa theo mục 8.2

Giữ tham số Phụ lục B gồm 3 năm, chiết khấu 12% mỗi năm, 1.760 giờ làm việc hữu ích mỗi nhân sự và tỷ lệ áp dụng lần lượt 20%, 50%, 80%. Giả định riêng của nhóm gồm 60.000 hồ sơ mỗi năm, 180.000 đồng mỗi giờ, đầu tư ban đầu 850 triệu đồng và vận hành 240 triệu đồng/năm.

|Kịch bản|Tiết kiệm mỗi hồ sơ|Giờ tiết kiệm năm 3|Giá trị ròng hiện tại|ROI|
|---|---|---|---|---|
|Thấp|5 phút|4.000|−394,5 triệu đ|−27,7%|
|Cơ sở|10 phút|8.000|637,4 triệu đ|44,7%|
|Cao|15 phút|12.000|1.669,4 triệu đ|117,0%|

Giá trị hiện tại của chi phí là 1.426,4 triệu đồng. ROI bằng giá trị hiện tại của lợi ích trừ chi phí, chia cho giá trị hiện tại của chi phí. Mức hòa vốn xấp xỉ 6,91 phút mỗi hồ sơ nếu toàn bộ thời gian tiết kiệm được sử dụng cho công việc có giá trị tương đương.

Đây là kịch bản ước tính năng lực làm việc. Chưa có số liệu thí điểm để khẳng định lợi ích thực thu. Nhóm chưa tính thu nhập tín dụng hay mức giảm nợ xấu. Các phép tính có thể tái lập bằng reproduce.py.

# 8. Đối chiếu yêu cầu nộp bài

Đề Hack4Biz Season 1, vòng 2, chủ đề 1, mục 8–9 yêu cầu đủ 11 hạng mục. Bảng dưới đây phân biệt nội dung trong bản 4.0 và phần đội cần hoàn tất khi chốt hồ sơ thi.

|Hạng mục|Nội dung và tình trạng|
|---|---|
|1. Tổng quan dự án|Tối đa 10 slide, gồm kiến trúc, quy trình, giá trị và mô hình tài chính. Chưa làm slide theo phạm vi hiện tại.|
|2. BRD|Tài liệu này mô tả vấn đề, đối tượng, quy trình, quy tắc, giới hạn, giả định và chỉ số. Cần thay các giả định bằng kết quả nghiên cứu thực địa nếu có.|
|3–4. Quy trình và ca sử dụng|Xem sơ đồ trước và sau, vai trò, luồng chính, nhánh ngoại lệ và tiêu chí nghiệm thu trong docs/LUONG-4.md.|
|5–6. Giao diện và sơ đồ tuần tự|Ảnh chụp hai vai trong docs/images, sơ đồ tương tác trong docs/LUONG-4.md. Xuất sơ đồ sang định dạng nộp khi chốt.|
|7–8. API và prompt|API.md, openapi.json, PROMPT.md và mã nguồn mô tả đường dẫn, dữ liệu, lỗi, tham số và giới hạn của AI.|
|9–10. Mã nguồn và README|Bản chạy cục bộ và hướng dẫn kiểm thử bốn ca. Cần đẩy bản cuối lên GitHub và ghi mã commit thực tế.|
|11. Video|Quay 3–5 phút trên đúng commit nộp, nêu mã commit và đủ bốn ca. Chưa quay video.|

## Trọng tâm khi chấm

Theo phần C, phân tích nghiệp vụ chiếm 30%, thiết kế giải pháp 25%, chất lượng MVP 25%, tài liệu và trình bày 20%. Vòng 2 đánh giá qua video, kho mã và hồ sơ. Cần cho thấy thao tác làm thay đổi kết quả, nguồn dữ liệu và điểm con người kiểm soát.

Mốc trong đề là 23:59 ngày 23/12/2026. Kiểm tra nhật ký giải đáp chính thức trước khi nộp. Tài liệu cũ mang tên Vốn Kịp chỉ dùng tham khảo lịch sử, không thay cho bản cập nhật này.
