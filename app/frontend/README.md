# Frontend (React + Vite)

Chủ: TV4. Giao diện web của app, gọi backend FastAPI ở `http://localhost:8000/api/...`
(hợp đồng API: [../README.md](../README.md)). Khung dựng từ template `react` của `create-vite`
(React 19, Vite 8, lint bằng oxlint); không dùng thư viện giao diện hay router nào khác.

## Chạy

Cần Node.js (bản LTS) và backend đang chạy ở cổng 8000. Ở thư mục `app/frontend`:

```powershell
npm install
```

```powershell
npm run dev
```

Mở http://localhost:5173. Cổng 5173 là cố định (`strictPort`), vì backend chỉ cho phép (CORS) địa chỉ này;
cổng bận thì Vite báo lỗi thay vì tự đổi cổng.

Backend ở địa chỉ khác: tạo file `app/frontend/.env.local` (không commit) với dòng
`VITE_API_URL=http://<địa chỉ>:8000`, rồi chạy lại `npm run dev`.

Kiểm tra code và build bản chạy thật (ra `dist/`, không commit):

```powershell
npm run lint
```

```powershell
npm run build
```

## Bốn màn hình

| Màn hình | File | Làm gì |
|---|---|---|
| Quầy cân | `src/screens/Checkout.jsx` | Chụp webcam hoặc tải ảnh → 3 gợi ý kèm độ tin cậy và ảnh mẫu → bấm chọn → tem hàng (giả lập xuất mã). App "không chắc" thì báo và mở sẵn danh mục để tìm tay |
| Thêm món | `src/screens/AddProduct.jsx` | Tên hiển thị, tên tiếng Anh cho CLIP (tuỳ chọn), 1–K ảnh (chụp hoặc tải, xem trước, bỏ ảnh) → thêm vào danh mục, hiện thời gian thêm, không train lại |
| Danh mục | `src/screens/Catalog.jsx` | Lưới món (ảnh mẫu, tên, tên tiếng Anh, số ảnh mẫu, nguồn), tìm theo tên, xoá món |
| Thử nghiệm | `src/screens/Study.jsx` | User test của TV5: mã người thử → hai khối (tìm thủ công / chọn trong gợi ý) theo kế hoạch của backend → bấm giờ, ghi log, tóm tắt cuối buổi |

Thành phần dùng chung:

| File | Vai trò |
|---|---|
| `src/api.js` | Mọi lời gọi backend; đổi lỗi của backend thành câu thông báo đọc được |
| `src/components/CameraCapture.jsx` | Webcam (`getUserMedia`) + nút tải ảnh |
| `src/components/ProductGrid.jsx` | Danh mục dạng lưới có ô tìm (không phân biệt dấu). Dùng cho Danh mục, tìm tay ở Quầy cân và khối thủ công của Thử nghiệm, nên hai điều kiện của user test dùng cùng một giao diện danh mục |
| `src/components/SuggestionList.jsx` | Danh sách 3 gợi ý (ảnh mẫu, tên, độ tin cậy) |
| `src/components/Notice.jsx` | Hộp thông báo (thông tin, thành công, cảnh báo, lỗi) |
| `src/App.jsx`, `src/main.jsx`, `src/index.css` | Khung app (thanh trạng thái backend, 4 tab, khoá tab khi đang user test), điểm khởi động, giao diện chung |
| `src/utils.js` | Tìm kiếm không dấu, định dạng %, ms, trung vị |

## Camera

- App chạy cục bộ trên **một máy**: mở http://localhost:5173 trên chính máy chạy backend. Trình duyệt chỉ cho
  mở camera ở `http://localhost` (hoặc `https`), nên webcam của máy này dùng được sau khi bấm cho phép.
- App **chưa hỗ trợ** mở từ máy khác trong mạng LAN (ví dụ điện thoại vào `http://192.168.x.x:5173`): Vite
  chỉ nghe ở `localhost`, backend chỉ cho phép (CORS) trang ở `http://localhost:5173` và `http://127.0.0.1:5173`,
  và frontend mặc định gọi backend ở `http://localhost:8000`.
- Muốn dùng ảnh chụp bằng điện thoại: chép ảnh sang máy chạy app rồi dùng nút **Tải ảnh**. Ảnh có thông tin
  xoay (EXIF) được backend xoay lại đúng chiều trước khi đưa vào model.

## Màn hình Thử nghiệm: cách đo

- Đồng hồ bắt đầu khi ảnh **hiện lên màn hình** (ảnh được tải xong trước, nên thời gian tải mạng không
  bị tính) và dừng khi người thử bấm chọn món. Hai điều kiện đo cùng một cách.
- Khối gợi ý: gợi ý được lấy sau khi ảnh hiện, nên thời gian chờ model nằm trong số đo.
- Người thử không được báo đúng/sai trong lúc làm. Trong lúc làm, các tab khác bị khoá.
- Ghi log lỗi (mất mạng...) thì có nút "Ghi lại", giữ nguyên lựa chọn và thời gian của lần bấm đầu.
  Bấm đúp chỉ được ghi một lần.
- Khối gợi ý mà lấy gợi ý lỗi (ví dụ backend tắt): app mở sẵn danh mục để người thử vẫn chọn được và có nút
  "Lấy lại gợi ý"; đồng hồ không dừng. Lượt đó vẫn ghi `mode = top3` nên log không phân biệt được; nếu xảy ra
  trong buổi thật thì ghi chú lại mã người thử và lượt để loại khi phân tích.
- Buổi thử bị ngắt (tải lại trang, đóng nhầm trình duyệt): nhập lại đúng mã thì app hỏi rồi làm tiếp từ lượt
  chưa làm; mã đã làm đủ thì không cho làm lại. Log không bị trùng lượt.
- Log ghi vào `user_study/responses/<mã>.csv` (cột: xem [../README.md](../README.md)).
  Khi tập dượt, chạy backend với `APP_STUDY_DIR` trỏ chỗ khác để log nháp không lẫn vào dữ liệu thật.
