# Bước 4 — Protocol dự báo tiến độ Agile/Kanban

**Phiên bản 1.0.** Đã lập ngày 24/11/2026 sau kiểm toán nguồn và trước mọi kết quả so sánh mô hình. Người dùng yêu cầu tiếp tục bước 5, giữ nguyên các quy tắc nghiên cứu đã trình. [Cấu hình](../config/experiment.json) · [Kiểm toán dữ liệu](sources/data-audit.md)

## Câu hỏi và giả thuyết

1. Với cùng dự án, cùng mốc và cùng B, bao nhiêu mục tiêu thực tế kịp hạn P50, P80 và P90? H1: mức khớp giữa xác suất danh nghĩa và tỷ lệ kịp hạn thay đổi theo biến động throughput trong quá khứ.
2. Cửa sổ ngắn có cải thiện dự báo khi nhịp hoàn thành thay đổi? H2: dùng lịch sử gần có thể giảm MAE sau thay đổi, nhưng cửa sổ 4 tuần dễ bỏ sót tuần hiếm và làm khoảng dự báo quá hẹp. Báo cáo riêng mọi cửa sổ đã định trước.
3. Thời gian hoàn thành đúng B issue khác thời gian đạt thêm B lần hoàn thành đến đâu? H3: trên cùng mốc và cùng B, thời gian hoàn thành đúng tập thường dài hơn do nhóm còn xử lý việc khác. Thiếu thông tin về nhân sự, ưu tiên và độ khó khiến quan hệ quan sát được không cho phép quy nguyên nhân cho năng suất cá nhân.

## Tập quan sát và định nghĩa hoàn thành

Xét cả 39 project trong bản 1.1, tách theo project và từng mốc đủ lịch sử. Chọn đủ điều kiện bằng thông tin có sẵn ở mốc đó. Đơn vị là issue có ID nội bộ duy nhất. Gộp các loại issue và ghi rõ mỗi issue có trọng số một, bất kể kích thước. Tổng quát hóa chỉ tới dòng issue nhận diện được trong kho này.

- Dựng dòng sự kiện theo `Issue.ID`, thời điểm UTC và ID log để truy vết. Gộp thay đổi cùng issue cùng giây thành một giao dịch. So chuỗi sau khi bỏ khoảng trắng thừa và chuẩn hóa chữ hoa/thường. Nếu chuỗi trước/sau mâu thuẫn, cách sắp thứ tự cho kết quả khác nhau hoặc thiếu ID/thời gian, đánh dấu không xác định cùng lý do.
- Một lần hoàn thành hợp lệ là **lần đầu quan sát được** issue chuyển vào tổ hợp trạng thái Done/Closed/Resolved và resolution Fixed/Done/Complete/Completed/Implemented. Hai trường có thể đến ở hai thời điểm; chỉ ghi thời điểm muộn hơn khi cả hai đã có bằng chứng. Trạng thái ban đầu chưa biết không tự coi là mở. Cần log chuyển vào tổ hợp hợp lệ, với đủ bằng chứng chưa ở tổ hợp đó ngay trước chuyển đổi. Không dùng `Issue.Status`, `Issue.Resolution` hay `Resolution_Date` cuối snapshot để lấp log. Dòng lặp cùng sự kiện đếm một lần. Báo cáo độ phủ từ điển và tách loại resolution không nhận diện.
- Duplicate, Invalid, Won’t Fix, Won’t Do, hủy và mọi resolution ngoài danh sách chấp nhận không tạo lần hoàn thành. Liên kết có hướng “duplicates” tại thời điểm đang xét là bằng chứng cần đối chiếu cho issue bản sao; liên kết “is duplicated by” thuộc issue gốc không tự loại issue đó. Chỉ dùng liên kết có thể định thời. Nếu đánh dấu bản sao đã có hiệu lực, loại sự kiện của bản sao. Một chỉnh sửa hoặc mở lại trong tương lai không xóa lần hoàn thành trước đó. Khi đóng lại, ID đã đếm không được đếm lần hai, kể cả sau chuyển project. Báo cáo số lần mở lại để thấy giới hạn của proxy “hoàn thành”.
- Gán project theo bằng chứng có hiệu lực lúc sự kiện xảy ra. Dùng project/key lúc tạo **chỉ khi có chứng cứ giá trị ban đầu** hoặc log `project`/`key` có ngày và định danh được đích. Mang giá trị đã biết về phía trước tới lần đổi tiếp theo. Không gán ngược key/project cuối snapshot, không dùng lần di chuyển trong tương lai để bổ sung đầu vào ở mốc cũ. Chuyển ra ngoài tập 39 project thì ngừng ghi nhận tại project cũ. Nếu project không xác định tại lần hoàn thành đầu, giữ ID đã hoàn thành trong sổ chống đếm lặp và ghi “không gán được project”. Báo riêng số issue/sự kiện gán được, số chỉ có `Issue.Project_ID` cuối snapshot và tỷ lệ thiếu theo project snapshot **chỉ cho kiểm toán**. Điều kiện này có thể làm giảm mạnh tập phân tích. Nếu không đủ mốc để so sánh, dừng và xin duyệt sửa thiết kế trước khi xem điểm.
- Phân tích chính đo dòng hoàn thành **được ghi nhận**. Nếu một issue chưa từng có log, không suy diễn ngày xong từ snapshot. Ở bước 5 kiểm tra thủ công các dạng log, ngày trùng nhau và tỷ lệ mất sự kiện. Mọi thay đổi từ điển/quy tắc phải lưu phiên bản, lý do và được duyệt trước so sánh mô hình.

