"""Kiểm chứng số trong report của TV3 (04b, 05b, 05c, 05d). Chủ: TV3.

    python scripts/verify_tv3_report.py

Tính lại từ dữ liệu gốc, KHÔNG dùng các script make_*:
    results/runs/*.json            kết quả từng lượt chạy (do run_experiment.py, run_ablation.py ghi)
    results/predictions/*.csv      top-3 từng ảnh test của lượt chính
    results/ablation/*.json        lưới accuracy trên val theo (alpha, beta)
    data/splits/grocery_produce.json
rồi so với macro \\gn{...} trong report/tables/*_numbers.tex. In OK hoặc LỆCH cho từng số.
"""

from __future__ import annotations

import csv
import json
import re
from itertools import product
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "report" / "tables"


def load_macros() -> dict[str, str]:
    macros = {}
    for name in ("grocery_numbers", "ablation_numbers", "grocery_stats_numbers"):
        text = (TABLES / f"{name}.tex").read_text(encoding="utf-8")
        macros.update(re.findall(r"\\csname gn@(.+?)\\endcsname\{(.*)\}", text))
    return macros


MACROS = load_macros()
problems = 0


def check(key: str, expected, note: str = "") -> None:
    """So macro với giá trị tính lại và làm tròn theo định dạng của report."""
    global problems
    shown = MACROS.get(key)
    if isinstance(expected, float):
        expected = f"{expected:.2f}"
    ok = shown == str(expected)
    problems += not ok
    print(f"  {'OK  ' if ok else 'LỆCH'} {key:38s} report={shown!s:>10}  tính lại={expected!s:>10}  {note}")


# ---------------------------------------------------------------- dữ liệu gốc
runs = [json.loads(p.read_text(encoding="utf-8")) for p in (ROOT / "results" / "runs").glob("*_TV3_grocery_*.json")]
main = [r for r in runs if r["tag"] == "main"]
SHORT = {"zero_shot": "zs", "tip_adapter": "tip", "tip_adapter_f": "tipf", "linear_probe": "lp"}


def mean(rows, metric):
    return statistics.mean(r["metrics"][metric] for r in rows)


def pick(rows, **match):
    return [r for r in rows if all(r[k] == v for k, v in match.items())]


print(f"Đọc {len(main)} lượt chính và {len(runs) - len(main)} lượt ablation của TV3.")
expected = set(product((1, 2, 4, 8, 16), SHORT, (1, 2, 3)))
actual = {(r["shots"], r["method"], r["seed"]) for r in main if r["backbone"] == "RN50"}
if actual != expected or len(main) != len(expected):
    sys.exit("Cần đủ 60 lượt chính RN50, mỗi cấu hình đúng một lượt.")
if len(runs) - len(main) != 54:
    sys.exit("Cần đủ 54 lượt ablation.")

# ---------------------------------------------------------------- 04b: thống kê dataset
print("\n[04b] Thống kê dataset (data/splits/grocery_produce.json)")
split = json.loads((ROOT / "data" / "splits" / "grocery_produce.json").read_text(encoding="utf-8"))
everything = [row for rows in split.values() for row in rows]
per_class = Counter(row[2] for row in everything)
for name in ("train", "val", "test"):
    check(f"ds-{name}", len(split[name]))
check("ds-total", len(everything))
check("ds-classes", len(per_class))
check("ds-fruit-classes", len({row[2] for row in everything if "/Fruit/" in "/" + row[0]}))
check("ds-veg-classes", len({row[2] for row in everything if "/Vegetables/" in "/" + row[0]}))
big, small = max(per_class, key=per_class.get), min(per_class, key=per_class.get)
check("ds-max-class", big), check("ds-max-count", per_class[big])
check("ds-min-class", small), check("ds-min-count", per_class[small])
check("ds-min-train", min(Counter(row[2] for row in split["train"]).values()))
check("ds-imbalance", f"{per_class[big] / per_class[small]:.0f}")

