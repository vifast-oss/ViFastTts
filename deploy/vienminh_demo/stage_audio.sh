#!/usr/bin/env bash
# Dựng site tĩnh (index + audio) từ artifacts local để rsync lên jp.
# Bản v6.13 (01/01/2027): A thật · B v4f cũ · C v5.1 F5 · D v6.13 (D v6.6 + 24 clip E OmniVoice qua cổng: 15 giảng dài, 9 trả lời; câu ngắn giữ v6.0) · E v6.7 OmniVoice (thử nghiệm).
#   E: giảng dài/QA/câu ngắn dùng OmniVoice 775M fine-tune tiếng Việt (ref long0027 / QA0020, 64 bước, guidance 1,5,
#   duration theo bản thật nếu có); demo dùng seed tốt nhất trong 100–400 cho 6 clip long/QA. Dataset Dolly-Audio
#   CC-BY-NC-SA-4.0: chỉ thử nghiệm/phi thương mại.
#   D v6.13: 15 clip giảng dài (v6.8/v6.9: 0004, 0006, 0014, 0017, 0024, 0026, 0029, 0033; v6.10 thêm 0020, 0023, 0027, 0028; v6.12 thay 0005 bằng OmniVoice audio-head refmix s128; v6.13 thay 0019, 0034 bằng OmniVoice base ref0025cut s128 seed300)
#   + 9 clip QA giữ nguyên v6.11 (v6.8/v6.9: 0020, 0066, 0114, 0120, 0141, 0152, 0158; v6.10 thêm 0031; v6.11 thay 0078 và nâng 0120 lên s128 ref0020) dùng
#   OmniVoice E qua cổng; 20/40 clip giữ D v6.6 ZeroTTS.
#   Demo 4 long + 4 QA (tổng 60 WAV); v6.13: long 0025/0005/0019/0034; QA 0066/0078/0120/0158 (0078/0120 đã vào demo).
#   Long demo 0025/0005/0019/0034: 0025 giữ ZeroTTS v6.4; 0005 mới v6.12; 0019/0034 mới v6.13;
#   QA demo 0066 giữ E refmix20_114 (v6.9), 0078/0120 mới thay từ v6.11 (s128 ref0020), 0158 (v6.10);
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
O="artifacts/omnivoice_2027_01_01"
O_LONG="$O/v67_demo_long_selected"
O_QA="$O/v67_demo_qa_selected"
O_SHORT="$O/short5_g15_s64_refqa_0020"
O_LONG_FULL="$O/full20_long_g15_s64_ref0027"   # E v6.7 cho demo mới long 0023
O_QA_FULL="$O/full20_qa_g15_s64_ref0020"       # E v6.7 cho demo mới QA 0158
Z_REAL="$Z/demo_v6_real"       # bản thật 0017/0025/0023/0032/0066/0068/0072/0158 cắt đúng frame_range
Z_LONG="$Z/v613_long20_selected"   # D long v6.13 = v6.12 + long0019/0034 (base ref0025cut s128 seed300)
Z_QA="$Z/v611_qa20_selected"
Z_SHORT="$Z/v6_short5_A"

rm -rf "$SITE/audio"
mkdir -p "$SITE/audio/long" "$SITE/audio/qa" "$SITE/audio/qa2" "$SITE/audio/qa3" "$SITE/audio/qa4" "$SITE/audio/short"
cp deploy/vienminh_demo/index.html "$SITE/index.html"
chmod 644 "$SITE/index.html"
printf 'User-agent: *\nDisallow: /\n' > "$SITE/robots.txt"

