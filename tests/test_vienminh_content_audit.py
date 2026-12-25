"""Test audit nội dung caption vs ASR Viên Minh."""

import json
from pathlib import Path

from tools.vienminh_content_audit import (
    alignment_ops,
    audit,
    normalize_text,
    tokenize,
)


def _jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")


def test_normalize_dong_vi_tri_dau_thanh_va_gop_lap() -> None:
    assert normalize_text("Hoá, TUỲ, khoẻ!") == "hóa tùy khỏe"
    assert normalize_text("quý, quỳ, thuỷ") == "quý quỳ thủy"
    assert tokenize("mới mới nói là là xả") == ["mới", "nói", "là", "xả"]


def test_alignment_ops_phan_biet_hu_tu_va_noi_dung() -> None:
    ops = alignment_ops(["một", "cái", "xạ"], ["một", "xả"])
    assert len(ops) == 1
    assert ops[0]["content"] is True
    assert "xạ" in ops[0]["label"] and ops[0]["asr"] == "xả"
    filler_only = alignment_ops(["một", "cái", "xạ"], ["một", "xạ"])
    assert filler_only[0]["type"] == "delete"
    assert filler_only[0]["content"] is False


def test_audit_chi_giu_candidate_co_noi_dung_va_gom_dong_thuan(tmp_path: Path) -> None:
    manifest = tmp_path / "train_dur_seg_slot4.jsonl"
    rows = [
        {"id": "a", "parent": "p", "text": "một cái xạ", "syllables": [{}, {}, {}]},
        {"id": "b", "parent": "p", "text": "và cái thế giới", "syllables": [{}, {}, {}]},
        {"id": "c", "parent": "p", "text": "đúng rồi", "syllables": [{}, {}]},
    ]
    _jsonl(manifest, rows)
    asr1 = tmp_path / "asr1.jsonl"
    asr2 = tmp_path / "asr2.jsonl"
    _jsonl(
        asr1,
        [
            {"id": "a", "text": "một xả"},
            {"id": "b", "text": "và cái thế giới"},
            {"id": "c", "text": "đúng rồi"},
        ],
    )
    _jsonl(
        asr2,
        [
            {"id": "a", "text": "một xả"},
            {"id": "b", "text": "và tiếp thế giới"},
            {"id": "c", "text": "đúng rồi"},
        ],
    )
    candidates, summary = audit(manifest, [str(asr1), str(asr2)], min_agree=2)
    by_id = {item["id"]: item for item in candidates}
    assert set(by_id) == {"a"}
    # "c" giống hệt; "b" chỉ 1/2 model đồng thuận nên bị loại bởi min_agree=2.
    assert by_id["a"]["agree_alt"] == 2
    assert by_id["a"]["consensus_alt"] == "một xả"
    assert by_id["a"]["content_ops"][0]["type"] == "replace"
    assert summary["counts"]["content_diff_agree2"] == 1
