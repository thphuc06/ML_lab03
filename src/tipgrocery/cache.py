"""Cache key/value của Tip-Adapter. Chủ: TV2. TV4 dùng `add_class` / `remove_class` cho app.

Paper Eq. 1-2:
    keys   F_train [NK, C]: vector ảnh mẫu, mỗi ảnh lấy trung bình `augment_epoch` lượt augmentation
    values L_train [NK, N]: nhãn one-hot của ảnh mẫu

Cache chỉ dựng từ ảnh TRAIN. Ảnh val/test không bao giờ được đưa vào cache.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import torch
import torch.nn.functional as F
from tqdm import tqdm

from .data import make_loader, train_transform


@dataclass
class Cache:
    keys: torch.Tensor        # [NK, C] float32, đã chuẩn hoá
    values: torch.Tensor      # [NK, N] float32 one-hot
    classnames: list[str]     # N tên lớp, thứ tự khớp cột của values

    @property
    def n_classes(self) -> int:
        return self.values.shape[1]


@torch.no_grad()
def build_cache(model, samples, classnames: list[str], augment_epoch: int, device: str,
                batch_size: int = 256, num_workers: int = 4) -> Cache:
    """Dựng cache từ ảnh mẫu (đã lấy K-shot). Giống `build_cache_model` của code gốc:

    1. Chạy toàn bộ ảnh mẫu qua image encoder `augment_epoch` lượt, mỗi lượt augmentation ngẫu nhiên.
    2. Cộng vector CHƯA chuẩn hoá của các lượt, chia trung bình, rồi chuẩn hoá -> 1 key mỗi ảnh.
    3. Value là one-hot của nhãn.
    Loader để shuffle=False để lượt nào cũng giữ đúng thứ tự ảnh, phép trung bình mới gộp đúng ảnh.
    """
    loader = make_loader(samples, train_transform(), batch_size=batch_size, shuffle=False, num_workers=num_workers)
    total = None
    for epoch in range(augment_epoch):
        feats = [model.encode_image(images.to(device)).float()
                 for images, _ in tqdm(loader, desc=f"cache {epoch + 1}/{augment_epoch}", leave=False, disable=None)]
        feats = torch.cat(feats)
        total = feats if total is None else total + feats
    keys = total / augment_epoch
    keys = keys / keys.norm(dim=-1, keepdim=True)
    labels = torch.tensor([s.label for s in samples], device=device)
    values = F.one_hot(labels, num_classes=len(classnames)).float()
    return Cache(keys, values, list(classnames))


def add_class(cache: Cache, new_keys: torch.Tensor, classname: str) -> Cache:
    """Thêm một lớp mới vào cache mà KHÔNG train: nối key mới, thêm một cột vào values.

    new_keys: [k, C] vector ảnh mẫu của món mới, đã chuẩn hoá (ví dụ từ backbone.encode_pil).
    Dùng cho chức năng "thêm món mới" của app. Phía gọi hàm nhớ thêm vector chữ của lớp mới vào W.
    """
    nk, n = cache.values.shape
    k = new_keys.shape[0]
    old_values = torch.cat([cache.values, cache.values.new_zeros(nk, 1)], dim=1)
    new_values = cache.values.new_zeros(k, n + 1)
    new_values[:, n] = 1.0
    keys = torch.cat([cache.keys, new_keys.to(cache.keys)], dim=0)
    return Cache(keys, torch.cat([old_values, new_values], dim=0), cache.classnames + [classname])


def remove_class(cache: Cache, index: int) -> Cache:
    """Xoá lớp thứ `index` khỏi cache (bỏ các key của lớp đó và cột tương ứng). Dùng cho app."""
    keep_rows = cache.values[:, index] == 0
    keep_cols = [i for i in range(cache.n_classes) if i != index]
    return Cache(
        cache.keys[keep_rows],
        cache.values[keep_rows][:, keep_cols],
        [c for i, c in enumerate(cache.classnames) if i != index],
    )


def save_cache(cache: Cache, path: str | Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save({"keys": cache.keys.cpu(), "values": cache.values.cpu(), "classnames": cache.classnames}, path)


def load_cache(path: str | Path, device: str = "cpu") -> Cache:
    d = torch.load(path, map_location=device)
    return Cache(d["keys"], d["values"], d["classnames"])
