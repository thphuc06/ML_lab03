# App: gợi ý mã hàng cho rau củ quả không mã vạch

Chủ: TV4. Backend Python (FastAPI) gọi pipeline `tipgrocery` của TV2, frontend React (Vite).

## Chức năng

| Màn hình | Làm gì | Vì sao cần |
|---|---|---|
| **Quầy cân** | Chụp hoặc tải ảnh → hiện top-3 sản phẩm kèm độ tin cậy và ảnh mẫu → bấm chọn. Điểm thấp thì báo "không chắc" và mở danh mục để tìm tay. | Luồng chính của người dùng |
| **Thêm món** | Nhập tên món, chụp 4–16 ảnh → thêm vào cache, dùng được ngay, không train lại. Hiện thời gian thêm. | Điểm khác biệt chính so với bộ phân loại train thông thường, phải có trong video |
| **Danh mục** | Xem các món đang có, số ảnh mẫu, xoá món | Quản lý |
| **Thử nghiệm** | Cho user test của TV5: hiện ảnh cần nhận diện, người thử chọn bằng (A) tìm thủ công trong danh mục hoặc (B) gợi ý top-3. App tự đo thời gian và ghi đúng/sai. | Bằng chứng đo được cho cải tiến (Option 1, ý 5) |

Màn hình Thử nghiệm đặt trong cùng app để hai cách chọn được đo cùng một kiểu, không bấm giờ tay.

## Hợp đồng API (TV4 giữ, đổi thì báo TV5)

Khai báo kiểu dữ liệu trong `backend/schemas.py`.

| Method | Đường dẫn | Vào | Ra |
|---|---|---|---|
| GET | `/api/health` | | `{status, backbone, device, n_products}` |
| POST | `/api/predict` | multipart `image` | `{top_k: [{product_id, name, score, example_url}], uncertain, latency_ms}` |
| GET | `/api/products` | | `[{product_id, name, n_images, example_url}]` |
| POST | `/api/products` | multipart `name`, `images[]` | `{product_id, name, n_images, add_time_ms}` |
| DELETE | `/api/products/{product_id}` | | `{ok}` |
| POST | `/api/study/log` | JSON `{participant_id, trial_id, mode, target_id, chosen_id, elapsed_ms}` | `{ok}`; ghi thêm một dòng vào `user_study/responses/<participant_id>.csv` |

`mode` là `manual` hoặc `top3`. `participant_id` là mã ẩn danh (P01, P02, ...), không lưu tên thật.

## Danh mục khởi tạo

Lúc khởi động, backend dựng catalog từ split train của Grocery Store (K ảnh mỗi lớp, cùng seed với
thí nghiệm của TV3), lưu vào `app/backend/store/` (không commit). Món thêm qua màn hình Thêm món
cũng lưu ở đây.

**Demo thêm món mới:** mang vài món rau củ Việt Nam không có trong Grocery Store (ví dụ rau muống,
khổ qua, thanh long), chụp trực tiếp bằng webcam hoặc điện thoại trong video. Không cần dataset riêng.

## Chạy

Từ thư mục gốc repo, đã kích hoạt `.venv`:

```powershell
uvicorn app.backend.main:app --reload --port 8000
```

Frontend (lần đầu TV4 dựng bằng `npm create vite@latest frontend -- --template react` trong `app/`):

```powershell
cd app/frontend; npm install; npm run dev
```

Mở http://localhost:5173. Frontend gọi backend ở cổng 8000.

## Đo tốc độ (report mục VI)

```powershell
python app/benchmark_speed.py
```

Đo: thời gian dự đoán một ảnh (CPU và GPU), thời gian thêm một món theo số ảnh mẫu, và để so sánh,
thời gian train lại linear probe khi thêm một món. Kết quả ghi vào `results/app_speed.json`.
