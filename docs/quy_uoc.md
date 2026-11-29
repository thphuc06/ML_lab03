# Quy ước làm việc

Đọc hết trước khi bắt đầu code. Mục tiêu: 5 người làm song song mà không đụng file của nhau, và mọi
con số trong report đều sinh ra từ code.

## 1. Git và chủ file

- Nhánh `main` luôn chạy được. Mỗi người làm trên nhánh riêng rồi mở Pull Request vào `main`:
  `tv1-paper`, `tv2-pipeline`, `tv3-grocery`, `tv4-app`, `tv5-report` (tạo nhánh con nếu cần, ví dụ `tv3-ablation`).
- Trước mỗi buổi làm: `git pull origin main` rồi merge `main` vào nhánh của mình.
- **Chỉ sửa file mình phụ trách** (bảng dưới). Muốn sửa file của người khác thì nhắn người đó hoặc ghi chú trong PR.
- Commit nhỏ, message nói rõ làm gì: `pipeline: build_cache`, `V.C: thêm ablation beta`.
- Không commit: `.venv/`, `node_modules/`, ảnh dataset, `outputs/`, file `.pt`, file build LaTeX, video, zip (đã có trong `.gitignore`).
- Clone lần đầu dùng `git clone --recursive` để có cả code gốc trong `third_party/`.

| File / thư mục | Chủ |
|---|---|
| `src/tipgrocery/`, `configs/default.yaml`, `configs/oxford_pets.yaml`, `configs/original/` | TV2 |
| `scripts/reproduce/`, `scripts/make_tables.py`, `requirements.txt`, `pyproject.toml`, `README.md` | TV2 |
| `notebooks/00_*`, `notebooks/01_*` | TV2 |
| `configs/grocery_classnames.yaml`, `report/figures/method/` | TV1 |
| `configs/grocery.yaml`, `scripts/prepare_grocery.py`, `scripts/run_experiment.py`, `scripts/run_ablation.py`, `data/README.md` | TV3 |
| `notebooks/02_*`, `notebooks/03_*`, `report/figures/grocery/`, `report/figures/ablation/` | TV3 |
| `app/`, `report/figures/app/` | TV4 |
| `user_study/`, `docs/research/`, `report/figures/user_study/` | TV5 |
| `report/main.tex`, `report/preamble.tex`, `scripts/build_report.ps1`, `scripts/make_submission.py`, `docs/checklist_nop_bai.md` | TV5 |
| `report/references.bib` | TV5 (mọi người được thêm entry) |
| `report/sections/*.tex` | theo bảng ở [phan_cong.md](phan_cong.md) mục 4 |
| `docs/phan_cong.md`, `docs/quyet_dinh.md` | cả nhóm (sửa thì báo trong nhóm) |

## 2. Dữ liệu, seed và chống rò rỉ dữ liệu

- Mọi script đọc dữ liệu qua `tipgrocery.data.load_split(...)` và file trong `data/splits/`. **Không** tự chia lại train/val/test.
- Lấy K ảnh mỗi lớp bằng `tipgrocery.data.sample_few_shot(..., seed)`. Seed mặc định trong `configs/default.yaml` (`seed: 1`); báo trung bình ± độ lệch chuẩn trên `seeds: [1, 2, 3]`.
- **Cache và Tip-Adapter-F chỉ dùng ảnh train.** Ảnh val/test không bao giờ nằm trong cache.
- **α, β, epoch, hệ số C của linear probe chỉ chọn trên val.** Test chỉ chạy một lần để báo số cuối.
- Riêng ablation `select_on: test` là để tái hiện cách của code gốc và so sánh, phải ghi rõ trong report.
- Backbone mặc định RN50; prompt mặc định trong `tipgrocery.prompts.TEMPLATES`. Đổi thì chỉ trong ablation và ghi rõ.

## 3. Ghi kết quả

Mỗi lần chạy gọi `tipgrocery.utils.save_run(...)` đúng một lần, sinh ra `results/runs/<run_id>.json`:

```json
{
  "run_id": "20261201-101500_TV3_grocery_tip_adapter_RN50_k16_s1",
  "owner": "TV3",
  "tag": "main",
  "dataset": "grocery",
  "method": "tip_adapter",
  "backbone": "RN50",
  "shots": 16,
  "seed": 1,
  "hparams": {"alpha": 1.0, "beta": 5.5},
  "metrics": {"val_top1": 0.0, "test_top1": 0.0, "test_top3": 0.0, "test_macro_f1": 0.0},
  "timing": {"cache_build_s": 0.0, "infer_ms_per_img": 0.0},
  "env": {"python": "...", "torch": "...", "gpu": "...", "git_commit": "..."},
  "notes": ""
}
```

- `method` thuộc `zero_shot`, `tip_adapter`, `tip_adapter_f`, `linear_probe`. Metric tính bằng %.
- `tag` để gom nhóm: `reproduce`, `main`, `ablation_<tên>`.
- Mỗi lần chạy một file nên không ai sửa đè file của ai, git không bị conflict. Commit các file này.
- Dự đoán từng ảnh test (để phân tích lỗi) lưu ở `results/predictions/<run_id>.csv`.
- `python scripts/make_tables.py` gom thành `results/runs.csv` (import vào Google Sheet) và sinh bảng `.tex` cho report.

## 4. Report LaTeX

