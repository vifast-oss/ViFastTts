from tools.vienminh_merge_asr import merge_rows


def test_merge_thay_row_cung_id_va_them_id_moi():
    base = [{"id": "a", "v": 1}, {"id": "b", "v": 1}]
    replacement = [{"id": "b", "v": 2}, {"id": "c", "v": 3}]
    merged = merge_rows(base, replacement)
    assert [row["id"] for row in merged] == ["a", "b", "c"]
    assert merged[1]["v"] == 2
    assert merged[2]["v"] == 3
