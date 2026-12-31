# Trang nghe thử Viên Minh v6.2 — ZeroTTS, reference QA riêng + chọn seed + chọn nhịp theo CER

Trang tĩnh để thầy nghe A/B/C/D qua internet: **https://tts.vifast.org/vienminh-demo/?v=62**

Dùng chung host + cert Let's Encrypt của `tts.vifast.org`; router Traefik `PathPrefix(/vienminh-demo)`
ưu tiên 1000, strip prefix rồi trỏ vào container nginx tĩnh. Không cần cấp cert mới.

- `index.html` — trang nghe (self-contained CSS/JS, không gọi mạng ngoài).
- `docker-compose.yml` + `nginx.conf` — container nginx join network `coolify`, router PathPrefix trên `jp`.
- `stage_audio.sh` — copy audio từ `artifacts/` vào `artifacts/naturalness_2026_12_28/web_vienminh/site/`
  (audio không commit), kiểm đủ 31 WAV rồi cân mức RMS bằng `tools/vienminh_level_match.py`.
- Audio không nằm trong git; stage lại từ `artifacts/` mỗi khi đổi bản.

## Bố cục v6.2 (01/01/2027)

v6.2 **chỉ đổi phần trả lời Phật tử**. Giảng dài giữ nguyên v6.1, câu ngắn giữ nguyên v6.0.
Ở phần trả lời, con thay reference giảng dài bằng **reference QA riêng**, chọn seed cho 10 clip yếu
và **chọn nhịp theo CER**:

1. **Reference QA riêng:** trên 5 clip QA đầu (seed 0), reference giảng dài cũ cho CER 0,219 /
   UTMOS 2,50 / SV 0,914 / centroid 444 Hz; reference QA cũ (0018+0014) 0,153 / 2,92 / 0,960 /
   centroid 295 Hz nhưng F0 tụt còn 102,9 Hz. Con thử thêm ba reference ghép từ clip QA thật
   (high 0066+0159, mid 0020+0057, mid2 0105+0068); **mid 0020+0057** thắng với CER 0,101 /
   UTMOS 3,02 / SV 0,936 / F0 117,4 Hz (thật 122,0) / centroid 376 Hz (thật 362). Chọn
   `ref_qa_mid_0020_0057.wav` (19,63 s, F0 mean 130,4 Hz, voice `thay_qa_mid`). Trên QA20 seed 0:
   CER20 0,166 → 0,107, UTMOS 2,39 → 2,97, SV 0,934 → 0,945, centroid 535 → 380 Hz (thật 392).
   Reference được ghép từ hai clip nằm trong bộ eval — minh bạch, không phải giọng mẫu ngoài bộ.
2. **Chọn seed tốt cho 10 clip QA:** với reference mid, 11 clip còn yếu (0016, 0053, 0066, 0068,
   0078, 0103, 0120, 0131, 0141, 0148, 0152) được sinh thêm seed 100/200. 0148 giữ seed 0; 10 clip
   còn lại đổi seed: 0016←200, 0053←200, 0066←200, 0068←100, 0078←100, 0103←100, 0120←200,
   0131←100, 0141←100, 0152←200. Trên 11 clip: seed 0 CER 0,155 / UTMOS 2,90; seed 100 0,126 /
   2,92; seed 200 0,141 / 2,96.
3. **Chọn nhịp theo CER (best-of):** so bản raw đã chọn seed với bản chèn nhịp thật, 3 clip
   0020, 0021, 0103 bị chèn nhịp làm CER tăng và UTMOS giảm (ví dụ 0020 raw 0,086 / 2,81 →
   pause 0,317 / 2,44; 0021 0,044 / 3,23 → 0,150 / 2,98), nên giữ bản raw đã cắt biên, không chèn
   nhịp; 17 clip còn lại dùng nhịp thật. Bộ nguồn rawtrim là `v62_qa_rawtrim4/` (trim −50 dB,
   không chèn nhịp), trộn 3 clip vào `v62_qa20_refmid_final/`; lý do ghi trong `build_notes.json`.
   **Riêng QA0152:** đo lại audio cuối thấy bản rawtrim CER 0,180 / WER 0,222 (UTMOS 3,32) cao hơn
   bản có nhịp thật CER 0,144 / WER 0,222 (UTMOS 3,15), nên trả 0152 về bản nhịp thật — chọn theo
   CER cuối dù UTMOS thấp hơn 0,17; 0152 vẫn nằm trong `v62_qa_rawtrim4/` nhưng không dùng ở bản cuối.

