# Digital Twin dự báo cho giám sát sản xuất

Dự án dùng bản sao số để dự báo **khi nào một công đoạn phải hoàn tất**.
Bộ giám sát từ xa đối chiếu dự báo với tín hiệu nhận được và kiểm tra tuổi,
chất lượng, lịch sử của tín hiệu trước khi kết luận. PLC có thể tự điều khiển
và báo quá thời gian tại chỗ. Phần đã làm tập trung vào **giám sát theo sự kiện
trên mô phỏng**, trong khi tự tái cấu hình PLC là mục tiêu dài hạn.

## Đã làm được gì?

- Dựng bệ thử MuJoCo có băng tải, cảm biến và cơ cấu gắp, đẩy. Tách thông số
  mô hình ra cấu hình để cập nhật khi có số đo. Bài báo kiểm tra riêng
  hai công đoạn là vận chuyển qua cảm biến quang và duỗi xi lanh A1.
- Viết một lõi dùng chung để phân biệt **tiến độ lệch dự báo** với **thiếu
  bằng chứng để đánh giá**. So sánh dự báo theo công thức, bù hằng số và
  học phần dư bằng Ridge.
- Lưu mã thí nghiệm, kết quả phát lại, quy trình tái lập và bản thảo song ngữ
  theo mẫu Springer LNCS.

## Kết quả trên mô phỏng

| Phép thử | Kết quả |
| --- | --- |
| Băng tải, dữ liệu trễ 80 ms | Dùng thời điểm lấy mẫu giảm báo nhầm từ **5 xuống 2** trên cùng **6 ca bình thường đủ dữ liệu**. Sáu ca khác thiếu xung đầy đủ. Hai báo nhầm vẫn xảy ra khi truyền tức thời. |
| Dự báo bằng Ridge | Sai số trung bình giảm từ **18,1 xuống 15,4 ms** trên 9 ca bình thường. So với bù hằng số, Ridge cảnh báo muộn **20–40 ms trong 16/18 ca lỗi**, hòa ở 2 ca, và dự báo kém hơn khi điều kiện thay đổi. |
| Xi lanh A1 | Thời hạn theo tốc độ đặt báo sớm **60–260 ms** so với thời hạn cố định trong 8 ca lỗi ảo khi nhận tức thời. Cả hai cách không báo nhầm trong 4 ca bình thường. |
| Độ trễ biến thiên và đảo thứ tự | **432 lượt phát lại từ 36 bản ghi**. Với ngưỡng tuổi 100 ms, không lượt nào có dự báo dùng được trong các lịch giao gói đã thử. Khi gói đến đảo thứ tự, tắt ngưỡng tuổi vẫn không khôi phục được dự báo. |

## Những giới hạn hiện tại

- Mất tín hiệu cảm biến và băng tải đứng có thể tạo bản ghi giống nhau.
  Cần thêm tín hiệu độc lập để xác định nguyên nhân. Khi dữ liệu quá cũ hoặc
  mất lịch sử, bộ giám sát có thể phải từ chối kết luận.
- Các lượt phát lại dùng lại cùng bản ghi và lịch truyền tổng hợp. Kết quả
  chưa cho biết tỷ lệ báo nhầm ngoài hiện trường. Lợi ích ở xi lanh A1 phụ
  thuộc vào tốc độ đặt có sẵn trong bệ thử ảo.
- Chưa đo trên dây chuyền thật, chưa so trực tiếp với PLC triển khai logic
  tương đương và chưa chứng minh tự phục hồi hay tự tái cấu hình PLC.
  CAD V5 và mô hình MuJoCo chức năng còn khác hình học.

## Tài liệu và mã nguồn

### Bản thử Ladder S7-1200

- [Dự án TIA Portal V21 (.zap21)](plc/Factory_Ladder_S71200/Factory_Ladder_S71200.zap21) và [nguồn Ladder để xem diff](plc/Factory_Ladder_S71200/CodexSources/Factory_Ladder.s7dcl).
- [Cầu nối OPC UA ↔ ROS 2 và hợp đồng tín hiệu](bridge/s71200_opcua_ros/README.md).

Bản này đã biên dịch trong TIA Portal V21 với 0 lỗi, 0 cảnh báo. Chưa kiểm chứng chu trình PLC ↔ OPC UA ↔ ROS 2 ↔ MuJoCo hoặc phần cứng S7-1200. Các node ID OPC UA và tọa độ hiệu chuẩn còn để trống; xem hướng dẫn trước khi chạy. Đây là bản **candidate**, chưa được người dùng nghiệm thu hoặc đưa vào bản Docker đã chấp nhận.

- [Bài báo tiếng Việt](reports/dt_cppps_manuscript_virtual_vi.pdf) ·
  [Bài báo tiếng Anh](reports/dt_cppps_manuscript_virtual.pdf) ·
  [Nguồn LaTeX và hồ sơ bằng chứng](paper/README.md)
- [Bản bàn giao dự án](docs/TOM_TAT_DU_AN.md) ·
  [Hướng dẫn chạy mô phỏng và Docker](docs/chay_goi_giam_sat.md) ·
  [Nhật ký công việc](docs/nhat_ky_cong_viec.md)
- [Lõi đối chiếu sự kiện](mujoco/event_window.py) ·
  [Bộ giám sát băng tải](mujoco/eta_monitor.py) ·
  [Kết quả độ trễ biến thiên](paper/evidence/network_jitter_replay.json)
- [Lịch sử bản Docker và trạng thái nghiệm thu](docker/RELEASES.md) ·
  [Quy tắc đóng góp](CONTRIBUTING.md)
