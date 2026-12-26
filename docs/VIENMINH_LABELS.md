# Viên Minh — kiểm nhãn caption & sửa trang so sánh (25–26/12/2026)

## Trang so sánh model

- Link công khai: `https://ladder-implemented-obj-digit.trycloudflare.com/?k=PXtDUUEQRKDPvWYN`
  (cloudflared tạm thời; server `tools/vienminh_web_compare.py` cổng 7861).
- Hai lỗi làm nút **Tạo tất cả** / **Nghe** không chạy:
  1. `runOne` bị chặn bởi `busy` trong khi `runAll` đã bật `busy`;
  2. JS gọi `/api/tts` không kèm `?k`, server chưa đặt cookie `vm_preview`.
- Đã sửa cả hai; kiểm chứng bằng cookie thật qua cả localhost và link công khai:
  GET `/?k=...` → cookie; POST `/api/tts` không `?k` → HTTP 200, 53.804 byte.

## Kiểm tra nhãn

- Pilot 50 segment (50 segment): WER ASR so caption — Cohere 0,192,
  Eliana 0,150, Qwen 0,195. MFA (cao hơn = khớp hơn) — caption −0,02571, Cohere
  −0,02548, Eliana −0,02531, Qwen −0,02555.
- Mở rộng 2.000 segment: WER — Cohere **0,084**, Eliana 0,106. Có 246 segment (12,3%)
  mà hai ASR trùng nhau và khác caption.
- MFA trên 246 ứng viên: caption −0,02319, Cohere −0,02317, Eliana −0,02317. Chỉ
  9/246 ASR hơn caption quá 0,0005; 6/246 caption hơn; 231 hòa. Nhiều ca "ASR hơn"
  là ASR bỏ từ đệm hoặc sai từ Phật pháp (`mà sự đó` vs `mà sợ đó`).
- **Kết luận:** không tự động thay caption bằng ASR. ASR chỉ dùng để gắn cờ; cần
  duyệt tay 246 ứng viên (CSV local: `artifacts/label_full/review_246.csv`).
  Ví dụ caption có khả năng sai: `R4EHT10KeTM_0278__s02` "khác Rồi" → "đó rồi";
  `hQQ0T2GoPh0_0848__s01` "Thành ra đó" → "thành ra".
- Tiếp theo: duyệt CSV, sửa caption, rồi re-MFA/re-segment các clip đổi text trước
  khi retrain; không thay text mà giữ durations cũ.

## Sửa nhãn ranh giới segment bằng timing Cohere + ASR + MFA (25/12/2026)

- **Phát hiện mới:** ngoài caption sai, nhãn segment còn sai **ranh giới** — từ của parent
  bị gán nhầm sang segment kế/cũ. Nguyên nhân là Cohere word timestamp lệch cục bộ ở
  `tAQvveMfHho` (và ít ở `R4EHT10KeTM`, `b9PKcCWjUrA`), cộng với việc MFA cha đôi khi
  cắt từ qua ranh giới. Ví dụ `tAQvveMfHho_2184`: audio thực nói "cái cái đang đi chú
  tâm..." nhưng caption parent lại là "Làm thế nào để bước đấy?...".
- **Cách sửa:** gán lại từng từ parent vào segment theo trung điểm thời gian Cohere
  (nếu trung điểm rơi vào khe rộng >0,5 s thì bỏ từ đó), tính lại `frame_range`, xử lý
  chồng lấn với segment kế, rồi dựng lại `durations/gaps/seg_durations` bằng MFA trên
  audio cắt mới. Chỉ nhận khi:
  - **strong:** Cohere ASR trên audio mới cải thiện **mọi** segment đổi nhãn;
  - **consensus:** Cohere và Eliana đều không làm xấu segment nào, có ít nhất một cải thiện.
- **Số liệu:** 7.169 parent → 1.107 parent có thay đổi (1.908 dòng, 1.867 dòng có
  audio). Có 43 parent không dùng được (39 parent có segment rỗng + 4 parent có segment <23 frame), 19
  parent bị loại vì timestamp drift đã xác nhận, 81 parent không khớp word index, 43
  parent không tách được chồng lấn. ASR đầy đủ Cohere trên 1.867 dòng (11 dòng rỗng);
  Eliana chạy 637 dòng (đủ cho các parent không đạt strong). Kết quả duyệt: **900
  parent** được nhận — 820 parent/1.361 dòng theo Cohere strong, 80 parent/153 dòng
  theo consensus; loại 207 parent (145 worse, 39 empty, 4 short, 10 no_gain, 9 no_asr).
