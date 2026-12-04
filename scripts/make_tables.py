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
if hasattr(sys.stdout, "reconfigure"):  # không có trong Jupyter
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


def mean_std(runs: pd.DataFrame, col: str, **match) -> tuple[float, float, int] | None:
    """Trung bình và độ lệch chuẩn mẫu (ddof=1) của cột col qua các seed; mỗi seed lấy lần chạy mới nhất."""
    sel = runs
    for key, value in match.items():
        if key not in sel:
            return None
        sel = sel[sel[key] == value]
    if sel.empty or col not in sel:
        return None
    vals = sel.sort_values("run_id").groupby("seed")[col].last().dropna()
    if vals.empty:
        return None
    return float(vals.mean()), float(vals.std(ddof=1)) if len(vals) > 1 else 0.0, len(vals)


def fmt_ms(x) -> str:
    return "--" if x is None else rf"{x[0]:.2f} $\pm$ {x[1]:.2f}"


def table_reproduction(runs: pd.DataFrame, dataset: str = "oxford_pets", shots: int = 16) -> None:
    """Bảng V.A (test top-1 %): số trong exp.log của tác giả, code gốc chạy lại (seed 1),
    pipeline nhóm seed 1 (cùng bộ ảnh mẫu với code gốc) và trung bình ± std qua các seed.

    Sinh thêm report/tables/reproduction_values.tex: macro \repro{<khoá>} cho số trong phần chữ V.A,
    để không chép số tay vào report.
    """
    paper = paper_log(dataset, shots)
    orig = dict(tag="original_code", dataset=dataset, shots=shots)
    ours = dict(tag="reproduce", dataset=dataset, shots=shots)
    o_zs, o_tip, o_f = (latest(runs, method=m, **orig) for m in ("zero_shot", "tip_adapter", "tip_adapter_f"))
    s1 = dict(ours, seed=1)
    u_zs, u_tip = (latest(runs, method=m, **s1) for m in ("zero_shot", "tip_adapter"))
    u_f_val = latest(runs, method="tip_adapter_f", **{"hparams.select_on": "val"}, **s1)
    u_f_test = latest(runs, method="tip_adapter_f", **{"hparams.select_on": "test"}, **s1)
    f_val = dict(method="tip_adapter_f", **{"hparams.select_on": "val"}, **ours)
    f_test = dict(method="tip_adapter_f", **{"hparams.select_on": "test"}, **ours)
    m_zs = mean_std(runs, "metrics.test_top1", method="zero_shot", **ours)
    m_tip = mean_std(runs, "metrics.test_top1", method="tip_adapter", **ours)
    m_f_test = mean_std(runs, "metrics.test_top1_original_style", **f_test)
    m_f_val = mean_std(runs, "metrics.test_top1", **f_val)
    get = lambda r, col: None if r is None or col not in r else r[col]
    rows = [
        ("Zero-shot CLIP", paper["zero_shot"], get(o_zs, "metrics.test_top1"), get(u_zs, "metrics.test_top1"), m_zs),
        ("Tip-Adapter", paper.get("Tip"), get(o_tip, "metrics.test_top1"), get(u_tip, "metrics.test_top1"), m_tip),
        ("Tip-Adapter-F$^{a}$", paper.get("Tip-F"), get(o_f, "metrics.test_top1_original_style"),
         get(u_f_test, "metrics.test_top1_original_style"), m_f_test),
        ("Tip-Adapter-F$^{b}$", None, None, get(u_f_val, "metrics.test_top1"), m_f_val),
    ]
    n_seeds = max((m[2] for *_, m in rows if m is not None), default=0)
    lines = [r"\begin{tabular}{@{}lcccc@{}}", r"\toprule",
             r" & Authors' & Original & Ours & Ours \\",
             rf"Method & log & code & (seed 1) & ({n_seeds} seeds) \\", r"\midrule"]
    lines += [f"{name} & {fmt(p)} & {fmt(o)} & {fmt(u)} & {fmt_ms(m)} \\\\" for name, p, o, u, m in rows]
    lines += [r"\bottomrule",
              r"\multicolumn{5}{@{}p{0.97\linewidth}@{}}{\footnotesize $^{a}$Epoch selected on the test set and "
              r"reported as in the original code. $^{b}$Epoch, $\alpha$, $\beta$ selected on the validation set only. "
              rf"Last column: mean $\pm$ sample standard deviation over seeds 1--{n_seeds}.}}",
              r"\end{tabular}"]
    TABLES.mkdir(parents=True, exist_ok=True)
    (TABLES / "reproduction.tex").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("-> report/tables/reproduction.tex")

    # Số cho phần chữ của V.A
    vals: dict[str, str] = {"nSeeds": str(n_seeds)}

    def put(key: str, x, digits: int = 2) -> None:
        if x is not None and not pd.isna(x):
            vals[key] = f"{x:.{digits}f}"

    for key, m in [("zs", m_zs), ("tip", m_tip), ("fTest", m_f_test), ("fVal", m_f_val)]:
        if m is not None:
            put(f"{key}Mean", m[0])
            put(f"{key}Std", m[1])
    if m_f_test is not None and m_f_val is not None:
        put("fGap", m_f_test[0] - m_f_val[0])        # mức lạc quan khi chọn epoch theo test
    if m_f_val is not None and m_tip is not None:
        put("fGain", m_f_val[0] - m_tip[0])          # Tip-Adapter-F (val) hơn Tip-Adapter
    put("paperZs", paper["zero_shot"])
    put("paperTip", paper.get("Tip"))
    put("paperF", paper.get("Tip-F"))
    put("origTip", get(o_tip, "metrics.test_top1"))
    put("origF", get(o_f, "metrics.test_top1_original_style"))
    put("oursTip", get(u_tip, "metrics.test_top1"))
    put("oursFTest", get(u_f_test, "metrics.test_top1_original_style"))
    put("oursFTestResearch", get(u_f_test, "metrics.test_top1"))
    put("oursFVal", get(u_f_val, "metrics.test_top1"))
    if u_tip is not None:
        put("oursTipAlpha", u_tip["hparams.alpha"])
        put("oursTipBeta", u_tip["hparams.beta"])
    for key, col, sel in [("tipTopThree", "metrics.test_top3", dict(method="tip_adapter", **ours)),
                          ("fValTopThree", "metrics.test_top3", f_val),
                          ("zsTopThree", "metrics.test_top3", dict(method="zero_shot", **ours)),
                          ("fValMacroFOne", "metrics.test_macro_f1", f_val),
                          ("cacheSec", "timing.cache_build_s", dict(method="tip_adapter", **ours)),
                          ("trainSec", "timing.train_s", f_val),
                          ("adapterUs", "timing.adapter_us_per_img", dict(method="tip_adapter", **ours))]:
        m = mean_std(runs, col, **sel)
        if m is not None:
            put(key, m[0], 1 if key in ("cacheSec", "trainSec") else 2)
    tip_seeds = runs[(runs["method"] == "tip_adapter") & (runs["tag"] == "reproduce") & (runs["dataset"] == dataset)]
    if not tip_seeds.empty:
        per_seed = tip_seeds.sort_values("run_id").groupby("seed")["metrics.test_top1"].last()
        put("tipMin", per_seed.min())
        put("tipMax", per_seed.max())
        vals["tipMinSeed"] = str(int(per_seed.idxmin()))
    out = [r"% Sinh bởi scripts/make_tables.py (table_reproduction). Không sửa tay.",
           r"\providecommand{\repro}[1]{\csname repro@#1\endcsname}"]
    out += [rf"\expandafter\def\csname repro@{k}\endcsname{{{v}}}" for k, v in sorted(vals.items())]
    (TABLES / "reproduction_values.tex").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("-> report/tables/reproduction_values.tex")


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
