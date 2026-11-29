"""Danh mục sản phẩm của app: cache Tip-Adapter + tên món + ảnh mẫu. Chủ: TV4.

Dùng pipeline của TV2 (tipgrocery.backbone, tipgrocery.cache, tipgrocery.tip_adapter), không viết lại
công thức. Lưu ở app/backend/store/ (không commit):
    store/cache.pt          keys, values, W
    store/products.json     [{product_id, name, n_images, example}]
    store/examples/<id>/    ảnh mẫu để hiện trên giao diện
"""

from __future__ import annotations

from pathlib import Path

STORE_DIR = Path(__file__).resolve().parent / "store"


class Catalog:
    def __init__(self, store_dir: Path = STORE_DIR):
        self.store_dir = store_dir
        # TODO(TV4): nạp CLIP, nạp store nếu có; nếu chưa có thì dựng từ split train Grocery Store

    def predict(self, image, k: int = 3):
        """Trả về list (product_id, name, score) top-k và cờ uncertain."""
        raise NotImplementedError("TV4")

    def add_product(self, name: str, images: list) -> dict:
        """Mã hoá ảnh mẫu, gọi tipgrocery.cache.add_class, thêm vector chữ của tên món vào W, lưu store."""
        raise NotImplementedError("TV4")

    def list_products(self) -> list[dict]:
        raise NotImplementedError("TV4")

    def delete_product(self, product_id: str) -> None:
        raise NotImplementedError("TV4")