- Build: `.\scripts\build_report.ps1` (cần MiKTeX hoặc TeX Live; pdfLaTeX + BibTeX). PDF ở `report/build/main.pdf`. `-Watch` để tự build khi lưu.
- Mỗi người chỉ sửa file của mình trong `report/sections/`. Không sửa `main.tex`, `preamble.tex` (nhờ TV5).
- Viết **tiếng Anh**.
- Bảng và hình do script sinh ra thì chèn bằng macro, **không chép số bằng tay**:
  - `\inputtable{grocery_main}` chèn `report/tables/grocery_main.tex` (chỉ phần `tabular`)
  - `\resultfig{grocery/acc_vs_shots}{Caption}{fig:grocery-shots}` hình một cột; `\widefig{...}` hình hai cột

  Nếu file chưa có, PDF hiện khung "Missing file" thay vì lỗi, nên report luôn build được.
- Hình: lưu `.pdf` (vector) nếu được, vào `report/figures/<thư mục của mình>/`.
- Label: `fig:<mục>-<tên>`, `tab:...`, `sec:...`, `eq:...`. Ví dụ `fig:grocery-shots`, `tab:reproduction`, `eq:tip-logits`.
- Ký hiệu khớp paper, dùng macro chung `\Ftrain`, `\Ltrain`; công thức Tip-Adapter là `\eqref{eq:tip-logits}` ở mục III.
- Chỗ chưa viết đánh dấu `\todo{...}` (hiện chữ đỏ). Trước khi nộp TV5 tìm và xoá hết.
- Tài liệu tham khảo: thêm entry vào `report/references.bib`, trích bằng `\cite{key}`. Key: `<họ tác giả đầu><năm><từ khoá>`.
- Số liệu của nhà cung cấp (Diebold Nixdorf, NCR, ...) ghi "according to the vendor". Nhận xét của tác giả paper về công trình khác ghi "according to the authors".
- So kết quả giữa các dataset hoặc protocol khác nhau thì ghi rõ là không so trực tiếp được (đề yêu cầu).

**Quy tắc trình bày của template IEEE** (bản gốc: [tai_lieu/ieee_conference_template.tex](tai_lieu/ieee_conference_template.tex)):

- Không đổi lề, cỡ chữ, khoảng cách dòng của `IEEEtran`. Không thêm package đổi giao diện.
- Tiêu đề và Abstract: **không** dùng ký hiệu, ký tự đặc biệt, chú thích, công thức (và không `\cite`).
- Không tự đánh số tiêu đề mục; LaTeX tự đánh. Mục nào có tiểu mục thì phải có ít nhất 2 tiểu mục.
- Viết tắt: định nghĩa ở lần dùng đầu tiên trong thân bài, kể cả đã định nghĩa trong Abstract.
- Công thức: đánh số liên tục; trích bằng `\eqref{eq:...}`, không viết "Eq.~(1)" hay "equation (1)" (trừ đầu câu: "Equation \eqref{...} is ..."). Không dùng `eqnarray`, dùng `align`.
- Hình: viết "Fig.~\ref{fig:...}" kể cả đầu câu. Caption hình đặt **dưới** hình; caption bảng đặt **trên** bảng. `\label` đặt **sau** `\caption`. Hình và bảng đặt sau chỗ được nhắc tới, ở đầu hoặc cuối cột (`[htbp]`); hình lớn dùng `figure*`.
- Nhãn trục hình dùng chữ, không chỉ ký hiệu; đơn vị trong ngoặc, ví dụ "Latency (ms)".
- Tài liệu tham khảo: viết "[3]" hoặc "Reference [3] ..." ở đầu câu, không viết "Ref. [3]". Tiêu đề bài trích chỉ viết hoa chữ đầu (BibTeX style IEEEtran tự lo).
- Lỗi hay gặp: "data" là số nhiều; "et al." không có dấu chấm sau "et"; "i.e." = that is, "e.g." = for example; dùng "0.25" không dùng ".25".
- Xoá hết chữ hướng dẫn của template trước khi nộp (report của nhóm đã không chứa chữ đó, chỉ còn `\todo`).

## 5. Notebook và script

- Mọi thứ ra số liệu cho report chạy bằng **script** trong `scripts/` (có `--config`, `--seed`, ghi `results/runs/`).
- Notebook chỉ để giải thích và phân tích: đọc kết quả đã lưu hoặc import từ `tipgrocery`. **Không** viết logic pipeline trong notebook.
- Trước khi commit notebook: Restart & Run All để chắc chạy được từ đầu. Giữ output nhỏ (hình, bảng), xoá output in dài.
- Script in chữ tiếng Việt ra console Windows: thêm `sys.stdout.reconfigure(encoding="utf-8", errors="replace")` ở đầu script (console mặc định cp1252 sẽ báo `UnicodeEncodeError`), hoặc đặt `$env:PYTHONUTF8 = "1"` trước khi chạy.

## 6. Tách phần tái sử dụng và phần tự làm

Đề yêu cầu "a group's own contributions must be clearly identifiable". Bảng chuẩn ở [dong_gop.md](dong_gop.md); report, README và video phải nói khớp với bảng này.
- Không sửa code trong `third_party/Tip-Adapter`. Cần khác thì làm trong `src/tipgrocery` hoặc bản sao config trong `configs/original/`.

## 7. Dùng AI

AI chỉ để tham khảo. Nội dung phải tự hiểu, tự kiểm tra và viết lại cho đúng bài. Đề yêu cầu chứng minh hiểu code và phương pháp; chạy code mà không hiểu thì không đủ điểm.
