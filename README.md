# Đánh giá độ tin cậy của dự báo tiến độ dự án phần mềm bằng Monte Carlo

Nghiên cứu đo thời gian cần để một repository ghi nhận thêm 5, 10 hoặc 20 issue hoàn thành. Ví dụ, P80 bằng 3 tuần nghĩa là trong phân phối mô phỏng, ít nhất 80% lượt đạt đủ B issue trong vòng 3 tuần. Mức độ phù hợp của thời hạn này được đánh giá bằng kết quả quan sát sau từng mốc dự báo.

[Báo cáo khoa học đã chốt](docs/report.pdf) · [Nguồn LaTeX cuối](docs/report-source.zip) · [Phương pháp 1.1](docs/research-review/protocol-1.1.md) · [Từ điển dữ liệu](docs/data_dictionary.md) · [Kiểm chứng bàn giao](verification/SUBMISSION_CHECK.md). Slide PDF do tác giả bổ sung riêng khi nộp.

## Câu hỏi nghiên cứu

1. **RQ1 – Độ chính xác.** Phương pháp Monte Carlo có độ chính xác trong dự báo tiến độ như thế nào so với phương pháp trung bình lịch sử?
2. **RQ2 – Độ hiệu chỉnh xác suất.** Các mức xác suất hoàn thành do Monte Carlo dự báo phù hợp như thế nào với tỷ lệ hoàn thành quan sát được trong thực tế?
3. **RQ3 – Độ vững.** Độ tin cậy của dự báo Monte Carlo thay đổi như thế nào theo cửa sổ lịch sử, quy mô công việc và điều kiện throughput?

## Dữ liệu và thiết kế

GitHub GraphQL cung cấp timeline của 85.965 issue quan sát được trong sáu repository khoa học Python. Đối chiếu GH Archive/REST hỗ trợ kiểm tra sự kiện. Tính lần COMPLETED hợp lệ đầu tiên của mỗi issue, phát lại cả lịch sử trước kỳ, xử lý duplicate, reopen và repo tại thời điểm đóng theo protocol. Trong 104 tuần trọn từ 02/01/2023 đến trước 30/12/2024 có 9.324 ứng viên. 567/624 ô repo–tuần dùng được. 57 ô chưa chắc chắn giữ throughput trống.

Rolling-origin backtesting sử dụng lưới cách bốn tuần, 26 tuần lịch sử liên tiếp, theo dõi tối đa 26 tuần. Năm Monte Carlo lấy mẫu toàn lịch sử hoặc 4/8/12/16 tuần, 10.000 lượt, chân trời 104 tuần, seed 20261124. Historical Mean cho dự báo điểm. Từng repository được chấm riêng rồi tổng hợp trọng số đều. Các RQ cuối được hoàn thiện sau thực nghiệm như công bố trong báo cáo.

## Cấu trúc

| Vị trí | Nội dung |
|---|---|
| docs/, config/ | PDF, LaTeX, protocol, khóa hash và đầu vào đã duyệt. Cấu hình tiền thân 1.0 cung cấp tham số dùng chung. |
| src/, scripts/, tests/ | Dự báo, chấm điểm, collector, adapter, runner và kiểm thử. |
| results/graphql-qa/, graphql-weekly/ trong results | Snapshot nén, checksum, QA, quyết định sự kiện và throughput tuần. ID weekly chính được khai báo ở khối lệnh dưới. |
| results/graphql-pilot/, results/graphql-full/ | Pilot ba mốc và 120 checkpoint thực nghiệm chính, kèm metrics.json và equal_repo.json. |
| results/graphql-robustness/, results/report-eda/ | Bảng RQ1–RQ3, phân tầng, độ nhạy lưới 28 tuần, thống kê mô tả và hai hình dùng trong báo cáo. |
| results/final-audit/, verification/ | Đối chiếu bảng và ca minh họa ở §5.7, chữ ký dữ liệu và kiểm chứng bàn giao. |

[Cây tệp đầy đủ](verification/TREE.txt) · [Phân loại](verification/CLASSIFICATION.md) · [Kiểm toán kỹ thuật tại thời điểm chốt PDF](FINAL_TECHNICAL_AUDIT.md).

## Cài đặt và kiểm tra trên Windows

Mở PowerShell tại gốc bản sao repository. Dùng CPython 3.14 (lượt chính dùng 3.14.5), Git và PowerShell. Pipeline ngoại tuyến và công cụ vẽ lại dùng thư viện chuẩn. requirements.txt ghi rõ môi trường này. Chỉ collector trực tuyến mới cần curl.exe và token GitHub cục bộ.

~~~powershell
py -3.14 -m venv .venv
$py = '.\.venv\Scripts\python.exe'
& $py -m pip install --no-index -r requirements.txt
$weekly = 'results/graphql-weekly/54ccb9effc2747128bf2525942516725'
& $py -B verification/verify_submission.py
& $py -B -m unittest discover -s tests -v
& $py -B -m scripts.run_graphql_volume validate --input $weekly
~~~

