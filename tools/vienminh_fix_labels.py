#!/usr/bin/env python3
"""Sửa nhãn ranh giới segment Viên Minh theo timing Cohere + kiểm ASR + MFA.

Vấn đề: MFA cha đôi khi đặt từ lệch qua ranh giới segment, nên nhãn segment thiếu từ
ở cuối / dư từ ở đầu. Công cụ này gán lại từ của cha vào segment theo trung điểm thời
gian Cohere (có kiểm ASR hai model), rồi dựng lại `durations/gaps/seg_durations` bằng
MFA trên audio từng segment.

Quy trình (không tự sửa manifest gốc):

    python tools/vienminh_fix_labels.py prepare --out-dir artifacts/label_fix/fix
    # chạy ASR trên <out>/asr_input.jsonl bằng tools/asr_crosscheck.py (Cohere, Eliana)
    python tools/vienminh_fix_labels.py accept --out-dir ... \
        --asr artifacts/label_fix/all_new_cohere.jsonl \
        --asr artifacts/label_fix/all_new_eliana.jsonl
    python tools/vienminh_fix_labels.py mfa-corpus --out-dir ...
    PATH=/Users/mps/mfa_env/bin:$PATH mfa align --clean --num_jobs 8 \
        <out>/mfa/corpus data/vienminh/new_prepare_input_19/mfa_dict.dict \
        vietnamese_mfa <out>/mfa/aligned
    python tools/vienminh_fix_labels.py assemble --out-dir ... \
        --mfa-dir ... --seg-manifest ... --out-manifest ...
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
import unicodedata
import wave
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
for extra in (ROOT, ROOT / "tools"):
    if str(extra) not in sys.path:
        sys.path.insert(0, str(extra))

SR = 24000
HOP = 256
MAX_GAP_SECONDS = 0.5
MIN_FRAMES = 23  # ngưỡng lọc độ dài segment hiện hành (filt)
PUNCT_RE = re.compile(r"[^\w\s]", re.UNICODE)


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    """Đọc JSONL bỏ dòng trống."""
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    """Ghi JSONL giữ tiếng Việt, tạo thư mục cha."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def tokenize(text: str) -> list[str]:
    """Token so ASR: bỏ dấu thanh để ASR nghe lệch thanh không bị tính là sai từ."""
    text = (text or "").lower().replace("đ", "d")
    text = "".join(
        char for char in unicodedata.normalize("NFD", text) if unicodedata.category(char) != "Mn"
    )
    return re.sub(r"[^a-z0-9]+", " ", text).split()


def edit_distance(ref: list[str], hyp: list[str]) -> int:
    """Levenshtein token-level."""
    previous = list(range(len(hyp) + 1))
    for i, item in enumerate(ref, start=1):
        current = [i] + [0] * len(hyp)
        for j, other in enumerate(hyp, start=1):
            current[j] = min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + (item != other))
        previous = current
    return previous[-1]


def normalize_lab(text: str) -> str:
    """Chuẩn hoá text cho .lab MFA: NFC, chữ thường, bỏ dấu câu, giữ dấu tiếng Việt."""
    text = unicodedata.normalize("NFC", text or "").lower()
    return " ".join(PUNCT_RE.sub(" ", text).split())


def load_words(paths: list[Path]) -> dict[str, list[tuple[str, float, float]]]:
    """Nạp word timing theo video; file có nhiều từ hơn được ưu tiên (bản retry tAQ)."""
    words: dict[str, list[tuple[str, float, float]]] = {}
    sizes: dict[str, int] = {}
    for path in paths:
        for row in read_jsonl(path):
            items = [
                (str(word.get("text") or ""), float(word["start"]), float(word["end"]))
                for word in row.get("words") or []
            ]
            video = str(row["id"])
            if len(items) >= sizes.get(video, -1):
                words[video] = items
                sizes[video] = len(items)
    return words


