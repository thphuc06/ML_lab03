"""Đo tốc độ của app cho report mục VI.D. Chủ: TV4.

    python app/benchmark_speed.py
    python app/benchmark_speed.py --devices cuda          # chỉ GPU (nhanh hơn)

Đo gì (mỗi số lặp nhiều lần, báo trung vị và p95, đơn vị ms; lần chạy làm nóng không tính):

1. Dự đoán một ảnh: zero-shot CLIP so với Tip-Adapter, trên GPU và CPU.
   Đo bằng chính `Catalog.predict` của app (tiền xử lý + CLIP + cache + softmax), tức đúng `latency_ms`
   app hiển thị; không gồm upload và giải mã file ảnh. Hai phương pháp chạy xen kẽ từng ảnh để cùng chịu
   một điều kiện máy. Tách thêm phần tính điểm trên vector đã mã hoá, để thấy riêng chi phí của cache
   (paper chỉ báo tổng thời gian: 10.42 ms so với 10.22 ms của CLIP, trên RTX 3090).

2. Thêm một món với 4, 8, 16 ảnh, theo cách của app: `Catalog.add_product` (mỗi ảnh lấy trung bình
   10 lượt augmentation như cache gốc, nối key và vector chữ, KHÔNG train), tức đúng `add_time_ms`.
   Thêm xong xoá ngay, lặp lại. Đo thêm biến thể 1 lượt mỗi ảnh (gọi thẳng build_cache, augment_epoch=1,
   không đụng danh mục) để thấy phần lớn thời gian thêm món nằm ở bước augmentation.

3. So sánh với bộ phân loại train thông thường: linear probe (logistic regression trên vector CLIP,
   `tipgrocery.baselines`). Để món mới nhận diện được, linear probe phải mã hoá ảnh món mới (1 lượt mỗi
   ảnh, không augmentation) rồi TRAIN LẠI trên toàn bộ K ảnh mỗi món + ảnh món mới. Báo tổng hai bước,
   hai kiểu: C cố định (C của TV3 nếu có) và có dò C trên val như thí nghiệm của TV3. scikit-learn chạy
   trên CPU nên phần train giống nhau ở cột GPU và CPU; chỉ phần mã hoá ảnh khác.

Danh mục để đo dựng riêng ở outputs/app_benchmark/store (không đụng danh mục của app), cùng cấu hình
với app: split của TV3, K ảnh mỗi lớp, seed, alpha, beta. Bản CPU nạp lại đúng danh mục đó.
Cần file split của TV3 (ảnh test để đo dự đoán, ảnh val để dò C). Kết quả ghi vào results/app_speed.json
(commit); `python scripts/make_tables.py` sinh bảng report/tables/app_speed.tex.
"""

from __future__ import annotations

import argparse
import json
import platform
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import torch
from PIL import Image

# `python app/benchmark_speed.py` chỉ thêm thư mục app/ vào sys.path; thêm gốc repo để import được app.backend.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tipgrocery.backbone import build_text_classifier, encode_samples_cached
from tipgrocery.baselines import DEFAULT_C_GRID, linear_probe
from tipgrocery.cache import build_cache
from tipgrocery.data import Sample, load_split
from tipgrocery.utils import ROOT, environment_info

from app.backend.catalog import DEFAULT_CONFIG, Catalog

BENCH_ITEM = "Benchmark item"   # tên món tạm khi đo thời gian thêm món (xoá ngay sau mỗi lần)


# ---------------------------------------------------------------------- tiện ích

def stats(values_ms: list[float]) -> dict:
    """Tóm tắt một dãy số đo (ms): trung vị, p95, trung bình, nhỏ nhất, lớn nhất."""
    a = np.asarray(values_ms, dtype=float)
    return {"n": int(a.size), "median_ms": float(np.median(a)), "p95_ms": float(np.percentile(a, 95)),
            "mean_ms": float(a.mean()), "min_ms": float(a.min()), "max_ms": float(a.max())}


def cpu_name() -> str:
    """Tên CPU đọc được (platform.processor() trên Windows chỉ ra mã họ CPU)."""
    if sys.platform == "win32":
        try:
            import winreg

            key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0")
            return winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
        except OSError:
            pass
    cpuinfo = Path("/proc/cpuinfo")
    if cpuinfo.exists():
        for line in cpuinfo.read_text().splitlines():
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    return platform.processor() or "unknown"


def time_ms(fn, device: str) -> float:
    """Thời gian chạy fn() (ms). Trên GPU đồng bộ trước và sau, như tipgrocery.metrics.timer."""
    if device == "cuda":
        torch.cuda.synchronize()
    start = time.perf_counter()
    fn()
    if device == "cuda":
        torch.cuda.synchronize()
    return 1000.0 * (time.perf_counter() - start)


