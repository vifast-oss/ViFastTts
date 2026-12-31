# Trang nghe thử Viên Minh v6.5 — ZeroTTS, trả lời QA v6.3 seed có cổng bảo vệ

Trang tĩnh để thầy nghe A/B/C/D qua internet: **https://tts.vifast.org/vienminh-demo/?v=65**

Dùng chung host + cert Let's Encrypt của `tts.vifast.org`; router Traefik `PathPrefix(/vienminh-demo)`
ưu tiên 1000, strip prefix rồi trỏ vào container nginx tĩnh. Không cần cấp cert mới.

- `index.html` — trang nghe (self-contained CSS/JS, không gọi mạng ngoài).
- `docker-compose.yml` + `nginx.conf` — container nginx join network `coolify`, router PathPrefix trên `jp`.
- `stage_audio.sh` — copy audio từ `artifacts/` vào `artifacts/naturalness_2026_12_28/web_vienminh/site/`
  (audio không commit), kiểm đủ 35 WAV rồi cân mức RMS bằng `tools/vienminh_level_match.py`.
- Audio không nằm trong git; stage lại từ `artifacts/` mỗi khi đổi bản.

## Bố cục v6.5 (01/01/2027)

v6.5 **chỉ nâng phần trả lời lên QA v6.3**: 4/20 clip đổi seed qua cổng bảo vệ, 16 clip giữ v6.2,
và thêm demo **QA0068** để thầy nghe được clip vừa được thay. Giảng dài giữ nguyên v6.4, câu ngắn
giữ nguyên v6.0. Ba phần trong một bản D: **giảng dài v6.4 · trả lời QA v6.3 · câu ngắn v6.0**.

### Phần trả lời QA v6.3 (thay trong v6.5)

QA v6.2 chọn seed theo CER/UTMOS/SV nhưng chưa có cổng thời lượng/nhịp, nên vài clip lệch nặng:
0016 chỉ 3,81 s (thật 7,21), 0103 5,56 s (thật 11,07), 0131 CER 0,210, 0159 F0 111,1 vs thật
139,2 Hz. Vòng QA v6.3 giữ reference QA mid `ref_qa_mid_0020_0057.wav` (0020+0057), rồi:

- căn nhịp lại **33 bản seed 0/100/200** sẵn có cho **11 clip** yếu (`qa_refmid_refine.jsonl`:
  0016, 0053, 0066, 0068, 0078, 0103, 0120, 0131, 0141, 0148, 0152);
- sinh thêm **63 bản mới** bằng ZeroTTS (voice `thay_qa_mid`, 24 kHz): **seed 300/400/500 cho 13 clip**
  (`qa_v63_refine13.jsonl`) và **seed 600/700/800 cho 8 clip** (`qa_v63_refine8.jsonl`), cộng 33 bản
  căn nhịp lại = **85 ứng viên** trong bảng chọn (sau khi loại các bản chạy lại đúng seed đang chọn);
- tất cả cắt biên + chèn nhịp thật bằng `tools/vienminh_pause_align.py` với **Whisper base**,
  `--max-new-tokens 128`; chấm CER/WER bằng `tools/vienminh_clarity_audit.py` (Whisper small beam 1),
  UTMOS + WavLM-SV như v6.4, audit bằng `tools/vienminh_naturalness_audit.py`; DNSMOS chấm riêng cho
  bản cuối;
- chọn bằng `tools/vienminh_select_guarded.py` với **cổng bảo vệ so bản đang chọn**: UTMOS ≥ −0,05;
  SV ≥ −0,02; CER ≤ +0,02; lỗi F0 ≤ +0,5 st; lỗi log-centroid ≤ +0,20; lỗi thời lượng ≤ +0,5 s;
  rồi xếp hạng bằng nhau trên 6 tiêu chí. Các bản chạy lại đúng seed incumbent bị loại để tránh
  thay đổi vi mô.

**Kết quả: 4/20 clip đổi**, 16 clip giữ v6.2:

| Clip | Bản v6.2 | Bản QA v6.3 | Thay đổi chính |
|---|---|---|---|
| **0068** | seed 100, 13,95 s | **seed 500, 12,51 s (thật 12,13)** | CER 0/0 giữ; UTMOS 2,85→**3,09**; SV 0,945→0,950; F0 117,8→119,8 vs 125,5 Hz; centroid 307→320 vs 385 Hz; nhịp chọn 3/4 |
| **0131** | seed 100, 7,20 s | **seed 400, 8,32 s (thật 8,58)** | CER 0,210 giữ; UTMOS 2,92→2,95; SV 0,969→0,970; nhịp chọn 4/7; thời lượng gần thật hơn 1,12 s |
| **0141** | seed 100, 9,30 s | **seed 700, 8,95 s (thật 9,06)** | CER 0,106→**0,076**; UTMOS 2,75 giữ; SV 0,977→0,986; F0 109,0→114,2 vs 129,6; nhịp chọn 3/5 |
| **0159** | seed 0, 9,69 s | **seed 300, 10,84 s (thật 11,99)** | CER 0/0 giữ; UTMOS 2,96→**3,24**; SV 0,956→0,958; F0 111,1→113,9 vs 139,2 Hz; nhịp chọn 6/7 |

**Demo QA0066 giữ v6.2**: seed 500 có CER 0,009 và F0 135 Hz nhưng SV 0,919 (giảm 0,042 so 0,961)
nên trượt cổng SV; seed 600–800 có UTMOS dưới ngưỡng. Vì vậy trang có thêm **demo QA0068** (seed 500)
để thầy nghe cảm nhận clip mới. Reference QA mid vẫn ghép từ QA0020+QA0057 trong bộ eval — minh bạch,
không phải reference ngoài bộ.

Kết quả QA20 v6.3 (trước cân mức trang):

- **UTMOS 2,9536** (v6.2 2,9256), **SV 0,9516** (v6.2 0,9508).
- **CER20 0,0848** (median 0,0831) / **WER20 0,1178** (median 0,1111); v6.2 0,0864 / 0,1178.
  QA10 giữ CER 0,0787 / WER 0,1050 (chỉ 0068 đổi trong 10 clip đầu và CER 0068 vẫn 0).
- DNSMOS OVRL/SIG/BAK/P808 **3,2925 / 3,5529 / 4,0984 / 3,8674** (v6.2 3,2959 / 3,5554 / 4,1015 /
  3,8737 — giảm rất nhẹ ~0,003–0,006).
- F0 **117,832 vs thật 126,057 Hz** (v6.2 117,441; vẫn thấp hơn thật ~1,2 st); centroid **365,4 vs
  thật 392,5** (v6.2 364,9); HNR **2,391 vs thật 1,841**.
