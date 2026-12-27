#!/usr/bin/env python3
"""Chấm "độ tự nhiên" thô của audio thật vs audio tổng hợp cùng text (Viên Minh).

Mục đích: khi ưu tiên tự nhiên thay vì tốc độ, cần một bộ đếm *so được* giữa
audio thật và audio synth (cùng clip, cùng text) trước khi đổi kiến trúc. Tool
này không thay tai người; nó đo các trục hay tạo cảm giác "đọc máy":

- F0: trung vị, khoảng p10–p90 (semitone), độ biến thiên, voiced ratio;
- nhịp/tốc độ: âm tiết/giây (trong vùng có tiếng), độ dài clip;
- năng lượng: dải động trong vùng có tiếng (dB);
- nhịp nghỉ: số/duration nhịp nghỉ nội bộ >= 100 ms từ đường năng lượng;
- chất giọng: HNR, jitter, glottalization, tilt (chỉ frame có tiếng);
- quang phổ: HF ratio (>4 kHz) và centroid (chỉ frame có tiếng);
- so theo cặp (synth − real) + bootstrap CI để tránh đọc nhiễu n=60.

Cách dùng:
    .venv/bin/python tools/vienminh_naturalness_audit.py \
      --manifest data/vienminh/new_prepare_input_19_clean/manifests/holdout_dur_seg_slot4_nr95.jsonl \
      --synth-dir artifacts/eval_vienminh_clean_19/acoustic_vienminh_clean_nr95_20k/free_wavs \
      --config runs/acoustic_vienminh_clean_nr95/resolved_config.json \
      --clips 60 --out artifacts/eval_vienminh_clean_19/naturalness_clean20.json
"""

from __future__ import annotations

import argparse
import json
import math
import random
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
import torch

from vifasttts.config import load_config
from vifasttts.data.features import estimate_f0_pyworld
from vifasttts.data.phonation import extract_phonation_frames

HOP = 256
FRAME_PERIOD_MS = 1000.0 * HOP / 24000.0
PAUSE_MIN_FRAMES = 10  # 100 ms
SPEECH_BELOW_PEAK_DB = 30.0  # ngưỡng có tiếng: p90 − 30 dB


def _read_mono(path: str | Path) -> tuple[np.ndarray, int]:
    """Đọc WAV → mono float32 + sample rate (PCM khác nhau vẫn nhận)."""
    audio, sample_rate = sf.read(str(path), dtype="float32", always_2d=False)
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    return np.ascontiguousarray(audio, dtype=np.float32), int(sample_rate)


