# Kiểm tra bộ đệm trên bản ghi băng tải

Ngày 02/12/2026, giờ Việt Nam. Nguồn lịch sử ở commit
`df58a9f657dd1ae30fbf193a2f8018b865fc8e65`. Giao thức và lịch đối chứng được
khóa tại `cbc2314d7d41f50272b41b0f78c864521c020aec`.
[Giao thức](../mujoco/experiments/asrh_conveyor_protocol.json) · [Thiết kế](../mujoco/experiments/asrh_conveyor_design.json)

## Tái tính 432 lượt lịch sử

Đối chiếu 72 SHA-256 của tệp quan sát và lệnh với manifest kho bản ghi và
biên nhận chạy. Tái tính từng lượt bằng lịch `study_network_jitter.schedule`
và ba seed 11, 23, 47. Cả 432 lượt khớp biên nhận về ETA dùng được, cảnh báo,
số mẫu quá tuổi, số mẫu đến sau gói có số thứ tự lớn hơn và tổng số mẫu.

| Lịch | Cổng 100 ms | Đủ điều kiện / lượt | Cảnh báo bình thường / lượt | Cảnh báo lỗi / lượt |
| --- | --- | ---: | ---: | ---: |
| FIFO | Bật | 0/108 | 0/36 | 0/72 |
| Đảo thứ tự | Bật | 0/108 | 0/36 | 0/72 |
| FIFO | Tắt trong đối chiếu lịch sử | 54/108 | 6/36 | 36/72 |
| Đảo thứ tự | Tắt trong đối chiếu lịch sử | 0/108 | 0/36 | 0/72 |

Với FIFO và cổng bật, trace ghi 2.964 mẫu bị coi là quá tuổi. Với FIFO và
cổng tắt, 18/36 bản ghi bắt đầu khi PS1 đã cao, nên không quan sát được
cạnh lên của xung ban đầu. 18 bản ghi còn lại đủ điều kiện ở cả ba seed.
Với lịch đảo thứ tự, bộ nhận ghi 7.596 bước không liên tiếp ở cả hai thiết
lập cổng. `PulseObserver.observe` yêu cầu số thứ tự kế tiếp, thời điểm nguồn
tăng và tín hiệu hợp lệ để hình thành hai cạnh PS1. Bỏ chặn tuổi vẫn để
điều kiện liên tục hoạt động. Trace cũng ghi 2.232 mẫu quá tuổi ở lịch
đảo thứ tự có bật cổng. [Mã kiểm tra cạnh](../mujoco/pulse_observer.py) · [Trace theo lượt](conveyor_trace.jsonl)

## So sánh ghép cặp với ngưỡng 100 ms

So sánh trên cùng bản ghi, lịch giao và bộ giám sát bù hằng. Bộ đệm chuyển
tiếp theo số thứ tự và kiểm tra tuổi tại lúc xử lý, kể cả thời gian chờ.
Lượt đủ điều kiện có ít nhất một mẫu ETA dùng được. Một lượt thiếu bằng
chứng khi không có cảnh báo ETA hoặc cạnh lên cảm biến đích đã được xác
nhận trong khi ETA dùng được.

| Lịch | ETA dùng được, đối chứng → đệm | Báo nhầm, đối chứng → đệm | Đoạn lỗi được cảnh báo, đối chứng → đệm | Thiếu bằng chứng, đối chứng → đệm |
| --- | ---: | ---: | ---: | ---: |
| Jitter FIFO gốc | 0/108 → 0/108 | 0/36 → 0/36 | 0/72 → 0/72 | 108/108 → 108/108 |
| Jitter đảo thứ tự gốc | 0/108 → 0/108 | 0/36 → 0/36 | 0/72 → 0/72 | 108/108 → 108/108 |
| FIFO trễ 60 ms | 18/36 → 18/36 | 2/12 → 2/12 | 12/24 → 12/24 | 18/36 → 18/36 |
| Đảo thứ tự với gói đủ mới, trễ 90/60 ms | 0/36 → 18/36 | 0/12 → 2/12 | 0/24 → 12/24 | 36/36 → 18/36 |
| Mất gói tại cạnh xuống PS1 | 0/36 → 0/36 | 0/12 → 0/12 | 0/24 → 0/24 | 36/36 → 36/36 |
| Gói tại cạnh xuống PS1 đến sau 120 ms | 0/36 → 0/36 | 0/12 → 0/12 | 0/24 → 0/24 | 36/36 → 36/36 |

