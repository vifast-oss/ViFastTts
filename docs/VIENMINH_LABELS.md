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
