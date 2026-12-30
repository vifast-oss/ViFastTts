"""Test `tools/vienminh_v3_ref_shift.retune_world` — đưa F0 về target + co biên độ ngữ điệu."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(_ROOT / "tools"))

pyworld = pytest.importorskip("pyworld")
soundfile = pytest.importorskip("soundfile")

from vienminh_v3_ref_shift import _smooth_log_runs, mean_log_f0, retune_world

SR = 24000


def _tone(path: Path) -> Path:
    """Tone hài 2 s: nửa đầu 110 Hz, nửa sau 150 Hz (đủ rõ để harvest đo F0)."""
    t = np.arange(int(SR * 2)) / SR
    f0 = np.where(t < 1.0, 110.0, 150.0)
    phase = 2 * np.pi * np.cumsum(f0) / SR
    x = sum(np.sin(k * phase) / k for k in range(1, 12))
    x = (0.3 * x / np.abs(x).max()).astype(np.float32)
    soundfile.write(str(path), x, SR)
    return path


def _f0_range(path: Path) -> float:
    x, sr = soundfile.read(str(path), dtype="float64")
    f0, times = pyworld.harvest(x, sr, f0_floor=70.0, f0_ceil=400.0, frame_period=1000.0 * 256 / sr)
    f0 = pyworld.stonemask(x, f0, times, sr)
    v = f0[f0 > 0]
    return float(12.0 * np.log2(np.percentile(v, 90) / np.percentile(v, 10)))


def test_retune_world_ve_target_va_co_bien_do(tmp_path):
    src = _tone(tmp_path / "tone.wav")
    target = math.log(130.0)
    out1 = tmp_path / "k1.wav"
    out_half = tmp_path / "k05.wav"
    _src_log, dst_log = retune_world(src, out1, target, 1.0)
    assert dst_log == pytest.approx(target, abs=0.01)
    retune_world(src, out_half, target, 0.5)
    range1, range_half = _f0_range(out1), _f0_range(out_half)
    assert range1 > 3.0  # tone gốc 110→150 Hz ≈ 5,4 st
    assert range_half < 0.7 * range1  # co 0,5 ⇒ biên độ còn ~nửa
    assert mean_log_f0(out_half)[0] == pytest.approx(target, abs=0.02)


def test_smooth_log_runs_giam_doc_giu_bien_do():
    """Làm mượt trong đoạn hữu thanh: giảm tổng |Δ| nhưng giữ std; frame lặng không đổi."""
    rng = np.random.default_rng(0)
    log_values = rng.normal(size=80)
    voiced = np.ones(80, dtype=bool)
    voiced[30:35] = False
    original = log_values.copy()
    smoothed = _smooth_log_runs(log_values, voiced, 7)
    assert np.array_equal(smoothed[~voiced], original[~voiced])
    assert float(smoothed[voiced].std()) == pytest.approx(float(original[voiced].std()), rel=0.05)
    before = float(np.abs(np.diff(original[:30])).sum())
    after = float(np.abs(np.diff(smoothed[:30])).sum())
    assert after < 0.6 * before
