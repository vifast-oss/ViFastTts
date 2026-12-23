from tools.asr_word_timestamps import build_record, word_list


def test_word_list_bo_qua_tu_khong_co_timestamp():
    alignment = {
        "chunks": [
            {"text": "Nam", "timestamp": (0.10, 0.40)},
            {"text": "—", "timestamp": (None, None)},
        ],
        "unaligned_words": [{"text": "mô", "index": 1}],
        "alignment_error": None,
    }
    assert word_list(alignment) == [{"text": "Nam", "start": 0.1, "end": 0.4}]


def test_build_record_du_duong_dan_va_dem_tu():
    row = {"id": "B8c_0_60", "audio_path": "/tmp/B8c_0_60.wav"}
    alignment = {
        "chunks": [{"text": "Nam", "timestamp": (0.1, 0.4)}],
        "unaligned_words": [],
        "alignment_error": None,
    }
    record = build_record(
        row, "Nam", alignment, 60.0, "CohereLabs/cohere-transcribe-2.0", "verbatim", "vi"
    )
    assert record["id"] == "B8c_0_60"
    assert record["audio_path"] == "/tmp/B8c_0_60.wav"
    assert record["text"] == "Nam"
    assert record["words"] == [{"text": "Nam", "start": 0.1, "end": 0.4}]
    assert record["alignment_error"] is None


def test_parse_entries_tu_dien_phuoc_son():
    from tools.fetch_pali_dictionary import parse_entries

    html = (
        '<details class="dict-entry" id="m100155"><summary>'
        '<span class="hw" lang="pi">abbhāna</span>'
        '<span class="snip">dt. &#39;phục vị&#39;, sự phục vị.</span>'
        "</summary></details>"
    )
    rows = parse_entries(html)
    assert rows == [
        {
            "id": "100155",
            "pali": "abbhāna",
            "vi": "dt. 'phục vị', sự phục vị.",
            "source": "phuocson.org/tu-dien?sach=duc-hien",
        }
    ]
