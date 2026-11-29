"""Backend FastAPI. Chủ: TV4.

    uvicorn app.backend.main:app --reload --port 8000

Các route bên dưới mới là khung, trả 501 cho tới khi TV4 nối với Catalog.
"""

from __future__ import annotations

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from .schemas import AddProductResponse, Health, PredictResponse, Product, StudyLog

app = FastAPI(title="Tip-Adapter Grocery")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _todo():
    raise HTTPException(status_code=501, detail="TODO(TV4)")


@app.get("/api/health", response_model=Health)
def health():
    _todo()


@app.post("/api/predict", response_model=PredictResponse)
async def predict(image: UploadFile = File(...)):
    _todo()


@app.get("/api/products", response_model=list[Product])
def list_products():
    _todo()


@app.post("/api/products", response_model=AddProductResponse)
async def add_product(name: str = Form(...), images: list[UploadFile] = File(...)):
    _todo()


@app.delete("/api/products/{product_id}")
def delete_product(product_id: str):
    _todo()


@app.post("/api/study/log")
def study_log(entry: StudyLog):
    _todo()
