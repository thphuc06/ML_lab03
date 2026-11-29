"""Zero-shot CLIP, Tip-Adapter (không train) và Tip-Adapter-F. Chủ: TV2.

Ký hiệu (khớp paper và docs/tai_lieu/tip_adapter_giai_thich.md):
    f       [B, C]   vector ảnh cần đoán
    W       [N, C]   vector chữ của N lớp
    keys    [NK, C]  F_train
    values  [NK, N]  L_train

    zero-shot:  logits = 100 * f W^T
    affinity:   A = exp(-beta * (1 - f keys^T))                  (Eq. 3)
    Tip:        logits = 100 * f W^T + alpha * A values           (Eq. 4)

Tip-Adapter-F: biến keys thành tham số học được (nn.Linear không bias, khởi tạo bằng keys),
values và CLIP vẫn đóng băng; loss cross-entropy, AdamW, lịch cosine.
"""

from __future__ import annotations


def zero_shot_logits(f, W):
    raise NotImplementedError("TV2")


def cache_logits(f, keys, values, beta: float):
    raise NotImplementedError("TV2")


def tip_adapter_logits(f, W, keys, values, alpha: float, beta: float):
    raise NotImplementedError("TV2")


def train_tip_adapter_f(model, cache, W, train_loader, val_feats, val_labels, cfg: dict, test_feats=None, test_labels=None):
    """Train key của cache, trả về (keys đã train, history).

    Chọn epoch tốt nhất theo cfg["tip_adapter_f"]["select_on"]:
        "val"  : cách của nhóm (đúng protocol, không nhìn test)
        "test" : cách của code gốc (main.py dòng 111-127), chỉ để so sánh trong report
    history: list dict mỗi epoch {epoch, loss, train_acc, val_top1, test_top1 (nếu có)}.
    """
    raise NotImplementedError("TV2")
