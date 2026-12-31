# Trang nghe thử Viên Minh v6.3 — ZeroTTS, giảng dài chọn giọng mẫu theo clip

Trang tĩnh để thầy nghe A/B/C/D qua internet: **https://tts.vifast.org/vienminh-demo/?v=63**

Dùng chung host + cert Let's Encrypt của `tts.vifast.org`; router Traefik `PathPrefix(/vienminh-demo)`
ưu tiên 1000, strip prefix rồi trỏ vào container nginx tĩnh. Không cần cấp cert mới.

- `index.html` — trang nghe (self-contained CSS/JS, không gọi mạng ngoài).
- `docker-compose.yml` + `nginx.conf` — container nginx join network `coolify`, router PathPrefix trên `jp`.
- `stage_audio.sh` — copy audio từ `artifacts/` vào `artifacts/naturalness_2026_12_28/web_vienminh/site/`
  (audio không commit), kiểm đủ 31 WAV rồi cân mức RMS bằng `tools/vienminh_level_match.py`.
- Audio không nằm trong git; stage lại từ `artifacts/` mỗi khi đổi bản.

## Bố cục v6.3 (01/01/2027)

v6.3 **chỉ đổi phần giảng dài**; phần trả lời giữ nguyên v6.2, câu ngắn giữ nguyên v6.0.
Ba phần trong một bản D: **giảng dài v6.3 · trả lời v6.2 · câu ngắn v6.0**.

### Giảng dài v6.3: chọn per-clip giữa ba bộ reference

Ngoài v6.1 (`ref_teacher_0005_0006.wav`, đã chọn seed tốt + chèn nhịp thật), con đã sinh thêm hai
bộ long20 hoàn chỉnh (raw seed 0):

- **high1** — reference `ref_long_high_0025_0032.wav` (ghép long 0025 + 0032, F0 mean 135,2 Hz);
- **high2** — reference `ref_long_high_0026_0031.wav` (ghép long 0026 + 0031, F0 mean 143,9 Hz).

Cả high1 (đủ 20 clip) và high2 (9 clip có khả năng thắng: 0006, 0008, 0014, 0019, 0024, 0026,
0027, 0028, 0031) được cắt biên + chèn nhịp thật bằng `tools/vienminh_pause_align.py` với
**Whisper base** và `--max-new-tokens 128` (nhanh hơn small, tránh kẹt do lặp; v6.1 vẫn dùng small).
Sau đó mỗi clip được chọn từ ba ứng viên v6.1 / high1 / high2 theo **xếp hạng bằng nhau trên 6 tiêu
chí**: CER, UTMOS, SV, |F0 − thật|, |centroid − thật|, |thời lượng − thật| (tie-break UTMOS rồi CER).
Kết quả: **10 clip high1, 5 clip high2, 5 clip giữ v6.1**:

| Nguồn D | Clip |
|---|---|
| high1 | 0004, 0005, 0006, 0015, 0017, 0020, 0025, 0031, 0032, 0034 |
| high2 | 0014, 0024, 0026, 0027, 0028 |
| v6.1 | 0008, 0019, 0023, 0029, 0033 |

Plan: `artifacts/zerotts_2026_12_31/long63_seed_plan.json`; trộn bằng
`tools/vienminh_select_seeds.py --base-dir v61_long20_best_realplan --out-dir v63_long20_selected
--plan long63_seed_plan.json`; `pause_align_summary.json` của bản cuối là bản gộp từ 3 nguồn
(có trường `source` từng clip). Kết quả 20 clip giảng dài (trước cân mức trang):

- **UTMOS 2,6407**, **SV 0,9438**, **CER 0,0644** (median 0,0557) / **WER 0,1041** (median 0,0896).
  So v6.1: UTMOS 2,6151, SV 0,9380, CER 0,0785 / WER 0,1254; so F5: CER 0,073 / WER 0,118,
  UTMOS 2,11 — **v6.3 đã tốt hơn F5 về CER/WER, UTMOS, SV**.
- **F0 128,262 Hz vs thật 128,428** (v6.1 119,184); **|slope| 501,43 vs thật 496,14 cents/s**
  (v6.1 593,72); F0 range 7,146 vs thật 7,151; std 3,054 vs 3,108.
- DNSMOS OVRL/SIG/BAK/P808 **3,1985 / 3,4890 / 4,0394 / 3,7749** (v6.1 3,2211 / 3,5104 / 4,0475 /
  3,7650 — giảm nhẹ ~0,02 OVR/SIG, BAK; P808 tăng nhẹ).