def compute_parent_changes(
    parent: dict[str, Any],
    segments: list[dict[str, Any]],
    video_words: list[tuple[str, float, float]],
    word_offset: int,
    parent_start: float,
    offsets: dict[str, int | None],
    parent_frames: int,
    *,
    max_gap: float = MAX_GAP_SECONDS,
) -> tuple[list[dict[str, Any]], str]:
    """Gán từ cha vào segment theo trung điểm; trả (các row đổi, trạng thái parent)."""
    old: list[tuple[int, int, list[int]] | None] = []
    for segment in segments:
        offset = offsets.get(str(segment["id"]))
        if offset is None:
            old.append(None)
        else:
            start, end = segment["frame_range"]
            old.append((int(start), int(end), list(range(offset, offset + len(segment["syllables"])))))
    if any(item is None for item in old):
        return [], "unmapped_seg"
    typed_old = [item for item in old if item is not None]

    start_abs = parent_start
    intervals = [
        (
            start_abs + frames[0] * HOP / SR,
            start_abs + frames[1] * HOP / SR,
        )
        for frames in typed_old
    ]
    parent_syllables = parent["syllables"]
    n_parent = len(parent_syllables)
    if word_offset + n_parent > len(video_words):
        return [], "bad_index"

    assigned: list[list[int]] = [[] for _ in segments]
    for index in range(n_parent):
        word = video_words[word_offset + index]
        midpoint = (word[1] + word[2]) / 2
        target = None
        for seg_idx, (low, high) in enumerate(intervals):
            if low <= midpoint < high:
                target = seg_idx
                break
        if target is None:
            distances = [min(abs(midpoint - low), abs(midpoint - high)) for low, high in intervals]
            nearest = min(distances)
            if nearest <= max_gap:
                target = distances.index(nearest)
        if target is not None:
            assigned[target].append(index)

    old_slices = [frames[2] for frames in typed_old]
    ranges: list[tuple[int, int] | None] = []
    labels = assigned
    changed: list[bool] = []
    for seg_idx, (_segment, frames) in enumerate(zip(segments, typed_old)):
        old_start, old_end, old_slice = frames
        new_slice = assigned[seg_idx]
        is_changed = new_slice != old_slice
        changed.append(is_changed)
        if not is_changed:
            ranges.append((old_start, old_end))
            continue
        if not new_slice:
            ranges.append(None)
            continue
        first = video_words[word_offset + new_slice[0]]
        last = video_words[word_offset + new_slice[-1]]
        need_start = math.floor((first[1] - start_abs) * SR / HOP) - 3
        need_end = math.ceil((last[2] - start_abs) * SR / HOP) + 4
        if new_slice[0] == old_slice[0]:
            new_start = old_start if old_start <= need_start else min(old_start, need_start)
        else:
            new_start = need_start
        if new_slice[-1] == old_slice[-1]:
            new_end = old_end if old_end >= need_end else max(old_end, need_end)
        else:
            new_end = need_end
        ranges.append((max(0, new_start), min(parent_frames, new_end)))

    # Kéo giãn/co lại các mép chồng nhau nếu có; không đụng segment không đổi.
    for seg_idx in range(len(segments) - 1):
        left = ranges[seg_idx]
        right = ranges[seg_idx + 1]
        if left is None or right is None:
            continue
        if left[1] <= right[0]:
            continue
        if not changed[seg_idx] and not changed[seg_idx + 1]:
            return [], "unresolved"
        if not labels[seg_idx] or not labels[seg_idx + 1]:
            return [], "unresolved"
        left_end = math.ceil((video_words[word_offset + labels[seg_idx][-1]][2] - start_abs) * SR / HOP)
        right_start = math.floor((video_words[word_offset + labels[seg_idx + 1][0]][1] - start_abs) * SR / HOP)
        if not changed[seg_idx] and changed[seg_idx + 1]:
            if left[1] <= right_start - 1:
                ranges[seg_idx + 1] = (left[1], right[1])
            else:
                return [], "unresolved"
        elif changed[seg_idx] and not changed[seg_idx + 1]:
            if left_end + 1 <= right[0]:
                ranges[seg_idx] = (left[0], right[0])
            else:
                return [], "unresolved"
        else:
            if left_end + 1 <= right_start:
                boundary = (left_end + right_start) // 2
                ranges[seg_idx] = (left[0], boundary)
                ranges[seg_idx + 1] = (boundary, right[1])
            else:
                return [], "unresolved"

    if not any(changed):
        return [], "nochange"
    rows: list[dict[str, Any]] = []
    for seg_idx, segment in enumerate(segments):
        if not changed[seg_idx]:
            continue
        new_slice = labels[seg_idx]
        frames = ranges[seg_idx]
        if frames is None:
            rows.append(
                {
                    "id": segment["id"],
                    "parent": parent["id"],
                    "old_text": segment["text"],
                    "text": "",
                    "text_norm": "",
                    "old_slice": old_slices[seg_idx],
                    "new_slice": [],
                    "old_range": list(typed_old[seg_idx][:2]),
                    "new_range": None,
                    "old_frame_len": typed_old[seg_idx][1] - typed_old[seg_idx][0],
                    "new_frame_len": 0,
                    "audio_path": None,
                    "duration": 0.0,
                    "n_new_syllables": 0,
                }
            )
            continue
        new_start, new_end = frames
        first_frame = math.floor((video_words[word_offset + new_slice[0]][1] - start_abs) * SR / HOP)
        last_frame = math.ceil((video_words[word_offset + new_slice[-1]][2] - start_abs) * SR / HOP)
        if new_start < 0 or new_end > parent_frames or new_end <= new_start:
            reject = "bad_range"
        elif new_start > first_frame or new_end < last_frame:
            reject = "range_not_cover_words"
        else:
            reject = None
        new_text = " ".join(str(parent_syllables[index]["raw"]) for index in new_slice)
        rows.append(
            {
                "id": segment["id"],
                "parent": parent["id"],
                "old_text": segment["text"],
                "text": new_text,
                "text_norm": new_text,
                "old_slice": old_slices[seg_idx],
                "new_slice": new_slice,
                "old_range": list(typed_old[seg_idx][:2]),
                "new_range": [new_start, new_end],
                "old_frame_len": typed_old[seg_idx][1] - typed_old[seg_idx][0],
                "new_frame_len": new_end - new_start,
                "audio_path": None,
                "duration": round((new_end - new_start) * HOP / SR, 3),
                "n_new_syllables": len(new_slice),
                "reject": reject,
            }
        )
    return rows, "changed"


