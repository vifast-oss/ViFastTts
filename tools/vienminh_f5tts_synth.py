#!/usr/bin/env python3
"""Sinh audio Viên Minh bằng F5-TTS ViVoice (zero-shot, reference audio+text, CPU/MPS).

Dùng code trong `artifacts/f5tts_2026_12_31/space` (bản Space mới, model 6000h);
chạy bằng venv riêng `/Users/mps/dvchd/.venvs/f5tts/bin/python`. Khác ZeroTTS:
F5 nhận cả audio+text tham chiếu nên bắt được một phần ngữ điệu, và có `speed`
để điều chỉnh độ dài (speed<1 = đọc chậm hơn). Không ghi đè thư viện trong `.venv`.

Lưu ý quan trọng (phát hiện 31/12/2026 tối): F5 có thể sinh **vài giây im lặng đầu/cuối**
(đo trên 0004: 2,0 s; QA0016: 3,3 s). Vì vậy tool cắt im lặng đầu/cuối trước khi lưu, và
với `--target-rate` (thử nghiệm) thì căn `speed` theo **độ dài phần nói sau khi cắt** (cần
`--passes 2`). Thực đo cho thấy F5 hay bù độ dài bằng im lặng nên `speed` không đáng tin;
production dùng `--speed 1.0` + `--pause-policy B`: sau khi cắt biên, **giãn các nhịp nghỉ
hiện có** (>= 0,05 s) để tiến gần pause của thầy (không chèn giữa chữ, không đổi nội dung).
Thời lượng trong summary là thời lượng sau khi cắt/giãn; `speed_history` ghi các lượt.

Ví dụ:
    /Users/mps/dvchd/.venvs/f5tts/bin/python tools/vienminh_f5tts_synth.py \
      --ref-audio data/vienminh/new_audio_nr95_holdout/jsJx1mHbDS0_0005.wav \
      --ref-text "hai buổi nữa nhưng mà tại vì mấy tuần tới đó là thầy đi Phật sự ở các tỉnh" \
      --manifest artifacts/naturalness_2026_12_28/tmp/long10.jsonl \
      --out-dir artifacts/f5tts_2026_12_31/long10 --target-rate 2.65 --seed 0
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

_ROOT = Path(__file__).resolve().parents[1]
_DEFAULT_CODE = _ROOT / "artifacts/f5tts_2026_12_31/space"
_DEFAULT_CKPT = _ROOT / "artifacts/f5tts_2026_12_31/model/model_last_6000h.pt"
_DEFAULT_VOCAB = _ROOT / "artifacts/f5tts_2026_12_31/model/config_6000h.json"


def _load_rows(path: Path, clips: int | None) -> list[dict]:
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return rows[:clips] if clips is not None else rows


def _trim_silence(
    mono: np.ndarray,
    sample_rate: int,
    threshold_db: float = -50.0,
    keep_ms: float = 50.0,
    fade_ms: float = 10.0,
) -> tuple[np.ndarray, float, float]:
    """Cắt im lặng đầu/cuối (F5 hay đệm vài giây) + fade ngắn; trả audio, lead_s, tail_s.

    Ngưỡng -50 dB RMS (20 ms/frame) an toàn cho F5: im lặng của F5 ~-83 dB, tiếng nói
    ~-20 dB. Giữ `keep_ms` mỗi đầu để không cắt mất phụ âm/nhịp thở; fade 10 ms tránh lách tách.
    """
    if mono.size == 0 or sample_rate <= 0:
        return mono, 0.0, 0.0
    frame = max(1, round(0.02 * sample_rate))
    hop = max(1, frame // 2)
    if len(mono) < frame:
        return mono, 0.0, 0.0
    count = 1 + (len(mono) - frame) // hop
    idx = np.arange(count)[:, None] * hop + np.arange(frame)[None, :]
    frames = mono[idx].astype(np.float64)
    db = 20.0 * np.log10(np.sqrt(np.mean(frames**2, axis=1) + 1e-12))
    peak_db = 20.0 * np.log10(float(np.max(np.abs(mono))) + 1e-12)
    thr = max(threshold_db, peak_db - 60.0)
    voiced = np.flatnonzero(db >= thr)
    if voiced.size == 0:
        return mono, 0.0, 0.0
    first = int(voiced[0]) * hop
    last = int(voiced[-1]) * hop + frame
    keep = round(keep_ms * sample_rate / 1000.0)
    start = max(0, first - keep)
    end = min(len(mono), last + keep)
    out = mono[start:end].astype(np.float32, copy=True)
    fade = min(round(fade_ms * sample_rate / 1000.0), len(out) // 2)
    if fade > 0:
        ramp = np.linspace(0.0, 1.0, fade, dtype=np.float32)
        out[:fade] *= ramp
        out[-fade:] *= ramp[::-1]
    return out, start / sample_rate, (len(mono) - end) / sample_rate


def _next_speed_for_target(
    current_speed: float,
    measured_s: float,
    target_s: float,
    min_speed: float = 0.45,
    max_speed: float = 1.35,
) -> float:
    """Speed cho lượt sau: F5 gần như tỉ lệ nghịch độ dài phần nói với speed."""
    if measured_s <= 0 or target_s <= 0:
        return current_speed
    return float(np.clip(current_speed * measured_s / target_s, min_speed, max_speed))


def _frame_db(mono: np.ndarray, sample_rate: int) -> np.ndarray:
    """RMS dB theo frame, cùng cách đo với `tools/vienminh_naturalness_audit.py`."""
    frame = max(1, round(0.0426667 * sample_rate))
    hop = max(1, round(0.0106667 * sample_rate))
    padded = np.pad(mono, (frame // 2, frame // 2), mode="reflect")
    count = 1 + len(mono) // hop
    idx = np.arange(count)[:, None] * hop + np.arange(frame)[None, :]
    frames = padded[idx].astype(np.float64)
    rms = np.sqrt(np.mean(frames**2, axis=1) + 1e-12)
    return (20.0 * np.log10(rms)).astype(np.float32)


def _expand_pauses(
    mono: np.ndarray, sample_rate: int, policy: str = "B", min_gap_s: float = 0.05,
) -> tuple[np.ndarray, float, int]:
    """Giãn các khoảng lặng nội bộ đã có (>= min_gap_s) bằng cách chèn zero vào giữa.

    Chỉ chèn trong khoảng lặng sẵn có nên không thay đổi chữ/phụ âm. Policy B khớp
    pause tổng/thời lượng thật tốt nhất trên long20 (9,39 s, pause 3,49 s, rate 2,93).
    """
    if mono.size == 0 or policy == "none":
        return mono, 0.0, 0
    funcs = {
        "A": lambda g: max(g, 0.15) + 0.20,
        "B": lambda g: max(g, 0.20) + 0.30,
        "C": lambda g: max(g, 0.18) + 0.25,
        # D: nhẹ — chỉ nâng gap ngắn qua ngưỡng 100 ms và cộng 50 ms mọi gap
        "D": lambda g: max(g, 0.10) + 0.05,
        # E: mạnh cho giảng dài — như B nhưng cộng thêm 0,20 s mỗi gap hiện có
        "E": lambda g: max(g, 0.20) + 0.50,
    }
    if policy not in funcs:
        raise ValueError(f"pause policy không hợp lệ: {policy}")
    hop = max(1, round(0.0106667 * sample_rate))
    db = _frame_db(mono, sample_rate)
    p90 = float(np.percentile(db, 90))
    speech = db > (p90 - 30.0)
    idx = np.flatnonzero(speech)
    if idx.size == 0:
        return mono, 0.0, 0
    first, last = int(idx[0]), int(idx[-1]) + 1
    gaps: list[tuple[int, int, float]] = []
    start = None
    for i in range(first, last):
        if not speech[i] and start is None:
            start = i
        elif speech[i] and start is not None:
            dur = (i - start) * hop / sample_rate
            if dur >= min_gap_s:
                gaps.append((start * hop, i * hop, dur))
            start = None
    if not gaps:
        return mono, 0.0, 0
    parts = []
    pos = 0
    added = 0.0
    for s, e, g in gaps:
        parts.append(mono[pos:e])
        new_g = funcs[policy](g)
        if new_g > g:
            parts.append(np.zeros(round((new_g - g) * sample_rate), dtype=np.float32))
            added += new_g - g
        pos = e
    parts.append(mono[pos:])
    return np.concatenate(parts).astype(np.float32), added, len(gaps)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--ref-audio", required=True)
    parser.add_argument("--ref-text", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--clips", type=int, default=None)
    parser.add_argument("--speed", type=float, default=0.8,
                        help="F5 speed (<1 = chậm/dài hơn; 0.8 = dài hơn 25 phần trăm); "
                             "bị bỏ qua nếu có --target-rate")
    parser.add_argument("--target-rate", type=float, default=None,
                        help="THỬ NGHIỆM: từ/giây mong muốn trên phần nói sau khi cắt im lặng; "
                             "tự chỉnh speed qua --passes lượt sinh (F5 có thể bù bằng im lặng "
                             "nên không đảm bảo; production dùng --speed 1.0 + pause-policy B)")
    parser.add_argument("--initial-speed", type=float, default=1.0,
                        help="speed lượt 1 khi dùng --target-rate")
    parser.add_argument("--passes", type=int, default=1,
                        help="số lượt sinh mỗi clip khi dùng --target-rate (1 = không căn lại)")
    parser.add_argument("--min-speed", type=float, default=0.45)
    parser.add_argument("--max-speed", type=float, default=1.35)
    parser.add_argument("--no-trim", action="store_true",
                        help="không cắt im lặng đầu/cuối (mặc định có cắt)")
    parser.add_argument("--trim-threshold-db", type=float, default=-50.0)
    parser.add_argument("--keep-silence-ms", type=float, default=50.0)
    parser.add_argument("--pause-policy", choices=("none", "A", "B", "C", "D", "E"), default="B",
                        help="giãn nhịp nghỉ nội bộ sau khi cắt biên (B = khuyến nghị cho giảng dài; "
                             "D = nhẹ, chỉ cộng ~50 ms; none = tắt)")
    parser.add_argument("--nfe-step", type=int, default=32)
    parser.add_argument("--cfg-strength", type=float, default=2.0)
    parser.add_argument("--seed", type=int, default=0,
                        help="seed utterance đầu; clip i dùng seed+i")
    parser.add_argument("--code-dir", default=str(_DEFAULT_CODE))
    parser.add_argument("--checkpoint", default=str(_DEFAULT_CKPT))
    parser.add_argument("--vocab-file", default=str(_DEFAULT_VOCAB))
    parser.add_argument("--model-config", default="F5TTS_Base",
                        help="chỉ ghi vào summary (kiến trúc F5TTS_Base cố định)")
    args = parser.parse_args()
    if args.target_rate is not None and args.target_rate <= 0:
        raise SystemExit("--target-rate phải > 0")

    # Bắt buộc chèn code Space TRƯỚC khi import f5_tts (bản repo cũ cho output rác).
    code_dir = str(Path(args.code_dir).resolve())
    if code_dir not in sys.path:
        sys.path.insert(0, code_dir)
    import torch
    from f5_tts.infer.utils_infer import (
        infer_process,
        load_model,
        load_vocoder,
        preprocess_ref_audio_text,
    )
    from f5_tts.model import DiT

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = _load_rows(Path(args.manifest), args.clips)
    vocoder = load_vocoder()
    model = load_model(
        DiT,
        {"dim": 1024, "depth": 22, "heads": 16, "ff_mult": 2, "text_dim": 512, "conv_layers": 4},
        ckpt_path=args.checkpoint, vocab_file=args.vocab_file,
    )
    ref_audio, ref_text = preprocess_ref_audio_text(args.ref_audio, args.ref_text)

    clips = []
    for index, row in enumerate(rows):
        rid = str(row.get("id", f"clip_{index:03d}"))
        text = str(row.get("text", "")).strip()
        if not text:
            continue
        seed = int(args.seed) + index
        target_s = len(text.split()) / float(args.target_rate) if args.target_rate else None
        speed = float(args.initial_speed) if args.target_rate else float(args.speed)
        passes = max(1, int(args.passes)) if args.target_rate else 1
        history: list[dict] = []
        mono = np.zeros(0, dtype=np.float32)
        sample_rate = 24000
        for pass_index in range(passes):
            torch.manual_seed(seed)
            np.random.seed(seed)
            wave, sample_rate, _ = infer_process(
                ref_audio, ref_text.lower(), text.lower(), model, vocoder,
                speed=speed, nfe_step=args.nfe_step, cfg_strength=args.cfg_strength,
            )
            raw = np.asarray(wave, dtype=np.float32).reshape(-1)
            if args.no_trim:
                mono, lead_s, tail_s = raw, 0.0, 0.0
            else:
                mono, lead_s, tail_s = _trim_silence(
                    raw, int(sample_rate), threshold_db=args.trim_threshold_db,
                    keep_ms=args.keep_silence_ms,
                )
            dur = len(mono) / sample_rate
            history.append({
                "pass": pass_index + 1, "speed": round(speed, 4),
                "trimmed_duration_s": round(dur, 3),
                "lead_s": round(lead_s, 3), "tail_s": round(tail_s, 3),
            })
            if target_s is not None and pass_index < passes - 1:
                new_speed = _next_speed_for_target(
                    speed, dur, target_s, args.min_speed, args.max_speed,
                )
                print(f"  [f5 {rid}] pass {pass_index + 1}: speed {speed:.3f} -> "
                      f"{dur:.2f}s (đích {target_s:.2f}s, speed sau {new_speed:.3f})", flush=True)
                speed = new_speed
            else:
                break
        if args.pause_policy != "none":
            mono, pause_added, pause_gaps = _expand_pauses(mono, int(sample_rate), args.pause_policy)
        else:
            pause_added, pause_gaps = 0.0, 0
        peak = float(np.abs(mono).max()) if mono.size else 0.0
        if peak > 0.99:
            mono = mono * (0.99 / peak)
            peak = 0.99
        wav_path = out_dir / f"{rid}.wav"
        sf.write(str(wav_path), mono, int(sample_rate), subtype="PCM_16")
        clips.append({
            "id": rid, "wav": str(wav_path), "seed": seed,
            "speed_used": round(speed, 4),
            "speed_history": history,
            "duration_s": round(len(mono) / sample_rate, 3), "peak": round(peak, 4), "text": text,
            "pause_policy": args.pause_policy, "pause_added_s": round(pause_added, 3),
            "pause_gaps": pause_gaps,
        })
        print(f"[f5 {index + 1}/{len(rows)}] {rid} {len(mono) / sample_rate:.2f}s "
              f"speed {speed:.2f} peak {peak:.3f} "
              f"(cắt {history[-1]['lead_s']:.2f}/{history[-1]['tail_s']:.2f}s, "
              f"pause +{pause_added:.2f}s/{pause_gaps} gap)", flush=True)

    summary = {
        "engine": "f5-tts-vivoice-6000h", "checkpoint": args.checkpoint, "vocab_file": args.vocab_file,
        "code_dir": code_dir, "ref_audio": args.ref_audio, "ref_text": ref_text,
        "manifest": args.manifest, "clips": len(clips), "seed": args.seed, "speed": args.speed,
        "target_rate": args.target_rate,
        "nfe_step": args.nfe_step, "cfg_strength": args.cfg_strength, "items": clips,
        "trim_silence": not args.no_trim, "trim_threshold_db": args.trim_threshold_db,
        "keep_silence_ms": args.keep_silence_ms, "speed_passes": args.passes,
        "initial_speed": args.initial_speed, "min_speed": args.min_speed,
        "max_speed": args.max_speed, "pause_policy": args.pause_policy,
    }
    (out_dir / "f5_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"xong {len(clips)} clip → {out_dir}")


if __name__ == "__main__":
    main()
