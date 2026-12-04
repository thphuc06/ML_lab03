# App: gợi ý mã hàng cho rau củ quả không mã vạch

Chủ: TV4. Backend Python (FastAPI) gọi pipeline `tipgrocery` của TV2, frontend React (Vite).

## Chức năng

| Màn hình | Làm gì | Vì sao cần |
|---|---|---|
| **Quầy cân** | Chụp hoặc tải ảnh → hiện top-3 sản phẩm kèm độ tin cậy và ảnh mẫu → bấm chọn. Điểm thấp thì báo "không chắc" và mở danh mục để tìm tay. | Luồng chính của người dùng |
| **Thêm món** | Nhập tên món, chụp hoặc tải 1–16 ảnh (nên 4–16) → thêm vào cache, dùng được ngay, không train lại. Hiện thời gian thêm. | Điểm khác biệt chính so với bộ phân loại train thông thường, phải có trong video |
| **Danh mục** | Xem các món đang có, số ảnh mẫu, xoá món | Quản lý |
| **Thử nghiệm** | Cho user test của TV5: hiện ảnh cần nhận diện, người thử chọn bằng (A) tìm thủ công trong danh mục hoặc (B) gợi ý top-3. App tự đo thời gian và ghi đúng/sai. | Bằng chứng đo được cho cải tiến (Option 1, ý 5) |

Màn hình Thử nghiệm đặt trong cùng app để hai cách chọn được đo cùng một kiểu, không bấm giờ tay.

## Cài đặt

Làm theo mục "Cài đặt" của [README gốc](../README.md) (`.venv`, PyTorch, `requirements.txt`; backend của app
nằm sẵn trong đó). Thêm:

- **Node.js** bản LTS cho frontend: `winget install OpenJS.NodeJS.LTS` (mở terminal mới sau khi cài).
- **Grocery Store Dataset** trong `data/grocery_store/` (cách tải: [../data/README.md](../data/README.md)) để có
  danh mục và ảnh thử nghiệm. Không có dataset thì app vẫn chạy với danh mục rỗng.
- Build report (tuỳ chọn): MiKTeX cần **Perl** để chạy `latexmk`: `winget install StrawberryPerl.StrawberryPerl`.

## Cấu trúc

| File | Vai trò |
|---|---|
| `backend/catalog.py` | Lớp `Catalog`: nạp CLIP, dựng/nạp danh mục, dự đoán, thêm/xoá món, lưu `store/`. Mọi phép tính gọi `tipgrocery` (không viết lại công thức) |
| `backend/main.py` | Các route FastAPI: kiểm tra đầu vào, gọi `Catalog`, trả kiểu trong `schemas.py` |
| `backend/schemas.py` | Kiểu dữ liệu request/response (hợp đồng API) |
| `backend/study.py` | Kế hoạch lượt thử cho màn hình Thử nghiệm (chọn ảnh test, đối trọng thứ tự) |
| `calibrate_threshold.py` | Chọn ngưỡng "không chắc" trên val, báo trên test (`results/app_threshold.json`) |
| `benchmark_speed.py` | Đo tốc độ cho report mục VI.D |
| `make_architecture_figure.py` | Vẽ hình kiến trúc app cho report mục VI.C (`report/figures/app/architecture.pdf`) |
| `smoke_test.py` | Kiểm thử nhanh mọi route của backend, không đụng dữ liệu thật (mục "Kiểm thử") |
| `frontend/` | Giao diện React (Vite): 4 màn hình, chi tiết trong [frontend/README.md](frontend/README.md) |

## Hợp đồng API (TV4 giữ, đổi thì báo TV5)

Khai báo kiểu dữ liệu trong `backend/schemas.py`. Tài liệu tự sinh khi backend chạy: http://localhost:8000/docs

