"""Chọn ngưỡng "không chắc" của app trên tập VAL, báo kết quả trên TEST. Chủ: TV4.

    python app/calibrate_threshold.py
    python app/calibrate_threshold.py --ood     # đo thêm ảnh hàng đóng gói (món ngoài danh mục)

Ngưỡng dùng để làm gì
---------------------
App luôn hiện 3 gợi ý. Khi độ tin cậy của gợi ý đầu (xác suất softmax) dưới ngưỡng, app báo "không chắc"
và mở danh mục để người dùng tìm tay. Người dùng chỉ thật sự CẦN tìm tay khi món đúng không có trong
3 gợi ý, nên "ca cần cảnh báo" ở đây là: nhãn đúng KHÔNG nằm trong top-3 (`--event top3`, mặc định).

Cách chọn (chỉ trên VAL, không nhìn test; docs/quy_uoc.md mục 2)
---------------------------------------------------------------
Thử ngưỡng t = 0.00, 0.01, ..., 1.00. Ảnh bị cảnh báo khi score top-1 < t. Với mỗi t trên val:
    recall  = % ca cần cảnh báo mà app có cảnh báo           (bắt được bao nhiêu lần gợi ý hỏng)
    false   = % ca KHÔNG cần cảnh báo mà app vẫn cảnh báo     (làm phiền người dùng vô ích)
    J       = recall - false                                  (chỉ số Youden)
Chọn t có J lớn nhất; nhiều t bằng nhau thì lấy t nhỏ nhất (ít làm phiền hơn). Sau đó dùng đúng t đó
trên TEST một lần để báo số cuối.

Đầu ra
------
    results/app_threshold.json   ngưỡng, cách chọn, số trên val/test, đường cong trên val (cho report VI). Commit:
                                 backend dùng file này khi store chưa có threshold.json (máy vừa clone)
    store/threshold.json         ngưỡng để backend dùng (Catalog.set_threshold)
Cả hai ghi kèm `catalog_key` (cấu hình danh mục + alpha, beta); backend chỉ dùng ngưỡng khi khoá khớp.

Chỉ dùng các món Grocery trong danh mục (món người dùng tự thêm không có ảnh val/test). Ảnh val trùng
ảnh cache (nếu split có) bị loại và in cảnh báo, để không rò rỉ dữ liệu.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import torch

# `python app/calibrate_threshold.py` chỉ thêm thư mục app/ vào sys.path; thêm gốc repo để import được app.backend.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tipgrocery.backbone import encode_samples_cached
from tipgrocery.data import Sample
from tipgrocery.utils import ROOT, environment_info

from app.backend.catalog import DEFAULT_CONFIG, STORE_DIR, Catalog

THRESHOLDS = np.round(np.arange(0.0, 1.0001, 0.01), 2)


def confidence_and_event(catalog: Catalog, feats: torch.Tensor, labels: torch.Tensor, event: str):
    """Trả (score top-1 [M], need_alert [M] bool, top1_hit [M] bool, top3_hit [M] bool) dạng numpy."""
    probs = torch.softmax(catalog.logits(feats), dim=1)
    k = min(3, probs.shape[1])
    top_scores, top_idx = probs.topk(k, dim=1)
    top1_hit = (top_idx[:, 0] == labels).cpu().numpy()
    top3_hit = (top_idx == labels[:, None]).any(dim=1).cpu().numpy()
    need_alert = ~(top3_hit if event == "top3" else top1_hit)
    return top_scores[:, 0].cpu().numpy(), need_alert, top1_hit, top3_hit


def rates(score, need_alert, top1_hit, top3_hit, t: float) -> dict:
    """Số liệu khi dùng ngưỡng t (đơn vị %, như mọi metric của nhóm)."""
    alert = score < t
    pct = lambda x: float(100.0 * x.mean()) if x.size else float("nan")
    return {
        "threshold": float(t),
        "alert_rate": pct(alert),                         # % ảnh bị báo "không chắc"
        "recall": pct(alert[need_alert]),                 # % ca cần cảnh báo được cảnh báo
        "false_alert": pct(alert[~need_alert]),           # % ca không cần mà vẫn cảnh báo
        "j": pct(alert[need_alert]) - pct(alert[~need_alert]),
        "top1_confident": pct(top1_hit[~alert]),          # top-1 trên các ảnh app tự tin (không cảnh báo)
        "top3_confident": pct(top3_hit[~alert]),
    }


def encode(catalog: Catalog, samples: list[Sample], name: str):
    """Mã hoá ảnh (lưu đệm ở outputs/features/, tên riêng của app để không đè file của TV2, TV3)."""
    cfg = catalog.cfg
    out = ROOT / cfg["paths"]["outputs_dir"] / "features" / f"app_{cfg['dataset']}_{catalog.backbone.replace('/', '')}_{name}.pt"
    return encode_samples_cached(catalog.model, catalog.preprocess, samples, catalog.device, out, num_workers=0)


def ood_samples(catalog: Catalog) -> list[Sample]:
    """Ảnh hàng đóng gói (Packages) trong danh sách test GỐC của Grocery Store (dataset/test.txt).

    Nhóm đã loại Packages khỏi danh mục (hàng có mã vạch), nên đây là món NGOÀI danh mục: mọi gợi ý đều
    sai, app nên báo "không chắc". Chỉ đọc danh sách có sẵn của dataset, không chia lại dữ liệu.
    """
    root = ROOT / catalog.cfg["image_root"]
    lines = (root / "test.txt").read_text(encoding="utf-8").splitlines()
    paths = [line.split(",")[0].strip() for line in lines if "/Packages/" in line]
    return [Sample(path=root / p, label=0, classname="ood") for p in paths]


def run(catalog: Catalog, event: str = "top3", ood: bool = False, out_path: Path | None = None,
        write_store: bool = True) -> dict:
    """Chọn ngưỡng trên val, đo trên test, ghi kết quả. Trả về dict kết quả."""
    val, test = catalog.split_samples("val"), catalog.split_samples("test")
    cached = catalog.cache_image_paths()
    leaked = [s for s in val if s.path in cached]
    if leaked:
        print(f"[cảnh báo] {len(leaked)} ảnh val nằm trong cache: loại khỏi phép chọn ngưỡng.", file=sys.stderr)
        val = [s for s in val if s.path not in cached]
    if not val or not test:
        raise SystemExit("Không có ảnh val/test cho các món trong danh mục.")

    val_f, val_y = encode(catalog, val, "val")
    test_f, test_y = encode(catalog, test, "test")
    v = confidence_and_event(catalog, val_f, val_y, event)
    if v[1].all() or not v[1].any():
        raise SystemExit("Trên val cần có cả ca cần cảnh báo lẫn ca không cần thì mới chọn được ngưỡng theo J.")
    curve = [rates(*v, t) for t in THRESHOLDS]
    best = max(curve, key=lambda r: (round(r["j"], 9), -r["threshold"]))   # J lớn nhất, hoà thì t nhỏ nhất
    t = best["threshold"]
    te = confidence_and_event(catalog, test_f, test_y, event)

    result = {
        "threshold": t,
        "criterion": "max Youden J on val (recall of alerts minus false-alert rate), ties -> smallest threshold",
        "event": f"true label not in top-{3 if event == 'top3' else 1}",
        "score": "softmax probability of the top-1 suggestion",
        "catalog": {k: catalog.info()[k] for k in ("backbone", "shots", "seed", "alpha", "beta", "hparams_source")},
        # Backend chỉ dùng lại ngưỡng này khi khoá khớp danh mục của nó (Catalog._load_threshold).
        "catalog_key": catalog.threshold_key(),
        "n_val": len(val), "n_test": len(test), "n_val_leaked_removed": len(leaked),
        "val": best,
        "test": rates(*te, t),
        "test_no_threshold": {"top1": float(100 * te[2].mean()), "top3": float(100 * te[3].mean())},
        "val_curve": curve,
        "env": environment_info(),
    }
    if ood:
        o_f, _ = encode(catalog, ood_samples(catalog), "ood_packages_test")
        o_score = torch.softmax(catalog.logits(o_f), dim=1).max(dim=1).values.cpu().numpy()
        result["ood_test"] = {"n": int(o_score.size), "alert_rate": float(100 * (o_score < t).mean()),
                              "source": "Grocery Store test.txt, Packages (outside the produce catalogue)"}

    if write_store:
        catalog.set_threshold(t, f"val, max Youden J, event {result['event']}, "
                                 f"{catalog.shots}-shot seed {catalog.seed}")
    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    return result


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")   # console Windows mặc định cp1252
    parser = argparse.ArgumentParser(description="Chọn ngưỡng 'không chắc' trên val, báo trên test.")
    parser.add_argument("--config", default=DEFAULT_CONFIG)
    parser.add_argument("--store", default=str(STORE_DIR), help="thư mục danh mục (ngưỡng ghi vào đây)")
    parser.add_argument("--device", default=None, help="cuda | cpu")
    parser.add_argument("--event", choices=["top3", "top1"], default="top3",
                        help="ca cần cảnh báo: nhãn đúng ngoài top-3 (mặc định) hoặc top-1 sai")
    parser.add_argument("--ood", action="store_true", help="đo thêm tỉ lệ cảnh báo trên ảnh Packages (ngoài danh mục)")
    parser.add_argument("--out", default="results/app_threshold.json")
    parser.add_argument("--dry-run", action="store_true", help="chỉ in, không ghi file nào")
    args = parser.parse_args()

    catalog = Catalog(args.config, store_dir=args.store, device=args.device)
    try:
        r = run(catalog, args.event, args.ood, None if args.dry_run else ROOT / args.out, write_store=not args.dry_run)
    except FileNotFoundError as exc:   # chưa có split của TV3: báo gọn thay vì traceback
        raise SystemExit(f"Lỗi: {exc}") from None
    print(f"Ngưỡng chọn trên val: {r['threshold']:.2f}  ({r['event']})")
    for split in ("val", "test"):
        s = r[split]
        print(f"  {split:<4} báo 'không chắc' {s['alert_rate']:5.1f}% ảnh | bắt được {s['recall']:5.1f}% ca cần cảnh báo"
              f" | báo nhầm {s['false_alert']:5.1f}% | top-3 khi tự tin {s['top3_confident']:5.1f}%")
    if "ood_test" in r:
        print(f"  ngoài danh mục (Packages, test): báo 'không chắc' {r['ood_test']['alert_rate']:.1f}% của {r['ood_test']['n']} ảnh")
    if not args.dry_run:
        print(f"-> {args.out}, {Path(args.store) / 'threshold.json'}")


if __name__ == "__main__":
    main()
