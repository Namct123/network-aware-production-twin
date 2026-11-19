# Tóm tắt dự án

Mục tiêu dài hạn là dùng bản sao số dự báo để hỗ trợ dây chuyền khi cảm biến
mất tín hiệu hoặc mạng suy giảm. Phần đã hoàn thành là bộ **giám sát theo sự
kiện trên mô phỏng**, có thể phân biệt tiến độ lệch dự báo với dữ liệu thiếu
căn cứ. Xem ngay [kiến trúc, số liệu và các giới hạn chính](../README.md).

## Điểm vào cho thành viên

| Phần | Nơi xem |
| --- | --- |
| Lõi so sánh và bộ nối băng tải | [event_window.py](../mujoco/event_window.py), [eta_monitor.py](../mujoco/eta_monitor.py) |
| Mô hình và thông số có thể chỉnh | [MuJoCo](../mujoco), [cấu hình](../mujoco/configs), [CAD tham chiếu](../cad_reference) |
| Phần cứng dự kiến và tín hiệu | PLC Siemens S7-1200 CPU 1214C DC/DC/DC. Trong mã, `ps1` và `ps2` ánh xạ dự kiến tới PS2/PS3; `transfer_present` tới PS1 trên xi lanh đẩy. Cần xác nhận khi đọc trên máy thật. |
| Kiểm tra và tái lập | [Hướng dẫn chạy](chay_goi_giam_sat.md), [nhật ký Docker](../docker/RELEASES.md), [hồ sơ bài báo](../paper/evidence) |
| Bản thảo | [Tiếng Việt](../reports/dt_cppps_manuscript_virtual_vi.pdf), [tiếng Anh](../reports/dt_cppps_manuscript_virtual.pdf) |

## Việc cần xác nhận trên máy thật

1. Kiểm tra ánh xạ PLC, dấu thời gian nguồn và dữ liệu tốc độ thực sự có thể lấy.
2. Đo các chu kỳ chạy bình thường, đo tuổi dữ liệu qua mạng và ghi các lần
   mất tín hiệu hoặc chuyển động bất thường có xác nhận riêng.
3. So sánh cùng điều kiện với timeout PLC tại chỗ. Báo cáo thời điểm cảnh báo,
   cảnh báo nhầm và tỷ lệ chu kỳ có đủ bằng chứng. Chỉ đánh giá phục hồi hay
   tự tái cấu hình sau khi có kết quả giám sát và giới hạn vận hành rõ ràng.

Bản Docker đã nghiệm thu là `accepted-20261103-software-v2`. Các bản thử nghiệm
chờ người dùng xác nhận theo [quy tắc dự án](../AGENTS.md).
