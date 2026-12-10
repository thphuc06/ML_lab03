"""Đóng gói file nộp theo mục 4 của đề. Chủ: TV5.

Chạy ở thư mục gốc repo, sau khi đã build report và có video:
    python scripts/make_submission.py

Tạo submission/[<GROUP_ID>].zip gồm:
    source/       src/, configs/, scripts/, notebooks/, app/ (bỏ node_modules, dist, store),
                  user_study/, data/README.md + data/splits/, results/
    README.md, requirements.txt, pyproject.toml
    report.pdf    từ report/build/main.pdf
    demo video    VIDEO_PATH (nếu video quá lớn thì để link trong links.txt)
    links.txt     link GitHub, link dataset, link video

Dataset (Grocery Store) KHÔNG đưa vào zip: dùng link gốc của tác giả (data/README.md).
Code gốc Tip-Adapter (third_party/) cũng không đưa vào: README ghi link và commit.
"""

import sys
import zipfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # console Windows mặc định cp1252

GROUP_ID = "Group-ID"  # TODO(TV5): điền Group ID thật, ví dụ "Group01"
GITHUB_URL = "https://github.com/thphuc06/ML_lab03"
DATA_URL = "https://github.com/marcusklasson/GroceryStoreDataset"
VIDEO_URL = ""  # TODO(TV5): link video nếu không đính kèm file
VIDEO_PATH = Path("submission/demo.mp4")  # TODO(TV5): đặt video ở đây nếu đính kèm

ROOT = Path(__file__).resolve().parents[1]
SKIP_PARTS = {"node_modules", "dist", "store", "__pycache__", ".ipynb_checkpoints", "build", ".venv"}
SOURCE_DIRS = ["src", "configs", "scripts", "notebooks", "app", "user_study", "results"]


def add_tree(zf: zipfile.ZipFile, src: Path, arc_prefix: str) -> None:
    for path in sorted(src.rglob("*")):
        if (
            path.is_file()
            and not SKIP_PARTS.intersection(path.parts)
            and not any(p.endswith(".egg-info") for p in path.parts)
            and path.name != ".gitkeep"
        ):
            zf.write(path, f"{arc_prefix}/{path.relative_to(src).as_posix()}")


def main() -> None:
    report_pdf = ROOT / "report" / "build" / "main.pdf"
    video = ROOT / VIDEO_PATH
    if not report_pdf.exists():
        raise SystemExit("Thiếu report/build/main.pdf. Chạy .\\scripts\\build_report.ps1 trước.")
    if not video.exists() and not VIDEO_URL:
        raise SystemExit("Thiếu video: đặt file ở VIDEO_PATH hoặc điền VIDEO_URL.")

    out = ROOT / "submission" / f"[{GROUP_ID}].zip"
    out.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for d in SOURCE_DIRS:
            add_tree(zf, ROOT / d, f"source/{d}")
        zf.write(ROOT / "data" / "README.md", "source/data/README.md")
        add_tree(zf, ROOT / "data" / "splits", "source/data/splits")
        for name in ("README.md", "requirements.txt", "pyproject.toml"):
            zf.write(ROOT / name, name)
            zf.write(ROOT / name, f"source/{name}")
        zf.write(report_pdf, "report.pdf")
        if video.exists():
            zf.write(video, f"demo{video.suffix}")
        zf.writestr(
            "links.txt",
            f"GitHub: {GITHUB_URL}\nDataset: {DATA_URL}\nVideo: {VIDEO_URL or 'đính kèm trong zip (demo.mp4)'}\n",
        )
    print(f"Đã tạo {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
