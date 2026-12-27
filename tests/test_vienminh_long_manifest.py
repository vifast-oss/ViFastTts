"""Test ghép segment Viên Minh thành row dài cấp parent (khôi phục pause thật)."""

from __future__ import annotations

from tools.vienminh_build_long_manifest import (
    _attach_metadata,
    _split_qa_eval,
    build_long_rows,
)


def _syllable(raw: str) -> dict:
    return {"raw": raw, "normalized": raw, "abstract": {"tone": "NGANG"}}


def _segment(
    seg_id: str,
    parent: str,
    start: int,
    durations: list[int],
    gaps: list[int],
    text: str,
) -> dict:
    total = sum(durations) + sum(gaps)
    return {
        "id": seg_id,
        "parent": parent,
        "audio_path": "data/fake.wav",
        "frame_range": [start, start + total],
        "durations": durations,
        "gaps": gaps,
        "lead_frames": 0,
        "text": text,
        "syllables": [_syllable(word) for word in text.split()],
        "seg_durations": [[1, 1, 1, 1] for _ in durations],
    }


def test_merge_parent_khoi_phuc_pause_dai_giua_hai_segment() -> None:
    first = _segment("p__s00", "p", 0, [39, 39], [52, 60], "một hai")
    second = _segment("p__s01", "p", 200, [10, 10], [30, 50], "ba bốn")
    row = build_long_rows([first, second])[0][0]
    # gap sau âm tiết cuối segment 1 = 200 − (0 + 78 + 52) = 70 frame (> cap 60)
    assert row["gaps"] == [52, 70, 30, 50]
    assert row["durations"] == [39, 39, 10, 10]
    assert row["frame_range"] == [0, 300]
    assert sum(row["durations"]) + sum(row["gaps"]) == 300
    assert row["lead_frames"] == 0
    assert row["n_segments"] == 2
    assert row["text"] == "một hai ba bốn"
    assert len(row["seg_durations"]) == 4


def test_merge_parent_tu_choi_thieu_segment_khi_co_all_segments() -> None:
    first = _segment("p__s00", "p", 0, [20], [10], "một")
    second = _segment("p__s01", "p", 100, [20], [10], "hai")
    original = [first, second, _segment("p__s02", "p", 200, [20], [10], "ba")]
    rows, stats = build_long_rows([first, second], all_segment_rows=original)
    assert rows == []
    assert stats["skipped_incomplete"] == 1


def test_merge_parent_bo_qua_khi_gap_am() -> None:
    first = _segment("p__s00", "p", 0, [20], [10], "một")
    second = _segment("p__s01", "p", 10, [20], [10], "hai")
    rows, stats = build_long_rows([first, second])
    assert rows == []
    assert stats["skipped_error"] == 1


def test_attach_metadata_gan_style_theo_video() -> None:
    rows = [{"parent": "qa_0001"}, {"parent": "th_0001"}]
    chunks = [
        {"id": "qa_0001", "parent": "7kWUC2GnBeM", "source": "youtube", "video_title": "Q&A"},
        {"id": "th_0001", "parent": "13YB2BNrhhI", "source": "youtube", "video_title": "Giảng"},
    ]
    _attach_metadata(rows, chunks)
    assert rows[0]["style"] == "tra_loi"
    assert rows[0]["video"] == "7kWUC2GnBeM"
    assert rows[1]["style"] == "giang_phap"
    assert rows[1]["video_title"] == "Giảng"


def test_split_qa_eval_chi_giu_qa_va_tat_dinh() -> None:
    rows = (
        [{"id": f"qa_{index}", "video": "7kWUC2GnBeM", "style": "tra_loi"} for index in range(10)]
        + [{"id": f"th_{index}", "video": "13YB2BNrhhI", "style": "giang_phap"} for index in range(5)]
    )
    train, evaluation = _split_qa_eval(rows, 0.2, 42)
    assert len(evaluation) == 2
    assert all(row["style"] == "tra_loi" for row in evaluation)
    assert len(train) + len(evaluation) == len(rows)
    assert all(row["style"] == "giang_phap" for row in train if row["id"].startswith("th_"))
    # Cùng seed phải ra cùng tập eval.
    _, evaluation_again = _split_qa_eval(rows, 0.2, 42)
    assert [row["id"] for row in evaluation] == [row["id"] for row in evaluation_again]
