# Trang nghe thử Viên Minh v5.1 — dựng lại bằng F5-TTS ViVoice 6000h

Trang tĩnh để thầy nghe A/B/C qua internet: **https://tts.vifast.org/vienminh-demo/**

Dùng chung host + cert Let's Encrypt của `tts.vifast.org`; router Traefik `PathPrefix(/vienminh-demo)`
ưu tiên 1000, strip prefix rồi trỏ vào container nginx tĩnh. Không cần cấp cert mới.

- `index.html` — trang nghe (self-contained CSS/JS, không gọi mạng ngoài).
- `docker-compose.yml` + `nginx.conf` — container nginx join network `coolify`, router PathPrefix trên `jp`.
- `stage_audio.sh` — copy audio từ `artifacts/` vào `artifacts/naturalness_2026_12_28/web_vienminh/site/`
  (audio không commit), rồi cân mức RMS bằng `tools/vienminh_level_match.py`.
- Audio không nằm trong git; stage lại từ `artifacts/` mỗi khi đổi bản.

## Bố cục v5.1 (31/12/2026 khuya)

Mỗi cụm có 3 bản: **A = bản thật**, **B = v4f cũ** (bản thầy đã nghe, vẫn bị rè/méo),
**C = v5.1 = F5-TTS ViVoice 6000h** (zero-shot, vocoder Vocos gốc; đã cắt im lặng đầu/cuối file
và giãn các nhịp nghỉ hiện có). 5 câu ngắn không có bản thật: chỉ B và C.

| Thư mục audio | Nguồn local |
|---|---|
| `audio/long/{1,2,3}_{real,old,v5}.wav` | clip 0006, 0019, 0032; real: `artifacts/f5tts_2026_12_31/demo_v51_long_real/…` (cắt đúng `frame_range`); old: `v4l_pswap50_long20/…`; v5: `artifacts/f5tts_2026_12_31/long20_trim_pB/…` |
| `audio/qa/{real,old,v5}.wav` | clip 0053; real: `artifacts/f5tts_2026_12_31/demo_v51_qa_real/7kWUC2GnBeM_0053.wav` (cắt `frame_range [0,755)` = 8,05 s); old: `v4f_clean_qa20/…`; v5: `artifacts/f5tts_2026_12_31/qa20_q0044_trim_D/7kWUC2GnBeM_0053.wav` |
| `audio/short/{1..5}_{old,v5}.wav` | old: `v4f_clean_short5/text_*.wav`; v5: `artifacts/f5tts_2026_12_31/short5_trim_pA/text_*.wav` |

Trang dùng `?v=51` cho audio để tránh cache trình duyệt; tên file `*_v5.wav` giữ nguyên để tương
thích đường dẫn cũ nhưng nội dung là bản v5.1.

### Bộ audio v5.1 dùng cho demo

- **Long** (`long20_trim_pB/`): reference 0005 gốc, `speed 1.0`, seed 0, cắt im lặng
  (−50 dB, giữ 50 ms, fade 10 ms), pause B (`max(gap, 0,20) + 0,30 s` cho gap ≥ 50 ms).
  - `0006`: 9,06 → 9,98 s; CER 0,0094; UTMOS 2,26; SV 0,939; F0 109,3 vs 116,8 Hz;
    pause 3 nhịp/3,52 s (thật 6/2,02); v4f cũ CER 0,0755.
  - `0019`: 9,39 → 9,09 s; CER 0,0444; UTMOS 2,02; SV 0,949; F0 126,5 vs 140,0;
    pause 7/4,12 (thật 4/2,90); v4f cũ CER 0,2222.
  - `0032`: 9,45 → 9,56 s; CER 0,0265; UTMOS 2,22; SV 0,891; F0 116,7 vs 132,6;
    pause 4/3,33 (thật 7/3,38); v4f cũ CER 0,2212.
- **QA** (`qa20_q0044_trim_D/`): reference `7kWUC2GnBeM_0044.wav` (train), `speed 1.0`,
  seed 0, cắt im lặng, pause D (`max(gap, 0,10) + 0,05 s`).
  - `0053`: 8,05 → 8,01 s; CER 0,1456 / WER 0,16; UTMOS 2,15; SV 0,937; F0 140,0 vs 135,8 Hz;
    pause 3 nhịp/2,39 s (thật 4/2,04); v4f cũ CER 0,2524 / WER 0,32.
