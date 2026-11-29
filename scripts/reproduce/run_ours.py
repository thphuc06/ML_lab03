"""Tái lập bằng PIPELINE CỦA NHÓM (src/tipgrocery) trên cùng dataset và config với code gốc. Chủ: TV2.

Mục đích: chứng minh nhóm tự cài đặt được thuật toán. Kết quả Tip-Adapter (không train) phải
khớp hoặc rất gần số của code gốc; chênh lệch thì giải thích trong report mục V.A.

    python scripts/reproduce/run_ours.py --config configs/oxford_pets.yaml
    python scripts/reproduce/run_ours.py --config configs/oxford_pets.yaml --select-on test   # cách chọn epoch của code gốc

Ghi kết quả bằng tipgrocery.utils.save_run(tag="reproduce", ...).
"""

from __future__ import annotations

import argparse

from tipgrocery.utils import load_config, set_seed


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/oxford_pets.yaml")
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--select-on", choices=["val", "test"], default=None)
    args = parser.parse_args()

    overrides: dict = {}
    if args.seed is not None:
        overrides["seed"] = args.seed
    if args.select_on:
        overrides["tip_adapter_f"] = {"select_on": args.select_on}
    cfg = load_config(args.config, overrides)
    set_seed(cfg["seed"])

    # TODO(TV2):
    # 1. load_clip, load_split, sample_few_shot
    # 2. build_text_classifier (W), build_cache, encode val/test
    # 3. zero-shot -> save_run; Tip-Adapter + search_alpha_beta trên val -> save_run
    # 4. Tip-Adapter-F (select_on theo cfg) -> save_run
    raise NotImplementedError("TV2")


if __name__ == "__main__":
    main()
