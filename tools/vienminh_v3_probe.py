#!/usr/bin/env python3
"""Probe M1 cho `v3_cfm_style`: 60–100 bước thật trên long manifest (28/12/2026).

Mục đích: trước khi viết trainer v3, đo **tốc độ bước, RAM MPS, loss các thành phần** và
chứng minh flow loss giảm trên dữ liệu Viên Minh thật (F0/phonation/style). Không ghi
checkpoint, không đụng run cũ.

Chạy:
    .venv/bin/python tools/vienminh_v3_probe.py --config configs/vienminh_v3_cfm.yaml \
        --manifest data/vienminh/new_prepare_input_19_clean/manifests/natural/train_long_nr95.jsonl \
        --steps 60 --batch-size 2 --device mps --out artifacts/naturalness_2026_12_28/v3_probe.json
"""

from __future__ import annotations

import argparse
import json
import resource
import statistics
import sys
import time
from pathlib import Path

import torch
from torch.utils.data import DataLoader

from vifasttts.config import load_config
from vifasttts.data.dataset import ManifestDataset
from vifasttts.data.dataset_v2 import SameNBatchSampler, SlotDataset, collate_slot_batch
from vifasttts.frontend.vocab import ComponentVocabs
from vifasttts.models.factory import build_model
from vifasttts.models.v3_losses import slot_losses_v3
from vifasttts.train import set_seed


def _memory(device: torch.device) -> dict[str, float]:
    """RAM tiến trình (và bộ nhớ MPS nếu có) theo GB."""
    values: dict[str, float] = {}
    usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    # macOS: byte; Linux: KiB — chỉ dùng để so tương đối.
    values["maxrss_gb"] = float(usage) / (1024 ** 3 if sys.platform == "darwin" else 1024 ** 2)
    if device.type == "mps" and hasattr(torch, "mps"):
        try:
            values["mps_alloc_gb"] = torch.mps.current_allocated_memory() / 1e9
            values["mps_driver_gb"] = torch.mps.driver_allocated_memory() / 1e9
        except RuntimeError:
            pass
    if device.type == "cuda":
        values["cuda_alloc_gb"] = torch.cuda.max_memory_allocated() / 1e9
    return values


