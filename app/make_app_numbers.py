"""Sinh macro số liệu của app cho phần chữ của report (mục VI). Chủ: TV4.

    python app/make_app_numbers.py

Đọc results/app_threshold.json (app/calibrate_threshold.py) và results/app_speed.json (app/benchmark_speed.py),
ghi report/tables/app_numbers.tex. Trong report dùng \\appnum{<khoá>}, ví dụ "threshold of \\appnum{thr}",
thay cho việc gõ số tay (docs/quy_uoc.md mục 4): chạy lại script là chữ cập nhật theo kết quả mới.
Gõ sai khoá thì PDF hiện "??" đỏ thay vì im lặng in rỗng. Mỗi file .tex muốn dùng thì nạp:

    \\IfFileExists{tables/app_numbers.tex}{\\input{tables/app_numbers.tex}}{%
      \\providecommand{\\appnum}[1]{\\textbf{\\textcolor{red}{??}}}}

Thiếu file kết quả nào thì bỏ qua nhóm khoá đó (in cảnh báo). Danh sách khoá in ra khi chạy.
Đơn vị: % cho tỉ lệ, ms cho thời gian (trung vị; khoá có đuôi P95 là phân vị 95), "x" cho tỉ số.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THRESHOLD_JSON = ROOT / "results" / "app_threshold.json"
SPEED_JSON = ROOT / "results" / "app_speed.json"
OUT = ROOT / "report" / "tables" / "app_numbers.tex"


def ms(value: float) -> str:
    """Cùng cách làm tròn với bảng app_speed (scripts/make_tables.py): <1 ms 3 số lẻ, <100 ms 1 số lẻ, còn lại 0."""
    digits = 3 if value < 1 else 1 if value < 100 else 0
    return f"{value:.{digits}f}"


def pct(value: float) -> str:
    return f"{value:.1f}"


def ratio(a: float, b: float) -> str:
    return f"{a / b:.1f}"


def _count(x: float) -> int:
    """Số đếm suy ra từ tỉ lệ phải là số nguyên (sai số làm tròn float rất nhỏ); lệch thì dừng thay vì in số sai."""
    n = round(x)
    if abs(x - n) > 1e-6:
        raise SystemExit(f"Số đếm suy ra không nguyên ({x}): kiểm lại results/app_threshold.json.")
    return n


def series(items: list[str]) -> str:
    """Liệt kê kiểu tiếng Anh (Mỹ) cho phần chữ: "a", "a and b", "a, b, and c"."""
    if len(items) <= 2:
        return " and ".join(items)
    return ", ".join(items[:-1]) + ", and " + items[-1]


def hardware_name(text: str) -> str:
    """Tên phần cứng đọc từ máy -> tên in trong report: bỏ ký hiệu (R), (TM) và đuôi xung nhịp.
    Ví dụ "Intel(R) Core(TM) i5-14400F" -> "Intel Core i5-14400F"."""
    text = re.sub(r"\((R|TM)\)", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s+CPU\s*@.*$", "", text)
    return re.sub(r"\s+", " ", text).strip()


def tex_escape(text: str) -> str:
    for char, repl in (("\\", r"\textbackslash{}"), ("&", r"\&"), ("%", r"\%"), ("$", r"\$"), ("#", r"\#"),
                       ("_", r"\_"), ("{", r"\{"), ("}", r"\}"), ("~", r"\textasciitilde{}"), ("^", r"\^{}")):
        text = text.replace(char, repl)
    return text


def threshold_numbers(r: dict) -> dict[str, str]:
    """Ngưỡng "không chắc": chọn trên val, báo trên test một lần, và ảnh ngoài danh mục."""
    val, test = r["val"], r["test"]
    curve = r["val_curve"]
    # Số ca cần cảnh báo (nhãn đúng ngoài top-3). Test: = số ảnh trượt top-3 khi không dùng ngưỡng.
    n_test_events = _count(r["n_test"] * (100.0 - r["test_no_threshold"]["top3"]) / 100.0)
    out = {
        "thr": f"{r['threshold']:.2f}",
        "thrValN": str(r["n_val"]),
        "thrTestN": str(r["n_test"]),
        "thrValAlert": pct(val["alert_rate"]),
        "thrValRecall": pct(val["recall"]),
        "thrValFalse": pct(val["false_alert"]),
        "thrTestAlert": pct(test["alert_rate"]),
        "thrTestRecall": pct(test["recall"]),
        "thrTestFalse": pct(test["false_alert"]),
        "thrTestEvents": str(n_test_events),
        "thrTestCaught": str(_count(n_test_events * test["recall"] / 100.0)),
        "thrTestTopThreeConfident": pct(test["top3_confident"]),
        "thrTestTopOneConfident": pct(test["top1_confident"]),
        "appTestTopOne": f"{r['test_no_threshold']['top1']:.2f}",
        "appTestTopThree": f"{r['test_no_threshold']['top3']:.2f}",
        "thrTies": series([f"{c['threshold']:.2f}" for c in curve if abs(c["j"] - val["j"]) < 1e-9]),
        # alpha, beta của danh mục (chọn trên val ở lượt Tip-Adapter chính của TV3: 16-shot, seed 1)
        "appAlpha": f"{r['catalog']['alpha']:.2f}",
        "appBeta": f"{r['catalog']['beta']:.2f}",
    }
    # Val: JSON chỉ có tỉ lệ, suy số ca từ ba tỉ lệ ở ngưỡng đã chọn:
    #   alert = (ca*recall + (n - ca)*false) / n   =>   ca = n*(alert - false) / (recall - false)
    if val["recall"] != val["false_alert"]:
        events = _count(r["n_val"] * (val["alert_rate"] - val["false_alert"]) / (val["recall"] - val["false_alert"]))
        out["thrValEvents"] = str(events)
        out["thrValCaught"] = str(_count(events * val["recall"] / 100.0))
    if "ood_test" in r:
        out["oodN"] = str(r["ood_test"]["n"])
        out["oodAlert"] = pct(r["ood_test"]["alert_rate"])
    return out


def speed_numbers(r: dict) -> dict[str, str]:
    """Tốc độ: dự đoán, thêm món, train lại linear probe (trung vị và p95, ms)."""
    out = {
        "gpu": tex_escape(hardware_name(r["env"].get("gpu", "--"))),
        "cpu": tex_escape(hardware_name(r["env"].get("cpu", "--"))),
        "python": tex_escape(r["env"].get("python", "--")),
        "torch": tex_escape(r["env"].get("torch", "--").split("+")[0]),   # "2.11.0+cu128" -> "2.11.0"
        "cuda": tex_escape(r["env"].get("cuda", "--")),
        "nProducts": str(r["catalog"]["n_products"]),
        "nKeys": str(r["catalog"]["n_keys"]),
        "nPredImages": str(r["settings"]["n_predict_images"]),
        "augmentEpoch": str(r["settings"]["augment_epoch"]),
        "repeatsAdd": str(r["settings"]["repeats_add"]),
    }
    names = {"cuda": "Gpu", "cpu": "Cpu"}
    words = {"4": "Four", "8": "Eight", "16": "Sixteen"}   # tên macro LaTeX không nên có chữ số
    lp = r["linear_probe_retrain"]
    out["lpTrainN"] = str(lp["n_train"])
    out["lpClasses"] = str(lp["n_classes"])
    out["lpNewImages"] = str(lp["n_new_images"])
    out["lpC"] = f"{lp['C']:g}"
    for dev, d in names.items():
        pred = r["predict"].get(dev)
        if pred is None:
            continue
        for method, m in (("zero_shot", "ZeroShot"), ("tip_adapter", "Tip")):
            out[f"pred{m}{d}"] = ms(pred["end_to_end"][method]["median_ms"])
            out[f"pred{m}{d}P95"] = ms(pred["end_to_end"][method]["p95_ms"])
        s = pred["scoring_only"]
        out[f"cacheStep{d}"] = f"{s['tip_adapter']['median_ms'] - s['zero_shot']['median_ms']:.3f}"
        for k, v in r["add_product"][dev].items():
            out[f"add{words.get(k, k)}{d}"] = ms(v["median_ms"])
            out[f"add{words.get(k, k)}{d}P95"] = ms(v["p95_ms"])
        for k, v in r.get("add_product_single_view", {}).get(dev, {}).items():
            out[f"addOneView{words.get(k, k)}{d}"] = ms(v["median_ms"])
        fixed, search = lp["total_fixed_C"][dev]["median_ms"], lp["total_with_C_search"][dev]["median_ms"]
        out[f"lpFixed{d}"] = ms(fixed)
        out[f"lpSearch{d}"] = ms(search)
        # Tỉ số dùng trong phần chữ, so ở cùng 16 ảnh (hoặc số ảnh lớn nhất đã đo).
        k_max = str(max(int(k) for k in r["add_product"][dev]))
        add_max = r["add_product"][dev][k_max]["median_ms"]
        out[f"addVsLpFixed{d}"] = ratio(add_max, fixed)
        single = r.get("add_product_single_view", {}).get(dev, {}).get(k_max)
        if single:
            out[f"oneViewSpeedup{d}"] = ratio(add_max, single["median_ms"])
    return out


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")   # console Windows mặc định cp1252
    numbers: dict[str, str] = {}
    for path, fn in ((THRESHOLD_JSON, threshold_numbers), (SPEED_JSON, speed_numbers)):
        if path.exists():
            numbers.update(fn(json.loads(path.read_text(encoding="utf-8"))))
        else:
            print(f"[cảnh báo] chưa có {path.relative_to(ROOT)}: bỏ qua nhóm số này.", file=sys.stderr)
    if not numbers:
        raise SystemExit("Không có file kết quả nào của app: chạy calibrate_threshold.py, benchmark_speed.py trước.")

    lines = [
        "% Sinh bởi app/make_app_numbers.py (TV4) từ results/app_threshold.json, results/app_speed.json. Không sửa tay.",
        "% Dùng: \\appnum{<khoá>}. Khoá không tồn tại -> ?? đỏ.",
        "\\providecommand{\\appnum}[1]{\\ifcsname app@#1\\endcsname\\csname app@#1\\endcsname"
        "\\else\\textbf{\\textcolor{red}{??}}\\fi}",
    ]
    lines += [f"\\expandafter\\def\\csname app@{k}\\endcsname{{{v}}}" for k, v in numbers.items()]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    width = max(len(k) for k in numbers)
    for k, v in numbers.items():
        print(f"  \\appnum{{{k}}}{' ' * (width - len(k))}  {v}")
    print(f"-> {OUT.relative_to(ROOT)} ({len(numbers)} khoá)")


if __name__ == "__main__":
    main()
