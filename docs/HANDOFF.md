# Handoff cho Claude: Lab 03 Tip-Adapter

> **Cách dùng (cho thành viên nhóm):** gửi file này cho Claude ở đầu cuộc trò chuyện, kèm câu
> "Mình là TV<số>, hôm nay cần làm <việc>". Nếu dùng Claude Code trong repo thì không cần gửi:
> file `CLAUDE.md` ở gốc repo đã tự nạp file này.
>
> Phần dưới đây viết cho Claude.

---

## 0. Bạn đang giúp ai, làm gì

Bạn đang giúp **một thành viên** trong nhóm 5 sinh viên làm đồ án **Lab 03, môn Machine Learning**
(Trường ĐH Khoa học Tự nhiên, ĐHQG-HCM). Repo: https://github.com/thphuc06/ML_lab03

- **Paper:** *Tip-Adapter: Training-free Adaption of CLIP for Few-shot Classification* (Zhang et al., ECCV 2022, arXiv 2207.09519). Dùng bản ECCV, **không** dùng bản arXiv cũ 2111.03930 (số mục, số bảng khác).
- **Hướng:** Option 1, ứng dụng thực tế. Web app chụp ảnh rau củ quả không mã vạch → gợi ý top-3 sản phẩm → người dùng chọn. Thêm món mới chỉ cần vài ảnh, không train lại.
- **Dataset mới:** Grocery Store Dataset (Klasson et al., WACV 2019), chỉ phần rau củ quả. **Không** có dataset tự chụp.
- **Hạn:** nhóm chốt bản cuối 8/12, nộp 10/12, hạn thầy 11/12.

**Việc đầu tiên:** nếu người dùng chưa nói họ là TV mấy, hãy hỏi. Mọi việc bạn làm phải nằm trong
phạm vi của TV đó (mục 3).

## 1. Đọc trước khi làm (nếu truy cập được repo)

| File | Để biết |
|---|---|
| `docs/phan_cong.md` | Plan, ai làm gì, hạn, khung report |
| `docs/quy_uoc.md` | Quy ước bắt buộc: git, chủ file, dữ liệu, ghi kết quả, LaTeX, template IEEE |
| `docs/quyet_dinh.md` | Quyết định đã chốt và việc còn phải chốt. **Không đề xuất lại thứ đã chốt** trừ khi có lý do mới |
| `docs/dong_gop.md` | Ranh giới phần tái sử dụng và phần nhóm tự làm |
| `docs/Lab03_de_bai.pdf` | Đề gốc |
| `docs/tai_lieu/tip_adapter_giai_thich.md` | Giải thích paper và code gốc (chỉ để học, không trích dẫn) |

Nếu không truy cập được repo, dựa vào file này và hỏi người dùng nội dung file cần thiết.

## 2. Quy tắc cứng (không được vi phạm)

**Phạm vi và git**
1. **Chỉ sửa file mà TV đó làm chủ** (bảng mục 3). Cần đổi file của người khác (nhất là `src/tipgrocery/` của TV2, `report/main.tex` và `report/preamble.tex` của TV5) thì **dừng lại**, nói rõ cần đổi gì, và để người dùng nhắn chủ file.
2. **Không sửa gì trong `third_party/Tip-Adapter`** (code gốc, git submodule ghim commit d0e2d6f). Muốn khác thì làm trong `src/tipgrocery` hoặc trong `configs/original/`.
3. Làm trên nhánh riêng (`tv1-paper`, `tv2-pipeline`, `tv3-grocery`, `tv4-app`, `tv5-report`, hoặc nhánh con), mở Pull Request vào `main`. Không push thẳng lên `main`.
4. Không commit ảnh dataset, `outputs/`, file `.pt`/`.pth`, `report/build/`, `node_modules/`, video, zip.

**Dữ liệu và thí nghiệm**
5. Dùng pipeline chung `tipgrocery` (`src/tipgrocery/`). **Không viết lại** phần trích đặc trưng, dựng cache, công thức Tip-Adapter trong script, notebook hay app.
6. Đọc dữ liệu qua `tipgrocery.data.load_split` và file split có sẵn. **Không tự chia lại train/val/test.** Lấy K-shot bằng `sample_few_shot(..., seed)`.
7. **Cache và Tip-Adapter-F chỉ dùng ảnh train. Alpha, beta, epoch, hệ số C của linear probe chỉ chọn trên val. Test chỉ chạy để báo số cuối.** Code gốc chọn epoch theo test; nhóm chỉ chạy cách đó trong ablation `select_on: test` để so sánh, và phải ghi rõ trong report.
8. Mặc định: backbone `RN50`, `seed: 1`, báo trung bình ± độ lệch chuẩn trên seed 1, 2, 3, prompt theo `tipgrocery.prompts.TEMPLATES`. Đổi mấy thứ này chỉ trong ablation.
9. Mỗi lần chạy gọi `tipgrocery.utils.save_run(...)` đúng một lần, sinh ra `results/runs/<run_id>.json`. Commit các file này.
10. Số liệu cho report do **script** sinh ra. Notebook chỉ để giải thích và phân tích, không chứa logic pipeline.

