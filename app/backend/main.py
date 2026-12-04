"""Backend FastAPI của app gợi ý mã hàng rau củ quả. Chủ: TV4.

Chạy ở thư mục gốc repo, đã kích hoạt .venv:
    uvicorn app.backend.main:app --port 8000

Biến môi trường (tuỳ chọn):
    APP_DEVICE     cuda | cpu        (mặc định theo configs/default.yaml: auto)
    APP_CONFIG     đường dẫn config  (mặc định configs/grocery.yaml)
    APP_STORE_DIR  thư mục lưu danh mục (mặc định app/backend/store/), ví dụ để chạy thử với store riêng
    APP_STUDY_DIR  thư mục ghi log user test (mặc định user_study/responses/), ví dụ khi tập dượt

Mọi xử lý model nằm trong `Catalog` (catalog.py); file này chỉ nhận request, kiểm tra đầu vào, gọi
Catalog và đổi kết quả sang kiểu trong schemas.py. Hợp đồng API: bảng trong app/README.md.
Tài liệu API tự sinh: http://localhost:8000/docs
"""

from __future__ import annotations

import csv
import os
import threading
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from tipgrocery.utils import ROOT

from .catalog import DEFAULT_CONFIG, STORE_DIR, Catalog, EmptyCatalogError, image_from_bytes
from .schemas import (PARTICIPANT_PATTERN, AddProductResponse, Health, OkResponse, PredictResponse, Product,
                      StudyLog, StudyPlan, StudyTrial, Suggestion)
from .study import DEFAULT_N_PER_MODE, build_plan

