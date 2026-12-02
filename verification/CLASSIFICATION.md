# Phân loại hồ sơ

| Nhóm | Thành phần và căn cứ |
|---|---|
| REQUIRED | PDF đã đối SHA-256 với kiểm toán F. Snapshot GraphQL nén khôi phục đúng nguồn. Quyết định bước 8 và khóa 1.1 chỉ đến đúng manifest weekly, cấu hình dùng chung, mã xử lý và kết quả pilot. Giữ nguyên đường dẫn để cổng và chữ ký plan hoạt động. |
| REQUIRED | Inventory và timeline trong SQLite, bảng sự kiện và tuần, 120 checkpoint, pilot, metrics và macro, phân tầng và lưới thưa, dữ liệu EDA, hình, mã nguồn tương ứng. Mỗi ca minh họa có repo–mốc–B để tra trong checkpoint và bằng chứng kiểm toán. |
| SUPPORTING | Nguồn LaTeX cuối, từ điển, QA và kiểm toán cuối, sổ kiểm tra 418 ô, test và replay pilot, mẫu đối chiếu GH Archive/REST, mốc throughput theo tiêu chuẩn anchor nghiêm ngặt. Bằng chứng 1.0 chỉ giữ các tài liệu/cấu hình cần cho cổng. |
| EXCLUDED | Dump SQL TAWOS, database trung gian, pilot TIMOB và cohort thuộc một quần thể khác. Trang SQLite đang thu có cùng vai trò với backup đóng và thiếu lợi ích cho tái lập. Dùng snapshot đã chốt theo hash. |
| EXCLUDED | Batch benchmark, log theo dõi, draft, lịch sử LaTeX, bản PDF/ZIP cũ, diff chỉnh sửa, prompt và checkpoint điều phối, môi trường Python, cache và tệp máy cá nhân. |
| Tác giả nộp riêng | Slide PDF cuối. Giữ nguyên nội dung PDF báo cáo, kể cả thông tin tác giả và khai báo học thuật trong bản đã chốt. |

Sổ copied-sha256.json liệt kê các tệp sao nguyên. Với backup.sqlite, checksum áp dụng cho thành viên sau giải nén. REST timeline/delta dùng để đối chiếu mười control chỉ giữ event và created_at, là hai trường verifier sử dụng. Phép đối chiếu này không tác động đến snapshot, dữ liệu tuần hoặc dự báo. Nhật ký 25 test lịch sử lược đường dẫn tạm của máy chạy. Tất cả kết quả chính giữ nguyên từng byte.

Các bản lặp có chủ đích gồm checkpoint và metrics pilot dùng đối chiếu hai replay, hình xuất bản đi kèm LaTeX, và các bảng đánh giá ở hai cấp repo và macro. Sổ F.json cùng báo cáo kiểm toán kỹ thuật là bằng chứng lịch sử. Đường dẫn tuyệt đối ghi trong đó, trong manifest hoặc ví dụ lệnh cũ chỉ định xuất xứ. Dùng README và verification/verify_submission.py để chạy với đường dẫn tương đối trong gói nộp.

## Kiểm kê project nguồn theo thư mục

Số tệp trước chọn lọc, bỏ qua .git, .venv và cache Python. Danh mục sau chọn lọc nằm ở TREE.txt.

| Thư mục | Số tệp |
|---|---:|
| (root) | 10 |
| config | 5 |
| data | 7 |
| docs | 22 |
| latex-review-20261129 | 38 |
| results | 1 |
| results/alternative-data | 33 |
| results/figures | 0 |
| results/final-audit | 17 |
| results/gharchive-plan | 76 |
| results/graphql-batch-controls | 2 |
| results/graphql-batch-data | 2 |
| results/graphql-full | 124 |
| results/graphql-offline | 48 |
| results/graphql-pilot | 8 |
| results/graphql-probes | 18 |
| results/graphql-qa | 9 |
| results/graphql-robustness | 6 |
| results/graphql-verification | 2 |
| results/graphql-weekly | 8 |
| results/harness-runs | 117 |
| results/pilot | 8 |
| results/preprocessing | 5 |
| results/project-audit | 12 |
| results/report-eda | 7 |
| results/timeline-benchmarks | 4 |
| scripts | 23 |
| src | 6 |
| structural-review-20261129 | 46 |
| tests | 7 |