| Method | Đường dẫn | Vào | Ra |
|---|---|---|---|
| GET | `/api/health` | | `{status, backbone, device, n_products, n_keys, threshold, shots}` |
| POST | `/api/predict` | multipart `image`; query `k` (1–10, mặc định 3) | `{top_k: [{product_id, name, score, example_url}], uncertain, latency_ms}` |
| GET | `/api/products` | | `[{product_id, name, n_images, example_url, prompt_name, source}]` |
| POST | `/api/products` | multipart `name`, `images[]` (1–16 ảnh), `prompt_name` (tuỳ chọn) | `{product_id, name, n_images, add_time_ms}` |
| GET | `/api/products/{product_id}/image` | | file ảnh mẫu của món (`example_url` trỏ tới đây) |
| DELETE | `/api/products/{product_id}` | | `{ok}` |
| GET | `/api/study/trials` | query `participant_id`, `n_per_mode` (1–50, mặc định 10) | `{participant_id, group, order, n_per_mode, trials: [{trial_id, block, mode, image_url, target_id, target_name}], logged_trial_ids}` |
| GET | `/api/study/images/{index}` | | file ảnh test của lượt thử (`image_url` trỏ tới đây) |
| POST | `/api/study/log` | JSON `{participant_id, trial_id, mode, target_id, chosen_id, elapsed_ms}` | `{ok}`; ghi thêm một dòng vào `user_study/responses/<participant_id>.csv` |

- `score`: xác suất softmax của logits Tip-Adapter (0–1). `uncertain`: `true` khi score cao nhất dưới ngưỡng "không chắc".
- `latency_ms`: thời gian model (tiền xử lý + CLIP + cache) trên máy chạy backend, không gồm upload.
- `add_time_ms`: thời gian mã hoá ảnh mẫu và cập nhật cache, W (không có bước train nào).
- `prompt_name`: tên điền vào prompt cho CLIP, nên là tiếng Anh (ví dụ tên hiển thị "Rau muống", `prompt_name` "water spinach"), vì text encoder của CLIP học trên chú thích tiếng Anh. Bỏ trống thì dùng `name`.
- `source`: `grocery` (món có sẵn từ Grocery Store) hoặc `user` (món thêm qua app).
- `mode` là `manual` hoặc `top3`. `participant_id` là mã ẩn danh dạng `P01`, `P02`, ... (sai dạng thì trả 422), không lưu tên thật. `target_id`, `chosen_id` phải là `product_id` (chữ thường, số, gạch nối). File CSV có các cột `timestamp, participant_id, trial_id, mode, target_id, chosen_id, correct, elapsed_ms`.
- Mã lỗi: 400 ảnh hỏng, tên trống hoặc trùng, tên quá dài cho prompt CLIP, số ảnh ngoài 1–16, không đủ ảnh test cho lượt thử; 404 không có món hoặc ảnh; 409 dự đoán khi danh mục rỗng, hoặc gọi `/api/study/*` khi chưa có file split; 422 sai kiểu dữ liệu.

## Danh mục

**Khởi tạo.** Lúc khởi động, backend nạp danh mục từ `backend/store/` nếu còn khớp cấu hình. Nếu chưa có
hoặc cấu hình đã đổi thì dựng lại:

- Có file split `data/splits/grocery_produce.json` (TV3): lấy K = 16 ảnh mỗi lớp từ tập **train** bằng
  `sample_few_shot` với cùng seed như thí nghiệm của TV3. Ảnh val/test không vào cache. Tên món lấy từ
  `configs/grocery_classnames.yaml` (TV1); ảnh mẫu là ảnh iconic của dataset. Lần đầu mất khoảng 40 giây trên
  GPU (RTX 3060), trên CPU lâu hơn nhiều; các lần sau chỉ nạp lại từ `store/`.
- Chưa có file split: danh mục rỗng, chỉ có các món thêm qua màn hình Thêm món.
- Các món người dùng đã thêm được dựng lại từ ảnh đã lưu; món đã xoá không quay lại.
- Store được ghi kiểu nguyên tử (file tạm rồi mới thay file cũ), nên tắt app hay mất điện giữa chừng không làm
  hỏng store. App không bao giờ tự xoá ảnh chụp của người dùng (`shot_*.jpg`), kể cả khi phải dựng lại danh mục.

File split, file tên lớp, backbone, K hay seed đổi thì store tự dựng lại, không cần xoá tay.

**alpha, beta, ngưỡng.** alpha, beta lấy từ lần chạy Tip-Adapter chính của TV3 (`results/runs/*.json`,
tag `main`, cùng backbone, K, seed; đã chọn trên val). Chưa có thì dùng `init_alpha`, `init_beta` trong config.
Ngưỡng "không chắc" đọc từ `store/threshold.json`, do `calibrate_threshold.py` chọn trên val (mục bên
dưới); chưa chạy script thì tạm dùng 0.5. Xem giá trị đang dùng bằng `/api/health` hoặc lệnh
`python -m app.backend.catalog`.

