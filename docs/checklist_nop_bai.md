# Checklist trước khi nộp

TV5 rà lại toàn bộ ngày 9/12, tick khi đã kiểm tra.

## Nội dung theo đề

- [ ] 3.1: tên paper, tác giả, năm, venue, DOI/URL, hạng CORE, lý do chọn; bài toán, vì sao dùng ML, learning setting.
- [ ] 3.2: bài toán và ý tưởng chính, related work, mô hình và công thức (input/output), metric, dataset và thí nghiệm, kết quả và hạn chế.
- [ ] 3.3: luồng chạy code, module chính, nạp dữ liệu, vai trò tham số, train/val/test và chống leakage, metric, ví dụ đúng/sai.
- [ ] Tái lập ít nhất 1 kết quả của paper, có bảng so sánh và giải thích chênh lệch.
- [ ] Đánh giá trên dataset mới (Grocery Store), nêu nguồn, cách chuẩn bị, điều chỉnh mô hình.
- [ ] Mọi chỗ so sánh khác dataset hoặc khác protocol đều ghi rõ là không so trực tiếp được.
- [ ] Ghi framework, thư viện, siêu tham số, seed, môi trường máy, lệnh chạy.
- [ ] Option 1: bài toán và người dùng; giải pháp hiện có và hạn chế; app nhận input thật; cải tiến; bằng chứng đo được (tốc độ, user test); khi nào app sai.

## Yêu cầu thầy ghi trên bảng

- [ ] Sơ đồ Model A pretrained → dữ liệu B1 → test C1 (Fig. trong Introduction).
- [ ] Introduction có danh sách contribution.
- [ ] Có mục Ablation Study riêng.
- [ ] So với các baseline (zero-shot, Tip-Adapter, Tip-Adapter-F, linear probe) và có giải thích.

## Report

- [ ] Template IEEE Conference, tiếng Anh, đủ: Abstract, Introduction, Related Work, Proposed Method, Experimental Setup, Results and Discussion, Application, Conclusion, References.
- [ ] Theo quy tắc template ([quy_uoc.md](quy_uoc.md) mục 4): không công thức hay ký hiệu trong tiêu đề và Abstract; caption hình dưới, caption bảng trên; `\eqref`, "Fig.~\ref".
- [ ] Không còn `\todo{...}` hay khung "Missing file" trong PDF.
- [ ] Mọi hình, bảng được nhắc tới trong bài; mọi `\cite` có trong `references.bib`, đã đối chiếu DOI và số trang.
- [ ] Phần tái sử dụng và phần tự làm khớp [dong_gop.md](dong_gop.md).
- [ ] Phụ lục bảng phân công đầy đủ họ tên, MSSV.
- [ ] Mỗi người đã đọc chéo phần của một người khác.

## Code và dữ liệu

- [ ] Repo GitHub **public**, mở được bằng trình duyệt ẩn danh và bằng tài khoản khác.
- [ ] `git clone --recursive` rồi làm theo README trên một máy khác: cài được, chạy được tái lập, thí nghiệm, app.
- [ ] `requirements.txt` đã ghim phiên bản (`pip freeze`), có `numpy<2.4`.
- [ ] `data/splits/` đã commit; link Grocery Store mở được.
- [ ] `results/runs/` đã commit đủ các lần chạy dùng trong report.

## Video

- [ ] Tối đa 30 phút. Có: demo app và các chức năng, thêm món mới quay trực tiếp, app hơn giải pháp hiện có ở đâu, phần paper và kết quả.
- [ ] Nói rõ phần tái sử dụng và phần nhóm tự làm.
- [ ] Nếu nộp link: link mở được bằng tài khoản khác.

## Đóng gói

- [ ] `python scripts/make_submission.py` tạo `submission/[Group-ID].zip` (đã điền Group ID thật).
- [ ] Mở thử file zip: có source (hoặc link), video (hoặc link), report PDF, `links.txt`.
- [ ] Một đại diện (TV5) nộp lên Moodle ngày 10/12.
