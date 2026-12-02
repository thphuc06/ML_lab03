"""Zero-shot CLIP, Tip-Adapter (không train) và Tip-Adapter-F. Chủ: TV2.

Ký hiệu (khớp paper và docs/tai_lieu/tip_adapter_giai_thich.md):
    f       [B, C]   vector ảnh cần đoán
    W       [N, C]   vector chữ của N lớp
    keys    [NK, C]  F_train
    values  [NK, N]  L_train

    zero-shot:  logits = 100 * f W^T
    affinity:   A = exp(-beta * (1 - f keys^T))                  (Eq. 3)
    Tip:        logits = 100 * f W^T + alpha * A values           (Eq. 4)

Tip-Adapter-F: biến keys thành tham số học được (khởi tạo bằng keys của cache),
values và CLIP vẫn đóng băng; loss cross-entropy, AdamW, lịch cosine.
"""

from __future__ import annotations

import torch
import torch.nn.functional as F
from tqdm import tqdm

from .metrics import topk_accuracy


def zero_shot_logits(f: torch.Tensor, W: torch.Tensor) -> torch.Tensor:
    """[B, N]. Số 100 là nhiệt độ (logit scale) CLIP đã học, giống code gốc."""
    return 100.0 * f @ W.t()


def cache_logits(f: torch.Tensor, keys: torch.Tensor, values: torch.Tensor, beta: float) -> torch.Tensor:
    """[B, N]. A = exp(-beta (1 - cos)) nằm trong (0, 1]; mỗi ảnh mẫu góp phiếu A vào lớp của nó."""
    affinity = f @ keys.t()                               # [B, NK] cosine với từng ảnh mẫu
    return torch.exp(-beta * (1.0 - affinity)) @ values   # [B, NK] x [NK, N]


def tip_adapter_logits(f, W, keys, values, alpha: float, beta: float) -> torch.Tensor:
    """Eq. 4: zero-shot + alpha * cache. alpha = 0 thì quay về CLIP zero-shot."""
    return zero_shot_logits(f, W) + alpha * cache_logits(f, keys, values, beta)


def train_tip_adapter_f(model, cache, W, train_loader, val_feats, val_labels, cfg: dict, device: str,
                        test_feats=None, test_labels=None):
    """Train key của cache (Tip-Adapter-F), trả về (keys đã train [NK, C], history, best_epoch).

    Giống `run_tip_adapter_F` của code gốc: AdamW(lr, eps=1e-4), CosineAnnealingLR theo tổng số bước,
    alpha/beta giữ ở giá trị khởi tạo trong lúc train, CLIP không tính gradient.

    Chọn epoch tốt nhất theo cfg["tip_adapter_f"]["select_on"]:
        "val"  : cách của nhóm (đúng protocol, không nhìn test)
        "test" : cách của code gốc (main.py dòng 111-127), chỉ để so sánh trong report
    history: list dict mỗi epoch {epoch, loss, train_acc, lr, val_top1, test_top1 (nếu có test)}.
    """
    hp = cfg["tip_adapter_f"]
    select_on = hp["select_on"]
    if select_on == "test" and test_feats is None:
        raise ValueError("select_on='test' cần test_feats")
    alpha, beta = cfg["tip_adapter"]["init_alpha"], cfg["tip_adapter"]["init_beta"]

    keys = torch.nn.Parameter(cache.keys.detach().clone())
    optimizer = torch.optim.AdamW([keys], lr=hp["lr"], eps=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, hp["epochs"] * len(train_loader))

    history, best_score, best_epoch, best_keys = [], -1.0, -1, None
    for epoch in range(hp["epochs"]):
        losses, correct, seen = [], 0.0, 0
        for images, target in tqdm(train_loader, desc=f"Tip-F {epoch + 1}/{hp['epochs']}", leave=False, disable=None):
            target = target.to(device)
            with torch.no_grad():
                f = model.encode_image(images.to(device)).float()
                f = f / f.norm(dim=-1, keepdim=True)
            logits = tip_adapter_logits(f, W, keys, cache.values, alpha, beta)
            loss = F.cross_entropy(logits, target)
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
            scheduler.step()
            losses.append(loss.item())
            correct += (logits.argmax(1) == target).sum().item()
            seen += len(target)

        with torch.no_grad():
            row = {
                "epoch": epoch,
                "loss": sum(losses) / len(losses),
                "train_acc": 100.0 * correct / seen,
                "lr": scheduler.get_last_lr()[0],
                "val_top1": topk_accuracy(tip_adapter_logits(val_feats, W, keys, cache.values, alpha, beta), val_labels, 1),
            }
            if test_feats is not None:
                row["test_top1"] = topk_accuracy(
                    tip_adapter_logits(test_feats, W, keys, cache.values, alpha, beta), test_labels, 1)
        history.append(row)
        score = row["val_top1"] if select_on == "val" else row["test_top1"]
        if score > best_score:
            best_score, best_epoch, best_keys = score, epoch, keys.detach().clone()
    return best_keys, history, best_epoch
