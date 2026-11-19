# Hoàn thiện bản thảo theo PaperOrchestra

## Phạm vi và đầu vào

Đề cương xoay quanh ba câu hỏi. Sai số dự báo nhỏ hơn có làm cảnh báo
sớm hơn không? Khi dùng cùng cửa sổ dự báo, lấy thời điểm nguồn hay thời
điểm nhận ảnh hưởng thế nào đến cảnh báo từ xa? Có thể dùng cùng logic so
sánh cho hai công đoạn với tín hiệu khác nhau hay không?

Bài dùng bản thảo LNCS hiện hành và nhật ký thí nghiệm đã lưu dưới
`docker/evidence/`. Phần tiêu đề, abstract và introduction được giữ theo
bản đã đồng bộ. Bốn bảng và hình so sánh A1 được tạo từ nhật ký. Kết quả
thực nghiệm vật lý và khai báo tác giả vẫn chờ dữ liệu.

## Các bước đã áp dụng

| Bước PaperOrchestra | Áp dụng cho bản thảo |
| --- | --- |
| Lập dàn ý | Nêu ba câu hỏi ở cuối giao thức và nối chúng với các mục kết quả. Hai kiểm tra về lấy mẫu và tiếp xúc giải thích kết quả của phép thử thời gian nguồn. |
| Tạo hình | `prepare.py` đọc tám chênh lệch thời điểm cảnh báo của A1, ghép theo bốn điều kiện và vẽ trực tiếp trong LaTeX. |
| Rà tài liệu | Giữ các công trình đã có hồ sơ xác minh. Đọc RFC 7679 để xác định ranh giới đo độ trễ một chiều và sai số đồng hồ. Liên kết 15 trích dẫn với mã nguồn trong hồ sơ bằng chứng. |
| Viết từng phần | Bổ sung cách tính tuổi từng mẫu, điều kiện xét sai số thời gian và vai trò của bộ giám sát cạnh PLC. Diễn giải lại kết luận theo kết quả đã đo. |
| Rà soát và sửa | Kiểm tra mẫu số, số đoạn ghi so với số lượt phát lại, phạm vi kết luận và phân biệt báo nhầm với thiếu bằng chứng. Kiểm tra các mã bằng chứng và biên dịch theo mẫu LNCS. |

## Các điểm cần giữ khi sửa tiếp

- Ở 80 ms, kết quả 2 và 5 là số cảnh báo trên cùng sáu bản ghi bình thường
  đủ điều kiện. Sáu bản ghi khác thiếu xung đầu vào hoàn chỉnh. Hai cảnh báo
  sai đã xuất hiện ở 0 ms. Mức 120 ms loại hết mẫu khi bật ngưỡng tuổi 100 ms.
- 720 là số lượt dùng lại các bản ghi dưới các thiết lập khác nhau. Chỉ có
  36 bản ghi trong phép thử này. Các tình huống lỗi có thể tạo chuỗi quan sát
  giống nhau; khi ấy phương pháp chưa phân biệt được nguyên nhân.
- Kết quả A1 so với cửa sổ cố định đã hiệu chỉnh, trên cùng bệ ảo.
  Việc có tốc độ lệnh trong bộ thử ảo chưa xác lập tín hiệu tương đương
  trên xi lanh khí nén thật. So sánh với PLC hiện trường cần thử riêng.
- Sai số thời gian có chặn là điều kiện đề xuất khi triển khai thực tế.
  Các thử nghiệm hiện có dùng chung đồng hồ mô phỏng và độ trễ phát lại
  được đặt trước. Chưa đo độ trễ biến thiên trên hệ thống thật.
- Bản thảo và hồ sơ số liệu được xử lý trong workspace. Quy trình áp dụng
  các bước mô tả trong bài PaperOrchestra. CLI gốc, dịch vụ mô hình và
  bộ chấm điểm tự động của PaperOrchestra chưa được chạy.

Nguồn quy trình: [PaperOrchestra, mục 4 và phụ lục F](https://arxiv.org/html/2604.05018v1#S4)
và [kho mã gốc](https://github.com/google-research/paper-orchestra).


## Phản biện bản thảo và cải thiện mô phỏng

- Bản Anh và Việt cùng chuyển phần kiểm chứng vật lý đang trống sang tiểu mục về giới hạn và lộ trình triển khai. Các mục tác giả, tài trợ, xung đột lợi ích và khai báo dùng AI chờ tác giả duyệt theo quy định của nơi nộp.
- Thêm sơ đồ kiến trúc, sơ đồ mốc thời gian 80/120 ms và hình đối chiếu sai số điểm với bán kính cửa sổ. Sơ đồ thời gian dùng ví dụ minh họa, còn hình chỉ số dùng số liệu của Bảng 1–2.
- Chạy 432 lượt phát lại trên 36 bản ghi lưu trữ với ba seed, hai chính sách giao gói và hai cấu hình giới hạn tuổi. Các lượt phát lại phụ thuộc vào cùng bản ghi. Mô hình và ngưỡng giữ nguyên. Khi bật giới hạn tuổi hoặc có đảo thứ tự trong lịch thử, không có lượt nào đủ dữ liệu cho dự báo thực nghiệm. Kịch bản tổng hợp không đại diện cho mạng tại hiện trường.
- Để chạy lại, dùng `python mujoco/study_network_jitter.py output/docker/network_clock_20261106_final paper/evidence/network_jitter_replay.json` từ thư mục gốc. Có thể thay thư mục đầu vào bằng bộ bản ghi được tạo bởi bước kiểm thử thời gian của GitHub Actions (`ci_clock`). Bộ chạy xác minh mã băm bản ghi đầu vào.
- Phương pháp hiệu chỉnh theo phân vị và mở rộng các bộ dữ liệu độc lập chưa được đánh giá. Bán kính trong bài vẫn tính từ phần dư cực đại quan sát được.
