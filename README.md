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
| TV3 | Học | Dataset mới và thí nghiệm | `scripts/prepare_grocery.py`, `run_experiment.py`, `run_ablation.py`, `notebooks/02-03` | IV.B, V.B–D |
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

**5. Dữ liệu:** tải theo [data/README.md](data/README.md).

## Chạy

Siêu tham số và seed nằm trong [configs/default.yaml](configs/default.yaml) và config của từng dataset.
Mỗi lần chạy ghi một file kết quả vào `results/runs/`.

### 1. Tái lập kết quả paper (OxfordPets 16-shot, RN50)

Chạy code gốc:

```powershell
.\scripts\reproduce\run_original.ps1
```

Chạy pipeline của nhóm với cùng config, để so với code gốc:

```powershell
python scripts/reproduce/run_ours.py --config configs/oxford_pets.yaml
```

### 2. Thí nghiệm trên dataset mới (Grocery Store)

```powershell
python scripts/prepare_grocery.py
```

```powershell
python scripts/run_experiment.py --config configs/grocery.yaml --shots 1 2 4 8 16
```

```powershell
python scripts/run_ablation.py --config configs/grocery.yaml --study alpha_beta
```

Gom kết quả thành bảng cho report và `results/runs.csv`:

```powershell
python scripts/make_tables.py
```

### 3. App

Xem [app/README.md](app/README.md). Tóm tắt: backend chạy bằng `uvicorn app.backend.main:app --port 8000`, frontend chạy bằng `npm run dev` trong `app/frontend` (cổng 5173).

## Môi trường đã chạy

TODO(TV2): điền sau khi chạy tái lập (lấy từ trường `env` trong `results/runs/*.json`).

| Mục | Giá trị |
|---|---|
| GPU | NVIDIA RTX 5060 |
| CUDA / PyTorch | |
| Python | |
| Hệ điều hành | Windows 11 |
| Seed | 1 (báo trung bình trên seed 1, 2, 3) |

## Build report

Cần MiKTeX hoặc TeX Live (pdfLaTeX + BibTeX, có `latexmk`):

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
