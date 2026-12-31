#!/usr/bin/env bash
# Dựng site tĩnh (index + audio) từ artifacts local để rsync lên jp.
# Bản v5.1 (31/12/2026 khuya): A = thật, B = v4f cũ, C = F5-TTS đã cắt im lặng + giãn nhịp.
#   Long: reference 0005 gốc, pause B; QA: reference QA0044, pause D; short: reference 0005, pause A.
#   ./deploy/vienminh_demo/stage_audio.sh
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"

BASE="artifacts/naturalness_2026_12_28"
SITE="$BASE/web_vienminh/site"
# B: bản v4f cũ đang phát trên trang trước (giảng dài pause head mới, QA/short v4f gốc).
V4_LONG="$BASE/v4l_pswap50_long20"
V4_QA="$BASE/v4f_clean_qa20"
V4_SHORT="$BASE/v4f_clean_short5"
# C: F5-TTS ViVoice 6000h (zero-shot), sinh bằng tools/vienminh_f5tts_synth.py.
F5="artifacts/f5tts_2026_12_31"
LONG_REAL="$F5/demo_v51_long_real"  # bản thật 0006/0019/0032 cắt đúng frame_range
F5_LONG="$F5/long20_trim_pB"        # long20 cắt im lặng + pause B, ref 0005 gốc
F5_QA="$F5/qa20_q0044_trim_D"       # QA20 ref QA0044 + pause D
F5_QA_REAL="$F5/demo_v51_qa_real"   # bản thật QA0053 cắt frame_range [0,755) = 8,05 s
F5_SHORT="$F5/short5_trim_pA"       # short5 ref 0005 + cắt + pause A

rm -rf "$SITE/audio"
mkdir -p "$SITE/audio/long" "$SITE/audio/qa" "$SITE/audio/short"
cp deploy/vienminh_demo/index.html "$SITE/index.html"
chmod 644 "$SITE/index.html"
printf 'User-agent: *\nDisallow: /\n' > "$SITE/robots.txt"

for pair in "0006 1" "0019 2" "0032 3"; do
  i=${pair% *}
  n=${pair#* }
  cp "$LONG_REAL/jsJx1mHbDS0_$i.wav" "$SITE/audio/long/${n}_real.wav"
  cp "$V4_LONG/jsJx1mHbDS0_$i.wav"        "$SITE/audio/long/${n}_old.wav"
  cp "$F5_LONG/jsJx1mHbDS0_$i.wav"        "$SITE/audio/long/${n}_v5.wav"
done

cp "$F5_QA_REAL/7kWUC2GnBeM_0053.wav" "$SITE/audio/qa/real.wav"
cp "$V4_QA/7kWUC2GnBeM_0053.wav"      "$SITE/audio/qa/old.wav"
cp "$F5_QA/7kWUC2GnBeM_0053.wav"      "$SITE/audio/qa/v5.wav"

for i in 0 1 2 3 4; do
  cp "$V4_SHORT/text_$i.wav" "$SITE/audio/short/$((i + 1))_old.wav"
  cp "$F5_SHORT/text_$i.wav" "$SITE/audio/short/$((i + 1))_v5.wav"
done

# Cân mức RMS (frame có tiếng) cho A/B/C cùng độ to, tránh bản synth to/nhỏ hơn.
.venv/bin/python tools/vienminh_level_match.py --dir "$SITE/audio" --target-rms 0.05 --peak-ceiling 0.95
chmod -R a+rX "$SITE"
echo "site: $SITE ($(du -sh "$SITE" | cut -f1))"
