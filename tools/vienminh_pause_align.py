#!/usr/bin/env python3
"""Chèn nhịp nghỉ của bản thật vào audio TTS tại cùng vị trí âm tiết.

Vì sao: bản thật có 5–6 nhịp nghỉ/clip, TTS zero-shot thường chỉ có 1–2. Cách cũ
giãn *mọi* khoảng lặng ≥50 ms, kể cả khe giữa hai âm tiết trong một từ ghép, nên
dễ làm đứt tiếng. Tool này làm ngược lại: lấy các khoảng lặng thật (≥0,10 s) khớp
với biên âm tiết trong manifest, rồi chèn đúng chỗ đó vào audio TTS đã cắt biên.

- Thời gian âm tiết thật lấy từ `durations`/`gaps` của manifest (không cần ASR bản thật).
- Vị trí biên trong audio TTS lấy từ word timestamps của faster-whisper (mồi đúng text).
- Chỉ chèn vào khoảng lặng năng lượng đã có của TTS, không cắt vào chữ.
"""
from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import sys
import unicodedata
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))
from vienminh_f5tts_synth import _frame_db, _trim_silence

MANIFEST_HOP = 256
MANIFEST_SR = 24000


def _read_mono(path: str | Path) -> tuple[np.ndarray, int]:
    audio, sample_rate = sf.read(str(path), dtype="float32", always_2d=True)
    return audio.mean(axis=1).astype(np.float32), int(sample_rate)


