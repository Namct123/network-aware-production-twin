# Factory_Ladder cho S7-1200

## Trạng thái đã xác minh

- Dự án TIA cũ `PLC_Real_192_168_0_2_Backup_20261021.ap21` mở được nhưng **không có CPU hoặc block**. Không có Ladder cũ để tái sử dụng.
- [Bản lưu TIA V21](../../plc/Factory_Ladder_S71200/Factory_Ladder_S71200.zap21) có CPU 1214C DC/DC/DC, mã 6ES7 214-1AG40-0XB0, firmware V4.7. Đây là cấu hình thử; phải đối chiếu mã CPU thực trước khi nạp.
- `Factory_Ladder (FB1)` gồm một network SCL xử lý trình tự và tám network LAD cho các ngõ ra. `DB_Factory_Ladder (DB1)` là instance; `Main (OB1)` có network LAD gọi DB đó. TIA V21 biên dịch toàn PLC sau các sửa đổi: **0 lỗi, 0 cảnh báo**.
- Nguồn có thể nhập lại: [Factory_Ladder.s7dcl](../../plc/Factory_Ladder_S71200/CodexSources/Factory_Ladder.s7dcl) và [Main.s7dcl](../../plc/Factory_Ladder_S71200/CodexSources/Main.s7dcl). Biên dịch không phải là thử chạy với mô hình hay PLC thực.

## Trình tự và liên động

`StepNo`: 0 chờ Start; 10 yêu cầu tạo đúng một phôi và chờ `EmitAck`; 15 băng tải đầu qua cảm biến vào; 20 tới trạm đẩy; 30 đẩy A1; 40 thu A1; 50 băng tải dài tới điểm gắp; 60/70 đưa đầu hút đến và hạ; 80 hút, chờ `VacuumOk`; 90 nâng; 100/110 đi đến ô trống và hạ; 120 nhả, chờ chính cảm biến ô đó báo có vật; 130/140 nâng và về; 150 đủ sáu ô; 900 lỗi.

Khi đủ sáu ô, máy ngừng cấp phôi và đợi khay được thay: `TrayReady=TRUE` đồng thời cả sáu cảm biến ô đều FALSE. Sau đó tự chạy lượt sáu phôi tiếp theo nếu `Running` vẫn còn TRUE. Không xóa trạng thái ô bằng Reset PLC. Khi lỗi lúc còn giữ phôi, lệnh hút được duy trì; người vận hành phải xác nhận phục hồi trước khi Reset.

`EmitRequest/EmitAck` là bắt tay mức. FB đợi Ack cũ về FALSE rồi mới phát yêu cầu mới, tránh nhân đôi vật khi chuyển lượt. Mỗi lệnh vị trí tăng `MotionSeq`; chỉ nhận hoàn thành khi `MotionDoneSeq = MotionSeq` và `AxisAtTarget`. Cầu nối không được tự suy diễn hai tín hiệu này từ lệnh đặt. Cảm biến chiếm ô phải là quan sát của mô hình, không suy ra từ `TargetSlot`. Sau khi tắt hút, FB giữ `ReleasePending` cho đến khi cảm biến ô xác nhận; nếu không có xác nhận, Reset cần `ManualRecoveryComplete`.

## Điều kiện còn thiếu để chạy cùng MuJoCo

1. Mô hình hiện tại trong kho chỉ có PS1/PS2 và thử từng phôi; chưa có ROS node xuất đầy đủ 6 cảm biến ô, `VacuumOk`, `EmitAck`, `MotionDoneSeq` và thao tác thay khay. Cần bổ sung các tín hiệu này trong MuJoCo.
2. Cần gán node ID OPC UA thật cho từng biến trong `DB_Factory_Ladder` vào `twin_contract.json`, cấu hình server và xác nhận CPU/firmware/license OPC UA. File JSON hiện để trống node ID để ngăn chạy nhầm.
3. Các input `StartPB`, `StopPB`, `ResetPB`, `AutoMode`, `EStopOk`, `CalibrationReady`, `ManualRecoveryComplete`, `PickupX/Y/Z`, `SafeZ`, `PlaceZ`, `SlotX/Y[1..6]` cần nối HMI, I/O hoặc cấu hình đã hiệu chuẩn. Không điền bừa địa chỉ I/Q hoặc tọa độ.
4. `PickupY` phải lấy từ bộ ước lượng dựa trên PS1/PS2 hoặc phép đo độc lập khi gắp phôi đang di chuyển. Một hằng số cố định chỉ phù hợp khi phôi dừng đúng vị trí đã xác nhận.
5. Chưa chạy thử chu trình PLC ↔ OPC UA ↔ ROS 2 ↔ MuJoCo. Kiểm thử lần lượt: một phôi, hút giữ, xác nhận từng ô, đủ sáu ô, thay khay, lỗi mất heartbeat/không hút được/vật rơi.

E-stop thật phải xử lý qua mạch an toàn được thiết kế cho máy, không dùng bit `EStopOk` qua OPC UA thay thế.
