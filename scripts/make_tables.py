"""Gom results/runs/*.json thành bảng cho report và Google Sheet. Chủ: TV2 viết khung, ai cần bảng thì thêm hàm.

    python scripts/make_tables.py

Đầu ra:
    results/runs.csv              tất cả lần chạy, một dòng một lần chạy (import vào Google Sheet)
    report/tables/<tên>.tex       chỉ phần tabular, report chèn bằng \\inputtable{<tên>}

Số trong report KHÔNG chép tay: chạy lại script là bảng cập nhật.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # console Windows mặc định cp1252


def load_runs() -> pd.DataFrame:
    rows = []
    for path in sorted((ROOT / "results" / "runs").glob("*.json")):
        rec = json.loads(path.read_text(encoding="utf-8"))
        flat = {k: v for k, v in rec.items() if not isinstance(v, dict)}
        for group in ("hparams", "metrics", "timing"):
            flat.update({f"{group}.{k}": v for k, v in rec.get(group, {}).items()})
        flat["gpu"] = rec.get("env", {}).get("gpu", "")
        rows.append(flat)
    return pd.DataFrame(rows)


def main() -> None:
    runs = load_runs()
    out = ROOT / "results" / "runs.csv"
    runs.to_csv(out, index=False)
    print(f"{len(runs)} lần chạy -> {out.relative_to(ROOT)}")
    # TODO(TV2): bảng tái lập (tables/reproduction.tex)
    # TODO(TV3): bảng so sánh phương pháp (tables/grocery_main.tex), bảng ablation (tables/ablation_*.tex)
    # TODO(TV4): bảng tốc độ (tables/app_speed.tex)


if __name__ == "__main__":
    main()
