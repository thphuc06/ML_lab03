"""Lọc rau củ quả và sinh split bằng `python scripts/prepare_grocery.py`."""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath

from PIL import Image, ImageOps


ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "data/grocery_store/dataset"
OUTPUT = ROOT / "data/splits/grocery_produce.json"
PRODUCE = {"Fruit", "Vegetables"}
VAL_MISSING = {"Nectarine", "Papaya", "Plum", "Garlic"}
VAL_PER_MISSING_CLASS = 3
MIN_TRAIN = 16

SourceRow = tuple[str, int]
SplitRow = tuple[str, int, str]


def read_coarse_names() -> dict[int, str]:
    names = {}
    with (DATASET / "classes.csv").open(encoding="utf-8-sig", newline="") as source:
        for row in csv.DictReader(source):
            coarse_id = int(row["Coarse Class ID (int)"])
            names[coarse_id] = row["Coarse Class Name (str)"]
    return names


def read_produce(split: str) -> list[SourceRow]:
    rows = []
    with (DATASET / f"{split}.txt").open(encoding="utf-8-sig", newline="") as source:
        for path, _fine_id, coarse_id in csv.reader(source, skipinitialspace=True):
            parts = PurePosixPath(path).parts
            if len(parts) < 4 or parts[0] != split or ".." in parts or "\\" in path:
                raise ValueError(f"Đường dẫn bất hợp lệ trong {split}.txt: {path}")
            if parts[1] in PRODUCE:
                rows.append((path, int(coarse_id)))
    return rows


def supplement_validation(
    train: list[SourceRow], val: list[SourceRow], names: dict[int, str]
) -> list[SourceRow]:
    train_by_class = defaultdict(list)
    for row in train:
        train_by_class[row[1]].append(row)

    missing = train_by_class.keys() - {coarse_id for _, coarse_id in val}
    missing_names = {names[coarse_id] for coarse_id in missing}
    if missing_names != VAL_MISSING:
        raise ValueError(f"Danh sách lớp thiếu validation thay đổi: {sorted(missing_names)}")

    moved = []
    for coarse_id in sorted(missing):
        moved.extend(sorted(train_by_class[coarse_id])[:VAL_PER_MISSING_CLASS])
    return moved


def validate_images(splits: dict[str, list[SplitRow]]) -> None:
    seen: dict[tuple[tuple[int, int], bytes], tuple[str, str]] = {}
    for split, rows in splits.items():
        for relative_path, _, _ in rows:
            path = DATASET / relative_path
            if not path.is_file():
                raise FileNotFoundError(path)
            with Image.open(path) as image:
                rgb = ImageOps.exif_transpose(image).convert("RGB")
                fingerprint = rgb.size, hashlib.sha256(rgb.tobytes()).digest()
            other_split, other_path = seen.setdefault(fingerprint, (split, relative_path))
            if other_split != split:
                raise ValueError(
                    f"Ảnh trùng nội dung giữa {other_split} và {split}: "
                    f"{other_path} / {relative_path}"
                )


def write_split(splits: dict[str, list[SplitRow]]) -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    sections = []
    for split, rows in splits.items():
        entries = ",\n".join(f"    {json.dumps(row)}" for row in rows)
        sections.append(f'  "{split}": [\n{entries}\n  ]')
    OUTPUT.write_text("{\n" + ",\n".join(sections) + "\n}\n", encoding="utf-8", newline="\n")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    names = read_coarse_names()
    original = {split: read_produce(split) for split in ("train", "val", "test")}
    original_counts = {split: len(rows) for split, rows in original.items()}
    coarse_ids = {coarse_id for rows in original.values() for _, coarse_id in rows}
    labels = {coarse_id: label for label, coarse_id in enumerate(sorted(coarse_ids))}

    moved = supplement_validation(original["train"], original["val"], names)
    moved_rows = set(moved)
    original["train"] = [row for row in original["train"] if row not in moved_rows]
    original["val"].extend(moved)

    counts = Counter(coarse_id for _, coarse_id in original["train"])
    below_minimum = {names[c]: counts[c] for c in sorted(coarse_ids) if counts[c] < MIN_TRAIN}
    if below_minimum:
        raise ValueError(f"Lớp có dưới {MIN_TRAIN} ảnh train: {below_minimum}")

    splits = {
        split: [(path, labels[c], names[c]) for path, c in rows]
        for split, rows in original.items()
    }
    validate_images(splits)
    write_split(splits)

    minimum = min(counts.values())
    smallest = ", ".join(sorted(names[c] for c in counts if counts[c] == minimum))
    print(f"{len(labels)} lớp, {len(moved)} ảnh chuyển từ train sang val")
    for split, rows in splits.items():
        print(f"{split}: {len(rows)} ảnh (gốc sau lọc: {original_counts[split]})")
    print(f"Train ít nhất: {minimum} ảnh/lớp ({smallest})")
    print(f"Đã kiểm tra đường dẫn và ảnh trùng giữa các tập: {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
