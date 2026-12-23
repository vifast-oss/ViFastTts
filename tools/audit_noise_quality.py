#!/usr/bin/env python3
"""Đo nền ồn của manifest trên frame 10 ms (so sánh bộ sạch và bộ YouTube).

Mục đích: phân biệt lỗi kiến trúc/vocoder với lỗi dữ liệu. Clip sạch kiểu
studio có đáy im lặng rất thấp; clip lấy từ YouTube thường có nền ồn cao.
Các chỉ số chính:
- p5/p10 dB: đáy nền (frame 10 ms);
- p90/p95 dB: mức tiếng;
- snr_p90_p10 = p90 - p10; snr_p95_p5 = p95 - p5;
- low_flat: spectral flatness trung bình ở 10% frame năng lượng thấp nhất
  (nền ồn càng "trắng" thì càng gần 1);
- clip_frac: tỉ lệ mẫu bị chạm biên.

Chạy:
  .venv/bin/python tools/audit_noise_quality.py \
      --manifest data/ngochuyen/manifests/train_dur_seg_slot4.jsonl \
      --sample 300 --out artifacts/data_quality_audit/noise_n0.json
"""

from __future__ import annotations

import argparse
import json
import random
import wave
from pathlib import Path
from typing import Any

import numpy as np


def _read_wav(path: str) -> tuple[np.ndarray, int]:
    """Đọc WAV PCM16 mono → float32 [-1, 1] và sample rate."""
    with wave.open(path) as fh:
        sr = fh.getframerate()
        data = fh.readframes(fh.getnframes())
        if fh.getsampwidth() != 2:
            raise ValueError(f"chỉ hỗ trợ PCM16: {path}")
        x = np.frombuffer(data, dtype="<i2").astype(np.float32) / 32768.0
    return x, sr


def _metrics(x: np.ndarray, sr: int) -> dict[str, float] | None:
    """Tính đáy nền/SNR/flatness trên frame 10 ms; None nếu clip quá ngắn."""
    hop = int(sr * 0.01)
    n = len(x) // hop
    if n < 5:
        return None
    frames = x[: n * hop].reshape(n, hop)
    rms = np.sqrt(np.mean(frames * frames, axis=1) + 1e-12)
    db = 20.0 * np.log10(rms + 1e-9)
    p5, p10, p50, p90, p95 = np.percentile(db, [5, 10, 50, 90, 95])
    quiet = np.where(db <= p10)[0]
    window = np.hanning(hop)
    flat: list[float] = []
    for index in quiet[:200]:
        spectrum = np.abs(np.fft.rfft(frames[index] * window)) + 1e-12
        flat.append(float(np.exp(np.mean(np.log(spectrum))) / (np.mean(spectrum) + 1e-12)))
    return {
        "sec": float(len(x) / sr),
        "rms_db": float(20.0 * np.log10(np.sqrt(np.mean(x * x)) + 1e-9)),
        "p5_db": float(p5),
        "p10_db": float(p10),
        "p50_db": float(p50),
        "p90_db": float(p90),
        "p95_db": float(p95),
        "snr_p90_p10": float(p90 - p10),
        "snr_p95_p5": float(p95 - p5),
        "low_flat": float(np.mean(flat)) if flat else None,
        "clip_frac": float(np.mean(np.abs(x) >= 0.999)),
    }


def main() -> None:
    """Chạy audit và ghi JSON tổng hợp mean/std."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--sample", type=int, default=300)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    random.seed(args.seed)
    rows = [json.loads(line) for line in Path(args.manifest).read_text(encoding="utf-8").splitlines()
            if line.strip()]
    picked = random.sample(rows, min(args.sample, len(rows)))
    values: list[dict[str, float]] = []
    for row in picked:
        try:
            x, sr = _read_wav(str(row["audio_path"]))
            metrics = _metrics(x, sr)
        except (OSError, ValueError, KeyError):
            metrics = None
        if metrics:
            values.append(metrics)
    if not values:
        raise SystemExit("Không đọc được clip nào")
    keys = [key for key, value in values[0].items() if value is not None]
    summary: dict[str, Any] = {
        "manifest": args.manifest,
        "n": len(values),
        "mean": {key: float(np.mean([value[key] for value in values])) for key in keys},
        "std": {key: float(np.std([value[key] for value in values])) for key in keys},
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    mean = summary["mean"]
    print(f"[noise] {args.manifest}: n={len(values)}")
    print("  p5 {:.1f} · p10 {:.1f} · p50 {:.1f} · p90 {:.1f} · p95 {:.1f} dB".format(
        mean["p5_db"], mean["p10_db"], mean["p50_db"], mean["p90_db"], mean["p95_db"]))
    print("  SNR p90-p10 {:.1f} dB · SNR p95-p5 {:.1f} dB · flat {:.2f} · clip {:.4f}".format(
        mean["snr_p90_p10"], mean["snr_p95_p5"], mean["low_flat"], mean["clip_frac"]))


if __name__ == "__main__":
    main()
