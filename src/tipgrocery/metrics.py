"""Metric và đo thời gian. Chủ: TV2.

Metric chính (đơn vị %):
    top-1 accuracy: số ảnh đoán đúng lớp ở vị trí 1 / tổng số ảnh     (metric của paper)
    top-3 accuracy: nhãn đúng nằm trong 3 gợi ý đầu                   (metric cho app)
    macro-F1      : trung bình F1 các lớp, để thấy lớp ít ảnh có bị bỏ rơi không
"""

from __future__ import annotations

import time
from contextlib import contextmanager


def topk_accuracy(logits, labels, k: int = 1) -> float:
    raise NotImplementedError("TV2")


def macro_f1(logits, labels) -> float:
    raise NotImplementedError("TV2")


def confusion(logits, labels, n_classes: int):
    raise NotImplementedError("TV2")


@contextmanager
def timer(store: dict, key: str):
    """Đo thời gian một khối lệnh, ghi số giây vào store[key].

        timing = {}
        with timer(timing, "cache_build_s"):
            cache = build_cache(...)
    """
    start = time.perf_counter()
    try:
        yield
    finally:
        store[key] = time.perf_counter() - start
