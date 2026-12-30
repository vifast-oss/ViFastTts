# Trang nghe thử Viên Minh v4f (rõ lời, Vocos denoise-HF, audio sạch không cắt đỉnh)

Trang tĩnh để thầy nghe A/B/C qua internet: **https://tts.vifast.org/vienminh-demo/**

Dùng chung host + cert Let's Encrypt của `tts.vifast.org`; router Traefik `PathPrefix(/vienminh-demo)`
ưu tiên 1000, strip prefix rồi trỏ vào container nginx tĩnh. Không cần cấp cert mới.

- `index.html` — trang nghe (self-contained CSS/JS, không gọi mạng ngoài).
- `docker-compose.yml` + `nginx.conf` — container nginx join network `coolify`, router PathPrefix trên `jp`.
- `stage_audio.sh` — copy audio từ `artifacts/` vào `artifacts/naturalness_2026_12_28/web_vienminh/site/` (audio không commit), rồi cân mức RMS bằng `tools/vienminh_level_match.py`.
- Audio không nằm trong git; stage lại từ `artifacts/` mỗi khi đổi bản.

## Nguồn audio (v4f sạch, 31/12/2026)

| Thư mục audio | Nguồn local |
|---|---|
| `audio/long/{1,2,3}_{real,clean20,v4}.wav` | `demo_long3_3way/{real,clean20}/…`; v4f: `v4f_clean_long20/` |
| `audio/qa/{real,clean20,v4,v4_ref141}.wav` | `demo_long3_3way/qa_*`; v4f: `v4f_clean_qa20/`, `v4f_clean_qa20_ref141/` |
| `audio/short/{1..5}_{clean20,v4}.wav` | `demo5_compare_final_a175/clean20/`; v4f: `v4f_clean_short5/` |

Bản v4f = decoder v2 + postnet của clean20 + style conditioning + long-pause
(`runs/acoustic_vienminh_v2_style_longpause/ckpt_1500.pt`) + **Vocos denoise-HF**
(`runs/vocoder_vienminh_denoise_hf/ckpt_500.pt`, khởi từ `runs/vocoder_vienminh_denoise/ckpt_2000.pt`:
denoise 2000 bước với input mel làm mượt kernel 9, target mel sạch, rồi fine-tune 500 bước nhấn
loss mel bin ≥60 ×3), gate 0,925, speed 0,8, alpha 2,0 (giảng dài) /
1,5 (trả lời, câu ngắn), reference F0 target 124,5 Hz (giảng Pháp) / 121 Hz (trả lời)
và cân ngữ điệu k=1,0 / 1,10 (WORLD, `--f0-range-scale`).
Config `configs/vienminh_v2_style_longpause.yaml` / `vienminh_v2_style_short.yaml` đọc
mặc định cả `inference.vocoder_checkpoint` lẫn target/k qua `tools/vienminh_v3_reference_synth.py`.
5 câu ngắn dùng `configs/vienminh_v2_style_short.yaml` (gate 0,99, speed 0,8).

## Sửa cắt đỉnh & cân mức (31/12/2026)

Thầy nghe bản phát trên trang (30/12) thấy **rè/vỡ/ồn, méo, không giống giọng thầy**. Đo lại:
các file v4 dài/câu ngắn đang phát có peak đúng 1,0, **0,03–0,14% mẫu bị cắt đỉnh**, crest
16–19 dB (bản thật 22–26 dB), to hơn bản thật 6–8 dB. Nguyên nhân: `retune_world` trước đây
ghi PCM_16 mà chưa chuẩn hoá đỉnh sau WORLD. Từ vòng 8 `retune_world` đã chuẩn hoá đỉnh ≤0,99.

- Sinh lại toàn bộ: `v4f_clean_long20/`, `v4f_clean_qa20/`, `v4f_clean_qa20_ref141/`,
  `v4f_clean_short5/` — 0 mẫu cắt đỉnh, crest ~20,6–21,5 dB.
- `stage_audio.sh` chạy `tools/vienminh_level_match.py --dir site/audio --target-rms 0.05
  --peak-ceiling 0.95`: đưa **cả A (thật), B (clean20), C (v4f)** về cùng RMS trên frame có
  tiếng 0,050 (trước đây v4f to hơn thật 6–8 dB), peak site tối đa 0,756, 0 mẫu cắt.
- CER đo lại trên audio sạch: giảng dài 20 clip **0,1524 / WER 0,2720**; trả lời 10 clip
  **0,1239 / WER 0,2308**; câu ngắn **0,1436 / WER 0,2978** (tương đương bản cũ, chênh nhỏ
  trong nhiễu). Kiến trúc/checkpoint vẫn là v4f.

## Build site local

```sh
cd /Users/mps/dvchd/ViFastTts
./deploy/vienminh_demo/stage_audio.sh
```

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
curl -fsS -o /dev/null -w '%{http_code} %{content_type}\n' https://tts.vifast.org/vienminh-demo/audio/long/1_v4.wav
echo | openssl s_client -connect tts.vifast.org:443 -servername tts.vifast.org 2>/dev/null \
  | openssl x509 -noout -issuer -dates
```

Trang có `noindex`, `robots.txt` chặn và `X-Robots-Tag`; chỉ chia sẻ link cho người cần nghe.
