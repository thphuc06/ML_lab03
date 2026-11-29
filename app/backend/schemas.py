"""Kiểu dữ liệu request/response của API. Chủ: TV4. Khớp bảng trong app/README.md."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel


class Health(BaseModel):
    status: str
    backbone: str
    device: str
    n_products: int


class Suggestion(BaseModel):
    product_id: str
    name: str
    score: float          # độ tin cậy 0-1 (softmax của logits)
    example_url: str      # ảnh mẫu của món để người dùng đối chiếu


class PredictResponse(BaseModel):
    top_k: list[Suggestion]
    uncertain: bool       # True khi điểm cao nhất dưới ngưỡng
    latency_ms: float


class Product(BaseModel):
    product_id: str
    name: str
    n_images: int
    example_url: str


class AddProductResponse(BaseModel):
    product_id: str
    name: str
    n_images: int
    add_time_ms: float


class StudyLog(BaseModel):
    participant_id: str               # mã ẩn danh: P01, P02, ...
    trial_id: int
    mode: Literal["manual", "top3"]
    target_id: str                    # đáp án đúng
    chosen_id: str                    # người thử chọn
    elapsed_ms: float
