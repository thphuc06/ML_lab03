"""Vẽ hình kiến trúc app cho report mục VI.C. Chủ: TV4.

    python app/make_architecture_figure.py
    python app/make_architecture_figure.py --png preview.png     # thêm bản PNG để xem nhanh

Ra report/figures/app/architecture.pdf (vector, nhúng font). Hình rộng hai cột: report chèn bằng
\\widefig{app/architecture}{...}{fig:app-arch}.

Hình tách rõ phần nhóm tự làm (xanh lá) và phần tái sử dụng (xám): CLIP của OpenAI, công thức
Tip-Adapter của Zhang et al., dữ liệu Grocery Store của Klasson et al. (đề mục 3.4 ý 4, docs/dong_gop.md).
Nội dung hình khớp code (theo thứ tự khung): app/frontend, app/backend/main.py + schemas.py, catalog.py +
study.py, src/tipgrocery; hàng dưới: split Grocery, user_study/responses, backend/store,
app/calibrate_threshold.py + app/benchmark_speed.py. Trong hình chỉ ghi nhãn khái niệm, không ghi tên file
(hình dùng trong report).
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "report" / "figures" / "app" / "architecture.pdf"

WIDTH, HEIGHT = 7.0, 3.1           # inch: vừa bề rộng trang hai cột của IEEE (figure*)
FONT = 7.5                         # pt
OWN = {"face": "#e6f4ec", "edge": "#2f855a"}      # phần nhóm tự làm
REUSED = {"face": "#eceff1", "edge": "#607d8b"}   # phần tái sử dụng
TEXT, LINE = "#1c2421", "#37474f"
QUOTE_L, QUOTE_R = "\u201c", "\u201d"             # dấu ngoặc kép kiểu chữ in


def box(ax, x, y, w, h, title, lines=(), style=OWN, pad=0.07):
    """Khung bo góc: tiêu đề đậm ở trên, các dòng mô tả bên dưới. Toạ độ tính bằng inch."""
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.06",
                                facecolor=style["face"], edgecolor=style["edge"], linewidth=0.9))
    ax.text(x + pad, y + h - pad, title, ha="left", va="top", fontsize=FONT + 0.5, fontweight="bold", color=TEXT)
    step = FONT / 72 * 1.38                        # khoảng cách dòng (inch)
    top = y + h - pad - (FONT + 0.5) / 72 * 1.55
    for i, line in enumerate(lines):
        ax.text(x + pad, top - i * step, line, ha="left", va="top", fontsize=FONT, color=TEXT)


def chip(ax, x, y, w, h, text, style=OWN, size=FONT):
    """Ô nhỏ có chữ ở giữa: màn hình của frontend, thành phần bên trong pipeline."""
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.04",
                                facecolor="white" if style is OWN else style["face"],
                                edgecolor=style["edge"], linewidth=0.7))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, color=TEXT)


def arrow(ax, start, end, label="", both=False, dashed=False):
    """Mũi tên giữa hai điểm (inch); nhãn đặt ngay trên điểm giữa."""
    ax.add_patch(FancyArrowPatch(start, end, arrowstyle="<|-|>" if both else "-|>", mutation_scale=7,
                                 linewidth=0.8, color=LINE, shrinkA=1, shrinkB=1,
                                 linestyle=(0, (3, 2)) if dashed else "-"))
    if label:
        ax.text((start[0] + end[0]) / 2, (start[1] + end[1]) / 2 + 0.06, label, ha="center", va="bottom",
                fontsize=FONT - 1, color=LINE)


def draw() -> plt.Figure:
    plt.rcParams.update({"font.family": "DejaVu Sans", "pdf.fonttype": 42, "ps.fonttype": 42})
    fig = plt.figure(figsize=(WIDTH, HEIGHT))
    ax = fig.add_axes((0, 0, 1, 1))
    ax.set_xlim(0, WIDTH)
    ax.set_ylim(0, HEIGHT)
    ax.axis("off")

    # Bốn cột: frontend -> backend -> Catalog -> pipeline (x, bề rộng; inch; cách nhau 0.3)
    cols = {"front": (0.05, 1.35), "back": (1.70, 1.45), "cat": (3.45, 1.85), "pipe": (5.60, 1.35)}
    right = {k: x + w for k, (x, w) in cols.items()}
    top_y, top_h = 1.18, 1.55          # hàng trên: luồng xử lý một yêu cầu
    bot_y, bot_h = 0.05, 0.8           # hàng dưới: dữ liệu, log, store, script chạy riêng

    # Nhãn trong hình là nhãn khái niệm (không ghi tên file, đường dẫn hay tên hàm): hình dùng trong report.
    # 1. Giao diện web với bốn màn hình
    x, w = cols["front"]
    box(ax, x, top_y, w, top_h, "Web client", ["React, in the browser"])
    for i, name in enumerate(["Checkout", "Add product", "Catalog", "Study mode"]):
        chip(ax, x + 0.1, top_y + 0.86 - i * 0.26, w - 0.2, 0.21, name)

    # 2. Dịch vụ web (FastAPI)
    x, w = cols["back"]
    box(ax, x, top_y, w, top_h, "Web service",
        ["FastAPI, REST/JSON", "", "input validation", "predict one photo", "list, add, delete",
         "  products", "study plan, trial log"])

    # 3. Quản lý danh mục: suy luận và cập nhật danh mục (phần nhóm tự làm)
    x, w = cols["cat"]
    box(ax, x, top_y, w, top_h, "Catalog manager",
        ["single-photo inference:", "  top-3 with confidence,", f"  {QUOTE_L}uncertain{QUOTE_R} flag (threshold)",
         "add product from 1 to $K$ photos:", "  append keys and text vector", "  (no training)",
         "delete product, study plan"])

    # 4. Phần lõi Tip-Adapter (nhóm cài đặt lại); bên trong có phần tái sử dụng
    x, w = cols["pipe"]
    box(ax, x, top_y, w, top_h, "Tip-Adapter core", ["as in experiments"])
    chip(ax, x + 0.08, top_y + 0.76, w - 0.16, 0.3, "CLIP RN50\nencoders (frozen)", REUSED, size=FONT - 0.5)
    chip(ax, x + 0.08, top_y + 0.41, w - 0.16, 0.3, "cache construction,\nclass addition", OWN, size=FONT - 0.5)
    chip(ax, x + 0.08, top_y + 0.06, w - 0.16, 0.3, "Tip-Adapter\nlogits", REUSED, size=FONT - 0.5)

    mid = top_y + top_h / 2
    arrow(ax, (right["front"], mid), (cols["back"][0], mid), "HTTP", both=True)
    arrow(ax, (right["back"], mid), (cols["cat"][0], mid))
    arrow(ax, (right["cat"], mid), (cols["pipe"][0], mid))

    # Hàng dưới: dữ liệu và kết quả
    box(ax, cols["front"][0], bot_y, cols["front"][1], bot_h, "Grocery Store",
        ["train: $K$ photos / class", "val: threshold selection", "test: evaluation,", "  user study"], REUSED)
    box(ax, cols["back"][0], bot_y, cols["back"][1], bot_h, "Study logs",
        ["anonymous trial records:", "  time, choice, correct"])
    box(ax, cols["cat"][0], bot_y, cols["cat"][1], bot_h, "Catalog store",
        [r"keys $F_{\mathrm{train}}$, values $L_{\mathrm{train}}$", r"text vectors $W$",
         "product names, example photos"])
    box(ax, cols["pipe"][0], bot_y, cols["pipe"][1], bot_h, "Offline evaluation",
        ["threshold selection", "  (validation only)", "speed benchmark"])

    bot_top = bot_y + bot_h
    arrow(ax, (0.72, bot_top), (cols["cat"][0] + 0.2, top_y), dashed=True)                   # train -> dựng cache
    arrow(ax, (cols["back"][0] + 0.72, top_y), (cols["back"][0] + 0.72, bot_top))           # backend -> log
    arrow(ax, (cols["cat"][0] + 0.92, top_y), (cols["cat"][0] + 0.92, bot_top), both=True)   # Catalog <-> store
    arrow(ax, (cols["pipe"][0] + 0.6, bot_top), (right["cat"], top_y + 0.15), dashed=True)   # ngưỡng -> Catalog

    # Chú giải (hàng trên cùng, trên các khung)
    legend_y = HEIGHT - 0.2
    for x, style, label in [(0.07, OWN, "Implemented by us"),
                            (1.45, REUSED, "Reused: CLIP (OpenAI), Tip-Adapter method, Grocery Store data")]:
        ax.add_patch(FancyBboxPatch((x, legend_y - 0.06), 0.16, 0.12, boxstyle="round,pad=0,rounding_size=0.02",
                                    facecolor=style["face"], edgecolor=style["edge"], linewidth=0.7))
        ax.text(x + 0.22, legend_y, label, ha="left", va="center", fontsize=FONT - 0.5, color=TEXT)
    ax.text(WIDTH - 0.05, legend_y, "dashed arrows: offline steps", ha="right",
            va="center", fontsize=FONT - 0.5, color=LINE)
    return fig


def main() -> None:
    parser = argparse.ArgumentParser(description="Vẽ hình kiến trúc app (report mục VI.C).")
    parser.add_argument("--out", default=str(OUT))
    parser.add_argument("--png", default=None, help="thêm một bản PNG để xem nhanh (không đưa vào report)")
    args = parser.parse_args()
    fig = draw()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out)
    if args.png:
        fig.savefig(args.png, dpi=200)
    print(f"-> {out}")


if __name__ == "__main__":
    main()
