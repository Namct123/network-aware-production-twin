# Báo cáo tiếp quản ngày 02/12/2026

## Bổ sung bằng chứng ATMAE

Cập nhật lúc 12:41 giờ Việt Nam. Đã khóa
[giao thức](atmae_evidence_protocol.json) ở `4cc43c9`. Lượt đầu thiếu mốc
PS1 được lưu; [quy tắc mẫu số](atmae_evidence_amendment.md) được khóa ở
`541d8a3` trước khi chạy lại. Hai lượt sau khớp SHA-256 và được kiểm tra
từ sổ ASRH. Kiểm toán tách bảo đảm bao phủ biên, số đếm báo nhầm sau lọc,
và mẫu số quyết định so với chấp hành trong MQTT.

Bản duyệt 15 trang dùng mẫu Springer của hội nghị. PDF, LaTeX, kết quả
chi tiết và log nguồn được giữ cục bộ. Chờ tác giả kiểm tra provenance
còn thiếu của bảng lịch sử và duyệt bản thảo trước khi nộp.

## Tải mạng và sai lệch đồng hồ

Cập nhật lúc 08:56 giờ Việt Nam. Giao thức khóa tại
`4b7755d0daac3decdd2fb683a024caa271b65ead`, ứng viên giữ nguyên từ `66904bd`.
Đã đối chiếu lại trace vòng trước và chạy lại đầu vào khóa trong Docker
tắt mạng, cho cùng nội dung.

**Quyết định theo tiêu chí chính: tiếp tục thăm dò với cấu hình hiện tại.**
Khi mất mẫu cạnh xuống PS1, ở 512 kbit/s và 2 Mbit/s với tải nền giả lập
128,4 kbit/s, ứng viên có 20/24 kết luận đúng trước hạn và mỗi đối chứng
có 0/24. Kết quả giữ ở đồng hồ chung và hai cấu hình sai số tĩnh ±12 ms,
lệch tốc độ tương đối ±120 ppm. Ở 384 kbit/s, đồng hồ chung có 13/24,
còn hai dấu sai số đều không đạt. Dấu ước lượng thấp để 19 gói quá tuổi
qua cổng và 10 cạnh quá tuổi được nhận; dấu ước lượng cao cho 0/24 kết
luận đúng. Các mức tốc độ/sai số là điểm thử giả lập, chưa có số đo thực
hoặc biên hoạt động liên tục. Có 4/8 lượt bình thường báo nhầm ở mức chính,
lặp lại từ hai bản ghi.

Hai lượt ASRH khớp SHA-256
`d12215530713d83abc78a7ffb3d11f512e459150d38bf5fa56f8d7fa41b2003e`.
Docker tắt mạng cho cùng nội dung, và kiểm thử WSL đạt 191/191.
[Báo cáo, chỉ tiêu, trace và cách tái lập](EDGE_TRANSPORT.md) · [Biên nhận ASRH](edge_transport_receipt.json)

Dừng vòng này tại [kế hoạch xác nhận tập kín](EDGE_TRANSPORT_CONFIRMATION_PLAN.md).
Người dùng quyết định duyệt kế hoạch, nghiệm thu `candidate-20261202-edge-transport`
và hợp nhất Draft PR.

## Lịch sử cạnh phía phát

Cập nhật lúc 08:36 giờ Việt Nam. Đã kiểm tra lại manifest ở `789d3c4` và
xác nhận số liệu PR #1. Thiết kế, cổng 100 ms và tiêu chí quyết định được
khóa tại `efc8d2a107d495041c36a8ced344a43b02866c7a` trước khi chạy.

**Quyết định: tiếp tục thăm dò.** Khi mất gói cạnh xuống trên 24 bản ghi
ảo mới, lịch sử cạnh có 11/24 kết luận đúng trước hạn, so với 0/24 ở mỗi
đối chứng. Mức tăng là 45,8 điểm phần trăm, đạt tiêu chí 15 điểm. Ứng
viên có 8/16 cảnh báo ca lỗi và 1/8 báo nhầm, cùng ca báo nhầm với FIFO
trên chính bản ghi đó. Hai tập có tổng cộng 120/120 lượt quá tuổi hoặc
bắt đầu giữa xung bị từ chối. Phần lịch sử tăng tải nội dung JSON 17,3%
trong lịch FIFO tập mới; phép thử giữ nguyên lịch giao khi gói lớn hơn.