**Thêm món không train.** Ảnh mẫu được mã hoá thành key bằng `tipgrocery.cache.build_cache` (trung bình
10 lượt augmentation, như cache gốc), nối vào cache bằng `add_class`; vector chữ của `prompt_name` được
thêm vào W. Mỗi món tối đa K ảnh để các món có số phiếu cân bằng trong phần cache.

**Lưu trữ** (`backend/store/`, không commit):

```
store/cache.pt              keys [NK, C], values [NK, N], mã món theo cột
store/text_classifier.pt    W [N, C]
store/products.json         danh sách món + cấu hình đã dùng để dựng
store/threshold.json        ngưỡng "không chắc" (khi đã chọn trên val)
store/examples/<id>/        ảnh mẫu; món người dùng thêm có thêm shot_01.jpg, shot_02.jpg, ...
```

**Demo thêm món mới:** mang vài món rau củ Việt Nam không có trong Grocery Store (ví dụ rau muống,
khổ qua, thanh long), chụp trực tiếp bằng webcam hoặc điện thoại trong video. Không cần dataset riêng.

## Chạy

Từ thư mục gốc repo, đã kích hoạt `.venv`. Lần đầu tải trọng số CLIP (~244 MB) vào `~/.cache/clip`.

```powershell
uvicorn app.backend.main:app --port 8000
```

Biến môi trường tuỳ chọn (đặt trước lệnh trên):

| Biến | Ý nghĩa | Ví dụ |
|---|---|---|
| `APP_DEVICE` | `cuda` hoặc `cpu` (mặc định tự chọn) | `$env:APP_DEVICE = "cpu"` |
| `APP_CONFIG` | config dataset (mặc định `configs/grocery.yaml`) | |
| `APP_STORE_DIR` | thư mục danh mục (mặc định `app/backend/store`), ví dụ để có danh mục riêng cho buổi user test. Đặt trong `app/backend/store/` để git bỏ qua | `$env:APP_STORE_DIR = "app/backend/store/study"` |
| `APP_STUDY_DIR` | thư mục ghi log user test (mặc định `user_study/responses`). Đổi khi tập dượt, để log nháp không lẫn vào dữ liệu thật | `$env:APP_STUDY_DIR = "app/backend/store/pilot_logs"` |

Xem hoặc dựng lại danh mục bằng dòng lệnh (không cần chạy server):

```powershell
python -m app.backend.catalog
```

```powershell
python -m app.backend.catalog --rebuild
```

Frontend: mở terminal thứ hai, cần Node.js (bản LTS). Lần đầu cài thư viện:

```powershell
cd app/frontend
```

```powershell
npm install
```

Chạy (mỗi lần dùng app):

```powershell
npm run dev
```

Mở http://localhost:5173. Frontend gọi backend ở cổng 8000; backend ở địa chỉ khác thì xem
[frontend/README.md](frontend/README.md) (biến `VITE_API_URL`). Camera chỉ bật được ở `localhost` hoặc `https`;
ở địa chỉ khác dùng nút "Tải ảnh".

## Kiểm thử

Kiểm backend (khoảng 30 giây; không cần server đang chạy, không cần dataset; danh mục và log đặt trong thư mục
tạm nên không đụng `store/` hay `user_study/responses/`):

```powershell
python app/smoke_test.py
```

Khi đã có file split của TV3, kiểm thêm danh mục dựng từ split và màn hình Thử nghiệm:

```powershell
python app/smoke_test.py --with-split
```

Thêm `--device cpu` để kiểm trên CPU. Các script `calibrate_threshold.py`, `benchmark_speed.py` cũng nhận
`--config` (mặc định `configs/grocery.yaml`) và `--device`/`--devices`.

Kiểm frontend (trong `app/frontend`): `npm run lint` (không có cảnh báo) và `npm run build` (build được).
Trước khi mở PR: chạy cả hai lệnh trên, rồi mở app thử đủ bốn màn hình.

## Khi TV3 giao file split

Danh mục 50 món tự dựng lần đầu chạy backend. Sau đó chạy lần lượt rồi commit các file kết quả
(`results/app_threshold.json`, `results/app_speed.json`, `report/tables/app_speed.tex`, `results/runs.csv`):

```powershell
python app/smoke_test.py --with-split
```

```powershell
python app/calibrate_threshold.py --ood
```

```powershell
python app/benchmark_speed.py
```

```powershell
python scripts/make_tables.py
```