for pair in "0025 1" "0005 2" "0019 3" "0034 4"; do
  i=${pair% *}
  n=${pair#* }
  omni_src="$O_LONG"
  if [ "$i" = "0023" ] || [ "$i" = "0005" ] || [ "$i" = "0019" ] || [ "$i" = "0034" ]; then omni_src="$O_LONG_FULL"; fi
  cp "$Z_REAL/jsJx1mHbDS0_$i.wav" "$SITE/audio/long/${n}_real.wav"
  cp "$V4_LONG/jsJx1mHbDS0_$i.wav" "$SITE/audio/long/${n}_old.wav"
  cp "$F5_LONG/jsJx1mHbDS0_$i.wav" "$SITE/audio/long/${n}_f5.wav"
  cp "$Z_LONG/jsJx1mHbDS0_$i.wav"  "$SITE/audio/long/${n}_v64.wav"
  cp "$omni_src/jsJx1mHbDS0_$i.wav"  "$SITE/audio/long/${n}_omni.wav"
done

cp "$Z_REAL/7kWUC2GnBeM_0066.wav" "$SITE/audio/qa/real.wav"
cp "$V4_QA/7kWUC2GnBeM_0066.wav"  "$SITE/audio/qa/old.wav"
cp "$F5_QA/7kWUC2GnBeM_0066.wav"  "$SITE/audio/qa/f5.wav"
cp "$Z_QA/7kWUC2GnBeM_0066.wav"   "$SITE/audio/qa/v62.wav"
cp "$O_QA/7kWUC2GnBeM_0066.wav"   "$SITE/audio/qa/omni.wav"

# QA0078 mới thay từ v6.11, đưa vào demo v6.12: A thật (frame_range), B v4f, C F5, D OmniVoice s128 ref0020 seed100 (qua cổng), E v6.7 full20 ref0020.
cp "$Z_REAL/7kWUC2GnBeM_0078.wav" "$SITE/audio/qa2/real.wav"
cp "$V4_QA/7kWUC2GnBeM_0078.wav"  "$SITE/audio/qa2/old.wav"
cp "$F5_QA/7kWUC2GnBeM_0078.wav"  "$SITE/audio/qa2/f5.wav"
cp "$Z_QA/7kWUC2GnBeM_0078.wav"   "$SITE/audio/qa2/v611.wav"
cp "$O_QA_FULL/7kWUC2GnBeM_0078.wav" "$SITE/audio/qa2/omni.wav"

# QA0120 mới thay từ v6.11 (nâng s64 → s128), đưa vào demo v6.12: A thật, B v4f, C F5, D OmniVoice s128 ref0020 seed100, E v6.7 full20 ref0020.
cp "$Z_REAL/7kWUC2GnBeM_0120.wav" "$SITE/audio/qa3/real.wav"
cp "$V4_QA/7kWUC2GnBeM_0120.wav"  "$SITE/audio/qa3/old.wav"
cp "$F5_QA/7kWUC2GnBeM_0120.wav"  "$SITE/audio/qa3/f5.wav"
cp "$Z_QA/7kWUC2GnBeM_0120.wav"   "$SITE/audio/qa3/v611.wav"
cp "$O_QA_FULL/7kWUC2GnBeM_0120.wav" "$SITE/audio/qa3/omni.wav"

# QA0158 mới ở v6.10: A thật, B v4f, C F5, D OmniVoice s128 ref0114 (qua cổng), E v6.7 full20 ref0020.
cp "$Z_REAL/7kWUC2GnBeM_0158.wav" "$SITE/audio/qa4/real.wav"
cp "$V4_QA/7kWUC2GnBeM_0158.wav"  "$SITE/audio/qa4/old.wav"
cp "$F5_QA/7kWUC2GnBeM_0158.wav"  "$SITE/audio/qa4/f5.wav"
cp "$Z_QA/7kWUC2GnBeM_0158.wav"   "$SITE/audio/qa4/v610.wav"
cp "$O_QA_FULL/7kWUC2GnBeM_0158.wav" "$SITE/audio/qa4/omni.wav"

for i in 0 1 2 3 4; do
  cp "$V4_SHORT/text_$i.wav" "$SITE/audio/short/$((i + 1))_old.wav"
  cp "$F5_SHORT/text_$i.wav" "$SITE/audio/short/$((i + 1))_f5.wav"
  cp "$Z_SHORT/text_$i.wav"  "$SITE/audio/short/$((i + 1))_v61.wav"
  cp "$O_SHORT/text_$i.wav"  "$SITE/audio/short/$((i + 1))_omni.wav"
done

count=$(find "$SITE/audio" -type f -name '*.wav' | wc -l | tr -d ' ')
if [ "$count" -ne 60 ]; then
  echo "Thiếu audio: có $count / 60 file WAV" >&2
  exit 1
fi

# Cân mức RMS (frame có tiếng) cho các bản cùng độ to, tránh bản synth to/nhỏ hơn.
.venv/bin/python tools/vienminh_level_match.py --dir "$SITE/audio" --target-rms 0.05 --peak-ceiling 0.95
chmod -R a+rX "$SITE"
echo "site: $SITE ($(du -sh "$SITE" | cut -f1))"
