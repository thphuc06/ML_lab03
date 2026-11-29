# Tip-Adapter - giải thích chi tiết và hướng ứng dụng Lab 03

&#32;Tip-Adapter giúp CLIP nhận diện các lớp mới chỉ từ vài ảnh mẫu mỗi lớp **mà không cần train**: lưu đặc trưng của ảnh mẫu vào một "bộ nhớ" (cache), đo xem ảnh mới giống ảnh mẫu nào, rồi cộng kết quả đó vào dự đoán gốc của CLIP. Trên ImageNet với 16 ảnh mỗi lớp, bản không train nâng accuracy của CLIP từ 60,33% lên 62,03%. Bản fine-tune nhẹ (Tip-Adapter-F) đạt 65,51% sau 5 phút train, trong khi phương pháp CoOp cùng thời cần 14 giờ 40 phút để đạt 62,95%.

**Paper:** *Tip-Adapter: Training-free Adaption of CLIP for Few-shot Classification* — Renrui Zhang, Wei Zhang, Rongyao Fang, Peng Gao, Kunchang Li, Jifeng Dai, Yu Qiao, Hongsheng Li. ECCV 2022 (hạng A\*). [PDF arXiv](https://arxiv.org/pdf/2207.09519) · [Code chính thức](https://github.com/gaopengcuhk/Tip-Adapter).

Tài liệu đi từ bài toán → kiến thức nền về CLIP → phương pháp → thực nghiệm → code → hạn chế → cách dùng cho Lab 03. Mọi con số lấy từ paper hoặc file `exp.log` trong repo. Riêng mục 10 (ứng dụng) đã được viết lại dựa trên research thị trường ngày 16/11/2026.

**Gặp thuật ngữ lạ?** Tra mục 11, có giải thích bằng lời thường và ví dụ. Trong tài liệu này, **"lớp"** luôn là một *loại* cần phân biệt (class, ví dụ giống chó Corgi), còn **"tầng"** là một *bước xử lý* bên trong mạng (layer, ví dụ ResNet-50 có 50 tầng).

## Cấu trúc bài báo

Bài báo khoa học thường theo một khung cố định: nêu vấn đề, nói người khác đã làm gì, trình bày cách làm của mình, chứng minh bằng thí nghiệm, rồi kết luận. Tip-Adapter theo đúng khung đó. Bảng liệt kê từng phần theo thứ tự xuất hiện trong paper, kèm câu hỏi mà phần ấy trả lời, để biết mình đang đọc để tìm gì. Cột "Cách đọc" là gợi ý của mình cho người đọc lần đầu, không phải của paper.

| Phần (tên gốc trong paper) | Trả lời câu hỏi | Bên trong có gì | Cách đọc |
| --- | --- | --- | --- |
| Abstract | Bài báo làm gì, kết quả chính là gì? | Đề xuất Tip-Adapter (không train) và Tip-Adapter-F (train nhẹ); thử trên 11 dataset | Đọc kỹ, rất ngắn |
| 1 Introduction | Vấn đề là gì, vì sao các cách cũ chưa đủ? | Table 1 (so với CoOp và CLIP-Adapter trên ImageNet 16-shot), điểm mới của bài | Đọc kỹ |
| 2 Related Work | Người khác đã làm gì, bài này khác ở đâu? | Hai đoạn: Data-efficient Transfer Learning, Cache Model | Đọc lướt; quay lại khi viết Related Work |
| 3 Method, 3.1 Training-free Adaption of CLIP | Cách làm cụ thể là gì? | Fig. 1, Eq. 1–4, Tip-Adapter-F | Đọc kỹ nhất, đọc nhiều lần |
| 3.2 Relations with Previous Models | Về công thức, nó liên quan CLIP-Adapter thế nào? | Fig. 2, Eq. 5–8, cache đa phương thức (Fig. 3, Eq. 9) | Đọc ý chính; công thức có thể đọc chậm |
| 4.1 Training Settings | Thí nghiệm được làm thế nào? | 11 dataset, 1–16 shot, backbone, siêu tham số, Table 3 | Đọc kỹ (cần để tái lập) |
| 4.2 Comparison on ImageNet | Hơn các cách cũ bao nhiêu, tốn bao nhiêu thời gian? | Fig. 4, Table 2 | Đọc kỹ |
| 4.3 Performance on Other Datasets | Có đúng trên các dataset khác không? | Fig. 5 | Đọc lướt |
| 4.4 Ablation Studies | Từng thành phần đóng góp bao nhiêu? | Table 4, Fig. 6 | Đọc kỹ |
| 4.5 Distribution Shift | Có bền khi dữ liệu đổi phân phối không? | Table 5 | Đọc |
| 5 Visualization | Nhìn bằng hình thì cache thay đổi ra sao? | Fig. 7 (t-SNE) | Đọc lướt |
| 6 Conclusions | Tóm lại và còn hạn chế gì? | Kết luận, hướng tiếp theo | Đọc |
| Appendix A, B, C | Chi tiết bổ sung | Table 6, Fig. 8, Table 7 | Đọc lướt, tra khi cần |

Thứ tự đọc gợi ý cho lần đầu:

1. Abstract, rồi nhìn Fig. 1 trước khi đọc chữ.
2. §1 Introduction.
3. §3.1, rồi §3.2 cùng Fig. 2.
4. §4.1, §4.2, §4.4.
5. §4.3, §4.5.
6. §2, §6, rồi các Appendix.

Với mỗi Figure và Table, đọc caption trước để biết nó định chứng minh điều gì, rồi mới nhìn số. Để §2 lại sau: người đọc lần đầu chưa biết Tip-Adapter làm gì thì các tên phương pháp trong §2 chỉ gây rối.

## Đối chiếu nhanh với paper

Số mục của tài liệu này (1–11) không trùng với số § của paper (1–6). Vì vậy ngay sau tiêu đề mỗi mục có ghi trong ngoặc vuông phần tương ứng của paper, ví dụ \[Paper: §3.1, Fig. 1, Eq. 1–4\]; mục nào paper không có thì ghi \[Không có trong paper\]. Bảng dưới đây là chiều ngược lại: phần nào của paper được giải thích ở mục nào. Chỗ ghi "bổ sung" là nội dung paper có mà bản đầu của tài liệu chưa nói. Số hiệu Figure/Table theo bản arXiv 2207.09519; bản đăng ở ECCV có thể đánh số khác.

| Trong paper | Nội dung | Xem ở mục |
| --- | --- | --- |
| Abstract, §1, Table 1 | Vấn đề; so với CoOp và CLIP-Adapter về độ chính xác và thời gian train | Đoạn mở đầu, 1, 3 |
| §2 Related Work | Hai nhóm công trình trước: học chuyển giao khi ít dữ liệu, và cache model | 3 (bổ sung ở cuối mục) |
| §3.1, Fig. 1, Eq. 1–4 | Dựng cache, đo độ giống, trộn với CLIP | 4 |
| §3.2, Fig. 2, Eq. 5–8 | CLIP-Adapter là trường hợp đặc biệt của Tip-Adapter | 5 (công thức gốc: bổ sung) |
| §3.2, Fig. 3, Eq. 9 | Cache đa phương thức (ảnh + chữ) | 5 (bổ sung) |
| §4.1, Table 3 | Thiết lập thí nghiệm; đổi backbone | 6, 7 |
| §4.2, Fig. 4, Table 2 | ImageNet theo số ảnh mẫu 1 đến 16 | 7 |
| §4.3, Fig. 5 | 10 dataset còn lại | 7 (số lấy từ exp.log) |
| §4.4, Table 4, Fig. 6 | Ablation: α, β, kích thước cache, số shot, prompt | 7 |
| §4.5, Table 5 | Chuyển miền dữ liệu | 7 |
| §5, Fig. 7 | Trực quan hóa t-SNE | 7 (bổ sung) |
| §6 | Kết luận và hạn chế | 9 |
| Phụ lục A, Table 6 | Train thêm các thành phần khác | 7 (bổ sung) |
| Phụ lục B, Fig. 8 | Mức tăng theo từng dataset | 7 (bổ sung) |
| Phụ lục C, Table 7 | So với mô hình train đầy đủ | 7 (bổ sung) |

Mục 8 (đọc code), 9 (phản biện) và 10 (ứng dụng) là phần nhóm tự phân tích, paper không có.

## 1. Bài toán: phân loại ảnh khi chỉ có vài ảnh mẫu \[Paper: Abstract, §1\]

Phân loại ảnh kiểu truyền thống (train một CNN như ResNet) cần hàng trăm đến hàng nghìn ảnh có nhãn cho mỗi lớp và nhiều giờ train. Trong thực tế, nhiều khi chỉ có vài ảnh: một cửa hàng muốn nhận diện 50 mặt hàng, mỗi mặt hàng chụp được 10 tấm.

Đó là bài toán **few-shot classification**. Thuật ngữ hay gặp:

- **N-way:** có N lớp cần phân biệt.
- **K-shot:** mỗi lớp có K ảnh mẫu có nhãn. Paper thử K = 1, 2, 4, 8, 16.
- **Support set / training set:** N × K ảnh mẫu đó. Paper gọi là few-shot training set.
- **Test set:** ảnh mới cần đoán, lấy từ tập test đầy đủ của dataset.

**Vì sao dựa vào CLIP?** CLIP đã học từ khoảng 400 triệu cặp ảnh–câu trên Internet, nên "biết" rất nhiều khái niệm. Nó phân loại được cả khi không có ảnh mẫu nào (zero-shot), nhưng yếu ở miền lạ: trên EuroSAT (ảnh vệ tinh), CLIP zero-shot chỉ đạt 37,52%.

**Mục tiêu của paper:** dùng K ảnh mẫu để vá chỗ yếu của CLIP, nhưng giữ chi phí gần bằng không. Trước Tip-Adapter có hai phe:

| Phe | Ví dụ | Ưu | Nhược |
| --- | --- | --- | --- |
| Không train | CLIP zero-shot | Nhanh, không tốn gì | Không dùng được ảnh mẫu, kém ở miền lạ |
| Có train | CoOp, CLIP-Adapter | Chính xác hơn | Tốn thời gian và tài nguyên train |

Tip-Adapter muốn lấy ưu điểm của cả hai: **không train mà vẫn dùng được ảnh mẫu**, và nếu chịu train thêm rất ít thì vượt các phương pháp có train.

## 2. Kiến thức nền: CLIP hoạt động thế nào \[Không có trong paper: kiến thức nền\]

CLIP (OpenAI, 2021) có **hai bộ mã hóa** chạy song song:

- **Image encoder** (ResNet hoặc ViT): biến một ảnh thành một vector, ví dụ 1024 số với backbone RN50.
- **Text encoder** (Transformer): biến một câu thành vector cùng số chiều.

Lúc train, CLIP kéo vector ảnh và vector câu mô tả **đúng** của nó lại gần nhau, đẩy các cặp sai ra xa (học tương phản, *contrastive learning*). Kết quả là ảnh và chữ nằm trong **cùng một không gian**: ảnh con mèo nằm gần câu "a photo of a cat".

**Hai encoder đã được OpenAI train xong từ trước** trên khoảng 400 triệu cặp ảnh và chú thích. Trong Tip-Adapter, chúng **đóng băng**: không được train lại, kể cả bằng N × K ảnh mẫu. Ảnh mẫu chỉ **chạy qua** encoder để lấy vector, giống máy scan quét tài liệu: máy không đổi, chỉ tạo ra bản scan.

**Image encoder là CNN hay Transformer tùy backbone.** RN50, RN101, RN50×16 là CNN (ResNet); ViT-B/32, ViT-B/16 là Transformer. Paper mặc định dùng RN50. Bên trong khác nhau, nhưng nhìn từ ngoài thì giống nhau: nhận ảnh, trả ra một vector cùng không gian với vector chữ. Tip-Adapter không quan tâm bên trong là gì.

**Text encoder đọc câu thế nào.** Câu được cắt thành các **token**: từ phổ biến thường là 1 token, từ hiếm có thể bị cắt thành vài mảnh, cộng thêm token đánh dấu đầu và cuối câu (tối đa 77 token). Mỗi token được tra thành một vector, rồi cả chuỗi đi qua **Transformer** 12 tầng. Ở mỗi tầng, cơ chế **self-attention** cho mỗi token "nhìn" mọi token khác để hiểu ngữ cảnh, sau đó một MLP nhỏ xử lý lại từng token. Vector ở vị trí token cuối câu được lấy làm vector của cả câu.

Vector được chuẩn hóa về độ dài 1 (L2-normalize). Khi đó tích vô hướng của hai vector chính là **cosine similarity**, trong khoảng −1 đến 1: càng gần 1 càng giống.

### Phân loại zero-shot

1. Với mỗi lớp, viết một câu theo mẫu (*prompt template*). Ví dụ repo dùng `a photo of a {}, a type of pet.` cho OxfordPets và `a centered satellite photo of {}.` cho EuroSAT; ImageNet dùng trung bình của 7 mẫu câu.
2. Cho N câu qua text encoder, xếp thành ma trận **W** (N hàng, mỗi hàng là vector của một lớp). Đây đóng vai "bộ phân loại" mà không cần train.
3. Ảnh test qua image encoder được vector **f**. Điểm của từng lớp:

```latex
\text{logits}_{\text{CLIP}} = 100 \cdot f\, W^\top
```

Số 100 là hệ số nhiệt độ CLIP học được, chỉ để giãn khoảng cách giữa các điểm. Lớp có điểm cao nhất là dự đoán.

**Đọc phép nhân f · Wᵀ theo kích thước** (ví dụ OxfordPets, RN50):

```
f (1 × 1024)  ×  Wᵀ (1024 × 37)  =  điểm (1 × 37)
```

- W có **N hàng** (mỗi hàng là vector của một lớp) và **C cột** (mỗi cột là một chiều). C là số chiều vector, không phải K.
- Phép nhân thực chất là tính **tích vô hướng của f với từng hàng** của W, 37 lần cùng lúc. Dấu ᵀ (chuyển vị) chỉ để kích thước khớp.
- Kết quả là **độ giống** (càng lớn càng giống), không phải khoảng cách (càng nhỏ càng giống). Với vector độ dài 1, hai cách đo cho cùng thứ hạng vì ‖f − w‖² = 2 − 2·cos(f, w).
- ImageNet dùng 7 mẫu câu cho mỗi lớp: lấy trung bình 7 vector thành **một** hàng, nên W vẫn là 1000 × 1024.

**Vì sao zero-shot hay sai ở miền lạ?** Câu chữ không mô tả hết khác biệt thị giác (hai giống chó trông rất giống nhau), và ảnh vệ tinh hay ảnh vân bề mặt hiếm gặp trong dữ liệu train của CLIP. Lúc đó, nhìn vài ảnh mẫu thật sẽ giúp hơn đọc tên lớp.

## 3. Các cách thích nghi CLIP trước Tip-Adapter \[Paper: §1 Table 1 và §2 Related Work\]

Đây là các **baseline** mà paper so sánh (Table 1). Phần **Related Work** thật sự của paper (§2) nằm ở cuối mục này. Cả ba baseline đều giữ nguyên CLIP và chỉ học thêm một phần nhỏ.

| Phương pháp | Ý tưởng | Học cái gì | Train (ImageNet 16-shot) | Accuracy |
| --- | --- | --- | --- | --- |
| Linear-probe CLIP | Lấy vector ảnh của CLIP, train một bộ hồi quy logistic lên trên | Một tầng tuyến tính mới | 13 phút | 56,13% |
| CoOp | Thay mấy chữ "a photo of a" trong prompt bằng các vector học được | Vector prompt, lan gradient qua text encoder | 200 epoch, 14 giờ 40 phút | 62,95% |
| CLIP-Adapter | Thêm một mạng 2 tầng (MLP) sau vector ảnh, rồi trộn kết quả với CLIP gốc | MLP khởi tạo ngẫu nhiên | 200 epoch, 50 phút | 63,59% |

CLIP zero-shot cùng điều kiện đạt 60,33%. Số liệu theo Bảng 1 của paper, đo trên 1 GPU RTX 3090.

Ba điểm đáng để ý:

- **Linear-probe còn kém hơn zero-shot.** Với ít ảnh, bộ phân loại mới học từ đầu dễ khớp quá (overfit) và bỏ mất kiến thức từ câu chữ của CLIP.
- **CoOp đắt nhất:** phải lan gradient qua cả text encoder nên tốn 7.193 MiB bộ nhớ GPU, so với 2.227 MiB của các phương pháp còn lại; suy luận cũng chậm hơn khoảng 30 lần.
- **CLIP-Adapter** là ý tưởng gần Tip-Adapter nhất: thêm một "adapter" nhỏ và trộn kiểu residual với CLIP gốc. Điểm khác: trọng số adapter khởi tạo ngẫu nhiên nên bắt buộc phải train.

**CoOp làm cụ thể thế nào.** Text encoder đổi mỗi token thành một vector trước khi xử lý. CoOp bỏ vector của các token "a photo of a", thay bằng một dãy vector tự do (mặc định 16 vector, ban đầu là số ngẫu nhiên), giữ nguyên token tên lớp:

```
[v₁] [v₂] … [v₁₆] "corgi"
 └── học được ──┘   └ giữ nguyên
```

Train bằng cross-entropy trên K ảnh mẫu, lan gradient ngược qua cả text encoder (đóng băng) về tới v₁…v₁₆. Học xong, chúng là những "từ ảo" không ứng với từ tiếng Anh nào. Đắt vì gradient phải đi qua Transformer 12 tầng; dễ học vẹt nên tụt mạnh trên ImageNet-Sketch (mục 7).

**CLIP-Adapter làm cụ thể thế nào** (theo cách paper Tip-Adapter mô tả):

```
f ──► MLP 2 tầng (nén rồi bung lại, khởi tạo ngẫu nhiên) ──► f đã nắn
f mới = α × (f đã nắn) + (1 − α) × f gốc        ← trộn residual
điểm  = 100 · f mới · Wᵀ                         ← so với chữ như zero-shot
```

Chỉ MLP được train, gradient không đi qua encoder nào, nên rẻ hơn CoOp nhiều. Nhưng vì bắt đầu từ số ngẫu nhiên, nó vẫn cần 200 epoch. Phần trộn residual giữ phần lớn vector gốc để không mất kiến thức chung của CLIP khi ít ảnh. (Kích thước tầng nén và α mặc định nằm trong paper CLIP-Adapter riêng, chưa đối chiếu ở đây.)

**Câu hỏi Tip-Adapter đặt ra:** nếu đã có sẵn K ảnh mẫu, sao không dùng chính chúng làm trọng số của adapter, thay vì khởi tạo ngẫu nhiên rồi train 200 epoch?

### Related Work thật sự của paper \[Paper: §2\]

§2 chỉ có hai đoạn ngắn. Cả hai đều trả lời một câu: Tip-Adapter khác các công trình trước ở chỗ nào. Nguồn: [paper, §2](https://arxiv.org/pdf/2207.09519).

**Đoạn 1: học chuyển giao khi ít dữ liệu (data-efficient transfer learning).** Paper kể bốn nhóm, từ xa đến gần:

| Nhóm | Ví dụ paper nêu | Ý chính |
| --- | --- | --- |
| Pre-train có nhãn | ImageNet supervised pre-training | Cách làm mặc định: train sẵn trên ImageNet rồi fine-tune cho việc khác như phát hiện vật thể, phân đoạn ảnh |
| Pre-train không cần nhãn | MoCo, BYOL | Tự học đặc trưng bằng bài toán tương phản (contrastive), không cần người gắn nhãn |
| Pre-train ảnh + chữ | CLIP, DeCLIP, ALIGN | Học từ các cặp ảnh–câu, nhờ đó phân loại được ảnh mà chưa thấy ảnh mẫu nào (zero-shot) |
| Thích nghi CLIP bằng ít dữ liệu | CoOp, CLIP-Adapter, WiSE-FT | Đóng băng trọng số đã pre-train, train thêm module nhỏ cộng vào |

Câu chốt của đoạn: Tip-Adapter đưa thông tin từ ảnh mẫu vào CLIP mà không train. Nó chỉ tính đặc trưng của tập ảnh mẫu một lần rồi lưu lại. Mục 3 ở trên đã giải thích CoOp và CLIP-Adapter; WiSE-FT chỉ được paper nhắc cùng nhóm, không phân tích.

**Đoạn 2: cache model.** Cache model là một kho key–value: nhập một truy vấn, lấy ra các giá trị có key giống truy vấn nhất. Ý tưởng này đã được gắn vào nhiều mô hình khác nhau.

- Paper kể các ví dụ: kNN-LMs, Unbounded Cache, Matching Network, Pointer Sentinel mixture models, Prototypical Networks.
- Một nghiên cứu cache đơn giản (Orhan) cho kết quả khả quan, nhưng theo tác giả phải lưu cả tập train nên tốn bộ nhớ.
- Tìm láng giềng gần đúng bằng hệ thống tìm kiếm tối ưu (Johnson và cộng sự) sinh ra để giảm bộ nhớ; theo tác giả thì chậm và dễ sai.
- Tip-Adapter khác ở ba điểm: cache pha trộn ảnh và chữ nhờ CLIP; ảnh mẫu ít nên cache nhỏ, tìm bằng hai phép nhân ma trận nối tiếp; và cache có thể học tiếp bằng SGD (đó là Tip-Adapter-F).

Hai nhận xét về bộ nhớ và độ chậm là lập luận của tác giả. Khi viết report, ghi "theo tác giả" thay vì viết như sự thật đã kiểm chứng.

## 4. Phương pháp Tip-Adapter, từng bước \[Paper: §3.1, Fig. 1, Eq. 1–4\]

Trực giác: khi đoán một ảnh mới, mô hình hỏi hai nguồn rồi cộng ý kiến lại — **"sách giáo khoa"** (CLIP so ảnh với mô tả chữ của lớp) và **"sổ tay ví dụ"** (so ảnh với từng ảnh mẫu đã thấy). Phần sổ tay thực chất là một kiểu láng giềng gần nhất (k-NN) có trọng số mềm.

&#91;embedded content: Luồng suy luận của Tip-Adapter · vẽ theo phương trình 1–4 của paper\]

Nhánh 1 là CLIP gốc, giữ nguyên; nhánh 2 là phần Tip-Adapter thêm vào. Cả hai encoder đều đóng băng, cache chỉ dựng một lần từ ảnh mẫu.

**Text chỉ có ở nhánh 1; nhánh 2 hoàn toàn là ảnh so với ảnh.** Nhánh 1 so ảnh test với mô tả chữ của từng lớp. Nhánh 2 so ảnh test với từng tấm ảnh mẫu, rồi nhìn nhãn của các ảnh mẫu giống nó.

**Kích thước các ma trận** (N = số lớp, K = số ảnh mẫu mỗi lớp, C = số chiều vector):

| Ký hiệu | Là gì | Kích thước | OxfordPets 16-shot, RN50 |
| --- | --- | --- | --- |
| f | Vector ảnh test | 1 × C | 1 × 1024 |
| W | Vector chữ của các lớp | N × C | 37 × 1024 |
| F\_train | Key: vector từng ảnh mẫu | NK × C | 592 × 1024 |
| L\_train | Value: nhãn one-hot từng ảnh mẫu | NK × N | 592 × 37 |
| A | Độ giống với từng ảnh mẫu | 1 × NK | 1 × 592 |
| Điểm CLIP, điểm cache | Điểm từng lớp | 1 × N | 1 × 37 |

C phụ thuộc backbone, không phụ thuộc dataset. RN50 là 1024; các backbone khác có thể khác (kiểm bằng `model.visual.output_dim` sau khi `clip.load`).

**Cache chỉ dựng từ ảnh mẫu của tập train.** Ảnh val và test không bao giờ được đưa vào cache. Nếu ảnh test nằm trong cache, nó sẽ gặp lại chính nó (cosine = 1, A = 1) và accuracy thành ảo. Đây là **rò rỉ dữ liệu** (data leakage).

### Bước 1 — Dựng cache (sổ tay) \[Paper: Eq. 1–2\]

- Cho từng ảnh trong N × K ảnh mẫu qua image encoder của CLIP, chuẩn hóa độ dài, xếp thành ma trận **F\_train** (NK hàng × C cột). Đây là các **key**.
- Nhãn của các ảnh đó đổi sang dạng one-hot, xếp thành ma trận **L\_train** (NK hàng × N cột). Đây là các **value**.
- Ví dụ OxfordPets 16-shot: 37 lớp × 16 ảnh = 592 key, mỗi key 1024 số (RN50).
- Trong code, mỗi ảnh mẫu được tăng cường dữ liệu 10 lần (cắt ngẫu nhiên, lật ngang) rồi lấy trung bình 10 vector, để key ổn định hơn (`augment_epoch: 10` trong config).

Không có tham số nào được học ở bước này: chỉ chạy ảnh qua CLIP một lần.

**Chi tiết bước tăng cường dữ liệu khi dựng cache** (`utils.py`, hàm `build_cache_model`):

```
1 ảnh mẫu (nhãn: Corgi)
   │  biến đổi ngẫu nhiên 10 lần (cắt giữ 50–100% diện tích, lật ngang)
   ▼
10 biến thể ──► image encoder CLIP ──► 10 vector
   │  lấy trung bình, rồi chuẩn hóa độ dài
   ▼
1 key  +  1 value = one-hot của "Corgi"
```

- **Lấy trung bình theo từng ảnh, không theo lớp.** 16 ảnh Corgi vẫn ra 16 key riêng. Nhờ vậy ảnh test giống một tấm Corgi cụ thể (Corgi ba màu chẳng hạn) vẫn được nhận ra.
- **Có hay không tăng cường thì vẫn đúng N × K key.** Tăng cường không thêm dòng vào cache, chỉ làm mỗi key ít phụ thuộc vào vị trí và góc chụp hơn.
- **10 biến thể chung một value:** nhãn lấy một lần ở lượt đầu (`if augment_idx == 0`).
- Loader dựng cache để `shuffle=False`, để thứ tự ảnh giữ nguyên qua 10 lượt và phép trung bình gộp đúng các biến thể của cùng một ảnh.

### Bước 2 — Đo độ giống với từng ảnh mẫu (affinity) \[Paper: Eq. 3\]

Ảnh test cho vector **f**. Tích f · F\_trainᵀ cho NK giá trị cosine, mỗi giá trị là độ giống với một ảnh mẫu. Paper đưa qua một hàm mũ:

```latex
A = \exp\big(-\beta\,(1 - f\,F_{\text{train}}^\top)\big)
```

- Cosine = 1 (giống hệt) → A = 1. Cosine càng thấp → A giảm theo hàm mũ, luôn nằm trong khoảng 0 đến 1.
- **β (sharpness, độ "khắt khe")** quyết định tốc độ giảm. Với β = 5,5: cosine 0,9 → 0,58; cosine 0,7 → 0,19; cosine 0,5 → 0,06. β càng lớn, chỉ những ảnh mẫu rất giống mới có tiếng nói.

A càng lớn thì càng giống, và thứ tự giữ nguyên so với cosine. β chỉ đổi mức chênh lệch:

| Cosine | β = 1 | β = 5,5 | β = 10 |
| --- | --- | --- | --- |
| 0,9 (rất giống) | 0,90 | 0,58 | 0,37 |
| 0,7 | 0,74 | 0,19 | 0,05 |
| 0,5 (ít giống) | 0,61 | 0,06 | 0,007 |

β nhỏ thì ảnh mẫu ít giống vẫn góp phiếu gần ngang ảnh rất giống, phiếu bị loãng. β lớn thì chỉ ảnh mẫu rất giống mới có phiếu đáng kể.

### Bước 3 — Bầu phiếu theo lớp \[Paper: Eq. 4, nửa cache\]

Nhân A với L\_train: mỗi ảnh mẫu "góp phiếu" bằng đúng độ giống của nó vào lớp của mình. Kết quả là N điểm, gọi là **cache logits**. Lớp nào có nhiều ảnh mẫu giống ảnh test thì điểm cao.

**Ví dụ tính tay** (số tự đặt): 2 lớp chó, mèo; mỗi lớp 3 ảnh mẫu; ảnh test là một con mèo.

| Ảnh mẫu | A (độ giống) | Value \[chó, mèo\] | A × value |
| --- | --- | --- | --- |
| #1 chó | 0,05 | \[1, 0\] | \[0,05 ; 0\] |
| #2 chó | 0,03 | \[1, 0\] | \[0,03 ; 0\] |
| #3 chó | 0,08 | \[1, 0\] | \[0,08 ; 0\] |
| #4 mèo | 0,60 | \[0, 1\] | \[0 ; 0,60\] |
| #5 mèo | 0,45 | \[0, 1\] | \[0 ; 0,45\] |
| #6 mèo | 0,20 | \[0, 1\] | \[0 ; 0,20\] |
| **Cộng** |  |  | **\[0,16 ; 1,25\]** |

Kết quả là **N số** (ở đây 2 số), không phải 1 số. Số 0 trong one-hot "chặn" phiếu, nên mỗi ảnh mẫu chỉ góp vào ô của lớp mình: điểm của lớp c = tổng A của các ảnh mẫu thuộc lớp c. Phép nhân A (1 × NK) × L\_train (NK × N) làm đúng việc này mà không cần vòng lặp; trong code là `... .exp() @ cache_values` (`utils.py` dòng 116).

### Bước 4 — Trộn với dự đoán của CLIP \[Paper: Eq. 4\]

```latex
\text{logits} = \underbrace{100 \cdot f\, W^\top}_{\text{CLIP zero-shot}} \;+\; \alpha \cdot \underbrace{A\, L_{\text{train}}}_{\text{cache logits}}
```

- **α (residual ratio)** là mức tin vào sổ tay. α = 0 thì quay về CLIP zero-shot. Paper khuyên α lớn khi dữ liệu mới khác xa dữ liệu CLIP từng thấy (ảnh vệ tinh), nhỏ khi gần (ảnh thú cưng).
- Cách cộng này gọi là **residual**: CLIP gốc giữ nguyên, cache chỉ cộng thêm phần "hiệu chỉnh".

**Ví dụ cộng hai nhánh** (số tự đặt, α = 1):

| Lớp | Điểm CLIP (so với chữ) | Điểm cache (so với ảnh mẫu) | Điểm cuối |
| --- | --- | --- | --- |
| Corgi | 30 | 2,5 | **32,5** |
| Shiba | 31 | 0,4 | 31,4 |
| Mèo Ba Tư | 20 | 0,0 | 20,0 |

Chỉ nhìn chữ thì CLIP đoán nhầm sang Shiba. Ảnh test rất giống mấy tấm Corgi trong sổ tay nên điểm cache kéo Corgi lên đúng.

**Toàn bộ Tip-Adapter bản thường chỉ gồm bước 2–4 chạy một lần cho mỗi ảnh cần đoán, rồi chọn lớp có điểm cao nhất.** Không có epoch, không có loss, không cần softmax (softmax không đổi thứ tự các lớp).

### Chọn α và β \[Paper: §3.1, §4.4; dò lưới là của code\]

Code dò lưới trên **tập validation**. Với config OxfordPets: β thử 200 giá trị từ 0,1 đến khoảng 7, α thử 20 giá trị từ 0,1 đến khoảng 2,9 — tổng 4.000 tổ hợp. Việc này rất nhanh vì vector ảnh đã tính sẵn, chỉ còn nhân ma trận.

### Vì sao cách này hợp lý

- CLIP mạnh về kiến thức chung, sổ tay mạnh về chi tiết của đúng bài toán đang làm. Cộng lại thì bù trừ cho nhau.
- Hàm mũ bị chặn trong 0 đến 1 nên một ảnh mẫu lạc loài không thể kéo lệch kết quả quá mạnh.
- Chi phí suy luận gần như không đổi: thêm một phép nhân ma trận cỡ NK. Paper đo 10,42 ms so với 10,22 ms của CLIP zero-shot.

## 5. Tip-Adapter-F và quan hệ với CLIP-Adapter \[Paper: §3.1 (bản F), §3.2, Fig. 2–3, Eq. 5–9\]

### Vì sao cần bản F

Bản không train có trần: khi số ảnh mẫu tăng, nó tụt lại so với các phương pháp có train. Paper cho thấy với cache cố định 16 ảnh/lớp, thêm dữ liệu từ 16 lên 128 ảnh/lớp chỉ đưa Tip-Adapter từ 62,03% lên 63,15%, trong khi Tip-Adapter-F lên tới 69,74%.

### Bản F train cái gì

- **Chỉ các key của cache** (F\_train) được biến thành tham số học được. Value (nhãn) và cả hai encoder của CLIP vẫn đóng băng.
- Trong code, key được đặt vào một tầng `nn.Linear` không bias, **khởi tạo bằng chính các vector ảnh mẫu** — tức là bắt đầu từ lời giải không train, không phải từ số ngẫu nhiên.
- Loss: cross-entropy trên tập ảnh mẫu (có tăng cường dữ liệu).
- Cấu hình: AdamW, learning rate 0,001, lịch giảm cosine, batch 256, **20 epoch** (EuroSAT 100 epoch). Train xong thì dò lại α, β trên validation.
- Số tham số học được = NK × C. Ví dụ ImageNet 16-shot: 16.000 key × 1024 chiều ≈ 16,4 triệu số.

**Vì sao chỉ 20 epoch là đủ:** điểm xuất phát đã tốt sẵn (chính là Tip-Adapter không train), nên chỉ cần tinh chỉnh nhẹ. CLIP-Adapter khởi tạo ngẫu nhiên nên phải train 200 epoch.

### Vì sao value bị đóng băng

Value là nhãn do người gắn: "ảnh #1 là Corgi". Đó là sự thật, không được để train sửa thành kiểu \[0,7 Corgi ; 0,3 Shiba\]. Chỉ **mức giống** giữa ảnh test và ảnh mẫu (qua key) được chỉnh. Trực giác: train xê dịch nhẹ các key, kéo key Corgi về phía đặc điểm riêng của Corgi và xa khỏi Shiba, để ảnh test ít giống nhầm key lớp khác.

### Vòng train từng bước \[Paper: §3.1 (Tip-Adapter-F); chi tiết vòng lặp lấy từ code\]

Gọi F′ là các key đang train (khởi tạo bằng F\_train; đặt tên khác để khỏi lẫn với K là số ảnh mỗi lớp). Dữ liệu train là chính N × K ảnh mẫu, mỗi lượt biến đổi ngẫu nhiên một kiểu mới, không lấy trung bình.

```
Với mỗi epoch e = 1 … 20:
  Xáo trộn N×K ảnh mẫu, tăng cường dữ liệu ngẫu nhiên
  Với mỗi batch gồm B ảnh:
     ① f_i = CLIP_ảnh(ảnh_i), chuẩn hóa            ← không tính gradient
     ② A_i = exp(−β(1 − f_i · F′ᵀ))                   ← 1 × NK
     ③ z_i = 100 · f_i · Wᵀ + α · A_i · L_train     ← 1 × N
     ④ p_i = softmax(z_i)                           ← 1 × N, cộng lại = 1
     ⑤ L = trung bình của −log p_i,y_i trên batch    ← 1 con số
     ⑥ Tính gradient ∂L/∂F′, dịch F′ một bước nhỏ      ← AdamW
     ⑦ Giảm learning rate một chút                  ← lịch cosine
  Hết epoch: in Loss trung bình, Acc trên ảnh mẫu, rồi đánh giá
```

- Trong lúc train, α và β giữ ở giá trị ban đầu của config; train xong mới dò lại trên validation.
- Ví dụ OxfordPets 16-shot: 592 ảnh, batch 256 → 3 bước mỗi epoch → 60 bước sau 20 epoch. ImageNet 16-shot: 63 bước mỗi epoch, khoảng 1.250 bước.
- **Bản thường = bước ①②③ chạy một lần trên ảnh cần đoán, với key = F\_train cố định.** Bản F lặp ①→⑦ để chỉnh F′, rồi dùng F′ đã chỉnh để chạy ①②③.

### Công thức softmax và cross-entropy \[Không có trong paper: kiến thức nền\]

Softmax đổi N điểm z thành N xác suất cộng lại bằng 1, giữ nguyên thứ tự:

```latex
p_c = \frac{e^{z_c}}{\sum_{j=1}^{N} e^{z_j}}
```

Cross-entropy cho một ảnh có nhãn đúng y, rồi lấy trung bình trên batch B ảnh:

```latex
L = -\log p_y \qquad L_{\text{batch}} = \frac{1}{B}\sum_{i=1}^{B} -\log p_{i,\,y_i}
```

Ví dụ z = \[Corgi 2 ; Shiba 1 ; Mèo 0\] → e^z = \[7,39 ; 2,72 ; 1,00\], tổng 11,11 → p = \[0,665 ; 0,245 ; 0,090\]. Nếu nhãn đúng là Corgi thì loss = −ln 0,665 = 0,41; nếu là Shiba thì loss = −ln 0,245 = 1,41.

| Model cho đáp án đúng | 99% | 70% | 50% | 10% | 1% |
| --- | --- | --- | --- | --- | --- |
| Loss | 0,01 | 0,36 | 0,69 | 2,30 | 4,61 |

Càng tự tin vào đáp án sai thì bị phạt càng nặng, và nặng tăng vọt chứ không tăng đều.

Bước ⑥ hiểu đơn giản là F′ ← F′ − lr × ∂L/∂F′ (AdamW tự điều chỉnh độ dài bước cho từng tham số). Bước ⑦ dùng lịch cosine, với t là bước hiện tại và T là tổng số bước:

```latex
\text{lr}_t = 0{,}001 \cdot \tfrac{1}{2}\left(1 + \cos\frac{\pi t}{T}\right)
```

### Lưu ý: ảnh train cũng chính là ảnh trong cache

Bản F train trên đúng N × K ảnh đã dựng cache, nên mỗi ảnh train gặp lại "bản sao" của chính nó.

- **Con số trên test không bị ảo vì điều này**, vì ảnh test không nằm trong cache và không được dùng để train.
- **Nhưng train bị "dễ" một phần:** ảnh nhận phiếu cao cho đúng lớp gần như miễn phí, nên Acc trên ảnh mẫu lúc train gần 100% và không nói lên model giỏi.
- **Nó vẫn học được** vì ba lý do: key là trung bình 10 biến thể còn ảnh train là một biến thể khác, nên cosine cao nhưng không bằng 1; ảnh mẫu lớp khác vẫn tranh phiếu; nhánh CLIP không bị trùng.
- Hướng sửa có thể thử trong Lab: **leave-one-out**, tức lúc train một ảnh thì bỏ key của chính nó ra khỏi cache. Chưa kiểm paper hoặc bài sau đã bàn điều này chưa.

### Tip-Adapter là một CLIP-Adapter "không cần học trọng số" \[Paper: §3.2, Fig. 2\]

Paper chứng minh có thể viết CLIP-Adapter thành một trường hợp của Tip-Adapter. Nhìn phần cache như một mạng 2 tầng:

| Thành phần | CLIP-Adapter | Tip-Adapter |
| --- | --- | --- |
| Tầng 1 | Trọng số khởi tạo ngẫu nhiên | Chính là các key F\_train (vector ảnh mẫu) |
| Hàm kích hoạt | ReLU | exp(−β(1 − x)), bị chặn trong 0 đến 1 |
| Tầng 2 | Trọng số khởi tạo ngẫu nhiên | Chính là các value L\_train (nhãn one-hot) |
| Số chiều ẩn | Nhỏ (nút thắt cổ chai) | Bằng NK, số ảnh mẫu |
| Cách có trọng số | Train 200 epoch | Tính trực tiếp, không train |

Nói gọn: thay vì học trọng số adapter từ đầu, Tip-Adapter **dùng luôn dữ liệu mẫu làm trọng số**. Đó là đóng góp cốt lõi của paper, và là điểm nên nhấn mạnh trong phần Introduction / Contribution của report.

### Công thức gốc của phần so sánh \[Paper: §3.2, Eq. 5–8\]

Bảng ở trên là bản dễ hiểu. Paper viết bằng bốn công thức:

```latex
f^{a} = \varphi\big(f\,W_1^\top + b_1\big)\,W_2^\top + b_2 \qquad \text{(Eq. 5: vector sau adapter của CLIP-Adapter)}
```

```latex
\text{logits} = \alpha\, f^{a} W_c^\top + f\, W_c^\top,\quad \alpha \in [0,1] \qquad \text{(Eq. 6)}
```

```latex
W_1 = F_{\text{train}},\quad W_2 = L_{\text{train}}^\top W_c^{-1},\quad b_1 = b_2 = 0 \qquad \text{(Eq. 7)}
```

```latex
\varphi(x) = \exp\big(-\beta(1 - x)\big),\quad x \in [0,1] \qquad \text{(Eq. 8)}
```

Cách đọc: Eq. 5–6 là CLIP-Adapter (một MLP 2 tầng rồi trộn residual với CLIP gốc). Eq. 7 nói: nếu gán tầng 1 bằng các key, tầng 2 bằng các value, bỏ bias, và dùng hàm kích hoạt ở Eq. 8, thì CLIP-Adapter cho ra đúng điểm cache của Tip-Adapter. Ký hiệu W\_c⁻¹ chỉ là cách viết gọn của paper để phép nhân với Wᶜᵀ ở cuối "triệt tiêu" đi; W\_c có kích thước N × C, không vuông nên không có nghịch đảo đúng nghĩa. Khi trích dẫn, ghi theo ý này chứ đừng chép công thức như một phép nghịch đảo thật.

### Cache đa phương thức \[Paper: §3.2, Fig. 3, Eq. 9\]

Paper còn nhìn nhánh chữ của CLIP như một cache nữa, cùng khuôn key–value với cache ảnh:

| Cache | Key | Value | Kích thước (key, value) |
| --- | --- | --- | --- |
| Ảnh | F\_vis = F\_train, vector các ảnh mẫu | L\_vis = L\_train, nhãn one-hot | NK × C, NK × N |
| Chữ | F\_tex = W, vector chữ của các lớp | L\_tex = ma trận đơn vị | N × C, N × N |

```latex
\text{logits} = \alpha\,\varphi\big(f\,F_{\text{vis}}^\top\big)\,L_{\text{vis}} + \big(f\,F_{\text{tex}}^\top\big)\,L_{\text{tex}} \qquad \text{(Eq. 9)}
```

Vì L\_tex là ma trận đơn vị (nhân vào không đổi gì), số hạng chữ chính là f · Wᵀ, tức điểm CLIP zero-shot ở mục 4. Đây là cách suy ra từ công thức; paper không viết thành câu như vậy, và code còn nhân thêm hệ số 100. Ý nghĩa: ảnh là cache học từ ví dụ của nhóm, chữ là cache có sẵn từ CLIP, và Tip-Adapter cộng cả hai. Fig. 3 trong paper là hình minh họa ý này.

Paper không đưa số liệu riêng cho cache chữ. Muốn thấy riêng nó, đặt α = 0 (ablation ở mục 7: 60,33%).

## 6. Thiết lập thực nghiệm: train, validation, test ở đâu \[Paper: §4.1\]

### 11 dataset

Paper dùng đúng bộ 11 dataset và cách chia của CoOp, để so sánh công bằng với các phương pháp trước. Repo có file chia sẵn (ví dụ `split_zhou_OxfordPets.json`).

| Dataset | Loại ảnh | Số lớp |
| --- | --- | --- |
| ImageNet | Vật thể đời thường | 1.000 |
| Caltech101 | Vật thể đời thường | 100 |
| OxfordPets | Giống chó, mèo | 37 |
| StanfordCars | Mẫu xe hơi | 196 |
| Flowers102 | Loài hoa | 102 |
| Food101 | Món ăn | 101 |
| FGVCAircraft | Mẫu máy bay | 100 |
| SUN397 | Khung cảnh | 397 |
| DTD | Vân bề mặt (texture) | 47 |
| EuroSAT | Ảnh vệ tinh | 10 |
| UCF101 | Khung hình hành động | 101 |

Nhóm "chi tiết" (thú cưng, xe, máy bay, hoa, món ăn) phân biệt các lớp rất giống nhau; nhóm "miền lạ" (vân bề mặt, vệ tinh) là nơi CLIP yếu.

### Cách dùng ba tập

| Tập | Lấy từ đâu | Dùng để |
| --- | --- | --- |
| Train (few-shot) | Chọn ngẫu nhiên K ảnh mỗi lớp từ tập train gốc (seed 1), K = 1, 2, 4, 8, 16 | Dựng cache; bản F dùng thêm để fine-tune |
| Validation | Toàn bộ tập val theo file chia của CoOp | Dò α, β |
| Test | Toàn bộ tập test | Báo kết quả cuối |

**Nhãn đúng lấy từ đâu.** Người làm dataset đã gắn nhãn từng ảnh từ trước. File chia ghi mỗi ảnh kèm số thứ tự và tên lớp, và DataLoader đọc nhãn cùng ảnh (biến `target` trong code). Cả ba tập đều có nhãn, nhưng dùng khác nhau:

- **Train:** nhãn dùng để dựng L\_train và, với bản F, để tính loss.
- **Val, test:** model đoán khi **không được nhìn nhãn**; đoán xong mới so với nhãn để chấm điểm. Giống thầy có đáp án nhưng học sinh làm bài không được xem.
- **Ảnh thật trong app:** không có nhãn, model đoán là dùng luôn. Vì vậy phải đo accuracy trên một tập test có nhãn trước. Khi làm dataset mới, nhãn của ảnh mẫu và ảnh test phải được kiểm kỹ.

**Paper có nhiều ảnh train hơn K nhưng cố tình chỉ lấy K ảnh mỗi lớp**, để giả lập tình huống ngoài đời chỉ có vài ảnh. Phần còn lại của tập train bỏ không dùng.

### Các thiết lập khác

- **Backbone mặc định:** CLIP ResNet-50. Phần ablation thử thêm RN101, ViT-B/32, ViT-B/16, RN50×16.
- **Prompt:** mỗi dataset một câu viết tay; riêng ImageNet lấy trung bình 7 câu.
- **Tiền xử lý ảnh mẫu:** cắt ngẫu nhiên (giữ 50–100% diện tích) về 224 × 224, lật ngang ngẫu nhiên, chuẩn hóa màu theo CLIP. Ảnh val/test dùng tiền xử lý chuẩn của CLIP.
- **Phần cứng đo hiệu năng:** 1 GPU RTX 3090, batch 32.

### Metric: top-1 accuracy

```latex
\text{Accuracy} = \frac{\text{số ảnh test đoán đúng lớp}}{\text{tổng số ảnh test}}
```

"Top-1" nghĩa là chỉ tính đúng khi lớp có điểm cao nhất trùng nhãn thật. Paper chỉ dùng metric này vì nó là chuẩn của CoOp và các dataset trên khá cân bằng giữa các lớp, nên một con số trung bình phản ánh được chất lượng. Nó **không** cho biết lớp nào hay bị nhầm; với Lab nên báo thêm macro-F1, top-3 accuracy và confusion matrix (xem mục 10).

## 7. Kết quả \[Paper: §4.2–4.5, §5, Phụ lục A–C\]

### Trên 11 dataset \[Paper: §4.3, Fig. 5; số lấy từ exp.log\]

&#91;embedded content: exp.log, repo Tip-Adapter commit d0e2d6f · 11 dataset, 16-shot, RN50 · sắp theo mức tăng của Tip-Adapter-F\]

Tip-Adapter-F vượt CLIP zero-shot ở cả 11 dataset. Mức tăng lớn nhất rơi vào miền CLIP yếu (ảnh vệ tinh, loài hoa, vân bề mặt) và nhỏ nhất ở miền CLIP đã giỏi (món ăn, thú cưng). Bản không train đã lấy được phần lớn mức tăng ở EuroSAT và Flowers102; ở các bộ phân biệt chi tiết như xe hơi, máy bay, bước fine-tune của bản F mới tạo khác biệt rõ. Ngoại lệ đáng chú ý: FGVCAircraft là nơi CLIP yếu nhất (17,10%) nhưng chỉ tăng 18,4 điểm — 16 ảnh mỗi lớp chưa đủ để phân biệt 100 mẫu máy bay trông gần như giống nhau, nên "CLIP càng yếu, cache càng giúp" chỉ đúng một phần.

### Theo số ảnh mẫu \[Paper: §4.2, Fig. 4, Table 2; số lấy từ exp.log\]

Trên ImageNet (theo `exp.log`), từ 1 đến 16 ảnh mỗi lớp: Tip-Adapter đi từ 60,70% lên 62,01%; Tip-Adapter-F từ 61,13% lên 65,51%. Ngay cả 1 ảnh/lớp cũng đã hơn zero-shot (60,32%). Riêng ở 1 ảnh/lớp, CLIP-Adapter (61,20%) nhỉnh hơn cả hai bản Tip; từ 2 ảnh trở lên, bản F dẫn đầu trên ImageNet.

### Chi phí (ImageNet 16-shot, 1 GPU RTX 3090) \[Paper: Table 1, §4.2\]

So với bảng ở mục 3: Tip-Adapter không tốn thời gian train; Tip-Adapter-F train 20 epoch trong **5 phút** (CLIP-Adapter 50 phút, CoOp 14 giờ 40 phút). Thời gian suy luận gần như bằng CLIP gốc (10,42–10,53 ms so với 10,22 ms), bộ nhớ GPU 2.227 MiB như CLIP gốc.

### Ablation: mỗi thành phần đóng góp bao nhiêu (ImageNet 16-shot) \[Paper: §4.4, Table 4, Fig. 6\]

- **α (mức tin vào cache):** α = 0 là CLIP thuần (60,33%); tốt nhất ở α = 1,0 (62,03%); α = 4,0 còn 59,14%, tức là tin cache quá mức còn tệ hơn không dùng. Cả hai nguồn đều cần.
- **β (độ khắt khe):** kết quả ít nhạy, dao động 61,40–62,03% khi β từ 1,5 đến 11,5; tốt nhất ở 5,5.
- **Kích thước cache:** dùng 1 ảnh/lớp trong cache đã được 61,45%; 16 ảnh/lớp được 62,03%.
- **Thêm dữ liệu nhưng giữ cache 16 ảnh/lớp:** từ 16 lên 128 ảnh/lớp, bản không train chỉ lên 63,15%, bản F lên 69,74% — cho thấy trần của cách không train.
- **Prompt:** dùng 1 câu thay vì trung bình nhiều câu làm giảm nhẹ accuracy, ảnh hưởng lên bản không train nhiều hơn bản F.

### Đổi backbone (ImageNet 16-shot) \[Paper: §4.1, Table 3\]

| Backbone | CLIP zero-shot | Tip-Adapter | Tip-Adapter-F |
| --- | --- | --- | --- |
| RN50 | 60,33% | 62,03% | 65,51% |
| RN101 | 62,53% | 64,78% | 68,56% |
| ViT-B/32 | 63,80% | 65,61% | 68,65% |
| ViT-B/16 | 68,73% | 70,75% | 73,69% |
| RN50×16 | 70,94% | 72,95% | 75,81% |

Backbone mạnh hơn thì mọi dòng đều tăng, và khoảng cách Tip-Adapter mang lại (khoảng 2 điểm không train, 5 điểm bản F) giữ gần như nguyên.

### Chuyển miền dữ liệu \[Paper: §4.5, Table 5\]

Thiết lập trên ImageNet 16-shot, rồi test thẳng trên hai biến thể khác phân phối: ImageNet-V2 (ảnh mới thu thập lại) và ImageNet-Sketch (ảnh vẽ phác thảo).

| Phương pháp | ImageNet | ImageNet-V2 | ImageNet-Sketch |
| --- | --- | --- | --- |
| CLIP zero-shot | 60,33% | 53,27% | 35,44% |
| Linear-probe CLIP | 56,13% | 45,61% | 19,13% |
| CoOp | 62,95% | 54,58% | 31,04% |
| CLIP-Adapter | 63,59% | 55,69% | 35,68% |
| Tip-Adapter | 62,03% | 54,60% | 35,90% |
| Tip-Adapter-F | 65,51% | 57,11% | 36,00% |

Ý nghĩa: các cách học nhiều tham số (linear-probe, CoOp) bị "học vẹt" theo ImageNet và tụt mạnh trên ảnh phác thảo. Tip-Adapter giữ được kiến thức chung của CLIP nên ít bị ảnh hưởng — điểm cần nhớ khi đem sang dataset mới của Lab.

### Trực quan hóa \[Paper: §5, Fig. 7\]

Paper vẽ t-SNE của các key F\_train với 10 lớp ImageNet (16-shot). t-SNE là kỹ thuật ép vector nhiều chiều xuống 2 chiều để vẽ, cố giữ các điểm gần nhau vẫn gần nhau. Hình có ba ô: Tip-Adapter chưa train, Tip-Adapter đang fine-tune, và Tip-Adapter-F cuối cùng.

- Trước khi train, các key đã tách lớp khá rõ, vì đặc trưng CLIP vốn tốt.
- Khi fine-tune, các key cùng lớp co lại gần nhau và các cụm tách nhau rõ hơn.
- Paper không nêu tên 10 lớp và không kèm con số, nên đây là minh họa, không phải bằng chứng đo được.

Gợi ý cho Lab: vẽ t-SNE trên dataset của nhóm để làm phần Explain (lớp nào các cụm chồng nhau thì đó là lớp hay bị nhầm).

### Phụ lục A: train thêm thành phần nào thì sao \[Paper: Phụ lục A, Table 6\]

Paper thử train các thành phần khác ngoài key, trên ImageNet 16-shot, 20 epoch. Learning rate của encoder đặt bằng 1/1000 của key và value.

| Train cái gì | Accuracy | Thời gian |
| --- | --- | --- |
| Không train gì (Tip-Adapter) | 62,03% | 0 |
| Chỉ key F\_train (Tip-Adapter-F) | 65,51% | 5 phút |
| Chỉ value L\_train | 60,90% | 5 phút |
| Key và value cùng lúc | Sụp (collapsed), paper không kèm số | n/a |
| Chỉ image encoder | 62,84% | 8 phút |
| Chỉ text encoder | 63,15% | 1 giờ 20 phút |
| Cả hai encoder | 51,22% | 1 giờ 27 phút |

Kết luận: key là thứ đáng train nhất (tăng 3,48 điểm trong 5 phút). Train value làm accuracy giảm, khớp với lý do ở mục 5: nhãn là sự thật, không nên để train sửa. Train encoder vừa chậm vừa kém hơn, và train cả hai encoder tụt còn 51,22%, tác giả quy cho quá khớp (overfit).

### Phụ lục B: mức tăng theo từng dataset \[Paper: Phụ lục B, Fig. 8\]

Fig. 8 cho thấy mức tăng của Tip-Adapter **không train** so với CLIP zero-shot trên 11 dataset (16-shot). Trong chữ, paper nêu hai số: EuroSAT tăng 33,02 điểm và Flowers102 tăng 23,87 điểm. Tác giả giải thích: miền càng khác dữ liệu CLIP đã học thì cache càng giúp nhiều. Hai số này khớp `exp.log` (EuroSAT 37,52% lên 70,54%; Flowers 66,02% lên 89,89%).

Lưu ý: biểu đồ ở đầu mục này vẽ mức tăng của Tip-Adapter-**F**, không phải của bản không train như Fig. 8. Các dataset còn lại chỉ có số trong biểu đồ của paper.

### Phụ lục C: so với mô hình train đầy đủ \[Paper: Phụ lục C, Table 7\]

Paper đặt Tip-Adapter cạnh các mô hình train hẳn trên toàn bộ ImageNet:

| Phương pháp | Accuracy | Tham số học (triệu) | Dữ liệu train | Thời gian train |
| --- | --- | --- | --- | --- |
| ResNet-50 | 74,2% | 25,6 | toàn bộ | hơn 1 ngày |
| ResNet-101 | 77,4% | 44,5 | toàn bộ | hơn 1 ngày |
| DeiT-T | 72,2% | 6,0 | toàn bộ | hơn 1 ngày |
| DeiT-S | 79,9% | 22,1 | toàn bộ | hơn 1 ngày |
| Tip-Adapter | 76,1% | 0 | 16 ảnh/lớp | 0 |
| Tip-Adapter-F | 79,4% | 6,2 | 16 ảnh/lớp | 6 phút |

Tip-Adapter không train hơn ResNet-50 1,9 điểm và hơn DeiT-T 3,9 điểm, chỉ với 16 ảnh mỗi lớp. Hai điểm cần biết khi trích:

- Bảng này dùng backbone **ViT-Large** cho Tip-Adapter, khác RN50 mặc định, nên không so được với 62,03% và 65,51% ở các mục trên.
- Tip-Adapter-F (79,4%) còn thấp hơn DeiT-S (79,9%), và paper không nhắc điều này.

Nhận xét của mình (không phải của paper): Tip-Adapter dựa trên CLIP đã pre-train với khoảng 400 triệu cặp ảnh–chữ, còn các mô hình kia chỉ học từ ImageNet, nên "16 ảnh so với toàn bộ dữ liệu" không phải so sánh cùng điều kiện hoàn toàn.

## 8. Đọc code: một lần chạy đi qua những đâu \[Không có trong paper: phân tích repo\]

Repo nhỏ, đọc hết trong một buổi. Lệnh chạy cho 10 dataset (trừ ImageNet):

```bash
python main.py --config configs/oxford_pets.yaml
```

### Các file

| File / thư mục | Vai trò |
| --- | --- |
| `main.py` | Luồng chính: Tip-Adapter rồi Tip-Adapter-F |
| `main_imagenet.py` | Bản riêng cho ImageNet |
| `utils.py` | Tạo W từ prompt, dựng cache, tính sẵn vector val/test, dò α β, tính accuracy |
| `configs/*.yaml` | Siêu tham số cho từng dataset |
| `datasets/*.py` | Đọc từng dataset, mẫu câu prompt, chọn K ảnh mỗi lớp |
| `clip/` | Bản sao code CLIP của OpenAI để nạp mô hình |
| `exp.log` | Kết quả tác giả đạt được, để đối chiếu khi tái lập |
| `DATASET.md` | Hướng dẫn tải 11 dataset |

### Luồng chạy của main.py

1. **Đọc config** (ví dụ `oxford_pets.yaml`): 16 shot, backbone RN50, α ban đầu 1,17, β ban đầu 1, lưới dò \[7, 3\] × \[200, 20\] bước, lr 0,001, 20 epoch, tăng cường 10 lượt.
2. **Nạp CLIP** bằng `clip.load(backbone)`, đặt seed 1 cho `random` và `torch`.
3. **Dựng dataset:** đọc file chia của CoOp; chỉ tập train bị cắt còn K ảnh mỗi lớp, val và test giữ nguyên.
4. **Tạo DataLoader:** val/test dùng tiền xử lý chuẩn của CLIP (batch 64); hai loader cho tập ảnh mẫu dùng tăng cường dữ liệu (batch 256).
5. **Tạo W** (`clip_classifier`): điền tên lớp vào mẫu câu, qua text encoder, chuẩn hóa.
6. **Dựng cache** (`build_cache_model`): chạy ảnh mẫu qua image encoder 10 lượt tăng cường, lấy trung bình, chuẩn hóa → key; nhãn one-hot → value. Lưu vào `caches/<dataset>/` để lần sau đặt `load_cache: True` là dùng lại.
7. **Tính sẵn vector val và test** (`pre_load_features`): chạy CLIP một lần, lưu lại. Mọi thứ phía sau chỉ còn là nhân ma trận nên rất nhanh.
8. **Tip-Adapter** (`run_tip_adapter`): in accuracy zero-shot và Tip-Adapter trên val với α, β ban đầu; dò lưới α, β trên val (`search_hp`); dùng α, β tốt nhất để in kết quả trên test.
9. **Tip-Adapter-F** (`run_tip_adapter_F`): tạo `nn.Linear` khởi tạo bằng key; mỗi epoch, ảnh mẫu qua CLIP (không lưu gradient), tính logits như công thức ở mục 4 với α, β cố định ban đầu, loss cross-entropy, cập nhật bằng AdamW. Sau mỗi epoch đánh giá trên test và giữ epoch tốt nhất; cuối cùng dò lại α, β trên val rồi in kết quả test.

**Đầu vào / đầu ra:** đầu vào là thư mục ảnh + file chia; đầu ra là các dòng accuracy in ra màn hình và file `.pt` của cache. Không có script suy luận cho một ảnh lẻ — phần này nhóm phải tự viết khi làm app.

**Thêm dataset mới (ví dụ Grocery Store):** viết `datasets/grocery.py` theo mẫu `oxford_pets.py` (đọc danh sách ảnh, mẫu câu kiểu `a photo of {}, a type of grocery item.`), đăng ký trong `dataset_list` của `datasets/__init__.py`, tạo `configs/grocery.yaml`.

**Lưu ý khi đọc code:** bước 9 chọn epoch theo accuracy trên **tập test** (`main.py` dòng 111–127) — xem mục 9.

## 9. Hạn chế và điểm phản biện \[Paper: §6 cho phần tác giả tự nêu; phần phản biện là của nhóm\]

### Hạn chế tác giả tự nêu

- **Bản không train có trần:** càng nhiều ảnh mẫu, nó càng tụt lại so với phương pháp có train (mục 5).
- **Bản F vẫn cần train**, dù chỉ 20 epoch; paper gọi đây là chi phí nhỏ và để ngỏ hướng tìm phương pháp không train tốt hơn.

### Điểm phản biện nhóm có thể nêu (đã kiểm trong code)

| Điểm | Bằng chứng | Hệ quả | Cách xử lý trong Lab |
| --- | --- | --- | --- |
| Chọn epoch tốt nhất bằng tập test | [main.py dòng 111–127](https://github.com/gaopengcuhk/Tip-Adapter/blob/d0e2d6f8c5feb8b6ce937b757810761f7155d4d5/main.py#L111-L127) | Số của Tip-Adapter-F có thể hơi lạc quan | Đổi sang chọn trên validation, chạy lại, so hai con số |
| Dò α, β trên **toàn bộ** tập validation | `datasets/oxford_pets.py`: chỉ tập train bị cắt còn K ảnh, val giữ nguyên | Dùng nhiều ảnh có nhãn hơn K ảnh/lớp, nên chưa thật sự "few-shot" | Thử dò α, β trên val chỉ có K ảnh/lớp, hoặc cố định α, β |
| Một seed cố định | `main.py` đặt seed 1; `exp.log` chỉ ghi một con số mỗi thiết lập | Không biết kết quả dao động bao nhiêu khi đổi bộ ảnh mẫu | Chạy 3–5 seed, báo trung bình ± độ lệch chuẩn |
| Luôn trả về một lớp có sẵn (closed-set) | Logits chỉ có N lớp | Gặp hàng lạ vẫn đoán bừa một lớp | Thêm ngưỡng điểm để từ chối, đánh giá trên ảnh ngoài danh mục |
| Bản F train trên chính các ảnh đã nằm trong cache | main.py: train\_loader\_F và train\_loader\_cache cùng đọc dataset.train\_x | Ảnh train tự khớp với key của mình, Acc lúc train gần 100%, tín hiệu học yếu hơn | Thử leave-one-out (bỏ key của chính ảnh đang train), so với cách gốc cùng seed |

### Giới hạn bản chất của phương pháp

- **Phụ thuộc chất lượng đặc trưng CLIP:** lớp nào CLIP không phân biệt được trong không gian vector thì cache cũng khó cứu (FGVCAircraft chỉ đạt 35,55%).
- **Cache lớn dần theo N × K:** 1.000 lớp × 16 ảnh = 16.000 key vẫn nhẹ, nhưng danh mục hàng chục nghìn sản phẩm sẽ cần tìm láng giềng gần đúng (approximate nearest neighbor).
- **Một vật chính mỗi ảnh:** không định vị vật thể; ảnh có nhiều sản phẩm phải cắt trước.
- **Prompt viết tay cho từng dataset:** ảnh hưởng lên kết quả, nhất là bản không train.
- **Repo không có file license:** dùng cho đồ án thì được; làm sản phẩm thật nên tự viết lại phần adapter (công thức rất ngắn) trên CLIP (license MIT).

## 10. Ứng dụng cho Lab 03: gợi ý mã hàng cho hàng không mã vạch \[Không có trong paper\]

Nhóm theo Option 1 với một app: **chụp món hàng không có mã vạch (rau củ, trái cây, hàng cân ký) → gợi ý 3 mã hàng khả năng nhất → chạm để chọn**, và thêm món mới chỉ bằng vài ảnh, không train lại. Research ngày 16/11/2026 cho thấy bài toán có thật và đã được thương mại hóa ở nước ngoài, nhưng chưa tìm thấy nguồn nào cho thấy nó đã được dùng ở Việt Nam.

### Khi nào Tip-Adapter hợp

Hợp khi **mỗi lớp có ít ảnh, danh sách lớp hay thay đổi, và máy yếu**:

- Nhận diện sản phẩm ở cửa hàng nhỏ: thêm mặt hàng mới chỉ cần chụp 8–16 ảnh và nạp vào cache, không phải train lại.
- Phân loại sâu bệnh, cây trồng, linh kiện… khi khó gom nhiều ảnh có nhãn.
- Phân loại ảnh theo danh mục tự đặt của người dùng.

Không hợp khi đã có hàng nghìn ảnh mỗi lớp (fine-tune cả mô hình sẽ tốt hơn), khi ảnh có nhiều vật cần định vị, hoặc khi phải nhận ra "không thuộc lớp nào".

### Vì sao chỉ làm hàng không mã vạch

Với hàng đóng gói, quét mã vạch nhanh, rẻ và gần như không sai, nên nhận diện bằng ảnh không có lý do để thay. Ảnh chỉ có ích ở chỗ **không có mã để quét**: hàng bán theo cân, rau củ tươi, bánh, hoặc mã bị che, bị hỏng ([TechCrunch về Tiliter](https://techcrunch.com/2020/10/20/tiliter-bags-7-5m-for-its-plug-and-play-cashierless-checkout-tech)). Ở đó, cách đang làm là tìm tay: nhân viên nhớ hoặc tra bảng mã, khách lướt danh sách chọn (picklist) dài.

### Bằng chứng thị trường

| Bằng chứng | Con số / chi tiết | Nguồn |
| --- | --- | --- |
| Thời gian chọn một món hàng lẻ trên picklist | 10–15 giây/món (khảo sát của nhà cung cấp) | [Diebold Nixdorf, 2024](https://dieboldnixdorf.com.br/wp-content/uploads/2024/06/Vynamic-Smart-Vision-Fresh-Produce-Recognition-Product-Card.pdf) |
| Thời gian chọn khi có camera gợi ý | Khoảng 3 giây/món | [ESM Magazine](https://esmmagazine.com/fresh-produce/reducing-the-need-for-picklists-with-computer-vision-the-more-convenient-way-to-buy-loose-items-263743) |
| Gợi ý bằng camera ở quầy tự thanh toán | Thanh toán một món rau củ nhanh hơn tới 44% (NCR Voyix Picklist Assist) | [NCR Voyix, 14/10/2025](https://www.ncrvoyix.com/resources/blog/how-visual-ai-at-checkout-quietly-protects-margins-and-speeds-up-lanes) |
| Thất thoát do chọn sai mã | Khoảng 2% giao dịch dùng menu PLU gây thất thoát (báo cáo ECR 2026, đọc qua nguồn thứ cấp); 52% thất thoát ở quầy tự thanh toán là do khách nhầm vô ý | [Beancount, 18/09/2026](https://beancount.io/blog/2026/09/18/self-checkout-shrinkage-2026-ecr-report-loss-prevention-bookkeeping-guide); [NCR](https://www.ncr.com/resources/blog/how-to-reduce-shrink-at-self-checkout-with-visual-ai) |
| Sản phẩm thương mại đang chạy | Tiliter nhận diện rau củ cho Netto Marken-Discount, tự công bố trên 1.000 cửa hàng | [Tiliter](https://www.tiliter.com/blog/tiliter-tech-retailers) |
| "Thêm món mới nhanh" là nhu cầu thật | Mashgin xây tính năng Instant Item Training (thêm món trong vài phút); yêu cầu chụp từ 20 tư thế, khuyến nghị 20–50 | [Edge AI and Vision](https://www.edge-ai-vision.com/2022/08/instant-item-training-practical-ai-for-the-retail-industry-a-presentation-from-mashgin/); [Mashgin Help](https://help.mashgin.com/3366017eaeb481bba67cf58924a27c2b); [The Spoon](https://thespoon.tech/tag/mashgin) |
| Train lại tạo "khoảng mù" | Khi đang fine-tune để thêm sản phẩm, model chưa nhận ra hàng mới; phân loại theo láng giềng gần nhất không cần train thêm | [RetailKLIP, VISAPP 2024](https://arxiv.org/html/2312.10282v2) |
| Quy trình quầy cân ở Việt Nam | Nhân viên quầy cân cần thuộc hết mã sản phẩm hoặc có bảng tra cứu | [Nhanh.vn POS](https://pos.manual.nhanh.vn/pos/san-pham/khainiem-sp/loai-san-pham/san-pham-can-do) |
| Quy mô thị trường Việt Nam | Kênh truyền thống khoảng 68%, hiện đại 16% (VOV 2026) so với hiện đại khoảng 19% (SHS Research): số liệu chưa thống nhất giữa các nguồn. Hơn 1,4 triệu cửa hàng tạp hóa | [VOV](https://vov.vn/kinh-te/thi-truong-bien-dong-doanh-nghiep-viet-danh-gia-lai-vai-tro-cua-kenh-phan-phoi-post1340317.vov); [Thuế Hải quan, 25/07/2026](https://thuehaiquan.tapchikinhtetaichinh.vn/thi-truong-ban-le-viet-tiep-tuc-phuc-hoi-130600.html); [Báo Đầu tư](https://baodautu.vn/tap-hoa-gia-dinh-doanh-thu-lon-co-song-khoe-d726767.html) |
| Quầy tự thanh toán ở Việt Nam mới bắt đầu | LOTTE MART thử từ 2023, mở rộng Nam Sài Gòn đầu 2026; Co.opmart Pro (11/2026) có quầy tự thanh toán | [VnEconomy](https://vneconomy.vn/lotte-mart-ung-dung-tri-tue-nhan-tao-trong-van-hanh-va-kinh-doanh.htm); [Vietnam News, 06/11/2026](https://vietnamnews.vn/economy/1803762/saigon-co-op-opens-co-opmart-pro-in-hanoi.html) |

Phần lớn con số nước ngoài là của nhà cung cấp giải pháp, nên trong report ghi "theo nhà cung cấp". Chưa tìm thấy dữ liệu Việt Nam về thời gian chờ ở quầy cân hay tỉ lệ chọn sai mã.

### Người dùng và luồng app

**Người dùng chính:** nhân viên quầy cân hoặc thu ngân ở siêu thị mini, cửa hàng trái cây và thực phẩm sạch. **Người dùng phụ:** quản lý cửa hàng, người thêm món mới vào danh mục.

1. Đặt món hàng trước camera (điện thoại hoặc webcam) và chụp.
2. App hiện 3 mã hàng khả năng nhất, kèm ảnh mẫu của từng mã.
3. Nhân viên chạm chọn; nếu điểm cao nhất dưới ngưỡng, app báo "không chắc" và mở danh mục để tìm tay.
4. App xuất mã hàng (giả lập in tem hoặc gửi sang phần mềm bán hàng).

**Chế độ thêm món mới:** quản lý chụp 4–16 ảnh món mới, đặt tên; app thêm key vào cache và món dùng được ngay, không train. Đây là luồng chính cần demo trong video, vì nó là điểm khác biệt rõ nhất so với một giao diện chỉ bọc model.

### Khác biệt so với giải pháp đang có

| Giải pháp đang có | Hạn chế | App của nhóm hơn ở đâu | Đo bằng gì |
| --- | --- | --- | --- |
| Nhớ mã hoặc tra bảng mã (quầy cân Việt Nam), picklist | Chậm, nhân viên mới dễ sai, hàng giống nhau dễ nhầm | Chỉ còn chọn trong 3 gợi ý | Thời gian chọn đúng món và tỉ lệ chọn sai (thử nghiệm có người) |
| Bộ phân loại train thông thường (fine-tune ResNet, linear probe) | Thêm món phải train lại, có khoảng mù; cần nhiều ảnh | Thêm món tức thì, ít ảnh | Thời gian thêm một món; accuracy theo số ảnh mỗi món |
| Sản phẩm thương mại (Tiliter, NCR Voyix, Diebold Nixdorf, Mashgin) | Phần cứng chuyên dụng, nhắm chuỗi lớn; chưa thấy ở Việt Nam | Chạy trên điện thoại hoặc webcam, CPU | Không so accuracy (khác phần cứng, dữ liệu); chỉ dùng để chứng minh bài toán có thật |

**Tách rõ phần dùng lại và phần tự làm** (đề yêu cầu): CLIP là của OpenAI; công thức và code cache là của Tip-Adapter. Phần nhóm tự làm: dataset rau củ Việt Nam, sửa protocol đánh giá, script suy luận ảnh lẻ, app, chế độ thêm món, ngưỡng từ chối và toàn bộ phần đánh giá.

### Dataset

- **Dataset công khai:** [Grocery Store Dataset](https://github.com/marcusklasson/GroceryStoreDataset), chỉ dùng phần trái cây và rau củ (hàng không mã vạch). Kiểm lại số lớp và cách chia sau khi tải.
- **Không dùng bộ ảnh tự chụp** (nhóm chốt ngày 29/11, xem `docs/quyet_dinh.md`). Demo thêm món mới bằng cách chụp trực tiếp vài món rau củ Việt Nam trong video.
- **Chống rò rỉ:** cache chỉ dựng từ ảnh train; alpha, beta, epoch chọn trên val; ảnh val không trùng ảnh cache.
- **Nộp bài:** dùng link gốc của Grocery Store; link chết bị trừ 50% tổng điểm, nên mở thử trước khi nộp.

### Đánh giá và bằng chứng

| Tiêu chí | Cách đo | So với |
| --- | --- | --- |
| Top-1, top-3 accuracy, macro-F1, confusion matrix | Trên tập test riêng, 3–5 seed, báo trung bình ± độ lệch chuẩn | CLIP zero-shot, Tip-Adapter, Tip-Adapter-F, linear probe hoặc fine-tune ResNet |
| Accuracy theo số ảnh mỗi món | K = 1, 2, 4, 8, 16 | Các phương pháp trên, cùng split |
| Thời gian thêm một món mới | Đo thật từ lúc có ảnh đến lúc món nhận diện được | Fine-tune lại bộ phân loại thông thường |
| Thời gian chọn đúng món, tỉ lệ chọn sai | Thử nghiệm có người: mỗi người chọn một loạt món bằng tìm tay và bằng gợi ý top-3 | Tìm tay trong danh mục (mốc tham khảo 10–15 giây của Diebold Nixdorf, không tương đương) |
| Độ trễ suy luận | ms mỗi ảnh trên CPU và GPU | CLIP zero-shot |
| Ảnh ngoài danh mục | Tỉ lệ báo "không chắc" đúng khi dùng ngưỡng | Không có ngưỡng (closed-set) |

Khi so kết quả giữa các dataset hoặc protocol khác nhau, ghi rõ là không tương đương trực tiếp (đề yêu cầu).

### Ánh xạ sang yêu cầu của đề

| Phần của đề | Làm gì với Tip-Adapter |
| --- | --- |
| 3.1 Chọn paper | ECCV 2022, hạng A\*; có code và pretrained (CLIP) |
| 3.2 Phân tích paper | Mục 1–7 của tài liệu này: bài toán, related work, công thức, metric, dataset, kết quả |
| 3.3 Tái lập | Chạy OxfordPets 16-shot, so với `exp.log`: 85,83% / 88,14% / 89,70% |
| 3.3 Dataset mới | Grocery Store (phần rau củ quả); viết loader theo mục 8 |
| Sơ đồ A1 → B1 → C1 (bảng của thầy) | CLIP pretrained trên khoảng 400 triệu cặp ảnh–câu (A1) → dựng cache hoặc fine-tune trên K ảnh mỗi lớp của dataset mới (B1) → test trên tập test riêng (C1) |
| Comparison | CLIP zero-shot, Tip-Adapter, Tip-Adapter-F, linear probe, một bộ phân loại train thông thường, cùng tập test; mỗi kết quả kèm giải thích |
| Ablation Study (mục riêng trong report, theo bảng của thầy) | Số ảnh mẫu 1/2/4/8/16; α, β; RN50 so với ViT-B/16; cách dùng tăng cường dữ liệu cho cache (không dùng / trung bình 10 biến thể / giữ 10 biến thể thành 10 key); đổi mẫu câu prompt |
| 3.4 Option 1 | Luồng app, bảng khác biệt và bảng đánh giá ở trên |
| Phân tích phản biện | Sửa chọn epoch sang validation; chạy nhiều seed; thử leave-one-out khi train bản F (mục 9) |

**Paper xây trên CLIP có hợp lệ với đề không?** Có. Đề ghi rõ "Reusing public code or pretrained weights is permitted with proper citations" (mục 3.3). Paper của nhóm là Tip-Adapter; CLIP là model nền (A1 trong sơ đồ của thầy) và chỉ cần trích dẫn. Ba điểm cần làm rõ trong report:

1. Ranh giới: phần nào của OpenAI (CLIP), phần nào của Tip-Adapter, phần nào nhóm tự làm (đề yêu cầu "a group's own contributions must be clearly identifiable").
2. Dùng Tip-Adapter-F cho bước B1, vì bản thường không có bước fine-tune.
3. Tip-Adapter không phát hành checkpoint riêng cho từng dataset; "pretrained" ở đây là CLIP. Nếu thầy hiểu "pretrained" là paper phải tự phát hành checkpoint thì nên hỏi lại cho chắc.

### Khi nào app có thể thất bại (cho phần Discussion)

- Ánh sáng khác xa lúc chụp ảnh mẫu; hàng đựng trong túi nilon.
- Nhiều món trên cân cùng lúc: model chỉ xử lý một vật chính mỗi ảnh.
- Các loại trông gần như giống nhau (hai giống táo, hai loại rau cùng họ): top-1 dễ sai, top-3 vẫn có thể đúng.
- Món chưa có trong danh mục: không có ngưỡng thì model vẫn đoán bừa một lớp.
- Gian lận cố ý (chọn mã rẻ hơn gợi ý): app chỉ có thể cảnh báo, không chặn được.

Về phần cứng: CLIP RN50 nhẹ, chạy tốt trên cả RTX 5060 8 GB lẫn RTX 3060 12 GB; suy luận từng ảnh chạy được cả trên CPU.

## 11. Từ điển thuật ngữ \[Không có trong paper\]

Giải thích bằng lời thường, chia theo chủ đề. Cột cuối là ví dụ hoặc chỗ thuật ngữ xuất hiện trong tài liệu.

### Bài toán và dữ liệu

| Thuật ngữ | Hiểu đơn giản | Ví dụ / gặp ở đâu |
| --- | --- | --- |
| Lớp (class) | Một *loại* mà model phải phân biệt, tức một đáp án có thể chọn. | OxfordPets có 37 lớp = 37 giống chó mèo |
| Nhãn (label) | Đáp án đúng gắn với một ảnh. | Ảnh này có nhãn "Corgi" |
| Zero-shot | Không có ảnh mẫu nào. Model đoán chỉ dựa vào tên lớp viết bằng chữ. | CLIP zero-shot đạt 60,33% trên ImageNet |
| One-shot | Mỗi lớp chỉ có 1 ảnh mẫu có nhãn. | Cột "1" trong exp.log |
| Few-shot | Mỗi lớp chỉ có vài ảnh mẫu, thường 2 đến 16. | Paper thử 1, 2, 4, 8, 16 ảnh mỗi lớp |
| N-way K-shot | Đề bài có N lớp, mỗi lớp K ảnh mẫu. N do bài toán quyết định; K là số ảnh mình có hoặc chọn dùng. | Pets 16-shot = 37-way 16-shot = 592 ảnh mẫu |
| Support set (tập ảnh mẫu) | N × K ảnh mẫu có nhãn mà model được xem trước. Paper gọi là few-shot training set. | Dùng để dựng cache |
| Tập train | Dữ liệu để model học (hoặc, với Tip-Adapter, để dựng sổ tay). | K ảnh mỗi lớp, chọn ngẫu nhiên |
| Tập validation (val) | Dữ liệu để *chọn cấu hình*, như đề thi thử. Không dùng để báo kết quả cuối. | Dò α, β trên val |
| Tập test | Dữ liệu để *chấm điểm cuối cùng*, như đề thi thật. Không được dùng để chọn bất cứ thứ gì. | Mọi con số trong mục 7 |
| Dataset | Bộ ảnh kèm nhãn, thường có sẵn cách chia train / val / test. | 11 dataset ở mục 6 |
| Split (file chia) | File ghi ảnh nào thuộc train, val, test. Các paper dùng chung file để so sánh công bằng. | split\_zhou\_OxfordPets.json |
| Miền (domain) | "Kiểu" dữ liệu: ảnh chụp đời thường, ảnh vệ tinh, ảnh vẽ phác thảo… | CLIP yếu ở miền ảnh vệ tinh (EuroSAT) |
| Miền lạ | Kiểu ảnh mà CLIP ít gặp lúc được train. | Ảnh vệ tinh, ảnh vân bề mặt |
| Distribution shift (chuyển miền) | Dữ liệu lúc dùng thật khác kiểu dữ liệu lúc học. | Học trên ImageNet, test trên ImageNet-Sketch (ảnh vẽ) |
| Fine-grained (phân loại chi tiết) | Các lớp trông rất giống nhau, phải nhìn chi tiết nhỏ mới phân biệt được. | Mẫu máy bay, mẫu xe, giống chó |
| Tăng cường dữ liệu (data augmentation) | Tạo thêm biến thể từ ảnh có sẵn bằng cách cắt, lật, đổi màu…, để model không chỉ nhớ một kiểu ảnh. | Mỗi ảnh mẫu được cắt và lật ngẫu nhiên 10 lần |
| Seed | Con số khởi đầu cho bộ sinh số ngẫu nhiên. Cùng seed thì lần chạy nào cũng chọn ra cùng các ảnh mẫu. | Paper dùng seed 1; nên chạy thêm vài seed |
| Closed-set | Model chỉ trả lời trong danh sách lớp có sẵn, không biết nói "cái này không thuộc lớp nào". | Gặp sản phẩm lạ vẫn đoán bừa một lớp |

### Mô hình

| Thuật ngữ | Hiểu đơn giản | Ví dụ / gặp ở đâu |
| --- | --- | --- |
| Model (mô hình) | Một hàm rất lớn biến đầu vào (ảnh) thành đầu ra (điểm từng lớp). Bên trong có hàng triệu con số điều chỉnh được. | CLIP, ResNet |
| Tham số / trọng số (parameter, weight) | Các con số bên trong model. "Train" chính là chỉnh các con số này. | ResNet-50 bản gốc có khoảng 25 triệu tham số |
| Tầng (layer) | Một bước xử lý trong model; dữ liệu đi qua lần lượt từng tầng. *Khác với "lớp" (class).* | ResNet-50 có 50 tầng |
| CNN (mạng nơ-ron tích chập) | Dùng các bộ lọc nhỏ trượt khắp ảnh. Tầng đầu bắt cạnh và màu, tầng giữa bắt vân và bộ phận, tầng sâu nhận ra cả vật thể. | RN50, RN101 là CNN |
| ResNet (RN50, RN101, RN50×16) | Họ CNN nổi tiếng, có "đường tắt" giúp mạng rất sâu vẫn train được. Số sau RN là số tầng; ×16 là bản phóng to, mạnh hơn nhưng nặng hơn. | Backbone mặc định là RN50 |
| Transformer | Kiến trúc khác CNN: mọi phần của đầu vào "nhìn" lẫn nhau qua cơ chế attention. Ban đầu làm cho chữ, sau dùng cả cho ảnh. | Text encoder của CLIP |
| ViT (ViT-B/32, ViT-B/16) | Transformer cho ảnh: cắt ảnh thành các ô vuông rồi xử lý như một chuỗi từ. /16 là ô 16 × 16 pixel: nhiều ô hơn /32 nên chi tiết hơn nhưng chậm hơn. | Mạnh hơn RN50 trong bảng backbone ở mục 7 |
| Backbone | Phần "xương sống" lo việc biến ảnh thành vector. Đổi backbone là đổi bộ máy nhìn. | RN50, ViT-B/16… |
| Encoder (bộ mã hóa) | Phần biến dữ liệu (ảnh hoặc câu) thành vector. | Image encoder và text encoder của CLIP |
| CLIP | Model của OpenAI (2021), học từ khoảng 400 triệu cặp ảnh và chú thích trên Internet. Đặt ảnh và chữ vào cùng một "bản đồ" nên so trực tiếp được. | Nền móng của Tip-Adapter |
| Contrastive learning (học tương phản) | Cách train kéo cặp đúng (ảnh mèo và câu "con mèo") lại gần nhau, đẩy cặp sai ra xa. | Cách CLIP được train |
| Pretrained (huấn luyện sẵn) | Model đã được người khác train trên dữ liệu lớn; mình tải về dùng tiếp. | CLIP pretrained = A1 trong sơ đồ của thầy |
| Checkpoint | File lưu các tham số của model tại một thời điểm, để nạp lại dùng mà không phải train lại. | File CLIP RN50 tải về khi chạy code |
| Đóng băng (frozen) | Giữ nguyên tham số, không cho việc train thay đổi. | Cả hai encoder của CLIP |
| MLP | Mạng đơn giản nhất: vài tầng tuyến tính xếp chồng, xen giữa là hàm kích hoạt. | CLIP-Adapter thêm một MLP 2 tầng |
| Tầng tuyến tính (linear layer, nn.Linear) | Tầng chỉ nhân đầu vào với một bảng trọng số, rồi cộng bias nếu có. | Bản F đặt các key vào nn.Linear |
| Bias | Số cộng thêm ở tầng tuyến tính, giống hệ số b trong y = ax + b. | nn.Linear của bản F không có bias |
| Hàm kích hoạt (activation) | Hàm "bẻ cong" đặt giữa các tầng để mạng học được quan hệ phức tạp. ReLU: số dương giữ nguyên, số âm thành 0. | Tip-Adapter dùng hàm mũ thay cho ReLU |
| Nút thắt cổ chai (bottleneck) | Tầng ở giữa có ít số hơn đầu vào, buộc model nén thông tin lại. | Tầng giữa của CLIP-Adapter |
| Adapter | Mô-đun nhỏ gắn thêm vào model lớn đã đóng băng; chỉ phần nhỏ này được thêm hoặc học. | CLIP-Adapter, Tip-Adapter |
| Residual (cộng dư) | Giữ kết quả gốc, chỉ cộng thêm phần hiệu chỉnh: kết quả = gốc + α × hiệu chỉnh. | Điểm cuối = điểm CLIP + α × điểm cache |
| Token | Mảnh nhỏ của câu mà text encoder xử lý: từ phổ biến là 1 token, từ hiếm có thể bị cắt thành vài token. Mỗi token được đổi thành một vector trước khi vào Transformer. | "a photo of a corgi" → vài token + token đầu/cuối câu; CoOp thay vector của các token "a photo of a" |
| Self-attention | Cơ chế cốt lõi của Transformer: mỗi token nhìn mọi token khác, tự quyết định token nào quan trọng, rồi pha thông tin từ chúng vào vector của mình để hiểu ngữ cảnh. | "bank" hiểu là ngân hàng hay bờ sông tùy các từ xung quanh |

### Vector và cách so sánh

| Thuật ngữ | Hiểu đơn giản | Ví dụ / gặp ở đâu |
| --- | --- | --- |
| Vector | Một dãy số. Ảnh hay câu đều được đổi thành dãy số để máy so sánh. | Vector ảnh của RN50 có 1024 số |
| Embedding / vector đặc trưng (feature) | Vector tóm tắt nội dung một ảnh hoặc một câu. Hai thứ giống nhau thì vector gần nhau, giống như tọa độ trên bản đồ. | f (ảnh test), F\_train (ảnh mẫu) |
| Số chiều (dimension) | Số lượng con số trong một vector. | C = 1024 với RN50 |
| Không gian chung | Ảnh và câu được đặt lên cùng một "bản đồ", nên đo được ảnh nào gần câu nào. | Ảnh con mèo nằm gần câu "a photo of a cat" |
| Ma trận | Bảng số nhiều hàng nhiều cột. Xếp nhiều vector chồng lên nhau sẽ được một ma trận. | W: N hàng, mỗi hàng là vector chữ của một lớp |
| Tích vô hướng (dot product, dấu ·) | Nhân từng cặp số tương ứng của hai vector rồi cộng lại, ra một con số. | f · Wᵀ |
| Chuyển vị (ký hiệu ᵀ) | Lật ma trận: hàng thành cột. Chỉ để phép nhân khớp kích thước, không có ý nghĩa gì thêm. | F\_trainᵀ |
| L2-normalize (chuẩn hóa độ dài) | Co giãn vector cho độ dài bằng 1. Sau đó chỉ còn so "hướng" của vector, không bị ảnh hưởng bởi độ lớn. | Mọi vector trong CLIP |
| Cosine similarity | Độ giống của hai vector theo hướng: 1 là giống hệt, 0 là không liên quan, −1 là ngược nhau. Khi vector đã chuẩn hóa thì nó bằng đúng tích vô hướng. | Bước 2 của mục 4 |
| Prompt | Câu chữ đưa vào text encoder. | "a photo of a corgi" |
| Prompt template (mẫu câu) | Mẫu câu có chỗ trống để điền tên lớp. | "a photo of a {}, a type of pet." |
| Logits | Điểm thô của từng lớp; lớp điểm cao nhất là đáp án. Chưa phải xác suất, có thể lớn hơn 1. | Logits của CLIP, cache logits |
| Hệ số nhiệt độ (temperature) | Số nhân vào để điểm các lớp cách xa nhau hơn. Không làm đổi lớp nào đứng đầu. | Số 100 trong công thức ở mục 2 |
| One-hot | Cách viết nhãn thành vector toàn số 0, chỉ có số 1 ở vị trí lớp đúng. | 3 lớp, ảnh thuộc lớp thứ hai → \[0, 1, 0\] |
| k-NN (láng giềng gần nhất) | Đoán ảnh mới theo các ảnh mẫu giống nó nhất: "trông giống mấy ảnh Corgi trong sổ nên chắc là Corgi". | Phần cache của Tip-Adapter là một kiểu k-NN |
| Approximate nearest neighbor | Cách tìm ảnh giống nhất thật nhanh trong kho rất lớn, chấp nhận đôi khi không ra đúng ảnh giống nhất. | Khi danh mục lên hàng chục nghìn sản phẩm (mục 9) |

### Train mô hình

| Thuật ngữ | Hiểu đơn giản | Ví dụ / gặp ở đâu |
| --- | --- | --- |
| Train (huấn luyện) | Cho model xem dữ liệu có nhãn, đo xem nó sai bao nhiêu, rồi chỉnh tham số cho bớt sai. Lặp lại rất nhiều lần. | CoOp train 200 epoch |
| Training-free (không train) | Không chỉnh tham số nào; chỉ tính toán một lần rồi dùng luôn. | Tip-Adapter bản thường |
| Fine-tune (tinh chỉnh) | Train tiếp một model pretrained (toàn bộ hoặc một phần) trên dữ liệu mới. | Tip-Adapter-F chỉ fine-tune các key |
| Khởi tạo (initialization) | Giá trị ban đầu của tham số trước khi train. Khởi tạo ngẫu nhiên phải train lâu; khởi tạo tốt thì train nhanh. | CLIP-Adapter: ngẫu nhiên. Tip-Adapter-F: bằng chính ảnh mẫu |
| Linear probe | Giữ nguyên backbone, chỉ train một tầng tuyến tính mới ở cuối. | Baseline 56,13% ở mục 3 |
| Hồi quy logistic | Một bộ phân loại tuyến tính đơn giản, là cách linear probe thường dùng. | Linear-probe CLIP |
| Loss (hàm mất mát) | Con số đo model đang sai bao nhiêu. Train là làm con số này nhỏ lại. |  |
| Cross-entropy | Loại loss phổ biến cho phân loại: phạt nặng khi model tự tin vào đáp án sai. | Loss của bản F |
| Gradient | Cho biết mỗi tham số nên chỉnh lên hay xuống, bao nhiêu, để loss giảm. |  |
| Lan gradient (backpropagation) | Tính gradient ngược từ đầu ra về các tầng trước. Càng lan qua nhiều tầng càng tốn bộ nhớ và thời gian. | CoOp lan qua cả text encoder nên tốn 7.193 MiB |
| Optimizer (AdamW) | Thuật toán quyết định cách chỉnh tham số dựa trên gradient. AdamW là loại rất phổ biến. | Bản F dùng AdamW |
| Learning rate (tốc độ học) | Mỗi lần chỉnh thì bước đi dài bao nhiêu. Lớn quá dễ nhảy lung tung, nhỏ quá thì học chậm. | 0,001 |
| Lịch giảm cosine | Learning rate giảm dần theo dạng đường cong trong suốt quá trình train: đầu bước dài, cuối bước ngắn để tinh chỉnh. | Bản F |
| Epoch | Một lượt model xem hết toàn bộ dữ liệu train. | Bản F: 20 epoch; CoOp: 200 epoch |
| Batch / batch size | Số ảnh đưa vào cùng một lúc. Batch to thì chạy nhanh hơn nhưng tốn bộ nhớ GPU hơn. | 256 khi train, 64 khi đánh giá |
| Siêu tham số (hyperparameter) | Thông số mình tự đặt, model không tự học ra. | α, β, learning rate, số epoch |
| Dò lưới (grid search) | Thử lần lượt mọi tổ hợp siêu tham số trong một bảng giá trị, giữ tổ hợp tốt nhất trên val. | 200 giá trị β × 20 giá trị α = 4.000 tổ hợp |
| Overfit (học vẹt) | Model nhớ thuộc dữ liệu train nhưng làm kém trên dữ liệu mới. Dễ xảy ra khi ít dữ liệu mà nhiều tham số. | Linear probe còn kém hơn zero-shot |
| Softmax | Đổi N điểm thô (logits) thành N xác suất cộng lại bằng 100%, giữ nguyên thứ tự các lớp. Chỉ cần khi train để tính loss; lúc đoán thì nhìn điểm cao nhất là đủ. | \[2 ; 1 ; 0\] → \[66,5% ; 24,5% ; 9%\] (mục 5) |
| Leave-one-out | Khi xử lý một mẫu thì tạm bỏ chính mẫu đó ra, để nó không tự khớp với mình. | Ý tưởng thử cho bản F (mục 5 và 9) |

### Riêng Tip-Adapter

| Thuật ngữ | Hiểu đơn giản | Ví dụ / gặp ở đâu |
| --- | --- | --- |
| Cache (cache model) | "Sổ tay" chứa vector của từng ảnh mẫu kèm nhãn của nó. Dựng một lần, dùng mãi. | Pets 16-shot: 592 dòng |
| Key | Phần "tra cứu" của sổ tay: vector của từng ảnh mẫu. | Ma trận F\_train |
| Value | Phần "đáp án" đi kèm mỗi key: nhãn one-hot của ảnh mẫu đó. | Ma trận L\_train |
| f | Vector của ảnh test (ảnh cần đoán). | Mục 2 và 4 |
| W | Bảng vector chữ của các lớp, mỗi hàng là một câu prompt đã qua text encoder. Đóng vai bộ phân loại zero-shot. | Mục 2 |
| N, K, C | N = số lớp, K = số ảnh mẫu mỗi lớp, C = số chiều của vector. NK = tổng số ảnh mẫu. | Pets: N = 37, K = 16, C = 1024 |
| Affinity (A) | Độ giống của ảnh test với từng ảnh mẫu, đã qua hàm mũ nên luôn nằm trong 0 đến 1. | Bước 2 của mục 4 |
| Hàm mũ (exp) | Hàm làm điểm tụt rất nhanh khi độ giống giảm, nên ảnh mẫu hơi giống gần như không được tính. | exp(−β(1 − cosine)) |
| Cache logits | Điểm từng lớp do sổ tay đưa ra: mỗi ảnh mẫu "góp phiếu" cho lớp của nó, phiếu nặng theo độ giống. | Bước 3 của mục 4 |
| α (residual ratio) | Núm vặn mức tin vào sổ tay. α = 0 là chỉ dùng CLIP; α càng lớn càng tin sổ tay. | Tốt nhất α = 1,0 trên ImageNet |
| β (sharpness) | Núm vặn độ khắt khe. β lớn thì chỉ ảnh mẫu rất giống mới được tính. | Tốt nhất β = 5,5 trên ImageNet |
| Tip-Adapter (bản thường) | Dựng sổ tay rồi dùng luôn, không train gì. | 62,03% ImageNet 16-shot |
| Tip-Adapter-F | Giống bản thường, nhưng train thêm 20 epoch, chỉ chỉnh các key. "F" = fine-tune. | 65,51% ImageNet 16-shot, train 5 phút |
| CoOp | Phương pháp đối thủ: thay mấy chữ "a photo of a" bằng các vector học được, tức là "học lại cách đặt câu". | 62,95%, train 14 giờ 40 phút |
| CLIP-Adapter | Phương pháp đối thủ: thêm MLP nhỏ khởi tạo ngẫu nhiên sau vector ảnh. | 63,59%, train 50 phút |
| Baseline | Phương pháp có sẵn dùng làm mốc so sánh. | Zero-shot, linear probe, CoOp, CLIP-Adapter |

### Đánh giá kết quả

| Thuật ngữ | Hiểu đơn giản | Ví dụ / gặp ở đâu |
| --- | --- | --- |
| Metric | Thước đo để chấm điểm model. | Accuracy, macro-F1 |
| Accuracy (độ chính xác) | Tỉ lệ ảnh đoán đúng trên tổng số ảnh test. | 100 ảnh đúng 62 ảnh → 62% |
| Top-1 accuracy | Chỉ tính đúng nếu lớp điểm cao nhất trùng nhãn thật. | Metric duy nhất của paper |
| Top-3 accuracy | Tính đúng nếu nhãn thật nằm trong 3 lớp điểm cao nhất. | Hợp với app gợi ý 3 sản phẩm |
| Điểm phần trăm | "Tăng 2 điểm" là từ 60% lên 62%, không phải tăng 2% của 60. | FGVCAircraft tăng 18,4 điểm |
| Precision | Trong số ảnh model gọi là "Corgi", bao nhiêu phần trăm thật sự là Corgi. |  |
| Recall | Trong số ảnh Corgi thật, model tìm ra được bao nhiêu phần trăm. |  |
| F1 | Trung bình cân bằng của precision và recall; thấp nếu một trong hai số thấp. |  |
| Macro-F1 | Tính F1 riêng từng lớp rồi lấy trung bình, nên lớp ít ảnh cũng được tính ngang lớp nhiều ảnh. | Nên báo thêm cho dataset mới |
| Confusion matrix (ma trận nhầm lẫn) | Bảng có hàng là lớp thật, cột là lớp model đoán. Nhìn vào thấy ngay cặp lớp nào hay bị nhầm với nhau. | Hai loại táo trông giống nhau |
| Trung bình ± độ lệch chuẩn | Chạy nhiều seed, báo giá trị trung bình và mức dao động giữa các lần. | Dạng viết: 88,1 ± 0,4% (số minh họa) |
| Rò rỉ tập test | Dùng tập test để *chọn* cấu hình, khiến con số đẹp hơn thực tế. Giống xem trước đề thi rồi chọn cách làm bài. | Bản F chọn epoch trên test (mục 9) |
| Ablation | Bỏ hoặc thay từng thành phần để đo nó đóng góp bao nhiêu. Phần bắt buộc trong report của thầy. | Đổi α, β, số ảnh mẫu, backbone |
| Tái lập (reproduce) | Chạy lại code của paper, đúng thiết lập của paper, xem có ra con số gần như paper không. | OxfordPets 16-shot so với exp.log |

### Code và phần cứng

| Thuật ngữ | Hiểu đơn giản | Ví dụ / gặp ở đâu |
| --- | --- | --- |
| Suy luận (inference) | Dùng model đã có để đoán ảnh mới, không train gì. Đây là việc app sẽ làm mỗi khi người dùng chụp ảnh. | 10,42 ms mỗi ảnh |
| ms | Mili giây, bằng 1/1000 giây. | 10 ms = 0,01 giây |
| GPU | Card đồ họa, tính toán song song nên train và suy luận nhanh hơn CPU rất nhiều. | RTX 3090 trong paper; RTX 5060, 3060 của nhóm |
| Bộ nhớ GPU (VRAM), MiB | Bộ nhớ riêng của card đồ họa, giới hạn model và batch to cỡ nào. 1 MiB ≈ 1,05 MB. | 2.227 MiB ≈ 2,3 GB, vừa card 8 GB |
| PyTorch | Thư viện Python để xây, train và chạy mạng nơ-ron. | Repo viết bằng PyTorch |
| Tensor | Mảng số nhiều chiều; vector và ma trận là trường hợp riêng. Đơn vị dữ liệu cơ bản trong PyTorch. | Cache được lưu dưới dạng tensor |
| File .pt | File PyTorch lưu tensor hoặc tham số model ra ổ đĩa. | Cache lưu trong caches/\<dataset>/ |
| Config (.yaml) | File văn bản ghi thiết lập cho mỗi lần chạy, để đổi thông số mà không sửa code. | configs/oxford\_pets.yaml |
| DataLoader | Phần code đọc ảnh từ ổ đĩa, xử lý, rồi chia thành từng batch đưa vào model. | Mục 8, bước 4 |
| Loader / datasets/\*.py | File code cho biết cách đọc một dataset cụ thể và tên các lớp của nó. Thêm dataset mới là viết thêm một file như vậy. | datasets/oxford\_pets.py |
| Tiền xử lý (preprocessing) | Chuẩn hóa ảnh trước khi đưa vào model: đổi về 224 × 224 pixel, chuẩn hóa màu theo đúng cách CLIP đã học. | Ảnh val/test |
| Repo (repository) | Kho chứa code trên GitHub. Commit là một phiên bản cụ thể của kho đó. | Commit d0e2d6f |
| License (giấy phép) | Văn bản cho biết code được dùng, sửa, bán thế nào. Không có license thì về luật là chưa được cấp quyền dùng cho sản phẩm. | Repo Tip-Adapter không có license; CLIP là MIT |

## Nguồn

**Paper và code**

- [Paper Tip-Adapter (arXiv 2207.09519)](https://arxiv.org/pdf/2207.09519) — phương trình, Bảng 1 (chi phí), ablation, chuyển miền, quan hệ với CLIP-Adapter.
- [Trang ECCV 2022 trên ECVA](https://www.ecva.net/papers/eccv_2022/papers_ECCV/html/154_ECCV_2022_paper.php) — bản hội nghị.
- [Repo chính thức, commit d0e2d6f](https://github.com/gaopengcuhk/Tip-Adapter/tree/d0e2d6f8c5feb8b6ce937b757810761f7155d4d5) — [`main.py`](https://github.com/gaopengcuhk/Tip-Adapter/blob/d0e2d6f8c5feb8b6ce937b757810761f7155d4d5/main.py), [`utils.py`](https://github.com/gaopengcuhk/Tip-Adapter/blob/d0e2d6f8c5feb8b6ce937b757810761f7155d4d5/utils.py), [`configs/oxford_pets.yaml`](https://github.com/gaopengcuhk/Tip-Adapter/blob/d0e2d6f8c5feb8b6ce937b757810761f7155d4d5/configs/oxford_pets.yaml), [`exp.log`](https://github.com/gaopengcuhk/Tip-Adapter/blob/d0e2d6f8c5feb8b6ce937b757810761f7155d4d5/exp.log).
- [Grocery Store Dataset](https://github.com/marcusklasson/GroceryStoreDataset) — dataset mới đề xuất cho Lab.

**Thị trường và ứng dụng (mục 10, tra ngày 16/11/2026)**

- [Diebold Nixdorf — Vynamic Smart Vision Fresh Produce Recognition (2024)](https://dieboldnixdorf.com.br/wp-content/uploads/2024/06/Vynamic-Smart-Vision-Fresh-Produce-Recognition-Product-Card.pdf)
- [ESM Magazine — Reducing the need for picklists with computer vision](https://esmmagazine.com/fresh-produce/reducing-the-need-for-picklists-with-computer-vision-the-more-convenient-way-to-buy-loose-items-263743)
- [NCR Voyix — How visual AI at checkout quietly protects margins (14/10/2025)](https://www.ncrvoyix.com/resources/blog/how-visual-ai-at-checkout-quietly-protects-margins-and-speeds-up-lanes)
- [NCR — How to reduce shrink at self-checkout with visual AI](https://www.ncr.com/resources/blog/how-to-reduce-shrink-at-self-checkout-with-visual-ai)
- [Beancount — tóm tắt báo cáo ECR Self-Checkout Loss 2026 (18/09/2026)](https://beancount.io/blog/2026/09/18/self-checkout-shrinkage-2026-ecr-report-loss-prevention-bookkeeping-guide)
- [Tiliter — tech for retailers](https://www.tiliter.com/blog/tiliter-tech-retailers)
- [TechCrunch — Tiliter bags $7.5M (2020)](https://techcrunch.com/2020/10/20/tiliter-bags-7-5m-for-its-plug-and-play-cashierless-checkout-tech)
- [Mashgin — Instant Item Training (Edge AI and Vision, 2022)](https://www.edge-ai-vision.com/2022/08/instant-item-training-practical-ai-for-the-retail-industry-a-presentation-from-mashgin/)
- [Mashgin Help — How do I add a new item](https://help.mashgin.com/3366017eaeb481bba67cf58924a27c2b)
- [The Spoon — Mashgin](https://thespoon.tech/tag/mashgin)
- [RetailKLIP (Srivastava, VISAPP 2024)](https://arxiv.org/html/2312.10282v2)
- [Nhanh.vn POS — Sản phẩm cân đo](https://pos.manual.nhanh.vn/pos/san-pham/khainiem-sp/loai-san-pham/san-pham-can-do)
- [VOV — Doanh nghiệp Việt đánh giá lại vai trò kênh phân phối (2026)](https://vov.vn/kinh-te/thi-truong-bien-dong-doanh-nghiep-viet-danh-gia-lai-vai-tro-cua-kenh-phan-phoi-post1340317.vov)
- [Thuế Hải quan — Thị trường bán lẻ Việt tiếp tục phục hồi (25/07/2026)](https://thuehaiquan.tapchikinhtetaichinh.vn/thi-truong-ban-le-viet-tiep-tuc-phuc-hoi-130600.html)
- [Báo Đầu tư — Tạp hóa gia đình](https://baodautu.vn/tap-hoa-gia-dinh-doanh-thu-lon-co-song-khoe-d726767.html)
- [VnEconomy — LOTTE MART ứng dụng AI](https://vneconomy.vn/lotte-mart-ung-dung-tri-tue-nhan-tao-trong-van-hanh-va-kinh-doanh.htm)
- [Vietnam News — Saigon Co.op opens Co.opmart Pro (06/11/2026)](https://vietnamnews.vn/economy/1803762/saigon-co-op-opens-co-opmart-pro-in-hanoi.html)