188 bài kiểm thử WSL và 3 bài thăm dò trong Docker candidate đạt. Hai
ledger ASRH khớp SHA-256, và container tắt mạng cho cùng nội dung từ byte
đầu vào đã khóa. [Báo cáo, bảng nguyên nhân, trace và lệnh chạy](EDGE_HISTORY.md) · [Biên nhận ASRH](edge_history_receipt.json)

Người dùng quyết định hợp nhất PR và nghiệm thu
`candidate-20261202-edge-history`. Trước khi mở vòng xác nhận, cần một cơ chế
giữ tập kín mới và giao thức được duyệt. Nếu thử trên thiết bị, cần đo
chất lượng lấy mẫu, đồng hồ và chi phí truyền thực tế trước khi dùng
bằng chứng trong giám sát vận hành.

## Các mốc trước

Cập nhật lúc 08:20 giờ Việt Nam. Câu hỏi là liệu checkout sạch có tái tạo được
hồ sơ bằng chứng, và liệu bộ đệm nhận gói có giữ đủ bằng chứng cho bộ giám sát băng tải
khi tuổi dữ liệu bị giới hạn ở 100 ms.

Đã đối chiếu `git status`, remote, `origin/main` và mốc `df58a9f657dd1ae30fbf193a2f8018b865fc8e65`.
Đã kiểm tra remote và commit của ASRH Core. Worktree hiện tại bắt đầu từ `origin/main`.
Các thay đổi có sẵn vẫn ở worktree ban đầu.

## Hồ sơ bản thảo

Đã giải thích 38/38 hash. Bốn trường hợp đặc biệt dùng CRLF ở riêng dòng cuối,
và hash của chúng khớp với kho lưu cục bộ cùng biên nhận chạy. Manifest hiện hành
dùng UTF-8 và chuẩn hóa CRLF về LF. Hai lượt tạo mới trên checkout sạch
`62fdc68eb87f7d49a5e55eaca7cf095076113379` sinh cùng SHA-256 và khớp manifest
đã commit. Kiểm tra phát hiện chỉnh sửa nội dung cố ý và trả mã 1. Gói hồ sơ
101 tệp và 3 bài kiểm tra đóng gói Docker đạt. Hai tệp LaTeX trong checkout
sạch đều biên dịch qua hai lượt bằng pdfLaTeX, ra 15 trang tiếng Anh và
16 trang tiếng Việt. [Chi tiết và sổ ASRH](MANIFEST_AUDIT.md)

## Giám sát băng tải

Đã tái tính 432/432 lượt lịch sử từ 36 bản ghi. Khi bật cổng tuổi 100 ms,
cả 216 lượt lịch sử thiếu ETA. Khi tắt cổng trong đối chiếu lịch sử, FIFO
có 54/108 lượt đủ điều kiện, còn đảo thứ tự có 0/108.

Ứng viên bộ đệm giữ ngưỡng 100 ms. Trong từng lịch jitter gốc, cả hai cách
đều có 0/108 cảnh báo và 108/108 lượt thiếu bằng chứng. Trong lịch đảo thứ
tự chỉ dùng gói đủ mới, bộ đệm khôi phục ETA ở 18/36 bản ghi, cảnh báo 12/24
đoạn lỗi và báo nhầm 2/12 đoạn bình thường. Hai lịch làm mất hoặc quá tuổi
gói tại cạnh xuống PS1 dẫn tới thiếu bằng chứng ở cả 36/36 lượt theo mỗi
cách nhận. Hai lượt ASRH độc lập về thực thi cho cùng SHA-256 kết quả.
[Báo cáo, hướng dẫn và trace](CONVEYOR_REPLAY.md)

Bộ kiểm thử WSL đạt 185/185. Candidate Docker đạt 28/28 kiểm tra lõi và
cho cùng nội dung khi chạy lại worker từ đầu vào đã khóa. Cả hai phép
thử là thăm dò trên dữ liệu ảo. Bước xác nhận cần bản ghi mới và giao thức
khóa trước.
