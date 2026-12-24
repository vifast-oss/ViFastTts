#!/usr/bin/env python3
"""Denoise audio của một manifest (noisereduce) → audio mới + manifest mới.

Vì sao: 19 talk Viên Minh lấy từ YouTube có nền ~-49 dB (N0 studio ~-107 dB);
mô hình học luôn nền ồn. Tool này tạo bộ audio sạch hơn để cache/train lại,
KHÔNG sửa manifest gốc và KHÔNG ghi đè audio gốc.

Chạy:
  .venv/bin/pip install noisereduce  # tuỳ chọn, không phải dependency runtime
  .venv/bin/python tools/denoise_manifest.py \
      --manifest data/vienminh/.../train_dur_seg_slot4.jsonl \
      --out-dir data/vienminh/new_audio_nr95 \
      --out-manifest data/vienminh/.../train_dur_seg_slot4_nr95.jsonl \
      --prop-decrease 0.95 --workers 4
"""

from __future__ import annotations

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf


def _p90_speech_db(x: np.ndarray, sr: int) -> float:
    """Mức tiếng p90 dB trên frame 20 ms — dùng để giữ mức âm lượng gốc."""
    hop = max(1, int(sr * 0.02))
    count = len(x) // hop
    if count < 5:
        return 20.0 * float(np.log10(np.sqrt(np.mean(x * x)) + 1e-9))
    frames = x[: count * hop].reshape(count, hop)
    rms = np.sqrt(np.mean(frames * frames, axis=1) + 1e-12)
    return float(20.0 * np.log10(np.percentile(rms, 90) + 1e-9))


def _denoise_one(job: tuple[str, str, float]) -> tuple[str, str, bool]:
    """Denoise một file, giữ mức tiếng p90 gốc; trả (nguồn, đích, đã ghi)."""
    import noisereduce as nr

    src, dst, prop = job
    data, sr = sf.read(src, dtype="float32", always_2d=False)
    if data.ndim > 1:
        data = data.mean(axis=1)
    target_db = _p90_speech_db(data, sr)
    clean = nr.reduce_noise(y=data, sr=sr, stationary=False, prop_decrease=prop)
    delta = target_db - _p90_speech_db(clean, sr)
    clean = np.asarray(clean, dtype=np.float32) * float(10.0 ** (delta / 20.0))
    peak = float(np.max(np.abs(clean))) if len(clean) else 0.0
    if peak > 0.99:
        clean = clean * (0.99 / peak)
    target = Path(dst)
    target.parent.mkdir(parents=True, exist_ok=True)
    sf.write(target, np.asarray(clean, dtype=np.float32), sr, subtype="PCM_16")
    return src, dst, True


def main() -> None:
    """Chạy denoise theo parent, ghi manifest mới; giữ nguyên mọi trường khác."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--out-manifest", required=True)
    parser.add_argument("--prop-decrease", type=float, default=0.95)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()

    rows = [json.loads(line) for line in Path(args.manifest).read_text(encoding="utf-8").splitlines()
            if line.strip()]
    parents: dict[str, str] = {}
    for row in rows:
        src = str(row["audio_path"])
        parents.setdefault(src, str(Path(args.out_dir) / Path(src).name))
    jobs = [(src, dst, args.prop_decrease) for src, dst in parents.items()]
    done: dict[str, str] = {}
    if args.workers <= 1:
        for job in jobs:
            src, dst, _ = _denoise_one(job)
            done[src] = dst
    else:
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            for src, dst, _ in pool.map(_denoise_one, jobs):
                done[src] = dst
    out_rows: list[dict[str, Any]] = []
    for row in rows:
        new_row = dict(row)
        new_row["audio_path"] = done[str(row["audio_path"])]
        out_rows.append(new_row)
    out_manifest = Path(args.out_manifest)
    out_manifest.parent.mkdir(parents=True, exist_ok=True)
    out_manifest.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in out_rows), encoding="utf-8")
    print(f"Đã denoise {len(done)} file → {args.out_dir}; manifest → {out_manifest}")


if __name__ == "__main__":
    main()
