# Trang nghe thử Viên Minh v5 — dựng lại bằng F5-TTS ViVoice 6000h

Trang tĩnh để thầy nghe A/B/C qua internet: **https://tts.vifast.org/vienminh-demo/**

Dùng chung host + cert Let's Encrypt của `tts.vifast.org`; router Traefik `PathPrefix(/vienminh-demo)`
ưu tiên 1000, strip prefix rồi trỏ vào container nginx tĩnh. Không cần cấp cert mới.

- `index.html` — trang nghe (self-contained CSS/JS, không gọi mạng ngoài).
- `docker-compose.yml` + `nginx.conf` — container nginx join network `coolify`, router PathPrefix trên `jp`.
- `stage_audio.sh` — copy audio từ `artifacts/` vào `artifacts/naturalness_2026_12_28/web_vienminh/site/`
  (audio không commit), rồi cân mức RMS bằng `tools/vienminh_level_match.py`.
- Audio không nằm trong git; stage lại từ `artifacts/` mỗi khi đổi bản.

## Bố cục v5 (31/12/2026 tối)

Mỗi cụm có 3 bản: **A = bản thật**, **B = v4f cũ** (bản thầy đã nghe, vẫn bị rè/méo),
**C = v5 = F5-TTS ViVoice 6000h** (zero-shot, vocoder Vocos gốc). 5 câu ngắn không có bản thật:
chỉ B và C.

| Thư mục audio | Nguồn local |
|---|---|
| `audio/long/{1,2,3}_{real,old,v5}.wav` | real: `demo_long3_3way/real/…`; old: `v4l_pswap50_long20/…`; v5: `artifacts/f5tts_2026_12_31/demo_long3/…` |
| `audio/qa/{real,old,v5}.wav` | real: `artifacts/f5tts_2026_12_31/demo_qa1_real/7kWUC2GnBeM_0016.wav` (cắt `frame_range [3,679)` = 7,21 s); old: `v4f_clean_qa20/…`; v5: `artifacts/f5tts_2026_12_31/demo_qa1/7kWUC2GnBeM_0016.wav` |
| `audio/short/{1..5}_{old,v5}.wav` | old: `v4f_clean_short5/text_*.wav`; v5: `artifacts/f5tts_2026_12_31/short5_rate37/text_*.wav` |

Bản cũ đã bỏ khỏi trang: `clean20`, `v4f_clean_qa20_ref141` (giữ lịch sử trong git).

### Bộ audio v5 dùng cho demo

- **Long** (`artifacts/f5tts_2026_12_31/demo_long3/`): 3 clip được chọn biến thể tốt nhất, seed 0:
  - `0004`: `Hôm nay, đó là buổi chia sẻ pháp, cuối lẽ ra thì còn.` — speed 0,75, CER 0,000,
    7,06 s (thật 8,05 s), UTMOS 2,52, SV 0,930, F0 122,3 vs 116,5 Hz.
  - `0005`: `Hai buổi nữa, nhưng mà tại vì mấy tuần tới đó, là thầy đi Phật sự ở các tỉnh.` —
    speed 1,0, CER 0,041, 8,34 s (thật 8,41 s), UTMOS 2,18, SV 0,922, F0 118,2 vs 116,0 Hz.
  - `0006`: `Và cứ đi trong tuần như vậy là đi hết mấy ngày rồi về, vì đang nhập hà, cho nên là
    phải về, về rồi lại đi lại.` — speed 1,3, CER 0,009, 8,70 s (thật 9,06 s), UTMOS 2,01,
    SV 0,919, F0 117,1 vs 116,8 Hz.
- **QA** (`demo_qa1/`): `7kWUC2GnBeM_0016`, speed 0,80, seed 0, CER 0,000 / WER 0,000,
  6,72 s (bản thật cắt 7,21 s), UTMOS 2,30, SV 0,921, F0 120,9 vs 115,4 Hz.
- **Short** (`short5_rate37/`): target-rate 3,70, seed 0; 5 clip CER 0,0067 / WER 0,019,
  UTMOS 2,23, thời lượng TB 6,45 s (v4f cũ 5,19 s).

Bộ demo long được chọn biến thể (dấu câu/speed); **bảng 20 clip là chạy hàng loạt seed 0,
không chọn lọc** (target-rate 2,65 cho long, 2,90 cho QA).

### Engine v5: F5-TTS ViVoice 6000h

- Repo/tool: `tools/vienminh_f5tts_synth.py`; venv riêng `/Users/mps/dvchd/.venvs/f5tts`;
  code phải là bản Space `artifacts/f5tts_2026_12_31/space` (bản repo gốc cho output rác với
  checkpoint 6000h), checkpoint `artifacts/f5tts_2026_12_31/model/model_last_6000h.pt`,
  vocab `config_6000h.json`.
