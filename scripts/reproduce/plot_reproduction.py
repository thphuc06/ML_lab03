"""Hình cho report V.A: accuracy theo epoch khi train Tip-Adapter-F, mỗi seed một đường. Chủ: TV2.

    python scripts/reproduce/plot_reproduction.py

Đọc lịch sử train (hparams.history) của các lần chạy tip_adapter_f chọn epoch theo val (tag reproduce),
vẽ 2 khung: val top-1 và test top-1 theo epoch. Trên khung test đánh dấu
  o  epoch chọn theo val (cách nhóm dùng)
  x  epoch có test cao nhất (cách code gốc chọn)
Khoảng cách giữa hai điểm này là mức "lạc quan" khi chọn epoch bằng tập test.

Đầu ra: report/figures/reproduction/tipf_epochs.pdf (report chèn bằng \\resultfig{reproduction/tipf_epochs}{...}).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "report" / "figures" / "reproduction" / "tipf_epochs.pdf"
COLORS = ["#257de0", "#f47230", "#00b894"]  # thứ tự cố định theo seed 1, 2, 3
if hasattr(sys.stdout, "reconfigure"):  # không có trong Jupyter
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def load_histories(dataset: str = "oxford_pets", shots: int = 16) -> dict[int, list[dict]]:
    """seed -> history của lần chạy Tip-Adapter-F (select_on val) mới nhất."""
    out: dict[int, list[dict]] = {}
    for path in sorted((ROOT / "results" / "runs").glob("*.json")):  # tên file bắt đầu bằng thời gian
        rec = json.loads(path.read_text(encoding="utf-8"))
        hp = rec.get("hparams", {})
        if (rec["tag"], rec["method"], rec["dataset"], rec["shots"], hp.get("select_on")) == \
                ("reproduce", "tip_adapter_f", dataset, shots, "val") and hp.get("history"):
            out[rec["seed"]] = hp["history"]
    return dict(sorted(out.items()))


def main() -> None:
    hist = load_histories()
    if not hist:
        sys.exit("Chưa có lần chạy Tip-Adapter-F nào: chạy scripts/reproduce/run_ours.py trước.")
    plt.rcParams.update({"font.size": 7, "font.family": "serif", "axes.linewidth": 0.5,
                         "xtick.major.width": 0.5, "ytick.major.width": 0.5, "pdf.fonttype": 42})
    fig, (ax_val, ax_test) = plt.subplots(1, 2, figsize=(3.5, 1.75), sharex=True)
    for i, (seed, h) in enumerate(hist.items()):
        ep = [r["epoch"] + 1 for r in h]
        val = [r["val_top1"] for r in h]
        test = [r["test_top1"] for r in h]
        style = dict(color=COLORS[i], lw=1.0)
        ax_val.plot(ep, val, label=f"seed {seed}", **style)
        ax_test.plot(ep, test, **style)
        k_val = max(range(len(val)), key=val.__getitem__)    # epoch đầu tiên đạt val cao nhất, như pipeline
        k_test = max(range(len(test)), key=test.__getitem__)
        ax_test.plot(ep[k_val], test[k_val], "o", ms=4, mfc="white", mec=COLORS[i], mew=1.0)
        ax_test.plot(ep[k_test], test[k_test], "x", ms=4.5, color=COLORS[i], mew=1.2)
        print(f"seed {seed}: chọn theo val -> epoch {ep[k_val]}, test {test[k_val]:.2f} | "
              f"tốt nhất trên test -> epoch {ep[k_test]}, test {test[k_test]:.2f}")
    for ax, title in [(ax_val, "Validation"), (ax_test, "Test")]:
        ax.set_title(title, fontsize=7, pad=3)
        ax.set_xlabel("Epoch")
        ax.grid(True, lw=0.3, color="#d9d9d9")
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_xticks([1, 5, 10, 15, 20])
    ax_val.set_ylabel("Top-1 accuracy (%)")
    ax_val.legend(frameon=False, fontsize=6, loc="lower right", handlelength=1.2)
    ax_test.plot([], [], "o", ms=4, mfc="white", mec="#555555", label="val-selected")
    ax_test.plot([], [], "x", ms=4.5, color="#555555", label="best on test")
    ax_test.legend(frameon=False, fontsize=6, loc="lower right", handlelength=1.0)
    fig.tight_layout(pad=0.3, w_pad=0.8)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT)
    preview = ROOT / "outputs" / "figures" / "tipf_epochs.png"  # chỉ để xem nhanh, không commit
    preview.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(preview, dpi=200)
    print("->", OUT.relative_to(ROOT))


if __name__ == "__main__":
    main()
