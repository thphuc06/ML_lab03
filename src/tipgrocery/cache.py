"""Cache key/value của Tip-Adapter. Chủ: TV2. TV4 dùng `add_class` cho chức năng thêm món mới.

Paper Eq. 1-2:
    keys   F_train [NK, C]: vector ảnh mẫu, mỗi ảnh lấy trung bình `augment_epoch` lượt augmentation
    values L_train [NK, N]: nhãn one-hot của ảnh mẫu

Cache chỉ dựng từ ảnh TRAIN. Ảnh val/test không bao giờ được đưa vào cache.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass
class Cache:
    keys: "torch.Tensor"      # [NK, C]
    values: "torch.Tensor"    # [NK, N] one-hot
    classnames: list[str]     # N tên lớp, thứ tự khớp cột của values


def build_cache(model, samples, classnames: list[str], augment_epoch: int, device: str) -> Cache:
    """Dựng cache từ ảnh mẫu (đã lấy K-shot). Xem `build_cache_model` trong utils.py của code gốc."""
    raise NotImplementedError("TV2")


def add_class(cache: Cache, new_keys, classname: str) -> Cache:
    """Thêm một lớp mới vào cache mà KHÔNG train: nối key mới, thêm một cột vào values.

    Dùng cho chức năng "thêm món mới" của app. Nhớ cập nhật cả W (vector chữ của lớp mới)
    ở phía gọi hàm.
    """
    raise NotImplementedError("TV2")


def save_cache(cache: Cache, path: str | Path) -> None:
    raise NotImplementedError("TV2")


def load_cache(path: str | Path) -> Cache:
    raise NotImplementedError("TV2")
