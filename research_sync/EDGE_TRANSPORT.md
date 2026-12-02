# Lịch sử cạnh dưới tải mạng và sai lệch đồng hồ

Ngày 02/12/2026, giờ Việt Nam. Ứng viên cố định ở `66904bd`, giao thức vòng
trước ở `efc8d2a`. Giữ nguyên lịch sử tối đa 4 cạnh, cổng tuổi 100 ms cho
gói và cạnh, mô hình ETA, và hạn chấm 1,8 giây sau cạnh xuống PS1.
[Giao thức đã khóa trước chạy](https://github.com/Namct123/network-aware-production-twin/commit/4b7755d0daac3decdd2fb683a024caa271b65ead)

## Kết luận

**Tiếp tục thăm dò với cấu hình hiện tại theo tiêu chí chính.** Trong lịch
bỏ đúng mẫu cạnh xuống PS1, dưới tải nền giả lập 128,4 kbit/s và FIFO
3.500 byte, ứng viên cải thiện ở hai tốc độ đã thử là **512 kbit/s và
2 Mbit/s**, với đồng hồ chung và cả hai cấu hình sai số hiệu chỉnh tĩnh
**+12 ms hoặc −12 ms** đi kèm lệch tốc độ tương đối **±120 ppm**. Ở hai
tốc độ này, ứng viên đạt 20/24 kết luận đúng trước hạn, so với 0/24 ở mỗi
đối chứng, và bộ kiểm toán không thấy mẫu hoặc cạnh quá tuổi thật đi qua
cổng tuổi theo định nghĩa bên dưới. Khi không bỏ cạnh và hàng đợi không
mất gói, cả bốn cách đều đạt 20/24.

Tại **384 kbit/s**, đồng hồ chung vẫn cho lợi ích trong lịch mất cạnh
(13/24 so với 0/24). Cả hai điểm lệch đồng hồ ở mức này đều không đạt;
một điểm cho lọt dữ liệu quá tuổi thật, điểm kia từ chối quá nhiều dữ
liệu còn mới. Đây là các điểm thiết kế rời rạc. Chưa xác định được biên
liên tục theo tốc độ, tải nền hoặc sai số, và chưa có số đo mạng thực.

## Đối chiếu vòng trước

Kiểm tra SHA-256 của trace công khai rồi tính lại từ từng dòng cho kết
quả mất mẫu cạnh xuống là 11/24 so với 0/24 ở mỗi đối chứng, 1/8 báo nhầm
và thêm 487.085 trên 2.821.654 byte JSON trong FIFO (17,3%). Bộ đầu vào
đã khóa và sổ ASRH của vòng trước còn trong kho cục bộ. Trace công khai
chứa kết quả từng lượt và hash; dữ liệu quang gốc 36 bản ghi và đầu vào
đóng băng chưa được đưa lên GitHub. [Trace và biên nhận cũ](EDGE_HISTORY.md)

Đã chạy lại byte đầu vào khóa vòng trước trong Docker tắt mạng. Nội
dung khớp sổ cũ, SHA-256 canonical
`d62605840cbcc4be2c716c460f43523b53f649d16f3be74ec30144ba5f3a2d69`.

## Cách tách tác động

- Tạo 12 bản ghi MuJoCo mới theo lưới 2 tốc độ × 2 hệ số × 1 vị trí ×
  3 tình trạng. Tách các cấu hình nguồn này khỏi lưới vòng trước. Có 540
  nhóm ghép bốn cách, tổng cộng 2.160 lượt chính sách. Mỗi điểm FIFO có
  24 lượt từ 12 bản ghi và 2 seed, và mỗi điểm lịch cố định có 12 lượt.
  Số lượt phát lại được báo cùng số bản ghi; chưa tính khoảng bất định
  với giả định các lượt là độc lập.
- So nhận trực tiếp, bộ đệm phía nhận, nhận trực tiếp có đệm byte và
  lịch sử cạnh. Serializer JSON UTF-8 gọn đo byte từng gói. Đệm byte có
  cùng kích thước từng gói với lịch sử cạnh và cùng trace truyền trong
  cả 540 nhóm. Byte tải ứng dụng được báo trước khi bỏ gói; byte thực truyền
  cộng 42 byte overhead giả định cho mỗi gói được gửi.
- FIFO một đường truyền dùng đủ thời gian tuần tự hóa theo byte, chiếm
  chỗ kể cả gói đang truyền, và bỏ gói mới nếu vượt dung lượng. Nền 600
  byte tải mỗi 40 ms, cộng overhead, cùng pha theo seed ở mọi cách. Gói
  nền xếp trước khi trùng thời điểm. Trễ lan truyền 30 ms. Lịch này giữ
  thứ tự; lịch cố định đảo gói bằng trễ 90/60 ms xen kẽ. Mất cạnh chủ
  đích xảy ra trước FIFO và độc lập với số bị bỏ do đầy.
- Đồng hồ nguồn và nhận có drift riêng. Hiệu chỉnh offset một lần ở đầu
  phiên, đưa hai dấu thời gian về mốc phiên nguồn. Bộ nhận chạy mã cũ
  trên các dấu đã quy đổi; đồng hồ chấm dùng riêng để đo tuổi thật và
  hạn quyết định. Trace kiểm tra quyết định xảy ra ở hoặc sau lúc bằng
  chứng tới. Thời gian xử lý CPU ngoài chờ bộ đệm được giả định bằng
  không; không thử biến thể biên bất định.

Trong biên nhận, gói “được nhận” ở chỉ tiêu tuổi nghĩa là **qua cổng tuổi**
khi được đưa tới bộ nhận; phép đếm này bảo thủ và có thể gồm gói không
được dùng sau các kiểm tra khác. Cạnh được tính khi cursor đã tiến qua
ID cạnh; cạnh mới bị từ chối do tuổi được đếm riêng. Độ trễ cảnh báo
tính từ mốc nguồn kích hoạt quyết định đến thời điểm xử lý theo đồng hồ
chấm. Hai nhãn lỗi được chấm chung theo phát hiện lệch tiến độ.
[Thiết kế và ngưỡng](../mujoco/experiments/asrh_edge_transport_design.json)

## Kết quả ghép cặp

Lịch có mất mẫu cạnh xuống. Các cột sau điểm thử báo riêng cho ứng viên.

| Điểm thử | Đúng trước hạn: trực tiếp / đệm / đệm byte / lịch sử | Đủ ETA | Báo nhầm | Ca lỗi phát hiện | Từ chối | Trễ cảnh báo trung vị |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Cố định FIFO 60 ms, từng đồng hồ | 0 · 0 · 0 · 10 trên 12 | 12/12 | 2/4 | 8/8 | 0/12 | 60,0 ms |
| 2 Mbit/s, từng đồng hồ | 0 · 0 · 0 · 20 trên 24 | 24/24 | 4/8 | 16/16 | 0/24 | 33,6 ms |
| 512 kbit/s, từng đồng hồ | 0 · 0 · 0 · 20 trên 24 | 24/24 | 4/8 | 16/16 | 0/24 | 46,1 ms |
| 384 kbit/s, đồng hồ chung | 0 · 0 · 0 · 13 trên 24 | 15/24 | 2/8 | 10/16 | 9/24 | 88,2 ms |
| 384 kbit/s, ước lượng tuổi thấp | 0 · 0 · 0 · 20 trên 24 | 24/24 | 4/8 | 16/16 | 0/24 | 88,2 ms |
| 384 kbit/s, ước lượng tuổi cao | 0 · 0 · 0 · 0 trên 24 | 0/24 | 0/8 | 0/16 | 24/24 | — |

Ở điểm chính, mức tăng 83,3 điểm phần trăm vượt ngưỡng 15 điểm. Hai bản
ghi bình thường trong bốn bản ghi báo nhầm, lặp lại ở mỗi seed. Bốn ca
báo nhầm cũng xuất hiện trong lịch không mất cạnh. Với mẫu nhỏ, kết quả
chỉ mô tả số đếm trong mô phỏng.

### Chi phí và lỗi tuổi

Trong mỗi điểm xếp hàng và mỗi mô hình đồng hồ, có 3.924 gói nguồn.
Đệm byte và lịch sử cạnh đều là 3.306.822 byte tải ứng dụng, tăng 17,9%
so với 2.804.294 byte gốc trên tập mới. Ở 512 kbit/s và có bỏ cạnh, hai
cách gói lớn truyền 3.450.234 byte trên dây so với 2.950.934 byte gốc,
và cả hai kích thước đều có 0 gói mất do FIFO. Không bỏ cạnh ở mức này,
trung vị trễ cảnh báo của hai cách gói gốc là 42,8 ms, của hai cách gói
lớn là 46,1 ms. Đây là phần chênh do kích thước trong mô hình này.

Ở 384 kbit/s và có bỏ cạnh, FIFO làm mất 270/3.924 gói gốc và
594/3.924 gói lớn, ngoài 24 gói bỏ có chủ đích. Gói lớn truyền
2.918.765 byte so với 2.746.589 byte gốc. Vì đối chứng đệm byte thấy
cùng mất gói mà vẫn 0/24 kết luận đúng, lợi ích của ứng viên tại điểm
đồng hồ chung đi cùng thông tin cạnh được khôi phục.

| Đồng hồ ở 384 kbit/s, có mất cạnh | Gói quá tuổi qua cổng | Cạnh quá tuổi được nhận | Gói còn mới bị chặn | Cạnh còn mới bị chặn | Chu kỳ có vi phạm / đúng trong số đó |
| --- | ---: | ---: | ---: | ---: | ---: |
| Chung | 0/3.306 | 0 | 0/3.306 | 0 | 0/24 · 0 |
| Ước lượng tuổi thấp | 19/3.306 | 10/64 cạnh kiểm toán | 0/3.306 | 0 | 13/24 · 10 |
| Ước lượng tuổi cao | 0/3.306 | 0 | 1.504/3.306 | 9/39 cạnh kiểm toán | 0/24 · 0 |

So ghép với đồng hồ chung, tuổi ước lượng thấp làm tăng 7 kết luận đúng
nhưng vi phạm tuổi thật; tuổi ước lượng cao làm mất 13 kết luận đúng.
Hai dấu sai số giữ nguyên trace vật lý, nên khác biệt ở đây đến từ
ước lượng tuổi và xử lý sau cổng. Ví dụ seed 173 ở 384 kbit/s, gói 149
có tuổi thật 102,38 ms và tuổi ước lượng 90,01 ms nên qua cổng. Với
dấu ngược, gói 9 có tuổi thật 89,50 ms nhưng ước lượng 101,53 ms nên
bị chặn. Cạnh ID 2 cũng bị chặn ở tuổi thật 93,87 ms và ước lượng
105,99 ms. Trong lịch đảo gói 90/60 ms cố định, dấu làm tăng tuổi
chặn 984 gói còn mới của ứng viên nhưng vẫn giữ 10/12 kết luận đúng
nhờ lịch sử trong các gói đủ tuổi còn lại.

[Bảng đủ bốn chính sách và hash](edge_transport_receipt.json) · [Trace JSON nén](edge_transport_trace.json.gz)

## Tái lập

Chạy từ ASRH Core `f0f9aa99976c4f84319aca3b83795b437f00badf` với môi
trường WSL đã ghi trong giao thức. Từ checkout đầy đủ lịch sử Git, lệnh
đóng gói lấy byte ứng viên từ đúng commit đã khóa. Worker tạo lại bản
ghi mới từ lưới đã khóa, không cần kho bản ghi cũ để chạy vòng này.

```bash
p=../network-aware-production-twin-asrh
out="$p/output/asrh-edge-transport-reproduction"
mkdir -p "$out"
python "$p/scripts/pack_asrh_edge_transport.py" "$out/request.json"
python -m asrh freeze "$out/ledger" "$p/mujoco/experiments/asrh_edge_transport_protocol.json" \
  "$p/mujoco/asrh_edge_transport_worker.py" "$out/request.json"
python -m asrh run "$out/ledger" > "$out/result.json"
python -m asrh status "$out/ledger"
```

Hai ledger thành công và có cùng SHA-256 kết quả canonical
`d12215530713d83abc78a7ffb3d11f512e459150d38bf5fa56f8d7fa41b2003e`.
Gói trace nén lưu kết quả từng lượt và timeline đầy đủ của bản ghi đầu
tiên tại mọi cấu hình. Cột timeline truyền theo thứ tự là loại gói
(1 quan sát, 0 nền), số thứ tự, byte ứng dụng, byte trên dây, gửi,
vào hàng đợi, bắt đầu truyền, kết thúc truyền, nhận và trạng thái.
Cột xử lý là số thứ tự, nhận, xử lý theo đồng hồ chấm, xử lý theo
đồng hồ quy đổi, dấu nguồn gốc, tuổi thật, tuổi ước lượng và kết quả
cổng tuổi. Cột cạnh là ID cạnh, số gói, lúc xử lý, tuổi thật, tuổi
ước lượng và có được nhận. Thời gian ghi bằng giây. Mục trống là bước
không xảy ra, chẳng hạn gói bị bỏ hoặc lịch cố định không có FIFO.
Mỗi lượt khác có hash timeline để tái hiện bằng cùng đầu vào.

Kiểm thử tính tay đường truyền, tràn FIFO và hai đồng hồ đạt 3/3.
Kiểm thử WSL đạt 191/191. Docker `candidate-20261202-edge-transport`
phát lại từ byte khóa với mạng tắt và cho cùng nội dung kết quả ASRH.
Ảnh có ID `sha256:96e4efc0f69a801ca93501f5d682023087d2cd63725709636862a368b18fcd62`
và đang chờ nghiệm thu. [Kế hoạch xác nhận với tập kín mới](EDGE_TRANSPORT_CONFIRMATION_PLAN.md)
chờ người dùng duyệt.
