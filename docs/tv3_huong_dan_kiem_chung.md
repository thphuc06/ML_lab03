# TV3: hướng dẫn đọc và kiểm chứng report (04b, 05b, 05c, 05d)

Hướng dẫn đối chiếu các mục IV.B và V.B–V.D với dữ liệu và kết quả đã commit. Khi trình bày, phân biệt số
tính từ dữ liệu, quan sát trên ảnh và diễn giải về mô hình.

## 1. Đã viết những gì

| Mục | File | Trạng thái |
|---|---|---|
| IV.B New Dataset | `report/sections/04b_new_dataset.tex` | Viết mới |
| V.B Results | `report/sections/05b_new_dataset_results.tex` | Thêm đoạn giải thích lỗi (thay `\todo`), thêm `\label{sec:grocery-results}` |
| V.C Ablation | `report/sections/05c_ablation.tex` | Viết mới, chèn 4 bảng + heatmap |
| V.D Discussion | `report/sections/05d_discussion.tex` | Viết mới |

Script được sửa để sinh thêm macro số (quy tắc 12: không chép số tay):

| Script | Sinh thêm |
|---|---|
| `scripts/make_grocery_stats.py` | `report/tables/grocery_stats_numbers.tex` (macro `\gn{ds-...}`); rút gọn tiêu đề cột bảng thống kê |
| `scripts/make_grocery_results.py` | thêm `\gn{<pp>-k<K>-val-top1}` và `\gn{<pp>-k<K>-val-test-gap}` |
| `scripts/make_ablation_results.py` | `report/tables/ablation_numbers.tex` (macro `\gn{abl-...}`); rút gọn nhãn trong bảng prompt, augment và select_on |
| `scripts/verify_tv3_report.py` | Tính độc lập số liệu từ dữ liệu gốc, kiểm tra macro và protocol |

## 2. Kiểm nhanh trong 3 bước

**Bước 1. Kiểm số liệu từ dữ liệu gốc.** Script này không dùng các script `make_*`; nó đọc thẳng
`results/runs/*.json`, `results/predictions/*.csv`, `results/ablation/*.json` và file split, rồi so với macro
trong report. Kết quả mong đợi: mọi dòng `OK`, cuối cùng in `Tất cả khớp.`

```powershell
.venv\Scripts\python.exe scripts/verify_tv3_report.py
```

**Bước 2. Sinh lại bảng, hình, macro** (nếu muốn chắc rằng file trong `report/tables/` đúng là do script sinh):

```powershell
.venv\Scripts\python.exe scripts/make_grocery_stats.py
```

```powershell
.venv\Scripts\python.exe scripts/make_grocery_results.py
```

```powershell
.venv\Scripts\python.exe scripts/make_ablation_results.py
```

Sau đó `git status` không được báo thay đổi gì trong `report/tables/` (nghĩa là file đang có trùng với file sinh lại).

**Bước 3. Build report** trong PowerShell **thường** (không "Run as administrator", vì `latexmk` từ chối chạy với
quyền admin), rồi mở `report/build/main.pdf`, xem IV.B, V.B–V.D và các bảng, hình đi kèm:

```powershell
.\scripts\build_report.ps1
```

Nếu MiKTeX thiếu Perl nhưng máy có Git for Windows, có thể thêm Perl đi kèm Git vào PATH của phiên
PowerShell. Với Perl này, dùng đường dẫn Windows đầy đủ cho BibTeX:

```powershell
$env:Path = "$env:Path;C:\Program Files\Git\usr\bin"
$env:BIBINPUTS = "$((Resolve-Path -LiteralPath report).Path);"
.\scripts\build_report.ps1
```

Nếu MiKTeX không chạy được `latexmk`, biên dịch trực tiếp từ thư mục `report`:

```powershell
New-Item -ItemType Directory -Force build | Out-Null
pdflatex -interaction=nonstopmode -halt-on-error -file-line-error -output-directory=build main.tex
bibtex build/main
pdflatex -interaction=nonstopmode -halt-on-error -file-line-error -output-directory=build main.tex
pdflatex -interaction=nonstopmode -halt-on-error -file-line-error -output-directory=build main.tex
```

## 3. Từng mục: câu nào dựa trên gì

Cột "Loại" cho biết câu đó là **Số** (kiểm bằng script), **Sự kiện** (kiểm bằng cách đọc file), hay
**Diễn giải** (suy luận của người viết, Học cần tự đánh giá có đồng ý không).

