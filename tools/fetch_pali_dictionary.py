"""Tải từ điển Pali – Việt của Thiền viện Phước Sơn về JSONL (local).

Nguồn: https://phuocson.org/tu-dien?sach=duc-hien — Từ điển Pali – Việt
(Tỳ khưu Đức Hiền dịch), 1.839 mục. Chỉ lấy headword + snip để làm glossary
Pali cho hậu kiểm transcript; không phải ground truth, mỗi mục nên mở link
``id`` khi cần đọc đầy đủ.

    .venv/bin/python tools/fetch_pali_dictionary.py \
      --out data/vienminh/pali/phuocson_pali_vi.jsonl
"""

from __future__ import annotations

import argparse
import html
import json
import re
import time
import urllib.request
from pathlib import Path
from typing import Any

BASE = "https://phuocson.org/tu-dien?sach=duc-hien&chu={letter}&trang={page}"
ENTRY_RE = re.compile(
    r'<details class="dict-entry" id="m(\d+)">.*?'
    r'<span class="hw"[^>]*>(.*?)</span>.*?'
    r'<span class="snip">(.*?)</span>',
    re.DOTALL,
)


def clean(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text)
    return " ".join(html.unescape(text).split())


def parse_entries(page: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for match in ENTRY_RE.finditer(page):
        rows.append(
            {
                "id": match.group(1),
                "pali": clean(match.group(2)),
                "vi": clean(match.group(3)),
                "source": "phuocson.org/tu-dien?sach=duc-hien",
            }
        )
    return rows


def fetch(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": "ViFastTts-data-collector/1.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="data/vienminh/pali/phuocson_pali_vi.jsonl")
    parser.add_argument("--sleep", type=float, default=0.3)
    parser.add_argument("--max-pages", type=int, default=30)
    args = parser.parse_args()

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    seen: set[str] = set()
    total = 0
    with out.open("w", encoding="utf-8") as handle:
        for letter in "abcdefghijklmnopqrstuvwxy":
            for page in range(1, args.max_pages + 1):
                url = BASE.format(letter=letter, page=page)
                try:
                    rows = parse_entries(fetch(url))
                except (OSError, ValueError) as exc:  # mạng có thể ngắt giữa chừng
                    print(f"[pali] lỗi {letter} p{page}: {exc}")
                    break
                if not rows:
                    break
                new_rows = [row for row in rows if row["id"] not in seen]
                for row in new_rows:
                    seen.add(row["id"])
                    handle.write(json.dumps(row, ensure_ascii=False) + "\n")
                total += len(new_rows)
                print(f"[pali] {letter} p{page}: +{len(new_rows)} (tổng {total})")
                time.sleep(args.sleep)
    print(f"[pali] xong: {total} mục → {out}")


if __name__ == "__main__":
    main()
