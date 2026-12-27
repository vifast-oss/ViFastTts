"""Test các hàm thống kê của công cụ audit tự nhiên Viên Minh."""

from __future__ import annotations

import numpy as np

from tools.vienminh_naturalness_audit import _diff_ci, _f0_metrics, _spectral_brightness, summarize


def test_f0_metrics_voiced_ratio_va_bien_do() -> None:
    f0 = np.array([100.0] * 12 + [0.0] * 8, dtype=np.float32)
    vuv = np.array([1.0] * 12 + [0.0] * 8, dtype=np.float32)
    metrics = _f0_metrics(f0, vuv)
    assert metrics["f0_median_hz"] == 100.0
    assert metrics["f0_range_st"] == 0.0
    assert metrics["f0_std_st"] == 0.0
    assert metrics["f0_voiced_ratio"] == 0.6
    assert metrics["f0_abs_slope_cents_s"] < 1e-6


def test_diff_ci_tat_dinh_va_co_ci() -> None:
    values = [1.0, 2.0, 3.0, 4.0]
    first = _diff_ci(values, seed=7, rounds=100)
    second = _diff_ci(values, seed=7, rounds=100)
    assert first == second
    assert first["n"] == 4
    assert first["mean"] == 2.5
    assert first["ci95_mean"][0] <= first["mean"] <= first["ci95_mean"][1]


def test_summarize_tinh_chenh_lech_semitone_theo_cap() -> None:
    per_clip = {
        "a": {
            "real": {"f0_median_hz": 100.0, "syllables_per_s": 3.0},
            "synth": {"f0_median_hz": 200.0, "syllables_per_s": 4.0},
        },
        "b": {
            "real": {"f0_median_hz": 100.0, "syllables_per_s": 3.0},
            "synth": {"f0_median_hz": 100.0, "syllables_per_s": 3.5},
        },
    }
    result = summarize(per_clip)
    assert result["clips"] == 2
    assert result["real"]["f0_median_hz"] == 100.0
    assert result["synth"]["f0_median_hz"] == 150.0
    assert result["f0_median_higher_frac"] == 0.5
    # Một quãng tám = 12 semitone.
    semitones = result["f0_median_semitones_synth_minus_real"]
    assert semitones["mean"] == 6.0


def test_spectral_brightness_tach_tan_cao() -> None:
    sr = 24000
    time = np.arange(sr // 2) / sr
    low = np.sin(2 * np.pi * 500 * time).astype(np.float32)
    high = np.sin(2 * np.pi * 6000 * time).astype(np.float32)
    speech = np.ones(1 + len(low) // 256, dtype=bool)
    low_ratio, low_centroid = _spectral_brightness(low, sr, speech[: len(speech)])
    high_ratio, high_centroid = _spectral_brightness(high, sr, speech[: len(speech)])
    assert low_ratio is not None and high_ratio is not None
    assert low_centroid is not None and high_centroid is not None
    assert high_ratio > low_ratio + 0.5
    assert high_centroid > low_centroid * 5
