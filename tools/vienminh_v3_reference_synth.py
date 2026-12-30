#!/usr/bin/env python3
"""Tổng hợp v3 kèm reference prompt tạm: F0 của audio tham chiếu → Synthesizer → WORLD shift.

Đây là đường reference/prompt tạm (chưa phải reference encoder học được): vùng F0 của
giọng ra được dịch về log-F0 trung bình của 3–6 s audio thầy; giữ formant, không đổi
tốc độ/nghỉ. Dùng để nghe thử A/B trước khi có F0 conditioning nội tại.

Chạy:
    .venv/bin/python tools/vienminh_v3_reference_synth.py \
      --config configs/vienminh_v3_cfm.yaml \
      --checkpoint runs/acoustic_vienminh_v3_long/ckpt_8000.pt \
      --texts artifacts/.../texts.json \
      --reference-audio data/.../tham_chieu/*.wav \
      --out-dir artifacts/.../ref_demo --flow-nfe 4 --sharpen-alpha 0.75
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
for extra in (ROOT, ROOT / "tools"):
    if str(extra) not in sys.path:
        sys.path.insert(0, str(extra))


def _load_texts(path: Path) -> list[dict]:
    """Đọc JSON list `{id,text}` hoặc JSONL `{id,text}`."""
    raw = path.read_text(encoding="utf-8")
    if path.suffix == ".jsonl":
        return [json.loads(line) for line in raw.splitlines() if line.strip()]
    data = json.loads(raw)
    if isinstance(data, dict):
        data = data.get("texts") or data.get("items") or []
    return list(data)


def _reference_files(items: list[str]) -> list[Path]:
    files: list[Path] = []
    for item in items:
        path = Path(item)
        if path.is_dir():
            files.extend(sorted(path.glob("*.wav")))
        else:
            files.append(path)
    if not files:
        raise SystemExit("không tìm thấy audio tham chiếu")
    return files


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--config", required=True)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--vocoder-checkpoint", default=None,
                        help="checkpoint vocoder thay cho Vocos pretrained (A/B fine-tune)")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--texts", help="JSON list [{id,text}]")
    source.add_argument("--manifest", help="JSONL [{id,text}]")
    parser.add_argument("--reference-audio", nargs="+", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--out-json", default=None)
    parser.add_argument("--style", default=None, help="giang_phap|tra_loi")
    parser.add_argument("--speed", type=float, default=None,
                        help="mặc định inference.speed của config")
    parser.add_argument("--flow-nfe", type=int, default=None)
    parser.add_argument("--sharpen-alpha", type=float, default=None)
    parser.add_argument("--gate-threshold", type=float, default=None,
                        help="mặc định inference.gate_threshold (cao = lọc bớt vi-nghỉ)")
    parser.add_argument("--pause-cap-frames", type=int, default=None,
                        help="chặn trên gap frame (short preset; 0 = không chặn)")
    parser.add_argument("--target-hz", type=float, default=None,
                        help="ghi đè F0 đích (Hz); mặc định inference.reference_target_hz_by_style "
                             "hoặc trung bình log-F0 của reference")
    parser.add_argument("--f0-scale", type=float, default=None,
                        help="co/giãn biên độ ngữ điệu F0 (1 = giữ nguyên; <1 = bớt lên xuống)")
    parser.add_argument("--f0-range-scale", type=float, default=None,
                        help="co/giãn biên độ F0 bằng WORLD quanh trung bình (1 = giữ; <1 = bớt lên xuống); "
                             "mặc định inference.reference_f0_range_scale_by_style")
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--no-ref-shift", action="store_true",
                        help="chỉ synthesize, không dịch F0 (để so sánh)")
    args = parser.parse_args()

    from vienminh_v3_ref_shift import mean_log_f0, retune_world

    from vifasttts.infer import Synthesizer

    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    inference = cfg.setdefault("inference", {})
    if args.style is not None:
        inference["style"] = args.style
    if args.flow_nfe is not None:
        inference["flow_nfe"] = args.flow_nfe
    if args.sharpen_alpha is not None:
        inference["sharpen_alpha"] = args.sharpen_alpha
        inference["sharpen_alpha_by_style"] = {}  # cờ dòng lệnh thắng mapping style
    if args.pause_cap_frames is not None:
        inference["pause_cap_frames"] = args.pause_cap_frames
    speed = float(args.speed if args.speed is not None else inference.get("speed", 1.0))
    gate_threshold = float(args.gate_threshold if args.gate_threshold is not None
                           else inference.get("gate_threshold", 0.5))
    style_name = args.style or str(inference.get("style", "giang_phap"))
    target_hz_arg = args.target_hz
    if target_hz_arg is None:
        target_hz_arg = (inference.get("reference_target_hz_by_style") or {}).get(
            style_name, inference.get("reference_target_hz"))
    range_scale = args.f0_range_scale
    if range_scale is None:
        range_scale = (inference.get("reference_f0_range_scale_by_style") or {}).get(
            style_name, inference.get("reference_f0_range_scale", 1.0))
    range_scale = float(range_scale or 1.0)
    effective_alpha = float(
        args.sharpen_alpha if args.sharpen_alpha is not None
        else (inference.get("sharpen_alpha_by_style") or {}).get(
            style_name, inference.get("sharpen_alpha", 0.0)) or 0.0
    )
    # Mặc định reference prompt dùng F0 shift qua WORLD, không bật model f0_shift_st (yếu).
    rows = _load_texts(Path(args.texts if args.texts else args.manifest))
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    refs = _reference_files(args.reference_audio)
    target_log = None
    target_hz = None
    if not args.no_ref_shift:
        logs = [mean_log_f0(path)[0] for path in refs]
        target_log = float(sum(logs) / len(logs))
        if target_hz_arg is not None:
            target_log = math.log(float(target_hz_arg))
        target_hz = math.exp(target_log)
        print(f"reference: {len(refs)} file, mean log-F0 {target_log:.4f} (≈{target_hz:.1f} Hz)")

    synth = Synthesizer(cfg, args.checkpoint, vocoder_checkpoint=args.vocoder_checkpoint,
                        device=args.device)
    clips = []
    for index, row in enumerate(rows):
        rid = str(row.get("id", f"clip_{index:03d}"))
        text = str(row.get("text", "")).strip()
        if not text:
            continue
        wav_path = out_dir / f"{rid}.wav"
        synth.synthesize(text, wav_path, speed=speed, gate_threshold=gate_threshold,
                         f0_scale=float(args.f0_scale) if args.f0_scale is not None else 1.0)
        entry = {"id": rid, "text": text, "wav": str(wav_path)}
        if target_log is not None:
            src_log, _, _ = mean_log_f0(wav_path)
            semitones = (target_log - src_log) * 12.0 / math.log(2.0)
            _, shifted_log = retune_world(wav_path, wav_path, target_log, range_scale)
            entry.update({"shift_st": round(semitones, 3), "src_hz": round(math.exp(src_log), 2),
                          "shifted_hz": round(math.exp(shifted_log), 2)})
        clips.append(entry)
        print(f"[ref] {index + 1}/{len(rows)} {rid} "
              + (f"shift {entry['shift_st']:+.2f} st" if target_log is not None else "raw"))

    summary = {
        "config": args.config, "checkpoint": args.checkpoint,
        "vocoder_checkpoint": args.vocoder_checkpoint or getattr(synth, "vocoder_checkpoint", None),
        "reference_files": [str(p) for p in refs],
        "target_hz": target_hz, "style": inference.get("style"),
        "flow_nfe": inference.get("flow_nfe"), "sharpen_alpha": effective_alpha,
        "gate_threshold": gate_threshold, "speed": speed,
        "pause_cap_frames": int(inference.get("pause_cap_frames", 0) or 0),
        "f0_scale": float(args.f0_scale) if args.f0_scale is not None else 1.0,
        "f0_range_scale": range_scale,
        "clips": clips,
    }
    out_json = Path(args.out_json) if args.out_json else out_dir / "reference_synth_summary.json"
    out_json.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"xong {len(clips)} clip → {out_dir}")


if __name__ == "__main__":
    main()
