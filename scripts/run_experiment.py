"""Thí nghiệm chính trên dataset mới. Chủ: TV3 (dùng pipeline của TV2, không viết lại).

So sánh 4 phương pháp trên CÙNG split, cùng seed, cùng backbone:
    zero_shot, tip_adapter, tip_adapter_f, linear_probe

    python scripts/run_experiment.py --config configs/grocery.yaml
    python scripts/run_experiment.py --config configs/grocery.yaml --shots 1 2 4 8 16 --seeds 1 2 3

Mỗi (method, shots, seed) ghi một file trong results/runs/ (tag="main") và dự đoán từng ảnh test
vào results/predictions/<run_id>.csv (cột: path, y_true, top1, top2, top3, score1, score2, score3)
để làm ví dụ đúng/sai và phân tích lỗi.
"""

from __future__ import annotations

import argparse


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/grocery.yaml")
    parser.add_argument("--shots", type=int, nargs="+", default=[16])
    parser.add_argument("--seeds", type=int, nargs="+", default=None)
    parser.add_argument("--methods", nargs="+", default=["zero_shot", "tip_adapter", "tip_adapter_f", "linear_probe"])
    parser.parse_args()
    raise NotImplementedError("TV3")


if __name__ == "__main__":
    main()
