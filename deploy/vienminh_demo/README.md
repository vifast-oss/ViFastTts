# Trang nghe thử Viên Minh v6.0 — ZeroTTS thay F5

Trang tĩnh để thầy nghe A/B/C/D qua internet: **https://tts.vifast.org/vienminh-demo/?v=60**

Dùng chung host + cert Let's Encrypt của `tts.vifast.org`; router Traefik `PathPrefix(/vienminh-demo)`
ưu tiên 1000, strip prefix rồi trỏ vào container nginx tĩnh. Không cần cấp cert mới.

- `index.html` — trang nghe (self-contained CSS/JS, không gọi mạng ngoài).
- `docker-compose.yml` + `nginx.conf` — container nginx join network `coolify`, router PathPrefix trên `jp`.
- `stage_audio.sh` — copy audio từ `artifacts/` vào `artifacts/naturalness_2026_12_28/web_vienminh/site/`
  (audio không commit), kiểm đủ 31 WAV rồi cân mức RMS bằng `tools/vienminh_level_match.py`.
- Audio không nằm trong git; stage lại từ `artifacts/` mỗi khi đổi bản.

## Bố cục v6.0 (31/12/2026 khuya)

Lý do đổi tiếp: thầy nghe v5.1 vẫn thấy hơi rè/méo. Đo lại cho thấy F5-TTS ViVoice + Vocos có
**UTMOS 2,11, DNSMOS SIG 3,36, centroid giảng dài 728 Hz (thật 622 Hz), HNR 1,59** — sáng/buzz hơn
thật, khớp cảm nhận rè/méo. v6.0 đổi hẳn engine sang **ZeroTTS** (202M, MIT, 48 kHz → xuất 24 kHz):
UTMOS 2,53, DNSMOS SIG 3,54, centroid 622 Hz, HNR 2,46, SV 0,931 trên 20 clip giảng dài.

Mỗi cụm giảng dài/trả lời có 4 bản: **A = bản thật**, **B = v4f cũ**, **C = v5.1 F5** (bản thầy vừa
nghe), **D = v6.0 ZeroTTS**. 5 câu ngắn không có bản thật nên chỉ có B–D.

| Thư mục audio | Nguồn local |
|---|---|
| `audio/long/{1,2,3}_{real,old,f5,v6}.wav` | clip 0017, 0025, 0032; real: `artifacts/zerotts_2026_12_31/demo_v6_real/…` (cắt đúng `frame_range`); old: `v4l_pswap50_long20/…`; f5: `artifacts/f5tts_2026_12_31/long20_trim_pB/…`; v6: `artifacts/zerotts_2026_12_31/v6_long20_adapt/…` |
| `audio/qa/{real,old,f5,v6}.wav` | clip 0066; real: `demo_v6_real/7kWUC2GnBeM_0066.wav` (cắt `frame_range [0,789)` = 8,41 s); old: `v4f_clean_qa20/…`; f5: `qa20_q0044_trim_D/…`; v6: `v6_qa20_adapt/…` |
| `audio/short/{1..5}_{old,f5,v6}.wav` | old: `v4f_clean_short5/text_*.wav`; f5: `short5_trim_pA/text_*.wav`; v6: `v6_short5_A/text_*.wav` |

Trang dùng `?v=60` cho audio để tránh cache trình duyệt. Tên file đổi so với v5.1 (`*_f5.wav` thay
cho `*_v5.wav` cũ, thêm `*_v6.wav`).

### Demo v6.0 (ZeroTTS)

Các bảng full-set là **20 clip giảng dài / 20 clip trả lời / 5 câu ngắn chạy hàng loạt, không chọn lọc**.
Ba đoạn giảng và câu trả lời chỉ là clip demo được chọn vì chất lượng và nhịp tốt.

- **Giảng dài** (`v6_long20_adapt/`): `0017` 10,98 s (thật 10,64; CER 0,000; UTMOS 2,27; SV 0,952),
  `0025` 10,82 s (thật 11,72; CER 0,046; UTMOS 2,62; SV 0,947), `0032` 9,40 s (thật 9,45; CER 0,062;
  UTMOS 2,69; SV 0,969). F5 (C) tương ứng CER 0,208 / 0,054 / 0,026; UTMOS 1,65 / 2,26 / 2,22.
- **Trả lời** (`v6_qa20_adapt/`): `0066` 9,06 s (thật 8,41; CER 0,106 / WER 0,185; UTMOS 2,32;
  SV 0,925; F5 tương ứng 10,80 s, CER 0,115, UTMOS 1,93, SV 0,947).
- **Câu ngắn** (`v6_short5_A/`): thời lượng 6,40 / 5,21 / 5,78 / 5,62 / 3,92 s (TB 5,39); CER 0,0265 /
  WER 0,0777; UTMOS 2,58.

### Cách tạo bộ v6.0

- Voice ZeroTTS `thay_vienminh` clone từ `artifacts/zerotts_2026_12_31/ref_teacher_0005_0006.wav`
  (0005 + 0006 thật, có 0,25 s lặng nối; 17,72 s). Tool: `tools/vienminh_zerotts_synth.py`
  (venv `/Users/mps/dvchd/.venvs/zerotts`; ghi 24 kHz PCM_16).
