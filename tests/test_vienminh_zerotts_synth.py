"""Test phần thuần Python của `tools/vienminh_zerotts_synth.py` (không cần model ZeroTTS)."""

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

from vienminh_zerotts_synth import _choose_pause_policy, _load_rows, _resample_down


def test_load_rows_bo_dong_trong_va_gioi_han(tmp_path):
    p = tmp_path / "m.jsonl"
    rows = [{"id": "a", "text": "một"}, {"id": "b", "text": "hai"}]
    p.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n\n", encoding="utf-8")
    assert [r["id"] for r in _load_rows(p, None)] == ["a", "b"]
    assert [r["id"] for r in _load_rows(p, 1)] == ["a"]


def test_resample_48k_ve_24k_giu_do_dai_va_nang_luong():
    pytest.importorskip("scipy.signal")
    sr_in, sr_out = 48000, 24000
    t = np.arange(sr_in) / sr_in
    x = (0.25 * np.sin(2 * np.pi * 220 * t)).astype(np.float32)
    y = _resample_down(x, sr_in, sr_out)
    assert y.dtype == np.float32
    assert len(y) == pytest.approx(len(x) * sr_out / sr_in, abs=2)
    # bỏ 2 biên để tránh biên độ suy giảm của bộ lọc
    rms_in = float(np.sqrt(np.mean(x[1000:-1000] ** 2)))
    rms_out = float(np.sqrt(np.mean(y[500:-500] ** 2)))
    assert rms_out == pytest.approx(rms_in, rel=0.02)


def test_resample_cung_tan_so_tra_nguyen_ban():
    x = np.linspace(-0.1, 0.1, 2400, dtype=np.float32)
    assert _resample_down(x, 24000, 24000) is x


def test_chon_pause_gan_thoi_luong_dich_nhat():
    sr = 24000
    t = np.arange(sr) // 2 / sr
    speech = (0.3 * np.sin(2 * np.pi * 150 * t)).astype(np.float32)
    x = np.concatenate([speech, np.zeros(int(0.15 * sr), dtype=np.float32), speech])
    base = len(x) / sr
    # Đích ngắn hơn raw ⇒ không giãn
    _y, policy, added, _gaps = _choose_pause_policy(x, sr, base - 0.1, ["D", "B", "E"])
    assert policy == "none" and added == 0.0
    # Đích dài hơn ⇒ chọn mức giãn cho gần đích
    y, policy, added, _gaps = _choose_pause_policy(x, sr, base + 0.4, ["D", "B", "E"])
    assert policy != "none" and added > 0
    assert abs(len(y) / sr - len(x) / sr - added) < 1e-3
    # Đích dài hơn E vẫn chọn E (mức mạnh nhất)
    _y, policy, _added, _gaps = _choose_pause_policy(x, sr, base + 10.0, ["D", "B", "E"])
    assert policy == "E"


def test_help_khong_can_import_zerotts():
    res = subprocess.run(
        [sys.executable, str(_ROOT / "tools/vienminh_zerotts_synth.py"), "--help"],
        capture_output=True, text=True, check=False,
    )
    assert res.returncode == 0
    assert "--reference" in res.stdout
    assert "--voice-name" in res.stdout
    assert "--trim-silence" in res.stdout
    assert "--pause-policy" in res.stdout
    assert "--target-duration-map" in res.stdout
