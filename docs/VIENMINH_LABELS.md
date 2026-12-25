# Viên Minh — kiểm nhãn caption & sửa trang so sánh (25/12)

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
