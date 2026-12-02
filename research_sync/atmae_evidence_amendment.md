# Làm rõ cách xử lý đoạn không có mốc PS1

Lượt ASRH đầu dừng ở điều kiện kiểm tra `anchor_s is not None`. Giữ sổ
lượt lỗi. Đoạn đã lên kế hoạch mà thiếu cạnh xuống PS1 vẫn nằm trong mẫu
số theo dự định và được ghi từ chối ở cả hai cách. Với đoạn mang nhãn
lỗi nhưng chưa tới mốc kích hoạt, ghi riêng lỗi chưa được tiêm và mẫu
số lỗi thực sự được tiêm. Tập hiệu chỉnh chỉ có điểm khi đo được cả mốc
và cạnh đích. Giữ nguyên seed, lưới, predictor, tiêu chí ghép và ngân sách.
