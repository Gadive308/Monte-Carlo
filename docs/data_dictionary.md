# Từ điển dữ liệu

| Tệp | Đơn vị và trường chính |
|---|---|
| backup.sqlite | task lưu repo, số issue, node ID và trạng thái phân trang. page lưu payload, cursor và SHA-256. Bản nén giải ra đúng snapshot SQLite đã nghiệm thu. |
| events.csv | issue_id, event_id và utc định danh quyết định đóng. repo và possible_repos phản ánh quy tắc gán. decision ghi ứng viên hoặc nguyên nhân chưa chắc. assignment_basis và next_transfer_utc ghi căn cứ hồi cứu. |
| weekly.csv | Một dòng cho mỗi repo và monday (00:00 UTC). observed_candidates giữ cả trong tuần chưa chắc. throughput là số hoàn thành dùng được. coverage=uncertain_event có throughput trống. Giá trị 0 là một quan sát hợp lệ. |
| Checkpoint ngày của lượt chính | repo, origin, B, method xác định một dự báo đủ lịch sử. actual là số tuần đạt B, null là kiểm duyệt phải. observed là số tuần theo dõi. point là dự báo điểm, p10/p50/p80/p90 là các phân vị Monte Carlo. insufficient_history ghi lý do mốc vắng dự báo. |
| repo-strata.csv / equal-repo.csv | Một hàng tương ứng mức B, phương pháp, chiều phân tầng, tầng và repo hoặc chỉ số tổng hợp. n và số repo đóng góp xác định mẫu số cho từng phép đo. |
| D-cells.csv | Sổ đối chiếu số liệu bảng trong PDF với dữ liệu thực nghiệm. D-extra.json kiểm chứng bổ sung, gồm ví dụ dự báo và pilot. |
