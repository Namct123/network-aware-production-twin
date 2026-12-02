# Phục hồi cạnh quang từ phía phát

Ngày 02/12/2026, 08:36 giờ Việt Nam. Draft PR #1 ở `789d3c4` khi
tiếp quản. Đã chạy lại `python paper/prepare.py --verify-manifest` trên
checkout sạch. Hai đối chứng tái hiện mốc cũ: 0/216 lượt có ETA trong hai
lịch jitter gốc. Trong lịch đảo thứ tự với gói đủ mới, bộ đệm PR #1 có ETA
ở 18/36 bản ghi, cảnh báo 12/24 ca lỗi và báo nhầm 2/12 ca bình thường.

## Mất khả năng quan sát ở đâu

| Tình huống | Điều kiện đầu tiên khiến ETA hoặc kết luận mất căn cứ | Tín hiệu còn thấy được | Khi có thể quyết định |
| --- | --- | --- | --- |
| Gói quá tuổi | Tuổi từ lúc lấy mẫu đến lúc xử lý vượt 100 ms. `PulseObserver` bỏ mẫu và xóa trạng thái cạnh đang theo. | Mẫu khác còn đủ mới, số thứ tự và dấu thời gian nguồn. | Nếu còn chuỗi cạnh hợp lệ trước hạn. Gói quá tuổi không chứng minh mức tín hiệu hiện tại. |
| Đảo thứ tự | Bộ nhận trực tiếp thấy số thứ tự sai kế tiếp hoặc thời điểm nguồn không tăng. Bộ đệm dừng khi gói cần thiết hết hạn. | Mức PS1/PS2 của từng gói đủ mới và thứ tự theo số thứ tự. | Lúc mẫu cần thiết có thể được chuyển tiếp và vẫn đủ tuổi. Trace cũ có 7.596 bước không liên tiếp và vẫn 0/108 ETA khi tắt cổng tuổi trong lịch đảo thứ tự. |
| Mất mẫu chứa cạnh PS1 | Khoảng trống xóa cạnh đang theo, nên cạnh xuống từ mẫu sau không hoàn tất được xung. | Mức trước và sau khoảng trống. Phía phát còn có thể biết cạnh đã được lấy mẫu. | Chỉ khi bản sao cạnh của nguồn tới, ID liên tục và cạnh mới tiếp nhận còn đủ tuổi. |
| Bắt đầu khi PS1 cao | Mẫu cao đầu tiên không có cạnh lên được quan sát trong phiên. Trace cũ có 18/36 bản ghi loại này. | Trạng thái cao ban đầu, cạnh xuống và các mẫu sau. | Cần một xung đầy đủ trong phiên. Ứng viên không dựng lại cạnh lên từ mức cao đầu tiên. |
| Thiếu sự kiện đích | Có thể vẫn tính được ETA. Cảnh báo vắng cạnh cần hai lần xác nhận sau cận trên cửa sổ và lịch sử PS2 liên tục. | Cửa sổ dự báo, mức và lịch sử cạnh PS2 đến mốc nguồn đã nhận. | Lúc xử lý mốc xác nhận thứ hai còn đủ tuổi. Nếu lịch sử bị đứt, bộ nhận từ chối kết luận từ phần bằng chứng còn lại. |

