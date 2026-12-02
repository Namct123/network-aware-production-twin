# Báo cáo tiếp quản ngày 02/12/2026

Mốc 08:31 giờ Việt Nam. Đã kiểm tra lại manifest ở `789d3c4` và xác nhận
số liệu PR #1. Đã khóa thiết kế thử lịch sử cạnh PS1/PS2 phía phát với cổng
100 ms, hai đối chứng và tập mô phỏng mới. [Giao thức](../mujoco/experiments/asrh_edge_history_protocol.json) · [Thiết kế](../mujoco/experiments/asrh_edge_history_design.json)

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

## Xem xét trước khi hợp nhất

Đối chiếu cách phân biệt mốc kiểm toán byte mới với biên nhận các lần chạy
cũ. Nếu nghiệm thu candidate Docker, xác nhận đúng tag
`candidate-20261202-asrh-replay` và image ID trong báo cáo phát lại.
Quyết định hợp nhất Draft PR thuộc người dùng.
