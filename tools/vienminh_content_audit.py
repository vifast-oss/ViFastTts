"""So nhãn caption với một/nhiều ASR để rà lỗi nội dung cần người duyệt.

Không tự sửa nhãn. Mục tiêu: gom các row có khác biệt **không phải** hư từ/filler
(ờ, à, cái, đó, là, mà, thì...) và xếp theo:
- `agree_alt`: số model ASR cùng cho một phương án khác nhãn;
- `content_ops`: các thay thế/thêm/bớt token nội dung;
- `char_ratio`: độ giống chuỗi đã chuẩn hoá.

Chuẩn hoá trước khi so:
- NFC, lowercase, bỏ dấu câu;
- dồn vị trí dấu thanh kiểu `hoá`→`hóa`, `tuỳ`→`tùy`, `khoẻ`→`khỏe` (trừ `qu`);
- gộp token lặp liền kề (`mới mới`→`mới`) ở cả hai phía;
- phân loại hư từ/filler riêng, vẫn in ra trong `ops` để người duyệt quyết định.

Chạy:
  .venv/bin/python tools/vienminh_content_audit.py \
    --manifest data/vienminh/new_prepare_input_19_clean/manifests/train_dur_seg_slot4_filt_fixed.jsonl \
    --asr artifacts/label_audit/cohere_full.jsonl \
    --out artifacts/label_audit/content_candidates.jsonl \
    --summary-out artifacts/label_audit/content_candidates_summary.json
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import statistics
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

# Hư từ/filler có thể bị ASR bỏ/thêm mà không đổi nội dung.
STOP_FILLER = {
    "a", "à", "á", "ạ", "ơ", "ờ", "ớ", "ợ", "ư", "ừ", "ứ", "ự", "ừm", "hm", "hừm",
    "dạ", "vâng", "nhé", "nhỉ", "nha", "nhen", "nhá", "hả", "hử", "chớ", "ơi",
    "cái", "đó", "đấy", "ấy", "này", "kia", "nọ", "kìa", "thôi", "rồi", "mà",
    "thì", "là", "vậy", "thế", "luôn", "lại", "đi", "nữa", "chứ", "cơ",
    "đâu", "sao", "nào", "gì", "nó", "ông", "bà", "đây",
}
TONE_MARKS = {"\u0300", "\u0301", "\u0309", "\u0303", "\u0323"}
VOWELS = set("aeiouyăâêôơư")
PUNCT_RE = re.compile(r"[^0-9a-zà-ỹđ\s]", re.IGNORECASE)


def _canonical_syllable(syllable: str) -> str:
    """Chuẩn hoá vị trí dấu thanh kiểu cũ→mới cho vần mở oa/oe/uy (không đụng qu-)."""
    if syllable.startswith("qu") or len(syllable) < 3:
        return syllable
    decomposed = list(unicodedata.normalize("NFD", syllable))
    if decomposed[-1] not in TONE_MARKS:
        return syllable
    # Tách base cuối trước dấu thanh: [..., base1, base2, tone]
    bases = decomposed[:-1]
    if len(bases) < 2:
        return syllable
    first, second = bases[-2], bases[-1]
    if first in {"o", "u"} and second in {"a", "e", "y"}:
        if len(bases) >= 3 and bases[-3].lower() == "q" and first == "u":
            return syllable
        if all((char.isalpha() or char.isdigit() or char in "đ") for char in bases):
            return unicodedata.normalize(
                "NFC", "".join(bases[:-2]) + first + decomposed[-1] + second
            )
    return syllable


def normalize_text(text: str) -> str:
    """NFC + lowercase + bỏ dấu câu; giữ dấu tiếng Việt."""
    value = unicodedata.normalize("NFC", text or "").lower()
    value = PUNCT_RE.sub(" ", value)
    pieces = []
    for raw in value.split():
        pieces.append("".join(_canonical_syllable(part) for part in raw.split("-")))
    return re.sub(r"\s+", " ", " ".join(pieces)).strip()


def tokenize(text: str) -> list[str]:
    """Token đã chuẩn hoá, gộp token lặp liền kề (stutter)."""
    tokens: list[str] = []
    for token in normalize_text(text).split():
        if tokens and token == tokens[-1]:
            continue
        tokens.append(token)
    return tokens


def _is_stop(token: str) -> bool:
    return token in STOP_FILLER


def alignment_ops(label_tokens: list[str], asr_tokens: list[str]) -> list[dict[str, Any]]:
    """Các đoạn khác nhau giữa nhãn và ASR ở mức token."""
    matcher = difflib.SequenceMatcher(None, label_tokens, asr_tokens, autojunk=False)
    ops: list[dict[str, Any]] = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        old_tokens = label_tokens[i1:i2]
        new_tokens = asr_tokens[j1:j2]
        content_old = any(not _is_stop(token) for token in old_tokens)
        content_new = any(not _is_stop(token) for token in new_tokens)
        ops.append(
            {
                "type": tag,
                "label": " ".join(old_tokens),
                "asr": " ".join(new_tokens),
                "content": bool(content_old or content_new),
                "label_tokens": old_tokens,
                "asr_tokens": new_tokens,
            }
        )
    return ops


def _read_jsonl(path: str | Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines()
            if line.strip()]


def load_asr(paths: list[str]) -> tuple[dict[str, str], dict[str, list[str]]]:
    """Gộp ASR nhiều file một lượt: text chính + toàn bộ phương án theo id."""
    texts: dict[str, str] = {}
    variants: dict[str, list[str]] = defaultdict(list)
    for path in paths:
        for row in _read_jsonl(path):
            segment_id = str(row.get("id", ""))
            text = str(row.get("text") or "").strip()
            if not segment_id or not text:
                continue
            variants[segment_id].append(text)
            texts.setdefault(segment_id, text)
    return texts, dict(variants)


def _parent_context(manifest_path: Path) -> dict[str, dict[str, Any]]:
    """Nạp parent + siblings từ manifest nếu có các trường cần thiết."""
    parents: dict[str, str] = {}
    siblings: dict[str, list[dict[str, str]]] = defaultdict(list)
    parent_manifest = manifest_path.parent / "train_dur.jsonl"
    if parent_manifest.exists():
        try:
            for row in _read_jsonl(parent_manifest):
                parents[str(row.get("id", ""))] = str(row.get("text", ""))
        except (OSError, json.JSONDecodeError):
            parents = {}
    for row in _read_jsonl(manifest_path):
        siblings[str(row.get("parent", ""))].append(
            {"id": str(row["id"]), "text": str(row.get("text", ""))}
        )
    for items in siblings.values():
        items.sort(key=lambda item: item["id"])
    return {"parents": parents, "siblings": siblings}


def audit(
    manifest_path: Path, asr_paths: list[str], *, min_agree: int = 1
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    rows = _read_jsonl(manifest_path)
    asr_by_id, variants_by_id = load_asr(asr_paths)
    context = _parent_context(manifest_path)
    candidates: list[dict[str, Any]] = []
    stats: Counter[str] = Counter()
    wer_values: list[float] = []
    per_model_missing = 0
    for row in rows:
        segment_id = str(row["id"])
        asr_raw = asr_by_id.get(segment_id)
        if not asr_raw:
            per_model_missing += 1
            continue
        label = str(row.get("text", ""))
        label_tokens = tokenize(label)
        asr_tokens = tokenize(asr_raw)
        if not label_tokens or not asr_tokens:
            stats["empty"] += 1
            continue
        matcher = difflib.SequenceMatcher(None, label_tokens, asr_tokens, autojunk=False)
        same = sum(block.size for block in matcher.get_matching_blocks())
        wer = 1.0 - same / max(1, len(label_tokens))
        wer_values.append(wer)
        if label_tokens == asr_tokens:
            stats["equal_norm"] += 1
            continue
        stats["different_norm"] += 1
        ops = alignment_ops(label_tokens, asr_tokens)
        content_ops = [op for op in ops if op["content"]]
        if not content_ops:
            stats["filler_only_diff"] += 1
            continue
        stats["content_diff"] += 1
        # Gom nhóm phương án ASR theo chuỗi đã chuẩn hoá (cohere/eliana/qwen...).
        alt_groups: Counter[str] = Counter()
        for other in variants_by_id.get(segment_id, []):
            other_norm = normalize_text(other)
            if other_norm != normalize_text(label):
                alt_groups[other_norm] += 1
        consensus_alt = ""
        agree_alt = 0
        if alt_groups:
            consensus_alt, agree_alt = alt_groups.most_common(1)[0]
        if agree_alt < min_agree and len(asr_paths) > 1:
            stats["below_min_agree"] += 1
            continue
        parent = str(row.get("parent", ""))
        article = {
            "id": segment_id,
            "parent": parent,
            "caption": label,
            "asr": asr_raw,
            "asr_norm": " ".join(asr_tokens),
            "wer": round(wer, 4),
            "char_ratio": round(
                difflib.SequenceMatcher(None, normalize_text(label), normalize_text(asr_raw),
                                        autojunk=False).ratio(),
                4,
            ),
            "ops": ops,
            "content_ops": content_ops,
            "content_n": len(content_ops),
            "agree_alt": agree_alt,
            "consensus_alt": consensus_alt,
            "n_models": len(asr_paths),
            "parent_text": context["parents"].get(parent, ""),
            "siblings": context["siblings"].get(parent, []),
        }
        if agree_alt >= 2:
            stats["content_diff_agree2"] += 1
        if agree_alt >= 3:
            stats["content_diff_agree3"] += 1
        if len(asr_paths) == 1 and agree_alt == 1:
            stats["single_model_content_diff"] += 1
        candidates.append(article)
    summary = {
        "manifest": str(manifest_path),
        "asr_files": [str(path) for path in asr_paths],
        "rows_manifest": len(rows),
        "rows_missing_asr": per_model_missing,
        "counts": dict(stats),
        "wer_token": {
            "n": len(wer_values),
            "mean": round(statistics.mean(wer_values), 4) if wer_values else None,
            "median": round(statistics.median(wer_values), 4) if wer_values else None,
            "p90": round(sorted(wer_values)[int(len(wer_values) * 0.9)], 4) if wer_values else None,
        },
    }
    return candidates, summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--asr", action="append", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--summary-out", type=Path, required=True)
    parser.add_argument("--min-agree", type=int, default=1)
    args = parser.parse_args()
    candidates, summary = audit(args.manifest, args.asr, min_agree=args.min_agree)
    candidates.sort(key=lambda item: (-item["agree_alt"], -item["content_n"], -item["char_ratio"]))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in candidates),
        encoding="utf-8",
    )
    args.summary_out.parent.mkdir(parents=True, exist_ok=True)
    args.summary_out.write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(summary["counts"], ensure_ascii=False))
    print(f"content candidates: {len(candidates)} → {args.out}")


if __name__ == "__main__":
    main()
