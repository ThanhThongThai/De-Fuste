# Quy trình nghiệp vụ và tương tác hệ thống

Năm sơ đồ dùng cú pháp Mermaid. Tệp mô tả đúng ranh giới mô phỏng, dữ liệu đầu vào và quyền gửi tư vấn của RM.

## Khách bổ sung thông tin trước khi nhận tư vấn

[Xem hướng dẫn hai vai và ảnh chụp](TRAO-DOI.md). Ví dụ dưới đây bắt đầu từ chuyên viên. Khách cũng có thể tự mở mục Trao đổi để cung cấp thông tin.

```mermaid
sequenceDiagram
    actor RM as Chuyên viên
    participant VK as De Fuste
    actor SME as Khách hàng
    RM->>VK: Mở hồ sơ có quyền truy cập
    VK-->>RM: Gợi ý câu hỏi và lý do cần xác minh
    RM->>VK: Kiểm tra rồi gửi câu hỏi
    VK-->>SME: Hiện câu hỏi và dự báo trong cổng SME
    SME->>VK: Điền câu trả lời, kiểm tra thông tin và gửi
    VK-->>RM: Đưa phản hồi và trạng thái chứng từ mẫu để đối chiếu
    alt Cần sửa hoặc bổ sung
        RM->>VK: Hỏi lại
        VK-->>SME: Mở lại biểu mẫu
    else Đã đủ thông tin
        RM->>VK: Xác nhận phản hồi
        RM->>VK: Bắt đầu suy luận
        VK-->>RM: Cập nhật các phương án, điều kiện và rủi ro
        RM->>VK: Lập nháp, kiểm tra và duyệt nội dung
        Note over VK,SME: Khách chưa xem được bản đã duyệt
        RM->>VK: Gửi đúng bản vừa duyệt
        VK-->>SME: Hiện bản tư vấn trong cổng SME
    end
```

## Hiện trạng khi doanh nghiệp cần vốn

As-Is. Đây là giả thuyết quy trình dựa trên Phụ lục C và nghiên cứu ở BRD. Cần đối chiếu với RM tại chi nhánh trước khi thí điểm.

~~~mermaid
flowchart TD
    N1["SME • Phát sinh nhu cầu<br/>Nhận đơn hàng hoặc đến hạn chi trả nhà cung cấp."]
    N2["SME • Ước tính khoản thiếu<br/>Kế toán tổng hợp tiền hiện có và các hóa đơn đang chờ thu."]
    N3["SME • Tìm nguồn bù đắp<br/>Hỏi khách mua, nhà cung cấp và ngân hàng về lịch thanh toán."]
    N4["RM • Đối chiếu hồ sơ<br/>Thu thập dữ liệu khách đồng ý cung cấp, tra điều kiện và hạn mức."]
    N5{"RM • Nguồn trả đã rõ?<br/>So ngày thu dự kiến với kỳ dùng vốn và tổng nghĩa vụ."}
    N6["RM • Trao đổi phương án<br/>Nếu đủ căn cứ, RM giải thích sản phẩm và giấy tờ hoặc đề nghị chưa vay."]
    N7["SME • Chuẩn bị hồ sơ<br/>Chọn hành động ngoài tín dụng hoặc bổ sung giấy tờ để đề nghị vay."]
    N1 --> N2 --> N3 --> N4 --> N5 --> N6 --> N7
    N5 -->|Cần đối chiếu| N2
    N7 -->|Thiếu giấy tờ| N4
~~~

Đối chiếu ngày thu với hạn chi ngay khi phát hiện lịch lệch. Cho RM thấy tác động nếu bên mua không trả sớm, chi phí vượt dự kiến hoặc hồ sơ chưa có bằng chứng nguồn trả.

## Quy trình tư vấn có kiểm soát

To-Be. SME kiểm soát quyền dùng dữ liệu. Bộ tính xử lý số tiền. GPT có thể chọn phép thử. RM chịu trách nhiệm về nội dung tư vấn cuối cùng.

~~~mermaid
flowchart TD
    N1["SME • Ghi nhận sự đồng ý<br/>Kiểm tra quyền dữ liệu và CIC. Bản mô phỏng mặc định đã đồng ý."]
    N2["Hệ thống • Cập nhật và cảnh báo<br/>Đọc dự báo, đối chiếu nguồn và tính số dư 26 tuần. RM mở hồ sơ."]
    N3["Bộ tính • So sánh phương án<br/>Áp 10 điều kiện, tính chi phí và thử tổ hợp vay, vốn chủ, thu sớm, giãn chi."]
    N4["GPT • Chọn điều cần xác minh<br/>Nếu RM bật GPT, mô hình nhận chỉ số đã lọc và gợi ý thứ tự thử rủi ro."]
    N5["Bộ tính • Kiểm tra phản biện<br/>Thử riêng từng giả định và thử cặp rủi ro độc lập. Tìm tổ hợp thay thế."]
    N6{"RM • Nội dung đã đủ căn cứ?<br/>Kiểm chứng nguồn, yêu cầu giấy tờ và đọc nháp. Nếu đạt, duyệt rồi gửi."}
    N7["SME • Đọc bản đã gửi<br/>Khách xem tư vấn, hỏi thêm, nộp trạng thái chứng từ hoặc chuyển giả định."]
    N1 --> N2 --> N3 --> N4 --> N5 --> N6 --> N7
    N1 -->|Rút quyền| End["Dừng và gỡ tư vấn"]
    N3 -->|Không dùng GPT| N5
    N6 -->|Trả lại| N2
    N7 -->|Dữ liệu mới| N2