- Thời lượng **8,2435 vs thật 9,5518 s** (v6.2 8,2197; vẫn ngắn ~1,3 s); pause **3,90 nhịp / 1,894 s /
  0,480** vs thật 6,00 / 3,066 / 0,555 (v6.2 4,00 / 1,900 / 0,467); tốc độ 3,42 vs thật 2,90 âm tiết/s.
- **|slope| 676,41 vs thật 508,92 cents/s** (v6.2 736,94 — giảm ~60,5 nhưng vẫn cao hơn thật ~167);
  HNR 2,39; F0 range 7,65 vs thật 8,79; std 3,18 vs 3,59; energy range 18,36 vs 23,50.

**Kiểm chứng QA v6.3:** `qa_v63_seed{0,100,200}_align/` (11 clip), `v63_qa_seed{300,400,500}_align/`
(13 clip), `v63_qa_seed{600,700,800}_align/` (8 clip); eval/clarity:
`eval_v63_qa_seed_align.json`, `clarity_v63_qa_seed_align.json`, `eval_v63_qa_seed300_500.json`,
`clarity_v63_qa_seed300_500.json`, `eval_v63_qa_seed600_800.json`, `clarity_v63_qa_seed600_800.json`.
Chọn + trộn: `v63_qa_guard_input.json` (20 clip, 85 ứng viên), `qa_v63_selected_plan.json`,
`v63_qa_guarded_report.json` → `tools/vienminh_select_seeds.py --base-dir v62_qa20_refmid_final
--out-dir v63_qa20_final --plan qa_v63_selected_plan.json`. Bản cuối có
`v63_qa_metrics.json`, `v63_qa_dnsmos.json`, `v63_qa_audit.json`, `v63_qa_clarity20.json` (set `v63`).
Chi tiết từng ứng viên và luật cổng: docs 9.31.

### Nền giảng dài v6.4 (giữ nguyên trong v6.5)

v6.4 thử thêm seed 100–500 cho giảng dài và chỉ đổi 0017, 0025 sau cổng bảo vệ; 18 clip còn lại giữ
v6.3. Trong v6.5 phần này giữ nguyên. Chi tiết:

Nền v6.3 chọn từng clip giữa ba bộ reference ZeroTTS:

- **v6.1** — `ref_teacher_0005_0006.wav` (đã chọn seed tốt + chèn nhịp thật);
- **high1** — `ref_long_high_0025_0032.wav` (ghép long 0025 + 0032, F0 mean 135,2 Hz);
- **high2** — `ref_long_high_0026_0031.wav` (ghép long 0026 + 0031, F0 mean 143,9 Hz).

Cả high1 (đủ 20 clip) và high2 (9 clip có khả năng thắng: 0006, 0008, 0014, 0019, 0024, 0026,
0027, 0028, 0031) được cắt biên + chèn nhịp thật bằng `tools/vienminh_pause_align.py` với
**Whisper base** và `--max-new-tokens 128` (nhanh hơn small, tránh kẹt do lặp; v6.1 vẫn dùng small).
Mỗi clip được chọn từ ba ứng viên v6.1 / high1 / high2 theo **xếp hạng bằng nhau trên 6 tiêu
chí**: CER, UTMOS, SV, |F0 − thật|, |centroid − thật|, |thời lượng − thật| (tie-break UTMOS rồi CER).
Kết quả nền v6.3: **10 clip high1, 5 clip high2, 5 clip giữ v6.1**:

| Nguồn D (nền v6.3) | Clip |
|---|---|
| high1 | 0004, 0005, 0006, 0015, 0017, 0020, 0025, 0031, 0032, 0034 |
| high2 | 0014, 0024, 0026, 0027, 0028 |
| v6.1 | 0008, 0019, 0023, 0029, 0033 |

**Vòng v6.4:** sinh thêm **seed 100/200 cho 15 clip đang chọn high1/high2** và **seed 300/400/500
cho 8 clip trọng điểm** (0005, 0017, 0025, 0031, 0034 của high1; 0014, 0026, 0027 của high2),
tất cả chèn nhịp thật bằng Whisper base + trần 128 token. Mỗi ứng viên được so với bản đang chọn
bằng `tools/vienminh_select_guarded.py`: **chỉ vào bảng xếp hạng nếu không làm xấu quá ngưỡng**
UTMOS (−0,05), SV (−0,02), CER (+0,02), lỗi F0 (+0,5 st), lỗi log-centroid (+0,20), lỗi thời lượng
(+0,5 s). Sau đó xếp hạng bằng nhau trên 6 tiêu chí. Trong **54 ứng viên mới** (30 + 24), chỉ có
**0017 và 0025** vừa qua cổng vừa thắng:

- **0017 → high1 seed 400**: CER 0,067→**0,025**, WER 0,129→**0,065**, UTMOS 2,36→**2,53**,
  SV 0,986→0,977, F0 118,3 (thật 118,6 Hz), centroid 615 (thật 588), 10,31 s (thật 10,64; v6.3 11,12);
  nhịp chọn 5/5→4/5 (nhịp giảm nhưng thời lượng gần thật hơn).
- **0025 → high1 seed 300**: CER 0,031→**0,000**, WER 0,065→**0,000**, UTMOS 2,51→**2,73**,
  SV 0,950→0,950, F0 134,2 (thật 132,3 Hz), centroid 488 (thật 507), 11,93 s (thật 11,72; v6.3 11,42);
  nhịp chọn 4/4. Ứng viên seed 200 có UTMOS cao hơn (2,91) nhưng thua seed 300 ở CER, F0,
  centroid và thời lượng.
- **18 clip còn lại giữ v6.3**. Ba clip demo 0017/0025/0032 đều dùng nguồn high1.

Plan nền v6.3: `long63_seed_plan.json` → `v63_long20_selected/`. Plan v6.4: `long64_full_plan.json`
(ghi đè 0017, 0025); trộn bằng `tools/vienminh_select_seeds.py --base-dir v63_long20_selected
--out-dir v64_long20_selected --plan long64_selected_plan.json`; `pause_align_summary.json` của bản
cuối là bản gộp từ v6.3 + 2 clip mới (có trường `source`). Chi tiết chọn seed: `v64_guard_input.json`,
`long64_selected_plan.json`, `v64_guarded_selection_report.json`.

Kết quả 20 clip giảng dài v6.4 (trước cân mức trang):

- **UTMOS 2,6605**, **SV 0,9433**, **CER 0,0608** (median 0,0463) / **WER 0,0976** (median 0,0826).
  So v6.3: UTMOS 2,6407, SV 0,9438, CER 0,0644 / WER 0,1041; so v6.1: 2,6151 / 0,9380 / 0,0785 / 0,1254;
  so F5: CER 0,073 / WER 0,118, UTMOS 2,11 — **v6.4 vẫn tốt hơn F5 về CER/WER, UTMOS, SV**.