# ---------------------------------------------------------------- 05b: bảng chính
print("\n[05b] Kết quả chính: trung bình 3 seed trên test (results/runs, tag=main)")
for shot in (1, 2, 4, 8, 16):
    for method, short in SHORT.items():
        rows = pick(main, shots=shot, method=method)
        for key, metric in (("top1", "test_top1"), ("top3", "test_top3"), ("f1", "test_macro_f1")):
            check(f"{short}-k{shot}-{key}", mean(rows, metric))
            check(f"{short}-k{shot}-{key}-std", statistics.stdev(r["metrics"][metric] for r in rows))
        check(f"{short}-k{shot}-val-top1", mean(rows, "val_top1"))
        check(f"{short}-k{shot}-val-test-gap", mean(rows, "val_top1") - mean(rows, "test_top1"))
for shot in (2, 4, 8):
    leader = max(SHORT, key=lambda m: mean(pick(main, shots=shot, method=m), "test_top1"))
    print(f"  (kiểm câu chữ) K={shot}: phương pháp top-1 cao nhất là {leader}")
top3_leaders = {shot: max(SHORT, key=lambda m: mean(pick(main, shots=shot, method=m), "test_top3"))
                for shot in (1, 2, 4, 8, 16)}
print(f"  (kiểm câu chữ) top-3 cao nhất theo K: {top3_leaders}")
lp16, tf16 = pick(main, shots=16, method="linear_probe"), pick(main, shots=16, method="tip_adapter_f")
print(f"  (kiểm câu chữ) K=16 chênh LP - Tip-F = {mean(lp16, 'test_top1') - mean(tf16, 'test_top1'):.2f}, "
      f"std Tip-F = {statistics.stdev(r['metrics']['test_top1'] for r in tf16):.2f}")

print("\n[05b] Phân tích lỗi: Tip-Adapter-F, K=16, seed 1 (results/predictions)")
run = pick(main, shots=16, method="tip_adapter_f", seed=1)[0]
with (ROOT / "results" / "predictions" / f"{run['run_id']}.csv").open(encoding="utf-8", newline="") as f:
    preds = list(csv.DictReader(f))
errors = [p for p in preds if p["y_true"] != p["top1"]]
recovered = [p for p in errors if p["y_true"] in (p["top2"], p["top3"])]
check("test-images", len(preds)), check("err-total", len(errors))
check("err-recovered", len(recovered)), check("err-missed", len(errors) - len(recovered))
labels = Counter(p["y_true"] for p in preds)
pairs = sorted(Counter((p["y_true"], p["top1"]) for p in errors).items(),
               key=lambda pair: (-pair[1], pair[0]))[:4]
for i, ((truth, guess), n) in enumerate(pairs, 1):
    check(f"pair{i}-count", n, f"{truth} -> {guess}")
    check(f"pair{i}-total", labels[truth])

if sorted((p["path"], p["y_true"]) for p in preds) != sorted(
    (f"data/grocery_store/dataset/{path}", label) for path, _, label in split["test"]
):
    sys.exit("Đường dẫn hoặc nhãn trong CSV không khớp split test.")

# ---------------------------------------------------------------- 05c: ablation
print("\n[05c] Ablation: trung bình 3 seed trên test (tag=ablation_<study>)")
by = defaultdict(list)
for r in runs:
    if r["tag"].startswith("ablation_"):
        by[r["tag"], r["hparams"]["variant"], r["method"]].append(r)


def abl(study, variant, method):
    return mean(by[f"ablation_{study}", variant, method], "test_top1")


