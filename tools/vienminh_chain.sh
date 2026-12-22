#!/bin/bash
# Viên Minh — chain MFA → durations/segment → stats → cache → train small.
# Chạy từ repo root, sau khi đã:
#   1) youtube-fetch + vienminh_prepare.py (splits, mfa_corpus_vm, mfa_words.txt)
#   2) diarize_filter.py theo video rồi vienminh_prepare.py --drop-list (splits cuối)
# Không đụng data/codelung, cache cũ, production/ONNX.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=.venv/bin/python
M=data/vienminh
MAN=$M/manifests
CFG=configs/small_vienminh.yaml
LOG=artifacts/vienminh/chain.log
RUN=runs/acoustic_vienminh
CACHE=cache/vienminh_v2
MFA_NAME=mfa_corpus_vm
MFA_DIR=$M/mfa_corpus_vm
ALIGN_DIR=$M/mfa_aligned_vm
MFA_ENV=${MFA_ENV:-/Users/mps/mfa_env}
BASE_DICT=${BASE_DICT:-/Users/mps/Documents/MFA/pretrained_models/dictionary/vietnamese_mfa.dict}
G2P_MODEL=${G2P_MODEL:-/Users/mps/Documents/MFA/pretrained_models/g2p/vietnamese_mfa_g2p}
ACOUSTIC=${ACOUSTIC:-/Users/mps/Documents/MFA/pretrained_models/acoustic/vietnamese_mfa.zip}
MFA_DB=${MFA_DB:-$HOME/Documents/MFA/$MFA_NAME/$MFA_NAME.db}
SCORE_DROP=${SCORE_DROP:-0.05}
mkdir -p "$MAN" artifacts/vienminh runs
say() { echo "[vm] $(date '+%F %H:%M:%S') $*" | tee -a "$LOG"; }

# S0 — dictionary OOV (G2P) + MFA align. Chỉ chạy khi chưa có mốc.
if [ ! -f "$M/.mfa_done" ] || [ "$M/mfa_words.txt" -nt "$M/.mfa_done" ]; then
  say "S0 MFA dictionary OOV + align"
  $PY - <<'PY' >> "$LOG" 2>&1
from pathlib import Path
base = Path('/Users/mps/Documents/MFA/pretrained_models/dictionary/vietnamese_mfa.dict')
words = set(Path('data/vienminh/mfa_words.txt').read_text(encoding='utf-8').split())
known = {line.split('\t')[0] for line in base.read_text(encoding='utf-8').splitlines() if line.strip()}
Path('data/vienminh/mfa_oov.txt').write_text(
    '\n'.join(sorted(words - known)) + ('\n' if words - known else ''), encoding='utf-8')
print(f'MFA words={len(words)} known={len(known)} oov={len(words - known)}')
PY
  if [ -s "$M/mfa_oov.txt" ]; then
    PATH="$MFA_ENV/bin:$PATH" "$MFA_ENV/bin/mfa" g2p "$M/mfa_oov.txt" "$G2P_MODEL" "$M/mfa_oov.dict" >> "$LOG" 2>&1
  else
    : > "$M/mfa_oov.dict"
  fi
  cat "$BASE_DICT" "$M/mfa_oov.dict" > "$M/mfa_dict.dict"
  PATH="$MFA_ENV/bin:$PATH" "$MFA_ENV/bin/mfa" align "$MFA_DIR" "$M/mfa_dict.dict" \
    "$ACOUSTIC" "$ALIGN_DIR" --single_speaker --num_jobs 6 --beam 100 --retry_beam 400 --clean >> "$LOG" 2>&1
  touch "$M/.mfa_done"
  say "S0 xong"
fi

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

# S1b — audit bất biến + thống kê.
$PY - <<'PY' | tee -a "$LOG"
import json
from pathlib import Path
root = Path('data/vienminh/manifests')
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

# S2 — mel stats (trước cache; khoá cache gồm hash file stats).
if [ ! -f "$M/mel_stats.json" ]; then
  say "S2 mel stats"
  $PY tools/compute_mel_stats.py --manifest "$MAN/train_dur.jsonl" --config "$CFG" \
    --out "$M/mel_stats.json" --sample 800 --workers 8 --min-log-energy -6 >> "$LOG" 2>&1
fi

# S3 — cache feature (mỗi clip một lần; segment dùng lại).
for split in train val holdout; do
  if [ ! -f "$M/.cache_$split" ]; then
    say "S3 cache $split"
    .venv/bin/vifasttts cache-features --manifest "$M/splits/$split.jsonl" --config "$CFG" \
      --cache-dir "$CACHE" --workers 8 >> "$LOG" 2>&1
    touch "$M/.cache_$split"
  fi
done

# S3b — f0 stats v2 (schema shape_mean/shape_std, KHÔNG dùng compute_f0_stats).
if [ ! -f "$M/f0_stats_v2.json" ]; then
  say "S3b f0 stats (r5b)"
  $PY tools/r5b_segment_stats.py --manifest "$MAN/train_dur_seg_slot4.jsonl" \
    --config "$CFG" --cache-dir "$CACHE" --sample 2500 --workers 8 \
    --report artifacts/vienminh/r5b_stats.json --f0-out "$M/f0_stats_v2.json" >> "$LOG" 2>&1
fi

# Dừng sau S3b để chạy probe 100 bước thủ công nếu cần.
if [ "${STOP_BEFORE_TRAIN:-0}" = "1" ]; then
  say "STOP_BEFORE_TRAIN=1 — đã dừng trước S4"
  exit 0
fi

# Probe bắt buộc trước train dài (60–100 bước): kiểm loss/tốc độ/RAM MPS.
if [ ! -f "$M/.probe_done" ]; then
  say "S4a probe 100 bước"
  .venv/bin/vifasttts train-v2 --config "$CFG" \
    --train-manifest "$MAN/train_dur_seg_slot4.jsonl" \
    --val-manifest "$MAN/val_dur_seg_slot4.jsonl" \
    --output runs/acoustic_vienminh_probe --max-steps 100 >> "$LOG" 2>&1
  touch "$M/.probe_done"
fi

# S4 — train từ đầu 60k.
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
