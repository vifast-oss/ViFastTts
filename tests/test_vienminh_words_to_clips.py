from tools.vienminh_words_to_clips import build_rows, is_chant_like, segment_words


def w(text: str, start: float, end: float) -> dict:
    return {"text": text, "start": start, "end": end}


def test_cat_o_pause_sau_target():
    words = [w("a", 0.0, 1.0), w("b", 1.1, 2.0), w("c", 2.6, 3.2)]
    segments = segment_words(words, target_seconds=1.5, max_seconds=10.0)
    assert [["a", "b"], ["c"]] == [[item["text"] for item in seg] for seg in segments]


def test_cat_khi_cham_max():
    words = [w("a", 0.0, 5.0), w("b", 5.1, 6.0), w("c", 11.0, 12.0)]
    segments = segment_words(words, target_seconds=8.0, max_seconds=10.0)
    assert [["a", "b"], ["c"]] == [[item["text"] for item in seg] for seg in segments]


def test_cat_o_dau_cau():
    words = [w("a.", 0.0, 1.0), w("b", 1.1, 2.0)]
    segments = segment_words(words, target_seconds=8.0, max_seconds=15.0, min_seconds=1.0)
    assert [["a."], ["b"]] == [[item["text"] for item in seg] for seg in segments]


def test_build_rows_tao_id_va_text():
    record = {
        "id": "video",
        "audio_path": "data/vienminh/raw_official/video.opus",
        "words": [w("a", 0.0, 0.5), w("b", 0.6, 1.2), w("c", 5.0, 6.0)],
    }
    rows = build_rows([record], target_seconds=1.0, max_seconds=10.0)
    assert rows[0]["id"] == "video_0001"
    assert rows[0]["text"] == "a b"
    assert rows[1]["id"] == "video_0002"


def test_nhan_doan_chant_va_doan_lap():
    assert is_chant_like("Nam mô tả sắc bạch vâng")
    assert is_chant_like("mặt, sắc mặt, sắc mặt, sắc mặt, sắc mặt, sắc mặt")
    assert not is_chant_like("Hôm nay trời đẹp quá")