def repeat_ms(fn, device: str, repeats: int, warmup: int = 1) -> list[float]:
    """Chạy fn() `warmup` lần không tính, rồi `repeats` lần có đo."""
    for _ in range(warmup):
        fn()
    return [time_ms(fn, device) for _ in range(repeats)]


# ---------------------------------------------------------------------- 1. dự đoán

def bench_predict(catalog: Catalog, images: list[Image.Image], warmup: int) -> dict:
    """Thời gian dự đoán một ảnh (batch 1, như app): đầu-cuối, chỉ mã hoá, chỉ tính điểm."""
    device = catalog.device
    for img in images[:warmup]:
        catalog.predict(img, 3, "tip_adapter")
        catalog.predict(img, 3, "zero_shot")

    end_to_end = {"zero_shot": [], "tip_adapter": []}
    encode_only, feats = [], []
    for i, img in enumerate(images):
        # Xen kẽ thứ tự để không phương pháp nào luôn chạy sau (máy nóng hơn, bộ nhớ đệm ấm hơn).
        order = ("zero_shot", "tip_adapter") if i % 2 == 0 else ("tip_adapter", "zero_shot")
        for method in order:
            end_to_end[method].append(catalog.predict(img, 3, method)["latency_ms"])
        encode_only.append(time_ms(lambda: feats.append(catalog.encode([img])), device))

    # Chỉ tính điểm trên vector đã mã hoá: zero-shot (100 f W^T) so với Tip-Adapter (cộng thêm phần cache).
    scoring = {"zero_shot": [], "tip_adapter": []}
    for f in feats[:warmup]:
        catalog.logits(f, "tip_adapter")
    for f in feats:
        for method in scoring:
            scoring[method].append(time_ms(lambda: catalog.logits(f, method), device))

    return {"end_to_end": {m: stats(v) for m, v in end_to_end.items()},
            "encode_only": stats(encode_only),
            "scoring_only": {m: stats(v) for m, v in scoring.items()}}


# ---------------------------------------------------------------------- 2. thêm món

def bench_add(catalog: Catalog, images: list[Image.Image], shot_counts: list[int], repeats: int) -> dict:
    """Thêm một món với k ảnh theo cách của app (add_time_ms). Mỗi lần thêm xong thì xoá ngay."""
    out = {}
    for k in shot_counts:
        times = []
        for _ in range(repeats + 1):                  # lần đầu là làm nóng, không tính
            result = catalog.add_product(BENCH_ITEM, images[:k], prompt_name="benchmark item")
            catalog.delete_product(result["product_id"])
            times.append(result["add_time_ms"])
        out[str(k)] = stats(times[1:])
    return out


def bench_add_single_view(catalog: Catalog, samples: list[Sample], shot_counts: list[int], repeats: int) -> dict:
    """Biến thể: key lấy từ 1 lượt mỗi ảnh (augment_epoch=1) thay vì trung bình 10 lượt. Gọi thẳng
    build_cache + build_text_classifier, không thêm vào danh mục (chỉ để đo thời gian)."""
    device = catalog.device
    one_class = [Sample(s.path, 0, "new") for s in samples]   # một món mới = một lớp, nhãn 0
    out = {}
    for k in shot_counts:
        def add_once():
            build_cache(catalog.model, one_class[:k], ["new"], 1, device, batch_size=k, num_workers=0)
            build_text_classifier(catalog.model, ["benchmark item"], catalog.templates, device)
        out[str(k)] = stats(repeat_ms(add_once, device, repeats))
    return out


# ---------------------------------------------------------------------- 3. linear probe

def bench_linear_probe_fit(catalog: Catalog, train: list[Sample], new: list[Sample], val: list[Sample],
                           repeats: int) -> dict:
    """Thời gian TRAIN LẠI linear probe (CPU, scikit-learn) sau khi thêm một món: C cố định và có dò C."""
    cfg = catalog.cfg
    feat_dir = ROOT / cfg["paths"]["outputs_dir"] / "features"
    tag = f"app_bench_{cfg['dataset']}_{catalog.backbone.replace('/', '')}"
    # Vector ảnh không augmentation (preprocess chuẩn của CLIP), như baselines.linear_probe yêu cầu.
    tr_f, tr_y = encode_samples_cached(catalog.model, catalog.preprocess, train + new, catalog.device,
                                       feat_dir / f"{tag}_lp_train.pt", num_workers=0)
    va_f, va_y = encode_samples_cached(catalog.model, catalog.preprocess, val, catalog.device,
                                       feat_dir / f"{tag}_lp_val.pt", num_workers=0)
    C, c_source = _linear_probe_c(cfg, catalog.shots, catalog.seed)
    # warmup=1: lần đầu còn tính cả import scikit-learn và khởi động thư viện tính toán.
    fixed = repeat_ms(lambda: linear_probe(tr_f, tr_y, va_f, va_y, c_grid=[C], seed=catalog.seed), "cpu", repeats)
    search = repeat_ms(lambda: linear_probe(tr_f, tr_y, va_f, va_y, seed=catalog.seed), "cpu", repeats)
    return {"n_train": len(train) + len(new), "n_classes": len(set(tr_y.tolist())), "n_new_images": len(new),
            "C": C, "C_source": c_source, "c_grid": DEFAULT_C_GRID,
            "fit_fixed_C": fixed, "fit_with_C_search": search}


