#!/bin/bash
# Viên Minh 19 talk (đã lọc diarization) — chain MFA→durations/segment→stats→cache→train small.
# Chạy từ repo root, sau khi đã prepare 16 talk + MFA align:
#   data/vienminh/new_prepare_input_19_clean/{splits,mfa_corpus_vm,mfa_aligned}
# Không đụng data/codelung, cache cũ, production/ONNX.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=.venv/bin/python
M=data/vienminh/new_prepare_input_19_clean
MAN=$M/manifests
CFG=configs/small_vienminh_19_clean.yaml
LOG=artifacts/vienminh/chain_19.log
RUN=runs/acoustic_vienminh_19
CACHE=cache/vienminh_19_v2
ALIGN_DIR=$M/mfa_aligned
MFA_DB=${MFA_DB:-$HOME/Documents/MFA/mfa_corpus_vm/mfa_corpus_vm.db}
SCORE_DROP=${SCORE_DROP:-0.05}
mkdir -p "$MAN" artifacts/vienminh runs
say() { echo "[vm-19] $(date '+%F %H:%M:%S') $*" | tee -a "$LOG"; }

# S1 — TextGrid → durations → segment 3–10 s → seg_durations.
for split in train val holdout; do
  if [ ! -f "$MAN/${split}_dur.jsonl" ]; then
    say "S1 $split: mfa_to_durations"
    MFA_ARGS=(--textgrid-dir "$ALIGN_DIR" --manifest "$M/splits/$split.jsonl" --out-dir "$MAN"
              --report "$MAN/${split}_mfa_report.json")
    if [ -f "$MFA_DB" ]; then
      MFA_ARGS+=(--mfa-db "$MFA_DB" --score-drop-fraction "$SCORE_DROP")
    fi
    $PY tools/mfa_to_durations.py "${MFA_ARGS[@]}" >> "$LOG" 2>&1
  fi
  if [ ! -f "$MAN/${split}_dur_seg.jsonl" ]; then
    say "S1 $split: cut 3–10 s"
    $PY tools/cut_segments.py --manifest "$MAN/${split}_dur.jsonl" --out-dir "$MAN" \
      --min-seconds 3 --max-seconds 10 --max-gap-frames 60 --tail-cap-frames 67 >> "$LOG" 2>&1
  fi
  if [ ! -f "$MAN/${split}_dur_seg_slot4.jsonl" ]; then
    say "S1 $split: seg_durations"
    $PY tools/add_seg_durations.py --manifest "$MAN/${split}_dur_seg.jsonl" \
      --textgrid-dir "$ALIGN_DIR" --parent-dir "$MAN" --out-dir "$MAN" \
      --report "$MAN/${split}_seg_report.json" >> "$LOG" 2>&1
  fi
done

# S1b — audit bất biến.
$PY - <<'PY' | tee -a "$LOG"
import json
from pathlib import Path
root = Path('data/vienminh/new_prepare_input_19_clean/manifests')
for split in ('train', 'val', 'holdout'):
    rows = [json.loads(l) for l in (root / f'{split}_dur_seg_slot4.jsonl').read_text().splitlines() if l.strip()]
    seconds = 0
    for r in rows:
        T = r['frame_range'][1] - r['frame_range'][0]
        assert T == sum(r['durations']) + sum(r['gaps']), r['id']
        assert len(r['seg_durations']) == len(r['durations']), r['id']
        assert all(sum(x) == d for x, d in zip(r['seg_durations'], r['durations'])), r['id']
        assert max(r['gaps'], default=0) <= 60, r['id']
        seconds += T * 256 / 24000
    print(f'[audit] {split}: {len(rows)} segment · {seconds / 3600:.3f} h · bất biến OK')
PY

# S2 — mel stats (đã có thì bỏ qua).
if [ ! -f "$M/mel_stats.json" ]; then
  say "S2 mel stats"
  $PY tools/compute_mel_stats.py --manifest "$MAN/train_dur.jsonl" --config "$CFG" \
    --out "$M/mel_stats.json" --sample 800 --workers 8 --min-log-energy -6 >> "$LOG" 2>&1
fi

# S3 — cache feature theo clip (segment dùng lại).
for split in train val holdout; do
  if [ ! -f "$M/.cache_$split" ]; then
    say "S3 cache $split"
    .venv/bin/vifasttts cache-features --manifest "$M/splits/$split.jsonl" --config "$CFG" \
      --cache-dir "$CACHE" --workers 8 >> "$LOG" 2>&1
    touch "$M/.cache_$split"
  fi
done

# S3b — f0 stats v2 (r5b; KHÔNG dùng compute_f0_stats).
if [ ! -f "$M/f0_stats_v2.json" ]; then
  say "S3b f0 stats (r5b)"
  $PY tools/r5b_segment_stats.py --manifest "$MAN/train_dur_seg_slot4.jsonl" \
    --config "$CFG" --cache-dir "$CACHE" --sample 2500 --workers 8 \
    --report artifacts/vienminh/r5b_stats_all.json --f0-out "$M/f0_stats_v2.json" >> "$LOG" 2>&1
fi

if [ "${STOP_BEFORE_TRAIN:-0}" = "1" ]; then
  say "STOP_BEFORE_TRAIN=1 — dừng trước S4"
  exit 0
fi

# S4a — probe 100 bước trước train dài.
if [ ! -f "$M/.probe_done" ]; then
  say "S4a probe 100 bước"
  .venv/bin/vifasttts train-v2 --config "$CFG" \
    --train-manifest "$MAN/train_dur_seg_slot4.jsonl" \
    --val-manifest "$MAN/val_dur_seg_slot4.jsonl" \
    --output runs/acoustic_vienminh_19_probe --max-steps 100 >> "$LOG" 2>&1
  touch "$M/.probe_done"
fi

# S4 — train 60k.
if [ ! -f "$M/.train_done" ]; then
  say "S4 train 60k"
  if [ -f "$RUN/last.pt" ]; then
    .venv/bin/vifasttts train-v2 --config "$CFG" \
      --train-manifest "$MAN/train_dur_seg_slot4.jsonl" \
      --val-manifest "$MAN/val_dur_seg_slot4.jsonl" \
      --output "$RUN" --resume "$RUN/last.pt" >> "$LOG" 2>&1
  else
    .venv/bin/vifasttts train-v2 --config "$CFG" \
      --train-manifest "$MAN/train_dur_seg_slot4.jsonl" \
      --val-manifest "$MAN/val_dur_seg_slot4.jsonl" \
      --output "$RUN" >> "$LOG" 2>&1
  fi
  touch "$M/.train_done"
  say "S4 xong"
fi
say "DONE"