- **F0 128,905 vs thật 128,428 Hz** (v6.3 128,262); **|slope| 525,63 vs thật 496,14 cents/s**
  (v6.3 501,43 — tăng nhẹ vì 0025 seed 300 có |slope| 1073 so thật 858); F0 range 7,045 vs 7,151;
  std 3,053 vs 3,108.
- DNSMOS OVRL/SIG/BAK/P808 **3,2018 / 3,4927 / 4,0411 / 3,7731** (v6.3 3,1985 / 3,4890 / 4,0394 /
  3,7749 — gần như không đổi).
- Centroid **564,8 Hz vs thật 622,1** (v6.3 565,1 — vẫn tối hơn thật ~57 Hz); HNR **2,78 vs thật 1,52**.
- Thời lượng **8,707 s** vs thật 9,692 (v6.3 8,722); pause **3,55 nhịp / 2,371 s / 0,754**
  vs thật 5,40 / 3,275 / 0,651 (v6.3 3,55 / 2,360 / 0,751); tốc độ 2,977 vs thật 2,65 âm tiết/s.

**Minh bạch về reference:** cả ba reference giảng dài đều ghép từ clip thật trong long20 —
v6.1 dùng 0005+0006, high1 dùng 0025+0032, high2 dùng 0026+0031 — nên một số clip được dùng
chính giọng thật của nó làm reference (demo 0025 và 0032 nằm trong high1; 0017 thì không).
Đây là **best-of-N cho bộ eval/demo**, không phải kiểm định tổng quát trên văn bản mới; cả ba
reference đều cần bản thật/clip mẫu. Luật cổng bảo vệ + xếp hạng seed nằm trong repo:
`tools/vienminh_select_guarded.py` (12 test).

### Phần trả lời v6.2 (nền QA, giữ nguyên trong QA v6.3)

Mục này ghi lại nền QA v6.2; QA v6.3 giữ reference mid và thay 4/20 clip như mục trên.

Trên 5 clip QA đầu, seed 0, reference **mid = ghép QA0020 + QA0057** (`ref_qa_mid_0020_0057.wav`,
19,63 s, F0 mean 130,4 Hz, voice `thay_qa_mid`) cho CER 0,101 / UTMOS 3,02 / SV 0,936 / centroid
376 Hz (bản thật F0 122,0 / centroid 362); so reference giảng dài cũ CER 0,219 / UTMOS 2,50 /
centroid 444. Trên QA20 seed 0: CER20 0,166 → 0,107, UTMOS 2,39 → 2,97, SV 0,934 → 0,945,
centroid 535 → 380 Hz (thật 392). Sau đó chọn seed cho 10 clip yếu + best-of nhịp theo CER.
Kết quả QA20 v6.2 cuối (trước cân mức trang):

- **UTMOS 2,9256**, **SV 0,9508**, **CER20 0,0864** (median 0,0903) / **WER20 0,1178** (median 0,1111);
  **CER10 0,0787 / WER10 0,1050** — so F5 0,148/0,176; v6.1 0,110/0,143.
- DNSMOS OVRL/SIG/BAK/P808 **3,2959 / 3,5554 / 4,1015 / 3,8737** (v6.1 3,2163/3,4873/4,0808/3,6824;
  F5 SIG/OVR 3,51/3,26).
- F0 **117,441 vs thật 126,057** (thấp hơn thật ~1,2 st; v6.1 120,73); centroid **364,9 vs thật
  392,5** (v6.1 576,8; v6.0 538); HNR 2,348 vs 1,84; |slope| 736,94 vs thật 508,92; thời lượng
  8,2197 vs thật 9,5518; pause 4,00/1,8996 vs thật 6,00/3,066.
- Seed QA v6.2: 0148 giữ seed 0; 0016←200, 0053←200, 0066←200, 0068←100, 0078←100, 0103←100,
  0120←200, 0131←100, 0141←100, 0152←200. Ba clip rawtrim không chèn nhịp: **0020, 0021, 0103**
  (giữ 0152 bản nhịp thật vì CER cuối 0,144 tốt hơn rawtrim 0,180). Trong 20 clip: 17 clip chèn
  nhịp thật, 3 clip rawtrim. Reference QA mid cũng nằm trong bộ eval (QA0020+QA0057) — minh bạch.

### Câu ngắn v6.0 (giữ nguyên)

CER 0,0265 / WER 0,0777; UTMOS 2,5811; TB 5,39 s. Không đổi qua v6.1–v6.5.

### Audio trên trang

| Thư mục audio | Nguồn local |
|---|---|
| `audio/long/{1,2,3}_{real,old,f5,v64}.wav` | clip 0017, 0025, 0032; real: `artifacts/zerotts_2026_12_31/demo_v6_real/…`; old: `v4l_pswap50_long20/…`; f5: `artifacts/f5tts_2026_12_31/long20_trim_pB/…`; **v64**: `artifacts/zerotts_2026_12_31/v64_long20_selected/…` (0017 seed400, 0025 seed300, 0032 giữ v6.3) |
| `audio/qa/{real,old,f5,v62}.wav` | clip 0066 (giữ v6.2); real: `demo_v6_real/7kWUC2GnBeM_0066.wav`; old: `v4f_clean_qa20/…`; f5: `qa20_q0044_trim_D/…`; v62: `v63_qa20_final/7kWUC2GnBeM_0066.wav` (trùng md5 bản v6.2, seed 200, ref mid, nhịp thật 3/3) |
| `audio/qa2/{real,old,f5,v63}.wav` | clip 0068 mới (QA v6.3); real: `demo_v6_real/7kWUC2GnBeM_0068.wav` (cắt frame_range `[0,1138]`, 12,13 s); old: `v4f_clean_qa20/…`; f5: `qa20_q0044_trim_D/…`; v63: `v63_qa20_final/7kWUC2GnBeM_0068.wav` (seed 500, ref mid, nhịp thật chọn 3/4) |
| `audio/short/{1..5}_{old,f5,v61}.wav` | old: `v4f_clean_short5/text_*.wav`; f5: `short5_trim_pA/text_*.wav`; v61 (thực chất là bản v6.0): `v6_short5_A/text_*.wav` |

Trang dùng `?v=65` cho mọi audio để tránh cache trình duyệt. QA0066 vẫn tên `v62.wav`; QA0068 mới
ở `audio/qa2/v63.wav`; long vẫn `_v64.wav`; short vẫn `_v61.wav` (nội dung v6.0 không đổi). Các
đường cũ `audio/long/*_v63.wav` vẫn 404; `audio/qa/v62.wav` và `audio/qa2/*` đều 200.

### Demo v6.5

