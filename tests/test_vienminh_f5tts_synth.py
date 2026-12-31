"""Test phần thuần Python của `tools/vienminh_f5tts_synth.py` (không cần model F5)."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(_ROOT / "tools"))

from vienminh_f5tts_synth import _load_rows, _speed_for_target_rate


def _manifest(tmp_path: Path) -> Path:
    p = tmp_path / "m.jsonl"
    rows = [{"id": "a", "text": "một hai ba"}, {"id": "b", "text": "bốn năm"}]
    p.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n\n", encoding="utf-8")
    return p


def test_load_rows_bo_dong_trong_va_gioi_han(tmp_path):
    p = _manifest(tmp_path)
    assert [r["id"] for r in _load_rows(p, None)] == ["a", "b"]
    assert [r["id"] for r in _load_rows(p, 1)] == ["a"]


def test_speed_theo_target_rate_tang_khi_text_dai_hon():
    common = {"ref_frames": 788, "ref_bytes": 106, "frames_per_s": 93.75, "target_rate": 2.65}
    ngan = _speed_for_target_rate("một hai ba", **common)
    dai = _speed_for_target_rate("một hai ba bốn năm sáu bảy", **common)
    assert 0.65 <= ngan <= 1.35
    assert dai > ngan
    assert dai == pytest.approx(min(1.35, max(0.65, dai)))


def test_speed_bi_kep_trong_gioi_han():
    common = {"ref_frames": 788, "ref_bytes": 106, "frames_per_s": 93.75}
    # target-rate rất nhỏ ⇒ câu phải kéo dài, speed chạm sàn
    assert _speed_for_target_rate("một hai ba", target_rate=0.01, **common) == 0.65
    # target-rate rất lớn ⇒ speed chạm trần
    assert _speed_for_target_rate("một hai ba", target_rate=1000.0, **common) == 1.35


def test_help_khong_can_import_f5_tts():
    res = subprocess.run(
        [sys.executable, str(_ROOT / "tools/vienminh_f5tts_synth.py"), "--help"],
        capture_output=True, text=True, check=False,
    )
    assert res.returncode == 0
    assert "--target-rate" in res.stdout
    assert "--ref-audio" in res.stdout
