"""Test công thức F1/AP của `tools/vienminh_pause_probe.py`."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(_ROOT / "tools"))

from vienminh_pause_probe import _ap, _f1


def test_f1_va_ap_khop_nhan_tao():
    scores = np.array([0.9, 0.8, 0.4, 0.3])
    labels = np.array([True, False, True, False])
    row = _f1(scores, labels, 0.5)
    assert (row["tp"], row["fp"], row["fn"]) == (1, 1, 1)
    assert row["precision"] == 0.5 and row["recall"] == 0.5 and row["f1"] == 0.5
    # AP: dương ở hạng 1 và 3 ⇒ (1/1 + 2/3)/2 = 5/6
    assert _ap(scores, labels) == pytest.approx(5 / 6)
    assert _ap(scores, np.zeros(4, dtype=bool)) == 0.0
