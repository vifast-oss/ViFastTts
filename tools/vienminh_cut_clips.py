"""Cắt WAV 24 kHz mono cho clip ứng viên Viên Minh.

Đầu vào là JSONL có ``audio_path/start/end/id`` (từ
``tools/vienminh_words_to_clips.py``). Mỗi clip thành
``<out-dir>/<id>.wav``; manifest ghi lại ``audio_path`` mới để đi tiếp bước QC/
syllabify/MFA. Dùng ffmpeg để cắt chính xác theo giây.

    .venv/bin/python tools/vienminh_cut_clips.py \
      --clips data/vienminh/new_sources/official_clips_partial.jsonl \
      --out-dir data/vienminh/new_audio --manifest data/vienminh/new_sources/clips_cut.jsonl
"""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path
from typing import Any


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def cut_command(source: str, start: float, end: float, out_path: Path, sample_rate: int = 24000) -> list[str]:
    """Lệnh ffmpeg cắt [start, end] thành WAV mono 16-bit."""
    return [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-ss",
        f"{start:.3f}",
        "-t",
        f"{end - start:.3f}",
        "-i",
        source,
        "-ac",
        "1",
        "-ar",
        str(sample_rate),
        "-c:a",
        "pcm_s16le",
        str(out_path),
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--clips", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--sample-rate", type=int, default=24000)
    parser.add_argument("--limit", type=int, default=0, help="0 = tất cả")
    args = parser.parse_args()

    rows = read_jsonl(Path(args.clips))
    if args.limit:
        rows = rows[: args.limit]
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = Path(args.manifest)
    manifest.parent.mkdir(parents=True, exist_ok=True)
    done = 0
    with manifest.open("w", encoding="utf-8") as handle:
        for row in rows:
            out_path = out_dir / f"{row['id']}.wav"
            subprocess.run(
                cut_command(
                    str(row["audio_path"]),
                    float(row["start"]),
                    float(row["end"]),
                    out_path,
                    args.sample_rate,
                ),
                check=True,
            )
            updated = dict(row)
            updated["source_audio_path"] = row["audio_path"]
            updated["audio_path"] = str(out_path)
            handle.write(json.dumps(updated, ensure_ascii=False) + "\n")
            done += 1
    print(f"[cut] {done} clip → {manifest}")


if __name__ == "__main__":
    main()
