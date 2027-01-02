#!/usr/bin/env bash
# Dựng site tĩnh (index + audio) từ artifacts local để rsync lên jp.
# Bản v6.42 (02/01/2027): v6.42 thay long0005 (Đoạn 6 demo) bằng OmniVoice base ref_long_0005 self-ref s128 g1.5 seed165 duration-scale 1,11 — đổi 1 WAV 6_v64, 104 WAV còn lại giữ nguyên. A thật · B v4f cũ · C v5.1 F5 · D v6.36 (D v6.6 + 39 clip OmniVoice; v6.17 sửa long0031/QA0103, v6.18 sửa long0024/long0014, v6.19 sửa QA0057/QA0105, v6.20 sửa long0008 và đưa 5 câu ngắn sang OmniVoice, v6.21 sửa QA0131/QA0021, v6.22 giảm chói cao tần nhẹ QA0066 bằng high-shelf bậc 2 fc=5 kHz trừ 0,70×thành phần cao tần, v6.23 thay long0014 bằng OmniVoice base self-ref0014 s128 g1.5 seed117, v6.24 thay long0024 bằng OmniVoice base self-ref0024 s128 g1.5 seed109, v6.25 thay QA0148 bằng OmniVoice base self-ref0148 s128 g1.5 seed114 + thêm QA0148 vào demo, v6.26 giảm cao tần nhẹ QA0148 bằng high-shelf bậc 2 fc=5 kHz trừ 0,70×HPF trên bản v6.25; v6.27 thay long0031 bằng OmniVoice base self-ref0031 s128 seed112; v6.28 thay long0026 bằng OmniVoice base self-ref0026 cut10 s128 seed115 duration-scale 1,10 + thêm long0026 vào demo; v6.29 thay QA0103 bằng OmniVoice base self-ref0103 cut10 s128 seed103 duration-real + thêm QA0103 vào demo; v6.30 thay QA0120 bằng OmniVoice base self-ref0120 cut10 s128 seed113 duration-scale 1,02 + thêm QA0120 vào demo; long, QA0103 & phần còn lại giữ v6.24–v6.29; v6.31 thay QA0020 bằng OmniVoice base self-ref0020 s128 seed105 duration-scale 1,08 + thêm QA0020 vào demo (câu QA thứ 8, tổng 85 WAV); v6.32 thay QA0057 bằng OmniVoice base self-ref0057 s128 seed102 duration-real + thêm QA0057 vào demo (câu QA thứ 9, tổng 90 WAV); v6.33 thay QA0114 bằng OmniVoice base self-ref0114 s128 seed119 duration-real + thêm QA0114 vào demo (câu QA thứ 10, tổng 95 WAV); v6.34 thay long0005 bằng OmniVoice base self-ref0005 s128 seed113 duration-real + thêm long0005 vào demo (Đoạn 6, tổng 100 WAV); QA0114 v6.33, QA0057 v6.32, QA0120 v6.30, QA0103 v6.29, QA0020 v6.31 giữ nguyên; v6.35 thay long0020 bằng OmniVoice base self-ref0020 s128 seed110 duration-real + thêm long0020 vào demo (Đoạn 7, tổng 105 WAV); long0005 v6.34, QA0114 v6.33, QA0057 v6.32, QA0020 v6.31, QA0120 v6.30, QA0103 v6.29, long0026 v6.28, long0031 v6.27, QA0148 v6.26 giữ nguyên) · E v6.7 OmniVoice (thử nghiệm).
#   E: giảng dài/QA/câu ngắn dùng OmniVoice 775M fine-tune tiếng Việt (ref long0027 / QA0020, 64 bước, guidance 1,5,
#   duration theo bản thật nếu có); demo dùng seed tốt nhất trong 100–400 cho 6 clip long/QA. Dataset Dolly-Audio
#   CC-BY-NC-SA-4.0: chỉ thử nghiệm/phi thương mại.
#   v6.35 long = v6.34 nhưng long0020 thay bằng OmniVoice base self-ref0020 s128 seed110 duration-real (ref = chính bản thật 10,46 s, 35/35 từ).
#   D v6.34 giảng dài = v6.33 (v6.33 = v6.32 = v6.31 = v6.30 = v6.29; v6.28 thay long0026 bằng OmniVoice base self-ref0026 cut10 s128 seed115, duration-scale 1,10; long khác giữ v6.24–v6.27): 17 clip OmniVoice (v6.8/v6.9 s64: 0004, 0006, 0017, 0029, 0033; v6.10 s128: 0020, 0023, 0028; v6.12: 0005 audio-head refmix; v6.13: 0019, 0034 base ref0025cut s300; v6.14: 0026 base ref0025cut s200 → v6.28 self-ref0026, 0027 audio-head ref0025cut s200; v6.17: 0031 headmix s400 → v6.27 self-ref0031; v6.20: 0008 ref0025cut s200; v6.23: 0014 base self-ref0014 s128 seed117; v6.24: 0024 base self-ref0024 s128 seed109; v6.34: 0005 base self-ref0005 s128 seed113 thay head100_refmix(0005+0027) s300) + 3 clip D v6.6 ZeroTTS (0015, 0025, 0032).
#   + 17 clip QA (v6.34 giữ nguyên v6.33; v6.33 thay QA0114 so v6.32: QA0114 OmniVoice base self-ref0114 s128 seed119 + thêm vào demo; QA0057 v6.32 self-ref0057 s128 seed102; QA0020 v6.31 self-ref0020 s128 seed105 ×1,08; QA0120 v6.30 self-ref0120 cut10 s128 seed113 ×1,02; QA0103 self-ref0103 cut10 s128 seed103 (v6.29); QA0148 self-ref0148 s128 seed114 + high-shelf 5 kHz ×0,70; 11 clip còn lại giữ v6.22 qua v6.23–v6.32: QA0066 high-shelf 5 kHz, QA0131/QA0021 từ v6.21): 11 clip cũ (v6.8–v6.11: 0066 refmix20_114 s64 v6.8 + high-shelf 5 kHz v6.22, 0114 → v6.33 self-ref0114, 0120 → v6.30 self-ref0120, 0141, 0152, 0158, 0031, 0078; 0053, 0072 v6.15 ref0020 s128 seed300; 0103 v6.17 ref0072 s64 → v6.29 self-ref0103) + 0057 (v6.19 ref0020 s128 seed200 → v6.32 self-ref0057) + 0105 (v6.19 ref0020 s128 seed500 + lọc lowpass bậc 2 fc=3 kHz trộn 0,30/0,70) + 0131 (v6.21 ref0114 s128 seed200, sinh mới) + 0021 (v6.21 ref0020 s128 seed100); 3 clip QA giữ D v6.6 ZeroTTS (0016, 0068, 0159).
#   Demo 7 long (thêm Đoạn 6 · long0005 v6.34, Đoạn 7 · long0020 v6.35) + 10 QA + 5 câu ngắn (tổng 105 WAV); v6.35: long0020 self-ref0020 s128 seed110 (Đoạn 7, mới); v6.34: long0005 self-ref0005 s128 seed113 (Đoạn 6, mới); v6.33: QA0114 self-ref0114 s128 seed119 (câu QA thứ 10); QA0057 self-ref0057 s128 seed102 (câu QA thứ 9, v6.32); QA0020 self-ref0020 s128 seed105 ×1,08 (câu QA thứ 8, v6.31); QA0120 self-ref0120 cut10 s128 seed113 ×1,02 (v6.30, câu 7); QA0103 self-ref0103 cut10 s128 seed103 (v6.29, câu 6); long 0026 self-ref0026 cut10 s128 seed115 ×1,10 (Đoạn 5, v6.28), 0031 self-ref0031 s128 seed112 (v6.27), 0008/0024/0014 giữ v6.20/v6.24/v6.23; QA 0066/0105/0131/0021 (giữ v6.22) + 0148 self-ref0148 s128 seed114 + high-shelf 5 kHz ×0,70 (v6.26); câu ngắn D = OmniVoice E v6.7 s64 (giữ nguyên v6.22).
#   Long demo 0031/0008/0024/0014/0026/0005: 0005 sửa v6.34 (OmniVoice base self-ref0005, chính bản thật clip 0005 đầy đủ 8,314 s làm reference, s128 seed113, duration-real; thêm vào demo làm Đoạn 6); 0026 sửa v6.28 (OmniVoice base self-ref0026, ref_long_0026_cut10 = 7,6 s đầu chính bản thật clip 0026, s128 seed115, duration-real ×1,10; thêm vào demo làm Đoạn 5); 0031 sửa v6.27 (OmniVoice base self-ref0031, chính bản thật clip 0031 đầy đủ 9,69 s làm reference, s128 seed112); 0008 sửa v6.20 (ref0025cut s128 seed200); 0024 sửa v6.24 (base self-ref0024, chính bản thật clip 0024 làm reference, s128 seed109; bản trước là head100_refmix s300 v6.18–v6.23); 0014 sửa v6.23 (base self-ref0014, chính bản thật clip 0014 làm reference, s128 seed117);
#   QA demo 0066 v6.22 (refmix20_114 s64 + high-shelf 5 kHz; giữ nguyên ở v6.23–v6.31), 0105 v6.19 (ref0020 s128 seed500 + lọc tối phổ nhẹ), 0131 v6.21 (ref0114 s128 seed200), 0021 v6.21 (ref0020 s128 seed100), 0148 v6.25 (OmniVoice base self-ref0148, chính bản thật clip 0148 cắt 9,72 s làm reference, s128 seed114) + v6.26 lọc high-shelf bậc 2 fc=5 kHz trừ 0,70×HPF (đạt cả 7 luật, CER 0,1020); 0103 sửa v6.29 (OmniVoice base self-ref0103, chính bản thật clip 0103 cắt 6,0 s đầu làm reference, s128 seed103, duration-real; thêm vào demo làm câu QA thứ 6); 0120 sửa v6.30 (OmniVoice base self-ref0120, chính bản thật clip 0120 cắt 6,4 s đầu làm reference, s128 seed113, duration-real ×1,02; thêm vào demo làm câu QA thứ 7); 0020 sửa v6.31 (OmniVoice base self-ref0020, chính bản thật clip 0020 đầy đủ 9,37 s làm reference, s128 seed105, duration-real ×1,08; thêm vào demo làm câu QA thứ 8; bản cũ v6.12–v6.30 refmix20_114 s64).
#   short: 5 câu D v6.36 = v6.35 = v6.34 = v6.33 = v6.32 = v6.31 = v6.30 = v6.29 = v6.28 = v6.27 = v6.26 = v6.25 = v6.24 = v6.23 = v6.22 = v6.21 = OmniVoice E v6.7 s64 (short5_g15_s64_refqa_0020; C = F5 v5.1; E giữ để so; v6.23 có thử s128 seed 100/200/300 nhưng UTMOSv2 chấm lại không vượt → chưa đổi).
#   v6.36 (02/01/2027): D v6.36 = D v6.35 nhưng long0006 thay bằng OmniVoice base self-ref0006 s128 seed134 duration-real (ref chính bản thật clip 0006 đầy đủ 9,060 s, 28/28 từ); long0006 KHÔNG thuộc 7 đoạn demo — 105 WAV giữ nguyên; long0020 v6.35, long0005 v6.34, QA0114 v6.33, QA0057 v6.32, QA0020 v6.31, QA0120 v6.30, QA0103 v6.29, long0026 v6.28, long0031 v6.27, QA0148 v6.26 giữ nguyên.
#   v6.40 (02/01/2027): D v6.40 thay long0026 (Đoạn 5 demo) bằng OmniVoice base ref_long_0031 s128 seed187 duration-scale 1,04; demo đổi 1 WAV (audio/long/5_v64.wav), 104 WAV còn lại giữ nguyên; long0015 v6.39 (không thuộc demo), long0032 v6.38, QA0078 v6.37, long0006 v6.36 giữ nguyên.
#   v6.41 (02/01/2027): D v6.41 thay long0008 (Đoạn 2 demo) bằng OmniVoice base ref_long_0005 s128 seed194 raw; demo đổi 1 WAV (audio/long/2_v64.wav), 104 WAV còn lại giữ nguyên; long0026 v6.40, long0015 v6.39, long0032 v6.38, QA0078 v6.37, long0006 v6.36 giữ nguyên.
#   v6.42 (02/01/2027): D v6.42 thay long0005 (Đoạn 6 demo) bằng OmniVoice base ref_long_0005 self-ref s128 g1.5 seed165 duration-scale 1,11; demo đổi 1 WAV (audio/long/6_v64.wav), 104 WAV còn lại giữ nguyên; long0008 v6.41, long0026 v6.40, long0015 v6.39, long0032 v6.38, QA0078 v6.37, long0006 v6.36 giữ nguyên.
#   v6.43 (02/01/2027): D v6.43 thay QA0131 (câu QA thứ 6 demo) bằng OmniVoice base ref_qa_0120 s128 g1.5 seed147 duration-real; demo đổi 1 WAV (audio/qa3/v633.wav), 104 WAV còn lại giữ nguyên; long0005 v6.42, long0008 v6.41, long0026 v6.40, long0015 v6.39, long0032 v6.38, QA0078 v6.37, long0006 v6.36 giữ nguyên.
#   v6.44 (02/01/2027): D v6.44 thay long0025 (D v6.6 ZeroTTS cuối cùng của long20; KHÔNG thuộc 7 đoạn giảng dài demo) bằng OmniVoice base ref_long_0031 s128 g1.5 seed145 duration-real (raw, không hậu kỳ); long0025 không thuộc demo nên 105 WAV demo giữ nguyên từng byte; D còn 3 clip D v6.6 ZeroTTS (QA0016/0068/0159).
#   v6.45 (03/01/2027): D v6.45 thay QA0068 (D v6.6 ZeroTTS, QA20; KHÔNG thuộc 10 câu QA demo) bằng OmniVoice base ref_qa_0114 s128 g1.5 seed139 duration-real + lọc high-shelf 5 kHz ×0,80→0,20 + peaking 200 Hz −3 dB Q1,0 (cut200g30); QA0068 không thuộc demo nên 105 WAV demo giữ nguyên từng byte; D còn 2 clip D v6.6 ZeroTTS (QA0016/0159).
#   v6.47 (03/01/2027): D v6.47 thay QA0159 (D v6.6 ZeroTTS cuối cùng, QA20; KHÔNG thuộc 10 câu QA demo) bằng OmniVoice base ref_qa_0114 s128 g1.5 seed142 duration-real + text thêm 3 dấu chấm (p7) + lowpass 5 kHz α=0,90 + trim top_db=30 (lp5000a90_trim30); QA0159 không thuộc demo nên 105 WAV demo giữ nguyên từng byte; D v6.47 = 45/45 clip OmniVoice (0 clip D v6.6 ZeroTTS).
#   v6.46 (03/01/2027): D v6.46 thay QA0016 (D v6.6 ZeroTTS, QA20; KHÔNG thuộc 10 câu QA demo) bằng OmniVoice base self-ref ref_qa_0016 s128 g1.5 seed104 duration-real + peaking 140 Hz −4,0 dB Q1,0 (cut140g40); QA0016 không thuộc demo nên 105 WAV demo giữ nguyên từng byte; D còn 1 clip D v6.6 ZeroTTS (QA0159).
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
Z_LONG="$Z/v647_long20_selected"   # D long v6.44 = v6.43 nhưng thay long0025 (không thuộc demo) bằng OmniVoice base ref_long_0031 s128 g1.5 seed145 duration-real; 19 clip long còn lại giữ nguyên
Z_QA="$Z/v647_qa20_selected"       # D QA v6.47 = v6.46 nhưng thay QA0159 (D v6.6 ZeroTTS cuối cùng, không thuộc 10 câu QA demo) bằng OmniVoice base ref_qa_0114 s128 g1.5 seed142 duration-real + text thêm 3 dấu chấm (p7) + lowpass 5 kHz α=0,90 + trim top_db=30; 19 clip QA còn lại giữ nguyên
Z_SHORT="$Z/v647_short5_selected"  # D short v6.44 = v6.43 = ... = OmniVoice E v6.7 (short5_g15_s64_refqa_0020)

