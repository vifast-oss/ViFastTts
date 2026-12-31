# Trang nghe thử Viên Minh v6.1 — ZeroTTS, chọn seed tốt + nhịp tại vị trí bản thật

Trang tĩnh để thầy nghe A/B/C/D qua internet: **https://tts.vifast.org/vienminh-demo/?v=61**

Dùng chung host + cert Let's Encrypt của `tts.vifast.org`; router Traefik `PathPrefix(/vienminh-demo)`
ưu tiên 1000, strip prefix rồi trỏ vào container nginx tĩnh. Không cần cấp cert mới.

- `index.html` — trang nghe (self-contained CSS/JS, không gọi mạng ngoài).
- `docker-compose.yml` + `nginx.conf` — container nginx join network `coolify`, router PathPrefix trên `jp`.
- `stage_audio.sh` — copy audio từ `artifacts/` vào `artifacts/naturalness_2026_12_28/web_vienminh/site/`
  (audio không commit), kiểm đủ 31 WAV rồi cân mức RMS bằng `tools/vienminh_level_match.py`.
- Audio không nằm trong git; stage lại từ `artifacts/` mỗi khi đổi bản.

## Bố cục v6.1 (31/12/2026 khuya)

v6.0 đã đổi hẳn từ F5 sang **ZeroTTS** (202M, MIT, 48 kHz → xuất 24 kHz), đưa UTMOS giảng dài
từ 2,11 lên 2,53. Nhưng khi rà lại bước giãn nhịp, con thấy v6.0 giãn **mọi khe lặng ≥ 50 ms**;
trong 20 clip giảng dài có 127 khe ≥ 30 ms nhưng 63 khe < 60 ms — nhiều khe là ranh giới bên
trong từ/compound (“giác|ngộ”, “tất|cả”, “phát|được”). Chèn 0,5–0,9 s vào đó dễ làm đứt tiếng.
v6.1 sửa hai điểm:

1. **Nhịp thật, không giãn khe ngắn:** `tools/vienminh_pause_align.py` lấy khoảng nghỉ thật ≥ 0,10 s
   của bản thật, khớp biên âm tiết theo manifest (`durations`/`gaps`), dùng word timestamp của TTS
   (faster-whisper, mồi đúng text, chọn transcript khớp hơn giữa có/không mồi) rồi chỉ chèn vào
   khe năng lượng **đã có** gần biên đó. Không có khe gần biên thì bỏ, không cắt vào chữ.
2. **Chọn seed tốt cho clip yếu:** sinh thêm seed cho 8 clip giảng dài và 6 clip trả lời yếu nhất
   (một số clip thêm 2 seed nữa), chọn theo CER (Whisper) + UTMOS + SV. Đã thay 6 clip giảng dài
   (0005, 0014, 0015, 0023, 0027, 0033) và 6 clip QA (0016, 0020, 0021, 0053, 0068, 0078).

Kết quả trên toàn bộ (không chọn lọc) 20 clip giảng dài + 20 clip trả lời + 5 câu ngắn:

- **Giảng dài:** UTMOS **2,62** (v6.0 2,53; F5 2,11), SV **0,938** (0,931 / 0,917), CER **0,078**
  (0,090 / 0,073), DNSMOS SIG/OVR **3,51/3,22** (3,54/3,28; F5 3,36/3,05).
- **Trả lời:** UTMOS **2,40** (2,32 / 2,06), SV **0,937** (0,929 / 0,942), CER10 **0,109**
  (0,205 / 0,148 — nay tốt hơn F5), DNSMOS SIG/OVR **3,49/3,22** (3,45/3,21; F5 3,51/3,26).
- **Câu ngắn:** giữ nguyên bản v6.0 (CER 0,026; UTMOS 2,58; chưa đổi trong v6.1).

Mỗi cụm giảng dài/trả lời có 4 bản: **A = bản thật**, **B = v4f cũ**, **C = v5.1 F5**, **D = v6.1
ZeroTTS** (câu ngắn D vẫn là bản v6.0). 5 câu ngắn không có bản thật nên chỉ có B–D.

| Thư mục audio | Nguồn local |
|---|---|
| `audio/long/{1,2,3}_{real,old,f5,v61}.wav` | clip 0017, 0025, 0032; real: `artifacts/zerotts_2026_12_31/demo_v6_real/…` (cắt đúng `frame_range`); old: `v4l_pswap50_long20/…`; f5: `artifacts/f5tts_2026_12_31/long20_trim_pB/…`; v61: `artifacts/zerotts_2026_12_31/v61_long20_best_realplan/…` |
| `audio/qa/{real,old,f5,v61}.wav` | clip 0066; real: `demo_v6_real/7kWUC2GnBeM_0066.wav`; old: `v4f_clean_qa20/…`; f5: `qa20_q0044_trim_D/…`; v61: `v61_qa20_best_realplan/…` |
| `audio/short/{1..5}_{old,f5,v61}.wav` | old: `v4f_clean_short5/text_*.wav`; f5: `short5_trim_pA/text_*.wav`; v61 (thực chất là bản v6.0): `v6_short5_A/text_*.wav` |

