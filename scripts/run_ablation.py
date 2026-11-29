"""Ablation Study (mục riêng trong report theo yêu cầu của thầy). Chủ: TV3.

    python scripts/run_ablation.py --config configs/grocery.yaml --study alpha_beta
    python scripts/run_ablation.py --config configs/grocery.yaml --study shots

Các study gợi ý (TV3 chốt danh sách):
    alpha_beta   heatmap accuracy trên VAL theo lưới alpha, beta (vẽ từ grid của search_alpha_beta)
    shots        K = 1, 2, 4, 8, 16
    backbone     RN50 so với ViT-B/16
    augment      dựng cache không augmentation / trung bình 10 lượt / giữ 10 lượt thành 10 key
    prompt       mẫu câu mặc định so với "a photo of a {}."
    select_on    Tip-Adapter-F chọn epoch theo val so với theo test (cách của code gốc)

Ghi kết quả bằng save_run(tag="ablation_<study>", ...).
"""

from __future__ import annotations

import argparse


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/grocery.yaml")
    parser.add_argument("--study", required=True)
    parser.parse_args()
    raise NotImplementedError("TV3")


if __name__ == "__main__":
    main()
