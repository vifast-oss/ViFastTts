"""Kiểm timing nhãn âm tiết Viên Minh trên manifest segment.

- Bất biến: `lead_frames == 0` (row segment), `T == Σdurations + Σgaps`,
  `Σseg_durations[i] == durations[i]`, gap ≤ trần, `frame_range` nằm trong audio.
- Độc lập tương đối: đọc TextGrid MFA cô lập của các row đã sửa và kiểm số từ,
  sai lệch thời lượng từ so với manifest, phone > 0,5 s, floor/coverage.
- So phân bố onset/duration của nhóm sửa với nhóm giữ nguyên và bản gốc.

Đây là audit cấu trúc + alignment; KHÔNG thay thế nghe kiểm hay ground truth
timing âm tiết. Chạy:

    python tools/vienminh_timing_audit.py \
        --manifest data/vienminh/new_prepare_input_19_clean/manifests/train_dur_seg_slot4_filt_fixed.jsonl \
        --baseline-manifest data/vienminh/new_prepare_input_19_clean/manifests/train_dur_seg_slot4_filt.jsonl \
        --mfa-dir artifacts/label_fix/mfa_all/aligned \
        --mfa-dir artifacts/label_fix/content_fix/aligned \
        --out artifacts/label_fix/final_fix/timing_audit.json \
        --drop-out artifacts/label_fix/final_fix/timing_drop_ids.json
"""

from __future__ import annotations

import argparse
import json
import statistics
from collections import Counter
from pathlib import Path
from typing import Any

from mfa_to_durations import HARD_PHONE_SECONDS, SILENCE_PHONES, parse_long_textgrid

SR = 24000
HOP = 256
MAX_GAP_FRAMES = 60
MIN_FRAMES = 23


def read_jsonl(path: str | Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines()
            if line.strip()]


def percentile(values: list[float], q: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(len(ordered) * q))]


def summary(values: list[float]) -> dict[str, float | None]:
    return {
        "n": len(values),
        "mean": round(statistics.mean(values), 4) if values else None,
        "p50": round(percentile(values, 0.5), 4) if values else None,
        "p95": round(percentile(values, 0.95), 4) if values else None,
        "p99": round(percentile(values, 0.99), 4) if values else None,
        "max": round(max(values), 4) if values else None,
    }


