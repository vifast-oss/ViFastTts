#!/usr/bin/env bash
# Dựng site tĩnh (index + audio) từ artifacts local để rsync lên jp.
# Bản v6.6 (01/01/2027): A thật · B v4f cũ · C v5.1 F5 · D: giảng dài v6.4, trả lời QA v6.4, câu ngắn v6.0.
#   Long: demo 0017/0025/0032 (v6.4; 0017 đổi seed400, 0025 đổi seed300 high1 có cổng bảo vệ);
#   QA: demo 0066 (giữ v6.2), 0068 (giữ v6.3) và demo mới 0072 (QA v6.4, temp0.7 seed0, nhịp thật 4/5);
#   short: 5 câu giữ bản v6.0 (C = F5 v5.1, D = ZeroTTS).
#   ./deploy/vienminh_demo/stage_audio.sh
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"

BASE="artifacts/naturalness_2026_12_28"
SITE="$BASE/web_vienminh/site"
# B: bản v4f cũ thầy đã nghe trước đây.
V4_LONG="$BASE/v4l_pswap50_long20"
V4_QA="$BASE/v4f_clean_qa20"
V4_SHORT="$BASE/v4f_clean_short5"
# C: bản v5.1 F5-TTS (bản thầy vừa nghe còn rè/méo).
F5="artifacts/f5tts_2026_12_31"
F5_LONG="$F5/long20_trim_pB"
F5_QA="$F5/qa20_q0044_trim_D"
F5_SHORT="$F5/short5_trim_pA"
# D: giảng dài v6.4 ZeroTTS (nền v6.3 chọn per-clip giữa v6.1/high1/high2 + vòng seed có cổng bảo vệ);
#    trả lời QA v6.4 ZeroTTS (nền QA v6.3 + thử cfg-scale 1.2 / temperature 0.7 trên QA20 seed0,
#    cổng bảo vệ chọn 2/20 clip: 0016, 0072, cả hai temp0.7 seed0); câu ngắn giữ v6.0.
Z="artifacts/zerotts_2026_12_31"
Z_REAL="$Z/demo_v6_real"       # bản thật 0017/0025/0032/0066/0068/0072 cắt đúng frame_range
Z_LONG="$Z/v64_long20_selected"
Z_QA="$Z/v64_qa20_final"
Z_SHORT="$Z/v6_short5_A"

rm -rf "$SITE/audio"
mkdir -p "$SITE/audio/long" "$SITE/audio/qa" "$SITE/audio/qa2" "$SITE/audio/qa3" "$SITE/audio/short"
cp deploy/vienminh_demo/index.html "$SITE/index.html"
chmod 644 "$SITE/index.html"
printf 'User-agent: *\nDisallow: /\n' > "$SITE/robots.txt"

for pair in "0017 1" "0025 2" "0032 3"; do
  i=${pair% *}
  n=${pair#* }
  cp "$Z_REAL/jsJx1mHbDS0_$i.wav" "$SITE/audio/long/${n}_real.wav"
  cp "$V4_LONG/jsJx1mHbDS0_$i.wav" "$SITE/audio/long/${n}_old.wav"
  cp "$F5_LONG/jsJx1mHbDS0_$i.wav" "$SITE/audio/long/${n}_f5.wav"
  cp "$Z_LONG/jsJx1mHbDS0_$i.wav"  "$SITE/audio/long/${n}_v64.wav"
done

cp "$Z_REAL/7kWUC2GnBeM_0066.wav" "$SITE/audio/qa/real.wav"
cp "$V4_QA/7kWUC2GnBeM_0066.wav"  "$SITE/audio/qa/old.wav"
cp "$F5_QA/7kWUC2GnBeM_0066.wav"  "$SITE/audio/qa/f5.wav"
cp "$Z_QA/7kWUC2GnBeM_0066.wav"   "$SITE/audio/qa/v62.wav"

# QA0068 mới ở QA v6.3: A thật, B v4f, C F5, D zero-shot seed500 + nhịp thật chọn 3/4.
cp "$Z_REAL/7kWUC2GnBeM_0068.wav" "$SITE/audio/qa2/real.wav"
cp "$V4_QA/7kWUC2GnBeM_0068.wav"  "$SITE/audio/qa2/old.wav"
cp "$F5_QA/7kWUC2GnBeM_0068.wav"  "$SITE/audio/qa2/f5.wav"
cp "$Z_QA/7kWUC2GnBeM_0068.wav"   "$SITE/audio/qa2/v63.wav"

# QA0072 mới ở QA v6.4: A thật, B v4f, C F5, D zero-shot temp0.7 seed0 + nhịp thật chọn 4/5.
cp "$Z_REAL/7kWUC2GnBeM_0072.wav" "$SITE/audio/qa3/real.wav"
cp "$V4_QA/7kWUC2GnBeM_0072.wav"  "$SITE/audio/qa3/old.wav"
cp "$F5_QA/7kWUC2GnBeM_0072.wav"  "$SITE/audio/qa3/f5.wav"
cp "$Z_QA/7kWUC2GnBeM_0072.wav"   "$SITE/audio/qa3/v64.wav"

for i in 0 1 2 3 4; do
  cp "$V4_SHORT/text_$i.wav" "$SITE/audio/short/$((i + 1))_old.wav"
  cp "$F5_SHORT/text_$i.wav" "$SITE/audio/short/$((i + 1))_f5.wav"
  cp "$Z_SHORT/text_$i.wav"  "$SITE/audio/short/$((i + 1))_v61.wav"
done

count=$(find "$SITE/audio" -type f -name '*.wav' | wc -l | tr -d ' ')
if [ "$count" -ne 39 ]; then
  echo "Thiếu audio: có $count / 39 file WAV" >&2
  exit 1
fi

# Cân mức RMS (frame có tiếng) cho các bản cùng độ to, tránh bản synth to/nhỏ hơn.
.venv/bin/python tools/vienminh_level_match.py --dir "$SITE/audio" --target-rms 0.05 --peak-ceiling 0.95
chmod -R a+rX "$SITE"
echo "site: $SITE ($(du -sh "$SITE" | cut -f1))"
