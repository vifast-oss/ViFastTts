#!/usr/bin/env python3
"""Ghép segment Viên Minh thành **row dài cấp parent** (giữ nguyên âm thanh/nhãn).

Vì sao: manifest train hiện tại là từng segment (~1,5 s), mọi `gap` bị cắt ở 60 frame
(0,64 s). Trong khi đó parent có 12.721 khoảng nghỉ > 60 frame (tối đa 699 frame =
7,46 s) nằm **giữa** các segment. Model chỉ thấy tiếng nói ngắn + ngắt ngắn nên
không học được nhịp giảng Pháp (nghỉ dài, lên/xuống câu, hơi thở). Tool này ghép
các segment cùng parent (khi chỉ truyền `--segments`) và **khôi phục gap thật**
giữa các segment từ `frame_range` của hai segment kề nhau:

    gap_sau_âm_tiết_cuối_segment_i = start(segment_{i+1}) − end(âm_tiết_cuối_i)

Nhờ đó row dài chứa đúng nhãn thời lượng/gap như audio parent, không phải cắt lại
âm thanh, và pause dài không còn bị giới hạn 60 frame. Chỉ ghép parent còn **đủ
mọi segment gốc** khi truyền `--all-segments` (mặc định dùng để tránh audio không
nhãn ở chỗ segment bị loại).

Cách dùng:
    .venv/bin/python tools/vienminh_build_long_manifest.py \
      --segments data/vienminh/new_prepare_input_19_clean/manifests/\
train_dur_seg_slot4_filt_nr95_fixed.jsonl \
      --all-segments data/vienminh/new_prepare_input_19_clean/manifests/train_dur_seg.jsonl \
      --parent-manifest data/vienminh/new_prepare_input_19_clean/manifests/train_dur.jsonl \
      --out data/vienminh/new_prepare_input_19_clean/manifests/natural/train_long_nr95.jsonl \
      --qa-eval-out data/vienminh/new_prepare_input_19_clean/manifests/natural/qa_eval_long_nr95.jsonl \
      --qa-eval-frac 0.2
"""

from __future__ import annotations

import argparse
import collections
import json
import random
import statistics
from pathlib import Path
from typing import Any

#: 4 video Q&A trong bộ 19-talk hiện có (xem docs/VIENMINH_SMALL.md).
QA_VIDEOS = ("7kWUC2GnBeM", "B8cUraifjIM", "BNdDgAQDIJw", "UWqFsTj-xfU")