Các bảng full-set là 20 clip giảng dài / 20 clip trả lời / 5 câu ngắn chạy hàng loạt; giảng dài
chọn per-clip giữa 3 bộ, QA chọn seed/nhịp. Ba đoạn giảng và hai câu trả lời là clip demo chọn vì
chất lượng/nhịp — không phải một bộ duy nhất.

- **Giảng dài** (`v64_long20_selected/`, cả ba demo đều nguồn high1):
  - `0017` (seed 400): 10,31 s (thật 10,64); CER 0,025 / WER 0,065; UTMOS 2,53; SV 0,977; F0 118,3 vs thật 118,6 Hz;
    centroid 615 vs thật 588; nhịp chọn 4/5. F5: CER 0,208, UTMOS 1,65.
  - `0025` (seed 300): 11,93 s (thật 11,72); CER 0,000 / WER 0,000; UTMOS 2,73; SV 0,950; F0 134,2 vs thật 132,3 Hz;
    centroid 488 vs thật 507; nhịp chọn 4/4. F5: CER 0,054, UTMOS 2,26. Reference high1 chứa 0025.
  - `0032` (seed 0): 8,96 s (thật 9,45); CER 0,035 / WER 0,074; UTMOS 2,81; SV 0,969; F0 132,6 vs thật 132,6 Hz;
    centroid 671 vs thật 666; nhịp chọn 6/6. F5: CER 0,026, UTMOS 2,22. Reference high1 chứa 0032.
- **Trả lời QA0066, giữ v6.2** (`v63_qa20_final/7kWUC2GnBeM_0066.wav`, seed 200, ref mid, pause 3/3): 9,01 s
  (thật 8,41); CER 0,115 / WER 0,148; UTMOS 2,87; SV 0,961; F0 130,7 vs 142,3 Hz; centroid 333 vs
  425 Hz; pause 3/2,38 s (thật 3/2,40 s). Clip 0066 không nằm trong reference QA mid.
- **Trả lời QA0068, mới QA v6.3** (`v63_qa20_final/7kWUC2GnBeM_0068.wav`, seed 500, ref mid, pause 3/4):
  12,51 s (thật 12,13); CER 0,000 / WER 0,000; UTMOS 3,09; SV 0,950; F0 119,8 vs 125,5 Hz; centroid
  320 vs 385 Hz; pause thực đo 5 nhịp/2,56 s (thật 4/2,44 s), nhịp thật chọn 3/4; |slope| 332 vs 95.
  So v6.2: UTMOS 2,85→3,09, F0 117,8→119,8 Hz, centroid 307→320 Hz, 13,95→12,51 s. Lưu ý F0 vẫn
  thấp hơn thật ~0,8 st và centroid vẫn tối hơn ~64 Hz — cải thiện có kiểm soát, không phải khớp tuyệt đối.
- **Câu ngắn** (`v6_short5_A/`): thời lượng 6,40 / 5,21 / 5,78 / 5,62 / 3,92 s (TB 5,39); CER 0,0265 /
  WER 0,0777; UTMOS 2,58.

### Seed & plan đã dùng

- **Giảng dài v6.4:** nền `long63_seed_plan.json`; vòng v6.4 chọn 0017←high1 seed 400, 0025←high1 seed 300
  (`long64_selected_plan.json`, full `long64_full_plan.json`). 18 clip còn lại giữ v6.3. 54 ứng viên mới:
  seed 100/200 cho 15 clip đang chọn high1/high2; seed 300/400/500 cho 8 clip (0005, 0017, 0025, 0031,
  0034, 0014, 0026, 0027); đều chèn nhịp thật + chấm CER/UTMOS/SV/audit; luật cổng bảo vệ ở
  `tools/vienminh_select_guarded.py`; input/plan/report `v64_guard_input.json`,
  `long64_selected_plan.json`, `v64_guarded_selection_report.json`.
- **Giảng dài v6.3:** `long63_seed_plan.json` (20 clip, chọn per-clip theo rule trên); nguồn
  high1/high2 là raw seed 0 + nhịp thật, không thay seed. 5 clip giữ bản v6.1: 0008, 0019,
  0023 (seed 400), 0029, 0033 (seed 100).
- **Giảng dài v6.1 (candidate):** 0005←200 (`zt_worst_seed200`), 0014←100 (`zt_worst_seed100`),
  0015←200 (`zt_worst_seed200`), 0023←400 (`zt_more_seed400`), 0027←200 (`zt_worst_seed200`),
  0033←100 (`zt_worst_seed100`). `seed_plan_long20.json`.
- **QA v6.3:** 0068←500, 0131←400, 0141←700, 0159←300; 16 clip còn lại giữ v6.2.
  `qa_v63_selected_plan.json`, `v63_qa_guard_input.json` (85 ứng viên), `v63_qa_guarded_report.json`;
  các bản chạy lại đúng seed incumbent bị loại. Demo 0066 seed500 bị cổng SV (0,919, giảm 0,042) chặn.
- **QA v6.2 (nền):** 0016←200, 0053←200, 0066←200, 0068←100, 0078←100, 0103←100, 0120←200, 0131←100,
  0141←100, 0152←200; 0148 giữ seed 0; ngoài 11 clip giữ seed 0. `seed_plan_qa_refmid.json`.

### Cách tạo bộ giảng dài v6.3 (nền)

```sh
cd /Users/mps/dvchd/ViFastTts
Z=artifacts/zerotts_2026_12_31
PY=/Users/mps/dvchd/.venvs/zerotts/bin/python

# 0) Raw long20 high1/high2 (đã sinh; reference ghép từ clip thật, 0,25 s lặng, đỉnh 0,9)
HF_HUB_OFFLINE=1 "$PY" tools/vienminh_zerotts_synth.py \
  --manifest artifacts/naturalness_2026_12_28/tmp/long20.jsonl \
  --reference "$Z/ref_long_high_0025_0032.wav" --voice-name thay_high1 \
  --out-dir "$Z/long20_high1_seed0" --seed 0 --sample-rate 24000
HF_HUB_OFFLINE=1 "$PY" tools/vienminh_zerotts_synth.py \
  --manifest artifacts/naturalness_2026_12_28/tmp/long20.jsonl \
  --reference "$Z/ref_long_high_0026_0031.wav" --voice-name thay_high2 \
  --out-dir "$Z/long20_high2_seed0" --seed 0 --sample-rate 24000

# 1) Chèn nhịp thật (Whisper base, trần 128 token)
.venv/bin/python tools/vienminh_pause_align.py \
  --manifest data/vienminh/new_prepare_input_19_clean/manifests/natural/holdout_long_nr95.jsonl \
  --in-dir "$Z/long20_high1_seed0" --out-dir "$Z/v63_long20_high1_align" --clips 20 \
  --whisper-model base --cache "$Z/pause_align_word_cache_long20_high1_base.json" --max-new-tokens 128
.venv/bin/python tools/vienminh_pause_align.py \
  --manifest "$Z/long20_high2_subset.jsonl" \
  --in-dir "$Z/long20_high2_seed0" --out-dir "$Z/v63_long20_high2_align" --clips 9 \
  --whisper-model base --cache "$Z/pause_align_word_cache_long20_high2_base.json" --max-new-tokens 128

# 2) Chấm CER (Whisper small beam 1), UTMOS+SV, audit; chọn theo 6 tiêu chí -> long63_seed_plan.json
#    (rule: xếp hạng bằng nhau CER, UTMOS, SV, |F0-thật|, |centroid-thật|, |thời lượng-thật|)
#    Plan đã có trong artifacts; trộn:
.venv/bin/python tools/vienminh_select_seeds.py \
  --base-dir "$Z/v61_long20_best_realplan" --out-dir "$Z/v63_long20_selected" \
  --plan "$Z/long63_seed_plan.json"
```

