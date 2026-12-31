"""Test phần thuần Python của `tools/vienminh_vieneu_synth.py` (không cần model VieNeu)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(_ROOT / "tools"))

from vienminh_vieneu_synth import _load_rows, _resample


def test_load_rows_bo_dong_trong_va_gioi_han(tmp_path):
    p = tmp_path / "m.jsonl"
    rows = [{"id": "a", "text": "một"}, {"id": "b", "text": "hai"}]
    p.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n\n", encoding="utf-8")
    assert [r["id"] for r in _load_rows(p, None)] == ["a", "b"]
    assert [r["id"] for r in _load_rows(p, 1)] == ["a"]


def test_resample_48k_ve_24k_giu_do_dai():
    pytest.importorskip("scipy.signal")
    sr_in, sr_out = 48000, 24000
    t = np.arange(sr_in) / sr_in
    x = (0.25 * np.sin(2 * np.pi * 220 * t)).astype(np.float32)
    y = _resample(x, sr_in, sr_out)
    assert y.dtype == np.float32
    assert len(y) == pytest.approx(len(x) * sr_out / sr_in, abs=2)
    rms_in = float(np.sqrt(np.mean(x[1000:-1000] ** 2)))
    rms_out = float(np.sqrt(np.mean(y[500:-500] ** 2)))
    assert rms_out == pytest.approx(rms_in, rel=0.02)


def test_help_khong_can_import_vieneu():
    res = subprocess.run(
        [sys.executable, str(_ROOT / "tools/vienminh_vieneu_synth.py"), "--help"],
        capture_output=True, text=True, check=False,
    )
    assert res.returncode == 0
    assert "--reference" in res.stdout
    assert "--pause-policy" in res.stdout
    assert "--denoise" in res.stdout