def _linear_probe_c(cfg: dict, shots: int, seed: int) -> tuple[float, str]:
    """C của linear probe: lấy từ lần chạy linear_probe chính của TV3 (đã chọn trên val); chưa có thì 1.0."""
    best = None
    for path in (ROOT / cfg["paths"]["runs_dir"]).glob("*.json"):
        run = json.loads(path.read_text(encoding="utf-8"))
        if (run.get("tag") == "main" and run.get("method") == "linear_probe" and run.get("dataset") == cfg["dataset"]
                and run.get("backbone") == cfg["backbone"] and run.get("shots") == shots and run.get("seed") == seed
                and "C" in run.get("hparams", {}) and (best is None or run["run_id"] > best["run_id"])):
            best = run
    if best:
        return float(best["hparams"]["C"]), f"results/runs/{best['run_id']}.json"
    return 1.0, "default 1.0 (chưa có kết quả linear probe của TV3)"


# ---------------------------------------------------------------------- chạy

def run(config: str, devices: list[str], store: Path, n_images: int, warmup: int, shot_counts: list[int],
        repeats_add: int, repeats_lp: int, out_path: Path | None) -> dict:
    """Chạy toàn bộ phép đo, ghi JSON (nếu có out_path), trả về dict kết quả."""
    first = Catalog(config, store_dir=store, device=devices[0])   # dựng danh mục đo nếu chưa có
    cfg = first.cfg
    ds = load_split(ROOT / cfg["split_file"], ROOT / cfg["image_root"], cfg["dataset"])
    test = first.split_samples("test")
    if not test:
        raise SystemExit("Danh mục không có ảnh test để đo.")
    # Ảnh để đo dự đoán: lấy đều qua tập test, nạp sẵn vào bộ nhớ (không tính đọc file).
    picks = np.linspace(0, len(test) - 1, num=min(n_images, len(test))).round().astype(int)
    pred_images = [Image.open(test[i].path).convert("RGB") for i in picks]
    # "Món mới": ảnh train thật KHÔNG nằm trong cache (nội dung ảnh không ảnh hưởng thời gian).
    cache_samples = first.cache_samples()
    in_cache = {s.path for s in cache_samples}
    k_max = max(shot_counts)
    new_samples = [s for s in ds.train if s.path not in in_cache][:k_max]
    if len(new_samples) < k_max:
        raise SystemExit(f"Cần {k_max} ảnh train ngoài cache để làm món mới, chỉ có {len(new_samples)}.")
    new_images = [Image.open(s.path).convert("RGB") for s in new_samples]
    k_lp = min(first.shots, k_max)                     # món mới của linear probe có K ảnh như các món khác

    result = {
        "created": datetime.now().isoformat(timespec="seconds"),
        "env": {**environment_info(), "cpu": cpu_name(), "torch_threads": torch.get_num_threads()},
        "catalog": {k: first.info()[k] for k in ("backbone", "n_products", "n_keys", "shots", "seed",
                                                 "alpha", "beta", "hparams_source")},
        "settings": {"n_predict_images": len(pred_images), "warmup": warmup, "add_shots": shot_counts,
                     "repeats_add": repeats_add, "repeats_linear_probe": repeats_lp,
                     "augment_epoch": first.augment_epoch, "linear_probe_new_images": k_lp},
        "predict": {}, "add_product": {}, "add_product_single_view": {}, "linear_probe_encode_new": {},
    }
    encode_new = {}
    for device in devices:
        catalog = first if device == devices[0] else Catalog(config, store_dir=store, device=device)
        _remove_leftover(catalog)
        print(f"[{device}] dự đoán trên {len(pred_images)} ảnh...")
        result["predict"][device] = bench_predict(catalog, pred_images, warmup)
        print(f"[{device}] thêm món {shot_counts} ảnh (10 lượt mỗi ảnh và 1 lượt mỗi ảnh)...")
        result["add_product"][device] = bench_add(catalog, new_images, shot_counts, repeats_add)
        result["add_product_single_view"][device] = bench_add_single_view(catalog, new_samples, shot_counts, repeats_add)
        # Linear probe cũng phải mã hoá ảnh món mới (1 lượt mỗi ảnh, không augmentation).
        encode_new[device] = repeat_ms(lambda: catalog.encode(new_images[:k_lp]), device, repeats_lp)
        result["linear_probe_encode_new"][device] = stats(encode_new[device])

    print("[cpu] train lại linear probe...")
    new_lp = [Sample(s.path, first.n_products, "new") for s in new_samples[:k_lp]]   # lớp mới thêm vào cuối
    lp = bench_linear_probe_fit(first, cache_samples, new_lp, first.split_samples("val"), repeats_lp)
    # Tổng thời gian để món mới nhận diện được bằng linear probe = mã hoá ảnh mới + train lại.
    # Ghép lần đo thứ i của hai bước (cùng số lần lặp).
    for key in ("fixed_C", "with_C_search"):
        fits = lp.pop(f"fit_{key}")
        lp[f"fit_{key}"] = stats(fits)
        lp[f"total_{key}"] = {d: stats([e + f for e, f in zip(encode_new[d], fits)]) for d in devices}
    result["linear_probe_retrain"] = lp

    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    return result


