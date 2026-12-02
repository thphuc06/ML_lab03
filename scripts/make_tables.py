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


def _tex_escape(text: str) -> str:
    """Thoát ký tự đặc biệt của LaTeX trong chuỗi lấy từ máy (tên GPU, CPU)."""
    for char, repl in [("\\", r"\textbackslash{}"), ("&", r"\&"), ("%", r"\%"), ("$", r"\$"),
                       ("#", r"\#"), ("_", r"\_"), ("{", r"\{"), ("}", r"\}")]:
        text = text.replace(char, repl)
    return text


def _ms(s: dict | None) -> str:
    """Ô bảng tốc độ: 'trung vị (p95)' tính bằng ms; số nhỏ giữ thêm chữ số thập phân."""
    if s is None:
        return "--"
    med, p95 = s["median_ms"], s["p95_ms"]
    digits = 3 if med < 1 else 1 if med < 100 else 0
    return f"{med:.{digits}f} ({p95:.{digits}f})"


def table_app_speed(src: Path = ROOT / "results" / "app_speed.json", out_dir: Path = TABLES) -> None:
    """Bảng VI.D (TV4): thời gian dự đoán, thêm món và train lại linear probe, từ app/benchmark_speed.py."""
    data = json.loads(src.read_text(encoding="utf-8"))
    pred, add, lp = data["predict"], data["add_product"], data["linear_probe_retrain"]
    devices = ("cuda", "cpu")   # cột GPU, CPU; thiết bị nào không đo thì ô là "--"

    def cache_step(device: str) -> str:
        """Riêng bước cache: thời gian tính điểm của Tip-Adapter trừ của zero-shot, trên vector đã mã hoá."""
        s = _dig(pred.get(device), ("scoring_only",))
        return "--" if s is None else f"{s['tip_adapter']['median_ms'] - s['zero_shot']['median_ms']:.3f}"

    lines = [r"\begin{tabular}{@{}lrr@{}}", r"\toprule",
             r"Operation & GPU & CPU \\", r"\midrule"]
    for name, method in [("Prediction, zero-shot CLIP", "zero_shot"), ("Prediction, Tip-Adapter", "tip_adapter")]:
        cells = [_ms(_dig(pred.get(d), ("end_to_end", method))) for d in devices]
        lines.append(f"{name} & {cells[0]} & {cells[1]} \\\\")
    lines.append(rf"\quad cache step only$^{{a}}$ & {cache_step('cuda')} & {cache_step('cpu')} \\")
    lines.append(r"\midrule")
    settings = data["settings"]
    for k in settings["add_shots"]:
        cells = [_ms(_dig(add.get(d), (str(k),))) for d in devices]
        lines.append(f"Add a product, {k} images & {cells[0]} & {cells[1]} \\\\")
    k_max = str(max(settings["add_shots"]))
    single = data.get("add_product_single_view", {})
    cells = [_ms(_dig(single.get(d), (k_max,))) for d in devices]
    lines.append(rf"\quad {k_max} images, one view$^{{b}}$ & {cells[0]} & {cells[1]} \\")
    lines.append(r"\midrule")
    k_lp = settings["linear_probe_new_images"]
    for label, key in [("fixed", "total_fixed_C"), ("search", "total_with_C_search")]:
        cells = [_ms(_dig(lp.get(key), (d,))) for d in devices]
        lines.append(rf"Linear probe, {k_lp} images, {label} $C$$^{{c}}$ & {cells[0]} & {cells[1]} \\")
    env, cat = data["env"], data["catalog"]
    note = (f"Milliseconds, median (95th percentile). GPU: {_tex_escape(env.get('gpu', '--'))}; "
            f"CPU: {_tex_escape(env.get('cpu', '--'))}. Catalogue of {cat['n_products']} products "
            f"({cat['n_keys']} cached images). Prediction covers preprocessing, CLIP encoding and the cache, "
            f"not upload or image decoding. Adding a product (as in the app) averages "
            f"{settings['augment_epoch']} augmented views per image and involves no training. "
            f"$^{{a}}$Median extra time of the cache over zero-shot scoring, on already encoded features. "
            f"$^{{b}}$One view per image instead of {settings['augment_epoch']} augmented views. "
            f"$^{{c}}$Time until a new product is recognised by a conventionally trained classifier: encode its "
            f"images once, then retrain logistic regression (scikit-learn, CPU) on {lp['n_train']} few-shot "
            f"features of {lp['n_classes']} classes, with a fixed $C$ or a search over "
            f"{len(lp['c_grid'])} values on the validation set.")
    lines += [r"\bottomrule",
              r"\multicolumn{3}{@{}p{0.95\linewidth}@{}}{\footnotesize " + note + "}",
              r"\end{tabular}"]
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / "app_speed.tex"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"-> {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}")


def _dig(d: dict | None, keys) -> dict | None:
    """d[k1][k2]... hoặc None nếu thiếu khoá nào."""
    for key in keys:
        if not isinstance(d, dict) or key not in d:
            return None
        d = d[key]
    return d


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
    if (ROOT / "results" / "app_speed.json").exists():   # TV4: python app/benchmark_speed.py sinh file này
        table_app_speed()


if __name__ == "__main__":
    main()
