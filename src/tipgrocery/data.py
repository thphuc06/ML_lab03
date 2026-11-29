"""Đọc dữ liệu: file split, lấy K ảnh mỗi lớp, DataLoader. Chủ: TV2.

Định dạng file split (giống `split_zhou_*.json` của CoOp mà code gốc dùng, để OxfordPets và
Grocery đọc chung một hàm):

    {
      "train": [["<đường dẫn tương đối tới image_root>", <label int>, "<tên lớp>"], ...],
      "val":   [...],
      "test":  [...]
    }

Chống rò rỉ dữ liệu (docs/quy_uoc.md mục 2):
    - Cache và Tip-Adapter-F chỉ dùng ảnh lấy từ "train".
    - alpha, beta, epoch chỉ được chọn trên "val".
    - "test" chỉ dùng một lần để báo kết quả cuối.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Sample:
    path: Path      # đường dẫn tuyệt đối tới ảnh
    label: int
    classname: str


@dataclass
class SplitDataset:
    name: str
    classnames: list[str]          # theo thứ tự label 0..N-1
    train: list[Sample] = field(default_factory=list)
    val: list[Sample] = field(default_factory=list)
    test: list[Sample] = field(default_factory=list)


def load_split(split_file: str | Path, image_root: str | Path, name: str = "") -> SplitDataset:
    """Đọc file split JSON thành SplitDataset. Tên lớp lấy theo thứ tự label."""
    raise NotImplementedError("TV2")


def sample_few_shot(samples: list[Sample], shots: int, seed: int) -> list[Sample]:
    """Lấy ngẫu nhiên `shots` ảnh mỗi lớp từ `samples` (thường là split train), cố định theo seed.

    Cùng (samples, shots, seed) phải luôn ra cùng một tập ảnh: cả nhóm so sánh được với nhau.
    """
    raise NotImplementedError("TV2")


def train_transform(n_px: int = 224):
    """Augmentation cho ảnh mẫu như code gốc: RandomResizedCrop(scale=(0.5, 1)), lật ngang,
    chuẩn hoá màu theo CLIP."""
    raise NotImplementedError("TV2")


def make_loader(samples: list[Sample], transform, batch_size: int, shuffle: bool, num_workers: int = 4):
    """DataLoader trả về (ảnh tensor, label). Loader dựng cache phải để shuffle=False."""
    raise NotImplementedError("TV2")
