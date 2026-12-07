"""Kiểu dữ liệu request/response của API. Chủ: TV4. Khớp bảng "Hợp đồng API" trong app/README.md.

So với bản khung ban đầu chỉ THÊM trường, không đổi hay bỏ trường cũ, nên phía gọi cũ không bị vỡ.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class Health(BaseModel):
    status: str
    backbone: str
    device: str
    n_products: int
    n_keys: int           # thêm: số ảnh mẫu (key) trong cache, = tổng n_images
    threshold: float      # thêm: ngưỡng "không chắc" đang dùng
    shots: int            # thêm: K, số ảnh mẫu tối đa mỗi món (frontend dùng để giới hạn màn hình Thêm món)


class Suggestion(BaseModel):
    product_id: str
    name: str
    score: float          # độ tin cậy 0-1 (softmax của logits Tip-Adapter)
    example_url: str      # ảnh mẫu của món để người dùng đối chiếu


class PredictResponse(BaseModel):
    top_k: list[Suggestion]
    uncertain: bool       # True khi điểm cao nhất dưới ngưỡng: app báo "không chắc", mở danh mục
    latency_ms: float     # thời gian model (preprocess + CLIP + cache), không gồm upload


class Product(BaseModel):
    product_id: str
    name: str
    n_images: int
    example_url: str
    prompt_name: str                       # thêm: tên điền vào prompt của CLIP
    source: Literal["grocery", "user"]     # thêm: món có sẵn từ Grocery Store hay món người dùng thêm


class AddProductResponse(BaseModel):
    product_id: str
    name: str
    n_images: int
    add_time_ms: float    # thời gian mã hoá ảnh + cập nhật cache và W (không train)


class OkResponse(BaseModel):
    ok: bool


# Mã ẩn danh người thử: P01, P02, ... Không lưu tên thật. Pattern cũng chặn tên file lạ (tên file log lấy từ mã này).
PARTICIPANT_PATTERN = r"^P\d{2,3}$"


class StudyTrial(BaseModel):
    trial_id: int                         # thứ tự lượt thử, 0, 1, 2, ... (ghi lại trong StudyLog)
    block: int                            # 0 = khối đầu, 1 = khối sau
    mode: Literal["manual", "top3"]
    image_url: str                        # ảnh test cần nhận diện (URL không lộ tên lớp)
    target_id: str                        # đáp án đúng, frontend gửi lại trong StudyLog
    target_name: str


class StudyPlan(BaseModel):
    participant_id: str
    group: int                            # 1: manual trước (mã lẻ), 2: top3 trước (mã chẵn)
    order: list[Literal["manual", "top3"]]
    n_per_mode: int
    trials: list[StudyTrial]
    logged_trial_ids: list[int]           # các lượt mã này đã có trong log (buổi trước bị ngắt): để làm tiếp, không làm lại


class StudyLog(BaseModel):
    participant_id: str = Field(pattern=PARTICIPANT_PATTERN)
    trial_id: int = Field(ge=0)
    mode: Literal["manual", "top3"]
    # product_id luôn là slug (chữ thường, số, gạch nối). Giới hạn như vậy cũng tránh ghi chuỗi lạ
    # (ví dụ công thức "=...") vào file CSV mà TV5 sẽ mở bằng Excel.
    target_id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]{0,79}$")   # đáp án đúng
    chosen_id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]{0,79}$")   # người thử chọn
    elapsed_ms: float = Field(ge=0)                        # từ lúc hiện ảnh tới lúc chọn
