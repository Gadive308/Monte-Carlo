# Data QA · GraphQL sau thu thập, 25/11/2026

**Collection đạt kiểm tra kỹ thuật. Pilot chưa khả thi theo protocol hiện hành.** Tất cả 85.965 timeline của inventory hiện có đã đọc tới trang cuối; 52/9.340 completion ứng viên được nối với bằng chứng repo có ngày. Không repo nào có đủ chứng cứ để xác minh một tuần về toàn bộ quần thể lịch sử. [Manifest backup](../../results/graphql-qa/9a8c5afa89c041be89be4f14d701c11c/backup-manifest.json) · [Kết quả QA](../../results/graphql-qa/9a8c5afa89c041be89be4f14d701c11c/verified/qa.json)

## Nguồn và toàn vẹn

Log kết thúc bằng COLLECTION_COMPLETE lúc 06:20:20 UTC. Cả sáu inventory và toàn bộ task timeline đều done. Tạo bản sao nhất quán bằng sqlite3.Connection.backup từ kết nối nguồn mode=ro; kiểm SHA-256 nguồn trước và sau khớp nhau. Backup đạt PRAGMA integrity_check, kích thước 178.491.392 byte. Hai hash tệp được ghi riêng vì Backup API sao chép database logic. Mọi phép QA tiếp theo dùng backup. [Bản sao](../../results/graphql-qa/9a8c5afa89c041be89be4f14d701c11c/backup.sqlite)

Đã đi theo từng chuỗi cursor, đối chiếu 864 trang inventory, 85.966 trang timeline, 85.965 ID issue phân biệt và 86.830 liên kết trang. Kiểm hash của 3.036 phản hồi raw và từng trang, so từng alias với payload/cursor cùng repo và issue. Lần kiểm đầu phát hiện batch 902 chứa tám alias dư so với các trang được commit từ batch đó. Cả tám đều có trang đã commit ở lượt tiếp theo, cùng repo, số issue, cursor và nội dung đối tượng bằng nhau. Chỉ dùng trang đã commit một lần. Không sửa dữ liệu. [Mã kiểm tra](../../scripts/audit_graphql_snapshot.py)

Có 79.636 event ID phân biệt trên toàn lịch sử trả về; 76.298 ClosedEvent, 3.318 ReopenedEvent và 20 TransferredEvent. Không có ClosedEvent thiếu stateReason; 73.521 COMPLETED, 2.716 NOT_PLANNED và 61 DUPLICATE. Có 12.857 issue không có biến cố nào thuộc ba loại đã hỏi. Rỗng không chứng minh lịch sử nguồn đầy đủ. Trong 2023–2024 có 9.860 dòng COMPLETED; sau replay toàn lịch sử, chống đếm lại và cách ly giao dịch mơ hồ còn 9.340 ứng viên, gồm 2.716 issue tạo trước 2023. Có 85 nhóm thời điểm mơ hồ mà bộ phân loại ghi nhận trong kỳ. Đây là số nhóm, không cộng trực tiếp với số issue. Có 16 ứng viên ngoài các tuần trọn, còn 9.324 trong lịch tuần.

## Độ phủ theo repo

Phân tầng theo **repo dùng để truy vấn inventory**. Cột chưa rõ là phần chưa xác nhận được repo lúc đóng; không được cộng phần này vào throughput lịch sử của repo ghi ở đầu dòng.

| Repo | Issue | Event | Ứng viên | Có anchor | Chưa rõ | Có / không có transfer | Tuần verified |
|---|---:|---:|---:|---:|---:|---:|---:|
| matplotlib | 10.628 | 11.068 | 1.138 | 4 | 1.134 | 0 / 10.628 | 0 |
| numpy | 13.005 | 12.210 | 1.497 | 7 | 1.490 | 9 / 12.996 | 0 |
| pandas | 27.094 | 28.165 | 3.333 | 12 | 3.321 | 1 / 27.093 | 0 |
| scikit-learn | 11.316 | 10.996 | 1.267 | 3 | 1.264 | 0 / 11.316 | 0 |
| scipy | 10.521 | 10.424 | 1.395 | 17 | 1.378 | 7 / 10.514 | 0 |
| sympy | 13.401 | 6.773 | 710 | 9 | 701 | 3 / 13.398 | 0 |
| **Tổng** | **85.965** | **79.636** | **9.340** | **52** | **9.288** | **20 / 85.945** | **0** |