def _remove_leftover(catalog: Catalog) -> None:
    """Xoá món tạm còn sót nếu lần đo trước bị dừng giữa chừng."""
    for p in catalog.list_products():
        if p["name"] == BENCH_ITEM:
            catalog.delete_product(p["product_id"])


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")   # console Windows mặc định cp1252
    parser = argparse.ArgumentParser(description="Đo tốc độ của app (report mục VI.D).")
    parser.add_argument("--config", default=DEFAULT_CONFIG)
    parser.add_argument("--devices", nargs="+", default=None, help="mặc định: cuda cpu (nếu có GPU), không thì cpu")
    parser.add_argument("--store", default="outputs/app_benchmark/store", help="danh mục riêng để đo")
    parser.add_argument("--n-images", type=int, default=100, help="số ảnh test để đo dự đoán")
    parser.add_argument("--warmup", type=int, default=10)
    parser.add_argument("--add-shots", type=int, nargs="+", default=[4, 8, 16])
    parser.add_argument("--repeats-add", type=int, default=5)
    parser.add_argument("--repeats-lp", type=int, default=5)
    parser.add_argument("--out", default="results/app_speed.json")
    args = parser.parse_args()

    devices = args.devices or (["cuda", "cpu"] if torch.cuda.is_available() else ["cpu"])
    try:
        r = run(args.config, devices, ROOT / args.store, args.n_images, args.warmup, args.add_shots,
                args.repeats_add, args.repeats_lp, ROOT / args.out)
    except FileNotFoundError as exc:   # chưa có split của TV3
        raise SystemExit(f"Lỗi: {exc}") from None

    lp = r["linear_probe_retrain"]
    print(f"\nDanh mục: {r['catalog']['n_products']} món, {r['catalog']['n_keys']} ảnh mẫu | "
          f"GPU: {r['env'].get('gpu')} | CPU: {r['env']['cpu']}")
    for device, p in r["predict"].items():
        e, s = p["end_to_end"], p["scoring_only"]
        print(f"[{device}] dự đoán 1 ảnh (trung vị / p95): zero-shot {e['zero_shot']['median_ms']:.1f} / "
              f"{e['zero_shot']['p95_ms']:.1f} ms | Tip-Adapter {e['tip_adapter']['median_ms']:.1f} / "
              f"{e['tip_adapter']['p95_ms']:.1f} ms | riêng bước cache "
              f"{s['tip_adapter']['median_ms'] - s['zero_shot']['median_ms']:.3f} ms")
        adds = ", ".join(f"{k} ảnh {v['median_ms']:.0f} ms" for k, v in r["add_product"][device].items())
        single = ", ".join(f"{k} ảnh {v['median_ms']:.0f} ms" for k, v in r["add_product_single_view"][device].items())
        print(f"[{device}] thêm món (10 lượt/ảnh): {adds} | 1 lượt/ảnh: {single}")
        print(f"[{device}] linear probe, tổng để món mới nhận diện được ({lp['n_new_images']} ảnh): C cố định "
              f"{lp['total_fixed_C'][device]['median_ms']:.0f} ms, có dò C {lp['total_with_C_search'][device]['median_ms']:.0f} ms")
    print(f"-> {args.out}")


if __name__ == "__main__":
    main()
