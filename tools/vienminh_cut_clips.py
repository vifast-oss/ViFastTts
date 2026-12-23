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
from collections import defaultdict
from pathlib import Path
from typing import Any, TextIO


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


def clip_bounds(start: float, end: float, sample_rate: int, total_samples: int) -> tuple[int, int]:
    """Đổi [start, end] giây thành chỉ số mẫu đã kẹp trong audio."""
    first = max(0, round(start * sample_rate))
    last = min(total_samples, round(end * sample_rate))
    return first, last


def cut_fast(
    rows: list[dict[str, Any]],
    out_dir: Path,
    sample_rate: int = 24000,
    manifest_handle: TextIO | None = None,
) -> list[dict[str, Any]]:
    """Giải mã mỗi talk một lần, cắt mảng bằng soundfile (nhanh hơn ffmpeg/clip).

    Nếu có ``manifest_handle`` thì ghi từng row ngay khi cắt xong, để manifest
    không bị mất trắng nếu tiến trình dừng giữa chừng.
    """
    import librosa
    import soundfile as sf

    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        groups[str(row["audio_path"])].append(row)
    updated: dict[str, dict[str, Any]] = {}
    done = 0
    for source, group in groups.items():
        window_start = max(0.0, min(float(row["start"]) for row in group))
        window_end = max(float(row["end"]) for row in group)
        audio, rate = librosa.load(
            source,
            sr=sample_rate,
            mono=True,
            offset=window_start,
            duration=window_end - window_start,
        )
        for row in group:
            first, last = clip_bounds(
                float(row["start"]) - window_start,
                float(row["end"]) - window_start,
                rate,
                len(audio),
            )
            out_path = out_dir / f"{row['id']}.wav"
            sf.write(out_path, audio[first:last], rate, subtype="PCM_16")
            item = dict(row)
            item["source_audio_path"] = source
            item["audio_path"] = str(out_path)
            updated[str(row["id"])] = item
            if manifest_handle is not None:
                manifest_handle.write(json.dumps(item, ensure_ascii=False) + "\n")
            done += 1
            if done % 1000 == 0:
                print(f"[cut-fast] {done}/{len(rows)} clip", flush=True)
        del audio
    return [updated[str(row["id"])] for row in rows]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--clips", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--sample-rate", type=int, default=24000)
    parser.add_argument("--limit", type=int, default=0, help="0 = tất cả")
    parser.add_argument("--mode", choices=("ffmpeg", "fast"), default="ffmpeg")
    args = parser.parse_args()

    rows = read_jsonl(Path(args.clips))
    if args.limit:
        rows = rows[: args.limit]
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = Path(args.manifest)
    manifest.parent.mkdir(parents=True, exist_ok=True)
    if args.mode == "fast":
        with manifest.open("w", encoding="utf-8") as handle:
            cut_rows = cut_fast(rows, out_dir, args.sample_rate, handle)
        print(f"[cut] {len(cut_rows)} clip (fast) → {manifest}")
        return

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