- Reference: `data/vienminh/new_audio_nr95_holdout/jsJx1mHbDS0_0005.wav` (8,4 s, giọng giảng thật);
  ref text `hai buổi nữa nhưng mà tại vì mấy tuần tới đó là thầy đi Phật sự ở các tỉnh`.
- `--target-rate`: tự tính `speed` theo từng câu để đạt số âm tiết/giây mục tiêu (2,65 giảng dài;
  2,90 trả lời; 3,70 câu ngắn), bù công thức độ dài F5 tính theo byte UTF-8.
- Vocoder Vocos gốc (`charactr/vocos-mel-24khz`), không fine-tune.
- Giấy phép: F5-TTS ViVoice **CC-BY-NC-SA-4.0** (nghiên cứu/phi thương mại); F5 gốc MIT.

### Số đo chính (20 clip holdout, Whisper small)

| Bộ | Thật | v4f cũ | v5 F5 | ZeroTTS (tham khảo) |
|---|---|---|---|---|
| CER long20 / WER | 0,150 / 0,239 | 0,154 / 0,278 | **0,082 / 0,130** | 0,091 / 0,136 |
| CER QA10 / WER | 0,197 / 0,299 | 0,124 / 0,231 | 0,149 / **0,183** | 0,173 / 0,229 |
| CER short5 / WER | — | 0,144 / 0,298 | **0,007 / 0,019** | 0,034 / 0,088 |
| UTMOS long / QA / short | 1,82 / — / — | 1,62 / 1,57 / 1,43 | 2,18 / 2,08 / 2,23 | 2,62 / 2,39 / 2,61 |
| DNSMOS long SIG / OVR | 3,27 / 3,00 | 2,73 / 2,52 | **3,44 / 3,17** | 3,56 / 3,28 |
| WavLM-SV long | 0,917 (real-next) | 0,928 | 0,921 | 0,932 |

Điểm còn lệch của v5: F0 thấp hơn ~1,4 st (long) / ~1,0 st (QA); pause ít hơn thật rõ rệt
(long 2,70 nhịp/1,97 s vs 5,40/3,28 s; QA 2,70/1,83 vs 6,00/3,07); centroid sáng hơn; SV thấp hơn
v4f cũ/ZeroTTS một chút. Chi tiết và bảng đầy đủ trên trang + `docs/VIENMINH_NATURAL_V3.md`.

### Bản v4f cũ (B)

v4f = decoder v2 + postnet (`ckpt_1500`) + style + long-pause + Vocos denoise-HF + reference
F0/WORLD; giảng dài dùng thêm pause head cải tiến (`pause_swap_joint50.pt`), QA/short dùng v4f gốc
(`v4f_clean_qa20`, `v4f_clean_short5`). Thầy nghe và báo vẫn còn rè/méo; chẩn đoán cho thấy
Vocos fine-tune (denoise 2000 / HF 500) làm giảm chất lượng tín hiệu trên mel thật
(copy-synth: Vocos gốc SIG 3,257/OVR 3,003; denoise-HF 3,022/2,655) và acoustic cũ còn tụt thêm
(v4f sạch 2,742/2,527). Trộn vocoder không đủ và hại CER; WORLD cải thiện so với raw nhưng không
chữa gốc acoustic. ⇒ chuyển hẳn sang F5.

### Bản thật QA0016

`data/vienminh/new_audio_nr95/7kWUC2GnBeM_0016.wav` dài 9,36 s; manifest `frame_range [3, 679)`
tương ứng 7,21 s. Bản cắt lưu tại `artifacts/f5tts_2026_12_31/demo_qa1_real/7kWUC2GnBeM_0016.wav`.
Bản thật trong `demo_long3_3way/qa_real/` (9,36 s) không còn dùng trên trang.

## Build site local

```sh
cd /Users/mps/dvchd/ViFastTts
./deploy/vienminh_demo/stage_audio.sh
```

Script kiểm tra đủ file nguồn, copy, rồi chạy
`tools/vienminh_level_match.py --dir "$SITE/audio" --target-rms 0.05 --peak-ceiling 0.95`.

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
curl -fsS -o /dev/null -w '%{http_code} %{content_type}\n' https://tts.vifast.org/vienminh-demo/audio/long/1_v5.wav
curl -fsS -o /dev/null -w '%{http_code} %{content_type}\n' https://tts.vifast.org/vienminh-demo/audio/qa/v5.wav
curl -fsS https://tts.vifast.org/vienminh-demo/ | grep -F 'F5-TTS ViVoice'
echo | openssl s_client -connect tts.vifast.org:443 -servername tts.vifast.org 2>/dev/null \
  | openssl x509 -noout -issuer -dates
```

Trang có `noindex`, `robots.txt` chặn và `X-Robots-Tag`; chỉ chia sẻ link cho người cần nghe.

## Lịch sử chẩn đoán & số đo đầy đủ

Xem `docs/VIENMINH_NATURAL_V3.md` (các mục DNSMOS/copy-synth/vocoder mix, ZeroTTS, F5, v5).