- Centroid **565,1 Hz vs thật 622,1** (v6.1 565,8 — không cải thiện toàn cục; khoảng cách
  log-centroid từng clip giảm 0,433 → 0,330 nhờ chọn per-clip); HNR 2,79 vs thật 1,52.
- Thời lượng **8,722 s** vs thật 9,692 (v6.1 8,847); pause **3,55 nhịp / 2,360 s / 0,751**
  vs thật 5,40 / 3,275 / 0,650 (v6.1 3,85 / 2,228 / 0,569).

**Minh bạch về reference:** cả ba reference giảng dài đều ghép từ clip thật trong long20 —
v6.1 dùng 0005+0006, high1 dùng 0025+0032, high2 dùng 0026+0031 — nên một số clip được dùng
chính giọng thật của nó làm reference (ví dụ demo 0025 và 0032 nằm trong high1; 0017 thì không).
Đây là **best-of-N cho bộ eval/demo**, không phải kiểm định tổng quát trên văn bản mới; cả ba
reference đều cần bản thật/clip mẫu.

### Phần trả lời v6.2 (giữ nguyên trong v6.3)

Trên 5 clip QA đầu, seed 0, reference **mid = ghép QA0020 + QA0057** (`ref_qa_mid_0020_0057.wav`,
19,63 s, F0 mean 130,4 Hz, voice `thay_qa_mid`) cho CER 0,101 / UTMOS 3,02 / SV 0,936 / centroid
376 Hz (bản thật F0 122,0 / centroid 362); so reference giảng dài cũ CER 0,219 / UTMOS 2,50 /
centroid 444. Trên QA20 seed 0: CER20 0,166 → 0,107, UTMOS 2,39 → 2,97, SV 0,934 → 0,945,
centroid 535 → 380 Hz (thật 392). Sau đó chọn seed cho 10 clip yếu + best-of nhịp theo CER.
Kết quả QA20 cuối (trước cân mức trang):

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

CER 0,0265 / WER 0,0777; UTMOS 2,5811; TB 5,39 s. Không đổi qua v6.1–v6.3.

### Audio trên trang

| Thư mục audio | Nguồn local |
|---|---|
| `audio/long/{1,2,3}_{real,old,f5,v63}.wav` | clip 0017, 0025, 0032; real: `artifacts/zerotts_2026_12_31/demo_v6_real/…`; old: `v4l_pswap50_long20/…`; f5: `artifacts/f5tts_2026_12_31/long20_trim_pB/…`; **v63**: `artifacts/zerotts_2026_12_31/v63_long20_selected/…` |
| `audio/qa/{real,old,f5,v62}.wav` | clip 0066; real: `demo_v6_real/7kWUC2GnBeM_0066.wav`; old: `v4f_clean_qa20/…`; f5: `qa20_q0044_trim_D/…`; v62: `v62_qa20_refmid_final/7kWUC2GnBeM_0066.wav` (seed 200, ref mid, nhịp thật 3/3) |
| `audio/short/{1..5}_{old,f5,v61}.wav` | old: `v4f_clean_short5/text_*.wav`; f5: `short5_trim_pA/text_*.wav`; v61 (thực chất là bản v6.0): `v6_short5_A/text_*.wav` |

Trang dùng `?v=63` cho mọi audio để tránh cache trình duyệt. File QA vẫn tên `v62.wav`; long đổi
thành `_v63.wav`; short vẫn `_v61.wav` (nội dung v6.0 không đổi).

### Demo v6.3

Các bảng full-set là 20 clip giảng dài / 20 clip trả lời / 5 câu ngắn chạy hàng loạt; giảng dài
chọn per-clip giữa 3 bộ, QA chọn seed/nhịp. Ba đoạn giảng và câu trả lời là clip demo chọn vì
chất lượng/nhịp — không phải một bộ duy nhất.

- **Giảng dài** (`v63_long20_selected/`, cả ba demo đều nguồn high1):
  - `0017`: 11,12 s (thật 10,64; CER 0,067 / WER 0,129; UTMOS 2,36; SV 0,986; F0 118,3 vs thật 118,6 Hz;
    centroid 589 vs thật 588; pause 5/5). F5: CER 0,208, UTMOS 1,65.
  - `0025`: 11,42 s (thật 11,72; CER 0,031 / WER 0,065; UTMOS 2,51; SV 0,950; F0 121,3 vs thật 132,3 Hz;
    centroid 519 vs thật 507; pause 4/4). F5: CER 0,054, UTMOS 2,26. Reference high1 chứa 0025.
  - `0032`: 8,96 s (thật 9,45; CER 0,035 / WER 0,074; UTMOS 2,81; SV 0,969; F0 132,6 vs thật 132,6 Hz;
    centroid 671 vs thật 666; pause 6/6). F5: CER 0,026, UTMOS 2,22. Reference high1 chứa 0032.
