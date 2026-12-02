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

import json
import random
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

import torch
from PIL import Image
from torch.utils.data import DataLoader, Dataset

# Chuẩn hoá màu của CLIP (giống code gốc và clip.load)
CLIP_MEAN = (0.48145466, 0.4578275, 0.40821073)
CLIP_STD = (0.26862954, 0.26130258, 0.27577711)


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
    split = json.loads(Path(split_file).read_text(encoding="utf-8"))
    root = Path(image_root)

    def convert(items) -> list[Sample]:
        return [Sample(root / path, int(label), classname) for path, label, classname in items]

    train, val, test = convert(split["train"]), convert(split["val"]), convert(split.get("test", []))

    label_to_name: dict[int, str] = {}
    for s in train + val + test:
        label_to_name.setdefault(s.label, s.classname)
    n_classes = max(label_to_name) + 1
    missing = [i for i in range(n_classes) if i not in label_to_name]
    if missing:
        raise ValueError(f"Label không liên tục, thiếu: {missing[:10]}")
    classnames = [label_to_name[i] for i in range(n_classes)]
    return SplitDataset(name or Path(split_file).stem, classnames, train, val, test)


def sample_few_shot(samples: list[Sample], shots: int, seed: int) -> list[Sample]:
    """Lấy ngẫu nhiên `shots` ảnh mỗi lớp từ `samples` (thường là split train), cố định theo seed.

    Giống `generate_fewshot_dataset` của code gốc: duyệt lớp theo thứ tự xuất hiện, `random.sample`
    khi đủ ảnh, `random.choices` (có lặp) khi lớp có ít hơn `shots` ảnh. Dùng bộ sinh số riêng
    `random.Random(seed)` nên với seed 1 ra đúng tập ảnh như code gốc, và không phụ thuộc lệnh random
    nào khác chạy trước đó.
    """
    rng = random.Random(seed)
    by_label: dict[int, list[Sample]] = defaultdict(list)
    for s in samples:
        by_label[s.label].append(s)
    out: list[Sample] = []
    for items in by_label.values():
        out.extend(rng.sample(items, shots) if len(items) >= shots else rng.choices(items, k=shots))
    return out


def train_transform(n_px: int = 224):
    """Augmentation cho ảnh mẫu như code gốc: cắt ngẫu nhiên giữ 50-100% diện tích, lật ngang,
    chuẩn hoá màu theo CLIP."""
    import torchvision.transforms as T

    return T.Compose([
        T.RandomResizedCrop(size=n_px, scale=(0.5, 1), interpolation=T.InterpolationMode.BICUBIC),
        T.RandomHorizontalFlip(p=0.5),
        T.ToTensor(),
        T.Normalize(mean=CLIP_MEAN, std=CLIP_STD),
    ])


class ImageDataset(Dataset):
    """Trả về (ảnh đã transform, label)."""

    def __init__(self, samples: list[Sample], transform):
        self.samples = samples
        self.transform = transform

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, idx: int):
        s = self.samples[idx]
        image = Image.open(s.path).convert("RGB")
        return self.transform(image), s.label


def make_loader(samples: list[Sample], transform, batch_size: int, shuffle: bool, num_workers: int = 4) -> DataLoader:
    """DataLoader trả về (ảnh tensor, label). Loader dựng cache phải để shuffle=False.

    Windows: script dùng num_workers > 0 phải có `if __name__ == "__main__":`. Worker được giữ lại giữa
    các epoch (persistent_workers): trên Windows mỗi lần tạo lại worker mất ~7 giây, mà cache lặp 10 lượt
    và Tip-Adapter-F lặp 20 epoch trên cùng loader.
    """
    return DataLoader(
        ImageDataset(samples, transform),
        batch_size=batch_size,
        shuffle=shuffle,
        num_workers=num_workers,
        drop_last=False,
        pin_memory=torch.cuda.is_available(),
        persistent_workers=num_workers > 0,
    )
