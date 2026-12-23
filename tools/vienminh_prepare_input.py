"""Dựng manifest.jsonl + clips.jsonl cho ``vienminh_prepare.py`` từ clip đã cắt.

``vienminh_prepare.py`` đọc cặp ``manifest.jsonl`` (theo id clip) và
``clips.jsonl`` trong cùng thư mục. Dữ liệu mới sau ASR/cắt WAV chưa có cặp này;
tool join tiêu đề video từ manifest official rồi ghi ra thư mục prepare.

    .venv/bin/python tools/vienminh_prepare_input.py \
      --cut-manifest data/vienminh/new_sources/official_clips_cut.jsonl \
      --official-manifest data/vienminh/new_sources/official_manifest.jsonl \
      --out-dir data/vienminh/new_prepare_input
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def build_rows(
    cut_rows: list[dict[str, Any]],
    official_rows: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    titles = {str(row.get("id")): str(row.get("title", "")) for row in official_rows}
    manifest_rows: list[dict[str, Any]] = []
    clip_rows: list[dict[str, Any]] = []
    for row in cut_rows:
        clip = dict(row)
        clip["video_title"] = titles.get(str(row.get("video")), "")
        clip_rows.append(clip)
        manifest_rows.append(
            {
                "id": row["id"],
                "audio_path": row["audio_path"],
                "text": row.get("text", ""),
                "syllables": row.get("syllables", []),
            }
        )
    return manifest_rows, clip_rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cut-manifest", required=True)
    parser.add_argument("--official-manifest", required=True)
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args()
    manifest_rows, clip_rows = build_rows(
        read_jsonl(Path(args.cut_manifest)),
        read_jsonl(Path(args.official_manifest)),
    )
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for name, rows in (("manifest.jsonl", manifest_rows), ("clips.jsonl", clip_rows)):
        with (out / name).open("w", encoding="utf-8") as handle:
            for row in rows:
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"[prepare-input] {len(clip_rows)} clip → {out}")


if __name__ == "__main__":
    main()
