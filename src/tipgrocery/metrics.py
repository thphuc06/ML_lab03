"""Metric và đo thời gian. Chủ: TV2.

Metric chính (đơn vị %):
    top-1 accuracy: số ảnh đoán đúng lớp ở vị trí 1 / tổng số ảnh     (metric của paper)
    top-3 accuracy: nhãn đúng nằm trong 3 gợi ý đầu                   (metric cho app)
    macro-F1      : trung bình F1 các lớp, để thấy lớp ít ảnh có bị bỏ rơi không
"""

from __future__ import annotations

import time
from contextlib import contextmanager

import numpy as np
import torch


def topk_accuracy(logits: torch.Tensor, labels: torch.Tensor, k: int = 1) -> float:
    """% ảnh có nhãn đúng nằm trong k lớp điểm cao nhất. k=1 giống `cls_acc` của code gốc."""
    topk = logits.topk(k, dim=1).indices
    return 100.0 * (topk == labels.view(-1, 1)).any(dim=1).float().mean().item()


def macro_f1(logits: torch.Tensor, labels: torch.Tensor) -> float:
    from sklearn.metrics import f1_score

    preds = logits.argmax(dim=1).cpu().numpy()
    return 100.0 * f1_score(labels.cpu().numpy(), preds, average="macro")


def confusion(logits: torch.Tensor, labels: torch.Tensor, n_classes: int) -> np.ndarray:
    """Ma trận nhầm lẫn [N, N]: hàng là nhãn đúng, cột là dự đoán."""
    from sklearn.metrics import confusion_matrix

    preds = logits.argmax(dim=1).cpu().numpy()
    return confusion_matrix(labels.cpu().numpy(), preds, labels=list(range(n_classes)))


def summarize(logits: torch.Tensor, labels: torch.Tensor, prefix: str = "test") -> dict[str, float]:
    """Gom top-1, top-3, macro-F1 thành dict để đưa vào save_run(metrics=...)."""
    return {
        f"{prefix}_top1": topk_accuracy(logits, labels, 1),
        f"{prefix}_top3": topk_accuracy(logits, labels, min(3, logits.shape[1])),
        f"{prefix}_macro_f1": macro_f1(logits, labels),
    }


@contextmanager
def timer(store: dict, key: str):
    """Đo thời gian một khối lệnh, ghi số giây vào store[key].

        timing = {}
        with timer(timing, "cache_build_s"):
            cache = build_cache(...)
    """
    if torch.cuda.is_available():
        torch.cuda.synchronize()
    start = time.perf_counter()
    try:
        yield
    finally:
        if torch.cuda.is_available():
            torch.cuda.synchronize()
        store[key] = time.perf_counter() - start