- **MFA:** 1.814 segment cần dựng lại; lượt đầu chỉ ra 1.653 TextGrid (161 segment dài
  lỗi căn), chạy lại riêng 161 segment với `beam=40, retry_beam=300` thu được đủ
  1.814/1.814. Thay 1.514 dòng segment đã nhận; 52 dòng dùng `hybrid+rule`, còn lại
  `hybrid`; 0 lỗi bất biến `lead + durations + gaps == frame_range`, 0 chồng lấn.
- **Sửa nội dung đã duyệt tay:** `hQQ0T2GoPh0_1544__s01` "bạn vẽ" → "bản vẽ";
  `_okAQnvdiQE_0129__s02` "đền này đền kia" → "định này định kia";
  `R4EHT10KeTM_0124__s04` "mà sự đó" → "mà sợ đó" (cả 3 đều re-MFA lại). Các ca
  `tAQvveMfHho_2061`, `tAQvveMfHho_2184` bị loại cùng parent drift;
  `R4EHT10KeTM_0278__s02` ("khác Rồi" → "đó rồi") vẫn để nguyên vì chưa chắc.
- **Manifest đầu ra (local, chưa commit):**
  - `data/vienminh/new_prepare_input_19_clean/manifests/train_dur_seg_slot4_filt_fixed.jsonl`
  - `data/vienminh/new_prepare_input_19_clean/manifests/train_dur_seg_slot4_filt_nr95_fixed.jsonl`
  - 21.048 dòng (gốc 21.106; bỏ 58 dòng của 19 parent drift); 1.517 dòng khác gốc
    (1.514 dòng ranh giới + 3 dòng sửa nội dung). Bản nr95 giống hệt nhãn/frame/durations,
    chỉ khác `audio_path`.
- **Còn lại / rủi ro:** 81 parent không khớp word index, 43 parent chồng lấn và 207
  parent bị loại vẫn giữ nhãn cũ; chưa sửa được drift timestamp của parent (chỉ loại
  19 parent đã xác nhận, các ca biên như `tAQvveMfHho_3637` vẫn còn); Eliana mới phủ
  637/1.867 dòng — 225 parent strong có đủ Eliana, 13 parent bị Eliana chấm xấu hơn
  (chủ yếu ở từ ngắn/từ đệm mép segment), vẫn nhận theo Cohere strong; còn các lỗi nội dung caption
  khác ngoài 3 ca đã sửa. Chưa retrain/export/deploy sau khi sửa nhãn.
- Công cụ: `tools/vienminh_fix_labels.py` (các bước `prepare`, `accept`,
  `asr-needed`, `mfa-corpus`, `assemble`, `content-corpus`, `content-apply`) và test
  `tests/test_vienminh_fix_labels.py`.

## Sửa lỗi `lead_frames`, geometry và loại row chưa xác minh (25/12/2026)

- **Lỗi lead quan trọng:** 1.197 row dựng lại bằng MFA có `lead_frames > 0`
  (tối đa 168 frame). `dataset_v2`/`v2_targets` cắt segment từ frame 0 trong khi
  feature crop bắt đầu ở `frame_range[0]`; `starts_of` cũng bỏ qua lead với row
  đã có `frame_range`. Hậu quả: nhãn thời lượng/onset của 1.196 row bị lệch
  (có onset tới 53–54 frame cho âm tiết 1 frame). Đã sửa
  `build_row_from_textgrid` để cắt im lặng đầu, sửa `repair-lead` (1.197 row,
  `frame_range[0] += lead`, `lead_frames = 0`, tính lại `durations/gaps/seg_durations`
  từ TextGrid) và thêm kiểm tra `lead_frames == 0` vào `validate_rows`.
- **Geometry:** áp chuẩn v3.2 (`gap tối đa 60 frame`, tổng frame tối thiểu 23)
  cho row sửa; cắt đuôi 96 gap >60, loại 90 row có gap nội bộ >60 và 3 row quá
  ngắn → 20.955 row. Sau các bước sau còn cắt thêm 4 đuôi gap (content fix).
