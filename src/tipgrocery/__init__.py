"""Pipeline dùng chung của nhóm cho Lab 03 (Tip-Adapter). Chủ: TV2.

Mọi script thí nghiệm (TV2, TV3), notebook và backend của app (TV4) đều import từ đây,
KHÔNG tự viết lại. Chữ ký hàm trong các module là "hợp đồng" giữa TV2, TV3, TV4:
muốn đổi thì báo trong nhóm trước.

Module:
    utils        seed, đọc config, thiết bị, ghi kết quả từng lần chạy
    data         đọc file split, lấy K ảnh mỗi lớp, DataLoader, transform
    prompts      mẫu câu prompt và tên lớp
    backbone     nạp CLIP, mã hoá ảnh và chữ, dựng bộ phân loại chữ W
    cache        dựng cache key/value, thêm lớp mới (dùng cho app)
    tip_adapter  zero-shot, Tip-Adapter, Tip-Adapter-F
    search       dò alpha, beta trên tập val
    baselines    linear probe
    metrics      top-k accuracy, macro-F1, confusion matrix, đo thời gian
"""

__version__ = "0.1.0"
