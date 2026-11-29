"""Nạp CLIP và mã hoá ảnh/chữ. Chủ: TV2.

CLIP pretrained là phần TÁI SỬ DỤNG (OpenAI, license MIT), đóng băng hoàn toàn: không train lại.
Mọi vector trả ra đều đã chuẩn hoá L2, nên tích vô hướng chính là cosine similarity.

Kích thước (C = số chiều vector, RN50 là 1024, ViT-B/16 là 512):
    encode_images  -> [M, C]
    build_text_classifier -> W [N, C]
"""

from __future__ import annotations


def load_clip(backbone: str = "RN50", device: str = "cuda"):
    """Trả về (model, preprocess) của CLIP, model ở chế độ eval.

    TODO(TV2): chốt nguồn CLIP: package `clip` cài từ requirements.txt, hay bản sao trong
    third_party/Tip-Adapter/clip (giống hệt code gốc). Ghi lựa chọn vào docs/quyet_dinh.md.
    """
    raise NotImplementedError("TV2")


def encode_images(model, loader, device: str):
    """Chạy toàn bộ loader qua image encoder, trả về (features [M, C] đã chuẩn hoá, labels [M])."""
    raise NotImplementedError("TV2")


def build_text_classifier(model, classnames: list[str], templates: list[str], device: str):
    """Dựng W [N, C]: điền tên lớp vào từng mẫu câu, mã hoá, lấy trung bình theo mẫu câu, chuẩn hoá."""
    raise NotImplementedError("TV2")
