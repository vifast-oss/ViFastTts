# Trang nghe thử Viên Minh v3

Trang tĩnh để thầy nghe A/B/C qua internet: **https://tts.vifast.org/vienminh-demo/**

Dùng chung host + cert Let's Encrypt của `tts.vifast.org`; router Traefik `PathPrefix(/vienminh-demo)`
ưu tiên 1000, strip prefix rồi trỏ vào container nginx tĩnh. Không cần cấp cert mới.

- `index.html` — trang nghe (self-contained CSS/JS, không gọi mạng ngoài).
- `docker-compose.yml` + `nginx.conf` — container nginx join network `coolify`, router PathPrefix trên `jp`.
- Audio không nằm trong git; được stage từ `artifacts/` khi deploy.

## Nguồn audio

| Thư mục audio | Nguồn local |
|---|---|
| `audio/long/{1,2,3}_{real,clean20,v3}.wav` | `artifacts/naturalness_2026_12_28/demo_long3_3way/` |
| `audio/qa/{real,clean20,v3_ref141,v3_ref126}.wav` | `demo_long3_3way/qa_*`, `qa_v3_first20.wav` |
| `audio/short/{1..5}_{clean20,v3}.wav` | `demo5_compare_final_a175/{clean20,v3_final}/text_{0..4}.wav` |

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
ssh root@jp 'cd /opt/vienminh-demo && docker compose up -d'
# nhớ chmod a+rX site/ (rsync giữ mode 600 của index.html sẽ làm nginx 403)
ssh root@jp 'chmod -R a+rX /opt/vienminh-demo/site'
```

Kiểm chứng:

```sh
curl -fsS https://tts.vifast.org/vienminh-demo/healthz
curl -fsS -o /dev/null -w '%{http_code} %{content_type}\n' https://tts.vifast.org/vienminh-demo/audio/long/1_v3.wav
echo | openssl s_client -connect tts.vifast.org:443 -servername tts.vifast.org 2>/dev/null \
  | openssl x509 -noout -issuer -dates
```

Trang có `noindex`, `robots.txt` chặn và `X-Robots-Tag`; chỉ chia sẻ link cho người cần nghe.
