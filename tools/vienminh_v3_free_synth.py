#!/usr/bin/env python3
"""Sinh free-run WAV cho v3 (`v3_cfm_style`) đúng đường eval cũ (28/12/2026).

Khác `vifasttts synthesize`: không sharpen mel, không chuẩn hoá LUFS, không chunk/trim —
chỉ text → features → model (CFM NFE) → Vocos → WAV. Nhờ vậy so được với `free_wavs` của
`eval_acoustic` v2 (cùng cách sinh) trong `tools/vienminh_naturalness_audit.py`.

Chạy:
    .venv/bin/python tools/vienminh_v3_free_synth.py \
      --config configs/vienminh_v3_cfm.yaml \
      --checkpoint runs/acoustic_vienminh_v3_pilot/ckpt_2000.pt \
      --manifest data/.../holdout_dur_seg_slot4_nr95.jsonl \
      --out-dir artifacts/naturalness_2026_12_28/v3_ck2000_holdout --clips 60 --device mps
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import torch

from vifasttts.config import load_config
from vifasttts.data.dataset_v2 import STYLE_IDS
from vifasttts.device import resolve_device
from vifasttts.frontend.pipeline import parse_text
from vifasttts.frontend.vocab import ComponentVocabs
from vifasttts.infer import write_wav
from vifasttts.models.factory import ARCH_V3, arch_of_checkpoint, build_model, load_model_state
from vifasttts.models.istftnet import build_generator


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--config", default="configs/vienminh_v3_cfm.yaml")
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--clips", type=int, default=60)
    parser.add_argument("--device", default="auto")
    parser.add_argument("--speed", type=float, default=1.0)
    parser.add_argument("--nfe", type=int, default=None)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--f0-shift-st", type=float, default=None,
                        help="dịch register F0 (semitone), mặc định inference.f0_shift_st")
    parser.add_argument("--style", default=None, help="giang_phap|tra_loi (mặc định inference.style)")
    parser.add_argument("--gate-threshold", type=float, default=0.5,
                        help="ngưỡng pause gate (cao = ít khoảng nghỉ hơn)")
    parser.add_argument("--sharpen-alpha", type=float, default=0.0,
                        help="làm nét mel như runtime (1.5 = mặc định Synthesizer; 0 = raw)")
    parser.add_argument("--summary", default=None)
    args = parser.parse_args()

    config = load_config(args.config)
    device = torch.device(resolve_device(args.device))
    state = torch.load(args.checkpoint, map_location="cpu", weights_only=False)
    arch = arch_of_checkpoint(state if isinstance(state, dict) else {})
    if arch != ARCH_V3:
        raise SystemExit(f"tool này cần checkpoint {ARCH_V3}, nhận {arch!r}")
    vocabs = ComponentVocabs.default()
    sizes = [len(vocabs.onset), len(vocabs.medial), len(vocabs.nucleus), len(vocabs.coda),
             len(vocabs.tone), len(vocabs.boundary), len(vocabs.punctuation)]
    model = build_model(config, sizes, arch=ARCH_V3)
    load_model_state(model, state.get("model", state))
    f0_stats = state.get("f0_stats") if isinstance(state, dict) else None
    if f0_stats is not None:
        model.load_f0_stats(dict(f0_stats))
    model.to(device).eval()
    vocoder = build_generator(config.get("vocoder_training", {}), config["mel"]).to(device).eval()
    inference = config.get("inference", {})
    style_name = args.style or str(inference.get("style", "giang_phap"))
    if style_name not in STYLE_IDS:
        raise SystemExit(f"style không hợp lệ: {style_name!r} (dùng {sorted(STYLE_IDS)})")
    style_id = int(STYLE_IDS[style_name])
    nfe = int(args.nfe if args.nfe is not None else inference.get("flow_nfe", 8))
    f0_shift_st = float(args.f0_shift_st if args.f0_shift_st is not None
                        else inference.get("f0_shift_st", 0.0))
    speed = torch.tensor([float(args.speed)], dtype=torch.float32, device=device)
    style = torch.tensor([style_id], dtype=torch.long, device=device)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(line) for line in Path(args.manifest).read_text(encoding="utf-8").splitlines()
            if line.strip()][: args.clips]
    clips: list[dict] = []
    started = time.perf_counter()
    with torch.no_grad():
        for index, row in enumerate(rows):
            items = parse_text(str(row["text"]))
            if not items:
                continue
            features = torch.tensor([[vocabs.encode(item) for item in items]], dtype=torch.long,
                                    device=device)
            tick = time.perf_counter()
            outputs = model(features, speed=speed, style=style, flow_nfe=nfe,
                            flow_seed=int(args.seed) + index, f0_shift_st=f0_shift_st,
                            gate_threshold=args.gate_threshold)
            mel = outputs["mel"][0]
            if args.sharpen_alpha:
                from vifasttts.runtime.postprocess import sharpen_mel

                mel = sharpen_mel(mel, args.sharpen_alpha)
            waveform = vocoder(mel.unsqueeze(0))[0].detach().cpu()
            target = out_dir / f"{row.get('id', f'clip_{index}')}.wav"
            write_wav(target, waveform, int(config.get("sample_rate", 24000)))
            clips.append({"id": row.get("id", f"clip_{index}"), "wav": str(target),
                          "frames": int(outputs["mel"].size(1)),
                          "seconds": float(outputs["mel"].size(1) * config["mel"]["hop_length"]
                                           / config.get("sample_rate", 24000)),
                          "render_s": round(time.perf_counter() - tick, 3)})
            print(f"[v3free] {index + 1}/{len(rows)} {clips[-1]['id']} "
                  f"T={clips[-1]['frames']} {clips[-1]['seconds']:.2f}s "
                  f"({clips[-1]['render_s']:.2f}s)", flush=True)
    summary = {
        "config": args.config, "checkpoint": args.checkpoint, "manifest": args.manifest,
        "style": style_name, "nfe": nfe, "seed": args.seed, "speed": args.speed,
        "gate_threshold": args.gate_threshold,
        "sharpen_alpha": args.sharpen_alpha,
        "device": str(device), "clips": len(clips), "total_s": round(time.perf_counter() - started, 2),
        "rows": clips,
    }
    out_summary = Path(args.summary) if args.summary else out_dir / "synth_summary.json"
    out_summary.parent.mkdir(parents=True, exist_ok=True)
    out_summary.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[v3free] xong {len(clips)} clip → {out_dir} ({summary['total_s']}s)")


if __name__ == "__main__":
    main()