[Mã theo dõi xung](../mujoco/pulse_observer.py) · [Cửa sổ sự kiện](../mujoco/event_window.py) · [Trace PR #1](conveyor_trace.jsonl)

Phục hồi lịch sử, chấm cảnh báo trước hạn và phân biệt nguyên nhân là ba
phép kiểm tra riêng. Trong kho lịch sử, **12/12 cặp** mất tín hiệu đích và
dừng băng tải có cùng hai kênh quang và lệnh tiến. Cảnh báo ở đây phát hiện
lệch tiến độ chung. Muốn phân biệt hai nguyên nhân cần thêm tín hiệu như
tốc độ băng tải đo được. Nhãn lỗi dùng khi chấm, và bộ nhận chỉ dùng gói
quan sát cùng lệnh tiến.

## Phương án và thiết kế đã khóa

Bộ đệm phía nhận xử lý được đảo thứ tự khi gói cần thiết vẫn còn đủ mới.
Trong lịch gốc, cả 216 lượt đệm dừng trước cạnh xuống PS1. Bộ đệm không
có bản sao cạnh trong phép thử mất gói. Vì vậy chọn thử lịch sử phía phát
và dùng chính bộ đệm PR #1 làm đối chứng.

Trong bệ ảo, mã phát đọc hai mức Boolean mà `SensorModel` đã lấy mẫu.
Mỗi gói kèm mốc nguồn, bộ đếm cạnh và tối đa bốn cạnh gần nhất giữ nguyên
dấu thời gian nguồn. Một gateway có truy cập chuỗi mẫu quang tại chỗ, hoặc
khối ghi sự kiện trong PLC, là nơi có thể phát bằng chứng này nếu đo được
chất lượng lấy mẫu và đồng hồ. Phép thử dùng giao diện riêng trong phát lại.

Tuổi gói tính từ mẫu mang dữ liệu đến lúc xử lý. Tuổi cạnh tính từ mẫu có
cạnh đến lúc cạnh được chấp nhận lần đầu. Cả hai bị chặn ở 100 ms, với dung
sai tính số 1 ns. Mỗi cạnh đã nhận được giữ làm lịch sử cho phép đo độ rộng
xung. Gói đến sau chỉ mở quyết định từ lúc xử lý thực tế. Gói trùng bị bỏ
theo mốc nguồn. Thiếu ID, chất lượng nguồn gián đoạn hoặc cạnh mới quá tuổi
chặn quyết định tiếp theo. Chỉ tiêu chấm dùng hạn 1,8 giây sau cạnh xuống
PS1 nguồn, theo giả định của thiết kế, và tính trên mọi bản ghi.

[Giao thức ASRH](../mujoco/experiments/asrh_edge_history_protocol.json) · [Thiết kế và tiêu chí đạt](../mujoco/experiments/asrh_edge_history_design.json) · [Commit khóa trước chạy](https://github.com/Namct123/network-aware-production-twin/commit/efc8d2a107d495041c36a8ced344a43b02866c7a)

## Kết quả trên tập mô phỏng mới

Mỗi điều kiện trong lưới 2 tốc độ × 2 hệ số × 2 vị trí × 3 tình trạng
tạo một bản ghi ảo. Có **24 bản ghi mới** cùng **36 bản ghi lịch sử**.
Mỗi tập có 12 lịch trên mỗi bản ghi, tổng cộng **720 nhóm ghép ba chính sách**
hay **2.160 lượt chính sách**. Các lượt dùng lại bản ghi là phép so sánh
ghép cặp. Không ước lượng bất định như thể chúng độc lập.

| Lịch trên tập mới | Đúng trước hạn, nhận trực tiếp / đệm / lịch sử cạnh | Đủ ETA, lịch sử cạnh | Báo nhầm | Cảnh báo ca lỗi | Từ chối |
| --- | ---: | ---: | ---: | ---: | ---: |
| FIFO 60 ms | 11/24 · 11/24 · 11/24 | 12/24 | 1/8 | 8/16 | 12/24 |
| Đảo thứ tự 90/60 ms | 0/24 · 11/24 · 11/24 | 12/24 | 1/8 | 8/16 | 12/24 |
| Mất mẫu chứa cạnh xuống | 0/24 · 0/24 · 11/24 | 12/24 | 1/8 | 8/16 | 12/24 |
| Cạnh xuống quá tuổi | 0/24 · 0/24 · 0/24 | 0/24 | 0/8 | 0/16 | 24/24 |
| Bắt đầu giữa xung | 0/24 · 0/24 · 0/24 | 0/24 | 0/8 | 0/16 | 24/24 |
| Gói cạnh xuống bị lặp | 0/24 · 11/24 · 11/24 | 12/24 | 1/8 | 8/16 | 12/24 |
| Jitter FIFO, ba seed mới | 0/72 · 0/72 · 12/72 | 12/72 | 0/24 | 8/48 | 60/72 |
| Jitter đảo thứ tự, ba seed mới | 0/72 · 0/72 · 28/72 | 30/72 | 2/24 | 20/48 | 42/72 |

Bốn cột cuối ghi riêng kết quả của lịch sử cạnh. Trong hai lịch jitter
gốc trên kho lịch sử, lịch sử cạnh có ETA ở **36/108** lượt FIFO và
**39/108** lượt đảo thứ tự. Số kết luận đúng trước hạn tương ứng **27/108**
và **28/108**. [Biên nhận có đầy đủ chỉ số của cả ba cách](edge_history_receipt.json)

Khi mất mẫu cạnh xuống trong FIFO 60 ms, bản sao đầu tiên có thể đến sau
cạnh gốc 80 ms. Thời điểm của 9 cảnh báo ghép được, gồm 8 cảnh báo lỗi và
1 báo nhầm, bằng thời điểm cảnh báo của chính ứng viên trong FIFO không
mất gói. Ở lịch đảo thứ tự chỉ có gói đủ mới, trung vị từ mẫu quyết định
đến lúc cảnh báo là 60 ms với lịch sử cạnh và 90 ms với bộ đệm, trên 9
cảnh báo mỗi cách. Lịch sử cạnh có thể xác nhận vắng cạnh theo mốc nguồn
muộn hơn thay vì chờ tất cả mẫu trước đó.

Trên 24 bản ghi mới theo FIFO có 3.948 gói và 52 cạnh nguồn. Phần lịch sử
ghi 6.466 bản sao cạnh, thêm 487.085 byte trên 2.821.654 byte JSON gốc
(**17,3%**, khoảng 123 byte/gói). Đây là byte tải nội dung JSON UTF-8
không khoảng trắng, trước mất hoặc lặp gói; lịch giao không đổi theo kích
thước. Chưa mô phỏng tiêu đề truyền tải, tuần tự hóa, hàng đợi hoặc đồng
hồ lệch. [Trace và chi phí từng lượt](edge_history_trace.jsonl)

**Quyết định theo giao thức: tiếp tục thăm dò.** Cải thiện 45,8 điểm phần
trăm so với từng đối chứng trong lịch mất mẫu, vượt mức 15 điểm đã khóa.
Không thêm ca báo nhầm nào so với FIFO ghép bản ghi; ca báo nhầm sẵn có vẫn
xảy ra. Ứng viên từ chối **120/120** lượt quá tuổi hoặc bắt đầu giữa xung
trên hai tập. Phép thử đã dừng ở giao thức này. Chưa có tập kín cho vòng
xác nhận, và mọi kết quả áp dụng cho mô phỏng với đồng hồ chung.

## Tái lập, kiểm thử và Docker

Chạy từ ASRH Core `f0f9aa99976c4f84319aca3b83795b437f00badf`, WSL Ubuntu
24.04, Python 3.12.3, NumPy 2.5.4, MuJoCo 3.16.0.

```bash
p=../network-aware-production-twin-asrh
archive=../plc/output/docker/network_clock_20261106_final
out="$p/output/asrh-edge-new"
mkdir -p "$out"
python "$p/scripts/pack_asrh_edge_history.py" "$archive" "$out/request.json"
python -m asrh freeze "$out/ledger" "$p/mujoco/experiments/asrh_edge_history_protocol.json" \
  "$p/mujoco/asrh_edge_history_worker.py" "$out/request.json"
python -m asrh run "$out/ledger" > "$out/result.json"
python -m asrh status "$out/ledger"
```

Hai ledger ASRH riêng chạy cùng mã và đầu vào đã khóa, cùng SHA-256
`d62605840cbcc4be2c716c460f43523b53f649d16f3be74ec30144ba5f3a2d69`.
Biên nhận công khai chứa hash theo bản ghi, bảng tổng hợp và đầu sổ.
Kho dữ liệu đầu vào được giữ cục bộ.

Bộ kiểm thử WSL đạt 188/188. Docker `candidate-20261202-edge-history`
đạt 3/3 bài kiểm tra mới sau khi bỏ phụ thuộc test vào helper ngoài ảnh.
Chạy lại worker trong container tắt mạng từ byte đầu vào đóng băng cho
kết quả khớp ASRH. Image ID
`sha256:ff6aa60ee2de68628fcfc695ef0e45ea24850e9e8292a76592afc52c56bfc313`.
Các tệp thăm dò được gắn chỉ đọc khi kiểm tra candidate, và candidate
đang chờ nghiệm thu.