Chạy lại `calibrate_threshold.py` khi split, alpha/beta (kết quả của TV3) hoặc tên lớp (TV1) đổi.

## Ngưỡng "không chắc" (chọn trên val)

App luôn hiện 3 gợi ý; khi độ tin cậy của gợi ý đầu dưới ngưỡng thì báo "không chắc" và mở danh mục.
Người dùng chỉ thật sự cần tìm tay khi món đúng **không nằm trong top-3**, nên đó là "ca cần cảnh báo".

```powershell
python app/calibrate_threshold.py --ood
```

- Thử ngưỡng 0.00, 0.01, ..., 1.00 **trên val**; chọn ngưỡng có chỉ số Youden J lớn nhất
  (J = % ca cần cảnh báo được cảnh báo − % ca không cần mà vẫn cảnh báo; hoà thì lấy ngưỡng nhỏ hơn).
  Rồi dùng đúng ngưỡng đó trên **test** một lần để báo số cuối. Test không dùng để chọn gì.
- Ảnh val trùng ảnh cache (nếu có) bị loại và in cảnh báo.
- `--ood`: đo thêm tỉ lệ báo "không chắc" trên ảnh hàng đóng gói (Packages) trong danh sách test gốc của
  dataset: món ngoài danh mục, mọi gợi ý đều sai.
- Ghi `results/app_threshold.json` (commit, cho report mục VI) và `store/threshold.json` (backend dùng).
  `--store` chọn danh mục khác, `--dry-run` chỉ in, `--event top1` lấy "gợi ý đầu sai" làm ca cần cảnh báo
  (để so sánh). Chạy lại khi split, alpha/beta hoặc danh mục Grocery đổi.

Cần file split của TV3 (dùng tập val). Chưa có thì script báo lỗi và dừng.

## Màn hình Thử nghiệm (user test của TV5)

`GET /api/study/trials?participant_id=P01` trả kế hoạch lượt thử của một người, theo `user_study/protocol.md`:

- Hai khối: `manual` (tìm trong danh mục) và `top3` (chọn trong gợi ý), mỗi khối `n_per_mode` ảnh
  (mặc định 10, **chờ TV5 chốt**).
- Ảnh lấy từ tập **test** (không nằm trong cache), chỉ của các món Grocery có trong danh mục. Một bộ ảnh
  chung cho mọi người, cố định theo seed, trải đều qua các lớp.
- Bộ ảnh chia hai nửa X, Y không trùng nhau, để người thử không gặp lại cùng một ảnh ở khối sau.
- Đối trọng: mã lẻ (P01, P03, ...) làm `manual` trên X rồi `top3` trên Y; mã chẵn làm `top3` trên X rồi
  `manual` trên Y. Thứ tự ảnh trong mỗi khối xáo riêng theo từng người.
- Khối `top3`: frontend tải ảnh từ `image_url` rồi gửi vào `/api/predict` (đúng luồng dùng thật).
  Mỗi lượt chọn gửi `/api/study/log`.
- URL ảnh chỉ là số thứ tự, không lộ tên lớp.
- Buổi thử bị ngắt (đóng nhầm trình duyệt, mất điện): nhập lại đúng mã, app hỏi rồi **làm tiếp các lượt còn
  lại** (`logged_trial_ids` là các lượt đã có trong log), không làm lại từ đầu, nên log không bị trùng
  `trial_id` và người thử không gặp lại ảnh đã làm. Mã đã làm đủ thì app không cho làm lại.

**Không thêm/xoá món trong lúc chạy user test**: danh sách ảnh tính theo danh mục hiện tại. Nên dùng
danh mục riêng cho buổi test: `$env:APP_STORE_DIR = "app/backend/store/study"`. **Giữ nguyên số ảnh mỗi khối
cho mọi người thử**: kế hoạch lượt thử (và việc làm tiếp khi bị ngắt) phụ thuộc con số này.

## Đo tốc độ (report mục VI)

Cần file split của TV3. Chạy khoảng 5–10 phút (GPU + CPU), ghi `results/app_speed.json` (commit):

```powershell
python app/benchmark_speed.py
```

Sinh bảng `report/tables/app_speed.tex` (mục VI.D chèn bằng `\inputtable{app_speed}`):

```powershell
python scripts/make_tables.py
```