- **Cắt im lặng đầu/cuối** (−50 dB, giữ 50 ms, fade 10 ms) rồi **giãn các gap có sẵn ≥ 50 ms**
  (không chèn giữa chữ, không đổi nội dung) bằng policy A–E:
  A `max(g,.15)+.20`; B `max(g,.20)+.30`; C `max(g,.18)+.25`; D `max(g,.10)+.05`;
  E `max(g,.20)+.50` (giây).
- Với demo/đánh giá, `--target-duration-map` lấy thời lượng bản thật từng clip làm đích và chọn
  policy (kể cả `none`) cho gần đích nhất; ĐÂY LÀ CÁCH CĂN NHỊP CẦN BẢN THẬT. Với văn bản mới không
  có bản thật, dùng policy cố định B/E như v5.1 (nhịp có thể lệch hơn). Câu ngắn dùng A.
- Thời lượng đích: `artifacts/zerotts_2026_12_31/target_dur_long20.json` và `target_dur_qa20.json`
  (từ `frame_range` manifest, không lấy từ audio synth). MAE thời lượng long20: **1,23 s** (policy E
  cố định: 2,04 s); QA20: **0,91 s** (B cố định: 1,62 s).
- Lệnh sinh lại:
  ```sh
  HF_HUB_OFFLINE=1 /Users/mps/dvchd/.venvs/zerotts/bin/python tools/vienminh_zerotts_synth.py \
    --manifest artifacts/naturalness_2026_12_28/tmp/long20.jsonl --voice-name thay_vienminh \
    --out-dir artifacts/zerotts_2026_12_31/v6_long20_adapt --seed 0 \
    --target-duration-map artifacts/zerotts_2026_12_31/target_dur_long20.json
  HF_HUB_OFFLINE=1 /Users/mps/dvchd/.venvs/zerotts/bin/python tools/vienminh_zerotts_synth.py \
    --manifest artifacts/naturalness_2026_12_28/tmp/qa20_eval.jsonl --voice-name thay_vienminh \
    --out-dir artifacts/zerotts_2026_12_31/v6_qa20_adapt --seed 0 \
    --target-duration-map artifacts/zerotts_2026_12_31/target_dur_qa20.json
  HF_HUB_OFFLINE=1 /Users/mps/dvchd/.venvs/zerotts/bin/python tools/vienminh_zerotts_synth.py \
    --manifest artifacts/naturalness_2026_12_28/tmp/demo5.jsonl --voice-name thay_vienminh \
    --out-dir artifacts/zerotts_2026_12_31/v6_short5_A --seed 0 --pause-policy A
  ```
  (Voice clone lần đầu: thêm `--reference artifacts/zerotts_2026_12_31/ref_teacher_0005_0006.wav --voice-name thay_vienminh`.)

### Số đo chính (audio cuối v6.0, Whisper small)

| Bộ | Thật | v4f cũ | v5.1 F5 | v6.0 ZeroTTS |
|---|---|---|---|---|
| CER long20 / WER | 0,150 / 0,239 | 0,154 / 0,278 | **0,073 / 0,118** | 0,090 / 0,138 |
| CER QA10 / WER | 0,197 / 0,299 | **0,124 / 0,231** | **0,148 / 0,176** | 0,205 / 0,276 |
| CER short5 / WER | — | 0,144 / 0,298 | **0,004 / 0,010** | 0,026 / 0,078 |
| UTMOS long / QA / short | 1,81 / 1,97 / — | 1,62 / 1,57 / 1,43 | 2,11 / 2,06 / 2,15 | **2,53 / 2,32 / 2,58** |
| DNSMOS long SIG / OVR | 3,27 / 3,00 | 2,73 / 2,52 | 3,36 / 3,05 | **3,54 / 3,28** |
| DNSMOS QA SIG / OVR | — | — | **3,51 / 3,26** | 3,45 / 3,21 |
| WavLM-SV long / QA | 0,917 / — | 0,928 / 0,925 | 0,917 / **0,942** | **0,931** / 0,929 |
| DNSMOS short SIG / OVR | — | — | — | 3,49 / 3,21 |

- **Giảng dài (audit 20 clip)**: F0 118,66 vs 128,43 Hz (median −1,22 st; mean −1,36); centroid
  **622,04 vs 622,05**; HNR **2,46 vs 1,52** (F5 1,59); thời lượng 8,53 vs 9,69 s; pause
  3,80 nhịp/2,05 s (mean 0,59) vs 5,40/3,28 (0,65); rate 3,04 vs 2,65; |slope| 437 vs 496.
- **Trả lời (audit 20 clip)**: F0 121,84 vs 126,06 (median −0,47 st; mean −0,60); centroid 537,9
  vs 392,5; HNR 2,68 vs 1,84; thời lượng 9,09 vs 9,55 s; pause 4,45/2,43 s (0,59) vs 6,00/3,07;
  rate 3,07 vs 2,90; |slope| 450 vs 509.
