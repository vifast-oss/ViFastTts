# Đối chiếu ASR cho dữ liệu Viên Minh (pilot 22/12/2026)

Tài liệu này ghi lại câu hỏi "có nên dùng ASR mới để đối chiếu caption YouTube không",
kết quả pilot và quyết định. **Chưa thay caption hàng loạt**; caption vẫn là baseline,
ASR là lớp kiểm tra/đề xuất sửa, MFA vẫn là trọng tài cuối.

## 1. Câu hỏi

Caption YouTube của 17 video Viên Minh (2026) do YouTube tự tạo, có thể sai/thiếu từ,
nhất là thuật ngữ Pali và các đoạn bị cắt theo timing. Trước đây `PhoWhisper-large`
(2024) chạy local chậm (23,9 s cho clip 19,5 s) và ra text kém hơn caption trên clip thử,
nên đã không dùng. Đến 22/12/2026 có các model mở mới tốt hơn nhiều; cần biết có đáng
dùng chúng để đối chiếu không, với chi phí local gần bằng 0.

## 2. Model đã thử

| Model | Giấy phép | Tham số | Vai trò |
|---|---|---:|---|
| [Cohere Transcribe 2.0](https://huggingface.co/CohereLabs/cohere-transcribe-2.0) | Apache 2.0 | 2B | Ứng viên chính: verbatim/clean, word timestamp, forced aligner |
| [Cohere Transcribe 2.0 Nano](https://huggingface.co/CohereLabs/cohere-transcribe-2.0-nano) | Apache 2.0 | 450M | Bản nhanh |
| [Eliana-ASR-2.0-vi](https://huggingface.co/nhathoangdev/Eliana-ASR-2.0-vi) | CC-BY-NC-SA 4.0 | 353M | Chuyên tiếng Việt, offline/streaming; license phi thương mại |
| [Qwen3-ASR-1.7B-hf](https://huggingface.co/Qwen/Qwen3-ASR-1.7B-hf) | Apache 2.0 | 1,7B | Model độc lập; có prompt từ vựng |

Không dùng trong pilot: `Voxtral-Mini-4B-Realtime-2602` (card HF không liệt kê tiếng
Việt), `QUAN-Transcribe-1.0` (gated + license Gemma), `PhoWhisper-large` (cũ). Các ứng
viên khác: `VibeVoice-ASR` (MIT, 60 phút/1 pass, hotword — nặng 17GB, để sau),
`Nemotron-3.5-ASR-0.6B` (OpenMDW, streaming), `Whisper large-v3-turbo` (baseline).

## 3. Thiết lập

- Env riêng `/Users/mps/asr_env`: transformers 5.27.1, torch 2.16.0, eliana-asr 2.0.0
  (không đụng `.venv` của repo đang chạy diarization).
- Mẫu: `artifacts/asr_pilot/sample.jsonl` — 32 clip, 555,2 s:
  - 30 clip sạch đã diarization (`other_s < 0.5`), 6+6+6+4+4+4 từ 7sSi/Q6P1/0T56/uPWy/ulj/R0d;
  - 2 clip bị `vienminh_prepare` loại vì caption `parse_bad`/`fallback`
    (R0d2vMDKQWs_0114 và _0133, lỗi "thấtc").
- `text_norm` của caption là tham chiếu; WER/CER ở đây **so với caption**, không phải
  ground truth. Caption có thể sai/thiếu.
- Công cụ: `tools/asr_pilot_sample.py`, `tools/asr_crosscheck.py`,
  `tools/asr_pilot_aggregate.py`; test `tests/test_asr_crosscheck.py`.
- Lệnh ví dụ:

```bash
/Users/mps/asr_env/bin/python tools/asr_crosscheck.py \
  --sample artifacts/asr_pilot/sample.jsonl \
  --model-id CohereLabs/cohere-transcribe-2.0 \
  --cohere-mode verbatim --language vi \
  --out artifacts/asr_pilot/transcripts/cohere20_verbatim.jsonl
```

## 4. Kết quả

| Lần chạy | WER so caption | CER so caption | RTF (thời gian/audio) |
|---|---:|---:|---:|
| Cohere 2.0 verbatim | 0,3388 | 0,2988 | 0,165 |
| Cohere 2.0 clean | 0,3420 | 0,3022 | 0,108 |
| Cohere 2.0 Nano verbatim | 0,3600 | 0,3077 | 0,083 |
| Eliana 2.0 | 0,3384 | 0,2964 | 1,325 |
| Qwen3-ASR 1.7B (plain) | 0,3636 | 0,3053 | 0,236 |
| Qwen3-ASR 1.7B (prompt từ vựng) | 0,3616 | 0,3062 | 0,174 |

RTF trên M6 MPS cho Cohere/Nano/Qwen; Eliana chạy theo package (CPU) nên chậm hơn nhiều.
Bất đồng cặp (WER trung bình): Cohere verbatim–clean 0,0091; Cohere–Nano 0,0607;
Cohere–Eliana 0,0669; Cohere–Qwen 0,0873; Qwen plain–prompt 0,0310.

## 5. Quan sát

1. **Caption thường bị cắt ngắn** so với audio clip: ví dụ 7sSi_0037 caption chỉ
   "chứ nó không có không có nhất định là" trong khi ASR nghe thêm "phải theo đuổi một
   cái đối tượng nào"; 7sSi_0076 caption dừng ở "cái giấc ngủ", ASR còn phần "Nhưng mà
   khi mà tâm mình bình an...". WER so caption vì thế **phạt ASR oan** ở các clip này.
2. **ASR có lỗi thuật ngữ riêng**: cả Cohere/Eliana/Qwen đọc "gieo duyên" thành "giao
   duyên" ở 7sSi_0163 (Nano lại đúng "gieo duyên"); "dâng y" → "dân y"; "xả kỷ vị tha" →
   "xạ kỵ"; "thất giác chi" → Cohere "sắc giác chi", Eliana "thực giác chi", **Qwen đúng
   "thất giác chi"**. Qwen prompt từ vựng không cải thiện đáng kể (WER 0,3636 → 0,3616).
3. **R0d2vMDKQWs_0114/0133**: đây là clip bị loại vì caption "thấtc". Qwen sửa được
   thành "thất giác chi"; Cohere thành "sắc giác chi"; Eliana "thực giác chi"; caption
   vẫn "thấtc". Đây là ứng viên **cứu dữ liệu** nếu có đồng thuận + MFA.
4. Cohere 2.0 verbatim và Eliana 2.0 gần nhau về WER; Cohere nhanh hơn nhiều và license
   Apache. Nano nhanh nhất nhưng kém hơn ~2-3 điểm WER. Qwen 1.7B là model độc lập tốt,
   có lợi thế riêng ở "thất giác chi", nhưng tổng thể kém Cohere/Eliana một chút.
5. Chưa có ground truth người; cần MFA/nghe tay trước khi quyết định sửa hoặc thay.

### 5.1 Chấm MFA trên cùng audio (pilot)

`tools/asr_pilot_mfa.py` align lại 32 clip với 4 biến thể text bằng MFA, chấm
`alignment_log_likelihood / num_frames` (cao hơn = khớp âm thanh hơn):

| biến thể | n | mean score |
| --- | ---: | ---: |
| caption | 32 | -0,00249 |
| cohere20_verbatim | 32 | -0,00247 |
| eliana20 | 32 | -0,00247 |
| qwen17_plain | 32 | -0,00247 |

Chênh lệch rất nhỏ; ASR nhỉnh hơn ở 31/32 clip nhưng MFA không đủ mạnh để phân định.
Điều này phù hợp với nhận xét caption thường cắt ngắn (ASR có thêm chữ nên khớp hơn
một chút), nhưng lỗi thuật ngữ của ASR vẫn là rủi ro. **Không dùng MFA để thay caption
hàng loạt.**

Trong lúc kiểm tra phát hiện **lỗi lọc C4**: `mfa_to_durations.load_mfa_scores` chỉ đọc
schema `sound_file`, còn MFA 2.2 ghi `file` — vì vậy lần chạy đầu **bỏ qua lọc 5% score
thấp** (lỗi im lặng). Đã sửa để đọc cả hai schema + test; lần chạy 16:34 áp dụng đúng:
170 clip train (score thấp) bị loại, nhưng do các clip này ngắn nên số segment audit vẫn
10.360 (8,060 h); train khởi động lại từ đầu.

## 6. Quyết định tạm thời

- **Không thay caption toàn bộ**. Dùng các model như lớp **đối chiếu/flag**:
  Cohere 2.0 verbatim (chính), Eliana 2.0 (kiểm tra độc lập, chỉ khi chấp nhận license
  NC-SA), Qwen 1.7B (độc lập; tốt cho một số thuật ngữ). Nano chỉ để chạy nhanh.
- Ưu tiên dùng ASR để:
  1. **cứu các clip bị loại vì caption** (parse_bad/fallback) nếu model đồng thuận và
     MFA xác nhận;
  2. **cờ các clip** mà model đồng thuận khác caption (caps/thiếu từ), rồi MFA/nghe tay;
  3. **bổ sung đoạn bị caption cắt** ở các clip có bằng chứng audio khớp.
- **MFA vẫn là trọng tài** cho nhãn âm thanh — text; ASR không thay MFA. Khi có quyết
  định sửa text, cần chạy lại `vienminh_prepare` → MFA → durations; không sửa tay sau MFA.
- Nếu làm full: ưu tiên **Cohere 2.0 verbatim** trên corpus sạch cuối (ước tính ~2,5 h cho
  15 h audio ở RTF 0,165), có thể thêm Qwen cho các clip bất đồng. Eliana full rất chậm
  trên CPU hiện tại; chỉ chạy mẫu/đối chứng.

## 7. Giới hạn

- Pilot 32 clip, 1 vùng dữ liệu (các kim liệu 2026); chưa đại diện toàn bộ 17 video.
- WER so caption bị lệch do caption ngắn; số liệu chỉ để sàng lọc model.
- License Eliana là CC-BY-NC-SA 4.0: không phù hợp nếu cần phát hành thương mại/share-alike
  không mong muốn; Cohere/Qwen Apache 2.0 an toàn hơn.
- Word timestamp/forced aligner của Cohere mới được đánh giá kỹ trên en/fr/nl; tiếng Việt
  vẫn dùng MFA.

## 8. Việc tiếp theo

1. Diarization + prepare cuối đã chạy (22/12/2026): 4.909 clip / 23,925 h trước lọc
   người nói; `diar_other` loại 1.104 clip; còn 3.805 clip / 18,612 h. Chia: train
   3.535 clip / 17,319 h; val 164 / 0,787 h; holdout 106 / 0,506 h. Các bộ lọc khác:
   `parse_bad` 127, `fallback` 113, `too_slow` 92, `annotation` 79, `clipping` 46,
   `noisy` 46. Anchor diarization không đạt: gI84 69 clip, kGWX 1 clip (đã bị drop/loại
   theo ngưỡng; không ảnh hưởng split).
2. MFA S0–S3b xong (22/12, `tools/vienminh_chain.sh`), cache `cache/vienminh_v2`,
   f0 `data/vienminh/f0_stats_v2.json`. Segment sau cut: train 10.360 / 8,060 h (gồm
   khoảng nghỉ), val 533 / 0,410 h, holdout 201 / 0,179 h. Có 517 row N=1 trong train
   (được `SlotDataset(min_syllables=2)` lọc, đúng bẫy MPS), 19 ở val, 10 ở holdout;
   không có frame_range chồng lấn.
3. Probe 100 bước: 0,737 s/bước, 3,8 GB MPS; loss 16,31 (b50) → 16,87 (b100), mel
   0,72 → 0,78. Train 60k lần 1 (15:23) đã tới 3000 bước (phase B, val_mel_voiced
   0,6501) nhưng phát hiện lọc C4 bị bỏ qua. Đã sửa và **train lại từ đầu** 16:34, log
   `artifacts/vienminh/chain_train_score.log`; bản cũ giữ ở
   `runs/acoustic_vienminh_noscore*`.
4. Quyết định có chạy full ASR Cohere 2.0 trên corpus sạch cuối hay chỉ chạy các clip
   bất đồng/dropped; mọi thay đổi text phải quay lại bước prepare + MFA.
5. Ghi số liệu ASR/MFA vào `docs/ACOUSTIC_V2.md` khi có kết quả cuối.

## 9. Bổ sung 22/12/2026: Whisper large-v3, PhoWhisper và nguồn sub

- **Whisper large-v3** (openai, CPU, 32 clip pilot): WER so caption **0,4035**,
  CER 0,3435, RTF 2,81 — **kém hơn** Cohere 2.0 verbatim (0,3388) và Eliana (0,3384).
  MFA score **-0,0024744** vs caption **-0,00249**: gần trùng; MFA không phân định.
- **PhoWhisper-large** (VinAI) bị **gated** trên Hugging Face; token hiện tại chưa có
  quyền truy cập, nên chưa thử được. Có thể xin quyền rồi chạy lại cùng pipeline.
- **Nguồn phụ đề**: 17 video đều **không có phụ đề thủ công**; YouTube chỉ có auto
  captions (`vi`, `vi-orig` trùng nhau). Trang Trung Tâm Hộ Tông (Tổ đình Bửu Long)
  có mp3 nhưng **không có transcript** và chất lượng thấp hơn (16 kHz / 32 kbps so
  với 24 kHz mono của YouTube). Bộ mp3 budsas cũng không có transcript.
- **Kết luận**: chưa có nguồn "audio + sub chất lượng cao" tốt hơn bản hiện có.
  Giữ caption YouTube làm baseline; ASR chỉ dùng để **flag** clip bất đồng, ưu tiên
  duyệt tay các clip lệch nặng + thuật ngữ Pali. Không thay caption hàng loạt.
- **Ghi chú chẩn đoán "rè" ở 10k**: 10k không phải best (best tạm 8000, val mel
  hữu thanh 0,5797); model mới 13–15k/60k và chỉ có 8,06 h train, so với N0 17,9 h
  60k (val ~0,263). Cần tách hai nguyên nhân: **nhãn auto có nhiễu** và **chưa đủ
  train/dữ liệu**; chưa thể quy một mình cho gán nhãn.

## 10. Full Cohere 2.0 trên 2.417 clip đã align (22/12/2026)

- Chạy full trên `train_dur + val_dur + holdout_dur` (2.417 clip, 8,06 h):
  **WER 0,2923**, **CER 0,2656**, `elapsed_s` 2.845,7, RTF trung bình 0,066
  (bỏ thời gian load model), `empty` 0. Kết quả thô ở `artifacts/asr_full/`
  (local, không commit).
- ASR **không phải ground truth**: có chỗ sửa được caption (ví dụ "trung ương tác"
  → "tư tác", "trạo tâm phóng vật" → "trạo cử phóng dật", caption thiếu
  "thực tánh chân đế"), nhưng cũng sai/hallucinate (lặp "rõ biết" rất dài ở clip
  `7sSi9vgSkDw_0214`; "quạt máy" → "cuộc máy", "sợ" → "sờ", "quy y" → "quý").
- **Kết luận**: vẫn chỉ dùng ASR làm tín hiệu flag / đối chiếu; mọi sửa text phải
  duyệt tay và quay lại prepare + MFA. Không tự động thay caption.
- **Bottleneck dữ liệu lộ rõ hơn**: MFA loại 1.108 clip train vì `phone > 0.5s`
  (+170 clip C4), val 40 (+12), holdout 50 (+8), nên chỉ còn 2.257/3.535 clip train
  (8,06/17,3 h). Cần xem lại ngưỡng `phone > 0.5s` hoặc chất lượng TEXT khiến MFA
  kéo dài phone; đây là hướng nâng dữ liệu có khả năng cao hơn.
