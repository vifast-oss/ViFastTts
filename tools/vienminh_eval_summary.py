#!/usr/bin/env python3
"""Gom kết quả chấm một checkpoint Viên Minh thành bảng so sánh ngắn.

Đọc các JSON chuẩn do `tools/vienminh_eval_clean_19.sh` / `tools/vienminh_eval.sh`
sinh ra (tf_syl_val, free_holdout, tone_real_val, tone_paths, creak) trong thư mục
run. Mục đích: tránh chép tay sai khi làm báo cáo; không thay thế việc đọc JSON thô.

Ví dụ:
    python tools/vienminh_eval_summary.py \
      --run old=artifacts/eval_vienminh_clean_19/acoustic_vienminh_19 \
      --run clean=artifacts/eval_vienminh_clean_19/acoustic_vienminh_clean_nr95 \
      --out-json artifacts/eval_vienminh_clean_19/summary.json \
      --out-md artifacts/eval_vienminh_clean_19/summary.md
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

CREAK_TONES = ("NANG", "NGA")


def _load(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _mean_of_tone_rmse(value: Any) -> float | None:
    if not isinstance(value, dict):
        return None
    means = [float(item["mean"]) for item in value.values() if isinstance(item, dict) and "mean" in item]
    return round(sum(means) / len(means), 1) if means else None


def summarize_run(run_dir: Path) -> dict[str, Any]:
    """Trích các khoá chính từ JSON của một run; thiếu file nào trả None khoá đó."""
    tf_syl = _load(run_dir / "tf_syl_val.json")
    free = _load(run_dir / "free_holdout.json")
    tone_real = _load(run_dir / "tone_real_val.json")
    tone_paths = _load(run_dir / "tone_paths.json")
    creak = _load(run_dir / "creak.json")
    summary: dict[str, Any] = {"run_dir": str(run_dir)}

    if tf_syl:
        summary["tf_syl_val"] = {
            "clips": tf_syl.get("clips"),
            "mel_l1_z": (tf_syl.get("mel_l1_z") or {}).get("mean"),
            "mel_mae_db": (tf_syl.get("mel_mae_db") or {}).get("mean"),
            "f0_rmse_cents_mean_by_tone": _mean_of_tone_rmse(tf_syl.get("f0_rmse_cents_by_tone")),
            "vuv_accuracy": tf_syl.get("vuv_accuracy"),
            "duration_mae_frames": (tf_syl.get("duration_mae_frames") or {}).get("mean"),
            "duration_mae_ms": tf_syl.get("duration_mae_ms"),
        }
    if free:
        summary["free_holdout"] = {
            "clips": free.get("clips"),
            "cer_mean": (free.get("cer") or {}).get("mean"),
            "cer_median": (free.get("cer") or {}).get("median"),
            "mel_l1_z": (free.get("mel_l1_z") or {}).get("mean"),
            "mel_mae_db": (free.get("mel_mae_db") or {}).get("mean"),
            "duration_mae_frames": (free.get("duration_mae_frames") or {}).get("mean"),
            "length_ratio": (free.get("length_ratio") or {}).get("mean"),
            "rtf": free.get("rtf"),
            "pause_f1": free.get("pause_f1"),
        }
    if tone_real:
        report = tone_real.get("report") or {}
        summary["tone_real_val"] = {"accuracy": report.get("accuracy"), "total": report.get("total")}
    if tone_paths:
        paths = tone_paths.get("paths") or {}
        summary["tone_paths"] = {
            "A_accuracy": (paths.get("A") or {}).get("accuracy"),
            "B_accuracy": (paths.get("B") or {}).get("accuracy"),
            "C_accuracy": (paths.get("C") or {}).get("accuracy"),
            "accuracy_drop_vs_A": tone_paths.get("accuracy_drop_vs_A"),
            "paired_abc": tone_paths.get("paired_abc"),
        }
    if creak:
        groups = creak.get("groups") or {}
        summary["creak"] = {
            "clips_used": creak.get("clips_used"),
            "tones": {
                tone: {
                    "real": groups.get(tone, {}).get("real"),
                    "synth": groups.get(tone, {}).get("synth"),
                    "delta": groups.get(tone, {}).get("delta_synth_minus_real"),
                }
                for tone in CREAK_TONES
                if tone in groups
            },
        }
    return summary


def render_markdown(summaries: dict[str, dict[str, Any]]) -> str:
    """Bảng markdown gọn: một dòng mỗi run, các cột chính."""
    lines = [
        "| run | val mel_l1_z | val F0 cents | val dur MAE ms | holdout CER | holdout mel | tone A | tone C | creak NẶNG HNR thật/synth |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for label, item in summaries.items():
        val = item.get("tf_syl_val") or {}
        free = item.get("free_holdout") or {}
        paths = item.get("tone_paths") or {}
        nang = ((item.get("creak") or {}).get("tones") or {}).get("NANG") or {}
        real_hnr = (nang.get("real") or {}).get("hnr")
        synth_hnr = (nang.get("synth") or {}).get("hnr")
        hnr = f"{real_hnr:.2f}/{synth_hnr:.2f}" if real_hnr is not None and synth_hnr is not None else "-"
        def fmt(value: Any, digits: int = 3) -> str:
            return "-" if value is None else f"{float(value):.{digits}f}"
        lines.append(
            "| " + " | ".join([
                label,
                fmt(val.get("mel_l1_z")),
                fmt(val.get("f0_rmse_cents_mean_by_tone"), 1),
                fmt(val.get("duration_mae_ms"), 1),
                fmt(free.get("cer_mean")),
                fmt(free.get("mel_l1_z")),
                fmt(paths.get("A_accuracy")),
                fmt(paths.get("C_accuracy")),
                hnr,
            ]) + " |"
        )
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--run", action="append", required=True, help="label=thư_mục_eval (lặp lại)")
    parser.add_argument("--out-json")
    parser.add_argument("--out-md")
    args = parser.parse_args()
    runs: dict[str, Path] = {}
    for spec in args.run:
        label, sep, directory = spec.partition("=")
        if not sep or not label or not directory:
            raise SystemExit(f"--run phải dạng label=dir, nhận: {spec}")
        runs[label] = Path(directory)
    summaries = {label: summarize_run(directory) for label, directory in runs.items()}
    markdown = render_markdown(summaries)
    print(markdown)
    if args.out_json:
        Path(args.out_json).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out_json).write_text(json.dumps(summaries, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if args.out_md:
        Path(args.out_md).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out_md).write_text(markdown, encoding="utf-8")


if __name__ == "__main__":
    main()
