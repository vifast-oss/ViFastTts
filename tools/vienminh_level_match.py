#!/usr/bin/env python3
"""Cân mức loudness (RMS frame có tiếng) cho các WAV demo, tránh cắt đỉnh.

Dùng trong `deploy/vienminh_demo/stage_audio.sh` sau khi copy audio: mọi bản A/B/C
trong một nhóm được đưa về cùng RMS trên các frame có tiếng, để nghe so công bằng
(không bản nào to hơn 6–8 dB) và peak luôn ≤ 0,95 (PCM_16 không bị ép đỉnh).
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import soundfile as sf

FRAME = 1024
HOP = 256
SPEECH_BELOW_PEAK_DB = 30.0


def active_rms(audio: np.ndarray) -> float:
    """RMS trên các frame có tiếng (ngưỡng p90−30 dB, như audit)."""
    x = np.asarray(audio, dtype=np.float64)
    if x.ndim > 1:
        x = x.mean(axis=1)
    if len(x) < FRAME:
        return float(np.sqrt(np.mean(x ** 2) + 1e-12))
    padded = np.pad(x, (FRAME // 2, FRAME // 2), mode="reflect")
    count = 1 + (len(x) - 1) // HOP
    idx = np.arange(count)[:, None] * HOP + np.arange(FRAME)[None, :]
    frames = padded[idx]
    db = 10.0 * np.log10((frames ** 2).mean(axis=1) + 1e-12)
    p90 = float(np.percentile(db, 90))
    speech = db > p90 - SPEECH_BELOW_PEAK_DB
    if not bool(speech.any()):
        speech = db >= p90 - 1.0
    return float(np.sqrt(np.mean(frames[speech] ** 2) + 1e-12))


def match_file(path: Path, target_rms: float, peak_ceiling: float = 0.95) -> tuple[float, float]:
    """Ghi đè `path` cùng độ dài, trả `(gain, peak_sau)`. Chỉ đổi gain, không tái mã hoá."""
    x, sr = sf.read(str(path), dtype="float64", always_2d=False)
    rms = active_rms(x)
    gain = float(target_rms) / max(rms, 1e-12)
    peak = float(np.abs(x).max()) if x.size else 0.0
    if peak > 0 and peak * gain > peak_ceiling:
        gain = float(peak_ceiling) / peak
    y = (x * gain).astype(np.float32)
    sf.write(str(path), y, sr, subtype="PCM_16")
    return gain, float(np.abs(y).max())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", required=True)
    parser.add_argument("--target-rms", type=float, default=0.045)
    parser.add_argument("--peak-ceiling", type=float, default=0.95)
    args = parser.parse_args()
    files = sorted(Path(args.dir).rglob("*.wav"))
    if not files:
        raise SystemExit("không có WAV")
    peaks = []
    for path in files:
        gain, peak = match_file(path, args.target_rms, args.peak_ceiling)
        peaks.append(peak)
        print(f"  {path.name}: gain {gain:.3f} ({20 * np.log10(max(gain, 1e-9)):+.1f} dB), peak {peak:.3f}")
    print(f"Đã cân {len(files)} file về RMS có tiếng {args.target_rms:.3f}, peak tối đa {max(peaks):.3f}")


if __name__ == "__main__":
    main()
