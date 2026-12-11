# ML Lab 03: Tip-Adapter cho gợi ý mã hàng rau củ quả không mã vạch

Đồ án Lab 03 (Machine Learning Research and Practical Application), nhóm **[Group-ID]**, 5 thành viên.
Hướng **Option 1: ứng dụng thực tế**.

- **Paper:** *Tip-Adapter: Training-free Adaption of CLIP for Few-shot Classification*, Zhang et al., ECCV 2022 ([arXiv 2207.09519](https://arxiv.org/abs/2207.09519), [code gốc](https://github.com/gaopengcuhk/Tip-Adapter))
- **Dataset mới:** [Grocery Store Dataset](https://github.com/marcusklasson/GroceryStoreDataset) (Klasson et al., WACV 2019), phần rau củ quả
- **App:** chụp ảnh món hàng không mã vạch → gợi ý top-3 sản phẩm → người dùng bấm chọn. Thêm món mới chỉ cần vài ảnh, không train lại.

**Đọc trước khi làm:** [docs/phan_cong.md](docs/phan_cong.md) (plan, ai làm gì) và [docs/quy_uoc.md](docs/quy_uoc.md) (quy ước). Mục lục tài liệu nhóm: [docs/README.md](docs/README.md).
Dùng Claude để làm phần của mình: gửi [docs/HANDOFF.md](docs/HANDOFF.md) cho Claude ở đầu cuộc trò chuyện (Claude Code trong repo tự đọc qua `CLAUDE.md`).

## Ai làm gì

| TV | Tên | Vai trò | Code / dữ liệu | Report |
|---|---|---|---|---|
| TV1 | Loan | Paper | `configs/grocery_classnames.yaml`, `report/figures/method/` | I, II, III.A–C |
| TV2 | Phúc | Tái lập và pipeline | `src/tipgrocery/`, `scripts/reproduce/`, `notebooks/00-01` | III.D, IV.A, IV.C, V.A |
| TV3 | Học | Dataset mới và thí nghiệm | `scripts/prepare_grocery.py`, `run_experiment.py`, `run_ablation.py`, `make_grocery_results.py`, `make_ablation_results.py` | IV.B, V.B–D |
| TV4 | Minh | App | `app/` | VI.C–D |
| TV5 | Khải | Ứng dụng, user test, ghép bài | `user_study/`, `docs/research/`, `report/main.tex` | Abstract, VI.A–B, VI.E–F, VII |

## Tái sử dụng và phần nhóm tự làm

| Tái sử dụng (có trích dẫn) | Nhóm tự làm |
|---|---|
| CLIP pretrained của OpenAI (đóng băng) | Pipeline viết lại trong `src/tipgrocery` (cache, Tip-Adapter, Tip-Adapter-F, dò alpha/beta, linear probe) |
| Phương pháp Tip-Adapter và code gốc (`third_party/`, chỉ để tái lập, không sửa) | Sửa protocol: chọn epoch theo val thay vì test, chạy nhiều seed |
| Grocery Store Dataset, file chia OxfordPets của CoOp | Chuẩn bị dataset mới, thí nghiệm, Ablation Study, phân tích lỗi |
| | Web app (thêm món không train lại, màn hình user test), đo tốc độ, user test |

Chi tiết: [docs/dong_gop.md](docs/dong_gop.md).

## Cấu trúc repo

```
├── README.md
├── requirements.txt, pyproject.toml   môi trường; package tipgrocery cài editable
├── configs/            YAML: default.yaml (seed, backbone, siêu tham số), oxford_pets.yaml, grocery.yaml
│   └── original/       bản sao config cho code gốc (chỉ sửa đường dẫn dữ liệu)
├── third_party/
│   └── Tip-Adapter/    code gốc, git submodule ở commit d0e2d6f (KHÔNG sửa)
├── src/tipgrocery/     pipeline dùng chung: CLIP, dữ liệu, cache, Tip-Adapter, metric, ghi kết quả
├── scripts/
│   ├── reproduce/      tái lập: chạy code gốc và chạy pipeline của nhóm
│   ├── prepare_grocery.py, run_experiment.py, run_ablation.py   dataset mới
│   ├── make_tables.py  gom kết quả thành bảng cho report
│   └── build_report.ps1, make_submission.py
├── notebooks/          giải thích code và phân tích (không chứa logic pipeline)
├── app/                backend FastAPI + frontend React, đo tốc độ
├── user_study/         kịch bản, dữ liệu ẩn danh, phân tích user test
├── data/               README cách tải + splits/ (ảnh không commit)
├── results/            runs/*.json (mỗi lần chạy một file), predictions/, runs.csv
├── outputs/            feature, cache, checkpoint, log (không commit, tự sinh)
├── report/             LaTeX IEEE Conference: main.tex + sections/ (mỗi người một file)
└── docs/               tài liệu nhóm: phân công, quy ước, quyết định, đề bài, tài liệu đọc paper
```

## Cài đặt

Đã thử trên Windows 11, Python 3.11 trở lên. Chạy ở thư mục gốc repo.

**1. Clone kèm code gốc** (submodule `third_party/Tip-Adapter`):

```powershell
git clone --recursive https://github.com/thphuc06/ML_lab03.git
```

Đã clone mà thiếu `third_party/Tip-Adapter` thì chạy:

```powershell
git submodule update --init
```

**2. Môi trường ảo:**

```powershell
python -m venv .venv
```

```powershell
.venv\Scripts\Activate.ps1
```

**3. PyTorch** (cài riêng theo máy, không nằm trong `requirements.txt`). GPU RTX 50xx cần bản CUDA 12.8 trở lên:

```powershell
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128
```

Máy không có GPU NVIDIA:

```powershell
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
```

**4. Thư viện còn lại** (gồm package `tipgrocery` ở chế độ editable):

```powershell
pip install -r requirements.txt
```

`requirements.txt` ghim `numpy<2.4` vì bản mới hơn làm code gốc báo lỗi.

Kernel Jupyter cho notebook (cài vào chính `.venv`, không đụng cấu hình Jupyter của máy):

```powershell
python -m ipykernel install --sys-prefix --name lab03 --display-name "Lab03 (.venv)"
```

Trong VS Code chọn kernel "Lab03 (.venv)" hoặc interpreter `.venv`. Chạy notebook bằng dòng lệnh:

```powershell
python -m nbconvert --to notebook --execute --inplace --ExecutePreprocessor.kernel_name=lab03 notebooks/00_walkthrough_tip_adapter.ipynb
```

**5. Dữ liệu:** tải theo [data/README.md](data/README.md).

Máy chủ gốc của OxfordPets (robots.ox.ac.uk) tải rất chậm (~130 KB/s, không hỗ trợ tải song song). Có thể dùng
bản sao của fast.ai trên S3 (cùng ảnh, cùng tên file, ~2 MB/s), rồi lấy thư mục `images/` và `annotations/`:

```powershell
curl.exe -L -o data/oxford-iiit-pet.tgz https://s3.amazonaws.com/fast-ai-imageclas/oxford-iiit-pet.tgz
```

```powershell
tar -xzf data/oxford-iiit-pet.tgz -C data; Move-Item data/oxford-iiit-pet/* data/oxford_pets/
```

File chia `split_zhou_OxfordPets.json` vẫn tải theo link trong `third_party/Tip-Adapter/DATASET.md`.

## Chạy

Siêu tham số và seed nằm trong [configs/default.yaml](configs/default.yaml) và config của từng dataset.
Mỗi lần chạy ghi một file kết quả vào `results/runs/`.

### 1. Tái lập kết quả paper (OxfordPets 16-shot, RN50)

Chạy code gốc (~15 phút trên RTX 5060), log ghi vào `results/logs/original_oxford_pets.log`:

```powershell
.\scripts\reproduce\run_original.ps1
```

Đọc log đó thành file kết quả trong `results/runs/`:

```powershell
python scripts/reproduce/parse_original_log.py results/logs/original_oxford_pets.log
```

Chạy pipeline của nhóm với cùng config (~2 phút). Lần 1 chọn epoch Tip-Adapter-F theo val (protocol của nhóm),
lần 2 theo test (cách của code gốc, chỉ để so sánh):

```powershell
python scripts/reproduce/run_ours.py --config configs/oxford_pets.yaml
```

```powershell
python scripts/reproduce/run_ours.py --config configs/oxford_pets.yaml --select-on test --only-f
```

Chạy thêm seed 2, 3 để báo trung bình ± độ lệch chuẩn (thêm `--seed <s>` vào cả hai lệnh trên), rồi sinh bảng và hình:

```powershell
python scripts/make_tables.py
python scripts/reproduce/plot_reproduction.py
```

Kết quả (test top-1 %), sinh thành `report/tables/reproduction.tex`; phân tích chi tiết trong `notebooks/01_reproduction.ipynb`:

| OxfordPets 16-shot, RN50 | Paper (`exp.log`) | Code gốc (seed 1) | Pipeline nhóm (seed 1) | Pipeline nhóm (seed 1–3) |
|---|---|---|---|---|
| Zero-shot CLIP | 85.83 | 85.72 | 85.75 | 85.75 ± 0.00 |
| Tip-Adapter | 88.14 | 88.17 | 88.28 | 87.74 ± 0.79 |
| Tip-Adapter-F, chọn epoch theo test (cách báo của code gốc) | 89.70 | 89.48 | 89.29 | 89.16 ± 0.14 |
| Tip-Adapter-F, chọn epoch theo val (protocol của nhóm) | – | – | 88.61 | 88.83 ± 0.26 |

### 2. Thí nghiệm trên dataset mới (Grocery Store)

```powershell
python scripts/prepare_grocery.py
```

Thí nghiệm chính: 4 phương pháp × K = 1, 2, 4, 8, 16 × seed 1, 2, 3 (60 lượt, ~10 phút trên RTX 5060).
Không ghi `--seeds` thì script chỉ chạy seed 1:

```powershell
python scripts/run_experiment.py --config configs/grocery.yaml --shots 1 2 4 8 16 --seeds 1 2 3
```

Ablation Study: 5 study, mặc định K = 16, seed 1, 2, 3 (54 lượt, ~25 phút; study `backbone` tải thêm ViT-B/16):

```powershell
foreach ($s in "alpha_beta", "prompt", "augment", "select_on", "backbone") { python scripts/run_ablation.py --config configs/grocery.yaml --study $s }
```

Gom kết quả thành bảng, hình cho report và `results/runs.csv`:

```powershell
python scripts/make_tables.py; python scripts/make_grocery_stats.py; python scripts/make_grocery_results.py; python scripts/make_ablation_results.py
```

Kiểm tra mọi số TV3 dùng trong report khớp với `results/`:

```powershell
python scripts/verify_tv3_report.py
```

Chạy lại trên GPU khác có thể lệch nhẹ so với số đã commit (đã thử clone mới trên RTX 5060 so với
RTX 3050 Laptop GPU của TV3: lệch tối đa ~0,5 điểm %, trong độ lệch chuẩn giữa các seed, thứ tự các phương pháp không đổi),
do phép tính fp16 của CLIP và train Tip-Adapter-F trên GPU không hoàn toàn tất định.

### 3. App

Xem [app/README.md](app/README.md). Tóm tắt: backend chạy bằng `uvicorn app.backend.main:app --port 8000`, frontend chạy bằng `npm run dev` trong `app/frontend` (cổng 5173).

## Môi trường đã chạy

Máy dùng để chạy thí nghiệm (chi tiết từng lượt ghi trong trường `env` của `results/runs/*.json`).

| Mục | Giá trị |
|---|---|
| GPU | OxfordPets (TV2): NVIDIA GeForce RTX 5060 (8 GB); Grocery & Ablation (TV3): NVIDIA GeForce RTX 3050 Laptop GPU; App benchmark (TV4): NVIDIA GeForce RTX 3060 / Intel Core i5-14400F |
| CUDA / PyTorch | CUDA 12.8 / PyTorch 2.11.0 (`cu128`) |
| Python / numpy | 3.13.9 (TV2), 3.13.1 (TV3), 3.12.10 (TV4) / `numpy==2.3.5` |
| CLIP | package `clip` 1.0 của OpenAI (pip, từ GitHub) |
| Hệ điều hành | Windows 11 Pro |
| Seed | 1 (báo trung bình trên seed 1, 2, 3) |

## Build report

Cần MiKTeX hoặc TeX Live (pdfLaTeX + BibTeX, có `latexmk`). `latexmk` của MiKTeX cần Perl; máy chưa có thì cài
(mở terminal mới sau khi cài):

```powershell
winget install StrawberryPerl.StrawberryPerl
```

Build report:

```powershell
.\scripts\build_report.ps1
```

PDF nằm ở `report/build/main.pdf`. Thêm `-Watch` để tự build lại mỗi khi lưu file.

## Nộp bài (TV5)

```powershell
python scripts/make_submission.py
```

Script tạo `submission/[Group-ID].zip` theo mục 4 của đề. Điền `GROUP_ID` trong script trước khi chạy.
Checklist: [docs/checklist_nop_bai.md](docs/checklist_nop_bai.md).
