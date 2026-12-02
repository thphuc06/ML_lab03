"""Nạp CLIP và mã hoá ảnh/chữ. Chủ: TV2.

CLIP pretrained là phần TÁI SỬ DỤNG (OpenAI, license MIT), đóng băng hoàn toàn: không train lại.
Mọi vector trả ra đều đã chuẩn hoá L2 và ở dạng float32, nên tích vô hướng chính là cosine similarity.

Kích thước (C = số chiều vector, RN50 là 1024, ViT-B/16 là 512):
    encode_images          -> features [M, C], labels [M]
    build_text_classifier  -> W [N, C]

Khác code gốc: code gốc giữ vector ở float16 (CLIP chạy fp16 trên GPU). Pipeline này đổi sang
float32 ngay sau encoder để phép chuẩn hoá và các bước sau ổn định, và chạy được cả trên CPU (app).
Chênh lệch accuracy do việc này rất nhỏ; ghi trong report mục V.A nếu có.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import torch
from tqdm import tqdm


def load_clip(backbone: str = "RN50", device: str = "cuda"):
    """Trả về (model, preprocess) của CLIP, model ở chế độ eval.

    Nguồn: package `clip` của OpenAI (cài từ requirements.txt), cùng mã với bản sao trong
    third_party/Tip-Adapter/clip. Trọng số tải về ~/.cache/clip ở lần chạy đầu.
    """
    import clip

    model, preprocess = clip.load(backbone, device=device)
    model.eval()
    return model, preprocess


def _normalize(x: torch.Tensor) -> torch.Tensor:
    return x / x.norm(dim=-1, keepdim=True)


@torch.no_grad()
def encode_images(model, loader, device: str, desc: str = "encode"):
    """Chạy toàn bộ loader qua image encoder, trả về (features [M, C] đã chuẩn hoá, labels [M])."""
    feats, labels = [], []
    for images, target in tqdm(loader, desc=desc, leave=False, disable=None):  # disable=None: tắt khi ghi ra file
        feats.append(_normalize(model.encode_image(images.to(device)).float()))
        labels.append(target)
    return torch.cat(feats), torch.cat(labels).to(device)


@torch.no_grad()
def encode_pil(model, preprocess, images: list, device: str) -> torch.Tensor:
    """Mã hoá một danh sách ảnh PIL (dùng cho app: ảnh chụp, ảnh món mới). Trả về [M, C] đã chuẩn hoá."""
    batch = torch.stack([preprocess(img.convert("RGB")) for img in images]).to(device)
    return _normalize(model.encode_image(batch).float())


def encode_samples_cached(model, preprocess, samples, device: str, cache_file: str | Path, batch_size: int = 64, num_workers: int = 4):
    """Mã hoá ảnh val/test một lần rồi lưu vào outputs/, lần sau đọc lại cho nhanh.

    File cache lưu kèm dấu vân tay danh sách ảnh: split đổi thì tự mã hoá lại, không dùng nhầm cache cũ.
    Chỉ dùng cho ảnh không augmentation (val, test). Ảnh mẫu của cache dùng `cache.build_cache`.
    """
    from .data import make_loader

    fingerprint = hashlib.sha1("\n".join(f"{s.path}|{s.label}" for s in samples).encode()).hexdigest()
    cache_file = Path(cache_file)
    if cache_file.exists():
        saved = torch.load(cache_file, map_location=device)
        if saved.get("fingerprint") == fingerprint:
            return saved["features"], saved["labels"]
    loader = make_loader(samples, preprocess, batch_size=batch_size, shuffle=False, num_workers=num_workers)
    features, labels = encode_images(model, loader, device, desc=cache_file.stem)
    cache_file.parent.mkdir(parents=True, exist_ok=True)
    torch.save({"features": features, "labels": labels, "fingerprint": fingerprint}, cache_file)
    return features, labels


@torch.no_grad()
def build_text_classifier(model, classnames: list[str], templates: list[str], device: str) -> torch.Tensor:
    """Dựng W [N, C]: điền tên lớp vào từng mẫu câu, mã hoá, chuẩn hoá, lấy trung bình theo mẫu câu,
    chuẩn hoá lại (như `clip_classifier` của code gốc). Code gốc xếp W thành [C, N]; ở đây là [N, C]."""
    import clip

    weights = []
    for name in classnames:
        texts = [t.format(name.replace("_", " ")) for t in templates]
        emb = _normalize(model.encode_text(clip.tokenize(texts).to(device)).float())
        weights.append(_normalize(emb.mean(dim=0)))
    return torch.stack(weights)
