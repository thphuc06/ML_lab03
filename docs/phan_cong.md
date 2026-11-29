# Plan và phân công Lab 03

Paper **Tip-Adapter** (ECCV 2022), hướng **Option 1** (ứng dụng thực tế): web app chụp ảnh hàng không
mã vạch (rau củ, trái cây) → gợi ý top-3 sản phẩm → người dùng bấm chọn. Thêm sản phẩm mới chỉ cần
vài ảnh, không train lại.

- **Hạn thầy:** thứ Sáu 11/12. **Nhóm chốt bản cuối:** 8/12. **Nộp:** 10/12.
- Plan chỉ ghi high-level; phần của ai người đó tự đào sâu.
- Cập nhật lần cuối: 29/11 (bỏ dataset tự chụp, viết LaTeX trong repo thay cho Overleaf; xem [quyet_dinh.md](quyet_dinh.md)).

## 1. Đề yêu cầu gì

Đề: [Lab03_de_bai.pdf](Lab03_de_bai.pdf). Đề không bắt buộc cách chia việc. Phần bắt buộc:

- **Phân tích paper (mục 3.2):** bài toán và ý tưởng chính, related work, mô hình và công thức, metric, dataset và thí nghiệm, kết quả và hạn chế.
- **Hiểu code và đánh giá (mục 3.3):** luồng chạy code, train/val/test và cách tránh data leakage, metric, ví dụ dự đoán đúng và sai.
- **Tái lập** ít nhất 1 kết quả của paper và **chạy trên ít nhất 1 dataset mới**. Thiếu dataset mới là mất điểm.
- **Option 1 (mục 3.4):** bài toán thực tế và người dùng; giải pháp hiện có và hạn chế; app chạy được với input thật; cải tiến so với giải pháp hiện có; bằng chứng đo được cho cải tiến; thảo luận khi nào app sai.
- **Thầy ghi trên bảng:** sơ đồ Model A pretrained → dùng dữ liệu B1 → test trên C1; Introduction phải nêu contribution; có mục Ablation Study riêng; so với các baseline và giải thích.
- **Điểm:** hiểu paper 40, cài đặt và đánh giá 20, phân tích thí nghiệm 40. Nhóm không làm cải tiến mô hình nên không nhắm bonus.
- Phải **tách rõ phần tái sử dụng** (code gốc, CLIP pretrained) **và phần nhóm tự làm**, ở cả report, README và video. Bảng chi tiết: [dong_gop.md](dong_gop.md).

## 2. Đầu ra cần nộp

TV5 nộp `[Group-ID].zip` trên Moodle. **Link code hoặc link dataset không mở được thì bị trừ 50% tổng điểm**: phải mở thử bằng tài khoản khác trước khi nộp. Checklist: [checklist_nop_bai.md](checklist_nop_bai.md).

| Đầu ra | Phải có | Người chịu trách nhiệm |
|---|---|---|
| Report PDF | Template IEEE Conference, tiếng Anh, đủ các mục ở bảng mục 4 | Mỗi người viết phần mình trong `report/sections/`, TV5 ghép |
| Code | Link GitHub. README ghi cách cài và chạy, `requirements.txt`, siêu tham số, seed, môi trường máy. Gồm 3 phần: tái lập, thí nghiệm dataset mới, app | TV2 dựng repo và README; ai làm phần nào push phần đó |
| Video demo | Tối đa 30 phút: demo app, các chức năng, app hơn giải pháp hiện có ở điểm nào; thêm phần paper và kết quả | Mỗi người quay phần mình, TV5 dựng |
| Dataset | Grocery Store Dataset dùng link gốc của tác giả. File chia split của nhóm commit trong `data/splits/` | TV3 |
| File nộp | `[Group-ID].zip` gồm code (hoặc link), video (hoặc link), report PDF | TV5 (`scripts/make_submission.py`) |

**Video (khoảng 25 phút):** TV5 nêu bài toán (3') → TV1 trình bày paper (5') → TV2 tái lập và giải thích code (5') → TV3 dataset mới và ablation (5') → TV4 demo app, gồm **thêm món mới quay trực tiếp** (5') → TV5 kết quả user test và kết luận (2').

## 3. Chia việc cho 5 người