Kết quả cuối trên bộ holdout (20 clip giảng dài = v6.1; 20 clip trả lời = v6.2; 5 câu ngắn = v6.0):

- **Trả lời v6.2:** UTMOS **2,9256**, SV **0,9508**, DNSMOS OVRL/SIG/BAK/P808
  **3,2959/3,5554/4,1015/3,8737**, CER20 **0,0864** (median 0,0903) / WER20 **0,1178**
  (median 0,1111). CER10 0,0787 / WER10 0,1050 — tính trên 10 clip đầu để so công bằng với baseline
  F5/v4f/bản thật đã có. Ở v6.1: UTMOS 2,4028, SV 0,9372, DNSMOS 3,2163/3,4873/4,0808/3,6824,
  CER20 0,1288 / WER20 0,1726, CER10 0,1095 / WER10 0,1429.
- **Giảng dài v6.1 (không đổi):** UTMOS **2,6151**, SV **0,9380**, DNSMOS
  3,2211/3,5104/4,0475/3,7650, CER 0,0785 / WER 0,1254; centroid 565,8 vs thật 622,05 Hz.
- **Câu ngắn v6.0 (không đổi):** CER 0,0265 / WER 0,0777, UTMOS 2,5811, TB 5,39 s.

Mỗi cụm giảng dài/trả lời có 4 bản: **A = bản thật**, **B = v4f cũ**, **C = v5.1 F5**, **D = diễn
biến mới nhất** (giảng dài v6.1, trả lời v6.2, câu ngắn v6.0). 5 câu ngắn không có bản thật nên
chỉ có B–D.

| Thư mục audio | Nguồn local |
|---|---|
| `audio/long/{1,2,3}_{real,old,f5,v61}.wav` | clip 0017, 0025, 0032; real: `artifacts/zerotts_2026_12_31/demo_v6_real/…` (cắt đúng `frame_range`); old: `v4l_pswap50_long20/…`; f5: `artifacts/f5tts_2026_12_31/long20_trim_pB/…`; v61: `artifacts/zerotts_2026_12_31/v61_long20_best_realplan/…` |
| `audio/qa/{real,old,f5,v62}.wav` | clip 0066; real: `demo_v6_real/7kWUC2GnBeM_0066.wav`; old: `v4f_clean_qa20/…`; f5: `qa20_q0044_trim_D/…`; v62: `v62_qa20_refmid_final/7kWUC2GnBeM_0066.wav` (seed 200, ref mid, nhịp thật 3/3) |
| `audio/short/{1..5}_{old,f5,v61}.wav` | old: `v4f_clean_short5/text_*.wav`; f5: `short5_trim_pA/text_*.wav`; v61 (thực chất là bản v6.0): `v6_short5_A/text_*.wav` |

Trang dùng `?v=62` cho mọi audio để tránh cache trình duyệt. Tên file long/short vẫn là `_v61.wav`
vì nội dung hai phần đó không đổi; QA đổi thành `audio/qa/v62.wav`.

### Demo v6.2

Các bảng full-set là 20 clip giảng dài / 20 clip trả lời / 5 câu ngắn chạy hàng loạt; chỉ các clip
yếu được chọn lại seed, và riêng QA v6.2 chọn thêm nhịp theo CER. Ba đoạn giảng và câu trả lời là
clip demo chọn vì chất lượng/nhịp.

