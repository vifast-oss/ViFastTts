#!/usr/bin/env python3
"""Dịch vùng F0 của WAV v3 về vùng F0 của audio tham chiếu (WORLD, giữ formant).

Dùng làm đường reference/prompt tạm khi decoder chưa dùng F0 conditioning đủ mạnh:
- tính log-F0 trung bình (pyworld, frame hữu thanh) của một/nhiều audio tham chiếu;
- với từng WAV synth, đo log-F0 trung bình, rồi pitch-shift bằng WORLD đúng chênh lệch.

Chạy:
    .venv/bin/python tools/vienminh_v3_ref_shift.py \
      --synth-dir artifacts/.../free_wavs --out-dir artifacts/.../free_wavs_ref \
      --reference-audio data/.../jsJx..._0004.wav data/.../jsJx..._0005.wav
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
import soundfile as sf
import torch

from vifasttts.data.features import estimate_f0_pyworld

HOP = 256


def mean_log_f0(path: Path) -> tuple[float, int, int]:
    """Trả `(log-F0 trung bình, số frame hữu thanh, sample_rate)`; lỗi nếu không có tiếng."""
    audio, sample_rate = sf.read(str(path), dtype="float32", always_2d=False)
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    f0, vuv = estimate_f0_pyworld(torch.from_numpy(np.ascontiguousarray(audio)), sample_rate, HOP,
                                  f_min=70.0, f_max=400.0, interpolate=False)
    mask = (vuv > 0.5) & (f0 > 0)
    if int(mask.sum()) == 0:
        raise ValueError(f"không có frame hữu thanh: {path}")
    return float(torch.log(f0[mask].clamp_min(1e-3)).mean()), int(mask.sum()), sample_rate


def _smooth_log_runs(log_values: np.ndarray, voiced: np.ndarray,
                     window: int) -> np.ndarray:
    """Làm mượt log-F0 trong từng đoạn hữu thanh (binomial, giữ std của đoạn)."""
    size = int(window)
    if size <= 1:
        return log_values
    if size % 2 == 0:
        size += 1
    kernel = np.array([math.comb(size - 1, index) for index in range(size)],
                      dtype=np.float64)
    kernel /= kernel.sum()
    pad = size // 2
    output = log_values.copy()
    indices = np.flatnonzero(voiced)
    if len(indices) == 0:
        return output
    breaks = np.flatnonzero(np.diff(indices) != 1)
    starts = np.concatenate(([0], breaks + 1))
    ends = np.concatenate((breaks + 1, [len(indices)]))
    for begin, end in zip(starts, ends):
        run = log_values[indices[begin:end]]
        if len(run) < size:
            continue
        smoothed = np.convolve(np.pad(run, (pad, pad), mode="reflect"), kernel,
                               mode="valid")[: len(run)]
        sd = float(run.std())
        if sd <= 1e-9 or float(smoothed.std()) <= 1e-9:
            continue
        else:
            smoothed = run.mean() + (smoothed - smoothed.mean()) * sd / smoothed.std()
        output[indices[begin:end]] = smoothed
    return output


def retune_world(path: Path, out_path: Path, target_log: float,
                 range_scale: float = 1.0,
                 f0_smooth_frames: int = 0,
                 energy_range_scale: float = 1.0,
                 energy_boost_only: bool = False) -> tuple[float, float]:
    """Đưa F0 về `target_log` và co/giãn biên độ ngữ điệu `range_scale` (WORLD, giữ formant).

    Trả `(log_f0_src, log_f0_shifted)` (trung bình frame hữu thanh). `range_scale` < 1 làm
    phẳng bớt lên/xuống của F0 quanh trung bình (mạch lạc hơn); 1.0 = chỉ dịch cao độ.
    `energy_range_scale` > 1 giãn động năng lượng theo frame quanh trung bình (nhấn nhá
    gần giọng thật hơn); mặc định 1.0 = không đổi. Chỉ tác động frame có tiếng.
    `energy_boost_only=True` chỉ nâng frame to hơn trung bình, không hạ frame nhỏ.
    """
    import pyworld as pw

    audio, sample_rate = sf.read(str(path), dtype="float64", always_2d=False)
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    x = np.ascontiguousarray(audio)
    frame_period = 1000.0 * HOP / sample_rate
    f0, times = pw.harvest(x, sample_rate, f0_floor=70.0, f0_ceil=400.0,
                            frame_period=frame_period)
    f0 = pw.stonemask(x, f0, times, sample_rate)
    sp = pw.cheaptrick(x, f0, times, sample_rate)
    ap = pw.d4c(x, f0, times, sample_rate)
    if float(energy_range_scale) != 1.0:
        # Năng lượng frame lấy từ bao phổ (sp là công suất). Giãn sai lệch dB quanh trung
        # bình các frame có tiếng; frame lặng giữ nguyên để không khuếch đại nền.
        frame_db = 10.0 * np.log10(sp.sum(axis=1) + 1e-12)
        p90 = float(np.percentile(frame_db, 90))
        speech = frame_db > p90 - 30.0
        if bool(speech.any()):
            center = float(frame_db[speech].mean())
            gain_db = np.zeros_like(frame_db)
            deviation = frame_db[speech] - center
            if energy_boost_only:
                deviation = np.maximum(deviation, 0.0)
            gain_db[speech] = (float(energy_range_scale) - 1.0) * deviation
            gain_db = np.clip(gain_db, -6.0, 6.0)
            sp = sp * (10.0 ** (gain_db / 10.0))[:, None]
    src = f0 > 0
    if int(src.sum()) == 0:
        raise ValueError(f"không có F0 để shift: {path}")
    src_log = float(np.log(f0[src]).mean())
    if int(f0_smooth_frames) > 1:
        # v4f: giảm gồ ghề cục bộ của contour F0 nhưng giữ std từng đoạn hữu thanh
        # (sau đó `range_scale` vẫn điều khiển range tổng như cũ).
        log_f0 = np.zeros_like(f0)
        log_f0[src] = np.log(f0[src])
        log_f0 = _smooth_log_runs(log_f0, src, int(f0_smooth_frames))
        center = float(log_f0[src].mean())
        scaled_log = log_f0[src]
    else:
        center = src_log
        scaled_log = np.log(f0[src])
    shifted = f0.copy()
    shifted[src] = np.exp(target_log + float(range_scale) * (scaled_log - center))
    y = pw.synthesize(shifted, sp, ap, sample_rate, frame_period=frame_period)
    n = min(len(y), len(audio))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    y = np.ascontiguousarray(y[:n]).astype(np.float32)
    peak = float(np.abs(y).max()) if y.size else 0.0
    if peak > 0.99:
        y = y * (0.99 / peak)  # PCM_16: tránh cắt đỉnh sau khi giãn năng lượng
    sf.write(str(out_path), y, sample_rate)
    dst = shifted > 0
    dst_log = float(np.log(shifted[dst]).mean())
    return src_log, dst_log


def shift_world(path: Path, out_path: Path, semitones: float) -> tuple[float, float]:
    """Pitch-shift WORLD; trả `(log_f0_src, log_f0_shifted)` (trung bình frame hữu thanh)."""
    audio, sample_rate = sf.read(str(path), dtype="float64", always_2d=False)
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    log_f0, _vuv = estimate_f0_pyworld(torch.from_numpy(np.ascontiguousarray(audio)), sample_rate, HOP,
                                       f_min=70.0, f_max=400.0, interpolate=False)
    mask = (_vuv > 0.5) & (log_f0 > 0)
    if int(mask.sum()) == 0:
        raise ValueError(f"không có frame hữu thanh: {path}")
    src_log = float(torch.log(log_f0[mask].clamp_min(1e-3)).mean())
    return retune_world(path, out_path, src_log + float(semitones) * math.log(2.0) / 12.0, 1.0)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--synth-dir", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--reference-audio", nargs="+", required=True,
                        help="file WAV hoặc thư mục audio tham chiếu")
    parser.add_argument("--out-json", default=None)
    args = parser.parse_args()

    refs: list[Path] = []
    for item in args.reference_audio:
        path = Path(item)
        if path.is_dir():
            refs.extend(sorted(path.glob("*.wav")))
        else:
            refs.append(path)
    if not refs:
        raise SystemExit("không tìm thấy audio tham chiếu")
    logs = [mean_log_f0(path)[0] for path in refs]
    target_log = float(np.mean(logs))
    target_hz = math.exp(target_log)
    print(f"reference: {len(refs)} file, mean log-F0 {target_log:.4f} (≈{target_hz:.1f} Hz)")
    synth_dir = Path(args.synth_dir)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for path in sorted(synth_dir.glob("*.wav")):
        src_log, _, _ = mean_log_f0(path)
        semitones = (target_log - src_log) * 12.0 / math.log(2.0)
        out_path = out_dir / path.name
        _, shifted_log = shift_world(path, out_path, semitones)
        residual = (target_log - shifted_log) * 12.0 / math.log(2.0)
        rows.append({"file": path.name, "shift_st": semitones, "src_hz": math.exp(src_log),
                     "shifted_hz": math.exp(shifted_log), "residual_st": residual})
    summary = {"reference_files": [str(p) for p in refs], "target_hz": target_hz,
               "synth_dir": str(synth_dir), "out_dir": str(out_dir), "clips": rows}
    out_json = Path(args.out_json) if args.out_json else out_dir / "ref_shift_summary.json"
    out_json.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    residuals = [row["residual_st"] for row in rows]
    print(f"xong {len(rows)} WAV → {out_dir}; residual mean {np.mean(residuals):+.2f} st "
          f"max |{np.max(np.abs(residuals)):.2f}| st")


if __name__ == "__main__":
    main()
