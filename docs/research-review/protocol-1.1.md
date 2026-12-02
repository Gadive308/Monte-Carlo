# Protocol 1.1 đã khóa · Throughput hồi cứu của quần thể issue quan sát được

Quyết định ngày 25/11/2026. Đơn vị là repository–tuần. Đại lượng cần dự báo là số tuần từ mốc t đến khi có thêm B issue khác nhau đạt lần hoàn thành hợp lệ đầu tiên quan sát được, với B bằng 5, 10 hoặc 20. Chỉ xét volume. Protocol này áp dụng cho backup GraphQL đã nghiệm thu và sáu repository matplotlib/matplotlib, numpy/numpy, pandas-dev/pandas, scikit-learn/scikit-learn, scipy/scipy, sympy/sympy. TAWOS tiếp tục dùng protocol 1.0 riêng.

## Quần thể và tái dựng

- Mẫu cố định gồm 85.965 issue trong inventory đã thu, kể cả issue tạo trước 2023. GraphQL là nguồn chính. REST và GH Archive là nguồn đối chiếu. Quy tắc kiểm 168 tệp giờ chỉ áp dụng cho GH Archive. Việc phân trang thành công xác nhận đã đọc hết phần API trả về.
- Phát lại toàn bộ timeline thấy được theo UTC, gộp bản sao theo event ID. Dùng ClosedEvent.stateReason tại sự kiện. COMPLETED đầu tiên được đếm một lần. Reopen không đặt lại bộ đếm. NOT_PLANNED, DUPLICATE và đóng có duplicateOf được loại. COMPLETED kèm duplicateOf, lý do chưa rõ, hoặc đóng cùng giây với sự kiện khác khiến lần đóng đó chưa chắc chắn. Lần COMPLETED sau một lần đóng chưa chắc cũng chưa chắc là lần đầu. Phát lại cả trước kỳ để tránh đếm lần hai.
- Giả định chuỗi transfer nhìn thấy đủ và tên repo nhận diện đúng repo trong chuỗi. Tại thời điểm đóng, lấy fromRepository của transfer kế tiếp. Nếu không còn transfer thì dùng repo trong inventory. Repo có thể ở ngoài sáu repo, khi đó completion không đóng góp vào bảng của sáu repo. Transfer cùng giây với completion hoặc thiếu nguồn ở transfer kế tiếp khiến cả sáu repo khả dĩ. Nếu nhiều nguồn khác nhau ở cùng thời điểm kế tiếp, giữ tập nguồn khả dĩ. Bản ghi sự kiện lưu tập này và căn cứ gán.
- Mỗi sự kiện chưa rõ chỉ làm thiếu các ô thuộc repo khả dĩ trong tuần tương ứng. Giữ số ứng viên đã gán bên cạnh throughput để trống. Trong các ô còn lại, 0 nghĩa là không thấy completion hợp lệ của quần thể đã khóa. Nhãn observed_inventory ghi rõ điều kiện đó. Bảng anchor và nhãn verified của nhánh QA nghiêm ngặt vẫn là bằng chứng đối chiếu riêng.
- Inventory có thể thiếu issue đã bị xóa, ẩn hoặc chuyển đi trước lúc thu. Sự kiện bị mất, đổi tên repo hoặc transfer không thấy có thể làm sai phân bổ. Tái dựng cho phép dùng transfer sau t và repo lúc thu để xác lập chuỗi lịch sử. Forecast chỉ nhận tuần trước t trong chuỗi đã tái dựng. Kết quả chỉ diễn giải hồi cứu, không chứng minh dữ liệu này sẵn có tại t hay đại diện toàn bộ công việc của nhóm.

## Lịch, forecast và đánh giá

104 tuần UTC trọn từ thứ Hai 02/01/2023 đến trước 30/12/2024. Lưới 20 mốc cách bốn tuần từ 03/07/2023. Cần 26 tuần liên tiếp trước t. Theo dõi từ t tối đa 26 tuần, dừng ở tuần thiếu đầu tiên hoặc biên cuối. Giữ kiểm duyệt phải. Pilot chọn repo có nhiều mốc đủ cả hai cửa sổ 26 tuần nhất, hòa theo tên từ điển. Cần ít nhất ba mốc. Chọn đầu, giữa trái và cuối theo thời gian. Việc chọn dựa trên độ phủ hồi cứu.

Năm Monte Carlo lấy mẫu đều có hoàn lại từ toàn bộ lịch sử dùng được hoặc cửa sổ 4/8/12/16 tuần. Baseline là trần của B chia trung bình lịch sử. Giữ cấu hình mô phỏng đã khóa trong config/experiment.json, 10.000 lượt, seed 20261124, chân trời 104 tuần, P10/P50/P80/P90 và quy tắc phân vị theo thứ hạng. Dự báo vượt chân trời giữ riêng.

MAE dùng P50 hoặc baseline và so cặp trên mốc chung với toàn lịch sử. Khoảng dự báo P10–P90. Coverage và calibration P50/P80/P90 báo đạt/trượt/chưa rõ, cận coverage, số hạn không hữu hạn. Pinball theo từng phân vị dùng giao năm Monte Carlo với thời gian đạt quan sát được và phân vị hữu hạn. Báo mẫu số và tỷ lệ kiểm duyệt vì điểm này thiên về ca đạt trong thời gian theo dõi. Baseline chỉ có điểm thời gian. Giữ phân tầng CV 8 tuần, thay đổi mức 4/12 tuần, trọng số đều theo repo và đối chiếu lưới 28 tuần. Các mốc chồng lấn và thời gian rời rạc giới hạn diễn giải calibration.

Tệp config/protocol-1.1.lock.json ghi SHA-256 của văn bản này, cấu hình mô phỏng, backup đã nghiệm thu và bằng chứng conditional replay. Quyết định khóa phương pháp không cấp phép bước 8.
