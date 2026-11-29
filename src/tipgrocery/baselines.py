"""Baseline train thông thường: linear probe trên vector ảnh CLIP. Chủ: TV2 viết, TV3 chạy.

Linear probe = logistic regression trên feature đã trích (như paper CLIP và Table 1 của Tip-Adapter).
Đây là baseline "phải train lại khi thêm lớp", dùng để so với khả năng thêm món tức thì của cache.
"""

from __future__ import annotations


def linear_probe(train_feats, train_labels, val_feats, val_labels, c_grid=None, seed: int = 1):
    """Train logistic regression, chọn hệ số C trên val. Trả về (model sklearn, best_C, val_top1)."""
    raise NotImplementedError("TV2")
