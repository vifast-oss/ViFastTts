"""Test tool trộn clip đã chọn seed vào bộ audio gốc."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from vienminh_select_seeds import _load_plan, merge_seed_plan


def _touch_wav(path: Path, payload: bytes = b"x") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)


def test_tron_clip_chon_seed_khong_sua_bo_goc(tmp_path):
    base = tmp_path / "base"
    _touch_wav(base / "a.wav", b"goc-a")
    _touch_wav(base / "b.wav", b"goc-b")
    chosen = tmp_path / "chosen"
    _touch_wav(chosen / "a.wav", b"seed-moi-a")
    out = tmp_path / "out"
    summary = merge_seed_plan(base, out, {"a": chosen / "a.wav"})
    assert (out / "a.wav").read_bytes() == b"seed-moi-a"
    assert (out / "b.wav").read_bytes() == b"goc-b"
    assert (base / "a.wav").read_bytes() == b"goc-a"
    assert summary["replaced"] == 1 and summary["base_clips"] == 2
    saved = json.loads((out / "seed_select_summary.json").read_text(encoding="utf-8"))
    assert saved["items"][0]["id"] == "a"


def test_plan_thieu_file_hoac_id_bao_loi(tmp_path):
    base = tmp_path / "base"
    _touch_wav(base / "a.wav")
    chosen = tmp_path / "chosen"
    _touch_wav(chosen / "a.wav")
    plan_file = tmp_path / "plan.json"
    plan_file.write_text(json.dumps({"a": str(chosen / "a.wav")}), encoding="utf-8")
    assert set(_load_plan(plan_file)) == {"a"}
    plan_missing = tmp_path / "missing.json"
    plan_missing.write_text(json.dumps({"a": str(chosen / "no.wav")}), encoding="utf-8")
    with pytest.raises(FileNotFoundError):
        _load_plan(plan_missing)
    with pytest.raises(ValueError):
        merge_seed_plan(base, tmp_path / "out", {"khac": chosen / "a.wav"})


def test_cli_help():
    repo = Path(__file__).resolve().parents[1]
    res = subprocess.run(
        [sys.executable, "tools/vienminh_select_seeds.py", "--help"],
        cwd=repo, capture_output=True, text=True, check=False,
    )
    assert res.returncode == 0, res.stderr
    assert "--plan" in res.stdout
