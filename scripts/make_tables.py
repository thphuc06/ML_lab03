"""Gom results/runs/*.json thành bảng cho report và Google Sheet. Chủ: TV2 viết khung, ai cần bảng thì thêm hàm.

    python scripts/make_tables.py

Đầu ra:
    results/runs.csv              tất cả lần chạy, một dòng một lần chạy (import vào Google Sheet)
    report/tables/<tên>.tex       chỉ phần tabular, report chèn bằng \\inputtable{<tên>}

Số trong report KHÔNG chép tay: chạy lại script là bảng cập nhật.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "report" / "tables"
sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # console Windows mặc định cp1252


def load_runs() -> pd.DataFrame:
    rows = []
    for path in sorted((ROOT / "results" / "runs").glob("*.json")):
        rec = json.loads(path.read_text(encoding="utf-8"))
        flat = {k: v for k, v in rec.items() if not isinstance(v, dict)}
        for group in ("hparams", "metrics", "timing"):
            flat.update({f"{group}.{k}": v for k, v in rec.get(group, {}).items() if not isinstance(v, (list, dict))})
        flat["gpu"] = rec.get("env", {}).get("gpu", "")
        rows.append(flat)
    return pd.DataFrame(rows)


def paper_log(dataset: str, shots: int) -> dict[str, float]:
    """Số tác giả ghi trong third_party/Tip-Adapter/exp.log: zero-shot và các dòng Tip, Tip-F theo số shot."""
    text = (ROOT / "third_party" / "Tip-Adapter" / "exp.log").read_text(encoding="utf-8")
    block = re.search(rf"^{dataset}: ([\d.]+)\s*\n\s*\n\s*([\d\s]+)\n(.*?)(?:\n\s*\n|\Z)", text, re.M | re.S)
    shot_cols = [int(x) for x in block.group(2).split()]
    out = {"zero_shot": float(block.group(1))}
    for line in block.group(3).splitlines():
        name, *vals = line.split()
        out[name] = float(vals[shot_cols.index(shots)])
    return out


def latest(runs: pd.DataFrame, **match) -> pd.Series | None:
    sel = runs
    for key, value in match.items():
        sel = sel[sel[key] == value]
    return None if sel.empty else sel.sort_values("run_id").iloc[-1]


def fmt(x) -> str:
    return "--" if x is None or pd.isna(x) else f"{x:.2f}"


def table_reproduction(runs: pd.DataFrame, dataset: str = "oxford_pets", shots: int = 16) -> None:
    """Bảng V.A: số trong exp.log của tác giả, code gốc chạy lại, pipeline của nhóm (test top-1 %)."""
    paper = paper_log(dataset, shots)
    orig = dict(tag="original_code", dataset=dataset, shots=shots)
    ours = dict(tag="reproduce", dataset=dataset, shots=shots)
    o_zs, o_tip, o_f = (latest(runs, method=m, **orig) for m in ("zero_shot", "tip_adapter", "tip_adapter_f"))
    u_zs, u_tip = (latest(runs, method=m, **ours) for m in ("zero_shot", "tip_adapter"))
    u_f_val = latest(runs, method="tip_adapter_f", **{"hparams.select_on": "val"}, **ours)
    u_f_test = latest(runs, method="tip_adapter_f", **{"hparams.select_on": "test"}, **ours)
    get = lambda r, col: None if r is None or col not in r else r[col]
    rows = [
        ("Zero-shot CLIP", paper["zero_shot"], get(o_zs, "metrics.test_top1"), get(u_zs, "metrics.test_top1")),
        ("Tip-Adapter", paper.get("Tip"), get(o_tip, "metrics.test_top1"), get(u_tip, "metrics.test_top1")),
        ("Tip-Adapter-F$^{a}$", paper.get("Tip-F"), get(o_f, "metrics.test_top1_original_style"),
         get(u_f_test, "metrics.test_top1_original_style")),
        ("Tip-Adapter-F$^{b}$", None, None, get(u_f_val, "metrics.test_top1")),
    ]
    lines = [r"\begin{tabular}{@{}lccc@{}}", r"\toprule",
             r"Method & Paper log & Original code & Our pipeline \\", r"\midrule"]
    lines += [f"{name} & {fmt(p)} & {fmt(o)} & {fmt(u)} \\\\" for name, p, o, u in rows]
    lines += [r"\bottomrule",
              r"\multicolumn{4}{@{}p{0.95\linewidth}@{}}{\footnotesize $^{a}$Epoch selected on the test set and "
              r"reported as in the original code. $^{b}$Epoch, $\alpha$, $\beta$ selected on the validation set only.}",
              r"\end{tabular}"]
    TABLES.mkdir(parents=True, exist_ok=True)
    (TABLES / "reproduction.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("-> report/tables/reproduction.tex")


def main() -> None:
    runs = load_runs()
    out = ROOT / "results" / "runs.csv"
    runs.to_csv(out, index=False)
    print(f"{len(runs)} lần chạy -> {out.relative_to(ROOT)}")
    if runs.empty:
        return
    if {"reproduce", "original_code"} <= set(runs["tag"]):
        table_reproduction(runs)
    # TODO(TV3): bảng so sánh phương pháp (tables/grocery_main.tex), bảng ablation (tables/ablation_*.tex)
    # TODO(TV4): bảng tốc độ (tables/app_speed.tex)


if __name__ == "__main__":
    main()