Có 36 bản ghi ảo và 360 cặp chính sách, tương ứng 720 lượt gồm 432 lượt
lịch gốc giữ ngưỡng và 288 lượt kiểm tra bổ sung. Trace ghi thêm 216 lượt
lịch sử tắt cổng. Với hai lịch gốc, số bản ghi từng có ETA dùng được là
0/36 cho mỗi cách. Các mẫu gây dừng bộ đệm đứng trước cạnh xuống PS1 trong
216/216 cặp. FIFO chặn do quá tuổi ở 108/108 lượt. Đảo thứ tự chặn do hết
hạn chờ ở 72/108 lượt và do quá tuổi ở 36/108 lượt.

Hai cách cùng cảnh báo trên 14 cặp FIFO trễ 60 ms, chênh lệch thời điểm
quyết định bằng 0 ms. Lịch đảo thứ tự chỉ có gói đủ mới cho 14 cảnh báo
có đệm và không có cặp cùng cảnh báo để tính chênh lệch trực tiếp. So trên
cùng bản ghi với mốc FIFO 60 ms riêng, các quyết định đó muộn thêm khoảng
10 ms trong 7 lượt và 30 ms trong 7 lượt. Phần chờ trong bộ đệm sau khi
nhận gói quyết định là 0 ms trong 7 lượt và khoảng 10 ms trong 7 lượt.

Kết quả âm của lịch gốc đáp ứng tiêu chí dừng. Phép thử dùng lại bản ghi
MuJoCo với đồng hồ chung và lịch truyền tổng hợp. Số lượt lặp theo seed
không phải số bản ghi độc lập. Hai loại lỗi có thể có quan sát giống nhau.
Kết quả giữ ở giai đoạn thăm dò. Một phép xác nhận cần bản ghi mới và giao
thức khóa trước. Bộ đệm hiện nằm trong worker phát lại, chưa đưa vào đường
nhận dữ liệu vận hành.

## Chạy lại và xác minh

Chạy từ ASRH Core `f0f9aa99976c4f84319aca3b83795b437f00badf`, Python 3.12
và NumPy 2.5.4. Đặt `archive` tới thư mục chứa manifest và các thư mục
`condition_*` của phép thử đồng hồ. Lệnh đóng gói kiểm tra hash và chỉ đưa
hai kênh quang, thời gian và lệnh tiến vào đầu vào worker.

```bash
p=../network-aware-production-twin-asrh
archive=../plc/output/docker/network_clock_20261106_final
out="$p/output/asrh-replay-new"
mkdir -p "$out"
python "$p/scripts/pack_asrh_conveyor_jitter.py" "$archive" "$out/request.json"
python -m asrh freeze "$out/ledger" "$p/mujoco/experiments/asrh_conveyor_protocol.json" \
  "$p/mujoco/asrh_conveyor_jitter_worker.py" "$out/request.json"
python -m asrh run "$out/ledger" > "$out/results.json"
python -m asrh status "$out/ledger"
```

Hai sổ độc lập về thực thi, cùng mã và đầu vào, cho SHA-256 kết quả
`8077ef0b5e76dac16a6bb1674df5c907a328553987065787894a194ead3c6acf`.
[Biên nhận ASRH](conveyor_receipt.json) và [trace đã xuất](conveyor_trace.jsonl)
ghi hash và từng lượt. Trace chỉ chứa chỉ số, trạng thái và mốc sự kiện,
còn bản ghi quan sát gốc nằm trong kho lưu nghiên cứu.

`python -m unittest discover -s mujoco` trong WSL đạt 185/185. Docker
`candidate-20261202-asrh-replay` chạy 28/28 kiểm tra lõi khi tắt mạng.
Cùng đầu vào canonical trích từ sổ ASRH, worker chạy trong candidate cho
cùng nội dung kết quả. Image ID
`sha256:f5b38022a25e39be799bf1414653a52abcf91d969a8454d446fbb59071a5ed9a`
đang chờ người dùng nghiệm thu.