- **Câu ngắn**: 5 câu CER 0,0265 / WER 0,0777 (F5 0,0044 / 0,0095), UTMOS 2,58, TB 5,39 s;
  đánh đổi rõ ràng để lấy tín hiệu sạch hơn.

**Điểm còn lệch/đánh đổi:** F0 giảng dài vẫn thấp ~1,2–1,4 st; QA ZeroTTS kém rõ hơn F5
(CER 0,205 vs 0,148; WER 0,276 vs 0,176), SV/DNSMOS thấp hơn nhẹ (0,929 vs 0,942; 3,45/3,21 vs
3,51/3,26) nhưng UTMOS cao hơn (2,32 vs 2,06); centroid QA còn sáng (538 vs 392); ít nhịp pause hơn
thật; biên độ năng lượng hẹp hơn (18,5 vs 23,0 dB). Muốn F0 giảng dài sát thật hơn con đã thử dịch
reference +1,3 st nhưng SV giảm 0,895→0,856 và UTMOS giảm nhẹ ⇒ không dùng.

### Thí nghiệm đã loại (v6.0)

- **F5 + BigVGAN v2 24 kHz/100 band**: cùng clip/seed 0004, Vocos UTMOS 2,44 / SV 0,897 / HNR 1,18;
  BigVGAN UTMOS 1,44 / SV 0,748 / HNR −1,56, centroid 1392 Hz ⇒ mel F5 không khớp, loại. Code BigVGAN
  đã gỡ khỏi tool F5 (chỉ giữ policy pause E).
- **VieNeu v3 Turbo (Apache-2.0, 48 kHz, clone zero-shot)** 5 clip: raw UTMOS 2,52 / SV 0,876 /
  centroid 466 (thật 696) / 5,96 s (thật 9,36); có dấu câu UTMOS 2,58 / SV 0,864 / 6,43 s ⇒ nói
  nhanh, giọng tối, thua ZeroTTS cùng 5 clip (2,68 / 0,895). Tool thử nghiệm
  `tools/vienminh_vieneu_synth.py` (cần cache ONNX local dạng file thật, không symlink; xem docs).
- **ZeroTTS + reference dịch +1,3 st (WORLD)**: F0 129,8 vs 122,1 Hz nhưng SV 0,895→0,856, UTMOS
  2,68→2,64, centroid 694→762 ⇒ loại.
- **Giữ F5 + đổi reference/nâng F0**: đã thử ở v5.1 (4 ref khác, ref +1,0/+1,25 st, WORLD +1,3 st
  sau sinh) đều hại CER/SV/UTMOS ⇒ chuyển engine là hướng đúng.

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
Kiểm nhanh sau stage: 31 audio + index + robots = 33 file; peak tối đa < 0,95, 0 mẫu cắt đỉnh.

## Deploy lên jp

```sh
cd /Users/mps/dvchd/ViFastTts
STAMP=$(date +%Y%m%d-%H%M%S)
ssh root@jp "if [ -d /opt/vienminh-demo ]; then tar -czf /tmp/vienminh-demo-before-$STAMP.tgz -C /opt vienminh-demo; fi; mkdir -p /opt/vienminh-demo/site"
rsync -a --delete deploy/vienminh_demo/docker-compose.yml deploy/vienminh_demo/nginx.conf \
  root@jp:/opt/vienminh-demo/
rsync -a --delete artifacts/naturalness_2026_12_28/web_vienminh/site/ \
  root@jp:/opt/vienminh-demo/site/
ssh root@jp 'chmod -R a+rX /opt/vienminh-demo/site && cd /opt/vienminh-demo && docker compose up -d'
```

Kiểm chứng:

```sh
curl -fsS https://tts.vifast.org/vienminh-demo/healthz
curl -fsS -o /dev/null -w '%{http_code} %{content_type}\n' 'https://tts.vifast.org/vienminh-demo/audio/long/1_v6.wav?v=60'
curl -fsS -o /dev/null -w '%{http_code} %{content_type}\n' 'https://tts.vifast.org/vienminh-demo/audio/qa/v6.wav?v=60'
curl -fsS 'https://tts.vifast.org/vienminh-demo/?v=60' | grep -F 'v6.0'
echo | openssl s_client -connect tts.vifast.org:443 -servername tts.vifast.org 2>/dev/null \
  | openssl x509 -noout -issuer -dates
```

Trang có `noindex`, `robots.txt` chặn và `X-Robots-Tag`; chỉ chia sẻ link cho người cần nghe.
Deploy v6.0: backup `/tmp/vienminh-demo-before-20261231-213644.tgz`; 33/33 file md5 khớp
local–remote; 31/31 audio trả 200 `audio/wav`; đường cũ `audio/long/1_v5.wav` trả 404.

## Lịch sử chẩn đoán & số đo đầy đủ

Xem `docs/VIENMINH_NATURAL_V3.md` (mục 9.22 ZeroTTS, 9.23–9.24 F5/v5, 9.25 v5.1, 9.26 v6.0).
