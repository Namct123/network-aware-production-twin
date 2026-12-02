# Kiểm toán byte của hồ sơ bằng chứng

Ngày 02/12/2026, giờ Việt Nam. Mốc lịch sử `df58a9f657dd1ae30fbf193a2f8018b865fc8e65`.

## Tái hiện và truy nguồn

Trong 38 tệp duy nhất, 4 khớp SHA-256 trực tiếp với byte Git, 30 khớp khi đổi
toàn bộ LF thành CRLF và 4 còn lệch qua cả hai phép kiểm tra đó. Cả bốn
tệp còn lại khớp khi chỉ đổi LF cuối tệp thành CRLF. Byte trong bản lưu
cục bộ cũng khớp với manifest lịch sử. Đối chiếu lịch sử Git không tìm thấy
phiên bản nào của bốn tệp khớp trực tiếp với các hash lịch sử này.

| Tệp | Commit đưa vào Git | Biên nhận có hash lịch sử trùng khớp |
| --- | --- | --- |
| `mujoco/experiments/startup_eta_20261107.json` | `42dcde2` | [Khởi động, hash kế hoạch](../docker/evidence/candidate-20261107-startup-eta.json) |
| `mujoco/cylinder_endpoint.py` | `ed084a1` | [A1, manifest nguồn chạy](../docker/evidence/candidate-20261116-a1-endpoint.json) |
| `mujoco/study_cylinder_endpoint.py` | `ed084a1` | [A1, manifest nguồn chạy](../docker/evidence/candidate-20261116-a1-endpoint.json) |
| `mujoco/experiments/a1_endpoint_20261116.json` | `ed084a1` | [A1, hash kế hoạch](../docker/evidence/candidate-20261116-a1-endpoint.json) |

Hash của hai tệp `results.json` trong kho lưu cục bộ cũng khớp trường
`results_sha256` của hai biên nhận. Việc liên kết ở đây dựa vào biên nhận và
byte lưu trữ. Thao tác ghi nào tạo ra ký tự CR cuối tệp vẫn chưa được xác
định. Việc chuẩn hóa hồ sơ hiện hành chưa biến SHA-256 mới thành định danh
của lần chạy cũ.

## Hồ sơ hiện hành

[Manifest lịch sử](../paper/evidence/source_manifest_20261119.json) được lưu
nguyên byte Git, SHA-256
`d94931886bc9e3aac39e4860a05812bee1de48e207a8373e7ebb4c625ec49107`.
[Manifest hiện hành](../paper/evidence/source_manifest.json) là mốc kiểm toán
checkout mới. Băm văn bản UTF-8 sau khi quy đổi CRLF về LF, giữ mọi byte
còn lại và từ chối CR đơn lẻ. Bước xác minh chạy trước khi tái tạo bảng.

## Sổ bằng chứng ASRH

Dùng ASRH Core `f0f9aa99976c4f84319aca3b83795b437f00badf`. Tạo request từ
byte Git với `python research_sync/pack_manifest_audit.py <request.json>`.
Từ thư mục ASRH Core, chạy `python -m asrh freeze <ledger> <manifest_protocol.json> <manifest_worker.py> <request.json>`,
`python -m asrh run <ledger>` và `python -m asrh status <ledger>`. Dùng
đường dẫn đầy đủ tới các tệp ở worktree dự án.

- SHA-256 kết quả `1f49c00ff70384dfd667aa2fab73f039aa177777eafce9845340fe851f1aca7c`
- Đầu sổ `572c57b3c8472828d5b72847c33b00bc612a0d6127a9477766bc0cbc4dea14d5`
- Lượt thành công, 7 lần tham chiếu artifact được xác minh.

[Biên nhận và đối chiếu của từng tệp](manifest_receipt.json)

## Kiểm tra checkout sạch

Commit `62fdc68eb87f7d49a5e55eaca7cf095076113379`. Chạy
`python paper/prepare.py --verify-manifest`, hai lượt
`python paper/prepare.py --refresh-manifest` và `python paper/prepare.py`.
Cả hai lượt tạo manifest khớp byte với bản đã commit, SHA-256
`a8b14d3e9552c5febc57d60c5ca9d16bcc35a9ee030830a3d9530eeb5d2fd93f`.
Nối một dòng chú thích vào `mujoco/cylinder_endpoint.py` trong checkout kiểm
tra, chạy xác minh và nhận mã 1 kèm đường dẫn tệp. Sau khi khôi phục byte,
xác minh đạt và checkout sạch. Lệnh
`python scripts/package_monitoring.py --output output/manifest-check.zip`
kiểm tra hash trong gói 101 tệp. `python docker/test_delivery.py` đạt 3/3.
Bước tạo bảng kiểm tra 22 đoạn có gắn mã bằng chứng và 15 tài liệu tham khảo.

Tectonic ở chế độ chỉ dùng cache thiếu `aliascnt.sty`. Đã kiểm tra lại
trong container tạm có TeX Live và chạy hai lượt
`pdflatex -interaction=nonstopmode -halt-on-error` cho cả `main.tex` và
`main_vi.tex`. Log của cả bốn lượt ghi đã xuất PDF. Tệp tiếng Anh có 15
trang và tệp tiếng Việt có 16 trang. Các PDF kiểm tra được lưu ở thư mục
đầu ra cục bộ.
