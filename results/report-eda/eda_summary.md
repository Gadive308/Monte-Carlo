# 4.4. Phân bố throughput theo repository và tuần

Trong 104 tuần UTC trọn của giai đoạn 2023–2024, **pandas-dev/pandas có throughput điển hình cao nhất và cũng biến động mạnh nhất**. Trung vị đạt 25,5 issue/tuần, gần gấp đôi mức 13 của NumPy và SciPy. SymPy có trung vị thấp nhất, 6 issue/tuần. Các so sánh bên dưới chỉ dùng những tuần có đủ căn cứ để xác định throughput.

| Repository | Tuần hợp lệ | Tuần thiếu | Tổng issue quan sát¹ | Trung bình | Trung vị | SD tổng thể | CV |
|---|---:|---:|---:|---:|---:|---:|---:|
| matplotlib/matplotlib | 91 | 13 | 1.012 | 11,12 | 10,00 | 6,20 | 0,56 |
| numpy/numpy | 90 | 14 | 1.305 | 14,50 | 13,00 | 7,43 | 0,51 |
| pandas-dev/pandas | 100 | 4 | 3.232 | 32,32 | 25,50 | 22,46 | 0,69 |
| scikit-learn/scikit-learn | 103 | 1 | 1.257 | 12,20 | 12,00 | 5,34 | 0,44 |
| scipy/scipy | 87 | 17 | 1.151 | 13,23 | 13,00 | 5,04 | 0,38 |
| sympy/sympy | 96 | 8 | 652 | 6,79 | 6,00 | 3,75 | 0,55 |

¹ Tổng trên tuần hợp lệ. Trung bình, trung vị và SD có đơn vị issue/tuần. CV là tỷ số không có đơn vị. Bảng CSV đi kèm có cả số tuần bằng 0, cực trị và hai tứ phân vị; các số trong bảng trên được làm tròn.

## Phân tán và thay đổi theo thời gian

- Pandas có Q1–Q3 bằng 20–38,25 issue/tuần, SD bằng 22,46 và CV bằng 0,695. Tuần bắt đầu 27/03/2023 đạt 154 issue. Sáu quan sát của pandas nằm ngoài hàng rào 1,5 IQR và đều được giữ. SciPy có CV thấp nhất (0,381), dù trung bình throughput cao hơn Matplotlib. SymPy có SD thấp nhất (3,75) nhưng CV bằng 0,552 do mức trung bình thấp.
- Ở Matplotlib, trung vị giảm từ 17 issue/tuần trong quý II/2023 xuống 7 trong quý IV/2023; cả hai quý đều có đủ 13 tuần. Ở pandas, trung vị quý I/2023 là 39 (13/13 tuần), còn quý IV/2024 là 12 (10/12 tuần). Các quý được xác định theo ngày thứ Hai bắt đầu tuần. Đây là so sánh mô tả; riêng quý cuối của pandas còn hai tuần chưa xác định.
- Có 47/57 ô thiếu thuộc nửa cuối năm 2024. SciPy thiếu nhiều nhất (17/104 tuần), còn scikit-learn chỉ thiếu một tuần. Giai đoạn trống trên hình chuỗi thời gian biểu thị thiếu căn cứ gán sự kiện; diễn giải sự thay đổi ở cuối kỳ phải tính đến độ phủ không đều.
- Trong 567 tuần hợp lệ chỉ có một tuần bằng 0: sympy/sympy, ngày 19/06/2023 UTC. Quan sát này có mặt trong cả bảng thống kê và hai hình.

## Dữ liệu và bằng chứng xác minh

