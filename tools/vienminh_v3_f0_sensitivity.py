#!/usr/bin/env python3
"""Đo độ nhạy velocity CFM v3 với `f0_shift_st` (một clip hoặc nhiều clip).

Dùng để theo dõi FiLM F0: nếu đổi F0 conditioning làm velocity đổi mạnh hơn base thì
decoder đã thực sự dùng đường F0. Không sinh WAV; chỉ đo teacher-forced tại `flow_t`.

Chạy:
    .venv/bin/python tools/vienminh_v3_f0_sensitivity.py \
      --config configs/vienminh_v3_cfm_film.yaml \
      --checkpoint runs/acoustic_vienminh_v3_film/ckpt_1000.pt \
      --manifest data/.../holdout_dur_seg_slot4_nr95.jsonl --clips 5
"""
from __future__ import annotations

import argparse
import json

import torch

from vifasttts.config import load_config
from vifasttts.data.dataset_v2 import SlotDataset
from vifasttts.frontend.vocab import ComponentVocabs
from vifasttts.models.factory import ARCH_V3, arch_of_checkpoint, build_model, load_model_state


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--config", default="configs/vienminh_v3_cfm.yaml")
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--clips", type=int, default=5)
    parser.add_argument("--f0-shift-st", type=float, default=-3.6)
    parser.add_argument("--flow-t", type=float, default=0.5)
    parser.add_argument("--device", default="cpu")
    args = parser.parse_args()
    config = load_config(args.config)
    state = torch.load(args.checkpoint, map_location="cpu", weights_only=False)
    arch = arch_of_checkpoint(state if isinstance(state, dict) else {})
    if arch != ARCH_V3:
        raise SystemExit(f"cần checkpoint {ARCH_V3}, nhận {arch!r}")
    with open(config["f0_stats_path"], encoding="utf-8") as handle:
        f0_stats = json.load(handle)
    if isinstance(state, dict) and state.get("f0_stats"):
        f0_stats = dict(state["f0_stats"])
    dataset = SlotDataset(args.manifest, config, f0_stats,
                          cache_dir=config.get("data", {}).get("cache_dir"))
    vocabs = ComponentVocabs.default()
    sizes = [len(vocabs.onset), len(vocabs.medial), len(vocabs.nucleus), len(vocabs.coda),
             len(vocabs.tone), len(vocabs.boundary), len(vocabs.punctuation)]
    model = build_model(config, sizes, arch=ARCH_V3)
    load_model_state(model, state.get("model", state))
    model.load_f0_stats(f0_stats)
    device = torch.device(args.device)
    model.to(device).eval()
    rels: list[float] = []
    for index in range(min(args.clips, len(dataset))):
        item = dataset[index]
        features = item["features"].unsqueeze(0).to(device)
        mel = item["mel"].unsqueeze(0).to(device)
        style = item.get("style", torch.tensor(0)).reshape(1).to(device)
        common = {
            "durations": item["durations"].unsqueeze(0).to(device),
            "seg_durations": item["seg_durations"].unsqueeze(0).to(device),
            "gaps": item["gaps"].unsqueeze(0).to(device),
            "lead": item["lead"].unsqueeze(0).to(device),
            "style": style, "mel_target": mel, "flow_t": args.flow_t, "flow_seed": 123,
        }
        with torch.no_grad():
            base = model(features, **common, f0_shift_st=0.0)
            shifted = model(features, **common, f0_shift_st=args.f0_shift_st)
            rel = float((base["flow_vel"] - shifted["flow_vel"]).norm() / base["flow_vel"].norm())
            mean_f0 = float(base["f0"][base["f0"] > 0].mean())
        rels.append(rel)
        print(f"clip {index}: rel_vel_diff={rel:.5f} f0_mean_log={mean_f0:.3f}")
    print(f"mean rel_vel_diff={sum(rels) / len(rels):.5f}")


if __name__ == "__main__":
    main()