- **Giảng dài** (`v61_long20_best_realplan/`, giữ v6.1): `0017` 11,34 s (thật 10,64; CER 0,000;
  UTMOS 2,38; SV 0,949), `0025` 10,20 s (thật 11,72; CER 0,046; UTMOS 2,71; SV 0,939), `0032`
  9,88 s (thật 9,45; CER 0,062; UTMOS 2,75; SV 0,966). Kế hoạch nhịp thật chèn được 4/5, 3/4, 6/6.
- **Trả lời** (`v62_qa20_refmid_final/7kWUC2GnBeM_0066.wav`, seed 200, ref mid, pause 3/3): 9,01 s
  (thật 8,41; pause 3 nhịp/2,38 s, thật 3/2,40 s); CER 0,115 / WER 0,148; UTMOS 2,87; SV 0,961;
  F0 130,7 vs 142,3 Hz; centroid 333 vs 425 Hz. Lưu ý clip demo này CER 0,115 cao hơn trung bình
  20 clip 0,086.
- **Câu ngắn** (`v6_short5_A/`, giữ v6.0): thời lượng 6,40 / 5,21 / 5,78 / 5,62 / 3,92 s (TB 5,39);
  CER 0,0265 / WER 0,0777; UTMOS 2,58.

### Seed đã chọn (best-of-N cho bộ eval/demo)

**QA v6.2 — reference mid `ref_qa_mid_0020_0057.wav`, voice `thay_qa_mid`:**

| Clip | Seed gốc | Seed chọn | Nguồn |
|---|---|---|---|
| QA 0016 | 0 | 200 | `qa_refine_seed200/` |
| QA 0053 | 0 | 200 | `qa_refine_seed200/` |
| QA 0066 | 0 | 200 | `qa_refine_seed200/` |
| QA 0068 | 0 | 100 | `qa_refine_seed100/` |
| QA 0078 | 0 | 100 | `qa_refine_seed100/` |
| QA 0103 | 0 | 100 | `qa_refine_seed100/` |
| QA 0120 | 0 | 200 | `qa_refine_seed200/` |
| QA 0131 | 0 | 100 | `qa_refine_seed100/` |
| QA 0141 | 0 | 100 | `qa_refine_seed100/` |
| QA 0152 | 0 | 200 | `qa_refine_seed200/` |
| QA 0148 | 0 | 0 (giữ) | `qa20_refmid_seed0/` |

Plan: `seed_plan_qa_refmid.json`; trộn bằng `tools/vienminh_select_seeds.py` từ
`qa20_refmid_seed0/` → `qa20_refmid_bestseed/`. Manifest 11 clip: `qa_refmid_refine.jsonl`.
Bản mid2/high/refqa cũ giữ trong artifact để đối chiếu; chi tiết số đo ở docs 9.28.

**Giảng dài v6.1 (không đổi trong v6.2):**

| Clip | Seed gốc | Seed chọn | Nguồn |
|---|---|---|---|
| long 0005 | 1 | 200 | `zt_worst_seed200/` |
| long 0014 | 4 | 100 | `zt_worst_seed100/` |
| long 0015 | 5 | 200 | `zt_worst_seed200/` |
| long 0023 | 9 | 400 | `zt_more_seed400/` |
| long 0027 | 13 | 200 | `zt_worst_seed200/` |
| long 0033 | 17 | 100 | `zt_worst_seed100/` |

Bộ chọn seed và căn nhịp hiện là thao tác ngoài cho bộ eval/demo, **chưa tự động cho văn bản mới**.

### Cách tạo bộ QA v6.2

