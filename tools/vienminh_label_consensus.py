#!/usr/bin/env python3
"""So khớp nhãn caption với nhiều ASR và đề xuất sửa theo đồng thuận.

Với mỗi segment, lấy mode (đa số) của các ASR; nếu >= `--min-agree` model
giống nhau và khác caption thì ghi vào review. Mặc định KHÔNG sửa manifest:
cần nghe/duyệt tay vì ASR có thể sai tên Phật pháp/Pali. `--apply` chỉ nên
dùng sau khi đã rà các dòng review.
"""

from __future__ import annotations

import argparse
import collections
import json
import re
import unicodedata
from pathlib import Path
from typing import Any


def normalize(text: str) -> str:
    """Chuẩn hoá thô giống asr_crosscheck: NFC, thường, bỏ dấu câu."""
    text = unicodedata.normalize("NFC", text or "").lower()
    text = re.sub(r"[^\w\s]", " ", text)
    return " ".join(text.split())


def read_last_rows(paths: list[str]) -> dict[str, dict[str, str]]:
    """Đọc JSONL ASR, lấy dòng cuối cho mỗi id (file bị append nhiều lần)."""
    result: dict[str, dict[str, str]] = {}
    for path in paths:
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            result.setdefault(row["id"], {})[path] = row["text"]
    return result


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--asr", action="append", required=True, help="model=file.jsonl (lặp lại)")
    ap.add_argument("--min-agree", type=int, default=2)
    ap.add_argument("--review", required=True)
    ap.add_argument("--apply-manifest", default="", help="ghi manifest đã sửa (tuỳ chọn)")
    ap.add_argument("--apply", action="store_true", help="thực sự thay text bằng mode")
    args = ap.parse_args()
    asr_paths = [item.split("=", 1)[1] for item in args.asr]
    asr_by_id = read_last_rows(asr_paths)
    rows = [json.loads(line) for line in Path(args.manifest).read_text(encoding="utf-8").splitlines()
            if line.strip()]
    review: list[dict[str, Any]] = []
    changed = 0
    for row in rows:
        asr_texts = asr_by_id.get(row["id"], {})
        normalized = [normalize(asr_texts[p]) for p in asr_paths if p in asr_texts]
        normalized = [t for t in normalized if t]
        if not normalized:
            continue
        top, count = collections.Counter(normalized).most_common(1)[0]
        caption = normalize(row.get("text", ""))
        if count >= args.min_agree and top != caption:
            review.append({"id": row["id"], "caption": row.get("text", ""),
                           "consensus": top, "agree": count,
                           "asr": {Path(p).stem: asr_texts.get(p, "") for p in asr_paths}})
            if args.apply:
                row["text"] = top
                row["text_source"] = "asr_consensus"
                changed += 1
    Path(args.review).parent.mkdir(parents=True, exist_ok=True)
    Path(args.review).write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in review) + ("\n" if review else ""),
        encoding="utf-8",
    )
    print(f"[consensus] {len(review)}/{len(rows)} dòng có đề xuất; áp dụng {changed}")
    if args.apply and args.apply_manifest:
        Path(args.apply_manifest).write_text(
            "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
        print(f"[consensus] manifest đã sửa: {args.apply_manifest}")


if __name__ == "__main__":
    main()
