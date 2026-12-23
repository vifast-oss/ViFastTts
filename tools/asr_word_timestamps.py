"""ASR từng từ có timestamp bằng Cohere Transcribe 2.0.

Model trả word timestamp 10 ms (word boundary head) nhờ
``generate(return_alignment_logits=True)`` + ``processor.align_word_timestamps``.
Dùng cho dữ liệu Viên Minh word-level; đây là ASR thô, chưa phải bản chốt:
còn phải đối chiếu caption/Pali/MFA và nghe kiểm các từ không chắc.

Chạy trong env ASR riêng (KHÔNG dùng .venv của repo):

    /Users/mps/asr_env/bin/python tools/asr_word_timestamps.py \
      --manifest artifacts/vienminh_words/sample.jsonl \
      --out artifacts/vienminh_words/sample.words.jsonl

Ví dụ một file:

    /Users/mps/asr_env/bin/python tools/asr_word_timestamps.py \
      --audio data/vienminh/raw_official/B8cUraifjIM.wav \
      --out artifacts/vienminh_words/B8c.words.jsonl
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import librosa
import torch
from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def word_list(alignment: dict[str, Any]) -> list[dict[str, Any]]:
    """Chuẩn hoá chunks của model thành list word {text, start, end}."""
    words: list[dict[str, Any]] = []
    for chunk in alignment.get("chunks") or []:
        stamp = chunk.get("timestamp") or (None, None)
        if stamp[0] is None or stamp[1] is None:
            continue
        words.append(
            {
                "text": chunk.get("text", ""),
                "start": round(float(stamp[0]), 3),
                "end": round(float(stamp[1]), 3),
            }
        )
    return words


def chunk_ranges(total_samples: int, sample_rate: int, chunk_seconds: float) -> list[tuple[int, int]]:
    """Chia mảng audio 16 kHz thành các khoảng mẫu; phần cuối giữ nguyên."""
    step = round(chunk_seconds * sample_rate)
    if step <= 0:
        raise ValueError("chunk_seconds phải > 0")
    return [(start, min(start + step, total_samples)) for start in range(0, total_samples, step)]


def build_record(
    row: dict[str, Any],
    transcript: str,
    alignment: dict[str, Any] | None,
    duration: float,
    model_id: str,
    mode: str,
    language: str,
    *,
    words: list[dict[str, Any]] | None = None,
    unaligned_words: list[Any] | None = None,
    alignment_error: str | None = None,
) -> dict[str, Any]:
    """Một dòng JSONL kết quả cho một audio."""
    source = alignment or {}
    return {
        "id": row.get("id") or Path(str(row["audio_path"])).stem,
        "audio_path": str(row["audio_path"]),
        "duration": round(float(duration), 3),
        "language": language,
        "model_id": model_id,
        "mode": mode,
        "text": transcript,
        "words": word_list(alignment) if words is None and alignment is not None else (words or []),
        "unaligned_words": (
            unaligned_words if unaligned_words is not None else (source.get("unaligned_words") or [])
        ),
        "alignment_error": alignment_error if alignment_error is not None else source.get("alignment_error"),
    }


def transcribe_audio(
    processor: Any,
    model: Any,
    audio: Any,
    language: str,
    transcript_mode: str,
    reference_text: str = "",
) -> tuple[str, dict[str, Any]]:
    """Một lần transcribe/force-align; audio có thể là path hoặc mảng numpy 16 kHz."""
    inputs = processor.apply_transcription_request(
        audio=audio,
        language=language,
        transcript_mode=transcript_mode,
    ).to(model.device, dtype=model.dtype)
    if reference_text:
        with torch.inference_mode():
            encoder_outputs = model.model.encoder(
                inputs["input_features"],
                attention_mask=inputs["attention_mask"],
                output_hidden_states=True,
            )
            alignment_logits = model.get_alignment_logits(
                encoder_outputs, inputs["input_features"], inputs["attention_mask"]
            )
        transcriptions = [reference_text]
        alignments = processor.align_word_timestamps(
            transcriptions,
            alignment_logits,
            inputs["attention_mask"],
            language=language,
            audio_chunk_index=inputs["audio_chunk_index"],
        )
    else:
        with torch.inference_mode():
            outputs = model.generate(**inputs, return_alignment_logits=True)
        transcriptions = processor.decode(
            outputs.sequences,
            skip_special_tokens=True,
            audio_chunk_index=inputs["audio_chunk_index"],
        )
        alignments = processor.align_word_timestamps(
            transcriptions,
            outputs.alignment_logits,
            inputs["attention_mask"],
            language=language,
            audio_chunk_index=inputs["audio_chunk_index"],
        )
    return transcriptions[0], alignments[0]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audio", default="", help="một file audio (ưu tiên hơn --manifest)")
    parser.add_argument("--manifest", default="", help="JSONL, mỗi dòng có ít nhất audio_path")
    parser.add_argument("--out", required=True, help="JSONL kết quả")
    parser.add_argument(
        "--reference-text",
        default="",
        help="text đã biết cần force-align (bỏ qua generate); dùng cho Pali/chants đã chuẩn",
    )
    parser.add_argument("--model-id", default="CohereLabs/cohere-transcribe-2.0")
    parser.add_argument("--cohere-mode", choices=["verbatim", "clean"], default="verbatim")
    parser.add_argument("--language", default="vi")
    parser.add_argument("--device-map", default="auto")
    parser.add_argument("--dtype", choices=["auto", "float16", "bfloat16", "float32"], default="auto")
    parser.add_argument("--limit", type=int, default=0, help="0 = không giới hạn")
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--resume", action="store_true", help="bỏ qua id đã có trong --out")
    parser.add_argument(
        "--chunk-seconds",
        type=float,
        default=0.0,
        help="0 = xử lý nguyên file; >0 = nạp 16k mono rồi cắt mảng thành từng khúc (tránh treo file >1h)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.audio:
        rows = [{"id": Path(args.audio).stem, "audio_path": args.audio}]
    elif args.manifest:
        rows = read_jsonl(Path(args.manifest))
    else:
        raise SystemExit("Cần --audio hoặc --manifest")
    rows = rows[args.offset :]
    if args.limit:
        rows = rows[: args.limit]
    if args.chunk_seconds and args.reference_text:
        raise SystemExit("--reference-text chưa hỗ trợ khi --chunk-seconds > 0")

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    done: set[str] = set()
    if args.resume and out_path.exists():
        done = {row["id"] for row in read_jsonl(out_path) if "id" in row}
    rows = [row for row in rows if (row.get("id") or Path(str(row["audio_path"])).stem) not in done]
    if not rows:
        print("[words] không còn dòng cần chạy")
        return

    dtype = {
        "auto": "auto",
        "float16": torch.float16,
        "bfloat16": torch.bfloat16,
        "float32": torch.float32,
    }[args.dtype]
    processor = AutoProcessor.from_pretrained(args.model_id)
    model = AutoModelForSpeechSeq2Seq.from_pretrained(
        args.model_id, device_map=args.device_map, torch_dtype=dtype
    )
    model.eval()
    print(f"[words] đã nạp {args.model_id} ({args.language}, {args.cohere_mode})")

    with out_path.open("a", encoding="utf-8") as handle:
        for index, row in enumerate(rows, 1):
            audio_path = str(row["audio_path"])
            if args.chunk_seconds > 0:
                audio, sample_rate = librosa.load(audio_path, sr=16000, mono=True)
                duration = len(audio) / sample_rate
                texts: list[str] = []
                words: list[dict[str, Any]] = []
                unaligned: list[Any] = []
                errors: list[str] = []
                for start, end in chunk_ranges(len(audio), sample_rate, args.chunk_seconds):
                    transcript, alignment = transcribe_audio(
                        processor,
                        model,
                        audio[start:end],
                        args.language,
                        args.cohere_mode,
                    )
                    if transcript.strip():
                        texts.append(transcript.strip())
                    for word in word_list(alignment):
                        words.append(
                            {
                                "text": word["text"],
                                "start": round(word["start"] + start / sample_rate, 3),
                                "end": round(word["end"] + start / sample_rate, 3),
                            }
                        )
                    unaligned.extend(alignment.get("unaligned_words") or [])
                    error = alignment.get("alignment_error")
                    if error:
                        errors.append(str(error))
                record = build_record(
                    row,
                    " ".join(texts),
                    None,
                    duration,
                    args.model_id,
                    args.cohere_mode,
                    args.language,
                    words=words,
                    unaligned_words=unaligned,
                    alignment_error="; ".join(errors) or None,
                )
            else:
                duration = librosa.get_duration(path=audio_path)
                transcript, alignment = transcribe_audio(
                    processor,
                    model,
                    audio_path,
                    args.language,
                    args.cohere_mode,
                    args.reference_text,
                )
                record = build_record(
                    row,
                    transcript,
                    alignment,
                    duration,
                    args.model_id,
                    args.cohere_mode,
                    args.language,
                )
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
            handle.flush()
            print(
                f"[words] {index}/{len(rows)} {record['id']} "
                f"{record['duration']:.0f}s words={len(record['words'])}"
            )


if __name__ == "__main__":
    main()
