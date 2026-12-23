"""Tạo manifest cho các video official mới tải về (local).

Đọc ``*.info.json`` + audio (opus/wav/webm/m4a) trong một thư mục và phân loại
sơ bộ: ``thay`` / ``multi`` (Trà Đàm, Giới Đức) / ``narrator`` (sách nói) /
``documentary`` (tài liệu) / ``ceremony`` / ``unknown``. Phân loại này chỉ để
chọn lô xử lý trước; diarization/nghe tay vẫn là trọng tài.

    .venv/bin/python tools/vienminh_official_manifest.py \
      --raw-dir data/vienminh/raw_official \
      --out data/vienminh/new_sources/official_manifest.jsonl
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

AUDIO_EXTS = (".opus", ".wav", ".m4a", ".webm")


def classify(title: str) -> tuple[str, str]:
    """Trả (category, speaker_guess) từ tiêu đề; chưa phải kết luận cuối."""
    low = title.lower()
    if "trà đàm" in low or "giới đức" in low or "vấn đạo" in low:
        return "tra_dam", "multi"
    if "sách nói" in low:
        return "sach_noi", "narrator"
    if "tài liệu" in low or "thắp lửa" in low or "hộ tông" in low:
        return "tai_lieu", "documentary"
    if "khóa giảng" in low:
        return "khoa_giang", "thay"
    if "xggd" in low:
        return "xggd", "thay"
    if "pháp thoại" in low:
        return "phap_thoai", "thay"
    if "vesak" in low or "thuyết pháp" in low:
        return "vesak", "thay"
    if "hỏi đáp" in low or "vấn đáp" in low:
        return "hoi_dap", "thay"
    if "thiền" in low and ("viên minh" in low or "thầy" in low):
        return "thien", "thay"
    if "viên minh" in low or "thầy" in low:
        return "khac", "thay"
    if "lễ" in low or "kathina" in low or "dâng y" in low:
        return "le", "ceremony"
    return "khac", "unknown"


def find_audio(raw_dir: Path, video_id: str) -> Path | None:
    for ext in AUDIO_EXTS:
        candidate = raw_dir / f"{video_id}{ext}"
        if candidate.exists():
            return candidate
    return None


def build_rows(raw_dir: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for info_path in sorted(raw_dir.glob("*.info.json")):
        info = json.loads(info_path.read_text(encoding="utf-8"))
        video_id = info.get("id")
        if not video_id:
            continue
        audio = find_audio(raw_dir, video_id)
        if audio is None:
            continue
        title = info.get("title") or ""
        category, speaker = classify(title)
        rows.append(
            {
                "id": video_id,
                "audio_path": str(audio),
                "title": title,
                "duration": info.get("duration"),
                "upload_date": info.get("upload_date"),
                "category": category,
                "speaker_guess": speaker,
                "subtitle_path": str(raw_dir / f"{video_id}.vi.srt"),
                "source_url": info.get("webpage_url"),
            }
        )
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir", default="data/vienminh/raw_official")
    parser.add_argument("--out", default="data/vienminh/new_sources/official_manifest.jsonl")
    args = parser.parse_args()
    rows = build_rows(Path(args.raw_dir))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"[manifest] {len(rows)} dòng → {out}")
    for row in rows:
        print(
            f"  {row['id']} {row['duration']}s {row['category']:10s} "
            f"{row['speaker_guess']:11s} {row['title'][:70]}"
        )


if __name__ == "__main__":
    main()