## Lịch kiểm định và hai mục tiêu

**Sơ đồ thời gian:** lịch sử có chứng cứ **trước t** → khóa tập issue, B, dữ liệu và dự báo **tại t** → đọc sự kiện trong **[t, t + 26 tuần)** để đánh giá → dịch t **4 tuần**. Sự kiện đúng t thuộc tương lai. Thời gian đạt đo bằng số tuần nguyên, từ tuần 1. Một dự báo ở mốc sau có thể dùng thêm dữ liệu đã được quan sát lúc đó.

- Tuần lịch bắt đầu thứ Hai 00:00 UTC, khoảng nửa kín. Lưới mốc bắt đầu 04/01/2016, kết thúc trước 19/10/2020. Xét tất cả mốc theo lưới, kể cả gần cuối kho. Mỗi project phải có ít nhất 26 tuần đủ, liên tiếp trước mốc. Bắt đầu lịch sử ở thứ Hai đầy đủ đầu tiên kể từ bằng chứng có ngày về sự hiện diện của project. Có thể dùng lịch sử trước 2016. “Toàn lịch sử” là toàn bộ chuỗi tuần đủ liên tiếp hiện có kể từ lúc bắt đầu hoặc sau lỗ hổng đã biết gần nhất.
- Trong khoảng lưu trữ quan sát được, tuần không có sự kiện hợp lệ mang giá trị 0. Không yêu cầu tuần phải có việc hoàn thành mới được vào mẫu. Kho được coi là theo dõi liên tục giữa điểm bắt đầu và cuối kỳ thu thập riêng của project, trừ các khoảng thiếu đã xác minh. Tuần đầu/cuối dở dang, đứt nguồn hoặc thiếu phần dump không gán 0. Một khoảng im lặng tự nó không chứng minh mất nguồn. Ghi rõ đây là giả định về độ bao phủ. `Project.Last_Update_Date` là biên bảo thủ để dừng **chấm kết quả** tại tuần đầy đủ cuối cùng, không dùng để chọn mô hình hay loại mốc có tương lai ngắn. Ngừng tích lũy thời gian quan sát ở khoảng mất dữ liệu đầu tiên.
- **Mục tiêu chính A.** Với B ∈ {5, 10, 20}, đếm từ t đến tuần đầu tổng số lần hoàn thành hợp lệ trong project đạt B. Có thể bao gồm việc tạo sau t. B là khối lượng mục tiêu do thiết kế ấn định.
- **Mục tiêu phụ B.** Đóng băng đúng B ID thuộc project với bằng chứng còn mở tại t, chưa có lần hoàn thành hợp lệ, chưa bị hủy/trùng. Chọn các issue cũ nhất theo `Creation_Date`, hòa thì theo `Issue.ID`. Thiếu B issue đủ bằng chứng thì ghi số lượng và lý do, chỉ bỏ phép đánh giá tập cố định tại mốc đó. Trạng thái “mở” cần sự kiện đã biết thuộc nhóm Open, Reopened, To Do, New hoặc In Progress, không có resolution đang hiệu lực. Lựa chọn này chỉ đại diện cho backlog quan sát được.
- Tập B đạt khi **từng ID** đều có lần hoàn thành hợp lệ trong project, tính thời gian của ID cuối. Không thay một ID bằng việc mới. Chuyển ra ngoài hoặc hủy trước khi hoàn thành là biến cố cạnh tranh theo quy ước “giao nguyên phạm vi tại project gốc”, báo riêng và tính trễ mọi hạn sau khi biến cố đã xảy ra. Tái nhập sẽ không làm hồi sinh mục tiêu nguyên phạm vi đã hỏng. Các dự báo throughput áp cho tập cố định chỉ là **kịch bản ưu tiên B issue trước mọi việc khác**. Báo cáo riêng độ phù hợp của kịch bản, không gán cho mô hình khả năng biết thứ tự phục vụ. Khi cả hai mục tiêu đạt trên cùng mốc, kiểm tra thời gian B ≥ thời gian A.