def _crop_real(row: dict) -> tuple[np.ndarray, int]:
    """Cắt bản thật đúng frame_range như lúc audit/so sánh."""
    mono, sample_rate = _read_mono(row["audio_path"])
    frame_range = row.get("frame_range") or [0, len(mono) // MANIFEST_HOP]
    low = max(0, int(frame_range[0]) * MANIFEST_HOP)
    high = min(len(mono), int(frame_range[1]) * MANIFEST_HOP)
    return mono[low:high], sample_rate


def _energy_gaps(
    mono: np.ndarray, sample_rate: int, min_gap_s: float = 0.10,
) -> list[dict]:
    """Các khoảng lặng nội bộ theo năng lượng, trả vị trí sample + giây.

    Cùng ngưỡng p90−30 dB và frame với `vienminh_naturalness_audit`; hop lấy theo
    `_frame_db` (0,0106667 s) để khi chèn vào đầu gap không chạm vào tiếng.
    """
    hop = max(1, round(0.0106667 * sample_rate))
    db = _frame_db(mono, sample_rate)
    p90 = float(np.percentile(db, 90))
    speech = db > (p90 - 30.0)
    idx = np.flatnonzero(speech)
    if idx.size == 0:
        return []
    first, last = int(idx[0]), int(idx[-1]) + 1
    gaps: list[dict] = []
    start: int | None = None
    for i in range(first, last):
        if not speech[i] and start is None:
            start = i
        elif speech[i] and start is not None:
            dur = (i - start) * hop / sample_rate
            if dur >= min_gap_s:
                gap_start = start * hop
                gap_end = i * hop
                gaps.append({
                    "start_sample": int(gap_start), "end_sample": int(gap_end),
                    "start_s": gap_start / sample_rate, "end_s": gap_end / sample_rate,
                    "dur_s": dur,
                })
            start = None
    return gaps


def _manifest_gap_intervals(row: dict) -> list[dict]:
    """Khoảng nghỉ sau từng âm tiết theo manifest: [gap_start_s, gap_end_s]."""
    t = 0.0
    out: list[dict] = []
    for index, (dur_frames, gap_frames) in enumerate(zip(row["durations"], row["gaps"])):
        syl = row["syllables"][index]
        t += float(dur_frames) * MANIFEST_HOP / MANIFEST_SR
        gap_start = t
        t += float(gap_frames) * MANIFEST_HOP / MANIFEST_SR
        out.append({
            "index": index, "syllable": syl["raw"],
            "gap_start_s": gap_start, "gap_end_s": t,
        })
    return out


def _real_pause_plan(
    row: dict, min_pause_s: float = 0.10, max_pause_s: float = 1.25,
) -> list[dict]:
    """Nhịp nghỉ thật: gom các gap năng lượng trùng khoảng gap của manifest.

    Một khoảng nghỉ thật có thể bị ngắt thành 2 gap năng lượng (tiếng động nhỏ ở
    giữa) ⇒ cộng thời lượng, chỉ một biên âm tiết. Không lấy gap < min_pause_s.
    """
    real, sr = _crop_real(row)
    if len(real) == 0:
        return []
    energy = _energy_gaps(real, sr, min_gap_s=min_pause_s)
    intervals = _manifest_gap_intervals(row)
    by_index: dict[int, dict] = {}
    for gap in energy:
        best = None
        best_overlap = 0.0
        for item in intervals:
            overlap = min(gap["end_s"], item["gap_end_s"]) - max(gap["start_s"], item["gap_start_s"])
            if overlap > best_overlap:
                best, best_overlap = item, overlap
        if best is None or best_overlap <= 0.0:
            continue
        # Gap năng lượng chỉ được tính nếu phần lớn nằm trong khoảng nghỉ manifest.
        if best_overlap < 0.5 * gap["dur_s"]:
            continue
        index = int(best["index"])
        rec = by_index.setdefault(index, {
            "index": index, "syllable": best["syllable"],
            "desired_s": 0.0, "source_parts_s": [],
        })
        rec["desired_s"] += float(gap["dur_s"])
        rec["source_parts_s"].append(round(float(gap["dur_s"]), 3))
    plan = []
    for rec in sorted(by_index.values(), key=lambda item: item["index"]):
        rec["desired_s"] = min(float(rec["desired_s"]), float(max_pause_s))
        plan.append(rec)
    return plan


def _norm_word(word: str) -> str:
    text = unicodedata.normalize("NFC", str(word)).strip().lower()
    return "".join(ch for ch in text if not unicodedata.category(ch).startswith("P") and ch != "…")


def _normalize_words(words: list[str]) -> list[str]:
    return [_norm_word(word) for word in words]


def _align_boundary_times(text_words: list[str], hyp_words: list[dict]) -> list[float]:
    """Thời điểm kết thúc (giây) của từng từ text theo các từ Whisper.

    Dùng SequenceMatcher để chịu được ASR đọc sai/thiếu từ. Từ không khớp được nội
    suy tuyến tính giữa hai từ khớp gần nhất; chỉ dùng cho kế hoạch pause, không
    dùng để cắt chữ.
    """
    a = _normalize_words(text_words)
    b = _normalize_words([str(word.get("word", "")) for word in hyp_words])
    if not a:
        return []
    if not b:
        return [0.0] * len(a)
    matcher = difflib.SequenceMatcher(None, a, b, autojunk=False)
    matched: dict[int, int] = {}
    for block in matcher.get_matching_blocks():
        for k in range(block.size):
            matched[block.a + k] = block.b + k
    ends: list[float | None] = [None] * len(a)
    starts: list[float | None] = [None] * len(a)
    for ti, hi in matched.items():
        ends[ti] = float(hyp_words[hi]["end"])
        starts[ti] = float(hyp_words[hi]["start"])
    matched_keys = sorted(matched)
    out: list[float] = []
    for i in range(len(a)):
        if ends[i] is not None:
            out.append(float(ends[i]))
            continue
        prev = [k for k in matched_keys if k < i]
        nxt = [k for k in matched_keys if k > i]
        if prev and nxt:
            p, n = prev[-1], nxt[0]
            t0, t1 = float(hyp_words[matched[p]]["end"]), float(hyp_words[matched[n]]["start"])
            frac = (i - p) / float(n - p)
            out.append(t0 + frac * max(0.0, t1 - t0))
        elif prev:
            out.append(float(hyp_words[matched[prev[-1]]]["end"]))
        elif nxt:
            out.append(float(hyp_words[matched[nxt[0]]]["start"]))
        else:
            out.append(0.0)
    return out


def _text_match_ratio(text_words: list[str], hyp_words: list[dict]) -> float:
    """Tỷ lệ từ text khớp với từ Whisper (dùng chọn bản transcript tốt hơn)."""
    a = _normalize_words(text_words)
    b = _normalize_words([str(word.get("word", "")) for word in hyp_words])
    if not a:
        return 0.0
    matcher = difflib.SequenceMatcher(None, a, b, autojunk=False)
    matched = sum(block.size for block in matcher.get_matching_blocks())
    return matched / float(len(a))


def _select_insertions(
    raw_gaps: list[dict], candidates: list[dict], tolerance_s: float = 0.45,
) -> list[dict]:
    """Chọn gap TTS gần biên text nhất cho mỗi nhịp thật; không dùng lại một gap."""
    used: set[int] = set()
    selected: list[dict] = []
    for cand in sorted(candidates, key=lambda item: float(item["boundary_s"])):
        best_i = None
        best_dist = float("inf")
        for gi, gap in enumerate(raw_gaps):
            if gi in used:
                continue
            center = 0.5 * (gap["start_s"] + gap["end_s"])
            dist = abs(center - float(cand["boundary_s"]))
            if dist < best_dist:
                best_i, best_dist = gi, dist
        if best_i is None or best_dist > tolerance_s:
            continue
        gap = raw_gaps[best_i]
        added = max(0.0, float(cand["desired_s"]) - float(gap["dur_s"]))
        used.add(best_i)
        selected.append({
            **cand,
            "gap_index": best_i,
            "tts_gap_start_sample": int(gap["start_sample"]),
            "tts_gap_start_s": round(float(gap["start_s"]), 3),
            "tts_gap_dur_s": round(float(gap["dur_s"]), 3),
            "gap_distance_s": round(best_dist, 3),
            "added_s": round(float(added), 3),
        })
    return selected


def _insert_zeros(
    mono: np.ndarray, sample_rate: int, insertions: list[dict],
) -> tuple[np.ndarray, float]:
    """Chèn zero vào đầu các gap đã chọn (giữ nguyên nội dung đang có)."""
    active = sorted(
        [item for item in insertions if float(item.get("added_s", 0.0)) > 0.0],
        key=lambda item: int(item["tts_gap_start_sample"]),
    )
    if not active:
        return mono, 0.0
    parts: list[np.ndarray] = []
    pos = 0
    added_total = 0.0
    for item in active:
        start = max(pos, min(len(mono), int(item["tts_gap_start_sample"])))
        parts.append(mono[pos:start])
        n_zeros = round(float(item["added_s"]) * sample_rate)
        if n_zeros > 0:
            parts.append(np.zeros(n_zeros, dtype=np.float32))
            added_total += n_zeros / sample_rate
        pos = start
    parts.append(mono[pos:])
    return np.concatenate(parts).astype(np.float32), added_total


def _audio_digest(path: str | Path) -> str:
    h = hashlib.sha1()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _whisper_words(
    audio: np.ndarray, sample_rate: int, text: str, model_name: str, model,
    max_new_tokens: int = 128,
) -> list[dict]:
    import librosa

    mono = audio.mean(axis=1) if audio.ndim > 1 else audio
    if sample_rate != 16000:
        mono = librosa.resample(mono.astype(np.float32), orig_sr=sample_rate, target_sr=16000)
    mono = mono.astype(np.float32)

    def transcribe(initial_prompt: str | None) -> list[dict]:
        segments, _info = model.transcribe(
            mono, word_timestamps=True, beam_size=5, language="vi",
            initial_prompt=initial_prompt, condition_on_previous_text=False,
            max_new_tokens=max_new_tokens,
        )
        words: list[dict] = []
        for segment in segments:
            for word in segment.words or []:
                words.append({
                    "start": float(word.start), "end": float(word.end),
                    "word": str(word.word).strip(),
                })
        return words

    with_prompt = transcribe(text)
    text_words = text.split()
    ratio = _text_match_ratio(text_words, with_prompt)
    # Mồi đúng text thường căn được cả từ lặp; nếu Whisper lạc (tỷ lệ khớp thấp)
    # thì thử lại không mồi và chọn bản khớp text hơn.
    if ratio >= 0.85:
        return with_prompt
    without_prompt = transcribe(None)
    if _text_match_ratio(text_words, without_prompt) > ratio:
        return without_prompt
    return with_prompt


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--manifest", required=True, help="manifest có durations/gaps/audio_path (bản thật)")
    parser.add_argument("--in-dir", required=True, help="thư mục audio TTS đã cắt biên, chưa giãn pause")
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--clips", type=int, default=None)
    parser.add_argument("--whisper-model", default="small")
    parser.add_argument("--max-new-tokens", type=int, default=128,
                        help="trần token giải mã mỗi lượt Whisper (tránh kẹt do lặp vô hạn; mặc định 128)")
    parser.add_argument("--cache", default=None, help="JSON cache word timestamps theo wav id")
    parser.add_argument("--min-real-pause-s", type=float, default=0.10,
                        help="chỉ lấy nhịp thật ≥ ngưỡng này (mặc định 0,10 s như audit)")
    parser.add_argument("--max-pause-s", type=float, default=1.25,
                        help="trần một nhịp chèn (mặc định 1,25 s)")
    parser.add_argument("--min-tts-gap-s", type=float, default=0.02,
                        help="gap năng lượng nhỏ nhất của TTS được phép chèn vào")
    parser.add_argument("--tolerance-s", type=float, default=0.45,
                        help="lệch tối đa giữa biên text và giữa gap TTS")
    parser.add_argument("--skip-existing", action="store_true",
                        help="bỏ qua clip đã có trong out-dir (dùng khi chạy tiếp)")
    parser.add_argument("--no-trim-silence", action="store_true",
                        help="không cắt im lặng đầu/cuối trước khi chèn (mặc định có cắt như tool synth)")
    parser.add_argument("--trim-threshold-db", type=float, default=-50.0)
    parser.add_argument("--keep-silence-ms", type=float, default=50.0)
    args = parser.parse_args()

    manifest = Path(args.manifest)
    rows = [json.loads(line) for line in manifest.read_text(encoding="utf-8").splitlines() if line.strip()]
    if args.clips is not None:
        rows = rows[:args.clips]
    in_dir = Path(args.in_dir)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    cache_path = Path(args.cache) if args.cache else None
    cache: dict = {}
    if cache_path is not None and cache_path.exists():
        cache = json.loads(cache_path.read_text(encoding="utf-8"))
    whisper = None
    items: list[dict] = []

    for index, row in enumerate(rows):
        rid = str(row["id"])
        raw_path = in_dir / f"{rid}.wav"
        if not raw_path.exists():
            print(f"[skip] thiếu {raw_path}", flush=True)
            continue
        out_path = out_dir / f"{rid}.wav"
        if args.skip_existing and out_path.exists():
            print(f"[skip] đã có {out_path}", flush=True)
            continue
        mono, sample_rate = _read_mono(raw_path)
        if not args.no_trim_silence:
            mono, _lead_s, _tail_s = _trim_silence(
                mono, sample_rate, threshold_db=args.trim_threshold_db,
                keep_ms=args.keep_silence_ms,
            )
        plan = _real_pause_plan(row, min_pause_s=args.min_real_pause_s, max_pause_s=args.max_pause_s)
        if not plan:
            sf.write(str(out_path), mono, sample_rate, subtype="PCM_16")
            items.append({
                "id": rid, "raw_duration_s": round(len(mono) / sample_rate, 3),
                "final_duration_s": round(len(mono) / sample_rate, 3),
                "real_pauses": [], "selected": [], "skipped": [], "added_s": 0.0,
            })
            print(f"[align {index + 1}/{len(rows)}] {rid} không có nhịp thật", flush=True)
            continue
        real_pause_total = float(sum(item["desired_s"] for item in plan))
        digest = _audio_digest(raw_path)
        key = (
            f"{rid}|{digest}|{args.whisper_model}|best5|trim={not args.no_trim_silence}|"
            f"{args.trim_threshold_db}|{args.keep_silence_ms}"
        )
        if key not in cache:
            if whisper is None:
                from faster_whisper import WhisperModel

                whisper = WhisperModel(args.whisper_model, device="cpu", compute_type="int8")
            cache[key] = _whisper_words(
                mono, sample_rate, str(row["text"]), args.whisper_model, whisper,
                max_new_tokens=args.max_new_tokens,
            )
            if cache_path is not None:
                cache_path.parent.mkdir(parents=True, exist_ok=True)
                cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
        hyp_words = cache[key]
        text_words = [str(syl["raw"]) for syl in row["syllables"]]
        boundary_times = _align_boundary_times(text_words, hyp_words)
        candidates: list[dict] = []
        skipped: list[dict] = []
        for pause in plan:
            idx = int(pause["index"])
            if idx >= len(boundary_times) or idx >= len(text_words) - 1:
                skipped.append({**pause, "reason": "biên cuối/không có thời gian"})
                continue
            candidates.append({
                **pause,
                "word": text_words[idx],
                "boundary_s": round(float(boundary_times[idx]), 3),
            })
        raw_gaps = _energy_gaps(mono, sample_rate, min_gap_s=args.min_tts_gap_s)
        selected = _select_insertions(raw_gaps, candidates, tolerance_s=args.tolerance_s)
        used_indexes = {int(item["index"]) for item in selected}
        for cand in candidates:
            if int(cand["index"]) not in used_indexes:
                skipped.append({**cand, "reason": f"không có gap TTS trong ±{args.tolerance_s}s"})
        new_mono, added_s = _insert_zeros(mono, sample_rate, selected)
        peak = float(np.abs(new_mono).max()) if new_mono.size else 0.0
        if peak > 0.999:
            new_mono = new_mono * (0.999 / peak)
        sf.write(str(out_path), new_mono, sample_rate, subtype="PCM_16")
        items.append({
            "id": rid,
            "raw_duration_s": round(len(mono) / sample_rate, 3),
            "final_duration_s": round(len(new_mono) / sample_rate, 3),
            "added_s": round(float(added_s), 3),
            "real_pause_total_s": round(real_pause_total, 3),
            "real_pauses": plan,
            "selected": selected,
            "skipped": skipped,
            "hyp_words": len(hyp_words),
            "matched_text_words": len(text_words),
        })
        print(
            f"[align {index + 1}/{len(rows)}] {rid} {len(mono) / sample_rate:.2f}s → "
            f"{len(new_mono) / sample_rate:.2f}s (nhịp thật {len(plan)}, chèn {len(selected)} gap "
            f"+{added_s:.2f}s, bỏ {len(skipped)})", flush=True,
        )

    summary = {
        "manifest": str(manifest), "in_dir": str(in_dir), "clips": len(items),
        "config": {
            "min_real_pause_s": args.min_real_pause_s, "max_pause_s": args.max_pause_s,
            "min_tts_gap_s": args.min_tts_gap_s, "tolerance_s": args.tolerance_s,
            "whisper_model": args.whisper_model,
        },
        "items": items,
    }
    (out_dir / "pause_align_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8",
    )
    print(f"xong {len(items)} clip → {out_dir}", flush=True)


if __name__ == "__main__":
    main()
