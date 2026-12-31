#!/usr/bin/env python3
"""Sinh audio Viên Minh bằng F5-TTS ViVoice (zero-shot, reference audio+text, CPU/MPS).

Dùng code trong `artifacts/f5tts_2026_12_31/space` (bản Space mới, model 6000h);
chạy bằng venv riêng `/Users/mps/dvchd/.venvs/f5tts/bin/python`. Khác ZeroTTS:
F5 nhận cả audio+text tham chiếu nên bắt được một phần ngữ điệu, và có `speed`
để điều chỉnh độ dài (speed<1 = đọc chậm hơn). Không ghi đè thư viện trong `.venv`.

Ví dụ:
    /Users/mps/dvchd/.venvs/f5tts/bin/python tools/vienminh_f5tts_synth.py \
      --ref-audio data/vienminh/new_audio_nr95_holdout/jsJx1mHbDS0_0005.wav \
      --ref-text "hai buổi nữa nhưng mà tại vì mấy tuần tới đó là thầy đi Phật sự ở các tỉnh" \
      --manifest artifacts/naturalness_2026_12_28/tmp/long10.jsonl \
      --out-dir artifacts/f5tts_2026_12_31/long10 --speed 0.8 --seed 0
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


def _speed_for_target_rate(
    text: str,
    ref_frames: int,
    ref_bytes: int,
    frames_per_s: float,
    target_rate: float,
    min_speed: float = 0.65,
    max_speed: float = 1.35,
) -> float:
    """Tính speed F5 cho câu để đạt `target_rate` âm tiết/giây.

    Công thức độ dài của F5 tính theo byte UTF-8 (dấu tiếng Việt làm câu dài ra);
    vì vậy phải ước lượng độ dài ở speed 1 rồi chia cho thời lượng mục tiêu.
    """
    target_duration = len(text.split()) / float(target_rate)
    gen_bytes = len(text.lower().encode("utf-8"))
    predicted_at_1 = (ref_frames * gen_bytes / max(ref_bytes, 1)) / frames_per_s * 0.984
    return float(np.clip(predicted_at_1 / target_duration, min_speed, max_speed))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--ref-audio", required=True)
    parser.add_argument("--ref-text", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--clips", type=int, default=None)
    parser.add_argument("--speed", type=float, default=0.8,
                        help="F5 speed (<1 = chậm/dài hơn; 0.8 = dài hơn 25 phần trăm)")
    parser.add_argument("--target-rate", type=float, default=None,
                        help="ít nhất một câu; tự tính speed theo tốc độ từ/clip (từ/giây) "
                             "thay cho --speed cố định")
    parser.add_argument("--min-speed", type=float, default=0.65)
    parser.add_argument("--max-speed", type=float, default=1.35)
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

    # Bắt buộc chèn code Space TRƯỚC khi import f5_tts (bản repo cũ cho output rác).
    code_dir = str(Path(args.code_dir).resolve())
    if code_dir not in sys.path:
        sys.path.insert(0, code_dir)
    import f5_tts.infer.utils_infer as _ui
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
    # Độ dài dự kiến của F5 theo công thức trong infer_batch_process (tính theo byte UTF-8
    # của text — vì vậy dấu tiếng Việt làm câu dài ra; ta bù lại bằng speed).
    _hop = int(getattr(_ui, "hop_length", 256))
    _sr = int(getattr(_ui, "target_sample_rate", 24000))
    _ref_wave, _ = sf.read(ref_audio, dtype="float32")
    _ref_frames = len(_ref_wave) // _hop
    _ref_bytes = max(len(ref_text.encode("utf-8")), 1)
    _frames_per_s = _sr / _hop

    clips = []
    for index, row in enumerate(rows):
        rid = str(row.get("id", f"clip_{index:03d}"))
        text = str(row.get("text", "")).strip()
        if not text:
            continue
        seed = int(args.seed) + index
        speed = float(args.speed)
        if args.target_rate:
            speed = _speed_for_target_rate(
                text, _ref_frames, _ref_bytes, _frames_per_s,
                float(args.target_rate), args.min_speed, args.max_speed,
            )
        torch.manual_seed(seed)
        np.random.seed(seed)
        wave, sample_rate, _ = infer_process(
            ref_audio, ref_text.lower(), text.lower(), model, vocoder,
            speed=speed, nfe_step=args.nfe_step, cfg_strength=args.cfg_strength,
        )
        mono = np.asarray(wave, dtype=np.float32).reshape(-1)
        peak = float(np.abs(mono).max()) if mono.size else 0.0
        if peak > 0.99:
            mono = mono * (0.99 / peak)
            peak = 0.99
        wav_path = out_dir / f"{rid}.wav"
        sf.write(str(wav_path), mono, int(sample_rate), subtype="PCM_16")
        clips.append({
            "id": rid, "wav": str(wav_path), "seed": seed,
            "speed_used": round(speed, 4),
            "duration_s": round(len(mono) / sample_rate, 3), "peak": round(peak, 4), "text": text,
        })
        print(f"[f5 {index + 1}/{len(rows)}] {rid} {len(mono) / sample_rate:.2f}s "
              f"speed {speed:.2f} peak {peak:.3f}", flush=True)

    summary = {
        "engine": "f5-tts-vivoice-6000h", "checkpoint": args.checkpoint, "vocab_file": args.vocab_file,
        "code_dir": code_dir, "ref_audio": args.ref_audio, "ref_text": ref_text,
        "manifest": args.manifest, "clips": len(clips), "seed": args.seed, "speed": args.speed,
        "target_rate": args.target_rate,
        "nfe_step": args.nfe_step, "cfg_strength": args.cfg_strength, "items": clips,
    }
    (out_dir / "f5_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"xong {len(clips)} clip → {out_dir}")


if __name__ == "__main__":
    main()