- Artifact chính long v6.3: `ref_long_high_0025_0032.wav`, `ref_long_high_0026_0031.wav`,
  `long20_high1_seed0/`, `long20_high2_seed0/`, `long20_high2_subset.jsonl`,
  `v63_long20_high1_align/`, `v63_long20_high2_align/`, `v63_long20_selected/` +
  `pause_align_summary.json` (gộp, có `source`), `long63_seed_plan.json`,
  `eval_long20_high1_align.json`, `eval_long20_high2_align.json`,
  `clarity_long20_high1_align.json`, `clarity_long20_high2_align.json`,
  `v63_long_metrics.json`, `v63_long_dnsmos.json`, `v63_long_audit.json`, `v63_long_clarity20.json`.
  Eval/audit high1/high2 (raw) cũ vẫn giữ: `eval_long20_high1.json`, `eval_long20_high2.json`, ...
- `vienminh_pause_align.py` có thêm `--max-new-tokens` (mặc định 128) để tránh Whisper lặp vô hạn;
  test `tests/test_vienminh_pause_align.py` (8 test).

### Cách tạo bộ giảng dài v6.4 (nền v6.3)

```sh
# Từ repo root; đã có nền v6.3 trong v63_long20_selected.
# 1) Sinh seed mới (54 ứng viên)
for S in 100 200; do
  HF_HUB_OFFLINE=1 "$PY" tools/vienminh_zerotts_synth.py --manifest "$Z/long63_refine_h1.jsonl" \
    --reference "$Z/ref_long_high_0025_0032.wav" --voice-name thay_high1 \
    --out-dir "$Z/v64_high1_seed$S" --seed $S --sample-rate 24000
  HF_HUB_OFFLINE=1 "$PY" tools/vienminh_zerotts_synth.py --manifest "$Z/long63_refine_h2.jsonl" \
    --reference "$Z/ref_long_high_0026_0031.wav" --voice-name thay_high2 \
    --out-dir "$Z/v64_high2_seed$S" --seed $S --sample-rate 24000
done
for S in 300 400 500; do
  HF_HUB_OFFLINE=1 "$PY" tools/vienminh_zerotts_synth.py --manifest "$Z/long64_refine8_h1.jsonl" \
    --reference "$Z/ref_long_high_0025_0032.wav" --voice-name thay_high1 \
    --out-dir "$Z/v64_high1_seed$S" --seed $S --sample-rate 24000
  HF_HUB_OFFLINE=1 "$PY" tools/vienminh_zerotts_synth.py --manifest "$Z/long64_refine8_h2.jsonl" \
    --reference "$Z/ref_long_high_0026_0031.wav" --voice-name thay_high2 \
    --out-dir "$Z/v64_high2_seed$S" --seed $S --sample-rate 24000
done
# 2) Chèn nhịp thật (Whisper base, trần 128 token)
for S in 100 200; do
  .venv/bin/python tools/vienminh_pause_align.py --manifest "$Z/long63_refine_h1.jsonl" \
    --in-dir "$Z/v64_high1_seed$S" --out-dir "$Z/v64_high1_seed${S}_align" --clips 10 \
    --whisper-model base --cache "$Z/pause_align_word_cache_v64_high1_seed${S}_base.json" --max-new-tokens 128
  .venv/bin/python tools/vienminh_pause_align.py --manifest "$Z/long63_refine_h2.jsonl" \
    --in-dir "$Z/v64_high2_seed$S" --out-dir "$Z/v64_high2_seed${S}_align" --clips 5 \
    --whisper-model base --cache "$Z/pause_align_word_cache_v64_high2_seed${S}_base.json" --max-new-tokens 128
done
for S in 300 400 500; do
  .venv/bin/python tools/vienminh_pause_align.py --manifest "$Z/long64_refine8_h1.jsonl" \
    --in-dir "$Z/v64_high1_seed$S" --out-dir "$Z/v64_high1_seed${S}_align" --clips 5 \
    --whisper-model base --cache "$Z/pause_align_word_cache_v64_high1_seed${S}_base.json" --max-new-tokens 128
  .venv/bin/python tools/vienminh_pause_align.py --manifest "$Z/long64_refine8_h2.jsonl" \
    --in-dir "$Z/v64_high2_seed$S" --out-dir "$Z/v64_high2_seed${S}_align" --clips 3 \
    --whisper-model base --cache "$Z/pause_align_word_cache_v64_high2_seed${S}_base.json" --max-new-tokens 128
done
# 3) Chấm CER (Whisper small beam1), UTMOS/SV, audit -> eval_v64_*.json, clarity_v64_*.json
#    (lệnh chấm chi tiết giữ trong docs 9.30); lập v64_guard_input.json rồi chọn + trộn:
.venv/bin/python tools/vienminh_select_guarded.py --input "$Z/v64_guard_input.json" \
  --plan "$Z/long64_selected_plan.json" --report "$Z/v64_guarded_selection_report.json"
.venv/bin/python tools/vienminh_select_seeds.py --base-dir "$Z/v63_long20_selected" \
  --out-dir "$Z/v64_long20_selected" --plan "$Z/long64_selected_plan.json"
```

- Artifact chính v6.4: `long63_refine_h1/h2.jsonl` (10+5 clip), `long64_refine8*.jsonl` (5+3+8 clip),
  `v64_high1_seed{100,200}/`, `v64_high2_seed{100,200}/` (và `_align/`), `v64_high1_seed{300,400,500}/`,
  `v64_high2_seed{300,400,500}/` (và `_align/`), `eval_v64_high1_seed{100,200}.json`,
  `eval_v64_high2_seed{100,200}.json`, `eval_v64_seed300_500.json`,
  `clarity_v64_high1_seed{100,200}.json`, `clarity_v64_high2_seed{100,200}.json`,
  `clarity_v64_seed300_500.json`, `v64_guard_input.json`, `long64_selected_plan.json`,
  `v64_guarded_selection_report.json`, `long64_full_plan.json`, `v64_long20_selected/`
  (+ `pause_align_summary.json`), `v64_long_metrics.json`, `v64_long_dnsmos.json`,
  `v64_long_audit.json`, `v64_long_clarity20.json`.
