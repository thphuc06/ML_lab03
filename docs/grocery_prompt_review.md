# Tên lớp Grocery và số ảnh mẫu

> **Đã chốt 5/12:** Loan (TV1) đã duyệt miệng tên lớp và mẫu prompt dưới đây (ghi trong `docs/quyet_dinh.md`).

**Tên tiếng Anh và mẫu prompt** `a photo of a {}, a type of fruit or vegetable.` (key `grocery` trong `tipgrocery.prompts.TEMPLATES`). Ví dụ, lớp `Apple` dùng tên `apple`, tạo câu `a photo of a apple, a type of fruit or vegetable.`. Mẫu `a photo of a {}.` (key `grocery_plain`) chỉ dùng trong ablation prompt. Học phụ trách lấy ảnh từ split train.

## Số ảnh mỗi lớp

- **16 ảnh train khác nhau mỗi lớp** cho lượt 16-shot, sau khi đã dành ảnh cho validation. Với 34 lớp, một lượt 16-shot dùng **544 ảnh train**.
- Các lượt 1-, 2-, 4- và 8-shot lấy lần lượt 1, 2, 4 và 8 ảnh mỗi lớp từ cùng tập train. Zero-shot CLIP dùng prompt và không cần ảnh mẫu trong cache.
- Học sẽ xác nhận mỗi lớp còn ít nhất 16 ảnh trong train sau khi chốt split. **Validation và test có số ảnh riêng, không áp dụng mốc 16 ảnh mỗi lớp.**

| Tập | Ví dụ số ảnh của lớp `Apple` | Cách dùng trong lượt 16-shot |
|---|---:|---|
| Train | 25 | Lấy 16 trong 25 ảnh để làm ảnh mẫu. |
| Validation | 5 | Dùng 5 ảnh riêng để chọn cấu hình. |
| Test | 20 | Dùng 20 ảnh riêng để báo kết quả cuối. |

Các số trong ví dụ chỉ minh họa cách tính. Tổng 544 ảnh ở trên chỉ gồm ảnh train được lấy cho một lượt 16-shot.

## Bảng tên lớp

Bảng dùng 34 nhãn thô có sẵn trong hai nhóm `Fruit` và `Vegetables`. [Danh sách lớp gốc của Grocery Store Dataset](https://github.com/marcusklasson/GroceryStoreDataset/blob/master/dataset/classes.csv)

| Nhóm | Nhãn thô gốc | Tên tiếng Anh dùng trong prompt | Ảnh train ở 16-shot |
|---|---|---|---:|
| Trái cây | `Apple` | apple | 16 |
| Trái cây | `Avocado` | avocado | 16 |
| Trái cây | `Banana` | banana | 16 |
| Trái cây | `Kiwi` | kiwifruit | 16 |
| Trái cây | `Lemon` | lemon | 16 |
| Trái cây | `Lime` | lime | 16 |
| Trái cây | `Mango` | mango | 16 |
| Trái cây | `Melon` | melon | 16 |
| Trái cây | `Nectarine` | nectarine | 16 |
| Trái cây | `Orange` | orange | 16 |
| Trái cây | `Papaya` | papaya | 16 |
| Trái cây | `Passion-Fruit` | passion fruit | 16 |
| Trái cây | `Peach` | peach | 16 |
| Trái cây | `Pear` | pear | 16 |
| Trái cây | `Pineapple` | pineapple | 16 |
| Trái cây | `Plum` | plum | 16 |
| Trái cây | `Pomegranate` | pomegranate | 16 |
| Trái cây | `Red-Grapefruit` | red grapefruit | 16 |
| Trái cây | `Satsumas` | satsuma mandarin | 16 |
| Rau củ | `Asparagus` | asparagus | 16 |
| Rau củ | `Aubergine` | eggplant | 16 |
| Rau củ | `Cabbage` | cabbage | 16 |
| Rau củ | `Carrots` | carrot | 16 |
| Rau củ | `Cucumber` | cucumber | 16 |
| Rau củ | `Garlic` | garlic | 16 |
| Rau củ | `Ginger` | ginger | 16 |
| Rau củ | `Leek` | leek | 16 |
| Rau củ | `Mushroom` | mushroom | 16 |
| Rau củ | `Onion` | onion | 16 |
| Rau củ | `Pepper` | bell pepper | 16 |
| Rau củ | `Potato` | potato | 16 |
| Rau củ | `Red-Beet` | beetroot | 16 |
| Rau củ | `Tomato` | tomato | 16 |
| Rau củ | `Zucchini` | zucchini | 16 |

**Hai dòng cần Loan xem kỹ** là `Melon` và `Potato`. Dataset gộp dưa hấu vào `Melon` và khoai lang vào `Potato`. Bảng giữ nguyên hai nhãn thô gốc. [Ánh xạ lớp trong dữ liệu gốc](https://raw.githubusercontent.com/marcusklasson/GroceryStoreDataset/master/dataset/classes.csv)

