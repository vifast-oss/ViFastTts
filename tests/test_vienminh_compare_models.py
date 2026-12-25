"""Test tool so sánh model Viên Minh (phần thuần, không nạp model)."""

from __future__ import annotations

import pytest

from tools.vienminh_compare_models import aggregate_noise, parse_model


def test_parse_model_hop_le_va_tu_choi() -> None:
    parsed = parse_model("old|Viên Minh 19k|runs/x/resolved.json|runs/x/best.pt")
    assert parsed["key"] == "old"
    assert parsed["checkpoint"] == "runs/x/best.pt"
    with pytest.raises(ValueError):
        parse_model("old|thiếu trường")


def test_aggregate_noise_bo_clip_none_va_tinh_trung_binh() -> None:
    rows = [
        {"noise": {"p10_db": -50.0, "p90_db": -16.0, "snr_p90_p10": 34.0, "low_flat": 0.4}},
        {"noise": {"p10_db": -54.0, "p90_db": -18.0, "snr_p90_p10": 36.0, "low_flat": 0.3}},
        {"noise": None},
    ]
    assert aggregate_noise(rows) == {"p10_db": -52.0, "p90_db": -17.0, "snr_p90_p10": 35.0, "low_flat": 0.35, "clips": 2}
    assert aggregate_noise([]) == {}
