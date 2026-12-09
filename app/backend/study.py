"""Kế hoạch lượt thử cho màn hình Thử nghiệm (user test của TV5, user_study/protocol.md). Chủ: TV4.

Mỗi người thử làm HAI khối lượt thử, mỗi khối `n_per_mode` ảnh:
    manual : tìm món trong danh mục đầy đủ (điều kiện A, cách làm hiện nay)
    top3   : chọn trong 3 gợi ý của app, không có thì mở danh mục (điều kiện B)

Thiết kế để so sánh A và B công bằng:
    - Ảnh lấy từ tập TEST của split (không bao giờ nằm trong cache), chỉ của các món có trong danh mục.
    - Một BỘ ẢNH CHUNG cho mọi người thử (cố định theo seed), trải đều qua các lớp: mỗi ảnh một lớp
      khác nhau khi đủ lớp. Mọi người làm trên cùng các ảnh nên số liệu giữa người thử so được với nhau.
    - Bộ ảnh chia làm hai nửa X, Y không trùng nhau: một người không gặp lại cùng một ảnh ở khối thứ hai
      (gặp lại thì lần sau nhanh hơn do nhớ, không phải do app).
    - Đối trọng (counterbalancing), theo protocol "một nửa làm A trước, nửa còn lại làm B trước":
          nhóm 1 (mã lẻ: P01, P03, ...) : manual trên X, rồi top3 trên Y
          nhóm 2 (mã chẵn: P02, P04, ...): top3 trên X, rồi manual trên Y
      Như vậy cả thứ tự làm lẫn độ khó của từng nửa ảnh đều được chia đều cho hai chế độ.
    - Trong mỗi khối, thứ tự ảnh xáo riêng cho từng người (cố định theo mã người thử) để bớt ảnh hưởng
      của vị trí ảnh trong khối.

Số ảnh mỗi khối là tham số `n_per_mode`. Buổi user test thật của TV5 (P01-P05) dùng 50 ảnh mỗi khối,
tức 100 lượt mỗi người: log trong user_study/responses/ khớp từng lượt với build_plan(..., 50, seed 1).
"""

from __future__ import annotations

import random
from collections import defaultdict

from tipgrocery.data import Sample

MODES = ("manual", "top3")
DEFAULT_N_PER_MODE = 50   # số ảnh mỗi khối của buổi user test thật (TV5)


def participant_group(participant_id: str) -> int:
    """P01, P03, ... -> nhóm 1 (manual trước); P02, P04, ... -> nhóm 2 (top3 trước)."""
    return 1 if int(participant_id[1:]) % 2 == 1 else 2


def image_pool(samples: list[Sample], size: int, seed: int) -> list[int]:
    """Chọn `size` ảnh (chỉ số trong `samples`) trải đều qua các lớp, cố định theo seed.

    Xáo thứ tự lớp và ảnh trong từng lớp theo seed, rồi lấy lần lượt mỗi lớp một ảnh (vòng 1), hết
    lớp thì quay lại lấy ảnh thứ hai của mỗi lớp (vòng 2), ... cho tới đủ `size` ảnh.
    """
    if size > len(samples):
        raise ValueError(f"Cần {size} ảnh test nhưng danh mục chỉ có {len(samples)} ảnh test.")
    rng = random.Random(seed)
    by_class: dict[int, list[int]] = defaultdict(list)
    for i, s in enumerate(samples):
        by_class[s.label].append(i)
    classes = sorted(by_class)
    rng.shuffle(classes)
    for c in classes:
        rng.shuffle(by_class[c])
    pool: list[int] = []
    round_ = 0
    while len(pool) < size:
        for c in classes:
            if round_ < len(by_class[c]) and len(pool) < size:
                pool.append(by_class[c][round_])
        round_ += 1
    return pool


def build_plan(samples: list[Sample], participant_id: str, n_per_mode: int, seed: int) -> dict:
    """Kế hoạch lượt thử của một người.

    Trả về {"group", "order": [mode khối 1, mode khối 2], "trials": [{trial_id, block, mode, sample_index,
    target_id}]}. `sample_index` là chỉ số ảnh trong `samples` (backend đổi thành URL ảnh).
    """
    if n_per_mode < 1:
        raise ValueError("n_per_mode phải >= 1.")
    pool = image_pool(samples, 2 * n_per_mode, seed)   # giống nhau cho mọi người thử
    halves = (pool[0::2], pool[1::2])                  # X, Y: không trùng ảnh, xen kẽ lớp nên độ khó tương đương
    group = participant_group(participant_id)
    order = list(MODES) if group == 1 else list(reversed(MODES))

    rng = random.Random(f"{seed}-{participant_id}")    # thứ tự ảnh trong khối: riêng từng người, lặp lại được
    trials = []
    for block, (mode, half) in enumerate(zip(order, halves)):
        indices = list(half)
        rng.shuffle(indices)
        for i in indices:
            trials.append({
                "trial_id": len(trials),
                "block": block,
                "mode": mode,
                "sample_index": i,
                "target_id": samples[i].classname,
            })
    return {"group": group, "order": order, "trials": trials}
