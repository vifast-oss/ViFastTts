# Viên Minh small — dữ liệu, huấn luyện, chấm

Trạng thái cập nhật: **28/12/2026** (đã dừng p75; bản mới: 19-talk sạch nhãn +
audio nr95 **train đủ 20k**, `best.pt` @16k — xem mục cuối; sau phản hồi thầy đã chẩn đoán
naturalness và chốt thiết kế `v3_cfm_style` ở `docs/VIENMINH_NATURAL_V3.md`; **M1 code xong,
pilot v3 2k trượt cổng (kém clean20), đang train dài 12k từ ck2000**; **model để nội bộ,
không công khai**). Đây là
nguồn trạng thái riêng cho giọng Hòa thượng Viên Minh; số đo ASR/đối chiếu nằm ở
`docs/ASR_CROSSCHECK.md`; chi tiết kiểm nhãn ở `docs/VIENMINH_LABELS.md`.

## 1. Nguồn và quyền sử dụng

- 17 video YouTube kênh Tổ đình Bửu Long (`@todinhbuulong`), khóa 2026; đã có sự đồng ý của
  thầy/chùa. Dùng nội bộ, không commit dữ liệu/audio vào git.
- Tổng sau tách clip: **5.253 clip / 25,40 h**; sau diarization còn **4.909 clip / 23,925 h**
  (anchor fail `gI84…` 69 clip, `kGWX…` 1 clip).
- Sau lọc prepare còn **3.805 clip / 18,612 h**; chia train/val/holdout:
  **3.535 / 17,319 h**, **164 / 0,787 h**, **106 / 0,506 h** (trước MFA).
- Lý do loại ở prepare: parse_bad 127, fallback 113, too_few 14, too_slow 92, annotation 79,
  diar_other 1.104, clipping 46, noisy 46, too_short 1.

## 2. MFA và ngưỡng phone

MFA chuỗi S0–S3b (TextGrid → durations → cắt 3–10 s → seg_durations):

- Bản ngưỡng gốc `HARD_PHONE_SECONDS = 0,5 s`:
  - train 10.360 segment / **8,060 h**; val 533 / 0,410 h; holdout 201 / 0,179 h;
  - loại train: 1.108 clip vì `phone > 0,5s`, 170 clip C4 (5% điểm thấp); val 40 + 12;
    holdout 50 + 8.
  - Còn 2.257 / 112 / 48 clip.
- **Phát hiện (23/12)**: quét TextGrid cho thấy **1.132 clip train** có phone >0,5 s; trong đó
  **667 clip chỉ vượt 0,5–0,75 s** (0,51–0,72 s), 465 clip >0,75 s, 230 >1,0 s, 87 >1,5 s,
  34 >2,0 s. Phần lớn bị loại sát ngưỡng → ngưỡng 0,5 s quá nghiêm.
- **Bản p75** (nới `--hard-phone-seconds 0,75`, vẫn giữ C4 5%):
  - train **2.897 clip / 13.430 segment / 10,436 h**;
  - val 140 clip / 677 segment / 0,518 h;
  - holdout 78 clip / 344 segment / 0,300 h;
  - loại: train 453 phone >0,75 s, 170 C4, 15 âm tiết >1 s; val 12 + 12; holdout 20 + 8.
  - So với bản gốc: **+2,376 h train** (10,436 vs 8,060), +0,108 h val, +0,121 h holdout.
- Ngưỡng phone đã thêm CLI `tools/mfa_to_durations.py --hard-phone-seconds` (commit `1cdb580`),
  không sửa mặc định 0,5 s.

## 3. Huấn luyện

- Recipe giữ nguyên small b8 (`v2_slot5`, 6,1M), config `configs/small_vienminh.yaml`.
  Cache `cache/vienminh_v2`.
- **Train gốc 0,5 s** (bắt đầu 16:34, dừng 23:35 ở ~19k):
  - best tạm **8000** val mel hữu thanh **0,5797**;
  - 10k 0,6037 · 11k 0,5967 · 12k 0,6037 · 13k 0,6271 · 14k 0,6011 · 15k 0,6026 ·
    16k 0,6175 · 17k 0,6332 · 18k 0,6119 · 19k 0,6443;
  - sau 18k xấu dần → dừng, giữ best 8000, không deploy.
- **Train p75** từ đầu (23:37), config `configs/small_vienminh_p75.yaml`,
  output `runs/acoustic_vienminh_p75`, log `artifacts/vienminh/chain_train_p75.log`:
  - probe 100 bước: 0,738 s/bước, 3,0 GB MPS, loss 16,59;
  - val 1000: **0,6493** (bản gốc 0,6897); val 2000: **0,6336** (bản gốc 0,6591).
    val 3000: 0,6200 (0,6495); val 4000: **0,6196** (0,6414).
    val 5000: 0,6012 (0,6459); val 6000: **0,5847** (0,6094); val 7000: 0,6042
    (0,6415); val 8000: 0,5883 (0,5797).
  - **Đã dừng ở ~8.350 bước (23/12)**: p75 không vượt bản gốc về mel @8000
    (0,5883 vs 0,5797) và CER chỉ ngang (xem §4). Best p75 theo mel là 6000.
- f0 stats p75: `data/vienminh/f0_stats_p75.json` (local, `r5b_segment_stats`, sample 2500).

## 4. Chấm bản gốc 0,5 s

`artifacts/eval_vienminh_8000/` (log `artifacts/eval_vienminh_8000.log`):

| mốc | tf_syl val | free holdout | CER | tone real val | thanh A/B/C |
|---|---|---|---|---|---|
| 4000 | 6,7 dB | 10,0 dB | 0,565 | 0,6531 | C 0,337 |
| 8000 (best) | **6,5 dB** | **9,4 dB** | **0,255** | 0,6531 | 0,6878 / 0,6776 / 0,3917 |

Tham chiếu N0: val/holdout ~4,0 dB, CER 0,1977, tone 0,762; N0 small 60k / 17,9 h, val mel
~0,2632. Bản Viên Minh còn kém N0 ở cả mel lẫn CER; cần chấm lại sau p75.

**CER p75 trên cùng holdout cũ** (60 clip, so trực tiếp bản gốc@8000):

| checkpoint | CER mean | CER median | val mel |
|---|---|---|---|
| gốc 0,5 s @8000 | 0,2550 | 0,1625 | 0,5797 |
| p75 @6000 | 0,4973* | 0,274 | 0,5847 |
| p75 @8000 | **0,2544** | 0,2021 | 0,5883 |

\* p75@6000 bị một clip text "À" ASR hallucinate "Hẹn gặp lại!" (CER 11); bỏ clip này
mean còn ~0,325. Kết luận: p75@8000 **không vượt** bản gốc (mean ngang, median kém hơn,
val mel kém hơn); nới ngưỡng không tạo lợi thế chất lượng.

## 5. ASR đối chiếu