- `vienminh_select_guarded.py`: cổng bảo vệ + xếp hạng 6 tiêu chí; test
  `tests/test_vienminh_select_guarded.py` (12 test). Plan giữ 18 clip của v6.3; điều kiện
  `--clips` của seed 100/200 là 10/5, seed 300–500 là 5/3.

### Cách tạo bộ QA v6.2 (nền QA)

Tóm tắt các bước (lệnh đầy đủ và manifest ở docs 9.28):

```sh
Z=artifacts/zerotts_2026_12_31
PY=/Users/mps/dvchd/.venvs/zerotts/bin/python
# QA20 seed 0 với reference mid
HF_HUB_OFFLINE=1 "$PY" tools/vienminh_zerotts_synth.py \
  --manifest data/vienminh/new_prepare_input_19_clean/manifests/natural/qa_eval_long_nr95.jsonl \
  --reference "$Z/ref_qa_mid_0020_0057.wav" --voice-name thay_qa_mid \
  --out-dir "$Z/qa20_refmid_seed0" --seed 0 --sample-rate 24000
# Seed 100/200 cho 11 clip yếu (qa_refmid_refine.jsonl) -> qa_refine_seed100/200
# Trộn 10 clip đã chọn -> qa20_refmid_bestseed
# Chèn nhịp thật 20 clip -> v62_qa20_refmid_realplan; rawtrim 4 clip -> v62_qa_rawtrim4;
# trộn 3 clip rawtrim (0020, 0021, 0103) + giữ 0152 bản realplan -> v62_qa20_refmid_final
```

- Artifact chính QA v6.2: `ref_qa_mid_0020_0057.wav`, `qa_refmid_refine.jsonl`,
  `qa_refine_seed100/`, `qa_refine_seed200/`, `seed_plan_qa_refmid.json`, `qa20_refmid_seed0/`,
  `qa20_refmid_bestseed/`, `v62_qa20_refmid_realplan/`, `v62_qa_rawtrim4/`,
  `v62_qa20_refmid_final/` (+ `build_notes.json`), `v62_qa_metrics.json`, `v62_qa_dnsmos.json`,
  `v62_qa_clarity20.json`, `v62_qa_audit.json`.

### Cách tạo bộ QA v6.3 (vòng v6.5)

```sh
cd /Users/mps/dvchd/ViFastTts
Z=artifacts/zerotts_2026_12_31
PY=/Users/mps/dvchd/.venvs/zerotts/bin/python

# 1) Căn nhịp lại seed 0/100/200 cho 11 clip yếu (manifest qa_refmid_refine.jsonl)
for S in 0 100 200; do
  case $S in 0) IN="$Z/qa20_refmid_seed0";; 100) IN="$Z/qa_refine_seed100";; 200) IN="$Z/qa_refine_seed200";; esac
  .venv/bin/python tools/vienminh_pause_align.py --manifest "$Z/qa_refmid_refine.jsonl" \
    --in-dir "$IN" --out-dir "$Z/v63_qa_seed${S}_align" --clips 11 \
    --whisper-model base --cache "$Z/pause_align_word_cache_v63_qa_seed${S}_base.json" --max-new-tokens 128
done
# 2) Sinh seed 300/400/500 cho 13 clip và 600/700/800 cho 8 clip
for S in 300 400 500; do
  HF_HUB_OFFLINE=1 "$PY" tools/vienminh_zerotts_synth.py --manifest "$Z/qa_v63_refine13.jsonl" \
    --reference "$Z/ref_qa_mid_0020_0057.wav" --voice-name thay_qa_mid \
    --out-dir "$Z/v63_qa_seed$S" --seed $S --sample-rate 24000
done
for S in 600 700 800; do
  HF_HUB_OFFLINE=1 "$PY" tools/vienminh_zerotts_synth.py --manifest "$Z/qa_v63_refine8.jsonl" \
    --reference "$Z/ref_qa_mid_0020_0057.wav" --voice-name thay_qa_mid \
    --out-dir "$Z/v63_qa_seed$S" --seed $S --sample-rate 24000
done
# 3) Chèn nhịp thật (Whisper base, trần 128 token) cho seed 300–500 (13 clip) và 600–800 (8 clip)
for S in 300 400 500; do
  .venv/bin/python tools/vienminh_pause_align.py --manifest "$Z/qa_v63_refine13.jsonl" \
    --in-dir "$Z/v63_qa_seed$S" --out-dir "$Z/v63_qa_seed${S}_align" --clips 13 \
    --whisper-model base --cache "$Z/pause_align_word_cache_v63_qa_seed${S}_base.json" --max-new-tokens 128
done
for S in 600 700 800; do
  .venv/bin/python tools/vienminh_pause_align.py --manifest "$Z/qa_v63_refine8.jsonl" \
    --in-dir "$Z/v63_qa_seed$S" --out-dir "$Z/v63_qa_seed${S}_align" --clips 8 \
    --whisper-model base --cache "$Z/pause_align_word_cache_v63_qa_seed${S}_base.json" --max-new-tokens 128
done
# 4) Chấm CER/WER (Whisper small beam1), UTMOS/SV, audit; lập v63_qa_guard_input.json rồi chọn:
.venv/bin/python tools/vienminh_select_guarded.py --input "$Z/v63_qa_guard_input.json" \
  --plan "$Z/qa_v63_selected_plan.json" --report "$Z/v63_qa_guarded_report.json"
# 5) Trộn 4 clip mới lên nền QA v6.2
.venv/bin/python tools/vienminh_select_seeds.py --base-dir "$Z/v62_qa20_refmid_final" \
  --out-dir "$Z/v63_qa20_final" --plan "$Z/qa_v63_selected_plan.json"
```

- Artifact chính QA v6.3: `qa_v63_refine13.jsonl` (13 clip), `qa_v63_refine8.jsonl` (8 clip),
  `v63_qa_seed{0,100,200}_align/` (tái căn nhịp từ 3 bộ seed cũ, không synth lại),
  `v63_qa_seed{300,...,800}/` + `_align/`, `eval_v63_qa_seed_align.json`,
  `eval_v63_qa_seed300_500.json`, `eval_v63_qa_seed600_800.json`, `clarity_v63_qa_*` (3 file),
  `v63_qa_guard_input.json`, `qa_v63_selected_plan.json`, `v63_qa_guarded_report.json`,
  `v63_qa20_final/` (+ `pause_align_summary.json` gộp có `source` + `build_notes.json`),
  `v63_qa_metrics.json`, `v63_qa_dnsmos.json`, `v63_qa_audit.json`, `v63_qa_clarity20.json`.
