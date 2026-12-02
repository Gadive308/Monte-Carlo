# Kiểm chứng hồ sơ nộp · 02/12/2026

**CONDITIONAL PASS cho bộ nộp theo yêu cầu giảng viên.** Báo cáo và gói dữ liệu/mã/kết quả đã kiểm chứng. Tác giả phụ trách ghép slide cuối khi nộp.

| Phép kiểm | Kết quả |
|---|---|
| Báo cáo | SHA-256 64457bf3606f6f6c4b7340b63c3b5a8ba50705b888b7c86d1a920982f766e886 khớp kiểm toán cuối. ZIP nguồn LaTeX khớp hash lưu. |
| Inputs và outputs | PASS. 6 repo, 85.965 issue, 9.324 ứng viên, 567/624 ô tuần dùng được. 70/120 mốc, 210 ca, 206 có actual, 4 kiểm duyệt, 1.260 dòng, 6 phương pháp, khóa dự báo duy nhất. |
| Tái dựng | PASS. Giải nén backup, đối hash, chạy adapter. events.csv, weekly.csv và coverage-impact.json giống từng byte. |
| Thực thi độc lập | PASS. Tạo venv 3.14, cài requirements ngoại tuyến, chạy 32/32 test, validate weekly, kiểm cổng và chạy pilot. Ba checkpoint pilot cùng metrics, equal_repo và progress khớp. Chữ ký plan pilot gốc dùng runner trước khi nối cổng full. |
| Chỉ số và độ vững | PASS. Tái xuất 4 CSV robustness giống từng byte. Chạy kiểm toán A/B/C/D/extra trên bản sao, đối lại SHA-256 các tệp bằng chứng. Chỉ kiểm mẫu mô phỏng trong B. Không chạy lại toàn bộ thực nghiệm hay thu dữ liệu mới. |
| Bảng và hình | Giữ nguyên các PDF, PNG và CSV đã xuất. Kiểm hai SVG vẽ lại từ dữ liệu tuần. Kiểm toán D đối 418 ô in trong 20 bảng. Không xác minh biên dịch LaTeX hoặc tái tạo hình gốc từng pixel trong lượt này. |
| Dung lượng | Snapshot 178.491.392 byte, ZIP nén 23.247.598 byte. Đủ để phân phối qua Git thường. Chỉ lưu ZIP, bỏ qua bản SQLite giải nén. |
| Bảo mật | Quét tên và nội dung tệp dự kiến nộp, gồm thành viên ZIP và snapshot. Đối chiếu dấu hiệu GitHub token, khóa cloud, bearer, private key và mật khẩu gán trực tiếp. Chuỗi giống tiền tố AWS khi bỏ phân biệt hoa thường xuất hiện bên trong chuỗi định danh, không khớp định dạng khóa. Không thấy thông tin xác thực theo các phép kiểm. Đây là kiểm tra theo mẫu. |
| Git | Nhánh main cục bộ. Publishing, phân quyền tài khoản, danh tính commit và push thuộc tác giả. |

**Bằng chứng** gồm [hash nguồn](copied-sha256.json), [hash đầu ra sinh lại](replay-sha256.json), [log test](smoke-tests.txt), [sổ kiểm toán chính thức](../results/final-audit/20261129-final-01/F.json), [phân loại](CLASSIFICATION.md) và [cây đầy đủ](TREE.txt). Giới hạn Git được đối chiếu theo [GitHub Docs](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github).
