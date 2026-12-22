"""Gộp các transcript của pilot ASR thành bảng so sánh + mức đồng thuận.

Không phải ground truth: chỉ giúp nhìn nhanh clip nào các model bất đồng với nhau
và/hoặc bất đồng với caption. Quyết định cuối phải kèm MFA/nghe tay.

Chạy:
    .venv/bin/python tools/asr_pilot_aggregate.py \
        --sample artifacts/asr_pilot/sample.jsonl \
        --transcripts artifacts/asr_pilot/transcripts/*.jsonl \
        --out artifacts/asr_pilot/compare.md
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

try:
    from tools.asr_crosscheck import normalize_text, word_error_rate
except ModuleNotFoundError:  # chạy trực tiếp `python tools/asr_pilot_aggregate.py`
    from asr_crosscheck import normalize_text, word_error_rate


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample", default="artifacts/asr_pilot/sample.jsonl")
    parser.add_argument("--transcripts", nargs="+", required=True)
    parser.add_argument("--out", default="artifacts/asr_pilot/compare.md")
    parser.add_argument("--max-rows", type=int, default=0)
    args = parser.parse_args()

    sample = read_jsonl(Path(args.sample))
    models: list[str] = []
    by_model: dict[str, dict[str, dict[str, Any]]] = {}
    for path_str in args.transcripts:
        path = Path(path_str)
        rows = read_jsonl(path)
        if not rows:
            print(f"[agg] bỏ qua {path}: rỗng")
            continue
        first = rows[0]
        label = f"{first['family']}:{first['variant']}"
        if label in by_model:
            label = f"{label}:{path.stem}"
        by_model[label] = {r["id"]: r for r in rows}
        models.append(label)

    if not models:
        raise SystemExit("Không có transcript nào")

    # Bảng WER trung bình: hàng = model, cột = caption / các model khác.
    means: dict[str, dict[str, float]] = {}
    for label, rows in by_model.items():
        row_means: dict[str, float] = {}
        for row in sample:
            cap = row.get("text_norm", "")
            rec = rows.get(row["id"])
            if rec is None:
                continue
            hyp = rec.get("text", "")
            row_means.setdefault("__caption__", 0.0)
            row_means["__caption__"] += word_error_rate(cap, hyp)
        n = sum(1 for row in sample if row["id"] in rows)
        means[label] = {k: round(v / max(n, 1), 4) for k, v in row_means.items()}
        means[label]["__n__"] = float(n)
    for i, label_a in enumerate(models):
        for label_b in models[i + 1 :]:
            total = 0.0
            n = 0
            for row in sample:
                ra = by_model[label_a].get(row["id"])
                rb = by_model[label_b].get(row["id"])
                if ra is None or rb is None:
                    continue
                total += word_error_rate(ra.get("text", ""), rb.get("text", ""))
                n += 1
            means[label_a][label_b] = round(total / max(n, 1), 4)
            means[label_b][label_a] = round(total / max(n, 1), 4)

    # Clip mà mọi model đều khác caption (WER > 0) hoặc model bất đồng nhau.
    disagreements: list[dict[str, Any]] = []
    for row in sample:
        cid = row["id"]
        recs = {label: by_model[label].get(cid) for label in models}
        present = {k: v for k, v in recs.items() if v is not None}
        if not present:
            continue
        cap = row.get("text_norm", "")
        wer_cap = {k: word_error_rate(cap, v.get("text", "")) for k, v in present.items()}
        any_empty = any(not v.get("text", "").strip() for v in present.values())
        structural = len({normalize_text(v.get("text", "")) for v in present.values()}) > 1
        if (all(w > 0 for w in wer_cap.values()) and len(present) > 1) or any_empty or structural:
            disagreements.append({"row": row, "recs": present, "wer_cap": wer_cap})

    lines = [
        "# Pilot ASR — so sánh",
        "",
        f"- Số clip: {len(sample)}",
        f"- Model: {', '.join(models)}",
        "- `caption` là YouTube, không phải ground truth.",
        "",
        "## WER trung bình so với caption",
        "",
        "| model | n | WER vs caption |",
        "| --- | ---: | ---: |",
    ]
    for label in models:
        m = means[label]
        lines.append(f"| {label} | {int(m.get('__n__', 0))} | {m.get('__caption__', 0):.4f} |")

    lines += ["", "## Bất đồng từng cặp (WER trung bình)", "", "| | " + " | ".join(models) + " |"]
    lines.append("| --- |" + " ---: |" * len(models))
    for label_a in models:
        cells = [f"{means[label_a].get(label_b, 0):.4f}" for label_b in models]
        lines.append(f"| {label_a} | " + " | ".join(cells) + " |")

    lines += [
        "",
        f"## Clip có bất đồng ({len(disagreements)})",
        "",
    ]
    rows_to_show = disagreements if not args.max_rows else disagreements[: args.max_rows]
    for item in rows_to_show:
        row = item["row"]
        lines.append(f"### {row['id']} — {row.get('video_title', '')} ({row.get('source')})")
        lines.append(f"- caption: {row.get('text_norm', '')}")
        for label, rec in item["recs"].items():
            lines.append(
                f"- {label} (WER {item['wer_cap'][label]:.3f}): {rec.get('text', '')}"
            )
        if row.get("source") == "dropped_text":
            lines.append(f"- flags caption: {row.get('flags')}")
        lines.append("")

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[agg] đã ghi {out_path} ({len(disagreements)} clip bất đồng)")
    print(json.dumps(means, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
