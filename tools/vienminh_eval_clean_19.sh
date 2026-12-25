#!/bin/bash
# Chấm một checkpoint Viên Minh 19-talk đã làm sạch (nhãn v2–v18 + audio nr95).
# Chạy từ repo root: RUN=... CK=... tools/vienminh_eval_clean_19.sh
# (thước thanh dùng chung artifacts/tone_path_vienminh/tone_ruler.pt — cùng giọng,
#  cùng thước để so baseline 19k và bản sạch; không train lại thước).
set -euo pipefail
cd "$(dirname "$0")/.."
PY=.venv/bin/python
RUN=${RUN:-runs/acoustic_vienminh_clean_nr95}
CFG=${CFG:-$RUN/resolved_config.json}
CK=${CK:-$RUN/best.pt}
MAN=${MAN:-data/vienminh/new_prepare_input_19_clean/manifests}
F0_STATS=${F0_STATS:-data/vienminh/new_prepare_input_19_clean/f0_stats_v2.json}
CACHE=${CACHE:-cache/vienminh_19_nr95_full}
TAG=${TAG:-$(basename "$RUN")}
OUT=${OUT:-artifacts/eval_vienminh_clean_19/$TAG}
RULER=${RULER:-artifacts/tone_path_vienminh/tone_ruler.pt}
mkdir -p "$OUT"
say() { echo "[eval] $(date '+%F %H:%M:%S') $*"; }

say "1/5 mel + F0 theo thanh (val, tf_syl, 300 clip)"
$PY tools/eval_acoustic.py --config "$CFG" --checkpoint "$CK" --mode tf_syl \
  --manifest "$MAN/val_dur_seg_slot4_nr95.jsonl" --cache-dir "$CACHE" \
  --f0-stats "$F0_STATS" --clips 300 --device mps --out "$OUT/tf_syl_val.json"

say "2/5 CER free-run (holdout nr95, 60 clip)"
$PY tools/eval_acoustic.py --config "$CFG" --checkpoint "$CK" --mode free \
  --manifest "$MAN/holdout_dur_seg_slot4_nr95.jsonl" --cache-dir "$CACHE" \
  --f0-stats "$F0_STATS" --clips 60 --device mps --out "$OUT/free_holdout.json"

say "3/5 tone_ruler trên audio thật (val nr95)"
$PY tools/tone_ruler.py --score-real --model "$RULER" \
  --manifest "$MAN/val_dur_seg_slot4_nr95.jsonl" --cache-dir "$CACHE" \
  --config "$CFG" --f0-stats "$F0_STATS" --out "$OUT/tone_real_val.json"

say "4/5 thanh A/B/C (val nr95, 60 clip)"
$PY tools/eval_tone_paths.py --config "$CFG" --checkpoint "$CK" \
  --manifest "$MAN/val_dur_seg_slot4_nr95.jsonl" --cache-dir "$CACHE" \
  --f0-stats "$F0_STATS" --ruler "$RULER" --clips 60 --out "$OUT/tone_paths.json"

say "5/5 rè thanh ngã/nặng (val nr95, 25 clip)"
$PY tools/eval_creak.py --config "$CFG" --checkpoint "$CK" \
  --manifest "$MAN/val_dur_seg_slot4_nr95.jsonl" --cache-dir "$CACHE" \
  --f0-stats "$F0_STATS" --clips 25 --device cpu --out "$OUT/creak.json"
say "DONE $OUT"
