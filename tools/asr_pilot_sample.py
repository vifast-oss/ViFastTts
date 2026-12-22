"""Chọn mẫu clip cho pilot đối chiếu ASR với caption YouTube.

Mẫu gồm:
- clip đã qua diarization (other_s < 0.5) lấy từ các shard đã có `clip_other.jsonl`;
- một ít clip bị loại bởi `vienminh_prepare` vì lỗi chính tả caption (vd "thấtc")
  để thử xem ASR có sửa được và cứu dữ liệu hay không.

Mỗi dòng xuất ra có `id`, `audio_path`, `text` (caption gốc), `text_norm` (caption
đã chuẩn hoá âm tiết), `duration`, `parent`, `split`, `video_title`, `source`
(`kept_clean` hoặc `dropped_text`). Mẫu được chọn tất định theo `--seed`.

Chạy:
    .venv/bin/python tools/asr_pilot_sample.py \
        --out artifacts/asr_pilot/sample.jsonl \
        --per-video 7sSi9vgSkDw=6,Q6P1vEX0qy4=6,0T56D1r0Xng=6,uPWyMjS5tK8=4,ulj5JidUXOw=4,R0d2vMDKQWs=4
"""

from __future__ import annotations

import argparse
import json
import random
from collections import defaultdict
from pathlib import Path
from typing import Any


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def parse_per_video(raw: str) -> dict[str, int]:
    result: dict[str, int] = {}
    for part in raw.split(","):
        part = part.strip()
        if not part:
            continue
        video, count = part.split("=", 1)
        result[video.strip()] = int(count)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--splits-dir", default="data/vienminh/splits")
    parser.add_argument("--shards-dir", default="data/vienminh/review/diar_shards")
    parser.add_argument("--clips", default="data/vienminh/clips.jsonl")
    parser.add_argument("--quality", default="data/vienminh/quality.jsonl")
    parser.add_argument(
        "--per-video",
        default=(
            "7sSi9vgSkDw=6,Q6P1vEX0qy4=6,0T56D1r0Xng=6,"
            "uPWyMjS5tK8=4,ulj5JidUXOw=4,R0d2vMDKQWs=4"
        ),
    )
    parser.add_argument(
        "--include",
        default="7sSi9vgSkDw_0163,ulj5JidUXOw_0004,ulj5JidUXOw_0005",
        help="ID sạch cần chắc chắn có trong mẫu",
    )
    parser.add_argument(
        "--dropped",
        default="R0d2vMDKQWs_0114,R0d2vMDKQWs_0133",
        help="ID bị loại vì caption (parse_bad/fallback) để thử ASR cứu",
    )
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", default="artifacts/asr_pilot/sample.jsonl")
    parser.add_argument("--summary", default="artifacts/asr_pilot/sample_summary.json")
    args = parser.parse_args()

    splits: dict[str, dict[str, Any]] = {}
    for path in sorted(Path(args.splits_dir).glob("*.jsonl")):
        for row in read_jsonl(path):
            splits[row["id"]] = row

    clean_by_video: dict[str, set[str]] = defaultdict(set)
    for shard in sorted(p for p in Path(args.shards_dir).iterdir() if p.is_dir()):
        path = shard / "out" / "clip_other.jsonl"
        if not path.exists():
            print(f"[sample] bỏ qua {shard.name}: chưa có clip_other.jsonl")
            continue
        for row in read_jsonl(path):
            if row.get("other_s", 0.0) < 0.5:
                clean_by_video[row.get("video", "")].add(row["id"])

    include = {x.strip() for x in args.include.split(",") if x.strip()}
    rng = random.Random(args.seed)
    selected: list[dict[str, Any]] = []
    used: set[str] = set()

    for video, count in parse_per_video(args.per_video).items():
        candidates = sorted(
            cid for cid in clean_by_video.get(video, set()) if cid in splits and cid not in used
        )
        fixed = [cid for cid in candidates if cid in include]
        rest = [cid for cid in candidates if cid not in include]
        rng.shuffle(rest)
        picked = (fixed + rest)[:count]
        for cid in picked[:count]:
            row = splits[cid]
            selected.append(
                {
                    "id": cid,
                    "audio_path": row["audio_path"],
                    "text": row["text"],
                    "text_norm": row["text_norm"],
                    "duration": row["duration"],
                    "parent": row.get("parent", video),
                    "split": row.get("split"),
                    "video_title": row.get("video_title"),
                    "source": "kept_clean",
                    "other_s": 0.0,
                }
            )
            used.add(cid)
        print(f"[sample] {video}: có {len(candidates)} clip sạch, lấy {len(picked)}")

    # Clip bị loại vì caption: thử ASR xem có sửa được để cứu dữ liệu.
    quality = {row["id"]: row for row in read_jsonl(Path(args.quality))}
    for cid in [x.strip() for x in args.dropped.split(",") if x.strip()]:
        row = quality.get(cid)
        if row is None:
            print(f"[sample] bỏ qua {cid}: không có trong quality.jsonl")
            continue
        if cid in used:
            continue
        selected.append(
            {
                "id": cid,
                "audio_path": row["audio_path"],
                "text": row["text"],
                "text_norm": row["text_norm"],
                "duration": row["duration"],
                "parent": row.get("video"),
                "split": "dropped_text",
                "video_title": row.get("video_title"),
                "source": "dropped_text",
                "flags": row.get("flags"),
                "other_s": None,
            }
        )
        used.add(cid)

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as fh:
        for row in selected:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")

    summary = {
        "n": len(selected),
        "total_duration_s": round(sum(float(r["duration"]) for r in selected), 1),
        "by_source": {
            "kept_clean": sum(1 for r in selected if r["source"] == "kept_clean"),
            "dropped_text": sum(1 for r in selected if r["source"] == "dropped_text"),
        },
        "ids": [r["id"] for r in selected],
        "seed": args.seed,
    }
    summary_path = Path(args.summary)
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[sample] đã ghi {out_path} ({summary['n']} clip, {summary['total_duration_s']}s)")
    print(f"[sample] tóm tắt: {summary_path}")
    print(json.dumps(summary["by_source"], ensure_ascii=False))


if __name__ == "__main__":
    main()
