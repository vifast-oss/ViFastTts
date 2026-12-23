from tools.vienminh_cut_clips import clip_bounds, cut_command


def test_lenh_ffmpeg_cat_dung_khoang_va_24k_mono():
    command = cut_command("in.opus", 1.5, 4.0, "out.wav")
    assert command[0] == "ffmpeg"
    assert command[command.index("-ss") + 1] == "1.500"
    assert command[command.index("-t") + 1] == "2.500"
    assert command[command.index("-ar") + 1] == "24000"
    assert command[command.index("-ac") + 1] == "1"


def test_clip_bounds_kep_trong_audio():
    assert clip_bounds(1.5, 4.0, 24000, 240000) == (36000, 96000)
    assert clip_bounds(-1.0, 20.0, 24000, 12000) == (0, 12000)
