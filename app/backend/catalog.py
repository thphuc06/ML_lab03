"""Danh mục sản phẩm của app: cache Tip-Adapter + vector chữ + tên món + ảnh mẫu. Chủ: TV4.

Vai trò trong app
-----------------
`Catalog` là lớp duy nhất backend (main.py), script đo tốc độ và script chọn ngưỡng gọi tới.
Mọi phép tính của Tip-Adapter đều gọi pipeline `tipgrocery` của TV2, KHÔNG viết lại công thức:

    encode ảnh      tipgrocery.backbone.encode_pil / build_text_classifier
    dựng cache      tipgrocery.cache.build_cache (augmentation 10 lượt, như cache gốc)
    thêm / xoá món  tipgrocery.cache.add_class / remove_class
    dự đoán         tipgrocery.tip_adapter.tip_adapter_logits (Eq. 4 của paper)

Phần TÁI SỬ DỤNG: CLIP (OpenAI), công thức Tip-Adapter (Zhang et al.), ảnh và ảnh iconic của
Grocery Store Dataset (Klasson et al., MIT). Phần NHÓM TỰ LÀM ở file này: suy luận ảnh lẻ, thêm
món mới không train lại, xoá món, lưu/khôi phục danh mục, ngưỡng "không chắc".

Vì sao app dùng Tip-Adapter KHÔNG train (không dùng Tip-Adapter-F)
------------------------------------------------------------------
Thêm món chỉ là nối key mới vào cache và thêm một hàng vào W: dùng được ngay. Tip-Adapter-F train
key cho một danh mục cố định, nên mỗi lần danh mục đổi lại phải train lại, mất đúng ưu điểm này.

Vòng đời danh mục
-----------------
1. Khởi động: nếu `store/` hợp lệ (cùng backbone, prompt, K, seed, split, file tên lớp) thì nạp lại.
2. Nếu chưa có hoặc cấu hình đã đổi thì dựng lại:
   - Có file split của TV3 (configs/grocery.yaml -> split_file): lấy K ảnh mỗi lớp từ tập TRAIN
     bằng `sample_few_shot(seed)`, cùng cách với thí nghiệm của TV3. Ảnh val/test không vào cache.
   - Chưa có file split: danh mục rỗng, chỉ có các món người dùng tự thêm.
   - Món người dùng đã thêm được dựng lại từ ảnh đã lưu, món đã xoá không quay lại.
3. Mỗi lần thêm/xoá món: ghi lại store ngay.

Lưu ở app/backend/store/ (không commit, đã có trong .gitignore):
    store/cache.pt               keys [NK, C], values [NK, N], classnames = product_id theo cột
    store/text_classifier.pt     W [N, C]: vector chữ của từng món, cùng thứ tự cột với values
    store/products.json          {"meta": {...}, "products": [{product_id, name, prompt_name, n_images, example, source}]}
    store/threshold.json         ngưỡng "không chắc" (do script chọn trên VAL ghi ra, xem set_threshold)
    store/examples/<product_id>/ ảnh mẫu để hiện trên giao diện (+ ảnh chụp của món người dùng thêm)

Ngưỡng "không chắc" đọc theo thứ tự: store/threshold.json, rồi results/app_threshold.json (file commit trong
repo, nên máy vừa clone cũng dùng đúng ngưỡng đã chọn trên val), cuối cùng DEFAULT_THRESHOLD. Một ngưỡng
chỉ được dùng khi `catalog_key` ghi kèm nó khớp danh mục hiện tại (xem threshold_key).

Dòng lệnh (chạy ở thư mục gốc repo, đã kích hoạt .venv):
    python -m app.backend.catalog              # nạp hoặc dựng danh mục, in thông tin
    python -m app.backend.catalog --rebuild    # dựng lại từ split + các món người dùng đã thêm
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import re
import shutil
import sys
import threading
import unicodedata
from dataclasses import asdict, dataclass
from pathlib import Path

import torch
from PIL import Image, ImageOps

from tipgrocery.backbone import build_text_classifier, encode_pil, load_clip
from tipgrocery.cache import Cache, add_class, build_cache, load_cache, remove_class, save_cache
from tipgrocery.data import Sample, load_split, sample_few_shot
from tipgrocery.metrics import timer
from tipgrocery.prompts import get_templates, load_classnames
from tipgrocery.tip_adapter import tip_adapter_logits, zero_shot_logits
from tipgrocery.utils import ROOT, get_device, load_config, set_seed

STORE_DIR = Path(__file__).resolve().parent / "store"
DEFAULT_CONFIG = "configs/grocery.yaml"
# Ngưỡng chọn trên val do app/calibrate_threshold.py ghi ra (commit), dùng khi store chưa có threshold.json.
RESULTS_THRESHOLD = ROOT / "results" / "app_threshold.json"

# Đổi khi định dạng store thay đổi, để store cũ tự được dựng lại thay vì nạp sai.
STORE_VERSION = 1

# Ngưỡng "không chắc" TẠM THỜI, chỉ dùng tới khi có ngưỡng chọn trên VAL (store/threshold.json).
# Không phải kết quả thí nghiệm, không đưa vào report.
DEFAULT_THRESHOLD = 0.5

MAX_NAME_LEN = 60          # tên dài quá thì prompt vượt 77 token của CLIP
MAX_IMAGE_SIDE = 1024      # ảnh chụp lưu lại được thu nhỏ cho gọn; CLIP chỉ dùng 224 x 224


class EmptyCatalogError(RuntimeError):
    """Dự đoán khi danh mục chưa có món nào. Tách riêng để backend không nhầm với lỗi GPU (cũng là RuntimeError)."""


@dataclass
class ProductInfo:
    """Thông tin một món trong danh mục. Thứ tự trong danh sách = thứ tự cột của cache.values và hàng của W."""

    product_id: str      # mã duy nhất, dạng slug: "granny-smith", "rau-muong"
    name: str            # tên hiển thị (có thể tiếng Việt)
    prompt_name: str     # tên điền vào prompt cho text encoder của CLIP (nên là tiếng Anh)
    n_images: int        # số ảnh mẫu (số key) của món trong cache
    example: str         # đường dẫn ảnh mẫu, tương đối so với store/examples/
    source: str          # "grocery" (dựng từ split train) hoặc "user" (thêm qua app)


class Catalog:
    """Danh mục sản phẩm + bộ dự đoán Tip-Adapter cho app. An toàn khi nhiều request gọi cùng lúc."""

    def __init__(
        self,
        config: str | Path = DEFAULT_CONFIG,
        store_dir: str | Path = STORE_DIR,
        device: str | None = None,
        overrides: dict | None = None,
        rebuild: bool = False,
        num_workers: int = 0,
    ):
        """
        config      : config của dataset, đọc chồng lên configs/default.yaml (như mọi script của nhóm).
        store_dir   : nơi lưu danh mục.
        device      : "cuda" / "cpu"; None thì theo config (auto).
        overrides   : ghi đè config, ví dụ {"cache": {"shots": 8}} (dùng cho đo tốc độ).
        rebuild     : True thì bỏ store cũ, dựng lại (vẫn giữ các món người dùng đã thêm).
        num_workers : số worker của DataLoader khi dựng cache. Mặc định 0: trong server trên Windows,
                      mỗi worker khởi tạo mất vài giây, lâu hơn cả việc đọc vài ảnh của một món mới.
        """
        self.cfg = load_config(config, overrides)
        self.store_dir = Path(store_dir)
        self.examples_dir = self.store_dir / "examples"
        self.device = device or get_device(self.cfg["device"])
        self.backbone: str = self.cfg["backbone"]
        self.shots: int = self.cfg["cache"]["shots"]
        self.seed: int = self.cfg["seed"]
        self.augment_epoch: int = self.cfg["cache"]["augment_epoch"]
        self.templates: list[str] = get_templates(self.cfg["prompt_key"])
        self.num_workers = num_workers
        self._lock = threading.RLock()

        # CLIP đóng băng, nạp một lần cho cả vòng đời app.
        self.model, self.preprocess = load_clip(self.backbone, self.device)
        self.feature_dim: int = self.model.visual.output_dim

        # alpha, beta: lấy từ thí nghiệm của TV3 (chọn trên VAL); chưa có thì dùng giá trị khởi tạo.
        self.alpha, self.beta, self.hparams_source = _resolve_hparams(self.cfg, self.shots, self.seed)
        self.threshold, self.threshold_source = self._load_threshold()

        # Trạng thái danh mục, gán trong _load_or_build.
        self.cache: Cache
        self.W: torch.Tensor
        self.products: list[ProductInfo] = []
        self.removed_ids: set[str] = set()   # món dựng từ split mà người dùng đã xoá
        self._load_or_build(rebuild)

    # ------------------------------------------------------------------ thông tin

    @property
    def n_products(self) -> int:
        return len(self.products)

    def info(self) -> dict:
        """Tóm tắt cấu hình đang chạy (cho /api/health và để ghi kèm số đo tốc độ)."""
        return {
            "backbone": self.backbone,
            "device": self.device,
            "n_products": self.n_products,
            "n_keys": int(self.cache.keys.shape[0]),
            "shots": self.shots,
            "seed": self.seed,
            "alpha": self.alpha,
            "beta": self.beta,
            "hparams_source": self.hparams_source,
            "threshold": self.threshold,
            "threshold_source": self.threshold_source,
            "split_file": self.cfg["split_file"] if self._split_path().exists() else None,
        }

    def list_products(self) -> list[dict]:
        """Danh sách món theo thứ tự trong cache: [{product_id, name, prompt_name, n_images, example, source}]."""
        with self._lock:
            return [asdict(p) for p in self.products]

    def example_path(self, product_id: str) -> Path:
        """Đường dẫn tuyệt đối tới ảnh mẫu của một món (backend dùng để trả file ảnh)."""
        with self._lock:
            return self.examples_dir / self.products[self._index_of(product_id)].example

    def split_samples(self, split: str) -> list[Sample]:
        """Ảnh của tập "val" hoặc "test" trong file split, CHỈ của các món Grocery đang có trong danh mục.

        Mỗi Sample: label = chỉ số cột của món trong cache (khớp logits), classname = product_id.
        Dùng cho chọn ngưỡng (val, calibrate_threshold.py) và user test (test, study.py).
        Món người dùng tự thêm không có ảnh val/test nên không nằm ở đây.
        Chưa có file split thì báo FileNotFoundError.
        """
        if split not in ("val", "test"):
            raise ValueError("split phải là 'val' hoặc 'test'.")
        ds = self._load_split()
        return self._to_catalog_labels(ds, getattr(ds, split))

    def cache_samples(self) -> list[Sample]:
        """Ảnh TRAIN đã vào cache khi dựng từ split (cùng sample_few_shot, seed), label = cột của món.

        Dùng để kiểm rò rỉ (ảnh val/test không được nằm ở đây) và để train linear probe so sánh trên
        đúng các ảnh mẫu đó (benchmark_speed.py). Chưa có file split thì trả danh sách rỗng.
        """
        if not self._split_path().exists():
            return []
        ds = self._load_split()
        return self._to_catalog_labels(ds, sample_few_shot(ds.train, self.shots, self.seed))

    def cache_image_paths(self) -> set[Path]:
        """Đường dẫn các ảnh trong cache_samples() (để kiểm rò rỉ nhanh)."""
        return {s.path for s in self.cache_samples()}

    def _to_catalog_labels(self, ds, samples) -> list[Sample]:
        """Đổi nhãn của split sang chỉ số cột của món trong danh mục; bỏ ảnh của lớp không còn trong danh mục."""
        with self._lock:
            column = {p.product_id: i for i, p in enumerate(self.products) if p.source == "grocery"}
        out = []
        for s in samples:
            pid = _slugify(ds.classnames[s.label])
            if pid in column:
                out.append(Sample(path=s.path, label=column[pid], classname=pid))
        return out

    # ------------------------------------------------------------------ dự đoán

    def warmup(self, n: int = 3) -> None:
        """Chạy thử CLIP vài lần với ảnh trống. Lần chạy đầu trên GPU chậm hơn hẳn (khởi tạo kernel),
        nên gọi lúc khởi động để ảnh đầu tiên của người dùng (và lượt đầu của user test) không bị chậm."""
        blank = Image.new("RGB", (224, 224))
        for _ in range(n):
            if self.n_products:
                self.predict(blank)     # đi qua đúng đường của một lần dự đoán thật
            else:
                self.encode([blank])    # danh mục rỗng: chỉ làm nóng CLIP

    @torch.no_grad()
    def encode(self, images: list[Image.Image]) -> torch.Tensor:
        """Mã hoá ảnh PIL bằng image encoder của CLIP -> [M, C] đã chuẩn hoá L2."""
        return encode_pil(self.model, self.preprocess, images, self.device)

    @torch.no_grad()
    def logits(self, features: torch.Tensor, method: str = "tip_adapter") -> torch.Tensor:
        """Điểm từng món [M, N] cho vector ảnh đã mã hoá.

        method = "tip_adapter": 100 f W^T + alpha exp(-beta (1 - f F_train^T)) L_train  (Eq. 4)
        method = "zero_shot"  : 100 f W^T  (chỉ nhánh chữ; dùng để so tốc độ và làm mốc)
        """
        with self._lock:
            if self.n_products == 0:
                raise EmptyCatalogError("Danh mục đang trống: thêm ít nhất một món trước khi dự đoán.")
            if method == "zero_shot":
                return zero_shot_logits(features, self.W)
            if method == "tip_adapter":
                return tip_adapter_logits(features, self.W, self.cache.keys, self.cache.values, self.alpha, self.beta)
            raise ValueError(f"method phải là 'tip_adapter' hoặc 'zero_shot', nhận {method!r}")

    def predict(self, image: Image.Image, k: int = 3, method: str = "tip_adapter") -> dict:
        """Dự đoán một ảnh chụp ở quầy cân.

        Trả về {"top_k": [{product_id, name, score, example}], "uncertain": bool, "latency_ms": float}.
        score = xác suất softmax của logits (0-1). uncertain = True khi score cao nhất < ngưỡng: app báo
        "không chắc" và mở danh mục để người dùng tìm tay. latency_ms tính từ ảnh PIL tới kết quả
        (preprocess + CLIP + cache), không gồm upload và giải mã file ảnh.
        """
        if k < 1:
            raise ValueError("k phải >= 1.")
        with self._lock:
            timing: dict[str, float] = {}
            with timer(timing, "predict_s"):
                probs = torch.softmax(self.logits(self.encode([image]), method), dim=1)[0]
                scores, idx = probs.topk(min(k, self.n_products))
            top_k = [
                {
                    "product_id": self.products[i].product_id,
                    "name": self.products[i].name,
                    "score": float(s),
                    "example": self.products[i].example,
                }
                for s, i in zip(scores.tolist(), idx.tolist())
            ]
            return {
                "top_k": top_k,
                "uncertain": top_k[0]["score"] < self.threshold,
                "latency_ms": 1000.0 * timing["predict_s"],
            }

    # ------------------------------------------------------------------ thêm / xoá món

    def add_product(self, name: str, images: list[Image.Image], prompt_name: str | None = None) -> dict:
        """Thêm một món mới bằng vài ảnh, KHÔNG train: dùng được ngay ở lần dự đoán sau.

        name        : tên hiển thị (có thể tiếng Việt, ví dụ "Rau muống").
        images      : 1..K ảnh PIL của món (K = cache.shots trong config, mặc định 16).
        prompt_name : tên cho prompt của CLIP, nên là tiếng Anh (ví dụ "water spinach"), vì text encoder
                      của CLIP học trên chú thích tiếng Anh. Bỏ trống thì dùng `name`.

        Các bước (paper Eq. 1-2, chỉ thêm cột mới chứ không dựng lại cache):
          1. Lưu ảnh vào store/examples/<id>/.
          2. Dựng key bằng `build_cache` như cache gốc (mỗi ảnh lấy trung bình `augment_epoch` lượt
             augmentation), nên key món mới và key món có sẵn được tạo cùng một cách.
          3. `add_class`: nối k key mới, thêm một cột one-hot vào values.
          4. Thêm vector chữ của `prompt_name` vào W.
        Trả về {product_id, name, n_images, add_time_ms}; add_time_ms gồm bước 2-4 (mã hoá + cập nhật),
        không gồm lưu file và ghi store.
        """
        name = (name or "").strip()
        prompt_name = (prompt_name or "").strip() or name
        if not name:
            raise ValueError("Tên món không được để trống.")
        if len(name) > MAX_NAME_LEN or len(prompt_name) > MAX_NAME_LEN:
            raise ValueError(f"Tên món tối đa {MAX_NAME_LEN} ký tự.")
        if not 1 <= len(images) <= self.shots:
            # Giới hạn K ảnh như các món có sẵn: phần cache cộng phiếu của từng ảnh mẫu, món có nhiều
            # ảnh hơn hẳn sẽ được nhiều phiếu hơn và lấn át các món khác.
            raise ValueError(f"Cần từ 1 đến {self.shots} ảnh (khuyến nghị 4-{self.shots}), nhận {len(images)}.")
        self._check_prompt_length(prompt_name)

        with self._lock:
            if any(p.name.casefold() == name.casefold() for p in self.products):
                raise ValueError(f"Đã có món tên '{name}' trong danh mục.")
            product_id = self._new_product_id(name)
            folder = self.examples_dir / product_id
            files = _save_images(images, folder)
            timing: dict[str, float] = {}
            try:
                with timer(timing, "add_s"):
                    self._append_product(product_id, files, prompt_name)
            except Exception:
                shutil.rmtree(folder, ignore_errors=True)   # không để lại ảnh của món thêm hỏng
                raise
            self.products.append(ProductInfo(
                product_id=product_id, name=name, prompt_name=prompt_name, n_images=len(files),
                example=f"{product_id}/{files[0].name}", source="user",
            ))
            self._save()
            return {"product_id": product_id, "name": name, "n_images": len(files),
                    "add_time_ms": 1000.0 * timing["add_s"]}

    def delete_product(self, product_id: str) -> None:
        """Xoá một món: bỏ key và cột của món khỏi cache, bỏ hàng của món khỏi W, xoá ảnh đã lưu."""
        with self._lock:
            i = self._index_of(product_id)
            self.cache = remove_class(self.cache, i)
            self.W = torch.cat([self.W[:i], self.W[i + 1:]])
            removed = self.products.pop(i)
            if removed.source == "grocery":
                self.removed_ids.add(product_id)   # để lần dựng lại sau món này không quay lại
            shutil.rmtree(self.examples_dir / product_id, ignore_errors=True)
            self._save()

    def set_threshold(self, value: float, source: str) -> None:
        """Ghi ngưỡng "không chắc" (0-1). `source` mô tả cách chọn, ví dụ "val, 16-shot, seed 1".

        Ngưỡng phải chọn trên tập VAL, không chọn trên test (docs/quy_uoc.md mục 2).
        """
        if not 0.0 <= value <= 1.0:
            raise ValueError("Ngưỡng phải nằm trong [0, 1].")
        with self._lock:
            self.threshold, self.threshold_source = float(value), source
            self.store_dir.mkdir(parents=True, exist_ok=True)
            payload = {"threshold": self.threshold, "source": source, "catalog_key": self.threshold_key()}
            (self.store_dir / "threshold.json").write_text(
                json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    def threshold_key(self) -> dict:
        """Những gì quyết định ngưỡng chọn trên val: cấu hình dựng danh mục (như chữ ký của store) và alpha, beta.

        Ghi kèm ngưỡng (store/threshold.json, results/app_threshold.json). Khi nạp, ngưỡng chỉ được dùng nếu
        khoá khớp: đổi split, tên lớp, prompt, backbone, K, seed hay alpha/beta thì phải chọn lại ngưỡng.
        """
        return {"signature": self._signature(), "alpha": self.alpha, "beta": self.beta}

    # ------------------------------------------------------------------ nạp / dựng / lưu store

    def _signature(self) -> dict:
        """Những gì quyết định nội dung cache và W. Khác nhau thì store cũ không dùng được nữa."""
        split, names = self._split_path(), ROOT / self.cfg["classnames_file"]
        return {
            "version": STORE_VERSION,
            "backbone": self.backbone,
            "templates": self.templates,
            "shots": self.shots,
            "seed": self.seed,
            "augment_epoch": self.augment_epoch,
            "split_sha1": _file_sha1(split) if split.exists() else None,
            "classnames_sha1": _file_sha1(names) if names.exists() else None,
        }

    def _load_or_build(self, rebuild: bool) -> None:
        """Nạp store nếu còn khớp cấu hình, không thì dựng lại (giữ món người dùng, giữ món đã xoá)."""
        meta, old_products = self._read_products_file()
        self.removed_ids = set(meta.get("removed_ids", []))
        if not rebuild and meta.get("signature") == self._signature():
            try:
                self.cache = load_cache(self.store_dir / "cache.pt", self.device)
                self.W = torch.load(self.store_dir / "text_classifier.pt", map_location=self.device)
                self.products = old_products
                if self.cache.classnames == [p.product_id for p in self.products]:
                    return
            except Exception:   # store hỏng hoặc thiếu file (lỗi I/O, pickle, khoá thiếu): dựng lại bên dưới
                pass
        if meta:
            print("[catalog] store cũ không khớp cấu hình hiện tại (hoặc --rebuild): dựng lại.", file=sys.stderr)
        self._build(user_products=[p for p in old_products if p.source == "user"])

    def _build(self, user_products: list[ProductInfo]) -> None:
        """Dựng danh mục từ đầu: các món trong split (nếu có) rồi tới các món người dùng đã thêm."""
        self.cache = Cache(
            torch.zeros(0, self.feature_dim, device=self.device),
            torch.zeros(0, 0, device=self.device),
            [],
        )
        self.W = torch.zeros(0, self.feature_dim, device=self.device)
        self.products = []

        # Tạm chuyển ảnh của món người dùng ra chỗ riêng, để bước dựng từ split không ghi lẫn vào.
        staging = self.store_dir / "_staging"
        shutil.rmtree(staging, ignore_errors=True)
        staging.mkdir(parents=True)
        for p in user_products:
            if (self.examples_dir / p.product_id).is_dir():
                shutil.move(str(self.examples_dir / p.product_id), str(staging / p.product_id))

        try:
            if self._split_path().exists():
                self._bootstrap_from_split()
            else:
                print(f"[catalog] chưa có {self.cfg['split_file']}: bắt đầu với danh mục rỗng.", file=sys.stderr)
        except Exception:
            # Dựng hỏng (ví dụ thiếu ảnh dataset): trả ảnh của món người dùng về chỗ cũ trước khi báo lỗi,
            # để lần chạy sau vẫn dựng lại được, không mất ảnh. products.json cũ chưa bị ghi đè.
            self.examples_dir.mkdir(parents=True, exist_ok=True)
            for folder in staging.iterdir():
                shutil.rmtree(self.examples_dir / folder.name, ignore_errors=True)
                shutil.move(str(folder), str(self.examples_dir / folder.name))
            raise

        self.examples_dir.mkdir(parents=True, exist_ok=True)
        for p in user_products:
            if not sorted((staging / p.product_id).glob("shot_*.jpg")):   # thiếu ảnh (bị xoá tay): bỏ món
                continue
            # Split mới có lớp trùng mã với món người dùng thì đổi mã món người dùng.
            taken = any(q.product_id == p.product_id for q in self.products)
            pid = self._new_product_id(p.product_id) if taken else p.product_id
            shutil.rmtree(self.examples_dir / pid, ignore_errors=True)
            shutil.move(str(staging / p.product_id), str(self.examples_dir / pid))
            files = sorted((self.examples_dir / pid).glob("shot_*.jpg"))
            self._append_product(pid, files, p.prompt_name)
            self.products.append(ProductInfo(**{**asdict(p), "product_id": pid, "n_images": len(files),
                                                "example": f"{pid}/{files[0].name}"}))
        shutil.rmtree(staging, ignore_errors=True)
        # Dọn thư mục ảnh của các món không còn trong danh mục. Thư mục có ảnh chụp của người dùng
        # (shot_*.jpg) thì KHÔNG tự xoá, chỉ cảnh báo: không bao giờ tự làm mất ảnh người dùng đã chụp.
        keep = {p.product_id for p in self.products}
        if self.examples_dir.exists():
            for folder in self.examples_dir.iterdir():
                if not folder.is_dir() or folder.name in keep:
                    continue
                if any(folder.glob("shot_*.jpg")):
                    print(f"[catalog] giữ lại ảnh chụp không thuộc món nào: {folder}", file=sys.stderr)
                else:
                    shutil.rmtree(folder, ignore_errors=True)
        self._save()

    def _bootstrap_from_split(self) -> None:
        """Dựng các món có sẵn từ split TRAIN của Grocery Store, cùng cách với thí nghiệm của TV3:
        K ảnh mỗi lớp bằng sample_few_shot(seed), tên lớp đọc được từ file của TV1, prompt mặc định."""
        cfg = self.cfg
        ds = self._load_split()
        display = load_classnames(ROOT / cfg["classnames_file"], ds.classnames)
        ids = [_slugify(raw) for raw in ds.classnames]
        if len(set(ids)) != len(ids):
            raise ValueError("Hai lớp trong split cho ra cùng một product_id; đổi tên lớp trong split.")
        train = sample_few_shot(ds.train, self.shots, self.seed)   # chỉ tập train: không rò rỉ val/test

        set_seed(self.seed)   # augmentation khi dựng cache lặp lại được
        cache = build_cache(self.model, train, ids, self.augment_epoch, self.device, num_workers=self.num_workers)
        W = build_text_classifier(self.model, display, self.templates, self.device)

        # Bỏ các món người dùng đã xoá trước đó (xoá từ cột cuối về đầu để chỉ số không lệch).
        for i in sorted((i for i, pid in enumerate(ids) if pid in self.removed_ids), reverse=True):
            cache = remove_class(cache, i)
            W = torch.cat([W[:i], W[i + 1:]])
        self.cache, self.W = cache, W

        iconic = _iconic_images(ROOT / cfg["image_root"])
        counts = torch.bincount(torch.tensor([s.label for s in train]), minlength=len(ids)).tolist()
        for label, (pid, raw, name) in enumerate(zip(ids, ds.classnames, display)):
            if pid in self.removed_ids:
                continue
            # Ảnh mẫu hiện cho người dùng: ảnh iconic của dataset; không có thì lấy một ảnh TRAIN của lớp.
            source_img = iconic.get(raw) or next(s.path for s in train if s.label == label)
            folder = self.examples_dir / pid
            folder.mkdir(parents=True, exist_ok=True)
            example = folder / f"example{Path(source_img).suffix.lower()}"
            shutil.copyfile(source_img, example)
            self.products.append(ProductInfo(
                product_id=pid, name=name, prompt_name=name, n_images=counts[label],
                example=f"{pid}/{example.name}", source="grocery",
            ))

    def _append_product(self, product_id: str, files: list[Path], prompt_name: str) -> None:
        """Mã hoá ảnh đã lưu của một món thành key (như build_cache), nối vào cache và W."""
        samples = [Sample(path=f, label=0, classname=product_id) for f in files]
        set_seed(self.seed)
        new = build_cache(self.model, samples, [product_id], self.augment_epoch, self.device,
                          batch_size=len(samples), num_workers=self.num_workers)
        text = build_text_classifier(self.model, [prompt_name], self.templates, self.device)
        # Tính xong cả key lẫn vector chữ rồi mới gán, để cache và W không bao giờ lệch nhau.
        self.cache = add_class(self.cache, new.keys, product_id)
        self.W = torch.cat([self.W, text])

    def _save(self) -> None:
        """Ghi toàn bộ trạng thái danh mục ra store/.

        Mỗi file ghi ra file tạm rồi mới thay file cũ (os.replace là thao tác nguyên tử): tắt app hay mất
        điện giữa chừng thì file vẫn là bản cũ nguyên vẹn hoặc bản mới đầy đủ, không bao giờ bị ghi dở.
        products.json thay sau cùng; nếu dừng giữa các bước, lần nạp sau thấy cache không khớp danh sách
        món và tự dựng lại từ products.json cũ.
        """
        self.store_dir.mkdir(parents=True, exist_ok=True)
        tmp = {name: self.store_dir / f"{name}.tmp" for name in ("cache.pt", "text_classifier.pt", "products.json")}
        save_cache(self.cache, tmp["cache.pt"])
        torch.save(self.W.cpu(), tmp["text_classifier.pt"])
        payload = {
            "meta": {"signature": self._signature(), "removed_ids": sorted(self.removed_ids)},
            "products": [asdict(p) for p in self.products],
        }
        tmp["products.json"].write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        for name, path in tmp.items():
            os.replace(path, self.store_dir / name)

    def _read_products_file(self) -> tuple[dict, list[ProductInfo]]:
        path = self.store_dir / "products.json"
        if not path.exists():
            return {}, []
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return data.get("meta", {}), [ProductInfo(**p) for p in data.get("products", [])]
        except (json.JSONDecodeError, TypeError):
            return {}, []

    def _load_threshold(self) -> tuple[float, str]:
        """Ngưỡng "không chắc": store/threshold.json, không dùng được thì results/app_threshold.json, không thì
        mặc định. File nào hỏng hoặc chọn cho danh mục khác (catalog_key không khớp) thì bỏ qua và báo."""
        key = self.threshold_key()
        for path, label in ((self.store_dir / "threshold.json", "store/threshold.json"),
                            (RESULTS_THRESHOLD, "results/app_threshold.json")):
            if not path.exists():
                continue
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                value = float(data["threshold"])
                if not 0.0 <= value <= 1.0:
                    raise ValueError
            except (json.JSONDecodeError, KeyError, TypeError, ValueError):
                print(f"[catalog] {label} hỏng: bỏ qua.", file=sys.stderr)
                continue
            if data.get("catalog_key") != key:
                print(f"[catalog] {label} không khớp danh mục hiện tại (chọn cho cấu hình khác, hoặc bản cũ "
                      "chưa có catalog_key): bỏ qua. Chạy lại app/calibrate_threshold.py nếu cần.", file=sys.stderr)
                continue
            return value, data.get("source") or label
        return DEFAULT_THRESHOLD, "default (chưa chọn trên val)"

    # ------------------------------------------------------------------ tiện ích nội bộ

    def _split_path(self) -> Path:
        return ROOT / self.cfg["split_file"]

    def _load_split(self):
        """Đọc file split của TV3 bằng tipgrocery.data.load_split (không tự chia lại dữ liệu)."""
        if not self._split_path().exists():
            raise FileNotFoundError(f"Chưa có {self.cfg['split_file']} (TV3 sinh bằng scripts/prepare_grocery.py).")
        return load_split(self._split_path(), ROOT / self.cfg["image_root"], self.cfg["dataset"])

    def _check_prompt_length(self, prompt_name: str) -> None:
        """Prompt điền tên món phải vừa 77 token của CLIP. Chữ có dấu tiếng Việt tốn nhiều token hơn
        chữ không dấu, nên kiểm bằng chính tokenizer của CLIP thay vì đếm ký tự."""
        import clip

        try:
            clip.tokenize([t.format(prompt_name) for t in self.templates])
        except RuntimeError as exc:
            raise ValueError("Tên dùng cho prompt quá dài với CLIP: rút gọn hoặc điền prompt_name tiếng Anh.") from exc

    def _index_of(self, product_id: str) -> int:
        for i, p in enumerate(self.products):
            if p.product_id == product_id:
                return i
        raise KeyError(f"Không có món '{product_id}' trong danh mục.")

    def _new_product_id(self, name: str) -> str:
        """Slug từ tên món, thêm -2, -3, ... nếu trùng món đang có, món Grocery đã xoá (removed_ids) hoặc
        thư mục ảnh đang có trên đĩa."""
        base = _slugify(name) or "item"
        taken = {p.product_id for p in self.products} | self.removed_ids
        if self.examples_dir.exists():   # cả thư mục ảnh đang có trên đĩa: không ghi lẫn vào ảnh cũ
            taken |= {d.name for d in self.examples_dir.iterdir() if d.is_dir()}
        pid, n = base, 2
        while pid in taken:
            pid, n = f"{base}-{n}", n + 1
        return pid


# ---------------------------------------------------------------------- hàm phụ cấp module

def image_from_bytes(data: bytes) -> Image.Image:
    """Giải mã file ảnh upload (JPEG/PNG/...) thành ảnh PIL RGB. Lỗi định dạng thì báo ValueError."""
    try:
        image = Image.open(io.BytesIO(data))
        image.load()
    except Exception as exc:  # PIL ném nhiều loại lỗi khác nhau cho file hỏng
        raise ValueError("File không phải ảnh hợp lệ.") from exc
    # Ảnh chụp bằng điện thoại thường lưu hướng xoay trong EXIF thay vì xoay điểm ảnh:
    # xoay lại cho đúng chiều, nếu không ảnh chụp dọc sẽ vào model ở dạng nằm ngang.
    return ImageOps.exif_transpose(image).convert("RGB")


def _resolve_hparams(cfg: dict, shots: int, seed: int) -> tuple[float, float, str]:
    """alpha, beta cho app: lấy từ lần chạy Tip-Adapter chính của TV3 trên cùng dataset, backbone,
    K, seed (results/runs/*.json, tag "main", alpha/beta đã chọn trên VAL); chạy mới nhất thắng.
    Chưa có lần chạy nào thì dùng init_alpha, init_beta trong config."""
    best = None
    for path in (ROOT / cfg["paths"]["runs_dir"]).glob("*.json"):
        try:
            run = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        match = (run.get("tag") == "main" and run.get("method") == "tip_adapter"
                 and run.get("dataset") == cfg["dataset"] and run.get("backbone") == cfg["backbone"]
                 and run.get("shots") == shots and run.get("seed") == seed
                 and {"alpha", "beta"} <= set(run.get("hparams", {})))
        if match and (best is None or run["run_id"] > best["run_id"]):
            best = run
    if best:
        return float(best["hparams"]["alpha"]), float(best["hparams"]["beta"]), f"results/runs/{best['run_id']}.json"
    tip = cfg["tip_adapter"]
    return float(tip["init_alpha"]), float(tip["init_beta"]), "config init_alpha/init_beta (chưa có kết quả của TV3)"


def _iconic_images(image_root: Path) -> dict[str, Path]:
    """Tên thư mục lớp -> ảnh iconic của Grocery Store (classes.csv). Không có file thì trả rỗng."""
    csv_path = image_root / "classes.csv"
    if not csv_path.exists():
        return {}
    out = {}
    with open(csv_path, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            path = image_root / row["Iconic Image Path (str)"].lstrip("/")
            if path.exists():
                out[row["Class Name (str)"]] = path
    return out


def _save_images(images: list[Image.Image], folder: Path) -> list[Path]:
    """Lưu ảnh chụp của món mới thành shot_01.jpg, shot_02.jpg, ... (RGB, cạnh dài tối đa MAX_IMAGE_SIDE)."""
    folder.mkdir(parents=True, exist_ok=True)
    files = []
    for i, img in enumerate(images, start=1):
        img = img.convert("RGB")
        img.thumbnail((MAX_IMAGE_SIDE, MAX_IMAGE_SIDE))
        path = folder / f"shot_{i:02d}.jpg"
        img.save(path, quality=95)
        files.append(path)
    return files


def _slugify(text: str) -> str:
    """"Rau muống" -> "rau-muong", "Golden-Delicious" -> "golden-delicious" (bỏ dấu tiếng Việt, đ -> d)."""
    text = text.replace("đ", "d").replace("Đ", "D")
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def _file_sha1(path: Path) -> str:
    return hashlib.sha1(path.read_bytes()).hexdigest()


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")   # console Windows mặc định cp1252
    parser = argparse.ArgumentParser(description="Nạp hoặc dựng danh mục sản phẩm của app.")
    parser.add_argument("--config", default=DEFAULT_CONFIG)
    parser.add_argument("--device", default=None, help="cuda | cpu (mặc định theo config)")
    parser.add_argument("--rebuild", action="store_true", help="dựng lại, giữ các món người dùng đã thêm")
    parser.add_argument("--workers", type=int, default=0, help="số worker DataLoader khi dựng cache")
    args = parser.parse_args()

    catalog = Catalog(args.config, device=args.device, rebuild=args.rebuild, num_workers=args.workers)
    print(json.dumps(catalog.info(), indent=2, ensure_ascii=False))
    for p in catalog.list_products():
        print(f"  {p['product_id']:<24} {p['name']:<28} {p['n_images']:>2} ảnh  ({p['source']})")


if __name__ == "__main__":
    main()
