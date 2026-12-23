from tools.vienminh_prepare_input import build_rows


def test_build_rows_join_tieu_de_va_manifest():
    cut = [
        {
            "id": "v_0001",
            "video": "v",
            "audio_path": "data/v.wav",
            "text": "a b",
            "syllables": [{"normalized": "a"}, {"normalized": "b"}],
        }
    ]
    official = [{"id": "v", "title": "Khóa Giảng"}]
    manifest, clips = build_rows(cut, official)
    assert manifest == [
        {
            "id": "v_0001",
            "audio_path": "data/v.wav",
            "text": "a b",
            "syllables": [{"normalized": "a"}, {"normalized": "b"}],
        }
    ]
    assert clips[0]["video_title"] == "Khóa Giảng"
    assert clips[0]["syllables"] == [{"normalized": "a"}, {"normalized": "b"}]