- Full Cohere 2.0 trên 2.417 clip đã align: **WER 0,2923**, CER 0,2656, RTF 0,066.
- Riêng **698 clip p75-only** (phần thu hồi thêm): **WER 0,3139**, CER 0,2827, RTF 0,062;
  17 clip WER ≥0,6 và 3 clip ≥0,8. Clip xấu nhất là lỗi caption Pali (caption "trung ương
  tác" vs ASR "tư tác"), không phải hỏng audio hàng loạt → chấp nhận, không lọc theo WER.
- ASR **không phải ground truth**: sửa được một số Pali (tư tác, trạo cử phóng dật, thực tánh
  chân đế) nhưng sai/hallucinate (lặp "rõ biết", "quạt máy" → "cuộc máy", "sợ" → "sờ",
  "quy y" → "quý"). Chỉ dùng làm flag/đối chiếu; không tự thay caption.
- Chi tiết + bảng lỗi: `docs/ASR_CROSSCHECK.md` mục 9–10.

## 6. Lệnh nhanh

```bash
# p75 manifests (đã có local)
# MFA align đã xong; tạo lại manifests:
python tools/mfa_to_durations.py --textgrid-dir data/vienminh/mfa_aligned_vm \
  --manifest data/vienminh/splits/train.jsonl --manifest data/vienminh/splits/val.jsonl \
  --manifest data/vienminh/splits/holdout.jsonl --out-dir data/vienminh/manifests_p75 \
  --mfa-db "$HOME/Documents/MFA/mfa_corpus_vm/mfa_corpus_vm.db" --score-drop-fraction 0.05 \
  --hard-phone-seconds 0.75

# train p75
.venv/bin/vifasttts train-v2 --config configs/small_vienminh_p75.yaml \
  --train-manifest data/vienminh/manifests_p75/train_dur_seg_slot4.jsonl \
  --val-manifest data/vienminh/manifests_p75/val_dur_seg_slot4.jsonl \
  --output runs/acoustic_vienminh_p75

# chấm
RUN=runs/acoustic_vienminh_p75 CK=runs/acoustic_vienminh_p75/best.pt \
  CFG=runs/acoustic_vienminh_p75/resolved_config.json \
  MAN=data/vienminh/manifests_p75 F0_STATS=data/vienminh/f0_stats_p75.json \
  OUT=artifacts/eval_vienminh_p75 RULER_DIR=artifacts/tone_path_vienminh_p75 \
  tools/vienminh_eval.sh
```

## 7. Quyết định & việc còn lại

- Quyết định 23/12: **nới ngưỡng 0,5 → 0,75 s** để thu hồi 667 clip sát ngưỡng; giữ C4 5%;
  đây là đánh đổi dữ liệu/độ sạch, đã thấy cải thiện val sớm. Nếu p75 60k không vượt bản gốc
  đáng kể thì quay lại ngưỡng 0,5 s.
- **Kết quả 23/12**: đã dừng p75 ở ~8.350 bước; p75@8000 không vượt bản gốc 0,5 s về
  mel/CER/median, creak NANG cũng xấu hơn (HNR synth −2,63 vs −0,61 thật; bản gốc −1,54).
  → **quay lại bản gốc 0,5 s @8000** làm ứng viên small Viên Minh.
- **Người dùng chốt 23/12: model để nội bộ, không công khai.** Không deploy lên
  `tts.vifast.org`/HF Space; chỉ nghe thử nội bộ.
- Đã export ONNX bản gốc @8000: `artifacts/onnx/vienminh_small/acoustic.onnx` (30 MB, FP32),
  smoke-test `synthesize-onnx` 3,39 s (CPU). Chưa upload đi đâu.
- Demo nghe thử bản @8000 (alpha 1,5, 8 clip val) + đối chiếu @10000: thư mục
  `artifacts/listen_vienminh_best_a15/` (không commit; nguyên nhân rè cần tai người xác nhận).
- Còn: chờ người dùng nghe @8000 xem còn rè không; nếu còn, so alpha 1,0 và các mốc creak
  (bản gốc @8000 NANG Δ HNR −1,41) để quyết định có cần lọc/nhãn thêm.

## 8. Mở rộng nguồn 23/12/2026 (đang thu thập)

- Kênh chính thức `@todinhbuulong`: **408 video / 332,7 h**; **363 video nhắc Thầy /
  282,7 h**; ngoài 17 video cũ còn **347 video / 261,2 h**. Đây là nguồn chính, chất lượng
  cao nhất (audio 251/opus, phụ đề auto `vi`). Đang tải **audio-only opus** vào
  `data/vienminh/raw_official/` kèm `.info.json` + `.vi.srt` (local, không commit).
- Nguồn khác đã kiểm: `trungtamhotong.org` (chính thức nhưng mp3 **32 kbps / 16 kHz** —
  chỉ để backup/đối chiếu); `budsas.asia` 427 pháp thoại (domain đã chết; bản mp3 cũng
  16 kHz/32 kbps — không ưu tiên); `khemarama.net`, Apple Podcasts "Thầy Viên Minh",
  Facebook fanpage, các kênh re-upload (Phật Pháp Vấn Đáp, Pháp Thoại Viên Minh,
  Thiên Địa Nhân) — ứng viên chất lượng cao, lấy sau khi xong nguồn chính.
- Giới hạn đĩa: chỉ còn **18 GB** trống lúc bắt đầu → không tải WAV 24 kHz hàng loạt;
  tải opus, xử lý theo lô, xoá bản trung gian sau khi đã qua ASR/MFA.

## 9. Word-level: ASR + Pali (23/12/2026)

- `tools/asr_word_timestamps.py`: Cohere Transcribe 2.0,
  `generate(return_alignment_logits=True)` + `align_word_timestamps`; xuất
  `words[{text,start,end}]` (10 ms), `unaligned_words`, `alignment_error`; có
  `--reference-text` để force-align text đã biết. Chạy trong env ASR riêng
  (`/Users/mps/asr_env`), không phải env repo.
- Thử trên B8c (Khóa XGGD 7) 60 s giữa bài: **124 từ**, 0 từ không align. Bản verbatim
  giữ filler ("ờ", "nó") đúng chất giảng; đây là lớp thời gian, chưa phải bản chốt text.
- Thử **toàn bộ 81 phút B8c**: **13.073 từ**, 0 từ không align, không lỗi alignment
  (`artifacts/vienminh_words/B8c.full.words.jsonl`). Tuy vậy, file **1,8 h** (13YB) chạy
  nguyên bị treo >17 phút; đã thêm `--chunk-seconds` (nạp 16k mono, cắt mảng, cộng offset).
  Chunk 60 s cho đúng 155 từ như chạy nguyên đoạn 60 s; dùng chunk 600 s cho dữ liệu mới.
- **Pali là điểm yếu chí mạng của ASR/caption**: chant mở đầu
  "Namo tassa bhagavato arahato sammāsambuddhassa" (3 lần) bị ASR thành
  "Nam mô tả sắp hạ gà vât ông. Arahatosama. Sambuatasama"; caption YouTube cũng thành
  "Nam mô twa…" → không dùng caption/ASR thô cho chant.
- Caption `.vi.srt` của các video mới cũng là auto-generated (13YB: "Nam mô tà phô /
  arah tô samma / [âm nhạc] / Nam mô taw…") → **không dùng caption làm ground truth**;
  ASR Cohere word-level là lớp chính, Pali vẫn phải force-align/chuyên gia.
- **Cách xử lý đã kiểm**: đưa text Pali chuẩn làm `--reference-text` cho Cohere force-align;
  cùng 60 s ra **29 từ**, 0 từ không align: Namo 8,16–8,48; tassa 9,28–10,32;
  bhagavato 10,40–11,75; arahato 14,48–16,87; sammāsambuddhassa 17,36–20,33; lặp 3 lần.
  → **chant Pali: dùng text chuẩn + force-align**, không để ASR tự đoán.
- 13YB (0–46 s, 3 lần Namo tassa): force-align ra **15 từ**, 0 unaligned, chant kết thúc
  **44,7 s** — khớp ASR tự động bị lặp đến 44,94 s. Vì vậy cắt đầu ~45 s hoặc dùng riêng
  text force-align cho chant; phần giảng sau đó mới dùng ASR thường.
- Còn lại: cần từ điển Pali/Phật học + sửa tay/LLM các thuật ngữ trong phần giảng;
  word-level ASR là lớp thời gian, MFA là trọng tài cuối; từ không chắc phải được flag
  trước khi đưa vào train.
- Đã tải **1.839 mục Pali–Việt** của Thiền viện Phước Sơn
  (`data/vienminh/pali/phuocson_pali_vi.jsonl`, local; `tools/fetch_pali_dictionary.py`)
  để làm glossary tra Pali; đây là công cụ hậu kiểm, không phải ground truth.
- Đã thêm `tools/vienminh_words_to_clips.py`: cắt JSONL word-level theo pause/dấu câu/
  trần thời lượng thành clip ứng viên (start/end/text), chưa cắt WAV hay syllabify;
  dùng sau khi batch ASR 19 talk xong. Có `--drop-chant` (bỏ đoạn có từ Pali hoặc lặp
  nặng): thử 13YB loại 26/611 đoạn; corpus cũ 5.253 clip có 23 clip chứa "Nam mô/
  Buddha/Dhamma/tassa" — cần loại khỏi train chứ không học text chant bị ASR làm hỏng.
- Đã thêm `tools/vienminh_cut_clips.py`: cắt WAV 24 kHz mono từ JSONL ứng viên bằng
  ffmpeg, giữ `source_audio_path`; đã thử 3 clip đầu (13YB) ra WAV đúng. Chạy toàn bộ
  sau khi batch 19 talk xong.
- Đã thêm `tools/vienminh_syllabify.py`: chạy frontend `parse_text` để thêm
  `syllables/text_norm/n_syllables/fallback_ratio` cho clip ASR; thử 3 clip 13YB:
  33 âm tiết, fallback 0. Chưa phải QC/Pali, chỉ là lớp hình thức cho prepare/MFA.
- Đã syllabify **3.122 clip** (7 talk đầu): fallback trung bình **0,002**; 95 clip có
  fallback (94 clip >0,02; 2 clip >0,2); 4 clip ≤2 âm tiết. Đang cắt WAV 24k mono
  cho 3.122 clip này (`data/vienminh/new_audio/`), chưa chạy prepare/MFA.
- Đã thêm `tools/vienminh_prepare_input.py`: join tiêu đề video, dựng
  `manifest.jsonl` + `clips.jsonl` cho `vienminh_prepare.py`. Lần đầu manifest thiếu
  `syllables` nên prepare giữ 0/1.277 clip (đã sửa: manifest phải có `text` + `syllables`).
  Chạy lại trên **3.122 clip / 7 talk**: prepare giữ **2.945 clip / 7,677 h**
  (SNR trung vị 32,0 dB); loại: noisy 62, parse_bad 95, fallback 94, clipping 12,
  too_fast 7, too_slow 22, too_short 4, too_few_syllables 4. Chưa chọn val/holdout
  (cả 7 talk đang train) — khi đủ 19 talk sẽ chọn 2 val + 2 holdout theo video.
- 95 clip `parse_bad` / 94 clip fallback chủ yếu do từ Pali/Anh trong bài giảng:
  vipassana 25, yoga 15, angulimala 13, toilet 5, vata 5, picasso 4, covid 3,
  feet 3, kita 3, campuchia 3… → prepare loại các clip này; muốn giữ phải bổ sung
  custom reading/lexicon. Đã kiểm bằng `is_chant_like`: **0/2.945 clip giữ** còn
  dấu hiệu chant/Pali lặp.
- 7 talk mới có **Q&A / học viên hỏi**: 152/2.945 clip giữ có dấu hiệu học viên
  ("dạ con xin", "thưa thầy", "sư ông", "con chào thầy"…). Phải lọc theo người nói
  bằng `diarize_filter.py`. Thử 50 clip 13YB: **anchor học viên 0006 → loại oan
  41/50**; **anchor Thầy 0014 → loại đúng 13/50** (0005–0013 là học viên, 0014 trở
  đi là Thầy). Đang chạy diarization toàn bộ 3.122 clip với anchor Thầy.
- Đang chạy song song: MFA G2P + align cho **2.945 clip / 7,677 h** mới
  (`data/vienminh/new_prepare_input/`, 555 từ OOV) để kiểm pipeline MFA trước khi lọc
  học viên; batch ASR 19 talk vẫn chạy (12/19).
- Dự kiến split khi đủ 19 talk (giữ theo video, không rò rỉ): **val** =
  `_rEChUt32Ik` (Khóa 24, 98,7 phút) + `b9PKcCWjUrA` (Tiêu Dao, 48,3 phút);
  **holdout** = `jsJx1mHbDS0` (Khóa 24 bế giảng, 119,2 phút) + `k0i65pufxdY`
  (Vesak, 92,5 phút); còn lại 15 talk train. 7 talk này chưa ASR xong.
- Tỉ lệ clip có dấu hiệu học viên (text filter) theo video 7 talk: 13YB 6,7% (38/569),
  2Pgg 3,4% (18/527), 5ev 6,0% (26/433), 7kW 6,9% (30/437), B8c 3,8% (15/396),
  BNd 8,3% (25/303), FzH 0% (0/280); sẽ để diarization quyết định, không chỉ text.
- Giữ theo video sau prepare: 13YB 1,50 h; 2Pgg 1,37 h; 5ev 1,13 h; 7kW 1,14 h;
  B8c 1,03 h; BNd 0,79 h; FzH 0,71 h; tổng 7,68 h. SNR trung vị từng video
  28,6–36,0 dB. MFA đã qua MFCC/training graph, đang first-pass alignment.
- **b9 (ASR 14/19) lỗi align một chunk**: text 7.235 token nhưng chỉ 5.985 từ có
  timestamp; **1.250 từ cuối không align** (alignment_error: "last 1250 words…"), có
  1 khoảng lớn 10,27 s. Đã chạy lại với **chunk 300 s**: **7.233 từ, 0 unaligned,
  alignment_error=None**, text 7.233 token → đã gộp vào bản v2
  (`artifacts/vienminh_words/official_thay.words.v2.jsonl`, 15 row).
- Đã thêm `tools/vienminh_merge_asr.py` để thay row ASR theo id (gộp b9 chạy lại vào
  batch chính mà không chạy lại cả 19 talk); test merge giữ thứ tự, thay id trùng,
  thêm id mới.
- Với **16 talk** đã ASR (gồm b9 đã sửa): clip builder ra **8.936 clip / 23,16 h**
  (bỏ 522 clip chant); syllabify fallback trung bình 0,0018; 236 clip có fallback.
  Còn 3 talk (k0i, tAQ, uQw); chưa cắt WAV/QC toàn bộ 8.936 clip.
- `vienminh_cut_clips.py` có thêm `--mode fast`: giải mã mỗi talk một lần (librosa
  24 kHz mono), cắt mảng bằng soundfile thay vì gọi ffmpeg 8.936 lần; thử 3 clip cho
  kích thước WAV giống ffmpeg. Đang cắt nhanh toàn bộ 8.936 clip.
- MFA 2.945 clip đã xong (2171 s): giữ **2.487 clip** (loại 458 do phone >0,5 s;
  15 clip 1-frame; median 170,7 ms; p95 341,3 ms). `cut_segments` ra **7.112 đoạn**;
  `add_seg_durations` 0 lỗi bất biến, fallback 221 (0,3%); audit
  **7.112 đoạn / 5,392 h**, bất biến OK. Đây mới là 7 talk (3.122 clip), chưa lọc
  diarization học viên; dữ liệu 16 talk/MFA chưa chạy.
- Đã tính `data/vienminh/new_prepare_input/mel_stats.json` từ 800 clip/640.930 frame
  của 7 talk train_dur (mean/std 100 mel, clamp 0) để chuẩn bị cache/train.
- Đã tạo `configs/small_vienminh_new.yaml`: recipe small b8 giữ nguyên, trỏ
  `normalize_path`/`f0_stats_path` vào `new_prepare_input`, cache riêng
  `cache/vienminh_new_v2`; chưa train, chờ dữ liệu 16–19 talk và lọc diarization.
- Đã xoá 17 raw WAV cũ trong `data/vienminh/raw/` sau khi xác nhận clip cũ dùng
  `data/vienminh/audio/`; giải phóng ~3 GB (đĩa từ 11 lên 14 GB). Không đụng dữ liệu
  mới/raw_official/audio cũ.
- So sánh MFA: dữ liệu mới giữ **2.487/2.945 = 84,4%** (loại 458 = 15,6% phone >0,5 s);
  MFA cũ giữ 2.257/3.535 = 63,8% (loại 1.108 phone + 170 score thấp). Dữ liệu 7 talk
  mới sạch hơn rõ rệt dù chưa lọc diarization.
- Đã xoá `cache/codelung_v2` (10 GB, cache B0 cũ không phục vụ Viên Minh) → đĩa lên
  **16 GB**; giữ `cache/ngochuyen_v2` và `cache/vienminh_v2`.
- Marker học viên trên 8.936 clip/16 talk: **367 clip (4,1%)**; cao nhất `_rE` 9,6%,
  BNd 8,0%, 7kW 7,5%, 13YB 6,7%, UWq 6,2%; thấp hQQ 0,7%, b9 0,4%, FzH 0,3%.
  Marker văn bản chỉ là dưới mức thực (13YB diar 26% vs marker 6,7%) → vẫn phải
  diarization.
- MFA giữ theo talk (7 talk): 13YB 90,7% · 2Pgg 96,0% · 5ev 78,1% · 7kW 80,5% ·
  B8c 73,5% · BNd 79,2% · FzH 87,1%; B8c/5ev thấp nhất, cần xem lại nếu cần thêm giờ.
- f0_stats mới đã xong: 800 clip · 23.038 âm tiết · 700.086 frame hữu thanh;
  log-F0 mean 4,959 / std 0,237; DCT std [4,444; 2,007; 1,409; 1,032];
  energy mean −1,200 / std 2,730.
- **Bẫy schema:** `compute_f0_stats.py` chỉ ghi 15 key (clips/dct/energy…), thiếu
  `shape_by_role`, `shape_mean/std`, `shape_tone_prior`, `energy_mean_nucleus`,
  `f0_mask`… mà train cần. Phải dùng `tools/r5b_segment_stats.py` (có
  `seg_durations`) để sinh `f0_stats_v2.json`; bản compute đã giữ ở
  `f0_stats_v2_compute.json`.
- ASR xong **19/19**: tAQ 42.460 s / 121.977 từ nhưng **3.934 từ cuối** (4 chunk
  600 s) không align; uQw 1.411 s / 3.602 từ sạch; đã chạy lại riêng tAQ với
  chunk 300 s (giống b9).
- QC thử trên 13 talk đã cắt (6.352 clip): giữ **5.593 clip / 14,632 h**; loại
  clipping 517, parse_bad 150, fallback 149, noisy 99, too_slow 34, too_fast 15…
  (chưa lọc diarization học viên).
- r5b đã sinh `f0_stats_v2.json` đúng schema (shape_by_role, tone_prior,
  energy nucleus, f0_mask…).
- Điều tra clipping 517 clip: tập trung ở UWq (70,8%), _rE (22,8%), T_1 (8,8%),
  B8c (2,8%). Clip UWq_0015: max 1,0 và 818 mẫu ≥0,9999 ở **cả** fast lẫn ffmpeg,
  lệch trung bình 0,0001 → nguồn đã clip, không phải lỗi cắt; giữ lọc mặc định.
- **QC đầy đủ 16 talk:** 8.936 clip → giữ **7.966 clip / 20,724 h**;
  train **6.824 / 17,756 h**, val **615 / 1,598 h** (`_rE`, `b9`),
  holdout **527 / 1,371 h** (`jsJ`). Lọc: clipping 613, parse_bad 236, fallback 234,
  noisy 112, too_fast 40, too_slow 38, too_few_syllables 8, too_short 7, too_long 2,
  zero_frac 2. UWq chỉ giữ 27,9% (clipping nguồn), `_rE` 75,5%, `jsJ` 81,5%.
- MFA 16 talk: 2.427 từ, **979 OOV** đã G2P + gộp dict 6.275 dòng; đang align
  7.966 clip / 20,7 h (chưa xong).
- Sub YouTube: đã tải 145 file `.vi.srt` trong đợt quét kênh; **19/19** talk chọn
  có `.vi.srt` (3 `.en.srt`, 26 info JSON). Là **sub tự động**, sai nặng ở Pali/tụng
  kinh (13YB: "Nam mô tà phô / arah tô samma") nên **không dùng làm nhãn/ground
  truth**, chỉ đối chiếu sơ bộ nội dung; nhãn chính vẫn là ASR + MFA + QC.
- Đã tạo `configs/small_vienminh_all.yaml` cho 16 talk (stats/cache riêng
  `new_prepare_input_all` / `cache/vienminh_all_v2`) và tính mel_stats: 800 clip /
  657.793 frame, clamp 0.
- Diarization pass A (global anchor 13YB_0014) trên 3.122 clip: nếu lấy ngưỡng
  other ≥ 0,5 thì loại **879 clip = 28,2%**; 5ev 55,0%, FzH 46,7%, BNd 25,6%,
  7kW 23,6%, B8c 23,2%, 13YB 22,1%, 2Pgg 10,6%. Pass A có vẻ **quá tay** ở
  5ev/FzH (marker văn bản chỉ 6,0%/0%) → **không dùng pass A** để lọc; chờ pass B
  per-video anchors rồi kiểm lại.
  **Xác nhận quá tay:** các clip pass A loại ở 5ev/FzH có nội dung rõ ràng là lời
  Thầy, ví dụ 5ev_0002 "về cái sống thiền...", 5ev_0008 "mà chúng ta đang sống
  đang thở...", FzH_0015 "cái đề mục nào đó hoặc là niệm Phật...". Vì vậy **pass A
  không dùng được**; chờ pass B và kiểm tra lại bằng text/tai trước khi lọc.
- **Test pass B riêng 80 clip 5ev** (anchor 0001): pass A loại **41/80**, pass B
  loại **0/80**, other_s max 0,0 → pass B sửa được lỗi anchor toàn cục; bắt buộc
  dùng pass B, không dùng pass A.
- **Pass B bắt đúng câu hỏi học viên:** 13YB_0005 ("muốn hỏi..."), 2Pgg_0006/0007
  ("Dạ sư... vì sao..."), 2Pgg_0040 ("con xin sư ông cho con hỏi..."). Tuy vậy
  ngưỡng 0,5 vẫn **bỏ lọt** 13YB_0013 (other 0,45, "Dạ con xin mong thầy...") →
  phải kết hợp pass B + marker text/hạ ngưỡng và soát tay các clip sát ngưỡng.
- Trên 1.078 clip pass B: loại 177 (31 clip có marker học viên), giữ 901 (16 clip
  còn marker, vd 13YB_0013 0,45; 13YB_0063 0,33; 13YB_0133 0,40; 13YB_0190 0,11)
  → luật cuối dự kiến: loại nếu other ≥ 0,5 **hoặc** other ≥ 0,3 kèm marker mạnh;
  soát tay các clip near-threshold.
- Đã tách manifest **11 talk còn lại** cho diarization (`remaining_11_cut.jsonl`,
  6.441 clip: 9 talk mới của bộ 16 + k0i/uQw) — chờ chạy pass A/B sau khi MFA/tAQ
  xong. Pass B 7 talk hiện 1.155; 5ev mới 22 clip, 0 clip bị loại (khớp test).
- **tAQ chạy lại 300 s xong:** 124.993 từ, còn **479 từ không align** — kiểm tra
  thấy **438 lần "cái" lặp** + vài từ cuối, là hallucination, không phải lời thật;
  `alignment_error` chỉ còn 479 từ cuối. Đã tạo ASR v4 19 talk (tAQ thay bản cũ,
  b9 vẫn bản retry 0 lỗi) và cắt clip tAQ: **3.902 clip** (bỏ 214 chant).
- Cắt tAQ bằng `--mode fast` bị **hủy** sau 18 phút vì decode cả 42.460 s, RAM lên
  39,7% (~12,7 GB) mà chưa ghi clip nào; chuyển `--mode ffmpeg` (cắt từng clip,
  RAM thấp), tốc độ ~124 clip/phút.
- **Lỗi timestamp tAQ vẫn còn:** 82 từ dài >2 s (32 từ >5 s, 13 từ >10 s); 19 clip
  có ≤3 âm tiết mà >10 s, dài nhất 105,8 s chỉ chứa "đúng". Đây là lỗi align của
  ASR, không phải lời thật → QC `too_slow`/`too_long`/MFA phải loại; theo dõi kỹ
  riêng tAQ trước khi train.
- Pass B theo video (một phần): 13YB 130/585 = 22,2%; 2Pgg 50/548 = 9,1%;
  5ev **53/471 = 11,3%** (pass A 55% → xác nhận pass A sai); 7kW 85/466 = 18,2%.
- Trên 2.151 clip pass B: giữ 1.821; **17 clip** giữ nhưng có marker học viên +
  other < 0,3 (vd 13YB_0190 0,11 "Dạ con cảm ơn sư ông..."; 13YB_0341 0,25;
  5ev_0198 0,06). Cần soát tay; **không loại marker đơn thuần** vì có thể trúng
  lời Thầy (vd 5ev_0381 "Bà con xin cảm ơn...").
- Chạy `vienminh_student_filter.py` trên 2.190 clip pass B hiện có: loại **349**
  (15,9%; diar 333 + near+marker 16) → danh sách tạm `drop_student_partial.txt`.
- Chia 11 talk còn lại (6.441 clip) thành 4 shard diarization, mỗi shard kèm anchor
  13YB_0014: s1 hQQ 1.696; s2 jsJ+T_1+b9+uQw 1.596; s3 R4E+_rE+Taf 1.598;
  s4 _okA+k0i+UWq 1.551. Đang chạy s1/s2; s3/s4 sau khi pass B 7 talk xong.
- **tAQ cắt xong đủ 3.902 clip**; gộp 19 talk = **13.465 clip** và bắt đầu QC 19
  (`new_prepare_input_19`). Các shard s1–s4 diarization đã chạy cùng lúc.
- **MFA 16 talk xong:** 7.966 TextGrid, 5.989 s; đã bắt đầu chain 16 talk
  (`STOP_BEFORE_TRAIN=1`: durations → segment → audit → cache → f0 stats).
- MFA 16 giữ: train **5.246/6.824** (bỏ 1.226 phone>0,5 s + 352 score thấp),
  val **363/615**, holdout **442/527**. Segment: train **15.463 / 11,847 h**,
  val **1.089 / 0,791 h**, holdout **1.282 / 0,985 h**; bất biến audit OK.
- **QC 19 talk xong:** giữ **11.847 clip / 30,578 h**; train 10.220/26,359 h,
  val 615/1,598 h, holdout 1.012/2,621 h. Lọc: clipping 923, parse_bad 362,
  fallback 358, noisy 172, too_fast 150, too_slow 99, zero_frac 37,
  too_few_syllables 29, too_short 15, too_long 10.
- Mel stats 19 (tạm, train split): 500 clip, 411.480 frame, clamp 0,
  min_log_energy -6; sẽ tính lại trên train đã qua MFA/lọc cuối.
- QC theo video: tAQ **3.275/3.902 (83,9%) / 8,29 h**; hQQ 96,3%; 13YB 97,3%;
  k0i 96,8%; uQw 96,0%; UWq chỉ **27,9%** (clipping 332), `_rE` 75,5% (clipping 122).
  Kiểm 19 clip tAQ >10 s mà ≤3 âm tiết: **cả 19 đều bị QC loại** (0 lọt vào kept).
- **Diarization 7 talk xong:** 3.122 clip; tiếng khác 1.089 h (13,5%); pass B loại
  537; `student_filter` loại **471** (15,1%; diar 452 + near+marker 19).
  Sau lọc còn **2.651 clip / 6,856 h** (nguồn 7,677 h).
- MFA 19: 2.650 từ, 1.147 OOV, dict 6.723 dòng; đang align 3 talk mới
  (k0i/uQw/tAQ, 3.881 clip) — 16 talk đã align xong.
- MFA 3 talk mới xong (5.422,7 s) nhưng chỉ 3.880/3.881 TextGrid; thiếu
  `tAQvveMfHho_3364` → align riêng (242,8 s), đã ghép đủ **11.847 TextGrid**
  trong `new_prepare_input_19/mfa_aligned`.
- MFA 19 giữ: train **8.226/10.220**, val **363/615**, holdout **881/1.012**;
  bỏ phone > 0,5 s: 1.642/219/118, score thấp: 352/33/13. Đang cắt segment 19.
- Segment 19 trước lọc học viên: train **23.756 segment / 18,302 h**,
  val **1.089 / 0,791 h**, holdout **2.564 / 1,920 h**.
- Đã lọc học viên 11 talk: pass B xong cả 4 shard; `student_filter` loại
  43/125/314/182 (s1–s4) = 664 clip; cộng 7 talk 471 → **1.135 clip** (unique).
  Bộ 19 clean: train **9.511 clip** (−709), val **517** (−98), holdout **923** (−89).
  MFA clean: train **7.735 / 20,207 h**, val **338 / 0,901 h**, holdout **802 / 2,078 h**.
  Segment clean: train **22.565 / 17,067 h**, val **1.032 / 0,730 h**,
  holdout **2.402 / 1,721 h**; audit bất biến OK.
- **Bổ sung tAQ:** tAQ (3.275 clip, 8,29 h QC) bị bỏ sót khi chia shard trước.
  Pass A global (anchor 3364) loại 26–29% (quá tay); pass B theo video với
  anchor `tAQ_0242` (giáo viên) ổn định 16,8–18,4%, anchor fail 0–1. Chạy
  `student_filter`: loại **688 clip** tAQ. Bộ 19 cuối: train **8.823 clip**
  (−688), MFA **7.169 / 18,780 h**, segment **21.106 / 15,817 h**; val/holdout
  không đổi. Audit OK.
- Cache 19 đủ train/val/holdout; f0 stats v2 tính lại trên train cuối.
  Mel stats giữ bản trước lọc tAQ (new khác mean tối đa 0,189; std 0,151) để
  không đổi khoá cache; ghi thêm `mel_stats_tAqfilt.json` tham chiếu.
- Probe 100 bước đạt 0,755 s/bước; **training 19 clean bắt đầu 18:03 VN 23/12**
  (`runs/acoustic_vienminh_19`). Bước 1.000: val mel hữu thanh **0,6419**,
  nét 0,231; tốc độ ~0,92 s/bước → 60k dự kiến ~15 h. Chưa eval cuối.
- Bước 2.000: val mel hữu thanh **0,5713**, nét 0,2591; đã dưới mốc cũ
  0,5797 ở cùng thước (chưa phải kết luận cuối). Bắt đầu phase B; 60k dự kiến
  hoàn tất khoảng 10:00–11:00 VN ngày 24/12.
- Bước 3.000 (phase B): val mel hữu thanh **0,5508**, nét 0,2979; loss phase B
  thấp hơn do mở khoá. Tốc độ ~1,0–1,1 s/bước → 60k dự kiến khoảng 12:00 VN 24/12.
- Bước 4.000: val mel hữu thanh **0,6280** (xấu hơn bước 3.000), nét 0,2761;
  best.pt vẫn là bước 3.000. Đang theo dõi dao động khi LR phase B lên đỉnh.
- Bước 5.000: val mel hữu thanh **0,5633**, nét 0,2919 — hồi so với 4.000 nhưng
  chưa bằng 3.000; best vẫn 3.000.
- Bước 6.000: val mel hữu thanh **0,5192** (tốt nhất đến giờ), nét 0,2976;
  phase B đã vượt rõ mốc 0,5797. Tone ruler 19 (CPU) đang train, val_acc ~0,69.
- Bước 7.000: val mel hữu thanh **0,5020** (tốt nhất), nét 0,2982.
  Tone ruler 19 xong: val_acc **0,705** (7.298 âm tiết); đã lưu
  `artifacts/tone_path_vienminh_19/tone_ruler.pt` để chấm thanh sau train.
- Bước 8.000: val mel hữu thanh **0,5108** (hơi xấu hơn 7.000); best vẫn 7.000.
- Bước 9.000: val mel hữu thanh **0,5416**, nét 0,3285; best vẫn 7.000; đang
  theo dõi dao động, chưa dừng sớm vì cosine còn dài.
- **So cùng bộ 60 clip jsJ** (model cũ chạy lại, model mới best 7.000):
  mel MAE **13,82 → 10,29 dB**; mel_L1 **1,345 → 0,723**; CER **0,426 → 0,487**
  (xấu hơn); length_ratio **1,015 → 0,858** (quá ngắn); pause F1 0,749 → 0,744.
  Kết luận tạm: 7.000 tốt hơn rõ về mel/phổ, nhưng chưa tốt hơn về CER/độ dài;
  chưa phải kết quả cuối vì mới 11k/60k. Bước 11.000 val mel 0,5384.
- Bước 12.000: val mel hữu thanh **0,4789** (best mới), nét 0,3067; CER/độ dài
  chưa chấm lại. Tiếp tục train tới ~19k rồi chấm CER cùng bộ với bản cũ.
- Chấm CER cùng bộ 60 clip jsJ ở bước 12.000: **CER 0,379** (cũ 0,426; 7k 0,487),
  mel 10,25 dB (cũ 13,82), pause F1 0,761 (cũ 0,749); length_ratio 0,844 vẫn
  ngắn hơn cũ 1,015. Bản 12.000 đã vượt CER trên cùng bộ; tiếp tục train.
- Bước 13.000: val mel hữu thanh 0,5572 (xấu hơn 12.000); best vẫn 12.000.
- Bước 14.000: val mel hữu thanh **0,4683** (best mới), nét 0,3276; tiếp tục
  tới ~19k rồi chấm CER/tone/creak cùng bộ.
- Đã dừng ở bước 19.000 (val 0,5200; best vẫn **14.000**, 0,4683) để chấm cuối
  CER/tone/creak cùng bộ với bản cũ; kết quả eval cuối ở `artifacts/eval_vienminh_19_final`.

### Kết quả cuối (best bước 14.000, cùng 60 clip jsJ)

| Metric | Bản cũ | Bản mới 14k |
|---|---:|---:|
| mel MAE | 13,82 dB | **10,55 dB** |
| mel L1 | 1,345 | **0,741** |
| CER | 0,426 | **0,382** (12k: 0,379) |
| length_ratio | 1,015 | 0,791 (ngắn hơn) |
| pause F1 | 0,749 | 0,728 |
| tone A (ruler riêng) | 0,688 | **0,785** |
| tone A (cùng ruler cũ) | 0,688 | **0,744** |

Val tf_syl 300 clip: mel 7,67 dB; L1 0,536; VUV 0,994. Tone B/C:
0,729/0,488 (cùng ruler cũ) — đều hơn bản cũ 0,674/0,390.
Rè: NANG ΔHNR -3,07 (cũ -1,41), jitter -0,0132 (cũ -0,0044); chưa kết luận
mạnh vì mẫu ít. Kết luận: bản 14k **cải thiện mel/CER/tone** trên cùng bộ,
còn **độ dài ngắn hơn và pause hơi kém**; nội bộ, chưa deploy.
- Máy quá tải (load 21): tạm dừng cache 16 ở 1.081 file để nhường CPU cho MFA
  3 talk mới và 4 shard diarization; sẽ chạy lại sau (cache dùng lại được).
- Bắt đầu cache train 19 (`cache/vienminh_19_v2`, 4 worker) trên split 19 hiện tại;
  cache theo audio nên dùng lại được sau khi lọc học viên.
- Tăng cache train 19 lên **8 worker** (resume từ file đã có) để kịp trước khi
  diarization 11 talk xong.
- Tạm dừng cache 19 ở 56 file khi load lên 16,7 để MFA 3 talk mới + 4 shard
  diarization chạy xong trước; cache resume sau.
- MFA 3 talk mới xong **first-pass** (3.881/3.881, 23:34), đang fMLLR; đã resume
  cache 19 8 worker từ 56 file.
- Lọc thử 19 bằng drop 7 talk (471 id): train 10.220 → **9.794** (−426);
  val/holdout không đổi (0 clip khớp); 11 talk còn lại chưa diarize nên chưa lọc.
- MFA giữ theo video 16 talk: hQQ 1.041/1.634 (63,7%), T_1 64,2%, 5ev 76,4%,
  R4E 84,5%, 13YB 87,3%, 2Pgg 90,1%; val `_rE` chỉ 176/403 (43,7%), b9 88,2%.
  hQQ sạch nhưng MFA bỏ nhiều (phone > 0,5 s).
- Đã soát nguyên nhân: hQQ có 515/1.634 clip (31,5%) có phone > 0,5 s, chủ yếu
  `ŋ` 213, `l` 114, `n` 103, `ɲ` 53, `m` 41; T_1 31,7% chủ yếu nguyên âm dài
   (`aː` 74...). Chỉ 1,7–3,3% nằm ở rìa clip, tức lệch ở giữa chứ không phải rìa;
  giữ ngưỡng 0,5 để ưu tiên sạch, chấp nhận bỏ.
- Ví dụ lỗi cụ thể: hQQ_0014 từ "bản" bị kéo 2,38–4,88 s (phone `ŋ` 2,43 s) giữa
  câu "cái bản ngã" — MFA kéo từ qua khoảng ngắt; đây là lý do nên bỏ clip này.
- Soát 33 clip pass B loại sát ngưỡng 0,5–0,72 không có marker: 32 là học viên;
  riêng 7kW_0003 ("Chuẩn bị câu hỏi chưa?", other 0,53) có thể là Thầy — ghi
  nhận để soát lại, chưa đưa vào train.
- **18 talk** (thêm k0i/uQw, 627 clip): cắt WAV xong, tổng 9.563; QC giữ
  **8.572 clip / 22,29 h**; train **6.945 / 18,07 h**, val **615 / 1,598 h**,
  holdout **1.012 / 2,621 h** (`jsJ` + `k0i`). tAQ vẫn chưa có nên chưa lên 19 talk.

## Web nghe thử + 19k free-run

- Web nội bộ: `tools/vienminh_web_preview.py` (commit `649a645`), đổi mặc định
  sang **19k** vì free-run nghe rõ hơn 14k.
- Cùng 60 clip jsJ: 19k **CER 0,376**, mel 11,22 dB, length_ratio 0,897,
  pause F1 0,753 (14k: CER 0,382, mel 10,56, length 0,791; cũ: CER 0,426,
  mel 13,82, length 1,015).
- Người dùng nghe thấy **nền rè ở cả cũ và 14k**; 19k free-run ASR rõ hơn.
  Nghi vấn chính: vocoder pretrained Vocos chưa fine-tune giọng Viên Minh +
  nhiễu nền nguồn; chưa kết luận do kiến trúc (cùng `v2_slot5` small).

## Audit chất lượng dữ liệu — vì sao rè (24/12)

- **Nền ồn (300 clip train, frame 10 ms):**
  - N0 Ngọc Huyền: p10 **−107,4 dB**, p90 −13,6 dB, SNR p90−p10 **93,8 dB**.
  - Viên Minh clean: p10 **−48,9 dB**, p90 −16,2 dB, SNR **32,6 dB**.
  - Tức nền Viên Minh cao hơn ~58 dB; đây là nguồn YouTube, N0 là studio gần như
    im lặng số. Vocoder Vocos **giống nhau** ở cả hai → rè chủ yếu do nguồn, không
    phải kiến trúc.
- **Nhãn/caption (100 clip train, Whisper small, cùng manifest):**
  - N0 real CER **0,087** (median 0,035); Viên Minh **0,270** (median 0,191).
  - Lọc clip ≥3 s: N0 0,089 vs Viên Minh 0,157 — vẫn cao hơn; clip ngắn 1–2 s
    của Viên Minh CER 0,387. Caption YouTube auto, đã biết lỗi Pali/thuật ngữ.
- **MFA:** N0 giữ **6.291/6.291** clip; Viên Minh giữ **8.226/10.220**
    (**19,5%** bị loại do phone >0,5 s/C4) — caption và ranh giới âm tiết kém hơn.
- **Phân loại:** còn **39 clip marker học viên** (0,44% train) chưa bị lọc; nhãn
    caption sai có thể gây lẫn tiếng/nuốt chữ, nền ồn gây rè.
- **Kết luận:** giả thuyết "dữ liệu gán nhãn/nguồn chưa tốt" đúng hơn giả thuyết
    vocoder/kiến trúc. Cần denoise/lọc nền, sửa/re-align caption, audit 39 clip;
    CER bị nhiễu bởi nền và clip ngắn nên chưa tách được hoàn toàn lỗi nhãn.

## Denoise thử (24/12)

Trên 10 clip train Viên Minh, so cùng 10 clip:
- `ffmpeg afftdn` (nr=20, nf=-40): p10 **−44,7 → −46,6 dB**, SNR **30,4 → 32,3**
  (mỗi clip giảm 1–4 dB) — không đủ.
- `noisereduce` prop 0,8: p10 **−58,6 dB**, SNR **38,2**, CER trung bình giảm
  **−0,035**.
- `noisereduce` prop 0,95: p10 **−70,5 dB**, SNR **48,3**, CER gần như không đổi
  (**−0,003**) — vẫn cách N0 (−107 dB) ~37 dB.
- CER bị caption/Whisper chi phối (có clip CER 4–7), không phải thước đủ nhạy
  cho mức denoise; cần người nghe A/B trước khi kết luận.
- `ffmpeg arnndn` (RNNoise `cb.rnnn`): p10 **−44,7 → −61,7 dB**, SNR
  **30,4 → 46,8**, nhưng CER **tăng nhẹ +0,039** — có artefact tiếng; không dùng
  thay noisereduce.

## Tool denoise manifest

- `tools/denoise_manifest.py` — denoise theo file parent bằng noisereduce,
  xuất audio mới + manifest mới, không sửa nguồn. Đã test 3 file/10 segment:
  p10 của một clip −49 → **−67,6 dB** (prop 0,95).
- Chưa chạy toàn bộ: ổ chỉ còn ~6 GB; audio nguồn 5,6 GB + cache denoise ~6,6 GB.
  Cần xoá cache cũ/audio trùng trước, hoặc chỉ train trên subset.

## Denoise full + giữ mức tiếng

- noisereduce làm **tụt mức tiếng ~8 dB**; pilot fine-tune 1.500 clip cho val mel
  **1,4793** (tệ) có thể do lệch mức này chứ không chỉ do ít dữ liệu.
- Đã sửa `tools/denoise_manifest.py` chuẩn hoá p90 tiếng về mức gốc trước khi ghi.
  Full train 8.823 segment / 7.169 file: p10 **−68,0 dB**, p90 **−17,9 dB**,
  SNR **50,1 dB** (raw: −48,9 / −16,2 / 32,6). Chưa fine-tune lại.
- Đã giải phóng cache cũ/probe (16 GB trống) để chạy full; cache 19 cũ đã xoá,
  sẽ rebuild khi cần.

## Pilot denoise giữ mức — kết quả (24/12)

- Fine-tune 19k → 20k trên 1.500 clip denoise giữ mức: val mel **1,0915**
  (bản chưa giữ mức 1,4793) — vẫn kém 0,4683 của model gốc.
- Synth thử cùng câu, cùng engine: p10 **−55,8 dB**, SNR **38,6 dB** so với
  19k gốc **−44,2 dB / 25,7 dB** → nền giảm ~12 dB, nhưng ASR hơi kém hơn
  (subset 1.500 clip quá ít). Cần fine-tune trên full train denoise.
- Full cache đã chạy lại; dự kiến fine-tune full 1k bước rồi chấm lại.

## So synth N0 vs Viên Minh (cùng câu, cùng Vocos)

| Model | p10 nền | SNR | ASR |
|---|---:|---:|---|
| N0 Ngọc Huyền | **−120,0 dB** | **106,7** | gần đúng |
| Viên Minh 19k | −44,2 dB | 25,7 | sai nhiều |

Vocos và kiến trúc giống nhau; khác biệt chính là dữ liệu sạch/ồn. Củng cố
kết luận rè do dữ liệu, không phải Vocos.

## Fine-tune denoise trên 9.500 segment đã cache (24/12)

- Val mel hữu thanh **1,1097** (vẫn kém 0,4683), nhưng synth cùng câu:
  p10 **−55,4 dB**, SNR **36,6** (19k gốc −44,2 / 25,7) → nền giảm ~11 dB.
- ASR gần tương đương 19k (cùng mức sai từ); nền thấp hơn nhưng val xấu đi.
- Kết luận: denoise 0,95 giảm rè nhưng làm lệch phân bố mel; cần denoise
  nhẹ hơn/nguồn sạch hơn, không chỉ fine-tune thêm.

## Final processed — fine-tune full (24/12)

- Full 21.106 segment đã cache xong (7.210 parent).
- Fine-tune tiếp từ 19k, 1k bước trên toàn bộ tập denoise 0,95:
  val mel hữu thanh **1,0691** (vẫn kém 0,4683); synth cùng câu p10 **−55,5 dB**,
  SNR **38,2**, ASR tương đương 19k (cùng mức sai).
- Trang so sánh 5 bản: cũ · 19k · denoise 9,5k · final · N0.
  `https://ladder-implemented-obj-digit.trycloudflare.com/?k=PXtDUUEQRKDPvWYN`
- Kết luận: denoise giảm nền ~11 dB nhưng làm lệch mel; val xấu đi. Không nên
  train from-scratch 60k trước khi sửa nhãn caption/MFA.

## Model soup 19k + final (24/12)

- Pha trọng số 50% giữa 19k và final: p10 **−49,4 dB**, SNR **32,0**,
  ASR tương đương 19k. Đây là điểm trung gian rè/chất lượng; đã thêm vào trang.
- 6 bản trên trang: cũ · 19k · denoise 9,5k · final · final 0.5 · N0.

## Thử loss tăng trọng số 25% bin cao (HF-weighted mel) — âm tính

- Fine-tune 1k trên full denoise, `mel_hf_weight=2.0`: val **1,0698**
  (bản thường 1,0691); synth p10 **−55,6 dB** (thường −55,5), ASR tương đương.
- Không cải thiện rè. Đã revert code thử nghiệm; không dùng trong production.
- Hướng kế tiếp vẫn là postnet/spectral **sau khi sửa nhãn**, không phải
  thêm trọng số tần số vào L1 hiện tại.

## Bảng 6 bản — cùng câu, cùng Vocos (24/12)

| Bản | p10 nền | SNR | ASR |
|---|---:|---:|---|
| Cũ | −43,7 dB | 26,4 | sai |
| 19k | −44,2 dB | 25,7 | sai |
| Denoise 9,5k | −55,4 dB | 36,6 | sai tương đương |
| Final full | −55,5 dB | 38,2 | sai tương đương |
| Final 0.5 | −49,4 dB | 32,0 | sai tương đương |
| N0 | **−120,0 dB** | **106,7** | gần đúng |

Số thô: `artifacts/vienminh_models_compare.json`.

## Kiểm tra nhãn caption bằng ASR (25/12)

- Pilot 50 segment (chia đúng frame_range): WER so caption — Cohere 0,192,
  Eliana **0,1497**, Qwen 0,1946. Có 32/50 trường hợp ≥2 model trùng nhau;
  13/50 khác caption.
- MFA (điểm càng cao càng khớp) trên 50: caption −0,02571 · Cohere −0,02548
  · Eliana **−0,02531** · Qwen −0,02555. Chênh rất nhỏ; ASR không chắc tốt hơn
  caption, có case ASR sai (bản ngã→bạn ngã, xạ ly→hạ ly).
- Tool review: `tools/vienminh_label_consensus.py` (mặc định không tự sửa).
- Đang chạy Eliana trên 2.000 segment để xem tỉ lệ lỗi thật trước khi sửa full.

## 19-talk sạch (nhãn v2–v18 + audio nr95) — train lại và chấm (26/12/2026)

### Dữ liệu

- Chốt `train_dur_seg_slot4_filt_fixed.jsonl` (raw) và
  `train_dur_seg_slot4_filt_nr95_fixed.jsonl`: **19.771 row / 6.810 parent /
  14,723 h** (gốc 21.106 / 7.169 / 15,817 h); loại 1.335 row. Nhãn cuối khác gốc
  2.066 row / 1.384 parent (1.353 ranh giới/lead + 713 nội dung). Đã sửa 846 lượt /
  822 row (v2–v18 + initial); 11 row phiên âm tiếng Anh trở lại text cũ (no-op).
- ASR đối chiếu: Cohere 2.0 **21.048** row + Eliana 2.0 **6.257** row; Cohere đơn
  mô hình 6.160 candidate; đồng thuận ≥2 mô hình 901 row; duyệt tay, **không tự
  động thay caption**. Chi tiết + bảng đợt sửa: `docs/VIENMINH_LABELS.md`.
- `cap-audio-end`: 361 row dựng lại có `frame_range[1]` vượt audio 3–4 frame; cắt
  phần dư trong gap cuối, giữ nguyên `durations`/`seg_durations`; 0 row bị loại.
- Timing audit cuối: 19.771 row / 14,723 h, 0 lỗi bất biến; 2.077 row có TextGrid
  cô lập: 0 lệch số từ, 0 lệch thời lượng, 0 phone >0,5 s (max 0,500 s).
- Cache `cache/vienminh_19_nr95_full`: 0 thiếu cho train (6.810 audio), val (1.032
  row/338 audio), holdout (2.402 row/802 audio). `train-v2` tự lọc 236 row 1 âm
  tiết (MPS abort N=1); val/holdout chưa audit ranh giới/nội dung.

### Train

- Config `configs/vienminh_19_clean_nr95.yaml` (b8, lr 2e-4, phase A 2k, 20k bước
  theo lịch).
- Probe 100 bước (25/12 ~21:15, `runs/probe_vienminh_clean_nr95`): loss 18,2816 → 16,8177,
  ~0,760 s/bước, MPS 2,9 GB, không lỗi; đã sửa lỗi cache ngắn hơn frame_range bằng
  `cap_audio_end(361 row)`.
- Full from scratch `runs/acoustic_vienminh_clean_nr95`, bắt đầu 25/12 21:29 JST
  (log `runs/acoustic_vienminh_clean_nr95.log`). Val mel hữu thanh:
  1k 0,7680 · 4k 0,6549 · 7k 0,6442 · 10k 0,6191 · 11k 0,6318 · 12k 0,6197 ·
  13k 0,6272 · 14k 0,6183.
- Đợt đầu dừng ở 14k (lúc 26/12 02:18). **Resume từ `ckpt_14000.pt`** lúc 12:20 JST
  (log `runs/acoustic_vienminh_clean_nr95_resume.log`), chạy tiếp đủ 6k bước tới
  **20k** (xong 14:25:42 JST, 26/12): 15k 0,6263 · **16k 0,6051 (best)** · 17k 0,6200 ·
  18k 0,6172 · 19k 0,6251 · 20k 0,6149. `best.pt` = `ckpt_16000`; `ckpt_20000.pt` /
  `last.pt` = bản chạy đủ 20k. Cosine theo 20k bước (LR chạm sàn 1,0e-5 ở 20k).
- So val trực tiếp: val cũ 0,4683 là **raw val khác miền**, không so với 0,6183/
  0,6051 được. Trên **cùng val nr95** (300 clip, `eval_acoustic.py`), baseline 19k
  được `mel_l1_z` **1,0357**; bản sạch 14k 0,6513 (chẩn đoán 4k: 0,668).

### Chấm cùng bộ val/holdout nr95 (26/12, MPS/CPU)

| Chỉ số | 19k gốc (raw) | 19 sạch (nr95 @14k) |
|---|---:|---:|
| val `mel_l1_z` (300 clip) | 1,0357 | **0,6513** |
| val mel MAE (dB) | 14,64 | **9,28** |
| val F0 cents (TB 6 thanh, chưa trọng số) | 201,1 | **192,1** |
| val duration MAE | 4,909 frame / 52,36 ms | **4,652 frame / 49,62 ms** |
| val VUV accuracy | 0,9931 | 0,9931 |
| holdout free CER mean / median | 0,4602 / 0,3592 | **0,3289 / 0,2432** |
| holdout free `mel_l1_z` | 1,2577 | **1,0920** |
| holdout free `length_ratio` | 0,791 | **0,852** |
| holdout pause F1 | 0,728 | **0,767** |
| thanh A/B/C (thước chung) | 0,741 / 0,708 / 0,488 | 0,741 / 0,708 / **0,457** |
| tone thật (val nr95) | 0,6785 | 0,6785 (cùng thước/audio) |
| creak NẶNG: HNR thật / synth | 0,951 / −1,656 (Δ −2,607) | 0,951 / **−2,386 (Δ −3,337)** |
| creak NẶNG: jitter thật / synth | 0,0588 / 0,0575 | 0,0588 / **0,0844** |
| RTF free | 0,0628 | 0,0627 |

- **Tốt hơn rõ:** mel val (−37% `mel_l1_z`), MAE dB, duration MAE, F0 trung bình,
  CER holdout (−0,131 điểm; −28,5% tương đối), mel holdout, length ratio, pause F1.
- **Không cải thiện / xấu nhẹ:** thanh C (0,488 → 0,457; ΔC−A 0,254 → 0,285),
  creak NẶNG HNR (−0,73 dB xấu hơn) và jitter cao hơn; tone A/B không đổi. Nga chỉ
  n=1 nên không kết luận. **Không được nói “hết rè”**: đây là CREAK cục bộ + chưa
  nghe tay A/B.
- File: `artifacts/eval_vienminh_clean_19/{acoustic_vienminh_19,acoustic_vienminh_clean_nr95}/`
  (JSON + `free_wavs/`), tổng hợp `artifacts/eval_vienminh_clean_19/summary.{json,md}`,
  log `eval_new.log`, `eval_old.log`, `chain.log`; chẩn đoán 4k:
  `.../diag/`. Script `tools/vienminh_eval_clean_19.sh`,
  `tools/vienminh_eval_summary.py`.

### Bản đủ 20k và bản best 16k (26/12 chiều)

Cùng bộ val nr95 (300 clip) / holdout nr95 (60 clip), cùng thước, cùng script
`tools/vienminh_eval_clean_19.sh`. `best16k` = `runs/acoustic_vienminh_clean_nr95/best.pt`
(`step=16000`), `20k` = `ckpt_20000.pt`. Tổng hợp:
`artifacts/eval_vienminh_clean_19/summary_with_20k.{json,md}`.

| Chỉ số | 19k gốc (raw) | sạch 14k | sạch best 16k | sạch full 20k |
|---|---:|---:|---:|---:|
| val `mel_l1_z` (300 clip) | 1,0357 | 0,6513 | **0,6330** | 0,6494 |
| val mel MAE (dB) | 14,64 | 9,28 | **8,97** | 9,22 |
| val F0 cents (TB 6 thanh, chưa trọng số) | 201,1 | **192,1** | 193,3 | 195,4 |
| val duration MAE | 4,909 / 52,36 ms | 4,652 / 49,62 ms | **4,635 / 49,44 ms** | 4,665 / 49,76 ms |
| val VUV accuracy | 0,9931 | 0,9931 | 0,9931 | 0,9931 |
| holdout free CER mean / median | 0,4602 / 0,3592 | 0,3289 / 0,2432 | 0,4130 / 0,2855 | **0,3041 / 0,2331** |
| holdout free `mel_l1_z` | 1,2577 | 1,0920 | **1,0693** | 1,0920 |
| holdout free `length_ratio` | 0,791 | 0,8517 | 0,8324 | **0,8533** |
| holdout pause F1 | 0,7281 | **0,7665** | 0,7332 | 0,7281 |
| thanh A/B/C (thước chung) | 0,741 / 0,708 / 0,488 | 0,741 / 0,708 / 0,457 | 0,741 / 0,708 / 0,452 | 0,741 / 0,708 / **0,499** |
| tone thật (val nr95) | 0,6785 | 0,6785 | 0,6785 | 0,6785 |
| creak NẶNG: HNR thật / synth | 0,951 / **−1,656** | 0,951 / −2,386 | 0,951 / −2,017 | 0,951 / −2,085 |
| creak NẶNG: jitter thật / synth | 0,0588 / **0,0575** | 0,0588 / 0,0844 | 0,0588 / 0,0993 | 0,0588 / 0,0965 |
| RTF free | 0,0628 | 0,0627 | 0,0597 | 0,0598 |

- **20k vs 14k:** mel val gần như ngang (0,6494 vs 0,6513), MAE dB −0,06; F0 cents
  hơi xấu hơn (195,4 vs 192,1), duration MAE ngang. Holdout CER mean 0,3041 vs
  0,3289 (median 0,2331 vs 0,2432) — nhưng so theo cặp 60 clip: 20k thắng 25 / thua 20 /
  hoà 15, bootstrap 95% của chênh mean (20k−14k) −0,0248 = **−0,104…+0,038 (qua 0)**
  → **chưa phân biệt được về thống kê**. Holdout mel y hệt (1,0920), length ratio
  +0,0017. **Pause F1 giảm** 0,7665 → 0,7281 (TP 174 → 162, FN 49 → 61); **thanh C
  tăng** 0,457 → 0,499 (≈ mức old 0,488); creak NẶNG HNR −2,386 → −2,085 (vẫn kém
  old −1,656) nhưng **jitter cao hơn** 0,0844 → 0,0965 (thật 0,0588).
- **best 16k:** thắng val (`mel_l1_z` 0,6330, F0 193,3, dur MAE 49,44 ms) và holdout
  mel (1,0693), nhưng holdout CER mean 0,4130 xấu hơn 14k/20k. Nguyên nhân chính là
  **1 clip ngắn** `jsJx1mHbDS0_0017__s00` (“vui khi khổ”, 116 frame ≈ 1,2 s): Whisper
  small hallucination/lạc đề — CER old 5,27 · 14k 0,82 · best 5,45 · 20k 1,00; bỏ
  clip này, CER 59 clip còn: 0,3786 / 0,3206 / 0,3276 / 0,2923. Vậy chênh CER của
  best chủ yếu từ 1 clip, không kết luận best kém. Tone C 0,452 (thấp nhất nhóm
  sạch), jitter 0,0993; chỉ có val + holdout mel là best rõ.
- **Chọn theo số:** không có bản thắng toàn diện — 16k thắng val/holdout-mel,
  20k thắng holdout CER/thanh C, 14k thắng F0/pause F1, cả ba còn kém old ở creak
  NẶNG; phải nghe 5 câu mẫu (mục dưới) rồi quyết, chưa nghe tay A/B.
- File chấm: `artifacts/eval_vienminh_clean_19/acoustic_vienminh_clean_nr95_20k/`,
  `.../acoustic_vienminh_clean_nr95_best/`; log `eval_clean20k.log`,
  `eval_clean_best.log`, `after_train_20k.log`.

### Synth cùng câu + nền ồn (cùng Vocos, speed 0,8, peak −3 dB)

| Bản | p10 nền | p90 tiếng | SNR p90−p10 | dài | Cohere WER/CER | Eliana WER/CER |
|---|---:|---:|---:|---:|---:|---:|
| 19k gốc | −40,25 dB | −15,38 dB | 24,87 dB | 5,36 s | 0 / 0 | 0,333 / 0,167 |
| 19 sạch | **−56,05 dB** | −18,16 dB | **37,89 dB** | 5,69 s | 0 / 0 | **0,1905 / 0,0889** |

- Cùng câu “Kính thưa đại chúng, hôm nay…”, `tools/vienminh_compare_models.py`
  (raw JSON `artifacts/vienminh_models_compare_clean.json`, audio + manifest ASR
  `artifacts/vienminh_models_compare_clean/{old,clean}/`); ASR
  `tools/asr_crosscheck.py` (env riêng). Cohere đúng 0 lỗi ở cả hai; Eliana giảm
  WER 0,333 → 0,1905, CER 0,167 → 0,0889 — chỉ là bằng chứng phụ, 1 câu, không
  thay CER 60 clip.
- Nền nguồn (audit 300 clip, `artifacts/data_quality_audit/noise_vienminh_19_{raw,nr95}.json`):
  raw p10 −49,53 dB · p90 −16,44 · SNR 33,10; nr95 p10 **−68,61** · p90 −18,05 ·
  SNR **50,56**. Denoise hạ đáy nền ~19 dB nhưng giữ mức tiếng ~p90.
- Kết luận tạm: lỗi nhãn (chính tả/thuật ngữ/ranh giới) làm sai chữ, nghĩa, nhịp
  và alignment — **không tạo ra nền rè**; nền rè trong audio gốc/đầu ra gắn với
  nền ồn nguồn và vocoder/target cũ (bằng chứng: raw p10 −49,5 vs nr95 −68,6;
  synth cũ −40,2 vs synth mới −56,1; N0 sạch trước đây p10 ~−120). Train lại
  sạch + nr95 giảm nền synth ~15,8 dB, tăng SNR ~13 dB, giảm CER; nhưng creak
  NẶNG và thanh C còn kém hơn — cần nghe A/B và có thể chỉnh vocoder/denoise/
  finetune tiếp. Không deploy/export/release.

### Mẫu nghe so sánh 5 câu × 6 bản (26/12 chiều)

- 5 câu preset trong `tools/vienminh_web_compare.py` × 6 bản: 19k gốc, Final
  processed (cũ), Sạch 14k, Sạch best 16k, Sạch full 20k, N0 (tham chiếu). Cùng
  engine/Vocos, `speed=1.0`, chỉ peak-normalize −3 dB (không LUFS/không hậu kỳ).
  Tạo bằng `tools/vienminh_compare_models.py` (lệnh mẫu trong docstring tool):
  `artifacts/vienminh_samples_clean/<key>/text_0..4.wav`,
  `artifacts/vienminh_samples_clean.json`, log `artifacts/vienminh_samples_clean.log`.
- **Zip**: `artifacts/vienminh_samples_clean.zip` (5,2 MB; 30 WAV + README + ASR +
  bảng eval + `server_info.txt`). Trang nghe: `tools/vienminh_web_compare.py --port 7862
  --models-json configs/vienminh_compare_clean.json` — link tạm thời qua Cloudflare
  tunnel (ghi trong `server_info.txt`); tắt tunnel vẫn còn file tĩnh/zip.
- Nền/SNR trung bình 5 clip (cùng thước `audit_noise_quality`; p10 thấp = nền sạch):

| Bản | p10 nền TB | p90 tiếng TB | SNR p90−p10 | Cohere WER/CER | Eliana WER/CER |
|---|---:|---:|---:|---:|---:|
| 19k gốc | −38,38 dB | −15,82 dB | 22,56 dB | 0,0881 / 0,0520 | 0,2244 / 0,1406 |
| Final processed (cũ) | **−56,54 dB** | −18,43 dB | **38,11 dB** | 0,0095 / 0,0021 | 0,1396 / 0,0672 |
| Sạch 14k | −50,92 dB | −17,38 dB | 33,54 dB | 0,0490 / 0,0297 | 0,1715 / 0,1061 |
| Sạch best 16k | −51,75 dB | −17,98 dB | 33,77 dB | 0,0195 / 0,0092 | **0,1277 / 0,0634** |
| Sạch full 20k | −52,54 dB | −17,43 dB | 35,11 dB | **0 / 0** | 0,1382 / 0,0705 |
| N0 (tham chiếu) | −119,99 dB | −14,04 dB | 105,95 dB | 0 / 0 | 0 / 0 |

- **Nền/SNR:** cả ba bản sạch đều hơn 19k gốc ~12–14 dB đáy nền và +11–13 dB SNR.
  Nhưng **Final processed (cũ) vẫn có đáy nền thấp nhất** trong nhóm Viên Minh
  (p10 −56,5 dB), hơn bản sạch 20k ~4 dB; giữa bản sạch, 20k sạch nhất (p10
  −52,5), rồi best 16k (−51,8), 14k (−50,9). Nghĩa là “train lại sạch” cải thiện
  mel/CER/thanh so với 19k gốc, **không** vượt Final processed về đáy nền.
- **ASR 5 câu:** Cohere: 20k đúng 0 lỗi; best 16k 0,0195/0,0092; 14k 0,049/0,030;
  old19 0,088/0,052; final_old 0,0095/0,0021. Eliana: best 16k tốt nhất
  (0,128/0,063), 20k 0,138/0,071, 14k 0,172/0,106, old19 0,224/0,141. Chỉ 5 câu
  1 lần đọc, không thay CER 60 clip; N0 0/0 là giọng khác (tham chiếu).
- Đọc kèm: không bản nào thắng toàn diện giữa val, holdout CER, nền, creak; quyết
  định cuối bằng nghe A/B (`clean20` vs `clean_best` trước, `final_old` để so
  nền rè). Chưa nghe tay, chưa deploy/export/release.

## Hướng tự nhiên sau phản hồi thầy (28/12/2026)

- **Phản hồi:** sau khi nghe bản sạch 20k, thầy thấy **đỡ rè, chất lượng cao hơn nhiều**
  nhưng **giọng không tự nhiên như giảng Pháp**; yêu cầu mới: thiết kế kiến trúc riêng
  (có thể bổ sung style hoặc làm kiến trúc mới), ưu tiên **giọng chân thực/tự nhiên** giống
  hoặc tốt hơn bản gốc cho **giảng Pháp** và **trả lời Phật tử**, **không ưu tiên tốc độ**.
- **Chẩn đoán 28/12** (chi tiết + bảng số + thiết kế: `docs/VIENMINH_NATURAL_V3.md`):
  - `clean20` free-run 60 clip holdout, so cặp với thật: F0 median +1,48 st (val 1.032 clip:
    +0,96 st), F0 |slope| 1,68×, âm tiết/s +20 %, pause nội bộ 0,25 so với 0,70, HF ratio
    0,034 so với 0,087, HNR −1,15 so với +1,58 dB — tức **thiếu nhịp nghỉ, F0 lệch, mel tối/mờ**.
  - **Không phải lỗi Vocos:** copy-synth mel thật → Vocos giữ nguyên F0/nhịp/pause/HF/HNR
    (bảng §2.3 thiết kế). Lỗi nằm ở acoustic model + nhãn.
  - **Nhãn đang cắt pause ở 60 frame (0,64 s)**: parent gốc có 14.651 pause >0,64 s; segment
    không có gap >60. Đã dựng long manifest (ghép parent, khôi phục gap thật):
    `manifests/natural/train_long_nr95.jsonl` 6.455 row / 16,76 h (12.385 gap >60),
    `qa_eval_long_nr95.jsonl` 167 row Q&A giữ riêng (20 % parent, seed 42), val 338, holdout 802.
  - F0 theo video dao động 129–163 Hz; `tAQvveMfHho` chiếm ~32 % parent và ~162,6 Hz; Q&A thật
    chậm hơn ~7 %, F0 thấp hơn ~0,85 st so với giảng Pháp → cần style/register + cân bằng nguồn.
- **Thiết kế chọn:** `v3_cfm_style` (NAR, giữ frontend + Vocos): style ID + reference audio
  prompt, prosody planner (register + phrase F0 + tone DCT + pause dài), **CFM decoder**
  (OT-CFM, NFE 8) thay decoder L1; ước tính 18–25 M tham số. Chưa viết model/train.
- **Tool mới (local artifacts):** `tools/vienminh_naturalness_audit.py`,
  `tools/vienminh_copy_synth.py`, `tools/vienminh_build_long_manifest.py`;
  số ở `artifacts/naturalness_2026_12_28/`. Việc kế tiếp: probe M1 (RAM/s/bước) rồi pilot.