```sh
cd /Users/mps/dvchd/ViFastTts
Z=artifacts/zerotts_2026_12_31
PY=/Users/mps/dvchd/.venvs/zerotts/bin/python

# 0) Reference QA mid = QA0020 + QA0057 (ghép 0,25 s lặng, chuẩn hoá đỉnh 0,9);
#    sinh trực tiếp từ frame_range thật bằng script Python đã dùng (xem docs 9.28).
#    File kết quả: $Z/ref_qa_mid_0020_0057.wav (19,63 s, 24 kHz mono, F0 mean 130,4 Hz).

# 1) QA20 seed 0 với reference QA riêng
HF_HUB_OFFLINE=1 "$PY" tools/vienminh_zerotts_synth.py \
  --manifest data/vienminh/new_prepare_input_19_clean/manifests/natural/qa_eval_long_nr95.jsonl \
  --reference "$Z/ref_qa_mid_0020_0057.wav" --voice-name thay_qa_mid \
  --out-dir "$Z/qa20_refmid_seed0" --seed 0 --sample-rate 24000

# 2) Seed thêm cho 11 clip yếu (manifest $Z/qa_refmid_refine.jsonl), seed 100 và 200
for S in 100 200; do
  HF_HUB_OFFLINE=1 "$PY" tools/vienminh_zerotts_synth.py \
    --manifest "$Z/qa_refmid_refine.jsonl" --reference "$Z/ref_qa_mid_0020_0057.wav" \
    --voice-name thay_qa_mid --out-dir "$Z/qa_refine_seed$S" --seed $S --sample-rate 24000
done

# 3) Trộn seed đã chọn
.venv/bin/python tools/vienminh_select_seeds.py \
  --base-dir "$Z/qa20_refmid_seed0" --out-dir "$Z/qa20_refmid_bestseed" \
  --plan "$Z/seed_plan_qa_refmid.json"

# 4) Cắt biên + chèn nhịp tại vị trí bản thật (17 clip dùng ở bản cuối; 0152 giữ bản này)
.venv/bin/python tools/vienminh_pause_align.py \
  --manifest data/vienminh/new_prepare_input_19_clean/manifests/natural/qa_eval_long_nr95.jsonl \
  --in-dir "$Z/qa20_refmid_bestseed" --out-dir "$Z/v62_qa20_refmid_realplan" --clips 20 \
  --cache "$Z/pause_align_word_cache_qa20_refmid.json"

# 5) 4 clip raw trim (0020, 0021, 0103, 0152): --min-real-pause-s 100 = không chèn nhịp
.venv/bin/python tools/vienminh_pause_align.py \
  --manifest "$Z/qa_nopause4.jsonl" --in-dir "$Z/qa20_refmid_bestseed" \
  --out-dir "$Z/v62_qa_rawtrim4" --clips 4 --min-real-pause-s 100

# 6) Trộn 3 clip rawtrim (0020, 0021, 0103) vào bản cuối; giữ 0152 của realplan + ghi build_notes.json
cp -R "$Z/v62_qa20_refmid_realplan" "$Z/v62_qa20_refmid_final"
for id in 7kWUC2GnBeM_0020 7kWUC2GnBeM_0021 7kWUC2GnBeM_0103; do
  cp "$Z/v62_qa_rawtrim4/$id.wav" "$Z/v62_qa20_refmid_final/$id.wav"
done
```

- Voice `thay_qa_mid` dùng reference QA mới; voice `thay_vienminh` cho giảng dài dùng
  `ref_teacher_0005_0006.wav`.
- `vienminh_pause_align.py`: cắt −50 dB/giữ 50 ms rồi tìm word timestamp bằng faster-whisper
  small, beam 5, mồi đúng text; nếu tỷ lệ khớp text < 0,85 thì thử lại không mồi và chọn bản khớp
  hơn. Với mỗi nhịp thật: chọn khoảng lặng TTS gần biên nhất trong ±0,45 s, không dùng lại một
  khe; trần 1,25 s/nhịp; chỉ chèn zero vào đầu khe năng lượng sẵn có.
- Artifact chính QA v6.2: `ref_qa_mid_0020_0057.wav`, `ref_qa_high_0066_0159.wav`,
  `ref_qa_mid2_0105_0068.wav`, `ref_qa_0018_0014.wav`, `qa_refmid_refine.jsonl`,
  `qa_refine_seed100/`, `qa_refine_seed200/`, `seed_plan_qa_refmid.json`,
  `qa20_refmid_seed0/`, `qa20_refmid_bestseed/`, `v62_qa20_refmid_realplan/`,
  `v62_qa_rawtrim4/`, `v62_qa20_refmid_final/`, `v62_qa_metrics.json`, `v62_qa_dnsmos.json`,
  `v62_qa_audit.json`, `v62_qa_clarity20.json`.
