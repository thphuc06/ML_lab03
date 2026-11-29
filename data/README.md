# Dữ liệu

Ảnh dataset **không commit** lên git (`.gitignore`). Chỉ commit file này và file chia split trong `splits/`.
Ai chạy cũng tải về đúng cấu trúc dưới đây.

```
data/
├── README.md
├── splits/                         (commit) split do nhóm tạo
│   └── grocery_produce.json        do scripts/prepare_grocery.py sinh (TV3)
├── oxford_pets/                    (không commit) đúng cấu trúc code gốc đọc
│   ├── images/
│   ├── annotations/
│   └── split_zhou_OxfordPets.json  file chia của CoOp
└── grocery_store/                  (không commit) git clone repo dataset
    └── dataset/
        ├── train/ val/ test/
        ├── train.txt val.txt test.txt
        └── classes.csv
```

## OxfordPets (tái lập, TV2)

Làm theo `third_party/Tip-Adapter/DATASET.md` (mục OxfordPets):

1. Tải `images.tar.gz` và `annotations.tar.gz` từ https://www.robots.ox.ac.uk/~vgg/data/pets/, giải nén vào `data/oxford_pets/`.
2. Tải `split_zhou_OxfordPets.json` theo link trong `DATASET.md`, đặt vào `data/oxford_pets/` (code gốc và pipeline của nhóm cùng đọc file này).

## Grocery Store Dataset (dataset mới, TV3)

Nguồn: https://github.com/marcusklasson/GroceryStoreDataset (Klasson et al., WACV 2019). Dùng link gốc
này trong report và file nộp; nhóm không đăng lại ảnh.

```powershell
git clone https://github.com/marcusklasson/GroceryStoreDataset data/grocery_store
```

```powershell
python scripts/prepare_grocery.py
```

Script lọc phần rau củ quả và sinh `data/splits/grocery_produce.json`.

TODO(TV3): sau khi tải, ghi lại ở đây: số lớp rau củ quả, số ảnh train/val/test, license của dataset, và kiểm
lại cấu trúc thư mục ở trên.

## Chống rò rỉ dữ liệu

- Cache và Tip-Adapter-F chỉ dùng ảnh train; alpha, beta, epoch chọn trên val; test chỉ chạy để báo số cuối.
- Ảnh val không trùng ảnh cache.
- Chi tiết: [../docs/quy_uoc.md](../docs/quy_uoc.md) mục 2.
