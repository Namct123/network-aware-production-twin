# Kế hoạch xác nhận lịch sử cạnh

Trạng thái đề xuất, chờ người dùng duyệt. Vòng hiện tại dùng mô phỏng và
dừng sau khi bàn giao kế hoạch này.

1. Chốt phạm vi tải và đồng hồ bằng dữ liệu đo ở môi trường thử phần mềm
   được chỉ định. Ghi kích thước thực sau khi đóng gói, hàng đợi, tốc độ,
   lịch tải nền và khoảng sai số hiệu chỉnh theo thời gian. Đo sai số bằng
   một đồng hồ tham chiếu dành cho chấm điểm.
2. Tách cấu hình phát triển khỏi các điều kiện nguồn và bản ghi mới dùng
   để xác nhận. Người quản lý dữ liệu giữ tập kín ngoài kho công khai,
   cấp ID mù và đưa hash manifest cho người kiểm toán. Nhóm phát triển chỉ
   thấy schema, đơn vị và dữ liệu phát triển.
3. Trước khi mở tập kín, người dùng duyệt ứng viên, bộ đệm, đối chứng đệm
   byte, kích thước vòng lịch sử, ngưỡng 100 ms, hạn 1,8 giây, quy tắc
   thiếu bằng chứng và biên tải/đồng hồ. Khóa SHA mã, serializer, model,
   môi trường, danh sách kịch bản, ngân sách và quyết định trước chạy.
4. Cố định số cụm điều kiện nguồn bằng thiết kế độ chính xác từ dữ liệu
   phát triển. Dùng bản ghi hoặc cụm nguồn làm đơn vị thống kê, lấy lịch
   và seed làm lặp ghép trong cụm. Xác định trước khoảng tin cậy một phía
   cho chênh lệch đúng trước hạn, biên báo nhầm có thể chấp nhận và cách
   chấm vi phạm tuổi thật. Tiêu chí thăm dò 15 điểm phần trăm và không vi
   phạm tuổi thật là mốc để người dùng duyệt hay điều chỉnh trước xác nhận.
5. Evaluator chạy một lần theo manifest đã khóa, giữ đồng hồ chấm và nhãn
   riêng với bộ nhận. Evaluator công bố biên nhận, số đếm theo mẫu số, phân
   bố độ trễ, vi phạm tuổi và các lần lỗi. Reviewer độc lập đối chiếu
   SHA đầu vào/đầu ra và kết luận theo đúng tiêu chí. Sửa mô hình hoặc tham
   số sau khi mở tập kín cần giao thức mới và tập kín mới.

Kế hoạch này chỉ bao gồm mô phỏng và phát lại. Việc nghiệm thu candidate
và hợp nhất Draft PR thuộc người dùng.
