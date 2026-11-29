"""Chuẩn bị Grocery Store Dataset: lọc rau củ quả, sinh file split. Chủ: TV3.

    python scripts/prepare_grocery.py

Đầu vào : data/grocery_store/ (git clone repo dataset, xem data/README.md)
Đầu ra  : data/splits/grocery_produce.json theo định dạng trong src/tipgrocery/data.py

Việc cần làm (TV3 chốt và ghi vào docs/quyet_dinh.md):
    - Chỉ giữ lớp thuộc Fruit và Vegetables, bỏ Packages (hàng đóng gói có mã vạch).
    - Dùng nhãn mịn (fine-grained) hay nhãn thô (coarse): chọn một, ghi lý do.
    - Tập val gốc nhỏ và thiếu lớp: quyết định cách tạo val (ví dụ lấy từ phần train còn lại
      sau khi rút K ảnh mỗi lớp), bảo đảm ảnh val không trùng ảnh cache.
    - Giữ nguyên tập test gốc.
    - In thống kê: số lớp, số ảnh mỗi tập, lớp ít ảnh nhất (đưa vào report mục IV.B).
"""

from __future__ import annotations


def main() -> None:
    raise NotImplementedError("TV3")


if __name__ == "__main__":
    main()
