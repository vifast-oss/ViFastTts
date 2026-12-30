#!/usr/bin/env python3
"""Nội suy tuyến tính hai checkpoint acoustic v2 (weight soup an toàn).

Chỉ trộn các tensor float cùng tên/shape trong `model`; metadata của checkpoint A
(arch, vocab, f0_stats, config…) được giữ nguyên. Dùng để thử vùng dung hoà giữa
hai checkpoint liên tiếp, vd ckpt_1500 (rõ lời) và ckpt_2000 (timbre sáng hơn).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import torch

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))


def interpolate_state_dicts(base: dict, other: dict, weight: float) -> dict:
    """Trộn `base` và `other` với trọng số `weight` cho `other` (0..1)."""
    ratio = float(weight)
    if not 0.0 <= ratio <= 1.0:
        raise ValueError(f"weight phải trong [0, 1], nhận {weight}")
    missing = sorted(set(base) - set(other))
    if missing:
        raise ValueError(f"checkpoint B thiếu khóa: {missing[:5]}")
    mixed: dict = {}
    for key, value in base.items():
        peer = other[key]
        if (torch.is_tensor(value) and torch.is_tensor(peer)
                and value.is_floating_point() and peer.is_floating_point()
                and value.shape == peer.shape):
            mixed[key] = ((1.0 - ratio) * value.float() + ratio * peer.float()).to(value.dtype)
        else:
            mixed[key] = value
    return mixed


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--a", required=True, help="checkpoint A (gốc, weight 0)")
    parser.add_argument("--b", required=True, help="checkpoint B (weight 1)")
    parser.add_argument("--weight-b", type=float, default=0.5)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    base = torch.load(args.a, map_location="cpu", weights_only=False)
    other = torch.load(args.b, map_location="cpu", weights_only=False)
    if base.get("arch") != other.get("arch"):
        raise ValueError(f"arch khác nhau: {base.get('arch')} vs {other.get('arch')}")
    out = dict(base)
    out["model"] = interpolate_state_dicts(base["model"], other["model"], args.weight_b)
    out["mix_weight_b"] = float(args.weight_b)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(out, out_path)
    print(f"Đã trộn {len(out['model'])} khóa (weight B={args.weight_b:.2f}) → {out_path}")


if __name__ == "__main__":
    main()
