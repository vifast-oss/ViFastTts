"""Gộp kết quả ASR thay thế theo id (vd b9 chạy lại bằng chunk 300 s).

Base giữ nguyên thứ tự; row có cùng id được thay bằng row mới; id mới thêm vào
cuối. Dùng để sửa một talk lỗi mà không chạy lại cả batch.

    .venv/bin/python tools/vienminh_merge_asr.py \
      --base artifacts/vienminh_words/official_thay.chunked.words.jsonl \
      --replacement artifacts/vienminh_words/b9.retry.words.jsonl \
      --out artifacts/vienminh_words/official_thay.words.v2.jsonl
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def merge_rows(base: list[dict[str, Any]], replacement: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_id = {str(row["id"]): row for row in replacement}
    seen: set[str] = set()
    merged: list[dict[str, Any]] = []
    for row in base:
        row_id = str(row["id"])
        merged.append(by_id.get(row_id, row))
        seen.add(row_id)
    for row in replacement:
        if str(row["id"]) not in seen:
            merged.append(row)
    return merged


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True)
    parser.add_argument("--replacement", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    merged = merge_rows(read_jsonl(Path(args.base)), read_jsonl(Path(args.replacement)))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(
        "\n".join(json.dumps(row, ensure_ascii=False) for row in merged) + ("\n" if merged else ""),
        encoding="utf-8",
    )
    print(f"[merge-asr] {len(merged)} row → {out}")


if __name__ == "__main__":
    main()
