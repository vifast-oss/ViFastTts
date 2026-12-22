"""Pilot đối chiếu ASR với caption YouTube cho dữ liệu Viên Minh.

Chạy một model tại một thời điểm trên mẫu JSONL đã chọn, ghi transcript và so với
caption (`text_norm`) theo WER/CER. Không dùng kết quả này để tự động thay caption:
caption + WER chỉ là tín hiệu, cần xem thêm đa-model/MFA/nghe tay.

Hỗ trợ:
- `cohere`: Cohere Transcribe 2.0 / Nano (transformers >= 5.27, `transcript_mode`
  verbatim|clean, ngôn ngữ `vi`).
- `qwen`: Qwen3-ASR-1.7B/0.6B (transformers >= 5.13, có `prompt` ngữ cảnh).
- `eliana`: ElianaASR (gói `eliana-asr`, offline, tiếng Việt).
- `whisper`: whisper-large-v3-turbo (baseline).

Chạy (env ASR riêng, KHÔNG dùng `.venv` của repo):
    /Users/mps/asr_env/bin/python tools/asr_crosscheck.py \
        --sample artifacts/asr_pilot/sample.jsonl \
        --model-id CohereLabs/cohere-transcribe-2.0 \
        --cohere-mode verbatim \
        --out artifacts/asr_pilot/transcripts/cohere20_verbatim.jsonl
"""

from __future__ import annotations

import argparse
import gc
import json
import re
import time
import unicodedata
from pathlib import Path
from typing import Any

import librosa
import torch

PUNCT_RE = re.compile(r"[^\w\s]", flags=re.UNICODE)


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def normalize_text(text: str) -> str:
    """Chuẩn hoá thô để so WER/CER: NFC, lower, bỏ dấu câu, gộp khoảng trắng."""
    text = unicodedata.normalize("NFC", text or "").lower()
    text = PUNCT_RE.sub(" ", text)
    return " ".join(text.split())


def edit_distance(ref: list[str], hyp: list[str]) -> int:
    """Levenshtein token-level (đủ nhanh cho clip ngắn; không phụ thuộc jiwer)."""
    if not ref:
        return len(hyp)
    if not hyp:
        return len(ref)
    prev = list(range(len(hyp) + 1))
    for i, r in enumerate(ref, start=1):
        cur = [i] + [0] * len(hyp)
        for j, h in enumerate(hyp, start=1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (r != h))
        prev = cur
    return prev[-1]


def word_error_rate(ref: str, hyp: str) -> float:
    ref_tokens = normalize_text(ref).split()
    hyp_tokens = normalize_text(hyp).split()
    if not ref_tokens:
        return 0.0 if not hyp_tokens else 1.0
    return edit_distance(ref_tokens, hyp_tokens) / len(ref_tokens)


def char_error_rate(ref: str, hyp: str) -> float:
    ref_chars = list(normalize_text(ref))
    hyp_chars = list(normalize_text(hyp))
    if not ref_chars:
        return 0.0 if not hyp_chars else 1.0
    return edit_distance(ref_chars, hyp_chars) / len(ref_chars)


def detect_family(model_id: str, family: str | None) -> str:
    if family:
        return family
    low = model_id.lower()
    if "cohere-transcribe" in low:
        return "cohere"
    if "qwen3-asr" in low:
        return "qwen"
    if "eliana" in low:
        return "eliana"
    if "whisper" in low:
        return "whisper"
    raise SystemExit(f"Không nhận ra họ model từ id: {model_id}; truyền --family")