- **Short** (`short5_trim_pA/`): reference 0005, `speed 1.0`, seed 0, cắt im lặng, pause A
  (`max(gap, 0,15) + 0,20 s`); 5 câu: CER 0,0044 / WER 0,0095, 4/5 câu CER = 0; UTMOS 2,15;
  thời lượng TB 6,04 s (v4f cũ 5,19 s).

### Engine v5: F5-TTS ViVoice 6000h

- Repo/tool: `tools/vienminh_f5tts_synth.py`; venv riêng `/Users/mps/dvchd/.venvs/f5tts`;
  code phải là bản Space `artifacts/f5tts_2026_12_31/space` (bản repo gốc cho output rác với
  checkpoint 6000h), checkpoint `artifacts/f5tts_2026_12_31/model/model_last_6000h.pt`,
  vocab `config_6000h.json`.
- Reference giảng dài/ngắn: `data/vienminh/new_audio_nr95_holdout/jsJx1mHbDS0_0005.wav` (8,4 s, giọng
  giảng thật); ref text `hai buổi nữa nhưng mà tại vì mấy tuần tới đó là thầy đi Phật sự ở các tỉnh`.
- Reference QA: `artifacts/f5tts_2026_12_31/refs_v2/7kWUC2GnBeM_0044.wav` (clip train
  `7kWUC2GnBeM_0044.wav`, F0 đo được ~126 Hz như thật); ref text
  `có nhận thức đúng thì dần dần là cái cái hình thức nó cũng được điều chỉnh lại`.
- `--target-rate`: **chỉ là thử nghiệm**. Thực đo cho thấy F5 bù độ dài bằng im lặng nên `speed`
  không đáng tin (QA0016 speed 1,0 và 0,74 sau cắt đều ~3,07 s). Production dùng `--speed 1.0`,
  cắt biên file rồi giãn các nhịp nghỉ hiện có bằng `--pause-policy` (B cho giảng dài, D cho QA,
  A cho câu ngắn). Không chèn giữa chữ, không đổi nội dung.
- Vocoder Vocos gốc (`charactr/vocos-mel-24khz`), không fine-tune.
- Giấy phép: F5-TTS ViVoice **CC-BY-NC-SA-4.0** (nghiên cứu/phi thương mại); F5 gốc MIT.

### Số đo chính (20 clip holdout, Whisper small)

| Bộ | Thật | v4f cũ | v5.1 F5 | ZeroTTS (tham khảo) |
|---|---|---|---|---|
| CER long20 / WER | 0,150 / 0,239 | 0,154 / 0,278 | **0,073 / 0,118** | 0,091 / 0,136 |
| CER QA10 / WER | 0,197 / 0,299 | **0,124 / 0,231** | 0,148 / **0,176** | 0,173 / 0,229 |
| CER short5 / WER | — | 0,144 / 0,298 | **0,004 / 0,010** | 0,034 / 0,088 |
| UTMOS long / QA / short | 1,82 / — / — | 1,62 / 1,57 / 1,43 | 2,11 / 2,06 / 2,15 | 2,62 / 2,39 / 2,61 |
| DNSMOS long SIG/OVR | 3,27 / 3,00 | 2,73 / 2,52 | **3,36 / 3,05** | 3,56 / 3,28 |
| DNSMOS QA SIG/OVR | — | — | **3,51 / 3,26** | — |
| WavLM-SV long / QA | 0,917 / — | 0,928 / 0,925 | 0,917 / **0,942** | 0,932 / 0,931 |

Audit v5.1 (trung bình 20 clip):

- **Long20**: F0 118,96 vs 128,43 Hz (median −1,40 st; mean −1,29) — vẫn thấp hơn thật;
  centroid 727,5 vs 622,1; |slope| 461,7 vs 496,1; rate 2,93 vs 2,65; duration 9,39 vs 9,69 s;
  pause 4,20 nhịp/3,49 s (mean 0,97) vs 5,40/3,28 (0,65); HNR 1,59 vs 1,52.
- **QA20**: F0 **127,04 vs 126,06 Hz** (median +0,09 st; mean +0,15); SV 0,9415; centroid 543,8
  vs 392,5; |slope| 725 vs 509; rate 2,77 vs 2,90; duration 10,39 vs 9,55 s; pause
  5,70 nhịp/3,75 s vs 6,00/3,07; HNR 2,16 vs 1,84.
- **Short5**: 4/5 câu đúng tuyệt đối; câu 1 sai nhẹ (CER 0,022); UTMOS 2,148; duration TB 6,04 s
  (v4f cũ 5,19) — có thể hơi chậm.

