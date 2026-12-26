"""Test nạp danh sách model cho trang so sánh Viên Minh."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tools.vienminh_web_compare import MODELS, load_model_specs


def test_load_model_specs_mac_dinh_va_json(tmp_path: Path) -> None:
    assert load_model_specs() == MODELS
    path = tmp_path / "models.json"
    path.write_text(json.dumps({"models": [
        {"key": "a", "label": "A", "config": "cfg.json", "checkpoint": "a.pt"},
        {"key": "b", "label": "B", "config": "cfg.json", "checkpoint": "b.pt", "note": "ghi chú"},
    ]}), encoding="utf-8")
    specs = load_model_specs(str(path))
    assert specs[0] == ("a", "cfg.json", "a.pt", "A", "")
    assert specs[1][4] == "ghi chú"


def test_load_model_specs_tu_choi_du_hop_le(tmp_path: Path) -> None:
    path = tmp_path / "models.json"
    path.write_text(json.dumps([{"key": "a", "label": "A", "config": "c"}]), encoding="utf-8")
    with pytest.raises(ValueError, match="thiếu"):
        load_model_specs(str(path))
    path.write_text(json.dumps([
        {"key": "a", "label": "A", "config": "c", "checkpoint": "p"},
        {"key": "a", "label": "B", "config": "c", "checkpoint": "q"},
    ]), encoding="utf-8")
    with pytest.raises(ValueError, match="trùng"):
        load_model_specs(str(path))
