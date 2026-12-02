"""Dò alpha, beta. Chủ: TV2.

CHỈ dò trên tập VAL. Tuyệt đối không truyền feature của test vào đây.
"""

from __future__ import annotations

from typing import NamedTuple

import numpy as np
import torch

from .metrics import topk_accuracy
from .tip_adapter import zero_shot_logits


class SearchResult(NamedTuple):
    alpha: float
    beta: float
    val_top1: float
    grid: np.ndarray        # [len(betas), len(alphas)] accuracy trên val (%), để vẽ heatmap ablation
    alphas: list[float]
    betas: list[float]


def make_grid(max_value: float, steps: int) -> list[float]:
    """Lưới giống `search_hp` của code gốc: i * (max - 0.1) / steps + 0.1, i = 0..steps-1.
    Ví dụ [7.0, 200] cho beta từ 0.1 tới ~7.07; [3.0, 20] cho alpha từ 0.1 tới ~2.86."""
    return [i * (max_value - 0.1) / steps + 0.1 for i in range(steps)]


@torch.no_grad()
def search_alpha_beta(val_feats, val_labels, W, keys, values, search_alpha, search_beta) -> SearchResult:
    """Dò lưới như `search_hp` của code gốc, duyệt beta ngoài, alpha trong, giữ tổ hợp đầu tiên
    đạt accuracy cao nhất (cùng cách phá hoà với code gốc).

    search_alpha, search_beta: [giá trị lớn nhất, số bước], ví dụ [3.0, 20] và [7.0, 200].
    `keys` có thể là keys gốc (Tip-Adapter) hoặc keys đã train (Tip-Adapter-F).
    """
    alphas, betas = make_grid(*search_alpha), make_grid(*search_beta)
    clip_logits = zero_shot_logits(val_feats, W)
    affinity = val_feats @ keys.t()       # tính một lần, chỉ đổi beta
    grid = np.zeros((len(betas), len(alphas)))
    best = (-1.0, 0.0, 0.0)
    for i, beta in enumerate(betas):
        cache = torch.exp(-beta * (1.0 - affinity)) @ values
        for j, alpha in enumerate(alphas):
            acc = topk_accuracy(clip_logits + alpha * cache, val_labels, 1)
            grid[i, j] = acc
            if acc > best[0]:
                best = (acc, alpha, beta)
    return SearchResult(best[1], best[2], best[0], grid, alphas, betas)
