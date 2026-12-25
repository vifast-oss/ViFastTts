"""Test công cụ sửa nhãn ranh giới segment Viên Minh."""

import argparse
import json
import wave
from pathlib import Path

from tools.vienminh_fix_labels import (
    cap_audio_end,
    clean_geometry,
    compute_parent_changes,
    content_corpus,
    corrected_text_and_syllables,
    decide_parent,
    drop_ids_cli,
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
        "lead_frames": 0,
        "frame_range": [0, 38],
        "seg_durations": [[2, 0, 5, 3], [4, 0, 10, 6]],
    }
    assert validate_rows([good])["bad"] == []
    bad = {**good, "seg_durations": [[2, 0, 5, 3], [4, 0, 9, 6]]}
    assert validate_rows([bad])["bad"]
    # Row segment phải bắt đầu đúng âm tiết đầu (lead_frames == 0).
    lead_bad = {**good, "lead_frames": 2, "frame_range": [0, 40]}
    assert any("lead_frames" in item for item in validate_rows([lead_bad])["bad"])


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


def test_clean_geometry_cat_gap_duoi_va_loai_gap_giua() -> None:
    base = {
        "id": "s",
        "syllables": [{}, {}],
        "durations": [20, 20],
        "gaps": [5, 80],
        "lead_frames": 0,
        "frame_range": [0, 125],
        "seg_durations": [[10, 0, 8, 2], [10, 0, 8, 2]],
    }
    rows, report = clean_geometry([base])
    assert report["capped_tail"] == 1
    assert rows[0]["gaps"] == [5, 60]
    assert rows[0]["frame_range"] == [0, 105]
    assert sum(rows[0]["durations"]) + sum(rows[0]["gaps"]) == 105
    internal = {**base, "gaps": [70, 5], "frame_range": [0, 95]}
    rows, report = clean_geometry([internal])
    assert rows == []
    assert report["dropped"]["long_internal_gap"]["ids"] == ["s"]
    short = {**base, "durations": [5, 5], "gaps": [1, 1], "frame_range": [0, 12],
             "seg_durations": [[3, 0, 1, 1], [3, 0, 1, 1]]}
    rows, report = clean_geometry([short])
    assert rows == []
    assert report["dropped"]["short"]["ids"] == ["s"]


def test_cap_audio_end_cat_gap_cuoi_theo_do_dai_audio(tmp_path: Path) -> None:
    audio = tmp_path / "a.wav"
    with wave.open(str(audio), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(24000)
        handle.writeframes(b"\x00\x00" * (256 * 74))
    row = {
        "id": "s",
        "audio_path": str(audio),
        "syllables": [{}, {}],
        "durations": [20, 20],
        "gaps": [5, 34],
        "lead_frames": 0,
        "frame_range": [0, 79],
        "seg_durations": [[10, 0, 8, 2], [10, 0, 8, 2]],
    }
    rows, report = cap_audio_end([row])
    assert report["capped_audio_end"] == ["s"]
    assert rows[0]["gaps"] == [5, 30]
    assert rows[0]["frame_range"] == [0, 75]
    assert rows[0]["durations"] == [20, 20]
    assert sum(rows[0]["durations"]) + sum(rows[0]["gaps"]) == 75
    too_long = {**row, "durations": [20, 54], "gaps": [5, 2], "frame_range": [0, 81]}
    rows, report = cap_audio_end([too_long])
    assert rows == []
    assert report["dropped_audio_end"] == ["s"]


def test_drop_ids_loai_row_va_dong_bo_nr95(tmp_path: Path) -> None:
    rows = [
        {"id": "a", "syllables": [{}, {}], "durations": [10, 10], "gaps": [5, 5],
         "lead_frames": 0, "frame_range": [0, 30], "seg_durations": [[4, 0, 3, 3], [5, 0, 3, 2]]},
        {"id": "b", "syllables": [{}, {}], "durations": [10, 10], "gaps": [5, 5],
         "lead_frames": 0, "frame_range": [0, 30], "seg_durations": [[4, 0, 3, 3], [5, 0, 3, 2]]},
    ]
    manifest = tmp_path / "raw.jsonl"
    nr95 = tmp_path / "nr95.jsonl"
    drop = tmp_path / "drop.json"
    report = tmp_path / "report.json"
    manifest.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    nr95.write_text("".join(json.dumps({**row, "audio_path": "nr95.wav"}) + "\n" for row in rows), encoding="utf-8")
    drop.write_text(json.dumps(["b"]), encoding="utf-8")
    args = argparse.Namespace(
        manifest=manifest, out_manifest=manifest, drop_list=drop,
        nr95_manifest=nr95, report=report,
    )
    drop_ids_cli(args)
    kept = [json.loads(line) for line in manifest.read_text(encoding="utf-8").splitlines()]
    kept_nr = [json.loads(line) for line in nr95.read_text(encoding="utf-8").splitlines()]
    assert [row["id"] for row in kept] == ["a"]
    assert [row["id"] for row in kept_nr] == ["a"]
    assert json.loads(report.read_text(encoding="utf-8"))["dropped"] == 1


def test_content_corpus_ap_dung_nhieu_thay_the_cung_row(tmp_path: Path) -> None:
    from dataclasses import asdict

    import soundfile as sf

    from vifasttts.frontend.pipeline import parse_text

    parent_wav = tmp_path / "parent.wav"
    sf.write(parent_wav, [0.0] * 2048, 24000, subtype="PCM_16")
    row = {
        "id": "s", "parent": "p", "frame_range": [0, 4],
        "text": "bạn ngã ảo tượng",
        "syllables": [asdict(item) for item in parse_text("bạn ngã ảo tượng")],
    }
    parent = {"id": "p", "audio_path": str(parent_wav)}
    manifest = tmp_path / "manifest.jsonl"
    parent_manifest = tmp_path / "parents.jsonl"
    manifest.write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
    parent_manifest.write_text(json.dumps(parent, ensure_ascii=False) + "\n", encoding="utf-8")
    fixes = tmp_path / "fixes.jsonl"
    fixes.write_text(
        json.dumps({"id": "s", "old": "bạn ngã", "new": "bản ngã"}) + "\n"
        + json.dumps({"id": "s", "old": "ảo tượng", "new": "ảo tưởng"}) + "\n",
        encoding="utf-8",
    )
    args = argparse.Namespace(
        fixes=fixes, manifest=manifest, parent_manifest=parent_manifest,
        out_dir=tmp_path / "out",
    )
    content_corpus(args)
    plan = json.loads((tmp_path / "out" / "content_plan.json").read_text(encoding="utf-8"))
    assert len(plan) == 1
    assert plan[0]["new_text"] == "bản ngã ảo tưởng"
    assert len(plan[0]["syllables"]) == 4
    assert (tmp_path / "out" / "corpus" / "s.wav").exists()
