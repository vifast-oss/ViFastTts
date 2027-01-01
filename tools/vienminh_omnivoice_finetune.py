#!/usr/bin/env python3
"""Fine-tune OmniVoice (E) trên chính dữ liệu giọng Viên Minh (vòng 14/2027).

Nạp token âm thanh đã trích bằng ``omnivoice.scripts.extract_audio_tokens`` (shard
``.tar`` + ``.jsonl`` do ``data.lst`` trỏ tới), dùng đúng ``OmniVoiceSampleProcessor`` /
``StreamLengthGroupDataset`` / ``PaddingDataCollator`` của OmniVoice. Không đổi code
site-packages; vì MPS không dùng DataLoader nhiều tiến trình nên loader chạy
``num_workers=0`` trong tiến trình chính.

Ví dụ::

    .venv/bin/python tools/vienminh_omnivoice_finetune.py \\
      --init-checkpoint ~/.cache/huggingface/hub/models--splendor1811--omnivoice-vietnamese/snapshots/<rev> \\
      --train-manifest artifacts/omnivoice_2027_01_01/ft_tokens/train/data.lst \\
      --val-manifest artifacts/omnivoice_2027_01_01/ft_tokens/val/data.lst \\
      --out-dir artifacts/omnivoice_2027_01_01/ft_v14_s1 --steps 200 --lr 1e-5 \\
      --batch-tokens 4096 --save-every 100 --log-every 10

Checkpoint lưu dạng HF (``model.save_pretrained`` + tokenizer) để
``tools/vienminh_omnivoice_synth.py --model <checkpoint>`` dùng được ngay.
"""
from __future__ import annotations

import argparse
import contextlib
import json
import math
import time
from pathlib import Path

import torch
from omnivoice.data.batching import StreamLengthGroupDataset
from omnivoice.data.collator import PaddingDataCollator
from omnivoice.data.dataset import WebDatasetReader, prepare_data_manifests_from_json
from omnivoice.data.processor import OmniVoiceSampleProcessor
from omnivoice.training.builder import build_model_and_tokenizer
from omnivoice.training.config import TrainingConfig
from torch.utils.data import DataLoader

DEFAULT_INIT = (
    "/Users/mps/.cache/huggingface/hub/models--splendor1811--omnivoice-vietnamese/"
    "snapshots/f70093f90d78a5b790ff0f066b3629ebcc33cb5d"
)


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--init-checkpoint", default=DEFAULT_INIT)
    p.add_argument("--train-manifest", required=True, help="data.lst của bộ train")
    p.add_argument("--val-manifest", default=None, help="data.lst của bộ val (tùy chọn)")
    p.add_argument("--out-dir", required=True)
    p.add_argument("--steps", type=int, default=200)
    p.add_argument("--lr", type=float, default=1e-5)
    p.add_argument("--warmup-steps", type=int, default=20)
    p.add_argument("--min-lr-ratio", type=float, default=0.1)
    p.add_argument("--weight-decay", type=float, default=0.01)
    p.add_argument("--max-grad-norm", type=float, default=1.0)
    p.add_argument("--grad-accum", type=int, default=1)
    p.add_argument("--batch-tokens", type=int, default=4096)
    p.add_argument("--min-sample-tokens", type=int, default=50)
    p.add_argument("--max-sample-tokens", type=int, default=2000)
    p.add_argument("--max-batch-size", type=int, default=8)
    p.add_argument("--save-every", type=int, default=100)
    p.add_argument("--log-every", type=int, default=10)
    p.add_argument("--val-batches", type=int, default=8)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--device", default="mps")
    p.add_argument("--autocast", choices=("bf16", "none"), default="bf16")
    p.add_argument("--resume", default=None, help="Thư mục checkpoint HF để tiếp tục (nạp trọng số, optimizer mới)")
    p.add_argument(
        "--train-scope",
        choices=("all", "audio_heads", "audio_heads_embed"),
        default="all",
        help=(
            "Phần được cập nhật: toàn bộ model (all), chỉ audio_heads, hoặc audio_heads + audio_embeddings. "
            "Chỉ đầu ra giúp giữ nguyên LLM/ngữ điệu, giảm nguy cơ lệch F0 khi fine-tune."
        ),
    )
    return p


