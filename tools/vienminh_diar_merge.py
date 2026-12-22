"""Gộp kết quả `diarize_filter.py` chạy shard theo từng video.

Mỗi shard (`<video>/out/clip_other.jsonl`) đã dùng đúng video của nó làm anchor
`spk0`; script chỉ gộp, ưu tiên bản ghi thuộc shard trùng `video`, rồi xuất
`clip_other.jsonl` + `drop_other_ge_<t>.txt` + `summary.json` chung để filter.

Chạy:
    .venv/bin/python tools/vienminh_diar_merge.py \
        --shards data/vienminh/review/diar_shards \
        --out-dir data/vienminh/review/diar --threshold 0.5
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Any


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--shards", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--threshold", type=float, default=0.5)
    args = parser.parse_args()

    shards_dir = Path(args.shards)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    records: dict[str, dict[str, Any]] = {}
    source_video: dict[str, str] = {}
    shard_summaries: list[tuple[str, dict[str, Any]]] = []
    for shard in sorted(p for p in shards_dir.iterdir() if p.is_dir()):
        path = shard / "out" / "clip_other.jsonl"
        summary_path = shard / "out" / "summary.json"
        if not path.exists():
            print(f"[merge] bỏ {shard.name}: chưa có clip_other.jsonl")
            continue
        video = shard.name
        if summary_path.exists():
            shard_summaries.append((video, json.loads(summary_path.read_text(encoding="utf-8"))))
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            record = json.loads(line)
            if "error" in record:
                continue
            record_id = str(record["id"])
            previous = records.get(record_id)
            # Clip thật của video chỉ xuất hiện ở shard đó. Anchor gI84 bị thêm vào
            # mọi shard khác nên bản "đúng video" là bản duy nhất đáng tin.
            if previous is None or (record.get("video") == video and source_video.get(record_id) != video):
                records[record_id] = record
                source_video[record_id] = video

    ordered = sorted(records.values(), key=lambda r: r["id"])
    out_dir.joinpath("clip_other.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in ordered) + ("\n" if ordered else ""),
        encoding="utf-8")
    drop = [r["id"] for r in ordered if float(r.get("other_s", 0.0)) >= args.threshold]
    threshold_name = str(args.threshold).replace(".", "p")
    out_dir.joinpath(f"drop_other_ge_{threshold_name}.txt").write_text(
        "\n".join(drop) + ("\n" if drop else ""), encoding="utf-8")

    total_s = sum(float(r.get("duration", 0.0)) for r in ordered)
    other_s = sum(float(r.get("other_s", 0.0)) for r in ordered)
    by_video: dict[str, dict[str, float]] = defaultdict(
        lambda: {"clips": 0, "hours": 0.0, "other_s": 0.0, "drop": 0})
    for record in ordered:
        entry = by_video[str(record.get("video", "unknown"))]
        entry["clips"] += 1
        entry["hours"] += float(record.get("duration", 0.0)) / 3600
        entry["other_s"] += float(record.get("other_s", 0.0))
        entry["drop"] += int(float(record.get("other_s", 0.0)) >= args.threshold)
    anchor_fail = [r["id"] for r in ordered
                   if r.get("anchor_dom", 0) != 0 or r.get("anchor_cov", 1) < 0.95]
    video_anchors = {}
    for shard_video, summary in shard_summaries:
        for video, anchors in (summary.get("video_anchors") or {}).items():
            if video == shard_video and video not in video_anchors:
                video_anchors[video] = anchors
    summary = {
        "clips": len(ordered),
        "hours": round(total_s / 3600, 3),
        "other_hours": round(other_s / 3600, 4),
        "other_pct": round(other_s / max(total_s, 1e-9) * 100, 3),
        "threshold_s": args.threshold,
        "drop_clips": len(drop),
        "anchor_fail_ids": anchor_fail,
        "video_anchors": video_anchors,
        "by_video": {v: {k: round(x, 4) for k, x in e.items()} for v, e in sorted(by_video.items())},
    }
    out_dir.joinpath("summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1),
                                                encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
