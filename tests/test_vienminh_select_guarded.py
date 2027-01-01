"""Test cho luật chọn seed có cổng bảo vệ của giảng dài Viên Minh."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from vienminh_select_guarded import (
    compute_errors,
    guard_results,
    select_all,
    select_clip,
)

REAL = {"f0": 130.0, "cent": 600.0, "dur": 10.0, "slope": 500.0}


def _candidate(name: str = "cand", **overrides) -> dict:
    row = {
        "name": name, "path": f"/{name}.wav", "cer": 0.06, "wer": 0.10,
        "utmos": 2.60, "sv": 0.94, "f0": 128.0, "cent": 580.0, "dur": 9.5, "slope": 500.0,
    }
    row.update(overrides)
    return row


def _pair(incumbent_overrides: dict | None = None, candidate_overrides: dict | None = None):
    inc = _candidate("INC", **(incumbent_overrides or {}))
    cand = _candidate("new", **(candidate_overrides or {}))
    return inc, cand


def test_ung_vien_tot_hon_moi_mat_duoc_chon():
    inc, cand = _pair(candidate_overrides={"cer": 0.03, "utmos": 2.8, "sv": 0.96,
                                           "f0": 130.0, "cent": 600.0, "dur": 10.0})
    best, inc_e, cands = select_clip(REAL, inc, [cand])
    assert best["name"] == "new"
    assert cands[0]["passes"] is True
    assert inc_e["f0diff"] == pytest.approx(abs(12.0 * math.log2(128.0 / 130.0)))
    # kiểm tra lỗi F0 của ứng viên đúng bằng 0 khi trùng F0 thật
    assert cands[0]["f0diff"] == 0.0


@pytest.mark.parametrize(
    "field,value,failed_gate",
    [
        ("utmos", 2.54, "utmos"),        # giảm 0,06 > 0,05
        ("sv", 0.919, "sv"),             # giảm 0,021 > 0,02
        ("cer", 0.081, "cer"),           # tăng 0,021 > 0,02
        ("f0", 123.0, "f0"),             # lỗi 0,97 st > bản cũ 0,27 + 0,5
        ("cent", 720.0, "cent"),         # lỗi log2 0,263 > bản cũ 0,049 + 0,20
        ("dur", 8.9, "dur"),             # lỗi 1,1 s > bản cũ 0,5 + 0,5
    ],
)
def test_cong_chan_tung_mat_regression(field, value, failed_gate):
    inc, cand = _pair(candidate_overrides={field: value})
    inc_e = compute_errors(inc, REAL)
    cand_e = compute_errors(cand, REAL)
    gates = guard_results(cand_e, inc_e)
    assert gates[failed_gate] is False


def test_cong_cho_phep_dung_sat_nguong():
    # Bản cũ: F0 128 (lỗi 0,27 st), centroid 580 (lỗi 0,049), thời lượng 9,5 (lỗi 0,5).
    inc, cand = _pair(candidate_overrides={"utmos": 2.55, "sv": 0.92, "cer": 0.08,
                                           "f0": 126.0, "cent": 690.0, "dur": 9.0})
    gates = guard_results(compute_errors(cand, REAL), compute_errors(inc, REAL))
    assert gates == {"utmos": True, "sv": True, "cer": True, "f0": True, "cent": True,
                     "dur": True, "slope": True}


def test_qua_cong_nhung_te_hon_thi_giu_incumbent():
    inc, cand = _pair(candidate_overrides={"utmos": 2.57, "sv": 0.93, "cer": 0.07,
                                           "f0": 125.0, "cent": 570.0, "dur": 9.0, "slope": 400.0})
    best, inc_e, cands = select_clip(REAL, inc, [cand])
    assert cands[0]["passes"] is True
    assert best["name"] == "INC"
    assert inc_e["score"] < cands[0]["score"]


def test_slope_la_tieu_chi_xep_hang_thu_7_khi_qua_cong():
    # Các tiêu chí còn lại bằng nhau; incumbent |slope| 400 (lệch thật 0,32 oct) → ứng viên 500 (lệch 0) thắng.
    inc, cand = _pair(incumbent_overrides={"slope": 400.0}, candidate_overrides={"slope": 500.0})
    best, inc_e, cands = select_clip(REAL, inc, [cand])
    assert cands[0]["passes"] is True
    assert best["name"] == "new"
    assert inc_e["score"] > cands[0]["score"]


def test_diem_chuan_hoa_uu_tien_cai_thien_lon_hon_lo_nho_trong_cong():
    # Ứng viên tăng UTMOS 0,15 và giảm CER 0,04 nhưng SV giảm 0,015 (vẫn qua cổng 0,02),
    # F0/centroid/thời lượng xấu hơn nhẹ trong ngưỡng → tổng sai số chuẩn hoá thấp hơn incumbent.
    inc, cand = _pair(
        incumbent_overrides={"utmos": 2.70, "sv": 0.96, "cer": 0.08, "f0": 129.0,
                             "cent": 600.0, "dur": 10.0, "slope": 500.0},
        candidate_overrides={"utmos": 2.85, "sv": 0.945, "cer": 0.04, "f0": 127.0,
                             "cent": 560.0, "dur": 9.6, "slope": 500.0},
    )
    best, inc_e, cands = select_clip(REAL, inc, [cand])
    assert cands[0]["passes"] is True
    assert best["name"] == "new"
    assert cands[0]["score"] < inc_e["score"]


def test_khong_ung_vien_nao_qua_cong_thi_giu_incumbent():
    inc, cand = _pair(candidate_overrides={"utmos": 2.2, "cer": 0.2})
    best, _, cands = select_clip(REAL, inc, [cand])
    assert cands[0]["passes"] is False
    assert best["name"] == "INC"


def test_dong_diem_giu_incumbent_va_plan_chi_ghi_clip_doi():
    inc, cand = _pair()  # giống hệt nhau → thứ hạng bằng nhau
    best, _, _ = select_clip(REAL, inc, [cand])
    assert best["name"] == "INC"
    data = {
        "clips": [
            {"id": "a", "real": REAL, "incumbent": _candidate("INC"),
             "candidates": [_candidate("new", cer=0.03, utmos=2.8, sv=0.96)]},
            {"id": "b", "real": REAL, "incumbent": _candidate("INC"),
             "candidates": [_candidate("new", utmos=2.2, cer=0.2)]},
        ],
    }
    plan, report = select_all(data)
    assert plan == {"a": "/new.wav"}
    assert [row["chosen"] for row in report] == ["new", "INC"]


def test_trung_ten_ung_vien_bao_loi():
    inc, cand = _pair()
    with pytest.raises(ValueError, match="trùng tên"):
        select_clip(REAL, inc, [cand, cand])


def test_cong_slope_chan_do_doc_f0_sup_nhu_long0019():
    # long0019 (vòng 14): incumbent 442 cents/s (thật 977); ứng viên 164 → lỗi xấu thêm 1,43 octave.
    real = {"f0": 140.0, "cent": 610.0, "dur": 9.4, "slope": 977.4}
    inc = _candidate("INC", f0=134.4, cent=506.0, dur=9.73, slope=442.2)
    cand = _candidate("new", f0=134.7, cent=601.8, dur=8.80, slope=163.5)
    gates = guard_results(compute_errors(cand, real), compute_errors(inc, real))
    assert gates["slope"] is False


def test_cong_slope_cho_qua_khi_cai_thien_nhu_qa0120():
    # QA0120 (vòng 14): 228 → 572 cents/s, thật 550 → lỗi giảm mạnh.
    real = {"f0": 121.3, "cent": 325.5, "dur": 9.95, "slope": 550.0}
    inc = _candidate("INC", f0=115.4, cent=333.5, dur=10.08, slope=227.8)
    cand = _candidate("new", f0=118.3, cent=332.4, dur=9.86, slope=571.9)
    gates = guard_results(compute_errors(cand, real), compute_errors(inc, real))
    assert gates["slope"] is True


def test_cong_slope_cho_phep_xau_them_dung_0_5_octave():
    # inc 500 (lỗi 0), cand 500*2**0.5 ≈ 707 (lỗi đúng 0,5) → qua; 708 → trượt.
    real = {"f0": 130.0, "cent": 600.0, "dur": 10.0, "slope": 500.0}
    inc = _candidate("INC", slope=500.0)
    ok = _candidate("ok", slope=500.0 * (2.0 ** 0.5))
    bad = _candidate("bad", slope=708.0)
    inc_e = compute_errors(inc, real)
    assert guard_results(compute_errors(ok, real), inc_e)["slope"] is True
    assert guard_results(compute_errors(bad, real), inc_e)["slope"] is False


def test_thieu_slope_thi_cong_khong_chan_input_cu():
    real = {"f0": 130.0, "cent": 600.0, "dur": 10.0}
    inc = _candidate("INC")
    cand = _candidate("new", slope=0.0)
    gates = guard_results(compute_errors(cand, real), compute_errors(inc, real))
    assert gates["slope"] is None
    inc2 = {k: v for k, v in inc.items() if k != "slope"}
    cand2 = {k: v for k, v in cand.items() if k != "slope"}
    best, _, cands = select_clip(real, inc2, [cand2])
    assert cands[0]["passes"] is True
    assert best["name"] == "INC"