Mọi số là trung vị và p95 (ms) qua nhiều lần chạy, bỏ lần làm nóng; trên GPU có đồng bộ CUDA khi bấm giờ.
Danh mục để đo dựng riêng ở `outputs/app_benchmark/store` (không commit), cùng cấu hình với app.

| Phép đo | Cách đo |
|---|---|
| Dự đoán một ảnh, zero-shot CLIP và Tip-Adapter (GPU, CPU) | `Catalog.predict` trên 100 ảnh test thật, tức đúng `latency_ms` app hiển thị; hai phương pháp chạy xen kẽ từng ảnh. Tách thêm riêng chi phí của bước cache trên vector đã mã hoá |
| Thêm một món, 4/8/16 ảnh | `Catalog.add_product`, tức đúng `add_time_ms` app hiển thị (mỗi ảnh trung bình 10 lượt augmentation, không train); thêm xong xoá ngay |
| Biến thể 1 lượt mỗi ảnh | `build_cache` với `augment_epoch=1`: cho thấy phần lớn thời gian thêm món nằm ở bước augmentation |
| Linear probe (bộ phân loại train thông thường) | Tổng thời gian để món mới nhận diện được: mã hoá ảnh món mới (1 lượt) + train lại logistic regression trên K ảnh mỗi món + món mới, với C cố định (C của TV3 nếu có) và có dò C trên val |

Tuỳ chọn: `--devices cuda` (chỉ GPU), `--n-images` (mặc định 100), `--warmup` (10), `--add-shots` (4 8 16),
`--repeats-add`, `--repeats-lp` (mỗi loại 5 lần), `--out`.
Số đo phụ thuộc máy: report ghi kèm GPU, CPU (có trong JSON và chú thích của bảng).

## Hình cho report (mục VI.C)

```powershell
python app/make_architecture_figure.py
```

Ra `report/figures/app/architecture.pdf` (vector, commit; `--png <file>` thêm bản PNG để xem nhanh): bốn tầng frontend → backend → `Catalog` →
`tipgrocery`, cùng dữ liệu, log, store, script chạy riêng; xanh lá là phần nhóm tự làm, xám là phần tái sử
dụng (CLIP, công thức Tip-Adapter, Grocery Store). Hình rộng hai cột: report chèn bằng
`\widefig{app/architecture}{...}{fig:app-arch}` (khổ một cột thì chữ quá nhỏ).

Sau khi thêm một hình hoặc bảng mới, build sạch lại report (lần build trước file chưa có nên `latexmk`
không biết phải build lại):

```powershell
.\scripts\build_report.ps1 -Clean
```

```powershell
.\scripts\build_report.ps1
```

## Sự cố thường gặp

| Hiện tượng | Nguyên nhân, cách xử lý |
|---|---|
| Frontend báo "Không kết nối được backend" | Backend chưa chạy hoặc khác cổng 8000. Chạy `uvicorn app.backend.main:app --port 8000`; backend ở cổng khác thì đặt `VITE_API_URL` (xem frontend/README.md) |
| `npm run dev` báo cổng 5173 đang bận | Còn một Vite cũ đang chạy: đóng terminal đó. Cổng cố định vì backend chỉ cho phép (CORS) `localhost:5173` |
| `uvicorn` báo cổng 8000 đang bận | Còn một backend cũ đang chạy: đóng terminal đó |
| Camera không bật | Chỉ bật được ở `localhost` hoặc `https`, và trình duyệt phải được cho phép dùng camera. Không được thì dùng nút "Tải ảnh" |
| Danh mục rỗng, màn hình Thử nghiệm báo 409 | Chưa có `data/splits/grocery_produce.json` của TV3. Vẫn thêm món tay được |
| Khởi động backend lâu | Lần đầu tải CLIP (~244 MB) và dựng cache từ split; các lần sau nạp lại từ `store/` |
| Danh mục sai sau khi đổi split, tên lớp | Thường tự dựng lại; muốn chắc thì chạy `python -m app.backend.catalog --rebuild` (giữ món đã thêm tay) |
| `build_report.ps1` dừng ở dòng chữ đỏ "Reverting Windows console CPs" | Gọi script kèm `2>&1` trong PowerShell 5.1: chạy lệnh trơn, không chuyển hướng. Báo "not checked for MiKTeX updates" thì chạy `miktex packages update` một lần |
| Report vẫn hiện khung "Missing file" dù đã có hình/bảng | Build sạch lại: `.\scripts\build_report.ps1 -Clean` rồi build |
