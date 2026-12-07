"""Thí nghiệm Grocery. Chọn cấu hình trên validation, rồi đánh giá trên test."""

from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass, field
from functools import partial
from typing import Callable

import torch
import yaml

from tipgrocery.backbone import build_text_classifier, encode_images, encode_samples_cached, load_clip
from tipgrocery.baselines import linear_probe
from tipgrocery.cache import build_cache
from tipgrocery.data import load_split, make_loader, sample_few_shot, train_transform
from tipgrocery.metrics import summarize, timer
from tipgrocery.prompts import get_templates
from tipgrocery.search import search_alpha_beta
from tipgrocery.tip_adapter import tip_adapter_logits, train_tip_adapter_f, zero_shot_logits
from tipgrocery.utils import METHODS, ROOT, get_device, load_config, save_predictions, save_run, set_seed


@dataclass
class SelectedModel:
    predict: Callable[[torch.Tensor], torch.Tensor]
    hparams: dict
    timing: dict = field(default_factory=dict)
    search: object = None  # SearchResult (alpha/beta grid); used by run_ablation, never written by save_run


def select_models(cfg, methods, model, preprocess, classnames, weights, train, val_feats, val_labels, device, workers,
                  test=None):
    """Fit each requested method and select its settings using only train and validation.

    `test` = (feats, labels) is for the select_on=test ablation only; the main run never passes it.
    """
    test_feats, test_labels = test or (None, None)
    selected = {}
    tip = cfg["tip_adapter"]
    hp = cfg["tip_adapter_f"]
    batch_size = hp["batch_size"]
    prompt = {"prompt_key": cfg["prompt_key"], "prompt_templates": get_templates(cfg["prompt_key"])}

    if "zero_shot" in methods:
        selected["zero_shot"] = SelectedModel(partial(zero_shot_logits, W=weights), prompt)

    if {"tip_adapter", "tip_adapter_f"}.intersection(methods):
        cache_timing = {}
        with timer(cache_timing, "cache_build_s"):
            cache = build_cache(model, train, classnames, cfg["cache"]["augment_epoch"], device,
                                batch_size=batch_size, num_workers=workers)
        cache_hparams = {**prompt, "augment_epoch": cfg["cache"]["augment_epoch"],
                         "cache_batch_size": batch_size}

        for method in ("tip_adapter", "tip_adapter_f"):
            if method not in methods:
                continue
            keys = cache.keys
            timing = dict(cache_timing)
            hparams = dict(cache_hparams)
            if method == "tip_adapter_f":
                print(f"  Training Tip-Adapter-F for {hp['epochs']} epochs", flush=True)
                loader = make_loader(train, train_transform(), batch_size, shuffle=True, num_workers=workers)
                with timer(timing, "train_s"):
                    keys, history, best_epoch = train_tip_adapter_f(
                        model, cache, weights, loader, val_feats, val_labels, cfg, device,
                        test_feats=test_feats, test_labels=test_labels,
                    )
                hparams.update(epochs=hp["epochs"], lr=hp["lr"], batch_size=batch_size,
                               select_on=hp["select_on"], best_epoch=best_epoch, history=history)

            with timer(timing, "search_s"):
                search = search_alpha_beta(
                    val_feats, val_labels, weights, keys, cache.values,
                    tip["search_alpha"], tip["search_beta"],
                )
            hparams.update(alpha=search.alpha, beta=search.beta)
            predict = partial(tip_adapter_logits, W=weights, keys=keys, values=cache.values,
                              alpha=search.alpha, beta=search.beta)
            selected[method] = SelectedModel(predict, hparams, timing, search)
            print(f"  {method}: selected alpha={search.alpha:.3f}, beta={search.beta:.3f}", flush=True)

    if "linear_probe" in methods:
        timing = {}
        loader = make_loader(train, preprocess, cfg["eval"]["batch_size"], shuffle=False, num_workers=workers)
        with timer(timing, "train_encode_s"):
            train_feats, train_labels = encode_images(model, loader, device, desc="linear probe train")
        with timer(timing, "train_s"):
            classifier, best_c, _ = linear_probe(train_feats, train_labels, val_feats, val_labels, seed=cfg["seed"])

        def predict_linear(features):
            return torch.as_tensor(classifier.decision_function(features.cpu().numpy()), device=features.device)

        selected["linear_probe"] = SelectedModel(predict_linear, {"C": best_c, "select_on": "val"}, timing)
        print(f"  linear_probe: selected C={best_c:g}", flush=True)

    return selected


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/grocery.yaml")
    parser.add_argument("--shots", type=int, nargs="+")
    parser.add_argument("--seeds", type=int, nargs="+")
    parser.add_argument("--methods", choices=METHODS, nargs="+", default=METHODS)
    parser.add_argument("--workers", type=int, default=0)
    parser.add_argument("--train-batch-size", type=int, help="Override cache and Tip-Adapter-F batch size")
    args = parser.parse_args()

    cfg = load_config(args.config)
    if cfg["tip_adapter_f"]["select_on"] != "val":
        parser.error("Grocery requires tip_adapter_f.select_on=val")
    if args.train_batch_size is not None:
        if args.train_batch_size < 1:
            parser.error("--train-batch-size must be positive")
        cfg["tip_adapter_f"]["batch_size"] = args.train_batch_size
    if args.workers < 0:
        parser.error("--workers must be nonnegative")

    shots = list(dict.fromkeys(args.shots or [cfg["cache"]["shots"]]))
    seeds = list(dict.fromkeys(args.seeds or [cfg["seed"]]))
    methods = list(dict.fromkeys(args.methods))
    needs_train = set(methods) != {"zero_shot"}

    ds = load_split(ROOT / cfg["split_file"], ROOT / cfg["image_root"], cfg["dataset"])
    class_counts = Counter(sample.label for sample in ds.train)
    min_train_count = min(class_counts[label] for label in range(len(ds.classnames)))
    if min(shots) < 1 or needs_train and max(shots) > min_train_count:
        parser.error(f"shots must be positive and few-shot methods support at most {min_train_count} shots")

    names = yaml.safe_load((ROOT / cfg["classnames_file"]).read_text(encoding="utf-8")) or {}
    missing = [label for label in ds.classnames if not names.get(label)]
    if missing:
        parser.error(f"missing approved class names: {', '.join(missing)}")
    classnames = [names[label] for label in ds.classnames]

    device = get_device(cfg["device"])
    backbone = cfg["backbone"]
    print(f"{ds.name}: {len(classnames)} classes | {len(ds.val)} val | {len(ds.test)} test | {backbone} on {device}",
          flush=True)
    model, preprocess = load_clip(backbone, device)
    weights = None
    if set(methods) != {"linear_probe"}:
        weights = build_text_classifier(model, classnames, get_templates(cfg["prompt_key"]), device)

    feature_dir = ROOT / cfg["paths"]["outputs_dir"] / "features"
    feature_prefix = f"{ds.name}_{backbone.replace('/', '')}"
    encode_eval = partial(encode_samples_cached, model, preprocess, device=device,
                          batch_size=cfg["eval"]["batch_size"], num_workers=args.workers)
    val_feats, val_labels = encode_eval(ds.val, cache_file=feature_dir / f"{feature_prefix}_val.pt")
    test_features = None

    for seed in seeds:
        cfg["seed"] = seed
        for shot in shots:
            set_seed(seed)
            train = sample_few_shot(ds.train, shot, seed) if needs_train else []
            print(f"{shot}-shot | seed {seed} | {len(train)} sampled train images", flush=True)
            selected = select_models(cfg, methods, model, preprocess, classnames, weights, train,
                                     val_feats, val_labels, device, args.workers)
            if test_features is None:
                test_features = encode_eval(ds.test, cache_file=feature_dir / f"{feature_prefix}_test.pt")
            test_feats, test_labels = test_features

            for method in methods:
                choice = selected[method]
                val_logits = choice.predict(val_feats)
                with timer(choice.timing, "test_inference_s"):
                    test_logits = choice.predict(test_feats)
                metrics = {**summarize(val_logits, val_labels, prefix="val"), **summarize(test_logits, test_labels)}
                run_file = save_run(owner="TV3", dataset=ds.name, method=method, backbone=backbone,
                                    shots=shot, seed=seed, metrics=metrics, hparams=choice.hparams,
                                    timing=choice.timing, tag="main")
                pred_file = save_predictions(run_file, ds.test, test_logits, ds.classnames)
                print(f"  {method}: test top-1={metrics['test_top1']:.2f}, top-3={metrics['test_top3']:.2f}, "
                      f"macro-F1={metrics['test_macro_f1']:.2f} | {run_file.name} | {pred_file.name}",
                      flush=True)


if __name__ == "__main__":
    main()
