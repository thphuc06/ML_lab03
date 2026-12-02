"""Tái lập bằng PIPELINE CỦA NHÓM (src/tipgrocery) trên cùng dataset và config với code gốc. Chủ: TV2.

Mục đích: chứng minh nhóm tự cài đặt được thuật toán. Kết quả Tip-Adapter (không train) phải
khớp hoặc rất gần số của code gốc; chênh lệch thì giải thích trong report mục V.A.

    python scripts/reproduce/run_ours.py --config configs/oxford_pets.yaml
    python scripts/reproduce/run_ours.py --config configs/oxford_pets.yaml --select-on test --only-f   # cách chọn epoch của code gốc
    python scripts/reproduce/run_ours.py --config configs/oxford_pets.yaml --skip-f                   # chỉ zero-shot + Tip-Adapter

Ghi kết quả bằng save_run(tag="reproduce"): một file cho zero-shot, một cho Tip-Adapter, một cho Tip-Adapter-F.
Script này cũng là MẪU cho scripts/run_experiment.py của TV3 (cùng luồng, khác dataset).
"""

from __future__ import annotations

import argparse
import sys

import torch

from tipgrocery.backbone import build_text_classifier, encode_samples_cached, load_clip
from tipgrocery.cache import build_cache
from tipgrocery.data import load_split, make_loader, sample_few_shot, train_transform
from tipgrocery.metrics import summarize, timer, topk_accuracy
from tipgrocery.prompts import get_templates
from tipgrocery.search import search_alpha_beta
from tipgrocery.tip_adapter import tip_adapter_logits, train_tip_adapter_f, zero_shot_logits
from tipgrocery.utils import ROOT, get_device, load_config, save_predictions, save_run, set_seed

sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="configs/oxford_pets.yaml")
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--shots", type=int, default=None)
    parser.add_argument("--select-on", choices=["val", "test"], default=None)
    parser.add_argument("--skip-f", action="store_true", help="bỏ qua Tip-Adapter-F")
    parser.add_argument("--only-f", action="store_true", help="chỉ chạy Tip-Adapter-F (không ghi lại zero-shot, Tip-Adapter)")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()

    overrides: dict = {}
    if args.seed is not None:
        overrides["seed"] = args.seed
    if args.shots is not None:
        overrides["cache"] = {"shots": args.shots}
    if args.select_on:
        overrides["tip_adapter_f"] = {"select_on": args.select_on}
    cfg = load_config(args.config, overrides)
    seed, shots, backbone = cfg["seed"], cfg["cache"]["shots"], cfg["backbone"]
    device = get_device(cfg["device"])
    set_seed(seed)
    common = dict(owner="TV2", tag="reproduce", dataset=cfg["dataset"], backbone=backbone, shots=shots, seed=seed)
    print(f"[{cfg['dataset']}] {shots}-shot, {backbone}, seed {seed}, device {device}")

    # 1. CLIP và dữ liệu
    model, preprocess = load_clip(backbone, device)
    ds = load_split(ROOT / cfg["split_file"], ROOT / cfg["image_root"], cfg["dataset"])
    train = sample_few_shot(ds.train, shots, seed)
    print(f"{len(ds.classnames)} lớp | cache {len(train)} ảnh | val {len(ds.val)} | test {len(ds.test)}")

    # 2. Vector chữ W, cache, vector val/test (val/test lưu ở outputs/features để lần sau nhanh hơn)
    timing: dict[str, float] = {}
    W = build_text_classifier(model, ds.classnames, get_templates(cfg["prompt_key"]), device)
    with timer(timing, "cache_build_s"):
        cache = build_cache(model, train, ds.classnames, cfg["cache"]["augment_epoch"], device, num_workers=args.workers)
    feat_dir = ROOT / cfg["paths"]["outputs_dir"] / "features"
    tag = f"{cfg['dataset']}_{backbone.replace('/', '')}"
    val_f, val_y = encode_samples_cached(model, preprocess, ds.val, device, feat_dir / f"{tag}_val.pt", num_workers=args.workers)
    test_f, test_y = encode_samples_cached(model, preprocess, ds.test, device, feat_dir / f"{tag}_test.pt", num_workers=args.workers)

    if not args.only_f:
        run_training_free(cfg, ds, W, cache, val_f, val_y, test_f, test_y, timing, common)
    if args.skip_f:
        return
    run_f(cfg, args, model, ds, train, W, cache, val_f, val_y, test_f, test_y, common, device)


