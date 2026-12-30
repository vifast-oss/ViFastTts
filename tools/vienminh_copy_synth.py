#!/usr/bin/env python3
"""Copy-synthesis thật→Vocos cho manifest segment (cắt `frame_range`).

Dùng để tách "lỗi do acoustic model" khỏi "lỗi do vocoder": cho mel **thật** qua
Vocos, ghi WAV cùng id để `tools/vienminh_naturalness_audit.py` chấm real vs copy.
Khác `tools/eval_vocoder.py` (chạy nguyên file audio, không cắt `frame_range`).

Ví dụ:
    .venv/bin/python tools/vienminh_copy_synth.py \
      --config runs/acoustic_vienminh_clean_nr95/resolved_config.json \
      --manifest data/vienminh/new_prepare_input_19_clean/manifests/holdout_dur_seg_slot4_nr95.jsonl \
      --cache-dir cache/vienminh_19_nr95_full \
      --clips 60 --device cpu --out-dir artifacts/naturalness_2026_12_28/copy_synth
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import torch

from vifasttts.config import load_config
from vifasttts.data.dataset_v2 import SlotDataset
from vifasttts.data.features import canonical_mel_config, verify_mel_hash
from vifasttts.infer import write_wav
from vifasttts.models.istftnet import build_generator, load_generator_state
from vifasttts.runtime.postprocess import sharpen_mel


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--config", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--cache-dir", default="")
    parser.add_argument("--clips", type=int, default=60)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--sharpen", type=float, default=0.0,
                        help="alpha làm nét mel z (0 = không làm nét, giống free-run eval)")
    parser.add_argument("--vocoder-checkpoint", default=None,
                        help="checkpoint vocoder thay cho Vocos pretrained (A/B fine-tune)")
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args()

    config = load_config(args.config)
    mel_config = canonical_mel_config(config)
    # SlotDataset cần f0_stats cho targets; không dùng target ở đây nhưng constructor cần đủ.
    f0_stats = json.loads(Path(config["f0_stats_path"]).read_text(encoding="utf-8"))
    dataset = SlotDataset(args.manifest, config, f0_stats, cache_dir=args.cache_dir)
    generator = build_generator(config.get("vocoder_training", {}), mel_config)
    if args.vocoder_checkpoint:
        state = torch.load(args.vocoder_checkpoint, map_location="cpu", weights_only=False)
        verify_mel_hash(state, mel_config, str(args.vocoder_checkpoint))
        load_generator_state(generator, args.vocoder_checkpoint, state=state)
    generator.to(args.device).eval()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = dataset.rows[:args.clips]
    for index, row in enumerate(rows):
        item = dataset[index]
        mel = item["mel"]
        if args.sharpen:
            mel = sharpen_mel(mel, args.sharpen)
        with torch.no_grad():
            waveform = generator(mel.unsqueeze(0).to(args.device))[0].detach().cpu().numpy()
        write_wav(out_dir / f"{row['id']}.wav", waveform, int(config.get("sample_rate", 24000)))
        print(f"[copy {index + 1}/{len(rows)}] {row['id']}", flush=True)
    print(f"→ {out_dir} ({len(rows)} clip)")


if __name__ == "__main__":
    main()
