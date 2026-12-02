# Kiểm toán kỹ thuật độc lập trước khi nộp

**Ngày 29/11/2026 · Kết luận PASS · Không có chỉnh sửa bắt buộc trước khi nộp.**

## 1. Executive Summary

Các số liệu chính và ba câu trả lời nghiên cứu phù hợp với thực nghiệm GraphQL theo protocol 1.1. Đối chiếu trực tiếp bản PDF đính kèm cho kết quả **418/418 ô khớp** trong 20 bảng có số liệu, theo độ chính xác in. Từ bảng tuần, kiểm toán xác nhận 70 mốc đủ lịch sử, 210 ca, 206 thời gian đạt quan sát được và bốn ca kiểm duyệt. Từ checkpoint, phép tính độc lập khớp cả 828 nhóm chỉ số theo repository. Đã chạy 25 kiểm thử chọn lọc, đạt 25/25. [Sổ đối chiếu PDF](results/final-audit/20261129-final-01/D-cells.csv) · [Kiểm tra chỉ số](results/final-audit/20261129-final-01/C.json) · [Nhật ký kiểm thử](results/final-audit/20261129-final-01/tests.log)

Phát hiện mới có ý nghĩa khi bảo vệ là một câu ở §3.4.2 dễ khiến người đọc cho rằng một ca bị loại khỏi mẫu Pinball ở P80 vẫn có thể được chấm tại P90. Thứ tự phân vị và cùng một chân trời mô phỏng khiến điều đó bất khả thi với đầu ra thật. Tất cả 4.200 phân vị lưu của lượt chính đều hữu hạn. Điểm này không thay đổi số liệu, thứ hạng hay câu trả lời RQ nào.

**Đối tượng kiểm toán** là PDF 93 trang, 1.063.702 byte, SHA-256 `64457bf3606f6f6c4b7340b63c3b5a8ba50705b888b7c86d1a920982f766e886`. Số trang dưới đây là **trang vật lý của PDF**. Từ Chương 1, lấy số trang vật lý trừ 7 để ra trang in. [Bản PDF đã kiểm](<F:/Download/finalterm2026_qlda_final.pdf>) · [Hồ sơ nhận diện tệp](results/final-audit/20261129-final-01/F.json)

## 2. Phạm vi và phương pháp

Kiểm toán lần theo chuỗi inventory → quyết định sự kiện → ô tuần → mốc → ca → dự báo → chỉ số trong repository → trung bình các repository → bảng và diễn giải trong PDF. Đã đọc văn bản trích trực tiếp từ PDF và xem trang render của Bảng 23 để xác nhận thứ tự cột, đơn vị % và chú thích mẫu. Các chương trình đối chiếu sử dụng thư viện chuẩn và không gọi hàm dự báo hay hàm scoring của nghiên cứu. Riêng phép trích PDF dùng pypdf có sẵn trong runtime của Codex. [Văn bản theo trang](results/final-audit/20261129-final-01/pdf.txt) · [Bảng 23 ở trang 70](results/final-audit/20261129-final-01/page70.png)

Chỉ dùng nhánh `observed-inventory-v1.1` và ID đầu vào được phê duyệt. Nhánh anchor nghiêm ngặt phục vụ đối chứng độ phủ. Các tài liệu đầu kỳ, `AGENTS.md`, `docs/INDEX.md` và `ARCHITECTURE.md` vẫn mô tả TAWOS 1.0. Protocol 1.1 tham chiếu lại phần cấu hình mô phỏng trong `experiment.json`. Các trường nguồn TAWOS, lịch cũ, fixed cohort và pilot TIMOB trong cấu hình cũ không xác định quần thể hoặc lịch của lượt GraphQL. [Protocol 1.1](docs/research-review/protocol-1.1.md) · [Khóa](config/protocol-1.1.lock.json) · [Phê duyệt và đường dẫn đầu vào](config/step8-graphql-1.1.json)

Backup SQLite được mở ở chế độ chỉ đọc, bất biến, để đếm ID và đọc các trang **inventory**. Đối chiếu sự kiện dùng bảng quyết định đã xử lý, không duyệt lại toàn bộ payload timeline hoặc raw cache. Đã tính lại tất cả outcome, baseline và chỉ số cần chấm. Kiểm tra mô phỏng giới hạn ở đúng **một** ca thực và năm cấu hình của ca đó. Mỗi nhóm A–F có mốc lưu trong [checkpoint](CHECKPOINT.md).

## 3. Kết quả Audit A–F

### A. Data Integrity — PASS trong quần thể hồi cứu

