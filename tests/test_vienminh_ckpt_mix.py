"""Test nội suy checkpoint acoustic của `tools/vienminh_ckpt_mix.py`."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("torch")
torch = pytest.importorskip("torch")

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(_ROOT / "tools"))

from vienminh_ckpt_mix import interpolate_state_dicts


def test_noi_suy_tensor_float_va_giu_khoa_khac():
    base = {"w": torch.tensor([1.0, 3.0]), "n": torch.tensor([2, 4]),
            "meta": {"a": 1}}
    other = {"w": torch.tensor([5.0, 7.0]), "n": torch.tensor([8, 9]),
             "meta": {"a": 2}}
    mixed = interpolate_state_dicts(base, other, 0.25)
    assert np.allclose(mixed["w"].numpy(), [2.0, 4.0])
    assert torch.equal(mixed["n"], base["n"])  # tensor không float giữ của A
    assert mixed["meta"] == {"a": 1}
    with pytest.raises(ValueError):
        interpolate_state_dicts(base, other, 1.5)
    with pytest.raises(ValueError):
        interpolate_state_dicts(base, {"w": base["w"]}, 0.5)
