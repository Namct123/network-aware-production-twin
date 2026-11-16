# Thử lõi giám sát trên xi lanh A1

Băng tải dùng xung quang để dự báo phôi đến cảm biến sau. A1 dùng lệnh kéo dài
và hai công tắc hành trình để dự báo đến cuối hành trình. Hai cơ cấu khác nhau
nhưng dùng chung `EventWindow`: so thời điểm có sự kiện với khoảng dự báo và
không báo mất sự kiện khi không đủ lịch sử quan sát.

Bộ nối yêu cầu xác nhận xi lanh đang thu và chưa chạm công tắc duỗi tại lúc
phát lệnh. Khoảng dự báo được tính từ thời điểm lệnh, hành trình chia tốc độ
đặt và hai giá trị bù sai số học từ dữ liệu bình thường. Đối chứng là một
khoảng thời gian cố định lấy từ chính các đoạn hiệu chỉnh, dùng cùng điều kiện
kiểm tra dữ liệu và xác nhận cảnh báo.

- **6 đoạn hiệu chỉnh** ở ba tốc độ đặt và hai mốc phát lệnh.
- **12 đoạn đánh giá** ở hai tốc độ đặt khác: 4 bình thường, 4 giảm tốc độ
  cơ cấu còn 60%, 4 ẩn công tắc cuối hành trình dù cơ cấu vẫn tiến.
- **120 lượt phát lại**: 12 đoạn × 2 cách dự báo × 5 điều kiện nhận dữ liệu.
  Đổi mốc phát lệnh là phép kiểm tra gốc thời gian, không phải mẫu máy mới.
- Kế hoạch được lưu trước khi chạy tại Git `ed084a1`. Miền hiệu chỉnh khóa
  trước khi tạo các đoạn đánh giá. Vị trí MuJoCo chỉ dùng để chấm.

| Điều kiện nhận | Báo nhầm, mỗi cách | Báo bất thường, mỗi cách | Kết quả về quan sát |
|---|---:|---:|---|
| Không trễ | 0/4 | 8/8 | Đủ dữ liệu |
| Trễ 80 ms | 0/4 | 8/8 | Nhận cảnh báo trễ thêm 80 ms |
| Trễ 120 ms | 0/4 | 0/8 | Dữ liệu quá giới hạn 100 ms; không kết luận |
| Mất đoạn lịch sử hoặc công tắc báo không sẵn có | 0/4 | 0/8 | Hủy căn cứ dự báo đang dùng |

So với cửa sổ cố định đã hiệu chỉnh, cửa sổ theo hành trình và tốc độ đặt
báo sớm **60–240 ms** trong 4 đoạn chuyển động chậm và **60–260 ms** trong
4 đoạn mất tín hiệu cuối. Khi mất tín hiệu công tắc, vị trí chấm xác nhận A1
vẫn tới cuối hành trình, nhưng bộ giám sát chỉ thấy sự kiện không xuất hiện
đúng hạn. Kết quả không chứng minh khả năng phân biệt nguyên nhân lỗi.

Đây là thử nghiệm trên một hành trình A1 cô lập trong cùng bệ thử ảo, không
mô phỏng lưu lượng khí, áp suất hoặc ảnh hưởng tải sản xuất. Tốc độ đặt trong
mô phỏng có thể không phải tín hiệu có sẵn trên PLC đóng/mở van ngoài đời.
Khi chưa quan sát được tốc độ đặt hoặc vận tốc thực, cần đo thời gian hành
trình theo chế độ vận hành đã biết trước khi dùng cửa sổ trên máy. Không đổi
PLC hoặc phần cứng. Hình học MuJoCo và CAD V5 chưa được đồng bộ.

Chạy lại trong Linux/WSL từ thư mục dự án:

```bash
python3 docker/build_image.py --scope monitoring --tag candidate-20261116-a1-endpoint
mkdir -p output/docker
chmod a+rwx output/docker
docker run --rm --network none --read-only -v "$PWD/output/docker:/app/output" production-twin-dt:candidate-20261116-a1-endpoint mujoco/study_cylinder_endpoint.py --output /app/output/a1_review_new
```

Thư mục đích phải chưa tồn tại. `results.json` có kết quả từng lượt;
`sealed_windows.json` có miền khóa. Hai nhánh băng tải và A1 đều advisory
(chỉ giám sát/đưa cảnh báo). Bản Docker này chờ nghiệm thu.