## Phương pháp đã ấn định

| Phương pháp | Dữ liệu và cách dự báo |
|---|---|
| Monte Carlo toàn lịch sử | Mỗi lượt rút có hoàn lại, xác suất bằng nhau, một throughput tuần của project cho từng tuần tương lai. Giữ cả tuần 0. Dừng khi tổng đạt B. |
| Monte Carlo cửa sổ 4/8/12/16 | Cùng thuật toán, chỉ lấy đúng số tuần cuối liên tiếp trước t. Dùng cùng mốc cho cả bốn cửa sổ và phương pháp toàn lịch sử. |
| Baseline trung bình | Thời hạn điểm bằng làm tròn lên của B chia cho throughput trung bình toàn lịch sử. Nếu trung bình bằng 0 thì ghi không có hạn hữu hạn. Chỉ chấm sai số điểm. |

Mỗi cấu hình Monte Carlo chạy 10.000 lượt, tối đa 104 tuần/lượt, seed gốc 20261124. Seed con là số nguyên big-endian từ SHA-256 của chuỗi UTF-8 gồm seed, project key, mốc theo ISO UTC `YYYY-MM-DDTHH:MM:SSZ`, tên phương pháp (`all`, `w4`, `w8`, `w12`, `w16`) và B, nối bằng dấu `|`. Dùng `random.Random(seed_con)`, rút chỉ số bằng `randrange`, mảng tuần theo thứ tự thời gian. Tập cố định dùng lại cùng dự báo A. Không thay seed khi kết quả không thuận lợi.

Giữ các lượt vượt 104 tuần ở đuôi phân bố với nhãn “>104”; không thay bằng 104 hoặc loại khỏi mẫu. Phân vị p là thứ hạng làm tròn lên của p nhân 10.000 trên **toàn bộ** các lượt. Nếu thứ hạng thuộc phần vượt giới hạn thì chính phân vị đó là “>104”. Lịch sử toàn 0 cho biết không thể đạt trong mô hình đó. Ghi riêng với trường hợp chỉ vượt giới hạn tính toán. Không bổ sung lấy mẫu có trọng số hoặc block bootstrap làm mô hình chính, để phép so sánh tập trung vào độ dài lịch sử.

## Cách đánh giá và xử lý thiếu kết quả