def prepare(args: argparse.Namespace) -> None:
    """Sinh ứng viên đổi nhãn + đoạn WAV mới cho ASR/MFA."""
    import soundfile as sf

    parents = {str(row["id"]): row for row in read_jsonl(args.parent_manifest)}
    segments = read_jsonl(args.seg_manifest)
    by_parent: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for segment in segments:
        by_parent[str(segment["parent"])].append(segment)
    for items in by_parent.values():
        items.sort(key=lambda row: str(row["id"]))
    words = load_words(args.words)
    offsets = json.loads(args.offsets.read_text(encoding="utf-8"))
    word_index = json.loads(args.word_index.read_text(encoding="utf-8"))
    starts = {
        str(row["id"]): float(row["start"])
        for row in read_jsonl(args.clip_manifest)
        if row.get("start") is not None
    }
    drop = set(json.loads(args.drop_parents.read_text(encoding="utf-8"))) if args.drop_parents else set()

    out_dir: Path = args.out_dir
    wav_dir = out_dir / "wav"
    wav_dir.mkdir(parents=True, exist_ok=True)
    states: dict[str, str] = {}
    rows: list[dict[str, Any]] = []
    skipped: Counter[str] = Counter()
    audio_frames: dict[str, int] = {}
    for parent_id, parent_segments in sorted(by_parent.items()):
        if parent_id in drop:
            states[parent_id] = "drop"
            skipped["drop"] += 1
            continue
        if parent_id not in parents or parent_id not in word_index or parent_id not in starts:
            states[parent_id] = "unmatched"
            skipped["unmatched"] += 1
            continue
        video, offset = word_index[parent_id]
        if video not in words:
            states[parent_id] = "unmatched"
            skipped["unmatched"] += 1
            continue
        parent = parents[parent_id]
        audio_path = str(parent["audio_path"])
        if audio_path not in audio_frames:
            with sf.SoundFile(audio_path) as handle:
                if handle.samplerate != SR:
                    raise ValueError(f"audio không phải 24 kHz: {audio_path} ({handle.samplerate})")
                audio_frames[audio_path] = round(handle.frames * SR / handle.samplerate)
        rows_parent, state = compute_parent_changes(
            parent,
            parent_segments,
            words[video],
            int(offset),
            starts[parent_id],
            offsets,
            audio_frames[audio_path],
        )
        states[parent_id] = state
        if state != "changed":
            skipped[state] += 1
            continue
        if any(row.get("reject") for row in rows_parent):
            states[parent_id] = "unresolved"
            skipped["unresolved"] += 1
            continue
        for row in rows_parent:
            if row["new_slice"]:
                new_start, new_end = row["new_range"]
                with sf.SoundFile(audio_path) as handle:
                    handle.seek(new_start * HOP)
                    wav = handle.read(frames=(new_end - new_start) * HOP, dtype="float32", always_2d=False)
                wav_path = wav_dir / f"{row['id']}.wav"
                sf.write(wav_path, wav, SR, subtype="PCM_16")
                row["audio_path"] = str(wav_path)
            rows.append(row)

    write_jsonl(out_dir / "changed.jsonl", rows)
    write_jsonl(
        out_dir / "asr_input.jsonl",
        [
            {
                "id": row["id"],
                "parent": row["parent"],
                "audio_path": row["audio_path"],
                "text": row["text"],
                "text_norm": row["text_norm"],
                "duration": row["duration"],
            }
            for row in rows
            if row.get("audio_path")
        ],
    )
    state = {
        "states": states,
        "skipped": dict(skipped),
        "parents": len(by_parent),
        "changed_parents": sum(1 for value in states.values() if value == "changed"),
        "rows": len(rows),
        "empty_rows": sum(1 for row in rows if not row["new_slice"]),
        "short_rows": sum(
            1 for row in rows if row["new_slice"] and row["new_frame_len"] < MIN_FRAMES
        ),
    }
    (out_dir / "prepare_state.json").write_text(
        json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    print(json.dumps({key: value for key, value in state.items() if key != "states"}, ensure_ascii=False))


def decide_parent(
    rows: list[dict[str, Any]],
    asr: dict[str, dict[str, str]],
    *,
    policy: str = "both",
    primary: str | None = None,
) -> tuple[bool, str]:
    """Duyệt parent: không xấu hơn trên mọi model, có ít nhất 1 cải thiện.

    policy="hybrid": chấp nhận nếu model chính (Cohere) cải thiện STRICT trên mọi
    segment đổi nhãn; nếu không, cần consensus cả model chính + Eliana không xấu hơn.
    """
    if any(not row["new_slice"] for row in rows):
        return False, "empty_segment"
    if any(
        (row.get("new_frame_len") if row.get("new_frame_len") is not None else
         (row["new_range"][1] - row["new_range"][0] if row.get("new_range") else 0)) < MIN_FRAMES
        for row in rows
    ):
        return False, "short_segment"
    if policy == "hybrid" and primary in asr and primary_strong(rows, asr[primary]):
        return True, "strong"
    if policy == "hybrid" and len(asr) < 2:
        return False, "no_asr"
    improved = False
    missing_model = False
    for row in rows:
        old_tokens = tokenize(row["old_text"])
        new_tokens = tokenize(row["text"])
        if old_tokens == new_tokens:
            continue
        model_scores: list[tuple[int, int]] = []
        for texts in asr.values():
            text = str(texts.get(row["id"]) or "").strip()
            if not text:
                if policy == "hybrid":
                    missing_model = True
                continue
            hypothesis = tokenize(text)
            old_cost = edit_distance(old_tokens, hypothesis)
            new_cost = edit_distance(new_tokens, hypothesis)
            if new_cost > old_cost:
                return False, "worse"
            model_scores.append((old_cost, new_cost))
        if not model_scores:
            return False, "no_asr"
        if any(new_cost < old_cost for old_cost, new_cost in model_scores):
            improved = True
    if missing_model:
        return False, "no_asr"
    return (improved, "accepted" if improved else "no_gain")

def primary_strong(rows: list[dict[str, Any]], primary: dict[str, str]) -> bool | None:
    """Cohere có cải thiện strict mọi segment đổi nhãn không (None nếu thiếu ASR)."""
    has_diff = False
    for row in rows:
        old_tokens = tokenize(row["old_text"])
        new_tokens = tokenize(row["text"])
        if old_tokens == new_tokens:
            continue
        has_diff = True
        text = str(primary.get(row["id"]) or "").strip()
        if not text:
            return None
        hypothesis = tokenize(text)
        if edit_distance(new_tokens, hypothesis) >= edit_distance(old_tokens, hypothesis):
            return False
    return bool(has_diff)


def accept(args: argparse.Namespace) -> None:
    """Chấm ASR các ứng viên; ghi danh sách parent đạt/không đạt."""
    rows = read_jsonl(args.out_dir / "changed.jsonl")
    asr: dict[str, dict[str, str]] = {}
    for path in args.asr:
        result = {str(row["id"]): str(row.get("text") or "") for row in read_jsonl(path)}
        asr[path.stem] = result
    primary = args.primary_model or next(iter(asr), None)
    by_parent: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        by_parent[str(row["parent"])].append(row)
    accepted: list[str] = []
    decisions: dict[str, str] = {}
    for parent_id, items in by_parent.items():
        ok, reason = decide_parent(items, asr, policy=args.policy, primary=primary)
        decisions[parent_id] = reason
        if ok:
            accepted.append(parent_id)
    report = {
        "parents": len(by_parent),
        "accepted": len(accepted),
        "reasons": dict(Counter(decisions.values())),
        "rows": len(rows),
        "models": {name: len(texts) for name, texts in asr.items()},
        "policy": args.policy,
        "primary": primary,
    }
    (args.out_dir / "accepted.json").write_text(
        json.dumps(sorted(accepted), ensure_ascii=False, indent=1), encoding="utf-8"
    )
    (args.out_dir / "accept_decisions.json").write_text(
        json.dumps(decisions, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    (args.out_dir / "accept_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False))


def asr_needed_hybrid(args: argparse.Namespace) -> None:
    """Lọc các segment cần Eliana: parent Cohere không xấu, không đạt strict."""
    rows = read_jsonl(args.out_dir / "changed.jsonl")
    primary_rows = {str(row["id"]): str(row.get("text") or "") for row in read_jsonl(args.primary_asr)}
    existing = {str(row["id"]) for row in read_jsonl(args.existing_asr)} if args.existing_asr else set()
    by_parent: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        by_parent[str(row["parent"])].append(row)
    needed: list[dict[str, Any]] = []
    reason: Counter[str] = Counter()
    for parent_rows in by_parent.values():
        if any(not row["new_slice"] or row["new_frame_len"] < MIN_FRAMES for row in parent_rows):
            reason["invalid"] += 1
            continue
        scores: list[tuple[int, int, bool]] = []
        missing = False
        for row in parent_rows:
            text = str(primary_rows.get(row["id"]) or "")
            if not text.strip():
                missing = True
                break
            hypothesis = tokenize(text)
            old_cost = edit_distance(tokenize(row["old_text"]), hypothesis)
            new_cost = edit_distance(tokenize(row["text"]), hypothesis)
            scores.append((old_cost, new_cost, tokenize(row["old_text"]) != tokenize(row["text"])))
        if missing:
            reason["no_primary"] += 1
            continue
        if any(new_cost > old_cost for old_cost, new_cost, _ in scores):
            reason["primary_worse"] += 1
            continue
        changed = [item for item in scores if item[2]]
        if changed and all(new_cost < old_cost for old_cost, new_cost, _ in changed):
            reason["strong"] += 1
            continue
        for row in parent_rows:
            if row["id"] in existing:
                continue
            needed.append(
                {
                    "id": row["id"],
                    "parent": row["parent"],
                    "audio_path": row["audio_path"],
                    "text": row["text"],
                    "text_norm": row["text_norm"],
                    "duration": row["duration"],
                }
            )
        reason["needs_eliana"] += 1
    write_jsonl(args.out, needed)
    report = {"rows": len(needed), "parents": len({row["parent"] for row in needed}), "reasons": dict(reason)}
    (args.out.parent / (args.out.stem + "_report.json")).write_text(
        json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False))


def mfa_corpus(args: argparse.Namespace) -> None:
    """Tạo corpus MFA (symlink WAV + .lab) cho các segment của parent đã duyệt."""
    rows = read_jsonl(args.out_dir / "changed.jsonl")
    accepted = set(json.loads((args.out_dir / "accepted.json").read_text(encoding="utf-8")))
    corpus = args.out_dir / "mfa" / "corpus"
    if corpus.exists():
        for old in corpus.iterdir():
            old.unlink()
    corpus.mkdir(parents=True, exist_ok=True)
    count = 0
    for row in rows:
        if row["parent"] not in accepted or not row["new_slice"]:
            continue
        source = Path(row["audio_path"]).resolve()
        if not source.exists():
            raise FileNotFoundError(source)
        (corpus / f"{row['id']}.wav").symlink_to(source)
        (corpus / f"{row['id']}.lab").write_text(normalize_lab(row["text"]) + "\n", encoding="utf-8")
        count += 1
    print(f"[mfa-corpus] {count} segment → {corpus}")


def build_row_from_textgrid(
    segment_id: str,
    parent_id: str,
    audio_path: str,
    syllables: list[dict[str, Any]],
    frame_range: tuple[int, int],
    textgrid_path: Path,
) -> dict[str, Any]:
    """Dựng row segment mới từ TextGrid MFA cô lập (frames_total = len(wav)//hop).

    Cắt luôn khoảng lặng đầu (MFA thường để vài frame trước âm tiết đầu) để row
    segment giữ quy ước `lead_frames == 0` và `frame_range[0]` trỏ đúng âm tiết
    đầu. Nếu giữ lead > 0, `segment_targets` tính cửa sổ từ frame 0 còn feature
    lại cắt từ `frame_range[0]` (gồm cả lead) → lệch toàn bộ nhãn thời gian.
    """
    from add_seg_durations import _abstract_of, phones_within, process_row
    from mfa_to_durations import compute_durations, parse_long_textgrid

    tiers = parse_long_textgrid(textgrid_path)
    raw_words = [
        (float(a), float(b), label)
        for a, b, label in tiers.get("words", [])
        if str(label).strip()
    ]
    raw_phones = [
        (float(a), float(b), label)
        for a, b, label in tiers.get("phones", [])
        if str(label).strip().lower() not in {"", "sil", "sp", "spn", "silence", "<eps>"}
    ]
    if len(raw_words) != len(syllables):
        raise ValueError(f"{segment_id}: MFA {len(raw_words)} từ ≠ {len(syllables)} âm tiết")
    boundaries = [item["boundaries"] for item in syllables]
    frames_total = int(frame_range[1] - frame_range[0])
    durations = compute_durations(
        raw_words,
        frames_total=frames_total,
        sample_rate=SR,
        hop_length=HOP,
        syllable_boundaries=boundaries,
    )
    if durations.get("dropped"):
        raise ValueError(f"{segment_id}: {durations['dropped']}")
    lead = int(durations["lead_frames"])
    trimmed_range = [int(frame_range[0]), int(frame_range[1])]
    if lead > 0:
        # Bỏ lead khỏi đầu crop, đưa frame_range[0] và TextGrid về cùng gốc.
        lead_seconds = lead * HOP / SR
        raw_words = [
            (max(0.0, low - lead_seconds), max(0.0, high - lead_seconds), label)
            for low, high, label in raw_words
        ]
        raw_phones = [
            (max(0.0, low - lead_seconds), max(0.0, high - lead_seconds), label)
            for low, high, label in raw_phones
        ]
        frames_total -= lead
        trimmed_range[0] += lead
        durations = compute_durations(
            raw_words,
            frames_total=frames_total,
            sample_rate=SR,
            hop_length=HOP,
            syllable_boundaries=boundaries,
        )
        if durations.get("dropped"):
            raise ValueError(f"{segment_id}: {durations['dropped']} sau khi bỏ lead")
        if int(durations["lead_frames"]) != 0:
            raise ValueError(f"{segment_id}: lead còn {durations['lead_frames']} sau khi cắt")
    text = " ".join(str(item["raw"]) for item in syllables)
    row: dict[str, Any] = {
        "id": segment_id,
        "audio_path": audio_path,
        "parent": parent_id,
        "frame_range": trimmed_range,
        "syllables": syllables,
        "durations": durations["durations"],
        "gaps": durations["gaps"],
        "lead_frames": 0,
        "text": text,
    }
    offset_seconds = trimmed_range[0] * HOP / SR
    shifted_words = [(a + offset_seconds, b + offset_seconds, label) for a, b, label in raw_words]
    shifted_phones = [(a + offset_seconds, b + offset_seconds, label) for a, b, label in raw_phones]
    entries = [
        (_abstract_of(label), phones_within(shifted_phones, low, high))
        for low, high, label in shifted_words
    ]
    new_row, stats = process_row(row, row, entries)
    if stats.get("invariant_fail"):
        raise ValueError(f"{segment_id}: seg_durations lệch bất biến")
    new_row["pauses"] = durations.get("pauses", [])
    return new_row


def corrected_text_and_syllables(
    row: dict[str, Any], old_phrase: str, new_phrase: str
) -> tuple[str, list[dict[str, Any]]]:
    """Sửa một cụm từ đã duyệt tay; dựng lại syllables để MFA/train dùng đúng nhãn."""
    from dataclasses import asdict

    from vifasttts.frontend.pipeline import parse_text

    old_text = str(row["text"])
    if old_phrase not in old_text:
        raise ValueError(f"{row['id']}: không thấy '{old_phrase}' trong text")
    new_text = old_text.replace(old_phrase, new_phrase)
    syllables = [asdict(item) for item in parse_text(new_text)]
    if len(syllables) != len(row["syllables"]):
        raise ValueError(
            f"{row['id']}: sửa text làm đổi số âm tiết {len(row['syllables'])} → {len(syllables)}"
        )
    return new_text, syllables


def content_corpus(args: argparse.Namespace) -> None:
    """Tạo WAV/.lab MFA cho các segment sửa nội dung đã duyệt tay."""
    import soundfile as sf

    fixes = read_jsonl(args.fixes)
    rows = {str(row["id"]): row for row in read_jsonl(args.manifest)}
    parents = {str(row["id"]): row for row in read_jsonl(args.parent_manifest)}
    out_dir: Path = args.out_dir
    wav_dir = out_dir / "corpus"
    wav_dir.mkdir(parents=True, exist_ok=True)
    plan: list[dict[str, Any]] = []
    fixes_by_id: dict[str, list[dict[str, Any]]] = {}
    for fix in fixes:
        fixes_by_id.setdefault(str(fix["id"]), []).append(fix)
    for segment_id, segment_fixes in fixes_by_id.items():
        row = rows[segment_id]
        new_text = str(row["text"])
        syllables = list(row["syllables"])
        # Một row có thể có nhiều thay thế (vd vừa "bạn ngã" vừa "ảo tượng").
        for fix in segment_fixes:
            trial = {**row, "text": new_text, "syllables": syllables}
            new_text, syllables = corrected_text_and_syllables(
                trial, str(fix["old"]), str(fix["new"])
            )
        frames = [int(row["frame_range"][0]), int(row["frame_range"][1])]
        parent = parents[str(row["parent"])]
        audio_path = str(parent["audio_path"])
        with sf.SoundFile(audio_path) as handle:
            handle.seek(frames[0] * HOP)
            wav = handle.read(frames=(frames[1] - frames[0]) * HOP, dtype="float32", always_2d=False)
        out_wav = wav_dir / f"{segment_id}.wav"
        sf.write(out_wav, wav, SR, subtype="PCM_16")
        (wav_dir / f"{segment_id}.lab").write_text(normalize_lab(new_text) + "\n", encoding="utf-8")
        plan.append(
            {
                "id": segment_id,
                "parent": row["parent"],
                "new_text": new_text,
                "syllables": syllables,
                "frame_range": frames,
            }
        )
    (out_dir / "content_plan.json").write_text(
        json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    print(f"[content-corpus] {len(plan)} segment → {wav_dir}")


def content_apply(args: argparse.Namespace) -> None:
    """Áp TextGrid MFA đã căn cho các segment sửa nội dung vào manifest gốc và nr95."""
    plan = {str(item["id"]): item for item in json.loads((args.out_dir / "content_plan.json").read_text(encoding="utf-8"))}
    raw_rows = read_jsonl(args.manifest)
    nr_rows = read_jsonl(args.nr95_manifest)
    raw_by_id = {str(row["id"]): row for row in raw_rows}
    nr_by_id = {str(row["id"]): row for row in nr_rows}
    replacements_raw: dict[str, dict[str, Any]] = {}
    replacements_nr: dict[str, dict[str, Any]] = {}
    for segment_id, item in plan.items():
        raw_row = raw_by_id[segment_id]
        nr_row = nr_by_id[segment_id]
        textgrid = args.mfa_dir / f"{segment_id}.TextGrid"
        frames = (int(item["frame_range"][0]), int(item["frame_range"][1]))
        replacements_raw[segment_id] = build_row_from_textgrid(
            segment_id,
            str(raw_row["parent"]),
            str(raw_row["audio_path"]),
            item["syllables"],
            frames,
            textgrid,
        )
        replacements_nr[segment_id] = build_row_from_textgrid(
            segment_id,
            str(nr_row["parent"]),
            str(nr_row["audio_path"]),
            item["syllables"],
            frames,
            textgrid,
        )
    raw_out = [replacements_raw.get(str(row["id"]), row) for row in raw_rows]
    nr_out = [replacements_nr.get(str(row["id"]), row) for row in nr_rows]
    validation = {"raw": validate_rows(raw_out), "nr95": validate_rows(nr_out)}
    if validation["raw"]["bad"] or validation["nr95"]["bad"]:
        raise SystemExit(f"Bất biến lỗi sau content fix: {validation}")
    write_jsonl(Path(args.manifest), raw_out)
    write_jsonl(Path(args.nr95_manifest), nr_out)
    report = {
        "fixed": sorted(plan),
        "raw_rows": len(raw_out),
        "nr95_rows": len(nr_out),
        "validation": {"raw_bad": validation["raw"]["bad"], "nr95_bad": validation["nr95"]["bad"]},
    }
    if args.report:
        Path(args.report).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))


def validate_rows(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Kiểm bất biến duration/seg_durations/số âm tiết trên manifest."""
    bad: list[str] = []
    for row in rows:
        count = len(row["syllables"])
        if not (len(row["durations"]) == len(row["gaps"]) == count == len(row["seg_durations"])):
            bad.append(f"{row['id']}: độ dài mảng")
            continue
        total = int(row["lead_frames"]) + sum(row["durations"]) + sum(row["gaps"])
        frames = int(row["frame_range"][1]) - int(row["frame_range"][0])
        if total != frames:
            bad.append(f"{row['id']}: total {total} != frame_range {frames}")
        if int(row.get("lead_frames") or 0) != 0:
            bad.append(f"{row['id']}: segment lead_frames={row['lead_frames']} (phải 0)")
        for index, seg in enumerate(row["seg_durations"]):
            if sum(seg) != int(row["durations"][index]):
                bad.append(f"{row['id']}: seg_durations[{index}]")
                break
    return {"rows": len(rows), "bad": bad}


def repair_lead(args: argparse.Namespace) -> None:
    """Cắt lead_frames khỏi các row segment cũ và tính lại timing từ TextGrid.

    Dùng khi manifest lỡ giữ `lead_frames > 0` (bug trước 25/12): cắt đầu crop,
    dựng lại durations/gaps/seg_durations bằng đúng TextGrid MFA đã align.
    """
    manifest = Path(args.manifest)
    rows = read_jsonl(manifest)
    textgrid_dirs = [Path(path) for path in args.mfa_dir]
    rebuilt: dict[str, dict[str, Any]] = {}
    failed: dict[str, str] = {}
    for row in rows:
        if int(row.get("lead_frames") or 0) == 0:
            continue
        row_id = str(row["id"])
        textgrid = next(
            (folder / f"{row_id}.TextGrid" for folder in textgrid_dirs
             if (folder / f"{row_id}.TextGrid").exists()),
            None,
        )
        if textgrid is None:
            failed[row_id] = "thiếu TextGrid"
            continue
        try:
            built = build_row_from_textgrid(
                row_id,
                str(row["parent"]),
                str(row["audio_path"]),
                list(row["syllables"]),
                (int(row["frame_range"][0]), int(row["frame_range"][1])),
                textgrid,
            )
            rebuilt[row_id] = {**row, **built}
        except Exception as error:  # noqa: BLE001 — ghi lỗi từng row, không đoán
            failed[row_id] = f"{type(error).__name__}: {error}"
    if failed:
        raise SystemExit(f"Không sửa được {len(failed)} row: {list(failed.items())[:5]}")
    out_rows = [rebuilt.get(str(row["id"]), row) for row in rows]
    validation = validate_rows(out_rows)
    if validation["bad"]:
        raise SystemExit("Bất biến lỗi: " + "; ".join(validation["bad"][:5]))
    write_jsonl(Path(args.out_manifest), out_rows)
    companion_summary = None
    if args.nr95_manifest:
        nr95_rows = read_jsonl(Path(args.nr95_manifest))
        updated = 0
        out_nr95 = []
        for row in nr95_rows:
            row_id = str(row["id"])
            if row_id in rebuilt:
                base = rebuilt[row_id]
                merged = {**row, **{key: base[key] for key in (
                    "frame_range", "durations", "gaps", "lead_frames", "syllables",
                    "text", "seg_durations", "seg_method", "seg_method_version",
                    "seg_weights_hash", "pauses",
                ) if key in base}}
                out_nr95.append(merged)
                updated += 1
            else:
                out_nr95.append(row)
        validation_nr95 = validate_rows(out_nr95)
        if validation_nr95["bad"]:
            raise SystemExit("Bất biến nr95 lỗi: " + "; ".join(validation_nr95["bad"][:5]))
        write_jsonl(Path(args.nr95_manifest), out_nr95)
        companion_summary = {"rows": len(out_nr95), "updated": updated}
    report = {
        "input_rows": len(rows),
        "repaired": len(rebuilt),
        "out_rows": len(out_rows),
        "validation": validation,
        "nr95": companion_summary,
        "examples": {key: {
            "old_frame_range": next(r["frame_range"] for r in rows if r["id"] == key),
            "new_frame_range": rebuilt[key]["frame_range"],
            "durations": rebuilt[key]["durations"],
            "gaps": rebuilt[key]["gaps"],
            "lead_frames": rebuilt[key]["lead_frames"],
        } for key in list(rebuilt)[:5]},
    }
    if args.report:
        Path(args.report).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))


def clean_geometry(
    rows: list[dict[str, Any]], *, max_gap_frames: int = 60, min_frames: int = 23
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Đưa geometry row đã sửa về quy ước segment gốc (v3.2: gap ≤ 60, T ≥ 23).

    - gap **đuôi** > trần: cắt cụt về trần, giảm `frame_range[1]` (giữ bất biến);
      cùng quy ước `cut_segments --max-gap-frames 60` của manifest gốc.
    - gap **giữa** > trần: row này đã nuốt một pause dài (đáng lẽ là ranh giới
      segment) → loại row, không cắt ngang audio/nhãn.
    - row ngắn hơn sàn frame (sau khi cắt lead/đuôi) → loại row.
    """
    kept: list[dict[str, Any]] = []
    dropped: dict[str, list[str]] = {"long_internal_gap": [], "short": []}
    capped: list[str] = []
    for row in rows:
        gaps = [int(value) for value in row.get("gaps") or []]
        frames = int(row["frame_range"][1]) - int(row["frame_range"][0])
        if max(gaps[:-1], default=0) > max_gap_frames:
            dropped["long_internal_gap"].append(str(row["id"]))
            continue
        new_row = dict(row)
        if gaps and gaps[-1] > max_gap_frames:
            excess = gaps[-1] - max_gap_frames
            gaps[-1] = max_gap_frames
            frames -= excess
            new_row["gaps"] = gaps
            new_row["frame_range"] = [int(row["frame_range"][0]),
                                      int(row["frame_range"][1]) - excess]
            capped.append(str(row["id"]))
        if frames < min_frames:
            dropped["short"].append(str(row["id"]))
            continue
        kept.append(new_row)
    report = {
        "input_rows": len(rows),
        "output_rows": len(kept),
        "capped_tail": len(capped),
        "dropped": {key: {"count": len(value), "ids": value} for key, value in dropped.items()},
        "max_gap_frames": max_gap_frames,
        "min_frames": min_frames,
    }
    return kept, report


def cap_audio_end(
    rows: list[dict[str, Any]], *, hop_frames: int = 256
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Cắt đuôi row vượt quá độ dài audio thật.

    Lỗi thấy ở các row dựng lại ranh giới: `frame_range[1]` có thể vượt
    `1 + n_samples // 256` vài frame (MFA cộng dư khoảng lặng cuối). Cache feature
    ngắn hơn frame_range nên `dataset_v2` báo lỗi khi train. Vì phần dư luôn nằm
    trong gap cuối (im lặng), cắt đúng phần dư ở gap cuối và `frame_range[1]`;
    không đổi durations/seg_durations. Row có phần dư vượt cả gap cuối bị loại
    (không tự bịa thời lượng âm tiết).
    """
    kept: list[dict[str, Any]] = []
    capped: list[str] = []
    dropped: list[str] = []
    for row in rows:
        audio_path = row.get("audio_path")
        if not audio_path or not Path(str(audio_path)).exists():
            kept.append(row)
            continue
        with wave.open(str(audio_path), "rb") as handle:
            audio_frames = 1 + handle.getnframes() // hop_frames
        excess = int(row["frame_range"][1]) - audio_frames
        if excess <= 0:
            kept.append(row)
            continue
        gaps = [int(value) for value in row.get("gaps") or []]
        if not gaps or excess > gaps[-1]:
            dropped.append(str(row["id"]))
            continue
        gaps[-1] -= excess
        new_row = dict(row)
        new_row["gaps"] = gaps
        new_row["frame_range"] = [int(row["frame_range"][0]), audio_frames]
        kept.append(new_row)
        capped.append(str(row["id"]))
    return kept, {"capped_audio_end": capped, "dropped_audio_end": dropped}


def clean_geometry_cli(args: argparse.Namespace) -> None:
    """CLI: làm sạch geometry manifest fixed + bản nr95 đi kèm."""
    manifest = Path(args.manifest)
    rows = read_jsonl(manifest)
    kept, report = clean_geometry(
        rows, max_gap_frames=args.max_gap_frames, min_frames=args.min_frames
    )
    if args.cap_audio_end:
        kept, audio_end_report = cap_audio_end(kept)
        report["capped_audio_end"] = audio_end_report["capped_audio_end"]
        report["capped_audio_end_count"] = len(audio_end_report["capped_audio_end"])
        report["dropped_audio_end"] = audio_end_report["dropped_audio_end"]
        report["output_rows"] = len(kept)
    validation = validate_rows(kept)
    if validation["bad"]:
        raise SystemExit("Bất biến lỗi: " + "; ".join(validation["bad"][:5]))
    kept_by_id = {str(row["id"]): row for row in kept}
    write_jsonl(Path(args.out_manifest), kept)
    if args.nr95_manifest:
        nr95 = read_jsonl(Path(args.nr95_manifest))
        out_nr95 = []
        for row in nr95:
            base = kept_by_id.get(str(row["id"]))
            if base is None:
                continue
            out_nr95.append({**row, "frame_range": base["frame_range"], "gaps": base["gaps"]})
        validation_nr95 = validate_rows(out_nr95)
        if validation_nr95["bad"]:
            raise SystemExit("Bất biến nr95 lỗi: " + "; ".join(validation_nr95["bad"][:5]))
        write_jsonl(Path(args.nr95_manifest), out_nr95)
        report["nr95"] = {"rows": len(out_nr95), "validation": validation_nr95}
    report["validation"] = validation
    if args.report:
        Path(args.report).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({key: value for key, value in report.items() if key != "dropped"}, ensure_ascii=False))
    print("dropped:", {key: value["count"] for key, value in report["dropped"].items()})


def exclude_unverified_cli(args: argparse.Namespace) -> None:
    """Loại mọi parent chưa xác thực ranh giới khỏi manifest sạch.

    Gồm `unmatched`, `unresolved` và `changed` bị reject (worse/empty/short/
    no_gain/no_asr). Chỉ giữ `nochange` + `changed` đã accepted. Các parent này
    chỉ chiếm phần nhỏ; loại để dữ liệu train không còn nhãn ranh giới chưa kiểm.
    """
    state = json.loads(Path(args.state).read_text(encoding="utf-8"))["states"]
    decisions = json.loads(Path(args.decisions).read_text(encoding="utf-8"))
    rows = read_jsonl(Path(args.manifest))
    dropped: dict[str, list[str]] = {"unmatched": [], "unresolved": [], "changed_rejected": []}
    kept: list[dict[str, Any]] = []
    dropped_rows = 0
    dropped_seconds = 0.0
    for row in rows:
        parent = str(row["parent"])
        parent_state = state.get(parent)
        if parent_state in {"unmatched", "unresolved"}:
            reason = parent_state
        elif parent_state == "changed" and decisions.get(parent) not in {"accepted", "strong"}:
            reason = "changed_rejected"
        else:
            kept.append(row)
            continue
        dropped[reason].append(str(row["id"]))
        dropped_rows += 1
        dropped_seconds += (int(row["frame_range"][1]) - int(row["frame_range"][0])) * HOP / SR
    validation = validate_rows(kept)
    if validation["bad"]:
        raise SystemExit("Bất biến lỗi: " + "; ".join(validation["bad"][:5]))
    write_jsonl(Path(args.out_manifest), kept)
    nr95_summary = None
    if args.nr95_manifest:
        keep_ids = {str(row["id"]) for row in kept}
        nr95 = [row for row in read_jsonl(Path(args.nr95_manifest)) if str(row["id"]) in keep_ids]
        validation_nr95 = validate_rows(nr95)
        if validation_nr95["bad"]:
            raise SystemExit("Bất biến nr95 lỗi: " + "; ".join(validation_nr95["bad"][:5]))
        write_jsonl(Path(args.nr95_manifest), nr95)
        nr95_summary = {"rows": len(nr95), "validation": validation_nr95}
    report = {
        "input_rows": len(rows),
        "output_rows": len(kept),
        "dropped_rows": dropped_rows,
        "dropped_hours": round(dropped_seconds / 3600, 3),
        "dropped_by_reason": {key: {"rows": len(value)} for key, value in dropped.items()},
        "validation": validation,
        "nr95": nr95_summary,
    }
    if args.report:
        Path(args.report).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))


def drop_ids_cli(args: argparse.Namespace) -> None:
    """Loại các row theo danh sách id (JSON list hoặc mỗi dòng một id) khỏi manifest + nr95."""
    raw = Path(args.drop_list).read_text(encoding="utf-8").strip()
    if not raw:
        drop_ids: set[str] = set()
    elif raw.startswith("["):
        drop_ids = {str(item) for item in json.loads(raw)}
    else:
        drop_ids = {line.strip() for line in raw.splitlines() if line.strip()}
    rows = read_jsonl(Path(args.manifest))
    kept = [row for row in rows if str(row["id"]) not in drop_ids]
    found = {str(row["id"]) for row in rows if str(row["id"]) in drop_ids}
    validation = validate_rows(kept)
    if validation["bad"]:
        raise SystemExit("Bất biến lỗi: " + "; ".join(validation["bad"][:5]))
    write_jsonl(Path(args.out_manifest), kept)
    report = {
        "input_rows": len(rows),
        "output_rows": len(kept),
        "requested": len(drop_ids),
        "dropped": len(found),
        "missing_ids": sorted(drop_ids - found),
        "validation": validation,
    }
    if args.nr95_manifest:
        keep_ids = {str(row["id"]) for row in kept}
        nr95 = [row for row in read_jsonl(Path(args.nr95_manifest)) if str(row["id"]) in keep_ids]
        validation_nr95 = validate_rows(nr95)
        if validation_nr95["bad"]:
            raise SystemExit("Bất biến nr95 lỗi: " + "; ".join(validation_nr95["bad"][:5]))
        write_jsonl(Path(args.nr95_manifest), nr95)
        report["nr95_rows"] = len(nr95)
    if args.report:
        Path(args.report).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))


def assemble(args: argparse.Namespace) -> None:
    """Thay các segment đã duyệt bằng row MFA mới; giữ nguyên phần còn lại."""
    changed_rows = read_jsonl(args.out_dir / "changed.jsonl")
    accepted = set(json.loads((args.out_dir / "accepted.json").read_text(encoding="utf-8")))
    parents = {str(row["id"]): row for row in read_jsonl(args.parent_manifest)}
    original = read_jsonl(args.seg_manifest)
    drop = set(json.loads(args.drop_parents.read_text(encoding="utf-8"))) if args.drop_parents else set()
    audio_by_parent: dict[str, str] = {}
    for row in original:
        audio_by_parent.setdefault(str(row["parent"]), str(row["audio_path"]))
    new_rows: dict[str, dict[str, Any]] = {}
    assembly_failed: dict[str, str] = {}
    rows_by_parent: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in changed_rows:
        if row["parent"] in accepted and row["new_slice"]:
            rows_by_parent[str(row["parent"])].append(row)
    for parent_id, items in rows_by_parent.items():
        parent = parents[parent_id]
        built: dict[str, dict[str, Any]] = {}
        try:
            for row in items:
                syllables = [parent["syllables"][int(index)] for index in row["new_slice"]]
                textgrid = args.mfa_dir / f"{row['id']}.TextGrid"
                built[str(row["id"])] = build_row_from_textgrid(
                    str(row["id"]),
                    parent_id,
                    audio_by_parent[parent_id],
                    syllables,
                    (int(row["new_range"][0]), int(row["new_range"][1])),
                    textgrid,
                )
        except Exception as error:  # noqa: BLE001 — báo parent lỗi, giữ row cũ
            assembly_failed[parent_id] = f"{type(error).__name__}: {error}"
            continue
        new_rows.update(built)
    out_rows: list[dict[str, Any]] = []
    replaced = 0
    for row in original:
        parent_id = str(row["parent"])
        if parent_id in drop:
            continue
        if str(row["id"]) in new_rows:
            out_rows.append(new_rows[str(row["id"])])
            replaced += 1
        else:
            out_rows.append(row)
    validation = validate_rows(out_rows)
    if validation["bad"]:
        raise SystemExit("Bất biến lỗi: " + "; ".join(validation["bad"][:5]))
    write_jsonl(Path(args.out_manifest), out_rows)
    report = {
        "input_rows": len(original),
        "output_rows": len(out_rows),
        "replaced": replaced,
        "dropped_parents": sorted(drop),
        "dropped_rows": len(original) - len(out_rows),
        "accepted_parents": len(accepted),
        "validation": validation,
        "mfa_fallback": sum(1 for row in new_rows.values() if row.get("seg_method") != "hybrid"),
        "assembly_failed": assembly_failed,
    }
    if args.report:
        Path(args.report).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))


def build_parser() -> argparse.ArgumentParser:
    """CLI chung cho các bước."""
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    prep = sub.add_parser("prepare")
    prep.add_argument("--parent-manifest", type=Path, required=True)
    prep.add_argument("--seg-manifest", type=Path, required=True)
    prep.add_argument("--clip-manifest", type=Path, required=True)
    prep.add_argument("--offsets", type=Path, required=True)
    prep.add_argument("--word-index", type=Path, required=True)
    prep.add_argument("--words", type=Path, action="append", required=True)
    prep.add_argument("--drop-parents", type=Path)
    prep.add_argument("--out-dir", type=Path, required=True)
    prep.set_defaults(func=prepare)

    acc = sub.add_parser("accept")
    acc.add_argument("--out-dir", type=Path, required=True)
    acc.add_argument("--asr", type=Path, action="append", required=True)
    acc.add_argument("--policy", choices=["both", "hybrid"], default="both")
    acc.add_argument("--primary-model")
    acc.set_defaults(func=accept)

    subset = sub.add_parser("asr-needed")
    subset.add_argument("--out-dir", type=Path, required=True)
    subset.add_argument("--primary-asr", type=Path, required=True)
    subset.add_argument("--existing-asr", type=Path)
    subset.add_argument("--out", type=Path, required=True)
    subset.set_defaults(func=asr_needed_hybrid)

    mfa = sub.add_parser("mfa-corpus")
    mfa.add_argument("--out-dir", type=Path, required=True)
    mfa.set_defaults(func=mfa_corpus)

    asm = sub.add_parser("assemble")
    asm.add_argument("--out-dir", type=Path, required=True)
    asm.add_argument("--parent-manifest", type=Path, required=True)
    asm.add_argument("--seg-manifest", type=Path, required=True)
    asm.add_argument("--mfa-dir", type=Path, required=True)
    asm.add_argument("--drop-parents", type=Path)
    asm.add_argument("--out-manifest", type=Path, required=True)
    asm.add_argument("--report", type=Path)
    asm.set_defaults(func=assemble)

    ccorp = sub.add_parser("content-corpus")
    ccorp.add_argument("--out-dir", type=Path, required=True)
    ccorp.add_argument("--manifest", type=Path, required=True)
    ccorp.add_argument("--parent-manifest", type=Path, required=True)
    ccorp.add_argument("--fixes", type=Path, required=True)
    ccorp.set_defaults(func=content_corpus)

    capply = sub.add_parser("content-apply")
    capply.add_argument("--out-dir", type=Path, required=True)
    capply.add_argument("--manifest", type=Path, required=True)
    capply.add_argument("--nr95-manifest", type=Path, required=True)
    capply.add_argument("--mfa-dir", type=Path, required=True)
    capply.add_argument("--report", type=Path)
    capply.set_defaults(func=content_apply)

    repair = sub.add_parser("repair-lead")
    repair.add_argument("--manifest", type=Path, required=True)
    repair.add_argument("--mfa-dir", type=Path, action="append", required=True)
    repair.add_argument("--out-manifest", type=Path, required=True)
    repair.add_argument("--nr95-manifest", type=Path)
    repair.add_argument("--report", type=Path)
    repair.set_defaults(func=repair_lead)

    geom = sub.add_parser("clean-geometry")
    geom.add_argument("--manifest", type=Path, required=True)
    geom.add_argument("--out-manifest", type=Path, required=True)
    geom.add_argument("--nr95-manifest", type=Path)
    geom.add_argument("--max-gap-frames", type=int, default=60)
    geom.add_argument("--min-frames", type=int, default=23)
    geom.add_argument(
        "--cap-audio-end",
        action="store_true",
        help="Cắt phần frame_range vượt quá độ dài audio thật (trong gap cuối).",
    )
    geom.add_argument("--report", type=Path)
    geom.set_defaults(func=clean_geometry_cli)

    excl = sub.add_parser("exclude-unverified")
    excl.add_argument("--manifest", type=Path, required=True)
    excl.add_argument("--out-manifest", type=Path, required=True)
    excl.add_argument("--state", type=Path, required=True)
    excl.add_argument("--decisions", type=Path, required=True)
    excl.add_argument("--nr95-manifest", type=Path)
    excl.add_argument("--report", type=Path)
    excl.set_defaults(func=exclude_unverified_cli)

    drop = sub.add_parser("drop-ids")
    drop.add_argument("--manifest", type=Path, required=True)
    drop.add_argument("--out-manifest", type=Path, required=True)
    drop.add_argument("--drop-list", type=Path, required=True)
    drop.add_argument("--nr95-manifest", type=Path)
    drop.add_argument("--report", type=Path)
    drop.set_defaults(func=drop_ids_cli)

    return parser


def main() -> None:
    """Điểm vào CLI."""
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