def run_training_free(cfg, ds, W, cache, val_f, val_y, test_f, test_y, timing, common) -> None:
    # 3. Zero-shot CLIP
    zs_test = zero_shot_logits(test_f, W)
    m = {"val_top1": topk_accuracy(zero_shot_logits(val_f, W), val_y), **summarize(zs_test, test_y)}
    run = save_run(method="zero_shot", metrics=m, **common)
    save_predictions(run, ds.test, zs_test, ds.classnames)
    print(f"Zero-shot CLIP      test top-1 {m['test_top1']:.2f}")

    # 4. Tip-Adapter: dò alpha, beta trên VAL, báo trên test
    tip = cfg["tip_adapter"]
    init_val = topk_accuracy(tip_adapter_logits(val_f, W, cache.keys, cache.values, tip["init_alpha"], tip["init_beta"]), val_y)
    with timer(timing, "search_s"):
        sr = search_alpha_beta(val_f, val_y, W, cache.keys, cache.values, tip["search_alpha"], tip["search_beta"])
    with timer(timing, "adapter_test_s"):
        tip_test = tip_adapter_logits(test_f, W, cache.keys, cache.values, sr.alpha, sr.beta)
    # Chỉ phần cộng cache (nhân ma trận) trên vector đã mã hoá sẵn, KHÔNG gồm CLIP mã hoá ảnh.
    # Thời gian dự đoán đầu-cuối một ảnh do TV4 đo trong app/benchmark_speed.py.
    timing["adapter_us_per_img"] = 1e6 * timing.pop("adapter_test_s") / len(ds.test)
    m = {"val_top1_init": init_val, "val_top1": sr.val_top1, **summarize(tip_test, test_y)}
    run = save_run(method="tip_adapter", metrics=m, hparams={"alpha": sr.alpha, "beta": sr.beta}, timing=timing, **common)
    save_predictions(run, ds.test, tip_test, ds.classnames)
    print(f"Tip-Adapter         test top-1 {m['test_top1']:.2f}  (alpha {sr.alpha:.2f}, beta {sr.beta:.2f})")


def run_f(cfg, args, model, ds, train, W, cache, val_f, val_y, test_f, test_y, common, device) -> None:
    # 5. Tip-Adapter-F: train key, chọn epoch theo select_on, dò lại alpha, beta trên VAL
    tip = cfg["tip_adapter"]
    hp = cfg["tip_adapter_f"]
    train_loader = make_loader(train, train_transform(), hp["batch_size"], shuffle=True, num_workers=args.workers)
    timing_f: dict[str, float] = {}
    with timer(timing_f, "train_s"):
        keys_f, history, best_epoch = train_tip_adapter_f(model, cache, W, train_loader, val_f, val_y, cfg, device,
                                                          test_feats=test_f, test_labels=test_y)
    sr_f = search_alpha_beta(val_f, val_y, W, keys_f, cache.values, tip["search_alpha"], tip["search_beta"])
    f_test = tip_adapter_logits(test_f, W, keys_f, cache.values, sr_f.alpha, sr_f.beta)
    m = {"val_top1": sr_f.val_top1, **summarize(f_test, test_y)}
    if hp["select_on"] == "test":
        # Con số code gốc in ra (main.py dòng 141): max(test tốt nhất qua các epoch, test sau khi dò lại)
        m["test_top1_original_style"] = max(history[best_epoch]["test_top1"], m["test_top1"])
    run = save_run(method="tip_adapter_f", metrics=m, timing=timing_f,
                   hparams={"alpha": sr_f.alpha, "beta": sr_f.beta, "epochs": hp["epochs"], "lr": hp["lr"],
                            "select_on": hp["select_on"], "best_epoch": best_epoch, "history": history},
                   **common)
    save_predictions(run, ds.test, f_test, ds.classnames)
    print(f"Tip-Adapter-F       test top-1 {m['test_top1']:.2f}  (epoch {best_epoch} chọn theo {hp['select_on']}, "
          f"alpha {sr_f.alpha:.2f}, beta {sr_f.beta:.2f})")
    if "test_top1_original_style" in m:
        print(f"  cách báo của code gốc: {m['test_top1_original_style']:.2f}")


if __name__ == "__main__":
    torch.backends.cudnn.benchmark = False
    main()