## Tái lập từ throughput đã xử lý

Thư mục reproduced dành cho kết quả của người chạy. Chạy pilot trước. Để tái lập toàn bộ, dùng hai lệnh cuối. Runner kiểm cổng trước khi chạy full và có thể tiếp tục trên cùng thư mục đầu ra. Lượt đóng gói đã kiểm tra cổng và pilot. Đầu ra full đi kèm là lượt thực nghiệm đã nghiệm thu.

~~~powershell
& $py -B -m scripts.run_graphql_volume pilot --input $weekly --out reproduced/pilot --approved-pilot
& $py -B -m scripts.harness ready-step8 --input $weekly
if ($LASTEXITCODE -ne 0) { throw 'Đầu vào chưa đạt kiểm tra' }
& $py -B -m scripts.run_graphql_volume full --input $weekly --out reproduced/full
~~~

Để tái dựng tuần từ snapshot, chạy khối sau. Bản giải nén cần khoảng 171 MiB trống. Adapter xuất một thư mục mới. Khi chạy full, dùng ID weekly chính thức đã khóa.

~~~powershell
$qa = 'results/graphql-qa/9a8c5afa89c041be89be4f14d701c11c'
if (!(Test-Path "$qa/backup.sqlite")) { Expand-Archive -LiteralPath "$qa/backup.sqlite.zip" -DestinationPath $qa }
& $py -B -m scripts.prepare_graphql_volume "$qa/backup.sqlite" --observed-inventory
~~~

## Tái tính bảng, chỉ số và hình

Lệnh robustness tính lại các chỉ số đánh giá theo repo từ checkpoint lưu sẵn, đối chiếu bảng bước 8 rồi xuất bốn CSV vào thư mục mới dưới results/graphql-robustness. Bảng repo-strata có MAE, hit/miss/unknown, calibration gap, Pinball Loss và độ rộng P10–P90. Bảng equal-repo có trung bình theo repo, mẫu số và số repo đóng góp. Các ca minh họa truy theo repo, origin, B trong checkpoint JSON. Sổ D-cells.csv nối giá trị in trong báo cáo với kết quả độc lập.

~~~powershell
& $py -B -m scripts.graphql_robustness
& $py -B -m scripts.redraw_report_figures
~~~

Hai hình gốc dạng PNG/PDF nằm trong results/report-eda. Lệnh thứ hai vẽ lại boxplot và sáu chuỗi thời gian thành SVG từ dữ liệu EDA, giữ tuần thiếu là khoảng trống. Đây là bản vẽ lại phục vụ tái lập, có khác biệt về kiểu chữ và bố cục. Muốn tái tạo chính các bảng dàn trang, nhập docs/report-source.zip vào Overleaf, chọn main.tex, pdfLaTeX và BibTeX. Quan hệ biên dịch từng byte của PDF chưa được xác minh trong lượt đóng gói.

## Kết quả và giới hạn

70/120 mốc đủ lịch sử cho 210 ca repo–mốc–B. Có 206 ca quan sát được, 4 ca kiểm duyệt phải, tổng cộng 1.260 dòng dự báo. Với B=20, MAE trên lưới chính của Rolling 8, toàn lịch sử và Historical Mean lần lượt là 0,398, 0,468 và 0,438 tuần trên 68/70 mốc. Trên lưới 28 tuần, cả ba đạt 0,417 tuần trên 10 mốc. Coverage P80 của toàn lịch sử tại B=20 đạt 85,34% trên mẫu chung có thể chấm. Pinball P80 là 0,239 tuần.

Các kết luận áp dụng cho throughput hồi cứu của inventory công khai, phụ thuộc lịch sử transfer nhìn thấy. Issue bị ẩn, xóa hoặc chuyển ra ngoài có thể vắng. Mẫu có 62 mốc CV thấp, 8 trung bình và 0 cao. Mốc 4 tuần có cửa sổ theo dõi chồng lấn. Kết quả mô tả thời gian đạt sản lượng và chưa xác lập ưu thế chung của một phương pháp. [Bảng độ vững và diễn giải](docs/research-review/graphql-robustness.md).
## Đưa hồ sơ lên GitHub

Chạy từ thư mục bàn giao. Thay URL bằng repository trống do tác giả tạo. Kiểm tra danh sách staged trước khi commit. Nếu nộp slide trong cùng repository, chép bản đã duyệt vào docs/slides.pdf trước khi chạy các lệnh này.

~~~powershell
git status --short
git add .
git diff --cached --stat
git commit -m "Submit Monte Carlo throughput forecasting study"
git remote add origin https://github.com/OWNER/REPOSITORY.git
git push -u origin main
~~~
