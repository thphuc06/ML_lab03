"""Mẫu câu prompt và tên lớp. Chủ: TV2 (mẫu câu), TV1 (tên lớp Grocery), TV3 (ablation prompt).

Cả nhóm dùng CÙNG mẫu câu mặc định cho cùng dataset. Ablation đổi prompt thì thêm khoá mới,
không sửa khoá mặc định.
"""

from __future__ import annotations

from pathlib import Path

import yaml

TEMPLATES: dict[str, list[str]] = {
    # Theo code gốc (datasets/oxford_pets.py)
    "oxford_pets": ["a photo of a {}, a type of pet."],
    # Mặc định của nhóm cho Grocery (TODO(TV3): chốt sau khi thử zero-shot trên val)
    "grocery": ["a photo of a {}, a type of fruit or vegetable."],
    # Dùng cho ablation prompt
    "grocery_plain": ["a photo of a {}."],
}


def get_templates(key: str) -> list[str]:
    return TEMPLATES[key]


def load_classnames(classnames_file: str | Path, raw_names: list[str]) -> list[str]:
    """Đổi tên thư mục lớp sang tên đọc được theo configs/grocery_classnames.yaml.

    Lớp không có trong file thì giữ tên gốc, thay '-' và '_' bằng khoảng trắng.
    """
    mapping = {}
    path = Path(classnames_file)
    if path.exists():
        mapping = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return [mapping.get(n, n.replace("-", " ").replace("_", " ").lower()) for n in raw_names]
