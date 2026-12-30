#!/usr/bin/env bash
# Dựng site tĩnh (index + audio) từ artifacts local để rsync lên jp.
#   ./deploy/vienminh_demo/stage_audio.sh
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"

BASE="artifacts/naturalness_2026_12_28"
SITE="$BASE/web_vienminh/site"
LONG="$BASE/demo_long3_3way"
DEMO5_CLEAN="$BASE/demo5_compare_final_a175/clean20"
V4_SHORT="$BASE/v4f_clean_short5"
# Giảng dài (31/12/2026 chiều): pause head cải tiến ghép từ joint50 vào ckpt_1500
# (F1 pause .490 -> .526, UTMOS 1.585 -> 1.619, CER .152 -> .154); QA/short giữ v4f gốc
# vì pause head mới làm QA CER .124 -> .152.
V4_LONG="$BASE/v4l_pswap50_long20"
V4_QA="$BASE/v4f_clean_qa20"
V4_QA_ALT="$BASE/v4f_clean_qa20_ref141"

rm -rf "$SITE/audio"
mkdir -p "$SITE/audio/long" "$SITE/audio/qa" "$SITE/audio/short"
cp deploy/vienminh_demo/index.html "$SITE/index.html"
chmod 644 "$SITE/index.html"
printf 'User-agent: *\nDisallow: /\n' > "$SITE/robots.txt"

for i in 0004 0005 0006; do
  n=$((10#$i - 3))
  cp "$LONG/real/jsJx1mHbDS0_$i.wav"          "$SITE/audio/long/${n}_real.wav"
  cp "$LONG/clean20/synth_jsJx1mHbDS0_$i.wav" "$SITE/audio/long/${n}_clean20.wav"
  cp "$V4_LONG/jsJx1mHbDS0_$i.wav"            "$SITE/audio/long/${n}_v4.wav"
done

cp "$LONG/qa_real/7kWUC2GnBeM_0016.wav"             "$SITE/audio/qa/real.wav"
cp "$LONG/qa_clean20/synth_7kWUC2GnBeM_0016.wav"    "$SITE/audio/qa/clean20.wav"
cp "$V4_QA/7kWUC2GnBeM_0016.wav"                    "$SITE/audio/qa/v4.wav"
cp "$V4_QA_ALT/7kWUC2GnBeM_0016.wav"                "$SITE/audio/qa/v4_ref141.wav"

for i in 0 1 2 3 4; do
  cp "$DEMO5_CLEAN/text_$i.wav" "$SITE/audio/short/$((i + 1))_clean20.wav"
  cp "$V4_SHORT/text_$i.wav"    "$SITE/audio/short/$((i + 1))_v4.wav"
done

# Cân mức RMS (frame có tiếng) cho A/B/C cùng độ to, tránh bản synth to hơn 6–8 dB.
.venv/bin/python tools/vienminh_level_match.py --dir "$SITE/audio" --target-rms 0.05 --peak-ceiling 0.95
chmod -R a+rX "$SITE"
echo "site: $SITE ($(du -sh "$SITE" | cut -f1))"
