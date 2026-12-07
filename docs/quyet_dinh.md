# Nhật ký quyết định

Ghi mỗi quyết định ảnh hưởng tới nhiều người: ngày, quyết định, lý do, ai chốt. Quyết định mới ghi lên
trên. Muốn đổi quyết định cũ thì thêm dòng mới, không xoá dòng cũ.

| Ngày | Quyết định | Lý do | Chốt |
|---|---|---|---|
| 7/12 | Grocery: giữ lưới beta `[7.0, 200]` (0,1–7) như code gốc, không mở rộng dù beta chọn được ở Tip-Adapter K=16 sát biên trên | Thử mở rộng beta tới 20 và 50 (script tạm, K=16 và K=4, 3 seed): val tăng tối đa 0,48 điểm (1 ảnh), test đổi không quá 0,2 điểm; mặt accuracy theo (alpha, beta) là dải phẳng. Ghi nhận định tính trong 05c | TV3 |
| 5/12 | Grocery: lưới dò alpha mở rộng từ `[3.0, 20]` (0,1–2,86) lên `[10.0, 50]` (0,1–9,9); lưới beta giữ `[7.0, 200]`. Chạy lại toàn bộ 60 lượt chính | Với lưới cũ, 18/30 lượt Tip-Adapter và Tip-Adapter-F chọn đúng alpha lớn nhất của lưới, nên alpha tối ưu có thể nằm ngoài lưới. Vẫn chỉ dò trên val | TV3 |
| 5/12 | Prompt mặc định cho Grocery: `a photo of a {}, a type of fruit or vegetable.` (key `grocery`); tên lớp theo `configs/grocery_classnames.yaml` (34 nhãn thô) | TV1 đã duyệt miệng; `a photo of a {}.` (key `grocery_plain`) chỉ dùng trong ablation prompt | TV1, TV3 |
| 2/12 | Nguồn CLIP: package `clip` của OpenAI cài bằng pip, ghim commit d05afc4 | Cài được trên Python 3.13 + numpy 2.3; cùng mã với bản trong code gốc; không phụ thuộc thư mục `third_party/` khi chạy app | TV2 |
| 2/12 | Vector CLIP đổi sang float32 ngay sau encoder (code gốc giữ float16) | Ổn định số học, chạy được trên CPU cho app; tái lập trên OxfordPets vẫn khớp (chênh ≤ 0,2 điểm) | TV2 |
| 2/12 | DataLoader giữ worker giữa các epoch (`persistent_workers`) | Trên Windows mỗi lần tạo worker mất ~7 s; dựng cache giảm 84 s → 20 s, Tip-Adapter-F 166 s → 32 s | TV2 |
| 2/12 | OxfordPets tải từ bản sao fast.ai trên S3 thay vì máy chủ Oxford | Máy chủ Oxford ~130 KB/s, S3 ~2 MB/s; cùng ảnh, đã kiểm đủ 7349 ảnh mà file split tham chiếu | TV2 |
| 01/12 | Grocery chỉ giữ `Fruit` và `Vegetables`, dùng nhãn thô. Giữ validation và test gốc sau lọc. Bổ sung 3 ảnh train cho mỗi lớp Nectarine, Papaya, Plum và Garlic theo thứ tự đường dẫn. | Gộp các giống vào cùng loại rau củ quả, phủ đủ lớp trong validation và giữ test gốc để đánh giá. | TV3 |
| 29/11 | Report bám template IEEE Conference trên Moodle (`IEEEtran`, cùng bộ package); build bằng pdfLaTeX + BibTeX thay vì XeLaTeX + biber như Lab 01 | Template của thầy dùng pdfLaTeX; style `IEEEtran.bst` cho đúng định dạng tài liệu tham khảo | Nhóm |
| 29/11 | **Bỏ dataset ảnh tự chụp.** Dataset mới chỉ dùng Grocery Store (phần rau củ quả) | Grocery Store đã đủ yêu cầu "dataset mới". Ảnh lấy trên mạng có rủi ro: CLIP có thể đã thấy ảnh đó khi pretrain (accuracy ảo), ảnh trùng giữa các tập, bản quyền khi public | Nhóm |
| 29/11 | Demo "thêm món mới" bằng cách chụp trực tiếp vài món rau củ Việt Nam trong video, không cần dataset riêng | Thuyết phục hơn ảnh có sẵn; không phải public dữ liệu | Nhóm |
| 29/11 | TV1 nhận thêm: tên lớp và prompt cho Grocery, tổng hợp số baseline của paper, hỗ trợ user test (thay cho việc đi chụp ảnh) | Giữ khối lượng 5 người ngang nhau | Nhóm |
| 29/11 | Viết report LaTeX trong repo, build trên máy; không dùng Overleaf | Overleaf miễn phí không đồng bộ GitHub; mỗi người một file `.tex` nên không conflict | Nhóm |
| 29/11 | Ra số liệu bằng script `.py`; notebook chỉ để giải thích và phân tích | Pipeline phải import được từ app và script khác; tái lập được bằng dòng lệnh có seed | Nhóm |
| 29/11 | Code gốc Tip-Adapter là git submodule ở `third_party/`, ghim commit d0e2d6f, không sửa | Tách rõ phần tái sử dụng; tái lập đúng bản đã chạy thử | Nhóm |
| 29/11 | Tái lập 2 bước: chạy code gốc, rồi chạy pipeline của nhóm cùng config, số phải khớp | Chứng minh nhóm tự cài đặt được thuật toán, không chỉ chạy code có sẵn | Nhóm |
| 29/11 | Thêm baseline linear probe | Thầy yêu cầu so với baseline; là đại diện "train thông thường, thêm lớp phải train lại" | Nhóm |
| 29/11 | App có màn hình "Thử nghiệm" cho user test, tự đo thời gian | Hai điều kiện (tìm thủ công, top-3) đo cùng một cách; là bằng chứng đo được cho Option 1 | Nhóm |
| 29/11 | Backend FastAPI, frontend React (Vite) | Pipeline viết bằng Python; nhóm đã dùng bộ này ở Lab 01 | Nhóm |
| 29/11 | Chọn alpha, beta, epoch chỉ trên val; báo trung bình ± độ lệch chuẩn trên seed 1, 2, 3 | Tránh rò rỉ test (code gốc chọn epoch theo test); code gốc chỉ có một seed | Nhóm |

## Việc còn phải chốt

| Việc | Ai | Hạn |
|---|---|---|
| Mẫu câu prompt mặc định cho Grocery | TV3, TV1 | 1/12 |
| Ngưỡng "không chắc" của app | TV4 | 4/12 |
| Số ảnh mỗi người và cách chọn ảnh trong user test | TV5 | 3/12 |
| Group ID, tiêu đề report | TV5 | 6/12 |