class Transcriber:
    """Bọc một model ASR; giữ model trong bộ nhớ giữa các clip."""

    def __init__(self, family: str, model_id: str, args: argparse.Namespace) -> None:
        self.family = family
        self.model_id = model_id
        self.args = args
        self.model: Any = None
        self.processor: Any = None

        self.torch = torch
        dtype = {
            "auto": "auto",
            "float16": torch.float16,
            "bfloat16": torch.bfloat16,
            "float32": torch.float32,
        }[args.dtype]

        if family == "cohere":
            from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor

            self.processor = AutoProcessor.from_pretrained(model_id)
            self.model = AutoModelForSpeechSeq2Seq.from_pretrained(
                model_id, device_map=args.device_map, torch_dtype=dtype
            )
        elif family == "qwen":
            from transformers import AutoModelForMultimodalLM, AutoProcessor

            self.processor = AutoProcessor.from_pretrained(model_id)
            self.model = AutoModelForMultimodalLM.from_pretrained(
                model_id, device_map=args.device_map, torch_dtype=dtype
            )
        elif family == "whisper":
            from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor

            self.processor = AutoProcessor.from_pretrained(model_id)
            self.model = AutoModelForSpeechSeq2Seq.from_pretrained(
                model_id, device_map=args.device_map, torch_dtype=dtype
            )
        elif family == "eliana":
            from eliana_asr import ElianaASR

            self.model = ElianaASR.from_pretrained(model_id)
        else:
            raise SystemExit(f"Họ model chưa hỗ trợ: {family}")

        if hasattr(self.model, "eval"):
            self.model.eval()
        print(f"[asr] đã nạp {family} {model_id}")

    def transcribe(self, audio_path: str) -> str:
        if self.family == "eliana":
            return self.model.transcribe(audio_path)
        audio, _ = librosa.load(audio_path, sr=16000, mono=True)
        with self.torch.inference_mode():
            if self.family == "cohere":
                inputs = self.processor.apply_transcription_request(
                    audio=audio,
                    language=self.args.language,
                    transcript_mode=self.args.cohere_mode,
                ).to(self.model.device, self.model.dtype)
                outputs = self.model.generate(**inputs)
                return self.processor.decode(
                    outputs,
                    skip_special_tokens=True,
                    audio_chunk_index=inputs["audio_chunk_index"],
                )[0]
            if self.family == "qwen":
                inputs = self.processor.apply_transcription_request(
                    audio=audio,
                    language=self.args.language,
                    prompt=self.args.qwen_prompt or None,
                ).to(self.model.device, self.model.dtype)
                output_ids = self.model.generate(**inputs, max_new_tokens=self.args.max_new_tokens)
                generated = output_ids[:, inputs["input_ids"].shape[1] :]
                return self.processor.decode(generated, return_format="transcription_only")[0]
            if self.family == "whisper":
                inputs = self.processor(
                    audio, sampling_rate=16000, return_tensors="pt"
                ).to(self.model.device)
                input_features = inputs.input_features.to(self.model.dtype)
                generated = self.model.generate(
                    input_features,
                    language=self.args.language,
                    task="transcribe",
                    max_new_tokens=self.args.max_new_tokens,
                )
                return self.processor.batch_decode(generated, skip_special_tokens=True)[0]
        raise RuntimeError("Không hỗ trợ họ model")


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    if not rows:
        return {"n": 0}
    wers = [r["wer"] for r in rows]
    cers = [r["cer"] for r in rows]
    return {
        "n": len(rows),
        "empty": sum(1 for r in rows if not r.get("text", "").strip()),
        "wer_mean": round(sum(wers) / len(wers), 4),
        "wer_median": round(sorted(wers)[len(wers) // 2], 4),
        "cer_mean": round(sum(cers) / len(cers), 4),
        "elapsed_s": round(sum(r.get("elapsed_s", 0.0) for r in rows), 1),
        "rtf_mean": round(
            sum(r["elapsed_s"] / max(r["duration"], 0.01) for r in rows) / len(rows), 3
        ),
    }


def write_report(path: Path, rows: list[dict[str, Any]], summary: dict[str, Any]) -> None:
    lines = [
        "# ASR pilot",
        "",
        f"- model: `{rows[0]['model_id']}`" if rows else "- model: n/a",
        f"- variant: `{rows[0]['variant']}`" if rows else "- variant: n/a",
        f"- n: {summary.get('n', 0)}",
        f"- WER vs caption mean: {summary.get('wer_mean', 0)}",
        f"- CER vs caption mean: {summary.get('cer_mean', 0)}",
        f"- empty: {summary.get('empty', 0)}",
        "",
        "Lưu ý: WER ở đây là so với caption YouTube, caption cũng có thể sai;",
        "chỉ dùng cùng với model khác + MFA + nghe tay.",
        "",
        "| id | dur | WER | CER | caption | ASR |",
        "| --- | ---: | ---: | ---: | --- | --- |",
    ]
    for row in rows:
        cap = row.get("text_norm", "").replace("|", "/")[:140]
        hyp = str(row.get("text", "")).replace("|", "/").replace("\n", " ")[:140]
        lines.append(
            f"| {row['id']} | {row['duration']:.1f} | {row['wer']:.3f} | "
            f"{row['cer']:.3f} | {cap} | {hyp} |"
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample", default="artifacts/asr_pilot/sample.jsonl")
    parser.add_argument("--model-id", required=True)
    parser.add_argument("--family", choices=["cohere", "qwen", "eliana", "whisper"], default=None)
    parser.add_argument("--variant", default=None, help="nhãn biến thể, mặc định theo mode/prompt")
    parser.add_argument("--cohere-mode", choices=["verbatim", "clean"], default="verbatim")
    parser.add_argument("--qwen-prompt", default="")
    parser.add_argument("--language", default="vi", help="mã ngôn ngữ; Qwen dùng 'Vietnamese'")
    parser.add_argument("--device-map", default="auto")
    parser.add_argument("--dtype", choices=["auto", "float16", "bfloat16", "float32"], default="auto")
    parser.add_argument("--max-new-tokens", type=int, default=256)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--print", dest="do_print", action="store_true")
    parser.add_argument("--out", required=True)
    parser.add_argument("--report", default="")
    args = parser.parse_args()

    family = detect_family(args.model_id, args.family)
    if family == "qwen" and args.language in {"vi", "vietnamese"}:
        args.language = "Vietnamese"
    if args.variant is None:
        if family == "cohere":
            args.variant = args.cohere_mode
        elif family == "qwen":
            args.variant = "prompt" if args.qwen_prompt else "plain"
        else:
            args.variant = family

    sample_rows = read_jsonl(Path(args.sample))
    if args.offset:
        sample_rows = sample_rows[args.offset :]
    if args.limit:
        sample_rows = sample_rows[: args.limit]

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    existing = read_jsonl(out_path) if args.resume else []
    done = {r["id"] for r in existing}
    all_rows = list(existing)

    transcriber = Transcriber(family, args.model_id, args)
    for index, row in enumerate(sample_rows, start=1):
        if row["id"] in done:
            continue
        audio_path = row["audio_path"]
        if not Path(audio_path).exists():
            print(f"[asr] thiếu audio {audio_path}; bỏ qua")
            continue
        t0 = time.time()
        try:
            text = transcriber.transcribe(audio_path)
            error = None
        except Exception as exc:  # noqa: BLE001 - lỗi từng clip không làm mất cả pilot
            text = ""
            error = f"{type(exc).__name__}: {exc}"
        elapsed = time.time() - t0
        ref = row.get("text_norm", "")
        result = {
            "id": row["id"],
            "parent": row.get("parent"),
            "audio_path": audio_path,
            "duration": float(row.get("duration", 0.0)),
            "model_id": args.model_id,
            "family": family,
            "variant": args.variant,
            "text": text,
            "caption": row.get("text", ""),
            "text_norm": ref,
            "wer": round(word_error_rate(ref, text), 4),
            "cer": round(char_error_rate(ref, text), 4),
            "elapsed_s": round(elapsed, 2),
            "error": error,
            "source": row.get("source"),
            "flags": row.get("flags"),
        }
        all_rows.append(result)
        with out_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(result, ensure_ascii=False) + "\n")
        print(
            f"[asr] {index}/{len(sample_rows)} {row['id']} dur={row['duration']:.1f}s "
            f"wer={result['wer']:.3f} cer={result['cer']:.3f} t={elapsed:.1f}s "
            f"text={text[:80]}"
        )
        if args.do_print:
            print(f"  caption: {ref}")
            print(f"  asr    : {text}")
        if error:
            print(f"[asr] LỖI {row['id']}: {error}")

    summary = summarize(all_rows)
    print("[asr] xong:", json.dumps(summary, ensure_ascii=False))
    report = args.report or str(out_path.with_suffix(".md"))
    write_report(Path(report), all_rows, summary)
    print(f"[asr] report: {report}")

    # Giải phóng model trước khi process kết thúc (diarization vẫn đang chạy).
    del transcriber
    gc.collect()
    if torch.backends.mps.is_available():
        torch.mps.empty_cache()


if __name__ == "__main__":
    main()