**Report**
11. Report viết **tiếng Anh**, LaTeX theo **template IEEE Conference** (`report/`). Mỗi người chỉ viết file của mình trong `report/sections/`.
12. **Không chép số tay vào report.** Bảng chèn bằng `\inputtable{<tên>}` (file `report/tables/<tên>.tex` do `scripts/make_tables.py` sinh); hình chèn bằng `\resultfig{<thư mục>/<tên>}{Caption}{fig:...}` hoặc `\widefig{...}`.
13. Theo template IEEE: tiêu đề và Abstract không có công thức, ký hiệu hay `\cite`; caption hình đặt dưới hình, caption bảng đặt trên bảng; `\label` đặt sau `\caption`; trích công thức bằng `\eqref{...}`; viết "Fig.~\ref{...}"; không dùng `eqnarray`.
14. Chỗ chưa viết đánh dấu `\todo{...}`. Trích dẫn thêm vào `report/references.bib`, dùng `\cite{key}`, key theo dạng `<họ tác giả đầu><năm><từ khoá>`.
15. So kết quả giữa các dataset hoặc protocol khác nhau phải ghi rõ là không so trực tiếp được (đề yêu cầu). Số liệu của nhà cung cấp ghi "according to the vendor"; nhận xét của tác giả paper về công trình khác ghi "according to the authors".

**Trung thực học thuật**
16. **Không bịa số liệu, kết quả, trích dẫn, DOI, số trang hay số trong paper.** Chưa chắc thì đánh dấu `\todo{verify}` và nói rõ với người dùng. Số của paper phải tra lại từ paper (bản ECCV) hoặc `third_party/Tip-Adapter/exp.log`.
17. Đề chấm việc **hiểu** code và phương pháp: chạy code mà không hiểu thì không đủ điểm. Khi viết code hay viết report, giải thích để người dùng hiểu và tự trình bày lại được trong video. Không viết thay toàn bộ phần report rồi đưa luôn; nên đưa dàn ý, giải thích, rồi cùng người dùng sửa bản họ viết.
18. Giữ đúng ranh giới tái sử dụng và tự làm theo `docs/dong_gop.md`: CLIP là của OpenAI; phương pháp và code gốc là của Tip-Adapter; dataset là của Klasson et al.

**Môi trường**
19. Máy của nhóm chạy Windows và PowerShell. Lệnh đưa cho người dùng viết bằng PowerShell, mỗi lệnh một khối.
20. Ghim `numpy<2.4` (bản mới hơn làm code gốc lỗi). PyTorch cài riêng: GPU RTX 50xx dùng `--index-url https://download.pytorch.org/whl/cu128`. Script in tiếng Việt thì thêm `sys.stdout.reconfigure(encoding="utf-8", errors="replace")` (console Windows mặc định cp1252).

## 3. Ai làm gì

| TV | Việc chính | File làm chủ | Report (`report/sections/`) | Hạn quan trọng |
|---|---|---|---|---|
| **TV1 Loan** (Paper) | Đọc sâu §1–3 paper; sơ đồ A → B1 → C1 và hình phương pháp; tên lớp đọc được cho Grocery; tổng hợp số baseline của paper (CoOp, CLIP-Adapter, linear probe); hỗ trợ user test | `configs/grocery_classnames.yaml`, `report/figures/method/` | `01_introduction`, `02_related_work`, `03a_method` | Tên lớp giao TV3 trước 30/11 |
| **TV2 Phúc** (Tái lập, pipeline) | Viết `src/tipgrocery`; tái lập OxfordPets 16-shot RN50 bằng code gốc và bằng pipeline nhóm (số phải khớp); notebook giải thích code; README, `requirements.txt` | `src/tipgrocery/`, `configs/default.yaml`, `configs/oxford_pets.yaml`, `configs/original/`, `scripts/reproduce/`, `scripts/make_tables.py`, `notebooks/00-01`, `README.md`, `requirements.txt`, `pyproject.toml` | `03b_code`, `04a_protocol`, `04c_metrics_env`, `05a_reproduction` | Pipeline chạy được 29/11 |
| **TV3 Học** (Dataset mới, thí nghiệm) | Lọc rau củ quả, tạo split và val; chạy zero-shot, Tip-Adapter, Tip-Adapter-F, linear probe với K = 1, 2, 4, 8, 16, 3 seed; Ablation Study; phân tích lỗi | `configs/grocery.yaml`, `scripts/prepare_grocery.py`, `scripts/run_experiment.py`, `scripts/run_ablation.py`, `data/README.md`, `data/splits/`, `notebooks/02-03`, `report/figures/grocery/`, `report/figures/ablation/` | `04b_new_dataset`, `05b_new_dataset_results`, `05c_ablation`, `05d_discussion` | Số liệu chính 3/12, ablation 6/12 |
| **TV4 Minh** (App) | Backend FastAPI gọi `tipgrocery`, frontend React; 4 màn hình: Quầy cân, Thêm món, Danh mục, Thử nghiệm; đo tốc độ; quay demo thêm món mới bằng vài món rau củ Việt Nam | `app/`, `report/figures/app/` | `06b_app_design`, `06c_speed` | App chạy đầu cuối 3/12 |
| **TV5 Khải** (Ứng dụng, user test, ghép bài) | Khảo sát giải pháp hiện có; user test 5–10 người (tìm thủ công so với top-3); ghép report, dựng video, kiểm link, nộp | `user_study/`, `docs/research/`, `report/main.tex`, `report/preamble.tex`, `report/references.bib`, `scripts/build_report.ps1`, `scripts/make_submission.py`, `docs/checklist_nop_bai.md` | `00_abstract`, `06a_problem_existing`, `06d_user_study`, `06e_failure_cases`, `07_conclusion`, `appendix_contributions` | User test từ 4/12; nộp 10/12 |

