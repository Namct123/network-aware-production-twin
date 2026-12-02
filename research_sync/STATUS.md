# Trạng thái nghiên cứu ASRH

Cập nhật 02/12/2026 lúc 08:20 (giờ Việt Nam).

| Mốc | Trạng thái |
| --- | --- |
| Tiếp quản và kiểm tra nguồn | `origin/main` trùng mốc `df58a9f657dd1ae30fbf193a2f8018b865fc8e65`. Nhánh làm việc dùng worktree riêng. |
| Hồ sơ bằng chứng bản thảo | Đã giải thích 38/38 hash và kiểm tra mốc mới trên checkout sạch. |
| Giám sát băng tải | Tái tính khớp 432/432 lượt lịch sử. Bộ đệm giữ ngưỡng 100 ms không cải thiện lịch gốc. |
| Kiểm tra điều kiện phục hồi | Khôi phục ETA ở 18/36 bản ghi khi đảo thứ tự chỉ với gói đủ mới. Mất hoặc quá tuổi tại cạnh xuống PS1 làm cả hai cách thiếu bằng chứng ở 36/36 lượt mỗi lịch. |
| Docker | Candidate `candidate-20261202-asrh-replay` đã chạy kiểm tra và phát lại trong môi trường tắt mạng, chờ người dùng nghiệm thu. |
| Lịch sử cạnh phía phát | 08:31 giờ Việt Nam, kiểm tra lại manifest trên checkout sạch và xác nhận các mẫu số của PR #1. Đã khóa [giao thức](../mujoco/experiments/asrh_edge_history_protocol.json) và [thiết kế](../mujoco/experiments/asrh_edge_history_design.json) trước khi chạy. |

ASRH Core được kiểm tra ở commit `f0f9aa99976c4f84319aca3b83795b437f00badf`.
[Kiểm toán manifest và sổ bằng chứng](MANIFEST_AUDIT.md) · [Báo cáo phát lại](CONVEYOR_REPLAY.md)

[Báo cáo mới nhất](LATEST_REPORT.md)
