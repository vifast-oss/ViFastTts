#!/usr/bin/env python
"""Lọc clip giọng học viên từ diarization pass B + marker văn bản.

Luật:
- other_s / duration >= 0,5: loại (diarization chắc chắn).
- other_s / duration >= 0,3 và text có marker mạnh: loại (sát ngưỡng).
- Còn lại: giữ. Marker đơn độc không đủ tin cậy vì Thầy cũng xưng "con".
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

STRONG_MARKERS = re.compile(
    r"(dạ con|dạ thầy|con xin|cho con hỏi|con muốn hỏi|con có hỏi|thưa thầy|"
    r"thưa sư|kính thưa|xin thầy|xin sư|sư ông cho con|con hỏi|dạ bạch|dạ con kính)",
    re.IGNORECASE,
)


def load_texts(path: Path) -> dict[str, str]:
    """Đọc id → text từ clips/manifest JSONL."""
    texts: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        texts[str(row["id"])] = str(row.get("text") or "")
    return texts


def classify(record: dict, text: str, threshold: float, near: float) -> str:
    """Trả lý do loại ('diar'|'near+marker') hoặc '' nếu giữ."""
    duration = float(record.get("duration") or 0.0)
    frac = float(record.get("other_s") or 0.0) / max(duration, 1e-9)
    if frac >= threshold:
        return "diar"
    if frac >= near and STRONG_MARKERS.search(text or ""):
        return "near+marker"
    return ""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--diar", required=True, help="clip_other.jsonl của pass B")
    parser.add_argument("--clips", required=True, help="clips/manifest JSONL có text")
    parser.add_argument("--out-drop", required=True, help="File ID cần loại")
    parser.add_argument("--report", default=None, help="JSON thống kê")
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument("--near", type=float, default=0.3)
    args = parser.parse_args()

    texts = load_texts(Path(args.clips))
    drops: list[tuple[str, str]] = []
    total = 0
    for line in Path(args.diar).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if "error" in row:
            continue
        total += 1
        reason = classify(row, texts.get(str(row["id"]), ""), args.threshold, args.near)
        if reason:
            drops.append((str(row["id"]), reason))
    drops.sort()
    Path(args.out_drop).write_text("\n".join(cid for cid, _ in drops) + ("\n" if drops else ""), encoding="utf-8")
    report = {
        "total": total,
        "dropped": len(drops),
        "diar": sum(1 for _, r in drops if r == "diar"),
        "near_marker": sum(1 for _, r in drops if r == "near+marker"),
        "threshold": args.threshold,
        "near": args.near,
    }
    if args.report:
        Path(args.report).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[student-filter] {total} clip · loại {len(drops)} "
          f"(diar {report['diar']}, near+marker {report['near_marker']}) → {args.out_drop}")


if __name__ == "__main__":
    main()