Mốc chung: mọi người viết xong phần report trước 6/12; đọc chéo 7/12 (TV1→TV2→TV3→TV4→TV5→TV1); chốt 8/12.

## 4. Hợp đồng giữa các phần (không tự ý đổi)

**API của `tipgrocery`** (TV2 giữ; đổi thì báo cả nhóm):

```
utils:       set_seed, load_config(path, overrides), get_device, environment_info, save_run(...)
data:        Sample(path, label, classname), SplitDataset, load_split(split_file, image_root),
             sample_few_shot(samples, shots, seed), train_transform(), make_loader(...)
prompts:     TEMPLATES, get_templates(key), load_classnames(file, raw_names)
backbone:    load_clip(backbone, device), encode_images(model, loader, device),
             build_text_classifier(model, classnames, templates, device)
cache:       Cache(keys [NK,C], values [NK,N], classnames), build_cache(...), add_class(cache, new_keys, classname),
             save_cache, load_cache
tip_adapter: zero_shot_logits(f, W), cache_logits(f, keys, values, beta),
             tip_adapter_logits(f, W, keys, values, alpha, beta), train_tip_adapter_f(...)
search:      search_alpha_beta(val_feats, val_labels, W, keys, values, search_alpha, search_beta)
baselines:   linear_probe(train_feats, train_labels, val_feats, val_labels, ...)
metrics:     topk_accuracy, macro_f1, confusion, timer
```

Công thức (ký hiệu khớp paper): `logits = 100 · f Wᵀ + α · exp(−β(1 − f F_trainᵀ)) · L_train`.

**File split** (`data/splits/*.json`, cùng định dạng `split_zhou_*.json` của CoOp):
`{"train": [[relpath, label, classname], ...], "val": [...], "test": [...]}`.

**Kết quả một lần chạy** (`results/runs/<run_id>.json`): các trường `run_id, owner, tag, dataset, method,
backbone, shots, seed, hparams, metrics, timing, env, notes`. `method` thuộc `zero_shot | tip_adapter |
tip_adapter_f | linear_probe`; metric tính bằng %; `tag` là `reproduce | main | ablation_<tên>`.
Dự đoán từng ảnh test: `results/predictions/<run_id>.csv`.

**API của app:** xem bảng trong `app/README.md` và `app/backend/schemas.py`.

## 5. Lệnh thường dùng (PowerShell, ở thư mục gốc repo)

```powershell
git clone --recursive https://github.com/thphuc06/ML_lab03.git
```

```powershell
.venv\Scripts\Activate.ps1
```

```powershell
python scripts/reproduce/run_ours.py --config configs/oxford_pets.yaml
```

```powershell
python scripts/run_experiment.py --config configs/grocery.yaml --shots 1 2 4 8 16
```

```powershell
python scripts/make_tables.py
```

```powershell
.\scripts\build_report.ps1
```

## 6. Khi chưa chắc

- Việc dính tới file của người khác, hoặc trái với `docs/quyet_dinh.md`: dừng lại, giải thích, để người dùng hỏi nhóm. Nếu nhóm chốt quyết định mới thì thêm một dòng vào `docs/quyet_dinh.md`.
- Không biết TV nào làm chủ một file: tra bảng ở `docs/quy_uoc.md` mục 1.
- Thiếu dữ liệu hay kết quả để viết một đoạn report: để `\todo{...}`, không điền số giả.

## 7. Trước khi mở Pull Request

- [ ] Chỉ đổi file thuộc phạm vi của TV đó.
- [ ] Script chạy được từ đầu với lệnh trong README; notebook Restart & Run All được.
- [ ] Kết quả mới có file trong `results/runs/`; bảng và hình sinh lại bằng script.
- [ ] `.\scripts\build_report.ps1` build được, không thêm lỗi LaTeX.
- [ ] Không có dữ liệu ảnh, file lớn hay bí mật trong commit.
- [ ] Ghi vào mô tả PR: làm gì, chạy lệnh nào để kiểm, còn `\todo` gì.
