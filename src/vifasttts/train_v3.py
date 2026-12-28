"""Train acoustic v3 (`arch="v3_cfm_style"`) — style + CFM decoder, M1 (28/12/2026).

Bản trainer tối giản cho thí nghiệm: không adversarial, không EMA; resume được. Val dùng
flow cố định `t=0.5` + nhiễu cố định để chọn checkpoint theo **val_flow** (thước tạm; chốt
cuối vẫn bằng naturalness/CER/nghe). Warm-start tường minh từ checkpoint v2: chỉ copy các
khối shape-khớp, bỏ decoder/mel/postnet/style/flow.

Chạy:
    vifasttts train-v3 --config configs/vienminh_v3_cfm.yaml \
        --train-manifest data/.../natural/train_long_nr95.jsonl \
        --val-manifest data/.../natural/val_long_nr95.jsonl \
        --output runs/acoustic_vienminh_v3_pilot \
        --init-from runs/acoustic_vienminh_clean_nr95/best.pt --max-steps 2000
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import sys
import time
from pathlib import Path
from typing import Any

from vifasttts.train import _mel_hash, set_seed

LOSS_COLUMNS = (
    "loss", "flow", "mel", "mel_sharp", "duration", "ratio", "f0", "f0_delta", "f0_prior",
    "tone_disc", "vuv", "energy", "phonation", "tone", "pause_gate", "pause_gap",
)
VAL_COLUMNS = ("val_total", "val_flow", "val_mel", "val_f0_delta", "val_pause_gate", "val_pause_gap")
WARM_SKIP = ("decoder.", "mel.", "postnet.", "flow_in.", "time_embed.", "style_emb.",
             "style_to_cond.")


def history_header_v3() -> list[str]:
    """Cột history.csv: train + val (val chỉ ghi khi validate)."""
    return ["step", "lr", *LOSS_COLUMNS, *VAL_COLUMNS]


def _move_batch(batch: dict, device: Any) -> dict:
    """Chuyển tensor lên device (id list giữ nguyên)."""
    import torch

    return {key: (value.to(device) if torch.is_tensor(value) else value) for key, value in batch.items()}


def _validate_v3(model, loader, weights: dict, device: Any, max_batches: int = 0,
                 pause_min_frames: int = 0) -> dict[str, float]:
    """Val flow cố định (t=0.5, noise cố định) — trả tổng + thành phần + `mel` x̂1."""
    import torch

    from vifasttts.models.v3_losses import slot_losses_v3

    model.eval()
    totals: dict[str, float] = {"total": 0.0, "flow": 0.0, "mel": 0.0, "f0_bias_st": 0.0}
    batches = 0
    with torch.no_grad():
        for batch in loader:
            batches += 1
            moved = _move_batch(batch, device)
            outputs = model(
                moved["features"], durations=moved["durations"],
                seg_durations=moved["seg_durations"], gaps=moved["gaps"], lead=moved["lead"],
                style=moved.get("style"), mel_target=moved["mel"],
                flow_t=0.5, flow_seed=1234567,
            )
            loss, parts = slot_losses_v3(
                outputs, moved, weights,
                shape_mean=model.shape_mean, shape_std=model.shape_std,
                tone_prior=model.tone_prior_z,
                pause_min_frames=pause_min_frames,
            )
            totals["total"] += float(loss.detach())
            for key, value in parts.items():
                totals[key] = totals.get(key, 0.0) + float(value.detach())
            pred_f0 = outputs["f0"].detach()
            true_f0 = moved["f0"][:, : pred_f0.size(1)].detach()
            frames = min(pred_f0.size(1), true_f0.size(1))
            valid = ((moved["vuv"][:, :frames] > 0.5) & (true_f0[:, :frames] > 1e-3)
                     & (pred_f0[:, :frames] > 1e-3))
            if bool(valid.any()):
                # outputs["f0"] đã là log-Hz; batch f0 là Hz → so trực tiếp với log(Hz).
                bias = (pred_f0[:, :frames][valid].clamp_min(1e-6)
                        - torch.log(true_f0[:, :frames][valid].clamp_min(1e-6)))
                totals["f0_bias_st"] += float(bias.mean()) * 12.0 / math.log(2.0)
            if max_batches and batches >= max_batches:
                break
    model.train()
    return {key: value / max(1, batches) for key, value in totals.items()}


def _warm_start_v3_from_v2(model, checkpoint: dict) -> dict[str, list[str]]:
    """Copy khối tương thích v2→v3 (bỏ decoder/mel/postnet/style/flow) — tường minh."""
    import torch

    source = checkpoint.get("model", checkpoint)
    target = model.state_dict()
    loaded: list[str] = []
    skipped: list[str] = []
    with torch.no_grad():
        for key, value in source.items():
            if key.startswith(WARM_SKIP) or key not in target:
                skipped.append(key)
                continue
            if tuple(value.shape) != tuple(target[key].shape):
                skipped.append(key)
                continue
            target[key].copy_(value.to(target[key].device, dtype=target[key].dtype))
            loaded.append(key)
    return {"loaded": loaded, "skipped": skipped}


def _load_v3_state_allow_new(model, state: dict) -> dict[str, list[str]]:
    """Nạp v3 → v3, cho phép thiếu đúng module mới (`decoder.films.*`, `postnet.*`).

    Dùng khi fine-tune FiLM/mel-refiner từ checkpoint v3 cũ: giữ nguyên trọng số base, module
    mới zero-init; mọi key lạ/khác shape đều raise để không load chéo ngầm.
    """
    import torch

    target = model.state_dict()
    loaded: list[str] = []
    skipped: list[str] = []
    with torch.no_grad():
        for key, value in state.items():
            if key not in target or tuple(value.shape) != tuple(target[key].shape):
                skipped.append(key)
                continue
            target[key].copy_(value.to(target[key].device, dtype=target[key].dtype))
            loaded.append(key)
    missing = set(target) - set(loaded)
    not_new = sorted(
        key for key in missing
        if not key.startswith(("decoder.films.", "postnet."))
    )
    if skipped or not_new:
        raise ValueError(f"Nạp v3 không khớp: thiếu {not_new}, lạ/lệch {sorted(skipped)}")
    return {"loaded": loaded, "new": sorted(missing)}


def train_slot_v3(
    config: dict,
    train_manifest: str,
    val_manifest: str,
    output: str,
    *,
    init_from: str | None = None,
    max_steps: int | None = None,
    resume: str | None = None,
    device: str | None = None,
    validate_every: int | None = None,
    save_every: int | None = None,
    log_every: int | None = None,
    stop_at_step: int | None = None,
) -> None:
    """Vòng train v3; `init_from` nhận checkpoint v2 (warm-start) hoặc v3 (khởi tạo mới)."""
    sys.stdout.reconfigure(line_buffering=True)
    from vifasttts.config import validate_config

    validate_config(config, "acoustic")
    import torch
    from torch.optim import AdamW
    from torch.utils.data import DataLoader

    from vifasttts.data.dataset import ManifestDataset
    from vifasttts.data.dataset_v2 import SameNBatchSampler, SlotDataset, collate_slot_batch
    from vifasttts.device import resolve_device
    from vifasttts.frontend.vocab import VOCAB_HASH, VOCAB_VERSION, ComponentVocabs
    from vifasttts.models.factory import (
        ARCH_V2,
        ARCH_V3,
        arch_of_checkpoint,
        build_model,
        load_model_state,
    )
    from vifasttts.models.v3_losses import slot_losses_v3
    from vifasttts.train import _resolve_cache_dir

    training: dict[str, Any] = dict(config.get("training", {}))
    pause_min_frames = int(training.get("pause_gate_min_frames", 0) or 0)
    set_seed(int(config.get("seed", 42)))
    new_val_hash = hashlib.sha1(Path(val_manifest).read_bytes()).hexdigest()
    resume_state: dict | None = None
    if resume:
        resume_state = torch.load(resume, map_location="cpu", weights_only=False)
        if arch_of_checkpoint(resume_state) != ARCH_V3:
            raise ValueError(f"Resume cần checkpoint {ARCH_V3}, nhận {arch_of_checkpoint(resume_state)!r}")
        old_val_hash = resume_state.get("val_manifest_hash")
        if old_val_hash and old_val_hash != new_val_hash:
            raise ValueError(
                f"Tập val khác checkpoint ({old_val_hash[:12]}… vs {new_val_hash[:12]}…) — "
                "dùng run mới nếu cố ý đổi val."
            )
    out = Path(output)
    out.mkdir(parents=True, exist_ok=True)
    for path in (train_manifest, val_manifest):
        if not Path(path).exists():
            raise FileNotFoundError(path)
    (out / "resolved_config.json").write_text(json.dumps(config, ensure_ascii=False, indent=2),
                                              encoding="utf-8")
    stats_path = Path(str(config.get("f0_stats_path", "data/codelung/f0_stats_v2.json")))
    if not stats_path.exists():
        raise FileNotFoundError(f"Thiếu f0_stats: {stats_path}")
    f0_stats = json.loads(stats_path.read_text(encoding="utf-8"))

    cache_dir = _resolve_cache_dir(training, out)
    train_data = SlotDataset(train_manifest, config, f0_stats, cache_dir=cache_dir, min_syllables=2)
    val_data = SlotDataset(val_manifest, config, f0_stats, cache_dir=cache_dir)
    dropped = len(ManifestDataset(train_manifest).rows) - len(train_data.rows)
    if dropped:
        print(f"[v3] bỏ {dropped} row 1 âm tiết")
    batch_size = int(training.get("batch_size", 2))
    style_oversample = dict(training.get("style_oversample") or {})
    source_weights = dict(training.get("source_weights") or {})
    sample_weights = None
    if style_oversample or source_weights:
        sample_weights = []
        for row in train_data.rows:
            value = float(style_oversample.get(str(row.get("style")), 1.0))
            value *= float(source_weights.get(str(row.get("video")), 1.0))
            sample_weights.append(max(value, 1e-6))
        print(f"[v3] style_oversample={style_oversample} source_weights={source_weights} "
              f"(min={min(sample_weights):.2f}, max={max(sample_weights):.2f})")
    if batch_size > 1:
        train_loader = DataLoader(
            train_data,
            batch_sampler=SameNBatchSampler(train_data.rows, batch_size, shuffle=True,
                                            seed=int(config.get("seed", 42)),
                                            weights=sample_weights,
                                            lengths=train_data.effective_lengths()),
            num_workers=int(training.get("num_workers", 0)), collate_fn=collate_slot_batch,
        )
    else:
        train_loader = DataLoader(train_data, batch_size=1, shuffle=True,
                                  num_workers=int(training.get("num_workers", 0)),
                                  collate_fn=collate_slot_batch)
    val_loader = DataLoader(val_data, batch_size=1, shuffle=False,
                            num_workers=int(training.get("num_workers", 0)),
                            collate_fn=collate_slot_batch)

    vocabs = ComponentVocabs.default()
    sizes = [len(vocabs.onset), len(vocabs.medial), len(vocabs.nucleus), len(vocabs.coda),
             len(vocabs.tone), len(vocabs.boundary), len(vocabs.punctuation)]
    model = build_model(config, sizes, arch=ARCH_V3)
    model.load_f0_stats(f0_stats)
    init_hash: str | None = None
    if init_from:
        ckpt = torch.load(init_from, map_location="cpu", weights_only=False)
        source_arch = arch_of_checkpoint(ckpt if isinstance(ckpt, dict) else {})
        if source_arch == ARCH_V2:
            report = _warm_start_v3_from_v2(model, ckpt)
            print(f"Warm-start v2 {init_from}: copy {len(report['loaded'])} tensor, "
                  f"bỏ {len(report['skipped'])} (decoder/mel/postnet/style/flow)")
        elif source_arch == ARCH_V3:
            report = _load_v3_state_allow_new(model, dict(ckpt.get("model", ckpt)))
            print(f"Init-from v3 {init_from}: nạp {len(report['loaded'])} tensor"
                  + (f", giữ khởi tạo mới cho {report['new']}" if report["new"] else ""))
        else:
            raise ValueError(f"init_from cần v2 hoặc v3, nhận {source_arch!r}")
        init_hash = hashlib.sha256(Path(init_from).read_bytes()).hexdigest()[:16]

    resolved_device = torch.device(device or resolve_device(training.get("device", "auto")))
    model.to(resolved_device)
    model.train()
    freeze_base = bool(training.get("freeze_base", False))
    trainable_prefixes = training.get("trainable_prefixes")
    trainable: list | None = None
    if trainable_prefixes:
        prefixes = tuple(str(prefix) for prefix in trainable_prefixes)
        trainable = []
        for name, param in model.named_parameters():
            param.requires_grad = name.startswith(prefixes)
            if param.requires_grad:
                trainable.append(param)
        if not trainable:
            raise ValueError(f"trainable_prefixes={prefixes} không khớp tham số nào")
        print(f"[v3] chỉ train tiền tố {prefixes}: {len(trainable)} tensor "
              f"({sum(p.numel() for p in trainable)} tham số)")
    elif freeze_base:
        trainable = []
        for name, param in model.named_parameters():
            param.requires_grad = name.startswith("decoder.films.")
            if param.requires_grad:
                trainable.append(param)
        if not trainable:
            raise ValueError("freeze_base cần model có FiLM (`decoder.films.*`) và bật f0_film")
        print(f"[v3] freeze_base: chỉ train {len(trainable)} tensor FiLM "
              f"({sum(p.numel() for p in trainable)} tham số)")

    base_lr = float(training.get("learning_rate", 2e-4))
    grad_clip = float(training.get("grad_clip", 1.0))
    log_every = int(log_every if log_every is not None else training.get("log_every", 50))
    validate_every = int(validate_every if validate_every is not None
                         else training.get("validate_every", 1000))
    save_every = int(save_every if save_every is not None else training.get("save_every", 500))
    steps = max_steps if max_steps is not None else int(training.get("max_steps", 20000))
    warmup = int(training.get("warmup_steps", 1000))
    min_lr_ratio = float(training.get("min_lr_ratio", 0.05))
    weights = config.get("loss_weights", {})
    validate_batches = int(training.get("validate_batches", 0))

    def lr_at(step: int) -> float:
        warm = min(max(warmup, 1), steps)
        if step <= warm:
            return base_lr * max(1, step) / warm
        progress = min(1.0, (step - warm) / max(1, steps - warm))
        factor = min_lr_ratio + (1.0 - min_lr_ratio) * 0.5 * (1.0 + math.cos(math.pi * progress))
        return base_lr * factor

    optimizer = AdamW(trainable if trainable is not None else model.parameters(), lr=base_lr,
                      weight_decay=float(training.get("weight_decay", 1e-4)))
    start_step = 0
    best_val = float("inf")
    if resume:
        assert resume_state is not None
        load_model_state(model, resume_state["model"])
        model.load_f0_stats(f0_stats)
        if "optimizer" in resume_state:
            optimizer.load_state_dict(resume_state["optimizer"])
        start_step = int(resume_state.get("step", 0))
        best_val = float(resume_state.get("best_val", float("inf")))
        print(f"Tiếp tục từ {resume} (bước {start_step}, best val_flow {best_val:.4f})")

    def checkpoint_state(step: int) -> dict[str, Any]:
        return {
            "model": model.state_dict(), "optimizer": optimizer.state_dict(), "config": config,
            "step": step, "best_val": best_val, "mel_hash": _mel_hash(config), "arch": ARCH_V3,
            "vocab_version": VOCAB_VERSION, "vocab_hash": VOCAB_HASH, "init_from": init_hash,
            "f0_stats": f0_stats, "f0_stats_hash": hashlib.sha256(
                json.dumps(f0_stats, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:16],
            "val_manifest_hash": new_val_hash, "validate_batches": validate_batches,
        }

    history_path = out / "history.csv"
    append_history = bool(resume) and history_path.exists() and history_path.stat().st_size > 0
    step = start_step
    started = time.perf_counter()
    window: dict[str, float] = {}
    window_n = 0
    with history_path.open("a" if append_history else "w", encoding="utf-8", newline="") as history:
        writer = csv.writer(history)
        if not append_history:
            writer.writerow(history_header_v3())
        while step < steps:
            for batch in train_loader:
                step += 1
                lr = lr_at(step)
                for group in optimizer.param_groups:
                    group["lr"] = lr
                moved = _move_batch(batch, resolved_device)
                optimizer.zero_grad(set_to_none=True)
                outputs = model(
                    moved["features"], durations=moved["durations"],
                    seg_durations=moved["seg_durations"], gaps=moved["gaps"], lead=moved["lead"],
                    style=moved.get("style"), mel_target=moved["mel"],
                )
                loss, parts = slot_losses_v3(
                    outputs, moved, weights, shape_mean=model.shape_mean, shape_std=model.shape_std,
                    tone_prior=model.tone_prior_z,
                    pause_min_frames=pause_min_frames,
                )
                loss.backward()
                if grad_clip:
                    torch.nn.utils.clip_grad_norm_(model.parameters(), grad_clip)
                optimizer.step()
                for key, value in parts.items():
                    window[key] = window.get(key, 0.0) + float(value.detach())
                window["loss"] = window.get("loss", 0.0) + float(loss.detach())
                window_n += 1
                if step % log_every == 0:
                    elapsed = (time.perf_counter() - started) / max(1, step - start_step)
                    mem = (f" mps={torch.mps.driver_allocated_memory() / 2**30:.1f}G"
                           if resolved_device.type == "mps" else "")
                    print(f"step {step}: loss={float(loss.detach()):.4f} "
                          f"flow={float(parts['flow'].detach()):.4f} "
                          f"mel={float(parts['mel'].detach()):.4f} "
                          f"f0d={float(parts['f0_delta'].detach()):.3f} "
                          f"pg={float(parts['pause_gate'].detach()):.3f} "
                          f"pgap={float(parts['pause_gap'].detach()):.3f} "
                          f"lr={lr:.2e} ({elapsed:.3f}s/bước){mem}")
                if step % validate_every == 0 or step == steps or (
                        stop_at_step is not None and step >= stop_at_step):
                    metrics = _validate_v3(model, val_loader, weights, resolved_device,
                                           max_batches=validate_batches,
                                           pause_min_frames=pause_min_frames)
                    if resolved_device.type == "mps" and hasattr(torch, "mps"):
                        torch.mps.empty_cache()
                    print(f"step {step}: val total={metrics['total']:.4f} flow={metrics['flow']:.4f} "
                          f"mel={metrics['mel']:.4f} f0d={metrics.get('f0_delta', float('nan')):.3f} "
                          f"f0b={metrics.get('f0_bias_st', float('nan')):.2f}st "
                          f"pg={metrics.get('pause_gate', float('nan')):.3f}")
                    writer.writerow([step, lr, *(window.get(key, float("nan")) / max(1, window_n)
                                                for key in LOSS_COLUMNS),
                                     metrics["total"], metrics["flow"], metrics["mel"],
                                     metrics.get("f0_delta", float("nan")),
                                     metrics.get("pause_gate", float("nan")),
                                     metrics.get("pause_gap", float("nan"))])
                    history.flush()
                    window, window_n = {}, 0
                    improved = metrics["flow"] < best_val
                    if improved:
                        best_val = metrics["flow"]
                    state = checkpoint_state(step)
                    state["best_val"] = best_val
                    from vifasttts.train_v2 import _save_atomic
                    _save_atomic(out / "last.pt", state)
                    if save_every and step % save_every == 0:
                        _save_atomic(out / f"ckpt_{step}.pt", state)
                    if improved:
                        _save_atomic(out / "best.pt", state)
                        print(f"  best mới: val_flow={best_val:.4f}")
                elif save_every and step % save_every == 0:
                    from vifasttts.train_v2 import _save_atomic
                    state = checkpoint_state(step)
                    _save_atomic(out / "last.pt", state)
                    _save_atomic(out / f"ckpt_{step}.pt", state)
                if step >= steps or (stop_at_step is not None and step >= stop_at_step):
                    break
            if step >= steps or (stop_at_step is not None and step >= stop_at_step):
                break
    from vifasttts.train_v2 import _save_atomic
    _save_atomic(out / "last.pt", checkpoint_state(step))
    print(f"Đã huấn luyện v3 {step} bước, checkpoint tại {out}/last.pt (best val_flow {best_val:.4f})")
