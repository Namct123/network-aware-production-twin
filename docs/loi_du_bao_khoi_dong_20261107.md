# Lõi dự báo đáp ứng khởi động — đã xây và chạy

## Đã bổ sung phần gì?

Có thêm bộ dự báo định lượng trong `mujoco/eta_startup.py`. Bộ này dùng thời
điểm bắt đầu phát lệnh chạy băng và một xung quang hoàn chỉnh để tính lúc phôi
sẽ tới cảm biến tiếp theo. Nó dùng chung lõi so sự kiện, kiểm tra chất lượng,
độ mới dữ liệu và lịch sử quan sát với hệ thống trước.

Bộ dự báo không đọc vị trí, lực tiếp xúc, nhãn lỗi hoặc mức suy giảm vận tốc
bí mật của mô hình vật lý. Các dữ liệu đó vẫn thuộc phía chấm mô phỏng. Bộ mới
chỉ đưa ra dự báo/cảnh báo; chưa có kết nối S7 hoặc quyền thay lệnh PLC.

## Mô hình tính như thế nào?

Giả thiết vận tốc tiến dần từ 0 tới một vận tốc ổn định:

`v(a) = V × (1 − exp(−a/τ))`

- `a`: thời gian kể từ lúc phát lệnh, tính bằng giây.
- `V`: vận tốc ổn định được suy từ xung quang, không đọc từ mô phỏng.
- `τ`: tham số đáp ứng được chọn bằng dữ liệu học riêng.

Tích phân vận tốc cho quãng đường tương đối:

`Fτ(a) = a − τ × (1 − exp(−a/τ))`

Nếu đầu xung xuất hiện tại `tr`, cuối xung tại `tf`, lệnh bắt đầu tại `t0`,
chiều dài phôi là `L`, thì:

`V = L / [Fτ(tf − t0) − Fτ(tr − t0)]`

Sau cuối xung, còn quãng `d` tới cạnh phát hiện của cảm biến sau. Giải thời
điểm `te` sao cho:

`V × [Fτ(te − t0) − Fτ(tf − t0)] = d`

Khi `τ = 0`, công thức trở về cách chia chiều dài cho thời gian xung thông
thường. Mã dùng nghiệm trực tiếp ở trường hợp này và chia đôi khoảng tìm
nghiệm ở trường hợp còn lại. Đây là giả thiết đáp ứng theo thời gian, không
phải mô hình đầy đủ của sự chuyển tiếp tiếp xúc ở cầu nối.

Giá trị được chọn là `τ = 0,1 giây` trong lưới ứng viên đã khóa trước. Không
được gọi đây là hằng số thời gian đo được của động cơ: nó có thể bù cả tác động
của điều kiện tiếp xúc trong bệ thử. Đây là nhận dạng một tham số bằng dữ liệu,
chưa phải bộ phân loại lỗi hoặc mạng học sâu.

## Tránh dùng dữ liệu kiểm tra để chỉnh mô hình

Kế hoạch và mã lưu Git `42dcde2` trước khi tạo bộ số liệu mới:

1. Tạo 12 đoạn bình thường để chọn `τ` và học giá trị bù hằng đối chứng.
2. Lưu, khóa mô hình. Tạo 12 đoạn khác để tính miền sai số của từng cách.
3. Khóa miền sai số trước khi tạo 8 điều kiện đánh giá khác.
4. Với mỗi điều kiện đánh giá, tạo một đoạn bình thường và hai đoạn lỗi: mất
   tín hiệu cảm biến sau, băng đứng sau khi hết xung. Thêm 4 đoạn thiếu đầu xung.

Tổng cộng 52 bản ghi và 420 lượt phát lại theo 3 phương pháp × 5 trường hợp
truyền dữ liệu trên 28 bản ghi đánh giá. Hai điều kiện vị trí đầu dùng cùng
một cặp tốc độ/hệ số thực ở mỗi phần; các cặp này không trùng giữa học, hiệu
chỉnh và đánh giá hoặc lưới cũ đã xem. Tám cặp đoạn mất cảm biến/băng đứng có
cùng đầu vào quan sát, nên không thể phân biệt hai nguyên nhân từ các tín hiệu này.

Các số cặp tệp quan sát–lệnh khác nhau lần lượt là 12, 12, 16 và 4 ở phần học,
hiệu chỉnh, đánh giá và thiếu đầu xung. Không có trùng tệp giữa ba phần đầu.
Đây là lưới điều kiện có thiết kế, không phải 420 mẫu máy thật độc lập.

## Kết quả trên 8 đoạn bình thường đủ quan sát

| Cách dự báo | Sai số tuyệt đối trung bình | Bán kính miền sai số hiệu chỉnh | Số cạnh trong miền |
|---|---:|---:|---:|
| Công thức xung | 95,8 ms | 166,7 ms | 8/8 |
| Xung + bù hằng học lại trên tập riêng | 31,4 ms | 84,4 ms | 8/8 |
| Mô hình đáp ứng một tham số | 26,2 ms | 100,4 ms | 8/8 |