- **Loại row chưa xác minh ranh giới:** loại 1.073 row / 0,711 h gồm
  `unmatched` (239 row), `unresolved` (150 row) và `changed_rejected` (684 row —
  145 `worse`, 39 `empty_segment`, 4 `short_segment`, 10 `no_gain`, 9 `no_asr`,
  207 parent khác; xem `exclude_unverified_report.json`). Các nhóm này không đủ
  bằng chứng 2 phía/khớp word index nên không giữ trong train sạch.
- **Loại dị thường timing:** 9 row có phone MFA >0,5 s (`long_phone_rows.json`);
  1 row 1 âm tiết chỉ 4 frame tiếng (`TafMviV7UYE_0134__s02`, dưới mức tối
  thiểu 9 frame của gốc) → còn **19.872 row / 6.815 parent / 14,835 h** (trạng thái
  sau bước loại row chưa xác minh; sau đợt sửa nội dung v2–v18 và cap audio cuối
  còn 19.771 row — xem mục cuối tài liệu).
- **Manifest cuối:** `train_dur_seg_slot4_filt_fixed.jsonl` (raw) và
  `train_dur_seg_slot4_filt_nr95_fixed.jsonl` (denoise), cùng nhãn/frame/durations.
  So với bản gốc `train_dur_seg_slot4_filt.jsonl` (21.106 row / 15,82 h):
  - 1.426 row khác `text` = 1.411 row ranh giới giữ lại sau dọn + 15 row sửa
    nội dung (3 ca cũ + 12 ca đợt 2);
  - 1.399 row khác `frame_range`; 0 lỗi bất biến; 0 row còn `lead_frames > 0`;
  - `T max = 942` frame; `gap max = 60`; 0 row chồng lấn.
- **Sửa nội dung đợt 2 (đã duyệt tay, 12 row):** `trị ra→chỉ ra`,
  `hiệu cái nghĩa→hiểu cái nghĩa` (2 row), `miếng dịch→miễn dịch`,
  `và cái→và tiếp`, `mất điện→mất tiền`,
  `thiền nghiệp…bất thiền→thiện nghiệp…bất thiện`, `mạ hoá→mã hóa`,
  `phang duyên→phan duyên` (3 row), `nói là xạ→nói là xả`. Các ca sửa được
  MFA lại 12 TextGrid (`content_fix_v2/`), giữ đúng số âm tiết, rồi áp vào cả
  raw và nr95.
- **Audit timing (`timing_audit.json`, `tools/vienminh_timing_audit.py`):**
  - 19.872 row: 0 lỗi bất biến (`Σ = dur + gaps`, `seg_durations khớp`,
    gap ≤60, tổng ≥23, lead=0).
  - 1.427 row có TextGrid cô lập (ranh giới + sửa nội dung): 0 lệch số từ,
    0 lệch thời lượng >0,015 s, 0 phone >0,5 s; phone max 0,500 s;
    `floor_rate` trung bình 0,0035; coverage trung bình 0,766.
  - Phân bố onset/duration của nhóm sửa và nhóm giữ nguyên trùng bản gốc:
    onset ratio mean **0,366**, p50 0,333, p95 0,667, p99 0,786 (bản gốc:
    mean 0,366, p95 0,667, p99 0,786); duration p50 15 frame, p99 39–43.
  - **Giới hạn:** đây là kiểm cấu trúc + MFA cô lập, không phải ground truth
    nghe tay. Timing vẫn phụ thuộc chất lượng forced alignment; các row đã loại
    khỏi train mới; val/holdout (1.032/2.402 row) chưa audit ranh giới/nội dung.
- Quy trình chạy: `tools/vienminh_fix_labels.py` (`repair-lead`, `clean-geometry`,
  `exclude-unverified`, `drop-ids`, `content-corpus`, `content-apply`) + test
  `tests/test_vienminh_fix_labels.py`.

## Công cụ xác thực & khảo sát bổ sung

- Đã thêm `tools/vienminh_content_audit.py` (so ASR đa model với nhãn, chuẩn hoá
  chính tả kiểu cũ/mới `hoá→hóa`, tách hư từ/filler, gom đồng thuận theo id;
  không tự sửa) + `tools/vienminh_timing_audit.py` (bất biến + đối chiếu TextGrid)
  và test tương ứng.