- Lệnh chấm UTMOS/SV và DNSMOS giống v6.4 (script local trong `/tmp` lúc chạy, kết quả JSON đã lưu
  trong `artifacts/`); chi tiết đầy đủ ở docs 9.31.

### Số đo chính (v6.5 cuối; giảng dài = v6.4, QA = v6.3, câu ngắn = v6.0)

| Bộ | Thật | v4f cũ | v5.1 F5 | v6.1 | v6.2 | v6.3 | v6.4 | **v6.5** |
|---|---|---|---|---|---|---|---|---|
| CER long20 / WER | 0,150 / 0,239 | 0,154 / 0,278 | 0,073 / 0,118 | 0,078 / 0,125 | 0,078 / 0,125 | 0,064 / 0,104 | **0,061 / 0,098** | 0,061 / 0,098 |
| CER QA10 / WER | 0,197 / 0,299 | 0,124 / 0,231 | 0,148 / 0,176 | 0,110 / 0,143 | **0,079 / 0,105** | 0,079 / 0,105 | 0,079 / 0,105 | 0,079 / 0,105 |
| CER QA20 / WER | — | — | — | 0,129 / 0,173 | 0,086 / 0,118 | 0,086 / 0,118 | 0,086 / 0,118 | **0,085 / 0,118** |
| CER short5 / WER | — | 0,144 / 0,298 | **0,004 / 0,010** | 0,026 / 0,078 | 0,026 / 0,078 | 0,026 / 0,078 | 0,026 / 0,078 | 0,026 / 0,078 |
| UTMOS long / QA / short | 1,81 / 1,97 / — | 1,62 / 1,57 / 1,43 | 2,11 / 2,06 / 2,15 | 2,62 / 2,40 / 2,58 | 2,62 / 2,93 / 2,58 | 2,64 / 2,93 / 2,58 | **2,66** / 2,93 / 2,58 | 2,66 / **2,95** / 2,58 |
| DNSMOS long SIG / OVR | 3,27 / 3,00 | 2,73 / 2,52 | 3,36 / 3,05 | 3,51 / 3,22 | 3,51 / 3,22 | 3,49 / 3,20 | 3,49 / 3,20 | 3,49 / 3,20 |
| DNSMOS QA SIG / OVR | — | — | 3,51 / 3,26 | 3,49 / 3,22 | 3,56 / 3,30 | 3,56 / 3,30 | 3,56 / 3,30 | 3,55 / 3,29 |
| WavLM-SV long / QA | 0,917 / — | 0,928 / 0,925 | 0,917 / 0,942 | 0,938 / 0,937 | 0,938 / 0,951 | 0,944 / 0,951 | 0,943 / 0,951 | 0,943 / **0,952** |

- **Giảng dài v6.4:** UTMOS 2,6605; SV 0,9433; DNSMOS OVRL/SIG/BAK/P808
  3,2018/3,4927/4,0411/3,7731; CER 0,0608 (median 0,0463) / WER 0,0976 (median 0,0826);
  F0 128,905 vs 128,428; |slope| 525,63 vs 496,14; centroid 564,84 vs 622,05; HNR 2,78 vs 1,52;
  duration 8,707 vs 9,692; pause 3,55/2,371/0,754 vs 5,40/3,275/0,651; rate 2,977 vs 2,650;
  range 7,045 vs 7,151; std 3,053 vs 3,108; energy 17,412 vs 23,009.
  So v6.3: UTMOS 2,6407, SV 0,9438, CER 0,0644 / WER 0,1041, F0 128,262, |slope| 501,43,
  centroid 565,07, DNSMOS 3,1985/3,4890 — v6.4 tăng nhẹ UTMOS/CER/WER, DNSMOS gần như không đổi,
  |slope| tăng nhẹ (0025 seed 300).
- **Trả lời QA v6.3 (mới):** UTMOS 2,9536; SV 0,9516; DNSMOS OVRL/SIG/BAK/P808
  3,2925/3,5529/4,0984/3,8674; CER20 0,0848 (median 0,0831) / WER20 0,1178 (median 0,1111); CER10
  0,0787 / WER10 0,1050; F0 117,832 vs 126,057; centroid 365,4 vs 392,5; duration 8,2435 vs 9,5518;
  pause 3,90/1,894/0,480 vs 6,00/3,066/0,555; |slope| 676,41 vs 508,92; HNR 2,391 vs 1,841.
- **Trả lời v6.2 (nền QA):** UTMOS 2,9256; SV 0,9508; DNSMOS 3,2959/3,5554/4,1015/3,8737; CER20
  0,0864 / WER20 0,1178; CER10 0,0787 / WER10 0,1050; F0 117,441 vs 126,057; centroid 364,915
  vs 392,46; duration 8,220 vs 9,552; pause 4,00/1,900/0,467 vs 6,00/3,066/0,555; |slope| 736,94
  vs 508,92; HNR 2,348 vs 1,841.
- **Câu ngắn (v6.0):** CER 0,0265 / WER 0,0777, UTMOS 2,5811, TB 5,39 s.

**Điểm còn lệch/đánh đổi:** Giảng dài v6.4 có UTMOS và CER/WER tốt hơn v6.3, F0 vẫn sát thật,
nhưng centroid vẫn tối ~57 Hz so với thật (565 vs 622) — không cải thiện toàn cục; HNR cao hơn
thật (2,78 vs 1,52); |slope| tăng nhẹ 526 vs thật 496 vì 0025 seed 300; nhịp 3,55/2,37 s vẫn ít
hơn thật 5,40/3,28 s, thời lượng ngắn hơn ~1 s. QA v6.3 vẫn thấp F0 ~1,2 st, centroid 365 vs 392,
thời lượng ngắn hơn ~1,3 s, |slope| 676 vs 509 — đã giảm ~60,5 so v6.2 nhưng còn cao hơn thật ~167;
nhịp 3,90/1,894 vs 6,00/3,066 s; DNSMOS giảm rất nhẹ ~0,003; HNR 2,39 vs 1,84. Clip cá biệt còn yếu:
long0004 5,01 vs thật 8,05 s; long0031 6,27 vs 9,69 s; long0027 CER 0,211; long0014 SV 0,823 /
F0 151 vs 130,5 Hz; QA0053 CER 0,204; QA0016 3,81 vs thật 7,21 s, |slope| 2.737 vs 782; QA0103
rawtrim 5,56 vs thật 11,07 s; QA0159 CER 0 nhưng F0 113,9 vs 139,2 Hz (đã cải thiện từ 111,1);
QA0066 demo CER 0,115 > trung bình 0,085; QA0068 demo F0 119,8 vs 125,5 Hz, centroid 320 vs 385.
**Tất cả reference (v6.1, high1, high2, QA mid) ghép từ clip trong bộ eval**,
một số trùng clip đích; chọn per-clip/seed/nhịp dùng bản thật — chưa phải pipeline tự động cho
văn bản mới. Chưa có tai người xác nhận “đã hết rè/méo”; QA0066, QA0068, 4 clip QA v6.3 mới và
0017/0025 mới chỉ được máy đo, con chưa nghe trực tiếp.

