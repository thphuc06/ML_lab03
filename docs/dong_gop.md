# Phần tái sử dụng và phần nhóm tự làm

Đề yêu cầu tách rõ hai phần này ở **report, README và video**. Ba nơi phải nói khớp với bảng dưới.
Cập nhật khi có thay đổi.

## Tái sử dụng (có trích dẫn)

| Thành phần | Nguồn | Dùng ở đâu |
|---|---|---|
| CLIP pretrained (RN50, ViT-B/16), đóng băng | OpenAI, https://github.com/openai/CLIP (MIT) | Mọi thí nghiệm và app (model A trong sơ đồ A → B1 → C1) |
| Phương pháp Tip-Adapter, Tip-Adapter-F | Zhang et al., ECCV 2022 | Công thức trong `src/tipgrocery` |
| Code gốc Tip-Adapter, commit d0e2d6f | https://github.com/gaopengcuhk/Tip-Adapter | Chỉ để tái lập (`third_party/`), không sửa |
| File chia OxfordPets của CoOp | Zhou et al., CoOp | Tái lập |
| Grocery Store Dataset | Klasson et al., WACV 2019 | Dataset mới |
| Thư viện: PyTorch, scikit-learn, FastAPI, React | – | Hạ tầng |

## Nhóm tự làm

| Thành phần | Người | Ở đâu |
|---|---|---|
| Pipeline viết lại: dựng cache, Tip-Adapter, Tip-Adapter-F, dò α β, linear probe, ghi kết quả | TV2 | `src/tipgrocery/` |
| Sửa protocol đánh giá: chọn epoch của Tip-Adapter-F theo val thay vì test, chạy nhiều seed | TV2, TV3 | `tip_adapter.py`, `run_experiment.py` |
| Chuẩn bị dataset mới: lọc rau củ quả, tạo val, tên lớp và prompt | TV3, TV1 | `scripts/prepare_grocery.py`, `configs/grocery_classnames.yaml` |
| Thí nghiệm dataset mới, Ablation Study, phân tích lỗi | TV3 | `scripts/run_experiment.py`, `scripts/run_ablation.py`, `notebooks/02_*`, `03_*` |
| Suy luận ảnh lẻ, thêm món mới không train lại, ngưỡng "không chắc" | TV4 | `app/backend/` |
| Web app: Quầy cân, Thêm món, Danh mục, Thử nghiệm | TV4 | `app/` |
| Đo tốc độ | TV4 | `app/benchmark_speed.py` |
| Khảo sát giải pháp hiện có, user test | TV5 | `docs/research/`, `user_study/` |
| Phân tích paper, sơ đồ pipeline | TV1 | `report/sections/01-03a`, `report/figures/method/` |