Mỗi người sở hữu một phần code hoặc dữ liệu, tự viết phần report và tự quay phần video tương ứng. File nào của ai: [quy_uoc.md](quy_uoc.md) mục 1.

| Người | Việc chính | Đầu ra (hạn) | Phần report |
|---|---|---|---|
| **TV1 Loan**: Paper | Đọc sâu mục 1–3 của paper. Vẽ sơ đồ pipeline A → B1 → C1 và hình phương pháp. Soạn tên lớp đọc được cho Grocery Store (`configs/grocery_classnames.yaml`) để dùng trong prompt. Tổng hợp số baseline của paper (CoOp, CLIP-Adapter, linear probe) kèm giải thích. Hỗ trợ TV5 chạy buổi user test. | Tên lớp giao TV3 trước **30/11**; hình sơ đồ trong `report/figures/method/`; phần report | I, II, III.A–C |
| **TV2 Phúc**: Tái lập và code | Chạy trên máy RTX 5060. Dựng repo và pipeline dùng chung `src/tipgrocery` (trích đặc trưng CLIP, dựng cache, dự đoán, linear probe, ghi kết quả) cho TV3, TV4 dùng. Tái lập: OxfordPets 16-shot RN50 bằng code gốc và bằng pipeline nhóm; thêm 1–2 dataset nhẹ hoặc nhiều mức shot nếu kịp. Giải thích code (notebook walkthrough). | Pipeline chạy được (**29/11**); bảng tái lập; README, `requirements.txt` | III.D, IV.A, IV.C, V.A |
| **TV3 Học**: Dataset mới và thí nghiệm | Chuẩn bị Grocery Store: lọc rau củ quả, chia train/val/test, lấy K ảnh mỗi lớp cho cache. Chạy zero-shot CLIP, Tip-Adapter, Tip-Adapter-F, linear probe. Ablation Study (α, β, số shot K, RN50 so với ViT-B/16, augmentation, prompt). Phân tích lỗi. | `data/splits/grocery_produce.json`; bảng và hình kết quả; ví dụ đúng/sai | IV.B, V.B–D |
| **TV4 Minh**: App | Web app: frontend React, backend FastAPI gọi pipeline của TV2. Chức năng: chụp hoặc tải ảnh → top-3 kèm độ tin cậy → chọn; thêm món mới bằng vài ảnh (thêm vào cache, không train lại); danh mục; màn hình Thử nghiệm cho user test. Đo thời gian dự đoán và thời gian thêm món. Chuẩn bị vài món rau củ Việt Nam để quay demo thêm món. | App chạy được; phần chạy app trong README; số đo tốc độ; đoạn demo | VI.C–D |
| **TV5 Khải**: Ứng dụng, user test, ghép bài | Tìm giải pháp hiện có (tra mã PLU thủ công, picklist trên màn hình cân, sản phẩm thương mại) và hạn chế, dùng lại file pain points nhóm đã có. Thiết kế và chạy user test 5–10 người: so thời gian và tỉ lệ chọn đúng giữa tìm thủ công và dùng app. Giữ `report/main.tex`, ghép report, dựng video, kiểm link, nộp. | Kết quả user test; report PDF; video; file zip | Abstract, VI.A–B, VI.E–F, VII, phụ lục |

**Thứ tự phụ thuộc:**

1. TV2 xong pipeline dùng chung trước **29/11**. TV3 và TV4 dùng pipeline này, không tự viết lại.
2. TV1 giao tên lớp cho TV3 trước **30/11**.
3. TV2, TV3, TV4 chạy song song: tái lập, dataset mới, app.
4. TV5 chạy user test khi app chạy được (từ **4/12**).
5. Mọi người viết xong phần mình trước **6/12**, sau đó TV5 ghép report và video.

## 4. Khung report

Template IEEE Conference, tiếng Anh, khoảng 8–10 trang 2 cột. Viết trong repo (`report/`), build bằng
`.\scripts\build_report.ps1`. Mỗi người chỉ sửa file của mình.

