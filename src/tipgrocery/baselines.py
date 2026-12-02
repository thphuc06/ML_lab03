"""Baseline train thông thường: linear probe trên vector ảnh CLIP. Chủ: TV2 viết, TV3 chạy.

Linear probe = logistic regression trên feature đã trích (như paper CLIP và Table 1 của Tip-Adapter).
Đây là baseline "phải train lại khi thêm lớp", dùng để so với khả năng thêm món tức thì của cache.
Train trên vector ảnh mẫu (không augmentation: dùng preprocess chuẩn của CLIP), chọn C trên val.
"""

from __future__ import annotations

import numpy as np

DEFAULT_C_GRID = [0.001, 0.01, 0.1, 1.0, 10.0, 100.0, 1000.0]


def linear_probe(train_feats, train_labels, val_feats, val_labels, c_grid=None, seed: int = 1):
    """Train logistic regression, chọn hệ số C (nghịch đảo độ mạnh regularization) trên val.

    Trả về (model sklearn đã fit với C tốt nhất, best_C, val_top1 %).
    Dự đoán: `model.decision_function(X)` cho logits [M, N] (dùng tính top-k), `model.predict(X)`.
    """
    from sklearn.linear_model import LogisticRegression

    Xtr, ytr = _np(train_feats), _np(train_labels)
    Xva, yva = _np(val_feats), _np(val_labels)
    best = (-1.0, None, None)
    for C in c_grid or DEFAULT_C_GRID:
        clf = LogisticRegression(C=C, max_iter=1000, random_state=seed)
        clf.fit(Xtr, ytr)
        acc = 100.0 * float((clf.predict(Xva) == yva).mean())
        if acc > best[0]:
            best = (acc, C, clf)
    return best[2], best[1], best[0]


def _np(x) -> np.ndarray:
    return x.detach().cpu().numpy() if hasattr(x, "detach") else np.asarray(x)