def manifest_checks(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Kiểm bất biến manifest + thống kê onset/duration (frame)."""
    failures: Counter[str] = Counter()
    onset_ratios: list[float] = []
    durations: list[int] = []
    spans: list[int] = []
    for row in rows:
        count = len(row.get("syllables") or [])
        durations_row = [int(value) for value in row.get("durations") or []]
        gaps = [int(value) for value in row.get("gaps") or []]
        segments = row.get("seg_durations") or []
        frame_range = row.get("frame_range") or [0, 0]
        span = int(frame_range[1]) - int(frame_range[0])
        spans.append(span)
        if not (len(durations_row) == len(gaps) == len(segments) == count):
            failures["lengths"] += 1
        if int(row.get("lead_frames") or 0) != 0:
            failures["lead_nonzero"] += 1
        if int(row.get("lead_frames") or 0) + sum(durations_row) + sum(gaps) != span:
            failures["invariant"] += 1
        if max(gaps, default=0) > MAX_GAP_FRAMES:
            failures["gap_gt_max"] += 1
        if span < MIN_FRAMES:
            failures["too_short"] += 1
        if any(value < 0 for value in durations_row + gaps):
            failures["negative"] += 1
        for index, segment in enumerate(segments):
            if len(segment) != 4:
                failures["seg_slots"] += 1
            elif index < len(durations_row) and sum(segment) != durations_row[index]:
                failures["seg_sum"] += 1
            elif segment and any(value < 0 for value in segment):
                failures["seg_negative"] += 1
        for duration, segment in zip(durations_row, segments):
            durations.append(duration)
            if duration > 0 and segment:
                onset_ratios.append(segment[0] / duration)
    return {
        "rows": len(rows),
        "hours": round(sum(spans) * HOP / SR / 3600, 3),
        "failures": dict(failures),
        "span": summary(spans),
        "duration_frames": summary([float(value) for value in durations]),
        "onset_ratio": summary(onset_ratios),
    }


def textgrid_checks(
    rows: list[dict[str, Any]], mfa_dirs: list[Path], *, mfa: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Đối chiếu TextGrid MFA với manifest cho các row có TextGrid."""
    bad: dict[str, list[str]] = {"word_count": [], "duration": [], "phone_over_hard": []}
    max_phones: list[float] = []
    covers: list[float] = []
    floors: list[float] = []
    audited = 0
    missing: list[str] = []
    for row in rows:
        segment_id = str(row["id"])
        path = next((folder / f"{segment_id}.TextGrid" for folder in mfa_dirs
                     if (folder / f"{segment_id}.TextGrid").exists()), None)
        if path is None:
            if mfa is not None:
                missing.append(segment_id)
            continue
        audited += 1
        tiers = parse_long_textgrid(path)
        words = [(float(a), float(b), str(label)) for a, b, label in tiers.get("words", [])
                 if str(label).strip()]
        phones = [(float(a), float(b), str(label)) for a, b, label in tiers.get("phones", [])
                  if str(label).strip().lower() not in SILENCE_PHONES]
        if len(words) != len(row.get("syllables") or []):
            bad["word_count"].append(segment_id)
        manifest_seconds = [int(value) * HOP / SR for value in row.get("durations") or []]
        word_seconds = [b - a for a, b, _ in words]
        if len(manifest_seconds) == len(word_seconds):
            error = max((abs(a - b) for a, b in zip(manifest_seconds, word_seconds)), default=0.0)
            if error > 0.015:
                bad["duration"].append(segment_id)
        phone_seconds = [b - a for a, b, _ in phones]
        max_phone = max(phone_seconds, default=0.0)
        max_phones.append(max_phone)
        if max_phone > HARD_PHONE_SECONDS:
            bad["phone_over_hard"].append(segment_id)
        if len(words) > 1:
            span = words[-1][1] - words[0][0]
            covers.append(sum(word_seconds) / span if span > 0 else 0.0)
        if word_seconds:
            floors.append(sum(1 for value in word_seconds if value <= 0.055) / len(word_seconds))
    return {
        "audited_rows": audited,
        "missing_textgrid": len(missing),
        "missing_examples": missing[:10],
        "failures": {key: {"count": len(value), "examples": value[:10]} for key, value in bad.items()},
        "max_phone_seconds": summary(max_phones),
        "coverage": summary(covers),
        "floor_rate": summary(floors),
    }


def compare_groups(
    rows: list[dict[str, Any]], baseline_ids: set[str], mfa_dirs: list[Path]
) -> dict[str, Any]:
    """So nhóm có TextGrid (đã sửa) với nhóm giữ nguyên."""
    has_grid = {str(row["id"]) for row in rows
                if any((folder / f"{row['id']}.TextGrid").exists() for folder in mfa_dirs)}
    changed = [row for row in rows if str(row["id"]) in has_grid]
    unchanged = [row for row in rows if str(row["id"]) not in has_grid]
    return {
        "changed_or_content": manifest_checks(changed),
        "unchanged": manifest_checks(unchanged),
        "baseline_ids": len(baseline_ids),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--baseline-manifest")
    parser.add_argument("--mfa-dir", action="append", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--drop-out")
    parser.add_argument("--hard-phone-seconds", type=float, default=HARD_PHONE_SECONDS)
    args = parser.parse_args()

    rows = read_jsonl(args.manifest)
    mfa_dirs = [Path(path) for path in args.mfa_dir]
    baseline_ids = set()
    baseline_report: dict[str, Any] | None = None
    if args.baseline_manifest:
        baseline_rows = read_jsonl(args.baseline_manifest)
        baseline_ids = {str(row["id"]) for row in baseline_rows}
        baseline_report = manifest_checks(baseline_rows)
    checks = manifest_checks(rows)
    grid = textgrid_checks(rows, mfa_dirs, mfa=checks)
    groups = compare_groups(rows, baseline_ids, mfa_dirs)
    drop_ids = sorted(
        set(grid["failures"]["word_count"]["examples"])
        | set(grid["failures"]["duration"]["examples"])
        | set(grid["failures"]["phone_over_hard"]["examples"])
    )
    # Không ghi đè hard-phone: lấy đủ danh sách từ bad, không chỉ examples.
    if args.drop_out:
        all_bad: set[str] = set()
        # Chạy lại nhẹ chỉ để gom đủ id vi phạm phone > ngưỡng.
        for row in rows:
            sid = str(row["id"])
            path = next((folder / f"{sid}.TextGrid" for folder in mfa_dirs
                         if (folder / f"{sid}.TextGrid").exists()), None)
            if path is None:
                continue
            tiers = parse_long_textgrid(path)
            phones = [(float(a), float(b), str(label)) for a, b, label in tiers.get("phones", [])
                      if str(label).strip().lower() not in SILENCE_PHONES]
            if any(b - a > args.hard_phone_seconds for a, b, _ in phones):
                all_bad.add(sid)
        drop_ids = sorted(set(drop_ids) | all_bad)
        Path(args.drop_out).write_text(json.dumps(drop_ids, ensure_ascii=False, indent=1), encoding="utf-8")
    report = {
        "manifest": str(args.manifest),
        "checks": checks,
        "baseline": baseline_report,
        "mfa": grid,
        "groups": groups,
        "drop_candidates": len(drop_ids),
        "drop_candidates_examples": drop_ids[:20],
    }
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    failed = checks["failures"]
    print(f"{checks['rows']} row · {checks['hours']} h · bất biến lỗi {failed or 'KHÔNG'} · "
          f"MFA {grid['audited_rows']} row · word lệch {grid['failures']['word_count']['count']} · "
          f"dur lệch {grid['failures']['duration']['count']} · phone>{args.hard_phone_seconds}s "
          f"{grid['failures']['phone_over_hard']['count']}")
    print(f"Report: {out_path}")


if __name__ == "__main__":
    main()