def build_loader(data_config: str, tokenizer, cfg: TrainingConfig, evaluation: bool):
    processor = OmniVoiceSampleProcessor(
        text_tokenizer=tokenizer,
        num_channels=cfg.num_audio_codebook,
        audio_mask_id=cfg.audio_mask_id,
        prompt_ratio_range=cfg.prompt_ratio_range,
        mask_ratio_range=cfg.mask_ratio_range,
        drop_cond_ratio=cfg.drop_cond_ratio,
        language_ratio=cfg.language_ratio,
        use_pinyin_ratio=cfg.use_pinyin_ratio,
        instruct_ratio=cfg.instruct_ratio,
        only_instruct_ratio=cfg.only_instruct_ratio,
    )
    train_manifests, dev_manifests = prepare_data_manifests_from_json(data_config)
    manifests = dev_manifests if evaluation else train_manifests
    raw = WebDatasetReader(manifests=manifests, evaluation=evaluation)
    dataset = StreamLengthGroupDataset(
        raw,
        batch_duration=cfg.batch_tokens,
        min_length=cfg.min_sample_tokens,
        max_length=cfg.max_sample_tokens,
        max_sample=cfg.max_batch_size,
        processor=processor,
        length_fn=lambda s: s["length"],
    )
    return DataLoader(
        dataset,
        batch_size=None,
        num_workers=0,
        collate_fn=PaddingDataCollator(processor, cfg.batch_tokens),
        pin_memory=False,
        prefetch_factor=None,
    )


def lr_at(step: int, total: int, warmup: int, base: float, min_ratio: float) -> float:
    if step < warmup:
        return base * (step + 1) / max(1, warmup)
    x = min(1.0, (step - warmup) / max(1, total - warmup))
    return base * (min_ratio + (1 - min_ratio) * 0.5 * (1 + math.cos(math.pi * x)))


