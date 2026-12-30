#!/usr/bin/env python3
"""Đo pause head của acoustic v2 trên manifest (xác suất gate vs gap thật).

Dùng để trả lời: lỗi ngắt nhịp do ngưỡng gate hay do thứ hạng của pause head?
- F1/AP theo ngưỡng; best-F1; F1 tại gate của config;
- tương quan số pause model vs thật; sai số tuyệt đối trung bình;
- top-k theo xác suất (oracle count = số pause thật) — trần của head.
Chỉ đo vị trí giữa các âm tiết (bỏ pause đuôi cuối clip).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import torch
import yaml

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))


def _ap(scores: np.ndarray, labels: np.ndarray) -> float:
    """Average precision không cần sklearn."""
    order = np.argsort(-scores, kind="stable")
    labels = labels[order]
    if labels.sum() == 0:
        return 0.0
    precision = np.cumsum(labels) / np.arange(1, len(labels) + 1)
    return float((precision * labels).sum() / labels.sum())


def _f1(scores: np.ndarray, labels: np.ndarray, threshold: float) -> dict:
    pred = scores >= threshold
    tp = int((pred & labels).sum())
    fp = int((pred & ~labels).sum())
    fn = int((~pred & labels).sum())
    precision = tp / max(tp + fp, 1)
    recall = tp / max(tp + fn, 1)
    f1 = 2 * precision * recall / max(precision + recall, 1e-9)
    return {"threshold": float(threshold), "tp": tp, "fp": fp, "fn": fn,
            "precision": precision, "recall": recall, "f1": f1}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--clips", type=int, default=20)
    parser.add_argument("--style", default=None)
    parser.add_argument("--pause-min-frames", type=int, default=10)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    from vifasttts.frontend.normalizer import NormalizerOptions
    from vifasttts.frontend.pipeline import parse_text
    from vifasttts.infer import Synthesizer

    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    inference = cfg.setdefault("inference", {})
    style_name = args.style or str(inference.get("style", "giang_phap"))
    inference["style"] = style_name
    synth = Synthesizer(cfg, args.checkpoint, vocoder_checkpoint="", device="cpu")
    options = NormalizerOptions(dialect="north", exact_overrides={})
    rows = [json.loads(line) for line in
            Path(args.manifest).read_text(encoding="utf-8").splitlines() if line.strip()]
    rows = rows[: args.clips]

    all_scores, all_labels, per_clip = [], [], []
    for index, row in enumerate(rows):
        text = str(row.get("text", "")).strip()
        items = parse_text(text, dialect="north", options=options, resolve_oov=True)
        real_gaps = np.asarray(row.get("gaps", []), dtype=np.int64)
        if not items or len(items) != len(real_gaps):
            print(f"[bỏ] {row.get('id', index)}: {len(items)} âm tiết vs {len(real_gaps)} gap")
            continue
        features = torch.tensor(
            [[synth.vocabs.encode(item) for item in items]], dtype=torch.long)
        extra: dict = {}
        if synth.style_conditioning:
            extra["style"] = torch.tensor([synth.style_id], dtype=torch.long)
        with torch.no_grad():
            outputs = synth.model(features, speed=torch.tensor([1.0]),
                                  gate_threshold=1.01, **extra)
        gate = outputs["pause_gate"][0].cpu().numpy().astype(np.float64)
        labels_full = (real_gaps >= args.pause_min_frames)
        # Bỏ âm tiết cuối (pause đuôi) — chỉ đo nhịp giữa câu.
        gate, labels = gate[:-1], labels_full[:-1]
        n_pred = int((gate >= 0.925).sum())
        n_real = int(labels.sum())
        take = np.argsort(-gate)[:n_real]
        topk_hit = int(labels[take].sum()) if n_real else 0
        per_clip.append({
            "id": row.get("id", f"clip_{index}"),
            "n_mid": len(labels),
            "n_real": n_real,
            "n_pred_0925": n_pred,
            "topk_hit": topk_hit,
            "gate": [round(float(v), 4) for v in gate],
            "labels": [int(v) for v in labels],
        })
        all_scores.append(gate)
        all_labels.append(labels)

    scores = np.concatenate(all_scores)
    labels = np.concatenate(all_labels)
    thresholds = [0.5, 0.8, 0.85, 0.9, 0.925, 0.95, 0.97, 0.99]
    sweep = [_f1(scores, labels, threshold) for threshold in thresholds]
    grid = np.linspace(0.3, 0.995, 140)
    best = max((_f1(scores, labels, float(threshold)) for threshold in grid),
               key=lambda row: row["f1"])
    n_real_list = np.array([row["n_real"] for row in per_clip])
    n_pred_list = np.array([row["n_pred_0925"] for row in per_clip])
    topk_hit = sum(row["topk_hit"] for row in per_clip)
    n_syl_list = np.array([row["n_mid"] + 1 for row in per_clip])
    summary = {
        "clips": len(per_clip),
        "positions": len(labels),
        "positives": int(labels.sum()),
        "positive_rate": float(labels.mean()) if len(labels) else 0.0,
        "ap": _ap(scores, labels),
        "best_f1": best,
        "f1_at": sweep,
        "corr_count_model_real": float(np.corrcoef(n_pred_list, n_real_list)[0, 1]),
        "corr_count_model_nsyl": float(np.corrcoef(n_pred_list, n_syl_list)[0, 1]),
        "corr_count_real_nsyl": float(np.corrcoef(n_real_list, n_syl_list)[0, 1]),
        "count_mae": float(np.abs(n_pred_list - n_real_list).mean()),
        "topk_oracle": {
            "precision": topk_hit / max(int(n_real_list.sum()), 1),
            "recall": topk_hit / max(int(n_real_list.sum()), 1),
            "f1": 2 * topk_hit / max(int(n_real_list.sum() + n_real_list.sum()), 1),
        },
    }
    result = {"config": args.config, "checkpoint": args.checkpoint,
              "manifest": args.manifest, "style": style_name, "summary": summary,
              "per_clip": per_clip}
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=2),
                              encoding="utf-8")
    print(f"clip {summary['clips']} · vị trí {summary['positions']} · dương {summary['positives']} "
          f"({summary['positive_rate'] * 100:.1f}%) · AP {summary['ap']:.3f}")
    print(f"best F1 {best['f1']:.3f} @ {best['threshold']:.2f} "
          f"(P {best['precision']:.3f} R {best['recall']:.3f})")
    for row in sweep:
        print(f"  gate {row['threshold']:.3f}: F1 {row['f1']:.3f} "
              f"P {row['precision']:.3f} R {row['recall']:.3f}")
    print(f"count corr model-real {summary['corr_count_model_real']:.3f} · "
          f"model-nsyl {summary['corr_count_model_nsyl']:.3f} · "
          f"real-nsyl {summary['corr_count_real_nsyl']:.3f} · MAE {summary['count_mae']:.2f}")
    print(f"top-k oracle (cùng số pause thật): P=R={summary['topk_oracle']['recall']:.3f}")


if __name__ == "__main__":
    main()
