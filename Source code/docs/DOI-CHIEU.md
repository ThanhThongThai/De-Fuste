# Đối chiếu kết quả De Fuste

Chạy lại với Python 3.11 và tệp SQLite gốc. Không đọc điều chỉnh trong phiên cá nhân.

SHA-256 của dữ liệu gốc 28ca2d95eda87c22b0f21bc1ec7cc1082f00a57781509fd80ffbd33e1f946817

## Dữ liệu giả lập ngày 03/12/2026

1.350 hồ sơ. 25 sản phẩm.
- Không cần thêm vốn — 120 hồ sơ.
- Cần vốn, chưa thuộc nhóm khẩn hoặc rủi ro — 980 hồ sơ.
- Khẩn ở tuần 1 — 210 hồ sơ.
- Rủi ro cơ cấu hoặc không hồi phục — 40 hồ sơ.

Các tập có thể giao nhau. Có 1228 hồ sơ có tuần âm, 25 hồ sơ vượt cả hai ngưỡng lỗ, 150 hồ sơ lệch tổng công nợ.
Ở giả định mặc định, 30526 tổ hợp được xét, 1237 hồ sơ có ít nhất một tổ hợp giữ đệm, gồm cả trường hợp không cần vốn.

## Ca thứ tư SME1339 và các hộ thiếu chứng từ

Trong 50 hộ, 33 hộ thiếu ít nhất một mục, 16 hộ thiếu sao kê hoặc báo cáo tài chính, 4 hộ thiếu cả hai. Trong nhóm cuối có 3 hộ có tuần âm.

- SME1319 · 8 tháng hoạt động, 4 nhân sự, 23 tuần âm.
- SME1332 · 8 tháng hoạt động, 6 nhân sự, 3 tuần âm.
- SME1339 · 10 tháng hoạt động, 2 nhân sự, 3 tuần âm.
- SME1346 · 17 tháng hoạt động, 3 nhân sự, 0 tuần âm.

## Kiểm tra bổ sung về đệm, gồm cả ca cũ SME1333

Các hồ sơ dưới đệm sau phí, có sản phẩm đủ mức nhưng chưa có tổ hợp giữ đệm ở mặc định.
- SME1333 · hụt 340.142 đ. Thử vốn chủ tối đa 1 triệu đồng · khoản vay trong tổ hợp 361.000.000 đ
- SME1336 · hụt 3.638.655 đ. Thử vốn chủ tối đa 1 triệu đồng · khoản vay trong tổ hợp 0 đ
- SME1344 · hụt 25.457.512 đ. Thử vốn chủ tối đa 1 triệu đồng · chưa có tổ hợp phù hợp
## Dự báo và giả định đệm

Đơn vị đồng. Số tuần âm đếm tất cả các tuần có số dư cuối tuần nhỏ hơn 0. Ba cột cuối là nhu cầu làm tròn khi đổi số ngày đệm, giữ sàn 30 triệu.

| Hồ sơ | Âm từ | Số tuần âm | Số dư thấp nhất | Đệm 14 ngày | 7 ngày | 14 ngày | 21 ngày |
|---|---:|---:|---:|---:|---:|---:|---:|
| SME0009 | 4 | 17 | -4.959.512.000 đ | 345.848.000 đ | 5.133.000.000 đ | 5.306.000.000 đ | 5.479.000.000 đ |
| SME1091 | 3 | 8 | -3.157.704.000 đ | 877.044.000 đ | 3.597.000.000 đ | 4.035.000.000 đ | 4.474.000.000 đ |
| SME0007 | 4 | 23 | -3.076.525.000 đ | 271.922.000 đ | 3.213.000.000 đ | 3.349.000.000 đ | 3.485.000.000 đ |
| SME1339 | 1 | 3 | -248.246.000 đ | 30.000.000 đ | 279.000.000 đ | 279.000.000 đ | 282.000.000 đ |
| SME1333 | 1 | 3 | -331.675.000 đ | 30.000.000 đ | 362.000.000 đ | 362.000.000 đ | 362.000.000 đ |
| SME0024 | Không | 0 | 1.550.232.000 đ | 149.793.000 đ | 0 đ | 0 đ | 0 đ |

## So sánh phạm vi và rủi ro

### SME0009

Chưa chốt vay. Khoản thu tuần 21 chưa có hóa đơn, đơn hàng hoặc vụ mùa đủ căn cứ để làm nguồn trả nợ. P-VPB-REV chênh 37.418.202 đ so với P-MB-WC. Cần giảm tổng chi phí nhiều hơn mức chênh để rẻ hơn, nếu các điều kiện còn lại giữ nguyên.

Sản phẩm vượt bộ lọc hồ sơ, giả định dùng tối đa phần còn thiếu. Chi phí của khoản nhỏ hơn nhu cầu chỉ phản ánh phần được tài trợ.

- P-MB-WC — 5.306.000.000 đ trong 130 ngày, chi phí 238.232.132 đ.
- P-VPB-REV — 5.306.000.000 đ trong 132 ngày, chi phí 275.650.334 đ.
- P-TCB-OD — 2.000.000.000 đ trong 135 ngày, chi phí 116.904.110 đ.
- P-NV-FAST — 1.500.000.000 đ trong 139 ngày, chi phí 165.953.425 đ.
- P-EXIST — 208.629.000 đ trong 139 ngày, chi phí 9.549.950 đ.