- Nguồn duy nhất cho tính toán: `F:/Project/qlda/results/graphql-weekly/54ccb9effc2747128bf2525942516725/weekly.csv` (33.053 byte). SHA-256: `8fb0e03ff1f3d658c9b152c13ddbdd8cb5f47d3f3e266ed9b7a37e5c9dfeca58`.
- `config/step8-graphql-1.1.json` chỉ định chính thư mục đầu vào này. SHA-256 của manifest khớp cấu hình nghiệm thu, checksum của weekly.csv khớp manifest. Manifest tham chiếu đúng khóa 1.1; hash văn bản protocol khớp khóa (`bcc92df9ad493ef5b40b8bf3bcf09406ac36853b94d4c8e40c7657732e2799ad`).
- Đã đối chiếu từng khóa với tích của sáu repository và 104 ngày thứ Hai liên tiếp từ 02/01/2023 tới 23/12/2024. Biên phải là 30/12/2024, không bao gồm. Có 624 khóa khác nhau, không có khóa trùng hoặc vắng. Trong đó 567 ô mang trạng thái `observed_inventory` có số nguyên không âm và 57 ô `uncertain_event` có throughput trống.
- Trường `repo` là định danh owner/repository; `monday` là ngày thứ Hai bắt đầu tuần UTC. `observed_candidates` là số ứng viên hoàn thành quan sát được đã gán cho ô, vẫn lưu khi ô chưa đủ căn cứ. `throughput` là số issue khác nhau đạt lần COMPLETED hợp lệ đầu tiên quan sát được trong tuần theo protocol; `coverage` là trạng thái xác định được trên inventory hoặc còn sự kiện chưa chắc chắn. Bản trích đổi tên ba trường tương ứng thành `repository`, `week_start_utc` và `data_status`; giữ nguyên giá trị và trạng thái nguồn. Cột ứng viên không tham gia tính toán.
- Trung vị, trung bình, cực trị, SD và CV được tính riêng cho mỗi repository sau khi loại đúng các ô thiếu. SD chia cho n (ddof=0); CV = SD/trung bình. Q1 và Q3 dùng phân vị tuyến tính type 7: với mẫu tăng dần đánh số từ 0, lấy vị trí (n−1)p và nội suy giữa hai thống kê thứ tự kề nhau. Nội suy này chỉ xác định phân vị, không điền dữ liệu tuần. Đây là phân vị mô tả; thực nghiệm đã khóa dùng quy tắc thứ hạng cho phân vị dự báo.
- CV ở đây dùng **toàn bộ chuỗi tuần hợp lệ của từng repository**. CV phân tầng mốc dự báo của protocol dùng **tám tuần ngay trước mốc t**. Hai đại lượng trả lời hai câu hỏi khác nhau.

## Hình và giới hạn diễn giải

[Hình 1 · Boxplot (PDF)](throughput_boxplot.pdf) · [PNG 300 DPI](throughput_boxplot.png). Hộp từ Q1 tới Q3, vạch giữa là trung vị. Râu tới quan sát xa nhất còn trong hàng rào Q1−1,5 IQR và Q3+1,5 IQR. Các điểm ngoài râu là quan sát thực.

[Hình 2 · Chuỗi thời gian (PDF)](throughput_timeseries.pdf) · [PNG 300 DPI](throughput_timeseries.png). Sáu ô dùng chung trục thời gian và thang tung riêng. Vạch màu dưới trục đánh dấu tuần thiếu, đường gãy ở chính các tuần đó.

Throughput đo số issue của inventory quan sát được theo quy ước đóng hợp lệ. Quy mô và độ phức tạp của issue, số người tham gia và công việc ngoài hệ thống không được đo. Vì vậy những khác biệt trên không đo năng suất lao động hay chỉ ra tác động nhân quả. Các tuần chưa xác định có thể làm lệch so sánh giữa kỳ và giữa repository. Inventory có thể thiếu issue đã ẩn, xóa hoặc chuyển đi; việc tái dựng cũng phụ thuộc lịch sử transfer quan sát được. EDA mô tả dữ liệu hồi cứu, không đánh giá trực tiếp độ tin cậy dự báo và không được dùng để chọn lại phương pháp hoặc tham số.