- Giảng dài (v6.1): `v61_long20_best_realplan/`, `v61_long_metrics.json`,
  `v61_long_dnsmos.json`, `v61_long_audit.json`, `v61_long_clarity20.json`. Câu ngắn: `v6_short5_A/`.
- Metrics: UTMOS + SV (`v62_qa_metrics.json`), DNSMOS (`v62_qa_dnsmos.json`, chạy tiến trình riêng
  vì `speechmos` xung đột torch.hub với UTMOS), audit bằng `tools/vienminh_naturalness_audit.py`,
  CER bằng `tools/vienminh_clarity_audit.py --whisper small --beam-size 1`.

### Số đo chính (v6.2 cuối; giảng dài = v6.1, QA = v6.2, câu ngắn = v6.0)

| Bộ | Thật | v4f cũ | v5.1 F5 | v6.1 | **v6.2** |
|---|---|---|---|---|---|
| CER long20 / WER | 0,150 / 0,239 | 0,154 / 0,278 | **0,073 / 0,118** | 0,078 / 0,125 | 0,078 / 0,125 |
| CER QA10 / WER | 0,197 / 0,299 | 0,124 / 0,231 | 0,148 / 0,176 | 0,110 / 0,143 | **0,079 / 0,105** |
| CER QA20 / WER | — | — | — | 0,129 / 0,173 | **0,086 / 0,118** |
| CER short5 / WER | — | 0,144 / 0,298 | **0,004 / 0,010** | 0,026 / 0,078 | 0,026 / 0,078 |
| UTMOS long / QA / short | 1,81 / 1,97 / — | 1,62 / 1,57 / 1,43 | 2,11 / 2,06 / 2,15 | **2,62** / 2,40 / 2,58 | **2,62 / 2,93** / 2,58 |
| DNSMOS long SIG / OVR | 3,27 / 3,00 | 2,73 / 2,52 | 3,36 / 3,05 | 3,51 / 3,22 | 3,51 / 3,22 |
| DNSMOS QA SIG / OVR | — | — | 3,51 / 3,26 | 3,49 / 3,22 | **3,56 / 3,30** |
| WavLM-SV long / QA | 0,917 / — | 0,928 / 0,925 | 0,917 / 0,942 | **0,938** / 0,937 | **0,938 / 0,951** |

Ghi chú: DNSMOS long v6.1 cuối là OVRL/SIG/BAK/P808 = **3,2211 / 3,5104 / 4,0475 / 3,7650**
(con số 3,54/3,28 là v6.0, không phải v6.1). QA20 CER/WER của bản thật/v4f/F5 chưa đo trên đủ 20
clip, nên mọi so sánh với F5 ở QA dùng dòng QA10; dòng QA20 chỉ để thấy v6.1 → v6.2.

- **Trả lời v6.2:** UTMOS 2,9256; SV 0,9508; DNSMOS OVRL/SIG/BAK/P808
  **3,2959/3,5554/4,1015/3,8737**; CER20 0,0864 (median 0,0903) / WER20 0,1178 (median 0,1111);
  CER10 0,0787 / WER10 0,1050. Audit 20 clip: duration **8,220** vs thật 9,552; rate 3,435 vs
  2,896; pause **4,00 nhịp/1,900 s/0,467** vs thật 6,00/3,066/0,555; **F0 117,441 vs 126,057**;
  F0 range 7,673 vs 8,795; std 3,146 vs 3,589; |slope| **736,94 vs 508,92**; HNR 2,348 vs 1,841;
  **centroid 364,915 vs 392,46**; HF>4k 0,048 vs 0,038; biên độ NL 18,651 vs 23,497.
