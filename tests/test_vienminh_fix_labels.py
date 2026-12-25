"""Test công cụ sửa nhãn ranh giới segment Viên Minh."""

from tools.vienminh_fix_labels import (
    compute_parent_changes,
    corrected_text_and_syllables,
    decide_parent,
    edit_distance,
    normalize_lab,
    tokenize,
    validate_rows,
)


def _syllable(raw: str) -> dict:
    return {
        "raw": raw,
        "normalized": raw.lower(),
        "boundaries": {"word_end": True, "phrase_end": False, "sentence_end": False},
    }


def test_tokenize_bo_dau_va_d_thanh_d() -> None:
    assert tokenize("Định này, đền kia?") == ["dinh", "nay", "den", "kia"]
    assert edit_distance(["mot", "hai"], ["mot"]) == 1


def test_normalize_lab_giu_dau_tieng_viet() -> None:
    assert normalize_lab("  ĐỊNH này, ĐỀN kia! ") == "định này đền kia"


def test_compute_parent_changes_gan_lai_tu_va_tranh_chong_lan() -> None:
    parent = {"id": "p", "syllables": [_syllable("một"), _syllable("hai"), _syllable("ba"), _syllable("bốn")]}
    segments = [
        {"id": "p__s00", "text": "một hai", "frame_range": [0, 100], "syllables": parent["syllables"][:2]},
        {"id": "p__s01", "text": "ba bốn", "frame_range": [120, 220], "syllables": parent["syllables"][2:]},
    ]
    # "ba" (1.0-1.2s) có trung điểm 1.10s nằm trong segment s00 ([0, 1.066s]).
    words = [
        ("một", 0.1, 0.3),
        ("hai", 0.3, 0.5),
        ("ba", 1.0, 1.2),
        ("bốn", 1.25, 1.45),
    ]
    rows, state = compute_parent_changes(
        parent, segments, words, 0, 0.0, {"p__s00": 0, "p__s01": 2}, 300
    )
    assert state == "changed"
    by_id = {row["id"]: row for row in rows}
    assert by_id["p__s00"]["new_slice"] == [0, 1, 2]
    assert by_id["p__s01"]["new_slice"] == [3]
    assert by_id["p__s00"]["new_range"][1] == by_id["p__s01"]["new_range"][0]
    assert by_id["p__s00"]["text"] == "một hai ba"
    assert by_id["p__s01"]["old_frame_len"] == 100


def test_decide_parent_can_hai_model_va_co_cai_thien() -> None:
    row = {
        "id": "s1",
        "new_slice": [0, 1],
        "new_frame_len": 80,
        "old_text": "một",
        "text": "một hai",
    }
    good = {"c": {"s1": "một hai"}, "e": {"s1": "một hai"}}
    assert decide_parent([row], good) == (True, "accepted")
    worse = {"c": {"s1": "một hai"}, "e": {"s1": "một hai?"}}
    # "?" không thành token; model e vẫn khớp. Đổi sang model e nghe thiếu từ.
    worse = {"c": {"s1": "một hai"}, "e": {"s1": "một"}}
    assert decide_parent([row], worse) == (False, "worse")
    tie = {"c": {"s1": "một hai"}, "e": {"s1": "một hai"}}
    row_tie = {**row, "old_text": "một hai", "text": "một hai"}
    assert decide_parent([row_tie], tie) == (False, "no_gain")
    assert decide_parent([{**row, "new_slice": []}], good) == (False, "empty_segment")
    assert decide_parent([{**row, "new_frame_len": 10}], good) == (False, "short_segment")
    assert decide_parent([row], {"c": {"s1": ""}}) == (False, "no_asr")


def test_validate_rows_bat_bat_bien() -> None:
    good = {
        "id": "s",
        "syllables": [{}, {}],
        "durations": [10, 20],
        "gaps": [5, 3],
        "lead_frames": 2,
        "frame_range": [0, 40],
        "seg_durations": [[2, 0, 5, 3], [4, 0, 10, 6]],
    }
    assert validate_rows([good])["bad"] == []
    bad = {**good, "seg_durations": [[2, 0, 5, 3], [4, 0, 9, 6]]}
    assert validate_rows([bad])["bad"]


def test_decide_parent_hybrid_cohere_strong_bo_qua_eliana() -> None:
    row = {
        "id": "s1",
        "new_slice": [0, 1],
        "new_frame_len": 80,
        "old_text": "một",
        "text": "một hai",
    }
    asr = {"cohere": {"s1": "một hai"}, "eliana": {"s1": "một"}}
    assert decide_parent([row], asr, policy="hybrid", primary="cohere") == (True, "strong")


def test_decide_parent_hybrid_khong_strong_thi_can_eliana() -> None:
    row = {
        "id": "s1",
        "new_slice": [0, 1],
        "new_frame_len": 80,
        "old_text": "một hai bốn",
        "text": "một hai ba",
    }
    asr = {"cohere": {"s1": "một hai"}, "eliana": {"s1": "một hai ba"}}
    assert decide_parent([row], asr, policy="hybrid", primary="cohere") == (True, "accepted")
    missing = {"cohere": {"s1": "một hai"}}
    assert decide_parent([row], missing, policy="hybrid", primary="cohere") == (False, "no_asr")


def test_corrected_text_doi_thanh_giu_so_am_tiet() -> None:
    row = {"id": "s", "text": "mà sự đó", "syllables": [{}, {}, {}]}
    text, syllables = corrected_text_and_syllables(row, "mà sự đó", "mà sợ đó")
    assert text == "mà sợ đó"
    assert len(syllables) == 3
    assert syllables[1]["raw"] == "sợ"