rm -rf "$SITE/audio"
mkdir -p "$SITE/audio/long" "$SITE/audio/qa" "$SITE/audio/qa2" "$SITE/audio/qa3" "$SITE/audio/qa4" "$SITE/audio/qa5" "$SITE/audio/qa6" "$SITE/audio/qa7" "$SITE/audio/qa8" "$SITE/audio/qa9" "$SITE/audio/qa10" "$SITE/audio/short"
cp deploy/vienminh_demo/index.html "$SITE/index.html"
chmod 644 "$SITE/index.html"
printf 'User-agent: *\nDisallow: /\n' > "$SITE/robots.txt"

for pair in "0031 1" "0008 2" "0024 3" "0014 4" "0026 5" "0005 6" "0020 7"; do
  i=${pair% *}
  n=${pair#* }
  omni_src="$O_LONG"
  if [ "$i" = "0023" ] || [ "$i" = "0005" ] || [ "$i" = "0008" ] || [ "$i" = "0027" ] || [ "$i" = "0026" ] || [ "$i" = "0019" ] || [ "$i" = "0034" ] || [ "$i" = "0031" ] || [ "$i" = "0024" ] || [ "$i" = "0014" ] || [ "$i" = "0020" ]; then omni_src="$O_LONG_FULL"; fi
  cp "$Z_REAL/jsJx1mHbDS0_$i.wav" "$SITE/audio/long/${n}_real.wav"
  cp "$V4_LONG/jsJx1mHbDS0_$i.wav" "$SITE/audio/long/${n}_old.wav"
  cp "$F5_LONG/jsJx1mHbDS0_$i.wav" "$SITE/audio/long/${n}_f5.wav"
  cp "$Z_LONG/jsJx1mHbDS0_$i.wav"  "$SITE/audio/long/${n}_v64.wav"
  cp "$omni_src/jsJx1mHbDS0_$i.wav"  "$SITE/audio/long/${n}_omni.wav"
done

# QA demo v6.36 (vẫn giữ v6.33, file v633.wav): 0066 (high-shelf 5 kHz v6.22), 0105 (v6.19), 0131/0021 (v6.21) giữ nguyên; 0148 = self-ref0148 s128 seed114 + high-shelf 5 kHz ×0,70 (v6.26); 0103 = self-ref0103 cut10 s128 seed103 (v6.29); 0120 = self-ref0120 cut10 s128 seed113 ×1,02 (v6.30); 0020 = self-ref0020 s128 seed105 ×1,08 (v6.31); 0057 = self-ref0057 s128 seed102 (v6.32); 0114 = self-ref0114 s128 seed119 (v6.33, mới).
for spec in "0066 1 qa" "0105 2 qa2" "0131 3 qa3" "0021 4 qa4" "0148 5 qa5" "0103 6 qa6" "0120 7 qa7" "0020 8 qa8" "0057 9 qa9" "0114 10 qa10"; do
  set -- $spec
  qid="7kWUC2GnBeM_$1"
  qdir="$3"
  cp "$Z_REAL/$qid.wav" "$SITE/audio/$qdir/real.wav"
  cp "$V4_QA/$qid.wav"  "$SITE/audio/$qdir/old.wav"
  cp "$F5_QA/$qid.wav"  "$SITE/audio/$qdir/f5.wav"
  cp "$Z_QA/$qid.wav"   "$SITE/audio/$qdir/v633.wav"
  cp "$O_QA_FULL/$qid.wav" "$SITE/audio/$qdir/omni.wav"
done

for i in 0 1 2 3 4; do
  cp "$V4_SHORT/text_$i.wav" "$SITE/audio/short/$((i + 1))_old.wav"
  cp "$F5_SHORT/text_$i.wav" "$SITE/audio/short/$((i + 1))_f5.wav"
  cp "$Z_SHORT/text_$i.wav"  "$SITE/audio/short/$((i + 1))_v61.wav"
  cp "$O_SHORT/text_$i.wav"  "$SITE/audio/short/$((i + 1))_omni.wav"
done

count=$(find "$SITE/audio" -type f -name '*.wav' | wc -l | tr -d ' ')
if [ "$count" -ne 105 ]; then
  echo "Thiếu audio: có $count / 105 file WAV" >&2
  exit 1
fi

# Cân mức RMS (frame có tiếng) cho các bản cùng độ to, tránh bản synth to/nhỏ hơn.
.venv/bin/python tools/vienminh_level_match.py --dir "$SITE/audio" --target-rms 0.05 --peak-ceiling 0.95
chmod -R a+rX "$SITE"
echo "site: $SITE ($(du -sh "$SITE" | cut -f1))"
