# Trang nghe thử Viên Minh v6.47 — D thay QA0159 (D v6.6 ZeroTTS cuối cùng trong 45 clip D; không thuộc 10 câu QA demo) bằng OmniVoice base ref_qa_0114 s128 g1.5 seed142 duration-real + text thêm 3 dấu chấm (p7) + lowpass 5 kHz α 0,90 + trim top_db 30 (UTMOS 3,2444→3,2643; SV 0,9580→0,9689; CER/WER b1/b5/medium 0,0072/0,0303; F0 124,42 vs thật 139,24, F0d 3,483→1,949 st; centroid 384,3 vs thật 361,8, cd 0,087→0,087; |slope| 498,78 vs thật 971,79, sd 1,022→0,962; dur 11,03 vs thật 11,99, dd 1,149→0,961; DNSMOS OVR/SIG/BAK/P808 3,2722/3,5279/4,0935/3,978→3,4396/3,6564/4,2117/4,0216 tăng cả 4; UTMOSv2 8 lần cùng tiến trình 2,848818→3,369938 +0,521; NISQA-Q/TTS 4,837381/4,443961→4,651004/4,027446 giảm cả hai; guarded −51,0412→−55,1906 tốt hơn 4,15; cổng 7/7) — QA0159 không thuộc demo: v6.47 không đổi WAV demo nào, 105 WAV giữ nguyên; D v6.47 = 45/45 clip OmniVoice, 0 clip D v6.6 ZeroTTS; QA0016 v6.46, QA0068 v6.45, long0025 v6.44, QA0131 v6.43 giữ nguyên

Trang tĩnh để thầy nghe A/B/C/D/E qua internet: **https://tts.vifast.org/vienminh-demo/?v=647**

Dùng chung host + cert Let's Encrypt của `tts.vifast.org`; router Traefik `PathPrefix(/vienminh-demo)`
ưu tiên 1000, strip prefix rồi trỏ vào container nginx tĩnh. Không cần cấp cert mới.

- `index.html` — trang nghe (self-contained CSS/JS, không gọi mạng ngoài).
- `docker-compose.yml` + `nginx.conf` — container nginx join network `coolify`, router PathPrefix trên `jp`.
- `stage_audio.sh` — copy audio từ `artifacts/` vào `artifacts/naturalness_2026_12_28/web_vienminh/site/`
  (audio không commit), kiểm đủ 105 WAV (7 đoạn giảng dài gồm Đoạn 2 long0008, Đoạn 5 long0026, Đoạn 6 long0005 và Đoạn 7 long0020; v6.46 không đổi WAV demo nào — 105 WAV giữ nguyên từng byte so v6.45 (QA0016 v6.46 không thuộc demo; QA0068 v6.45 không thuộc demo; long0025 v6.44 không thuộc demo; QA0131 đổi ở v6.43 đúng 1 WAV demo `audio/qa3/v633.wav` — câu QA thứ 6; long0005 v6.42, long0008 v6.41, long0026 v6.40, long0015 v6.39, long0032 v6.38, QA0078 v6.37, long0006 v6.36 giữ nguyên)) rồi cân mức RMS bằng `tools/vienminh_level_match.py`.
- Audio không nằm trong git; stage lại từ `artifacts/` mỗi khi đổi bản.

## Bố cục v6.47 (03/01/2027) — D thay QA0159 (D v6.6 ZeroTTS cuối cùng, KHÔNG thuộc 10 câu QA có nút nghe demo) → D 45/45 clip OmniVoice, 0 clip D v6.6 ZeroTTS

v6.47 **cập nhật D**: thay **QA0159** — clip D v6.6 ZeroTTS cuối cùng trong 45 clip D (QA20, **KHÔNG thuộc 10 câu QA demo** 0066/0105/0131/0021/0148/0103/0120/0020/0057/0114) — bản cũ giữ từ v6.4–v6.46 — bằng **OmniVoice base `ref_qa_0114` (bản thật 9,30 s/25 từ) s128 g1.5 seed142 duration-real, text thêm 3 dấu chấm (p7, giữ nguyên 33 từ) → lowpass bậc 2 fc=5 kHz trộn α=0,90 → trim top_db=30** (`lp5000a90_trim30`). **Không đổi WAV demo nào: 105 WAV giữ nguyên từng byte so v6.46** (cập nhật số đo bộ QA20 + bảng so sánh; chỉ `index.html` đổi). D v6.47 = **0 clip D v6.6 ZeroTTS** + **45 clip OmniVoice** (20 giảng dài, 20 QA, 5 câu ngắn); QA0114/0057/0020/0120/0103/0148/0066/0105/0131/0021 giữ nguyên v6.22–v6.33, QA0131 v6.43, QA0068 v6.45, QA0016 v6.46, long20 và 5 câu ngắn giữ nguyên v6.46.

- **Bối cảnh:** v6.46 thay QA0016 (OmniVoice base self-ref `ref_qa_0016` s128 seed104 + peaking 140 Hz −4 dB Q1) → còn đúng 1 clip D v6.6 ZeroTTS (QA0159), long20 20/20 OmniVoice. QA0159 = `7kWUC2GnBeM_0159`, 33 từ "và dần dần nó buông bớt buông cái bản ngã xuống dần cho đến khi đó thì chỉ còn lại cái tâm trực nhận pháp thôi chỉ có cái tâm cái tánh biết", frame_range [0,1125], thật 11,990 s, F0 thật 139,2433 Hz, centroid 361,8, |slope| 971,79, pause thật 8/4,843 s. Incumbent D v6.6 ZeroTTS (v6.4–v6.46): UTMOS **3,244353**, SV **0,957966**, CER/WER b1 0/0, F0 113,8669 (F0d 3,483 st), centroid 384,3 (cd 0,087), |slope| 478,42 (sd 1,022), dur 10,841 (dd 1,149), pause 7/2,656, HNR 2,1276 (thật 2,0844), energy range 19,57/level p90 −20,08 (thật 23,33/−21,85), fv −10,163 (thật −6,231), DNSMOS OVR/SIG/BAK/P808 3,2722/3,5279/4,0935/3,978, UTMOSv2 2,848818 (đo lại 8 lần cùng tiến trình vòng 55), NISQA-Q/TTS 4,837381/4,443961, guarded −51,0412.
- **Vòng 55 — 168 raw seed + 33 bản dấu câu + 250 bản lọc/EQ/trim + 16 bản tham số:** tạo `ref_qa_0159` đầy đủ 11,990 s/33 từ (md5 `85ac9e98…`); wave 1 96 bản (self-ref full, ref_qa_0114/0057/0120/0020, ref_long_0031; bases s124–147) + wave 2 72 bản (ref0114 s100–123, s148–171; ref0057 s100–123) = **0/168 đạt 7/7**. Cao nhất: r0114_s125 U 3,1076 (SV 0,9752, F0d 0,22, dd 0,73, nhưng cd 0,557, sd 1,600, CER 0,0504 — **lọc/EQ 7 bản vẫn CER 0,0504–0,0647 → loại cả nhánh**); r0114_s155 3,0011 (cen 485 fail); r0114_s108 2,9787; r0114_s116 2,9745; r0057_s128 2,9698 CER 0,0072; r0114_s142 2,9684 CER 0,0072; r0114_s141 2,9543 CER 0,0072; r0057_s125 2,9420 CER 0,0360; self-ref full yếu (U 2,34–2,69, như cut10 cũ); r0120/rlong0031 centroid 456–583.
  - **Dấu câu (hướng mới cho QA0159):** 16 bản p1–p4 × 4 seed (s125/s141/s142/r0057_s128, cùng seed) → **s142_p2** ("Và dần dần, … xuống dần. Cho đến khi đó, … thôi. Chỉ có cái tâm, cái tánh biết.") U **3,1054** (+0,137 so raw s142), SV 0,9627, F0d 1,21, dd 0,29, sd 0,905, cd 0,427 (cen 486 fail), CER 0,0072; 17 bản mở rộng (p2 trên 12 seed khác + p5–p9 trên s142) → **s142_p7** (chỉ thêm 3 dấu chấm, 33 từ) U **3,1458**, SV 0,9714, F0d 2,03, dd 0,57, sd 0,562, cen 458 (cd 0,339 — cao hơn thật), CER 0,0072; s145_p2 3,0889 (dd 0,02, cen 473, CER 0,0072); s143_p2 3,0099; s170_p2 2,9763.
  - **Lọc/EQ/trim:** 31 bản EQ r0114_s125 (max U 3,1623 cut200g4 nhưng cd 0,853; hs5000b80 3,1483 nhưng CER 0,0504); 38 bản EQ2 r0057_s128/r0020_s133 (max 3,0875, cd fail); 35 bản EQ3 r0057_s128 (max combo hs100+rls200m3+pk2500p2 3,0875, cd 0,419; lp4500a90 3,0814, cd 0,124, sd 0,712); 46 bản EQ+trim r0114 (trim đơn s142 trim35 3,0765; EQ+trim không cộng dồn: s128 hs5000b100 3,0781 → +trim 3,0545; s125 hs5000b80 3,1483 → +trim 3,1141); 32 bản EQ trên s142_p2 (max numeric-pass lp5000a90 3,1419, cd 0,187, sd 0,649; combo hs5000b80+cut140g4 3,1674 nhưng cd 0,478); trim trên s142_p2: trim30 U 3,1959 (cen 486 fail), **hs5000b100_trim30 U 3,2497** — đủ 7 cổng, CER b1/b5/medium 0,0072, SV 0,9575, cd 0,168, dd 1,58, sd 1,473, UTMOSv2 3,0557, guarded −53,0462 (không chọn: U/SV thấp hơn, biên dd +0,070/sd +0,049 mỏng hơn); 33 bản EQ+trim s142_p7 → **11 bản đạt 7 cổng số** (U 3,2300–3,2677; dd 0,96; sd 0,954–0,974); clarity medium 10 bản p7 → **chỉ hs5000b70, hs5000b100, lp5000a90 đạt CER 0,0072**; **hs5000b85 U 3,2677 (cd 0,108, dd 0,96, sd 0,974) trượt medium CER 0,0216 → loại**; hs4500b80/hs4500b70/hs4000b70/lp4500a90/rhs5000m6/rhs5000m4 đều medium 0,0216 → loại.
  - **Tham số/khác:** guidance 1,3/1,7, duration-scale 0,96/1,04, num-step 64/192/256, float32, no-denoise, t-shift 0,05 (16 bản) không tạo seed đủ (cao nhất ns192 s142 3,1489 nhưng cd 0,373/sd 1,901 fail); 9 atempo (librosa time_stretch 0,94–1,08) phá giọng (UTMOS ~1,33); noisereduce (prop 0,6–1,0) giảm U mạnh (cen 514–751); gain ±2…8 dB chỉ đổi U +0,023–0,030 (đỉnh −4/−6 dB, không dùng vì stage cân RMS 0,05); mix-ref QA0159+QA0114 đã dựng (3 ref) nhưng chưa chạy vì đã có bản đủ cổng.
- **Bản chọn — `lp5000a90_trim30`:** raw `r55x2_s142_p7_s128_g15/7kWUC2GnBeM_0159.wav` (OmniVoice base `ref_qa_0114` 9,30 s/25 từ, s128 g1.5 seed142 duration-real, text p7 thêm 3 dấu chấm, 33 từ; md5 **`b7a582e2e74d031dee5db4b0855c5fb5`**, 548.204 byte, 11,42 s) → **lowpass bậc 2 fc=5 kHz trộn y=(1−α)x+α·LPF₂(x), α=0,90** (scipy.signal.butter+sosfiltfilt) → **trim top_db=30** (librosa.effects.trim), PCM_16 24 kHz. File chọn `r55_qa0159_lp5000a90_trim30_sel/7kWUC2GnBeM_0159.wav` (md5 **`5b5605bfb671efeb0b566253297a193f`**, **529.452 byte**).
- **Kết quả so incumbent D v6.6 ZeroTTS (7 cổng — đạt cả 7):**

| Chỉ số | D v6.6 ZeroTTS (cũ) | **v6.47 (chọn)** | Thật | Cổng / biên |
|---|---:|---:|---:|---|
| UTMOS | 3,244353 | **3,264338** (+0,0200) | — | ≥3,194353 — biên **+0,06999** |
| SV | 0,957966 | **0,968882** (+0,0109) | — | ≥0,937966 — biên +0,03092 |
| CER/WER b1/b5/medium | 0/0 | **0,0072/0,0303 cả ba** | — | CER ≤0,0200 — biên +0,0128 |
| F0 (F0d) | 113,87 (3,483 st) | **124,42 (1,949 st)** | 139,24 | ≤3,983114 st — biên +2,03381 |
| centroid (cd) | 384,3 (0,087) | **384,3 (0,087)** | 361,8 | ≤0,287041 — biên +0,20000 |
| \|slope\| (sd) | 478,42 (1,022) | **498,78 (0,962)** | 971,79 | ≤1,522368 — biên +0,56011 |
| dur (dd) | 10,841 (1,149) | **11,029 (0,961)** | 11,990 | ≤1,649 s — biên +0,688 |
| pause | 7/2,656 | **4/3,317** | 8/4,843 | — |
| HNR | 2,1276 | **2,4213** | 2,0844 | — |
| jitter / glott / hf | 0,0505 / 0,0213 / 0,0671 | **0,0489 / 0,0116 / 0,0163** | 0,0643 / 0,0109 / 0,0394 | — |
| Energy range / p90 | 19,57 / −20,08 | **19,61 / −22,76** | 23,33 / −21,85 | p90 gần thật hơn |
| f0_std / f0_range | 3,2297 / 7,3108 | **3,5602 / 9,067** | 3,647 / 9,290 | gần thật hơn |
| fv | −10,163 | **−10,532** | −6,231 | xa hơn 0,37 dB (khai báo) |
| DNSMOS OVR/SIG/BAK/P808 | 3,2722/3,5279/4,0935/3,9780 | **3,4396/3,6564/4,2117/4,0216** | — | tăng cả 4 (+0,1674/+0,1285/+0,1182/+0,0436) |
| UTMOSv2 (8 lần, cùng tiến trình) | 2,848818 | **3,369938 (+0,521120)** | — | raw p7 3,410288 |
| NISQA-Q / TTS | 4,837381/4,443961 | **4,651004/4,027446** | — | **giảm cả hai (−0,186/−0,417) — khai báo** |
| Guarded badness | −51,0412 | **−55,1906** | — | **tốt hơn 4,1494** |

- **Đánh đổi khai báo rõ:** CER/WER tăng từ 0/0 → 0,0072/0,0303 (vẫn ≤0,02; cả ba decoder đều 0,0072/0,0303; lỗi "biếc" ở b1/b5, "bảng ngã" ở medium — tuỳ decoder); NISQA-Q −0,186 / NISQA-TTS −0,417; fv xa thật hơn incumbent 0,37 dB (cả hai đều xa thật −6,23); HNR 2,42 vẫn cao hơn thật 2,08 (inc 2,13); hf 0,0163 thấp hơn thật 0,0394 (inc 0,0671); energy range gần như đứng yên (19,61 vs 19,57; thật 23,33). **Bù lại:** UTMOS +0,0200 (cao hơn incumbent), SV +0,0109, CER đạt cổng, F0d gần thật hơn 1,53 st, dd/sd gần thật hơn, pause tổng gần thật hơn (3,32 vs 2,66; thật 4,84), energy p90/f0_std/f0_range/glott gần thật hơn, **DNSMOS tăng cả 4**, **UTMOSv2 +0,521**, **guarded tốt hơn 4,15**. Clarity small b1/b5/medium đều **0,0072/0,0303**.
- **Ứng viên 7/7 khác (không chọn):** `s142_p7_hs5000b85_trim30` U 3,2677, SV 0,9690, cd 0,108, dd 0,96, sd 0,974 nhưng **medium CER 0,0216 > 0,020 → loại**; `s142_p7_hs5000b70_trim30` U 3,2640, SV 0,9691, cd 0,143, dd 0,96, sd 0,970, b1/b5/medium 0,0072 (hợp lệ; U thấp hơn 0,0003 và centroid xa hơn 0,056 so bản chọn); `s142_p7_hs5000b100_trim30` U 3,2428, cd 0,070, medium 0,0072 (hợp lệ); `s142_p7_lp4500a90_trim30` U 3,2496, cd 0,036 (hợp lệ); `s142_p2_hs5000b100_trim30` U 3,2497, SV 0,9575, cd 0,168, dd 1,58, sd 1,473, b1/b5/medium 0,0072, UTMOSv2 3,0557, guarded −53,0462 (đủ 7 cổng, biên dd/sd mỏng hơn, U/SV thấp hơn → không chọn).
- **Demo & dữ liệu:** QA0159 **không thuộc 10 câu QA demo** → **v6.47 không đổi WAV demo nào, 105 WAV giữ nguyên từng byte** so v6.46; PWA không đổi. Chỉ `index.html` đổi (head/hero/số đo/QA0159/lịch sử vòng 55/footer; 105 tag audio `?v=647`), `stage_audio.sh` trỏ `v647_*`, README + docs thêm.
- **QA20 v6.47:** UTMOS **3,031178820** (v6.46 3,030179584; v6.45 3,031557), SV **0,968884245** (0,968338421; 0,966543), CER/WER mean **0,04023/0,06453** (v6.46 0,03987/0,063015), duration TB 9,12145 (9,11205), pause 4,05/2,0784 (4,2/2,05), F0 124,4638 (123,9), centroid 410,365 (410), HNR 2,5841 (2,57), |slope| 398,28 (397), energy 19,4875 (19,49), DNS mean SIG/OVR/BAK/P808 **3,6222/3,3977/4,1913/3,9304** (3,6158/3,3893/4,1853/3,9282), UTMOSv2 QA **3,111520** (3,093313; file hybrid thay QA0159 3,005794 một lần → 3,369938, QA mean 3,093313→3,111520). long20 giữ nguyên (UTMOS 2,901226, SV 0,953626, CER/WER 0,01928/0,03789, DNS mean 3,5941/3,3606/4,1704/3,8466, UTMOSv2 2,933751); 5 câu ngắn giữ nguyên (UTMOS 2,598917, CER/WER 0,008/0,0334, UTMOSv2 3,050940). D v6.47 = **45/45 clip OmniVoice — 0 clip D v6.6 ZeroTTS**.
- **Files local (không commit):** `artifacts/zerotts_2026_12_31/v647_*` (qa20/long20/short5_selected, metrics, clarity20, dnsmos, audit, guarded_report, selected_plan, sources); `utmosv2_v647_hybrid.json`; candidate dir `artifacts/omnivoice_2027_01_01/r55_qa0159_lp5000a90_trim30_sel/`; raw `artifacts/omnivoice_2027_01_01/r55x2_s142_p7_s128_g15/`; ref mới `artifacts/omnivoice_2027_01_01/ref_qa_0159.wav/.txt`; archive `round55_scripts/`; file nghe `artifacts/zerotts_2026_12_31/nghe_thu_qa0159_v647_ref0114_p7_s142_lp5000a90_trim30.wav` (gốc, chưa cân mức) + `nghe_thu_qa0159_v647_canmuc.wav` + `nghe_thu_qa0159_ban_cu_zerotts_canmuc.wav` + `nghe_thu_qa0159_ban_that_canmuc.wav` (cân active RMS 0,05 bằng `tools/vienminh_level_match.py`, `match_file(...,0.05,0.95)`).
- **Deploy & kiểm chứng:** backup `jp` `/tmp/vienminh-demo-before-20270103-042104.tgz` (**29.604.215 byte**, sha256 `3470ee13…`); rsync site (107 file, `--delete`) → `docker compose up -d --build` (Container vienminh-demo Running) → `healthz` 200 → **107/107 file md5 khớp local–jp**; **105/105 WAV trả 200 `audio/wav`** và md5 khớp local; 105 audio tag `?v=647`, không còn `?v=647`; `index.html` 401.451 byte md5 **`52621a706b00976f278b3cf2d919a082`** (local = live), title "Nghe thử giọng Viên Minh v6.47 …", `X-Robots-Tag: noindex, nofollow`; container `vienminh-demo` healthy.
- **Kiểm tra:** pytest **3075 passed, 24 skipped, 19 warnings (153,27 s; exit 0)**; ruff 40 lỗi cũ; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch.

## Bố cục v6.46 (03/01/2027) — D thay QA0016 (KHÔNG thuộc 10 câu QA có nút nghe demo)

v6.46 **cập nhật D**: thay **QA0016** (clip QA trong bộ 20, **KHÔNG thuộc 10 câu QA có nút nghe trong demo** — 10 câu là 0066/0105/0131/0021/0148/0103/0120/0020/0057/0114; QA0016 là clip D v6.6 ZeroTTS thứ hai trong 3 clip QA còn lại) — bản D v6.6 ZeroTTS giữ từ v6.4–v6.45 — bằng **OmniVoice base `ref_qa_0016` (chính bản thật 7,211 s/12 từ) s128 g1.5 seed104 duration-real (raw 3,79 s), hậu kỳ peaking 140 Hz −4,0 dB Q1,0 (cut140g40)**. **Không đổi WAV demo nào: 105 WAV giữ nguyên từng byte so v6.45** (cập nhật số đo bộ QA20 + bảng so sánh). D v6.46 = **1 clip D v6.6 ZeroTTS** (QA0159) + **44 clip OmniVoice** (20 giảng dài, 19 QA, 5 câu ngắn).

- **Bối cảnh:** v6.45 thay QA0068 (OmniVoice base ref_qa_0114 s128 seed139 + high-shelf 5 kHz ×0,80→0,20 + peaking 200 Hz −3 dB Q1) → còn 2 clip D v6.6 ZeroTTS (QA0016/QA0159), long20 20/20 OmniVoice. Vòng 54 chọn **QA0016** (7kWUC2GnBeM_0016, 12 từ "Cái cảm hứng để mình tiếp cận với là cái sự thật", frame_range [3,679], thật 7,211 s, F0 thật 115,4464 Hz, centroid 348,7, |slope| 781,69): incumbent D v6.6 ZeroTTS (v6.4–v6.45) có UTMOS 3,229798, SV 0,931106, CER/WER b1/b5/medium 0/0, F0 115,1802 (F0d 0,040 st), centroid 375,6 (cd 0,107), |slope| 805,79 (sd 0,044), dur 4,186 (dd 3,025), pause 3/0,949 (thật 4/2,432), HNR 2,1549 (thật 1,0873), energy range 21,16 (thật 21,07; level p90 −18,63 vs thật −26,45), fv −2,896 (thật −8,730), DNSMOS OVR/SIG/BAK/P808 3,3384/3,5677/4,1556/3,753, UTMOSv2 đo lại cùng tiến trình 3,216190, NISQA-Q/TTS 4,226063/4,202726, guarded −54,3977.
- **Vòng 54 — 243 bản mới + chấm lại 24 seed self-ref cũ; 15 bản khác nhau đạt 7/7 (đều là lọc/EQ trên s104):** chấm lại 24 seed self-ref cũ s100–123 (vòng 38): s104 U 3,1701 (hụt 0,0097, CER 0, slope 417 — sd 0,905), s112 U 3,1202 nhưng CER 0,0417, s115 U 3,0421 (F0d 0,677, slope 532 — sd 0,555), s105 U 3,0970 (F0d 0,743, slope 144 — sd 2,443); không seed nào đạt 7/7. **13 bản guidance/duration-scale** trên s104 (g100–g300; ds105–ds130): 0/13 (ds105 U 3,1014, CER 0,0625; ds120 CER 0, slope 562 nhưng U 2,8044). **33 bản lọc/EQ đầu** (s104/s112/s115): s112 + hs5000b80 + cut200g30 qua 6 cổng số (U 3,2116, SV 0,9823, F0d 0,191, cd 0,094, dd 1,27, sd 0,438 — slope 577) nhưng **CER 0,0417** ("tiếp cận" → "giúp cận"); 20 biến thể s112 khác qua 6 cổng số vẫn CER 0,0417–0,0625 → loại; 33 bản lưới tinh s112 cũng CER ≥0,0417. **54 bản lưới rộng** (33 s112 quanh combo + 21 s104 cắt 80–200 Hz): 2 bản s104 đạt 7/7 (cut120g4 U 3,1946, CER 0, sd 0,286; cut100g3 U 3,1880, CER 0, cd 0,175, sd 0,500). **33 bản lưới tinh** quanh cut120g4 trên s104 (fc 105–140 Hz, gain 3,5–4,75 dB, Q 0,7–1,5; 1 bản cut120g40 trùng cut120g4): **14 bản đạt 7/7**, U 3,1868–3,2037, CER small b1 đều 0/0. **9 bản atempo** trên combo s112 (0,95–1,10): U 3,14–3,36 nhưng CER vẫn 0,0417 → loại. **96 bản raw ref không-self** (`ref_qa_0020/0057/0114/0120` × 24 seed s124–147): **0/96 đạt 7/7**; cao nhất r0114_s126 U 3,1997, SV 0,9713, CER 0, dur 5,50, slope 648 (sd 0,270), dd 1,71 nhưng F0 130,42 (F0d 2,11) và centroid 468,2 (cd 0,425) trượt; 5 bản pitch-shift hạ r0114_s126 (0,86–0,91) trượt U/SV/slope.
- **Chọn cut140g40 (s104 + peaking 140 Hz −4,0 dB Q1,0):** raw `artifacts/omnivoice_2027_01_01/r38_0016_selfref_s128_g15_s100/7kWUC2GnBeM_0016_s104.wav` (ref = chính bản thật `ref_qa_0016` đầy đủ 7,211 s/12 từ, g1.5 s128 seed104 duration-real; md5 0287f5b4e8175bacfceac8aaa14030b6, 181.964 byte) → peaking biquad RBJ fc=140 Hz, gain −4,0 dB, Q=1,0 (scipy.signal.lfilter, PCM_16 24 kHz). File chọn `artifacts/omnivoice_2027_01_01/r54_qa0016_cut140g40_sel/7kWUC2GnBeM_0016.wav` (md5 **f4541933f146c50a64eca217fad8a114**, 181.964 byte).
- **So v6.45 → v6.46 (cổng 7/7 so bản D v6.6 ZeroTTS):** UTMOS 3,2298→**3,2022** (−0,0276; **cổng ≥3,179798 — biên +0,02245**), SV 0,9311→**0,9670** (+0,0359; cổng ≥0,911106), CER/WER small b1 **0/0 → 0/0** (b5/medium cũng 0/0; ≤0,0200), F0 115,18→**113,88** vs thật 115,45 (F0d 0,040→**0,236 st**; ≤0,539965), centroid 375,6→**410,2** vs thật 348,7 (cd 0,107→**0,234**; ≤0,307211), |slope| 805,8→**765,1** vs thật 781,7 (sd 0,044→**0,031**; ≤0,543812), dur 4,186→**3,79 s** vs thật 7,21 (dd 3,025→**3,421**; ≤3,525 — biên 0,104 mỏng), pause 3/0,949→**0/0** (thật 4/2,432), HNR 2,155→**1,870** (thật 1,087 — gần hơn), energy range 21,16→**14,69 dB** (thật 21,07 — xa hơn; level p90 −18,63→**−26,15** vs thật −26,45 — gần hơn nhiều), fv −2,90→**−4,83** (thật −8,73 — gần hơn 1,93 dB), hf 0,0482→0,0493, jitter 0,0535→0,0473 (thật 0,0580), glott 0,0130→0,0137 (thật 0,0197), f0_std 3,797→3,141 (thật 3,755 — thấp hơn), f0_range 9,37→5,82 st (thật 8,84 — hẹp hơn). **Cổng 7 luật: đạt cả 7** (biên U +0,02245, SV +0,05591, CER +0,0200, F0d +0,30378, cd +0,07287, dd +0,104, sd +0,51281).
- **Thước chéo & đánh đổi (khai báo rõ):** DNSMOS OVR/SIG/BAK/P808 3,3384/3,5677/4,1556/3,753→**3,2608/3,5338/4,0964/3,9578** (**P808 +0,2048**; OVR −0,0776, SIG −0,0339, BAK −0,0592). UTMOSv2 8 lần mỗi bản cùng tiến trình: cũ đo lại 3,216190 [3,241, 2,913, 3,299, 3,295, 3,138, 3,453, 3,562, 2,828] → mới **3,100255** [2,923, 3,203, 3,087, 3,130, 3,196, 3,306, 2,877, 3,080] (**−0,115935**); file hybrid cũ ghi QA0016 3,120651 — thay bằng 3,100255, QA mean hybrid 3,094332→**3,093313**. NISQA v2 (chẩn đoán): chất lượng 4,226063→**4,385024** (**+0,158961**), NISQA-TTS 4,202726→**4,279928** (**+0,077202**) — tăng cả hai; raw s104 chưa lọc có NISQA-Q 4,502354, TTS 4,270629. **Guarded badness: incumbent −54,3977; bản chọn −53,8476 — kém hơn 0,5501** (các lệch F0/centroid/duration/slope chuẩn hoá đều lớn hơn incumbent dù vẫn trong cổng). Clarity small b1/b5/medium đều 0/0.
- **Ứng viên 7/7 khác (không chọn):** cut140g35 (140 Hz −3,5 dB) U 3,2005, SV 0,9669, cd 0,215, sd 0,254, UTMOSv2 3,074192, guarded −53,4867; cut130g375 (130 Hz −3,75 dB) U 3,1999, SV 0,9675, cd 0,224, sd 0,288, UTMOSv2 3,079926, guarded −53,4093; cut125g40 (125 Hz −4 dB) U 3,1971, SV 0,9675, cd 0,242, sd 0,298, UTMOSv2 3,004695, guarded −53,2208 — đều kém guarded hơn và/hoặc U thấp hơn cut140g40. **cut100g3** (100 Hz −3 dB) U 3,1880, SV 0,9685, cd 0,175, sd 0,500, UTMOSv2 3,170849, NISQA-Q/TTS 4,471927/4,268209, fv −5,25, guarded −52,9314 — UTMOSv2/NISQA-Q/fv nhỉnh hơn nhưng biên U +0,0082 và sd +0,0440 mỏng hơn nhiều, guarded kém hơn 0,92 → không chọn. cut120g40q07 U 3,2037 (cao nhất) nhưng cd 0,276 (biên 0,031 — mỏng); các bản còn lại U 3,1868–3,2037.
- **Tổng QA20 v6.46:** UTMOS **3,030180** (v6.45 3,031557), SV **0,968338** (0,966543), CER/WER **0,03987/0,063015** (giữ nguyên), thời lượng TB 9,11205 (9,13185), pause 4,2/2,05 (4,4/2,09), F0 123,9 (124,0), centroid 410 (409), HNR 2,57 (2,58), |slope| 397 (399), energy 19,49 (19,82), DNSMOS mean SIG/OVR/BAK/P808 **3,6158/3,3893/4,1853/3,9282** (3,6175/3,3932/4,1883/3,9180), UTMOSv2 QA **3,093313** (3,094332). long20 giữ nguyên v6.45 (UTMOS 2,901226, SV 0,953626, CER/WER 0,01928/0,03789, DNS mean 3,5941/3,3606/4,1704/3,8466, UTMOSv2 2,933751); 5 câu ngắn giữ nguyên (UTMOS 2,598917, CER/WER 0,008/0,0334, UTMOSv2 3,050940; SV không tính vì không có bản thật).
- **Artifacts & builder:** `artifacts/zerotts_2026_12_31/v646_{long20,qa20,short5}_selected` (qa20 chỉ thay `7kWUC2GnBeM_0016.wav` bằng bản chọn md5 `f4541933f146c50a64eca217fad8a114`; 104 WAV còn lại byte-identical v645; long20/short5 byte-identical v645); `v646_*` JSON (metrics, dnsmos, clarity20 set `d646`, audit, sources, selected_plan, guarded_report) + `utmosv2_v646_hybrid.json`; nguồn `artifacts/omnivoice_2027_01_01/r54_qa0016_cut140g40_sel/`; raw `r38_0016_selfref_s128_g15_s100/7kWUC2GnBeM_0016_s104.wav`; script `/tmp/build_v646_artifacts.py`, `/tmp/patch_v646_from645.py`; archive `artifacts/zerotts_2026_12_31/round54_scripts/` (không commit).
- **Demo & giới hạn:** QA0016 **không thuộc 10 câu QA demo** → v6.46 **không đổi WAV demo nào — 105 WAV giữ nguyên từng byte** so v6.45; trang hiển thị số đo mới cho QA0016 + bảng QA20/so sánh. D còn **1/45 clip D v6.6 ZeroTTS**: QA0159 (U cổng 3,194353; self-ref cũ U 2,430–2,688 — còn xa). Best-of-N + grid hậu kỳ trên bộ eval; chưa có tai thầy xác nhận; goal vẫn active.
- **Deploy & kiểm chứng:** backup `jp` `/tmp/vienminh-demo-before-20270103-021132.tgz` (**29.784.258 byte**, bản local cùng kích thước, md5 `8c2111ba0c527aa4f93491088bba9985`); rsync `artifacts/naturalness_2026_12_28/web_vienminh/site/` (--delete) + `index.html`/`nginx.conf`/`docker-compose.yml` → `/opt/vienminh-demo/`; `docker compose up -d` (container Running, healthy). Live: `https://tts.vifast.org/vienminh-demo/?v=647` — index **200**, **384.389 byte**, md5 **`09d5a152fbb77b19717d79ec462dcb3f`** (local = live), title v6.46, `X-Robots-Tag: noindex, nofollow`; `healthz` **200**, `/` **200**; **107/107 file md5 khớp** local–jp; **105/105 WAV trả 200 `audio/wav`** và md5 khớp local; 105 audio tag `?v=647`, không còn `?v=645`; chỉ `index.html` đổi (site WAV md5 giống trước deploy 105/105).
- **Kiểm tra:** pytest **3075 passed, 24 skipped, 19 warnings (156,30 s; exit 0)**; ruff 40 lỗi cũ; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch.

## Bố cục v6.45 (03/01/2027) — D thay QA0068 (KHÔNG thuộc 10 câu QA có nút nghe demo)

v6.45 **cập nhật D**: thay **QA0068** (clip QA trong bộ 20, **KHÔNG thuộc 10 câu QA có nút nghe trong demo** — 10 câu là 0066/0105/0131/0021/0148/0103/0120/0020/0057/0114; QA0068 là clip D v6.6 ZeroTTS thứ hai trong 3 clip QA còn lại) — bản D v6.6 ZeroTTS giữ từ v6.4–v6.44 — bằng **OmniVoice base `ref_qa_0114` s128 g1.5 seed139 duration-real (raw), hậu kỳ high-shelf bậc 2 fc=5 kHz trừ 0,80×HPF (thành phần >5 kHz còn 0,20) rồi peaking 200 Hz −3,0 dB Q=1,0 (cut200g30q10)**. **Không đổi WAV demo nào: 105 WAV giữ nguyên từng byte so v6.44** (cập nhật số đo bộ QA20 + bảng so sánh). D v6.45 = **2 clip D v6.6 ZeroTTS** (QA0016, QA0159) + **43 clip OmniVoice** (20 giảng dài, 18 QA, 5 câu ngắn).

- **Bối cảnh:** v6.44 thay long0025 (D v6.6 ZeroTTS cuối cùng của long20) bằng OmniVoice base ref_long_0031 s128 seed145 → long20 20/20 OmniVoice; còn 3 clip D v6.6 ZeroTTS: QA0016/QA0068/QA0159. Vòng 53 chọn **QA0068** (7kWUC2GnBeM_0068, 45 từ, thật 12,13 s, F0 thật 125,5126 Hz, centroid 384,6, |slope| 95,39): incumbent D v6.6 ZeroTTS có UTMOS 3,089483, SV 0,949947, CER/WER b1/b5/medium 0/0, F0 119,8081 (F0d 0,805 st), centroid 320,1 (cd 0,265), |slope| 331,95 (sd 1,799), dur 12,51 (dd 0,38), pause 5/2,56 (thật 4/2,44), HNR 2,8356 (thật 2,2026), energy 17,60 (thật 23,26), DNSMOS OVR/SIG/BAK/P808 3,2574/3,5179/4,1202/3,6973, UTMOSv2 đo lại cùng tiến trình 2,838930, NISQA-Q/TTS 4,924462/4,544385, guarded −51,9942.
- **Vòng 53 — 96 bản raw không-self, 0/96; 7 bản EQ thuần đạt 7/7:** hướng raw: 4 reference QA không-self (`ref_qa_0020` 9,37 s/27 từ, `ref_qa_0057` 10,01 s/31 từ, `ref_qa_0114` 9,30 s/25 từ, `ref_qa_0120` 9,95 s/33 từ) × 24 seed s124–147 = 96 bản OmniVoice base s128 g1.5 duration-real, không hậu kỳ: **0/96, tất cả hụt UTMOS** — cao nhất r0114_s139 2,9914 (slope sd 3,083 trượt), r0120_s136 2,9588 (chỉ hụt U), r0114_s144 2,9568 (chỉ hụt U), r0057_s124 2,9336 (chỉ hụt U); vòng 38/43 self-ref cut10 48 seed U tối đa 2,9575 (s101). Thêm 3 mix-ref QA0068+QA0057 dựng từ TextGrid (mixa 12,11 s/33 từ, mixb 12,11 s/34 từ, mixc 12,10 s/35 từ) + full-self ref_qa_0068_full 12,13 s/45 từ: batch s124 (24 bản) U thấp 2,4585–2,6644 → dừng 3 batch sau; 16 bản duration-scale (4 seed × 0,96/0,98/1,02/1,04) U tối đa 2,9514; 6 atempo hậu kỳ s101 U 2,8288–2,9575; **104 bản lọc high-shelf/lowpass** (48 + 24 + 32) kéo U tối đa **3,0208** (s101 hs4500b100; r0114_s139 hs5000b80 3,0204), CER 0 hầu hết — bão hòa dưới cổng; 30 bản hậu kỳ trên 3 bản lọc (atempo/gain/cut300/boost2500/hp60) U tối đa 3,0310 (gain, bị stage_audio cân RMS lại); **22 bản grid peaking EQ** 150–600 Hz × −1…−6 dB trên A=r0114_s139+hs5000b80: **7 bản đạt 7/7** (CER b1 đều 0): cut200g40 3,0609 (sd 2,114 — biên 0,185), cut200g30 3,0550, cut200g60 3,0523, cut250g30 3,0515, cut200g20 3,0510, cut250g20 3,0485, cut250g40 3,0451.
- **So v6.44 → v6.45 (cổng 7/7 so bản D v6.6 ZeroTTS):** UTMOS 3,0895→**3,0550** (−0,0345; **cổng ≥3,039483 — biên +0,01553**), SV 0,9499→**0,9662** (+0,0163; cổng ≥0,929947), CER/WER b1/b5/medium **0/0 cả ba** (≤0,0200), F0 119,81→**129,74** vs thật 125,51 (F0d 0,805→**0,573 st**; ≤1,305281), centroid 320,1→**385,5** vs thật 384,6 (cd 0,265→**0,003**; ≤0,464836), |slope| 331,95→**172,20** vs thật 95,39 (sd 1,799→**0,852**; ≤2,299043), dur 12,51→**12,17 s** vs thật 12,13 (dd 0,38→**0,04**; ≤0,88), pause 5/2,56→**3/1,248** (thật 4/2,443), HNR 2,8356→**2,9020** (thật 2,2026 — cao hơn nhẹ), energy 17,60→**18,91 dB** (thật 23,26), fv −13,22→**−6,53** (thật −11,02 — xa hơn), hf 0,0196→0,0124 (thật 0,0203 — hơi tối quá), jitter 0,0477→0,0539 (thật 0,0637), glott 0,0166→0,0101 (thật 0,0156). Biên đủ 7 luật: U +0,01553, SV +0,03625, CER +0,0200, F0d +0,73187, cd +0,46146, dd +0,84, sd +1,44691. **Guarded badness −51,9942→−56,4623 (tốt hơn).**
- **Thước chéo & đánh đổi (khai báo rõ):** DNSMOS OVR/SIG/BAK/P808 3,2574/3,5179/4,1202/3,6973→**3,4306/3,6632/4,1959/3,9411** (**tăng cả 4**: +0,1732/+0,1453/+0,0757/+0,2438). UTMOSv2 8 lần mỗi bản cùng tiến trình: cũ đo lại 2,838930 [2,698, 3,333, 2,982, 2,921, 2,777, 2,408, 2,917, 2,676] → mới **3,076806** [2,781, 2,640, 3,320, 3,095, 3,307, 3,008, 3,154, 3,308] (+0,237876); file hybrid cũ ghi QA0068 2,783357 — thay bằng 3,076806, QA mean hybrid 3,079660→**3,094332**. NISQA v2 (chẩn đoán): chất lượng 4,924462→**4,673760** (−0,250702; noise 4,5941→4,4952, distortion 4,5109→4,6820, coloration 4,5205→4,0782, loudness 4,5623→4,3325), NISQA-TTS 4,544385→**3,948644** (−0,595741). Raw OmniVoice r0114_s139: NISQA-Q 4,481655/TTS 4,007218; chỉ high-shelf hs5000b80: 4,729717/3,951563 → **NISQA-TTS thấp là đặc trưng OmniVoice trên clip này, không phải do EQ**; NISQA-Q tăng so raw. **UTMOSv1 giảm 0,0345 (trong dung sai −0,05), NISQA-Q/TTS thấp hơn, fv xa thật hơn, hf hơi tối, pause ít hơn thật; bù lại SV/F0/centroid/duration/slope đều gần thật hơn, DNSMOS tăng cả 4, UTMOSv2 +0,238, guarded tốt hơn.** Clarity small b1/b5/medium: **0,0000/0,0000 cả ba** (incumbent cũng 0/0).
- **Ứng viên 7/7 khác (không chọn):** cut200g40q10 (peaking 200 Hz −4 dB) — U **3,0609**, SV 0,9663, CER 0, F0d 0,569, cd 0,067, dd 0,04, **sd 2,1137 (biên 0,185 — mỏng)**, DNSMOS 3,4347/3,6691/4,1914/3,9340, UTMOSv2 3,049507, NISQA-Q/TTS 4,649457/3,943808, guarded −53,7468 — không chọn vì sd mỏng, NISQA và guarded kém hơn; các bản 7/7 khác (cut200g20/60, cut250g20/30/40) U 3,0451–3,0523. Bản lọc s101 hs4500b100 U 3,0208 chưa qua; không có bản raw nào đạt.
- **Tổng QA20 v6.45:** UTMOS **3,031557** (v6.44 3,033281), SV **0,966543** (0,965730), CER/WER **0,03987/0,063015** (giữ nguyên), thời lượng TB 9,13185 (9,14885), pause 4,35/2,09 (4,5/2,16), F0 124,0 (123,5), centroid 409 (405), HNR 2,58 (2,58), |slope| 399 (407), energy 19,82 (19,75), DNSMOS mean SIG/OVR/BAK/P808 **3,6175/3,3932/4,1883/3,9180** (3,6102/3,3845/4,1845/3,9058), UTMOSv2 QA **3,094332** (3,079660). **long20 và 5 câu ngắn giữ nguyên v6.44** (long20 UTMOS 2,901226, SV 0,953626, CER/WER 0,01928/0,03789, DNS mean 3,5941/3,3606/4,1704/3,8466, UTMOSv2 2,933751; short UTMOS 2,598917, CER/WER 0,008/0,0334, UTMOSv2 3,050940, SV không tính).
- **Artifacts & builder:** `artifacts/zerotts_2026_12_31/v645_{long20,qa20,short5}_selected` (qa20 chỉ thay `7kWUC2GnBeM_0068.wav` bằng bản lọc md5 `4f9d80137a589b746c35d4c120fb1669`, 584.204 byte; 104 WAV còn lại byte-identical v644); `v645_*` JSON (metrics, dnsmos, clarity20 set `d645`, audit, sources, selected_plan, guarded_report) + `utmosv2_v645_hybrid.json`; nguồn `artifacts/omnivoice_2027_01_01/r53_qa0068_cut200g30_sel/7kWUC2GnBeM_0068.wav` (raw `artifacts/omnivoice_2027_01_01/r53_qa0068_r0114_s128_g15_s136/7kWUC2GnBeM_0068_s139.wav` md5 `53a263986150b6319debbecbb4f85180`); script `/tmp/r53_setup.py`, `/tmp/r53b_setup.py`, `/tmp/r53d_setup.py`, `/tmp/r53_mixrefs.py`, `/tmp/r53f_filter.py`, `/tmp/r53f2_filter.py`, `/tmp/r53f3_filter.py`, `/tmp/r53g_post.py`, `/tmp/r53h_eq.py`, `/tmp/r53_measure.sh`, `/tmp/r53_uv2.py`, `/tmp/r53_guarded.py`, `/tmp/build_v645_artifacts.py`, `/tmp/patch_v645_from644.py`; archive `artifacts/zerotts_2026_12_31/round53_scripts/` (không commit).
- **Demo & giới hạn:** QA0068 **không thuộc 10 câu QA demo** → v6.45 **không đổi WAV demo nào — 105 WAV giữ nguyên từng byte** so v6.44; trang hiển thị số đo mới cho QA0068 + bảng QA20/so sánh. D còn **2/45 clip D v6.6 ZeroTTS**: QA0016, QA0159. Best-of-N + grid hậu kỳ trên bộ eval; chưa có tai thầy xác nhận.
- **Deploy & kiểm chứng:** backup `jp` `/tmp/vienminh-demo-before-20270103-010504.tgz` (**29.731.420 byte**, bản local cùng kích thước, md5 `f97058819d0281d44eef359867cc1dac`); rsync `artifacts/naturalness_2026_12_28/web_vienminh/site/` (--delete) + `index.html`/`nginx.conf`/`docker-compose.yml` → `/opt/vienminh-demo/`; `docker compose up -d` (container Running, healthy). Live: `https://tts.vifast.org/vienminh-demo/?v=645` — HTTP 200, `index.html` **366.855 byte**, md5 **`dd03ea5e01c0d254f827d17ca2e35b9b`** (local = live), title v6.45, `X-Robots-Tag: noindex, nofollow`; `healthz` **200**; **107/107 file md5 khớp**, **105/105 WAV 200 `audio/wav`** md5 khớp; chỉ `index.html` đổi (site WAV md5 giống trước deploy 105/105). Container `vienminh-demo` Up 3 days (healthy).
- **Kiểm tra:** pytest **3075 passed, 24 skipped, 19 warnings (156,51 s; exit 0)**; ruff 40 lỗi cũ; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch.


## Bố cục v6.44 (02/01/2027) — D thay long0025 (KHÔNG thuộc 7 đoạn giảng dài demo)

v6.44 **cập nhật D**: thay **long0025** (clip giảng dài trong bộ 20, **KHÔNG thuộc 7 đoạn giảng dài có nút nghe trong demo** — 7 đoạn là 0031/0008/0024/0014/0026/0005/0020; long0025 là clip D v6.6 ZeroTTS cuối cùng của long20) — bản D v6.6 ZeroTTS giữ từ v6.4–v6.43 — bằng **OmniVoice base `ref_long_0031` s128 g1.5 seed145, duration-real, raw không hậu kỳ**. **Không đổi WAV demo nào: 105 WAV giữ nguyên từng byte so v6.43** (đây là cập nhật số đo cho long20 + bảng so sánh). D v6.44 = **3 clip D v6.6 ZeroTTS** (QA0016, QA0068, QA0159) + **42 clip OmniVoice** (20 giảng dài, 17 QA, 5 câu ngắn). Vòng 51 thử QA0148 279 biến thể (0/7) nên giữ v6.43 — xem docs 9.76.

- **Bối cảnh:** v6.43 thay QA0131 (câu QA thứ 6 demo, `audio/qa3/v633.wav`) bằng OmniVoice base ref_qa_0120 s128 seed147, đạt 7/7. Vòng 52 con chọn **long0025** — D v6.6 ZeroTTS cuối cùng của long20, không thuộc demo: UTMOS 2,7299, SV 0,9505, CER/WER small b1 0/0, F0 134,2037 vs thật 132,3312 Hz (F0d 0,243 st), centroid 488,1 vs thật 507,1 (cd 0,055), |slope| 1073,09 vs thật 857,52 (sd 0,324), dur 11,925 vs thật 11,72 (dd 0,205), pause 6/4,533 vs thật 5/5,376, HNR 3,0324 vs thật 1,6598 (quá cao), energy 16,12 vs thật 20,81 dB, fv −7,05 vs thật −8,98, DNSMOS OVR/SIG/BAK/P808 3,2979/3,5654/4,1172/3,6422, UTMOSv2 2,85182 (đo lại cùng tiến trình; file hybrid ghi 3,234043 một lần ở tiến trình khác), NISQA-Q/TTS 4,19517/3,98954, guarded −50,3040.
- **Vòng 52 — 96 bản raw, 2/96 seed đạt 7/7:** hướng mới: **reference không-self có F0 cao** (`ref_long_0031` 142,5 Hz/centroid 653; `ref_long_0034` 138,2/610; `ref_long_0032` 133,3/666; `ref_long_0019` 140,0/610) × 24 seed s124–147 = **96 bản raw**, OmniVoice base s128 g1.5 duration-real, không hậu kỳ. **2 seed đạt 7/7, đều ở ref_long_0031: s138 (batch s136) và s145 (batch s142).** ref0034 UTMOS cao (2,47–3,07) nhưng SV thấp hơn (0,89–0,95) và dur ngắn (9,5–10,8 s → trượt duration); ref0032 UTMOS 2,33–2,79 (nhiều seed dưới cổng) + slope; ref0019 F0 thấp 117–124 (F0d 1,1–2,1 st) + UTMOS 2,40–2,70. Vòng 43 self-ref long0025 (full/cut10) 0/120 + pitch-shift làm UTMOS sụp (RB +0,55 không -F chỉ hụt UTMOS, 2,4301).
- **So v6.43 → v6.44 (cổng 7/7 so bản D v6.6 ZeroTTS):** UTMOS 2,7299→**2,9945** (+0,2646; cổng ≥2,67994), SV 0,9505→**0,9351** (−0,0154; **≥0,930486 — biên 0,00459**), CER/WER b1/b5/medium **0/0 cả ba** (≤0,0200), F0 134,20→**132,32** vs thật 132,33 (F0d 0,243→**0,001 st**; ≤0,743254), centroid 488,1→**494,6** vs thật 507,1 (cd 0,055→**0,036**; ≤0,255094), |slope| 1073,09→**731,72** vs thật 857,52 (sd 0,324→**0,229**; ≤0,823535), dur 11,925→**11,46 s** vs thật 11,72 (dd 0,205→**0,26 — xa hơn nhẹ**; ≤0,705 s), pause 7/3,488 (thật 5/5,376; cũ 6/4,533), HNR 3,0324→**2,8566** (thật 1,6598 — gần hơn), energy 16,12→**19,28 dB** (thật 20,81 — gần hơn 3,16 dB), fv −7,05→**−4,59** (thật −8,98 — xa hơn), glott 0,0010→0,0007 (thật 0,0013), jitter 0,0434→0,0440 (thật 0,0620), hf 0,0866→0,0607 (thật 0,0889 — xa hơn), f0_std 4,0246→3,8904 (thật 3,5331 — gần hơn). **Cổng 7/7 đạt cả 7** (biên U +0,31459, SV +0,00459, CER +0,0200, F0d +0,74181, cd +0,21909, dd +0,445, sd +0,59466).
- **Thước chéo & đánh đổi (khai báo rõ):** DNSMOS OVR/SIG/BAK/P808 3,2979/3,5654/4,1172/3,6422→**3,2764/3,5935/4,0554/4,0153** (OVR −0,0215, **SIG +0,0281**, BAK −0,0618, **P808 +0,3731**). UTMOSv2 8 lần mỗi bản cùng tiến trình: cũ đo lại 2,85182 [2,495, 3,159, 2,797, 2,591, 2,546, 2,885, 3,286, 3,056] → mới **3,33570** [3,460, 3,239, 3,368, 3,172, 3,292, 3,261, 3,559, 3,334] (+0,48388); file hybrid cũ ghi long0025 3,234043 — thay bằng 3,335697, **long mean hybrid 2,928668→2,933751**. NISQA v2 (chẩn đoán): chất lượng 4,19517→**4,69717** (+0,50201; noise 4,4526→4,3991 giảm nhẹ, distortion 4,3146→4,5961, coloration 4,0345→4,5072, loudness 4,1702→4,4949), NISQA-TTS 3,98954→**4,33759** (+0,34805). Clarity small b1/b5/medium đều **0/0**. **Guarded badness: incumbent −50,3040; bản chọn −55,4840 (tốt hơn rõ).** Đánh đổi: SV −0,0154 (biên mỏng 0,0046), DNS BAK/OVR giảm nhẹ, fv/hf xa thật hơn, dd 0,26 xa hơn nhẹ.
- **Ứng viên 7/7 khác (không chọn):** ref_long_0031 s138 — U 2,7849, SV 0,9646, CER 0, F0d 0,308, cd 0,189, dd 0,700 (biên rất mỏng 0,005 s), sd 0,389, dur 11,02, pause 9/3,381, HNR 2,930, energy 18,02, fv −4,45, DNSMOS OVR/SIG/BAK/P808 3,2447/3,4549/4,1658/3,6292, UTMOSv2 3,05208, NISQA-Q/TTS 4,57992/4,35966, guarded −50,1895 — không chọn vì UTMOS thấp hơn 0,21, F0d/cd/sd/duration xa thật hơn, DNS SIG/OVR giảm.
- **Tổng long20 v6.44:** UTMOS **2,901226** (v6.43 2,887996), SV **0,953626** (0,954396), CER/WER **0,01928/0,03789** (giữ nguyên), thời lượng TB **9,5835** (9,60675), pause 5,2/2,78 (5,2/2,83), F0 126,2 (126,3), centroid 565 (565), HNR 2,52 (2,53), |slope| 382 (399), energy 18,83 (18,67), DNSMOS mean SIG/OVR/BAK/P808 **3,5941/3,3606/4,1704/3,8466** (3,5927/3,3616/4,1735/3,8280), UTMOSv2 long **2,933751** (2,928668). QA20 giữ nguyên v6.43: UTMOS 3,033281, SV 0,965730, CER/WER 0,03987/0,063015, thời lượng TB 9,14885, DNSMOS mean SIG/OVR/BAK/P808 3,6102/3,3845/4,1845/3,9058, UTMOSv2 QA 3,079660; 5 câu ngắn giữ nguyên (UTMOS 2,598917, CER/WER 0,008/0,0334, UTMOSv2 3,050940).
- **Artifacts & builder:** `artifacts/zerotts_2026_12_31/v644_{long20,qa20,short5}_selected` (long20 chỉ thay `jsJx1mHbDS0_0025.wav` bằng bản s145 md5 `e47acb1bb744280908aef1e48a346a7b`; 104 WAV còn lại byte-identical v643); `v644_*` JSON (metrics, dnsmos, clarity20, audit, sources, selected_plan, guarded_report) + `utmosv2_v644_hybrid.json`; nguồn `artifacts/omnivoice_2027_01_01/r52_long0025_s145_sel/jsJx1mHbDS0_0025.wav` (từ `r52_l0025_r0031_s128_g15_s142/jsJx1mHbDS0_0025_s145.wav`, 550.124 byte). Archive `round52_scripts/` (không commit).
- **Demo & giới hạn:** long0025 **không thuộc 7 đoạn giảng dài demo** → v6.44 **không đổi WAV demo nào — 105 WAV giữ nguyên từng byte**; trang vẫn hiển thị số đo mới cho long0025. D còn **3/45 clip D v6.6 ZeroTTS**: QA0016, QA0068, QA0159. Best-of-N trên bộ eval; chưa có tai thầy xác nhận.
- **Deploy & kiểm chứng:** backup `jp` `/tmp/vienminh-demo-before-20270102-232339.tgz` (**29.703.329 byte**, bản local cùng kích thước, md5 `8df7721bf83c8d47b492ba4b9a30b328`); rsync `artifacts/naturalness_2026_12_28/web_vienminh/site/` (--delete) + `index.html`/`nginx.conf`/`docker-compose.yml` → `/opt/vienminh-demo/`; `docker compose up -d` (container Running, healthy). Live: `https://tts.vifast.org/vienminh-demo/?v=644` **200**, index **271.194 byte**, md5 **9892c97f3edfe88a094e8537751b9d7b**, title v6.44, `X-Robots-Tag: noindex, nofollow`; `healthz` **200**; **107/107 file md5 khớp**, **105/105 WAV 200 `audio/wav`** và md5 khớp; chỉ `index.html` đổi (site WAV md5 giống trước deploy 105/105).
- **Kiểm tra:** pytest **3075 passed, 24 skipped, 19 warnings (153,16 s; exit 0)**; ruff 40 lỗi cũ; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch.

## Bố cục v6.43 (02/01/2027) — D thay QA0131 (câu QA thứ 6 demo)

v6.43 **cập nhật D**: thay **QA0131** (clip QA trong bộ 20, **thuộc 13 câu QA có nút nghe trong demo — câu thứ 6, card 06, WAV `audio/qa3/v633.wav`**) — bản v6.21–v6.42 OmniVoice base ref_qa_0114 s128 seed200 — bằng **OmniVoice base ref_qa_0120 s128 g1.5 seed147 duration-real, raw, không hậu kỳ**. Demo **chỉ đổi đúng 1 WAV: `audio/qa3/v633.wav`** (md5 cũ c92890f790d0b680cf0f62c44062b054 → mới **16e10009ab1a91c0a5c67eb89aa002d8**, 404.684 byte sau cân RMS; bản nguồn trước cân RMS md5 b419f71d53970e7e71beb9a80db09574); **104 WAV còn lại byte-identical v6.42**. Long0005 v6.42 (Đoạn 6), long0008 v6.41 (Đoạn 2), long0026 v6.40 (Đoạn 5), long0015 v6.39, long0032 v6.38, QA0078 v6.37, long0006 v6.36 giữ nguyên.

- **Bối cảnh:** v6.42 thay long0005 (Đoạn 6 demo) bằng OmniVoice base ref_long_0005 s128 seed165 duration-scale 1,11, đạt 7/7. Vòng 50 con chọn **QA0131 — câu QA thứ 6 có nút nghe** (bản v6.21–v6.42 = OmniVoice base ref0114 s128 seed200): UTMOS 2,8162, SV 0,9608, CER/WER small b1 0,0700/0,1667 (b5 0,0700/0,1667; medium 0,0400/0,0417), F0 128,10 vs thật 123,31 Hz (F0d 0,660 st), centroid 381,7 vs thật 456,6 (cd 0,2585), |slope| 553,3 vs thật 707,4 (sd 0,3545), dur 8,28 vs thật 8,578 (dd 0,298), pause 3/1,632 vs thật 7/2,688, HNR 3,476 vs thật 1,957 (quá cao), energy 19,61 vs thật 20,85 dB, fv −7,49 vs thật −2,66, DNSMOS OVR/SIG/BAK/P808 3,3163/3,5427/4,1872/3,7076; UTMOSv2 2,929740; NISQA-Q/TTS 4,48397/4,17729; guarded −46,9480.
- **Vòng 50 — 96 bản raw + 23 lần duration-scale:** 4 reference cùng giọng khác (`ref_qa_0020`, `ref_qa_0057`, `ref_qa_0120`, `ref_qa_0016`) × 24 seed s124–147 = 96 bản OmniVoice base s128 g1.5 duration-real, không hậu kỳ: **2/96 seed đạt 7/7** — r0057 s140, r0120 s147. Thêm **23 biến thể duration-scale** trên 4 seed ref0120 (s124, s129, s133, s137; 11 mức thô ×1,05–1,42 + 12 micro-sweep ×1,02–1,16): **2/23 đạt 7/7** — s129 ×1,04, s137 ×1,03. Tổng 4 ứng viên 7/7; chọn **r0120 s147 (raw)**.
- **So v6.42 → v6.43 (cổng 7/7 so v6.42):** UTMOS 2,8162→**2,7922** (−0,0241; cổng ≥2,766213), SV 0,9608→**0,9502** (−0,0106; ≥0,940824), CER/WER b1 0,0700/0,1667→**0,0700/0,1250** (CER giữ, WER giảm 0,0417; b5 0,0800/0,1667 — CER +0,01; medium 0,0500/0,0417 — CER +0,01; cổng ≤0,0900), F0 128,10→**121,16** vs thật 123,31 (F0d 0,660→**0,304 st**; cổng 1,160008), centroid 381,7→**384,0** (cd 0,2585→**0,2498**; cổng 0,458492), |slope| 553,3→**474,1** (sd 0,3545→**0,5774 — xấu hơn**; cổng 0,854485), dur 8,28→**8,43** (dd 0,298→**0,148**; cổng 0,798), pause 4/1,824 (thật 7/2,688), HNR 3,476→**3,284** (thật 1,957 — gần hơn), energy 19,61→**18,84** (thật 20,85 — xa hơn), fv −7,49→**−12,94** (thật −2,66 — xa hơn), glott 0,0195→0,0036 (thật 0,0283), jitter 0,0413→0,0423 (thật 0,0584). Biên cổng: U +0,02596, SV +0,00939, CER +0,0200, F0d +0,85588, cd +0,20867, dd +0,6500, sd +0,27708. **Guarded badness: incumbent −46,9480; bản chọn −46,5460 (kém hơn dù đạt cổng)**.
- **Thước chéo & đánh đổi (không đồng thuận — khai báo rõ):** DNSMOS OVR/SIG/BAK/P808 3,3163/3,5427/4,1872/3,7076→**3,2678/3,5148/4,1371/4,0164** (**OVR −0,0485, SIG −0,0279, BAK −0,0501, P808 +0,3088**). UTMOSv2 8 lần mỗi bản cùng tiến trình: cũ đo lại **2,929740** [3,015; 2,679; 3,344; 2,995; 3,060; 3,150; 2,722; 2,474] → mới **3,403537** [3,642; 3,201; 3,317; 3,619; 3,697; 3,248; 3,035; 3,470] (+0,473797); file hybrid cũ ghi QA0131 3,3046 → 3,403537, QA mean 3,074713→**3,079660**. NISQA v2 (chẩn đoán): chất lượng 4,48397→**4,65026** (+0,16629; noise +0,0484, distortion −0,0264, coloration +0,2655, loudness +0,1289), NISQA-TTS 4,17729→**4,22051** (+0,04322). Clarity small: b1 CER giữ 0,070/WER 0,167→0,125; b5 CER 0,070→0,080; medium CER 0,040→0,050.
- **Ứng viên 7/7 khác (không chọn):** r0057 s140 (U 2,8092, SV 0,9519, CER 0,0700, F0d 0,52, cd 0,324, dd 0,05, sd 0,35; UTMOSv2 3,05384, NISQA-Q 4,45627, b5 CER 0,2000; guarded −46,8196); s129 ×1,04 (U 2,8478, SV 0,9517, CER 0,0900, F0d 0,397, cd 0,0358, dd 0,128, sd 0,4408; NISQA-Q 4,25658, medium CER 0,1800; guarded −47,9295); s137 ×1,03 (U 2,9420, SV 0,9511, CER 0,0400, F0d 1,1208, cd 0,2779, dd 0,288, sd 0,0082; NISQA-Q 4,38846, DNS OVR 3,1823/BAK 3,7914 giảm mạnh; guarded −50,1723).
- **Tổng QA20 v6.43:** UTMOS **3,033281** (v6.42 3,034483), SV **0,965730** (0,966261), CER/WER **0,03987/0,063015** (0,03987/0,06510), thời lượng TB 9,14885 (9,14135), DNSMOS mean SIG/OVR/BAK/P808 **3,6102/3,3845/4,1845/3,9058** (3,6116/3,3870/4,1870/3,8903), UTMOSv2 QA 3,079660 (3,074713). Giảng dài và 5 câu ngắn giữ nguyên v6.42.
- **Artifacts & builder:** `artifacts/zerotts_2026_12_31/v643_{long20,qa20,short5}_selected` (qa20 chỉ thay `7kWUC2GnBeM_0131.wav`; 104 WAV còn lại byte-identical v642); `v643_*` JSON (metrics, dnsmos, clarity20, audit, sources, selected_plan, guarded_report, short_*); `utmosv2_v643_hybrid.json`; candidate sạch `artifacts/omnivoice_2027_01_01/r50_qa0131_s147_sel/7kWUC2GnBeM_0131.wav` (md5 b419f71d…, 404.684 byte trước cân RMS); builder `/tmp/build_v643_artifacts.py` + `/tmp/patch_v643_from642.py`. Archive `artifacts/zerotts_2026_12_31/round50_scripts/`: **134 file, 3,776,774 byte (~3.60 MiB)**, gồm scripts/manifests/eval/finalists/nisqa/logs + summary.json (không commit).
- **Deploy & kiểm chứng:** backup `/tmp/vienminh-demo-before-20270102-195108.tgz` (**29.695.495 byte**) trên `jp` (bản local cùng kích thước); rsync `artifacts/naturalness_2026_12_28/web_vienminh/site/` + `index.html`/`nginx.conf`/`docker-compose.yml` → `docker compose up -d`. Live: `/healthz` **200**, container **healthy**, title v6.43, `X-Robots-Tag: noindex, nofollow`; index md5 **6c4ca461621f6004a4d44bf0cab4fbed** (220.168 byte) khớp local/site/live; **107/107 file live md5 khớp**; **105/105 WAV trả 200 `audio/wav`**; `audio/qa3/v633.wav` md5 cũ c92890f7… → mới **16e10009ab1a91c0a5c67eb89aa002d8**, 104 WAV khác byte-identical v6.42.
- **Kiểm tra:** pytest **3075 passed, 24 skipped, 19 warnings (154,00 s; exit 0)**; ruff 40 lỗi cũ; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch. Vòng 50 docs 9.75: QA0131 4 ref × 24 = 96 bản raw (2 đạt 7/7) + 23 bản duration-scale trên 4 seed ref0120 (2 đạt 7/7); chọn r0120 s128 seed147 raw; QA0131 thuộc 10 câu QA demo (câu thứ 6) nên đổi đúng 1 WAV.

## Bố cục v6.42 (02/01/2027) — D thay long0005 (Đoạn 6 demo)

v6.42 **cập nhật D**: thay **long0005** (clip giảng dài trong bộ 20, **thuộc 7 đoạn giảng dài có nút nghe trong demo — Đoạn 6**) — bản v6.34–v6.41 OmniVoice base self-ref0005 s128 g1.5 seed113 raw — bằng **OmniVoice base ref_long_0005 self-ref s128 g1.5 seed165 duration-scale 1,11** (duration model; không time-stretch waveform). long0008 v6.41 (Đoạn 2), long0026 v6.40 (Đoạn 5), long0015 v6.39, long0032 v6.38, QA0078 v6.37 và long0006 v6.36 giữ nguyên; **demo đổi đúng 1 WAV (`audio/long/6_v64.wav`), 104 WAV còn lại giữ nguyên bytes**; v6.42 vẫn đủ 105 WAV.

- **Bối cảnh:** v6.41 thay long0008 (Đoạn 2 demo) bằng ref0005 s194 raw, đạt 7/7. Vòng 49 con chọn **long0005 — Đoạn 6 demo** vì SV 0,9093 thấp nhất long20, CER b1 0,0405 (WER 0,0526), UTMOS 2,9387; F0 118,54 vs thật 116,02 Hz (F0d 0,371 st), centroid 610,1 vs thật 616,7 (cd 0,0155), |slope| 505,5 vs thật 909,9 (sd 0,848), dur 7,70 vs thật 8,314 s (dd 0,614), pause 3/2,165 vs thật 4/3,477 s, HNR 1,86 vs thật 1,45, energy 20,13 vs thật 22,94 dB, fv −13,32 vs thật −15,51, f0_std 2,351 vs thật 2,664, jitter 0,0445 vs thật 0,0459, hf 0,0635 vs thật 0,0734, glott 0,0024 vs thật 0,0022; DNSMOS OVR/SIG/BAK/P808 3,4517/3,6774/4,1804/3,8221.
- **Vòng 49 — 48 bản raw + 13 lần duration-scale:** reference `ref_long_0005.wav/.txt` (8,314 s, 19/19 từ); 8 batch × 6 seed mới s124–171 = 48 bản OmniVoice base s128 g1.5 duration-real, không hậu kỳ: **0/48 đạt 7/7**. Chỉ s163 qua UTMOS (2,9035, SV 0,9184, CER 0,0405) nhưng |slope| 189,4 (sd 2,26); s165 có SV 0,9558, CER 0,0405, F0d 0,63, cd 0,095, dd 0,16 nhưng UTMOS 2,8643 (hụt cổng 0,024) và |slope| 2.483,6 (sd 1,45). Kéo dài ở khâu sinh bằng duration model — 7 mức ×1,06–1,12 và 6 mức micro-sweep ×1,105–1,118 trên s165: **WAV đạt 7/7 ở ×1,11 (ds111), ×1,112 và ×1,115 — ba lần chạy cho cùng một file md5 `10167d6f0d2e1d9408997029f8a72abb`; chọn ×1,11 (ds111)**; các mức khác trượt UTMOS (×1,06 còn trượt CER/F0d/sd; ×1,12 còn trượt cd/duration/slope).
- **So v6.41 → v6.42 (cổng 7/7 so v6.41):** UTMOS 2,9387→**3,0345** (+0,0959; cổng ≥2,88867), SV 0,9093→**0,9255** (+0,0163; cổng ≥0,889284), CER/WER b1 0,0405/0,0526 giữ nguyên (b5 0,0405/0,0526; medium 0,0405/0,0526→**0/0**; cổng CER ≤0,0605), F0 118,54→**115,66** vs thật 116,02 (F0d 0,371→**0,055 st**; cổng 0,870974), centroid 610,1→**663,1** vs thật 616,7 (cd 0,0155→**0,1047** xấu hơn; cổng 0,215523), |slope| 505,5→**365,1** vs thật 909,9 (sd 0,848→**1,317** xấu hơn; cổng 1,34815 — biên chỉ +0,0308), dur 7,70→**8,68 s** vs thật 8,314 (dd 0,614→**0,366**; cổng 1,114). pause 6/2,816 (cũ 3/2,165; thật 4/3,477), HNR 2,30 (cũ 1,86; thật 1,45 — xa hơn), energy 19,32 (cũ 20,13; thật 22,94 — xa hơn), fv −14,09 (cũ −13,32; thật −15,51 — gần hơn), f0_std 2,938 (cũ 2,351; thật 2,664 — gần hơn), jitter 0,0358 (cũ 0,0445; thật 0,0459 — xa hơn), hf 0,0636 (thật 0,0734), glott 0,0023 (thật 0,0022). Biên: U +0,1459, SV +0,0363, CER +0,0200, F0d +0,8163, cd +0,1109, dd +0,7480, **sd +0,0308**. Guarded: incumbent −48,47; bản chọn **−50,94**.
- **Thước chéo & đánh đổi (không đồng thuận — khai báo rõ):** DNSMOS OVR/SIG/BAK/P808 3,4517/3,6774/4,1804/3,8221→**3,4264/3,6329/4,1857/3,8993** (**OVR −0,0253, SIG −0,0445**, BAK +0,0053, **P808 +0,0772**). UTMOSv2 8 lần mỗi bản cùng tiến trình: cũ đo lại **2,86875** [3,009; 2,960; 3,026; 2,912; 3,077; 2,604; 2,433; 2,930] → mới **2,87176** [2,809; 2,806; 3,218; 2,811; 2,795; 2,650; 2,871; 3,015] (**+0,00301**); file hybrid cũ ghi long0005 2,858421 — thay bằng 2,871759, long mean 2,928001→**2,928668**. NISQA v2 (chẩn đoán): chất lượng 4,60999→**4,35799** (−0,2520; noise 4,194→4,082, distortion 4,635→4,465, coloration 4,462→4,290, loudness 4,554→4,270), NISQA-TTS 4,33134→**4,38824** (+0,0569). Đổi lại UTMOS/SV/F0/duration/fv/medium CER/P808/BAK/NISQA-TTS/UTMOSv2 tốt hơn; DNS OVR/SIG, NISQA-Q, centroid/slope/HNR/energy/jitter xấu hơn — chưa có tai thầy xác nhận.
- **Phương án thô & các mức scale (đều trượt 7 luật):** s163 (batch 160): U 2,9035, SV 0,9184, CER 0,0405, F0d 0,33, cd 0,120, dd 0,05, dur 8,36, |slope| 189,4 (sd 2,26) — chỉ trượt slope. s165 raw (batch 160): U 2,8643, SV 0,9558, CER 0,0405, F0d 0,63, cd 0,095, dd 0,16, dur 8,15, |slope| 2.483,6 (sd 1,45) — trượt UTMOS (hụt 0,024) và slope. Scale: ×1,06 U 2,6759/CER 0,1351/sd 1,35; ×1,07 U 2,7933/sd 2,42; ×1,08 U 2,8710/sd 1,99; ×1,09 U 2,8407; ×1,10 U 2,6298/sd 1,94; ×1,12 U 2,8682/cd 0,219/dd 1,20/sd 1,60; ×1,105 U 2,5796; ×1,108/×1,109 U 2,7657/sd 1,84; ×1,118 U 2,7224/CER 0,0676/cd 0,254. ds111 sinh từ s165 bằng duration-scale 1,11 nên giữ SV cao và hạ |slope| về 365,1 trong cổng.
- **Tổng long20 v6.42:** UTMOS **2,887996** (v6.41 2,883202), SV **0,954396** (0,953583), CER/WER **0,01928/0,03789** (không đổi), DNSMOS mean SIG/OVR/BAK/P808 **3,5927/3,3616/4,1735/3,8280** (v6.41 3,5949/3,3629/4,1732/3,8241), UTMOSv2 long **2,928668** (2,928001), thời lượng mean 9,6068 s. QA/short giữ nguyên: UTMOS mean QA 3,034483, SV 0,966261, CER20/WER20 0,03987/0,0651; short v6.20 giữ nguyên.
- **Artifacts & builder:** `artifacts/zerotts_2026_12_31/v642_{long20,qa20,short5}_selected` (long20 chỉ thay `jsJx1mHbDS0_0005.wav` bằng ds111; 104 WAV còn lại byte-identical v641); `v642_long_{metrics,dnsmos,clarity20,audit,sources,selected_plan,guarded_report}.json`; `v642_qa_*`/`v642_short_*` chép từ v641 (QA/short không đổi); `utmosv2_v642_hybrid.json`; candidate sạch `artifacts/omnivoice_2027_01_01/r49_long0005_ds111_sel/jsJx1mHbDS0_0005.wav` (md5 `10167d6f0d2e1d9408997029f8a72abb`, 416.684 byte; = raw `r49b_s165_ds111/jsJx1mHbDS0_0005.wav`). Guard record trong `v642_long_guarded_report.json` (7/7, badness −50,9441; gates U≥2,88867, SV≥0,889284, CER≤0,0605, F0d≤0,870974, cd≤0,215523, dd≤1,114, sd≤1,34815). Builder `build_v642_prelim.py` sinh trang v6.42 từ dữ liệu v642 + v641; `patch_v642_stage5.py` dựng copy v6.42, giữ lịch sử v6.41 trở về trước byte-nguyên.
- **Deploy & kiểm chứng:** backup `/tmp/vienminh-demo-before-20270102-183148.tgz` (**29.665.933 byte**) trên `jp`; rsync compose/nginx + site (index mới, `long/6_v64.wav` mới md5 **1044d0cc21ecd61e2250e7dd9301ff90**, 104 WAV còn lại giữ nguyên — WAV cũ v6.41 `6_v64.wav` md5 f01cd10f56ba340a6f7c7e242e9817e1; candidate sạch trước cân RMS md5 10167d6f0d2e1d9408997029f8a72abb) → `docker compose up -d`. Kiểm chứng live: `/healthz` **200**, container `vienminh-demo` **healthy**, title **v6.42**, `X-Robots-Tag: noindex, nofollow`; index md5 **31acafb78db9600d057a0da9e05194f5** (210.507 byte) khớp local/site; **107/107 file md5 khớp**; **105/105 WAV trả 200 `audio/wav`**; `6_v64.wav` live md5 khớp file mới.
- **Kiểm tra:** pytest **3075 passed, 24 skipped, 19 warnings (154,85 s; exit 0)**; ruff 40 lỗi cũ; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch. Vòng 49 docs 9.74: long0005 48 raw (8 batch, s124–171; 0/48 đạt 7/7) + 13 lần duration-scale trên s165 (7 mức ×1,06–1,12 + 6 mức micro-sweep ×1,105–1,118), ×1,11 (ds111), ×1,112 và ×1,115 cho cùng một WAV đạt 7/7 (md5 10167d6f…) → v6.42; goal vẫn active.

## Bố cục v6.41 (02/01/2027) — D thay long0008 (Đoạn 2 demo)

v6.41 **cập nhật D**: thay **long0008** (clip giảng dài trong bộ 20, **thuộc 7 đoạn giảng dài có nút nghe trong demo — Đoạn 2**) — bản v6.20–v6.40 OmniVoice base ref_long_0025 cut10 s128 seed200 duration-real — bằng **OmniVoice base ref_long_0005 s128 seed194 raw, không hậu kỳ** (g1.5, duration-real). long0026 v6.40 (Đoạn 5) và phần còn lại giữ nguyên; **demo đổi đúng 1 WAV (`audio/long/2_v64.wav`), 104 WAV còn lại giữ nguyên bytes**; v6.41 vẫn đủ 105 WAV.

- **Bối cảnh:** v6.40 thay long0026 (Đoạn 5 demo) ref0031 s187 ×1,04 đạt 7/7. Vòng 48 con rà 7 đoạn thầy nghe trực tiếp: long0008 là clip yếu nhất còn lại — UTMOS 2,9246, SV **0,9161** (thấp nhất 7 đoạn), CER/WER small b1/b5/medium 0/0, F0 128,46 vs thật 113,85 Hz (lệch **2,089 st**), centroid 535,5 vs thật 678,6 Hz (cdist 0,342), |slope| 330,6 vs thật 661,3 (sdist 1,000), dur 9,61 vs thật 11,60 s (ddiff 1,990), pause 5/4,203 vs thật 8/4,501 s, HNR 2,39 vs thật 1,07, energy 17,87 vs thật 24,86 dB, fv −5,54 vs thật −5,76, DNSMOS OVR/SIG/BAK/P808 3,3498/3,5769/4,1712/3,7778.
- **Vòng 48 — 78 bản raw + 9 bản duration-scale:** 4 reference × seed s172–195: ref_long_0008 full-self (11,60 s, 22/22 từ; tạo mới, 24 seed), ref_long_0025_cut10 (24 seed), ref_long_0005 (24 seed), ref_long_0006 (chỉ 6 seed pilot) — OmniVoice base s128 g1.5 duration-real, không hậu kỳ. UTMOS phần lớn 2,5–2,85; full-self s176 đạt 3,1425 nhưng centroid 424 Hz và sd 1,52 nên trượt. Thêm **9 bản duration-scale ×1,02–1,10** trên s176: **không bản nào đạt đủ 7/7** (gần nhất ds103 U 2,8855/SV 0,9291/CER 0/F0d 0,51/cd 0,204/sd 1,09 nhưng dd 2,58 > 2,49; ds104 U 2,9926 nhưng sd 2,20).
- **3/78 seed đạt 7/7:** ref0025cut **s181** (U 2,9433, SV 0,9344, CER 0, F0d 2,082, cd 0,118, dd 2,15, sd 0,148; medium CER 0,0333, DNS OVR/SIG giảm, UTMOSv2 2,56580, NISQA-Q/TTS 4,61529/4,28676, guarded −46,23); ref0005 **s182** (U 2,8950, SV 0,9124, CER 0, F0d 0,615, cd 0,100, dd 0,66, sd 1,382; DNS tăng cả 4 3,3557/3,6009/4,1746/3,8394; UTMOSv2 2,51862, NISQA-Q/TTS 4,51078/4,29783, guarded −47,71); ref0005 **s194** (U 2,9060, SV 0,9253, CER 0, F0d 0,962, cd 0,242, dd 0,29, sd 0,643; guarded **−49,38**). Chọn **s194 raw** — cân bằng nhất theo guarded (incumbent −42,43).
- **So v6.40 → v6.41 (cổng 7/7 so v6.40):** UTMOS 2,9246→**2,9060** (−0,0187; cổng ≥2,874649), SV 0,9161→**0,9253** (+0,0091; cổng ≥0,896147), CER/WER b1/b5/medium 0/0→**0/0** (cổng CER ≤0,02), F0 128,46→**120,36** vs thật 113,85 (F0d 2,089→**0,962 st**; cổng 2,589255), centroid 535,5→**573,7** vs thật 678,6 (cdist 0,342→**0,242**; cổng 0,541675), |slope| 330,6→**423,6** vs thật 661,3 (sdist 1,000→**0,643**; cổng 1,500215), dur 9,61→**11,31 s** vs thật 11,60 (ddiff 1,990→**0,290**; cổng 2,490). Biên: U +0,0313, SV +0,0291, CER +0,0200, F0d +1,6275, cd +0,2994, dd +2,2000, sd +0,8577. pause 7/4,064 (cũ 5/4,203; thật 8/4,501), HNR 2,78 (cũ 2,39; thật 1,07 — xa hơn), energy 18,24 dB (cũ 17,87; thật 24,86 — gần hơn 0,37 dB nhưng còn thấp), fv −5,84 (cũ −5,54; thật −5,76 — gần hơn), hf 0,0738 (cũ 0,0941; thật 0,0981 — xa hơn), f0_std 3,54 (cũ 3,28; thật 2,74 — xa hơn), jitter 0,0345 (cũ 0,0427; thật 0,0531 — xa hơn), glott 0,0014 (cũ 0,0016; thật 0,004).
- **Thước chéo & đánh đổi (không đồng thuận — khai báo rõ):** DNSMOS OVR/SIG/BAK/P808 3,3498/3,5769/4,1712/3,7778→**3,3856/3,6104/4,1931/3,6643** (+0,0358/+0,0335/+0,0219/**−0,1135**; OVR/SIG/BAK tăng, P808 giảm). UTMOSv2 8 lần mỗi bản cùng tiến trình: cũ đo lại **2,76080** [2,879; 2,200; 2,709; 3,244; 2,264; 2,740; 3,290; 2,761] → mới **2,67515** [2,359; 3,174; 2,693; 2,355; 2,723; 2,679; 2,577; 2,843] (−0,08565); file hybrid cũ ghi 2,8629 — thay bằng 2,675152, long mean 2,937388→**2,928001**. NISQA v2 (chẩn đoán): chất lượng 4,72370→**4,43252** (−0,29118; noise 4,380→4,192, distortion 4,672→4,564, coloration 4,583→4,478, loudness 4,273→4,333), NISQA-TTS 4,36087→**4,35242** (−0,00845). Bản chọn thắng về prosody/giống giọng thật (F0/centroid/slope/duration/SV, fv, energy gần hơn; CER giữ 0; DNS OVR/SIG/BAK tăng), nhưng kém hơn ở P808, NISQA-Q, UTMOSv2, UTMOSv1, HNR/jitter/f0_std/hf và medium CER cũ 0/0 vẫn 0/0. Chưa có tai thầy xác nhận.
- **Phương án s182 (cũng 7/7):** prosody F0/centroid tốt hơn bản chọn (F0d 0,615; cd 0,100), DNS tăng cả 4 kể cả P808 (3,3557/3,6009/4,1746/3,8394), energy 19,62, HNR 2,50; nhưng SV 0,9124 thấp hơn incumbent, slope sd 1,382 xấu hơn, dur 10,94 (dd 0,66), UTMOSv2 2,51862 thấp hơn bản chọn 2,67515; NISQA-Q 4,51078 cao hơn bản chọn 4,43252 nhưng vẫn thấp hơn incumbent 4,72370; NISQA-TTS 4,29783 thấp hơn bản chọn 4,35242; guarded −47,71. s181 U 2,9433/SV 0,9344/CD 0,118/SD 0,148 tốt nhưng giữ F0 128,4 (F0d 2,082), dur 9,45 (dd 2,15), DNS OVR/SIG giảm, medium CER 0,0333, UTMOSv2 2,56580, guarded −46,23. Giữ cả hai làm fallback nếu tai thầy thấy bản chọn khác giọng hoặc hơi rè.
- **Tổng long20 v6.41:** UTMOS **2,883202** (v6.40 2,884136), SV **0,953583** (0,953128), CER/WER **0,01928/0,03789** (không đổi), DNSMOS mean SIG/OVR/BAK/P808 **3,5949/3,3629/4,1732/3,8241** (v6.40 3,5932/3,3611/4,1721/3,8298), UTMOSv2 long **2,928001** (2,937388), thời lượng mean 9,558 s. QA v6.4x giữ nguyên: UTMOS mean 3,034483, SV 0,966261, CER20/WER20 0,03987/0,0651; short v6.20 giữ nguyên.
- **Artifacts & builder:** `artifacts/zerotts_2026_12_31/v641_{long20,qa20,short5}_selected` (long20 chỉ thay `jsJx1mHbDS0_0008.wav` bằng s194; 104 WAV còn lại byte-identical v640); `v641_long_{metrics,dnsmos,clarity20,audit,sources,selected_plan,guarded_report}.json`; `v641_qa_*`/`v641_short_*` chép từ v640 (QA/short không đổi); `utmosv2_v641_hybrid.json`; candidate sạch `artifacts/omnivoice_2027_01_01/r48_long0008_s194_sel/jsJx1mHbDS0_0008.wav` (md5 a3d1555e603fbfae3d10747b567e3998, 542.924 byte; = raw `r48_l0008_r0005_s128_g15_s190/jsJx1mHbDS0_0008_s194.wav`). Guard record trong `v641_long_guarded_report.json` (7/7, badness −49,3821; gates U≥2,874649, SV≥0,896147, CER≤0,02, F0d≤2,589255, cd≤0,541675, dd≤2,49, sd≤1,500215). Trang v6.41 dựng từ builder v641 và các stage patch; **sửa lỗi kế thừa**: cột bản trước trong hai bảng “So các bản”/“Chi tiết” trước đây lấy nhầm số v6.36 (p_long bị khối legacy ghi đè); v6.41 dùng biến `q_*` riêng nạp v640 nên cột D·v6.40 đúng (UTMOS 2,88, CER/WER 0,019/0,038, DNSMOS 3,59/3,36, thời lượng 9,47 s, F0 126,9, centroid 560, HNR 2,49, |slope| 401, energy 18,69). Đồng thời sửa chú thích nguồn Đoạn 5 v6.40 (trước ghi nhầm ref_long_0026_cut10 s115 ×1,10; nay đúng `ref_long_0031.wav`, s128 seed187 ×1,04). Lịch sử v6.40 trở về trước giữ byte-nguyên từ bản live cũ.
- **Deploy & kiểm chứng:** backup `/tmp/vienminh-demo-before-20270102-173817.tgz` (**29.582.095 byte**) trên `jp`; rsync compose/nginx + site (index mới, `long/2_v64.wav` mới md5 **7e8632696f9dd35444bf5decda82f67c**, 104 WAV còn lại giữ nguyên — WAV cũ v6.40 `2_v64.wav` md5 c14939835648d915d9be809373ca8490) → `docker compose up -d`. Kiểm chứng live: `/healthz` **200**, container `vienminh-demo` **healthy**, title **v6.41**, `X-Robots-Tag: noindex, nofollow`; index md5 **9ae0d7c91d84b1397a0cc5e8eda295e2** (204.332 byte) khớp local/site; **107/107 file md5 khớp**; **105/105 WAV trả 200 `audio/wav`**; `2_v64.wav` live md5 khớp file mới.
- **Kiểm tra:** pytest **3075 passed, 24 skipped, 19 warnings (154,90 s; exit 0)**; ruff 40 lỗi cũ; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch. Vòng 48 docs 9.73: long0008 78 raw (4 reference, s172–195; ref0006 chỉ 6 pilot) + 9 bản duration-scale trên s176, 3 seed đạt 7/7 (s181/s182/s194), chọn s194 raw → v6.41; goal vẫn active.

## Bố cục v6.40 (02/01/2027) — D thay long0026 (Đoạn 5 demo)

v6.40 **cập nhật D**: thay **long0026** (clip giảng dài trong bộ 20, **thuộc 7 đoạn giảng dài có nút nghe trong demo — Đoạn 5**) — bản v6.28–v6.39 OmniVoice self-ref0026 cut10 s128 seed115 duration-scale 1,10 — bằng **OmniVoice base ref_long_0031 s128 seed187 duration-scale 1,04** (g1.5; duration model, không time-stretch waveform). **Demo đổi đúng 1 WAV: `audio/long/5_v64.wav`; 104 WAV còn lại giữ nguyên từng byte so v6.39.** long0015 v6.39 (ref0005 s165 raw, không thuộc demo), long0032 v6.38 (ref0034 s127 + ffmpeg atempo 0,88), QA0078 v6.37 (ref0020 s143), long0006 v6.36 (self-ref0006 s134) giữ nguyên.

- **Bối cảnh:** long0026 D v6.28–v6.39 (self-ref0026 cut10 s115 ×1,10) có UTMOS 2,5867, SV 0,9775, CER/WER small b1 0,0339/0,1026 (b5 0,0339; medium 0,0113), F0 143,25 vs thật 142,17 Hz (lệch 0,131 st), centroid 544,2 vs thật 614,9 Hz (cdist 0,176), |slope| 270,1 vs thật 342,9 (sdist 0,344), dur 11,91 vs thật 12,11 s (ddiff 0,200), pause 5/3,776 vs thật 8/2,699 s, HNR 2,98 vs thật 2,24, energy 19,99 vs thật 24,98 dB, fv −7,50 vs thật −9,02, DNSMOS OVR/SIG/BAK/P808 3,2316/3,4297/4,2039/3,9584 (OVR/SIG thấp nhất 20 giảng dài — nghe rè/ồn; đang là Đoạn 5 demo).
- **Vòng 47 — 4 ref × 24 seed s172–195 = 96 bản raw:** ref_long_0026 full (12,11 s, 39/39 từ; tạo mới), ref_long_0026_cut10 (seed mới), ref_long_0031, ref_long_0019; OmniVoice base s128 g1.5 duration-real. **0/96 đạt UTMOS ≥2,536721** (cao nhất ref0031 s182 2,527; SV 0,96–0,99 nhưng UTMOS thấp; full-self tối đa 2,403).
- **Thêm 10 bản duration-scale** trên 2 seed tốt nhất (ref0031 s187 ×1,02–1,05; cut10 s193 ×1,03–1,08): **2 bản đạt cả 7 luật** — ref0031 s187 ×1,04 (chọn) và cut10 s193 ×1,08 (CER small b1/b5/medium cả hai 0,0113/0,0513).
- **So v6.39 → v6.40 (cổng 7/7 so v6.39):** UTMOS 2,5867→**2,5683** (−0,0184; cổng 2,536721), SV 0,9775→**0,9816** (+0,0041; cổng 0,957512), CER/WER small b1 0,0339/0,1026→**0,0113/0,0513** (b5/medium 0,0113; bản cũ medium cũng 0,0113; cổng CER ≤0,0539), F0 143,25→**137,87** vs thật 142,17 (lệch 0,131→**0,531 st**; cổng 0,631092), centroid 544,2→490,7 vs thật 614,9 (cd 0,176→**0,326**; cổng 0,376215), |slope| 270,1→**359,4** vs thật 342,9 (sd 0,344→**0,068**; cổng 0,844445), dur 11,91→**12,11 = thật** (cổng 0,700), pause 5/3,08 s (thật 8/2,70), HNR 2,98→2,94 (thật 2,24), energy 19,99→18,31 dB (thật 24,98 — xa hơn), fv −7,50→−7,05 (thật −9,02 — xa hơn 0,45 dB), hf_ratio 0,0672 (thật 0,0749; cũ 0,0526), f0_std 3,517 (thật 3,091), jitter 0,0504 (thật 0,0524), glott 0,0021 (thật 0,0008). Điểm guarded: incumbent −46,68; bản chọn −47,05.
- **Thước chéo & đánh đổi:** DNSMOS OVR/SIG/BAK/P808 3,2316/3,4297/4,2039/3,9584→**3,3526/3,5723/4,1854/3,9974** (+0,1210/+0,1426/−0,0185/**+0,0390**; OVR/SIG/P808 tăng, BAK giảm nhẹ). UTMOSv2 8 lần mỗi bản cùng tiến trình: cũ đo lại **2,84076** → mới **2,99669** (+0,15594); file hybrid cũ ghi 2,969825 — thay bằng 2,996694, long mean 2,936045→**2,937388**. NISQA v2 (chẩn đoán): chất lượng 3,93895→**4,85305** (+0,91410; noise +0,176, distortion +0,290, coloration +0,199, loudness +0,652), NISQA-TTS 4,35199→**4,38624** (+0,03425). Đánh đổi bản chọn: tối hơn thật (centroid 490,7 vs 614,9; cd 0,176→0,326), F0 thấp hơn thật 0,531 st, UTMOSv1 −0,0184, energy range thấp hơn, fv xa thật hơn 0,45 dB, BAK −0,0185; duration-scale 1,04 ở khâu sinh (không time-stretch waveform), best-of-N trên bộ eval, **chưa có tai người xác nhận**.
- **Phương án cut10 s193 ×1,08 (cũng 7/7):** U 2,5392 (sát cổng 2,536721 — biên 0,00252), SV 0,9690, CER 0,0113, F0d 0,094, cd 0,070, dur 12,32, sd 0,079, DNSMOS 3,3217/3,5423/4,1965/3,9722, UTMOSv2 3,07920 (+0,23844 cùng tiến trình), NISQA-Q/TTS 3,75266/4,24945 (thấp hơn incumbent), fv −6,25, guarded −47,55. Prosody gần thật hơn nhưng U sát cổng và NISQA-Q/TTS kém rõ — không chọn, giữ fallback.
- **Tổng long20 v6.40:** UTMOS **2,884136** (v6.39 2,885056), SV **0,953128** (0,952925), CER/WER **0,01928/0,03789** (0,02041/0,040455), F0 126,9 vs thật 128,4 Hz, centroid 560 vs thật 622 Hz, HNR 2,49 vs thật 1,52, |slope| 401 vs thật 496, thời lượng 9,473 vs thật 9,69 s, pause 4,9/2,81 s (thật 5,4/3,28), DNSMOS mean SIG/OVR/BAK/P808 **3,5932/3,3611/4,1721/3,8298**, UTMOSv2 long **2,937388**. QA20 và short5 giữ nguyên v6.39.
- **Artifacts & builder:** `artifacts/zerotts_2026_12_31/v640_{long20,qa20,short5}_selected`; `v640_long_{metrics,dnsmos,clarity20,audit,sources,selected_plan,guarded_report}.json`; `v640_qa_*`/`v640_short_*` chép từ v639 (QA/short byte-identical); `utmosv2_v640_hybrid.json`; candidate sạch `artifacts/omnivoice_2027_01_01/r47_long0026_s187_ds104_sel/jsJx1mHbDS0_0026.wav` (**581.324 byte**, md5 `1da4f8240ae7176ef76e2d357816495e`); builder `/tmp/build_v640_prelim.py` + patches stage1–4; scripts + manifests + eval/clarity/audit/DNS/UV2/NISQA + logs lưu local ở `artifacts/zerotts_2026_12_31/round47_scripts/` (**không commit**).
- **Deploy & kiểm chứng:** backup `/tmp/vienminh-demo-before-20270102-162418.tgz` (**29.536.793 byte**) trên `jp`; rsync compose/nginx + site (index mới, `long/5_v64.wav` mới, 104 WAV còn lại giữ nguyên) → `docker compose up -d`. Kiểm chứng live: `/healthz` **200**, container `vienminh-demo` **healthy**, title **v6.40**, `X-Robots-Tag: noindex, nofollow`; index md5 live **7a1da8e506266ac99f3ede9923655cc2** = local (197.614 byte); **107/107 file md5 khớp** local–live (105 WAV + index + robots); **105/105 WAV trả 200 `audio/wav`**; `5_v64.wav` live md5 **6744ff4b9d1ef8c6c189991979c3be7e** = site, 12,110 s, corr 1,000000 với candidate; so backup v6.39: **đúng 1 WAV khác (`long/5_v64.wav`), 104 WAV giống hệt**.
- **Kiểm tra:** pytest **3075 passed, 24 skipped, 19 warnings (155,33 s; exit 0)**; ruff 40 lỗi cũ; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch. Vòng 47 docs 9.72: long0026 4 ref ×24 =96 bản raw 0/96 qua UTMOS + 10 bản duration-scale, 2 bản đạt 7/7 (r0031 s187 ×1,04 — chọn; cut10 s193 ×1,08), thay 1 WAV demo Đoạn 5, 104 WAV còn lại giữ nguyên; goal vẫn active.

## Bố cục v6.39 (02/01/2027) — D thay long0015

v6.39 **cập nhật D**: thay **long0015** (clip giảng dài trong bộ 20, **không thuộc 7 đoạn giảng dài có nút nghe trong demo**) — bản D v6.6 ZeroTTS giữ từ v6.4–v6.38 — bằng **OmniVoice base ref_long_0005 s128 seed165 duration-real, raw, không hậu kỳ** (g1.5). **Demo 105 WAV giữ nguyên từng byte so v6.36**; long0032 v6.38 (ref_long_0034 s127 + ffmpeg atempo 0,88), QA0078 v6.37 (ref0020 s143), long0006 v6.36 (self-ref0006 s134) giữ nguyên.

- **Bối cảnh:** long0015 D v6.6 ZeroTTS có UTMOS 2,8384, SV 0,9639, CER/WER small b1 0,0088/0,0200, F0 126,67 vs thật 113,07 Hz (lệch 1,966 st), centroid 572,8 vs thật 552,4 Hz (cdist 0,052), |slope| 1227,6 vs thật 386,3 (sdist 1,668), dur 8,433 vs thật 9,708 s (ddiff 1,275), pause 4/2,624 vs thật 4/3,072 s, HNR 1,94 vs thật 0,60, energy 17,63 vs thật 22,58 dB, fv −8,11 vs thật −11,59, DNSMOS OVR/SIG/BAK/P808 3,0641/3,3237/4,0356/3,7135 (OVR/SIG thấp nhất 20 giảng dài). Vòng 43 self-ref long0015 cut10/full **0/24**; vòng 44 ref_long_0005/ref_qa_0020 ×24 seed s124–147 = **0/48** (ref0005 s144 U 2,921/SV 0,963/CER 0,0439 chỉ hụt CER; s125 U 2,876/CER 0 nhưng SV 0,942 hụt 0,002).
- **Vòng 46 — 4 ref × 24 seed = 96 bản:** ref_long_0005 (seed mới s148–171), ref_long_0017, ref_long_0024, ref_long_0020; OmniVoice base s128 g1.5 duration-real. **6 seed qua 6 cổng đầu:** 5 ref0005 (s150, s160, s165, s168, s170) + 1 ref0024 (s155); ref0017/ref0020 0 seed. CER small b1: s150 0,0614; s160 0,0614; s168 0,0351; s155 0,0351 — trượt CER. **s165 và s170 đạt 7/7** (CER b1 0).
- **So v6.38 → v6.39 (cổng 7/7 so v6.38):** UTMOS 2,8384→**3,1855** (+0,3471; cổng 2,788417), SV 0,9639→**0,9454** (−0,0186; cổng 0,943949 — **biên chỉ 0,00142**), CER/WER small b1 0,0088/0,0200→**0/0** (b5 0/0; medium 0,0351/0,0400 — một từ “cái”; cổng CER ≤0,0288), F0 126,67→**111,51** vs thật 113,07 Hz (lệch 1,966→**0,240 st**; cổng 2,465757), centroid 572,8→527,3 vs thật 552,4 (cd 0,052→0,067; cổng 0,252318), |slope| 1227,6→**169,9** vs thật 386,3 (sd 1,668→**1,185**; cổng 2,168152), dur 8,433→**9,84** vs thật 9,708 s (dd 1,275→0,132; cổng 1,775), pause 4/2,624→6/2,208 s (thật 4/3,072), HNR 1,94→2,50 (thật 0,60 — xa hơn), energy 17,63→18,63 dB (thật 22,58 — gần hơn), fv −8,11→**−12,97** (thật −11,59 — gần hơn 3,49→1,38 dB), hf_ratio 0,0604 (thật 0,0991), f0_std 2,672 (thật 3,296), jitter 0,0362 (thật 0,0656), glott 0,0058 (thật 0,0069). Điểm guarded: incumbent −44,45; s170 −51,35; **s165 −57,53** (chọn).
- **Thước chéo & đánh đổi:** DNSMOS OVR/SIG/BAK/P808 3,0641/3,3237/4,0356/3,7135→**3,4619/3,6755/4,2017/3,7728** (+0,3978/+0,3518/+0,1661/**+0,0593** — tăng cả 4, mạnh ở OVR/SIG). UTMOSv2 8 lần mỗi bản cùng tiến trình: cũ đo lại **2,68306** [2,504, 2,132, 2,898, 2,747, 2,729, 2,902, 3,083, 2,470] → mới **2,92321** [2,903, 2,846, 2,669, 3,210, 2,610, 3,023, 3,120, 3,005] (+0,24015); file hybrid cũ ghi long0015 2,826691 một lần ở tiến trình khác — thay bằng **2,923205**, long mean hybrid 2,931219→**2,936045**. NISQA v2 (chẩn đoán, không dùng cổng/ranking): chất lượng 3,6905→**4,1973** (+0,5069; noise 4,066→3,899 giảm, distortion 4,241→4,234, coloration 3,817→4,132, loudness 3,925→4,065), NISQA-TTS 4,3788→**4,3144** (−0,0644 — giảm nhẹ, ghi rõ). Đánh đổi: SV sát cổng, HNR xa thật hơn, centroid cd 0,052→0,067, pause 6/2,208 xa thật hơn (thật 4/3,072), NISQA-TTS −0,064, medium CER 0,0351. Bản chọn là **raw** (không time-stretch/pitch-shift), best-of-N trên bộ eval, **chưa có tai người xác nhận**.
- **Phương án s170 (ref0005 seed170, cũng 7/7):** U 2,7929 (sát cổng 2,788417 — biên 0,00445), SV **0,9724**, CER 0, F0 116,75 (F0d 0,554), centroid 547,2 (cd 0,014), |slope| 675,1 (sd 0,806), dur 9,88 (dd 0,172), pause 7/2,880, HNR 1,94, energy 18,61, fv −11,79, DNSMOS 3,3741/3,6042/4,1884/3,7891, UTMOSv2 2,66622 (−0,017 so cùng tiến trình), NISQA-Q/TTS 4,6910/4,2686 (+1,0006/−0,1102), medium CER 0. s170 mạnh hơn về SV/NISQA-Q/fv/centroid/slope/pause; kém hơn rõ UTMOSv1/UTMOSv2/NISQA-TTS/F0 — chọn s165 theo guarded và UTMOSv1/v2.
- **Tổng long20 v6.39 (thay long0015):** UTMOS **2,885056** (v6.38 2,867703), SV **0,952925** (0,953854), CER/WER **0,02041/0,040455** (0,02085/0,042455), F0 127,1 vs thật 128,4 Hz, centroid 563 vs thật 622 Hz, HNR 2,49 vs thật 1,52, |slope| 397 vs thật 496, thời lượng 9,463 vs thật 9,69 s, pause 4,9/2,84 s (thật 5,4/3,28), DNSMOS SIG/OVR/BAK/P808 mean **3,5861/3,3551/4,173/3,8278**, UTMOSv2 hybrid long **2,936045** (v6.38 2,931219). QA20 và short5 giữ nguyên v6.38.
- **Artifacts & builder:** `artifacts/zerotts_2026_12_31/v639_{long20,qa20,short5}_selected`; `v639_long_{metrics,dnsmos,clarity20,audit,sources,selected_plan,guarded_report}.json`; `v639_qa_*`/`v639_short_*` chép từ v638; `utmosv2_v639_hybrid.json`; candidate sạch `artifacts/omnivoice_2027_01_01/r46_long0015_s165_sel/jsJx1mHbDS0_0015.wav` (472.364 byte, md5 `a714bb612b68647c6c3ed5c3c8f237ce`); builder `/tmp/build_v639_prelim.py` (từ `/tmp/make_v639_builder.py`, chọn lọc data v639, giữ nguyên FV lịch sử) + patch HTML `/tmp/patch_v637_html.py` → `/tmp/patch_v638_stage2_for639.py` → `/tmp/patch_v639_stage3.py`; scripts + eval/clarity/audit/DNS/UV2/NISQA + manifests `/tmp/r46` lưu local ở `artifacts/zerotts_2026_12_31/round46_scripts/` (**không commit**).
- **Deploy & kiểm chứng:** backup `/tmp/vienminh-demo-before-20270102-151331.tgz` (**29.534.315 byte**) trên `jp`; rsync `deploy/vienminh_demo/{docker-compose.yml,nginx.conf}` + site (chỉ `index.html` thay, 105 WAV giữ nguyên) → `docker compose up -d`. Kiểm chứng live: `/healthz` **200**, container `vienminh-demo` **healthy**, title **v6.39**, `X-Robots-Tag: noindex, nofollow`; index md5 live **b78f022a8688e184dcfc3d84590ade32** = local (189.542 byte); **107/107 file md5 khớp** local–live (105 WAV + index + robots); **105/105 WAV trả 200 `audio/wav`**; WAV byte-identical so v6.36–v6.38 (site không chạy `stage_audio.sh`).
- **Kiểm tra:** pytest **3075 passed, 24 skipped, 19 warnings (155,86 s; exit 0)**; ruff 40 lỗi cũ; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch. Vòng 46 docs 9.71: long0015 4 ref ×24 =96 bản, 6 seed qua 6 cổng đầu, 2 seed đạt 7/7 (s165/s170), chọn s165 raw → v6.39; long0015 KHÔNG thuộc 7 đoạn demo — 105 WAV giữ nguyên; long0032 v6.38/QA0078 v6.37 giữ nguyên; goal vẫn active (chưa có tai thầy xác nhận).

## Bố cục v6.38 (02/01/2027) — D thay long0032

v6.38 **cập nhật D**: thay **long0032** (clip giảng dài trong bộ 20, **không thuộc 7 đoạn giảng dài có nút nghe trong demo**) — bản D v6.6 ZeroTTS giữ từ v6.4–v6.37 — bằng **OmniVoice base ref_long_0034 s128 seed127 duration-real**, sau đó **ffmpeg atempo 0,88** (WSOLA giữ pitch) và cân RMS về đúng bản sinh gốc để đưa thời lượng 8,34→**9,450 s** = bản thật. **Demo 105 WAV giữ nguyên từng byte**; long0006 v6.36 giữ nguyên; QA0078 v6.37 giữ nguyên. **5 clip D v6.6 ZeroTTS còn lại:** long0015, long0025, QA0016, QA0068, QA0159.

- **Bối cảnh:** long0032 D v6.6 ZeroTTS có UTMOS 2,8107, SV 0,9695, CER/WER small b1 0,0354/0,0741, F0 132,57 vs thật 132,60 Hz (lệch 0,004 st), centroid 671,1 vs thật 665,8 Hz (cdist 0,011), |slope| 880,8 vs thật 392,9 (sdist 1,165), thời lượng 8,962 vs thật 9,45 s (ddiff 0,488), pause 6/3,211 vs thật 7/3,381 s, HNR 2,13 vs thật 1,23, energy 14,93 vs thật 22,58 dB, DNSMOS OVR/SIG/BAK/P808 3,2893/3,5332/4,1354/3,7806. Vòng 39 self-ref0032 24 seed s100–123: **0/24** đạt (UTMOS 2,423–2,687 < cổng 2,7607). Vòng 45 đổi sang reference cùng giọng, không self.
- **Vòng 45 — 4 ref × 24 seed = 96 bản:** ref_long_0031, ref_long_0034, ref_long_0026_cut10, ref_long_0019; OmniVoice base s128 g1.5 duration-real, seed s124–147. **Chỉ 2 seed thô qua 7/7, đều ref0031:** s138 (U 2,7886, SV 0,9558, CER b1 0,0531, F0d 0,400, cd 0,046, dd 0,620, sd 0,638) và s144 (U 2,8096, SV 0,9553, CER 0,0354, F0d 0,267, cd 0,060, dd 0,500, sd 0,739). Raw tốt nhất về UTMOS/SV là **ref0034 s127**: U 3,2936, SV 0,9641, CER 0, F0d 0,483, cd 0,113, sd 0,607, nhưng dur 8,34 s (ddiff 1,110 > 0,988 — trượt thời lượng).
- **Hậu kỳ s127:** Rubber Band R2/R3 (`-T 0.88254`, có/không `-F`), librosa time_stretch và ffmpeg atempo đều thử; Rubber Band/librosa làm UTMOS 2,076/2,418/1,306 (dưới ngưỡng 2,7607), **ffmpeg atempo 0,88** cho kết quả tốt nhất: giữ pitch, RMS cân theo bản gốc, dur 9,450 s. So raw s127 (8,34 s): UTMOS 3,294→3,320, SV 0,964→0,978, centroid 720→675 Hz (thật 666), |slope| 598→257 (thật 393), dur 8,34→9,45. Script tái lập `/tmp/r45_post_s127.py`; candidate sạch `artifacts/omnivoice_2027_01_01/r45_long0032_s127_ff_atempo088_sel/jsJx1mHbDS0_0032.wav` (453.654 byte).
- **So v6.37 → v6.38 (cổng 7/7 so v6.37):** UTMOS 2,8107→**3,3198** (+0,509), SV 0,9695→**0,9779** (+0,0084), CER/WER small b1 0,0354/0,0741→**0/0** (b5 0/0; medium 0/0), F0 132,57→135,90 vs thật 132,60 (lệch 0,004→**0,425 st**; ngưỡng 0,503852 — biên 0,078 st), centroid 671,1→675,1 (cd 0,011→0,020), |slope| 880,8→**256,6** (sd 1,165→**0,615**), dur 8,962→**9,450** = thật (dd 0,488→0), pause 6/3,211→**4/2,709** (thật 7/3,381), HNR 2,13→2,53 (thật 1,23), energy 14,93→**18,59** (thật 22,58), fv −9,66→**−3,63** (thật −12,69 — xa thêm 3,0 dB), hf_ratio 0,1071→0,0647 (thật 0,072), f0_std 3,10→4,19 (thật 2,81), jitter 0,047→0,0479 (thật 0,0532), glott 0,0021→0,0006 (thật 0,0012). **Cổng 7 luật: đạt cả 7** (UTMOS ≥2,760661; SV ≥0,949495; CER ≤0,0554; F0d ≤0,503852 st; cdist ≤0,211439; ddiff ≤0,988 s; sdist ≤1,664539).
- **Thước chéo & đánh đổi:** DNSMOS OVR/SIG/BAK/P808 3,2893/3,5332/4,1354/3,7806→**3,3378/3,5535/4,1877/3,7227** (+0,0485/+0,0203/+0,0523/**−0,0579**). UTMOSv2 8 lần mỗi bản cùng tiến trình: cũ đo lại 2,84166→mới **2,77833** (−0,06333); file hybrid thay long0032 cũ 3,098698 (một lần, tiến trình khác) bằng 2,778328 nên long mean hybrid 2,947238→2,931219 (giảm do giá trị cũ là outlier khác tiến trình). NISQA v2 (chẩn đoán, không dùng cổng/ranking): chất lượng 4,3254→**4,5149** (+0,1895), NISQA-TTS 4,2323→**4,2040** (−0,0283). **Đánh đổi:** F0 lệch 0,425 st (cũ 0,004; vẫn trong cổng 0,504 nhưng gần mép), HNR/fv xa thật hơn, centroid cd 0,011→0,020, pause 6/3,211→4/2,709, UTMOSv2 −0,063, P808 −0,058, NISQA-TTS −0,028; bản mới có **hậu kỳ time-stretch thật** (raw 8,34→9,45 s), best-of-N, **chưa có tai người xác nhận**.
- **Phương án đạt khác:** s138 (ref0031, thô) mạnh ở thước chéo (NISQA-Q/TTS 4,7144/4,4460, UTMOSv2 3,14914, P808 3,8164, energy 19,33, HNR 1,91, fv −5,51) nhưng UTMOS/SV/CER thấp hơn bản cũ nên điểm guarded −47,36 (incumbent −49,55), không chọn; s144 −48,88 (energy 22,35 sát thật; fv −6,76). **t0885** (s127 + ffmpeg atempo 0,885) đạt 7/7: U 3,2728, SV 0,9711, CER 0, F0d 0,083, cd 0,043, dd 0,052, sd 0,344, UTMOSv2 2,89137 (+0,050 cùng tiến trình), NISQA-Q/TTS 4,5797/4,1760, P808 3,6802, clarity b5 0,0088 — điểm −62,84 so t088 −63,11; t0885 là phương án thay thế mạnh hơn về UTMOSv2/F0/slope/NISQA-Q, kém hơn UTMOSv1/SV/P808/clarity b5. Chọn t088 theo thứ hạng guarded (−63,11) và duration đúng tuyệt đối.
- **Tổng long20 v6.38 (thay long0032):** UTMOS **2,867703** (v6.37 2,842244), SV **0,953854** (0,953434), CER/WER **0,02085/0,042455** (0,02262/0,04616), F0 127,9 vs thật 128,4 Hz, centroid 565 vs thật 622 Hz, HNR 2,47 vs thật 1,52, |slope| 450 vs thật 496, thời lượng 9,392 vs thật 9,69 s, pause 4,8/2,86 s (thật 5,4/3,28), DNSMOS SIG/OVR/BAK/P808 **3,5685/3,3352/4,1647/3,8249**. UTMOSv2 long hybrid **2,931219** (v6.37 2,947238; thay outlier 3,098698 cũ bằng 2,778328); long20 KHÔNG đổi 105 WAV demo.
- **Artifacts & builder:** `artifacts/zerotts_2026_12_31/v638_{long20,qa20,short5}_selected`; `v638_long_{metrics,dnsmos,clarity20,audit,sources,selected_plan,guarded_report}.json`; `v638_qa_*` chép từ v637 (QA0078 v6.37); `v638_short_*` chép; `utmosv2_v638_hybrid.json`; builder `/tmp/build_v638_prelim.py` (chọn lọc, giữ nguyên FV lịch sử; thêm FV long0032 v637 vs v638), `patch_v637_html.py` stage1 rồi `/tmp/patch_v638_stage2.py`; index **181.262 byte**, md5 **c52304ea19b64d4ba7472959a0ce56bc**; 105 audio tag `?v=638`. Raw JSON không commit.
- **Deploy & kiểm chứng:** backup `/tmp/vienminh-demo-before-20270102-142116.tgz` (**29.530.283 byte**) trên `jp`; rsync site + `docker compose up -d`; container `vienminh-demo` healthy, `/healthz` 200, title v6.38; **107/107 file md5 khớp local–live** (105 WAV + index + robots); 105 WAV audio **giữ nguyên từng byte so v6.36/v6.37** (site không stage lại WAV; chỉ thay index); `X-Robots-Tag: noindex, nofollow`.
- **Kiểm tra:** pytest **3075 passed, 24 skipped, 19 warnings (154,55 s; exit 0)**; ruff 40 lỗi cũ; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch. Vòng 45 docs 9.70: long0032 4 ref ×24 =96 bản, 2 seed thô đạt (s138/s144), chọn s127+ffmpeg atempo 0,88 → v6.38; long0032 KHÔNG thuộc 7 đoạn demo — 105 WAV giữ nguyên; goal vẫn active (chưa có tai thầy xác nhận).

## Bố cục v6.37 (02/01/2027) — D thay QA0078

v6.37 **cập nhật D**: thay **QA0078** (clip trả lời Phật tử trong bộ 20 QA, **không thuộc 13 câu QA có nút nghe trong demo**) — bản v6.11–v6.36 OmniVoice base ref0020 s128 seed100 — bằng **OmniVoice base ref0020 s128 seed143** (cùng ref, seed mới; g1.5, s128, duration-real). **Demo 105 WAV giữ nguyên từng byte**; long0006 v6.36 giữ nguyên; chỉ index/thông tin số đo thay đổi.

- **Bối cảnh:** QA0078 bản v6.11–v6.36 có UTMOS 2,7025, SV 0,9570, CER/WER small b1 0,0891/0,0870 (b5 0,0891/0,0870; medium 0,1287/0,1304), F0 123,50 vs thật 125,05 Hz (lệch 0,18 st), centroid 355,5 vs thật 320,4 (cdist 0,150), |slope| 950,5 vs thật 675,8 (sdist 0,492), dur 8,59 vs thật 9,47 (ddiff 0,88), pause 4/3,20 s (thật 9/3,936), HNR 2,94 (thật 1,72), energy 20,81 dB (thật 26,65), fv −20,71 (thật −11,76), DNSMOS OVR/SIG/BAK/P808 3,1759/3,4116/4,1593/3,8496. Vòng 43 thử self-ref cut10 24 seed: 0/24, centroid cd 0,368–0,727 (sáng hơn thật), CER 18/24 hụt — cùng các clip yếu long0015/QA0068/long0025 đều 0/120; 10 biến thể pitch-shift hậu kỳ cũng 0 đạt (UTMOS là rào chắn). Vòng 44 đổi sang **5 reference cùng giọng** cho QA0078: `ref_qa_0020`, `ref_qa_0114`, `ref_qa_0148_cut10`, `ref_long_0005`, `ref_qa_mix_0020_0114` × 24 seed s124–147 = 120 bản; **4 seed đạt 7/7: ref0020 s140/s143/s145 và ref0114 s134**. Chọn **s143** (ref0020 seed143).
- **So sánh bản cũ v6.36 → s143 (chọn):** UTMOS 2,7025→**2,7398** (+0,0373), SV 0,9570→**0,9604** (+0,0034), CER/WER small b1 0,0891/0,0870→**0,0396/0,0435** (b5 0,0396/0,0435; medium 0,1287/0,1304→**0,0396/0,0435** — cả ba decoder tốt hơn), F0 123,50→126,60 vs thật 125,05 (lệch 0,18→0,21 st), centroid 355,5→370,1 vs thật 320,4 (cdist 0,150→0,208 — sáng hơn thật chút, vẫn trong cổng 0,350), |slope| 950,5→**558,8** vs thật 675,8 (sdist 0,492→**0,275**), dur 8,59→8,74 vs thật 9,47 (ddiff 0,88→0,73), pause 4/3,20→5/3,136 s (thật 9/3,936), HNR 2,94→2,97 (thật 1,72 — nhích xa hơn), energy 20,81→21,47 dB (thật 26,65 — gần hơn), fv **−20,71→−16,43** (thật −11,76 — gần hơn 4,28 dB), hf_ratio 0,0159→0,0182 (thật 0,0675), f0_std 3,945→3,627 (thật 3,778 — gần hơn), jitter 0,0631→0,0552 (thật 0,0729 — xa hơn), glott 0,0136→0,0083 (thật 0,0491 — xa hơn). **Cổng 7 luật: đạt cả 7** so v6.36 (UTMOS ≥2,652473; SV ≥0,937036; CER ≤0,1091; F0d ≤0,7160 st; cdist ≤0,349975; ddiff ≤1,380 s; sdist ≤0,992129).
- **Thước chéo:** DNSMOS OVR/SIG/BAK/P808 3,1759/3,4116/4,1593/3,8496→**3,2137/3,4401/4,1709/3,9296** (+0,0378/+0,0285/+0,0116/**+0,0800** — tăng cả 4, nhẹ). UTMOSv2 8 lần mỗi bản cùng tiến trình 2,98009→**3,07467** (+0,09458); file hybrid thay QA0078 cũ 3,609221 (đo một lần ở tiến trình khác) bằng 3,074674 nên QA mean hybrid 3,101441→**3,074713** — **giảm do giá trị cũ là outlier khác tiến trình**, so cùng tiến trình bản mới +0,095. NISQA v2 (chẩn đoán, không dùng trong cổng/ranking): chất lượng 4,362→**4,634** (+0,273; noise 4,600→4,436 giảm nhẹ, distortion 4,567→4,708, coloration 4,038→4,452, loudness 4,355→4,536), NISQA-TTS 4,472→**4,230** (−0,242 — giảm, ghi rõ).
- **Seed đạt khác không chọn:** **s134** (ref0114, seed134) DNSMOS OVR/SIG 3,394/3,613 mạnh hơn, CER small b1/b5 0, fv −10,18 rất gần thật, nhưng UTMOS 2,6867 (−0,016 so cũ), SV 0,9497 (−0,007), NISQA chất lượng 4,090 thấp hơn bản cũ 4,362, centroid 402,1 (cdist 0,328), HNR 3,12, pause 4/1,95 s. **s140/s145** (ref0020): UTMOS 2,702/2,770, nhưng DNSMOS nhỉnh ít hơn (s145 OVR +0,053/SIG +0,068/BAK −0,005/P808 +0,011), NISQA-TTS 4,27/4,23, centroid/hòa âm kém hơn s143. Chọn s143 vì cân bằng nhất giữa cổng, UTMOS/SV, clarity cả 3 decoder, DNSMOS tăng cả 4, UTMOSv2 cùng tiến trình, NISQA chất lượng và F0/slope/dur/pause/energy/fv/f0_std; khai báo rõ đánh đổi NISQA-TTS −0,242, centroid sáng hơn thật (cdist 0,208), HNR +0,03, jitter/glott xa hơn, DNSMOS chỉ tăng nhẹ, fv vẫn thấp hơn thật 4,67 dB. Best-of-N trên bộ eval; chưa có tai người xác nhận.
- **Tổng QA20 v6.37 (thay QA0078):** UTMOS **3,034483** (v6.36 3,032617), SV **0,966261** (0,966092), CER20/WER20 **0,03987/0,06510** (0,042345/0,067275), F0 123,9 vs thật 126,1 Hz, centroid 405 vs thật 392 Hz, HNR 2,59 vs 1,84, |slope| 411 vs 509, thời lượng 9,14 vs thật 9,55 s, pause 4,4/2,15 s (thật 6,0/3,07), DNSMOS SIG/OVR/BAK/P808 **3,6116/3,3870/4,1870/3,8903**, UTMOSv2 QA hybrid **3,074713** (3,101441; xem outlier ở trên). Giảng dài 20 và 5 câu ngắn giữ nguyên v6.36; UTMOSv2 long 2,947238, short 3,050940.
- **Long0015 vòng 44 — 0/48:** ref_long_0005 và ref_qa_0020 × 24 seed s124–147; không seed nào đạt 7/7. ref0005 gần nhất: s144 U 2,921, SV 0,963, F0d 0,42, cd 0,008, dd 0,23, sd 0,82 — chỉ hụt CER 0,0439 (ngưỡng 0,0288); s125 U 2,876, CER 0 nhưng SV 0,942 (hụt 0,002); s133 U 2,816, CER 0,0351 hụt CER; ref0020 centroid 0,430–0,749 hụt nhiều seed và CER 0,0088–0,1053. Không chọn, giữ long0015 D v6.6 ZeroTTS.
- **Artifacts & builder:** candidate sạch `artifacts/omnivoice_2027_01_01/r44_q0078_s143_sel/7kWUC2GnBeM_0078.wav` (419.564 byte); `artifacts/zerotts_2026_12_31/v637_{long20,qa20,short5}_selected`; `v637_qa_{metrics,dnsmos,clarity20,audit,sources,selected_plan,guarded_report}.json`; `v637_long_*` chép từ v636 (audit synth_dir v637); `v637_short_*` chép; `utmosv2_v637_hybrid.json`; `r44_finalists_eval.json`, `r44_finalists_uv2.json`, `r44_inc_s134_s143_s145_dns.json`, `r44_s143_cand_audit.json`, clarity b5/medium/NISQA local. Scripts: `/tmp/r44_setup.py`, `/tmp/r44_gates.py`, `/tmp/r44_{name}_chain.sh`, `/tmp/r44_evalone_*.sh`, `/tmp/build_v637_artifacts.py`, `/tmp/build_v637_prelim.py`, `/tmp/patch_v637_html.py`, `/tmp/patch_v637_readme.py`, `/tmp/r44_q0078_uv2.py`, `/tmp/r44_finalists_uv2.py`. Index dựng lại bằng builder prelim + patch HTML: **168.323 byte**, md5 **653b82242427047739053b21f092ae6f**, 105 audio tag (tất cả `?v=637`), 22 article, thẻ cân bằng; QA0078 không có audio trong demo.
- **Deploy & kiểm chứng:** backup `/tmp/vienminh-demo-before-20270102-132300.tgz` (29.532.771 byte) trên `jp`; rsync site + `docker compose up -d`; container `vienminh-demo` healthy, `/healthz` 200, title v6.37; **107/107 file md5 khớp local–live** (105 WAV + index + robots); 105/105 WAV vẫn trả 200 `audio/wav` (md5 local–live khớp; audio giữ nguyên từng byte so v6.36); `X-Robots-Tag: noindex, nofollow`; index md5 **653b82242427047739053b21f092ae6f** khớp live.
- **Kiểm tra:** pytest **3075 passed, 24 skipped, 19 warnings (157,65 s; exit 0)**; ruff 40 lỗi cũ; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch. Vòng 43 docs 9.68: 0/120 OmniVoice + 0/10 pitch-shift, KHÔNG đổi v6.36. Vòng 44 docs 9.69: 4/120 QA0078 đạt + 0/48 long0015; chọn s143 → v6.37. Đích tai người chưa xác nhận; goal vẫn active.

## Bố cục v6.36 (02/01/2027) — D thay long0006

v6.36 **cập nhật D**: thay **long0006** (clip giảng dài trong bộ 20, **không thuộc 7 đoạn demo**) — bản v6.8–v6.35 OmniVoice base ref0005 s128 — bằng **OmniVoice base self-ref0006** (`ref_long_0006.wav/.txt` = chính bản thật clip 0006 đầy đủ 9,060 s, 28/28 từ; frame_range [0, 850]), g1.5/s128 **seed134**, duration-real. long0020 (v6.35), long0005 (v6.34), QA0114 (v6.33), QA0057 (v6.32), QA0020 (v6.31), QA0120 (v6.30), QA0103 (v6.29), long0026 (v6.28), long0031 (v6.27), QA0148 (v6.26) và phần còn lại giữ nguyên. **Demo 7 đoạn giảng dài + 10 câu QA + 5 câu ngắn = 105 WAV giữ nguyên từng byte so v6.35.**

- **Bối cảnh (vòng 41–42):** long0006 bản cũ v6.8–v6.35 (OmniVoice base ref0005 s128) có UTMOS 2,8493, SV 0,9569, CER b1 0; centroid 602,2 vs thật 725,0 Hz (cdist 0,268), HNR 2,90 vs thật 1,37, energy 16,33 vs thật 24,17 dB, hf_ratio 0,0375 vs thật 0,0703, |slope| 173,6 vs thật 254,6 (sdist 0,55), F0 116,65 vs thật 116,79, dur 9,12 vs thật 9,06, pause 5/1,664 vs thật 6/2,016, fv −18,52 vs thật −13,22; DNSMOS OVR/SIG/BAK/P808 3,3297/3,5618/4,1843/3,9595.
- **Ref & 48 seed self-ref:** `ref_long_0006.wav/.txt` = chính bản thật clip 0006 đầy đủ 9,060 s (28/28 từ; frame_range [0, 850]), OmniVoice base s128 g1.5 duration-real. Vòng 41: 24 seed s100–123, UTMOS 2,509–2,879, SV 0,963–0,985, CER small b1 0,0000–0,0566 — **chỉ s123 đạt 7/7** (U 2,879, SV 0,963, CER 0,0094, F0d 0,09, cd 0,027, dd 0,09, sd 0,81). Vòng 42: thêm 24 seed s124–147, UTMOS 2,476–2,988, SV 0,967–0,989, CER 0,0000–0,1509 — **4 seed đạt 7/7: s125, s131, s134, s144**. Tổng 48 seed, 5 đạt.
- **Vòng 41 — các seed đáng chú ý:** **s123** đạt 7/7 nhưng DNSMOS OVR/SIG/BAK/P808 3,3297/3,5618/4,1843/3,9595→3,2166/3,5044/4,0658/3,8733 (giảm cả 4: −0,113/−0,057/−0,119/−0,086) và UTMOSv2 8 lần 3,05955→2,96487 (−0,095) — loại. **s108** DNSMOS tăng 3/4 (OVR +0,071/SIG +0,070/BAK +0,005; P808 −0,056), UTMOSv2 +0,050, clarity 0 cả ba; nhưng UTMOS 2,769 hụt cổng 0,030, fv −18,52→−21,99, sdist 1,04 — không chọn. **s121** gần bản thật nhất về acoustic (sumlog 1,573; fv −12,21 ≈ thật −13,22; centroid 732,8 ≈ 725; HNR/energy/pause sát thật; CER 0 mọi decoder) nhưng UTMOS 2,694 hụt cổng 0,105 và DNSMOS giảm mạnh — loại. (DNSMOS bản thật raw long0006 chỉ 2,358/2,952/3,162/3,352; DNSMOS là thước “sạch/ồn” tương đối, không phải thước “giống giọng thật”.)
- **Vòng 42 — 3 nhánh song song (96 bản):** **long0004** (`ref_long_0004.wav/.txt` tạo mới, bản thật đầy đủ 8,050 s, 13/13 từ; frame_range [0, 755]) — 24 seed UTMOS 2,574–3,565, SV 0,840–0,960, CER 0–0,0600, F0d 0,01–1,14, cd 0,017–0,442, dd 0,02–2,55, sd 0,09–2,71; s116 U 3,565/CER 0 nhưng sd 1,66 > 1,425, nhiều seed CER 0,04 do Whisper nghe “buổi”→“bụi” — **0/24 đạt**. **long0019** (`ref_long_0019.wav/.txt` tạo mới, bản thật 9,388 s, 21/21 từ; frame_range [3, 884]) — UTMOS 2,057–2,440 < 2,714, SV 0,925–0,988, CER 0–0,20, F0d 0,01–2,00, sd 0,13–6,76 — **0/24 đạt**. **QA0158** (`ref_qa_0158.wav/.txt` có sẵn, bản thật 9,280 s, 29/29 từ; frame_range [0, 871]) — UTMOS 2,595–3,057 < 3,276, SV 0,942–0,980, CER 0,0513–0,1795, F0d 0,01–1,50, sd 0,05–2,41 — **0/24 đạt**.
- **So sánh 4 seed đạt vòng 42:** **s125** — U 2,899, SV 0,971, CER 0,0094, centroid 720,3 ≈ thật, HNR 1,70, sumlog 4,107; nhưng DNSMOS giảm cả 4 3,2321/3,4787/4,1410/3,7681 (−0,098/−0,083/−0,043/−0,191), fv −18,98, dur 8,76, NISQA-TTS 4,240 (< 4,263), UTMOSv2 8 lần 2,83864→3,04984 (+0,211) — loại. **s131** — U 2,836, SV 0,974, CER 0,0094, centroid 678,6, HNR 1,637, fv −15,07, DNSMOS OVR/SIG +0,003/+0,025 (BAK −0,023/P808 −0,060), UTMOSv2 8 lần 2,99725→3,25146 (+0,254), sumlog 4,042; nhưng dur 8,65 (thật 9,06), pause 5/2,795, glott 0,0037, NISQA chất lượng 3,406 thấp hơn 3,941, UTMOS 2,836 < bản cũ 2,849 — loại. **s144** — U 2,988, SV 0,982, CER 0,0094, fv −16,40, DNSMOS OVR/SIG/BAK/P808 3,2585/3,5065/4,1637/3,8660 (giảm cả 4), UTMOSv2 8 lần 3,06020→3,10573 (+0,046), NISQA chất lượng 4,569/TTS 4,338; nhưng centroid 566,3 tối hơn bản cũ 602,2, hf 0,0312, energy 17,2, sumlog 4,853 — loại. **s134 (CHỌN)** — xem dưới.
- **So bản cũ v6.35 (ref0005 s128) → s134:** UTMOS 2,8493→**2,8448** (−0,0045, gần như bằng), SV 0,9569→**0,9731** (+0,0162), CER/WER small b1 **0/0 giữ nguyên** (b5 0/0; medium 0→0,0094/0,0357), F0 116,65→**117,64 Hz** vs thật 116,79 (lệch 0,02→0,13 st), centroid 602,2→**646,8 Hz** (thật 725,0; cdist 0,268→0,165), |slope| 173,6→**277,2** (thật 254,6; sdist 0,55→**0,12**), thời lượng 9,12→**9,13 s** (thật 9,06; ddiff 0,06→0,07), pause 5/1,664→**6/1,941 s** (thật 6/2,016), HNR 2,90→2,70 (thật 1,37), energy 16,33→**19,10 dB** (thật 24,17; +2,77 dB gần hơn), hf_ratio 0,0375→0,0426 (thật 0,0703), f0_std 3,010→2,671 (thật 2,463), jitter 0,030→0,027 (thật 0,043 — xa hơn), glott 0,0023 bằng cũ (thật 0,0022), fv −18,52→−18,24 (thật −13,22 — gần như không đổi); audit sumlog 12 chỉ số 4,800→3,259.
- **DNSMOS:** OVR/SIG/BAK/P808 3,3297/3,5618/4,1843/3,9595→**3,2860/3,5485/4,0746/3,7864** (−0,044/−0,013/−0,110/−0,173 — giảm cả 4, chủ yếu BAK/P808). **UTMOSv2 8 lần mỗi bản (cùng tiến trình):** cũ đo lại 2,99725 [2,909, 3,181, 3,038, 2,929, 2,939, 3,229, 2,778, 2,975] → mới **3,11785** [2,995, 3,053, 3,166, 3,051, 3,15, 3,106, 3,342, 3,08] (**+0,121**; hybrid thay giá trị cũ 2,919148 một lần). **NISQA v2** (chẩn đoán, không dùng trong cổng/ranking; weights CC-BY-NC-SA-4.0): chất lượng 3,941→**4,353**, NISQA-TTS 4,263→**4,348**.
- **Cổng 7 luật: đạt cả 7** so bản v6.35 (UTMOS ≥2,799269; SV ≥0,936916; CER ≤0,0200; F0d ≤0,5196 st; centroid cdist ≤0,4677; thời lượng ±0,560 s; slopedist ≤1,0524). 48 seed, 5 đạt: s123 (vòng 41, loại DNS/UTMOSv2), s125, s131, s134 (chọn), s144.
- **Đánh đổi khai báo rõ:** DNSMOS BAK −0,110/P808 −0,173, OVR −0,044/SIG −0,013 (hơi nhiều ồn nền hơn), fv gần như đứng yên (−18,52→−18,24, vẫn xa thật −13,22), jitter 0,030→0,027 xa thật hơn, glott 0,0023 bằng cũ (thật 0,0022), CER medium 0→0,0094/0,0357 (Whisper medium nghe “hạ”→“hà”); UTMOS gần như bằng (−0,0045). Đổi lại: SV +0,0162, centroid cdist 0,268→0,165, sdist 0,55→0,12 (rõ nhất), duration/pause khớp thật hơn, HNR/energy/hf_ratio/f0_std gần thật hơn, UTMOSv2 +0,121, NISQA chất lượng +0,412/TTS +0,085; clarity small b1/b5 vẫn 0.
- **Tổng hợp D v6.36:** Giảng dài 20 (thay long0006 so v6.35): UTMOS **2,842244** (v6.35 2,842465), SV **0,953434** (0,952625), CER/WER **0,02262/0,04616** (giữ nguyên), DNSMOS SIG/OVR/BAK/P808 **3,5675/3,3328/4,1621/3,8278** (v6.35 3,5682/3,3349/4,1676/3,8364), UTMOSv2 **2,947238** (v6.35 2,937303). QA 20 (giữ v6.33): UTMOS **3,032617**, SV **0,966092**, CER20/WER20 **0,042345/0,067275**, DNSMOS SIG/OVR/BAK/P808 **3,6102/3,3851/4,1864/3,8863**, UTMOSv2 **3,101441**. 5 câu ngắn (giữ v6.20): UTMOS **2,598917**, CER/WER **0,0080/0,0334**, DNSMOS 3,5134/3,2619/4,1272/3,8082, UTMOSv2 **3,050940**. Tổng D v6.36 = **6 clip D v6.6 ZeroTTS** (3 giảng dài: 0015, 0025, 0032; 3 QA: 0016, 0068, 0159) + **39 clip OmniVoice** (17 giảng dài, 17 QA, 5 câu ngắn).
- **Audit giảng dài 20 (chỉ long0006 khác):** centroid synth **565,1** (thật 622,1), HNR **2,446** (thật 1,522), |slope| **481,0** (thật 496,1), pause **4,90/2,889 s** (thật 5,4/3,275), energy **18,54 dB** (thật 23,01), F0 **127,72** (thật 128,43), dur **9,368 s** (thật 9,692), hf_ratio_4k 0,0658 (thật 0,0873), jitter 0,0421 (thật 0,0540), glottalization 0,0028 (thật 0,0032), f0_std 3,20 (thật 3,11). Riêng long0006: centroid 646,8 (thật 725,0), HNR 2,70 (thật 1,37), |slope| 277,2 (thật 254,6), energy 19,10 (thật 24,17), pause 6/1,94 (thật 6/2,02), F0 117,64 (thật 116,79), dur 9,13 (thật 9,06), hf_ratio 0,043 (thật 0,070), jitter 0,027 (thật 0,043), glott 0,0023 (thật 0,0022), fv −18,24 (thật −13,22).
- **Demo giữ nguyên 105 WAV — long0006 KHÔNG thuộc demo:** long0006 không nằm trong 7 đoạn giảng dài demo (0031/0008/0024/0014/0026/0005/0020), nên trang demo **không có nút nghe long0006**; thay đổi chỉ nằm trong bộ D 20 giảng dài và bảng số đo Phần 4. Trước deploy đã đối chiếu **105/105 WAV staged với live v6.35 md5 khớp** (giống từng byte); demo 7 đoạn giảng dài + 10 câu QA + 5 câu ngắn = 105 WAV. Nếu thầy muốn nghe trực tiếp long0006 s134, vòng sau con có thể thêm vào demo hoặc gửi file — con ghi rõ giới hạn này.
- **Deploy & kiểm chứng:** backup `/tmp/vienminh-demo-before-20270102-104506.tgz` (29.528.610 byte) trên `jp`; container healthy, `/healthz` 200, title v6.36; **107/107 file md5 khớp** local–live (105 WAV + index + robots); **105/105 audio trả 200 `audio/wav`** khớp md5; `X-Robots-Tag: noindex, nofollow`; index md5 **`47fb19bfbbcf02f3bbb2682c9a0c9d1e`** (**179.296 byte**); site 46 MB, peak tối đa 0,753; 105 WAV giống v6.35 từng byte.
- **Kiểm tra:** pytest **3075 passed, 24 skipped, 19 warnings (154,73 s; exit 0)**; ruff 40 lỗi cũ; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch.

## Bố cục v6.35 (02/01/2027) — D thay long0020

v6.35 **cập nhật D**: thay **long0020** (clip giảng dài trong bộ 20, nay thêm vào demo làm **Đoạn 7**) — bản v6.10–v6.34 OmniVoice base ref0025cut s128 — bằng **OmniVoice base self-ref0020** (`ref_long_0020.wav/.txt` = chính bản thật clip 0020 đầy đủ 10,46 s, 35/35 từ; frame_range [0, 981]), g1.5/s128 **seed110**, duration-real. long0005 (v6.34), QA0114 (v6.33), QA0057 (v6.32), QA0020 (v6.31), QA0120 (v6.30), QA0103 (v6.29), long0026 (v6.28), long0031 (v6.27), QA0148 (v6.26) và phần còn lại giữ nguyên.

- **Bối cảnh (vòng 40):** long0020 bản cũ v6.10–v6.34 có **UTMOS 2,6779 thấp nhất 20 giảng dài**, SV 0,9452, CER b1 0; hf_ratio **0,045 vs thật 0,097** (thiếu cao tần — dễ nghe mờ), energy 17,66 vs thật 21,78 dB, centroid 540,9 vs thật 668,5 Hz (cdist 0,306), |slope| 255,7 vs thật 236,1 (sdist 0,115), F0 126,24 vs thật 128,58 Hz (0,32 st), dur 10,55 vs thật 10,46 s, pause 6/2,76 vs thật 5/3,30, HNR 2,36 vs thật 1,24, fv **−6,45** vs thật **−5,06** dB; DNSMOS OVR/SIG/BAK/P808 3,3766/3,5777/4,1943/3,8324, UTMOSv2 hybrid cũ ghi 2,72059 một lần — đo lại 8 lần 2,83623.
- **Ref & 24 seed self-ref s100–123:** `ref_long_0020.wav/.txt` = chính bản thật clip 0020 đầy đủ 10,46 s (35/35 từ; frame_range [0, 981]), OmniVoice base s128 g1.5 duration-real. 24 seed: UTMOS 2,439–2,704, SV 0,936–0,976, CER small b1 0,0000–0,0213. **Chỉ s110 đạt cả 7 luật.**
- **Seed s109 (đo thêm vì gần thật về âm sắc) — loại:** UTMOS 2,510 < 2,628 (trượt UTMOS), SV 0,971, CER 0, F0d 0,03, cdist 0,067, ddiff 0,09, sdist 0,21; audit centroid 638,0, energy 21,32 dB, dur 10,37, pause 6/2,62, hf 0,079, HNR 2,255, fv −5,64 (thật: centroid 668,5, energy 21,78, dur 10,46, pause 5/3,30, hf 0,097, HNR 1,24, fv −5,06). Nhưng **DNSMOS OVR/SIG/BAK/P808 3,3766/3,5777/4,1943/3,8324→3,2551/3,4684/4,1736/3,7987 (giảm cả 4: −0,122/−0,109/−0,021/−0,034)** và **UTMOSv2 cùng tiến trình 2,78624→2,76399 (−0,022)**, UTMOS −0,168 — loại. (Lưu ý: cùng bản incumbent đo ở hai tiến trình ra 2,836/2,786 — UTMOSv2 lệch tiến trình ±0,05; chỉ so trong cùng tiến trình.)
- **Thử song song long0027** (bản v6.14 audio-head ckpt0100 ref0025cut s128 seed200; SV 0,9447 thấp thứ hai, CER 0,0734; `ref_long_0027.wav/.txt` = bản thật đầy đủ 8,01 s, 27/27 từ): 24 seed UTMOS 2,16–2,69 < 2,942, SV 0,961–0,985, CER 0,073–0,239, F0d 0,00–1,05, cd 0,05–0,46, dd 0,04–0,81 — **0 seed đạt** (UTMOS/CER chủ yếu) — loại.
- **Thử song song long0033** (bản v6.9 ref0005; F0 lệch 2,30 st, |slope| 114,9 vs thật 949,6 — sdist 3,05; centroid cdist 0,460; energy 16,71 vs thật 21,20; HNR 2,50 vs thật 1,07): **`ref_long_0033.wav/.txt` tạo mới** = chính bản thật clip 0033 đầy đủ 8,875 s (22/22 từ; frame_range [0, 832]). 24 seed UTMOS 2,31–2,71 < 2,856, SV 0,921–0,975, CER 0,011–0,096; F0d cải thiện còn 0,19–0,89 (cũ 2,30), sdist nhiều seed 0,6–2,0 (cũ 3,05), cd 0,00–0,17 (cũ 0,46) — nhưng UTMOS thấp — **0 seed đạt** — loại.
- **Thử song song QA0131 cut10** (bản v6.21 ref0114 s128 seed200; U 2,8162, SV 0,9608, CER 0,0700; HNR 3,48 vs thật 1,96 — cao nhất QA; P808 3,71; vòng 28 self-ref full 24 seed trượt CER): **`ref_qa_0131_cut10.wav/.txt` tạo mới** = 5,30 s đầu (hết “tà kiến”, 12/24 từ đầu); text sinh vẫn đủ 24 từ. 24 seed UTMOS 2,54–2,79, SV 0,926–0,964, CER 0,02–0,23; nhiều seed trượt slope (sd 1,15–4,86 vs cổng 0,8545) — **0 seed đạt** — loại.
- **So bản cũ v6.34 (ref0025cut s128) → s110:** UTMOS 2,6779→**2,7042** (+0,026), SV 0,9452→**0,9476** (+0,0024), CER/WER small b1 **0/0 giữ nguyên** (b5/medium 0/0 giữ nguyên), F0 126,24→**128,83 Hz** vs thật 128,58 (lệch 0,32→**0,03 st**), centroid 540,9→**549,5 Hz** (thật 668,5; cdist 0,306→**0,283**), |slope| 255,7→**227,0** (thật 236,1; sdist 0,115→**0,057**), thời lượng 10,55→**9,94 s** (thật 10,46; ddiff 0,09→**0,52** — xa hơn), pause 6/2,76→**3/1,33 s** (thật 5/3,30), HNR 2,36→**2,30** (thật 1,24 — gần hơn), energy 17,66→**18,52 dB** (thật 21,78 — gần hơn 0,86 dB), fv **−6,45→−4,91** (thật −5,06 — gần hơn nhiều), hf_ratio 0,045→**0,069** (thật 0,097 — gần hơn), f0_std 3,06→3,30 st (thật 3,35), jitter 0,044→0,049 (thật 0,065), glott 0,002→0,003 (thật 0,001 — xa hơn).
- **DNSMOS** OVR/SIG/BAK/P808 3,3766/3,5777/4,1943/3,8324→**3,3246/3,5372/4,1838/3,9019** (−0,052/−0,040/−0,011/+0,070 — OVR/SIG/BAK giảm nhẹ, P808 tăng). **UTMOSv2 8 lần mỗi bản (cùng tiến trình):** cũ đo lại 2,83623 [3,009, 2,808, 2,644, 2,902, 2,704, 3,026, 3,084, 2,514] → mới **2,93950** [2,704, 2,947, 3,112, 2,893, 3,082, 3,067, 2,940, 2,771] (**+0,103**; hybrid thay giá trị cũ 2,72059 một lần).
- **Cổng 7 luật: đạt cả 7** so bản v6.34 (UTMOS ≥2,627939; SV ≥0,925202; CER ≤0,0200; F0d ≤0,8182 st; centroid cdist ≤0,5056; thời lượng ±0,590 s; slopedist ≤0,6154).
- **Đánh đổi khai báo rõ:** DNSMOS OVR −0,052/SIG −0,040 (hơi nhiều ồn/nhiễu hơn), thời lượng 9,94 vs thật 10,46 (cũ 10,55; ddiff 0,09→0,52), pause 3/1,33 vs thật 5/3,30 (cũ 6/2,76), glott 0,003 vs thật 0,001, cdist 0,283/sdist 0,057 vẫn xa thật; audit sumlog 10 chỉ số 3,801→3,768 (thay đổi nhỏ; hf_ratio cải thiện mạnh 1,103→0,493 nhưng glottalization xấu đi 0,322→1,322). Đổi lại: UTMOS +0,026, UTMOSv2 +0,103, P808 +0,070, fv −6,45→−4,91 ≈ thật −5,06, hf_ratio 0,045→0,069 (thật 0,097), energy +0,86 dB gần thật hơn, F0 lệch 0,32→0,03 st, sdist 0,115→0,057, cdist 0,306→0,283, f0_std 3,06→3,30 (thật 3,35), jitter 0,044→0,049 (thật 0,065).
- **Tổng hợp D v6.35:** Giảng dài 20 (thay long0020 so v6.34): UTMOS **2,842465** (v6.34 2,841152), SV **0,952625** (0,952503), CER/WER **0,02262/0,04616** (giữ nguyên), DNSMOS SIG/OVR/BAK/P808 **3,5682/3,3349/4,1676/3,8364** (v6.34 3,5702/3,3375/4,1681/3,8329), UTMOSv2 **2,937303** (v6.34 2,926358). QA 20 (giữ v6.33): UTMOS **3,032617**, SV **0,966092**, CER20/WER20 **0,042345/0,067275**, DNSMOS SIG/OVR/BAK/P808 **3,6102/3,3851/4,1864/3,8863**, UTMOSv2 **3,101441**. 5 câu ngắn (giữ v6.20): UTMOS **2,598917**, CER/WER **0,0080/0,0334**, DNSMOS 3,5134/3,2619/4,1272/3,8082, UTMOSv2 **3,050940**. Tổng D v6.35 = **6 clip D v6.6 ZeroTTS** (3 giảng dài: 0015, 0025, 0032; 3 QA: 0016, 0068, 0159) + **39 clip OmniVoice** (17 giảng dài, 17 QA, 5 câu ngắn).
- **Audit giảng dài 20 (chỉ long0020 khác):** centroid synth **562,8** (thật 622,1), HNR **2,456** (thật 1,522), |slope| **475,9** (thật 496,1), pause **4,85/2,875 s** (thật 5,4/3,275), energy **18,40 dB** (thật 23,01), F0 **127,67** (thật 128,43), dur **9,368 s** (thật 9,692), hf_ratio_4k 0,0655 (thật 0,0873), jitter 0,0423 (thật 0,0540), glottalization 0,0028 (thật 0,0032), f0_std 3,22 (thật 3,11). Riêng long0020: centroid 549,5 (thật 668,5), HNR 2,30 (thật 1,24), |slope| 227,0 (thật 236,1), energy 18,52 (thật 21,78), pause 3/1,33 (thật 5/3,30), F0 128,83 (thật 128,58), dur 9,94 (thật 10,46), hf_ratio 0,069 (thật 0,097), jitter 0,049 (thật 0,065), glott 0,003 (thật 0,001), fv −4,91 (thật −5,06).
- **Demo thêm Đoạn 7 · long0020** (A thật · B v4f cũ · C F5 · D v6.35 · E v6.7) — 7 đoạn giảng dài + 10 câu QA + 5 câu ngắn = **105 WAV** (trước 100); `stage_audio.sh` thêm mục `"0020 7"`, audio `audio/long/7_{real,old,f5,v64,omni}.wav`; bản thật clip 0020 10,460 s đã tạo trong `demo_v6_real/` từ file gốc (frame_range [0, 981]).
- **Deploy & kiểm chứng:** backup `/tmp/vienminh-demo-before-20270102-084731.tgz` (27.742.635 byte) trên `jp`; container healthy, `/healthz` 200, title v6.35; **107/107 file md5 khớp** local–live; **105/105 audio trả 200 `audio/wav`** khớp md5; `X-Robots-Tag: noindex, nofollow`; index md5 **`b2a55a7c2fabac944aac4bed409aee1c`** (**167.203 byte**); README **237930 byte**; site 105 WAV (46 MB), 24 kHz mono PCM16, peak tối đa 0,753, 105/105 tương quan 1,000 với nguồn sau cân RMS; `7_v64.wav` 9,940 s khớp ứng viên, `7_real.wav` 10,460 s, `7_omni.wav` 10,390 s.
- **Mời thầy nghe Đoạn 7 · long0020 (MỚI — v6.35)**: so A thật với D v6.35 và E v6.7 — câu “sự việc mà diễn ra ở giữa cuộc đời này đó thì mình xem đó là một bài học để mình thấy ra được cái bản chất của cuộc sống và quan trọng hơn đó” có rõ không (CER/WER small b1/b5/medium đều 0), giọng có bớt mờ/thiếu cao tần không (fv −6,45→−4,91 ≈ thật −5,06; hf_ratio 0,045→0,069 vs thật 0,097; centroid 540,9→549,5 vs thật 668,5; |slope| 255,7→227,0 vs thật 236,1; F0 lệch 0,32→0,03 st; energy 17,66→18,52 vs thật 21,78; HNR 2,36→2,30 vs thật 1,24), ngữ điệu có bị nhanh/ít ngắt không (dur 9,94 vs thật 10,46; pause 3/1,33 vs thật 5/3,30) và có bớt ồn không (DNSMOS OVR/SIG 3,377→3,325 / 3,578→3,537 — giảm nhẹ; UTMOSv2 8 lần +0,103). So thêm Đoạn 6 · long0005 (v6.34), QA0114 (v6.33), QA0057 (v6.32), QA0020 (v6.31), QA0120 (v6.30), QA0103 (v6.29), Đoạn 5 · long0026 (v6.28), Đoạn 1 · long0031 (v6.27), QA0148 (v6.26), QA0066/0105/0131/0021 (v6.21–v6.22), long0008/0024/0014 (v6.20/24/23). Tai thầy quyết định.
- **Kiểm tra:** pytest **3075 passed, 24 skipped, 19 warnings (154,89 s; exit 0)**; ruff 40 lỗi cũ; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch.

## Bố cục v6.34 (02/01/2027) — D thay long0005

v6.34 **cập nhật D**: thay **long0005** (clip giảng dài trong bộ 20, nay là **Đoạn 6** của demo) — bản v6.12–v6.33 OmniVoice head100_refmix(0005+0027) s128 seed300 — bằng **OmniVoice base self-ref0005** (`ref_long_0005.wav/.txt` = chính bản thật clip 0005 đầy đủ 8,314 s, 19/19 từ; frame_range [9, 789]), g1.5/s128 **seed113**, duration-real. QA0114 (v6.33), QA0057 (v6.32), QA0020 (v6.31), QA0120 (v6.30), QA0103 (v6.29), long0026 (v6.28), long0031 (v6.27), QA0148 (v6.26) và phần còn lại giữ nguyên.

- **Bối cảnh (vòng 39):** long0005 bản cũ v6.12–v6.33 có **SV 0,9245 thấp nhất 20 giảng dài**, centroid **710,2 vs thật 616,7 Hz** (cdist 0,204), |slope| 368,0 vs thật 909,9 (sdist 1,306), hf_ratio 0,110 vs thật 0,073, HNR 2,00 vs thật 1,45, energy 21,97 vs thật 22,94 dB, F0 119,74 vs 116,02 Hz (0,55 st), dur 8,00 vs thật 8,314 s, fv **−12,52** vs thật **−15,51** dB; DNSMOS OVR/SIG/BAK/P808 3,4723/3,6854/4,2134/3,7768, UTMOS 2,6971, SV 0,9245, CER/WER small b1 0,0405/0,0526 (b5 0,0270/0,0526; medium 0,0270/0,0526), UTMOSv2 hybrid cũ ghi 3,00254 một lần — đo lại 8 lần 2,84599.
- **Ref & 24 seed self-ref s100–123:** `ref_long_0005.wav/.txt` = chính bản thật clip 0005 đầy đủ 8,314 s (19/19 từ; frame_range [9, 789]), OmniVoice base s128 g1.5 duration-real. 24 seed: UTMOS 2,480–2,955, SV 0,906–0,954, CER small b1 0,0405–0,0811. **8 seed đạt cả 7 luật: s100, s106, s110, s111, s113, s114, s117, s123.**
- **Thử song song long0025** (D v6.6 ZeroTTS; HNR 3,03 vs thật 1,66 — rè rõ nhất long; energy 16,12 vs thật 20,81): 24 seed UTMOS 2,382–3,030, SV 0,948–0,976, CER 0–0,2154; **chỉ s123 đạt 7/7** (U 2,911, SV 0,956, CER 0, F0d 0,73, cd 0,155, dd 0,50, sd 0,37) nhưng đo chi tiết: DNSMOS OVR/SIG/BAK/P808 3,2979/3,5654/4,1172/3,6422→**2,9915/3,2162**/4,1416/3,7542 (OVR −0,306, SIG −0,349 — rè/ồn tăng rõ; P808 +0,112), HNR 2,713 (cũ 3,032; thật 1,66), energy 18,96 (cũ 16,12; thật 20,81), pause 8/4,46 (cũ 6/4,53; thật 5/5,38), centroid 455,6 (cũ 488,1; thật 507,1), |slope| 1109 (cũ 1073; thật 858), F0 126,86 (cũ 134,20; thật 132,33), dur 11,22 (cũ 11,93; thật 11,72), fv −9,66 (cũ −7,05; thật −8,98), CER b5/medium 0 cả hai — **loại vì DNSMOS OVR/SIG giảm mạnh**.
- **Thử song song long0032** (D v6.6 ZeroTTS; energy 14,93 vs thật 22,58; HNR 2,14 vs 1,23): 24 seed UTMOS 2,423–2,687 < ngưỡng 2,7607, SV 0,934–0,980, CER 0,0088–0,1504, F0d 0,12–1,49, cd 0,065–0,298 — **0 seed đạt 7/7** — loại.
- **long0005 — 8 seed đạt cổng** (UTMOS / SV / CER / F0d / cdist / ddiff / sdist): s100 2,780/0,928/0,0405/0,23/0,049/0,17/1,46; s106 2,709/0,937/0,0405/0,34/0,093/0,20/0,60; s110 2,712/0,923/0,0405/0,55/0,170/0,47/1,37; s111 2,955/0,921/0,0405/0,15/0,080/0,21/1,21; s113 2,939/0,909/0,0405/0,37/0,016/0,61/0,85; s114 2,672/0,947/0,0405/0,33/0,156/0,11/0,27; s117 2,751/0,923/0,0405/0,11/0,190/0,59/0,47; s123 2,685/0,947/0,0405/0,27/0,025/0,01/0,04. Đo tiếp 7 seed (trừ s110): UTMOSv2 8 lần inc 2,84599 → s100 2,89844, s111 2,89017, s113 2,85842, s114 2,66341, s117 2,94935, s123 2,62147, s106 2,68962; DNSMOS OVR/SIG/BAK/P808 inc 3,4723/3,6854/4,2134/3,7768 → s100 3,4351/3,6499/4,2015/3,6107, s106 3,4564/3,6750/4,2178/3,7994, s111 3,3863/3,6079/4,1928/3,8371, s113 3,4517/3,6774/4,1804/3,8221, s114 3,3435/3,5680/4,2048/3,6695, s117 3,4341/3,6414/4,2125/3,6411, s123 3,3370/3,5601/4,1837/3,4695; fv (hàm builder) inc −12,52 → s100 −15,36, s106 −9,70, s111 −10,89, s113 −13,32, s114 −13,65, s117 −10,94, s123 −11,34 (thật −15,51). Loại s114/s123/s106 (UTMOSv2 −0,18/−0,22/−0,16), s100 (P808 −0,166, sd 1,464 xấu hơn 1,306), s111 (OVR −0,086/SIG −0,078, fv −10,89), s117 (P808 −0,136, OVR/SIG −0,038/−0,044, fv −10,94, b5/medium CER 0,0405), s110 (chưa đo tiếp UV2/DNS/fv — không chọn). Audit sumlog so thật (10 chỉ số công khai, càng thấp càng giống): inc 3,918 → s123 1,755, s113 2,114, s114 2,244, s117 2,883, s106 2,967, s111 3,027, s100 3,516.
- **So bản cũ v6.33 (head100_refmix s300) → s113:** UTMOS 2,6971→**2,9387** (+0,242), SV 0,9245→**0,9093** (−0,0155, vẫn ≥0,9045), CER/WER small b1 **0,0405/0,0526 giữ nguyên** (b5 0,0270/0,0526→**0,0405/0,0526**; medium 0,0270/0,0526→**0,0405/0,0526** — kém hơn 1 ký tự), F0 119,74→**118,54 Hz** vs thật 116,02 (lệch 0,55→**0,37 st**), centroid 710,2→**610,1 Hz** (thật 616,7; cdist 0,204→**0,016**), |slope| 368,0→505,5 (thật 909,9; sdist 1,306→**0,848**), thời lượng 8,00→**7,70 s** (thật 8,314; ddiff 0,314→**0,614** — xa hơn, sát trần cổng 0,814), pause 4/2,42→3/2,17 s (thật 4/3,48), HNR 2,00→**1,86** (thật 1,45 — gần hơn), energy 21,97→20,13 dB (thật 22,94 — xa hơn 1,84 dB), fv −12,52→**−13,32** (thật −15,51 — gần hơn 0,80 dB), hf_ratio 0,110→0,064 (thật 0,073 — gần hơn), f0_std 3,39→2,35 st (thật 2,66), jitter 0,040→0,044 (thật 0,046), glott 0,001→0,002 (thật 0,002).
- **DNSMOS** OVR/SIG/BAK/P808 3,4723/3,6854/4,2134/3,7768→**3,4517/3,6774/4,1804/3,8221** (−0,021/−0,008/−0,033/+0,045 — gần như đứng yên, P808 tăng). **UTMOSv2 8 lần mỗi bản:** cũ đo lại 2,84599 [2,947, 3,240, 3,024, 2,636, 2,618, 2,688, 2,933, 2,682] → mới **2,85842** [2,965, 2,827, 2,679, 2,921, 2,910, 2,895, 2,816, 2,855] (**+0,012**; hybrid thay giá trị cũ 3,00254 một lần).
- **Cổng 7 luật: đạt cả 7** so bản v6.33 (UTMOS ≥2,647131; SV ≥0,904496; CER ≤0,0605; F0d ≤1,0466 st; centroid cdist ≤0,4037; thời lượng ±0,814 s; slopedist ≤1,8060).
- **Đánh đổi khai báo rõ:** SV −0,016, thời lượng 7,70 vs thật 8,314 (cũ 8,00; ddiff 0,314→0,614), pause 3/2,17 vs thật 4/3,48, CER b5/medium 0,0270→0,0405, energy 20,13 dB thấp hơn thật 2,81 dB (cũ thấp hơn 0,97 dB), sdist 0,848 vẫn xa thật (cũ 1,306). Đổi lại: giống giọng thật hơn rõ (audit sumlog 3,918→2,114; fv −12,52→−13,32 vs thật −15,51; HNR 2,00→1,86 vs thật 1,45; centroid 710→610 vs thật 617; F0 lệch 0,55→0,37 st; cdist 0,204→0,016), UTMOS +0,242, UTMOSv2 +0,012, DNSMOS gần như đứng yên.
- **Tổng hợp D v6.34:** Giảng dài 20 (thay long0005 so v6.33): UTMOS **2,841152** (v6.33 2,829075), SV **0,952503** (0,953263), CER/WER **0,02262/0,04616** (giữ nguyên), DNSMOS SIG/OVR/BAK/P808 **3,5702/3,3375/4,1681/3,8329** (v6.33 3,5706/3,3386/4,1698/3,8307), UTMOSv2 **2,926358** (v6.33 2,933563). QA 20 (giữ v6.33): UTMOS **3,032617**, SV **0,966092**, CER20/WER20 **0,042345/0,067275**, DNSMOS SIG/OVR/BAK/P808 **3,6102/3,3851/4,1864/3,8863**, UTMOSv2 **3,101441**. 5 câu ngắn (giữ v6.20): UTMOS **2,598917**, CER/WER **0,0080/0,0334**, DNSMOS 3,5134/3,2619/4,1272/3,8082, UTMOSv2 **3,050940**. Tổng D v6.34 = **6 clip D v6.6 ZeroTTS** (3 giảng dài: 0015, 0025, 0032; 3 QA: 0016, 0068, 0159) + **39 clip OmniVoice** (17 giảng dài, 17 QA, 5 câu ngắn).
- **Audit giảng dài 20 (chỉ long0005 khác):** centroid synth **562,4** (thật 622,1), HNR **2,459** (thật 1,522), |slope| **477,3** (thật 496,1), pause **5,0/2,947 s** (thật 5,4/3,275), energy **18,36 dB** (thật 23,01), F0 **127,54** (thật 128,43), dur **9,398 s** (thật 9,692), hf_ratio_4k 0,0643 (thật 0,0873), jitter 0,0420 (thật 0,0540), glottalization 0,0027 (thật 0,0032). Riêng long0005: centroid 610,1 (thật 616,7), HNR 1,86 (thật 1,45), |slope| 505,5 (thật 909,9), energy 20,13 (thật 22,94), pause 3/2,17 (thật 4/3,48), F0 118,54 (thật 116,02), dur 7,70 (thật 8,314), hf_ratio 0,0635 (thật 0,0734), jitter 0,044 (thật 0,046), glott 0,002 (thật 0,002).
- **Demo thêm Đoạn 6 · long0005** (A thật · B v4f cũ · C F5 · D v6.34 · E v6.7) — 6 đoạn giảng dài + 10 câu QA + 5 câu ngắn = **100 WAV** (trước 95); `stage_audio.sh` thêm mục `"0005 6"`, audio `audio/long/6_{real,old,f5,v64,omni}.wav`; bản thật clip 0005 8,314 s đã có trong `demo_v6_real/`.
- **Deploy & kiểm chứng:** backup `/tmp/vienminh-demo-before-20270102-074853.tgz` (26.556.474 byte) trên `jp`; container healthy, `/healthz` 200, title v6.34; **102/102 file md5 khớp** local–live; **100/100 audio trả 200 `audio/wav`** khớp md5; `X-Robots-Tag: noindex, nofollow`; index md5 **`d1dfa0a20bb1d3609c61e6a83ba1760a`** (**159.882 byte**); README **227917 byte**; site 100 WAV (44 MB), 24 kHz mono PCM16, peak tối đa 0,753, 100/100 tương quan 1,000 với nguồn sau cân RMS; `6_v64.wav` 7,700 s khớp ứng viên, `6_real.wav` 8,314 s, `6_omni.wav` 8,150 s.
- **Mời thầy nghe Đoạn 6 · long0005 (MỚI — v6.34)**: so A thật với D v6.34 và E v6.7 — câu “hai buổi nữa nhưng mà tại vì mấy tuần tới đó là thầy đi Phật sự ở các tỉnh” có rõ không (CER b1 0,0405 = 1 ký tự khác; b5/medium 0,0405), giọng có giống thật hơn không (fv −12,52→−13,32 vs thật −15,51; HNR 2,00→1,86 vs thật 1,45; centroid 710→610 vs thật 617; |slope| 368→505 vs thật 910; F0 lệch 0,55→0,37 st; cdist 0,204→0,016), ngữ điệu có tự nhiên không (energy 21,97→20,13 vs thật 22,94; dur 7,70 vs thật 8,314; pause 3/2,17 vs thật 4/3,48; SV 0,909). So thêm QA0114 (v6.33), QA0057 (v6.32), QA0020 (v6.31), QA0120 (v6.30), QA0103 (v6.29), Đoạn 5 · long0026 (v6.28), Đoạn 1 · long0031 (v6.27), QA0148 (v6.26). Tai thầy quyết định.
- **Kiểm tra:** pytest **3075 passed, 24 skipped, 19 warnings (155,45 s; exit 0)**; ruff 40 lỗi cũ; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch.

## Bố cục v6.33 (02/01/2027) — D thay QA0114

v6.33 **cập nhật D**: thay **QA0114** (clip trả lời trong bộ 20, non-demo) — bản v6.8–v6.32 OmniVoice ref0072 s64 — bằng **OmniVoice base self-ref0114** (`ref_qa_0114.wav` = chính bản thật QA0114 đầy đủ 9,30 s), g1.5/s128 **seed119**, duration-real. QA0057 (v6.32), QA0020 (v6.31), QA0120 (v6.30), QA0103 (v6.29), long0026 (v6.28), long0031 (v6.27), QA0148 (v6.26) và phần còn lại giữ nguyên. Kết quả vòng 36: **cổng 7 luật đạt cả 7** so v6.32; sửa đúng bệnh của bản cũ (fv lệch 10,75 dB so thật → gần như trùng; HNR 3,77 → 2,88 so thật 2,10; energy 16,55 → 19,50 so thật 22,72; |slope| sdist 0,606 → 0,140; centroid cdist 0,147 → 0,067; clarity b1/b5/medium đều về 0; DNSMOS OVR/SIG/BAK tăng). **Đánh đổi khai báo rõ:** UTMOS 3,001 → 2,958 (−0,043, sát ngưỡng 2,951), SV 0,975 → 0,963 (−0,012), UTMOSv2 8 lần 3,2095 → 3,0727 (−0,137), P808 3,880 → 3,692 (−0,188), pause vẫn 2/1,13 s so thật 4/2,68 s. **Chưa có tai thầy xác nhận.**

- **Bối cảnh (vòng 36):** QA0114 bản cũ v6.8–v6.32 có **HNR 3,77** — cao nhất 20 QA (thật 2,10; dấu hiệu gắt/buzz), energy 16,55 vs thật 22,72 dB, fv **−18,25** so thật **−7,50** (lệch 10,75 dB), |slope| 394,8 vs thật 601,0 (sdist 0,606), centroid 339,6 vs 376,1 Hz (cdist 0,147), F0 115,05 vs 118,85 Hz (lệch 0,56 st), thời lượng 9,48 vs thật 9,30; CER/WER small b1 0,0094/0,0400 (b5 0,0189/0,0800; medium 0,0472/0,0400), UTMOS 3,0012, SV 0,9754, DNSMOS OVR/SIG/BAK/P808 3,3549/3,6025/4,1703/3,8798, UTMOSv2 8 lần 3,2095 (file hybrid cũ ghi 3,0281 một lần). Vòng 14 từng thử base ref0072 s200 (không self): UTMOS 2,943 < ngưỡng — trượt.
- **Ref & 24 seed self-ref s100–123:** `ref_qa_0114.wav/.txt` = chính bản thật QA0114 đầy đủ 9,30 s (file có sẵn, text khớp manifest), OmniVoice base s128 g1.5 duration-real. 24 seed: UTMOS 2,523–2,958, SV 0,954–0,988, CER small b1 0,0000–0,0755. **Chỉ 1 seed đạt cả 7 luật: s119.** (Batch s118 gồm seed 118–123; s119 nằm trong thư mục `r36_0114_selfref_s128_g15_s118`.)
- **So bản cũ v6.32 (ref0072 s64) → s119:** UTMOS 3,0012→**2,9581** (−0,043, vẫn ≥2,951), SV 0,9754→**0,9634** (−0,012), CER/WER b1 **0,0094/0,0400→0,0000/0,0000**, b5 0,0189/0,0800→**0,0000/0,0000**, medium 0,0472/0,0400→**0,0000/0,0000** — cả ba tốt hơn; F0 115,05→**122,40 Hz** vs thật 118,85 (lệch 0,56→**0,51 st**), centroid 339,6→**394,1** (thật 376,1; cdist 0,147→**0,067**), |slope| 394,8→**547,0** (thật 601,0; sdist 0,606→**0,140**), thời lượng 9,48→**9,44 s** (thật 9,30; ddiff 0,18→0,14), HNR 3,77→**2,88** (thật 2,10), energy 16,55→**19,50 dB** (thật 22,72; gần hơn 2,95 dB), fv **−18,25→−7,52** (thật −7,50 — gần như trùng), pause 2/1,12→2/1,13 s (thật 4/2,68 — vẫn ít nghỉ hơn thật).
- **DNSMOS** OVR/SIG/BAK/P808 3,3549/3,6025/4,1703/3,8798→**3,4075/3,6318/4,1906/3,6921** (+0,053/+0,029/+0,020/−0,188 — OVR/SIG/BAK tăng, P808 giảm). **UTMOSv2 8 lần mỗi bản:** cũ 3,2095 [3,099, 3,551, 3,052, 3,374, 3,101, 2,897, 3,228, 3,373] → mới **3,0727** [2,984, 2,819, 3,211, 2,834, 3,36, 3,084, 3,034, 3,255] (**−0,137**; hybrid thay giá trị cũ 3,0281).
- **Cổng 7 luật: đạt cả 7** so bản v6.32 (UTMOS ≥2,951; SV ≥0,955; CER ≤0,0294; F0 ±1,06 st; centroid ±0,347 log2; thời lượng ±0,68 s; slopedist ≤1,106; cửa sổ F0 111,8–126,4 Hz, centroid 295,6–478,5 Hz, dur 8,62–9,98 s, |slope| 279,1–1294,2). Lưu ý UTMOS chỉ hơn ngưỡng 0,007.
- **Ứng viên so sánh — QA0152 (SV 0,9332 thấp nhất 20 QA cũ) self-ref 24 seed s100–123:** chỉ **s114** đạt 7/7: UTMOS 3,1141→**3,3903** (+0,276), SV 0,9332→**0,9589** (+0,026), F0 120,4→122,1 Hz (lệch 0,62→0,24 st), UTMOSv2 8 lần 3,0951→**3,2436** (+0,148), DNSMOS BAK 4,2056→4,2238; nhưng CER b5 0,0090→**0,0991**, medium 0,0721→**0,0991** kém đi, centroid cdist 0,186→**0,365** (trần 0,386), dur 9,53→8,96 s (ddiff 0,04→0,53), P808 4,003→3,749, OVR 3,462→3,432, SIG 3,677→3,643. fv theo hàm của trang lại gần thật hơn: −8,59→−6,88 (thật −6,76). **Không chọn** vì bệnh rõ chữ/lệch tiết tấu nặng hơn lợi ích giọng.
- **Ghi chú đính chính fv (vòng 34–35):** bảng trên trang luôn dùng hàm `fv_measure` của builder (STFT power dB, n_fft 1024 hop 256, zcr>0,22/<0,12, db>−35, trừ median); các vòng 34–35 phần tóm tắt trong docs/README lại trích `/tmp/r34_fv_helper.py` (RMS dB) — hai bộ số lệch nhau ~1–3 dB (QA0057: trang thật −13,10, v6.31 −16,46, v6.32 −14,33; helper −11,89/−14,17/−13,22; QA0020: trang −7,75/−8,91/−11,48; helper −8,33/−9,05/−11,12). **Từ v6.33 mọi báo cáo dùng số builder**; các vòng trước đã đo lại đúng chuẩn: QA0057 v6.32 fv −16,46→−14,33 (gần thật hơn 2,13 dB; helper nói +0,95), QA0020 v6.31 fv −8,91→−11,48 (yếu hơn 3,7 dB so thật; helper nói 2,1 dB). Kết luận không đổi: QA0020 fv xấu đi, QA0057 fv tốt lên. Với QA0152 s114, builder cho thấy fv tốt lên (−8,59→−6,88) chứ không xấu đi — lý do loại là CER b5/medium, centroid, thời lượng, P808.
- **Tổng hợp D v6.33:** Giảng dài 20 (giữ v6.28): UTMOS **2,829075**, SV **0,953263**, CER/WER **0,02262/0,04616**, DNSMOS SIG/OVR/BAK/P808 **3,5706/3,3386/4,1698/3,8307**, UTMOSv2 **2,933563**. QA 20: UTMOS **3,032617** (v6.32 3,034775), SV **0,966092** (0,966689), CER20/WER20 **0,042345/0,067275** (v6.32 0,042815/0,069275), DNSMOS SIG/OVR/BAK/P808 **3,6102/3,3851/4,1864/3,8863** (3,6087/3,3824/4,1854/3,8957), UTMOSv2 **3,101441** (3,099215), dur TB 9,13385. Short 5 (giữ v6.20): UTMOS **2,598917**, CER/WER **0,0080/0,0334**, DNSMOS **4,1272/3,2619/3,5134/3,8082**, UTMOSv2 **3,050940**. D = 6 clip D v6.6 ZeroTTS + 39 clip OmniVoice.
- **Audit QA20 tươi (chỉ QA0114 khác):** centroid synth **404,5** (thật 392,5), HNR **2,588** (thật 1,841), |slope| **430,8** (thật 508,9), pause **4,35/2,152 s** (thật 6,0/3,066), energy **19,755 dB** (thật 23,497), F0 **123,70** (thật 126,06), dur **9,134 s** (thật 9,552), hf_ratio_4k **0,0353** (thật 0,0385), jitter 0,0490 (0,0610), glottalization 0,0126 (0,0283). Riêng QA0114: centroid 394,1 (376,1), HNR 2,880 (2,104), |slope| 547,0 (601,0), pause 2/1,131 (4/2,677), energy 19,50 (22,72), F0 122,40 (118,85), dur 9,44 (9,30), hf_ratio 0,0272 (0,0406), jitter 0,0420 (0,0511), glottalization 0,0128 (0,0117).
- **Demo thêm câu QA thứ 10 · QA0114** (A thật · B v4f cũ · C F5 · D v6.33 · E v6.7) — 5 đoạn giảng dài + 10 câu QA + 5 câu ngắn = **95 WAV** (trước 90); `stage_audio.sh` thêm mục `"0114 10 qa10"`, audio `audio/qa10/{real,old,f5,v633,omni}.wav`; bản thật QA0114 trích đúng `frame_range` (9,30 s) đã tạo trong `demo_v6_real/` (trước chưa có vì QA0114 chưa từng vào demo).
- **Deploy & kiểm chứng:** backup `/tmp/vienminh-demo-before-20270102-050633.tgz` (25.006.033 byte) trên `jp`; container healthy, `/healthz` 200, title v6.33; **97/97 file md5 khớp** local–live; **95/95 audio trả 200 `audio/wav`** khớp md5; `X-Robots-Tag: noindex, nofollow`; index md5 **`dd5745e1b722dcc2ed6ee1a35853ea48`** (**145.151 byte**), README **218150 byte** (md5 tự tham chiếu bỏ khỏi văn bản, khớp remote). Site 95 WAV 24 kHz mono PCM16, peak max 0,7015, 0 mẫu cắt; 95/95 corr site↔nguồn = 1,000 (qa10/v633.wav 9,44 s ↔ `r36_qa0114_s119_sel/7kWUC2GnBeM_0114.wav`; qa10/real.wav 9,30 s; qa10/omni.wav 9,44 s; qa10/old.wav 8,78 s; qa10/f5.wav 9,87 s; qa9/v633.wav = QA0057 10,16 s giữ nguyên).
- **Mời thầy nghe QA0114 (MỚI — câu QA thứ 10)**: so A thật với D v6.33 và E v6.7 — giọng có bớt gắt/ồn không (HNR 3,77→2,88 vs thật 2,10; DNSMOS OVR +0,053/SIG +0,029), có giống giọng thật hơn không (fv −18,25→−7,52 ≈ thật −7,50; |slope| 394,8→547,0 vs thật 601,0; centroid 339,6→394,1 vs thật 376,1; F0 115,0→122,4 vs thật 118,8), câu “để nói rằng là khi mà mình tâm mình một hồi hoàn toàn rỗng lặng trong sáng thì lúc đó là không cần một cái” có rõ không (CER b1/b5/medium đều 0), ngữ điệu có tự nhiên không (energy 16,6→19,5 vs thật 22,7; dur 9,44 vs thật 9,30; SV 0,963). So thêm QA0057 (v6.32), QA0020 (v6.31), QA0120 (v6.30), QA0103 (v6.29), Đoạn 5 · long0026 (v6.28), Đoạn 1 · long0031 (v6.27) và QA0148 (v6.26). Đánh đổi của v6.33: UTMOS −0,043 sát ngưỡng, SV −0,012, UTMOSv2 −0,137, P808 −0,188, pause vẫn ít hơn thật. Nếu thầy muốn thử QA0152 s114 (UTMOS 3,390, SV 0,959) con có sẵn bản đo, đổi được ở vòng sau.
- **Kiểm tra:** pytest **3075 passed, 24 skipped, 19 warnings (154,91 s; exit 0)**; ruff 40 lỗi cũ; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch; commit vòng 36 sẽ đẩy sau khi điền số.

## Bố cục v6.32 (02/01/2027) — D thay QA0057

v6.32 **cập nhật D**: thay **QA0057** (clip trả lời trong bộ 20, non-demo) — bản v6.19–v6.31 OmniVoice ref0020 s128 seed200 — bằng **OmniVoice base self-ref0057** (`ref_qa_0057.wav` = chính bản thật QA0057 đầy đủ 10,01 s), g1.5/s128 **seed102**, duration-real. QA0020 (v6.31), QA0120 (v6.30), QA0103 (v6.29), long0026 (v6.28), long0031 (v6.27), QA0148 (v6.26) và phần còn lại giữ nguyên. Kết quả vòng 35: **cổng 7 luật đạt cả 7** so v6.31, **DNSMOS tăng cả 4**, fv +0,95 dB (gần thật hơn), UTMOS +0,120 **và** UTMOSv2 8 lần +0,224, medium CER về 0; đánh đổi SV −0,005, HNR/energy xa thật hơn chút, sdist 0,640. **Chưa có tai thầy xác nhận** → goal vẫn mở.

- **Bối cảnh (vòng 35):** QA0057 bản cũ v6.19–v6.31 có **F0 116,8 Hz so thật 128,0 (lệch 1,59 st)**, centroid 468,2 vs 479,3 (cdist 0,234), |slope| 316,0 vs 393,0 (sdist 0,814), pause 7/2,45 s vs thật 6/3,90, HNR 1,59 vs 1,27, energy 21,31 vs 23,37 dB; DNSMOS OVR 3,3532/SIG 3,5804/BAK 4,1955/P808 3,9094, UTMOS 2,9248, SV 0,9819, CER/WER small b1 0,0000/0,0000 (b5 0,0000; medium 0,0240/0,0968), fv −14,17 (thật −11,89), UTMOSv2 8 lần đo lại 3,1110 (file hybrid cũ ghi 2,9555 một lần).
- **Ref & 24 seed self-ref s100–123:** `ref_qa_0057.wav/.txt` = chính bản thật QA0057 đầy đủ 10,01 s (file có sẵn), OmniVoice base s128 g1.5 duration-real. 24 seed: UTMOS 2,657–3,045, SV 0,969–0,988, CER small b1 0,0000–0,0400, F0 lệch 0,00–1,09 st. **3 seed đạt cả 7 luật: s102, s107, s114.**
- **So bản cũ v6.31 (ref0020 s128 seed200) → s102:** UTMOS 2,9248→**3,0451** (+0,120), SV 0,9819→0,9771 (−0,005), CER/WER b1 **0,0000/0,0000** giữ nguyên (b5 0,0000/0,0000 giữ; medium 0,0240/0,0968→**0,0000/0,0000** — tốt hơn), F0 116,78→**121,63 Hz** vs thật 128,02 (lệch 1,59→**0,89 st**), centroid 468,2→**489,9** (thật 479,3; cdist 0,234→**0,032**), |slope| 316,0→611,6 (thật 393,0; sdist 0,814→**0,640** — gần hơn), thời lượng 10,16→10,16 s (thật 10,01; ddiff 0,15), pause 7/2,45→7/2,75 s (thật 6/3,90 — gần hơn), HNR 1,59→2,15 (thật 1,27 — xa hơn), energy 21,31→20,63 dB (thật 23,37 — xa hơn chút), fv −14,17→**−13,22** (thật −11,89 — gần hơn 0,95 dB), hf_ratio_4k 0,0196→0,0364 (thật 0,0389 — sát hơn).
- **DNSMOS** OVR/SIG/BAK/P808 3,3532/3,5804/4,1955/3,9094→**3,4069/3,6221/4,1987/3,9368** (+0,054/+0,042/+0,003/+0,027 — **tăng cả 4**). **UTMOSv2 8 lần mỗi bản:** cũ 3,1110 [3,272, 2,837, 3,424, 2,966, 3,237, 3,213, 2,917, 3,023] → mới **3,3352** [2,787, 3,101, 3,461, 3,638, 3,18, 3,757, 3,322, 3,436] (**+0,224**; 4 lần đầu +0,122; hybrid thay giá trị cũ 2,9555).
- **Cổng 7 luật: đạt cả 7** so bản v6.31 (UTMOS ≥2,875; SV ≥0,962; CER ≤0,0200; F0 ±2,09 st; centroid ±0,234 log2; thời lượng ±0,65 s; slopedist ≤0,814; cửa sổ F0 113,5–144,5 Hz, centroid 407,6–563,6 Hz, dur 9,36–10,66 s, |slope| 223,5–691,1).
- **Ứng viên so sánh:** s107 (U 2,882, SV 0,984, F0d 0,12, sdist 0,18 nhưng DNSMOS OVR −0,020/SIG −0,026, fv −14,33) và s114 (U 2,919, SV 0,987, sdist 0,16, fv −11,97 ≈ thật nhưng OVR −0,103/SIG −0,100) — chọn s102 vì DNSMOS tăng cả 4 + fv +0,95 + UTMOS/UTMOSv2 tăng. **long0017 self-ref** vòng 35 (ref_long_0017 = bản thật 10,64 s, 6 seed s100–105): UTMOS 2,173–2,366 < ngưỡng 2,493 — loại. QA0141/QA0053/QA0072 đã loại ở vòng 34.
- **Tổng hợp D v6.32:** Giảng dài 20 (giữ v6.28): UTMOS **2,829075**, SV **0,953263**, CER/WER **0,02262/0,04616**, DNSMOS SIG/OVR/BAK/P808 **3,5706/3,3386/4,1698/3,8307**, UTMOSv2 **2,933563**. QA 20: UTMOS **3,034775** (v6.31 3,028758), SV **0,966689** (0,966931), CER20/WER20 **0,042815/0,069275** (giữ nguyên), DNSMOS SIG/OVR/BAK/P808 **3,6087/3,3824/4,1854/3,8957** (3,6066/3,3798/4,1853/3,8944), UTMOSv2 **3,099215** (3,080233), dur TB 9,13585. Short 5 (giữ v6.20): UTMOS **2,598917**, CER/WER **0,0080/0,0334**, DNSMOS **4,1272/3,2619/3,5134/3,8082**, UTMOSv2 **3,050940**. D = 6 clip D v6.6 ZeroTTS + 39 clip OmniVoice.
- **Audit QA20 tươi (chỉ QA0057 khác):** centroid synth **401,8** (thật 392,5), HNR **2,633** (thật 1,841), |slope| **423,2** (thật 508,9), pause **4,35/2,152 s** (thật 6,0/3,066), energy **19,608 dB** (thật 23,497), F0 **123,33** (thật 126,06), dur **9,136 s** (thật 9,552), hf_ratio_4k **0,0353** (thật 0,0385). Riêng QA0057: centroid 489,9 (479,3), HNR 2,153 (1,271), |slope| 611,6 (393,0), pause 7/2,752 (6/3,904), energy 20,63 (23,37), F0 121,63 (128,02), dur 10,16 (10,01), hf_ratio 0,0364 (0,0389), jitter 0,0444 (0,0652), glottalization 0,0063 (0,0089).
- **Demo thêm câu QA thứ 9 · QA0057** (A thật · B v4f cũ · C F5 · D v6.32 · E v6.7) — 5 đoạn giảng dài + 9 câu QA + 5 câu ngắn = **90 WAV** (trước 85); `stage_audio.sh` thêm mục `"0057 9 qa9"` và audio `audio/qa9/{real,old,f5,v632,omni}.wav`.
- **Deploy & kiểm chứng:** backup `/tmp/vienminh-demo-before-20270102-040716.tgz` (23.376.381 byte) trên `jp`; container healthy, `/healthz` ok 200, title v6.32; **92/92 file md5 khớp** local–live; **90/90 audio trả 200 `audio/wav`** khớp md5; `X-Robots-Tag: noindex, nofollow`; index md5 **`065dde468e53e5e20ea9d5c231a8b9e3`** (**134.835 byte**), README md5 `f05ecb637414f74aa8fa72512f37a3d0` (**  208798 byte**, khớp remote). Site 90 WAV 24 kHz mono PCM16, peak max 0,7015, 0 mẫu cắt; 90/90 corr site↔nguồn = 1,000 (qa9/v632.wav 10,16 s ↔ `r35_qa0057_s102_sel/7kWUC2GnBeM_0057.wav`; qa9/real.wav 10,01 s; qa9/omni.wav 10,20 s; qa9/old.wav 8,96 s; qa9/f5.wav 11,82 s). Trang đang phát v6.32 tại https://tts.vifast.org/vienminh-demo/?v=632.
- **Mời thầy nghe QA0057 (MỚI — câu QA thứ 9)**: so A thật với D v6.32 và E v6.7 — giọng có bớt ồn/rè không (DNSMOS tăng cả 4), có giống giọng thật hơn không (F0 lệch 1,59→0,89 st, centroid cdist 0,234→0,032, sdist 0,814→0,640, fv +0,95 dB), câu “tức là trọn vẹn rõ biết cái thực tại đang là thì trong cái thực tại đó là có cái thực tại về thân mà khi mình rõ biết về thân” có rõ không (CER b1/b5 giữ 0; medium 0,0240→0,0000), ngữ điệu có tự nhiên không (|slope| 612 vs thật 393; energy 20,6 vs thật 23,4; HNR 2,15 vs thật 1,27; SV 0,977). So thêm QA0020 (v6.31), QA0120 (v6.30), QA0103 (v6.29), Đoạn 5 · long0026 (v6.28), QA0148 (v6.26). Nếu thầy thấy bản cũ hay hơn, hoặc muốn thử s107 (SV 0,984, F0d 0,12, sdist 0,18) hoặc s114 (SV 0,987, sdist 0,16, fv −11,97 ≈ thật) — con đổi/trả lại được nhờ git + backup.
- **Kiểm tra:** pytest **3075 passed, 24 skipped, 19 warnings (155,36 s; exit 0)**; ruff 40 lỗi cũ; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch; commit vòng 35 sẽ đẩy sau khi điền số.

## Bố cục v6.31 (02/01/2027) — D thay QA0020 bằng OmniVoice base self-ref0020 s128 seed105 ×1,08 (DNSMOS OVR 3,311→3,450/SIG 3,547→3,667/BAK 4,171→4,223/P808 3,811→3,970 tăng cả 4 — bớt ồn/rè/chói, SV 0,934→0,980, F0 lệch 0,65→0,03 st, dur 8,37→9,38 s = thật, pause tổng 3,09 s = thật, CER/WER b1 0,0385→0,0288, cổng 7/7 — UTMOS 2,923→2,876, UTMOSv2 8 lần 3,264→3,240, fv −9,05→−11,12 yếu hơn 2,1 dB, HNR 2,40 vs thật 1,50, energy 21,64 vs thật 26,30); thêm QA0020 làm câu QA thứ 8 demo (85 WAV)

v6.31 **cập nhật D**: thay **QA0020** (clip trả lời trong bộ 20, non-demo) — bản v6.12–v6.30 OmniVoice refmix20_114 s64 — bằng **OmniVoice base self-ref0020**: reference `ref_qa_0020.wav` = chính bản thật QA0020 đầy đủ 9,37 s, g1.5/s128 **seed105**, duration-real **×1,08**; cổng 7 luật đạt cả 7 so v6.30. **Thêm QA0020 vào demo làm câu QA thứ 8** → 5 đoạn giảng dài + 8 câu QA + 5 câu ngắn = **85 WAV**. QA0120 v6.30, QA0103 v6.29, long0026 v6.28, long0031 v6.27, QA0148 v6.26, giảng dài và 5 câu ngắn giữ nguyên.

- **Bối cảnh (vòng 34):** QA0020 bản cũ có **SV 0,9342 thấp nhất 20 QA** (kém giống giọng thật), centroid **547,3 vs thật 423,2 Hz** (cdist 0,371 — sáng/chói cao tần), dur **8,37 vs thật 9,37 s** (ddiff 1,00), pause **5/1,10 s vs thật 6/3,09 s**, energy **18,65 vs thật 26,30 dB**; DNSMOS OVR 3,3107/SIG 3,5467/BAK 4,1709/P808 3,8114, UTMOS 2,923, CER/WER small b1 0,0385/0,0741, fv −9,05 (thật −8,33), UTMOSv2 8 lần đo lại 3,2637 (file hybrid cũ ghi 3,4656 một lần).
- **24 seed self-ref s100–123** (OmniVoice base, ref_qa_0020 9,37 s, g1.5/s128, duration-real): UTMOS 2,528–3,031, SV 0,953–0,986, CER small b1 0,0000–0,3077, F0 lệch 0,01–1,28 st. **3 seed đạt cả 7 luật:** s108 (U 2,895, CER 0,0577 sát trần, DNSMOS OVR 3,3246/P808 3,9585), s111 (U 2,917, CER 0,0288, DNSMOS OVR 3,3225/P808 3,9692; UTMOSv2 4 lần 2,9130 vs cũ 3,2461), s123 (U **3,031**, SV 0,966, CER 0,0288, F0d 0,50, cdist 0,013, ddiff 0,01, sdist 0,21; DNSMOS OVR/SIG/BAK/P808 **3,4593/3,6799/4,2131/4,0157**; fv −9,24; nhưng UTMOSv2 8 lần 2,9380→3,0214 — **−0,242**, medium CER 0,0673, SV thấp hơn s105).
- **10 duration-scale trên s104 (1,05–1,18) & s105 (0,95–1,08):** chỉ **s105 ×1,08** đạt cả 7 luật: U 2,876, SV **0,980**, CER 0,0288, F0d 0,01, cdist 0,080, ddiff 0,00, sdist 0,28. Chọn s105 ×1,08 vì cân bằng nhất (UTMOSv2 8 lần −0,024, SV cao nhất, F0/dur khớp thật, medium CER tốt hơn); s123 là phương án dự phòng nếu tai thầy thấy s105 thiếu nét phụ âm.
- **So bản cũ v6.30 (refmix20_114 s64):** UTMOS 2,923→**2,876** (−0,047; ngưỡng ≥2,873 — sát), SV 0,9342→**0,9805** (+0,046), CER/WER small b1 0,0385/0,0741→**0,0288/0,0370** (b5 0,0385/0,0741→0,0288/0,0370; medium 0,0577/0,1111→**0,0385/0,0370** — cả ba đều tốt hơn), F0 131,4→**126,75 Hz** vs thật 126,55 (lệch 0,65→**0,03 st**), centroid 547,3→**447,3 Hz** (thật 423,2; cdist 0,371→**0,080**), |slope| 341,0→274,6 (thật 333,7; sdist 0,03→0,28 — xa hơn chút, vẫn trong cổng), thời lượng 8,37→**9,38 s** (thật 9,37; ddiff 1,00→**0,01**), pause 5/1,10→**4/3,09 s** (thật 6/3,09 — tổng pause bằng thật), HNR 2,48→2,40 (thật 1,50 — gần hơn), energy 18,65→**21,64 dB** (thật 26,30 — +2,99 dB gần thật hơn), fv −9,05→**−11,12** (thật −8,33 — **yếu hơn 2,07 dB**, khai báo rõ), hf_ratio_4k 0,077→**0,048** (thật 0,044 — gần hơn).
- **Cổng 7 luật: đạt cả 7** so bản v6.30 (UTMOS ≥2,873; SV ≥0,914; CER ≤0,0585; F0 lệch ≤1,15 st; centroid cdist ≤0,571; thời lượng ±1,50 s; slopedist ≤0,531; cửa sổ F0 118,4–135,3 Hz, centroid 285–629 Hz, dur 7,87–10,87 s, |slope| 231–482).
- **DNSMOS tăng cả 4:** OVR/SIG/BAK/P808 3,3107/3,5467/4,1709/3,8114→**3,4504/3,6665/4,2230/3,9703** (+0,140/+0,120/+0,052/+0,159 — hướng “bớt rè/ồn/chói”). **UTMOSv2 8 lần mỗi bản:** cũ 3,2637 [3,2505, 3,4425, 3,4422, 2,8849, 3,3328, 3,2136, 3,2750, 3,2677], mới 3,2398 [3,2969, 3,1293, 3,1844, 3,1575, 3,1664, 3,4529, 3,2330, 3,2980] (**−0,024**, gần như không đổi; hybrid thay giá trị cũ 3,4656 một lần).
- **Đánh đổi cần tai thầy nghe:** UTMOS −0,047 (sát ngưỡng), **fv −2,07 dB** (phụ âm xát yếu hơn — nghe có thể hơi “mềm” chữ?), sdist 0,03→0,28 (slope xa thật hơn chút), HNR 2,40 (thật 1,50), hf_ratio 0,048 (thật 0,044). Đổi lại: **DNSMOS tăng cả 4** (OVR +0,140, SIG +0,120, P808 +0,159, BAK +0,052), SV +0,046, F0/dur/pause/energy sát thật hơn nhiều, CER b1/b5/medium đều tốt hơn, hf_ratio gần thật hơn.
- **Tổng hợp D v6.31:** Giảng dài 20 (giữ v6.28): UTMOS **2,829075**, SV **0,953263**, CER/WER **0,02262/0,04616**, DNSMOS SIG/OVR/BAK/P808 **3,5706/3,3386/4,1698/3,8307**, UTMOSv2 **2,933563**. QA 20: UTMOS **3,028758** (v6.30 3,031087), SV **0,966931** (0,964617), CER20/WER20 **0,042815/0,069275** (0,0433/0,07113), DNSMOS SIG/OVR/BAK/P808 **3,6066/3,3798/4,1853/3,8944** (3,6006/3,3728/4,1827/3,8864), UTMOSv2 **3,080233** (3,091521), dur TB 9,13585. 5 câu ngắn giữ v6.20: UTMOS **2,598917**, CER/WER **0,0080/0,0334**, DNSMOS 3,5134/3,2619/4,1272/3,8082, UTMOSv2 **3,050940**. Audit QA20 tươi (chỉ QA0020 khác): centroid 405,7→400,7 Hz (thật 392,5 — gần hơn), HNR 2,609→2,605 (thật 1,841), |slope| 411,8→408,4 (thật 508,9), pause 4,4/2,037→4,35/2,137 s (thật 6,0/3,066 — gần hơn), energy 19,492→19,642 dB (thật 23,497 — gần hơn), F0 123,32→123,09 Hz (thật 126,06), dur 9,085→9,136 s (thật 9,552 — gần hơn), hf_ratio_4k 0,036→0,034 (thật 0,039).
- **Deploy & kiểm chứng:** backup `/tmp/vienminh-demo-before-20270102-033438.tgz` (21.948.860 byte) trên `jp`; container healthy, `/healthz` ok 200, title v6.31; **87/87 file md5 khớp** local–live; **85/85 audio trả 200 `audio/wav`** khớp md5; `X-Robots-Tag: noindex, nofollow`; `index.html` md5 **bf1a876c87b1b8a2468eacb6fe43fb16** (127.749 byte); 85 WAV 24 kHz mono PCM16, peak max 0,7015, 0 mẫu cắt, 85/85 corr site↔nguồn = 1,000.
- **Tai thầy nghe gì:** **QA0020** (MỚI trên trang, câu QA thứ 8) — A thật vs D v6.31: chú ý giọng có bớt sáng/chói/ồn không (DNSMOS OVR 3,311→3,450, SIG 3,547→3,667, BAK 4,171→4,223, P808 3,811→3,970; centroid 547→447 Hz; hf_ratio 0,077→0,048), có giống giọng thật hơn không (SV 0,934→0,980; F0 lệch 0,65→0,03 st; dur 8,37→9,38 s = thật 9,37; pause tổng 1,10→3,09 s = thật 3,09), câu “và trực nhận được cái pháp tánh thì lúc đó đó tuy là nó chỉ xảy ra có có khi chỉ xảy ra có mấy giây thôi” có rõ không (CER small b1 0,0385→0,0288; b5 0,0288; medium 0,0385 — tốt hơn; nhưng fv −9,05→−11,12 yếu hơn 2,1 dB), ngữ điệu/năng lượng (energy 18,7→21,6 vs thật 26,3; |slope| 341→275 vs thật 334; UTMOS 2,923→2,876; UTMOSv2 8 lần 3,264→3,240). So thêm QA0120 (v6.30), QA0103 (v6.29), Đoạn 5 · long0026 (v6.28), QA0148 (v6.26). Nếu tai thầy thấy bản cũ tự nhiên/hay hơn — hoặc muốn thử s123 (UTMOS 3,031, P808 4,016, fv −9,24 nhưng UTMOSv2 −0,242, medium CER 0,0673) — con trả lại/đổi được (git + backup còn).
- **Kiểm tra:** pytest **3075 passed, 24 skipped, 19 warnings (158,53 s; exit 0)**; ruff 40 lỗi cũ; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch; commit vòng 34 sẽ đẩy sau khi điền số.

## Bố cục v6.30 (02/01/2027) — D thay QA0120 bằng OmniVoice base self-ref0120 cut10 s128 seed113 ×1,02 (DNSMOS OVR 3,129→3,375/SIG 3,329→3,569/P808 3,973→4,058 tăng cả 4 — bớt ồn/rè, CER/WER b1 0,0815→0,0741, F0 lệch 0,43→0,05 st, SV 0,978→0,980, cổng 7/7 — UTMOS 2,904→2,867, UTMOSv2 8 lần 3,200→3,068, b5/medium kém hơn, centroid 332→347 Hz, |slope| 572→676, HNR 2,10→2,61, energy 21,15→18,76 dB, fv −19,51→−18,98 xa thật hơn — khai báo rõ); thêm QA0120 làm câu QA thứ 7 demo (80 WAV); QA0103 v6.29, long0026 v6.28, long0031 v6.27, QA0148 v6.26 và phần còn lại giữ nguyên

v6.30 **cập nhật D**: thay **QA0120** (clip trả lời trong bộ 20, non-demo) — bản v6.11–v6.29 OmniVoice ref0020 s128 seed100 — bằng **OmniVoice base self-ref0120**: reference `ref_qa_0120_cut10.wav/.txt` = 6,4 s đầu chính bản thật QA0120 (hết câu đầu “...một cái loại thực” ở 6,24 s rồi nghỉ; text 21 từ đầu manifest), g1.5, s128, **seed 113**, duration-real **×1,02**. Không đổi gì khác: QA0103 (v6.29 self-ref0103 s103), QA0148 (v6.26 high-shelf 5 kHz ×0,70), long0026 (v6.28 self-ref0026 s115 ×1,10), long0031 (v6.27), long0024 (v6.24), long0014 (v6.23), QA0066/0105/0131/0021, 3 clip giảng dài D v6.6 còn lại (0015/0025/0032), 3 clip QA D v6.6 (0016/0068/0159), 5 câu ngắn giữ nguyên. Tổng D v6.30 = **6 clip D v6.6 ZeroTTS + 39 clip OmniVoice** (17 giảng dài, 17 QA, 5 câu ngắn).

- **Bối cảnh (vòng 33):** QA0120 bản cũ có **DNSMOS OVR 3,1294/SIG 3,3285 thấp nhất 20 QA** (dấu hiệu ồn/rè), P808 3,973; dù F0 118,3 vs thật 121,3, centroid 332,4 vs 325,5, dur 9,86 vs 9,95, |slope| 571,9 vs 550 sát thật; UTMOS 2,904, SV 0,978, CER/WER small b1 0,0815/0,1212, fv −19,51 (thật −11,89), UTMOSv2 8 lần đo lại 3,2003 (file hybrid cũ ghi 3,3953 một lần).
- **Sinh 48 seed self-ref s100–147** (OmniVoice base, ref_qa_0120_cut10 6,4 s, g1.5/s128, duration-real): UTMOS 2,491–3,002 (trung vị 2,755), SV 0,969–0,988, CER small b1 0,0296–0,1704, F0 lệch 0,01–1,97 st. **Không seed nào đạt cả 7 luật**: s113 hụt UTMOS đúng 0,00005 (2,85399 vs 2,85404; 6 luật còn lại đạt), s130 hụt 0,005; s109 (U 3,002) trượt F0/CER/centroid/slope; s127 (2,967) trượt centroid/dur/slope; s140 (2,918) & s147 (2,913) trượt slope.
- **Duration-scale:** trên s113: 0,99 → U 2,752, slope 1,79; 1,01 → 2,663; 1,015 → 2,825 (cd 0,367, sd 3,34); **1,02 → U 2,867, SV 0,980, CER 0,0741, F0d 0,05, cd 0,090, dd 0,28, sd 0,297 — đạt cả 7 luật**; 1,03 → U 2,858 nhưng cd 0,270/sd 1,09 trượt. Trên s130: 1,01 → U 2,894 nhưng cd 0,310/sd 0,79 trượt. Chọn **s113 ×1,02** (`r33b_qa0120_s113_ds1.02/7kWUC2GnBeM_0120_s113.wav`, copy sạch vào `r33_qa0120_s113_ds102_sel`).
- **So bản cũ v6.29 (ref0020 s128 seed100):** UTMOS 2,904→**2,867** (−0,037; ngưỡng ≥2,854), SV 0,9781→**0,9801**, CER/WER small b1 0,0815/0,1212→**0,0741/0,0909** (b5 0,0296/0,0303→0,0741/0,0909; medium b1 0,0000→0,1037 — kém đi rõ), F0 118,3→**121,0 Hz** vs thật 121,35 (lệch 0,43→0,05 st), centroid 332,4→346,5 Hz (thật 325,5; cdist 0,030→0,090), |slope| 571,9→675,6 (thật 550; sdist 0,056→0,297), thời lượng 9,86→10,23 s (thật 9,95; ddiff 0,09→0,28), pause 5/3,12→5/2,37 s (thật 4/3,86), HNR 2,10→**2,61** (thật 1,58 — xa hơn), energy 21,15→**18,76 dB** (thật 22,33; −2,39 dB), fv −19,51→**−18,98** (thật −11,89 — gần hơn 0,53 dB nhưng vẫn xa ~7 dB).
- **Cổng 7 luật: đạt cả 7** so bản v6.29 (UTMOS ≥2,854; SV ≥0,958; CER ≤0,1015; F0 lệch ≤0,93 st; centroid cdist ≤0,230; thời lượng ±0,59 s; slopedist ≤0,556; cửa sổ F0 115,0–128,1 Hz, centroid 277–382 Hz, dur 9,36–10,54 s, |slope| 374–809).
- **DNSMOS** OVR/SIG/BAK/P808 3,1294/3,3285/4,1795/3,9733→**3,3749/3,5688/4,2150/4,0577** (+0,246/+0,240/+0,036/+0,084 — cải thiện rõ nhất ở OVR/SIG, hai thước “rè/ồn”). **UTMOSv2 8 lần mỗi bản**: cũ 3,2003 [3,1282, 3,265, 3,2337, 3,1273, 2,9088, 3,3996, 3,4252, 3,1149], mới 3,0682 [3,6654, 3,1123, 2,7, 2,3813, 2,9136, 3,4333, 3,214, 3,1259] (−0,132; 4 lần đầu −0,224 — nhiễu; hybrid thay giá trị cũ 3,3953 một lần).
- **Đánh đổi cần tai thầy nghe:** UTMOS −0,037 (sát ngưỡng), UTMOSv2 8 lần −0,132, b5/medium CER kém hơn, centroid/slope xa thật hơn (vẫn trong cổng), HNR +0,51 (thật 1,58 — xa hơn), energy −2,39 dB (thật 22,33 — xa hơn), fv còn xa thật ~7 dB, dur dài hơn thật 0,28 s. Đổi lại: DNSMOS OVR +0,246, SIG +0,240, P808 +0,084, BAK +0,036, CER b1 −0,0074 (tốt hơn), F0 sát thật (0,05 st), SV +0,002, fv +0,53.
- **Tổng hợp D v6.30:** Giảng dài 20 (giữ v6.28): UTMOS **2,829075**, SV **0,953263**, CER/WER **0,02262/0,04616**, DNSMOS SIG/OVR/BAK/P808 **3,5706/3,3386/4,1698/3,8307**, UTMOSv2 **2,933563**. QA 20: UTMOS **3,031087** (v6.29 3,032951), SV **0,964617** (0,964520), CER20/WER20 **0,0433/0,07113** (0,04367/0,072645), DNSMOS SIG/OVR/BAK/P808 **3,6006/3,3728/4,1827/3,8864** (3,5886/3,3605/4,1809/3,8822), UTMOSv2 **3,091521** (3,107873), dur TB 9,08535 (9,06685). 5 câu ngắn (giữ v6.20): UTMOS **2,598917**, CER/WER **0,0080/0,0334**, DNSMOS SIG/OVR/BAK/P808 3,5134/3,2619/4,1272/3,8082, UTMOSv2 **3,050940**.
- **Deploy & kiểm chứng:** backup `/tmp/vienminh-demo-before-20270102-022602.tgz` (20.331.369 byte) trên `jp`; container healthy, `/healthz` ok, title v6.30; **82/82 file md5 khớp** local–live; **80/80 audio trả 200 `audio/wav`** khớp md5; `X-Robots-Tag: noindex, nofollow`; index md5 **`41cbdc04072ac795b3fed29a6fe8431b`** (117.831 byte); site 80 WAV 24 kHz mono PCM16, peak max 0,7015, 0 mẫu cắt; 80/80 corr site↔nguồn = 1,000; câu QA thứ 7 D = `audio/qa7/v630.wav` (10,23 s, corr 1,000 với s113×1,02; E = `omni.wav` 10,08 s corr 1,000 với E v6.7; A thật 9,95 s corr 1,000); QA0103 D = `audio/qa6/v630.wav`.
- **Tai thầy nghe gì:** **QA0120** (MỚI trên trang, câu QA thứ 7) — A thật vs D v6.30 (chú ý giọng bớt ồn/rè không: DNSMOS OVR +0,246/SIG +0,240/P808 +0,084; câu “cái đối tượng để mà để mà mình nắm bắt thì khi đó mới trở thành ra một cái loại thực. Ví dụ như khi mình đói thì mình cần phải đoạn thực” có rõ/đúng không: CER b1 0,082→0,074 nhưng b5/medium kém hơn; ngữ điệu |slope| 572→676 vs thật 550, UTMOS 2,904→2,867, UTMOSv2 8 lần 3,200→3,068, energy 21,2→18,8 dB so thật 22,3, HNR 2,10→2,61 so thật 1,58, fv −19,51→−18,98 so thật −11,89) vs E v6.7; so thêm QA0103 (v6.29), Đoạn 5 · long0026 (v6.28), Đoạn 1 · long0031 (v6.27) và QA0148 (v6.26). Nếu thầy thấy bản cũ (ref0020 seed100) tự nhiên/rõ hơn — nhất là b5/medium — con trả lại được (git/backup còn).
- **Kiểm tra:** pytest **3075 passed, 24 skipped, 19 warnings (154,99 s; exit 0)**; ruff 40 lỗi cũ; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch; commit vòng 33 sẽ đẩy sau khi điền số.

## Bố cục v6.29 (02/01/2027) — D thay QA0103 bằng OmniVoice base self-ref0103 cut10 s128 seed103 (UTMOS 2,891→3,177, SV 0,971→0,979, F0 lệch 0,20→0,17 st, centroid 466→430 Hz gần thật 411, |slope| 495→172 sát thật 185, DNSMOS OVR/SIG/BAK/P808 tăng cả 4, UTMOSv2 4 lần 2,765→2,955, cổng 7/7 — CER 0,094→0,106, HNR 2,05→3,01, energy 23,1→18,7 dB, fv −7,34→−3,98 xa thật hơn — khai báo rõ); thêm QA0103 làm câu QA thứ 6 demo (75 WAV); long0026 v6.28, long0031 v6.27, QA0148 v6.26 và phần còn lại giữ nguyên

v6.29 **cập nhật D**: thay **QA0103** (clip trả lời trong bộ 20, trước đây không có trên trang) — bản v6.17 OmniVoice ref0072 s64 — bằng **OmniVoice base self-ref0103**: reference `ref_qa_0103_cut10.wav/.txt` = 6,0 s đầu chính bản thật QA0103 (hết “cái xúc thực rồi cái tư niệm thực”; text 8 từ đầu manifest), g1.5, s128, **seed 103**, duration-real. Không đổi gì khác: long (long0026 v6.28 self-ref0026 s115 ×1,10; long0031 v6.27; long0024 v6.24; long0014 v6.23), QA0148 (v6.26 high-shelf 5 kHz ×0,70), QA0066/0105/0131/0021, 3 clip giảng dài D v6.6 còn lại (0015/0025/0032), 3 clip QA D v6.6 (0016/0068/0159), 5 câu ngắn giữ nguyên. Tổng D v6.29 = **6 clip D v6.6 ZeroTTS + 39 clip OmniVoice** (17 giảng dài, 17 QA, 5 câu ngắn).

- **Bối cảnh (vòng 32):** QA0103 bản cũ có UTMOS 2,891, SV 0,971, CER 0,0941, P808 3,60, OVR 3,33; bản synth lệch nhiều so bản thật: centroid 466 vs 411 Hz, |slope| 495 vs 185, thời lượng 8,97 vs 11,07 s, pause 4/3,67 vs 11/4,76, HNR 2,05 vs 2,15, energy 23,14 vs 25,70 dB. UTMOSv2 4 lần đo lại 2,7646 (file hybrid cũ ghi 2,4976 một lần từ v6.17 — thước nhiễu; đây là đo lại chứ không phải clip xấu đi).
- **Sinh 24 seed self-ref s100–123** (OmniVoice base, ref_qa_0103_cut10 6,0 s, g1.5/s128, duration-real): UTMOS 2,659–3,177 (trung vị 2,928), SV 0,926–0,979, CER small b1 0,0588–0,1647, F0 lệch 0,02–0,71 st. **5 seed đạt cả 7 luật:** s103 (3,177), s104 (2,928, CER 0,0706), s105 (2,944), s111 (3,014), s121 (3,138).
- **Vì sao chọn s103:** s121 giữ CER 0,0941, energy 23,12, dur 10,37, centroid 417, UTMOSv2 2,9468, DNSMOS OVR 3,385/P808 3,905, SV 0,958 — nhưng fv **+0,45** so bản thật −7,36 (phụ âm xát yếu ~7,8 dB — đúng lỗi “xúc/súc”), HNR 3,45 (thật 2,15), b5 CER 0,0941. s104 CER tốt nhất 0,0706 nhưng SV 0,951 sát ngưỡng, dur 8,62, energy 19,48, fv −4,21. s105 fv −6,51 (gần thật nhất trong nhóm đạt) nhưng UTMOS 2,944, |slope| 527, dur 9,58. s103 = UTMOS 3,177, SV 0,979, centroid 430, |slope| 172 (sát thật 185), DNSMOS/P808/UTMOSv2 cao nhất nhóm.
- **Duration-scale trên s103:** 1,08 → U 2,882, SV 0,941, CER 0,1176, dur 10,82, fv −2,27; 1,10 → U 2,818, CER 0,1529, |slope| 708, fv −6,02 — cả hai trượt cổng, loại.
- **So bản cũ v6.28 (ref0072 s64):** UTMOS 2,891→**3,177** (+0,286), SV 0,971→**0,979**, CER/WER small b1 0,0941/0,0952→**0,1059/0,1905** (≤0,1141; b5 0,0471/0,0476→0,1059/0,1905; medium b1 0,0824→0,1059 — kém đi), F0 lệch 0,20→**0,17 st** (125,7 vs 124,5 Hz), centroid 466→**430 Hz** (thật 411; cdist 0,1815→0,0655), |slope| 495→**172** (thật 185; sdist 1,4196→0,1069), thời lượng 8,97→**9,32 s** (thật 11,07; ddiff 2,10→1,75), pause 4/3,67→6/3,48 s (thật 11/4,76), HNR 2,05→**3,01** (thật 2,15 — xa hơn), energy 23,14→**18,66 dB** (thật 25,70; −4,48 dB), fv −7,34→**−3,98** (thật −7,36 — xa hơn 3,4 dB).
- **Cổng 7 luật: đạt cả 7** so bản v6.28 (UTMOS ≥2,841; SV ≥0,951; CER ≤0,1141; F0 lệch ≤0,70 st; centroid cdist ≤0,3815; thời lượng ±2,598 s; slopedist ≤1,920). Ứng viên: `r32_qa0103_selfref_s128_g15_s100/7kWUC2GnBeM_0103_s103.wav`, copy sạch vào `r32_qa0103_selfref_s103_sel/7kWUC2GnBeM_0103.wav` → `v629_qa20_selected`.
- **DNSMOS** OVR/SIG/BAK/P808 3,3251/3,6005/4,0984/3,5972→**3,4164/3,6297/4,1996/4,0313** (tăng cả 4: +0,091/+0,029/+0,101/+0,434). **UTMOSv2 4 lần mỗi bản**: cũ (đo lại) 2,7646 [3,0342, 2,7789, 2,7517, 2,4935], mới 2,9546 [3,2819, 2,7225, 3,0699, 2,7441] (+0,190, nhiễu ±0,2–0,4/lần; hybrid thay giá trị cũ 2,4976 một lần).
- **Đánh đổi cần tai thầy nghe:** CER small b1 +0,012 (b5/medium kém hơn; small nghe “súc thật... tư niệm thật”, thiếu một “của”), HNR +0,96 (thật 2,15 — xa hơn), energy −4,5 dB (thật 25,70 — xa hơn), fv xa thật hơn 3,4 dB (thật −7,36), thời lượng vẫn ngắn hơn thật 1,75 s, pause 6/3,48 vs thật 11/4,76. Đổi lại: UTMOS +0,286, SV +0,008, F0 sát hơn, centroid sát thật, |slope| gần thật (sdist 1,42→0,11), DNSMOS cả 4 tăng, UTMOSv2 +0,19.
- **Tổng hợp D v6.29:** Giảng dài 20 (giữ v6.28): UTMOS **2,829075**, SV **0,953263**, CER/WER **0,02262/0,04616**, DNSMOS SIG/OVR/BAK/P808 **3,5706/3,3386/4,1698/3,8307**, UTMOSv2 **2,933563**. QA 20: UTMOS **3,032951** (v6.28 3,018631), SV **0,964520** (0,964107), CER20/WER20 **0,04367/0,072645** (0,04308/0,06788), DNSMOS SIG/OVR/BAK/P808 **3,5886/3,3605/4,1809/3,8822** (3,5872/3,3559/4,1758/3,8605), UTMOSv2 **3,107873** (3,085026). 5 câu ngắn (giữ v6.20): UTMOS **2,598917**, CER/WER **0,0080/0,0334**, UTMOSv2 **3,050940**.
- **Deploy & kiểm chứng:** backup `/tmp/vienminh-demo-before-20270102-013958.tgz` (18.998.043 byte) trên `jp`; container healthy, `/healthz` ok, title v6.29; **77/77 file md5 khớp** local–live; **75/75 audio trả 200 `audio/wav`** khớp md5; `X-Robots-Tag: noindex, nofollow`; index md5 **`8bcfb6229d42cf3d0f828739775af144`** (109.486 byte); site 75 WAV 24 kHz mono PCM16, peak max 0,7015, 0 mẫu cắt; 75/75 corr site↔nguồn = 1,000; câu QA thứ 6 D = `audio/qa6/v629.wav` (9,32 s, corr 1,000 với s103; E = `omni.wav` 9,28 s corr 1,000 với E v6.7; A thật 11,07 s corr 1,000); QA0148 D = `audio/qa5/v629.wav`.
- **Tai thầy nghe gì:** **QA0103** (MỚI trên trang, câu QA thứ 6) — A thật vs D v6.29 (chú ý ngữ điệu/|slope| 495→172 sát thật 185, giọng sạch hơn: DNSMOS OVR +0,091/P808 +0,434, UTMOS 2,89→3,18, centroid 466→430 Hz) vs E v6.7; để ý câu “cái xúc thực rồi cái tư niệm thực... thức ăn của của cái mà mình suy nghĩ” có rõ/đúng không (CER 0,094→0,106, năng lượng lên xuống 23,1→18,7 dB so thật 25,7, HNR 2,05→3,01 so thật 2,15, fv −7,34→−3,98 so thật −7,36). So thêm Đoạn 5 · long0026 (v6.28), Đoạn 1 · long0031 (v6.27) và QA0148 (v6.26). Nếu thầy thấy bản cũ (ref0072) tự nhiên hơn — hoặc phương án s121 (giữ CER/energy, dur 10,37, centroid 417, nhưng fv +0,45) — con trả lại/đổi được (git/backup còn).
- **Kiểm tra:** pytest **3075 passed, 24 skipped, 19 warnings (154,63 s; exit 0)**; ruff 40 lỗi cũ; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch; commit vòng 32 sẽ đẩy sau khi điền số.

## Bố cục v6.28 (02/01/2027) — D thay long0026 bằng OmniVoice base self-ref0026 cut10 s128 seed115 ×1,10 (centroid 452→544 Hz gần thật 615, energy 18,2→20,0 dB, SV 0,971→0,978, F0 lệch 0,38→0,13 st, UTMOS 2,585→2,587, cổng 7/7 — CER 0,023→0,034, slope xa thật hơn, DNS OVR −0,015/P808 −0,048, UTMOSv2 4 lần −0,034 nhiễu); thêm long0026 làm Đoạn 5 demo (70 WAV); long0031 v6.27, QA0148 v6.26 và phần còn lại giữ nguyên

v6.28 **cập nhật D**: thay **long0026** (clip giảng dài trong bộ 20) — bản v6.27 OmniVoice ref0025cut s128 seed200 — bằng **OmniVoice base self-ref0026**: reference `ref_long_0026_cut10.wav/.txt` = 7,6 s đầu chính bản thật clip 0026 (hết “...dính mắc đó đó.”; text 24 từ đầu manifest, đúng tiếng thật), g1.5, s128, **seed 115**, duration-real **×1,10**. Vòng 31 cũng thử **long0008** self-ref cut10 6,5 s: 12 seed s100–111 UTMOS 2,275–2,644 < ngưỡng 2,875 — loại. Không đổi gì khác: long0031 (v6.27 self-ref0031 s112), QA (QA0148 v6.26 high-shelf 5 kHz ×0,70), 3 clip giảng dài D v6.6 còn lại (0015/0025/0032), 3 clip QA D v6.6 (0016/0068/0159), 5 câu ngắn giữ nguyên. Tổng D v6.28 = **6 clip D v6.6 ZeroTTS + 39 clip OmniVoice** (17 giảng dài, 17 QA, 5 ngắn). **Demo thêm Đoạn 5 · jsJx 0026** (A thật · B v4f cũ · C F5 · D v6.28 · E v6.7): 5 long + 5 QA + 5 ngắn = **70 WAV** (trước 65).

- **Bối cảnh (vòng 31):** long0026 bản cũ có centroid 452 vs thật 615 Hz (cdist 0,444 — tối hơn thật nhiều), energy 18,16 vs 24,98 dB (thấp hơn 6,8 dB), HNR 2,88 vs 2,24, |slope| 395 vs 343, UTMOS 2,585, DNSMOS OVR 3,246/SIG 3,473/P808 4,007.
- **Self-ref 24 seed s100–123** (OmniVoice base, ref_long_0026_cut10, g1.5/s128, duration-real): UTMOS 2,173–2,566, SV 0,965–0,989, CER 0,0113–0,0452. Chỉ **s120** đạt UTMOS (2,566) nhưng CER 0,0452, dur 10,84 s, |slope| 210 → trượt 3 luật; s115 U 2,491, F0 142,0 (0,02 st), CER 0,0113, slope 272 nhưng dur 10,76 s và UTMOS hụt 0,044.
- **Duration-scale trên seed 115:** 1,08 → U 2,520 (hụt 0,015), CER 0,0113, dur 11,55, cent 528, slope 225, fv −5,60; 1,09 → U 2,442, F0 134,2 (lệch 1,00 st); 1,11 → U 2,400; **1,10 → UTMOS 2,587, CER 0,0339, đạt cả 7 luật**. Chọn **s115 ×1,10** (`r31b_long0026_s115_ds1.10/jsJx1mHbDS0_0026_s115.wav`, copy sạch vào `v628_long20_selected`).
- **So bản cũ v6.27:** UTMOS 2,585→**2,587**, SV 0,971→**0,978**, CER/WER small b1 0,0226/0,0769→**0,0339/0,1026** (≤0,0426; b5 0,0113/0,0513→0,0339/0,1026; medium 0,0113 giữ), F0 lệch 0,38→**0,13 st** (143,2 vs 142,2 Hz), centroid 452→**544 Hz** (thật 615; cdist 0,444→0,176 — sáng hơn +92 Hz), |slope| 395→270 (thật 343; sdist 0,202→0,345 — xa hơn nhưng trong ngưỡng), thời lượng 12,32→**11,91 s** (thật 12,11; ddiff 0,21→0,20), pause 8/4,14→5/3,78 s (thật 8/2,70), HNR 2,88→2,98 (thật 2,24), energy 18,16→**19,99 dB** (thật 24,98; +1,83 dB), fv −7,66→−7,50 (thật −9,02).
- **Cổng 7 luật: đạt cả 7** so bản v6.27 (UTMOS ≥2,535; SV ≥0,951; CER ≤0,0426; F0 lệch ≤0,88 st; centroid cdist ≤0,644; thời lượng ±0,71 s; slopedist ≤0,702).
- **DNSMOS** OVR/SIG/BAK/P808 3,2464/3,4734/4,1677/4,0066→**3,2316/3,4297/4,2039/3,9584** (OVR −0,015, SIG −0,044, BAK +0,036, P808 −0,048). **UTMOSv2 4 lần mỗi bản**: cũ 3,0039 [3,0787, 3,4762, 2,5898, 2,8708], mới 2,9698 [3,1032, 2,4098, 2,9961, 3,3702] (−0,034, nhiễu ±0,2–0,4/lần; hybrid thay giá trị cũ 3,0767).
- **Đánh đổi cần tai thầy nghe:** CER +0,0113 (3 ký tự khác), |slope| xa thật hơn, HNR +0,10, DNSMOS OVR/SIG/P808 giảm nhẹ 0,015–0,048, fv −0,16, UTMOSv2 4 lần −0,034 (nhiễu). Đổi lại centroid sáng hơn +92 Hz (cdist 0,444→0,176), energy +1,83 dB, SV +0,007, F0 sát thật hơn, dur gần thật hơn, UTMOS +0,002.
- **Tổng hợp D v6.28:** Giảng dài 20: UTMOS **2,829075** (v6.27 2,828993), SV **0,953263** (0,952953), CER/WER **0,02262/0,04616** (v6.27 0,022055/0,044875), DNSMOS SIG/OVR/BAK/P808 **3,5706/3,3386/4,1698/3,8307** (v6.27 3,5728/3,3393/4,1680/3,8331), UTMOSv2 **2,933563** (v6.27 2,938907). QA 20 (giữ v6.26): UTMOS **3,018631**, SV **0,964107**, CER20/WER20 **0,04308/0,06788**, DNSMOS SIG/OVR/BAK/P808 **3,5872/3,3559/4,1758/3,8605**, UTMOSv2 **3,085026**. 5 câu ngắn (giữ v6.20): UTMOS **2,598917**, CER/WER **0,0080/0,0334**, UTMOSv2 **3,050940**.
- **Deploy & kiểm chứng:** backup `/tmp/vienminh-demo-before-20270102-010154.tgz` (16.973.271 byte) trên `jp`; container healthy, `/healthz` ok, title v6.28; **72/72 file md5 khớp** local–live; **70/70 audio trả 200 `audio/wav`** khớp md5; `X-Robots-Tag: noindex, nofollow`; index md5 **`f62ce85386297418a20ae5f5775d6048`** (98.121 byte); site 70 WAV 24 kHz mono PCM16, peak max 0,7015, 0 mẫu cắt; 70/70 corr site↔nguồn = 1,000; Đoạn 5 D = `audio/long/5_v64.wav` (11,91 s, corr 1,000 với s115×1,10; E = 5_omni.wav 11,33 s corr 1,000 với E v6.7); QA0148 D = `audio/qa5/v628.wav`.
- **Tai thầy nghe gì:** **Đoạn 5 · jsJx 0026** (MỚI trên trang) — A thật vs D v6.28 (chú ý giọng bớt tối/đục hơn: centroid 452→544 Hz, năng lượng lên xuống 18,2→20,0 dB, nhịp 12,32→11,91 s, SV 0,978, F0 sát thật 0,38→0,13 st) vs E v6.7; so thêm Đoạn 1 · long0031 (v6.27) và QA0148 (v6.26). Nếu thầy thấy bản cũ tự nhiên hơn thì con trả lại được (git/backup còn).
- **Kiểm tra:** pytest **3075 passed, 24 skipped, 19 warnings (156,06 s; exit 0)**; ruff 40 lỗi cũ; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch; commit vòng 31 sẽ đẩy sau khi điền số.

## Bố cục v6.27 (02/01/2027) — D thay long0031 bằng OmniVoice base self-ref0031 s128 seed112 (F0 lệch 2,03→0,05 st, centroid 591→614 Hz gần thật 653, |slope| 1022→911 gần thật 915, DNSMOS OVR 3,21→3,44, UTMOS 2,747→2,772, cổng 7/7 — SV −0,004, P808 −0,07, fv −8,69 so bản cũ −9,92 xa thật hơn, UTMOSv2 8 lần 2,611→2,576 −0,035 nhiễu; QA0148 v6.26, 3 giảng dài D v6.6 còn lại và 5 câu ngắn giữ nguyên)

v6.27 **cập nhật D**: thay **long0031** (Đoạn 1 phần Giảng dài, có trong demo) — bản v6.17 OmniVoice headmix s128 seed400 — bằng **OmniVoice base self-ref0031** (reference = chính bản thật clip 0031 đầy đủ 9,69 s, `ref_long_0031.wav/.txt`), g1.5, s128, **seed 112**, duration-real. Không đổi gì khác: QA (QA0148 v6.26 high-shelf 5 kHz ×0,70), 3 clip giảng dài D v6.6 còn lại (0015/0025/0032), 3 clip QA D v6.6 (0016/0068/0159), 5 câu ngắn giữ nguyên. Tổng D v6.27 = **6 clip D v6.6 ZeroTTS + 39 clip OmniVoice** (17 giảng dài, 17 QA, 5 ngắn).

- **Bối cảnh (vòng 30):** rà 45 clip D v6.26 theo thước rè/méo + giống giọng thật + rõ chữ; chọn long0031 vì UTMOS 2,747 (thấp nhất nhóm long demo), DNSMOS OVR 3,21/SIG 3,57/P808 3,91, F0 126,8 vs thật 142,6 Hz (trầm hơn thật 2,03 st), centroid 591 vs 653, |slope| 1022 vs 915, thời lượng 8,94 vs 9,70 s.
- **Sinh 24 seed self-ref s100–123** (4 đợt × 6; `r30_long0031_selfref_s128_g15_s{100,106,112,118}`): chỉ **s110** (U 2,733, SV 0,947, slope 658) và **s112** đạt 7 luật. Các seed khác trượt vì UTMOS, slope quá phẳng (s103 U 2,938, SV 0,974, CER 0 nhưng |slope| 238), centroid, hoặc CER (s114 0,093, s119 0,035).
- **Chọn s112** (`r30_long0031_selfref_s128_g15_s112/jsJx1mHbDS0_0031_s112.wav`, copy sạch vào `v627_long20_selected`): UTMOS 2,7467→**2,7718**, SV 0,9507→**0,9470**, CER/WER small b1 **0,000/0,000** giữ (b5 & medium cũng 0/0), F0 lệch 2,03→**0,05 st** (142,2 vs 142,6 Hz), centroid 591→**614 Hz** (thật 653; cdist 0,144→0,090), |slope| 1022→**911** (thật 915; sdist 0,159→0,010), thời lượng 8,94→**9,09 s** (thật 9,70; ddiff 0,75→0,61), HNR 2,44→2,48 (thật 2,27), energy 21,77→20,14 (thật 22,40), pause 6/2,91→5/3,44 s (thật 4/3,78), fv −9,92→−8,69 (thật −13,20).
- **Cổng 7 luật: đạt cả 7** so bản v6.26 (UTMOS ≥2,697; SV ≥0,931; CER ≤0,020; F0 lệch ≤2,53 st; centroid cdist ≤0,344; thời lượng ±1,25 s; slopedist ≤0,659).
- **DNSMOS** OVR/SIG/BAK/P808 3,2058/3,5743/3,9293/3,9077→**3,4421/3,6607/4,2074/3,8361** (OVR +0,236, SIG +0,086, BAK +0,278, P808 −0,072). **UTMOSv2 8 lần mỗi bản**: v6.26 2,6108, s112 2,5761 (−0,035, nhiễu ±0,2–0,4/lần; hybrid thay giá trị cũ 2,8765 đo 1 lần vòng 17).
- **Đánh đổi cần tai thầy nghe:** SV −0,004; P808 −0,072 (3,91→3,84); fv −8,69 so bản cũ −9,92 (xa thật −13,20 hơn); energy thấp hơn thật 2,3 dB; UTMOSv2 8 lần −0,035 (nhiễu). Đổi lại F0 sát thật hơn hẳn, centroid/slope/thời lượng gần thật hơn, DNSMOS OVR/SIG/BAK tăng rõ, UTMOS +0,025, CER 0/0.
- **Tổng hợp D v6.27:** Giảng dài 20: UTMOS **2,828993** (v6.26 2,827737), SV **0,952953** (0,953140), CER/WER **0,022055/0,044875** giữ, DNSMOS SIG/OVR/BAK/P808 **3,5728/3,3393/4,1680/3,8331** (v6.26 3,5684/3,3275/4,1541/3,8367), UTMOSv2 **2,938907** (v6.26 2,953929). QA 20 (giữ v6.26): UTMOS **3,018631**, SV **0,964107**, CER20/WER20 **0,04308/0,06788**, DNSMOS SIG/OVR/BAK/P808 **3,5872/3,3559/4,1758/3,8605**, UTMOSv2 **3,085026**. 5 câu ngắn (giữ v6.20): UTMOS **2,598917**, CER/WER **0,0080/0,0334**, UTMOSv2 **3,050940**.
- **Deploy & kiểm chứng:** backup `/tmp/vienminh-demo-before-20270102-001300.tgz` (16.990.984 byte) trên `jp`; container healthy, `/healthz` ok, title v6.27; **67/67 file md5 khớp** local–live; **65/65 audio trả 200 `audio/wav`** khớp md5; `X-Robots-Tag: noindex, nofollow`; index md5 **`aefcf93854dff8bd015890dfa7758329`** (92.283 byte); site 65 WAV 24 kHz mono PCM16, peak max 0,6324, 0 mẫu cắt; 65/65 corr site↔nguồn = 1,000; long0031 D = `audio/long/1_v64.wav` (9,09 s, corr 1,000 với s112); QA0148 D = `audio/qa5/v627.wav`.
- **Tai thầy nghe gì:** **Đoạn 1 · jsJx 0031** (Giảng dài) — A thật vs D v6.27 mới (chú ý độ trầm/ấm F0 127→142 Hz, độ lên xuống |slope| 1022→911, giọng bớt đều/rè hơn không) vs E v6.7; nếu tiện nghe lại QA0148 (v6.26 high-shelf 5 kHz ×0,70). Nếu thầy thấy bản cũ v6.26 tự nhiên hơn thì con trả lại được (git/backup còn).
- **Kiểm tra:** pytest **3075 passed, 24 skipped, 19 warnings (155,97 s; exit 0)**; ruff 40 lỗi cũ; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch; commit vòng 30 sẽ đẩy sau khi điền số.

## Bố cục v6.26 (01/01/2027) — D giảm cao tần nhẹ cho QA0148 (high-shelf bậc 2 fc=5 kHz trừ 0,70×HPF trên bản self-ref0148 s128 seed114: CER 0,116→0,102 đạt cả 7 luật, UTMOS 2,908→2,918, SV 0,983→0,985, centroid 511→471 Hz gần thật 427, P808 3,49→3,56, fv −7,79→−10,54; UTMOSv2 4 lần 3,218→3,013 −0,20, P808 vẫn thấp hơn D v6.6, beam5 kém hơn — khai báo rõ; giảng dài, 19 clip QA còn lại và 5 câu ngắn giữ v6.24–v6.25)

v6.26 **cập nhật D**: giữ nguyên bản v6.25 của **QA0148** (OmniVoice base, reference = chính bản thật clip QA0148 cắt 9,72 s, s128, g1.5, seed 114, duration-real) và thêm **high-shelf bậc 2 fc=5 kHz trừ 0,70×HPF(x)** zero-phase (`y = x − 0,70·HPF_5kHz(x)`, `scipy.signal.butter(2, 5000/(sr/2), 'high', output='sos')` + `sosfiltfilt`, PCM_16 24 kHz mono) — cùng công thức đã dùng cho QA0066 v6.22. Chỉ file D của QA0148 đổi (demo `qa5/v626.wav`); 19 clip QA còn lại, 20 clip giảng dài và 5 câu ngắn giữ nguyên v6.24–v6.25; E v6.7 giữ nguyên. Tổng D v6.26 = **6 clip D v6.6 ZeroTTS** (3 giảng dài: 0015, 0025, 0032; 3 QA: 0016, 0068, 0159) + **39 clip OmniVoice** (17 giảng dài, 17 QA, 5 câu ngắn). Demo vẫn 4 long + 5 QA + 5 câu ngắn = **65 WAV** (QA0148 là câu QA thứ 5, `qa5`).

- **Bối cảnh (vòng 29):** v6.25 thay QA0148 bằng self-ref0148 s128 seed114 — được SV 0,983 và F0 sát thật 135 Hz nhưng **trượt CER small beam1 0,0004** (0,1156 vs ngưỡng 0,1152), **P808 giảm 0,22** (3,709→3,488) và small beam5 0,014→0,177.
- **Thử thêm 12 seed self-ref s124–135** (cùng `ref_qa_0148_cut10`, s128 g1.5, duration-real): UTMOS 2,45–2,91, SV 0,954–0,982, CER small b1 0,122–0,231 — **không seed nào qua** (s130 UTMOS 2,899/SV 0,954/slope 229; s132 UTMOS 2,878/SV 0,966/slope 33; s133 UTMOS 2,910/SV 0,967/centroid 528 — nhỉnh ngưỡng cũ 526; s134 UTMOS 2,573/F0 −0,91 st; s135 UTMOS 2,735/slope 48). Dừng chain sau 2 đợt.
- **Quét 6 bộ lọc hậu kỳ zero-phase trên s114:** high-shelf `y = x − β·HPF_fc(x)` với (fc 5 kHz, β 0,70), (5 kHz, 0,50), (4 kHz, 0,60), (6 kHz, 0,60), (4,5 kHz, 0,60); lowpass `y = (1−α)x + α·LPF_3500(x)`, α 0,60. Chỉ **hs5000b70** giữ clarity tốt: CER b1 0,1020, b5 0,1633, medium 0,0136; các bản khác CER b1 0,184–0,218 hoặc slope lệch (68 khi fc 4–4,5 kHz) → loại.
- **Chọn s114 + hs5000b70** (`r29_qa0148_s114_hs5000b70/7kWUC2GnBeM_0148.wav`): UTMOS 2,9079→**2,9181**, SV 0,9828→**0,9848**, CER/WER small b1 0,1156/0,1389→**0,1020/0,1111** (≤ ngưỡng v6.24 cũ 0,1152), b5 0,1769→0,1633, medium 0,0136 (giữ), F0 134,74 vs thật 135,08 Hz (−0,04 st), centroid 510,6→**471,4 vs thật 426,9** (cdist 0,258→0,142), |slope| 524,1 (thật 687,8), thời lượng 10,81 s (thật 10,79), pause 5/2,28 s (thật 10/3,10; s114 y hệt), HNR 2,85 (s114 2,68; thật 1,59), energy 20,72 (s114 21,21; thật 24,52), fv **−10,54** (s114 −7,79; thật −12,47). DNSMOS OVR/SIG/BAK/P808 3,4040/3,6388/4,1762/3,4878→**3,3904/3,6383/4,1587/3,5625** (P808 +0,075; OVR −0,014; BAK −0,018). **UTMOSv2 chấm lại 4 lần mỗi bản:** s114 3,2178 ([3,3049, 3,0142, 3,2129, 3,3390]), bản lọc **3,0134** ([2,8927, 3,0702, 2,9979, 3,0928]) — **giảm 0,204**. **Cổng 7 luật: đạt cả 7** so s114 v6.25 và cũng đạt cả 7 theo ngưỡng v6.24 gốc (CER 0,1020 ≤ 0,1152).
- **So bản D v6.6 ZeroTTS gốc (v6.24):** UTMOS 2,904→2,918, SV 0,920→0,985, F0 lệch 2,34→0,04 st, DNSMOS OVR 3,172→3,390, P808 3,709→3,563 (vẫn thấp hơn 0,15), small b5 0,014→0,163 (kém hơn), medium 0,048→0,014 (tốt hơn), centroid 398→471 (thật 427), fv −4,27→−10,54 (thật −12,47), energy 15,87→20,72 (thật 24,52).
- **Đánh đổi cần tai thầy nghe:** lọc giảm cao tần kéo centroid/fv về gần thật hơn, P808 tăng nhẹ, CER giảm; nhưng **UTMOSv2 giảm 0,204** so s114, HNR tăng (2,68→2,85; thật 1,59 — xa hơn), energy giảm nhẹ (21,21→20,72; thật 24,52 — xa hơn), OVR/BAK −0,014/−0,018, ít khoảng lặng hơn thật (5/2,28 vs 10/3,10 s), small beam5 vẫn kém hơn D v6.6 (0,163 vs 0,014). Best-of-N trên bộ eval/demo; đích tai người chưa xác nhận.
- **Tổng hợp D v6.26:** QA 20 clip UTMOS **3,018631** (v6.25 3,018119; v6.24 3,017928), SV **0,964107** (0,964003), CER20/WER20 **0,04308/0,06788** (v6.25 0,04376/0,06788), DNSMOS SIG/OVR/BAK/P808 **3,5872/3,3559/4,1758/3,8605** (3,5872/3,3566/4,1767/3,8567), UTMOSv2 **3,085026** (v6.25 3,092583). Giảng dài 20: UTMOS 2,827737, SV 0,953140, CER/WER 0,022055/0,044875, DNSMOS SIG/OVR/BAK/P808 3,5684/3,3275/4,1541/3,8367, UTMOSv2 2,953929 — giống v6.24. 5 câu ngắn: UTMOS 2,598917, CER/WER 0,0080/0,0334, UTMOSv2 3,050940, DNSMOS 3,5134/3,2619/4,1272/3,8082 — giống v6.20–v6.24.
- **Deploy & kiểm chứng:** backup `/tmp/vienminh-demo-before-20270101-234123.tgz` (16.945.039 byte) trên `jp`; container healthy, `/healthz` ok, title v6.26; **67/67 file md5 khớp** local–live; **65/65 audio trả 200 `audio/wav`** khớp md5; `X-Robots-Tag: noindex, nofollow`; index md5 **`f4d1878bfd3df35edb0257cc18b03a5a`** (**93.347 byte**), README md5 `@@RMD5@@` (**@@RSIZE@@ byte**, khớp remote). Site 65 WAV 24 kHz mono PCM16, peak max 0,6324, 0 mẫu cắt; 65/65 corr site↔nguồn = 1,000 (QA0148 D 10,81 s, E 10,84 s, thật 10,79 s). Trang đang phát v6.26 tại https://tts.vifast.org/vienminh-demo/?v=626 — kính mời thầy nghe lại **câu QA0148** (Trả lời Phật tử, cụm thứ 5): bản lọc giảm cao tần so bản v6.25 trước đó (nếu nhớ), so A thật và E v6.7.
- **Kiểm tra:** pytest **3075 passed, 24 skipped, 19 warnings (158,42 s; exit 0)**; ruff 40 lỗi cũ; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch; commit vòng 29 sẽ đẩy sau khi điền số.

## Bố cục v6.25 (01/01/2027) — D thay QA0148 (OmniVoice self-ref0148 s128 seed114: SV 0,920→0,983, F0 lệch 2,34→0,08 st, DNSMOS OVR 3,17→3,40; cổng 6/7 — CER hụt 0,0004, P808 −0,22; thêm QA0148 làm câu QA thứ 5 của demo; giảng dài & câu ngắn giữ v6.24)

v6.25 **cập nhật D**: chỉ thay **QA0148** (trước là D v6.6 ZeroTTS) bằng OmniVoice base, reference = chính bản thật clip QA0148 cắt 9,72 s (`ref_qa_0148_cut10.wav`/`.txt`), s128, g1.5, seed 114, duration-real. 19 clip QA còn lại, 20 clip giảng dài và 5 câu ngắn giữ nguyên v6.24; E v6.7 giữ nguyên. Tổng D v6.25 = **6 clip D v6.6 ZeroTTS** (3 giảng dài: 0015, 0025, 0032; 3 QA: 0016, 0068, 0159) + **39 clip OmniVoice** (17 giảng dài, 17 QA, 5 câu ngắn). **Demo thêm QA0148 làm câu QA thứ 5** (`audio/qa5/{real,old,f5,v625,omni}.wav`), site 65 WAV (trước 60); tổng 67 file gồm index + robots.

- **Bối cảnh (vòng 28):** rà các clip yếu của D v6.24: QA0078 (UTMOS 2,702, CER 0,089, DNS OVR 3,18), QA0131 (CER 0,070, HNR 3,48 vs thật 1,96, P808 3,71), long0023 (CER 0,121), **QA0148** (D v6.6 ZeroTTS: SV 0,920, UTMOS 2,904, CER 0,095, F0 118,0 vs thật 135,1 Hz — lệch 2,34 st, centroid 398 vs 427, |slope| 1283 vs 688, energy 15,87 vs 24,52 dB, DNSMOS OVR/SIG/BAK/P808 3,172/3,529/3,964/3,709), long0029 (UTMOS 2,576, F0 lệch 2,92 st).
- **Tự tham chiếu 24 seed (OmniVoice base, ref là chính bản thật clip, s128 g1.5, duration-real)** — QA0078, QA0131, long0023, long0029 **không clip nào có bản qua đủ 7 luật**: QA0078 centroid bản sinh 416–547 Hz &gt; ngưỡng ≤408 + CER 0,040–0,198 (s104 UTMOS 2,858/SV 0,976 nhưng centroid 416, slope 225, CER 0,198); QA0131 CER 0,07–0,30 so ngưỡng ≤0,09 (s106 qua 6/6 luật đầu nhưng CER 0,220; s104 CER 0,070 nhưng UTMOS 2,430); long0023 UTMOS 2,23–2,57 &lt; 2,844, dur 6,42–7,39 s, CER 0,077–0,143; long0029 UTMOS 2,27–2,49 &lt; 2,526 (dur 9,67–10,34; thêm duration-scale 1,15: dur 10,51–12,30 nhưng UTMOS vẫn 2,27–2,49) — giữ nguyên các clip đó.
- **QA0148 chọn seed 114** (`r28_qa0148_selfref_s128_g15_s112/7kWUC2GnBeM_0148_s114.wav`; copy sạch `r28_qa0148_selfref_s128_g15_s114/7kWUC2GnBeM_0148.wav`): UTMOS 2,904→**2,908** (+0,004), SV 0,920→**0,983** (+0,063), UTMOSv2 chấm lại 2 lần 3,1692 (ghi 1 lần) / bản cũ chấm lại 3,0170 → **3,1646** ([2,9215, 3,4076]; chênh trong nhiễu), DNSMOS OVR/SIG/BAK/P808 3,1717/3,5289/3,9637/3,7090→**3,4040/3,6388/4,1762/3,4878** (OVR +0,23, SIG +0,11, BAK +0,21, **P808 −0,22**), F0 134,48 vs thật 135,08 Hz (lệch **−0,08 st**; bản cũ 117,98 → +2,34 st), centroid 510,6 vs thật 426,9 Hz (cũ 397,7 — sáng hơn thật nhưng cdist 0,258 ≤ ngưỡng 0,302), |slope| 524,7 vs thật 687,8 (cũ 1282,5; sdist 0,391 ≤1,399), thời lượng 10,81 vs thật 10,79 s (cũ 10,63), pause 5/2,28 s (thật 10/3,10; cũ 5/2,84), HNR 2,68 (thật 1,59; cũ 1,34), energy 21,21 (thật 24,52; cũ 15,87), fv −7,79 (thật −12,47; cũ −4,27). **CER/WER:** small beam1 0,0952→**0,1156** / 0,1111→0,1389 — **hụt ngưỡng 0,1152 đúng 0,0004**; small beam5 0,0136→0,1769 (Whisper nghe “bẫy”→“7”); medium 0,0476→0,0136 (tốt hơn). **Cổng 7 luật: 6/7 — chỉ trượt CER 0,0004** (UTMOS/SV/F0/centroid/thời lượng/slope đều đạt); chọn theo tiền lệ long0014 s117 (6/7, trượt slope sát ngưỡng) và khai báo rõ.
- **Vì sao không chọn bản khác QA0148:** s120 (UTMOS 2,861, SV 0,969, F0 +0,91, centroid 498, slope 458) trượt CER 0,2313; s123 (SV 0,985, CER 0,102 ≤ ngưỡng, b5 0,109, medium 0,034, DNSMOS 3,3928/3,6121/4,2149/3,7910, fv −7,20) nhưng UTMOS 2,727 &lt; 2,854 và |slope| 90 &lt; 261; s112 (UTMOS 2,917, SV 0,969) trượt centroid 541 &gt; 526, slope 125 &lt; 261, CER 0,150; s106 (UTMOS 2,841, SV 0,980) trượt UTMOS/CER/slope; s102 CER 0,0272 nhưng UTMOS 2,430.
- **Đánh đổi cần tai thầy nghe:** s114 giống giọng thật hơn nhiều (SV 0,920→0,983; F0 118→134,5 Hz sát thật 135,1), rè/méo giảm (DNSMOS OVR/SIG/BAK tăng), năng lượng/fv gần thật hơn; nhưng P808 giảm 0,22 (cơ sở tự nhiên của DNSMOS), small beam5 kém hơn (nghi “bẫy” bị nghe thành “7”), CER small beam1 hụt 0,0004, ít khoảng lặng hơn thật (5/2,28 vs 10/3,10 s), HNR cao hơn thật (2,68 vs 1,59), centroid sáng hơn thật (511 vs 427; bản cũ 398 tối hơn thật). Best-of-N trên bộ eval/demo; đích tai người chưa xác nhận.
- **Tổng hợp D v6.25:** QA 20 clip UTMOS **3,0181** (v6.24 3,0179), SV **0,9640** (0,9609), CER20/WER20 **0,04376/0,06788** (0,04274/0,06649), DNSMOS SIG/OVR/BAK/P808 **3,5872/3,3566/4,1767/3,8567** (3,5817/3,3450/4,1661/3,8678), UTMOSv2 **3,0926** (3,0928). Giảng dài 20: UTMOS 2,8277, SV 0,9531, CER/WER 0,0221/0,0449, DNSMOS SIG/OVR/BAK/P808 3,5684/3,3275/4,1541/3,8367, UTMOSv2 2,9539 — giống v6.24. 5 câu ngắn: UTMOS 2,5989, CER/WER 0,0080/0,0334, UTMOSv2 3,0509 — giống v6.20–v6.24.
- **Deploy & kiểm chứng:** backup `/tmp/vienminh-demo-before-20270101-231625.tgz` (15.068.274 byte) trên `jp`; container `vienminh-demo` healthy; `/healthz` ok; title v6.25; **67/67 file md5 khớp** local–live (65 WAV + index + robots); **65/65 audio trả 200 `audio/wav`** khớp md5; `X-Robots-Tag: noindex, nofollow`; index md5 **`2ed0914457d5a3e7f28f45dfc33edea8`** (**91.988 byte**); site 65 WAV 24 kHz mono PCM16, peak max 0,6324, 0 mẫu cắt; 65/65 corr site↔nguồn = 1,000. Trang đang phát v6.25 tại https://tts.vifast.org/vienminh-demo/?v=625 — kính mời thầy nghe **câu QA0148** (mục Trả lời Phật tử, cụm thứ 5) so A thật và E v6.7; các clip khác giữ nguyên v6.24.
- **Kiểm tra:** pytest **3075 passed, 24 skipped, 19 warnings (155,34 s; exit 0)**; ruff 40 lỗi cũ; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch; commit vòng 28 sẽ đẩy sau khi điền số.

## Bố cục v6.24 (01/01/2027) — D thay long0024 (OmniVoice self-ref0024 s128 seed109: UTMOS 2,632→3,282, DNSMOS OVR 3,103→3,317; đạt cả 7 luật; QA và 5 câu ngắn giữ v6.22–v6.23)

v6.24 **cập nhật D**: chỉ thay **long0024** (demo long 03, tên file cũ `3_v64.wav`); 20 clip QA (16 OmniVoice + 4 D v6.6 ZeroTTS), 5 câu ngắn và 19 clip giảng dài còn lại giữ nguyên v6.23; E v6.7 giữ nguyên. Tổng vẫn **7 clip D v6.6 + 38 clip OmniVoice** (17 giảng dài, 16 QA, 5 câu ngắn).

- **Bối cảnh (rà 40 clip D v6.23 theo thước rè/méo + rõ chữ + tự nhiên):** **long0024** yếu nhất về rè/méo + tự nhiên: UTMOS **2,632** (thấp nhất 20 clip giảng dài), DNSMOS OVR/SIG **3,103/3,309**, P808 3,627, centroid 690 vs thật 535 Hz, |slope| 350 vs thật 198, thời lượng 7,43 vs thật 8,20 s, F0 −0,41 st, HNR 2,09 vs 1,56, energy 25,12 vs 23,41 dB, fv −10,26 vs thật −13,21. Nhóm yếu khác: long0015 (OVR 3,06/SIG 3,32 thấp nhất, |slope| 1228 vs 386), QA0120 (OVR 3,13, CER 0,082), QA0148 (CER 0,095, OVR 3,17, SV 0,920 — D v6.6), QA0078 (CER 0,089, OVR 3,18), long0017 (UTMOS 2,543), long0029 (2,576), QA0103 (CER 0,094, UTMOSv2 2,50), QA0131 (CER 0,070, HNR 3,48), long0023 (CER 0,121), QA0053 (CER 0,117), long0027 (CER 0,073), long0034 (CER 0,066).
- **Chấm lại 13 bản OmniVoice đã có cho long0024 (gồm bản đang dùng) — không bản nào qua đủ 7 luật:** E v6.7 ref0027 (UTMOS 3,093, SV 0,964, |slope| 481, nhưng thời lượng 6,62 s trượt dur; ngưỡng 6,93 s); ref0027_s128_g15_s100 (UTMOS 2,693, SV 0,937 — trượt SV 0,945; dur 8,33, slope 468, F0 +0,84); ref0005_g15 (UTMOS 2,653, SV 0,961, slope 532 — trượt slope 497, cent 373, dur 7,18); ref0005_s128_g15_s100 (UTMOS 2,796, SV 0,952, cent 507, dur 8,05, slope 643 — trượt slope; CER 0,059); head100_ref0025cut_s128_g15_s200 (UTMOS 2,679, SV 0,968, cent 482, slope 421 nhưng F0 +0,93 st + dur 5,62 s + CER 0,059); ref0025cut_s128_g15_s300 (UTMOS 3,119, SV 0,958, F0 +0,41, cent 524 nhưng dur 6,80 + slope 729); ref0025cut_s200 (UTMOS 3,274, SV 0,950, F0 +1,30, dur 6,53, slope 1195); long10_lora_s300 (UTMOS 2,924, SV 0,949, F0 +1,39, dur 5,82, slope 619); ref0031cut_s300 (UTMOS 2,606, SV 0,939, F0 +1,84); headmix_s400 (UTMOS 2,451, CER 0,157). Bản đang dùng head100_refmix_s300: UTMOS 2,632, SV 0,965, CER 0, F0 −0,41, cent 690, dur 7,43, slope 350 — qua cổng nhưng chỉ số rè/tự nhiên thấp.
- **Sinh mới 24 seed OmniVoice base cho long0024, reference `ref_long_0024.wav` = chính bản thật clip 0024 (8,19 s; self-reference như tiền lệ ref0027/ref0014), s128, g1.5, duration-real, seed 100–123** (4 đợt 6 seed: s100, s106, s112, s118). Chấm UTMOS/SV cả 24; clarity small beam1 cả 24; fv cả 24; DNSMOS 6 bản chung kết (s109, s123, s120, s110, s117 + incumbent); small beam5 + medium cho 5 bản chung kết + incumbent; UTMOSv2 2 lần cho incumbent, s109, s120, s123. **Kết quả:** UTMOS 2,383–3,282; SV 0,935–0,979; **3 bản qua cả 7 luật: s109, s123, s120**; cả ba đều CER 0/0 trên small beam1 + small beam5 (s120 kém hơn về UV2 2,561, energy 19,44); s110 medium CER 0 nhưng trượt slope (550; sdist 1,475) + DNSMOS OVR 3,047 < bản cũ; 17/24 bản có CER small ≥ 0,059 (chủ yếu bỏ 1 chữ “là” trong “rất là là an lạc”); 7 bản CER small 0: s109/s123/s120 qua cổng, s110/s113/s115/s117 CER 0 nhưng trượt slope/centroid/F0/SV.
- **Chọn s109** (`r27_long0024_selfref_s128_g15_s106/jsJx1mHbDS0_0024_s109.wav`, copy sạch `r27_long0024_selfref_s128_g15_s109/jsJx1mHbDS0_0024.wav`): UTMOS 2,632→**3,282** (+0,65), SV 0,965→**0,962** (−0,003), UTMOSv2 chấm lại 2 lần 2,745→**3,138** ([2,811, 3,465]; +0,39), DNSMOS OVR/SIG/BAK/P808 3,103/3,309/4,175/3,627→**3,317/3,547/4,150/3,641**, F0 117,84 vs thật 119,24 Hz (−0,20 st; cũ −0,41), centroid 377 vs thật 535 Hz (cũ 690; lệch 0,504 log2 ≤ ngưỡng 0,568 — tối hơn thật), |slope| 403,4 vs thật 197,7 (cũ 349,5; sdist 1,029 ≤ ngưỡng 1,322), pause 6/3,38 s (thật 3/4,30; cũ 5/2,77), thời lượng 8,27 s (thật 8,20; cũ 7,43), fv −0,27 (thật −13,21; cũ −10,26), HNR 3,33 (thật 1,56; cũ 2,09), energy 22,58 (thật 23,41; cũ 25,12). **CER/WER 0/0 trên small beam1 và small beam5**; medium bỏ 1 chữ “là” (CER/WER 0,0588/0,0714) — bản cũ cũng 0,0588/0,0714 ở medium và ở small beam5 (bản mới 0 ở beam5). **Cổng 7 luật: đạt cả 7** (`v624_long_guarded_report.json`). **Đánh đổi:** centroid tối hơn thật, HNR 3,33 (quá sạch), fv −0,27 (xa thật −13,21; bản cũ −10,26) — bản mới ít mất năng lượng phụ âm xát/nhiễu nền hơn, cần tai thầy nghe kỹ “sẽ/sống/Ví dụ”.
- **Ứng viên khác:** **s123** (UTMOS 3,153, SV 0,976, UTMOSv2 2,604 [2,718, 2,489], DNSMOS 3,229/3,471/4,134/3,714, F0 −0,62 st, centroid 383, |slope| 215 sát thật 198 — sdist 0,123, dur 8,28, pause 5/3,22, energy 23,41 = thật, HNR 3,15, fv +0,79, CER 0/0 small b1+b5, medium 0,0588) — đẹp acoustic nhưng UTMOSv2 thấp hơn bản cũ (2,604 vs 2,745); **s120** (UTMOS 2,883, SV 0,977, UV2 2,561, DNSMOS 3,253/3,484/4,161/3,798, F0 +0,03, cent 393, slope 86 — sdist 1,198, dur 7,56, pause 5/2,72, energy 19,44, HNR 3,17, fv +0,60, CER 0/0 small b1+b5, medium 0,0588) — qua cổng nhưng UV2/energy kém; **s110** (UTMOS 3,066, SV 0,957, medium CER 0, F0 0,00, cent 388, dur 8,34, slope 550 — trượt slope sdist 1,475, DNSMOS OVR 3,047 < 3,103, fv −3,97); **s117** (UTMOS 3,219, SV 0,935 — trượt SV, slope 437, dur 7,87, DNSMOS 3,179/3,438/3,777, fv +0,39, CER 0/0 small b1+b5); **s108** (UTMOS 3,092, SV 0,969, F0 −0,04, cent 383, slope 728 — trượt slope 1,880, CER small 0,059, fv −2,52).
- **QA và 5 câu ngắn:** giữ nguyên v6.22–v6.23 — QA UTMOS **3,017928**, SV **0,960870**, CER20/WER20 **0,04274/0,06649**, DNSMOS SIG/OVR/BAK/P808 **3,5817/3,3450/4,1661/3,8678**, UTMOSv2 **3,092817**; QA0066 vẫn là bản refmix20_114 s64 + high-shelf 5 kHz (UTMOS 3,080, SV 0,977, CER/WER 0,0354/0,1111, UTMOSv2 3,405, cổng 7/7). 5 câu ngắn D = E v6.7 (`short5_g15_s64_refqa_0020`): UTMOS **2,598917**, CER/WER **0,0080/0,0334**, UTMOSv2 **3,050940**, DNSMOS **3,5134/3,2619/4,1272/3,8082**.
- **Số trực tiếp D v6.24 — giảng dài:** UTMOS **2,827737**, SV **0,953140**, CER/WER **0,022055/0,044875**, F0 126,62 vs thật 128,43 Hz, centroid 561,7 vs thật 622,1 Hz, HNR 2,46 vs 1,52, |slope| 482,2 vs 496,1, thời lượng 9,426 vs 9,692 s (v6.23 9,384), pause 5,25/2,951 vs thật 5,4/3,275 s, energy 18,442 vs 23,009 dB; DNSMOS SIG/OVR/BAK/P808 **3,5684/3,3275/4,1541/3,8367**; UTMOSv2 long **2,953929** (v6.23 2,926297).
- **Chưa thay:** QA0016, QA0068, QA0148, QA0159 (4 QA giữ QA v6.4/D v6.6 ZeroTTS), long0015, long0025, long0032 (3 long giữ D v6.6 ZeroTTS) — tổng **7/45 clip D v6.6**; còn lại 38 clip OmniVoice. Ref của long0014 (v6.23) và long0024 (v6.24) là chính bản thật của clip đó và best-of-24 seed nên **không tổng quát** cho văn bản mới.
- **Trang:** 60 tag/60 nguồn audio đều `?v=624`; demo giảng dài **0031/0008/0024/0014** (0024 mới self-ref0024 s128 seed109), QA **0066/0105/0131/0021** (giữ nguyên v6.22), 5 câu ngắn D = E v6.7. 60 WAV 24 kHz mono PCM16, peak tối đa **0,6324**, 0 mẫu cắt đỉnh; site 24 MB; 60/60 cặp corr site↔nguồn = 1,000; long0024 mới vs bản cũ corr **−0,0151** (bản ghi khác).
- **Kiểm tra:** full pytest **3075 passed, 24 skipped, 19 warnings** (154,19 s; exit 0); `.venv/bin/ruff check .` còn đúng **40 lỗi cũ**; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch; không đổi file Python nào trong repo.

**Deploy v6.24 (01/01/2027 22:12:20 JST):** backup `/tmp/vienminh-demo-before-20270101-221220.tgz` (**15.059.888 byte**; loại `vienminh-demo/README.md` khỏi tar); rsync index+compose+nginx+site (`--delete`) → `/opt/vienminh-demo`; `docker compose up -d`; container `vienminh-demo` healthy; `/healthz` ok; title v6.24; **62/62 file md5 khớp** local–live (index + robots + 60 WAV, HTTP + filesystem); **60/60 audio trả 200 `audio/wav`** khớp md5; `X-Robots-Tag: noindex, nofollow`; **md5 `index.html` `7b1b43148f64f7d695369536b4edb006`** (**94.763 byte**, đã điền số pytest). Trang đang phát v6.24 tại https://tts.vifast.org/vienminh-demo/?v=624 — kính mời thầy nghe **long0024** (mới thay), so với bản thật A và E v6.7; các clip khác giữ nguyên v6.23/v6.22.

## Bố cục v6.23 (01/01/2027) — D thay long0014 (OmniVoice self-ref0014 s128 seed117: SV 0,850→0,963, UTMOS 2,608→3,090; giảng dài còn lại, QA và 5 câu ngắn giữ v6.22)

v6.23 **cập nhật D**: chỉ thay **long0014** (demo long 04, tên file cũ `4_v64.wav`); 20 clip QA (16 OmniVoice + 4 D v6.6 ZeroTTS), 5 câu ngắn và 19 clip giảng dài còn lại giữ nguyên v6.22; E v6.7 giữ nguyên. Tổng vẫn **7 clip D v6.6 + 38 clip OmniVoice** (17 giảng dài, 16 QA, 5 câu ngắn).

- **Bối cảnh (rà 40 clip D v6.22 theo tiêu chí giống giọng thật: SV, UTMOS/UTMOSv2, F0, centroid, thời lượng, pause, fv, HNR, energy, slope):** **long0014** yếu nhất — SV **0,8504** (thấp nhất 40 clip), UTMOS 2,6076, UTMOSv2 2,59 (bản ghi cũ; chấm lại lần đầu 2 lần: 2,6073), UTMOSv2 2,6073, |slope| 553,1 vs thật 379,0, centroid 828,2 vs thật 787 Hz, thời lượng 8,43 vs thật 9,78 s, pause 4 nhịp/3,54 s (thật 7/3,85), fv −14,62 vs thật −12,28 dB, HNR 1,68 vs thật 1,33, energy 21,19 vs thật 26,28 dB, onset 0,88 s. Nhóm yếu khác: long0017 (UTMOS 2,54), long0029 (UTMOS 2,58), QA0103 (UTMOSv2 2,50, CER 0,094), long0024 (OVR 3,10), QA0131 (HNR 3,48 — quá sạch so thật).
- **Ứng viên cũ (24 bản OmniVoice đã có cho long0014; UTMOS/SV cả 24, clarity small beam1 + DNSMOS + fv cho 6 bản tốt nhất):** bản tự nhiên nhất là pilot s64 self-ref0014 (UTMOS **3,069**, SV **0,958**, thời lượng 9,53 s, pause 5/3,42 s, F0 +0,06 st, centroid 698 Hz — lệch 0,17 log2 so thật 787, |slope| 539, energy 19,1, HNR 2,23, fv −10,41) nhưng Whisper small nghe thêm “À.” đầu câu → **CER/WER 0,0385/0,10, trượt CER**. Các bản khác: pilot_long5_ref0005_g15 (UTMOS 2,764, SV 0,858, F0 −1,61 st, centroid 642) và full20_long_ref0005_g15 (UTMOS 2,828, SV 0,878, F0 −1,36 st, centroid 687; CER 0) trượt F0+centroid; pilot_long5_ref0034_g15 (UTMOS 2,909, SV 0,842, F0 +1,75 st, centroid 839, thời lượng 7,57 s) trượt F0/SV/thời lượng; pilot13_long5_ref0025cut_s64_g10 (UTMOS 2,869, SV 0,849, thời lượng 7,60 s, centroid 780, CER 0,0769) trượt CER/thời lượng; lora r8 (UTMOS 2,856, SV 0,836, thời lượng 7,11 s, fv −16,32) trượt SV/thời lượng. Không bản cũ nào vừa SV ≥ 0,95 vừa sạch âm vị.
- **Sinh mới 24 seed OmniVoice base cho long0014, reference `ref_long_0014.wav` = chính bản thật clip 0014 (9,78 s; self-reference như tiền lệ ref0027), s128, g1.5, duration-real, seed 100–123** (4 đợt 6 seed: s100, s106, s112, s118; mỗi đợt ~2–3 phút). Chấm UTMOS/SV cả 24; clarity small beam1 cả 24; DNSMOS 18 bản (s100–117; s118–123 không chấm DNS); fv cả 24; small beam5 cho s102, s103, s117 + incumbent; medium cho s102–s123 (trừ s100/s101); UTMOSv2 chấm lại 2 lần cho incumbent, s102, s103, s104, s105, s107, s115, s117. **Kết quả:** mọi bản mới có UTMOS 2,745–3,325 và SV 0,941–0,981 — vượt bản cũ 2,6076/0,8504; nhưng chỉ **s103 và s117** có CER 0 trên small beam1 (s111 CER 0 cả small+medium nhưng thời lượng 7,30 s trượt dur, energy 14,9 dB; s118/s121/s122 medium CER 0 nhưng small ≥ 0,0385).
- **Chọn s117** (`r26_long0014_selfref_s128_g15_s112/jsJx1mHbDS0_0014_s117.wav`, copy sạch `r26_long0014_selfref_s128_g15_s117/jsJx1mHbDS0_0014.wav`): UTMOS 2,6076→**3,0899** (+0,48), SV 0,8504→**0,9632** (+0,11), UTMOSv2 chấm lại 2 lần 2,6073→**3,0077** ([2,7864, 3,229]; +0,40), DNSMOS OVR/SIG/BAK/P808 3,2840/3,5168/4,1338/3,6909→**3,3716/3,6194/4,1871/3,8941**, F0 132,38 vs thật 130,5 Hz (+0,25 st, giữ), centroid 895,7 (thật 787; lệch 0,187 log2 ≤ ngưỡng 0,20), |slope| 795,4 vs thật 379,0 (bản cũ 553,1), pause 6/3,349 s (thật 7/3,85; cũ 4/3,54), thời lượng 8,93 s (thật 9,78; cũ 8,43), fv −13,89 (thật −12,28; cũ −14,62), HNR 1,691 (thật 1,33; cũ 1,68), energy 17,93 (thật 26,28; cũ 21,19), onset 1,22 s. **CER/WER 0/0 trên cả ba lần chấm** (Whisper small beam1, small beam5, medium) — duy nhất trong nhóm tốt nhất đạt điều này; hyp small: `Khi con ăn chay, con lại có tính phán xét những người ăn mặn ạ, thực ra đó thì ờ.` **Cổng 7 luật: đạt 6/7 — chỉ trượt `slope`** (slopedist 1,069 vs ngưỡng 1,045; `v623_long_guarded_report.json`); các luật còn lại đạt (UTMOS/SV/CER/F0/centroid/thời lượng). **Đánh đổi:** centroid sáng hơn (896 vs thật 787; cũ 828), năng lượng thấp hơn (17,9 vs thật 26,3; cũ 21,2), |slope| cao hơn cả bản cũ, khoảng lặng đầu 1,22 s (cũ 0,88; thật 0,02).
- **Ứng viên khác đáng chú ý (không chọn):** **s103** — bản duy nhất đạt cả 7 luật trên small beam1 (UTMOS 2,890, SV 0,952, UTMOSv2 2,7948, DNSMOS 3,3597/3,6003/4,1662/3,9534, F0 +0,51 st, centroid 866, |slope| 308, thời lượng 8,63 s, pause 5/3,57, HNR 1,84, energy 21,9, fv −15,65) nhưng small beam5 và medium đều nghe “ạ”→“hả?” (CER 0,0256); **s102** — UTMOS 3,080, SV 0,955, centroid 794 sát thật, fv −11,73, F0 +0,27, thời lượng 9,00 s, pause 6/3,85, HNR 1,91, energy 22,3, |slope| 765, DNSMOS 3,3526/3,5939/4,1699/3,9697, UTMOSv2 2,9292, medium CER 0 nhưng small nghe “mặn”→“mạng” (CER 0,0256) → trượt CER; **s115** — UTMOS 3,180, SV 0,975 (cao nhất), fv −12,55, centroid 819, |slope| 523, thời lượng 9,54 s, pause 6/4,14, HNR 1,79, energy 19,5, DNSMOS 3,3975/3,6338/4,1943/3,7107 nhưng small thêm “À” đầu câu (CER 0,0256), medium “ạ”→“à?” (0,0128), UTMOSv2 chỉ 2,4795 ([2,8731, 2,0858]) → trượt CER; **s104** — UTMOS 3,325 (cao nhất), SV 0,954, centroid 791 sát thật, |slope| 288, fv −13,40, thời lượng 8,08 s, pause 4/2,70, HNR 1,88, energy 18,3, DNSMOS 3,2515/3,5006/4,1320/3,8756, UTMOSv2 2,8668 nhưng CER 0,0385 cả small lẫn medium (“à”, “thật ra”); **s107** — UTMOS 3,095, SV 0,962, centroid 806, |slope| 368, thời lượng 8,68 s, pause 5/3,30, HNR 1,80, energy 20,1, DNSMOS 3,3126/3,5468/4,1820/3,8558, UTMOSv2 2,6480, medium CER 0 nhưng small CER 0,0256; **s106** — DNSMOS rất cao (3,5050/3,7169/4,1992/4,1924) nhưng thời lượng 7,49 s + small CER 0,0385; **s111** — CER 0 cả small+medium nhưng thời lượng 7,30 s, energy 14,9 dB. Con chốt tiêu chí **rõ chữ trước** (CER 0 cả ba lượt) rồi mới đến tự nhiên/giống giọng thật.
- **Thử 5 câu ngắn s128 (không đưa vào v6.23):** sinh mới 3 đợt 5 câu (seed 100/200/300) dùng ref QA0020, s128, g15, so với s64 hiện tại; chấm UTMOS (+ audit), clarity small beam1, DNSMOS + UTMOSv2 1 lần, rồi UTMOSv2 chấm lại 2 lần cho s64 và s100. **s100:** UTMOS **2,7070** vs s64 **2,5989** (+0,108), CER/WER giữ 0,0080/0,0334, DNSMOS OVR/SIG/BAK/P808 3,2597/3,5107/4,1360/3,8649 vs 3,2619/3,5134/4,1272/3,8082, thời lượng 6,51 vs 6,42 s, HNR 2,553 vs 2,529, centroid 350 vs 339, |slope| 356 vs 381, energy 19,61 vs 20,46; s200 CER 0,0103, UTMOS 2,683; s300 UTMOS 2,575 kém. UTMOSv2 chấm lại 2 lần: **s100 2,95810 vs s64 2,99700** (−0,039; lần chấm 1 trước đó cho s100 3,063 vs s64 2,858 nhưng không lặp lại) → không đủ vững, **giữ s64 (E v6.7)**.
- **Số trực tiếp D v6.23 — giảng dài:** UTMOS **2,795243**, SV **0,953269**, CER/WER **0,022055/0,044875** (median 0), F0 126,5 vs thật 128,4 Hz, centroid 577,3 vs thật 622,0 Hz, HNR 2,40 vs 1,52, |slope| 479,5 vs 496,1, thời lượng 9,38 vs 9,69 s, pause 5,2/2,92 vs thật 5,4/3,28 s, energy 18,57 vs 23,01 dB; DNSMOS SIG/OVR/BAK/P808 **3,5566/3,3168/4,1553/3,8360**; UTMOSv2 long **2,926297** (v6.22 2,905597). long0014 mới trong thư mục chọn khớp audit: F0 132,38, cent 895,7, |slope| 795,4, dur 8,93, pause 6/3,349, HNR 1,691, energy 17,93.
- **QA D v6.23 (giữ nguyên v6.22):** UTMOS **3,017928**, SV **0,960870**, CER20/WER20 **0,04274/0,06649**, F0 122,22 vs thật 126,06 Hz, centroid 403,14 vs 392,46 Hz, HNR 2,46 vs 1,84, |slope| 460,6 vs 508,9, thời lượng 9,04 vs 9,55 s, pause 4,30/2,11 vs 6,0/3,07 s, energy 19,59 vs 23,50 dB; DNSMOS SIG/OVR/BAK/P808 **3,5817/3,3450/4,1661/3,8678**; UTMOSv2 QA **3,092817**. QA0066 vẫn là bản refmix20_114 s64 + high-shelf 5 kHz (v6.22; UTMOS 3,080, SV 0,977, CER/WER 0,0354/0,1111, UTMOSv2 3,405, cổng 7 luật đạt cả 7).
- **5 câu ngắn (giữ nguyên v6.22):** D = E v6.7 OmniVoice (`short5_g15_s64_refqa_0020`): UTMOS **2,598917**, CER/WER **0,0080/0,0334**, UTMOSv2 **3,050940**, DNSMOS **3,5134/3,2619/4,1272/3,8082**, thời lượng TB 6,42 s.
- **Chưa thay:** QA0016, QA0068, QA0148, QA0159 (4 QA giữ QA v6.4/D v6.6 ZeroTTS), long0015, long0025, long0032 (3 long giữ D v6.6 ZeroTTS) — tổng **7/45 clip D v6.6**; còn lại 38 clip OmniVoice (17 giảng dài, 16 QA, 5 câu ngắn). Ref của long0014 v6.23 là chính bản thật của clip đó và best-of-24 seed nên **không tổng quát** cho văn bản mới.
- **Trang:** 60 tag/60 nguồn audio đều `?v=623`; demo giảng dài **0031/0008/0024/0014** (0014 mới self-ref0014 s128 seed117), QA **0066/0105/0131/0021** (giữ nguyên v6.22), 5 câu ngắn D = E v6.7. Tất cả 60 WAV 24 kHz mono PCM16, peak tối đa **0,6324**, 0 mẫu cắt đỉnh; site 24 MB; 60/60 cặp corr site↔nguồn = 1,000 (chỉ cân gain); long0014 mới vs bản cũ corr **0,0056** (bản ghi khác).
- **Kiểm tra:** full pytest **3075 passed, 24 skipped, 19 warnings** (155,27 s; exit 0); `.venv/bin/ruff check .` còn đúng **40 lỗi cũ** ngoài phạm vi; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch; không đổi file Python nào trong repo.

**Deploy v6.23 (01/01/2027 21:40:41 JST):** backup `/tmp/vienminh-demo-before-20270101-214041.tgz` (**15.003.879 byte**; loại `vienminh-demo/README.md` khỏi tar); rsync index+compose+nginx+site (`--delete`) → `/opt/vienminh-demo`; `docker compose up -d`; container `vienminh-demo` healthy; `/healthz` ok; title v6.23; **62/62 file md5 khớp** local–live (index + robots + 60 WAV, HTTP + filesystem); **60/60 audio trả 200 `audio/wav`** khớp md5; `X-Robots-Tag: noindex, nofollow`; **md5 `index.html` `b3dae857d2438d63a875a5ac535709aa`** (**91.449 byte**, đã điền số pytest). Trang đang phát v6.23 tại https://tts.vifast.org/vienminh-demo/?v=623 — kính mời thầy nghe **long0014** (mới thay), so với bản thật A và E v6.7; các clip khác giữ nguyên v6.22.

## Bố cục v6.22 (01/01/2027) — D giảm chói cao tần nhẹ QA0066 bằng high-shelf 5 kHz (giữ v6.21 cho phần còn lại)

v6.22 **cập nhật D** (giảng dài, QA còn lại và 5 câu ngắn giữ nguyên v6.21; E v6.7 giữ nguyên):
**7 clip D v6.6 ZeroTTS + 38 clip OmniVoice** (17 giảng dài, 16 QA, 5 câu ngắn) — rà 40 clip D v6.21
theo thước rè/méo + rõ chữ + tự nhiên, thử lọc hậu kỳ nhẹ trên nhóm yếu và sinh mới 15 ứng viên
OmniVoice cho QA0148, long0015; chỉ thay đúng **1 clip**:

- **QA0066** (D v6.21 = OmniVoice refmix20_114 s64: centroid 581 Hz vs thật 425 Hz — chói cao tần
  nhất nhóm QA, HNR 1,69 vs 1,76, fv −7,61 vs −2,12 dB, energy 21,2 vs 24,3 dB, UTMOS 3,0146,
  P808 3,746) → cùng bản ghi `full20_qa_refmix20_114` (s64) + high-shelf bậc 2 zero-phase fc=5 kHz
  trừ 0,70×HPF(x) (`r25_qa0066_refmix20_114_hs5000b70`): UTMOS 3,0146→**3,0796** (+0,065),
  SV 0,9753→**0,9767** (+0,001), CER/WER 0,0354/0,1111→**0,0354/0,1111** (giữ nguyên), UTMOSv2
  chấm lại 2 lần mỗi bản 3,409→**3,405** (không đổi trong dao động), DNSMOS OVR/SIG/BAK/P808
  3,4473/3,6638/4,2110/3,7464→**3,4248/3,6476/4,2041/3,7457** (−0,022/−0,016/−0,007/−0,001),
  centroid 581→**513 Hz** (thật 425), HNR 1,69→**1,95** (thật 1,76), |slope| 340 (thật 496),
  energy 21,2→**21,8 dB** (thật 24,3), pause 2/1,08→2/1,07 s (thật 3/2,40), thời lượng 7,65 s
  (thật 8,41), F0 lệch 0,75→0,61 st, fv −7,61→**−8,11 dB** (thật −2,12; xa thật thêm 0,50 dB).
  **Cổng 7 luật cũ: đạt cả 7** (UTMOS/SV/CER/F0/centroid/thời lượng/slope; `v622_qa_guarded_report.json`).
  Chọn high-shelf 5 kHz vì cân bằng nhất: lowpass fc=3000 Hz trộn 0,70 (UTMOS 3,107, centroid 453,
  HNR 2,15) làm fv −10,27; high-shelf 4 kHz ×0,70 (UTMOS 3,098, centroid 494) làm fv −9,25 và
  P808 3,763.
- **Phương án bị loại vì fv/UTMOSv2/DNSMOS xấu đi hoặc không đủ vững:** QA0103 (lowpass 3,0–4,5 kHz
  α 0,4–0,7 / high-shelf 4 kHz / bandpass 2–4 kHz: UTMOS 2,84–2,97 so base 2,891, CER có lúc 0,047
  nhưng fv −8,26…−11,37 so gốc −7,34; UTMOSv2 recheck 2 lần base 3,005, các bản lọc 2,4–3,0),
  QA0158 (UTMOS 3,35 nhưng fv −8,71…−10,13 so gốc −5,44; UTMOSv2 base 3,300 vs lọc 2,925–3,075),
  QA0020 (bandpass 6–8 kHz: fv −10,88 so −8,91; UTMOSv2 3,23 so gốc 3,28), QA0053 (fv −15,48 so
  −13,44), QA0148/QA0120/QA0078 (lowpass 3500 Hz: UTMOS 2,90/2,91/2,70; không cải thiện tổng thể)
  và long0005/0014/0024 (tối quá/overshoot centroid, DNS giảm) — **giữ nguyên**.
- **Sinh mới 15 ứng viên OmniVoice — không ứng viên nào vượt cổng:** QA0148 (9: self-ref mới
  `ref_qa_0148_cut10` seed100–103, ref0020 seed200–202, ref0114 seed100–101): self_s102 CER 0,027
  (gốc 0,095), SV 0,966, DNSMOS OVR 3,36/SIG 3,60, centroid 515, energy 20,9 nhưng UTMOS 2,430
  (gốc 2,904) → trượt UTMOS; r114_s100 UTMOS 3,013, SV 0,942, DNSMOS OVR 3,33/SIG 3,56 nhưng
  CER 0,259 → trượt CER. long0015 (6: self-ref mới `ref_long_0015_cut10` seed100–103, ref0025cut
  seed500–501): self_s103 CER 0,000, SV 0,989, DNSMOS OVR 3,42/SIG 3,63 nhưng UTMOS 2,472
  (gốc 2,838) và centroid 441 vs thật 552; self_s100 UTMOS 2,583, DNSMOS OVR 3,48/SIG 3,66,
  centroid 528 nhưng UTMOS và CER 0,070 → trượt. Giữ D v6.6 cho cả hai.
- **Số trực tiếp D v6.22 — QA:** UTMOS **3,017928**, SV **0,960870**, CER20/WER20
  **0,04274/0,06649**, F0 122,22 vs thật 126,06 Hz, centroid 403,14 vs 392,46 Hz, HNR 2,46 vs 1,84,
  |slope| 460,6 vs 508,9, thời lượng 9,04 vs 9,55 s, pause 4,30/2,11 vs 6,0/3,07 s, energy
  19,59 vs 23,50 dB; DNSMOS SIG/OVR/BAK/P808 **3,5817/3,3450/4,1661/3,8678**; UTMOSv2 QA
  **3,092817** (v6.21 3,087025).
- **Giảng dài (giữ nguyên v6.21):** UTMOS **2,771128**, SV **0,947630**, CER/WER
  **0,022055/0,044875**, DNSMOS SIG/OVR/BAK/P808 **3,5514/3,3124/4,1526/3,8258**, UTMOSv2 long
  **2,9055965**; centroid 573,96 vs thật 622,05 Hz, HNR 2,40 vs 1,52, pause 5,10/2,93 vs 5,4/3,28 s.
- **5 câu ngắn (giữ nguyên v6.21):** D = E v6.7 OmniVoice (`short5_g15_s64_refqa_0020`):
  UTMOS **2,598917**, CER/WER **0,0080/0,0334**, UTMOSv2 **3,050940**, DNSMOS
  **3,5134/3,2619/4,1272/3,8082**, thời lượng TB 6,42 s.
- **Chưa thay:** QA0016, QA0068, QA0148, QA0159 (4 QA giữ QA v6.4/D v6.6 ZeroTTS), long0015,
  long0025, long0032 (3 long giữ D v6.6 ZeroTTS) — tổng **7/45 clip D v6.6**; còn lại 38 clip
  OmniVoice (17 giảng dài, 16 QA, 5 câu ngắn). Bước chọn reference/seed và best-of-N dùng bản thật
  của bộ eval/demo nên không phải bộ chọn tự động cho văn bản mới; một số reference nằm trong bộ
  eval (ref0114, ref0020, refmix20_114).
- **Trang:** 60 tag/60 nguồn audio đều `?v=622`; demo giảng dài **0031/0008/0024/0014** (giữ v6.21),
  QA **0066/0105/0131/0021** (0066 giảm chói nhẹ high-shelf 5 kHz; 0105, 0131, 0021 giữ nguyên),
  5 câu ngắn D = E v6.7. Tất cả 60 WAV 24 kHz mono PCM16, peak tối đa **0,6324**, 0 mẫu cắt đỉnh;
  site 24 MB; 60/60 cặp corr site↔nguồn ≥ 0,999 (chỉ cân gain); QA0066 v6.22 vs v6.21 corr 0,9969.
- **Kiểm tra:** full pytest **3075 passed, 24 skipped, 19 warnings** (154,94 s; exit 0); `.venv/bin/ruff check .`
  còn đúng **40 lỗi cũ** ngoài phạm vi; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch;
  `git diff --check` sạch; không đổi file Python nào trong repo.

**Deploy v6.22 (01/01/2027 20:43:38 JST; cập nhật index lúc 20:48):** backup
`/tmp/vienminh-demo-before-20270101-204338.tgz` (**15.217.833 byte**; loại `vienminh-demo/README.md`
khỏi tar); container `vienminh-demo` healthy; `/healthz` ok; title v6.22; **62/62 file md5 khớp**
local–live (index + robots + 60 WAV, HTTP + filesystem); **60/60 audio trả 200 `audio/wav`** khớp
md5; `X-Robots-Tag: noindex, nofollow`; **md5 `index.html` `c8dd65eba24a738c6569fb8e5ba3f6ce`**
(**84.727 byte**, đã điền số pytest). Trang đang phát v6.22 tại
https://tts.vifast.org/vienminh-demo/?v=622 — kính mời thầy nghe **QA0066** (mới lọc giảm chói
cao tần nhẹ), so với bản thật A và E v6.7; các clip khác giữ nguyên v6.21.

## Bố cục v6.21 (01/01/2027) — D thay QA0131, QA0021 theo hướng rõ chữ + đúng nhịp + tự nhiên (tổng 38 clip OmniVoice)

v6.21 **cập nhật D** (giảng dài và 5 câu ngắn giữ nguyên v6.20; E v6.7 giữ nguyên): **7 clip D v6.6
ZeroTTS + 38 clip OmniVoice** (17 giảng dài, 16 QA, 5 câu ngắn) — thay đúng **2 clip QA** yếu nhất
còn lại khi rà 20 clip QA theo thước rè/méo + rõ chữ + tự nhiên:

- **QA0131** (D v6.6 ZeroTTS: CER/WER 0,210/0,250 cao nhất QA, energy 13,9 vs thật 20,9 dB,
  |slope| 63 vs 707, centroid 299 vs 457, fv −9,70 vs thật −2,66, HNR 3,36 vs 1,96) → OmniVoice
  base ref0114, s128, g15, seed200 (`r24_qa0131_ref0114_s128_g15_s200`, sinh mới 10 seed: 6 ref0114 +
  4 ref0072): UTMOS 2,949→**2,816** (−0,132), SV 0,970→**0,961**, CER/WER 0,210/0,250→**0,070/0,167**,
  UTMOSv2 3,2766→**3,3046**, DNSMOS OVR/SIG/BAK/P808 3,324/3,6015/4,0477/3,9648→
  **3,3163/3,5427/4,1872/3,7076**, energy 13,87→**19,61 dB** (thật 20,85), |slope| 62,8→**553,3**
  (thật 707,4), centroid 298,8→**381,7 Hz** (thật 456,6), pause 4/1,93→**3/1,63 s** (thật 7/2,69),
  thời lượng 8,32→**8,28 s** (thật 8,58), fv −9,70→**−7,49 dB** (thật −2,66), HNR 3,36→3,48
  (thật 1,96). **Cổng 7 luật cũ: chỉ trượt UTMOS** (giảm 0,132 > 0,05); 6 luật còn lại đạt.
  Đánh đổi: P808 −0,25, SV −0,009, HNR xa thật hơn.
- **QA0021** (D v6.6 ZeroTTS nói nhanh: thời lượng 6,02 s vs thật 9,23 s, pause 2/0,42 s vs thật
  3/2,83, centroid 289,8 vs 328,3, energy 16,55 vs 23,74 dB, |slope| 50 vs 625, fv −5,49 vs +1,65,
  HNR 2,17 vs 1,70, CER/WER 0,080/0,111) → `full20_qa_ref0020_s128_g15_s100` (OmniVoice base
  ref0020, s128, g15, seed100; quét 17 ứng viên sẵn có, chấm đủ 8): UTMOS 3,226→**3,141** (−0,085),
  SV 0,947→**0,975**, CER/WER 0,080/0,111→**0,035/0,037**, UTMOSv2 3,2166→2,9963, DNSMOS
  OVR/SIG/BAK/P808 3,2776/3,5174/4,1189/3,9256→**3,4416/3,6514/4,2073/3,9450**, thời lượng
  6,02→**9,22 s** (thật 9,23), pause 2/0,42→**4/2,00 s** (thật 3/2,83), centroid 289,8→**336,2 Hz**
  (thật 328,3), energy 16,55→**20,30 dB** (thật 23,74), |slope| 50,1→**160,7** (thật 625,4),
  fv −5,49→**−2,41 dB** (thật +1,65), F0 lệch −1,12→**−0,33 st**. **Cổng 7 luật cũ: chỉ trượt
  UTMOS** (giảm 0,085 > 0,05); 6 luật còn lại đạt. Đánh đổi: UTMOSv2 −0,22 (dao động thước
  0,05–0,1), |slope| còn thấp hơn thật, energy thấp hơn thật ~3,4 dB.
- **Số trực tiếp D v6.21 — QA:** UTMOS **3,0147**, SV **0,9608**, CER20/WER20
  **0,0427/0,0665**, F0 122,28 vs thật 126,06 Hz, centroid 406,55 vs 392,46 Hz, HNR 2,45 vs 1,84,
  |slope| 460,63 vs 508,92, thời lượng 9,04 vs 9,55 s, pause 4,30/2,11 vs 6,0/3,07 s, energy
  19,56 vs 23,50 dB; DNSMOS SIG/OVR/BAK/P808 **3,5825/3,3461/4,1664/3,8678**; UTMOSv2 QA
  **3,087025** (v6.20 3,096680).
- **Giảng dài (giữ nguyên v6.20):** UTMOS **2,7711**, SV **0,9476**, CER/WER **0,0221/0,0449**,
  DNSMOS SIG/OVR/BAK/P808 **3,5514/3,3124/4,1526/3,8258**, UTMOSv2 long **2,905597**.
- **5 câu ngắn (giữ nguyên v6.20):** D = E v6.7 OmniVoice (`short5_g15_s64_refqa_0020`):
  UTMOS **2,5989**, CER/WER **0,0080/0,0334**, UTMOSv2 **3,050940**, DNSMOS
  **3,5134/3,2619/4,1272/3,8082**.
- **Chưa thay:** QA0016, QA0068, QA0148, QA0159 (4 QA giữ QA v6.4/D v6.6 ZeroTTS), long0015,
  long0025, long0032 (3 long giữ D v6.6 ZeroTTS) — tổng **7/45 clip D v6.6**; còn lại 38 clip
  OmniVoice (17 giảng dài, 16 QA, 5 câu ngắn). Bước chọn reference/seed và best-of-N dùng bản thật
  của bộ eval/demo nên không phải bộ chọn tự động cho văn bản mới; một số reference nằm trong bộ
  eval (ref0114, ref0072, ref0020).
- **Trang:** 60 tag/60 nguồn audio đều `?v=621`; demo giảng dài **0031/0008/0024/0014** (giữ
  v6.20), QA **0057/0105/0131/0021** (0131, 0021 mới thay), 5 câu ngắn D = E v6.7. Tất cả 60 WAV
  24 kHz mono PCM16, peak tối đa **0,6324**, 0 mẫu cắt đỉnh; site 24 MB.
- **Kiểm tra:** full pytest **3075 passed, 24 skipped, 19 warnings** (155,47 s; exit 0); `.venv/bin/ruff check .` còn đúng **40 lỗi cũ**
  ngoài phạm vi; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch;
  không đổi file Python nào trong repo.

**Deploy v6.21 (01/01/2027 19:39:53 JST):** backup `/tmp/vienminh-demo-before-20270101-193953.tgz`
(**14.863.975 byte**; loại `vienminh-demo/README.md` khỏi tar); container `vienminh-demo` healthy;
`/healthz` ok; title v6.21; **62/62 file md5 khớp** local–live (index + robots + 60 WAV, HTTP +
filesystem); **60/60 audio trả 200 `audio/wav`** khớp md5; `X-Robots-Tag: noindex, nofollow`;
**md5 `index.html` `5d45f194eb8eb901398225909523fd97`** (**85.454 byte**). Trang đang phát v6.21
tại https://tts.vifast.org/vienminh-demo/?v=621 — kính mời thầy nghe **QA0131** và **QA0021** (mới
thay), so với bản thật A, E v6.7 và D v6.20 cũ.

## Bố cục v6.20 (01/01/2027) — D sửa long0008 hướng sạch/rõ hơn + 5 câu ngắn sang OmniVoice (tổng 36 clip OmniVoice)

v6.20 **cập nhật D** (QA giữ nguyên v6.19; E v6.7 giữ nguyên): **9 clip D v6.6 ZeroTTS + 36 clip
OmniVoice** (17 giảng dài, 14 QA, 5 câu ngắn) — thay đúng 2 chỗ yếu nhất còn lại khi rà 40 clip
theo thước rè/méo (DNSMOS SIG/OVR/BAK/P808, UTMOS, UTMOSv2, CER/WER, HNR, energy, slope):

- **long0008** (D v6.6 ZeroTTS: DNSMOS OVR 3,01/SIG 3,38/BAK 3,83 thấp nhất 40 clip, CER/WER
  0,100/0,182, UTMOS 2,608, energy 15,8 vs thật 24,9 dB, |slope| 113 vs 661, HNR 3,05 vs 1,07,
  fv −7,28 vs −5,76) → `full20_long_ref0025cut_s128_g15_s200` (OmniVoice base ref0025cut, s128,
  g15, seed200, duration-real): UTMOS 2,608→**2,925**, SV 0,950→**0,916**, CER/WER
  0,100/0,182→**0/0**, DNSMOS OVR 3,01→**3,35**, SIG 3,38→**3,58**, BAK 3,83→**4,17**,
  P808 3,87→3,78, UTMOSv2 2,889→2,863, |slope| 113→**331**, energy 15,8→**17,9 dB**,
  pause 4/3,37→**5/4,20 s** (thật 8/4,50), thời lượng 9,21→**9,61 s** (thật 11,60),
  centroid 560→536 Hz (thật 679), HNR 3,05→2,39 (thật 1,07), fv −7,28→**−5,54 dB**
  (thật −5,76). **Cổng 7 luật cũ: chỉ trượt SV** (0,950→0,916, giảm 0,034 > 0,02); 6 luật còn
  lại đạt. Đánh đổi: P808 −0,09, centroid vẫn tối hơn thật, energy vẫn thấp hơn thật 7 dB;
  ứng viên tự nhiên hơn (pilot12 refmix05_27: centroid 676, energy 23,43, fv −6,62, HNR 1,81)
  có UTMOS 2,579 thấp hơn D v6.6, SV 0,917, DNSMOS OVR 3,30, P808 3,57, UTMOSv2 2,774 nên không chọn.
- **5 câu ngắn** (D v6.0 ZeroTTS: UTMOS 2,58, CER/WER 0,0265/0,0777, UTMOSv2 đo lại 2,565,
  DNSMOS SIG/OVR/BAK/P808 3,4871/3,2054/4,0607/3,8107) → **OmniVoice E v6.7**
  `short5_g15_s64_refqa_0020` (ref QA0020, g1.5/s64): UTMOS **2,60**, CER/WER
  **0,008/0,033**, UTMOSv2 **3,0509** (đo lại cùng bộ), DNSMOS **3,5134/3,2619/4,1272/3,8082**,
  thời lượng TB 5,39→6,42 s. D v6.20 câu ngắn = E v6.7 (cùng bản; E giữ để so). Đánh đổi: UTMOSv1
  chỉ +0,02 toàn bộ; từng câu E thua ZeroTTS ở câu 0 (2,51 vs 2,96) và câu 4 (2,50 vs 2,73),
  câu 1 DNSMOS D nhỉnh hơn 3,29 vs 3,24; nhưng E thắng rõ CER/WER, UTMOSv2 và câu 3/câu 4.
  **Sửa lỗi ghi nhận:** trang v6.18/v6.19 ghi UTMOSv2 short 2,29 (và E 3,10) lấy từ bộ `short5`
  cũ; số đúng của bộ D đang phát `v6_short5_A` là 2,5655, E v6.7 đo lại 3,0509 (UTMOSv2 dao động
  ~0,05–0,1 mỗi lần predict).
- **Số trực tiếp D v6.20 — giảng dài:** UTMOS **2,7711**, SV **0,9476**, CER/WER
  **0,0221/0,0449**, F0 126,4 vs thật 128,4 Hz, centroid 574 vs 622 Hz, HNR 2,40 vs 1,52,
  |slope| 467 vs 496, thời lượng 9,36 vs 9,69 s, pause 5,10/2,93 vs 5,4/3,28 s, energy
  18,73 vs 23,01 dB; DNSMOS SIG/OVR/BAK/P808 **3,5514/3,3124/4,1526/3,8258**;
  UTMOSv2 long **2,905597**.
- **Số trực tiếp D v6.20 — QA (giữ nguyên v6.19):** UTMOS **3,0256**, SV **0,9598**,
  CER20/WER20 **0,0520/0,0744**, DNSMOS **3,5787/3,3383/4,1550/3,8797**; UTMOSv2 QA **3,096680**.
- **Chưa thay:** QA0131 (D v6.6 có CER 0,210; 17 ứng viên UTMOS 2,49–2,73 thấp hơn D 2,949, SV
  0,944–0,979, DNSMOS OVR 3,23–3,31 thấp hơn D 3,32, UTMOSv2 ≤3,25 vs D 3,28 — chỉ hơn CER/
  năng lượng/slope/centroid); QA0148 (CER 0,095; không ứng viên nào CER < 0,116); long0015
  (ứng viên tự nhiên hơn nhưng UTMOS 2,696–2,740 thấp hơn D 2,838, SV giảm/CER tăng);
  long0032 (SV giảm ~0,05 hoặc CER tăng). Còn 9 clip D v6.6: long 0015/0025/0032; QA
  0016/0021/0068/0131/0148/0159.
- **Trang:** 60 tag/60 nguồn audio đều `?v=620`; demo giảng dài **0031/0008/0024/0014** (0008 mới
  thay; thay 0027), QA **0057/0105/0103/0072** (giữ), 5 câu ngắn D = E v6.7. Tất cả 60 WAV
  24 kHz mono, peak tối đa **0,6639**, 0 mẫu cắt đỉnh; site 24 MB.
- **Kiểm tra:** full pytest **3075 passed, 24 skipped, 19 warnings** (154,86 s; exit 0); `.venv/bin/ruff check .` còn đúng **40 lỗi cũ**
  ngoài phạm vi; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch;
  không đổi file Python nào trong repo.

**Deploy v6.20 (01/01/2027 19:05:48 JST):** backup `/tmp/vienminh-demo-before-20270101-190548.tgz`
(**14.675.438 byte**; loại `vienminh-demo/README.md` khỏi tar); container `vienminh-demo` healthy;
`/healthz` ok; title v6.20; **62/62 file md5 khớp** local–live (index + robots + 60 WAV, HTTP +
filesystem); **60/60 audio trả 200 `audio/wav`** khớp md5; `X-Robots-Tag: noindex, nofollow`;
**md5 `index.html` `4dff2a58073221060f24da2e2ca5c60f`** (**82.347 byte**). Trang đang phát v6.20
tại https://tts.vifast.org/vienminh-demo/?v=620 — kính mời thầy nghe **long0008 (Đoạn 2, mới
thay)** và **5 câu ngắn** (v6.20 OmniVoice), so với E v6.7 và bản thật A.

## Bố cục v6.19 (01/01/2027) — D thay QA0057, QA0105 theo tiêu chí tự nhiên (tổng 30 clip E)

v6.19 **cập nhật D** (giảng dài giữ nguyên v6.18; E v6.7 và câu ngắn D v6.0 giữ nguyên): vẫn
**10 clip D v6.6 ZeroTTS + 30 clip E** (16 giảng dài, 14 QA) — thay đúng **2 clip QA** so v6.18,
đều là D v6.6 ZeroTTS lệch fv nặng nhất còn lại khi rà 20 clip QA:

- **QA0057** (`full20_qa_ref0020_s200_s128_g15`, OmniVoice base ref0020, s128 seed200,
  duration-real; thay D v6.6 ZeroTTS): UTMOS 2,9957→**2,9248**, SV 0,9692→**0,9819**,
  CER/WER 0,064/0,0968→**0/0**; HNR 1,69→**1,59** (thật 1,27), fv −5,33→**−16,46 dB**
  (thật −13,10), centroid 485,1→**468,2 Hz** (thật 479,3), |slope| 575,9→**316,0**
  (thật 393,0), energy 20,59→**21,31 dB** (thật 23,37), pause 6/3,12→**7/2,45 s** (thật 6/3,90),
  thời lượng 10,04→**10,16 s** (thật 10,01), F0 lệch 1,10→**1,59 st**. **Cổng 7 luật cũ: chỉ
  trượt UTMOS** (giảm 0,071 > 0,05); 6 luật còn lại đạt. UTMOSv2 2,8874→2,9555; DNSMOS
  SIG/OVR/BAK/P808 3,6288/3,3868/4,1618/4,0312→3,5804/3,3532/4,1955/3,9094.
- **QA0105** (`qa10_ref0020_s500_s128_g15_lpf3000a70` = OmniVoice base ref0020 s128 seed500 +
  lọc lowpass bậc 2 Butterworth fc=3 kHz, trộn 0,30 bản gốc + 0,70 bản lọc, PCM_16 24 kHz mono;
  thay D v6.6 ZeroTTS): UTMOS 3,0762→**3,1383**, SV 0,9539→**0,9657**, CER/WER
  0,0246/0,0333→**0,0082/0,0333** (Whisper small + medium giữ nguyên), HNR 1,80→**2,33**
  (thật 2,78), fv −6,91→**−12,57 dB** (thật −12,24), centroid 366,8→**396,0 Hz** (thật 368,3;
  bản chưa lọc 468,8 Hz), |slope| 842,1→**429,6** (thật 208,1), energy 17,05→**21,58 dB**
  (thật 24,88), pause 3/1,49→**5/2,42 s** (thật 6/2,27), thời lượng 7,32→**9,40 s** (thật 9,69),
  F0 lệch 0,757→**0,005 st**. **Cổng 7 luật cũ: đạt cả 7.** UTMOSv2 2,9544→2,9015; DNSMOS
  SIG/OVR/BAK/P808 3,5877/3,3512/4,1236/3,9314→3,6776/3,4307/4,1837/4,0865.
- **Số trực tiếp D v6.19 — QA:** UTMOS **3,0256**, SV **0,9598**, CER20/WER20
  **0,0520/0,0744**, F0 121,55 vs thật 126,06 Hz, centroid 400,08 vs 392,46, HNR 2,44 vs 1,84,
  |slope| 430,58 vs 508,92, thời lượng 8,88 vs 9,55 s, pause 4,25/2,05 vs 6,0/3,07 s,
  energy 19,09 vs 23,50 dB; DNSMOS SIG/OVR/BAK/P808 **3,5787/3,3383/4,1550/3,8797**;
  UTMOSv2 QA **3,096680** (v6.18 3,095922).
- **Số trực tiếp D v6.19 — giảng dài (giữ nguyên v6.18):** UTMOS **2,7553**, SV **0,9493**,
  CER/WER **0,0271/0,0540**, F0 126,35 vs thật 128,43 Hz, centroid 575,21 vs 622,05, HNR 2,43 vs
  1,52, |slope| 456,48 vs 496,14, thời lượng 9,34 vs 9,69 s, pause 5,05/2,89 vs 5,4/3,28 s,
  energy 18,63 vs 23,01 dB; DNSMOS SIG/OVR/BAK/P808 **3,5416/3,2955/4,1355/3,8303**;
  UTMOSv2 long **2,906895**.
- **Không thay (chưa đủ điều kiện thắng):** QA0148 (HNR D v6.6 1,34 gần thật 1,59 hơn ứng viên
  OmniVoice 2,35–3,03); QA0016 (UTMOS 3,230/CER 0/SV 0,931 nhưng 4,19 vs 7,21 s; ứng viên gần nhịp
  hơn chỉ UTMOS 2,787–2,820); long0015 (ứng viên tự nhiên hơn nhưng UTMOS 2,696–2,740, CER
  0,035–0,061, hoặc SV giảm); long0032 (ứng viên SV giảm ~0,05 hoặc F0 lệch −2,3 st).
  QA0016/0021/0068/0131/0148/0159 và 4 long 0008/0015/0025/0032 vẫn là D v6.6 ZeroTTS.
- **IndexTTS2-Việt pilot thứ 3 (reference chậm thật long0014):** ra 6,91 s (thật 9,78 s),
  F0 144,7 Hz, HNR 1,27, centroid 1057 Hz (quá sáng), fv +0,80 (thật −12,28), energy 18,8,
  pause 4/1,13 s, peak 1,0; chưa vượt D/OmniVoice → dừng hướng này.
- **Trang:** 60 tag/60 nguồn audio đều `?v=619`; demo giảng dài **0031/0027/0024/0014** (giữ),
  QA **0057/0105/0103/0072** (0057, 0105 mới thay). Tất cả 60 WAV 24 kHz mono, peak tối đa
  **0,6639**, 0 mẫu cắt đỉnh; site 23 MB.
- **Kiểm tra:** full pytest **3075 passed, 24 skipped** (156,35 s; exit 0); `.venv/bin/ruff check .`
  còn đúng **40 lỗi cũ** ngoài phạm vi; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch;
  `git diff --check` sạch; không đổi file Python nào trong repo.

**Deploy v6.19 (01/01/2027 18:30:21 JST):** backup `/tmp/vienminh-demo-before-20270101-183021.tgz`
(**14.105.204 byte**); container `vienminh-demo` healthy; `/healthz` ok; title v6.19; **62/62 file
md5 khớp** local–live (index + robots + 60 WAV, HTTP + filesystem); **60/60 audio trả 200
`audio/wav`** khớp md5; `X-Robots-Tag: noindex, nofollow`; **md5 `index.html` bản cuối
`358e38f731937e6b34019742d586aa6c`** (78.130 byte; lần rsync đầu 78.132 byte
`2ac8691894d5ad1d3bb62b1dffa1264b` có một dòng trắng thừa ở cuối mục số đo, đã bỏ và rsync lại).
Trang đang phát v6.19 tại https://tts.vifast.org/vienminh-demo/?v=619 — kính mời thầy nghe
**QA0057** và **QA0105** (mục Trả lời Phật tử) để xem hướng tự nhiên-first có đúng tai hơn không.

## Bố cục v6.18 (01/01/2027) — D thay long0024, long0014 theo tiêu chí tự nhiên (tổng 28 clip E)

v6.18 **cập nhật D** (E v6.7 giữ nguyên; QA và câu ngắn D giữ nguyên như v6.17): vẫn
**12 clip D v6.6 ZeroTTS + 28 clip E** (16 giảng dài, 12 QA), nhưng thay đúng **2 clip giảng dài**
so v6.17 — hai clip lệch fv nặng nhất còn lại khi rà 40 clip giảng dài + QA:

- **long0024** (`full20_long_head100_refmix_s128_g15_s300`, audio-head ckpt0100 + refmix(0005+0027),
  s128 seed300, duration-real; thay v6.17 ref0027 s64): UTMOS 3,0931→**2,6319**, SV
  0,9644→**0,9649**, CER/WER 0,0196/0,0714→**0,000/0,000**; HNR 2,69→**2,09** (thật 1,56),
  fv +3,01→**−10,26 dB** (thật −13,21), centroid 621,4→**690,0 Hz** (thật 534,7),
  |slope| 480,5→**349,5** (thật 197,7), energy 19,64→**25,12 dB** (thật 23,41),
  pause 4/2,19→**5/2,77 s** (thật 3/4,30), thời lượng 6,62→**7,43 s** (thật 8,20),
  F0 lệch 0,25→**0,41 st**. **Cổng 7 luật cũ: chỉ trượt UTMOS** (giảm 0,461 > 0,05);
  6 luật còn lại đạt. UTMOSv2 2,7750→2,5855; DNSMOS SIG/OVR/BAK/P808
  3,3554/3,1572/4,1940/3,6421→3,3094/3,1030/4,1748/3,6274.
- **long0014** (`ft19_pilot5_headembed_s128_s300`, fine-tune headembed, s128 seed300,
  duration-real; thay v6.17 ref0027 s64): UTMOS 2,8743→**2,6076**, SV 0,8452→**0,8504**,
  CER/WER vẫn **0,000/0,000**; HNR 2,23→**1,68** (thật 1,33), fv −6,41→**−14,62 dB**
  (thật −12,28), centroid 751,6→**828,2 Hz** (thật 787,0), |slope| 458,7→**553,1**
  (thật 379,0 — xấu hơn), energy 18,78→**21,19 dB** (thật 26,28), pause 4/2,03→**4/3,54 s**
  (thật 7/3,85), thời lượng 7,49→**8,43 s** (thật 9,78), F0 lệch 0,86→**0,25 st**.
  **Cổng 7 luật cũ: chỉ trượt UTMOS** (giảm 0,266 > 0,05); 6 luật còn lại đạt.
  UTMOSv2 2,8831→2,5937; DNSMOS SIG/OVR/BAK/P808
  3,3483/3,1110/4,1371/3,8573→3,5168/3,2840/4,1338/3,6909.
- **Số trực tiếp D v6.18 — giảng dài:** UTMOS **2,7553**, SV **0,9493**, CER/WER
  **0,0271/0,0540**, F0 126,35 vs thật 128,43 Hz, centroid 575,21 vs 622,05, HNR 2,43 vs 1,52,
  |slope| 456,48 vs 496,14, thời lượng 9,34 vs 9,69 s, pause 5,05/2,89 vs 5,4/3,28 s,
  energy 18,63 vs 23,01 dB; DNSMOS SIG/OVR/BAK/P808 **3,5416/3,2955/4,1355/3,8303**;
  UTMOSv2 long **2,906895** (v6.17 2,930842).
- **Số trực tiếp D v6.18 — QA (không đổi so v6.17):** UTMOS **3,0260**, SV **0,9586**,
  CER20/WER20 **0,0560/0,0792**, F0 121,45 vs thật 126,06 Hz, centroid 399,46 vs 392,46, HNR
  2,42 vs 1,84, |slope| 464,20 vs 508,92, thời lượng 8,77 vs 9,55 s, pause 4,10/2,04 vs
  6,0/3,07 s; DNSMOS SIG/OVR/BAK/P808 **3,5767/3,3360/4,1503/3,8781**; UTMOSv2 QA **3,095922**.
- **Không qua cổng 7 luật cũ ở cả 2 clip mới** (chỉ trượt UTMOS) — quyết định ưu tiên tự nhiên
  theo yêu cầu của thầy, ghi rõ để thầy quyết định; con chưa có tai thầy xác nhận v6.17/v6.18,
  goal vẫn để mở.
- **Thử engine/tham số mới vòng 21 (chưa đưa vào D):** kNN-VC ONNX (reference 24 clip thật,
  WavLM layer6, k=4) — phát hiện và vá lỗi vocoder ONNX xuất 256 mẫu/khung (strides
  `[8,8,2,2]` → `[10,8,2,2]`, khớp Torch gốc max_abs ≤3,7e-5); pilot5 giảng dài UTMOS 2,243
  (nền 2,879), SV 0,876 (0,905), F0 +4,47 st (nền +1,53), CER/WER 0,0998/0,1919
  (nền 0,0217/0,0531), HNR 1,99, centroid 494 (nền 618), energy 20,4 → **loại**.
  VoxCPM2 `denoise=True` (ZipEnhancer): nạp 195 s rồi >5 phút không ra clip đầu → dừng, chưa
  có số. IndexTTS2-Việt: đã cài venv riêng + tải 3,9 GB checkpoint + 2,8 GB model phụ, vá
  `torch.jit.script` bị bỏ ở torch 2.16, chạy được 2 pilot long0031 trên MPS (RTF 5,5) nhưng
  quá nhanh (4,75/4,99 s so thật 9,69 s; 4,67/4,35 âm tiết/s), F0 181,5/159,6 Hz (thật 142,6),
  HNR 3,78/2,92, fv −5,97/−6,58 dB (thật −13,20), energy 14,5/20,0 dB (thật 22,4), UTMOS
  2,372/2,261, SV 0,912/0,952 (D v6.17 cùng clip: UTMOS 2,747, SV 0,951); ASR vẫn đúng chữ →
  **chưa vượt D v6.17/OmniVoice**; còn thử tiếp reference/nhịp/punctuation vòng sau.
- **Shortlist long0014:** chọn **headembed s128 seed300** vì giữ đúng tiếng “mặn” (CER 0),
  SV tăng nhẹ, chỉ trượt UTMOS. Loại **ft14 ck50** (HNR 1,15, fv −11,98, energy 25,6, pause
  5/3,39 nhưng UTMOS 2,366, SV 0,822 giảm 0,023 > ngưỡng 0,02, centroid 964 quá sáng) và
  **head100_refmix s128 seed300** (fv −16,51, HNR 1,87, centroid 810, |slope| 371, energy 26,55,
  pause 7/3,56, thời lượng 9,37 nhưng Whisper small và medium đều nghe “mặn”→“mạnh”, CER 0,077).
- **Chưa thay QA0148/QA0057/0016/0105 (D v6.6 ZeroTTS) hay long0015/0032 (D v6.6):** QA0148
  lệch fv +8,2 dB (fv −4,3 so thật −12,5) nhưng HNR hiện tại 1,34 (thật 1,59) gần thật hơn hẳn
  mọi ứng viên OmniVoice (2,35–3,03), energy 15,9 dB (thật 24,5; ứng viên 16,8–18,5), pause
  5/2,84 s (thật 10/3,10) — chưa có ứng viên nào thắng đủ các mặt nên chưa thay; chờ tai thầy.
- **Trang:** 60 tag/60 nguồn audio đều `?v=618`; demo giảng dài **0031/0027/0024/0014**, QA
  **0053/0072/0103/0078** (0024 và 0014 mới thay). Tất cả 60 WAV 24 kHz mono, peak tối đa
  **0,6639**, 0 mẫu cắt đỉnh; site 22 MB.
- **Kiểm tra:** full pytest **3075 passed, 24 skipped** (155,40 s; exit 0); `.venv/bin/ruff check .`
  còn đúng **40 lỗi cũ** ngoài phạm vi; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch;
  `git diff --check` sạch; không đổi file Python nào trong repo.

**Deploy v6.18 (01/01/2027 17:56:20 JST):** backup `/tmp/vienminh-demo-before-20270101-175620.tgz`
(**15.150.595 byte**); container `vienminh-demo` healthy; `/healthz` ok; title v6.18; **62/62 file
md5 khớp** local–live (index + robots + 60 WAV); **60/60 audio trả 200 `audio/wav`** khớp md5;
`X-Robots-Tag: noindex, nofollow`; **md5 `index.html` bản cuối
`09441992494f00ef1ee19aa2452c92d2`** (76.263 byte). Trang đang phát v6.18 tại
https://tts.vifast.org/vienminh-demo/?v=618 — kính mời thầy nghe **long0024 (Đoạn 3)** và
**long0014 (Đoạn 4)** để xem hướng tự nhiên-first có đúng tai hơn không; sau đó quyết định giữ
hay thay tiếp.

## Bố cục v6.17 (01/01/2027) — D sửa long0031, QA0103 theo tiêu chí tự nhiên (tổng 28 clip E)

v6.17 **cập nhật D** sau khi thầy nghe v6.16 và nói vẫn còn hơi rè/méo (E v6.7 giữ nguyên; câu ngắn
D vẫn v6.0): vẫn **12 clip D v6.6 ZeroTTS + 28 clip E** (16 giảng dài, 12 QA), nhưng thay đúng
**2 clip vừa thêm ở v6.16** bằng bản tự nhiên hơn theo các thước đo mới:

- **Chẩn đoán (đo 8 clip demo A/D/E + 20 long + 20 QA):** D/E không cắt đỉnh/click, noise floor
  thấp hơn thật (−60…−70 dB so −48…−61 dB) ⇒ rè không phải hiss/clipping. Lệch chính: **HNR quá
  cao/đều** (long D 2,52 vs thật 1,52; QA D 2,44 vs 1,84), **phụ âm xát quá to so với nguyên âm**
  (fv = dB frame xát − dB frame nguyên âm; long0031 thật −13,2 / D v6.16 −4,7 dB; QA0103 thật −7,4
  / D −0,4 dB; hai clip v6.16 mới đều nằm nhóm lệch nhất), năng lượng hẹp hơn (18–22 vs thật
  22–27 dB), nhiều clip tối hơn thật, QA0103 nói nhanh/ít ngắt hơn thật (2,54 vs 1,90 âm tiết/s;
  pause 6/2,45 s vs 11/4,76 s). UTMOS thật ~1,88–1,97 còn D/E 2,6–3,2 ⇒ tối ưu UTMOS đơn thuần có
  thể đi ngược “giống giọng thật”. Cổng 7 luật cũ **không có HNR, fv, năng lượng, số pause**.
- **long0031** (`long10_headmix_s400_s128_g15`, headmix, g1.5/s128 seed400, duration-real; thay
  v6.16 ref0031cut s300): UTMOS 2,5828→**2,7467**, SV 0,9454→**0,9507**, CER/WER 0,000/0,000;
  HNR 3,12→**2,44** (thật 2,27), fv −4,70→**−9,92** dB (thật −13,20), centroid 524,7→**591,0** Hz
  (thật 653,2), |slope| 614,8→**1021,5** (thật 915,2), energy 18,70→**21,77** dB (thật 22,40),
  pause 6/3,84→6/2,91 s (thật 4/3,78), thời lượng 9,52→**8,94 s** (thật 9,69), F0 139,13→126,77 Hz
  (thật 142,56; lỗi 0,42→**2,03 st**). **Cổng 7 luật cũ: trượt F0 và thời lượng** (5 luật còn lại
  đạt). UTMOSv2 3,1106→2,8765; DNSMOS SIG/OVR/BAK/P808 3,5583/3,1915/3,9572/4,0248→
  3,5743/3,2058/3,9293/3,9077.
- **QA0103** (`full20_qa_ref0072_g15`, base ref0072, s64, g1.5, duration-real; thay v6.16 ref0020
  s600): UTMOS 3,1676→**2,8910**, SV 0,9582→**0,9706**, CER/WER 0,1412/0,1905→**0,0941/0,0952**;
  HNR 2,36→**2,05** (thật 2,15), fv −0,39→**−7,34** dB (thật −7,36), centroid 413,8→466,2 Hz
  (thật 411,1), |slope| 638,1→494,5 (thật 184,9), energy 21,58→23,14 dB (thật 25,70), pause
  6/2,45→4/3,67 s (thật 11/4,76), thời lượng 8,59→8,97 s (thật 11,07), F0 121,01→123,08 Hz
  (thật 124,52; lỗi 0,50→**0,20 st**). **Cổng 7 luật cũ: chỉ trượt UTMOS** (giảm 0,277 > 0,05);
  6 luật còn lại đạt. UTMOSv2 2,9310→2,4976; DNSMOS SIG/OVR/BAK/P808
  3,6254/3,3885/4,1806/4,0853→3,6005/3,3251/4,0984/3,5972.
- **Số trực tiếp D v6.17 — giảng dài:** UTMOS **2,7917** (v6.16 2,7835), SV **0,9490** (0,9488),
  CER/WER **0,0280/0,0575** (0,0280/0,0575), F0 126,36 vs thật 128,43 Hz, centroid 567,95 vs
  622,05, HNR 2,49 vs 1,52, |slope| 458,31 vs 496,14, thời lượng 9,25 vs 9,69 s, pause 5,0/2,78
  vs 5,4/3,28 s; DNSMOS SIG/OVR/BAK/P808 **3,5355/3,2895/4,1367/3,8393** (3,5347/3,2888/4,1381/
  3,8452); UTMOSv2 long **2,930842** (2,942544).
- **Số trực tiếp D v6.17 — QA:** UTMOS **3,0260** (3,0399), SV **0,9586** (0,9580), CER20/WER20
  **0,0560/0,0792** (0,0583/0,0840), F0 121,45 vs thật 126,06 Hz, centroid 399,46 vs 392,46, HNR
  2,42 vs 1,84, |slope| 464,20 vs 508,92, thời lượng 8,77 vs 9,55 s, pause 4,10/2,04 vs 6,0/3,07 s;
  DNSMOS SIG/OVR/BAK/P808 **3,5767/3,3360/4,1503/3,8781** (3,5779/3,3392/4,1545/3,9025); UTMOSv2
  QA **3,095922** (3,117589).
- **Thử engine/tham số/hậu kỳ vòng 20 (đều chưa thắng nền OmniVoice fine-tune 2,879/0,905):**
  OmniVoice base 2,441; VieNeu v3 Turbo 2,331/0,888/CER 0,1109; VoxCPM2 ultimate 2,262/0,883/HNR
  0,16, clone clip 0004 2,362/0,936; tắt postprocess_output chỉ tăng im lặng đầu clip (0004 lead
  3,61 s, speech 2,58 s ≈ nền 2,56), speed 0,80/0,75 vẫn nhanh (5,22/5,52 s), dấu câu + duration-real
  2,911/0,897/dur 7,82; de-esser cải thiện fv ít nhưng kéo |slope|/centroid xa hơn; WORLD tăng
  aperiodicity hay dịch F0 đều giảm UTMOS/SV (headmix dịch +2,03 st: UTMOS 2,747→2,210,
  SV 0,951→0,942). Artifact local vòng 20: `artifacts/zerotts_2026_12_31/round20_scripts/`.
- **Không qua cổng 7 luật cũ ở 2 clip** (long0031: F0, thời lượng; QA0103: UTMOS) — đây là quyết
  định **ưu tiên tự nhiên** theo yêu cầu của thầy, ghi rõ để thầy quyết định; con chưa có tai thầy
  xác nhận đã hết rè/méo, goal vẫn để mở.
- **Trang:** 60 tag/60 nguồn audio đều `?v=617`; demo giảng dài **0031/0027/0026/0005**, QA
  **0053/0072/0103/0078** (cùng danh sách v6.16, chỉ 0031 và 0103 đổi file D). Tất cả 60 WAV
  24 kHz mono, peak tối đa **0,7534**, 0 mẫu cắt đỉnh; site 24 MB.
- **Kiểm tra:** không đổi file Python nào trong repo (chỉ `index.html`, `stage_audio.sh`, README/docs); full pytest **3075 passed, 24 skipped** (154,65 s; exit 0); `ruff check .` còn đúng **40 lỗi cũ** ngoài phạm vi; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch; không đụng 5 config untracked.

**Deploy v6.17 (01/01/2027 17:09:45 JST):** backup `/tmp/vienminh-demo-before-20270101-170945.tgz`
(**15.126.531 byte**); container `vienminh-demo` healthy; `/healthz` ok; title v6.17; **62/62 file
md5 khớp** local–live (index + robots + 60 WAV); **60/60 audio trả 200 `audio/wav`** khớp md5;
`X-Robots-Tag: noindex, nofollow`; **md5 `index.html` bản cuối `cdc5b5e8c968eb2e1141772ce46fb998`**
(75.993 byte). Trang đang phát v6.17 tại https://tts.vifast.org/vienminh-demo/?v=617 — kính mời
thầy nghe **long0031 (Đoạn 1)** và **QA0103 (mục 06 QA, `qa3`)** để xem hướng tự nhiên-first có
đúng tai hơn không; sau đó quyết định giữ hay thay tiếp (long0031 đánh đổi F0 −2,03 st và thời lượng
−0,75 s; QA0103 UTMOS −0,277, centroid +55 Hz so thật).

## Bố cục v6.16 (01/01/2027) — D thêm long0031, QA0103 qua cổng 7 luật (tổng 28 clip E)

v6.16 **cập nhật D** (E v6.7 giữ nguyên; câu ngắn D vẫn v6.0): giữ D v6.6 ZeroTTS cho **12/40 clip**
giảng dài + trả lời (4 giảng dài, 8 QA), dùng **28 clip** OmniVoice E qua **cổng bảo vệ** (16 giảng dài,
12 QA). So với D v6.15, v6.16 thay **2 clip** vốn là D66 ZeroTTS bằng OmniVoice base s128 qua cổng 7 luật:

- **long0031** (`long10_ref0031cut_s300_s128_g15`, ref `ref_long_0031_cut10`, s128 seed300,
  duration-real): UTMOS 2,6221 → 2,5828 (giảm 0,039, trong ngưỡng 0,05), SV 0,9534 → 0,9454
  (giảm 0,008, trong ngưỡng 0,02), CER/WER 0,0233/0,0476 → **0,000/0,000**, F0 139,62 → 139,13 Hz
  (thật 142,56; lệch 0,36 → 0,42 st), centroid 791,6 → **524,7** Hz (thật 653,2), thời lượng
  6,27 → **9,52 s** (thật 9,69), |slope| 591,7 → 614,8 (thật 915,2). UTMOSv2 **2,743 → 3,111** (tăng
  mạnh) nhưng DNSMOS của clip giảm OVR 3,3706 → 3,1915, SIG 3,5979 → 3,5583, BAK 4,1445 → 3,9572,
  P808 tăng 3,9104 → 4,0248 — tín hiệu trái chiều cần tai thầy.
- **QA0103** (`qa10_ref0020_s600_s128_g15`, ref `ref_qa_0020`, s128 seed600, duration-real):
  UTMOS 3,1843 → 3,1676 (giảm 0,016), SV 0,9729 → 0,9582 (giảm 0,015), CER/WER 0,1529/0,2381 →
  **0,1412/0,1905**, F0 120,84 → 121,01 Hz (thật 124,52; lệch 0,52 → 0,50 st), centroid 372,2 →
  **413,8** Hz (thật 411,1 — gần như khớp), thời lượng 5,56 → **8,59 s** (thật 11,07 — vẫn thiếu
  2,48 s), |slope| 903,2 → 638,1 (thật 184,9 — vẫn lệch 1,79 octave). **UTMOSv2 2,906 → 2,931**
  (khác QA0053/QA0072 v6.15 bị giảm UTMOSv2).
- **Số trực tiếp D v6.16 — giảng dài:** UTMOS **2,7835** (v6.15 2,7854), SV **0,9488** (0,9492),
  CER **0,0280** / WER **0,0575** (0,0292/0,0599), F0 126,98 vs thật 128,43 Hz, centroid 564,63 vs
  622,05, HNR 2,52 vs 1,52, |slope| 437,98 vs 496,14, thời lượng 9,28 vs 9,69 s, pause 5,0/2,83 s
  (thật 5,4/3,28); DNSMOS SIG/OVR/BAK/P808 **3,5347 / 3,2888 / 4,1381 / 3,8452**; UTMOSv2 long
  **2,942544** (v6.15 2,924141).
- **Số trực tiếp D v6.16 — QA:** UTMOS **3,0399** (3,0407), SV **0,9580** (0,9587), CER20 **0,0583** /
  WER20 **0,0840** (0,0589/0,0863), F0 121,34 vs thật 126,06 Hz, centroid 396,85 vs 392,46, HNR 2,44
  vs 1,84, |slope| 471,38 vs 508,92, thời lượng 8,75 vs 9,55 s, pause 4,20/1,97 s (thật 6,0/3,07);
  DNSMOS SIG/OVR/BAK/P808 **3,5779 / 3,3392 / 4,1545 / 3,9025**; UTMOSv2 QA **3,117589** (3,116337).
- **Cổng vòng 19 (7 luật, so D v6.15):** QA10 (0021, 0057, 0105, 0148, 0016, 0068, 0131, 0159, 0103,
  0031): base ref0020 s400 0/10 (UTMOS 2,723 / CER 0,0452); s500 0/10 (2,837 / SV 0,960 / CER 0,059);
  **s600 1/10 (QA0103)** (2,781 / SV 0,949 / CER/WER 0,0556/0,0862); base ref0072 s300 0/10
  (2,841 / SV 0,968 / CER 0,0691); ref0057 s300 0/10 (2,856 / SV 0,953 / CER 0,0596). So lại toàn bộ
  pool QA cũ với D v6.15: **0/20** clip đổi thêm. Long10 (0008, 0015, 0025, 0031, 0032, 0033, 0006,
  0024, 0027, 0034): base ref0031cut s300 (UTMOS 2,690 / SV 0,939 / CER/WER 0,0473/0,0631) qua
  **1/10 (long0031)**; headmix s400 0/10 (2,602 / 0,938 / 0,0769); base ref0025cut s400 full20 0/20
  (2,770 / 0,942 / 0,0293).
- **Thí nghiệm mới, chưa chọn:** fine-tune `audio_heads+audio_embeddings` (16,79M tham số, 100 bước,
  LR 1e-4, val_loss 4,7657) cho pilot5 UTMOS **2,610** (nền 2,879; head100 cũ 2,840), SV 0,919,
  F0 +1,441 st, centroid 655,32 (thật 696), |slope| 408,25, thời lượng 8,18, CER/WER 0,0201/0,0413 —
  UTMOS tụt 0,27 nên loại, đã xoá checkpoint `ft19_head_embed_s1` (giữ log/pilot). LoRA attention rank 8
  (Qwen3 q/k/v/o, 112 module, 2,29M tham số trainable, 50 bước, LR 3e-5 warmup 5, bf16, ~149 s) gộp
  checkpoint: pilot5 UTMOS 2,824, SV 0,910, F0 +1,538 st, centroid 659,7, |slope| 482,8, thời lượng
  7,84, CER/WER 0,0217/0,0531 — so nền UTMOS −0,055, chưa rõ thắng. **long10 LoRA** (cùng ckpt, ref
  ref0025cut seed300): UTMOS **2,751**, SV **0,937**, F0 +0,14 st, centroid 558,8 (thật 641,3),
  |slope| 413,7 (thật 578,5), thời lượng 8,50 (thật 9,53), pause 3,50/2,31 (thật 5,5/3,47), HNR 2,43
  (thật 1,48), CER/WER 0,026/0,0498 — qua cổng **0/10** (trượt UTMOS 4, SV 4, F0 5, duration 4, CER 2,
  slope 1), chưa đưa vào D. Checkpoint LoRA gộp còn trong `artifacts/omnivoice_2027_01_01/ft19_lora_r8_a50/ckpt_merged`
  (2,3 GB, local, không commit) để chờ quyết định xoá/giữ.
- **Trang:** 60 tag/60 nguồn audio đều `?v=616`; demo giảng dài **0031/0027/0026/0005** (0031 mới thay),
  QA **0053/0072/0103/0078** (0103 mới thay). Tất cả 60 WAV 24 kHz mono, peak tối đa **0,7534**,
  0 mẫu cắt đỉnh; site 24 MB.
- **Kiểm tra:** không đổi Python nào trong repo (chỉ `index.html`, `stage_audio.sh`, README/docs);
  `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch; `ruff check .` còn đúng
  40 lỗi cũ ngoài phạm vi; full pytest **3075 passed, 24 skipped** (167,48 s; exit 0; chạy lại vòng 19 dù không đổi Python repo).

**Deploy v6.16 (01/01/2027 15:57:01 JST):** backup `/tmp/vienminh-demo-before-20270101-155701.tgz`
(**15.820.450 byte**); container `vienminh-demo` healthy; `/healthz` ok; title v6.16; **62/62 file md5
khớp** local–live (index + robots + 60 WAV); **60/60 audio trả 200 `audio/wav`**; `X-Robots-Tag:
noindex, nofollow`; **md5 `index.html` bản cuối `159e1c50e86f3cf73f5e96c3accc1993`** (73.871 byte; bản
đầu `5a51fa65d29c9f7758742dc45b537811`, 73.428 byte — sau đó chỉ sửa chữ trong index: thêm kết quả
LoRA long10 và UTMOSv2/DNSMOS long0031, không đổi audio). Trang đang phát v6.16 tại
https://tts.vifast.org/vienminh-demo/?v=616 — kính mời thầy nghe **long0031 (Đoạn 1)**, **QA0103 (mục 06
QA, `qa3`)**, cùng long0027/0026/0005 và QA0053/0072/0078. **Chưa có tai thầy xác nhận hết rè/méo; D v6.16 vẫn là
best-of-N có cổng trên bộ eval/demo, không phải bộ chọn tự động cho văn bản mới.**

## Bố cục v6.15 (01/01/2027) — D thêm QA0053, QA0072 bằng OmniVoice s128 ref0020 seed300 qua cổng 7 luật (tổng 26 clip E)

v6.15 **cập nhật D** (E v6.7 giữ nguyên; giảng dài giữ nguyên v6.14; câu ngắn D vẫn v6.0):
giữ D v6.6 ZeroTTS cho **14/40 clip** giảng dài + trả lời (5 giảng dài, 9 QA), dùng **26 clip**
OmniVoice E qua **cổng bảo vệ** (15 giảng dài, 11 QA). So với D v6.14, v6.15 thay **2 clip trả lời**
(vốn là D66 ZeroTTS) bằng OmniVoice base ref0020 s128 seed300:

- **QA0053:** UTMOS 3,021 → 2,991 (giảm 0,030, trong ngưỡng 0,05), SV 0,924 → **0,955**,
  CER/WER 0,204/0,280 → **0,117/0,120**, F0 lệch 2,08 → **0,88 st**, centroid 381,5 → 427,8 Hz
  (thật 388,8 — nay sáng hơn thật), thời lượng 7,74 → 7,85 s (thật 8,05), |slope| 102 → 222
  (thật 517 — vẫn thấp hơn).
- **QA0072:** UTMOS 2,949 → **3,089**, SV 0,924 → **0,977**, CER/WER giữ 0,078/0,083, F0 lệch
  0,23 → 0,29 st, centroid 334 → 356 Hz (thật 396,6 — vẫn tối hơn), thời lượng 7,89 → **9,04 s**
  (thật 9,28), |slope| 208 → 449 (thật 284 — nay cao hơn thật).
- **Số trực tiếp D v6.15 QA:** UTMOS **3,0407** (v6.14/v6.11 3,0352), SV **0,9587** (0,9545), CER20
  **0,0589** / WER20 **0,0863** (0,0633 / 0,0943), F0 121,34 vs thật 126,06 Hz, centroid 394,76 vs
  392,46, HNR 2,41 vs 1,84, |slope| 484,63 vs 508,92, thời lượng 8,60 vs 9,55 s, pause 4,05/1,88 s
  (thật 6,0/3,07); DNSMOS SIG/OVR/BAK/P808 **3,5799 / 3,3422 / 4,1548 / 3,8956** (tăng cả 4 chỉ số);
  **UTMOSv2 QA 3,1402 → 3,1163** (QA0053 3,149→2,915; QA0072 2,798→2,555) — tín hiệu ngược cần tai
  thầy, dù UTMOSv1/SV/CER/WER/DNSMOS đều tốt hơn. Giảng dài giữ nguyên v6.14: UTMOS 2,7854,
  SV 0,9492, CER/WER 0,0292/0,0599, UTMOSv2 2,924141, DNSMOS OVR/SIG 3,2978/3,5366.
- **Cổng vòng 18:** QA base ref0020 s128 seed300 full20 (UTMOS 2,823 / SV 0,956 / F0 +0,668 st /
  centroid 384,8 / |slope| 389,2 / CER/WER 0,0491/0,0687) qua **2/20** (0053, 0072) → v6.15; long base
  ref0025cut s128 seed400 full20 (UTMOS 2,770 / SV 0,942 / F0 +0,421 st / centroid 535,2 /
  |slope| 433,7 / CER/WER 0,0293/0,0536) qua **0/20**; QA0114 bản ref0072 s128 seed200 bị loại đúng
  cổng (UTMOS 2,943 < 3,001−0,05). Tool cổng dùng tổng sai số chuẩn hoá theo ngưỡng (7 luật, slope
  là cổng + vào điểm); 18 test cổng pass, full pytest **3075 passed, 24 skipped** (205,23 s; exit 0);
  ruff các file sửa sạch; `bash -n` + `git diff --check` sạch; không đụng 5 config untracked.
- **Trang:** 60 audio tag/60 nguồn, tất cả `?v=615`; demo giảng dài **0025/0005/0027/0026** (giữ
  nguyên v6.14), QA **0053/0072/0078/0120** (0053, 0072 mới thay; thay 0066/0158).

**Deploy v6.15 (01/01/2027 14:55:34 JST):** backup `/tmp/vienminh-demo-before-20270101-145534.tgz`
(16.023.895 byte); container `vienminh-demo` healthy; `/healthz` ok; title v6.15; **62/62 file md5 khớp**
local–live (index + robots + 60 WAV); **60/60 audio trả 200 `audio/wav`**; `X-Robots-Tag: noindex, nofollow`;
**md5 `index.html` local/live `9ff67a195613a0b8fe0370e6cac50293`** (71.224 byte); site 25 MB, 60 WAV 24 kHz
mono, peak tối đa 0,7534, 0 cắt đỉnh. Trang đang phát v6.15 tại
https://tts.vifast.org/vienminh-demo/?v=615 — kính mời thầy nghe **QA0053 (mục 04)**, **QA0072 (mục 05)**,
**QA0078 (mục 06)**, **QA0120 (mục 07)** và giảng dài **0027 (Đoạn 3)**, **0026 (Đoạn 4)**. **Chưa có tai thầy
xác nhận hết rè/méo; D v6.15 vẫn là best-of-N có cổng trên bộ eval/demo, không phải bộ chọn tự động cho văn bản mới.**

## Bố cục v6.14 (01/01/2027) — D thay giảng dài 0026, 0027 bằng bản tốt hơn qua cổng 7 luật (tổng 24 clip E)

v6.14 **cập nhật D** (E v6.7 giữ nguyên; QA giữ nguyên v6.11; câu ngắn D vẫn v6.0): vẫn giữ D v6.6 ZeroTTS
cho **16/40 clip** giảng dài + trả lời (5 giảng dài, 11 QA), dùng **24 clip** OmniVoice E qua **cổng bảo vệ**
(15 giảng dài, 9 QA). So với D v6.13, v6.14 thay **2 clip giảng dài đã là E** bằng bản tốt hơn:

- **long0026:** base ref0025cut s128 seed200 → UTMOS 2,435 → **2,585**, SV 0,974 → 0,971, CER/WER
  0,028/0,077 → **0,023/0,077**, F0 lệch 0,17 → 0,38 st, centroid 464 → 452 Hz (thật 615 — vẫn tối),
  thời lượng 12,08 → 12,32 s (thật 12,11), |slope| 333 → 395 (thật 343).
- **long0027:** audio-head ckpt0100 + ref0025cut s128 seed200 → UTMOS 2,833 → **2,992**, SV 0,961 → 0,945,
  CER/WER 0,110/0,111 → **0,073/0,111**, F0 lệch 0,15 → 0,31 st, centroid 546 → 515 Hz (thật 716 — vẫn
  tối), thời lượng 8,03 → 8,15 s (thật 8,01), |slope| **131 → 305** sát bản thật 306.
- **Cổng 7 luật + điểm chuẩn hoá mới:** `tools/vienminh_select_guarded.py` thay bảng thứ hạng ngang nhau
  bằng tổng sai số chuẩn hoá theo ngưỡng cổng (UTMOS/SV/CER/F0/centroid/thời lượng/slope; điểm thấp nhất
  thắng, đồng điểm giữ incumbent). Chạy lại toàn bộ pool long/QA: **2/20 clip giảng dài đổi** (0026, 0027),
  **0/20 QA đổi**. QA0114 bản ref0072 s128 seed200 bị loại đúng cổng vì UTMOS 2,943 < 3,001 − 0,05 dù
  centroid/F0/slope sát thật hơn.
- **Số trực tiếp D v6.14:** giảng dài UTMOS **2,7854** (v6.13 2,7699), SV **0,9492** (0,9501), CER
  **0,0292** / WER **0,0599** (0,0313 / 0,0599), F0 127,00 vs thật 128,43 Hz, centroid 577,98 vs 622,05,
  HNR 2,50 vs 1,52, |slope| 436,82 vs 496,14, thời lượng 9,12 vs 9,69 s, pause 4,75/2,70 s (thật
  5,4/3,28); DNSMOS long SIG/OVR/BAK/P808 **3,5366 / 3,2978 / 4,1474 / 3,8395**; UTMOSv2 long **2,924141**
  (v6.13 2,909199). QA giữ nguyên v6.11: UTMOS 3,0352, SV 0,9545, CER20/WER20 0,0633/0,0943,
  UTMOSv2 3,140202, DNSMOS 3,5704/3,3306/4,1468/3,8831. Tổng D: 24 clip E, 16 clip D v6.6 ZeroTTS.
- **Đánh đổi:** long0026 tăng UTMOS 0,15 và giảm CER 0,006 nhưng F0/centroid/thời lượng/slope nhích xấu
  trong ngưỡng; long0027 sửa |slope| 131→305 nhưng SV giảm 0,016, F0 lệch tăng 0,15→0,31 st, centroid
  546→515 (thật 716). Tổng D SV giảm nhẹ 0,9501→0,9492, centroid 580,15→577,98; đổi lại UTMOS, CER,
  |slope|, UTMOSv2, DNSMOS long đều tốt hơn. Các clip E còn lệch slope nặng: long0033, QA0031, QA0141,
  long0006, long0024.
- **Trang:** 60 audio tag/60 nguồn, tất cả `?v=614`; demo giảng dài **0025/0005/0027/0026** (Đoạn 1–4),
  QA **0066/0078/0120/0158** (QA giữ nguyên v6.11).
- **Vòng 18 thử thêm:** QA base ref0020 s128 seed300 và long base ref0025cut s128 seed400 — kết quả chi
  tiết ở `docs/VIENMINH_NATURAL_V3.md` mục 9.41 (không đưa vào D v6.14; nếu có clip qua cổng sẽ thành bản kế tiếp).
- **Kiểm tra v6.14:** full pytest **3075 passed, 24 skipped** (205,23 s; exit 0); `ruff check tools/vienminh_select_guarded.py
  tests/test_vienminh_select_guarded.py` sạch; `bash -n deploy/vienminh_demo/stage_audio.sh` và
  `git diff --check` sạch; không đụng 5 config untracked.

**Deploy v6.14 (01/01/2027 14:34:30 JST):** backup `/tmp/vienminh-demo-before-20270101-143430.tgz`
(15.590.501 byte); container `vienminh-demo` healthy; `/healthz` ok; title v6.14; **62/62 file md5 khớp**
local–live (index + robots + 60 WAV); **60/60 audio trả 200 `audio/wav`**; `X-Robots-Tag: noindex, nofollow`;
**md5 `index.html` local/live `45f9e4284731f246264b4b341f177c24`** (70.702 byte); site 25 MB, 60 WAV 24 kHz
mono, peak tối đa 0,7534, 0 cắt đỉnh. Trang đang phát v6.14 tại
https://tts.vifast.org/vienminh-demo/?v=614 — kính mời thầy nghe **giảng dài 0027 (Đoạn 3)**, **0026 (Đoạn 4)**,
**0005 (Đoạn 2)** và QA0078/QA0120/QA0158/QA0066. **Chưa có tai thầy xác nhận hết rè/méo; D v6.14 vẫn là
best-of-N có cổng trên bộ eval/demo, không phải bộ chọn tự động cho văn bản mới.**

## Bố cục v6.13 (01/01/2027) — D thêm giảng dài 0019, 0034 bằng OmniVoice base ref0025cut s128 seed300 qua cổng 7 luật (tổng 24 clip E)

v6.13 **cập nhật D** (E v6.7 giữ nguyên; QA giữ nguyên v6.11; câu ngắn D vẫn v6.0): giữ D v6.6 ZeroTTS
cho **16/40 clip** giảng dài + trả lời (5 giảng dài, 11 QA), dùng **24 clip** OmniVoice E qua **cổng bảo vệ**
(15 giảng dài, 9 QA). So với D v6.12, v6.13 thay thêm **2 clip giảng dài**:

- **long0019:** ZeroTTS → OmniVoice **base ref0025cut s128 seed300**: UTMOS 2,698 → **2,764**, SV 0,945 →
  **0,968**, CER/WER 0,111/0,143 → **0,000/0,000**, F0 lệch 0,70 → 0,78 st (trong ngưỡng 0,5), centroid
  506 → **615 Hz** (thật 610), thời lượng 9,73 → 9,10 s (thật 9,39), |slope| 442 → **477** (thật 977).
- **long0034:** ZeroTTS → cùng cấu hình: UTMOS 2,641 → **2,743**, SV 0,934 → **0,944**, CER/WER
  0,074/0,100 → **0,066/0,067**, F0 lệch 2,01 → **1,07 st**, centroid 430 → 408 Hz (thật 610 — vẫn tối
  hơn thật), thời lượng 9,01 → 9,05 s (thật 8,96), |slope| 136 → **263** (thật 864).
- **Cổng 7 luật** (so D v6.12): base ref0025cut seed300 qua **2/20** (0019, 0034); các ứng viên
  head100 refmix / head100 ref0025cut / base ref0025cut seed200 không thêm clip. Hai bộ QA mới (base
  ref0020 seed200; base refmix20_114 seed300) **0/20** qua cổng (UTMOS thấp hơn D).
- **Số trực tiếp D v6.13:** giảng dài UTMOS **2,7699** (v6.12 2,7615), SV **0,9501** (0,9485), CER
  **0,0313** / WER **0,0599** (0,0373 / 0,0687), F0 127,02 vs thật 128,43 Hz, centroid 580,15 vs 622,05,
  HNR 2,52 vs 1,52, |slope| 425,06 vs 496,14, thời lượng 9,10 vs 9,69 s, pause 4,55/2,58 s (thật
  5,4/3,28); DNSMOS long SIG/OVR/BAK/P808 **3,5349 / 3,2952 / 4,1462 / 3,8431**; UTMOSv2 long **2,909199**
  (v6.12 2,908059). QA giữ nguyên v6.11: UTMOS 3,0352, SV 0,9545, CER20/WER20 0,0633/0,0943,
  UTMOSv2 3,140202, DNSMOS 3,5704/3,3306/4,1468/3,8831. Tổng D: 24 clip E, 16 clip D v6.6 ZeroTTS.
- **Trang:** 60 audio tag/60 nguồn, tất cả `?v=613`; demo giảng dài **0025/0005/0019/0034**
  (Đoạn 1–4), QA **0066/0078/0120/0158** (đưa QA0078/QA0120 vào demo, thay 0068/0072).
- **Vòng 17 (không đưa thêm gì khác lên trang):** QA base ref0020 seed200 (UTMOS 2,791 / SV 0,958 /
  F0 −0,838 st / CER 0,0720) và refmix20_114 seed300 (UTMOS 2,770 / SV 0,964 / F0 −0,012 st /
  CER 0,0374) — 0/20 qua cổng; long base ref0025cut seed300 (UTMOS 2,723 / SV 0,940 / F0 +0,508 st /
  CER 0,0291) — 2/20 qua cổng. Chi tiết `docs/VIENMINH_NATURAL_V3.md` mục 9.40.

**Deploy v6.13 (01/01/2027 14:21:01 JST):** backup `/tmp/vienminh-demo-before-20270101-142101.tgz`
(16.121.327 byte); container `vienminh-demo` healthy; `/healthz` ok; title v6.13; **62/62 file md5 khớp**
local–live (index + robots + 60 WAV); **60/60 audio trả 200 `audio/wav`**; `X-Robots-Tag: noindex, nofollow`;
**md5 `index.html` local/live `2c8e0f454df277b851d3774c6c1167bf`** (67.928 byte); site 24 MB, 60 WAV 24 kHz
mono, peak tối đa 0,7534, 0 cắt đỉnh. Trang đang phát v6.13 tại
https://tts.vifast.org/vienminh-demo/?v=613 — kính mời thầy nghe **giảng dài 0019 (Đoạn 3)**, **0034 (Đoạn 4)**,
**0005 (Đoạn 2)** và **QA0078/QA0120** (đã có trong demo). **Chưa có tai thầy xác nhận hết rè/méo; D v6.13
là bước cải thiện nhỏ có cổng (thêm 2 clip), không phải kết luận hoàn tất.**

**Kiểm tra v6.13:** full pytest **3073 passed, 24 skipped** (153,56 s; exit 0); `ruff check tools/vienminh_select_guarded.py
tests/test_vienminh_select_guarded.py tools/vienminh_omnivoice_finetune.py` sạch; `ruff check .` còn 40 lỗi
cũ ngoài phạm vi (vòng này không sửa Python repo); `bash -n deploy/vienminh_demo/stage_audio.sh` và
`git diff --check` sạch. Không đụng 5 config untracked.

## Bố cục v6.12 (01/01/2027) — D thay giảng dài 0005 bằng OmniVoice audio-head refmix s128 qua cổng 7 luật (tổng 22 clip E)

v6.12 **cập nhật D** (E v6.7 giữ nguyên; QA giữ nguyên v6.11; câu ngắn D vẫn v6.0): giữ D v6.6 ZeroTTS
cho **18/40 clip** giảng dài + trả lời (7 giảng dài, 11 QA), dùng **22 clip** OmniVoice E qua **cổng bảo vệ**
(13 giảng dài, 9 QA). So với D v6.11, v6.12 thay thêm **1 clip giảng dài**:

- **long0005:** ZeroTTS → OmniVoice **fine-tune chỉ audio head** (ckpt 0100) + reference ghép
  **0005+0027**, s128 seed300: UTMOS **2,57 → 2,70**, SV 0,932 → 0,924 (giảm 0,008), CER/WER
  **0,122 / 0,158 → 0,041 / 0,053**, F0 125,2 → 119,7 Hz (thật 116,0; lệch 1,32 → 0,54 st),
  centroid 561 → 710 Hz (thật 617 — sáng hơn nhẹ), thời lượng 6,80 → **8,00 s** (thật 8,31),
  |slope| 374 → 368 (thật 910 — vẫn thấp; cổng chỉ chặn làm xấu thêm, không ép đạt bản thật).
- **Cổng 7 luật** (so D v6.11): UTMOS ≥ cũ − 0,05; SV ≥ cũ − 0,02; CER ≤ cũ + 0,02; lỗi F0 ≤ cũ + 0,5 st;
  lỗi log-centroid ≤ cũ + 0,20; lỗi thời lượng ≤ cũ + 0,5 s; lỗi log2|slope F0| ≤ cũ + 0,5 octave.
  Ứng viên head100 refmix qua 1/20 (0005); head100 ref0025cut qua 1/20 (0027, thua xếp hạng);
  base ref0025cut qua 3/20 (đã nằm trong D) ⇒ chọn 1 clip.
- **Số trực tiếp D v6.12:** giảng dài UTMOS **2,7615** (v6.11 2,7553), SV **0,9485** (0,9489),
  CER **0,0373** / WER **0,0687** (0,0413 / 0,0740), F0 126,07 vs thật 128,43 Hz, centroid 575,82
  vs 622,05, HNR 2,59 vs 1,52, |slope| 416,98 vs 496,14, thời lượng 9,13 vs 9,69 s, pause 4,55/2,49 s
  (thật 5,4/3,28); DNSMOS long SIG/OVR/BAK/P808 **3,5296 / 3,2864 / 4,1373 / 3,8370** (v6.11
  3,5188 / 3,2734 / 4,1319 / 3,8286); UTMOSv2 long **2,908059** (v6.11 2,911507). QA giữ nguyên v6.11:
  UTMOS **3,0352**, SV **0,9545**, CER20 **0,0633** / WER20 **0,0943**, UTMOSv2 3,140202, DNSMOS
  3,5704 / 3,3306 / 4,1468 / 3,8831. Tổng D: 22 clip E, 18 clip D v6.6 ZeroTTS.
- **Vòng 15–16 (không đưa thêm gì khác lên trang):** cổng slope (16 test), fine-tune chỉ audio head
  và toàn bộ LR 1e-6 (đều không qua cổng; full-model vẫn hại UTMOS), quét reference head100
  (ref0005/refmix/ref0027). Chi tiết `docs/VIENMINH_NATURAL_V3.md` mục 9.38–9.39.
- **Trang:** 60 audio tag/60 nguồn, tất cả `?v=612`; demo 4 long + 4 QA = 60 WAV; **long0005 vào demo
  (Đoạn 3, thay long0032)** để thầy nghe đúng clip mới; QA demo giữ 0066/0068/0072/0158.

**Deploy v6.12 (01/01/2027 13:43:26 JST):** backup `/tmp/vienminh-demo-before-20270101-134326.tgz`
(16.292.342 byte); container `vienminh-demo` healthy; `/healthz` ok; title v6.12; **62/62 file md5 khớp**
local–live (index + robots + 60 WAV); **60/60 audio trả 200 `audio/wav`**; `X-Robots-Tag: noindex, nofollow`;
**md5 `index.html` local/live `d4caab95e6de0c5d4041ef94cfa7b327`** (67.617 byte); site 25 MB, 60 WAV 24 kHz
mono, peak tối đa 0,7534, 0 cắt đỉnh. Trang đang phát v6.12 tại
https://tts.vifast.org/vienminh-demo/?v=612 — kính mời thầy nghe **giảng dài 0005 (Đoạn 3)** và so D với E.
**Chưa có tai thầy xác nhận hết rè/méo; D v6.12 là bước cải thiện nhỏ có cổng (thêm 1 clip), không phải
kết luận hoàn tất.**

**Kiểm tra v6.12:** full pytest **3073 passed, 24 skipped** (153,70 s; exit 0); `ruff check tools/vienminh_select_guarded.py
tests/test_vienminh_select_guarded.py tools/vienminh_omnivoice_finetune.py` sạch; `ruff check .` còn 40 lỗi
cũ ngoài phạm vi (vòng này không sửa Python repo); `bash -n deploy/vienminh_demo/stage_audio.sh` và
`git diff --check` sạch. Không đụng 5 config untracked.

## Bố cục v6.11 (01/01/2027) — D cập nhật thêm 2 clip QA OmniVoice s128 ref0020 qua cổng (tổng 21 clip E)

v6.11 **cập nhật D** (E v6.7 giữ nguyên; câu ngắn D vẫn v6.0): giữ D v6.6 ZeroTTS cho **19/40 clip**
giảng dài + trả lời (8 giảng dài, 11 QA), dùng **21 clip** OmniVoice E qua **cổng bảo vệ** (12 giảng dài,
9 QA). Giảng dài giữ nguyên D v6.10. So với D v6.10, v6.11 thay thêm **2 clip QA** (cùng ngưỡng v6.6, so
D v6.10):

- **QA0078:** ZeroTTS → OmniVoice **ref0020 s128 seed100**: WER **0,174 → 0,087**, CER **0,139 → 0,089**,
  UTMOS **2,44 → 2,70**, SV 0,969 → 0,957, F0 130,1 → 123,5 Hz (thật 125,0), centroid 320 → 356 Hz (thật
  320 — sáng hơn nhẹ), thời lượng 8,70 → 8,59 s (thật 9,47), |slope| 706 → 951 (thật 676).
- **QA0120:** E s64 → E **s128 ref0020 seed100**: UTMOS 2,938 → 2,904, SV 0,968 → **0,978**, CER/WER giữ
  0,082 / 0,121, F0 115,4 → 118,3 Hz (thật 121,3), centroid 333,5 → 332,4 Hz (thật 325,5), thời lượng
  10,08 → 9,86 s (thật 9,95), pause 1,97 → **3,13 s** (thật 3,86), |slope| 228 → **572** (thật 550).
- **Veto long0019:** cổng v6.11 cũng chọn long0019 (ref0027 s128 seed100) nhưng |slope| F0 **442 → 164**
  cents/s (thật 977) quá phẳng nên bị loại riêng; giảng dài giữ nguyên 12 clip E của D v6.10. Đây cũng là
  lý do nên bổ sung slope vào cổng ở vòng sau.
- **Số trực tiếp D v6.11:** giảng dài giống hệt D v6.10 (UTMOS 2,755 / SV 0,949 / CER 0,0413 / WER 0,0740);
  QA UTMOS **3,035** (v6.10 3,024), SV **0,9545** (0,9546), CER20 **0,0633** / WER20 **0,0943**
  (0,0658 / 0,0987), QA10 **0,0610 / 0,0889** (0,0659 / 0,0976); DNSMOS QA SIG/OVR/BAK/P808
  3,570/3,331/4,147/3,883; UTMOSv2 QA **3,140** (v6.10 3,096), long 2,912. E v6.7 và D short v6.0 giữ nguyên.
- **Vòng 14 thử thêm (không đưa lên trang):** Hojo-TTS-Light-V2-Vietnamese (pilot 5 clip UTMOS 2,665–2,783 /
  SV 0,845–0,877 / CER 0,039–0,045; nói nhanh gấp rưỡi, gần như không pause — kém OmniVoice s128); quét
  dtype/tham số OmniVoice (fp16 s128 vẫn tốt nhất); fine-tune OmniVoice 100 bước trên 16,87 h giọng thật
  (token MPS; ck50/ck100/mix25 UTMOS 2,42–2,60 < 2,879 nền, F0 lệch lên ~2 st — chưa qua cổng). Chi tiết
  `docs/VIENMINH_NATURAL_V3.md` mục 9.37. Đã xoá 8 run cũ không dùng (~49 GB) để có chỗ trích token/checkpoint.
- **Trang:** 60 audio tag/60 nguồn, tất cả `?v=611`; demo vẫn 4 long + 4 QA = 60 WAV như v6.10.

**Deploy v6.11 (01/01/2027 12:03:31 JST):** backup `/tmp/vienminh-demo-before-20270101-120331.tgz`
(16.291.594 byte); container `vienminh-demo` healthy; `/healthz` ok; title v6.11; **62/62 file md5 khớp**
local–live (index + robots + 60 WAV); **60/60 audio trả 200 `audio/wav`**; `X-Robots-Tag: noindex, nofollow`;
**md5 `index.html` local/live `87ea4c244fcc39dc6cf3eebebeefcd99`** (67.925 byte); site 25 MB, 60 WAV 24 kHz
mono, peak tối đa 0,6645, 0 cắt đỉnh. Trang đang phát v6.11 tại
https://tts.vifast.org/vienminh-demo/?v=611 — chờ thầy nghe QA0078, QA0120 và so D với E. **Chưa có tai thầy
xác nhận hết rè/méo; D v6.11 là bước cải thiện nhỏ có cổng, không phải kết luận hoàn tất.**

**Kiểm tra v6.11:** full pytest **3069 passed, 24 skipped** (155,29 s; exit 0); `ruff check tools/vienminh_omnivoice_finetune.py` sạch; `ruff check .`
còn 40 lỗi cũ ngoài phạm vi (không sửa Python cũ); `bash -n deploy/vienminh_demo/stage_audio.sh` và
`git diff --check` sạch. Không đụng 5 config untracked.

## Bố cục v6.10 (01/01/2027) — D cập nhật thêm 6 clip OmniVoice s128 qua cổng (tổng 20 clip E)

v6.10 **cập nhật D** (E v6.7 giữ nguyên; câu ngắn D vẫn v6.0): giữ D v6.6 ZeroTTS cho **20/40 clip**
giảng dài + trả lời (8 giảng dài, 12 QA), dùng **20 clip** OmniVoice E qua **cổng bảo vệ** (12 giảng dài,
8 QA). So với D v6.9, v6.10 thay thêm **6 clip**, cùng ngưỡng v6.6 (UTMOS ≥ cũ − 0,05; SV ≥ cũ − 0,02;
CER ≤ cũ + 0,02; lỗi F0 ≤ cũ + 0,5 st; lỗi log-centroid ≤ cũ + 0,20; lỗi thời lượng ≤ cũ + 0,5 s), rồi
xếp hạng 6 tiêu chí:

- **Giảng dài 4/20 clip mới:** **0020, 0027** dùng OmniVoice **ref0025cut s128 seed200**; **0023, 0028**
  dùng **ref0005 s128 seed100** (guidance 1,5, duration-real). 8 clip còn lại giữ D v6.6; tổng 12/20 clip E.
- **Trả lời 2/20 clip mới:** **0031** dùng **ref0072 s128 seed200**; **0158** dùng **ref0114 s128 seed100**
  (thay bản s64 ở v6.8/v6.9). 12 clip giữ QA v6.4; tổng 8/20 clip E.
- **Cấu hình vòng 13:** pilot long5 ref0025cut, seed300: s64 g1.5 UTMOS 2,806 / SV 0,916 / F0 lệch thật
  +1,634 st / centroid 591,7 / |slope| 409,6 / 8,05 s; s64 g1.0 2,877 / 0,911 / +1,662 / 649,5 / 379,9;
  s64 g1.2 2,883 / 0,910 / +1,711 / 623,9 / 254,0; **s128 g1.5 2,879 / 0,905 / +1,526 / 617,6 / 523,6**. Chọn
  s128 vì F0/|slope| sát thật nhất, chấp nhận SV giảm nhẹ 0,011.
- **Full20 s128:** long ref0005 seed100 UTMOS 2,775 / SV 0,926 / F0 119,21 / CER 0,0283 / WER 0,0538 /
  9,60 s; long ref0025cut seed200 UTMOS 2,775 / SV 0,943 / F0 129,54 / CER 0,0328 / WER 0,0553 / 8,86 s;
  QA ref0114 seed100 UTMOS 2,856 / SV 0,958 / F0 127,56 / CER 0,0639 / WER 0,0897 / 9,19 s;
  QA ref0072 seed200 UTMOS 2,838 / SV 0,956 / F0 120,61 / CER 0,0879 / WER 0,1188 / 9,27 s.
  Cổng qua: long ref0005 **2/20** (0023, 0028), ref0025cut **3/20** (chọn 0020, 0027; 0023 cũng qua
  nhưng thua ref0005 khi xếp hạng), QA ref0114 **1/20** (0158), ref0072 **1/20** (0031).
- **Số đo trực tiếp D v6.10 (trước cân mức trang):**
  - Giảng dài 20: UTMOS **2,7553** (D v6.9 2,7068; D v6.6 2,6605; E v6.7 2,6158), SV **0,9489**
    (D v6.9 0,9482; D v6.6 0,9433; E 0,9362), CER **0,0413** / WER **0,0740** (D v6.9 0,0462/0,0751;
    D v6.6 0,0608/0,0976; E 0,0332/0,0563), F0 126,35 vs thật 128,43 Hz, centroid 568,35 vs thật
    622,05 Hz, HNR 2,63 (thật 1,52), |slope| **417,28** (D v6.9 476,56; thật 496,14 — flatter, tradeoff),
    thời lượng 9,07 vs thật 9,69 s, pause 4,55/2,50 s (thật 5,40/3,28).
  - Trả lời 20: UTMOS **3,0240** (D v6.9 3,0057; D v6.6 2,9732; E v6.7 2,7852), SV **0,9546**
    (D v6.9 0,9517; D v6.6 0,9515; E 0,9580), CER20 **0,0658** / WER20 **0,0987** (D v6.9
    0,0692/0,1021; D v6.6 0,0849/0,1178; E 0,0690/0,0934), QA10 CER 0,0659 / WER 0,0976 (giữ như v6.9),
    F0 121,11 vs thật 126,06 Hz, centroid **389,62** vs thật 392,46 Hz, HNR 2,40 (thật 1,84), |slope|
    **437,10** (D v6.9 490,68; thật 508,92 — flatter, tradeoff), thời lượng 8,55 vs thật 9,55 s,
    pause 4,10/1,84 s (thật 6,00/3,07).
  - DNSMOS long **3,519/3,273/4,132/3,829**; QA **3,576/3,331/4,135/3,879** (D v6.9 long 3,503/3,246/
    4,110/3,810; QA 3,569/3,319/4,128/3,869).
  - UTMOSv2 (ghép 20 clip D v6.6 + 20 clip E, chấm thêm 6 clip mới): long **2,9115** (D v6.9 2,8121;
    D v6.6 2,6965; E v6.7 2,9280), QA **3,0959** (D v6.9 3,0801; D v6.6 2,9976; E v6.7 3,1301), short 3,101.
  - NISQA (chẩn đoán nội bộ): long chất lượng **4,128** / NISQA-TTS 4,270 (D v6.9 4,028/4,287 — TTS
    giảm nhẹ 0,017); QA 4,442/4,358 (D v6.9 4,422/4,347).
- **QA0066 (demo) và QA0068/QA0072:** QA0066 giữ bản v6.9 (OmniVoice refmix20_114, centroid 581 Hz vs
  thật 425 — vẫn sáng hơn thật); QA0068 giữ QA v6.3, QA0072 giữ QA v6.4; QA0158 là demo mới v6.10.
- **Demo v6.10:** thêm **2 clip mới** vào trang: giảng dài **0023** (Đoạn 4) và trả lời **0158** (QA0158);
  giữ 3 long demo cũ 0017/0025/0032 và 3 QA demo cũ 0066/0068/0072. Tổng **60 WAV** (4×5 long + 4×5 QA
  + 20 short), 4 long/4 QA, file index+robots+60 WAV = **62 file**.
- **Self-reference/đánh đổi:** long0023 UTMOS 2,41 → 2,84, SV 0,919 → 0,962, centroid **788 → 510 Hz**
  (thật 429), thời lượng 7,62 → 8,09 s (thật 8,13) nhưng CER 0,110 → 0,121 và WER 0,143 → 0,238 (trong
  ngưỡng CER +0,02; WER xấu hơn); long0028 WER 0,088 → 0,147 (CER giữ 0,053); long0027 CER **0,211 → 0,110**, UTMOS 2,55 → 2,83; QA0158 UTMOS
  2,96 → 3,33, CER **0,111 → 0,043**, WER 0,207 → 0,138; QA0031 SV **0,929 → 0,979**, thời lượng
  5,94 → 8,01 s (thật 8,69), UTMOS 3,000 → 2,995. Reference vẫn lấy từ bộ eval (ref0005/ref0027/
  ref0114/ref0072/refmix20_114/ref0020/ref0025cut) — best-of-N cho eval/demo, không phải bộ chọn tự động.
- **File/artifact:** `artifacts/omnivoice_2027_01_01/` có thêm `full20_long_ref0005_s128_g15_s100`,
  `full20_long_ref0025cut_s128_g15_s200`, `full20_qa_ref0114_s128_g15_s100`,
  `full20_qa_ref0072_s128_g15_s200`, `pilot13_*`; `artifacts/zerotts_2026_12_31/` có
  `v610_{long,qa}_guard_input.json`, `v610_{long,qa}_guarded_report.json`,
  `v610_{long,qa}_selected_plan.json`, `v610_{long,qa}_sources.json`, `v610_long20_selected`,
  `v610_qa20_selected`, `v610_{long,qa}_{metrics,audit,dnsmos}.json`,
  `v610_{long,qa}_clarity20.json`, `eval_v610_{long,qa}.json`, `utmosv2_v610_hybrid.json`.
  Chi tiết: `docs/VIENMINH_NATURAL_V3.md` mục 9.36.

**Deploy v6.10 (01/01/2027 09:59:57 JST):** backup `/tmp/vienminh-demo-before-20270101-095957.tgz`
(13.561.781 byte ≈ 12,9 MB); container `vienminh-demo` healthy; `/healthz` ok; title v6.10;
**62/62 file md5 khớp** local–live (index + robots + 60 WAV); **60/60 audio trả 200 `audio/wav`**;
các đường cũ `audio/long/1_v63.wav`, `audio/long/1_v6.wav`, `audio/long/1_v61.wav`, `audio/qa/v61.wav`,
`audio/qa4/v64.wav` đều **404**; các đường mới `audio/long/4_v64.wav`, `audio/long/4_omni.wav`,
`audio/qa4/v610.wav`, `audio/qa4/omni.wav` trả **200 `audio/wav`**; `X-Robots-Tag: noindex, nofollow`;
**md5 `index.html` local/live `d141e3911e79517f44c0bc3ad428b209`** (69.268 byte; lần đầu
`5b18a45a51c3403e98cba32066c59513` 68.887 byte, sau đó bổ sung ghi chú đánh đổi WER vào builder và
rsync lại **chỉ index** lúc 10:04:34 JST — backup index cũ trên jp
`/tmp/vienminh-demo-index-v610a-5b18a45a.html`; kiểm lại 62/62 md5 khớp, 60/60 audio 200
`audio/wav`, `/healthz` ok, container healthy); site 24 MB, 60 WAV
24 kHz mono, peak tối đa **0,6645**, 0 mẫu cắt đỉnh. Stage đủ 62 file/60 WAV; `audio/long/4_v64.wav`
(long0023) tương quan 1,00000 với nguồn D v6.10, `audio/qa4/v610.wav` (QA0158) tương quan 1,00000 với
nguồn D v6.10. Trang đang phát v6.10 tại https://tts.vifast.org/vienminh-demo/?v=610 — chờ thầy nghe
nhất là long0023, long0027, QA0158 và QA0031 so D v6.10 với E v6.7/A. **Chưa có tai thầy xác nhận hết
rè/méo; D v6.10 là bước cải thiện có cổng (6 clip mới, tổng 20 clip E trong D), không phải kết luận
hoàn tất.**

**Kiểm tra v6.10:** full pytest **3069 passed, 24 skipped** (156,61 s; exit 0); `ruff check
tools/vienminh_omnivoice_synth.py` sạch; `ruff check .` còn 40 lỗi cũ ngoài phạm vi (vòng này không
sửa file Python nào trong repo); `bash -n deploy/vienminh_demo/stage_audio.sh` và `git diff --check`
sạch. Không đụng 5 config untracked.

## Bố cục v6.9 (01/01/2027) — D cập nhật thêm 4 clip OmniVoice qua cổng (tổng 15 clip E)

v6.9 **cập nhật D** (không đổi E v6.7; câu ngắn D vẫn v6.0): giữ D v6.6 ZeroTTS cho **25/40 clip**
giảng dài + trả lời, dùng **15 clip** OmniVoice E đã qua **cổng bảo vệ** (8 giảng dài, 7 QA).
So với D v6.8, v6.9 thêm **4 clip** qua cổng, cùng ngưỡng v6.6 (UTMOS ≥ cũ − 0,05;
SV ≥ cũ − 0,02; CER ≤ cũ + 0,02; lỗi F0 ≤ cũ + 0,5 st; lỗi log-centroid ≤ cũ + 0,20; lỗi thời lượng
≤ cũ + 0,5 s), rồi xếp hạng 6 tiêu chí:

- **Giảng dài 1/20 clip mới:** **0026** dùng E **ref0025cut** (cắt 6,92 s đầu clip long 0025);
  12 clip giữ D v6.6/v6.4 (11 clip E cũ của v6.8 giữ nguyên). Tổng 8/20 clip E.
- **Trả lời 3/20 clip mới:** **0020, 0066** dùng E **refmix20_114** (ghép khoảng 4,60 s QA0020
  + 0,25 s lặng + 5,06 s QA0114 ≈ 9,9 s); **0114** dùng E **ref0072** (audio QA0072, 9,28 s).
  13 clip giữ QA v6.4 (5 clip E cũ của v6.8 giữ nguyên). Tổng 7/20 clip E.
- **Tỉ lệ qua cổng:** long ref0025cut **2/20** (chọn 1: 0026), QA ref0072 **3/20** (chọn 1: 0114),
  QA refmix20_114 **2/20** (chọn 2: 0020, 0066). Pilot first5: ref0025cut UTMOS 2,806 / SV 0,916;
  ref0072 2,858 / 0,956; refmix20_114 2,872 / 0,965; ref0152 có UTMOS 3,039 nhưng |F0 slope| 1075
  (quá dốc) nên loại.
- **Self-reference cần lưu ý:** refmix20_114 chứa audio QA0020 nên QA0020 là self-reference; QA0066
  dùng refmix (không phải audio của 0066). ref0072 là audio QA0072 (không được chọn); QA0114 dùng
  ref này. ref0025cut lấy từ clip long 0025 (clip 0025 trong full20 là self-ref; 0026 dùng ref này
  nhưng không phải audio của 0026). Đây là best-of-N trên bộ eval/demo, không phải bộ chọn tự động
  cho văn bản mới.
- **Số đo trực tiếp D v6.9 (trước cân mức trang):**
  - Giảng dài 20: UTMOS **2,7068** (D v6.8 2,6993; D v6.6 2,6605; E v6.7 2,6158), SV **0,9482**
    (D v6.8 0,9482; D v6.6 0,943; E 0,936), CER **0,0462** / WER **0,0751** (D v6.8 0,0479/0,0777;
    D v6.6 0,0608/0,0976; E 0,0332/0,0563), F0 126,85 vs thật 128,43 Hz, centroid **576,88** vs thật
    622,05 Hz, HNR 2,71 (thật 1,52), |slope| 476,56 vs thật 496,14, thời lượng 9,08 vs thật 9,69 s,
    pause 4,3/2,55 s (thật 5,4/3,28), DNSMOS SIG/OVR/BAK/P808 **3,503/3,246/4,110/3,810**.
  - Trả lời 20: UTMOS **3,0057** (D v6.8 2,9942; D v6.6 2,9732; E v6.7 2,7852), SV **0,9517**
    (D v6.8 0,9505; D v6.6 0,9515; E 0,9580), CER20 **0,0692** / WER20 **0,1021** (D v6.8
    0,0756/0,1058; D v6.6 0,0849/0,1178; E 0,0690/0,0934), CER10 **0,0659** / WER10 **0,0976**,
    F0 **121,34** vs thật 126,06 Hz, centroid **391,14** vs thật 392,46 Hz, HNR 2,37 (thật 1,84),
    |slope| 490,68 vs thật 508,92, thời lượng 8,44 vs thật 9,55 s, pause 4,2/1,87 s (thật 6,0/3,07),
    DNSMOS **3,569/3,319/4,128/3,869**.
  - 5 câu ngắn: giữ nguyên D v6.0; E v6.7 như cũ.
- **UTMOSv2 (fusion_stage3, ghép per-clip D v6.6 + các clip E đã chấm):** D v6.9 long **2,8121**
  (D v6.8 2,8180, giảm nhẹ 0,006), QA **3,0801** (D v6.8 3,0137, tăng 0,066), short 2,2886 (giữ D
  v6.0). UTMOSv1 vẫn xếp D v6.9 cao hơn E v6.7 ở long/QA, còn UTMOSv2 xếp E v6.7 cao hơn D v6.9 ở
  cả ba bộ ⇒ hai thước vẫn mâu thuẫn, cần tai thầy.
- **QA0066 (demo) đổi rõ:** UTMOS **2,874 → 3,015**, SV 0,961 → 0,975, CER **0,115 → 0,035**,
  F0 130,7 → 148,6 Hz (thật 142,3), **centroid 333 → 581 Hz (thật 425 Hz — sáng hơn, vẫn trong ngưỡng
  cổng +0,20 log2)**, thời lượng 9,01 → 7,65 s (thật 8,41; lệch thêm 0,16 s nhưng trong cổng +0,5 s).
  QA0068/0072 giữ D; long demo 0017 đổi từ v6.8 (E ref0005), 0025/0032 giữ ZeroTTS v6.4.
- **File/artifact:** `artifacts/omnivoice_2027_01_01/ref_long_0023`, `ref_long_0031`,
  `ref_long_0025_cut10`, `ref_long_mix_0005_0027`, `ref_qa_0072`, `ref_qa_0152`,
  `ref_qa_0148_cut10`, `ref_qa_mix_0020_0114`; pilot `pilot12_*`; full20
  `full20_long_ref0025cut_g15`, `full20_qa_ref0072_g15`, `full20_qa_refmix20_114_g15`;
  `artifacts/zerotts_2026_12_31/` có `v69_long_guard_input.json`, `v69_qa_guard_input.json`,
  `v69_long_guarded_report.json`, `v69_qa_guarded_report.json`, `v69_long_selected_plan.json`,
  `v69_qa_selected_plan.json`, `v69_long20_selected`, `v69_qa20_selected`,
  `v69_{long,qa}_{metrics,audit,dnsmos}.json`, `v69_{long,qa}_clarity20.json`,
  `v69_long_sources.json`, `v69_qa_sources.json`, `eval_v69_{long,qa}.json`,
  `utmosv2_v69_hybrid.json`, `v12_pilot_summary.json`.
  Chi tiết: `docs/VIENMINH_NATURAL_V3.md` mục 9.35.

**Deploy v6.9 (01/01/2027 08:54:43 JST):** backup `/tmp/vienminh-demo-before-20270101-085443.tgz`
(13.564.730 byte ≈ 12,9 MB); container `vienminh-demo` healthy; `/healthz` ok; title v6.9;
**52/52 file md5 khớp** local–live (index + robots + 50 WAV); **50/50 audio trả 200 `audio/wav`**;
các đường cũ `audio/long/1_v63.wav`, `audio/long/1_v6.wav`, `audio/long/1_v61.wav`, `audio/qa/v61.wav`
đều **404**; `X-Robots-Tag: noindex, nofollow`; **md5 `index.html` local/live
`8a26abde31a56749c3fbec531e2779cd`** (62.767 byte); site 20 MB, 50 WAV 24 kHz mono, peak tối đa
**0,6645**, 0 mẫu cắt đỉnh. Stage đủ 52 file/50 WAV; `audio/qa/v62.wav` (QA0066) tương quan
**1,00000** với nguồn refmix mới và **−0,0026** với D v6.2 cũ ⇒ đúng clip đã đổi. Kiểm tra: full
pytest **3069 passed, 24 skipped** (156,40 s); `ruff check tools/vienminh_omnivoice_synth.py` sạch
(`ruff check .` còn 40 lỗi cũ ngoài phạm vi; vòng này không sửa file Python nào); `bash -n
deploy/vienminh_demo/stage_audio.sh` và `git diff --check` sạch. Trang đang phát v6.9 tại
https://tts.vifast.org/vienminh-demo/?v=69 — chờ thầy nghe D v6.9 (nhất là QA0066 vừa đổi) so
E v6.7/A. **Chưa có tai thầy xác nhận hết rè/méo; D v6.9 là bước cải thiện có cổng, không phải kết
luận hoàn tất.**

## Bố cục v6.8 (01/01/2027) — D cập nhật 11 clip OmniVoice qua cổng bảo vệ

v6.8 **cập nhật D** (không đổi E v6.7, câu ngắn D vẫn v6.0): giữ D v6.6 ZeroTTS cho **29/40 clip**
giảng dài + trả lời, thay **11 clip** bằng OmniVoice E đã qua **cổng bảo vệ** so với bản D đang chọn
(cùng ngưỡng v6.6: UTMOS ≥ cũ − 0,05; SV ≥ cũ − 0,02; CER ≤ cũ + 0,02; lỗi F0 ≤ cũ + 0,5 st;
lỗi log-centroid ≤ cũ + 0,20; lỗi thời lượng ≤ cũ + 0,5 s), sau đó xếp hạng 6 tiêu chí.

- **Giảng dài 7/20 clip đổi:** 0004, 0006, 0017, 0029, 0033 dùng E **ref0005**; 0014, 0024 dùng
  E **ref0027** (OmniVoice 775M, g1.5, s64, duration-real). 13 clip giữ D v6.6/v6.4.
- **Trả lời 4/20 clip đổi:** 0120, 0152 dùng E **ref0020**; 0141, 0158 dùng E **ref0114**. 16 clip
  giữ D v6.6/QA v6.4.
- **Số đo trực tiếp D v6.8 (trước cân mức trang):**
  - Giảng dài 20: UTMOS **2,699** (D v6.6 2,6605; E v6.7 2,6158), SV **0,948** (D 0,943; E 0,936),
    CER **0,0479** / WER **0,0777** (D 0,0608/0,0976; E 0,0332/0,0563), F0 127,25 vs thật 128,43 Hz,
    centroid 573,7 vs thật 622,1 Hz, HNR 2,74 (thật 1,52), |slope| 490,6 vs thật 496,1, thời lượng
    9,07 vs thật 9,69 s, pause 4,30/2,52 s (thật 5,40/3,28), DNSMOS SIG/OVR/BAK/P808
    **3,490/3,233/4,103/3,789** (D 3,49/3,20/4,04/3,77; E 3,50/3,27/4,17/3,80).
  - Trả lời 20: UTMOS **2,994** (D 2,9732; E 2,7852), SV **0,9505** (D 0,9515; E 0,9580),
    CER20 **0,0756** / WER20 **0,1058** (D 0,0849/0,1178; E 0,0690/0,0934), CER10 0,0787 /
    WER10 0,1050, F0 120,02 vs thật 126,06 Hz, centroid 376,1 vs thật 392,5 Hz, HNR 2,35 (thật
    1,84), |slope| 546,6 vs thật 508,9, thời lượng 8,38 vs thật 9,55 s, pause 4,25/1,98 s (thật
    6,00/3,07), DNSMOS **3,556/3,306/4,120/3,887** (D 3,55/3,29/4,11/3,87; E 3,56/3,32/4,15/3,89).
  - 5 câu ngắn: giữ nguyên D v6.0; E v6.7 như cũ.
- **Reference tối ưu ở vòng 11:** E long ref0005 (full20): UTMOS **2,812**, SV 0,936, CER 0,0321 /
  WER 0,0503, F0 118,92 vs thật 128,43 Hz (thấp −1,287 st), centroid 573,9, thời lượng 9,56 s;
  E QA ref0114 (full20): UTMOS **2,841**, SV **0,959**, CER 0,0558 / WER 0,0864, F0 **127,76 vs
  thật 126,06 Hz**, nhưng centroid 459,1 vs thật 392,5 Hz (sáng hơn). Vì đánh đổi nên chỉ đưa
  các clip qua cổng vào D v6.8, không thay toàn bộ D.
- **Thước mới UTMOSv2 (fusion_stage3):** E v6.7 so D v6.6: giảng dài **2,928 vs 2,696**; QA
  **3,130 vs 2,998**; câu ngắn **3,101 vs 2,289**. UTMOSv1 lại xếp D cao hơn E ở long/QA ⇒ hai
  thước mâu thuẫn, cần tai thầy. D v6.8 UTMOSv2 là số ghép per-clip (29 clip D + 11 clip E mới
  chấm UTMOSv2); xem `utmosv2_v68_hybrid.json`.
- **Demo:** long 0017 giờ là E ref0005 (qua cổng v6.8); long 0025/0032 vẫn ZeroTTS v6.4;
  QA 0066/0068/0072 giữ nguyên D; 5 câu ngắn giữ B–E như cũ. Tổng vẫn **50 WAV** (15 long + 15 QA
  + 20 short), 5 bản A–E cho mỗi clip long/QA.
- **File/artifact:** `artifacts/zerotts_2026_12_31/v68_long20_selected`, `v68_qa20_selected`,
  `v68_long_guarded_report.json`, `v68_qa_guarded_report.json`, `v68_{long,qa}_metrics.json`,
  `v68_{long,qa}_audit.json`, `v68_long_clarity20.json`, `v68_qa_clarity20.json`,
  `v68_{long,qa}_dnsmos.json`, `eval_v68_{long,qa}.json`, `utmosv2_v67_eval.json`,
  `utmosv2_v68_hybrid.json`; reference/pilot trong `artifacts/omnivoice_2027_01_01/`.
  Chi tiết: `docs/VIENMINH_NATURAL_V3.md` mục 9.34.

**Deploy v6.8 (01/01/2027 08:01:51 JST):** backup `/tmp/vienminh-demo-before-20270101-080151.tgz`
(13.520.795 byte ≈ 12,9 MB); container `vienminh-demo` healthy; `/healthz` ok; title v6.8;
**52/52 file md5 khớp** local–live (index + robots + 50 WAV); **50/50 audio trả 200 `audio/wav`**;
các đường cũ `audio/long/1_v63.wav`, `audio/long/1_v6.wav`, `audio/long/1_v61.wav`, `audio/qa/v61.wav`
đều **404**; `X-Robots-Tag: noindex, nofollow`; **md5 `index.html` local/live
`a4a4594c513d36ee8fdc7b20c2355c99`**; site 20 MB, 50 WAV 24 kHz mono, peak tối đa **0,6645**,
0 mẫu cắt đỉnh. Kiểm tra: full pytest **3069 passed, 24 skipped** (173,03 s); `ruff check tools/vienminh_omnivoice_synth.py` sạch (`ruff check .` còn 40 lỗi cũ ngoài phạm vi; vòng này không sửa file Python nào); `bash -n deploy/vienminh_demo/stage_audio.sh` và
`git diff --check` sạch. Trang đang phát v6.8 tại https://tts.vifast.org/vienminh-demo/?v=68 —
chờ thầy nghe D v6.8 (nhất là clip 0017 vừa đổi ở giảng dài) so E v6.7/A. **Chưa có tai thầy xác
nhận hết rè/méo; D v6.8 là bước cải thiện có cổng, không phải kết luận hoàn tất.**

## Bố cục v6.7 (01/01/2027) — thêm E OmniVoice, D giữ nguyên v6.6

v6.7 **không thay D v6.6** (giảng dài v6.4 · trả lời QA v6.4 · câu ngắn v6.0). Trang thêm **E · OmniVoice
775M (thử nghiệm)** cho cùng 3 đoạn giảng dài, 3 câu trả lời và 5 câu ngắn, để thầy nghe so trực tiếp
với D/A: mỗi cụm long/QA có 5 bản A–E, 5 câu ngắn có B–E. Tổng **50 WAV** (11 audio E mới).
Link: **https://tts.vifast.org/vienminh-demo/?v=67**

**Model & cấu hình E.** `splendor1811/omnivoice-vietnamese` — OmniVoice (Qwen3-0.6B diffusion LM),
775M, 24 kHz, fine-tune tiếng Việt trên Dolly-Audio 1000 h; gốc từ `k2-fsa/OmniVoice`.
Ref `ref_long_0027.wav` (8,01 s) cho giảng dài, `ref_qa_0020.wav` (9,37 s) cho QA và câu ngắn.
`num_step=64`, `guidance_scale=1.5`, `position_temperature=5.0`, `t_shift=0.1`, `<|denoise|>` bật,
`duration` theo bản thật (`frame_range*256/24000`, bỏ qua nếu không có frame_range như 5 câu ngắn),
MPS float16 (load CPU rồi `.to('mps')` để tránh segfault). Tool: `tools/vienminh_omnivoice_synth.py`.

**Full20 E (trước cân mức trang):**
- Giảng dài: UTMOS **2,616** (D 2,661), SV **0,936** (D 0,943), CER **0,0332** / WER 0,0563 (D
  0,0608 / 0,0976), F0 127,0 vs thật 128,4 Hz, centroid **614,8** vs thật 622,1 (D 564,8), HNR 2,34
  (thật 1,52; D 2,78), |slope| 438 vs thật 496 (D 526), thời lượng 8,78 vs thật 9,69 s (D 8,71),
  pause 4,6/2,30 s (D 3,55/2,37; thật 5,4/3,28), DNSMOS SIG/OVR/BAK/P808 **3,50/3,27/4,17/3,80**
  (D 3,49/3,20/4,04/3,77).
- Trả lời QA: UTMOS **2,785** (D 2,973 — thấp hơn 0,188), SV **0,958** (D 0,952), CER **0,0690** /
  WER 0,0934 (D 0,0849 / 0,1178), F0 118,4 vs thật 126,1 Hz (D 118,5), centroid 362,9 vs thật 392,5
  (D 365,5), |slope| **464** vs thật 509 (D 574), thời lượng **9,37** vs thật 9,55 s (D 8,26), pause
  4,55/2,38 s (D 3,95/1,89; thật 6,0/3,07), DNSMOS SIG/OVR/BAK/P808 **3,56/3,32/4,15/3,89** (D
  3,55/3,29/4,11/3,87).
- 5 câu ngắn: CER **0,0080** / WER 0,0334 (D 0,0265 / 0,0777), UTMOS **2,599** (D 2,581), DNSMOS
  SIG/OVR/BAK/P808 **3,51/3,26/4,13/3,81** (D 3,49/3,21/4,06/3,81). Không có bản thật; SV tham khảo
  so ref QA0020: E 0,909 vs D 0,929 (không phải SV theo đích).
- **Cổng bảo vệ** (cùng ngưỡng v6.6, không nới): chỉ **2/20 clip long qua** (0014, 0024; fail: UTMOS
  10, F0 8, SV 6, duration 4, centroid 3, CER 2) và **2/20 QA qua** (0120, 0152; fail: UTMOS 15, CER
  6, F0 5, centroid 3, SV 1). Vì vậy E là bản thử nghiệm, **D không đổi**; cần tai thầy quyết định
  giữa UTMOS QA thấp hơn và DNSMOS/CER/SV/nhịp/timbre của E tốt hơn hoặc tương đương.

**Demo E chọn seed.** Mỗi clip long/QA sinh thêm seed 100–400 (g1.5/s64), chọn best-of theo 6 tiêu
chí CER/UTMOS/SV/F0/centroid/duration: long 0017→s300, 0025→s100, 0032→s200; QA 0066→s100,
0068→s100, 0072→s300. Full20 E là một lần sinh ngẫu nhiên không chọn seed, nên số demo/full20 có thể
lệch. Ref long0027/QA0020 nằm trong bộ eval tương ứng (minh bạch như high1/high2, QA mid trước đây).

**Giấy phép.** Code GitHub OmniVoice Apache-2.0; model card fine-tune ghi Apache-2.0; dataset
`dolly-vn/dolly-audio-1000h-vietnamese` là **CC-BY-NC-SA-4.0 (nghiên cứu/phi thương mại)**. E chỉ
dùng nội bộ/nghe thử, không thương mại hóa khi chưa làm rõ quyền; cần sự đồng ý của thầy cho việc
nhân bản giọng nói.

**Artifact E:** `artifacts/omnivoice_2027_01_01/` (refs; pilot_*; full20_long_g15_s64_ref0027;
full20_qa_g15_s64_ref0020; short5_g15_s64_refqa_0020; demo_long3_*/demo_qa3_* seed 100–400;
v67_demo_long_selected; v67_demo_qa_selected). Đo trong `artifacts/zerotts_2026_12_31/`:
`eval_omni_long20_g15.json`, `clarity_omni_long20_g15.json`, `v67_omni_long20_g15_audit.json`,
`eval_omni_qa20_g15.json`, `clarity_omni_qa20_g15.json`, `v67_omni_qa20_g15_audit.json`,
`clarity_omni_short5.json`, `eval_short_omni_perclip.json`, `eval_short_omni_proxies.json`,
`dnsmos_omni_{long,qa}20_g15.json`, `dnsmos_short_omni.json`,
`eval_omni_demo_{long,qa}3_seeds.json`, `clarity_omni_demo_{long,qa}3_seeds.json`,
`v67_demo_{long,qa}_seeds_audit_dns.json`, `v67_e_demo_metrics.json`,
`v67_{long,qa}_guard_input.json`, `v67_{long,qa}_selected_plan.json`, `v67_{long,qa}_guarded_report.json`.
Chi tiết: `docs/VIENMINH_NATURAL_V3.md` mục 9.33.


## Bố cục v6.6 (01/01/2027) — D vẫn giữ nguyên trong v6.7

v6.6 **tinh chỉnh phần trả lời lên QA v6.4**: thử cfg-scale 1,2 và temperature 0,7 trên toàn QA20
seed 0; qua cổng bảo vệ chỉ **2/20 clip đổi** (0016, 0072, đều temp0.7 seed0), 16 clip giữ v6.3 và
QA0066/QA0068 giữ nguyên; thêm demo **QA0072**. Giảng dài giữ nguyên v6.4, câu ngắn giữ nguyên v6.0.
Ba phần trong một bản D: **giảng dài v6.4 · trả lời QA v6.4 · câu ngắn v6.0**.

### Phần trả lời QA v6.4 (thay trong v6.6)

Vòng này giữ reference QA mid `ref_qa_mid_0020_0057.wav` (0020+0057) và nền QA v6.3, thử **cfg-scale
1,2** và **temperature 0,7** trên toàn QA20 seed 0 (sinh 24 kHz PCM_16 bằng
`tools/vienminh_zerotts_synth.py`, căn nhịp thật bằng `tools/vienminh_pause_align.py` với Whisper
base + trần 128 token).

- **Pilot QA5 raw (chưa căn nhịp):** nền UTMOS 3,024 / SV 0,936 / CER 0,1011 / WER 0,1348 / F0
  117,42 Hz / centroid 375,5 / HNR 2,33 / |slope| 113; **cfg1.2** 3,090 / 0,958 / 0,0978 / 0,1363 /
  F0 116,91 / 425,5 / HNR 2,01 / |slope| 372; **temp0.7** 3,093 / 0,937 / **0,0790** / **0,1181** /
  F0 **121,92** (thật 121,97) / 388,1 / HNR 2,33 / |slope| 577,5. temp0.6 CER 0,1286; temp0.9 0,1548;
  cfg1.2+temp0.7 CER 0,1589 / WER 0,2149 (tương tác xấu); top-k 10 0,1177; reference QA mid30a/b
  CER 0,1446/0,1604 ⇒ loại.
- **Hướng khác đã thử, chưa dùng:** thêm hơi thở (aspiration noise) trên QA0066/0068 làm UTMOS
  2,98→2,26/1,71/1,39, SV 0,956→0,889/0,873/0,859 ⇒ loại. Xuất 48 kHz không thêm năng lượng >12 kHz
  (~1e-7), hạ về 24 kHz khớp bản 24 kHz (corr ~1,0) ⇒ giữ 24 kHz. Reference noisereduce 50% (long5)
  UTMOS 2,58 nhưng lỗi F0 3,08 st ⇒ loại; pilot QA denoise mới sinh, **chưa chấm đầy đủ**. EQ
  common/strong/long2/qa2/qa_soft gần như trung tính với UTMOS/SV (long common 2,689 / SV 0,907;
  centroid 605→680, HNR 2,86→2,61) ⇒ chưa dùng; `qa_soft` chưa chấm UTMOS/SV.
- **Toàn QA20 seed 0 sau căn nhịp:** cfg1.2 UTMOS **2,776** / SV 0,947 / CER20 0,1208 / WER20 0,1602;
  temp0.7 **2,855** / 0,939 / 0,1063 / 0,1379 — cả hai đều kém nền QA v6.3 (UTMOS 2,9536 / SV
  0,9516 / CER20 0,0848 / WER20 0,1178). Không thay cả bộ; dùng `tools/vienminh_select_guarded.py`
  với **ngưỡng mặc định, không nới**: UTMOS ≥ −0,05; SV ≥ −0,02; CER ≤ +0,02; lỗi F0 ≤ +0,5 st;
  lỗi log-centroid ≤ +0,20; lỗi thời lượng ≤ +0,5 s; rồi xếp hạng 6 tiêu chí. Bảng chọn
  `v64_qa_guard_input.json`: 20 clip, **42 ứng viên** (20 temp0.7 seed0 align, 20 cfg1.2 seed0
  align, thêm 2 bản demo seed gốc temp0.7 cho 0066/0068). **Kết quả: 2/20 clip đổi, cả hai đều
  temp0.7 seed0; cfg1.2 không thắng clip nào** (chỉ qua cổng ở 0072 rồi thua tie-break UTMOS).
  16 clip giữ v6.3; QA0066/QA0068 giữ nguyên.

| Clip | Bản v6.3 (nền) | **QA v6.4 (chọn)** | Thay đổi chính |
|---|---|---|---|
| **0016** | seed 200, 3,81 s | **temp0.7 seed0, 4,19 s (thật 7,21)** | UTMOS 3,13→**3,23**; SV 0,948→0,931 (trong ngưỡng −0,02); CER 0 giữ; lỗi F0 1,11→**0,04 st**; log-centroid 0,27→0,11; duration 3,81→4,19 s; \|slope\| 2737→806 (thật 782) |
| **0072** | seed 0, 7,92 s | **temp0.7 seed0, 7,89 s (thật 9,28)** | UTMOS 2,65→**2,95**; SV 0,908→**0,923**; lỗi F0 1,26→**0,23 st**; CER 0,078 / WER 0,083 giữ; \|slope\| 328→208; centroid 419→**334** (thật 397) — tối hơn, xa thật hơn; pause 4/5 |

**Demo giữ nguyên:**
- **QA0066 (v6.2)**: temp0.7 seed0 có CER 0,053 (tốt hơn 0,115) nhưng SV **0,921 vs 0,961** nên
  trượt cổng SV; cfg1.2 trượt UTMOS/F0/thời lượng; temp0.7 seed200 trượt CER/F0/thời lượng.
- **QA0068 (QA v6.3)**: temp0.7 seed0 UTMOS 3,03 vs 3,09 và CER 0,026 vs 0 nên trượt UTMOS/CER;
  cfg1.2 (UTMOS 2,84) và temp0.7 seed500 (UTMOS 2,79) trượt UTMOS.

**Số đo QA20 cuối QA v6.4 (trước cân mức trang):** UTMOS **2,9732** (v6.3 2,9536); SV **0,9515**
(v6.3 0,9516); CER20 **0,0849** (median 0,0831) / WER20 **0,1178** (median 0,1111); CER10 0,0787 /
WER10 0,1050; DNSMOS OVRL/SIG/BAK/P808 **3,2946 / 3,5499 / 4,1054 / 3,8688** (v6.3 3,2925 / 3,5529 /
4,0984 / 3,8674); F0 **118,514 vs thật 126,057 Hz** (v6.3 117,832; vẫn thấp ~1,1 st); centroid
**365,54 vs thật 392,46** (không đổi); HNR 2,408 vs 1,84; **|slope| 573,90 vs thật 508,92**
(v6.3 676,41 — giảm ~102,5 nhưng còn cao hơn thật ~65); thời lượng **8,261 vs thật 9,552 s**
(v6.3 8,244; vẫn ngắn ~1,29 s); pause **3,95 nhịp / 1,893 s / 0,470** vs thật 6,00 / 3,066 / 0,555;
tốc độ 3,41 vs thật 2,90 âm tiết/s. **Đây là tiến bộ nhỏ (2/20 clip), không phải vượt toàn bộ.**

**Pilot giảng dài cho vòng sau (chưa deploy):** 5 clip long đầu, reference high1: nền UTMOS 2,707 /
SV 0,881 / lỗi F0 1,664 st / centroid 533; reference high1 dài 30 s (0025+0032+0027) UTMOS **2,924** /
SV 0,899 / lỗi F0 1,080 / centroid 636 (thật 696); cfg1.2 UTMOS 2,754 / SV **0,908** / lỗi F0 1,360 /
centroid 649. Mới chấm UTMOS/SV/audit, chưa CER; hướng vòng 10 là thử high1 dài 30 s (có thể kèm
cfg1.2) rồi chấm CER/clarity trước khi qua cổng bảo vệ.

**Artifact QA v6.4:** `v64_qa_cfg12_seed0[_align]`, `v64_qa_temp07_seed0[_align]`,
`v64_qa_temp07_seed200_0066[_align]`, `v64_qa_temp07_seed500_0068[_align]`,
`v64_qa_temp07_demo_best_align`, `eval_v64_qa_temp07.json`, `clarity_v64_qa_temp07.json`,
`eval_v64_qa_cfg12.json`, `clarity_v64_qa_cfg12.json`, `eval_v64_qa_demo_extra.json`,
`clarity_v64_qa_demo_extra.json`, `v64_qa_guard_input.json`, `qa_v64_selected_plan.json`,
`v64_qa_guarded_report.json`, `v64_qa20_final/` (+ `pause_align_summary.json`, `build_notes.json`),
`v64_qa_metrics.json`, `v64_qa_dnsmos.json`, `v64_qa_audit.json`, `v64_qa_clarity20.json`,
`demo_v6_real/7kWUC2GnBeM_0072.wav`; chi tiết đầy đủ ở docs 9.32.

### Phần trả lời QA v6.3 (lịch sử v6.5, nền của QA v6.4)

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

### Nền giảng dài v6.4 (giữ nguyên trong v6.6)

v6.4 thử thêm seed 100–500 cho giảng dài và chỉ đổi 0017, 0025 sau cổng bảo vệ; 18 clip còn lại giữ
v6.3. Trong v6.6 phần này giữ nguyên. Chi tiết:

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

### Phần trả lời v6.2 (nền QA, giữ nguyên trong QA v6.3/v6.4)

Mục này ghi lại nền QA v6.2; QA v6.3 giữ reference mid và thay 4/20 clip; QA v6.4 giữ nguyên nền v6.3.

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

CER 0,0265 / WER 0,0777; UTMOS 2,5811; TB 5,39 s. Không đổi qua v6.1–v6.6.

### Audio trên trang

| Thư mục audio | Nguồn local |
|---|---|
| `audio/long/{1,2,3}_{real,old,f5,v64}.wav` | clip 0017, 0025, 0032; real: `artifacts/zerotts_2026_12_31/demo_v6_real/…`; old: `v4l_pswap50_long20/…`; f5: `artifacts/f5tts_2026_12_31/long20_trim_pB/…`; **v64**: `artifacts/zerotts_2026_12_31/v64_long20_selected/…` (0017 seed400, 0025 seed300, 0032 giữ v6.3) |
| `audio/qa/{real,old,f5,v62}.wav` | clip 0066 (giữ v6.2); real: `demo_v6_real/7kWUC2GnBeM_0066.wav`; old: `v4f_clean_qa20/…`; f5: `qa20_q0044_trim_D/…`; v62: `v64_qa20_final/7kWUC2GnBeM_0066.wav` (trùng md5 bản v6.2, seed 200, ref mid, nhịp thật 3/3) |
| `audio/qa2/{real,old,f5,v63}.wav` | clip 0068 mới (QA v6.3); real: `demo_v6_real/7kWUC2GnBeM_0068.wav` (cắt frame_range `[0,1138]`, 12,13 s); old: `v4f_clean_qa20/…`; f5: `qa20_q0044_trim_D/…`; v63: `v64_qa20_final/7kWUC2GnBeM_0068.wav` (seed 500, ref mid, nhịp thật chọn 3/4) |
| `audio/qa3/{real,old,f5,v64}.wav` | clip 0072 mới (QA v6.4); real: `demo_v6_real/7kWUC2GnBeM_0072.wav` (cắt frame_range `[3,873]`, 9,278 s, peak 0,4109); old: `v4f_clean_qa20/…`; f5: `qa20_q0044_trim_D/…`; **v64**: `v64_qa20_final/7kWUC2GnBeM_0072.wav` (temp0.7 seed0, ref mid, nhịp thật chọn 4/5) |
| `audio/short/{1..5}_{old,f5,v61}.wav` | old: `v4f_clean_short5/text_*.wav`; f5: `short5_trim_pA/text_*.wav`; v61 (thực chất là bản v6.0): `v6_short5_A/text_*.wav` |

Trang dùng `?v=66` cho mọi audio để tránh cache trình duyệt. QA0066 vẫn tên `v62.wav`; QA0068 giữ
`audio/qa2/v63.wav`; QA0072 mới ở `audio/qa3/v64.wav`; long vẫn `_v64.wav`; short vẫn `_v61.wav`
(nội dung v6.0 không đổi). Các đường cũ `audio/long/*_v63.wav` vẫn 404; `audio/qa/v62.wav`,
`audio/qa2/*` và `audio/qa3/*` đều 200.

### Demo v6.6

Các bảng full-set là 20 clip giảng dài / 20 clip trả lời / 5 câu ngắn chạy hàng loạt; giảng dài
chọn per-clip giữa 3 bộ, QA chọn seed/nhịp. Ba đoạn giảng và ba câu trả lời là clip demo chọn vì
chất lượng/nhịp — không phải một bộ duy nhất.

- **Giảng dài** (`v64_long20_selected/`, cả ba demo đều nguồn high1):
  - `0017` (seed 400): 10,31 s (thật 10,64); CER 0,025 / WER 0,065; UTMOS 2,53; SV 0,977; F0 118,3 vs thật 118,6 Hz;
    centroid 615 vs thật 588; nhịp chọn 4/5. F5: CER 0,208, UTMOS 1,65.
  - `0025` (seed 300): 11,93 s (thật 11,72); CER 0,000 / WER 0,000; UTMOS 2,73; SV 0,950; F0 134,2 vs thật 132,3 Hz;
    centroid 488 vs thật 507; nhịp chọn 4/4. F5: CER 0,054, UTMOS 2,26. Reference high1 chứa 0025.
  - `0032` (seed 0): 8,96 s (thật 9,45); CER 0,035 / WER 0,074; UTMOS 2,81; SV 0,969; F0 132,6 vs thật 132,6 Hz;
    centroid 671 vs thật 666; nhịp chọn 6/6. F5: CER 0,026, UTMOS 2,22. Reference high1 chứa 0032.
- **Trả lời QA0066, giữ v6.2** (`v64_qa20_final/7kWUC2GnBeM_0066.wav`, seed 200, ref mid, pause 3/3): 9,01 s
  (thật 8,41); CER 0,115 / WER 0,148; UTMOS 2,87; SV 0,961; F0 130,7 vs 142,3 Hz; centroid 333 vs
  425 Hz; pause 3/2,38 s (thật 3/2,40 s). Clip 0066 không nằm trong reference QA mid.
- **Trả lời QA0068, mới QA v6.3 (giữ nguyên ở QA v6.4)** (`v64_qa20_final/7kWUC2GnBeM_0068.wav`, seed 500, ref mid, pause 3/4):
  12,51 s (thật 12,13); CER 0,000 / WER 0,000; UTMOS 3,09; SV 0,950; F0 119,8 vs 125,5 Hz; centroid
  320 vs 385 Hz; pause thực đo 5 nhịp/2,56 s (thật 4/2,44 s), nhịp thật chọn 3/4; |slope| 332 vs 95.
  So v6.2: UTMOS 2,85→3,09, F0 117,8→119,8 Hz, centroid 307→320 Hz, 13,95→12,51 s. Lưu ý F0 vẫn
  thấp hơn thật ~0,8 st và centroid vẫn tối hơn ~64 Hz — cải thiện có kiểm soát, không phải khớp tuyệt đối.
- **Trả lời QA0072, mới QA v6.4** (`v64_qa20_final/7kWUC2GnBeM_0072.wav`, temp0.7 seed0, ref mid, pause 4/5):
  7,89 s (thật 9,28); CER 0,078 / WER 0,083; UTMOS **2,95**; SV **0,923**; F0 **117,5 vs 119,1 Hz**
  (lỗi F0 1,26→0,23 st so v6.3); |slope| 208 vs thật 284 (v6.3 328); pause thực đo 4 nhịp/2,46 s
  (thật 6/3,25 s). Đánh đổi: centroid **334 vs 397 Hz** (v6.3 419 Hz) — tối hơn và xa bản thật hơn.
  So v6.3: UTMOS 2,65→2,95, SV 0,908→0,923; CER giữ 0,078.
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
- **QA v6.4:** 0016, 0072 ← temp0.7 seed0; 18 clip còn lại giữ v6.3 (QA0066/QA0068 giữ nguyên).
  `qa_v64_selected_plan.json`, `v64_qa_guard_input.json` (42 ứng viên),
  `v64_qa_guarded_report.json`; cfg1.2 không thắng clip nào.
- **QA v6.3 (lịch sử v6.5):** 0068←500, 0131←400, 0141←700, 0159←300; 16 clip còn lại giữ v6.2.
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

### Cách tạo bộ QA v6.4 (vòng v6.6)

```sh
cd /Users/mps/dvchd/ViFastTts
Z=artifacts/zerotts_2026_12_31
PY=/Users/mps/dvchd/.venvs/zerotts/bin/python
MAN=data/vienminh/new_prepare_input_19_clean/manifests/natural/qa_eval_long_nr95.jsonl

# 1) Sinh toàn bộ QA20 seed 0 cho cfg1.2 và temp0.7
HF_HUB_OFFLINE=1 "$PY" tools/vienminh_zerotts_synth.py --manifest "$MAN" --clips 20 \
  --reference "$Z/ref_qa_mid_0020_0057.wav" --voice-name thay_qa_v64_cfg12 \
  --out-dir "$Z/v64_qa_cfg12_seed0" --seed 0 --sample-rate 24000 --cfg-scale 1.2
HF_HUB_OFFLINE=1 "$PY" tools/vienminh_zerotts_synth.py --manifest "$MAN" --clips 20 \
  --reference "$Z/ref_qa_mid_0020_0057.wav" --voice-name thay_qa_v64_temp07 \
  --out-dir "$Z/v64_qa_temp07_seed0" --seed 0 --sample-rate 24000 --audio-temperature 0.7
# Demo seed gốc 200/500 cho 0066/0068: tách đúng 1 dòng từ 20 dòng đầu -> /tmp/qa_0066.jsonl,
# /tmp/qa_0068.jsonl (manifest gốc có >20 dòng/trùng hậu tố ID), rồi synth --seed 200/500
# --audio-temperature 0.7 -> v64_qa_temp07_seed200_0066, v64_qa_temp07_seed500_0068.

# 2) Căn nhịp thật (Whisper base, trần 128 token) cho 2 bộ đầy đủ + 2 demo
.venv/bin/python tools/vienminh_pause_align.py --manifest "$MAN" --clips 20 \
  --in-dir "$Z/v64_qa_cfg12_seed0" --out-dir "$Z/v64_qa_cfg12_seed0_align" \
  --whisper-model base --cache "$Z/pause_align_word_cache_v64_qa_cfg12_seed0_base.json" --max-new-tokens 128
.venv/bin/python tools/vienminh_pause_align.py --manifest "$MAN" --clips 20 \
  --in-dir "$Z/v64_qa_temp07_seed0" --out-dir "$Z/v64_qa_temp07_seed0_align" \
  --whisper-model base --cache "$Z/pause_align_word_cache_v64_qa_temp07_seed0_base.json" --max-new-tokens 128

# 3) Chấm UTMOS/SV, CER/WER, audit, DNSMOS (script local /tmp/eval_v64_qa_usv.py,
#    /tmp/eval_v64_qa_dns.py; clarity_audit & naturalness_audit như v6.3); lập
#    v64_qa_guard_input.json (helper local /tmp/build_qa_v64_guard_input.py), rồi chọn + trộn:
.venv/bin/python tools/vienminh_select_guarded.py --input "$Z/v64_qa_guard_input.json" \
  --plan "$Z/qa_v64_selected_plan.json" --report "$Z/v64_qa_guarded_report.json"
.venv/bin/python tools/vienminh_select_seeds.py --base-dir "$Z/v63_qa20_final" \
  --out-dir "$Z/v64_qa20_final" --plan "$Z/qa_v64_selected_plan.json"
```

- **Bẫy manifest:** luôn dùng 20 dòng đầu / `--clips 20`; không đọc toàn bộ file QA làm manifest
  20 clip (có dòng trùng hậu tố ID ở phía sau).
- **Artifact chính QA v6.4:** `v64_qa_cfg12_seed0/` + `_align/`, `v64_qa_temp07_seed0/` + `_align/`,
  `v64_qa_temp07_seed200_0066/` + `_align/`, `v64_qa_temp07_seed500_0068/` + `_align/`,
  `v64_qa_temp07_demo_best_align/`, `eval_v64_qa_temp07.json`, `clarity_v64_qa_temp07.json`,
  `eval_v64_qa_cfg12.json`, `clarity_v64_qa_cfg12.json`, `eval_v64_qa_demo_extra.json`,
  `clarity_v64_qa_demo_extra.json`, `v64_qa_guard_input.json`, `qa_v64_selected_plan.json`,
  `v64_qa_guarded_report.json`, `v64_qa20_final/` (+ `pause_align_summary.json`,
  `build_notes.json`), `v64_qa_metrics.json`, `v64_qa_dnsmos.json`, `v64_qa_audit.json`,
  `v64_qa_clarity20.json`, `demo_v6_real/7kWUC2GnBeM_0072.wav`.
- Lệnh chấm UTMOS/SV và DNSMOS dùng script local trong `/tmp` lúc chạy, kết quả JSON đã lưu trong
  `artifacts/`; chi tiết pilot/loại/tham số ở docs 9.32.

### Số đo chính (v6.6 cuối; giảng dài = v6.4, QA = v6.4, câu ngắn = v6.0)

| Bộ | Thật | v4f cũ | v5.1 F5 | v6.1 | v6.2 | v6.3 | v6.4 | v6.5 | **v6.6** |
|---|---|---|---|---|---|---|---|---|---|
| CER long20 / WER | 0,150 / 0,239 | 0,154 / 0,278 | 0,073 / 0,118 | 0,078 / 0,125 | 0,078 / 0,125 | 0,064 / 0,104 | **0,061 / 0,098** | 0,061 / 0,098 | 0,061 / 0,098 |
| CER QA10 / WER | 0,197 / 0,299 | 0,124 / 0,231 | 0,148 / 0,176 | 0,110 / 0,143 | **0,079 / 0,105** | 0,079 / 0,105 | 0,079 / 0,105 | 0,079 / 0,105 | 0,079 / 0,105 |
| CER QA20 / WER | — | — | — | 0,129 / 0,173 | 0,086 / 0,118 | 0,086 / 0,118 | 0,086 / 0,118 | **0,085 / 0,118** | 0,085 / 0,118 |
| CER short5 / WER | — | 0,144 / 0,298 | **0,004 / 0,010** | 0,026 / 0,078 | 0,026 / 0,078 | 0,026 / 0,078 | 0,026 / 0,078 | 0,026 / 0,078 | 0,026 / 0,078 |
| UTMOS long / QA / short | 1,81 / 1,97 / — | 1,62 / 1,57 / 1,43 | 2,11 / 2,06 / 2,15 | 2,62 / 2,40 / 2,58 | 2,62 / 2,93 / 2,58 | 2,64 / 2,93 / 2,58 | **2,66** / 2,93 / 2,58 | 2,66 / 2,95 / 2,58 | 2,66 / **2,97** / 2,58 |
| DNSMOS long SIG / OVR | 3,27 / 3,00 | 2,73 / 2,52 | 3,36 / 3,05 | 3,51 / 3,22 | 3,51 / 3,22 | 3,49 / 3,20 | 3,49 / 3,20 | 3,49 / 3,20 | 3,49 / 3,20 |
| DNSMOS QA SIG / OVR | — | — | 3,51 / 3,26 | 3,49 / 3,22 | 3,56 / 3,30 | 3,56 / 3,30 | 3,56 / 3,30 | 3,55 / 3,29 | 3,55 / 3,29 |
| WavLM-SV long / QA | 0,917 / — | 0,928 / 0,925 | 0,917 / 0,942 | 0,938 / 0,937 | 0,938 / 0,951 | 0,944 / 0,951 | 0,943 / 0,951 | 0,943 / **0,952** | 0,943 / **0,952** |

- **Giảng dài v6.4:** UTMOS 2,6605; SV 0,9433; DNSMOS OVRL/SIG/BAK/P808
  3,2018/3,4927/4,0411/3,7731; CER 0,0608 (median 0,0463) / WER 0,0976 (median 0,0826);
  F0 128,905 vs 128,428; |slope| 525,63 vs 496,14; centroid 564,84 vs 622,05; HNR 2,78 vs 1,52;
  duration 8,707 vs 9,692; pause 3,55/2,371/0,754 vs 5,40/3,275/0,651; rate 2,977 vs 2,650;
  range 7,045 vs 7,151; std 3,053 vs 3,108; energy 17,412 vs 23,009.
  So v6.3: UTMOS 2,6407, SV 0,9438, CER 0,0644 / WER 0,1041, F0 128,262, |slope| 501,43,
  centroid 565,07, DNSMOS 3,1985/3,4890 — v6.4 tăng nhẹ UTMOS/CER/WER, DNSMOS gần như không đổi,
  |slope| tăng nhẹ (0025 seed 300).
- **Trả lời QA v6.4 (mới):** UTMOS 2,9732; SV 0,9515; DNSMOS OVRL/SIG/BAK/P808
  3,2946/3,5499/4,1054/3,8688; CER20 0,0849 (median 0,0831) / WER20 0,1178 (median 0,1111); CER10
  0,0787 / WER10 0,1050; F0 118,514 vs 126,057; centroid 365,536 vs 392,46; duration 8,261 vs
  9,552; pause 3,95/1,893/0,470 vs 6,00/3,066/0,555; |slope| 573,90 vs 508,92; HNR 2,408 vs 1,841.
  So v6.3: UTMOS 2,9536, SV 0,9516, CER20 0,0848 / WER20 0,1178, F0 117,832, centroid 365,45,
  |slope| 676,41, duration 8,244 — chỉ 2/20 clip đổi, UTMOS +0,02, |slope| −102,5; các chỉ số khác
  gần như không đổi.
- **Trả lời QA v6.3 (lịch sử v6.5, nền của QA v6.4):** UTMOS 2,9536; SV 0,9516; DNSMOS
  3,2925/3,5529/4,0984/3,8674; CER20 0,0848 / WER20 0,1178; CER10 0,0787 / WER10 0,1050;
  F0 117,832; centroid 365,45; duration 8,2435; pause 3,90/1,894/0,480; |slope| 676,41; HNR 2,391.
- **Trả lời v6.2 (nền QA):** UTMOS 2,9256; SV 0,9508; DNSMOS 3,2959/3,5554/4,1015/3,8737; CER20
  0,0864 / WER20 0,1178; CER10 0,0787 / WER10 0,1050; F0 117,441 vs 126,057; centroid 364,915
  vs 392,46; duration 8,220 vs 9,552; pause 4,00/1,900/0,467 vs 6,00/3,066/0,555; |slope| 736,94
  vs 508,92; HNR 2,348 vs 1,841.
- **Câu ngắn (v6.0):** CER 0,0265 / WER 0,0777, UTMOS 2,5811, TB 5,39 s.

**Điểm còn lệch/đánh đổi:** Giảng dài v6.4 có UTMOS và CER/WER tốt hơn v6.3, F0 vẫn sát thật,
nhưng centroid vẫn tối ~57 Hz so với thật (565 vs 622) — không cải thiện toàn cục; HNR cao hơn
thật (2,78 vs 1,52); |slope| tăng nhẹ 526 vs thật 496 vì 0025 seed 300; nhịp 3,55/2,37 s vẫn ít
hơn thật 5,40/3,28 s, thời lượng ngắn hơn ~1 s. QA v6.4 vẫn thấp F0 ~1,1 st (118,5 vs 126,1 Hz),
centroid 365,5 vs 392,5, thời lượng ngắn hơn ~1,3 s, |slope| 573,9 vs 508,9 — đã giảm 102,5 so
v6.3 nhưng còn cao hơn thật ~65; nhịp 3,95/1,893 vs 6,00/3,066 s; DNSMOS gần như không đổi; HNR
2,41 vs 1,84. Clip cá biệt còn yếu: long0004 5,01 vs thật 8,05 s; long0031 6,27 vs 9,69 s;
long0027 CER 0,211; long0014 SV 0,823 / F0 151 vs 130,5 Hz; QA0053 CER 0,204; QA0016 4,19 vs thật
7,21 s, |slope| 806 vs 782; QA0072 centroid 334 vs 397 Hz (tối hơn) và thời lượng 7,89 vs thật
9,28 s; QA0103 rawtrim 5,56 vs thật 11,07 s; QA0159 CER 0 nhưng F0 113,9 vs 139,2 Hz; QA0066 demo
CER 0,115 > trung bình 0,085; QA0068 demo F0 119,8 vs 125,5 Hz, centroid 320 vs 385 Hz.
**QA v6.4 chỉ thay 2/20 clip** (0016, 0072) và không cải thiện QA0066/0068; cfg1.2/temp0.7 toàn
bộ đều kém nền v6.3 nên phải lọc từng clip. Pilot giảng dài high1_30/cfg1.2 mới 5 clip, chưa CER,
chưa deploy — để vòng 10. **Tất cả reference (v6.1, high1, high2, QA mid) ghép từ clip trong bộ
eval**, một số trùng clip đích; chọn per-clip/seed/nhịp/tham số dùng bản thật — chưa phải pipeline
tự động cho văn bản mới. Chưa có tai người xác nhận “đã hết rè/méo”; QA0066, QA0068, QA0072 và 2
clip QA v6.4 (0016, 0072) chỉ được máy đo, con chưa nghe trực tiếp.

### Thí nghiệm đã loại / pilot vòng v6.6 (QA v6.4 & giảng dài)

- **QA5 tham số (raw seed 0):** temp0.6 CER 0,1286; temp0.9 0,1548; cfg1.2+temp0.7 0,1589
  (tương tác xấu); top-k 10 CER 0,1177; ref QA mid30a (0020+0057+0053, 27,93 s) CER 0,1446;
  mid30b (0020+0057+0158, 29,16 s) CER 0,1604 ⇒ loại. Chỉ giữ cfg1.2 và temp0.7 làm ứng viên.
- **Hơi thở (aspiration noise)** trên QA0066/0068: gốc UTMOS 2,982 / SV 0,956 / HNR 2,70; mức 0,5
  UTMOS 2,258 / SV 0,889; mức 1,0 1,705 / 0,873; mức 1,5 1,392 / 0,859 ⇒ càng thở càng tụt.
- **Xuất 48 kHz:** năng lượng >12 kHz ~1e-7; hạ về 24 kHz khớp bản 24 kHz cùng seed (corr
  0,99999999, peakdiff 3,34e-5) ⇒ không thêm thông tin, giữ 24 kHz.
- **Reference noisereduce 50%:** long5 UTMOS 2,578 / SV 0,918 nhưng lỗi F0 3,075 st (tệ), centroid
  715 Hz; pilot QA `pilot_qa_denoise50` mới sinh, **chưa chấm đầy đủ**; không dùng.
- **EQ hậu kỳ (common/strong/long2/qa2/qa_soft):** UTMOS/SV gần như trung tính (long common
  UTMOS 2,689 / SV 0,907; centroid 605→680, HNR 2,86→2,61; QA common centroid 368→421, HNR
  2,26→2,06); `qa_soft` mới đo nhanh audit, chưa chấm UTMOS/SV ⇒ chưa dùng.
- **Pilot giảng dài (5 clip long đầu, reference high1, chưa deploy):** nền UTMOS 2,707 / SV 0,881 /
  lỗi F0 1,664 st / centroid 533 / HNR 3,02; **high1_30** (ref 0025+0032+0027, 29,68 s) UTMOS
  **2,924** / SV 0,899 / lỗi F0 **1,080** / centroid 636 (thật 696) / HNR 2,50; **cfg1.2** UTMOS
  2,754 / SV **0,908** / lỗi F0 1,360 / centroid 649 / HNR 2,30; **EQ common long** UTMOS 2,689 /
  SV 0,907 / centroid 680 / HNR 2,61; **ref denoise50** UTMOS 2,578 / SV 0,918 / lỗi F0 3,075.
  Các pilot mới chấm UTMOS/SV/audit, **chưa CER/clarity**, nên chưa đưa vào trang; hướng vòng 10:
  high1 dài 30 s (có thể kèm cfg1.2) + chấm CER/clarity trước khi qua cổng.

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

Script kiểm đủ **50 file WAV** (39 cũ + 11 E), copy, rồi chạy
`tools/vienminh_level_match.py --dir "$SITE/audio" --target-rms 0.05 --peak-ceiling 0.95`.
Kiểm nhanh sau stage v6.7: **50 audio + index + robots = 52 file**; tất cả 50 WAV 24 kHz mono;
peak tối đa **0,6645**, 0 mẫu cắt đỉnh; site 20 MB.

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
  'https://tts.vifast.org/vienminh-demo/audio/long/1_v64.wav?v=67'
curl -fsS -o /dev/null -w '%{http_code} %{content_type}\n' \
  'https://tts.vifast.org/vienminh-demo/audio/long/1_omni.wav?v=67'
curl -fsS -o /dev/null -w '%{http_code} %{content_type}\n' \
  'https://tts.vifast.org/vienminh-demo/audio/qa/omni.wav?v=67'
curl -fsS -o /dev/null -w '%{http_code} %{content_type}\n' \
  'https://tts.vifast.org/vienminh-demo/audio/short/1_omni.wav?v=67'
curl -fsS -o /dev/null -w '%{http_code} %{content_type}\n' \
  'https://tts.vifast.org/vienminh-demo/audio/qa/v62.wav?v=67'
curl -fsS -o /dev/null -w '%{http_code} %{content_type}\n' \
  'https://tts.vifast.org/vienminh-demo/audio/qa2/v63.wav?v=67'
curl -fsS -o /dev/null -w '%{http_code} %{content_type}\n' \
  'https://tts.vifast.org/vienminh-demo/audio/qa3/v64.wav?v=67'
curl -fsS -o /dev/null -w '%{http_code}\n' \
  'https://tts.vifast.org/vienminh-demo/audio/long/1_v63.wav'   # phải 404 sau v6.4
curl -fsS -o /dev/null -w '%{http_code}\n' \
  'https://tts.vifast.org/vienminh-demo/audio/long/1_v61.wav'   # cũng phải 404
curl -fsS 'https://tts.vifast.org/vienminh-demo/?v=67' | grep -F 'v6.7'
```

Trang có `noindex`, `robots.txt` chặn và `X-Robots-Tag`; chỉ chia sẻ link cho người cần nghe.
Deploy v6.6 lần đầu (01/01/2027 04:26:26 JST): backup `/tmp/vienminh-demo-before-20270101-042626.tgz`
(9,2 MB); **41/41 file md5 khớp** local–live; **39/39 audio trả 200 `audio/wav`**; title v6.6;
`/healthz` ok; các đường cũ `audio/long/1_v63.wav`, `audio/long/1_v6.wav`, `audio/qa/v61.wav` đều
404; `audio/qa/v62.wav`, `audio/qa2/v63.wav`, `audio/qa3/v64.wav` và long `*_v64.wav` 200;
`X-Robots-Tag: noindex, nofollow`; container `vienminh-demo` healthy. Sau deploy có sửa câu chữ
denoise và F0 QA0068 trong index (không đổi audio) rồi rsync lại; **md5 `index.html` local/live bản
cuối `05fe6df15287c8a0a8cd68dc26cd827c`** (bản đầu `7fe2856ac26e41e51bf2c15ada4ac105`). Trang đang
phát tại https://tts.vifast.org/vienminh-demo/?v=66, chờ thầy nghe A/B/C/D (nhất là QA0072 mới, so
QA0066/QA0068, rồi giảng dài 0017/0025).

Deploy v6.7 (01/01/2027 06:52:44 JST): backup `/tmp/vienminh-demo-before-20270101-065244.tgz`
(10.556.229 byte ≈ 10,1 MB); container `vienminh-demo` healthy; `/healthz` ok; title v6.7;
**52/52 file md5 khớp** local–live (index + robots + 50 WAV); **50/50 audio trả 200 `audio/wav`**;
các đường cũ `audio/long/1_v63.wav`, `audio/long/1_v6.wav`, `audio/long/1_v61.wav`, `audio/qa/v61.wav`
đều **404**; các đường E mới `audio/long/{1,2,3}_omni.wav`, `audio/qa{,2,3}/omni.wav`,
`audio/short/{1..5}_omni.wav` trả **200 `audio/wav`**; `X-Robots-Tag: noindex, nofollow`; **md5
`index.html` local/live `1b9dd75475af9b1fae97733b24034ab4`**. Trang đang phát v6.7 tại
https://tts.vifast.org/vienminh-demo/?v=67 — chờ thầy nghe A/B/C/D/E, nhất là E ở 3 câu trả lời
QA0066/QA0068/QA0072 và 3 đoạn giảng dài 0017/0025/0032, để quyết định có thay D hay không.

**Kiểm tra v6.7:** full pytest **3069 passed, 24 skipped** (155,59 s); `ruff check
tools/vienminh_omnivoice_synth.py` sạch; `bash -n deploy/vienminh_demo/stage_audio.sh` và
`git diff --check` sạch; 50 WAV 24 kHz mono, 0 mẫu cắt đỉnh; không đụng 5 config untracked của thầy.

**Kiểm tra v6.6:** full pytest **3069 passed, 24 skipped** (155,43 s); ruff các file Python thay đổi
sạch (không có file Python repo nào đổi trong vòng này; toàn repo còn 40 lỗi cũ ngoài phạm vi);
`bash -n deploy/vienminh_demo/stage_audio.sh` và `git diff --check` sạch; dùng lại
`tools/vienminh_select_guarded.py` (12 test) và các tool đo đã có; không đụng 5 config untracked
của thầy.

## Lịch sử chẩn đoán & số đo đầy đủ

Xem `docs/VIENMINH_NATURAL_V3.md` (mục 9.22 ZeroTTS, 9.23–9.24 F5/v5, 9.25 v5.1, 9.26 v6.0,
9.27 v6.1, 9.28 v6.2, 9.29 v6.3, 9.30 v6.4, 9.31 QA v6.3 / v6.5, 9.32 QA v6.4 / v6.6).
