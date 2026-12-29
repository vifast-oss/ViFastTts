#!/usr/bin/env bash
# Dựng site tĩnh (index + audio) từ artifacts local để rsync lên jp.
#   ./deploy/vienminh_demo/stage_audio.sh
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"

BASE="artifacts/naturalness_2026_12_28"
SITE="$BASE/web_vienminh/site"
LONG="$BASE/demo_long3_3way"
DEMO5="$BASE/demo5_compare_final_a175"

mkdir -p "$SITE/audio/long" "$SITE/audio/qa" "$SITE/audio/short"
cp deploy/vienminh_demo/index.html "$SITE/index.html"
chmod 644 "$SITE/index.html"
printf 'User-agent: *\nDisallow: /\n' > "$SITE/robots.txt"

for i in 0004 0005 0006; do
  n=$((10#$i - 3))
  cp "$LONG/real/jsJx1mHbDS0_$i.wav"          "$SITE/audio/long/${n}_real.wav"
  cp "$LONG/clean20/synth_jsJx1mHbDS0_$i.wav" "$SITE/audio/long/${n}_clean20.wav"
  cp "$LONG/v3_final/jsJx1mHbDS0_$i.wav"      "$SITE/audio/long/${n}_v3.wav"
done

cp "$LONG/qa_real/7kWUC2GnBeM_0016.wav"             "$SITE/audio/qa/real.wav"
cp "$LONG/qa_clean20/synth_7kWUC2GnBeM_0016.wav"    "$SITE/audio/qa/clean20.wav"
cp "$LONG/qa_v3_final/7kWUC2GnBeM_0016.wav"         "$SITE/audio/qa/v3_ref141.wav"
cp "$LONG/qa_v3_first20.wav"                         "$SITE/audio/qa/v3_ref126.wav"

for i in 0 1 2 3 4; do
  cp "$DEMO5/clean20/text_$i.wav"  "$SITE/audio/short/$((i + 1))_clean20.wav"
  cp "$DEMO5/v3_final/text_$i.wav" "$SITE/audio/short/$((i + 1))_v3.wav"
done

chmod -R a+rX "$SITE"
echo "site: $SITE ($(du -sh "$SITE" | cut -f1))"
