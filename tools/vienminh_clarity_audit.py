"""tools/vienminh_clarity_audit.py — đo độ rõ (ASR CER/WER) nhiều bộ audio Viên Minh.

Mục tiêu 30/12: người nghe báo v3 "không nghe rõ"; HNR/centroid chỉ là proxy. Tool này
transcribe từng clip bằng faster-whisper (cùng chuẩn hoá CER với `audit_real_cer`/`eval_acoustic`)
rồi so với text manifest. So sánh real / clean20 / v3 / raw / reference trên cùng tập.

Chạy:
  .venv/bin/python tools/vienminh_clarity_audit.py \
    --manifest data/.../natural/holdout_long_nr95.jsonl --clips 20 \
    --set real=@manifest --set clean20=artifacts/.../clean20_actual_long20/copy \
    --set v3=artifacts/.../v3_ck12000_final_alpha175_long20 \
    --out artifacts/naturalness_2026_12_28/clarity_long20.json
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
if str(_ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(_ROOT / "tools"))

from audit_real_cer import _cer, _words


def _wer(reference: str, hypothesis: str) -> float:
    ref, hyp = _words(reference), _words(hypothesis)
    if not ref:
        return 0.0
    prev = list(range(len(hyp) + 1))
    for i, r in enumerate(ref, start=1):
        cur = [i] + [0] * len(hyp)
        for j, h in enumerate(hyp, start=1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (r != h))
        prev = cur
    return prev[-1] / len(ref)


def _load_whisper(name: str):
    from faster_whisper import WhisperModel

    return WhisperModel(name, device="cpu", compute_type="int8")


def _transcribe(whisper, path: Path, beam_size: int = 1, vad_filter: bool = False) -> str:
    import soundfile as sf

    audio, sr = sf.read(str(path), dtype="float32", always_2d=False)
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    if sr != 16000:
        target = round(len(audio) * 16000 / sr)
        audio = np.interp(np.linspace(0, len(audio) - 1, target), np.arange(len(audio)), audio).astype(np.float32)
    # condition_on_previous_text=False: tránh lặp/hallucinate khi clip có pause dài.
    segments, _ = whisper.transcribe(
        audio, language="vi", beam_size=beam_size,
        condition_on_previous_text=False, vad_filter=vad_filter,
    )
    return " ".join(segment.text for segment in segments).strip()


def _find_audio(row: dict, label: str, directory: Path) -> Path | None:
    if label == "real":
        p = Path(row["audio_path"])
        return p if p.exists() else None
    for name in (f"{row['id']}.wav", f"synth_{row['id']}.wav"):
        p = directory / name
        if p.exists():
            return p
    return None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--clips", type=int, default=20)
    parser.add_argument("--set", action="append", default=[], metavar="LABEL=DIR",
                        help="bộ audio; DIR=@manifest để dùng audio_path thật cho label=real")
    parser.add_argument("--whisper", default="small")
    parser.add_argument("--beam-size", type=int, default=1)
    parser.add_argument("--vad-filter", action="store_true")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    rows = [json.loads(line) for line in Path(args.manifest).read_text(encoding="utf-8").splitlines() if line.strip()]
    rows = rows[:args.clips]
    sets: list[tuple[str, Path]] = []
    for spec in args.set:
        label, _, directory = spec.partition("=")
        if not directory:
            raise SystemExit(f"--set cần LABEL=DIR: {spec}")
        sets.append((label, Path(directory)))

    whisper = _load_whisper(args.whisper)
    result: dict = {"manifest": args.manifest, "clips": len(rows), "whisper": args.whisper,
                    "sets": {}, "per_clip": []}
    for label, directory in sets:
        cs, ws, rows_out, missing = [], [], [], []
        for row in rows:
            path = _find_audio(row, label, directory)
            if path is None:
                missing.append(row["id"])
                continue
            t0 = time.time()
            hyp = _transcribe(whisper, path, args.beam_size, args.vad_filter)
            cer, wer = _cer(row["text"], hyp), _wer(row["text"], hyp)
            cs.append(cer); ws.append(wer)
            rec = {"set": label, "id": row["id"], "cer": round(cer, 4), "wer": round(wer, 4),
                   "text": row["text"], "hyp": hyp, "sec": round(time.time() - t0, 2)}
            rows_out.append(rec); result["per_clip"].append(rec)
        summary = {"n": len(cs), "missing": missing,
                   "cer_mean": round(float(np.mean(cs)), 4) if cs else None,
                   "cer_median": round(float(np.median(cs)), 4) if cs else None,
                   "wer_mean": round(float(np.mean(ws)), 4) if ws else None,
                   "wer_median": round(float(np.median(ws)), 4) if ws else None}
        result["sets"][label] = summary
        print(f"{label:12s} n={summary['n']:2d} CER mean={summary['cer_mean']} "
              f"median={summary['cer_median']} | WER mean={summary['wer_mean']} median={summary['wer_median']} "
              f"missing={len(missing)}", flush=True)
        for rec in sorted(rows_out, key=lambda r: -r["cer"])[:3]:
            print(f"   worst {rec['id']} cer={rec['cer']:.3f} hyp={rec['hyp'][:90]}")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"→ {out}")


if __name__ == "__main__":
    main()
