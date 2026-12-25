"""Test gom kết quả eval Viên Minh (không chạy model)."""

from __future__ import annotations

import json
from pathlib import Path

from tools.vienminh_eval_summary import render_markdown, summarize_run


def test_summarize_run_doc_file_thieu_va_day_du(tmp_path: Path) -> None:
    assert summarize_run(tmp_path)["run_dir"] == str(tmp_path)
    (tmp_path / "tf_syl_val.json").write_text(json.dumps({
        "clips": 300, "mel_l1_z": {"mean": 0.5}, "mel_mae_db": {"mean": 7.0},
        "f0_rmse_cents_by_tone": {"NGANG": {"mean": 100.0}, "HUYEN": {"mean": 200.0}},
        "vuv_accuracy": 0.99, "duration_mae_frames": {"mean": 4.0}, "duration_mae_ms": 42.0,
    }), encoding="utf-8")
    (tmp_path / "free_holdout.json").write_text(json.dumps({
        "clips": 60, "cer": {"mean": 0.3, "median": 0.2}, "mel_l1_z": {"mean": 0.7},
        "mel_mae_db": {"mean": 10.0}, "duration_mae_frames": {"mean": 5.0},
        "length_ratio": {"mean": 0.9}, "rtf": 0.06, "pause_f1": 0.7,
    }), encoding="utf-8")
    summary = summarize_run(tmp_path)
    assert summary["tf_syl_val"]["mel_l1_z"] == 0.5
    assert summary["tf_syl_val"]["f0_rmse_cents_mean_by_tone"] == 150.0
    assert summary["free_holdout"]["cer_mean"] == 0.3
    table = render_markdown({"x": summary})
    assert "| x | 0.500 | 150.0 | 42.0 | 0.300 | 0.700 | - | - | - |" in table


def test_render_markdown_creak_nang(tmp_path: Path) -> None:
    (tmp_path / "creak.json").write_text(json.dumps({
        "clips_used": 24,
        "groups": {"NANG": {"real": {"hnr": -0.6}, "synth": {"hnr": -2.6}}},
    }), encoding="utf-8")
    summary = summarize_run(tmp_path)
    assert summary["creak"]["tones"]["NANG"]["delta"] is None
    assert "-0.60/-2.60" in render_markdown({"x": summary})
