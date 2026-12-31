"""Test cho tool chèn nhịp nghỉ bản thật vào audio TTS."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from vienminh_pause_align import (
    _align_boundary_times,
    _energy_gaps,
    _insert_zeros,
    _real_pause_plan,
    _select_insertions,
    _text_match_ratio,
    _whisper_words,
)


def _tone(seconds: float, sample_rate: int = 24000, freq: float = 150.0) -> np.ndarray:
    t = np.arange(round(seconds * sample_rate), dtype=np.float32) / sample_rate
    return (0.3 * np.sin(2 * np.pi * freq * t)).astype(np.float32)


def _row_for_audio(audio_path: Path, durations: list[int], gaps: list[int]) -> dict:
    return {
        "id": "x", "audio_path": str(audio_path), "frame_range": [0, sum(durations) + sum(gaps)],
        "durations": durations, "gaps": gaps,
        "syllables": [{"raw": f"s{i}"} for i in range(len(durations))],
    }


def test_ke_hoach_nhip_that_theo_manifest_va_audio(tmp_path):
    sr = 24000
    frame = 47  # 0.501 s
    n = 10
    durations = [frame] * n
    gap_at = 5
    gaps = [0] * n
    gaps[gap_at] = 30  # 0.32 s; tiếng chiếm >90% frame để p90 năng lượng là tiếng
    parts = []
    for i in range(n):
        parts.append(_tone(frame * 256 / sr))
        parts.append(np.zeros(int(gaps[i]) * 256, dtype=np.float32))
    audio = np.concatenate(parts).astype(np.float32)
    wav = tmp_path / "real.wav"
    sf.write(str(wav), audio, sr, subtype="PCM_16")
    row = _row_for_audio(wav, durations, gaps)
    plan = _real_pause_plan(row, min_pause_s=0.10, max_pause_s=1.25)
    assert len(plan) == 1
    assert plan[0]["index"] == gap_at
    assert 0.2 < plan[0]["desired_s"] < 0.5
    capped = _real_pause_plan(row, min_pause_s=0.10, max_pause_s=0.2)
    assert capped and capped[0]["desired_s"] <= 0.2
    # Khoảng lặng 0.08 s trong manifest không được coi là nhịp nghỉ thật.
    row_short = _row_for_audio(wav, durations, [0] * gap_at + [8] + [0] * (n - gap_at - 1))
    assert _real_pause_plan(row_short, min_pause_s=0.10) == []


def test_gap_nang_luong_bo_qua_khoang_lang_ngan():
    sr = 24000
    x = np.concatenate([_tone(0.8), np.zeros(round(0.12 * sr), np.float32), _tone(0.8)]).astype(np.float32)
    assert _energy_gaps(x, sr, min_gap_s=0.15) == []
    gaps = _energy_gaps(x, sr, min_gap_s=0.05)
    assert len(gaps) == 1
    assert gaps[0]["start_sample"] <= gaps[0]["end_sample"]


def test_chon_gap_gan_bien_va_khong_dung_lai():
    raw = [
        {"start_sample": 100, "end_sample": 300, "start_s": 0.10, "end_s": 0.30, "dur_s": 0.20},
        {"start_sample": 500, "end_sample": 600, "start_s": 1.20, "end_s": 1.40, "dur_s": 0.20},
    ]
    cands = [
        {"index": 0, "syllable": "a", "desired_s": 0.80, "boundary_s": 0.22},
        {"index": 1, "syllable": "b", "desired_s": 0.50, "boundary_s": 0.28},  # trùng gap 0
        {"index": 2, "syllable": "c", "desired_s": 0.40, "boundary_s": 1.35},
    ]
    selected = _select_insertions(raw, cands, tolerance_s=0.5)
    assert len(selected) == 2
    assert {item["index"] for item in selected} == {0, 2}
    assert abs(selected[0]["added_s"] - 0.60) < 1e-6
    assert abs(selected[1]["added_s"] - 0.20) < 1e-6
    # Biên quá xa mọi gap thì bỏ.
    far = [{"index": 0, "syllable": "a", "desired_s": 0.4, "boundary_s": 9.0}]
    assert _select_insertions(raw, far, tolerance_s=0.5) == []


def test_chen_zero_vao_dau_gap_giu_nguyen_do_dai():
    sr = 1000
    x = np.ones(1000, dtype=np.float32)
    items = [
        {"tts_gap_start_sample": 200, "added_s": 0.500},
        {"tts_gap_start_sample": 700, "added_s": 0.250},
        {"tts_gap_start_sample": 100, "added_s": 0.0},
    ]
    y, added = _insert_zeros(x, sr, items)
    assert len(y) == 1000 + 750
    assert abs(added - 0.75) < 1e-6
    assert np.all(y[200:700] == 0.0)
    assert np.all(y[1200:1450] == 0.0)


def test_can_boundary_times_theo_whisper_co_tu_sai():
    text = ["Hôm", "nay", "đó", "là", "buổi"]
    hyp = [
        {"word": "Hôm", "start": 0.0, "end": 0.4},
        {"word": "nay,", "start": 0.4, "end": 0.8},
        {"word": "đó", "start": 0.9, "end": 1.2},
        {"word": "buổi", "start": 1.7, "end": 2.0},
    ]
    times = _align_boundary_times(text, hyp)
    assert times[0] == 0.4 and times[1] == 0.8
    assert abs(times[2] - 1.2) < 1e-9
    assert times[3] > 1.2 and times[3] < 1.7  # "là" bị thiếu ⇒ nội suy
    assert times[4] == 2.0
    assert _align_boundary_times(["a"], []) == [0.0]


def test_ty_le_khop_tu_dung_chon_transcript():
    hyp = [
        {"word": "Hôm", "start": 0.0, "end": 0.4},
        {"word": "nay,", "start": 0.4, "end": 0.8},
        {"word": "khác", "start": 0.8, "end": 1.0},
    ]
    assert abs(_text_match_ratio(["Hôm", "nay", "đó"], hyp) - 2 / 3) < 1e-9
    assert _text_match_ratio([], hyp) == 0.0


def test_cli_help_khong_can_load_whisper():
    repo = Path(__file__).resolve().parents[1]
    res = subprocess.run(
        [sys.executable, "tools/vienminh_pause_align.py", "--help"],
        cwd=repo, capture_output=True, text=True, check=False,
    )
    assert res.returncode == 0, res.stderr
    assert "--max-pause-s" in res.stdout
    assert "--min-real-pause-s" in res.stdout
    assert "--max-new-tokens" in res.stdout


def test_whisper_words_truyen_tran_token_giai_ma():
    calls: list[dict] = []

    class FakeModel:
        def transcribe(self, audio, **kwargs):
            calls.append(kwargs)
            segment = SimpleNamespace(words=[SimpleNamespace(start=0.0, end=0.5, word="a")])
            return [segment], None

    words = _whisper_words(
        np.zeros(16000, dtype=np.float32), 16000, "a", "small", FakeModel(),
        max_new_tokens=96,
    )
    assert words == [{"start": 0.0, "end": 0.5, "word": "a"}]
    assert calls[0]["max_new_tokens"] == 96
    assert calls[0]["beam_size"] == 5
    assert calls[0]["language"] == "vi"
