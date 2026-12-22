from tools.asr_crosscheck import char_error_rate, edit_distance, normalize_text, word_error_rate


def test_normalize_text_strips_punctuation_and_case():
    assert normalize_text("  Dạ, CON kính sư ông!  ") == "dạ con kính sư ông"


def test_edit_distance_token_level():
    assert edit_distance(["a", "b", "c"], ["a", "c"]) == 1
    assert edit_distance([], ["a"]) == 1
    assert edit_distance(["a"], []) == 1


def test_wer_and_cer_on_known_pair():
    # caption sai "thấtc" -> ASR sửa "thất": một token thay thế trên 8 token.
    ref = "thì lúc đó mới thấy thấtc giác chi"
    hyp = "thì lúc đó mới thấy thất giác chi"
    assert word_error_rate(ref, hyp) == 1 / 8
    assert char_error_rate(ref, hyp) > 0


def test_wer_empty_hypothesis():
    assert word_error_rate("một hai ba", "") == 1.0
    assert word_error_rate("một hai ba", "một hai ba") == 0.0
    assert word_error_rate("", "") == 0.0