[Bảng chi tiết theo repo, loại sự kiện và lý do loại](../../results/graphql-qa/9a8c5afa89c041be89be4f14d701c11c/verified/repository-qa.csv)

**Anchors.** Dùng GH Archive đã lưu (mirror tuần và các mẫu gốc) để tìm closed duy nhất trên cùng repo, số issue và timestamp lệch tối đa hai giây; nếu có ngày tạo của issue thì yêu cầu khớp. Lý do completion vẫn lấy từ GraphQL. Cả 52 ca đều ở tuần 01–07/01/2024; 15 khớp đúng giây, 37 lệch 1–2 giây. Đây là các liên kết bằng chứng theo quy tắc ghép có ghi độ lệch; phần lớn hàng mirror chỉ có tên repo/số issue và giờ, thiếu stable issue ID độc lập. Có thể duyệt riêng 37 ca lệch giờ; chỉ giữ khớp tuyệt đối cũng không tạo được tuần verified. Issue pandas #56728 có ClosedEvent và REST cùng thời điểm, nhưng không tìm thấy close trong tệp giờ gốc; URL REST lúc truy xuất không đủ làm anchor repo tại sự kiện. [52 anchor có nguồn và độ lệch](../../results/graphql-qa/9a8c5afa89c041be89be4f14d701c11c/verified/anchors.csv)

**Quality và scopes.** Chưa có danh sách lịch sử độc lập của issue bị xóa, ẩn hoặc chuyển ra ngoài. Cũng không có bộ chứng cứ thu hẹp thêm tập repo cho các sự kiện chưa chắc mà không cần giả định transfer đầy đủ. Hai tệp chỉ có header. Adapter đọc được cả ba tệp; chạy validate trả về 0 tuần sử dụng ở từng repo. **0/624 ô tuần**, **0/120 cặp repo–mốc đủ 26 tuần lịch sử**, **0/120 đủ cả 26 tuần trước và sau**. Đây là dữ liệu thiếu căn cứ, không phải throughput bằng 0. Riêng việc bổ sung anchor không tự chứng nhận quần thể theo tuần. [Quality](../../results/graphql-qa/9a8c5afa89c041be89be4f14d701c11c/verified/quality.csv) · [Scopes](../../results/graphql-qa/9a8c5afa89c041be89be4f14d701c11c/verified/scopes.csv) · [624 ô xuất thật](../../results/graphql-weekly/a321134fc73940fe8c6921310d8c9a13/weekly.csv)

## Phương án cần quyết định

**Quan sát trực tiếp:** có đúng 20 issue có transfer hiển thị, mỗi issue một transfer và cả 20 đều có fromRepository. Ví dụ numpy #16544 có nguồn numpy/numpy-stubs. GraphQL cũng cho repo lúc truy vấn và thời điểm đóng/mở lại. Nó không cung cấp snapshot đầy đủ của mọi repo tại mọi mốc lịch sử.

