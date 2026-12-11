# ML Lab 03: Tip-Adapter for Suggesting Product Codes of Barcode-less Produce

Lab 03 project (Machine Learning Research and Practical Application), group **Group02**, 5 members.
Direction: **Option 1, practical application**.

- **Paper:** *Tip-Adapter: Training-free Adaption of CLIP for Few-shot Classification*, Zhang et al., ECCV 2022 ([arXiv 2207.09519](https://arxiv.org/abs/2207.09519), [original code](https://github.com/gaopengcuhk/Tip-Adapter))
- **New dataset:** [Grocery Store Dataset](https://github.com/marcusklasson/GroceryStoreDataset) (Klasson et al., WACV 2019), fruit and vegetable subset
- **App:** take a photo of a barcode-less item → the app suggests the top-3 products → the user taps one. Adding a new product needs only a few photos, with no retraining.

**Team documents (in Vietnamese):** [docs/phan_cong.md](docs/phan_cong.md) (plan, who does what) and [docs/quy_uoc.md](docs/quy_uoc.md) (conventions). Index of team documents: [docs/README.md](docs/README.md).
To use Claude for your part: send [docs/HANDOFF.md](docs/HANDOFF.md) to Claude at the start of the conversation (Claude Code reads it automatically in this repo through `CLAUDE.md`).

## Who did what

| Member | Name | Role | Code / data | Report |
|---|---|---|---|---|
| TV1 | Loan | Paper | `configs/grocery_classnames.yaml`, `report/figures/method/` | I, II, III.A–C |
| TV2 | Phúc | Reproduction and pipeline | `src/tipgrocery/`, `scripts/reproduce/`, `notebooks/00-01` | III.D, IV.A, IV.C, V.A |
| TV3 | Học | New dataset and experiments | `scripts/prepare_grocery.py`, `run_experiment.py`, `run_ablation.py`, `make_grocery_results.py`, `make_ablation_results.py` | IV.B, V.B–D |
| TV4 | Minh | App | `app/` | VI.C–D |
| TV5 | Khải | Application, user test, report assembly | `user_study/`, `docs/research/`, `report/main.tex` | Abstract, VI.A–B, VI.E–F, VII |

## Reused work and our own contributions

| Reused (with citation) | Done by our group |
|---|---|
| OpenAI's pretrained CLIP (frozen) | Pipeline rewritten in `src/tipgrocery` (cache, Tip-Adapter, Tip-Adapter-F, alpha/beta search, linear probe) |
| Tip-Adapter method and original code (`third_party/`, used only for reproduction, unmodified) | Protocol fix: select the epoch on val instead of test, run several seeds |
| Grocery Store Dataset, CoOp's OxfordPets split file | New dataset preparation, experiments, Ablation Study, error analysis |
| | Web app (add products without retraining, user-test screen), speed measurement, user test |

Details: [docs/dong_gop.md](docs/dong_gop.md).

## Repository structure

```
├── README.md
├── requirements.txt, pyproject.toml   environment; package tipgrocery installed in editable mode
├── configs/            YAML: default.yaml (seed, backbone, hyperparameters), oxford_pets.yaml, grocery.yaml
│   └── original/       copies of the original code's configs (only data paths changed)
├── third_party/
│   └── Tip-Adapter/    original code, git submodule at commit d0e2d6f (NOT modified)
├── src/tipgrocery/     shared pipeline: CLIP, data, cache, Tip-Adapter, metrics, result logging
├── scripts/
│   ├── reproduce/      reproduction: run the original code and run our pipeline
│   ├── prepare_grocery.py, run_experiment.py, run_ablation.py   new dataset
│   ├── make_tables.py  collect results into tables for the report
│   └── build_report.ps1, make_submission.py
├── notebooks/          code walkthrough and analysis (no pipeline logic)
├── app/                FastAPI backend + React frontend, speed measurement
├── user_study/         script, anonymized data, user-test analysis
├── data/               download instructions + splits/ (images are not committed)
├── results/            runs/*.json (one file per run), predictions/, runs.csv
├── outputs/            features, cache, checkpoints, logs (not committed, generated)
├── report/             LaTeX IEEE Conference: main.tex + sections/ (one file per member)
└── docs/               team documents: assignment, conventions, decisions, assignment brief, paper notes
```

## Installation

Tested on Windows 11 with Python 3.11 or newer. Run everything from the repository root.

**1. Clone together with the original code** (submodule `third_party/Tip-Adapter`):

```powershell
git clone --recursive https://github.com/thphuc06/ML_lab03.git
```

If you already cloned and `third_party/Tip-Adapter` is missing, run:

```powershell
git submodule update --init
```

**2. Virtual environment:**

```powershell
python -m venv .venv
```

```powershell
.venv\Scripts\Activate.ps1
```

**3. PyTorch** (installed separately for your machine, not included in `requirements.txt`). RTX 50xx GPUs need CUDA 12.8 or newer:

```powershell
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128
```

Machines without an NVIDIA GPU:

```powershell
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
```

**4. Remaining libraries** (including the `tipgrocery` package in editable mode):

```powershell
pip install -r requirements.txt
```

`requirements.txt` pins `numpy<2.4` because newer versions break the original code.

Jupyter kernel for the notebooks (installed into `.venv` itself, without touching the machine's Jupyter configuration):

```powershell
python -m ipykernel install --sys-prefix --name lab03 --display-name "Lab03 (.venv)"
```

In VS Code, select the "Lab03 (.venv)" kernel or the `.venv` interpreter. To run a notebook from the command line:

```powershell
python -m nbconvert --to notebook --execute --inplace --ExecutePreprocessor.kernel_name=lab03 notebooks/00_walkthrough_tip_adapter.ipynb
```

**5. Data:** download as described in [data/README.md](data/README.md).

The original OxfordPets server (robots.ox.ac.uk) is very slow (~130 KB/s, no parallel downloads). You can use
the fast.ai mirror on S3 instead (same images, same file names, ~2 MB/s), then take the `images/` and `annotations/` folders:

```powershell
curl.exe -L -o data/oxford-iiit-pet.tgz https://s3.amazonaws.com/fast-ai-imageclas/oxford-iiit-pet.tgz
```

```powershell
tar -xzf data/oxford-iiit-pet.tgz -C data; Move-Item data/oxford-iiit-pet/* data/oxford_pets/
```

The split file `split_zhou_OxfordPets.json` is still downloaded from the link in `third_party/Tip-Adapter/DATASET.md`.

## Running

Hyperparameters and seeds are in [configs/default.yaml](configs/default.yaml) and in each dataset's config.
Each run writes one result file to `results/runs/`.

### 1. Reproducing the paper's result (OxfordPets 16-shot, RN50)

Run the original code (~15 minutes on an RTX 5060); the log is written to `results/logs/original_oxford_pets.log`:

```powershell
.\scripts\reproduce\run_original.ps1
```

Parse that log into a result file in `results/runs/`:

```powershell
python scripts/reproduce/parse_original_log.py results/logs/original_oxford_pets.log
```

Run our pipeline with the same config (~2 minutes). The first command selects the Tip-Adapter-F epoch on val (our protocol),
the second selects it on test (the original code's practice, for comparison only):

```powershell
python scripts/reproduce/run_ours.py --config configs/oxford_pets.yaml
```

```powershell
python scripts/reproduce/run_ours.py --config configs/oxford_pets.yaml --select-on test --only-f
```

Also run seeds 2 and 3 to report mean ± standard deviation (add `--seed <s>` to both commands above), then generate the tables and figures:

```powershell
python scripts/make_tables.py
python scripts/reproduce/plot_reproduction.py
```

Results (test top-1 %), generated into `report/tables/reproduction.tex`; detailed analysis in `notebooks/01_reproduction.ipynb`:

| OxfordPets 16-shot, RN50 | Paper (`exp.log`) | Original code (seed 1) | Our pipeline (seed 1) | Our pipeline (seeds 1–3) |
|---|---|---|---|---|
| Zero-shot CLIP | 85.83 | 85.72 | 85.75 | 85.75 ± 0.00 |
| Tip-Adapter | 88.14 | 88.17 | 88.28 | 87.74 ± 0.79 |
| Tip-Adapter-F, epoch selected on test (original code's reporting) | 89.70 | 89.48 | 89.29 | 89.16 ± 0.14 |
| Tip-Adapter-F, epoch selected on val (our protocol) | – | – | 88.61 | 88.83 ± 0.26 |

### 2. Experiments on the new dataset (Grocery Store)

```powershell
python scripts/prepare_grocery.py
```

Main experiment: 4 methods × K = 1, 2, 4, 8, 16 × seeds 1, 2, 3 (60 runs, ~10 minutes on an RTX 5060).
Without `--seeds`, the script runs seed 1 only:

```powershell
python scripts/run_experiment.py --config configs/grocery.yaml --shots 1 2 4 8 16 --seeds 1 2 3
```

Ablation Study: 5 studies, by default K = 16, seeds 1, 2, 3 (54 runs, ~25 minutes; the `backbone` study also downloads ViT-B/16):

```powershell
foreach ($s in "alpha_beta", "prompt", "augment", "select_on", "backbone") { python scripts/run_ablation.py --config configs/grocery.yaml --study $s }
```

Collect results into the report's tables and figures and into `results/runs.csv`:

```powershell
python scripts/make_tables.py; python scripts/make_grocery_stats.py; python scripts/make_grocery_results.py; python scripts/make_ablation_results.py
```

Check that every TV3 number used in the report matches `results/`:

```powershell
python scripts/verify_tv3_report.py
```

Re-running on a different GPU may differ slightly from the committed numbers (we tried a fresh clone on an RTX 5060 against
TV3's RTX 3050 Laptop GPU: at most ~0.5 percentage points apart, within the standard deviation across seeds, with the same ranking of methods),
because CLIP's fp16 computation and Tip-Adapter-F training on GPU are not fully deterministic.

### 3. App

See [app/README.md](app/README.md). In short: start the backend with `uvicorn app.backend.main:app --port 8000` and the frontend with `npm run dev` in `app/frontend` (port 5173).

## Environment used

Machines used to run the experiments (details of each run are in the `env` field of `results/runs/*.json`).

| Item | Value |
|---|---|
| GPU | OxfordPets (TV2): NVIDIA GeForce RTX 5060 (8 GB); Grocery & Ablation (TV3): NVIDIA GeForce RTX 3050 Laptop GPU; App benchmark (TV4): NVIDIA GeForce RTX 3060 / Intel Core i5-14400F |
| CUDA / PyTorch | CUDA 12.8 / PyTorch 2.11.0 (`cu128`) |
| Python / numpy | 3.13.9 (TV2), 3.13.1 (TV3), 3.12.10 (TV4) / `numpy==2.3.5` |
| CLIP | OpenAI's `clip` package 1.0 (pip, from GitHub) |
| Operating system | Windows 11 Pro |
| Seed | 1 (mean reported over seeds 1, 2, 3) |

## Building the report

Requires MiKTeX or TeX Live (pdfLaTeX + BibTeX, with `latexmk`). MiKTeX's `latexmk` needs Perl; if it is not installed
(open a new terminal after installing):

```powershell
winget install StrawberryPerl.StrawberryPerl
```

Build the report:

```powershell
.\scripts\build_report.ps1
```

The PDF is written to `report/build/main.pdf`. Add `-Watch` to rebuild automatically whenever a file is saved.

## Submission (TV5)

```powershell
python scripts/make_submission.py
```

The script creates `submission/[Group-ID].zip` following section 4 of the assignment brief. Set `GROUP_ID` in the script before running it.
Checklist: [docs/checklist_nop_bai.md](docs/checklist_nop_bai.md).
