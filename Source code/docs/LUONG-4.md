# De Fuste 4.5 – Quy trình tiếp nhận và tư vấn

## Quy trình trước khi có trợ lý

Giả thuyết nghiệp vụ dựa theo Phụ lục C của đề. Cần phỏng vấn RM để đo thời gian thực tế.

```mermaid
flowchart LR
 A[Khách nêu nhu cầu] --> B[RM hỏi và ghi lại thu chi]
 B --> C[RM rà soát chứng từ]
 C --> D{Còn thiếu dữ kiện?}
 D -->|Có| B
 D -->|Đủ để phân tích| E[RM dự báo và so sánh]
 E --> F[Kiểm tra và gửi tư vấn]
```

## Quy trình mới

```mermaid
flowchart TD
 A[Chủ hộ đồng ý chia sẻ] --> P[Đọc thông tin ngành và chứng từ đã lọc]
 P --> B[Khách gõ theo cách tự nhiên]
 B --> C[Máy chủ tách đơn vị, lọc từ và đối chiếu ngành]
 C --> D[AI xác định chủ đề còn thiếu và viết câu hỏi]
 D --> E[Tính chỉ số tự khai và cập nhật phiếu RM]
 E --> F{Hỏi thêm?}
 F -->|Khách còn muốn tiếp tục| B
 F -->|Khách xác nhận phiếu| O[Lưu bản tổng hợp và nhật ký]
 O --> G[RM xem nguồn và thay đổi]
 G -->|Khách mới| U[Rà soát lời khai và xác định bằng chứng cần bổ sung]
 G -->|Cần hỏi lại| B
 G -->|Mở dự báo và số gốc| H[Phân tích và dự báo 26 tuần]
 I[Hồ sơ đã có dữ liệu và quyền truy cập] --> H
 H --> J[So điều kiện và chi phí]
 J --> K[Kiểm tra rủi ro và phương án không vay]
 K --> L[RM đọc bản nháp]
 L -->|Chưa đạt| J
 L -->|Duyệt nội dung| M[RM gửi bản đã duyệt]
 M --> N[Khách đọc tư vấn]
```

## Sơ đồ tuần tự

```mermaid
sequenceDiagram
 participant C as Chủ hộ
 participant UI as Cổng khách
 participant API as Máy chủ
 participant L as AI trực tuyến
 participant DB as Kho riêng và dữ liệu mẫu
 participant RM as Chuyên viên
 C->>UI: Đồng ý và nhập nhu cầu
 UI->>API: start, sau đó answer cùng phiên bản
 API->>DB: Kiểm tra chủ hồ sơ, đồng ý và phiên bản
 API->>API: Lọc định danh, tách đơn vị và ký hiệu
 opt Chế độ trực tuyến, kể cả tin chỉ có chữ
  API->>L: Từ khóa, thẻ ngữ cảnh, ký hiệu, chủ đề còn thiếu
  L-->>API: Ánh xạ, chủ đề, câu hỏi và lý do cho RM
 end
 API->>API: Kiểm tra nội dung, ghép số và tính tại máy
 API->>DB: Kiểm tra lại phiên bản, lưu tóm tắt
 API-->>UI: Lời khai đã chuẩn hóa và câu hỏi tiếp
 RM->>API: GET current khi mở phiếu
 API-->>RM: Phiếu, số liệu, nhận định và căn cứ
 opt RM chủ động hỏi thêm
  RM->>API: follow, chọn chủ đề
  API-->>UI: Hiện câu hỏi chuyên viên
  UI->>API: Trả lời
 end
 UI->>API: submit, xác nhận thông tin
 API->>DB: Lưu phiên bản, nguồn và sự kiện trong cùng giao dịch
 API-->>RM: Tổng hợp, điểm ưu tiên và phiên bản
 RM->>API: Xem chi tiết hoặc yêu cầu in
 opt Khách cần bổ sung
  RM->>API: Yêu cầu làm rõ một chủ đề
  UI->>API: Trả lời và xác nhận gửi lại
  API->>DB: Lưu bản tiếp theo và chênh lệch
 end
 RM->>API: review, xác nhận đã đọc phiếu
 opt Đã có hồ sơ tham chiếu
 API->>DB: Mở dữ liệu tham chiếu
 RM->>API: Chạy năm bước và kiểm tra giả định
 API-->>RM: Nhu cầu, đệm, chi phí, rủi ro, căn cứ
 RM->>API: Tạo nháp, duyệt, sau đó gửi
 API-->>UI: Chỉ trả đúng bản đã gửi
 end
```