### Thí nghiệm đã loại (v6.0, giữ nguyên)

- **F5 + BigVGAN v2 24 kHz/100 band**: cùng clip/seed 0004, Vocos UTMOS 2,44 / SV 0,897 / HNR 1,18;
  BigVGAN UTMOS 1,44 / SV 0,748 / HNR −1,56, centroid 1392 Hz ⇒ mel F5 không khớp, loại.
- **VieNeu v3 Turbo** 5 clip: raw UTMOS 2,52 / SV 0,876 / centroid 466 / 5,96 s (thật 9,36); có dấu
  câu UTMOS 2,58 / SV 0,864 / 6,43 s ⇒ nói nhanh, giọng tối hơn ZeroTTS (cùng 5 clip: 2,68/0,895).
- **ZeroTTS + reference dịch +1,3 st (WORLD)**: F0 129,8 vs 122,1 Hz nhưng SV 0,895→0,856, UTMOS
  2,68→2,64, centroid 694→762 ⇒ loại.
- **Dấu câu đưa vào ZeroTTS** (long5): CER 0,077→0,097, UTMOS 2,68→2,61, thời lượng 5,89→5,14 s ⇒ không dùng.

### Bản v4f cũ (B) và v5.1 F5 (C)

v4f = decoder v2 + postnet (`ckpt_1500`) + style + long-pause + Vocos denoise-HF + reference
F0/WORLD; giảng dài dùng pause head cải tiến (`pause_swap_joint50.pt`), QA/short dùng v4f gốc
(`v4f_clean_qa20`, `v4f_clean_short5`). v5.1 = F5-TTS ViVoice 6000h + Vocos gốc, cắt im lặng đầu/cuối
+ giãn pause B/D/A, reference 0005 (giảng dài/ngắn) và QA0044 (trả lời).

## Build site local

```sh
cd /Users/mps/dvchd/ViFastTts
./deploy/vienminh_demo/stage_audio.sh
```

Script kiểm đủ **35 file WAV**, copy, rồi chạy
`tools/vienminh_level_match.py --dir "$SITE/audio" --target-rms 0.05 --peak-ceiling 0.95`.
Kiểm nhanh sau stage v6.5: 35 audio + index + robots = 37 file; tất cả 35 WAV 24 kHz mono;
peak tối đa **0,6645**, 0 mẫu cắt đỉnh (QA0068 A thật có peak 0,665).

## Deploy lên jp

```sh
cd /Users/mps/dvchd/ViFastTts
STAMP=$(date +%Y%m%d-%H%M%S)
ssh root@jp "tar -czf /tmp/vienminh-demo-before-$STAMP.tgz -C /opt vienminh-demo; mkdir -p /opt/vienminh-demo/site"
rsync -a deploy/vienminh_demo/docker-compose.yml deploy/vienminh_demo/nginx.conf \
  root@jp:/opt/vienminh-demo/
rsync -a --delete artifacts/naturalness_2026_12_28/web_vienminh/site/ \
  root@jp:/opt/vienminh-demo/site/
ssh root@jp 'chmod -R a+rX /opt/vienminh-demo/site && cd /opt/vienminh-demo && docker compose up -d'
```

Kiểm chứng:

```sh
curl -fsS https://tts.vifast.org/vienminh-demo/healthz
curl -fsS -o /dev/null -w '%{http_code} %{content_type}\n' \
  'https://tts.vifast.org/vienminh-demo/audio/long/1_v64.wav?v=65'
curl -fsS -o /dev/null -w '%{http_code} %{content_type}\n' \
  'https://tts.vifast.org/vienminh-demo/audio/qa/v62.wav?v=65'
curl -fsS -o /dev/null -w '%{http_code} %{content_type}\n' \
  'https://tts.vifast.org/vienminh-demo/audio/qa2/v63.wav?v=65'
curl -fsS -o /dev/null -w '%{http_code}\n' \
  'https://tts.vifast.org/vienminh-demo/audio/long/1_v63.wav'   # phải 404 sau v6.4
curl -fsS -o /dev/null -w '%{http_code}\n' \
  'https://tts.vifast.org/vienminh-demo/audio/long/1_v61.wav'   # cũng phải 404
curl -fsS 'https://tts.vifast.org/vienminh-demo/?v=65' | grep -F 'v6.5'
```

Trang có `noindex`, `robots.txt` chặn và `X-Robots-Tag`; chỉ chia sẻ link cho người cần nghe.
Deploy v6.5 (01/01/2027 03:07 JST): backup `/tmp/vienminh-demo-before-20270101-030703.tgz`
(7,4 MB); **37/37 file md5 khớp** local–remote; **35/35 audio trả 200 `audio/wav`**; title v6.5;
`/healthz` ok; `index.html` local/live md5 `78604a2daa1471ebe9cbc887a8bfdf45`; các đường cũ
`audio/long/1_v63.wav`, `audio/long/1_v6.wav`, `audio/qa/v61.wav` đều 404; `audio/qa/v62.wav` và
`audio/qa2/v63.wav`, `audio/qa2/real.wav` 200; `X-Robots-Tag: noindex, nofollow`; container
`vienminh-demo` healthy. Trang đang phát tại https://tts.vifast.org/vienminh-demo/?v=65, chờ thầy
nghe A/B/C/D (nhất là QA0066, QA0068 mới, rồi 0017/0025).

**Kiểm tra v6.5:** full pytest **3069 passed, 24 skipped**; ruff các file Python thay đổi sạch (toàn repo còn 40 lỗi cũ ngoài phạm vi, không lỗi mới ở file vienminh); `bash -n deploy/vienminh_demo/stage_audio.sh` và `git diff --check` sạch; không thêm code Python trong vòng QA v6.3 nên vẫn dùng `tools/vienminh_select_guarded.py` (12 test) và các tool đo đã có.

## Lịch sử chẩn đoán & số đo đầy đủ

Xem `docs/VIENMINH_NATURAL_V3.md` (mục 9.22 ZeroTTS, 9.23–9.24 F5/v5, 9.25 v5.1, 9.26 v6.0,
9.27 v6.1, 9.28 v6.2, 9.29 v6.3, 9.30 v6.4, 9.31 QA v6.3 / v6.5).