Trang dùng `?v=61` cho mọi audio để tránh cache trình duyệt.

### Demo v6.1 (ZeroTTS)

Các bảng full-set là 20 clip giảng dài / 20 clip trả lời / 5 câu ngắn chạy hàng loạt, chỉ 6 clip
yếu mỗi bộ được chọn lại seed. Ba đoạn giảng và câu trả lời là clip demo chọn vì chất lượng/nhịp.

- **Giảng dài** (`v61_long20_best_realplan/`): `0017` 11,34 s (thật 10,64; CER 0,000; UTMOS 2,38;
  SV 0,949), `0025` 10,20 s (thật 11,72; CER 0,046; UTMOS 2,71; SV 0,939), `0032` 9,88 s (thật 9,45;
  CER 0,062; UTMOS 2,75; SV 0,966). F5 (C) tương ứng CER 0,208 / 0,054 / 0,026; UTMOS 1,65 / 2,26 / 2,22.
  Kế hoạch nhịp thật chèn được 4/5, 3/4, 6/6 nhịp.
- **Trả lời:** `0066` 9,16 s (thật 8,41; CER 0,080 / WER 0,111; UTMOS 2,39; SV 0,923; F5 tương ứng
  10,80 s, CER 0,115, UTMOS 1,93, SV 0,947); nhịp thật 3/3.
- **Câu ngắn** (`v6_short5_A/`): thời lượng 6,40 / 5,21 / 5,78 / 5,62 / 3,92 s (TB 5,39); CER 0,0265 /
  WER 0,0777; UTMOS 2,58. Không đổi so với v6.0.

### Seed đã chọn (best-of-N cho bộ eval/demo)

| Clip | Seed gốc | Seed chọn | Nguồn |
|---|---|---|---|
| long 0005 | 1 | 200 | `zt_worst_seed200/` |
| long 0014 | 4 | 100 | `zt_worst_seed100/` |
| long 0015 | 5 | 200 | `zt_worst_seed200/` |
| long 0023 | 9 | 400 | `zt_more_seed400/` |
| long 0027 | 13 | 200 | `zt_worst_seed200/` |
| long 0033 | 17 | 100 | `zt_worst_seed100/` |
| QA 0016 | 0 | 100 | `zt_qa_worst_seed100/` |
| QA 0020 | 1 | 100 | `zt_qa_worst_seed100/` |
| QA 0021 | 2 | 300 | `zt_more_seed300/` |
| QA 0053 | 4 | 200 | `zt_qa_worst_seed200/` |
| QA 0068 | 7 | 200 | `zt_qa_worst_seed200/` |
| QA 0078 | 9 | 100 | `zt_qa_worst_seed100/` |

Nguồn local dưới `artifacts/zerotts_2026_12_31/`; manifest tái sinh: `resynth_long_worst.jsonl`
(8 clip, seed 100/200), `resynth_qa_worst.jsonl` (6 clip QA, seed 100/200), `resynth_more.jsonl`
(0014, 0023, QA0021, QA0053; seed 300/400). Bản gốc `long20/`, `qa20/` vẫn giữ. Bộ chọn seed
hiện là thao tác ngoài cho bộ eval/demo, **chưa tự động cho văn bản mới**.

### Cách tạo bộ v6.1

```sh
# 1) ZeroTTS (venv riêng; ghi 24 kHz PCM_16) — ví dụ sinh seed thêm
HF_HUB_OFFLINE=1 /Users/mps/dvchd/.venvs/zerotts/bin/python tools/vienminh_zerotts_synth.py \
  --manifest artifacts/zerotts_2026_12_31/resynth_long_worst.jsonl --voice-name thay_vienminh \
  --out-dir artifacts/zerotts_2026_12_31/zt_worst_seed100 --seed 100

# 2) Trộn các clip đã chọn thành long20_bestseed / qa20_bestseed (script local; xem docs 9.27)

# 3) Cắt im lặng biên + chèn nhịp tại vị trí bản thật (dùng .venv chính, có faster-whisper)
.venv/bin/python tools/vienminh_pause_align.py \
  --manifest data/vienminh/new_prepare_input_19_clean/manifests/natural/holdout_long_nr95.jsonl \
  --in-dir artifacts/zerotts_2026_12_31/long20_bestseed \
  --out-dir artifacts/zerotts_2026_12_31/v61_long20_best_realplan --clips 20 \
  --cache artifacts/zerotts_2026_12_31/pause_align_word_cache_long20.json
#   QA20: thay manifest bằng qa_eval_long_nr95.jsonl, in-dir qa20_bestseed, out v61_qa20_best_realplan
```