[Mẫu phiếu nội bộ](Tong-hop-phong-van-SME1339.pdf) · [Hai phiên bản](images/v45-update.png) · [Nhật ký](images/v45-history.png)

## Ca sử dụng và nghiệm thu

|Người dùng|Mong muốn|Điều kiện nghiệm thu|
|---|---|---|
|Chủ hộ|Nhắn nhiều khoản trong một câu|Trợ lý ghi đúng số, mục đích và ngày. Câu mơ hồ được hỏi lại. Không cần chọn đáp án.|
|Chủ hộ|Sửa lời khai|Tính lại số còn lại, giữ dấu thay đổi, không ghi đè số liệu của đề. Dừng phiên xóa phiếu hiện hành.|
|RM|Biết điều gì cần xác minh|Mở chi tiết phép tính 235 triệu, thấy chênh 5 triệu và khoảng trống 24 ngày. Có thể gửi câu hỏi bổ sung trong phạm vi thư viện.|
|RM|So sánh thị trường|SME0009 hiển thị phương án MB và VPBank cùng chênh lệch, kiểm tra nguồn trả còn thiếu.|
|RM|Giới hạn tư vấn VPBank|SME1091 chỉ xét sản phẩm của VPBank, so sánh với biện pháp phi tín dụng.|
|RM|Tránh vay bù lỗ|SME0007 giữ cảnh báo phục hồi khi thử giảm 20% chi phí.|
|Chủ hộ|Chỉ nhận tư vấn được kiểm tra|Bản nháp và bản mới duyệt vẫn ẩn. RM đã duyệt phải bấm gửi. Việc này không cấp tín dụng.|

## Màn hình đã thử

[Bắt đầu suy luận](images/v41-start.png), [tiến độ xử lý](images/v41-running.png), [kết quả chi tiết](images/v41-result.png).

[Tiếp nhận](images/v4-welcome.png), [hội thoại trên điện thoại](images/v4-talk.png), [chuyên viên theo dõi](images/v4-rm.png), [đối chiếu](images/v4-compare.png), [phân tích](images/v4-forecast.png), [khách nhận tư vấn](images/v4-sent.png).

## Gợi ý trình diễn trong 4 phút 45 giây

- **00:00–00:15** Hiện mã commit thực tế, hồ sơ giả lập và hai điểm bắt đầu.
- **00:15–01:05** SME0009. Bấm Chạy từng bước. Chọn tuần âm, so MB với VPBank và xác định nguồn trả chưa đủ căn cứ.
- **01:05–01:50** SME1091. Bấm Bắt đầu suy luận, mở tổ hợp vốn, so với chỉ dùng tín dụng. Thử tình huống bị từ chối trả sớm.
- **01:50–02:25** SME0007. Chạy mô phỏng giảm 20% chi phí. Nêu lý do ưu tiên phục hồi thay vì tăng nợ.
- **02:25–04:15** SME1339. Hai phiên đăng nhập riêng. Gõ lời khai tự nhiên, sửa một số, mở phép tính, RM hỏi thêm, khách gửi phiếu. RM rà soát, so với dự báo 26 tuần và kiểm tra trường hợp không được giãn chi.
- **04:15–04:45** Mở bản tư vấn theo tổ hợp. Cho thấy khách chưa nhận được khi vừa duyệt. Gửi sau đó đối chiếu cổng khách. Che thông tin cá nhân và không quay mật khẩu hay khóa.

Dùng đúng phiên bản nộp theo mục 7–8 của đề. Màn hình mô phỏng các dịch vụ ngân hàng, chưa có kết nối CIC hoặc nộp tệp thật.
