"""Kiểm thử nhanh backend của app. Chủ: TV4.

    python app/smoke_test.py                 # khoảng 30 giây, không cần dataset hay file split
    python app/smoke_test.py --with-split    # thêm: dựng danh mục từ split của TV3, kiểm màn hình Thử nghiệm
    python app/smoke_test.py --device cpu

Gọi mọi route của API như frontend gọi, ngay trong tiến trình này (FastAPI TestClient), nên không cần
server đang chạy. Danh mục và log user test đặt trong một thư mục tạm, xoá khi xong: KHÔNG đụng
app/backend/store/ hay user_study/responses/.

Chế độ mặc định: danh mục rỗng (bỏ qua file split), thêm 3 món bằng ảnh tổng hợp (màu đỏ, vàng, xanh),
rồi kiểm dự đoán, lỗi đầu vào, ảnh mẫu, xoá món, log user test, lưu/nạp lại danh mục.
`--with-split`: dựng danh mục từ data/splits/grocery_produce.json (lần đầu ~40 giây trên GPU), kiểm
kế hoạch lượt thử, ảnh thử nghiệm và việc làm tiếp khi buổi thử bị ngắt.

Thoát mã 0 khi mọi kiểm tra qua, mã 1 khi có kiểm tra hỏng (in rõ kiểm tra nào). Chạy trước khi mở PR.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np
import yaml
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))   # `python app/smoke_test.py` chỉ thêm app/ vào sys.path

FAILED: list[str] = []


def check(cond: bool, message: str) -> None:
    print(f"  {'OK  ' if cond else 'FAIL'} {message}")
    if not cond:
        FAILED.append(message)


def color_image(rgb: tuple[int, int, int], seed: int) -> bytes:
    """Ảnh JPEG 256x256 một màu có nhiễu nhẹ (mỗi seed một ảnh khác nhau), thay cho ảnh chụp thật."""
    rng = np.random.default_rng(seed)
    pixels = np.clip(np.array(rgb) + rng.normal(0, 12, (256, 256, 3)), 0, 255).astype(np.uint8)
    buf = io.BytesIO()
    Image.fromarray(pixels).save(buf, "JPEG", quality=90)
    return buf.getvalue()


def files(field: str, images: list[bytes]) -> list[tuple]:
    return [(field, (f"img_{i}.jpg", data, "image/jpeg")) for i, data in enumerate(images)]


# Ba món tổng hợp: (tên hiển thị, tên cho prompt CLIP, màu, product_id mong đợi)
PRODUCTS = [("Cà chua", "tomato", (200, 30, 30), "ca-chua"),
            ("Chuối", "banana", (235, 205, 40), "chuoi"),
            ("Chanh xanh", "lime", (60, 170, 50), "chanh-xanh")]


def test_basic(client, catalog_cls, config: str, store: Path, study_dir: Path, shots: int) -> None:
    """Luồng chính trên danh mục rỗng + 3 món tổng hợp."""
    print("=== Danh mục, dự đoán, thêm/xoá món ===")
    h = client.get("/api/health").json()
    check(h["status"] == "ok" and h["n_products"] == 0, f"/api/health: {h['backbone']}, {h['device']}, danh mục rỗng")
    check(client.post("/api/predict", files=files("image", [color_image((200, 30, 30), 0)])).status_code == 409,
          "dự đoán khi danh mục rỗng -> 409")

    for i, (name, prompt, rgb, pid) in enumerate(PRODUCTS):
        r = client.post("/api/products", data={"name": name, "prompt_name": prompt},
                        files=files("images", [color_image(rgb, 100 * i + j) for j in range(4)]))
        body = r.json()
        check(r.status_code == 200 and body["product_id"] == pid and body["n_images"] == 4,
              f"thêm '{name}' -> {body.get('product_id')} trong {body.get('add_time_ms', 0):.0f} ms (không train)")

    bad = [("trùng tên", {"name": "chuối"}, [color_image((235, 205, 40), 9)]),
           ("tên trống", {"name": "  "}, [color_image((10, 10, 10), 9)]),
           ("file không phải ảnh", {"name": "Hỏng"}, None),
           (f"quá {shots} ảnh", {"name": "Quá nhiều"}, [color_image((90, 90, 90), j) for j in range(shots + 1)]),
           ("tên quá dài cho CLIP", {"name": "ữ" * 56}, [color_image((90, 90, 90), 1)])]
    for label, data, images in bad:
        payload = [("images", ("x.jpg", b"not an image", "image/jpeg"))] if images is None else files("images", images)
        r = client.post("/api/products", data=data, files=payload)
        check(r.status_code == 400, f"{label} -> 400 ({r.json().get('detail', '')[:60]})")

    products = client.get("/api/products").json()
    check([p["product_id"] for p in products] == [p[3] for p in PRODUCTS], "GET /api/products: đủ 3 món, đúng thứ tự")
    img = client.get(products[0]["example_url"])
    check(img.status_code == 200 and img.headers["content-type"] == "image/jpeg", "ảnh mẫu của món trả JPEG")

    for name, _, rgb, pid in PRODUCTS:
        r = client.post("/api/predict", files=files("image", [color_image(rgb, 999)]))
        p = r.json()
        check(r.status_code == 200 and len(p["top_k"]) == 3 and p["top_k"][0]["product_id"] == pid
              and isinstance(p["uncertain"], bool) and p["latency_ms"] > 0,
              f"ảnh mới màu của '{name}' -> gợi ý đầu {p['top_k'][0]['product_id']} "
              f"({p['top_k'][0]['score']:.2f}), {p['latency_ms']:.0f} ms")
    check(client.post("/api/predict?k=0", files=files("image", [color_image((1, 1, 1), 1)])).status_code == 422,
          "k=0 -> 422")

    check(client.delete("/api/products/chanh-xanh").json() == {"ok": True}, "xoá món -> ok")
    check(client.delete("/api/products/chanh-xanh").status_code == 404, "xoá món không có -> 404")
    check(client.get("/api/health").json()["n_products"] == 2, "còn 2 món")

    print("=== Log user test ===")
    log = {"participant_id": "P01", "trial_id": 0, "mode": "top3", "target_id": "chuoi",
           "chosen_id": "chuoi", "elapsed_ms": 1500.0}
    check(client.post("/api/study/log", json=log).status_code == 200, "ghi một lượt -> ok")
    rows = list(csv.DictReader(open(study_dir / "P01.csv", encoding="utf-8")))
    check(len(rows) == 1 and rows[0]["correct"] == "1", "CSV có header và cột correct")
    for label, change in [("mã người thử sai dạng", {"participant_id": "../x"}), ("mode lạ", {"mode": "auto"}),
                          ("chosen_id kiểu công thức Excel", {"chosen_id": "=cmd"}), ("thời gian âm", {"elapsed_ms": -1})]:
        check(client.post("/api/study/log", json={**log, **change}).status_code == 422, f"{label} -> 422")

    print("=== Lưu và nạp lại danh mục ===")
    before = client.get("/api/products").json()
    reloaded = catalog_cls(config, store_dir=store)
    check([p["product_id"] for p in reloaded.list_products()] == [p["product_id"] for p in before],
          "nạp lại từ đĩa: danh mục giữ nguyên")

    print("=== Ngưỡng 'không chắc' ===")
    from app.backend.catalog import DEFAULT_THRESHOLD

    check(reloaded.threshold == DEFAULT_THRESHOLD,
          "danh mục không có split: không dùng ngưỡng của results/ (chọn cho cấu hình khác)")
    reloaded.set_threshold(0.33, "smoke test")
    check(catalog_cls(config, store_dir=store).threshold == 0.33, "ngưỡng ghi vào store được nạp lại khi khởi động")
    (store / "threshold.json").write_text(json.dumps({"threshold": 0.44, "source": "bản cũ"}), encoding="utf-8")
    check(catalog_cls(config, store_dir=store).threshold == DEFAULT_THRESHOLD,
          "store/threshold.json thiếu catalog_key (bản cũ) -> bỏ qua")


def test_study(client, study_dir: Path) -> None:
    """Màn hình Thử nghiệm với split thật của TV3."""
    print("=== Màn hình Thử nghiệm (split của TV3) ===")
    h = client.get("/api/health").json()
    check(h["n_products"] > 0, f"danh mục dựng từ split: {h['n_products']} món, {h['n_keys']} ảnh mẫu")
    results_threshold = ROOT / "results" / "app_threshold.json"
    if results_threshold.exists():   # máy vừa clone: store trống, ngưỡng lấy từ file đã commit
        expected = json.loads(results_threshold.read_text(encoding="utf-8"))["threshold"]
        check(h["threshold"] == expected, f"store mới: dùng ngưỡng {expected} của results/app_threshold.json")
    p1 = client.get("/api/study/trials", params={"participant_id": "P01", "n_per_mode": 3}).json()
    p2 = client.get("/api/study/trials", params={"participant_id": "P02", "n_per_mode": 3}).json()
    check(len(p1["trials"]) == 6 and p1["order"] == ["manual", "top3"] and p2["order"] == ["top3", "manual"],
          "P01 làm thủ công trước, P02 làm gợi ý trước; 6 lượt")
    blocks = [{t["image_url"] for t in p1["trials"] if t["block"] == b} for b in (0, 1)]
    check(not (blocks[0] & blocks[1]), "hai khối dùng hai bộ ảnh khác nhau")
    img = client.get(p1["trials"][0]["image_url"])
    check(img.status_code == 200 and img.headers["content-type"].startswith("image/"), "ảnh thử nghiệm tải được")
    first = p1["trials"][0]
    client.post("/api/study/log", json={"participant_id": "P01", "trial_id": first["trial_id"], "mode": first["mode"],
                                        "target_id": first["target_id"], "chosen_id": first["target_id"],
                                        "elapsed_ms": 1000.0})
    again = client.get("/api/study/trials", params={"participant_id": "P01", "n_per_mode": 3}).json()
    check(again["logged_trial_ids"] == [first["trial_id"]], "buổi bị ngắt: backend báo lượt đã làm để làm tiếp")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")   # console Windows mặc định cp1252
    parser = argparse.ArgumentParser(description="Kiểm thử nhanh backend của app.")
    parser.add_argument("--with-split", action="store_true", help="dựng danh mục từ split của TV3 và kiểm Thử nghiệm")
    parser.add_argument("--device", default=None, help="cuda | cpu (mặc định tự chọn)")
    args = parser.parse_args()

    try:
        from fastapi.testclient import TestClient
    except ImportError:   # TestClient cần httpx (cài kèm jupyterlab trong requirements.txt)
        raise SystemExit("Thiếu httpx: chạy 'pip install -r requirements.txt' trong .venv.") from None

    tmp = Path(tempfile.mkdtemp(prefix="tipgrocery_smoke_"))
    try:
        config = ROOT / "configs" / "grocery.yaml"
        cfg = yaml.safe_load(config.read_text(encoding="utf-8"))
        if args.with_split:
            if not (ROOT / cfg["split_file"]).exists():
                raise SystemExit(f"Chưa có {cfg['split_file']} (TV3). Chạy không có --with-split.")
        else:
            cfg["split_file"] = str(tmp / "khong_co_split.json")   # bỏ qua split: danh mục rỗng
        config = tmp / "config.yaml"
        config.write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")

        store, study_dir = tmp / "store", tmp / "study_logs"
        os.environ.update({"APP_CONFIG": str(config), "APP_STORE_DIR": str(store), "APP_STUDY_DIR": str(study_dir)})
        if args.device:
            os.environ["APP_DEVICE"] = args.device

        import app.backend.main as backend          # đọc biến môi trường ở trên khi import / khởi động
        from app.backend.catalog import Catalog

        with TestClient(backend.app) as client:
            shots = client.get("/api/health").json()["shots"]
            if args.with_split:
                test_study(client, study_dir)
            else:
                test_basic(client, Catalog, str(config), store, study_dir, shots)
                r = client.get("/api/study/trials", params={"participant_id": "P01"})
                check(r.status_code == 409, "màn hình Thử nghiệm khi chưa có split -> 409")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    if FAILED:
        print(f"\n{len(FAILED)} kiểm tra hỏng:")
        for message in FAILED:
            print(f"  - {message}")
        sys.exit(1)
    print("\nTất cả kiểm tra đều qua.")


if __name__ == "__main__":
    main()