MAX_UPLOAD_MB = 15                                  # giới hạn mỗi file ảnh upload
# Log user test (TV5 phân tích trong user_study/analyze.ipynb). APP_STUDY_DIR: ghi chỗ khác khi chạy thử/tập dượt,
# để log nháp không lẫn vào dữ liệu thật.
STUDY_DIR = Path(os.environ.get("APP_STUDY_DIR") or ROOT / "user_study" / "responses")
STUDY_FIELDS = ["timestamp", "participant_id", "trial_id", "mode", "target_id", "chosen_id", "correct", "elapsed_ms"]
_study_lock = threading.Lock()                      # tránh hai request ghi cùng một file CSV một lúc


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Nạp CLIP và danh mục MỘT lần lúc khởi động (lần đầu dựng từ split có thể mất ~1 phút)."""
    app.state.catalog = Catalog(
        config=os.environ.get("APP_CONFIG", DEFAULT_CONFIG),
        store_dir=os.environ.get("APP_STORE_DIR") or STORE_DIR,
        device=os.environ.get("APP_DEVICE") or None,
    )
    app.state.catalog.warmup()   # để request đầu tiên không chậm vì GPU khởi động
    yield


app = FastAPI(title="Tip-Adapter Grocery", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],   # frontend Vite
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------- tiện ích

def _catalog(request: Request) -> Catalog:
    return request.app.state.catalog


def _example_url(request: Request, product_id: str) -> str:
    """URL đầy đủ tới ảnh mẫu của món (frontend chạy ở cổng khác nên cần URL tuyệt đối)."""
    return str(request.url_for("product_image", product_id=product_id))


async def _read_image(upload: UploadFile):
    """Đọc file upload thành ảnh PIL; file quá lớn hoặc không phải ảnh thì trả lỗi 400."""
    data = await upload.read()
    if len(data) > MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(400, f"Ảnh '{upload.filename}' lớn hơn {MAX_UPLOAD_MB} MB.")
    try:
        return await run_in_threadpool(image_from_bytes, data)
    except ValueError as exc:
        raise HTTPException(400, f"'{upload.filename}': {exc}") from exc


# ---------------------------------------------------------------------- routes

@app.get("/api/health", response_model=Health)
def health(request: Request):
    info = _catalog(request).info()
    return Health(status="ok", backbone=info["backbone"], device=info["device"], n_products=info["n_products"],
                  n_keys=info["n_keys"], threshold=info["threshold"], shots=info["shots"])


@app.post("/api/predict", response_model=PredictResponse)
async def predict(request: Request, image: UploadFile = File(...), k: int = Query(3, ge=1, le=10)):
    """Quầy cân: một ảnh -> top-k món kèm độ tin cậy, cờ "không chắc" và thời gian model."""
    img = await _read_image(image)
    try:
        # Model chạy trong thread pool để không chặn các request khác trong lúc tính.
        out = await run_in_threadpool(_catalog(request).predict, img, k)
    except EmptyCatalogError as exc:   # chỉ lỗi danh mục rỗng; lỗi khác (GPU, ...) vẫn là 500
        raise HTTPException(409, str(exc)) from exc
    return PredictResponse(
        top_k=[Suggestion(product_id=s["product_id"], name=s["name"], score=s["score"],
                          example_url=_example_url(request, s["product_id"])) for s in out["top_k"]],
        uncertain=out["uncertain"],
        latency_ms=out["latency_ms"],
    )


@app.get("/api/products", response_model=list[Product])
def list_products(request: Request):
    """Danh mục: mọi món đang có, theo thứ tự trong cache."""
    return [
        Product(product_id=p["product_id"], name=p["name"], n_images=p["n_images"],
                example_url=_example_url(request, p["product_id"]), prompt_name=p["prompt_name"], source=p["source"])
        for p in _catalog(request).list_products()
    ]


@app.post("/api/products", response_model=AddProductResponse)
async def add_product(
    request: Request,
    name: str = Form(...),
    images: list[UploadFile] = File(...),
    prompt_name: str | None = Form(None),
):
    """Thêm món: tên + vài ảnh -> thêm vào cache, dùng được ngay, KHÔNG train lại."""
    pil_images = [await _read_image(f) for f in images]
    try:
        out = await run_in_threadpool(_catalog(request).add_product, name, pil_images, prompt_name)
    except ValueError as exc:   # tên trống/trùng, số ảnh ngoài 1..K
        raise HTTPException(400, str(exc)) from exc
    return AddProductResponse(**out)


@app.get("/api/products/{product_id}/image", name="product_image")
def product_image(request: Request, product_id: str):
    """Ảnh mẫu của một món (ảnh iconic của dataset, hoặc ảnh chụp đầu tiên của món người dùng thêm)."""
    try:
        path = _catalog(request).example_path(product_id)
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from exc
    if not path.exists():
        raise HTTPException(404, f"Thiếu file ảnh mẫu của '{product_id}'.")
    return FileResponse(path)


@app.delete("/api/products/{product_id}", response_model=OkResponse)
async def delete_product(request: Request, product_id: str):
    try:
        await run_in_threadpool(_catalog(request).delete_product, product_id)
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from exc
    return OkResponse(ok=True)


@app.get("/api/study/trials", response_model=StudyPlan)
def study_trials(
    request: Request,
    participant_id: str = Query(..., pattern=PARTICIPANT_PATTERN),
    n_per_mode: int = Query(DEFAULT_N_PER_MODE, ge=1, le=50),
):
    """Màn hình Thử nghiệm: kế hoạch lượt thử của một người (ảnh test, chế độ, thứ tự). Xem study.py.

    Ảnh lấy theo danh mục hiện tại: không thêm/xoá món trong lúc đang chạy user test.
    """
    catalog = _catalog(request)
    try:
        samples = catalog.split_samples("test")
        plan = build_plan(samples, participant_id, n_per_mode, catalog.seed)
    except FileNotFoundError as exc:   # chưa có split của TV3
        raise HTTPException(409, str(exc)) from exc
    except ValueError as exc:          # không đủ ảnh test
        raise HTTPException(400, str(exc)) from exc
    names = {p["product_id"]: p["name"] for p in catalog.list_products()}
    trials = [
        StudyTrial(trial_id=t["trial_id"], block=t["block"], mode=t["mode"],
                   image_url=str(request.url_for("study_image", index=t["sample_index"])),
                   target_id=t["target_id"], target_name=names[t["target_id"]])
        for t in plan["trials"]
    ]
    return StudyPlan(participant_id=participant_id, group=plan["group"], order=plan["order"],
                     n_per_mode=n_per_mode, trials=trials, logged_trial_ids=_logged_trial_ids(participant_id))


def _logged_trial_ids(participant_id: str) -> list[int]:
    """Các trial_id mà người thử này đã có trong log (buổi trước bị ngắt giữa chừng)."""
    path = STUDY_DIR / f"{participant_id}.csv"
    if not path.exists():
        return []
    with _study_lock, open(path, newline="", encoding="utf-8") as f:
        return sorted({int(row["trial_id"]) for row in csv.DictReader(f) if row.get("trial_id", "").isdigit()})


@app.get("/api/study/images/{index}", name="study_image")
def study_image(request: Request, index: int):
    """Ảnh test thứ `index` của danh mục hiện tại. Chỉ trả ảnh trong danh sách này (không nhận đường dẫn)."""
    try:
        samples = _catalog(request).split_samples("test")
    except FileNotFoundError as exc:
        raise HTTPException(409, str(exc)) from exc
    if not 0 <= index < len(samples):
        raise HTTPException(404, "Không có ảnh thử nghiệm này.")
    return FileResponse(samples[index].path)


@app.post("/api/study/log", response_model=OkResponse)
def study_log(entry: StudyLog):
    """Màn hình Thử nghiệm: ghi một lượt chọn vào user_study/responses/<participant_id>.csv.

    Chỉ lưu mã ẩn danh, không lưu tên hay ảnh người thử. `correct` tính sẵn để TV5 phân tích.
    """
    path = STUDY_DIR / f"{entry.participant_id}.csv"
    row = {
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        **entry.model_dump(),
        "correct": int(entry.chosen_id == entry.target_id),
    }
    with _study_lock:
        STUDY_DIR.mkdir(parents=True, exist_ok=True)
        new_file = not path.exists()
        with open(path, "a", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=STUDY_FIELDS)
            if new_file:
                writer.writeheader()
            writer.writerow(row)
    return OkResponse(ok=True)