- Voice `thay_vienminh` clone từ `ref_teacher_0005_0006.wav` (0005+0006 thật, 17,72 s).
- `vienminh_pause_align.py`: cắt −50 dB/giữ 50 ms rồi tìm word timestamp bằng faster-whisper
  small, beam 5, mồi đúng text; nếu tỷ lệ khớp text < 0,85 thì thử lại không mồi và chọn bản khớp
  hơn. Với mỗi nhịp thật: chọn khoảng lặng TTS gần biên nhất trong ±0,45 s, không dùng lại một
  khe; trần 1,25 s/nhịp; chỉ chèn zero vào đầu khe năng lượng sẵn có (fade không cần vì biên
  khe rất nhỏ). Ghi `pause_align_summary.json` + cache word timestamp.
- Máy chạy `.venv` (có faster-whisper); synth ZeroTTS chạy `/Users/mps/dvchd/.venvs/zerotts`.
- Artifact chính: `v61_long20_best_realplan/`, `v61_qa20_best_realplan/`, `v61_long_metrics.json`,
  `v61_qa_metrics.json`, `v61_long_dnsmos.json`, `v61_qa_dnsmos.json`, `v61_long_audit.json`,
  `v61_qa_audit.json`, `v61_long_clarity20.json`, `v61_qa_clarity10.json`.
- Metrics: `v61_long_metrics.json` / `v61_qa_metrics.json` (UTMOS + SV), `v61_*_dnsmos.json`,
  audit bằng `tools/vienminh_naturalness_audit.py`, CER bằng `tools/vienminh_clarity_audit.py`.
- Câu ngắn: `v6_short5_A/` (policy A cũ), giữ nguyên và ghi rõ trên trang là bản v6.0.

### Số đo chính (audio cuối v6.1, Whisper small; câu ngắn = v6.0)

| Bộ | Thật | v4f cũ | v5.1 F5 | v6.0 (tham khảo) | v6.1 ZeroTTS |
|---|---|---|---|---|---|
| CER long20 / WER | 0,150 / 0,239 | 0,154 / 0,278 | **0,073 / 0,118** | 0,090 / 0,138 | 0,078 / 0,125 |
| CER QA10 / WER | 0,197 / 0,299 | 0,124 / 0,231 | 0,148 / 0,176 | 0,205 / 0,276 | **0,109 / 0,143** |
| CER short5 / WER | — | 0,144 / 0,298 | **0,004 / 0,010** | 0,026 / 0,078 | 0,026 / 0,078 |
| UTMOS long / QA / short | 1,81 / 1,97 / — | 1,62 / 1,57 / 1,43 | 2,11 / 2,06 / 2,15 | 2,53 / 2,32 / 2,58 | **2,62** / 2,40 / 2,58 |
| DNSMOS long SIG / OVR | 3,27 / 3,00 | 2,73 / 2,52 | 3,36 / 3,05 | **3,54 / 3,28** | 3,51 / 3,22 |
| DNSMOS QA SIG / OVR | — | — | **3,51 / 3,26** | 3,45 / 3,21 | 3,49 / 3,22 |
| WavLM-SV long / QA | 0,917 / — | 0,928 / 0,925 | 0,917 / **0,942** | 0,931 / 0,929 | **0,938** / 0,937 |

- **Giảng dài:** UTMOS 2,6151; SV 0,9380; DNSMOS (OVRL/SIG/BAK/P808)
  3,2211 / 3,5104 / 4,0475 / 3,7650; CER 0,0785 (median 0,0604) / WER 0,1254; F0 119,18 vs 128,43;
  centroid **565,8 vs 622,05**; HNR 2,658 vs 1,52; duration 8,85 vs 9,69; pause 3,85 nhịp/2,23 s
  (0,57) vs 5,40/3,28 (0,65); rate 2,96 vs 2,65; |slope| 594 vs 496; range 6,77 vs 7,15;
  std 2,95 vs 3,11; energy 18,51 vs 23,01.