- **Trả lời** (`v62_qa20_refmid_final/7kWUC2GnBeM_0066.wav`, seed 200, ref mid, pause 3/3): 9,01 s
  (thật 8,41); CER 0,115 / WER 0,148; UTMOS 2,87; SV 0,961; F0 130,7 vs 142,3 Hz; centroid 333 vs
  425 Hz; pause 3/2,38 s (thật 3/2,40 s). Clip 0066 không nằm trong reference QA mid.
- **Câu ngắn** (`v6_short5_A/`): thời lượng 6,40 / 5,21 / 5,78 / 5,62 / 3,92 s (TB 5,39); CER 0,0265 /
  WER 0,0777; UTMOS 2,58.

### Seed & plan đã dùng

- **Giảng dài v6.3:** `long63_seed_plan.json` (20 clip, chọn per-clip theo rule trên); nguồn
  high1/high2 là raw seed 0 + nhịp thật, không thay seed. 5 clip giữ bản v6.1: 0008, 0019,
  0023 (seed 400), 0029, 0033 (seed 100).
- **Giảng dài v6.1 (candidate):** 0005←200 (`zt_worst_seed200`), 0014←100 (`zt_worst_seed100`),
  0015←200 (`zt_worst_seed200`), 0023←400 (`zt_more_seed400`), 0027←200 (`zt_worst_seed200`),
  0033←100 (`zt_worst_seed100`). `seed_plan_long20.json`.
- **QA v6.2:** 0016←200, 0053←200, 0066←200, 0068←100, 0078←100, 0103←100, 0120←200, 0131←100,
  0141←100, 0152←200; 0148 giữ seed 0; ngoài 11 clip giữ seed 0. `seed_plan_qa_refmid.json`.

### Cách tạo bộ giảng dài v6.3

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

### Cách tạo bộ QA v6.2 (không đổi trong v6.3)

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

### Số đo chính (v6.3 cuối; giảng dài = v6.3, QA = v6.2, câu ngắn = v6.0)

| Bộ | Thật | v4f cũ | v5.1 F5 | v6.1 | **v6.2** | **v6.3** |
|---|---|---|---|---|---|---|
| CER long20 / WER | 0,150 / 0,239 | 0,154 / 0,278 | 0,073 / 0,118 | 0,078 / 0,125 | 0,078 / 0,125 | **0,064 / 0,104** |
| CER QA10 / WER | 0,197 / 0,299 | 0,124 / 0,231 | 0,148 / 0,176 | 0,110 / 0,143 | **0,079 / 0,105** | 0,079 / 0,105 |
| CER QA20 / WER | — | — | — | 0,129 / 0,173 | **0,086 / 0,118** | 0,086 / 0,118 |
| CER short5 / WER | — | 0,144 / 0,298 | **0,004 / 0,010** | 0,026 / 0,078 | 0,026 / 0,078 | 0,026 / 0,078 |
| UTMOS long / QA / short | 1,81 / 1,97 / — | 1,62 / 1,57 / 1,43 | 2,11 / 2,06 / 2,15 | 2,62 / 2,40 / 2,58 | 2,62 / **2,93** / 2,58 | **2,64** / 2,93 / 2,58 |
| DNSMOS long SIG / OVR | 3,27 / 3,00 | 2,73 / 2,52 | 3,36 / 3,05 | 3,51 / 3,22 | 3,51 / 3,22 | 3,49 / 3,20 |
| DNSMOS QA SIG / OVR | — | — | 3,51 / 3,26 | 3,49 / 3,22 | **3,56 / 3,30** | 3,56 / 3,30 |
| WavLM-SV long / QA | 0,917 / — | 0,928 / 0,925 | 0,917 / 0,942 | 0,938 / 0,937 | 0,938 / **0,951** | **0,944** / 0,951 |

- **Giảng dài v6.3:** UTMOS 2,6407; SV 0,9438; DNSMOS OVRL/SIG/BAK/P808
  3,1985/3,4890/4,0394/3,7749; CER 0,0644 (median 0,0557) / WER 0,1041 (median 0,0896);
  F0 128,262 vs 128,428; |slope| 501,43 vs 496,14; centroid 565,07 vs 622,05; HNR 2,79 vs 1,52;
  duration 8,722 vs 9,692; pause 3,55/2,360/0,751 vs 5,40/3,275/0,650; rate 2,972 vs 2,65;
  range 7,146 vs 7,151; std 3,054 vs 3,108; energy 17,807 vs 23,009.
