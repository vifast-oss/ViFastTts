from tools.vienminh_official_manifest import classify


def test_phan_loai_khoa_giang_la_thay():
    assert classify("Ngày Giảng Thứ 5 | Khóa Giảng Thiền Thứ 24 | HT. Viên Minh") == (
        "khoa_giang",
        "thay",
    )


def test_phan_loai_tra_dam_la_nhieu_nguoi():
    assert classify("Trà Đàm 3 - Tao Ngộ (Phần 2/2) | Vấn Đáp Cùng HT Viên Minh Và HT Giới Đức") == (
        "tra_dam",
        "multi",
    )


def test_phan_loai_tai_lieu_la_documentary():
    assert classify("Thắp Lửa Tâm Linh | Tài Liệu Về Cuộc Đời Trưởng Lão Hộ Tông") == (
        "tai_lieu",
        "documentary",
    )