def _move(batch: dict, device: torch.device) -> dict:
    """Chuyển tensor trong batch lên device (giữ id list)."""
    return {key: (value.to(device) if torch.is_tensor(value) else value) for key, value in batch.items()}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="configs/vienminh_v3_cfm.yaml")
    parser.add_argument("--manifest",
                        default="data/vienminh/new_prepare_input_19_clean/manifests/natural/train_long_nr95.jsonl")
    parser.add_argument("--steps", type=int, default=60)
    parser.add_argument("--batch-size", type=int, default=2)
    parser.add_argument("--device", default=None, help="auto|mps|cpu (mặc định theo config)")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--log-every", type=int, default=10)
    parser.add_argument("--out", default="artifacts/naturalness_2026_12_28/v3_probe.json")
    args = parser.parse_args()

    config = load_config(args.config)
    device_name = args.device or str(config.get("training", {}).get("device", "auto"))
    if device_name == "auto":
        device = torch.device("mps" if torch.backends.mps.is_available() else "cpu")
    else:
        device = torch.device(device_name)
    if device.type == "mps" and not torch.backends.mps.is_available():
        raise SystemExit("MPS không khả dụng")
    set_seed(int(args.seed))
    if device.type == "mps":
        torch.mps.manual_seed(int(args.seed))

    f0_stats = json.loads(Path(config["f0_stats_path"]).read_text(encoding="utf-8"))
    cache_dir = str(config.get("training", {}).get("cache_dir", "cache/vienminh_19_nr95_full"))
    train_data = SlotDataset(args.manifest, config, f0_stats, cache_dir=cache_dir, min_syllables=2)
    dropped = len(ManifestDataset(args.manifest).rows) - len(train_data.rows)
    if dropped:
        print(f"[probe] bỏ {dropped} row 1 âm tiết")
    train_loader = DataLoader(
        train_data,
        batch_sampler=SameNBatchSampler(train_data.rows, args.batch_size, shuffle=True,
                                        seed=int(args.seed), lengths=train_data.effective_lengths()),
        num_workers=0, collate_fn=collate_slot_batch,
    )
    vocabs = ComponentVocabs.default()
    vocab_sizes = [len(vocabs.onset), len(vocabs.medial), len(vocabs.nucleus), len(vocabs.coda),
                   len(vocabs.tone), len(vocabs.boundary), len(vocabs.punctuation)]
    model = build_model(config, vocab_sizes, arch="v3_cfm_style").to(device)
    model.load_f0_stats(f0_stats)
    model.train()
    optimizer = torch.optim.AdamW(model.parameters(),
                                  lr=float(config.get("training", {}).get("learning_rate", 2e-4)),
                                  weight_decay=float(config.get("training", {}).get("weight_decay", 1e-4)))
    weights = dict(config.get("loss_weights") or {})
    grad_clip = float(config.get("training", {}).get("grad_clip", 1.0))

    iterator = iter(train_loader)
    step_times: list[float] = []
    first_loss: float | None = None
    recent: list[float] = []
    components: dict[str, list[float]] = {}
    started = time.perf_counter()
    for step in range(1, args.steps + 1):
        try:
            batch = next(iterator)
        except StopIteration:
            iterator = iter(train_loader)
            batch = next(iterator)
        batch = _move(batch, device)
        timings = []
        if device.type == "mps":
            torch.mps.synchronize()
        tick = time.perf_counter()
        outputs = model(
            batch["features"], durations=batch["durations"], seg_durations=batch["seg_durations"],
            gaps=batch["gaps"], lead=batch["lead"], style=batch.get("style"),
            mel_target=batch["mel"],
        )
        loss, parts = slot_losses_v3(
            outputs, batch, weights,
            shape_mean=model.shape_mean, shape_std=model.shape_std, tone_prior=model.tone_prior_z,
        )
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        if grad_clip > 0:
            torch.nn.utils.clip_grad_norm_(model.parameters(), grad_clip)
        optimizer.step()
        if device.type == "mps":
            torch.mps.synchronize()
        elapsed = time.perf_counter() - tick
        timings.append(elapsed)
        step_times.append(elapsed)
        if first_loss is None:
            first_loss = float(loss.detach())
        recent.append(float(loss.detach()))
        for key, value in parts.items():
            components.setdefault(key, []).append(float(value.detach()))
        if step == 1 or step % max(1, args.log_every) == 0 or step == args.steps:
            mem = _memory(device)
            print(f"[probe] step {step:3d} loss={float(loss.detach()):.4f} "
                  f"flow={float(parts['flow'].detach()):.4f} mel={float(parts['mel'].detach()):.4f} "
                  f"s={elapsed:.3f} " + " ".join(f"{k}={v:.2f}G" for k, v in mem.items()))
    total_time = time.perf_counter() - started
    warm = step_times[5:] if len(step_times) > 5 else step_times
    summary = {
        "config": args.config,
        "manifest": args.manifest,
        "steps": args.steps,
        "batch_size": args.batch_size,
        "device": str(device),
        "first_loss": first_loss,
        "last_loss": recent[-1] if recent else None,
        "mean_loss_last10": statistics.fmean(recent[-10:]) if recent else None,
        "s_per_step_mean": statistics.fmean(warm) if warm else None,
        "s_per_step_median": statistics.median(warm) if warm else None,
        "s_per_step_min": min(step_times) if step_times else None,
        "s_per_step_max": max(step_times) if step_times else None,
        "total_time_s": total_time,
        "memory_end": _memory(device),
        "component_mean": {key: statistics.fmean(values) for key, values in components.items()},
        "component_last": {key: values[-1] for key, values in components.items()},
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[probe] xong: {out}")
    print(json.dumps({key: summary[key] for key in (
        "steps", "batch_size", "device", "first_loss", "last_loss", "mean_loss_last10",
        "s_per_step_mean", "s_per_step_median", "s_per_step_min", "s_per_step_max",
        "total_time_s", "memory_end")}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