def _load_jsonl(path: str | Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def _merge_parent(parent: str, segments: list[dict[str, Any]]) -> dict[str, Any]:
    """Ghép các segment (đã sắp theo thời gian) của một parent thành row dài."""
    ordered = sorted(segments, key=lambda row: int(row["frame_range"][0]))
    durations: list[int] = []
    gaps: list[int] = []
    seg_durations: list[list[int]] = []
    syllables: list[Any] = []
    texts: list[str] = []
    segment_ids: list[str] = []
    for index, seg in enumerate(ordered):
        frames = int(seg["frame_range"][1]) - int(seg["frame_range"][0])
        seg_d = [int(value) for value in seg["durations"]]
        seg_g = [int(value) for value in seg["gaps"]]
        if int(seg.get("lead_frames") or 0) != 0:
            raise ValueError(f"{seg['id']}: lead_frames != 0")
        if len(seg_d) != len(seg_g) or len(seg_d) != len(seg["seg_durations"]):
            raise ValueError(f"{seg['id']}: lệch độ dài durations/gaps/seg_durations")
        if sum(seg_d) + sum(seg_g) != frames:
            raise ValueError(f"{seg['id']}: tổng nhãn != frame_range")
        start = int(seg["frame_range"][0])
        durations.extend(seg_d)
        gaps.extend(seg_g[:-1])
        end_last_syllable = start + sum(seg_d) + sum(seg_g[:-1])
        if index + 1 < len(ordered):
            gap = int(ordered[index + 1]["frame_range"][0]) - end_last_syllable
        else:
            gap = seg_g[-1]  # đuôi của segment cuối: giữ đúng như nhãn gốc (≤60 frame)
        if gap < 0:
            raise ValueError(f"{parent}: gap âm ({gap}) giữa {seg['id']} và segment kế")
        gaps.append(gap)
        for chunk in seg["seg_durations"]:
            if len(chunk) != 4:
                raise ValueError(f"{seg['id']}: seg_durations phải có 4 phần tử")
            seg_durations.append([int(value) for value in chunk])
        syllables.extend(seg["syllables"])
        if seg.get("text"):
            texts.append(str(seg["text"]))
        segment_ids.append(str(seg["id"]))
    first_frame = int(ordered[0]["frame_range"][0])
    last_frame = int(ordered[-1]["frame_range"][1])
    total_frames = sum(durations) + sum(gaps)
    if total_frames != last_frame - first_frame:
        raise ValueError(f"{parent}: tổng {total_frames} != span {last_frame - first_frame}")
    row: dict[str, Any] = {
        "id": parent,
        "parent": parent,
        "audio_path": ordered[0]["audio_path"],
        "frame_range": [first_frame, last_frame],
        "syllables": syllables,
        "durations": durations,
        "gaps": gaps,
        "lead_frames": 0,
        "text": " ".join(texts),
        "seg_durations": seg_durations,
        "seg_method": "parent_merge_v1",
        "seg_method_version": "v1",
        "segment_ids": segment_ids,
        "n_segments": len(ordered),
    }
    return row


def build_long_rows(
    segments: list[dict[str, Any]],
    *,
    all_segment_rows: list[dict[str, Any]] | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Gom segment theo parent và ghép; trả (rows, thống kê).

    `all_segment_rows`: nếu có, chỉ nhận parent có **đủ bộ id** trong manifest gốc.
    """
    grouped: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    for row in segments:
        grouped[str(row["parent"])].append(row)
    all_ids: dict[str, set[str]] = collections.defaultdict(set)
    if all_segment_rows is not None:
        for row in all_segment_rows:
            all_ids[str(row["parent"])].add(str(row["id"]))
    rows: list[dict[str, Any]] = []
    skipped_incomplete = 0
    skipped_error = 0
    for parent, group in grouped.items():
        if all_segment_rows is not None and {str(row["id"]) for row in group} != all_ids.get(parent, set()):
            skipped_incomplete += 1
            continue
        try:
            rows.append(_merge_parent(parent, group))
        except ValueError as exc:
            skipped_error += 1
            print(f"[skip] {parent}: {exc}")
    stats = {"parents": len(rows), "skipped_incomplete": skipped_incomplete, "skipped_error": skipped_error}
    return rows, stats


def _attach_metadata(
    rows: list[dict[str, Any]], parent_manifest: list[dict[str, Any]]
) -> None:
    """Thêm `video`, `style`, `video_title`, `source` từ manifest parent chunk."""
    info = {str(row["id"]): row for row in parent_manifest}
    for row in rows:
        chunk = info.get(str(row["parent"]))
        if chunk is None:
            raise ValueError(f"không tìm thấy parent {row['parent']} trong parent manifest")
        video = str(chunk.get("parent") or "")
        row["video"] = video
        row["style"] = "tra_loi" if video in QA_VIDEOS else "giang_phap"
        for key in ("video_title", "source", "source_url"):
            if key in chunk:
                row[key] = chunk[key]


def _style_hours(rows: list[dict[str, Any]], sample_rate: int = 24000, hop: int = 256) -> dict[str, float]:
    hours: dict[str, float] = collections.defaultdict(float)
    for row in rows:
        frames = int(row["frame_range"][1]) - int(row["frame_range"][0])
        hours[str(row.get("style", "?"))] += frames * hop / sample_rate / 3600.0
    return {key: round(value, 3) for key, value in hours.items()}


def _split_qa_eval(
    rows: list[dict[str, Any]], frac: float, seed: int
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Chia parent Q&A theo tỷ lệ cố định; trả (train, eval)."""
    if frac <= 0:
        return rows, []
    qa_indices = [index for index, row in enumerate(rows) if row.get("style") == "tra_loi"]
    by_video: dict[str, list[int]] = collections.defaultdict(list)
    for index in qa_indices:
        by_video[str(rows[index].get("video", ""))].append(index)
    hold: set[int] = set()
    rng = random.Random(seed)
    for indices in by_video.values():
        indices = sorted(indices, key=lambda index: str(rows[index]["id"]))
        rng.shuffle(indices)
        count = max(1, round(len(indices) * frac))
        hold.update(indices[:count])
    train = [row for index, row in enumerate(rows) if index not in hold]
    evaluation = [row for index, row in enumerate(rows) if index in hold]
    return train, evaluation


def _write_jsonl(path: str | Path, rows: list[dict[str, Any]]) -> None:
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def _describe(name: str, rows: list[dict[str, Any]]) -> None:
    if not rows:
        print(f"{name}: 0 row")
        return
    durations = [row["frame_range"][1] - row["frame_range"][0] for row in rows]
    gaps = [gap for row in rows for gap in row["gaps"]]
    long_pauses = sum(1 for gap in gaps if gap > 60)
    print(
        f"{name}: {len(rows)} row · {sum(durations) * 256 / 24000 / 3600:.2f} h (kể cả nghỉ) · "
        f"parent {statistics.median(durations):.0f} frame (median), max {max(durations)} · "
        f"gap>60: {long_pauses}/{len(gaps)} (max {max(gaps)}) · style/h: {_style_hours(rows)}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--segments", required=True)
    parser.add_argument("--all-segments", default="", help="manifest segment gốc để chỉ nhận parent đủ bộ")
    parser.add_argument("--parent-manifest", default="", help="manifest parent chunk để gắn video/style")
    parser.add_argument("--out", required=True)
    parser.add_argument("--qa-eval-out", default="")
    parser.add_argument("--qa-eval-frac", type=float, default=0.0)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--stats-out", default="")
    args = parser.parse_args()

    segments = _load_jsonl(args.segments)
    all_segments = _load_jsonl(args.all_segments) if args.all_segments else None
    rows, stats = build_long_rows(segments, all_segment_rows=all_segments)
    if args.parent_manifest:
        _attach_metadata(rows, _load_jsonl(args.parent_manifest))
    train_rows, qa_eval_rows = _split_qa_eval(rows, args.qa_eval_frac, args.seed)
    _write_jsonl(args.out, train_rows)
    if args.qa_eval_out:
        _write_jsonl(args.qa_eval_out, qa_eval_rows)
    _describe("train", train_rows)
    if args.qa_eval_out:
        _describe("qa_eval", qa_eval_rows)
    summary = {
        "segments": args.segments,
        "out": args.out,
        "qa_eval_out": args.qa_eval_out,
        "qa_eval_frac": args.qa_eval_frac,
        "seed": args.seed,
        "rows": len(train_rows),
        "qa_eval_rows": len(qa_eval_rows),
        "stats": stats,
        "style_hours": _style_hours(train_rows),
        "qa_eval_style_hours": _style_hours(qa_eval_rows),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    if args.stats_out:
        out = Path(args.stats_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
