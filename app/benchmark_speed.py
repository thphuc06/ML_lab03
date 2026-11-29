"""Đo tốc độ cho report mục VI. Chủ: TV4.

    python app/benchmark_speed.py

Đo (mỗi số lặp nhiều lần, báo trung vị và p95, ghi rõ CPU/GPU):
    - Thời gian dự đoán một ảnh: zero-shot CLIP so với Tip-Adapter
    - Thời gian thêm một món mới theo số ảnh mẫu (4, 8, 16)
    - Để so sánh: thời gian train lại linear probe sau khi thêm một món
Ghi kết quả vào results/app_speed.json (kèm tipgrocery.utils.environment_info()).
"""

from __future__ import annotations


def main() -> None:
    raise NotImplementedError("TV4")


if __name__ == "__main__":
    main()