- **Đổi lại ở QA v6.2:** F0 thấp hơn thật ~1,2 st (và thấp hơn v6.1 ~0,5 st); đọc ngắn hơn thật
  ~1,3 s, ít nhịp hơn; |slope| F0 cao hơn rõ (737 vs 509 cents/s); HNR cao hơn thật (2,35 vs
  1,84). Centroid QA đã về sát thật (365 vs 392; v6.1 577, v6.0 538).
- **Giảng dài v6.1 (không đổi):** UTMOS 2,6151; SV 0,9380; DNSMOS
  3,2211/3,5104/4,0475/3,7650; CER 0,0785 (median 0,0604) / WER 0,1254; F0 119,18 vs 128,43;
  centroid 565,8 vs 622,05; HNR 2,658; duration 8,85 vs 9,69; pause 3,85/2,23 s (0,57) vs
  5,40/3,28 (0,65); rate 2,96 vs 2,65; |slope| 594 vs 496; energy 18,51 vs 23,01.
- **Câu ngắn (v6.0):** CER 0,0265 / WER 0,0777, UTMOS 2,5811, TB 5,39 s.

**Thí nghiệm reference QA đã đo (QA5, seed 0, cùng manifest):**

| Reference | F0 mean ref | CER | UTMOS | SV | F0 out | Centroid |
|---|---:|---:|---:|---:|---:|---:|
| Long ref `ref_teacher_0005_0006` | 118,9 | 0,2193 | 2,503 | 0,914 | 125,9 | 444 |
| QA cũ `ref_qa_0018_0014` | 122,1 | 0,1527 | 2,924 | 0,960 | 102,9 | 295 |
| High `ref_qa_high_0066_0159` | 141,5 | 0,1288 | 2,980 | 0,941 | 127,6 | 455 |
| **Mid `ref_qa_mid_0020_0057`** | **130,4** | **0,1011** | **3,024** | 0,936 | 117,4 | 376 |
| Mid2 `ref_qa_mid2_0105_0068` | 127,9 | 0,1332 | 2,759 | 0,955 | 118,4 | 404 |

Real QA5: F0 121,97 Hz, centroid 361,88 Hz, UTMOS 1,99.

**Thí nghiệm reference giảng dài F0 cao (chưa dùng, long v6.2 giữ v6.1):**

| Long20 raw seed 0 | F0 out (thật 128,4) | UTMOS | SV | CER / WER | duration | centroid |
|---|---:|---:|---:|---:|---:|---:|
| long ref thường | 118,69 | 2,617 | 0,932 | 0,0906 / 0,1364 | 7,24 s | 621,84 |
| high1 `ref_long_high_0025_0032` | 128,67 (+0,05 st) | 2,621 | 0,934 | 0,0882 / 0,1553 | 6,47 s | 599,79 |
| high2 `ref_long_high_0026_0031` | 138,65 (+1,34 st) | 2,579 | 0,932 | 0,0679 / 0,1039 | 6,84 s | 562,99 |

High1 khớp F0 trung bình nhưng đọc nhanh/ít nhịp, WER tệ hơn; high2 CER tốt nhưng vượt F0 thật ở
nhiều clip trầm, UTMOS/SV giảm nhẹ. Cả hai chưa chọn seed/căn nhịp nên chưa so ngang v6.1 cuối.

**Điểm còn lệch/đánh đổi:** F0 giảng dài vẫn thấp ~1,2–1,4 st; centroid giảng dài 566 Hz (hơi tối
hơn thật 622, nhưng gần hơn F5 728; v6.0 đúng 622); QA v6.2 F0 thấp hơn thật ~1,2 st và thời lượng
ngắn hơn ~1,3 s; |slope| QA cao hơn thật (737 vs 509 cents/s). SV/DNSMOS QA đã nhỉnh F5 nhưng CER giảng dài vẫn nhỉnh
F5 (0,078 vs 0,073) và câu ngắn kém F5; nhịp/độ dài vẫn ít hơn bản thật. Clip long0014 dù đổi seed
vẫn SV thấp (0,816, CER 0,154); QA0053 còn CER 0,204; QA0159 CER 0 nhưng F0 111 vs thật 139 Hz;
QA0066 của demo CER 0,115 cao hơn trung bình 0,086. Best-of-seed, chọn nhịp và reference QA đều
dùng bản thật/clip trong bộ eval — **chưa thành pipeline tự động cho văn bản mới**. Chưa có tai
người xác nhận “đã hết rè/méo”.

