"""Ablation Study (mục riêng trong report theo yêu cầu của thầy). Chủ: TV3.

    python scripts/run_ablation.py --config configs/grocery.yaml --study alpha_beta
    python scripts/run_ablation.py --config configs/grocery.yaml --study select_on --shots 16 --seeds 1 2 3

Mỗi study đổi MỘT yếu tố, giữ nguyên phần còn lại của config (K=16, backbone RN50, seed 1 2 3):

    alpha_beta  Tip-Adapter và Tip-Adapter-F. Ghi lưới accuracy trên VAL theo (alpha, beta) ra
                results/ablation/alpha_beta_<method>_k<K>_s<seed>.json để vẽ heatmap. Kiểm tra
                alpha (trọng số cache) và beta (độ sắc của affinity) nhạy đến mức nào, và điểm
                chọn trên val có nằm trong vùng phẳng hay trên đỉnh nhọn.
    prompt      zero-shot và Tip-Adapter với prompt "grocery" ("a photo of a {}, a type of fruit or
                vegetable.") so với "grocery_plain" ("a photo of a {}."). Kiểm tra câu có ngữ cảnh
                giúp CLIP bao nhiêu, và cache có bù được prompt kém hay không.
    augment     dựng cache với 1 lượt so với 10 lượt augmentation (lấy trung bình). Kiểm tra
                augmentation khi dựng key có đáng tiền không.
    select_on   Tip-Adapter-F chọn epoch tốt nhất theo VAL (protocol của nhóm) so với theo TEST
                (cách của code gốc). ĐÂY LÀ NƠI DUY NHẤT test được phép ảnh hưởng một lựa chọn;
                hparams ghi select_on="test", test_used_for_selection=True. Số của biến thể "test"
                lạc quan, chỉ để cho thấy chênh lệch do rò rỉ test, không dùng làm kết quả chính.
    backbone    RN50 so với ViT-B/16, cả bốn phương pháp.

Protocol (bắt buộc): cache và Tip-Adapter-F chỉ dùng ảnh train; alpha, beta, epoch, C chỉ chọn trên
val; test chỉ để báo số cuối. Logic pipeline nằm trong run_experiment.select_models và tipgrocery,
file này chỉ đổi config và ghi kết quả. Mỗi (variant, method, seed) gọi save_run đúng một lần với
tag="ablation_<study>" và hparams["variant"].
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from functools import partial

import yaml

from run_experiment import select_models
from tipgrocery.backbone import build_text_classifier, encode_samples_cached, load_clip
from tipgrocery.data import load_split, sample_few_shot
from tipgrocery.metrics import summarize, timer
from tipgrocery.prompts import get_templates
from tipgrocery.utils import ROOT, get_device, load_config, save_predictions, save_run, set_seed

sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # console Windows mặc định cp1252

ALL = ("zero_shot", "tip_adapter", "tip_adapter_f", "linear_probe")
# study -> (methods, [(variant, config overrides)])
STUDIES = {
    "alpha_beta": (("tip_adapter", "tip_adapter_f"), [("default", {})]),
    "prompt": (("zero_shot", "tip_adapter"),
               [(key, {"prompt_key": key}) for key in ("grocery", "grocery_plain")]),
    "augment": (("tip_adapter",),
                [(f"augment_{n}", {"cache": {"augment_epoch": n}}) for n in (1, 10)]),
    "select_on": (("tip_adapter_f",),
                  [(s, {"tip_adapter_f": {"select_on": s}}) for s in ("val", "test")]),
    "backbone": (ALL, [(b, {"backbone": b}) for b in ("RN50", "ViT-B/16")]),
}


def save_grid(search, method, backbone, shots, seed):
    """Ghi lưới accuracy val của search_alpha_beta, làm tròn 2 chữ số, để vẽ heatmap."""
    out = ROOT / "results" / "ablation" / f"alpha_beta_{method}_k{shots}_s{seed}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    data = {"method": method, "backbone": backbone, "shots": shots, "seed": seed,
            "alpha": round(search.alpha, 2), "beta": round(search.beta, 2),
            "val_top1": round(float(search.val_top1), 2),
            "alphas": [round(a, 2) for a in search.alphas], "betas": [round(b, 2) for b in search.betas],
            "grid": [[round(float(v), 2) for v in row] for row in search.grid]}
    out.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--config", default="configs/grocery.yaml")
    parser.add_argument("--study", required=True, choices=sorted(STUDIES))
    parser.add_argument("--shots", type=int, nargs="+", default=[16])
    parser.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    parser.add_argument("--workers", type=int, default=0)
    args = parser.parse_args()
    if args.workers < 0:
        parser.error("--workers must be nonnegative")

    methods, variants = STUDIES[args.study]
    shots = list(dict.fromkeys(args.shots))
    seeds = list(dict.fromkeys(args.seeds))
    base = load_config(args.config)
    ds = load_split(ROOT / base["split_file"], ROOT / base["image_root"], base["dataset"])
    counts = Counter(s.label for s in ds.train)
    max_shots = min(counts[i] for i in range(len(ds.classnames)))
    if min(shots) < 1 or max(shots) > max_shots:
        parser.error(f"shots must be in 1..{max_shots}")
    names = yaml.safe_load((ROOT / base["classnames_file"]).read_text(encoding="utf-8")) or {}
    missing = [c for c in ds.classnames if not names.get(c)]
    if missing:
        parser.error(f"missing approved class names: {', '.join(missing)}")
    classnames = [names[c] for c in ds.classnames]
    device = get_device(base["device"])
    tag = f"ablation_{args.study}"
    loaded = {}  # backbone -> (model, preprocess, val, test), mỗi backbone nạp một lần

    for variant, overrides in variants:
        cfg = load_config(args.config, overrides)
        backbone, select_on = cfg["backbone"], cfg["tip_adapter_f"]["select_on"]
        print(f"[{args.study}] variant={variant} | {backbone} | {len(classnames)} classes on {device}", flush=True)
        if backbone not in loaded:
            model, preprocess = load_clip(backbone, device)
            encode = partial(encode_samples_cached, model, preprocess, device=device,
                             batch_size=cfg["eval"]["batch_size"], num_workers=args.workers)
            prefix = ROOT / cfg["paths"]["outputs_dir"] / "features" / f"{ds.name}_{backbone.replace('/', '')}"
            loaded[backbone] = (model, preprocess, encode(ds.val, cache_file=f"{prefix}_val.pt"),
                                encode(ds.test, cache_file=f"{prefix}_test.pt"))
        model, preprocess, (val_feats, val_labels), (test_feats, test_labels) = loaded[backbone]
        weights = build_text_classifier(model, classnames, get_templates(cfg["prompt_key"]), device)
        # Test chỉ được đưa vào lựa chọn epoch ở biến thể select_on=test.
        test_for_selection = (test_feats, test_labels) if select_on == "test" else None

        for seed in seeds:
            cfg["seed"] = seed
            for shot in shots:
                set_seed(seed)
                train = sample_few_shot(ds.train, shot, seed)
                print(f"{shot}-shot | seed {seed} | {len(train)} sampled train images", flush=True)
                selected = select_models(cfg, methods, model, preprocess, classnames, weights, train,
                                         val_feats, val_labels, device, args.workers, test=test_for_selection)
                for method in methods:
                    choice = selected[method]
                    val_logits = choice.predict(val_feats)
                    with timer(choice.timing, "test_inference_s"):
                        test_logits = choice.predict(test_feats)
                    metrics = {**summarize(val_logits, val_labels, prefix="val"),
                               **summarize(test_logits, test_labels)}
                    hparams = {**choice.hparams, "study": args.study, "variant": variant}
                    if args.study == "select_on":
                        hparams["test_used_for_selection"] = select_on == "test"
                    run_file = save_run(owner="TV3", dataset=ds.name, method=method, backbone=backbone,
                                        shots=shot, seed=seed, metrics=metrics, hparams=hparams,
                                        timing=choice.timing, tag=tag)
                    pred_file = save_predictions(run_file, ds.test, test_logits, ds.classnames)
                    if args.study == "alpha_beta":
                        save_grid(choice.search, method, backbone, shot, seed)
                    print(f"  {variant}/{method}: test top-1={metrics['test_top1']:.2f}, "
                          f"top-3={metrics['test_top3']:.2f}, macro-F1={metrics['test_macro_f1']:.2f} | "
                          f"{run_file.name} | {pred_file.name}", flush=True)


if __name__ == "__main__":
    main()