**Suy ra, có điều kiện:** với một completion, lấy fromRepository của lần chuyển đầu tiên *sau* completion; nếu không có lần chuyển sau, dùng repository tại lúc truy xuất. Giả định issue ID nối liên tục, không mất transfer, và danh tính repository được giải đúng dù đổi tên; khi đồng giây hoặc không nối được phải giữ chưa rõ. Dùng repo ID khi triển khai, kiểm tra alias tên. Trên backup, quy tắc thăm dò gán được 9.340/9.340 và cho cùng repo truy vấn trên tất cả ứng viên. Chỉ bốn ứng viên trong tuần trọn thuộc issue từng chuyển. Khớp 10/10 bộ timeline control với probe đã lưu; không control nào có transfer. Khớp 52/52 repo anchor, nhưng việc ghép anchor đã bắt đầu từ repo + số issue nên **không đo được độ chính xác trong nhóm đổi repo**. Mẫu REST ở A.2 xác nhận đóng rồi mở lại (SciPy #19634, matplotlib #19723); SymPy #26022 là chuyển thành discussion. Các đối chiếu này hỗ trợ diễn giải event, không xác nhận transfer bị thiếu. [Kiểm chứng REST của controls](../../results/graphql-verification/9a89392fcaac43f5974543d440fcb01e/verification.json)

**Giới hạn về thời gian:** phép suy ngược dùng lần chuyển sau completion hoặc repo snapshot hiện tại. Có thể đánh giá nó như nhãn lịch sử hồi cứu. Không được mô tả là thông tin đã sẵn sàng trước mốc dự báo. Muốn giữ tuyên bố mô phỏng vận hành thực, cần nguồn gán repo có hiệu lực và sẵn sàng tại từng mốc hoặc phải tiếp tục giữ unknown.

**Độ khả thi nếu đổi quần thể, chỉ là chẩn đoán.** Nếu đối tượng nghiên cứu là các issue công khai *còn được phát hiện trong inventory này*, đồng thời chấp nhận phép tái dựng trên, coi phân trang đầy đủ là đủ cho lịch sử *nhìn thấy*, và loại repo–tuần có giao dịch mơ hồ, phép đếm cho **567/624 tuần**, **70/120 mốc đủ lịch sử**, **32/120 mốc đủ lịch sử và theo dõi**. Số mốc sau cùng lần lượt là matplotlib 3, numpy 5, pandas 7, scikit-learn 8, scipy 4, sympy 5. Không tạo nhãn verified cho phương án này, không chọn repo pilot. Mẫu thiên về issue còn thấy được hôm nay; chỉ có thể nói về sản lượng của inventory hồi cứu, không thể suy ra tổng sản lượng nhóm hay mọi issue từng thuộc repo. [Chẩn đoán và 20 lịch sử chuyển](../../results/graphql-qa/9a8c5afa89c041be89be4f14d701c11c/verified/inference-diagnostic.json)

**Khuyến nghị:** giữ nhánh anchor nghiêm ngặt làm đối chứng. Nếu mục tiêu cần toàn bộ throughput lịch sử, giữ trạng thái BLOCKED. Nếu chấp nhận đối tượng hẹp, cần duyệt riêng (1) inventory hồi cứu làm mẫu số, (2) phép tái dựng và cách cách ly ca không chắc, (3) phạm vi kết luận hồi cứu cùng so sánh độ nhạy với nhánh direct-anchor. Không thay đổi sáu phương pháp. Đã dừng tại nghiệm thu Data QA.

### Tái kiểm tra từ backup

Các lệnh sau chỉ đọc backup và ghi vào thư mục mới. Không cần token, mạng hoặc SQLite của collector.

~~~powershell
$d = 'results/graphql-qa/9a8c5afa89c041be89be4f14d701c11c'
$out = Join-Path $d ([guid]::NewGuid().ToString('N'))
.\.venv\Scripts\python.exe -m scripts.audit_graphql_snapshot $d $out
.\.venv\Scripts\python.exe -m scripts.diagnose_graphql_coverage "$d/backup.sqlite" "$out/conditional.json"
.\.venv\Scripts\python.exe -m scripts.prepare_graphql_volume "$d/backup.sqlite" --anchors "$out/anchors.csv" --quality "$out/quality.csv" --scopes "$out/scopes.csv"
~~~

Đã chạy lại phép tính độ phủ có điều kiện từ backup bằng chương trình riêng; kết quả theo từng repo, tổng ứng viên và 20 trace chuyển repo khớp lượt chẩn đoán đầu. [Kết quả tái kiểm](../../results/graphql-qa/9a8c5afa89c041be89be4f14d701c11c/verified/conditional-replay.json)