**Phát hiện chính của v5.1:** F5 chèn **2–3 s im lặng ở đầu file** (demo 0004: 2,01 s; 0005:
1,71 s; QA0016: 3,27 s; trung bình 1,50 s/clip long20, 1,18 s QA20). Vì vậy thời lượng “khớp thật”
của v5 là ảo; giọng thực tế nói nhanh. `speed`/`--target-rate` không điều khiển được tốc độ
(QA0016 speed 1,0 và 0,74 sau cắt đều ~3,07 s) — F5 bù độ dài bằng im lặng. v5.1 cắt biên file
và **chỉ giãn các gap đã có ≥ 50 ms** (không chèn giữa chữ, không đổi nội dung) bằng
`--pause-policy B/D/A`. `--target-rate` chỉ còn là thử nghiệm; production dùng `--speed 1.0`.

**Vì sao vẫn giữ reference 0005 cho giảng dài:** đã thử 4 reference giảng dài khác + reference 0005
dịch cao độ +1,0 / +1,25 st và nâng F0 sau sinh bằng WORLD +1,3 st. Các reference khác cho centroid
tối hơn thật nhiều (352–448 vs ~622–696), UTMOS 1,59–2,23 hoặc SV giảm; riêng `2PggheInBQM_0012`
SV 0,917 nhưng centroid 889 và chỉ 0,8 nhịp pause/clip. Reference dịch +1,0 st: F0 126,2 Hz, |slope|
490 nhưng CER tăng 0,073 → **0,113** / WER 0,161, duration 10,49, pause 4/4,31 ⇒ loại. WORLD +1,3 st:
F0 128,5 nhưng |slope| 918,9, UTMOS 1,90, SV 0,902, CER 0,0849 ⇒ loại. QA0044 cho F0 QA khớp thật,
SV tăng 0,931 → 0,942, centroid 727 → 544; đổi lại CER QA10 nhỉnh hơn base v5.1 (0,1206 → 0,1482;
WER 0,1534 → 0,1764), chọn QA0044 vì tổng thể giống giọng thầy hơn.

### Bản v4f cũ (B)

v4f = decoder v2 + postnet (`ckpt_1500`) + style + long-pause + Vocos denoise-HF + reference
F0/WORLD; giảng dài dùng thêm pause head cải tiến (`pause_swap_joint50.pt`), QA/short dùng v4f gốc
(`v4f_clean_qa20`, `v4f_clean_short5`). Thầy nghe và báo vẫn còn rè/méo; chẩn đoán cho thấy
Vocos fine-tune (denoise 2000 / HF 500) làm giảm chất lượng tín hiệu trên mel thật
(copy-synth: Vocos gốc SIG 3,257/OVR 3,003; denoise-HF 3,022/2,655) và acoustic cũ còn tụt thêm
(v4f sạch 2,742/2,527). Trộn vocoder không đủ và hại CER; WORLD cải thiện so với raw nhưng không
chữa gốc acoustic. ⇒ chuyển hẳn sang F5.

## Build site local

```sh
cd /Users/mps/dvchd/ViFastTts
./deploy/vienminh_demo/stage_audio.sh
```

Script kiểm tra đủ file nguồn, copy, rồi chạy
`tools/vienminh_level_match.py --dir "$SITE/audio" --target-rms 0.05 --peak-ceiling 0.95`.
Kiểm nhanh sau stage: đủ 22 file audio, không file nào peak > 0,95 / 0 clip cắt đỉnh.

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
curl -fsS -o /dev/null -w '%{http_code} %{content_type}\n' 'https://tts.vifast.org/vienminh-demo/audio/long/1_v5.wav?v=51'
curl -fsS -o /dev/null -w '%{http_code} %{content_type}\n' 'https://tts.vifast.org/vienminh-demo/audio/qa/v5.wav?v=51'
curl -fsS 'https://tts.vifast.org/vienminh-demo/?v=51' | grep -F 'v5.1'
echo | openssl s_client -connect tts.vifast.org:443 -servername tts.vifast.org 2>/dev/null \
  | openssl x509 -noout -issuer -dates
```

Trang có `noindex`, `robots.txt` chặn và `X-Robots-Tag`; chỉ chia sẻ link cho người cần nghe.

## Lịch sử chẩn đoán & số đo đầy đủ

Xem `docs/VIENMINH_NATURAL_V3.md` (các mục DNSMOS/copy-synth/vocoder mix, ZeroTTS, F5, v5, v5.1).