Có 4/12 tổ hợp duy trì đệm.
Mức chi phí thấp nhất trong các tổ hợp đã thử là 215.782.816 đ, giãn chi 30 ngày, thu trước 0 đ, vay 4.806.000.000 đ.

Nhà cung cấp giữ hạn cũ + Vốn vay về muộn một tuần. Hụt đệm 499.360.000 đ ở tuần 4.

### SME1091

Đối chiếu phạm vi công nợ với bên mua trước khi đề xuất. Ưu tiên thu sớm nếu tổng chi phí thấp hơn.

Sản phẩm vượt bộ lọc hồ sơ, giả định dùng tối đa phần còn thiếu. Chi phí của khoản nhỏ hơn nhu cầu chỉ phản ánh phần được tài trợ.

- P-VPB-FACT — 4.035.000.000 đ trong 55 ngày, chi phí 99.437.877 đ.
- P-VPB-OD-HDDT — 500.000.000 đ trong 68 ngày, chi phí 19.002.740 đ.
- P-VPB-GROW — 500.000.000 đ trong 68 ngày, chi phí 23.567.123 đ.
- P-VPB-LIMIT — 134.259.000 đ trong 69 ngày, chi phí 2.652.259 đ.

Có 10/50 tổ hợp duy trì đệm.
Mức chi phí thấp nhất trong các tổ hợp đã thử là 57.409.342 đ, giãn chi 30 ngày, thu trước 2.000.000.000 đ, vay 1.518.000.000 đ.

Bên mua từ chối trả sớm + Nhà cung cấp giữ hạn cũ. Hụt đệm 2.516.748.000 đ ở tuần 4.

### SME0007

Chưa nên vay để bù lỗ. Rà soát biên gộp, chi phí và phương án thu hồi công nợ trước khi đánh giá lại. P-VPB-REV · Chưa có kỳ trả khả thi


Có 0/1 tổ hợp duy trì đệm.

### SME1339

Chưa chốt vay. Khoản thu tuần 4 chưa có hóa đơn, đơn hàng hoặc vụ mùa đủ căn cứ để làm nguồn trả nợ.

Sản phẩm vượt bộ lọc hồ sơ, giả định dùng tối đa phần còn thiếu. Chi phí của khoản nhỏ hơn nhu cầu chỉ phản ánh phần được tài trợ.

- P-VPB-OD-HDDT — 279.000.000 đ trong 19 ngày, chi phí 2.962.751 đ.
- P-VPB-LIMIT — 7.723.000 đ trong 20 ngày, chi phí 50.231 đ.

Có 2/6 tổ hợp duy trì đệm.
Mức chi phí thấp nhất trong các tổ hợp đã thử là 0 đ, giãn chi 30 ngày, thu trước 0 đ, vay 0 đ.

Nhà cung cấp giữ hạn cũ + Thu chậm hai tuần. Hụt đệm 302.646.000 đ ở tuần 5.

### SME1333

Chưa chốt vay. Nếu chỉ dùng P-VPB-OD-HDDT và trả gốc, phí cuối kỳ, số dư thấp nhất là 29.659.858 đ ở tuần 24, hụt 340.142 đ so với đệm. Chưa xác định nguồn trả. Xác minh lịch thu và thử bổ sung vốn chủ hoặc giãn chi.

Sản phẩm vượt bộ lọc hồ sơ, giả định dùng tối đa phần còn thiếu. Chi phí của khoản nhỏ hơn nhu cầu chỉ phản ánh phần được tài trợ.

- P-VPB-OD-HDDT — 362.000.000 đ trong 19 ngày, chi phí 3.844.142 đ.
- P-VPB-LIMIT — 9.748.000 đ trong 20 ngày, chi phí 57.580 đ.

Có 0/3 tổ hợp duy trì đệm.

## Giá trị thời gian có thể tái sử dụng, giả định của nhóm

60.000 hồ sơ mỗi năm, 180.000 đ/giờ, đầu tư ban đầu 850 triệu và vận hành 240 triệu mỗi năm. Tỷ lệ sử dụng 20%, 50%, 80%. Chiết khấu 12% cuối năm. Đơn vị tiền trong bảng là triệu đồng. Không tính doanh thu tín dụng.

| Phút tiết kiệm/ca | Giờ từng năm | Giá trị hiện tại chi phí | Giá trị hiện tại lợi ích | Giá trị ròng | ROI |
|---:|---|---:|---:|---:|---:|
| 5 | 1000 / 2500 / 4000 | 1426,4 | 1031,9 | -394,5 | -27,7% |
| 10 | 2000 / 5000 / 8000 | 1426,4 | 2063,9 | 637,4 | 44,7% |
| 15 | 3000 / 7500 / 12000 | 1426,4 | 3095,8 | 1669,4 | 117,0% |

Hòa vốn khi tiết kiệm 6,91 phút mỗi ca và toàn bộ thời gian tiết kiệm được dùng cho công việc có giá trị tương đương.