| Mục | Nội dung chính | File | Người viết | Trang |
|---|---|---|---|---|
| Abstract | Bài toán, phương pháp, kết quả chính, app. Viết sau cùng | `00_abstract.tex` | TV5 | ~0,2 |
| I. Introduction | Few-shot image classification, vì sao dùng ML, learning setting. Giới thiệu paper (tên, tác giả, năm, venue, link, hạng CORE của ECCV tra trên portal.core.edu.au), lý do chọn. Sơ đồ A → B1 → C1. Contribution của nhóm | `01_introduction.tex` | TV1 | ~1 |
| II. Related Work | CLIP zero-shot, linear probe, CoOp, CLIP-Adapter, cache model; phương pháp paper dùng để so sánh | `02_related_work.tex` | TV1 | ~1 |
| III.A–C Method | Tip-Adapter (cache, công thức, input/output), Tip-Adapter-F (train key, loss, optimizer), quan hệ với CLIP-Adapter | `03a_method.tex` | TV1 | ~1,5 |
| III.D Code | Luồng chạy, module chính, nạp dữ liệu, vai trò α, β, K, cách ra dự đoán | `03b_code.tex` | TV2 | ~0,5 |
| IV.A Protocol | Protocol của paper và protocol nhóm dùng để tái lập | `04a_protocol.tex` | TV2 | ~0,5 |
| IV.B Dataset mới | Nguồn, kích thước, lọc lớp, chia train/val/test, chống leakage, tên lớp và prompt | `04b_new_dataset.tex` | TV3 | ~0,5 |
| IV.C Metric, môi trường | Top-1, top-3, macro-F1, thời gian; môi trường; seed | `04c_metrics_env.tex` | TV2 | ~0,5 |
| V.A Tái lập | So với số trong paper, giải thích chênh lệch | `05a_reproduction.tex` | TV2 | ~0,5 |
| V.B Kết quả dataset mới | So baseline, ví dụ đúng/sai, phân tích lỗi. So khác dataset phải ghi rõ là không so trực tiếp được | `05b_new_dataset_results.tex` | TV3 | ~0,7 |
| V.C Ablation Study | Mục riêng theo yêu cầu của thầy | `05c_ablation.tex` | TV3 | ~0,5 |
| V.D Thảo luận | Điểm mạnh, hạn chế | `05d_discussion.tex` | TV3 | ~0,3 |
| VI.A–B | Bài toán thực tế và người dùng; giải pháp hiện có và hạn chế | `06a_problem_existing.tex` | TV5 | ~0,6 |
| VI.C | Thiết kế app, cải tiến, phần tái sử dụng và phần mới | `06b_app_design.tex` | TV4 | ~0,5 |
| VI.D | Số đo tốc độ | `06c_speed.tex` | TV4 | ~0,3 |
| VI.E | User test | `06d_user_study.tex` | TV5 | ~0,4 |
| VI.F | Khi nào app sai | `06e_failure_cases.tex` | TV5 | ~0,2 |
| VII. Conclusion | Tóm tắt, hạn chế, hướng phát triển | `07_conclusion.tex` | TV5 | ~0,3 |
| References | Ai trích nguồn nào tự thêm vào `references.bib` | `references.bib` | Mọi người, TV5 kiểm | ~0,5 |
| Phụ lục | Bảng phân công | `appendix_contributions.tex` | TV5 | – |

## 5. Tiến độ

| Giai đoạn | Ngày | Việc | Mốc phải xong |
|---|---|---|---|
| Khởi động | 27–29/11 (T6–CN) | Chốt plan và tên người. TV2 dựng repo và pipeline. TV5 kiểm build report trên máy mình. TV3 tải Grocery Store, kiểm tra split. TV1 đọc paper, soạn tên lớp. TV4 dựng khung React và backend. | Repo và pipeline chạy được; report build được trên máy mọi người |
| Chạy chính | 30/11–3/12 (T2–T5) | TV2 tái lập. TV3 chạy dataset mới. TV4 nối model vào app. TV1 viết mục I–III. TV5 viết phần giải pháp hiện có, soạn kịch bản user test. | Có số liệu chính; app chạy được từ đầu đến cuối |
| Đánh giá và viết | 4–6/12 (T6–CN) | TV3 làm ablation. TV4 đo tốc độ, hoàn thiện giao diện. TV5 chạy user test (TV1 hỗ trợ). TV2 viết phần code, hoàn thiện README. Ai cũng viết xong phần report của mình. | Bản nháp đủ mọi mục |
| Hoàn thiện | 7–8/12 (T2–T3) | Đọc chéo: mỗi người đọc phần của một người khác. Mỗi người quay phần video của mình, TV5 dựng. TV5 viết Abstract, Conclusion, phụ lục phân công. | Chốt report, video, code |
| Dự phòng và nộp | 9–10/12 (T4–T5) | Chạy lại README trên một máy khác, mở link bằng tài khoản khác, sửa lỗi. TV5 nộp ngày 10/12. | Đã nộp (hạn chót 11/12) |

