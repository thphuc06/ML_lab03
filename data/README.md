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
git clone --depth 1 https://github.com/marcusklasson/GroceryStoreDataset data/grocery_store
```

```powershell
python scripts/prepare_grocery.py
```

Script dùng Pillow để đọc ảnh và sinh `data/splits/grocery_produce.json`. Số liệu dưới đây được kiểm tra
trên bản `fc80ba90f803d79d0383df52c5a4ac5de99ff6fc` của [Grocery Store Dataset](https://github.com/marcusklasson/GroceryStoreDataset/tree/fc80ba90f803d79d0383df52c5a4ac5de99ff6fc),
repo nguồn phát hành theo [giấy phép MIT](https://github.com/marcusklasson/GroceryStoreDataset/blob/fc80ba90f803d79d0383df52c5a4ac5de99ff6fc/LICENSE).

Script giữ `Fruit` và `Vegetables`, đọc ID nhãn thô ở cột thứ ba trong các danh sách gốc, lấy tên từ
`classes.csv` và đánh lại ID liên tục `0–33` theo thứ tự ID nhãn thô. Để phủ đủ lớp trong validation,
script giữ toàn bộ 196 ảnh validation gốc sau lọc và chuyển 3 ảnh train có đường dẫn đứng đầu theo
thứ tự từ điển cho mỗi lớp `Nectarine`, `Papaya`, `Plum` và `Garlic`. Danh sách test gốc sau lọc được
giữ nguyên cả thành phần và thứ tự.

| Tập | Ảnh gốc sau lọc | Ảnh trong JSON |
|---|---:|---:|
| Train | 1.776 | 1.764 |
| Validation | 196 | 208 |
| Test | 1.704 | 1.704 |

Cả ba tập có đủ **34 lớp**. `Asparagus` có ít ảnh train nhất với **16 ảnh**. Tất cả **3.676**
đường dẫn đều tồn tại. So sánh kích thước ảnh và SHA-256 của pixel RGB đã giải mã theo hướng EXIF
xác nhận không có ảnh giống hệt nhau giữa các tập.

### Tiến độ tạo split (01/12/2026)

- [x] Xác nhận checkout `ML_lab03` và chuyển sang `tv3-grocery`.
- [x] Tải dataset vào `data/grocery_store` và kiểm tra cấu trúc thư mục.
- [x] Viết script đọc nhãn thô, lọc rau củ quả và bổ sung validation.
- [x] Đối chiếu thống kê, đường dẫn và nội dung ảnh giữa các tập.
- [x] Chạy lại, đối chiếu danh sách ảnh và nhãn với lần đầu, rồi ghi kết quả thực tế.

## Chống rò rỉ dữ liệu

- Cache và Tip-Adapter-F chỉ dùng ảnh train; alpha, beta, epoch chọn trên val; test chỉ chạy để báo số cuối.
- Ảnh val không trùng ảnh cache.
- Chi tiết: [../docs/quy_uoc.md](../docs/quy_uoc.md) mục 2.
