# Checklist trước khi nộp

TV5 rà lại toàn bộ trước khi nộp, tick khi đã kiểm tra (cập nhật 10/12/2026).

## Nội dung theo đề

- [x] 3.1: tên paper, tác giả, năm, venue, DOI/URL, hạng CORE, lý do chọn; bài toán, vì sao dùng ML, learning setting. (`01_introduction.tex`, `references.bib`)
- [x] 3.2: bài toán và ý tưởng chính, related work, mô hình và công thức (input/output), metric, dataset và thí nghiệm, kết quả và hạn chế. (`02_related_work.tex`, `03a_method.tex`, `04a`, `04c`, `05d`)
- [x] 3.3: luồng chạy code, module chính, nạp dữ liệu, vai trò tham số, train/val/test và chống leakage, metric, ví dụ đúng/sai. (`03b_code.tex`, `04a`, `04b`, `05b`)
- [x] Tái lập ít nhất 1 kết quả của paper, có bảng so sánh và giải thích chênh lệch. (`05a_reproduction.tex`, Table IV, Fig. 2)
- [x] Đánh giá trên dataset mới (Grocery Store), nêu nguồn, cách chuẩn bị, điều chỉnh mô hình. (`04b`, `05b`, Table III & V, `verify_tv3_report.py` khớp 100%)
- [x] Mọi chỗ so sánh khác dataset hoặc khác protocol đều ghi rõ là không so trực tiếp được. (`02`, `05b`, `05d`, `06c`)
- [x] Ghi framework, thư viện, siêu tham số, seed, môi trường máy, lệnh chạy. (`04c`, `06c`, `README.md`, `requirements.txt`)
- [x] Option 1: bài toán và người dùng; giải pháp hiện có và hạn chế; app nhận input thật; cải tiến; bằng chứng đo được (tốc độ, user test); khi nào app sai. (`06a`–`06e`, Table X–XII, Fig. 5–6)

## Yêu cầu thầy ghi trên bảng

- [x] Sơ đồ Model A pretrained → dữ liệu B1 → test C1 (Fig. 1 trong Introduction).
- [x] Introduction có danh sách contribution.
- [x] Có mục Ablation Study riêng (Section V-C, Table VI–IX, Fig. 4).
- [x] So với các baseline (zero-shot, Tip-Adapter, Tip-Adapter-F, linear probe) và có giải thích.

## Report

- [x] Template IEEE Conference, tiếng Anh, đủ: Abstract, Introduction, Related Work, Proposed Method, Experimental Setup, Results and Discussion, Application, Conclusion, References. (12 trang, `report/build/main.pdf` & `report/report_preview.pdf`)
- [x] Theo quy tắc template ([quy_uoc.md](quy_uoc.md) mục 4): không công thức hay ký hiệu trong tiêu đề và Abstract; caption hình dưới, caption bảng trên; `\eqref`, `Fig.~\ref`.
- [x] Không còn `\todo{...}` hay khung "Missing file" trong PDF (đã kiểm tra trực quan đủ 12 trang, 0 warning/error/overfull).
- [x] Mọi hình, bảng được nhắc tới trong bài; mọi `\cite` có trong `references.bib`, BibTeX exit 0.
- [x] Phần tái sử dụng và phần tự làm khớp [dong_gop.md](dong_gop.md).
- [x] Phụ lục bảng phân công đầy đủ họ tên, MSSV (Appendix A, Table XIII).
- [x] Mỗi người đã đọc chéo phần của một người khác (7 file chỉnh sửa đọc chéo đang chờ commit).

## Code và dữ liệu

- [x] Repo GitHub **public**, mở được không cần đăng nhập (`https://github.com/thphuc06/ML_lab03` trả HTTP 200).
- [x] Kiểm tra smoke test backend độc lập (`python app/smoke_test.py --device cpu` qua hết mọi route) và kiểm tra số liệu TV3 (`python scripts/verify_tv3_report.py`: Tất cả khớp).
- [x] `requirements.txt` đã ghim phiên bản, có `numpy==2.3.5` (`<2.4`).
- [x] `data/splits/grocery_produce.json` đã commit; link Grocery Store (`https://github.com/marcusklasson/GroceryStoreDataset`) mở công khai (HTTP 200).
- [x] `results/runs/` đã commit đủ 129 file JSON, `results/runs.csv`, `app_speed.json`, `app_threshold.json`.

## Video

- [x] Tối đa 30 phút (`final.mp4` dài **20:11**, dung lượng **69,2 MB**, đã sao chép vào `submission/demo.mp4`).
- [x] Nói rõ phần tái sử dụng và phần nhóm tự làm (theo kịch bản đã chuẩn bị; TV5 nghe duyệt nhanh bản cuối trước khi nộp).
- [ ] Nếu nộp link (trường hợp Moodle giới hạn dung lượng < 60 MB): upload lên Drive/YouTube Unlisted, kiểm tra mở ẩn danh rồi điền `VIDEO_URL` và chạy lại `make_submission.py`.

## Đóng gói

- [ ] Điền `GROUP_ID` thật vào `scripts/make_submission.py` và `README.md`, rồi chạy lại `python scripts/make_submission.py` (hiện đã tạo bản sẵn `submission/[Group-ID].zip`, 59,88 MB, CRC OK).
- [x] Mở thử file zip kiểm tra cấu trúc: đủ `source/`, `README.md`, `requirements.txt`, `pyproject.toml`, `report.pdf`, `demo.mp4`, `links.txt`; không lẫn `node_modules`/`.venv`/`store`/`__pycache__`.
- [ ] Commit & push các thay đổi cuối lên `origin/main` (sau khi điền `GROUP_ID`).
- [ ] Một đại diện (TV5) nộp file `.zip` lên Moodle trước hạn (23:59 thứ Sáu 11/12/2026).
