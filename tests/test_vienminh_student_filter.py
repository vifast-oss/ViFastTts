"""Test lọc học viên từ kết quả diarization + marker."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


def test_student_filter(tmp_path: Path) -> None:
    clips = tmp_path / "clips.jsonl"
    clips.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in [
        {"id": "a", "text": "bình thường"},
        {"id": "b", "text": "Dạ con xin hỏi thầy"},
        {"id": "c", "text": "bình thường"},
        {"id": "d", "text": "Dạ con xin hỏi thầy"},
    ]) + "\n", encoding="utf-8")
    diar = tmp_path / "clip_other.jsonl"
    diar.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in [
        {"id": "a", "duration": 10, "other_s": 6},
        {"id": "b", "duration": 10, "other_s": 3.5},
        {"id": "c", "duration": 10, "other_s": 3.5},
        {"id": "d", "duration": 10, "other_s": 1.0},
    ]) + "\n", encoding="utf-8")
    out = tmp_path / "drop.txt"
    report = tmp_path / "report.json"
    subprocess.run(
        [sys.executable, "tools/vienminh_student_filter.py", "--diar", str(diar),
         "--clips", str(clips), "--out-drop", str(out), "--report", str(report)],
        check=True,
    )
    assert out.read_text(encoding="utf-8").split() == ["a", "b"]
    data = json.loads(report.read_text(encoding="utf-8"))
    assert data["total"] == 4 and data["dropped"] == 2
    assert data["diar"] == 1 and data["near_marker"] == 1
