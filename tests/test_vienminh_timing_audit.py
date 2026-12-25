"""Test audit timing manifest Viên Minh."""

from tools.vienminh_timing_audit import manifest_checks


def _row(**overrides):
    row = {
        "id": "s",
        "syllables": [{}, {}],
        "durations": [10, 20],
        "gaps": [5, 3],
        "lead_frames": 0,
        "frame_range": [0, 38],
        "seg_durations": [[2, 0, 5, 3], [4, 0, 10, 6]],
    }
    row.update(overrides)
    return row


def test_manifest_checks_sach_va_bat_lead_gap_ngan() -> None:
    clean = manifest_checks([_row(), _row(id="t")])
    assert clean["failures"] == {}
    assert clean["rows"] == 2
    assert clean["onset_ratio"]["mean"] is not None
    lead = manifest_checks([_row(lead_frames=2)])
    assert lead["failures"]["lead_nonzero"] == 1
    long_gap = manifest_checks([_row(gaps=[5, 61], frame_range=[0, 96])])
    assert long_gap["failures"]["gap_gt_max"] == 1
    short = manifest_checks([_row(frame_range=[0, 10])])
    assert short["failures"]["too_short"] == 1
