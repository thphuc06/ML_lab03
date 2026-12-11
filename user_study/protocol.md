# Kịch bản user test

Chủ: TV5 (TV1 hỗ trợ chạy buổi test). Chạy từ 4/12, khi app chạy được từ đầu đến cuối.

**Mục tiêu:** đo xem gợi ý top-3 có giúp chọn đúng món nhanh hơn và ít sai hơn so với tìm thủ công
trong danh mục hay không. Đây là bằng chứng cho mục "Meaningful Improvement" và "Evaluation and
Evidence" của Option 1.

## Thiết kế (đã chốt và thực hiện)

| Mục | Thiết kế thực tế |
|---|---|
| Người tham gia | 5 người (`P01`–`P05`), chưa từng dùng app. Chỉ ghi mã ẩn danh. |
| Ảnh dùng để thử | Lấy từ tập **test** của Grocery Store (không nằm trong cache): mỗi người thử 2 tập không giao nhau × 50 ảnh = 100 lượt/người (tổng 500 lượt), dùng danh mục khóa 34 lớp (CPU inference, $\tau = 0.72$). |
| Điều kiện A: thủ công | Màn hình Thử nghiệm, chế độ `manual`: lướt hoặc tìm theo tên tiếng Anh trong danh mục đầy đủ |
| Điều kiện B: app | Màn hình Thử nghiệm, chế độ `top3`: chọn trong 3 gợi ý, tự mở danh mục khi điểm $< 0.72$ và cho phép mở tay bất kỳ lúc nào |
| Thứ tự | Đối trọng: 3 người (`P01`, `P03`, `P05`) làm `manual → top3`; 2 người (`P02`, `P04`) làm `top3 → manual` |
| Đo | Thời gian từ lúc hiện ảnh đến lúc chọn, chọn đúng hay sai (app tự ghi) |
| Sau buổi test | 2–3 câu hỏi ngắn (thang 1–5): dễ dùng không, có tin gợi ý không, góp ý |

## Dữ liệu

- App ghi log vào `responses/<participant_id>.csv`. Chỉ lưu mã ẩn danh, không lưu tên hay ảnh người thử.
- Câu trả lời khảo sát nhập vào `responses/survey.csv`.
- Phân tích trong `analyze.ipynb`: thời gian trung vị, tỉ lệ đúng, so A với B theo từng người.

## Lưu ý khi viết report

- Số người ít, nên báo số liệu mô tả (trung vị, khoảng) và ghi rõ đây là thử nghiệm nhỏ, không khái quát hoá.
- Mốc 10–15 giây/món của nhà cung cấp chỉ là tham khảo, không so trực tiếp với số của nhóm.