Mô hình mới giảm sai số dự báo điểm khoảng 5,2 ms so với bù hằng. Tuy nhiên,
miền sai số của nó rộng hơn. Miền được tính từ sai số lớn nhất ở 12 đoạn hiệu
chỉnh riêng; không phải khoảng tin cậy, không có bảo đảm xác suất bao phủ.

Chu kỳ lấy mẫu là 20 ms. Sai số trung bình là khoảng cách tới thời điểm cạnh
được lấy mẫu trong bệ thử; không chứng minh độ chính xác vật lý nhỏ hơn chu kỳ
lấy mẫu. Không dùng kết quả bộ mới để xóa hoặc đổi tên hai ca báo nhầm ở bộ cũ.
Dữ liệu và miền hiệu chỉnh lần này đều khác, nên chưa thể nói đã chữa toàn bộ
báo nhầm trên mọi điều kiện.

## Phát hiện bất thường có tốt hơn không?

Ở trường hợp không trễ và trễ 80 ms, cả ba cách đều:

- Không có cảnh báo sai trên 8 đoạn bình thường đủ dữ liệu.
- Có cảnh báo trên 16 đoạn lỗi, nhưng chỉ tương ứng 8 cặp đầu vào lỗi khác nhau.
- Không tách được mất cảm biến và băng đứng nếu hai trường hợp trả cùng tín hiệu.

Trong so sánh không trễ, mô hình đáp ứng báo muộn hơn bù hằng ở 14/16 đoạn lỗi,
muộn 20–80 ms; 2/16 ngang nhau, không có đoạn sớm hơn. Do đó giảm sai số dự báo
điểm chưa tạo ra lợi ích cảnh báo sớm. Bù hằng vẫn là đối chứng thực dụng chính.

Khi trễ 120 ms vượt giới hạn tuổi dữ liệu 100 ms, cả ba cách từ chối dự báo.
Khi mất đoạn lịch sử hoặc cảm biến báo chất lượng không sẵn có, lõi ngừng kết
luận từ miền đã mất căn cứ. Bốn ca thiếu đầu xung không có dự báo. Đây là từ
chối do thiếu dữ liệu, không phải nhận diện lỗi đúng hoặc bằng chứng máy khỏe.

## Mã, tham số và chạy lại

- `mujoco/eta_startup.py`: công thức, học tham số, hiệu chỉnh và bộ giám sát.
- `mujoco/study_eta_startup.py`: tái lập đúng quy trình tách dữ liệu.
- `mujoco/experiments/startup_eta_20261107.json`: lưới điều kiện/ứng viên.
- `mujoco/models/eta_startup_v1.json`: mô hình đã học, có bảng sai số từng `τ`.
- `mujoco/models/eta_startup_envelope_v1.json`: miền sai số và bối cảnh tương ứng.

Các tham số đều đọc từ tệp; không sửa cứng kích thước máy trong bộ dự báo.
Thay đổi kích thước, chu kỳ lấy mẫu hoặc mô hình làm miền cũ không còn được
mặc nhiên chấp nhận. Cần học/hiệu chỉnh lại với dữ liệu phù hợp; kiểm tra mã
băm ghép cặp giúp tránh lấy miền cũ ghép với mô hình vừa sửa.

```bash
python3 docker/build_image.py --scope monitoring --tag candidate-20261107-startup-eta
mkdir -p output/docker
chmod a+rwx output/docker
IMG=production-twin-dt:candidate-20261107-startup-eta
docker run --rm --network none --read-only "$IMG"
docker run --rm --network none --read-only -v "$PWD/output/docker:/app/output" "$IMG" mujoco/study_eta_startup.py --output /app/output/startup_review_new
```

Chạy từ Linux/WSL ở thư mục dự án. Tên thư mục kết quả phải mới; chương trình
không ghi đè số liệu cũ. Gói Docker là candidate chờ người dùng nghiệm thu.
Ảnh accepted giữ nguyên. CAD V5 và MuJoCo chức năng vẫn khác hình học.

## Bước tiếp theo

Giữ mô hình này như một phép so minh bạch; chưa chọn nó thay bù hằng để báo lỗi.
Ưu tiên thêm bộ nối sự kiện xi lanh có giả thiết và hiệu chỉnh riêng để kiểm tra
khả năng dùng chung phương pháp. Nếu tiếp tục cải thiện vận chuyển, cần mô hình
mô tả đúng điều kiện tiếp xúc, hoặc thêm thông tin quan sát độc lập; không tiếp
tục chỉnh `τ` trên 8 ca vừa xem rồi gọi đó là một lần đánh giá chưa biết trước.
