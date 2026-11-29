# Config cho code gốc Tip-Adapter

Thư mục này chứa bản sao config của code gốc (`third_party/Tip-Adapter/configs/*.yaml`), chỉ sửa
`root_path` để trỏ vào `data/` của repo. Code gốc **không sửa**; muốn đổi gì thì đổi ở bản sao này.

Chủ: TV2. Cách chạy: `scripts/reproduce/run_original.ps1`.

| File | Khác bản gốc ở đâu |
|---|---|
| `oxford_pets.yaml` | `root_path: '../../data'` (main.py chạy trong `third_party/Tip-Adapter`) |

Code gốc ghi cache vào `third_party/Tip-Adapter/caches/`. `.gitmodules` đặt `ignore = untracked` nên
các file này không làm repo báo thay đổi.
