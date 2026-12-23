"""Chia ASR word-level thành clip ứng viên cho dữ liệu Viên Minh.

Đọc JSONL của ``tools/asr_word_timestamps.py`` (mỗi dòng có ``words``) rồi cắt
theo khoảng lặng/punctuation thành các đoạn ~target giây, tối đa ``max`` giây.
Chỉ tạo *ứng viên* (start/end/text); bước cắt WAV, QC và syllabify vẫn đi qua
pipeline hiện có. Chữ ASR là bản thô, cần hậu kiểm Pali/caption trước khi train.

    .venv/bin/python tools/vienminh_words_to_clips.py \
      --words artifacts/vienminh_words/official_thay.chunked.words.jsonl \
      --out data/vienminh/new_sources/official_clips.jsonl
"""

from __future__ import annotations

import argparse
import itertools
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

STRONG_END = re.compile(r"[.!?…]+$")
CHANT_TOKENS = {
    "nam",
    "namo",
    "mô",
    "mo",
    "tassa",
    "bhagavato",
    "arahato",
    "sammasambuddhassa",
    "sammā",
    "sambuddha",
    "buddha",
    "buddham",
    "dhamma",
    "dhammam",
    "sangha",
    "saṅgha",
    "sangham",
}


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def segment_words(
    words: list[dict[str, Any]],
    target_seconds: float = 8.0,
    max_seconds: float = 15.0,
    min_seconds: float = 2.0,
    pause_seconds: float = 0.35,
) -> list[list[dict[str, Any]]]:
    """Gom từ thành đoạn; cắt ở pause sau target, ở dấu câu, hoặc khi chạm max."""
    segments: list[list[dict[str, Any]]] = []
    current: list[dict[str, Any]] = []
    for word in words:
        if current:
            new_duration = float(word["end"]) - float(current[0]["start"])
            gap = float(word["start"]) - float(current[-1]["end"])
            duration = float(current[-1]["end"]) - float(current[0]["start"])
            ends_sentence = bool(STRONG_END.search(str(current[-1]["text"]).strip()))
            if (
                new_duration > max_seconds
                or (duration >= target_seconds and gap >= pause_seconds)
                or (ends_sentence and duration >= min_seconds)
            ):
                segments.append(current)
                current = []
        current.append(word)
    if current:
        segments.append(current)
    return segments


def build_rows(records: list[dict[str, Any]], target_seconds: float, max_seconds: float) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for record in records:
        video_id = record.get("id") or Path(str(record["audio_path"])).stem
        words = record.get("words") or []
        segments = segment_words(words, target_seconds=target_seconds, max_seconds=max_seconds)
        for index, segment in enumerate(segments, 1):
            text = " ".join(str(word.get("text", "")).strip() for word in segment).strip()
            if not text:
                continue
            start = float(segment[0]["start"])
            end = float(segment[-1]["end"])
            rows.append(
                {
                    "id": f"{video_id}_{index:04d}",
                    "video": video_id,
                    "audio_path": record["audio_path"],
                    "start": round(start, 3),
                    "end": round(end, 3),
                    "duration": round(end - start, 3),
                    "text": text,
                    "word_count": len(segment),
                }
            )
    return rows


def is_chant_like(text: str) -> bool:
    """Đánh dấu đoạn chant/Pali bị ASR lặp hoặc lai tạp; không dùng làm text train."""
    tokens = [token.strip(".,!?;:…").lower() for token in text.split()]
    tokens = [token for token in tokens if token]
    if len(tokens) < 3:
        return False
    if any(token in CHANT_TOKENS for token in tokens):
        return True
    most_common = Counter(tokens).most_common(1)[0][1]
    if most_common / len(tokens) >= 0.5:
        return True
    bigrams = Counter(itertools.pairwise(tokens))
    return bool(bigrams) and bigrams.most_common(1)[0][1] >= 4


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--words", required=True, help="JSONL word-level từ asr_word_timestamps.py")
    parser.add_argument("--out", required=True)
    parser.add_argument("--target-seconds", type=float, default=8.0)
    parser.add_argument("--max-seconds", type=float, default=15.0)
    parser.add_argument("--drop-chant", action="store_true", help="bỏ đoạn giống chant/Pali lặp")
    args = parser.parse_args()
    rows = build_rows(read_jsonl(Path(args.words)), args.target_seconds, args.max_seconds)
    dropped = 0
    if args.drop_chant:
        kept = [row for row in rows if not is_chant_like(row["text"])]
        dropped = len(rows) - len(kept)
        rows = kept
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"[clips] {len(rows)} đoạn ứng viên (bỏ chant: {dropped}) → {out}")


if __name__ == "__main__":
    main()
