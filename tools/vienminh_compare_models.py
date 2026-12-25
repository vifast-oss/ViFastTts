#!/usr/bin/env python3
"""So nhiều model Viên Minh trên cùng câu: nền ồn/SNR + manifest cho ASR.

Profile cũ `artifacts/vienminh_models_compare.json` làm bằng script tạm đã mất;
tool này thay thế, tái lập được phép đo:
- synth cùng câu (hoặc cùng các row đầu của manifest) bằng `vifasttts synthesize`
  (cùng Vocos/engine, mặc định của CLI);
- đo đáy nền p10/p90/SNR bằng `tools/audit_noise_quality._metrics` (cùng thước với
  audit nguồn `tools/audit_noise_quality.py`);
- ghi manifest JSONL cho từng model để chạy `tools/asr_crosscheck.py` (ASR env
  riêng) so CER/WER với caption.

Ví dụ:
    python tools/vienminh_compare_models.py \
      --model "old|Viên Minh 19k|runs/acoustic_vienminh_19/resolved_config.json|runs/acoustic_vienminh_19/best.pt" \
      --model "clean|Viên Minh 19 sạch|runs/acoustic_vienminh_clean_nr95/resolved_config.json|runs/acoustic_vienminh_clean_nr95/best.pt" \
      --manifest data/vienminh/new_prepare_input_19_clean/manifests/holdout_dur_seg_slot4_nr95.jsonl \
      --clips 5 --out-dir artifacts/vienminh_models_compare_new --out artifacts/vienminh_models_compare_new.json
"""

from __future__ import annotations

import argparse
import json
import subprocess
import wave
from pathlib import Path
from typing import Any

try:
    from tools.audit_noise_quality import _metrics
except ModuleNotFoundError:  # chạy trực tiếp `python tools/...`
    from audit_noise_quality import _metrics

HOP_SECONDS = 0.01


def parse_model(spec: str) -> dict[str, str]:
    """`key|label|config|checkpoint` → dict; cấm thiếu trường/rỗng."""
    parts = [part.strip() for part in spec.split("|")]
    if len(parts) != 4 or not all(parts):
        raise ValueError("model phải dạng key|label|config|checkpoint")
    key, label, config, checkpoint = parts
    return {"key": key, "label": label, "config": config, "checkpoint": checkpoint}


def aggregate_noise(rows: list[dict[str, Any]]) -> dict[str, float]:
    """Trung bình các thước nền ồn clip; bỏ clip quá ngắn (metrics None)."""
    valid = [row for row in rows if row.get("noise")]
    if not valid:
        return {}
    keys = ("p10_db", "p90_db", "snr_p90_p10", "low_flat")
    return {
        key: round(sum(float(row["noise"][key]) for row in valid) / len(valid), 3)
        for key in keys
    } | {"clips": len(valid)}


def load_items(
    manifest: str | None, texts: list[str], clips: int, seed: int
) -> list[dict[str, str]]:
    """Lấy item {id,text}; từ --text hoặc các row đầu manifest (seed cố định)."""
    if texts:
        return [{"id": f"text_{index}", "text": text} for index, text in enumerate(texts)]
    if not manifest:
        raise ValueError("cần --text hoặc --manifest")
    rows = [json.loads(line) for line in Path(manifest).read_text(encoding="utf-8").splitlines() if line.strip()]
    if seed:
        # chọn rải đều theo seed, tránh phụ thuộc random toàn cục
        if not rows:
            return []
        step = max(1, len(rows) // max(1, clips))
        rows = [rows[(seed * 17 + index * step) % len(rows)] for index in range(clips)]
    else:
        rows = rows[:clips]
    return [{"id": str(row["id"]), "text": str(row["text"])} for row in rows]


def measure_wav(path: Path) -> dict[str, float] | None:
    """Đọc PCM WAV và chấm nền ồn bằng cùng thước audit_noise_quality."""
    with wave.open(str(path)) as handle:
        sample_rate = handle.getframerate()
        if handle.getsampwidth() != 2:
            raise ValueError(f"chỉ hỗ trợ PCM16: {path}")
        raw = handle.readframes(handle.getnframes())
    import numpy as np

    samples = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    return _metrics(samples, sample_rate)


def synthesize(
    config: str, checkpoint: str, text: str, output: Path, device: str, speed: float = 1.0
) -> None:
    """Gọi CLI synth (giữ cùng mặc định engine cho mọi model)."""
    output.parent.mkdir(parents=True, exist_ok=True)
    command = [
        ".venv/bin/vifasttts", "synthesize",
        "--config", config, "--checkpoint", checkpoint,
        "--text", text, "--output", str(output), "--device", device,
        "--speed", str(speed),
        # giống TtsEngine của trang so sánh: chỉ peak-normalize −3 dB, không LUFS
        "--peak-normalize", "--target-lufs", "0",
    ]
    subprocess.run(command, check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--model", action="append", required=True, help="key|label|config|checkpoint")
    parser.add_argument("--manifest", help="JSONL lấy text (mặc định 5 row đầu)")
    parser.add_argument("--text", action="append", default=[], help="câu cần synth (lặp lại được)")
    parser.add_argument("--clips", type=int, default=5)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--speed", type=float, default=1.0)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--skip-existing", action="store_true")
    args = parser.parse_args()

    models = [parse_model(spec) for spec in args.model]
    items = load_items(args.manifest, args.text, args.clips, args.seed)
    out_dir = Path(args.out_dir)
    report: dict[str, Any] = {"items": items, "models": {}}
    for model in models:
        key = model["key"]
        rows: list[dict[str, Any]] = []
        manifest_rows: list[dict[str, Any]] = []
        model_dir = out_dir / key
        for item in items:
            wav = model_dir / f"{item['id']}.wav"
            if not (args.skip_existing and wav.exists()):
                synthesize(model["config"], model["checkpoint"], item["text"], wav, args.device, args.speed)
            with wave.open(str(wav)) as handle:
                duration = handle.getnframes() / handle.getframerate()
            noise = measure_wav(wav)
            rows.append({"id": item["id"], "text": item["text"], "wav": str(wav), "duration": round(duration, 3), "noise": noise})
            manifest_rows.append({
                "id": item["id"], "audio_path": str(wav.resolve()),
                "duration": round(duration, 3), "text": item["text"],
                "text_norm": item["text"], "source": "synth",
            })
        asr_manifest = model_dir / "asr_input.jsonl"
        asr_manifest.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in manifest_rows), encoding="utf-8")
        report["models"][key] = {
            "label": model["label"], "config": model["config"], "checkpoint": model["checkpoint"],
            "clips": rows, "mean": aggregate_noise(rows), "asr_manifest": str(asr_manifest),
        }
        print(f"[compare] {key}: {report['models'][key]['mean']}")
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"Đã ghi {args.out}")


if __name__ == "__main__":
    main()
