#!/bin/bash
# Chấm một checkpoint Viên Minh (mel/F0, CER, thanh A/B/C, rè) — local, CPU/MPS.
# Chạy từ repo root sau khi train: RUN=... CK=... tools/vienminh_eval.sh
set -euo pipefail
cd "$(dirname "$0")/.."
PY=.venv/bin/python
RUN=${RUN:-runs/acoustic_vienminh}
CFG=${CFG:-$RUN/resolved_config.json}
CK=${CK:-$RUN/best.pt}
M=data/vienminh
MAN=${MAN:-$M/manifests}
F0_STATS=${F0_STATS:-$M/f0_stats_v2.json}
CACHE=${CACHE:-cache/vienminh_v2}
OUT=${OUT:-artifacts/eval_vienminh}
RULER_DIR=${RULER_DIR:-artifacts/tone_path_vienminh}
RULER=${RULER:-$RULER_DIR/tone_ruler.pt}
mkdir -p "$OUT" "$RULER_DIR"
say() { echo "[eval] $(date '+%F %H:%M:%S') $*"; }

say "1/6 mel + F0 theo thanh (val, tf_syl)"
$PY tools/eval_acoustic.py --config "$CFG" --checkpoint "$CK" --mode tf_syl \
  --manifest "$MAN/val_dur_seg_slot4.jsonl" --cache-dir "$CACHE" \
  --f0-stats "$F0_STATS" --clips 300 --device mps \
  --out "$OUT/tf_syl_val.json"

say "2/6 CER free-run (holdout)"
$PY tools/eval_acoustic.py --config "$CFG" --checkpoint "$CK" --mode free \
  --manifest "$MAN/holdout_dur_seg_slot4.jsonl" --cache-dir "$CACHE" \
  --f0-stats "$F0_STATS" --clips 60 --device mps \
  --out "$OUT/free_holdout.json"

# Thước thanh phải train lại cho giọng mới (thước Ngọc Huyền không dùng chéo).
if [ ! -f "$RULER" ]; then
  say "3/6 train tone_ruler (giọng Viên Minh)"
  $PY tools/tone_ruler.py --train \
    --train-manifest "$MAN/train_dur_seg_slot4.jsonl" \
    --val-manifest "$MAN/val_dur_seg_slot4.jsonl" \
    --cache-dir "$CACHE" --config "$CFG" --f0-stats "$F0_STATS" \
    --out-dir "$RULER_DIR"
fi

say "4/6 tone_ruler trên audio thật (val)"
$PY tools/tone_ruler.py --score-real --model "$RULER" \
  --manifest "$MAN/val_dur_seg_slot4.jsonl" \
  --cache-dir "$CACHE" --config "$CFG" --f0-stats "$F0_STATS" \
  --out "$OUT/tone_real_val.json"

say "5/6 thanh A/B/C (val)"
$PY tools/eval_tone_paths.py --config "$CFG" --checkpoint "$CK" \
  --manifest "$MAN/val_dur_seg_slot4.jsonl" \
  --cache-dir "$CACHE" --f0-stats "$F0_STATS" --ruler "$RULER" \
  --clips 60 --out "$OUT/tone_paths.json"

say "6/6 rè thanh ngã/nặng (val)"
$PY tools/eval_creak.py --config "$CFG" --checkpoint "$CK" \
  --manifest "$MAN/val_dur_seg_slot4.jsonl" \
  --cache-dir "$CACHE" --f0-stats "$F0_STATS" --clips 25 \
  --out "$OUT/creak.json"
say "DONE"