- Khảo sát công cụ hiện có trong repo: `tools/align_quality_report.py`,
  `tools/mfa_to_durations.py`, `tools/eval_creak.py`, `tools/clip_quality.py`,
  pipeline `tools/vienminh_fix_labels.py` đã đủ cho audit cấu trúc/MFA; không cần
  thêm dependency nặng cho một lượt làm sạch.
- Khuyến nghị ưu tiên P0 (chưa tích hợp vì cần thêm mã/dependency):
  1. Lưu và dùng metadata alignment của Cohere (`unaligned_words`,
     `alignment_error`, `last_end`) khi chấm ranh giới, thay vì chỉ so WER.
  2. Mở rộng `align_quality_report.py`: sai lệch thời lượng phone so thống kê,
     tỷ lệ interval ngắn, cảnh báo phone >0,5 s; so log-likelihood chỉ khi cùng
     beam (beam rộng 40/300 làm LL không so được giữa các lần align).
  3. Hàng đợi rà soát (không chặn cứng): Silero VAD + CTC forced alignment
     (`nguyenvulebinh/wav2vec2-base-vi-vlsp2020`) cho row nghi ngờ; cần cài
     thêm và kiểm trên dữ liệu thật trước khi dùng làm cổng.
- Không nên dùng: cleanlab/NeMo Curator (không giải quyết lỗi Pali/thuật ngữ),
  UTMOS làm cổng (đã bỏ khỏi repo), hoặc chấm denoise chỉ bằng val mel khi
  train/val lệch miền audio; giữ raw cùng denoise để đối chiếu.
