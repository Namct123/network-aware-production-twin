# Trạng thái nghiên cứu ASRH

Cập nhật 02/12/2026 lúc 12:41 (giờ Việt Nam).

| Mốc | Trạng thái |
| --- | --- |
| Tiếp quản và kiểm tra nguồn | `origin/main` trùng mốc `df58a9f657dd1ae30fbf193a2f8018b865fc8e65`. Nhánh làm việc dùng worktree riêng. |
| Hồ sơ bằng chứng bản thảo | Đã giải thích 38/38 hash và kiểm tra mốc mới trên checkout sạch. |
| Giám sát băng tải | Tái tính khớp 432/432 lượt lịch sử. Bộ đệm giữ ngưỡng 100 ms không cải thiện lịch gốc. |
| Kiểm tra điều kiện phục hồi | Khôi phục ETA ở 18/36 bản ghi khi đảo thứ tự chỉ với gói đủ mới. Mất hoặc quá tuổi tại cạnh xuống PS1 làm cả hai cách thiếu bằng chứng ở 36/36 lượt mỗi lịch. |
| Docker | Candidate `candidate-20261202-asrh-replay` đã chạy kiểm tra và phát lại trong môi trường tắt mạng, chờ người dùng nghiệm thu. |
| Lịch sử cạnh phía phát | 08:31 giờ Việt Nam, kiểm tra lại manifest trên checkout sạch và xác nhận các mẫu số của PR #1. Đã khóa [giao thức](../mujoco/experiments/asrh_edge_history_protocol.json) và [thiết kế](../mujoco/experiments/asrh_edge_history_design.json) trước khi chạy. |
| Quyết định về lịch sử cạnh | Tiếp tục thăm dò. Mất mẫu cạnh xuống trên tập mới: 11/24 kết luận đúng trước hạn, so với 0/24 ở mỗi đối chứng. Từ chối 120/120 lượt quá tuổi hoặc bắt đầu giữa xung trên hai tập. |
| Docker lịch sử cạnh | `candidate-20261202-edge-history` đạt 3/3 kiểm tra và phát lại cùng kết quả ASRH khi tắt mạng. Chờ nghiệm thu. |
| Tải mạng và đồng hồ | Giao thức khóa tại `4b7755d`. Mất cạnh ở 512 kbit/s và 2 Mbit/s cho 20/24 kết luận đúng với cả ba đồng hồ; mỗi đối chứng 0/24. Hai điểm lệch đồng hồ tại 384 kbit/s không đạt. |
| Bàn giao vòng tải mạng | Hai ledger có cùng SHA-256, 191/191 kiểm thử WSL đạt, Docker `candidate-20261202-edge-transport` chạy lại khớp và chờ nghiệm thu. Kế hoạch xác nhận tập kín chờ duyệt. |
| Bổ sung bằng chứng ATMAE | Đã khóa giao thức, kiểm toán mẫu số từ log lưu trữ, chạy phép thăm dò cùng tập hiệu chỉnh và tái lập bằng hai ledger. PDF và nguồn bản duyệt được giữ cục bộ. |

ASRH Core được kiểm tra ở commit `f0f9aa99976c4f84319aca3b83795b437f00badf`.
[Kiểm toán manifest và sổ bằng chứng](MANIFEST_AUDIT.md) · [Báo cáo phát lại](CONVEYOR_REPLAY.md) · [Thử lịch sử cạnh](EDGE_HISTORY.md)

[Báo cáo mới nhất](LATEST_REPORT.md) · [Tải mạng và đồng hồ](EDGE_TRANSPORT.md)