check("abl-prompt-gain-zs", abl("prompt", "grocery", "zero_shot") - abl("prompt", "grocery_plain", "zero_shot"))
check("abl-prompt-gain-tip", abl("prompt", "grocery", "tip_adapter") - abl("prompt", "grocery_plain", "tip_adapter"))
check("abl-augment-gain-top1", abl("augment", "augment_10", "tip_adapter") - abl("augment", "augment_1", "tip_adapter"))
f1 = {v: mean(by["ablation_augment", v, "tip_adapter"], "test_macro_f1") for v in ("augment_1", "augment_10")}
check("abl-augment-gain-f1", f1["augment_10"] - f1["augment_1"])
check("abl-selecton-gain", abl("select_on", "test", "tip_adapter_f") - abl("select_on", "val", "tip_adapter_f"))
check("abl-backbone-gain-zs", abl("backbone", "ViT-B/16", "zero_shot") - abl("backbone", "RN50", "zero_shot"))
for variant, short in (("RN50", "rn50"), ("ViT-B/16", "vitb16")):
    check(f"abl-backbone-{short}-tipf-over-zs",
          abl("backbone", variant, "tip_adapter_f") - abl("backbone", variant, "zero_shot"))
for group, rows in by.items():
    if sorted(r["seed"] for r in rows) != [1, 2, 3]:
        sys.exit(f"Thiếu hoặc trùng seed ablation: {group}")
test_selection = by["ablation_select_on", "test", "tip_adapter_f"]
if len(test_selection) != 3:
    sys.exit("Cần đủ 3 lượt Tip-Adapter-F chọn epoch trên test.")
selection_errors = [
    r["run_id"] for r in runs
    if (r["hparams"].get("select_on") == "test") != (r in test_selection)
    or bool(r["hparams"].get("test_used_for_selection")) != (r in test_selection)
]
for run_id in selection_errors:
    print(f"  LỆCH protocol chọn epoch: {run_id}")
problems += len(selection_errors)
print(f"  Lượt có cờ chọn epoch sai: {len(selection_errors)}")

print("\n[05c] Lưới alpha-beta trên val, K=16 (results/ablation)")
for method, short in (("tip_adapter", "tip"), ("tip_adapter_f", "tipf")):
    grids = [json.loads(p.read_text(encoding="utf-8"))
             for p in sorted((ROOT / "results" / "ablation").glob(f"alpha_beta_{method}_k16_s*.json"))]
    if len(grids) != 3:
        sys.exit(f"Cần đủ 3 lưới alpha-beta cho {method}.")
    for field in ("alpha", "beta"):
        check(f"abl-ab-{short}-{field}-min", min(g[field] for g in grids))
        check(f"abl-ab-{short}-{field}-max", max(g[field] for g in grids))
    near_alphas = [
        a for g in grids for row in g["grid"] for a, v in zip(g["alphas"], row)
        if v >= g["val_top1"] - 2
    ]
    share = statistics.mean(
        sum(v >= g["val_top1"] - 2 for row in g["grid"] for v in row) / sum(map(len, g["grid"])) for g in grids)
    check(f"abl-ab-{short}-near-share", f"{100 * share:.0f}", "% ô lưới cách đỉnh <= 2 điểm")
    check(f"abl-ab-{short}-near-alpha-min", min(near_alphas))
    check(f"abl-ab-{short}-near-alpha-max", max(near_alphas))
    check(f"abl-ab-{short}-grid-min", f"{statistics.mean(min(map(min, g['grid'])) for g in grids):.0f}")
    for g in grids:
        check("abl-ab-alpha-max-grid", max(g["alphas"]))
        check("abl-ab-beta-max-grid", max(g["betas"]))
        check("abl-ab-grid-size", fr"{len(g['alphas'])} \times {len(g['betas'])}")

for name in ("04b_new_dataset", "05b_new_dataset_results", "05c_ablation", "05d_discussion"):
    section = (ROOT / "report" / "sections" / f"{name}.tex").read_text(encoding="utf-8")
    section = re.sub(r"(?<!\\)%[^\n]*", "", section)
    for key in sorted(set(re.findall(r"\\gn\{([^}]+)\}", section)) - MACROS.keys()):
        print(f"  LỆCH {name}: thiếu macro {key}")
        problems += 1

print(f"\n{'Tất cả khớp.' if problems == 0 else f'Có {problems} chỗ LỆCH, xem các dòng LỆCH ở trên.'}")
sys.exit(1 if problems else 0)
