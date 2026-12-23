"""Thêm syllables/text_norm cho clip ứng viên Viên Minh.

Đầu vào là JSONL có ``text`` (từ ``vienminh_words_to_clips.py``). Dùng đúng
frontend của repo (``frontend.pipeline.parse_text``) để tách âm tiết, ghi thêm
``syllables``, ``text_norm``, ``n_syllables``, ``fallback_ratio``; chưa thay thế
QC/Pali — đây là lớp hình thức để đi tiếp prepare/MFA.

    .venv/bin/python tools/vienminh_syllabify.py \
      --clips data/vienminh/new_sources/official_clips_partial.jsonl \
      --out data/vienminh/new_sources/official_clips_syllables.jsonl
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

from vifasttts.frontend.pipeline import parse_text


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def syllabify_clip(row: dict[str, Any]) -> dict[str, Any]:
    syllables = [asdict(item) for item in parse_text(str(row.get("text", "")))]
    text_norm = " ".join(str(item.get("normalized", "")).strip() for item in syllables).strip()
    # status có thể là enum; so sánh theo giá trị đã serialize
    n_bad = sum(1 for item in syllables if getattr(item.get("status"), "value", item.get("status")) != "VALID")
    n = len(syllables)
    updated = dict(row)
    updated["syllables"] = syllables
    updated["text_norm"] = text_norm
    updated["n_syllables"] = n
    updated["fallback_ratio"] = round(n_bad / n, 4) if n else 0.0
    return updated


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--clips", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--limit", type=int, default=0)
    args = parser.parse_args()
    rows = read_jsonl(Path(args.clips))
    if args.limit:
        rows = rows[: args.limit]
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(syllabify_clip(row), ensure_ascii=False) + "\n")
    print(f"[syllabify] {len(rows)} clip → {out}")


if __name__ == "__main__":
    main()