def save_hf(model, tokenizer, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(str(out), safe_serialization=True)
    tokenizer.save_pretrained(str(out))


def main() -> int:
    args = build_parser().parse_args()
    torch.manual_seed(args.seed)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    data_cfg = out_dir / "data_config.json"
    data_cfg.write_text(
        json.dumps(
            {
                "train": [{"language_id": "vi", "manifest_path": [str(Path(args.train_manifest).resolve())], "repeat": 1}],
                "dev": [{"language_id": "vi", "manifest_path": [str(Path(args.val_manifest).resolve())], "repeat": 1}] if args.val_manifest else [],
            },
            ensure_ascii=False,
            indent=1,
        ),
        encoding="utf-8",
    )
    cfg = TrainingConfig(
        init_from_checkpoint=args.resume or args.init_checkpoint,
        data_config=str(data_cfg),
        attn_implementation="sdpa",
        batch_tokens=args.batch_tokens,
        min_sample_tokens=args.min_sample_tokens,
        max_sample_tokens=args.max_sample_tokens,
        max_batch_size=args.max_batch_size,
        num_workers=0,
        mixed_precision="no",
        allow_tf32=False,
        use_deepspeed=False,
        steps=args.steps,
        learning_rate=args.lr,
        weight_decay=args.weight_decay,
        max_grad_norm=args.max_grad_norm,
        seed=args.seed,
        gradient_accumulation_steps=args.grad_accum,
        language_ratio=1.0,
        use_pinyin_ratio=0.0,
        instruct_ratio=0.0,
        only_instruct_ratio=0.0,
        drop_cond_ratio=0.1,
        prompt_ratio_range=(0.0, 0.3),
        mask_ratio_range=(0.0, 1.0),
        logging_steps=args.log_every,
        eval_steps=10**9,
        save_steps=10**9,
    )
    t0 = time.time()
    model, tokenizer = build_model_and_tokenizer(cfg)
    if args.train_scope != "all":
        prefixes = {
            "audio_heads": ("audio_heads.",),
            "audio_heads_embed": ("audio_heads.", "audio_embeddings."),
        }[args.train_scope]
        for name, param in model.named_parameters():
            param.requires_grad_(name.startswith(prefixes))
        trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
        print(f"train_scope={args.train_scope} trainable={trainable / 1e6:.2f}M", flush=True)
    device = torch.device(args.device)
    model = model.to(device)
    print(f"built model in {time.time() - t0:.1f}s ({sum(p.numel() for p in model.parameters()) / 1e6:.1f}M, {args.device})", flush=True)
    train_loader = build_loader(str(data_cfg), tokenizer, cfg, evaluation=False)
    val_loader = build_loader(str(data_cfg), tokenizer, cfg, evaluation=True) if args.val_manifest else None
    opt = torch.optim.AdamW(
        [p for p in model.parameters() if p.requires_grad],
        lr=args.lr,
        weight_decay=args.weight_decay,
    )
    amp = torch.autocast("mps", dtype=torch.bfloat16) if args.autocast == "bf16" else contextlib.nullcontext()

    def val_loss() -> float:
        model.eval()
        tot = 0.0
        n = 0
        it = iter(val_loader)
        with torch.inference_mode():
            for _ in range(args.val_batches):
                try:
                    batch = next(it)
                except StopIteration:
                    break
                batch = {k: (v.to(device) if isinstance(v, torch.Tensor) else v) for k, v in batch.items()}
                with amp:
                    loss = model(**batch).loss
                tot += float(loss)
                n += 1
        model.train()
        return tot / max(1, n)

    log_path = out_dir / "train_log.jsonl"
    model.train()
    epoch = 0
    it = iter(train_loader)
    step = 0
    t_start = time.time()
    while step < args.steps:
        try:
            batch = next(it)
        except StopIteration:
            epoch += 1
            if hasattr(train_loader.dataset, "set_epoch"):
                train_loader.dataset.set_epoch(epoch)
            it = iter(train_loader)
            continue
        batch = {k: (v.to(device) if isinstance(v, torch.Tensor) else v) for k, v in batch.items()}
        lr = lr_at(step, args.steps, args.warmup_steps, args.lr, args.min_lr_ratio)
        for g in opt.param_groups:
            g["lr"] = lr
        t0 = time.time()
        with amp:
            loss = model(**batch).loss / args.grad_accum
        loss.backward()
        grad_norm = 0.0
        if (step + 1) % args.grad_accum == 0 or step + 1 == args.steps:
            grad_norm = float(torch.nn.utils.clip_grad_norm_(model.parameters(), args.max_grad_norm))
            opt.step()
            opt.zero_grad(set_to_none=True)
        step += 1
        dt = time.time() - t0
        if step % args.log_every == 0 or step == 1 or step == args.steps:
            v = val_loss() if (val_loader is not None and step % args.save_every == 0) else None
            rec = {
                "step": step,
                "epoch": epoch,
                "loss": round(float(loss) * args.grad_accum, 4),
                "lr": lr,
                "grad_norm": round(grad_norm, 3),
                "sec": round(dt, 2),
                "elapsed_s": round(time.time() - t_start, 1),
                "mps_alloc_gb": round(torch.mps.current_allocated_memory() / 1e9, 2),
            }
            if v is not None:
                rec["val_loss"] = round(v, 4)
                ckpt = out_dir / f"ckpt_{step:04d}"
                save_hf(model, tokenizer, ckpt)
                rec["saved"] = str(ckpt)
            with log_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            print(json.dumps(rec, ensure_ascii=False), flush=True)
        if step >= args.steps:
            break
    if step % args.save_every != 0:
        ckpt = out_dir / f"ckpt_{step:04d}"
        save_hf(model, tokenizer, ckpt)
        print("saved", ckpt, flush=True)
    print("DONE", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