- **Trả lời:** UTMOS 2,4028; SV 0,9372; DNSMOS 3,2163 / 3,4873 / 4,0808 / 3,6824; CER10 0,1095
  (median 0,1104) / WER 0,1429; F0 120,73 vs 126,06; centroid **576,8 vs 392,5**; HNR 2,461 vs 1,84;
  duration 9,135 vs 9,552; pause 3,95/2,34 s (0,59) vs 6,00/3,07 (0,56); rate 3,09 vs 2,90;
  |slope| 485 vs 509; range 6,86 vs 8,80; std 3,00 vs 3,59; energy 19,72 vs 23,50.
- **Nhịp thật:** long trung bình 4,2 nhịp thật/clip, chèn được 3,0, bỏ 1,3 (TTS không có khe gần
  biên); QA 4,6 / 3,4 / 1,2. Thời lượng cuối long 8,85 s (thật 9,69), QA 9,14 s (thật 9,55) —
  vẫn nhanh/ít nhịp hơn bản thật.
- **Câu ngắn (v6.0):** CER 0,0265 / WER 0,0777, UTMOS 2,5811, TB 5,39 s.

**Điểm còn lệch/đánh đổi:** F0 giảng dài vẫn thấp ~1,2–1,4 st; centroid giảng dài 566 Hz (hơi tối
hơn thật 622, nhưng gần hơn F5 728; v6.0 đúng 622); centroid QA 577 vs thật 392 (sáng hơn, hơi sáng
hơn v6.0 538 do đổi seed); SV/DNSMOS QA còn kém F5 nhẹ; CER giảng dài vẫn nhỉnh F5 (0,078 vs 0,073)
và câu ngắn kém F5; nhịp/độ dài vẫn ít hơn bản thật. Clip 0014 dù đổi seed vẫn SV thấp (0,816,
CER 0,154); clip 0004 chỉ chèn được 1/3 nhịp (4,02 s vs thật 8,05) vì TTS không có khe gần các
nhịp thật. Best-of-seed và căn nhịp cần bản thật — chưa thành pipeline tự động cho văn bản mới.
Chưa có tai người xác nhận “đã hết rè/méo”.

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
- **ZeroTTS + dịch reference/nâng F0**: thử ở 9.26; không cứu được F5 bằng đổi reference/nâng F0.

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
Kiểm nhanh sau stage: 31 audio + index + robots = 33 file; peak tối đa 0,6407, 0 mẫu cắt đỉnh.

## Deploy lên jp

```sh
cd /Users/mps/dvchd/ViFastTts
STAMP=$(date +%Y%m%d-%H%M%S)
ssh root@jp "tar -czf /tmp/vienminh-demo-before-$STAMP.tgz -C /opt vienminh-demo; mkdir -p /opt/vienminh-demo/site"
rsync -a --delete deploy/vienminh_demo/docker-compose.yml deploy/vienminh_demo/nginx.conf \
  root@jp:/opt/vienminh-demo/
rsync -a --delete artifacts/naturalness_2026_12_28/web_vienminh/site/ \
  root@jp:/opt/vienminh-demo/site/
ssh root@jp 'chmod -R a+rX /opt/vienminh-demo/site && cd /opt/vienminh-demo && docker compose up -d'
```

Kiểm chứng:

```sh
curl -fsS https://tts.vifast.org/vienminh-demo/healthz
curl -fsS -o /dev/null -w '%{http_code} %{content_type}\n' \
  'https://tts.vifast.org/vienminh-demo/audio/long/1_v61.wav?v=61'
curl -fsS -o /dev/null -w '%{http_code} %{content_type}\n' \
  'https://tts.vifast.org/vienminh-demo/audio/qa/v61.wav?v=61'
curl -fsS 'https://tts.vifast.org/vienminh-demo/?v=61' | grep -F 'v6.1'
echo | openssl s_client -connect tts.vifast.org:443 -servername tts.vifast.org 2>/dev/null \
  | openssl x509 -noout -issuer -dates
```

Trang có `noindex`, `robots.txt` chặn và `X-Robots-Tag`; chỉ chia sẻ link cho người cần nghe.
Deploy v6.1: backup `/tmp/vienminh-demo-before-20261231-225016.tgz` (7,5 MB); **33/33 file md5 khớp**
local–remote; **31/31 audio trả 200 `audio/wav`**; title v6.1; `index.html` local/live md5
`54816713e9c3bc65eaafcb6fe53dd1c4`; đường cũ `audio/long/1_v6.wav` trả 404; container healthy.
Trang đang phát tại https://tts.vifast.org/vienminh-demo/?v=61, chờ thầy nghe A/B/C/D.

## Lịch sử chẩn đoán & số đo đầy đủ

Xem `docs/VIENMINH_NATURAL_V3.md` (mục 9.22 ZeroTTS, 9.23–9.24 F5/v5, 9.25 v5.1, 9.26 v6.0, 9.27 v6.1).
