#!/usr/bin/env python3
"""Sinh giọng Viên Minh bằng OmniVoice (thí nghiệm E, vòng 10/2026).

Mô hình: ``splendor1811/omnivoice-vietnamese`` (OmniVoice 775M fine-tune tiếng Việt
trên Dolly-Audio 1.000 h). Dùng reference 3–10 s + transcript, hoặc voice prompt đã
mã hoá sẵn. Mặc định bản thí nghiệm: 64 bước, guidance 1.5, duration theo bản thật
(nếu manifest có ``frame_range``), MPS float16 nhưng **load trên CPU rồi chuyển MPS**
(vì load thẳng lên MPS có thể segfault trên máy này).

Cảnh báo: dataset Dolly-Audio là CC-BY-NC-SA-4.0 (nghiên cứu/phi thương mại); chỉ
dùng nội bộ/nghe thử, không dùng thương mại khi chưa có phép.

Ví dụ::

    .venv/bin/python tools/vienminh_omnivoice_synth.py \\
      --ref artifacts/omnivoice_2027_01_01/ref_long_0027.wav \\
      --ref-text artifacts/omnivoice_2027_01_01/ref_long_0027.txt \\
      --manifest data/.../holdout_long_nr95.jsonl --clips 20 \\
      --out-dir artifacts/omnivoice_2027_01_01/full20_long_g15_s64_ref0027 \\
      --duration-real --num-step 64 --guidance 1.5
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import soundfile as sf
import torch


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--model", default="splendor1811/omnivoice-vietnamese", help="HF model id hoặc đường dẫn local")
    parser.add_argument("--ref", required=True, help="WAV reference 3–10 s (đã cắt/normalize)")
    parser.add_argument("--ref-text", required=True, help="File transcript khớp reference")
    parser.add_argument("--manifest", required=True, help="JSONL có id + text (+ frame_range nếu --duration-real)")
    parser.add_argument("--clips", type=int, default=5, help="Số dòng đầu của manifest")
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--device", default="mps")
    parser.add_argument("--dtype", choices=("float16", "bfloat16", "float32"), default="float16")
    parser.add_argument("--num-step", type=int, default=64)
    parser.add_argument("--guidance", type=float, default=1.5)
    parser.add_argument("--language", default="vietnamese")
    parser.add_argument("--speed", type=float, default=None, help="Tốc độ (None = mặc định model)")
    parser.add_argument("--duration-real", action="store_true", help="Lấy duration từ frame_range*256/24000")
    parser.add_argument("--duration-scale", type=float, default=1.0)
    parser.add_argument("--seed", type=int, default=None, help="Seed cho từng clip: seed+i")
    parser.add_argument("--position-temperature", type=float, default=5.0)
    parser.add_argument("--t-shift", type=float, default=0.1)
    parser.add_argument("--no-denoise", action="store_true", help="Bỏ token <|denoise|> (mặc định có)")
    parser.add_argument("--direct-mps-load", action="store_true", help="Load thẳng lên device (mặc định load CPU rồi move để tránh segfault MPS)")
    return parser


def _load_model(args: argparse.Namespace):
    from omnivoice import OmniVoice

    dtype = {"float16": torch.float16, "bfloat16": torch.bfloat16, "float32": torch.float32}[args.dtype]
    if args.device == "cpu" or args.direct_mps_load:
        return OmniVoice.from_pretrained(args.model, device_map=args.device, dtype=dtype)
    model = OmniVoice.from_pretrained(args.model, device_map="cpu", dtype=dtype)
    return model.to(args.device)


def main() -> int:
    args = build_parser().parse_args()
    from omnivoice import OmniVoiceGenerationConfig

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    model = _load_model(args)
    print(f"loaded model in {time.time() - t0:.1f}s", flush=True)
    ref_text = Path(args.ref_text).read_text(encoding="utf-8").strip()
    t0 = time.time()
    prompt = model.create_voice_clone_prompt(ref_audio=args.ref, ref_text=ref_text)
    print(f"prompt in {time.time() - t0:.1f}s", flush=True)
    cfg = OmniVoiceGenerationConfig(
        num_step=args.num_step,
        guidance_scale=args.guidance,
        position_temperature=args.position_temperature,
        t_shift=args.t_shift,
        denoise=not args.no_denoise,
    )
    rows = [json.loads(line) for line in Path(args.manifest).read_text(encoding="utf-8").splitlines() if line.strip()][:args.clips]
    for idx, row in enumerate(rows):
        t0 = time.time()
        if args.seed is not None:
            torch.manual_seed(args.seed + idx)
            if args.device == "mps":
                torch.mps.manual_seed(args.seed + idx)
        duration = None
        if args.duration_real and row.get("frame_range"):
            duration = round((row["frame_range"][1] - row["frame_range"][0]) * 256 / 24000 * args.duration_scale, 2)
        audio = model.generate(
            text=row["text"],
            language=args.language,
            voice_clone_prompt=prompt,
            generation_config=cfg,
            speed=args.speed,
            duration=duration,
        )
        y = np.asarray(audio[0], dtype=np.float32).reshape(-1)
        path = out_dir / f"{row['id']}.wav"
        sf.write(str(path), y, 24000, subtype="PCM_16")
        print(f"[{idx + 1}/{len(rows)}] {row['id']} dur {len(y) / 24000:.2f}s peak {np.abs(y).max():.3f} gen {time.time() - t0:.1f}s", flush=True)
    print(f"xong {len(rows)} → {out_dir}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