- Nguồn đối chiếu thuật ngữ/ngữ cảnh ngoài repo (chỉ để xác nhận cách dùng từ,
  **không** phải ground truth và không dùng tự động sửa nhãn):
  [phatgiao.org — tánh biết](https://phatgiao.org.vn/thay-vien-minh-su-dung-tanh-biet-rong-lang-trong-sang-de-giac-ngo-d75141.html),
  [quan sát điều gì ở pháp](https://phatgiao.org.vn/than-trung-chu-tam-quan-sat-dieu-gi-o-phap-d60179.html),
  [tuỳ duyên thuận pháp](https://phatgiao.org.vn/tuy-duyen-thuan-phap-la-song-dung-tot-d107717.html),
  [từ điển Phật học — tự tại](https://phatgiao.org.vn/tu-dien-phat-hoc-online/tu-tai-k5894.html),
  [Thiền Phật giáo Nguyên thủy và Phát triển — HT Viên Minh](https://khemarama.net/thien-phat-giao-nguyen-thuy-va-phat-trien-ht-vien-minh).

## Kiểm nhãn nội dung toàn bộ Cohere + Eliana, chốt dữ liệu sạch (25/12/2026)

Mục này thay thế các số liệu tạm ở trên sau khi hoàn tất kiểm tra nội dung toàn bộ
và sửa nhãn v2–v18.

- **ASR đối chiếu:**
  - Cohere transcribe 2.0 (verbatim) chạy đủ **21.048/21.048** row của manifest
    trước sửa (`artifacts/label_audit/cohere_full.jsonl`); WER cao do nhãn cũ và
    từ Pali/viết tắt, chỉ dùng để gắn cờ.
  - Eliana-ASR-2.0-vi chạy **6.257 row** = 2.647 (lô 1) + 1.847 (lô 2) + 1.763
    (lô 3) trên toàn bộ candidate Cohere; không chạy lại các row Cohere không gắn cờ.
  - `vienminh_content_audit.py`: Cohere đơn mô hình cho **6.160** candidate; lọc
    đồng thuận ≥2 mô hình còn **901 row**; phần còn lại là ASR nghe sai, từ đệm,
    ranh giới hoặc khác biệt chính tả kiểu `hoá/hóa`.
  - **Không tự động thay caption bằng ASR.** Chỉ sửa tay khi ngữ cảnh Phật pháp,
    đối chiếu parent và đồng thuận đủ chắc; giữ nguyên các từ hợp lệ dù ASR nghe
    khác (ví dụ `cung đường`, `thêm bước` phần lớn giữ, `tượng` trong "đi bằng
    tượng", `sự đó`, `định hình`, `hữu bối`, `quẻ kiềng`, `hữu phần`, `sát na`,
    `phát xuất`, `trông chờ`).

- **Các đợt sửa nội dung (đã re-MFA đúng số âm tiết, áp cả raw và nr95):**

| đợt | row sửa | nội dung chính |
|---|---:|---|
| initial | 3 | 3 ca đầu (bạn vẽ→bản vẽ, đền này→định này, mà sự đó→mà sợ đó) |
| v2 | 12 | trị ra→chỉ ra, hiệu cái nghĩa→hiểu cái nghĩa, miếng dịch→miễn dịch, bất thiền→bất thiện… |
| v3 | 111 | đợt rà đầu từ Cohere: thuật ngữ, Pali, chính tả |
| v4 | 137 | đợt rà tiếp; nhiều `tỉnh giác`, `nhãn môn`, `vô ngã`… |
| v5–v10 | 353 | rà từng vùng: `thuận pháp`, `tánh biết`, `trở về`, đại ngã/tiểu ngã, chuồn chuồn, vọng khởi… |
| v11 | 36 | tiếng Anh (web/file/save/share — xem caveat), `chân thật`, `trực chỉ nhân tâm kiến tánh`, `gạn lọc`, `đạo Khổng`… |
| v12 | 64 | tinh giác→tỉnh giác (35), thêm bước→thêm bớt (6 consensus), ngã mạn/ngã chấp, Taf_0066 đỉnh→định… |
| v13 | 46 | trông thấy/nghe/xúc/biết→trong… (32), mũi lợi→mũi lưỡi (4), mắt tai, thời vị trung chính… |
| v14 | 19 | từ ngã→tự ngã (5), đoàn giảm→đoạn giảm, bát tà (kiếm→kiến, ngự→ngữ, màng→mạng), ái thủ hữu, lạc xả, kinh điển, Bát Nhã… |
| v15 | 23 | đoàn diệt/tầng/kiến/thực/từ→đoạn diệt/tận/kiến/thực/trừ, triệu ngã→tiểu ngã, đắc đạo… |
| v16 | 19 | lục nhập xúc thọ, lau dọn, bàn ủi, trong lành, cãi Phật, bất thiện, giới định tuệ, I Ching "cảm nhi toại thông"… |
| v17 | 22 | ái thụ/thú hữu→ái thủ hữu (16 row còn lại), tượng hành→tưởng hành (3), Đức Phật ra đời, cư trú… |
| v18 | 1 | lăng sanh→lăng xăng (row còn sót; 27 row khác đã đúng) |

  Tổng: **846 lượt sửa / 822 row duy nhất** trên lịch sử (v2–v18 + initial); 724
  row còn trong manifest cuối. 11 row trong số này có text trở lại y hệt bản gốc sau
  `content-apply` vì là nhãn phiên âm tiếng Anh (`quếp/phai/xép/se`) — xem caveat.

- **Loại lỗi chính:** (1) dấu/thanh và từ đồng âm (`tinh giác→tỉnh giác`,
  `chơn giác→chân giác`, `thêm bước→thêm bớt`, `mệnh quá→mạnh quá`,
  `nhạy→nhảy`, `điều chính→điều chỉnh`, `vận nhận→vẫn nhận`, `lăng sanh→lăng xăng`);
  (2) thuật ngữ Phật pháp/Pali (`sắc thọ tưởng hành thức`, `ái thủ hữu`,
  `đoạn diệt/đoạn tận/đoạn kiến/đoạn thực/đoạn trừ`, `lục nhập xúc thọ`,
  `tam tạng`, `Bát Nhã`, `tà kiến/tà ngữ/tà mạng`, `thời vị trung chính`,
  `thất giác chi`, `tứ niệm xứ`, `giới định tuệ`, `bất thiện`);
  (3) công thức "trong thấy chị thấy, trong nghe chị nghe" bị caption ghi `trông`
  (32 row) và lục nhập `mũi lợi/mũi lười` (7 row); (4) ngữ pháp/đại từ/bổ ngữ
  (`sống nhãn gì nhất→sống giản dị nhất`, `cứ trú→cư trú`, `được Phật tha đời→
  Đức Phật ra đời`, `từ ngã→tự ngã`); (5) câu nguồn thiếu/thừa âm tiết — không sửa
  được cùng số âm tiết thì loại row (3 row: `B8cUraifjIM_0445__s02`,
  `_okAQnvdiQE_0590__s02`, `hQQ0T2GoPh0_1592__s02`).

- **Chốt manifest cuối (local, chưa commit):**
  - `train_dur_seg_slot4_filt_fixed.jsonl` (raw) + `train_dur_seg_slot4_filt_nr95_fixed.jsonl`
    (denoise): **19.771 row / 6.810 parent / 14,723 h** (gốc: 21.106 row / 7.169
    parent / 15,817 h). Bản nr95 giống hệt nhãn/frame/gaps/durations, khác `audio_path`.
  - **Loại 1.335 row** so với gốc: ranh giới/lead khi assemble 58; geometry trước
    content 93 (90 gap giữa + 3 quá ngắn); row chưa xác minh 1.073 (239 unmatched,
    150 unresolved, 684 changed_rejected); phone >0,5 s 9; nội dung không sửa được 3;
    timing sau content 79; geometry sau content 19; timing anomaly 1.
  - **Textdiff cuối: 2.066 row / 1.384 parent** = 1.353 row ranh giới/lead + 713
    row sửa nội dung còn khác bản gốc.
  - **`cap-audio-end` (mới):** 361 row dựng lại có `frame_range[1]` vượt quá
    `1 + n_samples//256` 3–4 frame; phần dư nằm trọn trong gap cuối (im lặng) nên
    cắt đúng phần dư ở gap cuối, giữ nguyên mọi `durations`/`seg_durations`; 0 row
    phải loại, 0 row còn vượt audio. Đã thêm `cap_audio_end` + test vào
    `tools/vienminh_fix_labels.py` (`clean-geometry --cap-audio-end`).
  - **Timing audit cuối (`timing_audit_v18.json`):** 19.771 row, 14,723 h, **0 lỗi
    bất biến**; 2.077 row có TextGrid cô lập: **0 lệch số từ, 0 lệch thời lượng,
    0 phone >0,5 s**, phone max 0,500 s, coverage 0,7716, floor_rate 0,0028;
    onset ratio mean 0,3660 (p50 0,3448, p95 0,6667, p99 0,7857), duration mean
    15,87 frame (p50 15, p95 30, p99 43), span mean 251,3 frame (max 942).
  - **Cache:** `cache/vienminh_19_nr95_full` đủ cho toàn bộ train (6.810 audio),
    val (1.032 row/338 audio), holdout (2.402 row/802 audio); **0 thiếu**.

- **Caveat:**
  - ASR và MFA forced alignment **không phải ground truth**; chưa nghe tay toàn bộ
    19.771 row. Audio segment được cắt trước khi sửa lead/geometry nên có thể còn
    biên; val/holdout chưa audit ranh giới/nội dung.
  - **Nhãn tiếng Anh là phiên âm** (theo frontend TTS): `web→quếp`, `file→phai`,
    `save→xép`, `share→se`; các sửa text tiếng Anh ở v11 bị `content-apply` dựng
    lại từ `syllables` (nên quay về dạng phiên âm) — không ảnh hưởng acoustic,
    và 11 row nói trên là no-op. Không sửa thêm để tránh lệch pronunciation.
  - Không sửa các từ hợp lệ chỉ vì ASR nghe khác; không tự động thay caption.
  - `train-v2` tự lọc 236 row 1 âm tiết khi train (MPS abort ConvPredictor N=1);
    val/holdout giữ nguyên.
  - Các giới hạn kỹ thuật cũ (drift timestamp của một số parent, 81 parent không
    khớp word index, 43 parent chồng lấn, 207 parent reject theo ASR) vẫn giữ nguyên
    trong lịch sử; các row/parent đó không vào train sạch.
  - Retrain/eval (26/12): xem `docs/VIENMINH_SMALL.md` mục cuối — train chạy đủ
    **20k** (resume từ 14k), `best.pt` = 16k; cùng val nr95 `mel_l1_z` 1,0357 →
    0,6330 (best 16k) / 0,6494 (20k), holdout CER 0,4602 → 0,3289 (14k) / 0,3041
    (20k), synth 5 câu p10 −38,4 → −52,5 (20k); creak NẶNG vẫn kém hơn old; mẫu
    nghe 5 câu × 6 bản ở `artifacts/vienminh_samples_clean/` (zip cùng thư mục);
    chưa nghe tay, chưa deploy/export.
