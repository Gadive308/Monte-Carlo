# Bước 9 · Độ nhạy của dự báo throughput hồi cứu

Phân tích dùng nguyên dự báo đã lưu ở bước 8. Đã kiểm tra 120 checksum checkpoint, đối chiếu 828 nhóm chỉ số theo repo và 1.512 giá trị tổng hợp cùng số repo đóng góp với đầu ra bước 8. Trong 120 repo–mốc có 70 đủ lịch sử. Ở ba mức B có 206/210 kết quả thời gian đạt quan sát được, tương ứng 1.236/1.260 dòng dự báo của sáu phương pháp. Bốn trường hợp kiểm duyệt tạo 24 dòng do cùng một outcome được dùng cho cả sáu phương pháp.

## So sánh theo mức B và lưới

MAE tính bằng tuần trên mốc chung có actual, rồi lấy trung bình đều sáu repo. Mẫu số ghi số repo–mốc có actual trên số đủ lịch sử **cho mỗi phương pháp**. Lưới 28 tuần giữ các mốc thứ 1, 8 và 15 trên lưới cố định, có 10/18 repo–mốc đủ lịch sử, mỗi repo đóng góp 1–2 mốc.

| Lưới | B | Mẫu số | Toàn lịch sử | 4 tuần | 8 tuần | 12 tuần | 16 tuần | Baseline |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 tuần | 5 | 69/70 | 0,098 | 0,143 | 0,098 | 0,098 | 0,098 | 0,098 |
| 28 tuần | 5 | 10/10 | 0,000 | 0,167 | 0,000 | 0,000 | 0,000 | 0,000 |
| 4 tuần | 10 | 69/70 | 0,240 | 0,361 | 0,258 | 0,304 | 0,319 | 0,240 |
| 28 tuần | 10 | 10/10 | 0,000 | 0,250 | 0,167 | 0,333 | 0,333 | 0,000 |
| 4 tuần | 20 | 68/70 | 0,468 | 0,521 | 0,398 | 0,465 | 0,483 | 0,438 |
| 28 tuần | 20 | 10/10 | 0,417 | 0,500 | 0,417 | 0,500 | 0,500 | 0,417 |

Với B=20, lợi thế MAE của cửa sổ 8 tuần so với toàn lịch sử trên lưới chính biến mất ở lưới thưa. Với toàn lịch sử và B=20, coverage P80 trên giao có thể chấm của cả năm Monte Carlo là 85,34% (68/70 mốc tham gia tính, sáu repo) và 91,67% (10/10) trên hai lưới. Pinball P80 tương ứng 0,239 và 0,167 tuần. Coverage là trung bình tỷ lệ theo repo. Pinball chỉ mô tả ca có actual và đủ phân vị hữu hạn. Các cận coverage giữ cả ca chưa rõ. Lưới chính có cửa sổ theo dõi chồng lấn. Lưới thưa chỉ có ba ngày dự báo và các repo có thể chịu cùng biến động theo thời gian.

## Độ phủ và giả định

- Sáu repo có lần lượt 9, 11, 14, 14, 11 và 11 mốc đủ lịch sử theo thứ tự trong origins.csv. Năm 2023 có 32 mốc và năm 2024 có 38. Với B=20, MAE toàn lịch sử lần lượt là 0,776 (32/32) và 0,403 (36/38) tuần. Thành phần repo và thời gian theo dõi khác nhau giữa hai năm.
- CV thấp có 62 mốc từ sáu repo, CV trung bình có 8 từ bốn repo và CV cao có 0. Theo quy tắc level shift, 61 mốc ổn định, 8 tăng và 1 giảm. Nhóm giảm chỉ có một mốc của matplotlib. Giữ ngưỡng đăng ký trước. Mẫu thật chưa cho phép kết luận ở CV cao hoặc so sánh đáng tin cậy giữa các chế độ biến động hiếm.
- Trong 9.324 ứng viên ở các tuần trọn, cả 9.324 được gán theo nhánh repo inventory ở thời điểm đóng. Theo conditional replay đã nghiệm thu, bốn ứng viên thuộc issue có transfer, nhưng không cần lấy nguồn của transfer kế tiếp để gán các completion này. Sự trùng khớp với repo inventory trên mẫu chỉ kiểm tra mức phụ thuộc vào transfer **nhìn thấy**. Issue đã chuyển ra ngoài hoặc transfer bị mất vẫn có thể gây sai lệch. Theo QA dùng anchor độc lập và chứng cứ độ phủ nghiêm ngặt, có 0/624 ô đủ chuẩn nên không có mẫu chung để ước lượng chênh lệch điểm với phương án đó.
- Có 85 bản ghi quyết định mơ hồ do cùng timestamp. Sau khi gộp theo repo–tuần, 57/624 ô thiếu, 567 dùng được. Những dấu hiệu này giới hạn lịch sử trước mốc và có thể cắt ngắn theo dõi. Không có căn cứ xác định completion thật cho 85 bản ghi để tính điểm cho kịch bản thay thế. Các bảng giữ số ca thiếu và kiểm duyệt. Không áp dụng quy tắc đếm mới hoặc thêm stress test.

## Bảng và tái lập

[Từng repo, năm, CV, level shift, lưới và B](../../results/graphql-robustness/bed594cf7fdf455cbd029a73a4b2ff6c/repo-strata.csv) · [Trung bình đều theo repo](../../results/graphql-robustness/bed594cf7fdf455cbd029a73a4b2ff6c/equal-repo.csv) · [Mẫu số mốc](../../results/graphql-robustness/bed594cf7fdf455cbd029a73a4b2ff6c/origins.csv) · [Căn cứ gán repo](../../results/graphql-robustness/bed594cf7fdf455cbd029a73a4b2ff6c/attribution.csv) · [Checksum và đối chiếu](../../results/graphql-robustness/bed594cf7fdf455cbd029a73a4b2ff6c/verification.json) · [Kiểm tra bảng tổng hợp](../../results/graphql-robustness/bed594cf7fdf455cbd029a73a4b2ff6c/cross-check.json)

Chạy lại từ thư mục gốc bằng `.\.venv\Scripts\python.exe -m scripts.graphql_robustness`. Mỗi lần chạy xuất bốn bảng vào thư mục mới. Trong bảng tổng hợp, n là tổng mẫu số đóng góp, contributing_repos là số repo có giá trị. Trong bảng từng repo, common_coverage dùng cùng mốc có kết quả deadline xác định cho cả năm Monte Carlo ở từng phân vị; known_coverage là tỷ lệ trên các deadline xác định của riêng phương pháp. H/M/U và số deadline không hữu hạn được giữ riêng.
