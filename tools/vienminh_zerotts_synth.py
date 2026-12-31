#!/usr/bin/env python3
"""Sinh audio Viên Minh bằng ZeroTTS (zero-shot voice cloning, CPU ONNX).

Dùng để so với pipeline v2/Vocos/WORLD cũ: ZeroTTS clone giọng từ 10–30 s audio thật,
không cần train, không qua mel/Vocos/WORLD. Chạy bằng venv riêng có `zerotts`
(ví dụ `/Users/mps/dvchd/.venvs/zerotts/bin/python`) vì package này không nằm trong
`.venv` của repo.

Ví dụ:
    /Users/mps/dvchd/.venvs/zerotts/bin/python tools/vienminh_zerotts_synth.py \
      --reference artifacts/zerotts_2026_12_31/ref_teacher.wav \
      --voice-name thay_vienminh \
      --manifest artifacts/naturalness_2026_12_28/tmp/long10.jsonl \
      --out-dir artifacts/zerotts_2026_12_31/long10 --seed 0 --sample-rate 24000
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import soundfile as sf


def _load_rows(path: Path, clips: int | None) -> list[dict]:
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if clips is not None:
        rows = rows[:clips]
    return rows


def _resample_down(audio: np.ndarray, source_rate: int, target_rate: int) -> np.ndarray:
    """Hạ 48 kHz → 24 kHz bằng polyphase có lọc chống chồng phổ (resample_poly)."""
    if source_rate == target_rate:
        return audio
    from scipy.signal import resample_poly

    if source_rate % target_rate == 0:
        up, down = 1, source_rate // target_rate
    else:
        from math import gcd

        g = gcd(source_rate, target_rate)
        up, down = target_rate // g, source_rate // g
    return resample_poly(audio, up, down).astype(np.float32)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--reference", default=None,
                        help="audio thật để clone giọng (10–30 s); bỏ trống để dùng voice đã cài")
    parser.add_argument("--voice-name", default="thay_vienminh")
    parser.add_argument("--clips", type=int, default=None)
    parser.add_argument("--seed", type=int, default=0,
                        help="seed của utterance đầu; clip i dùng seed+i (np.random.seed)")
    parser.add_argument("--cfg-scale", type=float, default=1.0)
    parser.add_argument("--audio-temperature", type=float, default=0.8)
    parser.add_argument("--audio-topk", type=int, default=25)
    parser.add_argument("--audio-topp", type=float, default=0.95)
    parser.add_argument("--audio-repetition-penalty", type=float, default=1.2)
    parser.add_argument("--max-frames", type=int, default=1500)
    parser.add_argument("--sample-rate", type=int, default=24000,
                        help="tần số ghi WAV (ZeroTTS sinh 48 kHz; mặc định hạ 24 kHz PCM_16)")
    parser.add_argument("--text-norm", action="store_true",
                        help="chuẩn hoá số/ngày/viết tắt bằng normalize_vi_text trước khi đọc")
    parser.add_argument("--model", default="zeroweight-ai/ZeroTTS")
    args = parser.parse_args()

    from zerotts import ZeroTTS, normalize_vi_text

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = _load_rows(Path(args.manifest), args.clips)
    tts = ZeroTTS.from_pretrained(args.model)
    if args.reference:
        tts.clone_voice(args.reference, name=args.voice_name)
    voice = args.voice_name

    clips = []
    for index, row in enumerate(rows):
        rid = str(row.get("id", f"clip_{index:03d}"))
        text = str(row.get("text", "")).strip()
        if not text:
            continue
        if args.text_norm:
            text = normalize_vi_text(text)
        seed = int(args.seed) + index
        np.random.seed(seed)
        audio = tts.synthesize(
            text, voice=voice, cfg_scale=args.cfg_scale,
            audio_temperature=args.audio_temperature, audio_topk=args.audio_topk,
            audio_topp=args.audio_topp, audio_repetition_penalty=args.audio_repetition_penalty,
            max_frames=args.max_frames,
        )
        mono = np.asarray(audio, dtype=np.float32).reshape(-1)
        mono = _resample_down(mono, int(tts.sample_rate), int(args.sample_rate))
        peak = float(np.abs(mono).max()) if mono.size else 0.0
        if peak > 0.99:
            mono = mono * (0.99 / peak)
            peak = 0.99
        wav_path = out_dir / f"{rid}.wav"
        sf.write(str(wav_path), mono, int(args.sample_rate), subtype="PCM_16")
        clips.append({
            "id": rid, "wav": str(wav_path), "seed": seed,
            "duration_s": round(len(mono) / args.sample_rate, 3),
            "peak": round(peak, 4), "text": text,
        })
        print(f"[zt {index + 1}/{len(rows)}] {rid} {len(mono) / args.sample_rate:.2f}s peak {peak:.3f}", flush=True)

    summary = {
        "engine": "zerotts", "model": args.model, "reference": args.reference,
        "voice": voice, "manifest": args.manifest, "clips": len(clips),
        "seed": args.seed, "cfg_scale": args.cfg_scale,
        "audio_temperature": args.audio_temperature, "audio_topk": args.audio_topk,
        "audio_topp": args.audio_topp,
        "audio_repetition_penalty": args.audio_repetition_penalty,
        "sample_rate": args.sample_rate, "items": clips,
    }
    (out_dir / "zerotts_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1),
                                                  encoding="utf-8")
    print(f"xong {len(clips)} clip → {out_dir}")


if __name__ == "__main__":
    main()