def _frame_db(audio: np.ndarray, sample_rate: int) -> np.ndarray:
    """RMS dB theo frame hop 256 (centre), dài đúng `1 + len//hop`."""
    frame = 1024
    padded = np.pad(audio, (frame // 2, frame // 2), mode="reflect")
    count = 1 + len(audio) // HOP
    idx = np.arange(count)[:, None] * HOP + np.arange(frame)[None, :]
    frames = padded[idx]
    rms = np.sqrt(np.mean(frames.astype(np.float64) ** 2, axis=1) + 1e-12)
    return (20.0 * np.log10(rms)).astype(np.float32)


def _spectral_brightness(
    audio: np.ndarray, sample_rate: int, speech: np.ndarray
) -> tuple[float | None, float | None]:
    """HF ratio (>4 kHz) và centroid (Hz) trên các frame có tiếng."""
    n_fft = 1024
    padded = np.pad(audio, (n_fft // 2, n_fft // 2), mode="reflect")
    window = np.hanning(n_fft).astype(np.float32)
    freqs = np.fft.rfftfreq(n_fft, d=1.0 / sample_rate)
    hf_mask = freqs >= 4000.0
    ratios: list[float] = []
    centroids: list[float] = []
    for index in np.flatnonzero(speech):
        start = index * HOP
        frame = padded[start:start + n_fft] * window
        power = np.abs(np.fft.rfft(frame)) ** 2
        total = float(power.sum()) + 1e-12
        ratios.append(float(power[hf_mask].sum()) / total)
        centroids.append(float((power * freqs).sum() / total))
    if not ratios:
        return None, None
    return float(np.mean(ratios)), float(np.median(centroids))


def _voiced_runs(vuv: np.ndarray, min_frames: int = 8) -> list[tuple[int, int]]:
    """Các đoạn hữu thanh liên tục (>= min_frames) để đo slope F0."""
    runs: list[tuple[int, int]] = []
    start: int | None = None
    for index, flag in enumerate(vuv > 0.5):
        if flag and start is None:
            start = index
        elif not flag and start is not None:
            if index - start >= min_frames:
                runs.append((start, index))
            start = None
    if start is not None and len(vuv) - start >= min_frames:
        runs.append((start, len(vuv)))
    return runs


def _f0_metrics(f0: np.ndarray, vuv: np.ndarray) -> dict[str, float | None]:
    """Thống kê F0 trên frame hữu thanh (vuv > 0,5)."""
    voiced = (vuv > 0.5) & (f0 > 0)
    if not voiced.any():
        return {key: None for key in (
            "f0_median_hz", "f0_p10_hz", "f0_p90_hz", "f0_range_st",
            "f0_std_st", "f0_mean_log", "f0_voiced_ratio", "f0_abs_slope_cents_s",
        )}
    values = f0[voiced].astype(np.float64)
    log_values = np.log(values)
    median = float(np.median(values))
    p10, p90 = np.percentile(values, [10, 90])
    slopes: list[float] = []
    for low, high in _voiced_runs(vuv):
        segment = np.log(f0[low:high].astype(np.float64))
        if len(segment) >= 4:
            time_s = np.arange(len(segment)) * FRAME_PERIOD_MS / 1000.0
            slope = np.polyfit(time_s, segment, 1)[0] * 1200.0 / math.log(2.0)
            slopes.append(abs(float(slope)))
    return {
        "f0_median_hz": median,
        "f0_p10_hz": float(p10),
        "f0_p90_hz": float(p90),
        "f0_range_st": float(12.0 * np.log2(p90 / max(p10, 1e-9))),
        "f0_std_st": float(np.std(12.0 * np.log2(values / max(median, 1e-9)))),
        "f0_mean_log": float(log_values.mean()),
        "f0_voiced_ratio": float(voiced.mean()),
        "f0_abs_slope_cents_s": float(np.median(slopes)) if slopes else None,
    }


def analyze_audio(
    wav_path: str | Path,
    config: dict[str, Any],
    *,
    frame_range: list[int] | None,
    syllables: int,
    phonation: bool = True,
) -> dict[str, Any]:
    """Đo một clip audio; nếu có `frame_range` thì cắt đúng vùng segment."""
    audio, sample_rate = _read_mono(wav_path)
    if frame_range:
        low = max(0, int(frame_range[0]) * HOP)
        high = min(len(audio), int(frame_range[1]) * HOP)
        audio = audio[low:high]
    if len(audio) == 0:
        raise ValueError(f"clip rỗng: {wav_path}")

    tensor = torch.from_numpy(audio)
    f0_t, vuv_t = estimate_f0_pyworld(
        tensor, sample_rate, HOP,
        f_min=float(config.get("f0", {}).get("f_min", 70.0)),
        f_max=float(config.get("f0", {}).get("f_max", 400.0)),
        interpolate=False,
    )
    count = len(f0_t)
    db = _frame_db(audio, sample_rate)[:count]
    f0 = f0_t.numpy().astype(np.float32)
    vuv = vuv_t.numpy().astype(np.float32)

    p90 = float(np.percentile(db, 90))
    speech = db > (p90 - SPEECH_BELOW_PEAK_DB)
    if not speech.any():
        speech = db >= p90 - 1.0
    first, last = int(np.flatnonzero(speech)[0]), int(np.flatnonzero(speech)[-1]) + 1
    active_seconds = max((last - first) * HOP / sample_rate, 1e-6)

    # nhịp nghỉ nội bộ: đoạn không có tiếng >= 100 ms nằm giữa hai vùng có tiếng.
    pauses: list[float] = []
    start: int | None = None
    for index in range(first, last):
        if not speech[index] and start is None:
            start = index
        elif speech[index] and start is not None:
            if index - start >= PAUSE_MIN_FRAMES:
                pauses.append((index - start) * HOP / sample_rate)
            start = None

    speech_db = db[speech]
    out: dict[str, Any] = {
        "duration_s": round(len(audio) / sample_rate, 3),
        "active_s": round(active_seconds, 3),
        "syllables": int(syllables),
        "syllables_per_s": round(syllables / active_seconds, 3) if syllables else None,
        "silence_frac": round(float(1.0 - speech.mean()), 3),
        "pause_count": len(pauses),
        "pause_mean_s": round(float(np.mean(pauses)), 3) if pauses else 0.0,
        "pause_max_s": round(float(np.max(pauses)), 3) if pauses else 0.0,
        "pause_total_s": round(float(np.sum(pauses)), 3) if pauses else 0.0,
        "energy_p10_db": round(float(np.percentile(speech_db, 10)), 2),
        "energy_p50_db": round(float(np.percentile(speech_db, 50)), 2),
        "energy_p90_db": round(float(np.percentile(speech_db, 90)), 2),
        "energy_range_db": round(float(np.percentile(speech_db, 90) - np.percentile(speech_db, 10)), 2),
        "energy_std_db": round(float(np.std(speech_db)), 2),
    }
    out.update({key: (round(value, 4) if isinstance(value, float) else value)
                for key, value in _f0_metrics(f0, vuv).items()})
    hf_ratio, centroid = _spectral_brightness(audio, sample_rate, speech)
    out["hf_ratio_4k"] = None if hf_ratio is None else round(hf_ratio, 4)
    out["spectral_centroid_hz"] = None if centroid is None else round(centroid, 1)
    if phonation:
        phon = extract_phonation_frames(
            tensor,
            {"sample_rate": sample_rate, "mel": config.get("mel", {}),
             "phonation": config.get("phonation", {})},
            f0=f0_t, vuv=vuv_t,
        )
        for name in ("hnr", "glottalization", "jitter", "tilt"):
            values = phon.get(name)
            if values is None:
                continue
            values = values.numpy()[:count][speech]
            out[f"{name}_mean"] = round(float(values.mean()), 4) if len(values) else None
    return out


def _diff_ci(values: list[float], seed: int = 42, rounds: int = 2000) -> dict[str, Any]:
    """Median/mean của hiệu + bootstrap CI 95% (tái lập)."""
    if not values:
        return {}
    rng = random.Random(seed)
    medians: list[float] = []
    means: list[float] = []
    for _ in range(rounds):
        sample = [rng.choice(values) for _ in range(len(values))]
        medians.append(float(np.median(sample)))
        means.append(float(np.mean(sample)))
    medians.sort()
    means.sort()
    return {
        "n": len(values),
        "mean": round(float(np.mean(values)), 4),
        "median": round(float(np.median(values)), 4),
        "ci95_mean": [round(means[int(0.025 * rounds)], 4), round(means[int(0.975 * rounds) - 1], 4)],
        "ci95_median": [round(medians[int(0.025 * rounds)], 4), round(medians[int(0.975 * rounds) - 1], 4)],
    }


#: các khoá so theo cặp (synth − real)
PAIR_KEYS = (
    "f0_median_hz", "f0_range_st", "f0_std_st", "f0_voiced_ratio",
    "f0_abs_slope_cents_s", "syllables_per_s", "duration_s", "active_s",
    "pause_count", "pause_total_s", "pause_mean_s",
    "energy_range_db", "energy_std_db", "hf_ratio_4k", "spectral_centroid_hz",
    "hnr_mean", "jitter_mean", "glottalization_mean", "tilt_mean",
)


def summarize(per_clip: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Tổng hợp mean/median hai phía + cặp (synth−real) + CI."""
    summary: dict[str, Any] = {"clips": len(per_clip), "real": {}, "synth": {}, "synth_minus_real": {}}
    for key in PAIR_KEYS:
        real_values = [entry["real"].get(key) for entry in per_clip.values()]
        synth_values = [entry["synth"].get(key) for entry in per_clip.values()]
        pairs = [(s, r) for s, r in zip(synth_values, real_values)
                 if isinstance(s, (int, float)) and isinstance(r, (int, float))]
        if not pairs:
            continue
        summary["real"][key] = round(float(np.mean([r for _, r in pairs])), 4)
        summary["synth"][key] = round(float(np.mean([s for s, _ in pairs])), 4)
        summary["synth_minus_real"][key] = _diff_ci([s - r for s, r in pairs])
    med_real = [entry["real"].get("f0_median_hz") for entry in per_clip.values()]
    med_synth = [entry["synth"].get("f0_median_hz") for entry in per_clip.values()]
    semitones = [12.0 * math.log2(s / r) for s, r in zip(med_synth, med_real)
                 if isinstance(s, (int, float)) and isinstance(r, (int, float)) and s > 0 and r > 0]
    if semitones:
        summary["f0_median_semitones_synth_minus_real"] = _diff_ci(semitones)
        summary["f0_median_higher_frac"] = round(
            float(np.mean([value > 0 for value in semitones])), 3)
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--synth-dir", required=True)
    parser.add_argument("--config", default="", help="resolved config để lấy cấu hình mel/f0/phonation")
    parser.add_argument("--clips", type=int, default=60)
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--no-phonation", action="store_true")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    config = load_config(args.config) if args.config else {
        "mel": {"n_fft": 1024, "hop_length": HOP, "win_length": 1024, "n_mels": 100,
                "f_min": 0, "f_max": 12000, "norm": "none", "log_magnitude": True,
                "log_floor": 1e-7, "log_floor_mode": "clamp", "sample_rate": 24000},
        "f0": {"f_min": 70, "f_max": 400},
        "phonation": {"enabled": True, "channels": ["hnr", "glottalization", "jitter"]},
    }
    rows = [json.loads(line) for line in Path(args.manifest).read_text(encoding="utf-8").splitlines() if line.strip()]
    rows = rows[args.offset:args.offset + args.clips]
    synth_dir = Path(args.synth_dir)
    per_clip: dict[str, dict[str, Any]] = {}
    for row in rows:
        clip_id = str(row["id"])
        synth_path = synth_dir / f"{clip_id}.wav"
        if not synth_path.exists():
            print(f"[skip] thiếu synth {synth_path}")
            continue
        common = {
            "frame_range": row.get("frame_range"),
            "syllables": len(row.get("syllables", [])),
            "phonation": not args.no_phonation,
        }
        real = analyze_audio(row["audio_path"], config, **common)
        synth = analyze_audio(synth_path, config, frame_range=None, syllables=common["syllables"],
                              phonation=not args.no_phonation)
        per_clip[clip_id] = {"real": real, "synth": synth,
                             "text": row.get("text", ""), "n_syllables": common["syllables"]}
        print(f"[{len(per_clip):3d}] {clip_id} · F0 {real['f0_median_hz']:.0f}→"
              f"{synth['f0_median_hz']:.0f} Hz · "
              f"rate {real['syllables_per_s']:.2f}→{synth['syllables_per_s']:.2f}",
              flush=True)

    summary = summarize(per_clip)
    result = {"manifest": args.manifest, "synth_dir": str(synth_dir), "clips": len(per_clip),
              "config": args.config, "per_clip": per_clip, "summary": summary,
              "notes": "Nhịp nghỉ đo bằng năng lượng (p90−30 dB, >=100 ms); HNR/jitter là proxy. "
                       "Chỉ so cặp cùng clip/text; không thay tai người."}
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    def fmt(value: Any) -> str:
        return "-" if value is None else (f"{value:.2f}" if isinstance(value, float) else str(value))

    print("\n| metric | real | synth | synth−real (median [CI95 mean]) |")
    print("|---|---:|---:|---|")
    for key in PAIR_KEYS:
        if key not in summary["real"]:
            continue
        diff = summary["synth_minus_real"][key]
        print(f"| {key} | {fmt(summary['real'][key])} | {fmt(summary['synth'][key])} | "
              f"{fmt(diff['median'])} [{fmt(diff['ci95_mean'][0])}, {fmt(diff['ci95_mean'][1])}] |")
    if "f0_median_semitones_synth_minus_real" in summary:
        semis = summary["f0_median_semitones_synth_minus_real"]
        print(f"\nF0 median synth−real: median {semis['median']:.2f} st "
              f"(mean {semis['mean']:.2f}, CI95 {semis['ci95_mean']}); "
              f"tỉ lệ clip synth cao hơn: {summary['f0_median_higher_frac']:.2f}")
    print(f"→ {out}")


if __name__ == "__main__":
    main()
