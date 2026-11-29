"""Dò alpha, beta. Chủ: TV2.

CHỈ dò trên tập VAL. Tuyệt đối không truyền feature của test vào đây.
"""

from __future__ import annotations


def search_alpha_beta(val_feats, val_labels, W, keys, values, search_alpha, search_beta):
    """Dò lưới như `search_hp` của code gốc.

    search_alpha, search_beta: [giá trị lớn nhất, số bước], ví dụ [3.0, 20] và [7.0, 200].
    Trả về (best_alpha, best_beta, best_val_top1, grid) với grid là ma trận accuracy
    [len(beta), len(alpha)] để TV3 vẽ heatmap trong ablation.
    """
    raise NotImplementedError("TV2")
