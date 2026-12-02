"""Tiện ích chung: seed, config, thiết bị, ghi kết quả từng lần chạy. Chủ: TV2.

Quy ước ghi kết quả (xem docs/quy_uoc.md mục 3): mỗi lần chạy thí nghiệm gọi `save_run(...)`
một lần, sinh ra một file JSON trong `results/runs/`. Mỗi lần chạy một file nên không ai đụng
file của ai, git không bị conflict. `scripts/make_tables.py` gom tất cả thành bảng.
"""

from __future__ import annotations

import json
import platform
import random
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]

# Các phương pháp hợp lệ trong cột "method" của kết quả
METHODS = ("zero_shot", "tip_adapter", "tip_adapter_f", "linear_probe")


def set_seed(seed: int) -> None:
    """Đặt seed cho random, numpy và torch (nếu đã cài)."""
    random.seed(seed)
    try:
        import numpy as np

        np.random.seed(seed)
    except ImportError:
        pass
    try:
        import torch

        torch.manual_seed(seed)
        torch.cuda.manual_seed_all(seed)
    except ImportError:
        pass


def _deep_update(base: dict, override: dict) -> dict:
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            _deep_update(base[key], value)
        else:
            base[key] = value
    return base


def load_config(path: str | Path, overrides: dict[str, Any] | None = None) -> dict:
    """Đọc configs/default.yaml, ghi đè bằng config của dataset, rồi bằng `overrides`.

    `overrides` dùng cho tham số dòng lệnh, ví dụ {"seed": 2, "cache": {"shots": 4}}.
    """
    with open(ROOT / "configs" / "default.yaml", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    with open(ROOT / path if not Path(path).is_absolute() else path, encoding="utf-8") as f:
        _deep_update(cfg, yaml.safe_load(f) or {})
    if overrides:
        _deep_update(cfg, overrides)
    return cfg


def get_device(name: str = "auto") -> str:
    if name != "auto":
        return name
    try:
        import torch

        return "cuda" if torch.cuda.is_available() else "cpu"
    except ImportError:
        return "cpu"


def environment_info() -> dict[str, str]:
    """Thông tin máy để ghi kèm kết quả (đề yêu cầu ghi môi trường tính toán)."""
    info = {"python": platform.python_version(), "os": platform.platform()}
    try:
        import torch

        info["torch"] = torch.__version__
        info["cuda"] = str(torch.version.cuda)
        info["gpu"] = torch.cuda.get_device_name(0) if torch.cuda.is_available() else "cpu"
    except ImportError:
        pass
    try:
        info["git_commit"] = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        info["git_commit"] = "unknown"
    return info


def save_run(
    *,
    owner: str,
    dataset: str,
    method: str,
    backbone: str,
    shots: int,
    seed: int,
    metrics: dict[str, float],
    hparams: dict[str, Any] | None = None,
    timing: dict[str, float] | None = None,
    tag: str = "",
    notes: str = "",
) -> Path:
    """Ghi kết quả một lần chạy vào results/runs/<run_id>.json và trả về đường dẫn.

    metrics: ví dụ {"val_top1": .., "test_top1": .., "test_top3": .., "test_macro_f1": ..} (đơn vị %).
    hparams: alpha, beta, epochs, select_on, ...
    timing:  cache_build_s, train_s, infer_ms_per_img, ...
    tag:     nhãn tự do để gom nhóm, ví dụ "reproduce", "main", "ablation_beta".
    """
    if method not in METHODS:
        raise ValueError(f"method phải thuộc {METHODS}, nhận {method!r}")
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    run_id = f"{stamp}_{owner}_{dataset}_{method}_{backbone.replace('/', '')}_k{shots}_s{seed}"
    record = {
        "run_id": run_id,
        "owner": owner,
        "tag": tag,
        "dataset": dataset,
        "method": method,
        "backbone": backbone,
        "shots": shots,
        "seed": seed,
        "hparams": hparams or {},
        "metrics": metrics,
        "timing": timing or {},
        "env": environment_info(),
        "notes": notes,
    }
    out = ROOT / "results" / "runs" / f"{run_id}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8")
    return out


def save_predictions(run_file: Path, samples, logits, classnames: list[str], k: int = 3) -> Path:
    """Lưu top-k dự đoán từng ảnh test vào results/predictions/<run_id>.csv (để phân tích lỗi).

    run_file: đường dẫn save_run trả về. Cột: path, y_true, top1..topk, score1..scorek
    (score là xác suất softmax). `path` ghi tương đối so với thư mục gốc repo nếu được.
    """
    import csv

    import torch

    probs = torch.softmax(logits.float(), dim=1)
    scores, idx = probs.topk(min(k, probs.shape[1]), dim=1)
    out = ROOT / "results" / "predictions" / f"{Path(run_file).stem}.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        kk = idx.shape[1]
        writer.writerow(["path", "y_true"] + [f"top{i + 1}" for i in range(kk)] + [f"score{i + 1}" for i in range(kk)])
        for s, row_idx, row_score in zip(samples, idx.tolist(), scores.tolist()):
            try:
                path = Path(s.path).resolve().relative_to(ROOT).as_posix()
            except ValueError:
                path = str(s.path)
            writer.writerow([path, classnames[s.label]] + [classnames[i] for i in row_idx]
                            + [f"{x:.4f}" for x in row_score])
    return out
