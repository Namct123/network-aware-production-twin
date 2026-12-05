# Factory_Ladder_S71200 — TIA Portal V21

Giải nén/mở [bản lưu `Factory_Ladder_S71200.zap21`](Factory_Ladder_S71200.zap21) trong TIA Portal V21 (Project → Retrieve). Dự án chứa CPU S7-1200 1214C DC/DC/DC (6ES7 214-1AG40-0XB0, V4.7), `Factory_Ladder (FB1)`, `DB_Factory_Ladder (DB1)` và `Main (OB1)`. OB1 gọi FB mỗi vòng quét. Biên dịch toàn PLC lần cuối: **0 lỗi, 0 cảnh báo**.

`Main (OB1)` là một network LAD gọi FB1. `Factory_Ladder (FB1)` có một network SCL cho trình tự sáu ô, liên động, thời gian chờ và tọa độ trục; tám network LAD cho các ngõ ra. Nguồn SIMATIC SD có thể xem trực tiếp trong [CodexSources](CodexSources). Bản sao lưu PLC cũ được giữ riêng; nó không có CPU hoặc chương trình.

Trình tự: cấp từng vật bằng `EmitRequest/EmitAck`, đưa qua hai băng tải và xi lanh đẩy, dừng ở điểm gắp, hút và xác nhận `VacuumOk`, chọn ô trống đầu tiên, đặt và chờ cảm biến của chính ô đó xác nhận. Khi sáu ô đầy, chương trình chờ thay khay và cả sáu cảm biến về trống rồi tiếp tục nếu `Running` còn bật. Nếu thả vật mà ô không báo đầy, chương trình báo lỗi và chỉ cho Reset sau khi `ManualRecoveryComplete` xác nhận xử lý bằng tay. Khi mất kết nối trong lúc đang giữ vật, lệnh hút được duy trì.

Chưa nạp PLC và chưa chứng minh chạy liên tục với MuJoCo. Trước khi chạy, đối chiếu mã CPU thật, thiết lập OPC UA, cảm biến, tọa độ đã hiệu chuẩn và kết nối theo [LAD_NETWORKS.md](../../bridge/s71200_opcua_ros/LAD_NETWORKS.md). Không đặt `CalibrationReady=TRUE` cho đến khi các tọa độ và quy ước trục được kiểm tra. Đây là bản candidate, chưa được nghiệm thu.