| Chỉ số | Quy tắc tính trước khi xem kết quả |
|---|---|
| MAE, đơn vị tuần | Dùng P50 làm dự báo điểm Monte Carlo và thời hạn điểm của baseline. Bình quân trị tuyệt đối của chênh lệch với tuần thực đạt. Chỉ tính khi đạt trong thời gian theo dõi và có dự báo điểm hữu hạn xác định. Nêu mẫu số, số bị kiểm duyệt, số biến cố cạnh tranh và số dự báo không xác định. So sánh từng cặp trên giao các mốc chấm được, ghi rõ khi mẫu thay đổi. |
| Coverage P50/P80/P90 | Với hạn hữu hạn q, đạt trước hoặc vào cuối tuần q là trúng. Nếu đã quan sát hết tuần q mà chưa đạt, đó là trễ dù chưa biết ngày hoàn thành. Nếu dừng quan sát trước q và mục tiêu vẫn chưa ngã ngũ, ghi chưa biết. Mục tiêu đạt ở tuần đã biết vẫn chấm được khi q xa hơn cuối theo dõi. |
| Calibration | Theo từng p, báo H trúng, M trễ, U chưa biết và N = H+M+U cho các hạn hữu hạn. Báo H/(H+M), sai lệch so với p và biên [H/N, (H+U)/N]. Mẫu số 0 trả NA. Báo tỷ lệ hạn không hữu hạn/vượt 104 trên **tất cả** dự báo. Với hạn “>104”, nếu thực tế đạt trước tuần 104 có thể ghi thêm quan hệ này, không coi là phát hành được hạn hữu hạn. Phân vị trên tuần rời rạc có thể bao phủ cao hơn mức danh nghĩa. |
| Khoảng trung tâm 80% | Chiều rộng P90 − P10, đơn vị tuần. Báo trung vị chiều rộng, coverage khoảng [P10,P90] khi đủ căn cứ và số khoảng có biên vượt giới hạn. Nếu đã quá P90 mà chưa đạt thì nằm ngoài. Nếu bị kiểm duyệt trước khi xác định, báo chưa biết. Baseline không có khoảng hoặc coverage danh nghĩa. |
| Tính ổn định | So sánh trên cùng project × mốc × B × mục tiêu. Báo theo project, năm của mốc, rồi lấy trung bình đều theo project có mẫu và nêu số project. Không gộp throughput giữa các project. Biến động tại t tính bằng độ lệch chuẩn tổng thể / trung bình của 8 tuần trước t. Các nhóm CV là [0,0.5), [0.5,1), từ 1 trở lên; nếu trung bình 0, ghi nhóm riêng. |

Để đánh giá H2, so trung bình 4 tuần gần nhất với trung bình 12 tuần ngay trước đó, dùng toàn bộ thông tin trước t. Gắn nhãn “tăng” khi tỷ số ≥ 1,5, “giảm” khi ≤ 0,5, còn lại là “ít thay đổi”. Nếu trung bình cũ bằng 0, tách nhóm “từ 0” và “cả hai bằng 0”. Báo chênh lệch MAE và coverage của từng cửa sổ so với toàn lịch sử trên cùng mốc trong từng nhóm.

Theo dõi tối đa 26 tuần hoặc đến biên quan sát sớm hơn. Mỗi mục tiêu ghi tuần cuối đã theo dõi, nguyên nhân dừng và trạng thái đạt/chưa đủ theo dõi/biến cố cạnh tranh. Ngoài các chỉ số trên, xuất tỷ lệ đạt trong 26 tuần trên các mục tiêu đủ theo dõi và số mục tiêu chưa biết. Tách riêng kết quả hai mục tiêu, từng B và phương pháp. Không chọn mô hình thắng từ lần chạy thử.

Các mốc cách nhau bốn tuần có tương lai chồng lấn. Trình bày kết quả chính như thống kê mô tả, không dùng khoảng tin cậy nhị thức giả định các mốc độc lập. Bước 9 kiểm tra lại trên mỗi mốc thứ bảy của lưới cố định (28 tuần, cùng điểm neo), đồng thời so cùng seed/config và thử riêng đổi seed, số lượt. Ghi mọi sai lệch so với hồ sơ đã duyệt trước khi diễn giải.
