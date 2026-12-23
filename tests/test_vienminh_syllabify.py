from tools.vienminh_syllabify import syllabify_clip


def test_syllabify_them_am_tiet_va_text_norm():
    row = {"id": "x", "text": "Hôm nay trời đẹp quá."}
    out = syllabify_clip(row)
    assert out["n_syllables"] == 5
    assert out["text_norm"] == "hôm nay trời đẹp quá"
    assert out["fallback_ratio"] == 0.0
    assert out["syllables"][0]["normalized"] == "hôm"
