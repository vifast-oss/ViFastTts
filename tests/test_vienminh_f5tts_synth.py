"""Test phần thuần Python của `tools/vienminh_f5tts_synth.py` (không cần model F5)."""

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

from vienminh_f5tts_synth import _expand_pauses, _load_rows, _next_speed_for_target, _trim_silence


def _manifest(tmp_path: Path) -> Path:
    p = tmp_path / "m.jsonl"
    rows = [{"id": "a", "text": "một hai ba"}, {"id": "b", "text": "bốn năm"}]
    p.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n\n", encoding="utf-8")
    return p


def test_load_rows_bo_dong_trong_va_gioi_han(tmp_path):
    p = _manifest(tmp_path)
    assert [r["id"] for r in _load_rows(p, None)] == ["a", "b"]
    assert [r["id"] for r in _load_rows(p, 1)] == ["a"]


def test_speed_luot_sau_ti_le_nghich_do_dai_va_bi_kep():
    # đo 4 s, đích 8 s ⇒ phải giảm speed còn một nửa
    assert _next_speed_for_target(1.0, 4.0, 8.0) == pytest.approx(0.5)
    assert _next_speed_for_target(0.8, 6.0, 4.0) == pytest.approx(1.2)
    # chạm sàn/trần
    assert _next_speed_for_target(1.0, 1.0, 100.0, 0.45, 1.35) == 0.45
    assert _next_speed_for_target(1.0, 100.0, 1.0, 0.45, 1.35) == 1.35


def test_cat_im_lang_dau_cuoi_va_fade():
    sr = 24000
    t = np.arange(sr) / sr
    speech = (0.3 * np.sin(2 * np.pi * 150 * t)).astype(np.float32)
    silence = np.zeros(sr * 2, dtype=np.float32)
    x = np.concatenate([silence, speech, silence])
    y, lead, tail = _trim_silence(x, sr, keep_ms=50.0)
    # giữ 50 ms mỗi đầu + thân 1 s (fade không làm mất đáng kể độ dài)
    assert len(y) / sr == pytest.approx(1.1, abs=0.03)
    assert lead == pytest.approx(2.0 - 0.05, abs=0.03)
    assert tail == pytest.approx(2.0 - 0.05, abs=0.03)
    # fade-in bắt đầu từ 0
    assert abs(float(y[0])) < 0.02


def test_cat_im_lang_giu_tieng_nho_tren_nguong():
    sr = 24000
    rng = np.random.default_rng(0)
    quiet = (0.005 * rng.normal(size=sr // 2)).astype(np.float32)  # ~-46 dB
    x = np.concatenate([np.zeros(sr // 2, dtype=np.float32), quiet])
    y, lead, _tail = _trim_silence(x, sr, keep_ms=0.0)
    # tiếng nhỏ ~-46 dB vẫn trên ngưỡng -50 dB nên không bị cắt
    assert len(y) > sr // 2
    assert lead == pytest.approx(0.5, abs=0.03)


def test_gian_pause_chi_doi_gap_va_khong_doi_tieng():
    sr = 24000
    t = np.arange(sr) / sr
    speech = (0.3 * np.sin(2 * np.pi * 150 * t)).astype(np.float32)
    # 1 s tiếng + 0,15 s lặng + 1 s tiếng + 0,02 s lặng + 1 s tiếng (gap 0,02 bị bỏ qua)
    x = np.concatenate([speech, np.zeros(int(0.15 * sr), dtype=np.float32), speech,
                        np.zeros(int(0.02 * sr), dtype=np.float32), speech])
    y, added, ngaps = _expand_pauses(x, sr, "B", min_gap_s=0.05)
    assert ngaps == 1
    # gap đo được ~0,117 s -> max(g, 0,20)+0,30 = 0,50 ⇒ thêm ~0,38 s
    assert added == pytest.approx(0.38, abs=0.04)
    assert len(y) / sr == pytest.approx(len(x) / sr + added, abs=0.02)
    # số mẫu "tiếng" (không phải zero) giữ nguyên => không cắt/chèn vào chữ
    assert int(np.count_nonzero(x)) == int(np.count_nonzero(y))


def test_gian_pause_none_tra_nguyen():
    x = np.zeros(1000, dtype=np.float32)
    y, added, ngaps = _expand_pauses(x, 24000, "none")
    assert y is x and added == 0.0 and ngaps == 0


def test_gian_pause_E_manh_hon_B():
    sr = 24000
    t = np.arange(sr) // 2 / sr
    speech = (0.3 * np.sin(2 * np.pi * 150 * t)).astype(np.float32)
    x = np.concatenate([speech, np.zeros(int(0.15 * sr), dtype=np.float32), speech])
    y_b, added_b, _ = _expand_pauses(x, sr, "B")
    y_e, added_e, _ = _expand_pauses(x, sr, "E")
    assert added_e > added_b > 0
    assert len(y_e) > len(y_b)


def test_help_khong_can_import_f5_tts():
    res = subprocess.run(
        [sys.executable, str(_ROOT / "tools/vienminh_f5tts_synth.py"), "--help"],
        capture_output=True, text=True, check=False,
    )
    assert res.returncode == 0
    assert "--target-rate" in res.stdout
    assert "--ref-audio" in res.stdout
    assert "--passes" in res.stdout
    assert "--pause-policy" in res.stdout