- **Trả lời v6.2 (giữ):** UTMOS 2,9256; SV 0,9508; DNSMOS 3,2959/3,5554/4,1015/3,8737; CER20
  0,0864 / WER20 0,1178; CER10 0,0787 / WER10 0,1050; F0 117,441 vs 126,057; centroid 364,915
  vs 392,46; duration 8,220 vs 9,552; pause 4,00/1,900/0,467 vs 6,00/3,066/0,555; |slope| 736,94
  vs 508,92; HNR 2,348 vs 1,841.
- **Câu ngắn (v6.0):** CER 0,0265 / WER 0,0777, UTMOS 2,5811, TB 5,39 s.

**Điểm còn lệch/đánh đổi:** Giảng dài v6.3 đã khớp F0 và độ dốc F0 gần như tuyệt đối, CER/WER
tốt hơn F5, nhưng centroid vẫn tối ~57 Hz so với thật (565 vs 622) — không cải thiện toàn cục dù
khoảng cách per-clip giảm; HNR cao hơn thật (2,79 vs 1,52); DNSMOS OVR/SIG giảm nhẹ ~0,02 so v6.1;
nhịp 3,55/2,36 s vẫn ít hơn thật 5,40/3,28 s, thời lượng ngắn hơn ~1 s. QA v6.2 vẫn thấp F0 ~1,2 st,
centroid 365 vs 392, thời lượng ngắn hơn ~1,3 s, |slope| cao hơn (737 vs 509), HNR cao hơn. Clip
cá biệt: long0004 5,01 vs thật 8,05 s; long0031 6,27 vs 9,69 s; long0027 CER 0,211; long0014 SV
0,823 / F0 151 vs 130,5 Hz; QA0053 CER 0,204; QA0159 CER 0 nhưng F0 111 vs 139 Hz; QA0066 demo
CER 0,115 > trung bình 0,086. **Tất cả reference (v6.1, high1, high2, QA mid) ghép từ clip trong
bộ eval**, một số trùng clip đích; chọn per-clip/seed/nhịp dùng bản thật — chưa phải pipeline tự
động cho văn bản mới. Chưa có tai người xác nhận “đã hết rè/méo”.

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

Script kiểm đủ **31 file WAV**, copy, rồi chạy
`tools/vienminh_level_match.py --dir "$SITE/audio" --target-rms 0.05 --peak-ceiling 0.95`.
Kiểm nhanh sau stage v6.3: 31 audio + index + robots = 33 file; tất cả 31 WAV 24 kHz mono;
peak tối đa **0,5855**, 0 mẫu cắt đỉnh.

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
  'https://tts.vifast.org/vienminh-demo/audio/long/1_v63.wav?v=63'
curl -fsS -o /dev/null -w '%{http_code} %{content_type}\n' \
  'https://tts.vifast.org/vienminh-demo/audio/qa/v62.wav?v=63'
curl -fsS -o /dev/null -w '%{http_code}\n' \
  'https://tts.vifast.org/vienminh-demo/audio/long/1_v61.wav'   # phải 404 sau v6.3
curl -fsS 'https://tts.vifast.org/vienminh-demo/?v=63' | grep -F 'v6.3'
```

Trang có `noindex`, `robots.txt` chặn và `X-Robots-Tag`; chỉ chia sẻ link cho người cần nghe.
Deploy v6.3 (01/01/2027 01:19 JST): backup `/tmp/vienminh-demo-before-20270101-011913.tgz`
(7,5 MB); **33/33 file md5 khớp** local–remote; **31/31 audio trả 200 `audio/wav`**; title v6.3;
`/healthz` ok; `index.html` local/live md5 `b6d721503db3387606e4624de58d25a0`; các đường cũ
`audio/long/1_v61.wav`, `audio/qa/v61.wav`, `audio/long/1_v6.wav` đều 404; `X-Robots-Tag:
noindex, nofollow`; container healthy. Trang đang phát tại
https://tts.vifast.org/vienminh-demo/?v=63, chờ thầy nghe A/B/C/D (nhất là D giảng dài và QA).

**Kiểm tra v6.3:** full pytest **3057 passed, 24 skipped**; ruff các file thay đổi sạch (toàn repo còn 40 lỗi cũ ngoài phạm vi); `bash -n deploy/vienminh_demo/stage_audio.sh` và `git diff --check` sạch.

## Lịch sử chẩn đoán & số đo đầy đủ

Xem `docs/VIENMINH_NATURAL_V3.md` (mục 9.22 ZeroTTS, 9.23–9.24 F5/v5, 9.25 v5.1, 9.26 v6.0,
9.27 v6.1, 9.28 v6.2, 9.29 v6.3).
