# Factory_Ladder_S71200 — TIA Portal V21

Giải nén/mở [bản lưu `Factory_Ladder_S71200.zap21`](Factory_Ladder_S71200.zap21) trong TIA Portal V21 (Project → Retrieve). Dự án chứa CPU S7-1200 1214C DC/DC/DC (6ES7 214-1AG40-0XB0, V4.7), `Factory_Ladder (FB1)`, `DB_Factory_Ladder (DB1)` và `Main (OB1)`. OB1 gọi FB mỗi vòng quét. Biên dịch toàn PLC lần cuối: **0 lỗi, 0 cảnh báo**.

Block được tạo ở ngôn ngữ LAD, có một network SCL cho máy trạng thái và tính đích trục, tám network LAD cho các ngõ ra. Nguồn SIMATIC SD nằm trong `CodexSources`. Bản sao lưu PLC cũ được giữ riêng; nó không có CPU hoặc chương trình.

Chưa nạp PLC và chưa chứng minh chạy liên tục với MuJoCo. Trước khi chạy, đối chiếu mã CPU thật, thiết lập OPC UA, cảm biến, tọa độ đã hiệu chuẩn và kết nối theo [LAD_NETWORKS.md](../../bridge/s71200_opcua_ros/LAD_NETWORKS.md). Không đặt `CalibrationReady=TRUE` cho đến khi các tọa độ và quy ước trục được kiểm tra. Đây là bản candidate, chưa được nghiệm thu.
