# Bản thảo Springer LNCS

**A Network-Aware Predictive Digital Twin Framework for Event-Based Production
Monitoring** là nghiên cứu phương pháp trên một trạm MuJoCo. Bài kiểm tra riêng
chất lượng dự báo, điều kiện dùng dữ liệu và thời điểm cảnh báo trên băng tải
và xi lanh A1. Phần thảo luận trình bày lộ trình đo và so sánh trên máy thật.

- [PDF tiếng Việt](../reports/dt_cppps_manuscript_virtual_vi.pdf) ·
  [PDF tiếng Anh](../reports/dt_cppps_manuscript_virtual.pdf)
- [Nguồn tiếng Anh](main.tex) · [Nguồn tiếng Việt](main_vi.tex) ·
  [Abstract và introduction độc lập](../paper_abstract_introduction)
- [Hồ sơ bằng chứng](evidence) · [Nhật ký chỉnh sửa](PAPER_ORCHESTRA.md)

Từ thư mục gốc, chuẩn bị bảng và kiểm tra số liệu với `python paper/prepare.py`.
Dùng `python paper/prepare.py --verify-manifest` để chỉ kiểm tra SHA-256.
Khi chủ động tạo mốc kiểm toán nguồn mới, chạy `python paper/prepare.py --refresh-manifest`
và đưa diff của manifest vào cùng PR. Cách băm đọc văn bản UTF-8, quy đổi
CRLF về LF và giữ nguyên mọi byte còn lại, kể cả BOM hoặc xuống dòng cuối.
CR đơn lẻ bị từ chối. Mốc hiện hành mô tả byte nguồn trong checkout.
Biên nhận thí nghiệm và
[manifest lịch sử](evidence/source_manifest_20261119.json) lưu dấu vết của các
lần chạy trước. Xem [kiểm toán nguồn](../research_sync/MANIFEST_AUDIT.md).

Cần pdfLaTeX, lớp `llncs.cls` đã kèm theo và các gói LaTeX được khai báo trong
tệp nguồn. Bản tiếng Việt dùng thêm font T5 và gói ngôn ngữ tiếng Việt.
Chạy hai lượt biên dịch để cập nhật tham chiếu.

```bash
cd paper
pdflatex -halt-on-error main.tex
pdflatex -halt-on-error main.tex
pdflatex -halt-on-error main_vi.tex
pdflatex -halt-on-error main_vi.tex
```

Kết quả trong bài là kết quả mô phỏng và phát lại, bao gồm cả các trường hợp
báo nhầm và thiếu bằng chứng. Kiểm chứng vật lý, thông tin tác giả và khai báo
theo quy định của nơi nộp vẫn cần hoàn thiện.
