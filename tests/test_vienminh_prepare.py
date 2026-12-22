"""Test helper thuần của `tools/vienminh_prepare.py`."""

from tools.vienminh_prepare import norm_text, percentile


def test_norm_text_chi_ghep_am_tiet_normalized() -> None:
    syllables = [
        {"normalized": "ngày", "raw": "Ngày"},
        {"normalized": "hai", "raw": "hai"},
    ]
    assert norm_text(syllables) == "ngày hai"


def test_percentile_bo_nan_va_inf() -> None:
    assert percentile([1.0, float("nan"), 3.0, float("inf")], 50) == 2.0
