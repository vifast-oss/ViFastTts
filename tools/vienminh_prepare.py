"""Viên Minh — lọc clip YouTube, chia split theo video, dựng corpus MFA.

Đầu vào là kết quả `vifasttts youtube-fetch` (`manifest.jsonl` + `clips.jsonl`).
Mỗi clip được đo chất lượng bằng `audit_clip_quality.analyze_clip` (SNR, clipping,
flatness, hf_ratio) rồi lọc theo ngưỡng; clip giữ lại được ghi vào:

- `splits/{train,val,holdout}.jsonl` — manifest có `id/audio_path/parent/text/syllables`
  (đúng schema `yt` của repo) + các số đo để truy vết.
- `mfa_corpus_<name>/<id>.{wav,lab}` — symlink WAV và text đã chuẩn hoá; `.lab` là
  các âm tiết `normalized` cách nhau bởi khoảng trắng (không dấu câu).
- `mfa_words.txt` — từ vựng duy nhất cho bước `mfa g2p` (OOV) + merge dictionary.
- `quality.jsonl` — mọi clip kèm cờ lọc (kể cả clip bị loại).
- `prepare_stats.json` — thống kê bộ lọc, phân bố metric, giờ theo split.

Chạy (từ repo root):
    .venv/bin/python tools/vienminh_prepare.py \
        --val-video hcD0... --holdout-video 7sSi... \
        --min-rate 1.0 --max-rate 5.5 --min-snr 18 --max-fallback 0.02
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import numpy as np

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
if str(_ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(_ROOT / "tools"))

from audit_clip_quality import analyze_clip


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    """Đọc JSONL; dòng rỗng bỏ qua."""
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def percentile(values: list[float], pct: float) -> float:
    """Percentile an toàn (bỏ NaN) — dùng cho báo cáo phân bố."""
    clean = [float(v) for v in values if math.isfinite(float(v))]
    return round(float(np.percentile(clean, pct)), 3) if clean else float("nan")


def norm_text(syllables: list[dict[str, Any]]) -> str:
    """Text dùng cho MFA: chỉ các âm tiết `normalized`, bỏ dấu câu."""
    return " ".join(str(item.get("normalized", "")).strip() for item in syllables).strip()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", default="data/vienminh")
    parser.add_argument("--val-video", action="append", default=[], help="Video ID đưa vào val")
    parser.add_argument("--holdout-video", action="append", default=[], help="Video ID đưa vào holdout")
    parser.add_argument("--min-seconds", type=float, default=2.0)
    parser.add_argument("--max-seconds", type=float, default=21.0,
                        help="clip youtube-fetch có thể dài 20,5 s do nới biên VAD")
    parser.add_argument("--min-rate", type=float, default=1.0,
                        help="âm tiết/giây tối thiểu (tính cả pause; giữ giọng chậm)")
    parser.add_argument("--max-rate", type=float, default=5.5, help="âm tiết/giây tối đa")
    parser.add_argument("--min-syllables", type=int, default=2,
                        help="bỏ mảnh 1 âm tiết (SlotDataset cũng lọc N<2)")
    parser.add_argument("--max-fallback", type=float, default=0.02,
                        help="tỉ lệ âm tiết fallback tối đa (0 = không chấp nhận OOV)")
    parser.add_argument("--min-snr", type=float, default=18.0, help="SNR tối thiểu (dB)")
    parser.add_argument("--max-flatness", type=float, default=0.2,
                        help="flatness tối đa (cao = ồn/nhạc); 1.0 = tắt lọc")
    parser.add_argument("--max-clip-frac", type=float, default=0.0005,
                        help="tỉ lệ mẫu chạm biên tối đa (clipping)")
    parser.add_argument("--max-zero-frac", type=float, default=0.30,
                        help="tỉ lệ mẫu đúng bằng 0 tối đa (đoạn lặng số dài)")
    parser.add_argument("--mfa-name", default="mfa_corpus_vm",
                        help="tên thư mục corpus; DB MFA = ~/Documents/MFA/<tên>/<tên>.db")
    parser.add_argument("--drop-list", default="",
                        help="file ID cần bỏ (vd drop_other_ge_0p5.txt của diarize_filter.py)")
    args = parser.parse_args()

    out = Path(args.out_dir)
    manifest_path = out / "manifest.jsonl"
    clips_path = out / "clips.jsonl"
    if not manifest_path.exists() or not clips_path.exists():
        raise FileNotFoundError(f"Thiếu {manifest_path} hoặc {clips_path} — chạy youtube-fetch trước")

    manifest_by_id = {str(row["id"]): row for row in load_jsonl(manifest_path)}
    clips = load_jsonl(clips_path)
    val_videos = set(args.val_video)
    holdout_videos = set(args.holdout_video)
    overlap = val_videos & holdout_videos
    if overlap:
        raise ValueError(f"Video vừa val vừa holdout: {sorted(overlap)}")

    mfa_dir = out / args.mfa_name
    mfa_dir.mkdir(parents=True, exist_ok=True)
    drop_ids: set[str] = set()
    if args.drop_list:
        drop_ids = {line.strip() for line in Path(args.drop_list).read_text(encoding="utf-8").splitlines()
                    if line.strip()}
    splits_dir = out / "splits"
    splits_dir.mkdir(parents=True, exist_ok=True)

    filters: Counter = Counter()
    quality_rows: list[dict[str, Any]] = []
    kept_by_split: dict[str, list[dict[str, Any]]] = defaultdict(list)
    seen_text: set[str] = set()
    seen_audio: set[str] = set()
    words: set[str] = set()
    metrics_all: dict[str, list[float]] = defaultdict(list)
    # Dọn symlink/lab cũ để tránh clip bị loại vẫn còn trong corpus.
    for old in list(mfa_dir.glob("*.wav")) + list(mfa_dir.glob("*.lab")):
        old.unlink()

    for index, clip in enumerate(clips, 1):
        clip_id = str(clip["id"])
        video = str(clip.get("video", "unknown"))
        title = str(clip.get("video_title", ""))
        row = manifest_by_id.get(clip_id)
        flags: list[str] = []
        if row is None:
            flags.append("missing_manifest")
            audio_path = str(clip.get("audio_path", ""))
            syllables = []
            text = str(clip.get("text", ""))
        else:
            audio_path = str(row.get("audio_path", clip.get("audio_path", "")))
            syllables = list(row.get("syllables", []))
            text = str(row.get("text", ""))
        audio = Path(audio_path)
        metrics: dict[str, Any] = {}
        if not audio.exists():
            flags.append("missing_audio")
        else:
            metrics = analyze_clip(str(audio))
            if "error" in metrics:
                flags.append("audio_error")

        if not syllables:
            flags.append("empty_syllables")
        if len(syllables) < args.min_syllables:
            flags.append("too_few_syllables")
        n_bad = sum(1 for item in syllables if str(item.get("status")) != "VALID")
        if n_bad:
            flags.append("parse_bad")
        # YouTube auto-caption chèn nhãn sự kiện phi lời như [khịt mũi], [ca hát];
        # giữ lại sẽ dạy model phát âm chính nhãn đó. Bỏ cả clip.
        if re.search(r"\[[^\]]+\]", text):
            flags.append("annotation")
        fallback_ratio = float(clip.get("fallback_ratio", 1.0))
        if fallback_ratio > args.max_fallback:
            flags.append("fallback")
        text_norm = norm_text(syllables) if syllables else ""
        duration = float(metrics.get("dur_s", clip.get("duration", 0.0)) or 0.0)
        speech_rate = len(syllables) / duration if duration > 0 else 0.0
        if duration < args.min_seconds:
            flags.append("too_short")
        if duration > args.max_seconds:
            flags.append("too_long")
        if speech_rate < args.min_rate:
            flags.append("too_slow")
        if speech_rate > args.max_rate:
            flags.append("too_fast")
        if "error" not in metrics:
            if float(metrics.get("snr_db", 0.0)) < args.min_snr:
                flags.append("noisy")
            if float(metrics.get("flatness", 0.0)) > args.max_flatness:
                flags.append("flatness")
            if float(metrics.get("clip_frac", 0.0)) > args.max_clip_frac:
                flags.append("clipping")
            if float(metrics.get("zero_frac", 0.0)) > args.max_zero_frac:
                flags.append("zero_frac")

        # Khoá audio: hash nội dung WAV (đủ nhanh, bắt bản trùng thật).
        audio_hash = ""
        if audio.exists():
            audio_hash = hashlib.sha1(audio.read_bytes()).hexdigest()
        if text_norm and text_norm in seen_text:
            flags.append("duplicate_text")
        if audio_hash and audio_hash in seen_audio:
            flags.append("duplicate_audio")
        if clip_id in drop_ids:
            flags.append("diar_other")

        qrow = {
            "id": clip_id,
            "video": video,
            "video_title": title,
            "start": clip.get("start"),
            "end": clip.get("end"),
            "audio_path": audio_path,
            "text": text,
            "text_norm": text_norm,
            "duration": round(duration, 3),
            "n_syllables": len(syllables),
            "speech_rate": round(speech_rate, 3),
            "n_bad": n_bad,
            "fallback_ratio": fallback_ratio,
            "flags": flags,
            "metrics": {key: (round(float(value), 4) if isinstance(value, (int, float)) else value)
                        for key, value in metrics.items()},
        }
        quality_rows.append(qrow)
        for key in ("snr_db", "flatness", "clip_frac", "zero_frac", "hf_ratio", "hf_ratio_quiet"):
            value = metrics.get(key)
            if isinstance(value, (int, float)) and math.isfinite(float(value)):
                metrics_all[key].append(float(value))
        metrics_all["speech_rate"].append(speech_rate)
        metrics_all["duration"].append(duration)

        if flags:
            for flag in flags:
                filters[flag] += 1
            continue
        seen_text.add(text_norm)
        seen_audio.add(audio_hash)
        if video in val_videos:
            split = "val"
        elif video in holdout_videos:
            split = "holdout"
        else:
            split = "train"
        clip_row = {
            "id": clip_id,
            "audio_path": audio_path,
            "parent": video,
            "text": text,
            "text_norm": text_norm,
            "duration": round(duration, 3),
            "syllables": syllables,
            "source": "youtube:@todinhbuulong",
            "split": split,
            "video_title": title,
            "speech_rate": round(speech_rate, 3),
            "metrics": qrow["metrics"],
        }
        kept_by_split[split].append(clip_row)
        words.update(text_norm.split())
        wav_link = mfa_dir / f"{clip_id}.wav"
        if not wav_link.exists():
            os.symlink(audio.resolve(), wav_link)
        (mfa_dir / f"{clip_id}.lab").write_text(text_norm + "\n", encoding="utf-8")
        if index % 200 == 0:
            print(f"[prepare] {index}/{len(clips)} clip · giữ {sum(len(v) for v in kept_by_split.values())}",
                  flush=True)

    stats: dict[str, Any] = {
        "out_dir": str(out),
        "filters": dict(filters),
        "kept": sum(len(v) for v in kept_by_split.values()),
        "kept_hours": round(sum(r["duration"] for group in kept_by_split.values() for r in group) / 3600, 3),
        "mfa_name": args.mfa_name,
        "mfa_db": str(Path.home() / "Documents" / "MFA" / args.mfa_name / f"{args.mfa_name}.db"),
        "split_videos": {"val": sorted(val_videos), "holdout": sorted(holdout_videos)},
        "splits": {},
        "metric_percentiles": {
            key: {str(p): percentile(values, p) for p in (1, 5, 10, 25, 50, 75, 90, 95, 99)}
            for key, values in metrics_all.items()
        },
        "thresholds": {
            "min_seconds": args.min_seconds, "max_seconds": args.max_seconds,
            "min_rate": args.min_rate, "max_rate": args.max_rate,
            "max_fallback": args.max_fallback, "min_snr": args.min_snr,
            "max_flatness": args.max_flatness, "max_clip_frac": args.max_clip_frac,
            "max_zero_frac": args.max_zero_frac,
        },
    }
    for split in ("train", "val", "holdout"):
        group = sorted(kept_by_split.get(split, []), key=lambda r: r["id"])
        path = splits_dir / f"{split}.jsonl"
        path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in group) + "\n",
                        encoding="utf-8")
        stats["splits"][split] = {
            "clips": len(group),
            "hours": round(sum(r["duration"] for r in group) / 3600, 3),
            "syllables": sum(len(r["syllables"]) for r in group),
            "videos": sorted({r["parent"] for r in group}),
            "speech_rate_p50": percentile([r["speech_rate"] for r in group], 50),
        }
    (out / "quality.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in quality_rows) + "\n", encoding="utf-8")
    (out / "prepare_stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1),
                                            encoding="utf-8")
    (out / "mfa_words.txt").write_text("\n".join(sorted(words)) + "\n", encoding="utf-8")
    print(json.dumps({key: stats[key] for key in ("kept", "kept_hours", "filters", "splits")},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