~~~

RM chỉ xác nhận nội dung tư vấn. Duyệt nội dung không cấp hạn mức, không phê duyệt khoản vay và không làm phát sinh giao dịch.

## Phân tích một hồ sơ

UC01–UC06. Dữ liệu mô phỏng thay cho kết nối ngân hàng, CIC và hóa đơn. Chỉ máy chủ được gọi GPT khi RM chủ động yêu cầu.

~~~mermaid
sequenceDiagram
    participant P0 as SME
    participant P1 as RM
    participant P2 as Giao diện
    participant P3 as FastAPI
    participant P4 as Bộ tính
    participant P5 as Dữ liệu
    participant P6 as GPT
    Note over P0,P5: Xác thực, quyền và dữ liệu
    P1->>P2: Chọn hồ sơ và giới hạn nguồn vốn
    P2->>P3: POST /open rồi /review, kèm phiên bản
    P3->>P5: Đọc phiên, quyền, đồng ý và phiên bản
    P5-->>P3: Trạng thái và đầu vào đúng quyền
    opt RM bật GPT và còn lượt
    P3->>P6: Chỉ số đầu vào đã lọc
    P6-->>P3: Chọn một công cụ dự báo
    end
    P3->>P4: Tính dòng tiền, lọc và thử tổ hợp
    P4-->>P3: Ứng viên, chi phí và phép thử cho phép
    opt RM bật GPT và còn lượt
    Note over P0,P5: Lượt GPT thứ hai để chọn phép thử
    P3->>P6: Chỉ số đã lọc, kết quả sàng lọc, danh sách phép thử
    P6-->>P3: Kế hoạch JSON, phản biện và câu hỏi xác minh
    end
    P3->>P5: Kiểm tra lại phiên bản và đồng ý
    P5-->>P3: Còn quyền hoặc dừng xử lý
    Note over P0,P5: Thực thi và lưu kết quả nội bộ
    P3->>P4: Chạy kiểm tra đơn và cặp rủi ro độc lập
    P4-->>P3: Mức hụt, tuần đáy và dự phòng
    P3->>P5: Lưu kết quả, tăng phiên bản, gỡ nháp cũ
    P3-->>P2: Phân tích và nhãn chế độ
    P2-->>P1: RM mở bằng chứng và hỏi tiếp
~~~

Thiếu đồng ý trả 403. Khác phiên bản trả 409. Nguồn lỗi trả 503. Khi thiếu khóa hoặc GPT lỗi, máy chủ dùng danh sách thử cục bộ. Chat là yêu cầu riêng và chỉ giữ ngữ cảnh đã lọc.

## Duyệt, gửi và thu hồi bản cũ

UC07–UC10. Trạng thái bản nháp, bản đã gửi và nhật ký nằm trong cơ sở dữ liệu phiên. Dữ liệu gốc của ban tổ chức chỉ được đọc.

~~~mermaid
sequenceDiagram
    participant P0 as SME
    participant P1 as RM
    participant P2 as Giao diện
    participant P3 as FastAPI
    participant P4 as Bộ tính
    participant P5 as Dữ liệu
    Note over P0,P5: Chứng từ và soạn nháp
    P1->>P3: RM yêu cầu giấy tờ qua /documents
    P0->>P3: Khách nộp mẫu. RM kiểm tra bằng thao tác riêng.
    P1->>P2: Chọn tạo bản nháp theo tổ hợp
    P2->>P3: POST /draft với mix=true
    P3->>P4: Dựng văn bản từ số liệu đã tính
    P3->>P5: Lưu nháp chờ duyệt và mã băm
    P3-->>P1: RM đọc và kiểm tra thông qua giao diện
    Note over P0,P5: Duyệt trước khi đưa lên cổng SME
    P1->>P3: POST /decision, approve và checked=true
    P3->>P5: Kiểm tra quyền, phiên bản, mã băm và ghi người duyệt
    P1->>P3: POST /decision, send sau khi duyệt
    P3->>P5: Đúng người và bản đã duyệt thì lưu bản gửi
    P0->>P3: Mở cổng SME, GET /current
    P3-->>P0: Chỉ trả tư vấn đã gửi và dữ liệu được phép
    Note over P0,P5: Dữ liệu thay đổi, không gọi GPT
    P1->>P3: POST /adjust hoặc phát hiện nguồn thay đổi
    P3->>P4: Tính lại theo giới hạn đã lưu
    P3->>P5: Gỡ nháp và bản gửi, xóa ngữ cảnh, tăng phiên bản
    P3-->>P1: Cảnh báo nhu cầu trước và sau, chờ RM xem
~~~

Thiếu xác nhận, bản cũ hoặc gửi sai người duyệt bị chặn. RM có thể trả lại thay vì gửi. SME rút quyền qua /consent sẽ làm mất hiệu lực kết quả hiện hành. Xem /history để đối chiếu thao tác.