### IV.B New Dataset (`04b_new_dataset.tex`)

| Ý trong report | Loại | Nguồn và cách kiểm |
|---|---|---|
| Dataset của Klasson et al., ảnh chụp trong cửa hàng, giấy phép MIT, ghim commit | Sự kiện | `data/README.md` mục Grocery (link commit `fc80ba9` và file LICENSE) |
| Chỉ giữ Fruit, Vegetables; bỏ hàng đóng gói vì đã có mã vạch | Sự kiện | `docs/quyet_dinh.md` dòng 01/12; `docs/phan_cong.md` |
| Dùng nhãn thô (Apple) thay vì giống (Golden-Delicious) | Sự kiện | `scripts/prepare_grocery.py`: đọc ID nhãn thô ở cột thứ ba |
| 34 lớp: 19 trái cây, 15 rau củ | Số | `\gn{ds-classes}`, `ds-fruit-classes`, `ds-veg-classes`, bước 1 |
| Val gốc thiếu 4 lớp, chuyển 3 ảnh train/lớp theo thứ tự đường dẫn | Sự kiện | `prepare_grocery.py`: `VAL_MISSING`, `VAL_PER_MISSING_CLASS = 3`, `sorted(...)[:3]` |
| 1764 / 208 / 1704 ảnh; Apple 576 ảnh, gấp khoảng 16 lần Asparagus (35) | Số | `\gn{ds-...}`, bước 1; bảng `grocery_stats.tex` |
| Mỗi lớp có ít nhất 16 ảnh train nên K ≤ 16 lấy được | Số | `\gn{ds-min-train}`; `prepare_grocery.py` có `MIN_TRAIN = 16` và báo lỗi nếu thiếu |
| So SHA-256 pixel RGB (sau xoay EXIF) và kích thước, không ảnh nào trùng giữa các tập | Sự kiện | Hàm `validate_images` trong `prepare_grocery.py` (dừng với `ValueError` nếu trùng). Câu "chỉ phát hiện trùng y hệt, không phát hiện ảnh gần giống" là giới hạn thật của cách kiểm này |
| Ví dụ tên lớp: Aubergine → eggplant... | Sự kiện | `configs/grocery_classnames.yaml` |

### V.B Results, đoạn mới về lỗi (`05b`)

| Ý | Loại | Nguồn |
|---|---|---|
| Các cặp nhầm táo→lựu, satsuma→cam, lê→táo, lê→đu đủ | Số | `\gn{pair1..4-...}`, bước 1 phần "[05b] Phân tích lỗi" |
| Màu và hình dạng ở các cặp nhầm | Quan sát | Đối chiếu đường dẫn trong CSV và ảnh gốc. Táo bị xếp thành lựu chủ yếu thuộc Red Delicious hoặc Royal Gala. Lê bị xếp thành táo đều là Anjou. Lê bị xếp thành đu đủ chủ yếu là Conference. Nhận xét màu và hình dạng dựa trên các ảnh mẫu đã xem. |
| Phần lớn lỗi top-1 vẫn có đáp án trong top-3 | Số | `\gn{err-recovered}` / `\gn{err-total}` (321/375) |

### V.C Ablation (`05c_ablation.tex`)

Dữ liệu: 54 lượt `tag = ablation_<study>` trong `results/runs/`, lưới val trong `results/ablation/`. Mỗi study
chạy lại bằng `.venv\Scripts\python.exe scripts/run_ablation.py --config configs/grocery.yaml --study <tên>`.