Sáu repo có đủ 104 ngày thứ Hai phân biệt từ 02/01/2023 tới 23/12/2024. Tuần cuối kết thúc ngày 29/12/2024 UTC. Có 85.965 issue ID phân biệt, gồm 74.749 issue tạo trước 2023, 6.036 trong 2023 và 5.180 trong 2024. Các trang inventory cuối có thể chứa node tạo từ năm 2025. Điều kiện cắt ở ngày 01/01/2025 của collector loại chúng khỏi inventory. [Collector, dòng 73–77](scripts/collect_issue_timelines.py#L73) · [Kết quả đếm](results/final-audit/20261129-final-01/A.json)

| Repository | Issue | Tuần dùng / 104 | Sản lượng trên tuần dùng | Mốc đủ lịch sử / 20 | Mốc đủ cả hai cửa sổ |
|---|---:|---:|---:|---:|---:|
| matplotlib/matplotlib | 10.628 | 91 | 1.012 | 9 | 3 |
| numpy/numpy | 13.005 | 90 | 1.305 | 11 | 5 |
| pandas-dev/pandas | 27.094 | 100 | 3.232 | 14 | 7 |
| scikit-learn/scikit-learn | 11.316 | 103 | 1.257 | 14 | 8 |
| scipy/scipy | 10.521 | 87 | 1.151 | 11 | 4 |
| sympy/sympy | 13.401 | 96 | 652 | 11 | 5 |
| **Tổng** | **85.965** | **567 / 624** | **8.609** | **70 / 120** | **32 / 120** |

**Quy tắc sự kiện khớp Bảng 17 và §4.2, trang 57–60.** Mã gộp theo event ID, xét timeline theo UTC kể cả trước kỳ, lấy `stateReason` lúc đóng. Lần COMPLETED rõ đầu tiên kết thúc replay cho issue, nên reopen không tạo completion thứ hai. NOT_PLANNED, DUPLICATE và dấu duplicate không xung đột bị loại. COMPLETED xung đột với duplicate, lý do chưa rõ hoặc nhóm đồng giây có close được cách ly. Lần đóng hợp lệ sau một lần chưa chắc mang nhãn `uncertain_first`. [Phân loại, dòng 15–42](scripts/prepare_graphql_volume.py#L15) · [Gộp event và gán repo, dòng 21–53](scripts/diagnose_graphql_coverage.py#L21)

**Tái dựng repo.** Lấy nguồn của transfer kế tiếp, hoặc repo inventory nếu không còn transfer. Trùng giây hoặc thiếu nguồn làm cả sáu repo khả dĩ. Nhiều nguồn tại cùng thời điểm giữ nguyên tập khả dĩ. Repo ngoài mẫu không cộng vào sáu chuỗi. Trong 104 tuần, **9.324 ứng viên có 9.324 issue ID khác nhau** và tất cả mang căn cứ `inventory_repo`. Bốn ứng viên thuộc issue từng chuyển. QA hai năm dương lịch có 9.340 ứng viên, trong đó 16 nằm ngoài lịch tuần trọn. [Quyết định sự kiện](results/graphql-weekly/54ccb9effc2747128bf2525942516725/events.csv) · [QA theo repo](results/graphql-qa/9a8c5afa89c041be89be4f14d701c11c/verified/repository-qa.csv) · [Đối chiếu bổ sung](results/final-audit/20261129-final-01/D-extra.json)

**Thiếu và bằng 0.** Đã cộng ứng viên cho từng ô, ánh xạ từng quyết định mơ hồ tới tuần và các repo khả dĩ, so cả trường ứng viên lẫn throughput. Có 85 quyết định đồng giây ảnh hưởng 57 ô phân biệt. Trong số 9.324 ứng viên, 715 nằm trong các ô này và 8.609 thuộc tuần dùng được. Chỉ SymPy ngày 19/06/2023 có throughput bằng 0 ở tuần hợp lệ. Nhánh nghiêm ngặt có cùng lịch và **0/624** ô mang nhãn verified. PDF trang 60–65 và 80 diễn giải đúng giới hạn này. Việc thu hết phần API cung cấp vẫn để ngỏ issue đã ẩn, xóa, chuyển ra ngoài và transfer không quan sát được. [Weekly chính thức](results/graphql-weekly/54ccb9effc2747128bf2525942516725/weekly.csv) · [Weekly đối chứng](results/graphql-weekly/a321134fc73940fe8c6921310d8c9a13/weekly.csv) · [QA dữ liệu](docs/research-review/graphql-data-qa.md)

### B. Methodology and Implementation — PASS

| Nội dung trong Chương 2–3 | Quy tắc kiểm được trong implementation |
|---|---|
| Historical Mean, All-history, Rolling 4/8/12/16, trang 29–32 | Lấy hậu tố tuần liên tiếp kết thúc ở tuần trước mốc, dừng ở ô thiếu đầu tiên. Cả sáu cần ít nhất 26 tuần. Baseline dùng trần của B chia trung bình cả hậu tố. Trung bình 0 cho kết quả không hữu hạn. Rolling chỉ lấy đúng số tuần cuối. |
| Bootstrap và mô phỏng, trang 33–36 | Mỗi tuần, chọn đều một **vị trí** trong mẫu với hoàn lại. Cộng throughput tới lần đầu đạt B = 5, 10 hoặc 20. Mỗi ca/phương pháp có 10.000 đường mô phỏng, tối đa 104 bước. Không gán điểm xác suất cho baseline. |
| Seed, phân vị và vượt chân trời, trang 35–36 | UTF-8 của `20261124\|repo\|YYYY-MM-DDT00:00:00Z\|method\|B`, SHA-256 toàn bộ, số nguyên big-endian, `random.Random` riêng. P10/P50/P80/P90 lấy hạng trần của p × 10.000. Đường vượt chân trời vẫn thuộc mẫu số. Trả về `None` nếu tích lũy số đường đạt còn dưới hạng, không ép về tuần 104. |
| Rolling origin, kết quả thực tế, trang 32–34 | 20 mốc mỗi repo, bước bốn tuần từ 03/07/2023 tới 16/12/2024. Dữ liệu tại mốc là tuần theo dõi thứ nhất. Dừng khi đạt B, gặp tuần thiếu, chạm biên lịch hoặc hết 26 tuần. Ca chưa đạt có thời gian thật lớn hơn số tuần theo dõi. |
| CV và Level Shift, trang 36–38 | CV dùng SD tổng thể / trung bình tám tuần trước mốc. Ngưỡng thấp < 0,5, trung bình từ 0,5 tới dưới 1, cao ≥ 1. Trung bình 0 có nhãn riêng. So trung bình bốn tuần gần với 12 tuần liền trước đó. Tăng khi ≥ 1,5 lần, giảm khi ≤ 0,5 lần. Mức cũ 0 tách `both_zero` và `from_zero`. |

Ký hiệu SD mẫu ở phần lý thuyết và SD tổng thể ở phân tầng được phân biệt rõ ở trang 37. Tương tự, ký hiệu cửa sổ theo lý thuyết và tên `all`, `w4`… trong runner chỉ là hai cách gọi. Forecast và phân tầng chỉ nhận `d < t`. Gán repo của chuỗi nền có thể dùng chứng cứ sau mốc. PDF trang 34 và 89 công bố điều kiện hồi cứu đó. [Mô hình, dòng 26–98](src/forecast.py#L26) · [Runner, dòng 59–99](scripts/run_graphql_volume.py#L59) · [Theo dõi, dòng 22–37](src/evaluation.py#L22) · [CV, dòng 40–45](src/volume_scores.py#L40)

Đối chiếu độc lập từ bảng tuần khớp trạng thái 120 mốc, 210 dự báo baseline, actual/follow-up của 1.260 dòng, CV và nhãn shift. Với SymPy 25/09/2023, B = 20, tính lại 10.000 đường cho từng phương pháp cho P10/P50/P80/P90 lần lượt **2/3/4/5**, **3/3/3/3**, **2/3/3/4**, **2/3/4/4**, **2/3/4/5** theo thứ tự All, 4, 8, 12, 16. Cả năm khớp checkpoint. Các fixture kiểm tra thêm lịch sử 0, vượt chân trời, biên cửa sổ và bất biến dự báo khi thay dữ liệu tương lai. [Kiểm tra B](results/final-audit/20261129-final-01/B.json) · [Test chạy tại phiên kiểm toán](results/final-audit/20261129-final-01/tests.log)

### C. Evaluation Metrics — PASS cho các chỉ số công bố

| Chỉ số | Mẫu, cách tính và đối chiếu |
|---|---|
| MAE và MAE ghép cặp | MAE dùng trung bình của `abs(actual − point)` trên ca có cả hai giá trị. Điểm MC là P50. Khi ghép với All-history, yêu cầu thêm điểm All-history hữu hạn tại cùng repo, mốc và B. So cả hai sai số trên cùng mẫu. Ba mẫu số thực là 69, 69, 68. |
| Pinball | Với e = actual − deadline, mất mát bằng max(p·e, (p−1)·e). Mỗi p lấy giao đủ actual và năm deadline hữu hạn. P50 bằng nửa MAE **trước làm tròn**, khi dự báo điểm chính là P50, cùng ca, cùng repo đóng góp và cùng trọng số. Điều kiện thỏa trong các bảng chính. |
| Known Coverage | Với hạn hữu hạn, đạt nếu actual ≤ hạn. Trượt nếu actual > hạn hoặc đã quan sát tới hạn mà chưa đạt. Nếu kiểm duyệt trước hạn, kết quả chưa rõ. Hạn không hữu hạn có trạng thái riêng. Known = H/(H+M) của từng phương pháp. |
| Common Coverage | Tại từng phân vị, lấy giao ca cả năm MC chấm được hit/miss rồi tính tỷ lệ hit trên giao. Ở B=20, P50, All có 69 ca Known và chỉ 68 ca Common. Known là 72,62%, Common là 73,35% sau tổng hợp đều. |
| Calibration Gap và Bounds | Gap = Known − p, hiển thị bằng điểm phần trăm. Nếu U là số hạn hữu hạn chưa rõ, cận dưới = H/(H+M+U), cận trên = (H+U)/(H+M+U). Đây là cận do thiếu outcome. Không phải khoảng tin cậy lấy mẫu. |
| Độ rộng P10–P90 | Hiệu hai phân vị hữu hạn trong một ca. Lấy **trung vị trong repo**, rồi trung bình đều các trung vị. Ca kiểm duyệt vẫn đóng góp. Không có phép chấm tỷ lệ actual nằm giữa P10 và P90. |
| Equal-repository | Mỗi chỉ số tính trong từng repo theo B và tầng, sau đó lấy trung bình số học của các repo có giá trị. Số repo đóng góp và tổng số ca được giữ riêng. Bảng 36 dùng tỷ lệ gộp ca có actual và ghi rõ ngoại lệ này. |

Đã đối chiếu 39.054 trường trong `metrics.json`, 44.022 trường trong `repo-strata.csv`, 2.646 dòng macro bước 8 và 2.079 dòng macro bước 9. Chú thích Coverage Bounds ở trang 47 và 54 nêu đúng chỗ xuất `n` dùng `eligible_total`. Cả 1.050 dòng MC của lượt chính có đủ bốn phân vị. Ngoài ra, chương trình bước 9 hiện dừng sớm nếu gặp deadline không hữu hạn. Không có cận nào của bộ kết quả này bị chấm sai. Điểm diễn giải về tính lồng nhau của mẫu Pinball được ghi tại C-01 bên dưới. [Hàm tính điểm](src/volume_scores.py#L8) · [Phân loại deadline](src/evaluation.py#L40) · [So cặp và Pinball](scripts/run_graphql_volume.py#L102) · [Mẫu chung và tổng hợp](scripts/graphql_robustness.py#L77) · [Phép tính độc lập](results/final-audit/20261129-final-01/check_c.py)

### D. Numerical Verification — PASS

Bảng 15 (sáu repo), 16 (quần thể, lịch) và 17 (quy tắc quyết định) đã đối chiếu với inventory, protocol và classifier. Bảng 37–38 là diễn giải và đề xuất quản lý. Bảng 3 thuộc ví dụ giả định của Chương 2. Sổ kiểm ghi số bảng, trang PDF, nhãn hàng, cột, giá trị in và giá trị tính lại cho từng ô định lượng đã kiểm ở Bảng 16, 18–36. So đúng vị trí, dấu, đơn vị và độ chính xác công bố. [418 phép đối chiếu](results/final-audit/20261129-final-01/D-cells.csv)

| Phần PDF | Kết quả xác nhận |
|---|---|
| Bảng 18–20, trang 61–62 và EDA trang 63–64 | Khớp tỷ lệ phủ, từng repo, tổng, mean, median, SD tổng thể và CV. Pandas có Q1/Q3 bằng 20/38,25, sáu điểm vượt hàng rào trên, đỉnh 154 ngày 27/03/2023. Có 47/57 ô thiếu từ tháng 7/2024 trở đi. |
| Pilot §5.1, trang 65 | Scikit-learn có tám mốc đủ cả hai cửa sổ, nhiều nhất. Chọn đầu, giữa trái, cuối là 18/12/2023, 11/03/2024 và 01/07/2024. Chín ca sinh 45 dòng MC và chín baseline. So trực tiếp 54 dòng và hai bảng tổng hợp của hai bản replay lưu với pilot. Cả ba block pilot cũng khớp lượt chính. Pilot trùng lưới chính. |
| Bảng 21–22, trang 66–67 | Mỗi B có 70 ca và 420 dòng dự báo. Ba ca Pandas 01/07/2024 có follow-up 0. Scikit-learn 16/12/2024, B=20, bị kiểm duyệt ở hai tuần. Tổng 206/210 actual, 4/210 kiểm duyệt, tương ứng 24/1.260 dòng dự báo kiểm duyệt. |
| Bảng 23–27, trang 70–73 | Khớp 45 Common Coverage, sáu cực trị Gap, hai bộ Known/lower/upper, 45 Pinball và 15 độ rộng. Gap P50 từ +22,62 tới +42,09 điểm %, P80 từ +5,34 tới +16,63, P90 từ −2,81 tới +8,15. Ở B=20, cận P80 của All là 83,42–85,80%, cận P90 của Rolling 4 là 85,27–87,65%. |
| Bảng 28–30, trang 75–76 | CV thấp/trung bình/cao = 62/8/0 mốc. Shift ổn định/tăng/giảm = 61/8/1. Ở B=20, nhóm CV trung bình có bảy actual từ bốn repo. Nhóm giảm chỉ có một ca. Đã so cả số repo, số ca và mọi MAE trong bảng. |
| Bảng 31–33, trang 78–80 | Lưới 28 tuần giữ các vị trí 1, 8, 15 của lưới chính. Chỉ 10/18 repo–mốc đủ lịch sử, đủ actual ở từng B. Với B=20, All, Rolling 8 và Mean bằng 0,417 tuần. So đủ sáu repo và hai năm, kể cả mẫu 32/32 và 36/38. P80 của All theo năm có Common Coverage 68,57% và 91,67%, Pinball 0,466 và 0,175. |
| Bảng 34–35, trang 81–82 | SymPy đạt 20 qua các tuần 5+4+5+6, actual = 4. Đây là mốc sớm nhất thỏa quy tắc minh họa. Scikit-learn chỉ có 6+4 trước biên lịch. Actual > 2, bốn P50 bằng 2 trượt, P50 của Rolling 4 bằng 3 chưa rõ. P80/P90 của cả năm đều chưa rõ. |
| Bảng 36, trang 83 | Riêng trong ca có actual, đạt ngay tuần đầu lần lượt 64/69 = 92,75%, 49/69 = 71,01%, 16/68 = 23,53%. Đây là ba mục tiêu trên cùng hệ mốc. |

**MAE kiểm lại trên lưới chính, đơn vị tuần**

| Phương pháp | B = 5 | B = 10 | B = 20 |
|---|---:|---:|---:|
| Historical Mean | 0,098 | 0,240 | 0,438 |
| MC All-history | 0,098 | 0,240 | 0,468 |
| MC Rolling 4 | 0,143 | 0,361 | 0,521 |
| MC Rolling 8 | 0,098 | 0,258 | **0,398** |
| MC Rolling 12 | 0,098 | 0,304 | 0,465 |
| MC Rolling 16 | 0,098 | 0,319 | 0,483 |

Ngoài bảng, 34 phép đối chiếu bổ sung khớp số liệu EDA, transfer, pilot và các giá trị trong lời văn về CV, shift, lưới thưa và năm. Không phát hiện sai số làm thay đổi thứ hạng. [Chi tiết](results/final-audit/20261129-final-01/D-extra.json) · [Mã đối chiếu bảng](results/final-audit/20261129-final-01/check_d.py) · [Mã đối chiếu ngoài bảng](results/final-audit/20261129-final-01/check_extra.py)

### E. Scientific Claims — PASS với diễn giải mô tả

- **RQ1 – Accuracy.** Kết luận MC không cải thiện nhất quán được hỗ trợ. Bằng chứng rõ nhất là cùng một đối chứng Historical Mean. Rolling 8 cải thiện khoảng 0,040 tuần ở B=20 trên lưới chính, ngang Mean ở B=5 và kém Mean ở B=10. Lợi thế B=20 biến mất trên lưới 28 tuần. Các con số không đo mức cải thiện có ý nghĩa thống kê hay ý nghĩa kinh tế.
- **RQ2 – Calibration.** Phân vị cung cấp thông tin bổ sung thực sự. Ca SymPy cho cùng dự báo điểm ba tuần nhưng P90 từ ba đến năm tuần. Ở B=20, P80, All gần mức danh nghĩa hơn Rolling 16, trong khi Pinball của All lớn hơn (0,239 so với 0,178 tuần). Với thời gian nguyên tuần, ngay cả phân phối thích hợp cũng có thể có xác suất tích lũy tại phân vị lớn hơn p. Đó là một giải thích khả dĩ cho Gap dương. Thực nghiệm chưa bóc tách phần chênh do rời rạc, chưa chứng minh toàn phân phối được hiệu chỉnh hay các quyết định quản lý tốt hơn.
- **RQ3 – Robustness.** Đổi lưới, repo, năm, mục tiêu và tiêu chí đánh giá có thể đổi thứ hạng. Rolling 4 có MAE B=20 thấp nhất năm 2023 và cao nhất năm 2024. Mẫu có 0 mốc CV cao và một mốc shift giảm. Không có cơ sở tách tác động nhân quả của CV, shift hoặc độ dài cửa sổ khỏi thành phần repo và mốc. Các đoạn trả lời RQ3 và §6.5 đã giữ giới hạn này.
- **Giới hạn suy luận chung.** Thời gian theo dõi và lịch sử có thể chồng lấn. Ba B tại một mốc cùng dùng chuỗi tương lai. Lưới 28 tuần tách các cửa sổ theo dõi trong repo nhưng còn chung lịch sử và chỉ có ba ngày dự báo. Không có kiểm định ý nghĩa hoặc khoảng tin cậy cho chênh lệch phương pháp. Trang 53–54 và 89 công bố việc hoàn thiện trọng tâm RQ sau thực nghiệm. Protocol khóa mô hình và quy tắc đánh giá, không chứng nhận RQ cuối là giả thuyết tiền đăng ký. §6.4 trình bày quy trình quản lý như một đề xuất. §7.1 giới hạn kết luận ở thời gian đạt sản lượng issue hồi cứu. **Không phát hiện kết luận nhân quả hoặc tuyên bố dự báo ngày bàn giao toàn dự án vượt bằng chứng trong ba trả lời RQ.**

### F. Reproducibility — PASS ở cấp artifact và phép tính đã kiểm

| Mức bằng chứng | Đánh giá |
|---|---|
| **Đã xác minh trực tiếp** | 202/202 phép đối SHA-256 khớp, gồm ba thành phần khóa, backup, weekly, 14 tham chiếu trong phê duyệt bước 8, 120 tệp checkpoint chính, mã/tệp tổng hợp, test log và ZIP nguồn cuối. Đếm theo phép đối chiếu, một số tệp có nhiều tham chiếu. Kiểm thêm digest nội bộ của cả 120 block và tái dựng chữ ký `plan.json` từ dữ liệu tuần, thứ tự mốc, cấu hình và bốn hash mã. |
| **Có đủ bằng chứng lưu trữ** | Có backup SQLite, manifest, code, config, seed, Python 3.14.5, pilot gốc và hai bộ replay, checkpoint và bảng kết quả hai bước. Log lịch sử ghi 51 test OK, hash khớp manifest. Lần này chạy 25 test chọn lọc. Chữ ký plan của bản pilot dùng runner cuối khác bản ban đầu, còn 54 dòng và hai bảng tổng hợp khớp. |
| **Chưa xác minh trong đợt này** | Chưa chạy lại toàn bộ forecast, phát lại từng payload timeline, tái kiểm mọi cursor, hay biên dịch lại PDF từ ZIP. Hash của PDF được ghi tại đợt kiểm này. Sổ hash LaTeX trước đó chứa ZIP cuối và PDF Structural. Chỉ từ sổ cũ không thể xác nhận quan hệ build từng byte của PDF cuối. |
| **Không đủ điều kiện tái lập từ các artifact này** | Lịch sử hoàn chỉnh của issue bị xóa/ẩn hoặc chuyển đi trước khi thu, dữ liệu thực sự sẵn có tại từng mốc lịch sử và hiệu quả quản lý trong vận hành. Nhánh nghiêm ngặt có 0 ô nên không có mẫu để tính chênh lệch MAE giữa hai cách tái dựng. |

Backup SHA-256 `a5b9bfdbe18a6d26b9d2a858b4ebe158ece32398cc4bef448954f5e2cd3dc62f`. Chữ ký lượt chính `aded5748aa1462b1e81a7de464bf1d5b53127d0a0ac3be577e3262b903fd064a`. `git status` trả về thư mục không phải Git repository, nên việc so phiên bản tại đây dựa trên hash. Lần thử F đầu tiên trả mã 1 vì chương trình kiểm toán ghép `qa_sha256` với `qa.json`. Đối chiếu các tệp QA xác định digest này thuộc `repository-qa.csv`, đúng bảng có số ứng viên hai năm và số ngoài biên. Đã sửa ánh xạ trong **script kiểm toán** và chạy lại đạt mã 0. Không thay đổi manifest nguồn. [Sổ hash đầy đủ](results/final-audit/20261129-final-01/F.json) · [Mã kiểm](results/final-audit/20261129-final-01/check_f.py) · [Sổ hash LaTeX trước khi có PDF cuối](latex-review-20261129/checksums.json)

## 4. Danh sách bằng chứng để truy xuất

| Bằng chứng | Nguồn chính thức | Kiểm chứng độc lập |
|---|---|---|
| Phương pháp và tham số | [Văn bản khóa](docs/research-review/protocol-1.1.md), [config](config/experiment.json), [quyết định bước 8](config/step8-graphql-1.1.json) | [Danh mục hash và môi trường](results/final-audit/20261129-final-01/F.json) |
| Inventory, sự kiện và tuần | [Manifest backup](results/graphql-qa/9a8c5afa89c041be89be4f14d701c11c/backup-manifest.json), [QA theo repo](results/graphql-qa/9a8c5afa89c041be89be4f14d701c11c/verified/repository-qa.csv), [manifest weekly](results/graphql-weekly/54ccb9effc2747128bf2525942516725/manifest.json) | [Phép đếm và đối chiếu từng ô](results/final-audit/20261129-final-01/check_a.py), [kết quả A](results/final-audit/20261129-final-01/A.json) |
| Pilot và dự báo chính | [Pilot](results/graphql-pilot/54ccb9effc2747128bf2525942516725), [replay lưu](results/harness-runs/graphql11-d0faf36cc6174b2a8ddfd619ca801c25/comparison.json), [thư mục checkpoint](results/graphql-full/54ccb9effc2747128bf2525942516725) | [Kết quả B](results/final-audit/20261129-final-01/B.json), [kiểm pilot](results/final-audit/20261129-final-01/check_extra.py) |
| Chỉ số | [Chỉ số theo repo](results/graphql-full/54ccb9effc2747128bf2525942516725/metrics.json), [macro bước 8](results/graphql-full/54ccb9effc2747128bf2525942516725/equal_repo.json), [tầng bước 9](results/graphql-robustness/bed594cf7fdf455cbd029a73a4b2ff6c/repo-strata.csv), [macro bước 9](results/graphql-robustness/bed594cf7fdf455cbd029a73a4b2ff6c/equal-repo.csv) | [Kiểm tra C](results/final-audit/20261129-final-01/C.json), [sổ đối chiếu PDF](results/final-audit/20261129-final-01/D-cells.csv) |
| Test và xuất xứ | [Log lịch sử](results/harness-runs/20261125T102427Z-e1db44d3/test.log), [manifest bước 9](results/graphql-robustness/bed594cf7fdf455cbd029a73a4b2ff6c/verification.json) | [Log chạy mới](results/final-audit/20261129-final-01/tests.log), [202 phép đối hash](results/final-audit/20261129-final-01/F.json) |

**Lệnh kiểm tra lại** từ thư mục gốc, PowerShell. Các script kiểm toán chỉ đọc artifact chính thức, ghi kết quả đối chiếu trong thư mục kiểm toán. Bước D đọc bản trích `pdf.txt` của đúng PDF có hash ở mục 1. `extract.py` trong cùng thư mục có thể tạo lại bản trích bằng runtime có pypdf.

```powershell
$ev = 'results/final-audit/20261129-final-01'
foreach ($script in 'check_a','check_b','check_c','check_d','check_extra','check_f') {
    & .\.venv\Scripts\python.exe -X utf8 -B "$ev/$script.py"
    if ($LASTEXITCODE -ne 0) { throw "Kiểm tra $script thất bại" }
}
.\.venv\Scripts\python.exe -B -m unittest tests.test_forecast tests.test_graphql_offline_runner tests.test_graphql_volume -v
Get-FileHash -Algorithm SHA256 'F:/Download/finalterm2026_qlda_final.pdf'
```

## 5. Bảng tổng hợp phát hiện

**0 CRITICAL · 0 MAJOR · 1 MINOR · 5 OBSERVATION.** Các observation dưới đây ghi điều kiện khi sử dụng hoặc bảo vệ kết quả. Không yêu cầu mở lại báo cáo.

| ID / mức | Vị trí PDF và chứng cứ nguồn | Bằng chứng, ảnh hưởng | Xử lý tối thiểu |
|---|---|---|---|
| **C-01 · MINOR** | §3.4.2, trang 42 (trang in 35), sau (48). [Phân vị, dòng 26–37](src/forecast.py#L26), [tạo giao, dòng 105–110](scripts/run_graphql_volume.py#L105), [fixture, dòng 151–162](tests/test_graphql_offline_runner.py#L151). | PDF cho rằng bị loại ở P80 không mặc nhiên loại ở P50 hoặc P90. Với actual thiếu, cả ba cùng bị loại. Nếu một MC không đạt hạng 8.000 trong chân trời thì cũng không đạt hạng 9.000. Do đó **S90 ⊆ S80 ⊆ S50**. Fixture gán tay P80 = None và giữ P90 để thử từng cột của bộ chấm. Đầu ra đó không sinh được từ forecast thật. Không sai một ô kết quả nào. | Khi bảo vệ, nêu rõ ca bị loại ở P80 có thể còn ở P50, luôn bị loại ở P90. Không cần thay bảng hoặc chạy lại. |
| **A-01 · OBSERVATION** | §4.3.1–2, trang 60–61, §6.5.2, trang 88–89. [Quy tắc gán, dòng 34–53](scripts/diagnose_graphql_coverage.py#L34), [weekly, dòng 2–625](results/graphql-weekly/54ccb9effc2747128bf2525942516725/weekly.csv). | 567 ô dùng được theo giả định inventory và chuỗi transfer, 0 ô verified theo tiêu chuẩn độc lập. Chưa quan sát được sự kiện mất hoặc issue đã rời quần thể. PDF công bố đầy đủ. | Giữ điều kiện hồi cứu khi trình bày 90,87% độ phủ. |
| **C-02 · OBSERVATION** | §3.4.4, trang 47 và §3.6.4, trang 54. [Cận, dòng 34–36](src/volume_scores.py#L34), [điều kiện dừng, dòng 59–64](scripts/graphql_robustness.py#L59), [xuất n, dòng 101–107](scripts/graphql_robustness.py#L101). | Trường n của cận lấy tổng đủ điều kiện. Công thức cận dùng tổng deadline hữu hạn. Trên lượt chính hai số bằng nhau. PDF đã công bố sai lệch. | Không sửa kết quả. Kiểm tra điều kiện hữu hạn khi tái sử dụng bộ tổng hợp. |
| **E-01 · OBSERVATION** | §5.4, trang 69–74 và §6.1.2, trang 83–84. [Deadline, dòng 40–50](src/evaluation.py#L40), [độ rộng, dòng 125–129](scripts/run_graphql_volume.py#L125). | Gap P50 dương lớn và một cấu hình P90 dưới danh nghĩa. Thời gian rời rạc cho phép Coverage ở phân vị vượt p. Độ rộng P10–P90 chỉ mô tả phân tán. Hai dữ kiện không chứng nhận calibration của cả phân phối. | Dùng kết quả Coverage một phía, Pinball và độ rộng đúng theo đơn vị từng phép đo. |
| **E-02 · OBSERVATION** | §5.5–5.6, trang 74–80 và §6.5.3, trang 89. [Mốc theo repo, dòng 2–7](results/graphql-robustness/bed594cf7fdf455cbd029a73a4b2ff6c/origins.csv), [lưới thưa, dòng 49–55](scripts/graphql_robustness.py#L49). | 62/70 mốc CV thấp, 0 cao. Chỉ một mốc shift giảm. Các B và mốc có phụ thuộc, lưới thưa còn 10 mốc đủ điều kiện. Thứ hạng thay đổi theo năm và lưới, không có kiểm định ý nghĩa. | Trình bày như so sánh mô tả theo mẫu. |
| **E-03 · OBSERVATION** | §3.6.3, trang 53–54, §6.4–6.5, trang 87–89 và §7.1, trang 90. [Đại lượng khóa, dòng 3](docs/research-review/protocol-1.1.md#L3), [outcome, dòng 22–37](src/evaluation.py#L22). | RQ cuối được hoàn thiện sau thực nghiệm. Outcome đo lần đầu đủ số issue, không có định danh backlog bàn giao, tiêu chí nghiệm thu sản phẩm hoặc biến đo hiệu quả quản trị. PDF phân biệt được suy luận hậu nghiệm và đề xuất ứng dụng. | Khi bảo vệ, giới hạn phát biểu vào thời gian đạt B issue trong inventory. |

## 6. Nội dung chưa thể kiểm chứng

Không có đối chứng đủ để đo độ đầy đủ của lịch sử GitHub hoặc chất lượng gán repo cho các transfer đã mất. Không thể suy ra chất lượng ngoài sáu repo, ở CV cao hoặc trong một dự án đang vận hành. Hash và checkpoint không tự xác nhận trình tự lịch sử của mọi quyết định nghiên cứu. Việc hình thành RQ sau thực nghiệm được ghi nhận theo công bố của tác giả. Phiên này không xác minh tái lập đầu-cuối của toàn bộ pipeline hoặc build PDF từng byte.

## 7. Quyết định nộp và bảo vệ

**PASS. Sẵn sàng nộp bản PDF đã nhận và bảo vệ ba kết luận trong phạm vi nghiên cứu.** Không phát hiện sai số đủ lớn để mở lại báo cáo, sửa protocol, thay kết quả hay chạy lại thực nghiệm. **Chỉnh sửa bắt buộc: không có.** Khi bảo vệ, tác giả có thể dùng ca Scikit-learn để giải thích vì sao một outcome kiểm duyệt vẫn cho biết P50 bị trượt, và dùng lưới 28 tuần để giải thích vì sao chênh lệch MAE quan sát được không xác lập ưu thế chung của Rolling 8.

Các thay đổi của phiên gồm báo cáo này, sáu mục tiến độ trong `CHECKPOINT.md` và [thư mục bằng chứng kiểm toán](results/final-audit/20261129-final-01/). Đã dừng sau Audit F và bàn giao báo cáo.