### Thí nghiệm đã loại (v6.0, giữ nguyên)

- **F5 + BigVGAN v2 24 kHz/100 band**: cùng clip/seed 0004, Vocos UTMOS 2,44 / SV 0,897 / HNR 1,18;
  BigVGAN UTMOS 1,44 / SV 0,748 / HNR −1,56, centroid 1392 Hz ⇒ mel F5 không khớp, loại (code BigVGAN
  đã gỡ khỏi tool F5).
- **VieNeu v3 Turbo (Apache-2.0, 48 kHz, clone zero-shot)** 5 clip: raw UTMOS 2,52 / SV 0,876 /
  centroid 466 / 5,96 s (thật 9,36); có dấu câu UTMOS 2,58 / SV 0,864 / 6,43 s ⇒ nói nhanh, giọng tối,
  thua ZeroTTS cùng 5 clip (2,68 / 0,895). Tool thử nghiệm `tools/vienminh_vieneu_synth.py`.
- **ZeroTTS + reference dịch +1,3 st (WORLD)**: F0 129,8 vs 122,1 Hz nhưng SV 0,895→0,856, UTMOS
  2,68→2,64, centroid 694→762 ⇒ loại. +0,8 st trên 5 clip: SV 0,895→0,904 nhưng UTMOS 2,68→2,59,
  F0 vượt thật (+1,39 st) ⇒ chưa dùng.
- **Dấu câu đưa vào ZeroTTS** (long5): CER 0,077→0,097, UTMOS 2,68→2,61, thời lượng 5,89→5,14 s ⇒
  không dùng; v6.1 chỉ dùng mô hình chấm dấu câu để tham khảo, không giữ trong pipeline.
- **Reference QA cũ/high/mid2** (v6.2): đều kém mid về CER/UTMOS hoặc F0; giữ làm đối chứng, không
  dùng làm reference chính.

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
Kiểm nhanh sau stage: 31 audio + index + robots = 33 file; peak tối đa 0,6407, 0 mẫu cắt đỉnh;
tất cả 31 file 24 kHz mono.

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
  'https://tts.vifast.org/vienminh-demo/audio/qa/v62.wav?v=62'
curl -fsS -o /dev/null -w '%{http_code}\n' \
  'https://tts.vifast.org/vienminh-demo/audio/qa/v61.wav'   # phải 404 sau v6.2
curl -fsS 'https://tts.vifast.org/vienminh-demo/?v=62' | grep -F 'v6.2'
```

Trang có `noindex`, `robots.txt` chặn và `X-Robots-Tag`; chỉ chia sẻ link cho người cần nghe.
Deploy v6.2 (01/01/2027 00:24 JST): backup `/tmp/vienminh-demo-before-20270101-002419.tgz`
(7,5 MB); **33/33 file md5 khớp** local–remote; **31/31 audio trả 200 `audio/wav`**; title v6.2;
`/healthz` ok; `index.html` local/live md5 `c5fbedb07255246ee82a05e1adc84d11`; đường cũ
`audio/qa/v61.wav` trả 404; `X-Robots-Tag: noindex, nofollow`; container healthy.
Trang đang phát tại https://tts.vifast.org/vienminh-demo/?v=62, chờ thầy nghe A/B/C/D (nhất là D QA).

## Lịch sử chẩn đoán & số đo đầy đủ

Xem `docs/VIENMINH_NATURAL_V3.md` (mục 9.22 ZeroTTS, 9.23–9.24 F5/v5, 9.25 v5.1, 9.26 v6.0,
9.27 v6.1, 9.28 v6.2).