| Đoạn | Ý | Loại | Nguồn và cách kiểm |
|---|---|---|---|
| α, β | Vùng tốt nhất là **dải cong**, không phải một đỉnh | Số + Diễn giải | Nhìn `report/figures/ablation/alpha_beta_heatmap.pdf`. Với Tip-Adapter, 15% ô lưới cách đỉnh ≤ 2 điểm val và α trải từ 1.49 tới 9.80 (`\gn{abl-ab-tip-near-...}`) |
| | β của Tip-Adapter nằm gần biên trên của lưới | Số + Quyết định | `\gn{abl-ab-tip-beta-...}` |
| | Sau fine-tune: vùng tốt chỉ 2% lưới, α chọn 0.50–1.49, ô tệ nhất còn 23% (so với 65%) | Số | `\gn{abl-ab-tipf-...}` |
| Số shot K | Tip-F 64.12 so với zero-shot 57.63 ở K=1; linear probe đuổi kịp khi K lớn | Số | Macro `tipf-k1-top1`, `zs-k1-top1`; bảng chính |
| Backbone | ViT-B/16 tăng zero-shot 18.37 điểm; khoảng Tip-F vượt zero-shot giảm từ 21.28 xuống 7.84 | Số | `\gn{abl-backbone-...}`; bảng `ablation_backbone.tex` |
| Augmentation | Top-1 gần như không đổi (+0.18), macro-F1 +2.16 | Số | `\gn{abl-augment-...}`. Lưu ý: độ lệch chuẩn top-1 là 1.10 và 2.51, đều lớn hơn mức chênh trung bình 0.18 |
| Prompt | Prompt có ngữ cảnh: zero-shot +3.58, Tip-Adapter +3.31 | Số | `\gn{abl-prompt-...}` |
| select_on | Chọn epoch theo test cao hơn 1.37 điểm; đó là thiên lệch lạc quan | Số + Protocol | `\gn{abl-selecton-gain}`; bước 1 kiểm chỉ biến thể này có `test_used_for_selection = True` và 0 lượt khác chọn theo test |

### V.D Strengths and Limitations (`05d_discussion.tex`)

| Ý | Loại | Nguồn |
|---|---|---|
| K=1: Tip-F 64.12 so với linear probe 41.96 | Số | `tipf-k1-top1`, `lp-k1-top1` |
| Thêm món mới = nối key và nhãn one-hot vào cache | Sự kiện | Hàm `add_class` trong `src/tipgrocery/cache.py` |
| Val chỉ 208 ảnh | Số | `\gn{ds-val}` |
| Chênh top-1 giữa validation và test: zero-shot cao hơn 7.76 điểm trên val; Tip-F K=16 chênh 6.82 | Số | `\gn{zs-k1-val-test-gap}`, `\gn{tipf-k16-val-test-gap}` |
| Closed-set, nhãn thô, phụ thuộc CLIP, Tip-F không còn training-free, code gốc 1 seed | Diễn giải dựa trên số đã có | Các mục trên; 04a của TV2 |
| Grocery và OxfordPets không so trực tiếp được | Quy tắc 15 | `docs/HANDOFF.md` |

## 4. Diễn giải chênh lệch giữa validation và test

Zero-shot CLIP không dùng validation để chọn tham số và vẫn đạt top-1 cao hơn trên validation. Tỉ trọng lớp
giữa hai tập cũng khác nhau, thấy được từ file split. Kết quả hiện có không xác định được phần chênh do tỉ trọng
lớp, do các đặc điểm khác của hai tập hay do lựa chọn mô hình. Ablation chọn epoch theo test đo riêng mức
tăng lạc quan khi dùng cùng tập để chọn epoch và báo kết quả.

## 5. Câu hỏi có thể bị hỏi khi bảo vệ, kèm chỗ tìm câu trả lời

| Câu hỏi | Trả lời ngắn | Xem ở |
|---|---|---|
| Vì sao không chọn α, β trên test? | Chọn trên test làm số báo cáo lạc quan; đo được +1.37 điểm | 05c select_on |
| Vì sao val cao hơn test nhiều vậy? | Tỉ trọng lớp khác nhau; zero-shot cũng chênh 7.76 điểm. Chưa đo được nguyên nhân của khoảng chênh. | 05d, mục 4 ở trên |
| Linear probe ngang Tip-F ở K=16, vậy Tip-Adapter có ích gì? | Mạnh ở K nhỏ, top-3 cao nhất, thêm món không cần train | 05b, 05d |
| β rất lớn thì Tip-Adapter thành gì? | 1-nearest-neighbor; chỉ dùng cache với β=100 ra gần bằng 1-NN | Notebook phần 7c |
| Vì sao heatmap là dải cong? | Hình cho thấy các giá trị α và β khác nhau có thể đạt điểm validation gần nhau trên lưới đã thử. | 05c đoạn α, β |
| Đổi backbone thì sao? | ViT-B/16 tăng zero-shot mạnh; cache thêm được ít hơn | 05c backbone |
| Có rò rỉ ảnh giữa các tập không? | Đã so SHA-256 pixel; chỉ bắt được ảnh trùng y hệt | 04b |
