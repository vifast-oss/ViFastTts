"""Test cân mức loudness của `tools/vienminh_level_match.py`."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("soundfile")
soundfile = pytest.importorskip("soundfile")

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(_ROOT / "tools"))

from vienminh_level_match import active_rms, match_file

SR = 24000


def _tone(path: Path, amplitude: float) -> Path:
    t = np.arange(int(SR * 1.0)) / SR
    x = (amplitude * np.sin(2 * np.pi * 150 * t)).astype(np.float32)
    soundfile.write(str(path), x, SR)
    return path


def test_can_muc_va_ton_trong_peak(tmp_path):
    loud = _tone(tmp_path / "loud.wav", 0.5)
    quiet = _tone(tmp_path / "quiet.wav", 0.05)
    match_file(loud, 0.05)
    match_file(quiet, 0.05)
    rl, _ = soundfile.read(str(loud))
    rq, _ = soundfile.read(str(quiet))
    assert active_rms(rl) == pytest.approx(0.05, rel=0.02)
    assert active_rms(rq) == pytest.approx(0.05, rel=0.02)
    # tín hiệu rất to, target cao vẫn không vượt trần đỉnh
    match_file(loud, 1.0, peak_ceiling=0.95)
    peak = float(np.abs(soundfile.read(str(loud))[0]).max())
    assert peak <= 0.951