**Đọc chéo (7/12):** TV1 đọc TV2, TV2 đọc TV3, TV3 đọc TV4, TV4 đọc TV5, TV5 đọc TV1.

## 6. Cả nhóm thống nhất trước khi tách ra làm

Chi tiết trong [quy_uoc.md](quy_uoc.md). Tóm tắt:

- Một repo, một pipeline (`src/tipgrocery`), một seed. Backbone mặc định RN50, cùng prompt template, cùng file split. Nếu không, số liệu giữa các phần không so được với nhau.
- Không dùng tập test để chọn α, β hay epoch, chỉ chọn trên val. Code gốc chọn epoch của Tip-Adapter-F theo tập test, nên khi tái lập phải ghi chú điều này.
- Mỗi lần chạy ghi một file `results/runs/*.json` (dataset, K, backbone, phương pháp, top-1, top-3, thời gian, seed). `scripts/make_tables.py` gom thành `results/runs.csv` để import vào Google Sheet chung.
- Ghim `numpy<2.4` trong `requirements.txt`. Bản mới hơn làm code gốc báo lỗi.
- Report tiếng Anh, viết trong `report/sections/`. Nguồn trích dẫn thêm vào `report/references.bib`.

## 7. Nguồn dùng chung

Chỉ lấy từ các nguồn dưới đây để tránh nhầm phiên bản. Tip-Adapter có một bản arXiv cũ hơn (2111.03930, tên "Training-free CLIP-Adapter for Better Vision-Language Modeling") với số mục và số bảng khác. Nhóm dùng bản ECCV 2022 (arXiv 2207.09519).

| Nguồn | Link | Ghi chú |
|---|---|---|
| Paper Tip-Adapter | https://arxiv.org/abs/2207.09519 | Zhang et al., ECCV 2022, LNCS vol. 13695, tr. 493–510. Trang ECCV: https://ecva.net/papers/eccv_2022/papers_ECCV/html/154_ECCV_2022_paper.php |
| Code gốc | https://github.com/gaopengcuhk/Tip-Adapter | Bản đã chạy thử: commit d0e2d6f, nằm ở `third_party/Tip-Adapter`. Cách tải dataset của paper: `DATASET.md` trong repo |
| CLIP | https://github.com/openai/CLIP | Model pretrained (RN50, ViT-B/16). Paper: https://arxiv.org/abs/2103.00020 |
| Baseline cho Related Work | CoOp: https://arxiv.org/abs/2109.01134 · CLIP-Adapter: https://arxiv.org/abs/2110.04544 | Chỉ cần cho Related Work, không phải chạy lại |
| Grocery Store Dataset | https://github.com/marcusklasson/GroceryStoreDataset | Klasson et al., WACV 2019. 5125 ảnh, 81 lớp, chụp trong siêu thị bằng điện thoại. Có sẵn train/val/test; tập val chỉ có 292 ảnh thuộc 59 lớp, cần lưu ý khi dùng để chọn α, β |
| Đề và template | Moodle môn học | Đề: [Lab03_de_bai.pdf](Lab03_de_bai.pdf). Template IEEE Conference |
| Tài liệu đọc paper của nhóm | [tai_lieu/tip_adapter_giai_thich.md](tai_lieu/tip_adapter_giai_thich.md); artifact: https://claude.ai/artifact/2JmQsZCNue4pCpYv9ipsJa, https://claude.ai/artifact/CFN1XgGUGuv8iHXiLRSj6V | Giải thích Tip-Adapter và bộ câu hỏi đọc paper. Chỉ để học, không trích dẫn trong report |
