#!/usr/bin/env python3
"""Sinh audio Viên Minh bằng VieNeu-TTS v3 Turbo (zero-shot, ONNX CPU, 48 kHz).

VieNeu v3 Turbo (Apache-2.0) nhận 3–10 s audio mẫu để clone giọng, có denoise reference
và tự chèn khoảng nghỉ theo dấu câu. Tool này ghi WAV 24 kHz PCM_16 (cùng chuẩn với F5/
ZeroTTS để chấm công bằng), cắt im lặng biên và có thể giãn nhịp nghỉ như F5.

Dùng `.venv/bin/python` của repo (package `vieneu` đã cài trong .venv).

Ví dụ:
    .venv/bin/python tools/vienminh_vieneu_synth.py \
      --manifest artifacts/naturalness_2026_12_28/tmp/long5.jsonl \
      --reference artifacts/zerotts_2026_12_31/ref_teacher_0005_0006.wav \
      --out-dir artifacts/vieneu_2027_01_01/long5_ref_denoise --seed 0
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))
from vienminh_f5tts_synth import _expand_pauses, _trim_silence


def _load_rows(path: Path, clips: int | None) -> list[dict]:
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return rows[:clips] if clips is not None else rows


def _resample(audio: np.ndarray, source_rate: int, target_rate: int) -> np.ndarray:
    """Hạ 48 kHz → 24 kHz bằng polyphase có lọc chống chồng phổ."""
    if source_rate == target_rate:
        return np.asarray(audio, dtype=np.float32)
    from scipy.signal import resample_poly

    if source_rate % target_rate == 0:
        up, down = 1, source_rate // target_rate
    else:
        from math import gcd

        g = gcd(source_rate, target_rate)
        up, down = target_rate // g, source_rate // g
    return resample_poly(np.asarray(audio, dtype=np.float64), up, down).astype(np.float32)


def _seed_all(seed: int) -> None:
    """ONNX CPU lấy mẫu bằng `np.random.choice`; seed từng clip để tái lập."""
    random.seed(seed)
    np.random.seed(seed)
    try:
        import torch

        torch.manual_seed(seed)
    except ImportError:
        pass


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--reference", default=None, help="audio thật để clone giọng (3–10 s lý tưởng)")
    parser.add_argument("--voice", default=None, help="tên giọng preset của VieNeu (bỏ trống khi clone)")
    parser.add_argument("--clips", type=int, default=None)
    parser.add_argument("--seed", type=int, default=0, help="seed clip đầu; clip i dùng seed+i")
    parser.add_argument("--sample-rate", type=int, default=24000)
    parser.add_argument("--device", default="auto")
    parser.add_argument("--backend", default="auto", choices=("auto", "onnx", "pytorch"))
    parser.add_argument("--precision", default="fp32", choices=("fp32", "int8"),
                        help="chỉ cho ONNX/CPU: fp32 (chất lượng tối đa) hoặc int8")
    parser.add_argument("--threads", type=int, default=0)
    parser.add_argument("--denoise", action=argparse.BooleanOptionalAction, default=True,
                        help="VieNeu denoise làm sạch audio reference trước khi clone")
    parser.add_argument("--use-ref-codes", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--temperature", type=float, default=0.8)
    parser.add_argument("--top-k", type=int, default=25)
    parser.add_argument("--top-p", type=float, default=0.95)
    parser.add_argument("--repetition-penalty", type=float, default=1.2)
    parser.add_argument("--max-new-frames", type=int, default=1500)
    parser.add_argument("--max-chars", type=int, default=256)
    parser.add_argument("--silence-p", type=float, default=0.15)
    parser.add_argument("--apply-watermark", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--trim-silence", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--trim-threshold-db", type=float, default=-50.0)
    parser.add_argument("--keep-silence-ms", type=float, default=50.0)
    parser.add_argument("--pause-policy", choices=("none", "A", "B", "C", "D"), default="none",
                        help="giãn nhịp nghỉ nội bộ sau khi cắt biên (mặc định none: giữ nhịp gốc)")
    args = parser.parse_args()
    if not args.reference and not args.voice:
        parser.error("cần --reference hoặc --voice")

    from vieneu import Vieneu

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = _load_rows(Path(args.manifest), args.clips)
    tts = Vieneu(
        mode="v3turbo", device=args.device, backend=args.backend,
        precision=args.precision, threads=args.threads,
    )
    voice = args.voice
    if args.reference:
        voice = "thay_vienminh"
        tts.add_voice(voice, args.reference, denoise=args.denoise, use_ref_codes=args.use_ref_codes)

    clips = []
    for index, row in enumerate(rows):
        rid = str(row.get("id", f"clip_{index:03d}"))
        text = str(row.get("text", "")).strip()
        if not text:
            continue
        seed = int(args.seed) + index
        _seed_all(seed)
        audio = tts.infer(
            text, voice=voice, denoise=args.denoise, use_ref_codes=args.use_ref_codes,
            temperature=args.temperature, top_k=args.top_k, top_p=args.top_p,
            repetition_penalty=args.repetition_penalty, max_new_frames=args.max_new_frames,
            max_chars=args.max_chars, silence_p=args.silence_p,
            apply_watermark=args.apply_watermark,
        )
        source_sr = int(tts.sample_rate)
        mono = _resample(np.asarray(audio, dtype=np.float32).reshape(-1), source_sr, args.sample_rate)
        lead_s = tail_s = 0.0
        if args.trim_silence:
            mono, lead_s, tail_s = _trim_silence(
                mono, args.sample_rate, threshold_db=args.trim_threshold_db,
                keep_ms=args.keep_silence_ms,
            )
        pause_added, pause_gaps = 0.0, 0
        if args.pause_policy != "none":
            mono, pause_added, pause_gaps = _expand_pauses(mono, args.sample_rate, args.pause_policy)
        peak = float(np.abs(mono).max()) if mono.size else 0.0
        if peak > 0.99:
            mono = mono * (0.99 / peak)
            peak = 0.99
        wav_path = out_dir / f"{rid}.wav"
        sf.write(str(wav_path), mono, args.sample_rate, subtype="PCM_16")
        clips.append({
            "id": rid, "wav": str(wav_path), "seed": seed,
            "duration_s": round(len(mono) / args.sample_rate, 3), "peak": round(peak, 4),
            "text": text, "lead_s": round(lead_s, 3), "tail_s": round(tail_s, 3),
            "pause_policy": args.pause_policy, "pause_added_s": round(pause_added, 3),
            "pause_gaps": pause_gaps,
        })
        print(
            f"[vieneu {index + 1}/{len(rows)}] {rid} {len(mono) / args.sample_rate:.2f}s "
            f"peak {peak:.3f} (cắt {lead_s:.2f}/{tail_s:.2f}s, pause +{pause_added:.2f}s/{pause_gaps} gap)",
            flush=True,
        )

    summary = {
        "engine": "vieneu-v3turbo", "reference": args.reference, "voice": voice,
        "denoise": args.denoise, "use_ref_codes": args.use_ref_codes,
        "manifest": args.manifest, "clips": len(clips), "seed": args.seed,
        "sample_rate": args.sample_rate, "precision": args.precision,
        "temperature": args.temperature, "top_k": args.top_k, "top_p": args.top_p,
        "repetition_penalty": args.repetition_penalty, "silence_p": args.silence_p,
        "apply_watermark": args.apply_watermark, "trim_silence": args.trim_silence,
        "pause_policy": args.pause_policy, "items": clips,
    }
    (out_dir / "vieneu_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8",
    )
    print(f"xong {len(clips)} clip → {out_dir}")


if __name__ == "__main__":
    main()
