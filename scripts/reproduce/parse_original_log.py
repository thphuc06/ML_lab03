"""Đọc log của CODE GỐC và ghi kết quả thành results/runs/*.json (tag "original_code"). Chủ: TV2.

    python scripts/reproduce/parse_original_log.py results/logs/original_oxford_pets.log

Để số của code gốc đi vào bảng report qua scripts/make_tables.py như mọi lần chạy khác (không chép tay).
Log do scripts/reproduce/run_original.ps1 sinh ra.

Ghi chú về cách code gốc báo Tip-Adapter-F (main.py dòng 111-141): chọn epoch theo accuracy trên TEST,
dò lại alpha/beta trên val, rồi in max(test tốt nhất qua các epoch, test sau khi dò lại).
"""

from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

from tipgrocery.utils import save_run

sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def floats(pattern: str, text: str) -> list[float]:
    return [float(x) for x in re.findall(pattern, text)]


def main() -> None:
    log_path = Path(sys.argv[1] if len(sys.argv) > 1 else "results/logs/original_oxford_pets.log")
    text = log_path.read_text(encoding="utf-8", errors="replace")
    cfg = ast.literal_eval(next(line for line in text.splitlines() if line.startswith("{'root_path'")))
    best_settings = re.findall(r"New best setting, beta: (\d+\.\d+), alpha: (\d+\.\d+); accuracy: (\d+\.\d+)", text)
    searched = floats(r"After searching, the best accuarcy: (\d+\.\d+)", text)
    # Lần dò thứ nhất (Tip-Adapter) kết thúc trước dòng "Zero-shot CLIP's test accuracy"
    split_at = text.index("Zero-shot CLIP's test accuracy")
    tip_best = re.findall(r"New best setting, beta: (\d+\.\d+), alpha: (\d+\.\d+)", text[:split_at])[-1]
    f_best = best_settings[-1]
    best_f = re.search(r"Tip-Adapter-F's best test accuracy: (\d+\.\d+), at epoch: (\d+)", text)
    f_epochs = floats(r"Tip-Adapter-F's test accuracy: (\d+\.\d+)", text)

    common = dict(owner="TV2", tag="original_code", dataset=cfg["dataset"], backbone=cfg["backbone"],
                  shots=cfg["shots"], seed=1, notes=f"Parsed from {log_path.as_posix()}")
    save_run(method="zero_shot", metrics={"test_top1": floats(r"Zero-shot CLIP's test accuracy: (\d+\.\d+)", text)[0]}, **common)
    save_run(method="tip_adapter",
             metrics={"val_top1": searched[0], "test_top1": floats(r"Tip-Adapter's test accuracy: (\d+\.\d+)", text)[-1]},
             hparams={"alpha": float(tip_best[1]), "beta": float(tip_best[0])}, **common)
    save_run(method="tip_adapter_f",
             metrics={"val_top1": searched[1], "test_top1_original_style": f_epochs[-1],
                      "test_top1_best_epoch": float(best_f.group(1))},
             hparams={"alpha": float(f_best[1]), "beta": float(f_best[0]), "select_on": "test",
                      "best_epoch": int(best_f.group(2)), "epochs": cfg["train_epoch"], "lr": cfg["lr"]},
             **common)
    print(f"Đã ghi 3 lần chạy (tag original_code) từ {log_path}")


if __name__ == "__main__":
    main()
