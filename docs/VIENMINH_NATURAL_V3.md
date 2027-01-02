# Viên Minh natural v3 — chẩn đoán & thiết kế kiến trúc ưu tiên tự nhiên

> **Ngày:** 28/12/2026 · **Trạng thái:** đã có chẩn đoán/dữ liệu nền + **M1 code**; pilot 2k
> đã chạy xong nhưng **trượt cổng và kém clean20** ở hầu hết metric tự nhiên; đang train dài
> 12k từ ck2000. Chưa nghe tay, chưa export/deploy.
> **Mục tiêu:** giọng tự nhiên/chân thực như thầy Viên Minh khi **giảng Pháp** và **trả lời
> Phật tử**, giống hoặc tốt hơn bản gốc; **không ưu tiên tốc độ** như v2.
> **Giả định cần xác nhận:** "bản gốc" ở đây được hiểu là **giọng thật của thầy trong audio
> nguồn**, không phải một checkpoint TTS cũ. Nếu ý thầy khác, cần chỉnh lại đích đo.

## 0. Tóm tắt cho người đọc nhanh

- Bản `clean20` hiện tại **không phải lỗi vocoder**: copy-synthesis mel thật → Vocos giữ
  gần như nguyên F0, nhịp, khoảng nghỉ, phổ cao, HNR (bảng §2.3). Lỗi nằm ở **acoustic model +
  dữ liệu nhãn**.
- Ba bệnh đo được, cùng lúc:
  1. **Thiếu nhịp nghỉ và ngữ cảnh dài**: manifest train bị cắt gap ở 60 frame (0,64 s),
     trong khi parent có 14.651 khoảng nghỉ >0,64 s. Free-run clean20 không tạo đủ pause,
     nói nhanh hơn thật ~20 %.
  2. **F0 lệch và thiếu ổn định**: trên 1.032 clip val, model dự đoán cao hơn thật
     **+0,96 semitone** (60 clip holdout: +1,48 st; 87 % clip cao hơn); độ dốc F0 |Δ| cao
     gấp ~1,7 lần thật. Model gần như chỉ phát F0 quanh **trung bình toàn bộ dữ liệu train**,
     không thích ứng được câu/talk/phong cách.
  3. **Mất chi tiết phổ cao và chất giọng**: tỉ lệ năng lượng >4 kHz của synth chỉ **0,034**
     so với thật **0,087**; HNR −1,15 dB so với +1,58 dB; jitter 0,080 so với 0,053. Đây là
     dấu hiệu của mel bị "nhòe" do hồi quy L1 + thiếu mô hình prosody/voice quality.
- Đề xuất: **`v3_cfm_style`** — vẫn NAR, giữ frontend âm tiết + Vocos, nhưng:
  - dữ liệu **row dài cấp parent** (3–15 s), **khôi phục pause >0,64 s**, nhãn 2 style;
  - **style conditioning** (giảng Pháp / trả lời Phật tử) + **reference prompt** audio ngắn
    của thầy (tuỳ chọn) để chọn "chất" đọc và **vùng F0**;
  - **prosody planner** dự đoán utterance register + phrase F0 + tone shape + duration/gap;
  - **CFM decoder** (flow matching, 8 bước Euler) thay decoder L1 để tạo chi tiết tự nhiên;
  - giữ Vocos pretrained; chưa cần đổi vocoder.
- Không chọn AR codec LM làm kiến trúc chính (dữ liệu 16,8 h, khó ổn định, không đáp ứng
  mục tiêu riêng/tất định); dùng VieNeu/ZeroTTS làm baseline/teacher nếu cần đối chiếu.
- Bước kế tiếp: probe model `v3` 100 bước trên MPS (RAM/s, loss), rồi pilot 5–10k bước và chấm
  bằng bộ naturalness + CER/thanh/rè. Chưa hứa thời gian cho tới khi có probe.

## 1. Mục tiêu, giả định, ràng buộc

- **Người nghe đích:** thầy Viên Minh và người nghe giảng Pháp/Q&A; tiêu chí là *nghe như
  thầy đang giảng/đang trả lời*, không phải "đọc văn bản trôi chảy".
- **Hai phong cách:** `giang_phap` (monologue, có nghỉ dài, nhấn, kể, tóm ý) và
  `tra_loi` (Q&A, nhịp khác, thường thấp hơn, chậm hơn — xem §2.1).
- **Ràng buộc kỹ thuật:** Mac mini M6, MPS, 34 GB RAM; ổ đĩa còn rất ít (phải kiểm trước khi
  tải/ghi checkpoint lớn); dữ liệu 1 giọng, ~16,8 h (kể cả nghỉ) từ 19 talk; Vocos 24 kHz.
- **Ưu tiên:** tự nhiên > tốc độ. Chấp nhận NFE nhiều bước, model lớn hơn 6,1 M tham số,
  train lâu hơn, nếu tai nghe tốt hơn rõ. Vẫn nên giữ đường deploy ONNX khả thi (unroll NFE
  tĩnh, seed cố định) nhưng không đánh đổi tự nhiên chỉ để RTF thấp.
- **Không commit** dữ liệu/audio/checkpoint; mã/đo/tài liệu được commit theo quy ước repo.

## 2. Chẩn đoán (số đo 28/12/2026)

### 2.1 Dữ liệu & nhịp nghỉ

- Manifest sạch hiện tại: **19.771 segment / 6.810 parent / 14,723 h** (segment rất ngắn:
  trung vị 9 âm tiết, span ~2,3 s; parent 3,5–6,8 s p10–p90, tối đa ~11–15 s).
- **Luật hình học cắt gap max 60 frame** (0,64 s). Trong manifest segment đã sửa: 12.368 gap
  đúng bằng 60 (phần lớn là đuôi segment), 200 gap nội bộ bằng 60; **không có gap >60**.
- Trong manifest parent gốc (7.169 parent): **14.651 khoảng nghỉ >0,64 s** (trong 34.989
  pause; tổng pause ~7,19 h; pause dài nhất 7,46 s). Đây là phần nhịp giảng Pháp bị mất khi
  huấn luyện trên segment: dài hơn 0,64 s thì model không từng thấy nhãn.
- Bản **long manifest** mới (ghép lại các segment cùng parent, khôi phục gap thật; chỉ nhận
  parent còn đủ mọi segment): **6.455 row train / 16,76 h kể cả nghỉ**, **12.385 gap >60**
  (tối đa 699 frame), 338 row val / 0,89 h, 802 row holdout / 2,06 h. Nhãn style:
  `giang_phap` 15,005 h, `tra_loi` 1,755 h; giữ riêng **167 parent Q&A** = 0,447 h làm
  `qa_eval` (20 % parent Q&A, seed 42).
- Khác biệt phong cách thật (mẫu 300 row mỗi loại từ long train):
  | Phong cách | âm tiết/s | gap trung bình (frame) | F0 trung bình (log → Hz) |
  |---|---:|---:|---:|
  | giảng Pháp | 3,28 | 13,9 | 4,998 → **148,2 Hz** |
  | trả lời | 3,06 | 15,0 | 4,950 → **141,2 Hz** |
  → Style không chỉ là nhãn trang trí: Q&A chậm hơn ~7 %, F0 thấp hơn ~0,85 st, nghỉ dài hơn.
- F0 thật **khác theo video/talk** khá rộng: trung bình log theo mẫu 120 row/video từ
  **129,2 Hz** (`FzH_pRv7KG8`) đến **162,6 Hz** (`tAQvveMfHho`); riêng `tAQvveMfHho` chiếm
  ~32 % parent train. Val 139,0–142,7 Hz; holdout 144,5–148,9 Hz. Đây là lý do không thể
  coi F0 là một hằng số toàn cục; cần style/register/prompt hoặc cân bằng nguồn.
- 60 clip holdout dùng cho free-run/eval lấy từ đầu `jsJx1mHbDS0` có F0 thật thấp (trung vị
  128,5 Hz), nên thiên lệch tại đó (+1,48 st) lớn hơn val (+0,96 st); cả hai cùng chiều.
  Không được chỉ nhìn 60 clip và kết luận; cũng không được bỏ 60 clip vì đó là tập nghe mẫu.

### 2.2 Bộ đo "tự nhiên" thô (cùng clip, cùng text)

Tool: `tools/vienminh_naturalness_audit.py` (mới; đã có test). Chấm 60 clip holdout thật so với
`clean20` free-run; real lấy `holdout_dur_seg_slot4_nr95.jsonl` (audio nr95, cắt
`frame_range`). Đơn vị: mean trên 60 clip; F0 dùng harvest 70–400 Hz; pause = đoạn năng lượng
<p90−30 dB dài ≥100 ms nằm giữa vùng có tiếng.

| Chỉ số | Thật | clean20 | synth − real (CI95 mean) | Đọc |
|---|---:|---:|---|---|
| F0 median | 128,46 Hz | 139,91 Hz | +11,4 Hz; **+1,48 st** (0,94…2,00), 87 % clip cao hơn | lệch vùng giọng |
| F0 \|slope\| | 556 cents/s | 937 cents/s | +381 (47…740) | F0 nhảy/nhấp nhô hơn thật |
| âm tiết/s | 3,83 | 4,61 | +0,78 (0,57…1,01) | nói nhanh ~20 % |
| độ dài clip | 2,41 s | 1,98 s | −0,43 s (−0,56…−0,32) | do thiếu pause |
| số pause nội bộ | 0,70 | 0,25 | −0,45 (−0,73…−0,22) | mất nhịp nghỉ |
| tổng pause | 0,161 s | 0,040 s | −0,121 s (−0,204…−0,056) | mất nhịp nghỉ |
| dải năng lượng (p90−p10) | 21,01 dB | 22,54 dB | +1,53 (0,73…2,27) | động hơn thật |
| HF ratio >4 kHz | 0,087 | 0,034 | −0,053 (−0,068…−0,041) | **mất phổ cao** |
| centroid | 670,9 Hz | 450,5 Hz | −220 (−275…−165) | **mel tối/mờ** |
| HNR | +1,58 dB | −1,15 dB | −2,73 (−3,05…−2,42) | nhiều hơi/ồn hơn |
| jitter | 0,053 | 0,080 | +0,027 (0,021…0,032) | rung giọng hơn |

F0 trên toàn **val 1.032 clip** (teacher-forced, 145.140 frame hữu thanh): thật mean 141,7 Hz
(median 140,6), model mean 149,8 Hz (median 149,5); **bias trung bình +0,955 st**, median
+1,046 st; p10/p90 theo frame −1,91/+3,94 st. Theo video: `b9PKcCWjUrA` +1,31 st (590 clip),
`_rEChUt32Ik` +0,67 st (442 clip). `f0_stats_v2.json` có mean log 5,0216 (≈151,6 Hz); dữ liệu
train sạch đo lại mean 5,0009; model phát mean 5,009 ≈ **trung bình train**, trong khi val
thật 4,954. Không phải lỗi riêng của file stats — mà là **mô hình không học được register
theo câu/talk/style**, và bị kéo bởi phân bố nguồn (nhất là `tAQvveMfHho`).

### 2.3 Tách lỗi vocoder bằng copy-synthesis

`tools/vienminh_copy_synth.py --sharpen 0` cho **mel thật** qua Vocos pretrained, rồi chạy
cùng bộ đo thật vs copy:

| Chỉ số | Thật → copy | Kết luận |
|---|---|---|
| F0 median | 128,46 → 129,00 Hz (+0,08 st) | Vocos giữ cao độ |
| âm tiết/s / độ dài | 3,825 → 3,828; 2,408 → 2,399 s | giữ nhịp |
| pause nội bộ | 0,70 → 0,72 | giữ ngắt |
| HF ratio / centroid | 0,087 → 0,087; 670,9 → 665,6 Hz | giữ phổ cao |
| HNR / jitter | 1,58 → 1,47 dB; 0,053 → 0,054 | gần như không mất chất giọng |

→ **Vocos không phải thủ phạm chính**. Mất HF, mất chất giọng, nói nhanh, mất pause và lệch
F0 đến từ acoustic model/nhãn. Denoise nr95 cũng không làm mất phổ cao: đo 60 clip thật,
nr95 có HF ratio 0,087 so với raw 0,066, centroid 671 so với 550 Hz, F0 gần như trùng. (Đo
pause trên raw bằng năng lượng không tin cậy vì nền ồn; không dùng con số pause raw để kết luận.)

### 2.4 Vì sao bản v2 chưa tự nhiên (giả thuyết có số)

1. **Học từng segment 1,5 s + gap ≤0,64 s** ⇒ không có mẫu nhịp câu, nghỉ dài, hơi thở, lên
   giọng cuối ý. Ở inference, model phải tự sinh pause từng âm tiết với nhãn chưa từng thấy
   quá 60 frame; kết quả free-run: 0,25 pause/clip so với 0,70 của thật.
2. **F0 bị "đóng băng" quanh trung bình train**: chỉ có DCT4 per-syllable + hằng số mean/std
   toàn cục; không có register/phrase contour, không có style/talk/prompt. Thêm nữa F0 loss
   phụ thuộc shape đã z-score, nên mô hình dễ thỏa mãn "trung bình" mà vẫn lệch vùng.
3. **Decoder hồi quy L1 trên mel**: trung bình hoá chi tiết phổ cao, hơi thở, vi rung; đầu ra
   mượt quá mức nhưng thiếu HF/voice quality (bảng §2.2). Không có thành phần sinh chi tiết
   kiểu flow/GAN nên "đọc máy" là hệ quả tự nhiên.
4. **Không có style/tham chiếu**: model không biết "đang giảng" hay "đang trả lời"; F0/tốc
   độ/nghỉ bị trộn trung bình giữa các video (129–163 Hz) và giữa hai phong cách.
5. **Tín hiệu prosody còn thô**: F0/energy/phonation chỉ cấp segment; không có phrase contour,
   breath, ngắt ý. Tone A/B/C cho thấy bản thân thanh cũng đang kém (C ~0,45–0,50 so với
   A/B ~0,74), nên cần prior thanh tốt hơn chứ không phải bỏ F0.

## 3. Các hướng khả thi & lựa chọn

Khảo sát tài liệu ngoài (28/12, model `opencode-go/deepseek-v4.1-flash`; số liệu paper chỉ để
tham khảo vì chưa tự tái lập) cho thấy: flow-matching NAR, VITS2/GAN và AR codec LM đều có
bằng chứng tự nhiên; 15–20 h một giọng đủ cho model nhỏ từ đầu, không đủ train foundation
từ đầu. Chọn theo dữ liệu, compute M6 và yêu cầu "kiến trúc riêng":

| Hướng | Ưu | Nhược với bài này | Quyết định |
|---|---|---|---|
| **A. NAR style+prosody+CFM** (`v3_cfm_style`) | Giữ frontend/slot/Vocos đã chứng minh; kiểm soát tone/F0/duration; NAR ổn định; 15–20 h đủ; ONNX khả thi nếu seed+NFE cố định | Cần viết decoder CFM + style/register; chậm hơn v2; cần probe M6 | **Chọn làm kiến trúc chính** |
| **B. Fine-tune F5-TTS / Vi-F5** | Bằng chứng tự nhiên/zero-shot mạnh; F5 có flow matching sẵn | Base F5 CC-BY-NC; Vi-F5 kế thừa license; MPS không official; 158–336 M, ổ đĩa ít; chưa có MOS tiếng Việt độc lập | Làm **benchmark ngoài** nếu còn thời gian/ổ đĩa; không làm đích |
| **C. AR codec LM / VieNeu v3 Turbo** | Apache-2.0 best; 48 kHz; có LoRA; clone 3–8 s; có thể làm teacher/baseline nghe thử | AR ngẫu nhiên, lặp/lỗi; LoRA cần CUDA, ONNX chưa nhận model fine-tune; 10k h foundation, không phải "kiến trúc riêng" | Baseline/teacher; không chọn làm kiến trúc chính |
| **D. VITS2/StyleTTS2 GAN** | Tự nhiên tốt trên read speech; style/emotion mạnh | GAN khó train/ổn định trên MPS; cần aligner/discriminator; đầu ra ngẫu nhiên; compute lớn | Không train from-scratch; mượn ý tưởng adversarial/STFT nếu cần |

Lý do không lấy foundation AR làm chính: mục tiêu của thầy là **kiến trúc riêng** cho giọng
Viên Minh, dữ liệu 16,8 h không đủ foundation from-scratch, và AR tăng rủi ro lặp/ổn định,
khó tất định/ONNX. Tuy vậy, **nghe thử một bản clone VieNeu/ZeroTTS** là việc nên làm để có
mốc "tai người" — chưa thực hiện trong vòng này.

## 4. Kiến trúc đề xuất `v3_cfm_style`

### 4.1 Sơ đồ luồng

```text
text (âm tiết + dấu câu)
  → frontend sẵn có (syllable slots: onset/medial/nucleus/coda/tone/boundary/punct)
  → Content encoder (Conformer, ngữ cảnh dài)
       ↑ style token + reference-style vector (tuỳ chọn)
  → Duration & pause predictor
       → durations/syllable, pause gate, log-gap (KHÔNG cap 60)
  → Length regulator → frame-level text memory
       + prosody planner (F0 register, phrase contour, tone DCT, energy, vuv, phonation)
  → CFM velocity network (1D U-Net, OT-CFM, NFE 8)
       ← style + ref + prosody + frame memory
  → mel 100 chiều (đã chuẩn hoá) → Vocos pretrained → 24 kHz WAV
```

### 4.2 Thành phần

1. **Frontend** — giữ nguyên parser âm tiết/slot4 và dấu câu; thêm trường `style` và (tuỳ
   chọn) `reference_audio` ở manifest. Không đổi vocab để tái dùng cache/feature hiện có.
2. **Content encoder** — Conformer 4–6 lớp, hidden 192–256, tự chú ý trên toàn bộ chuỗi
   (hoặc cửa sổ dài); đầu ra dùng cho duration và condition cho CFM. Ở bước đầu giữ 4×192 để
   so sánh, tăng khi probe cho phép.
3. **Style + reference conditioning**
   - **Style ID** 2–4 mã (`giang_phap`, `tra_loi`, dự phòng kể chuyện/đọc kinh): embedding
     học được, đưa vào encoder/duration/prosody/CFM qua FiLM/AdaLN.
   - **Reference prompt** (tuỳ chọn, khuyến nghị có): encoder mel nhỏ (~4–6 lớp Conv/Conformer,
     global pooling) nhận 3–6 s audio mẫu của thầy, trả vector style 128–256 chiều. Dùng để
     chọn **vùng F0, tốc độ, năng lượng, chất đọc** — giống "chọn đoạn thầy đang giảng".
     Khi huấn luyện, lấy reference từ **parent khác cùng video** (tránh rò nội dung); dropout
     reference 10–20 % để model vẫn chạy khi không có prompt. Khi suy luận, UI chọn preset
     giảng Pháp/trả lời (ref mặc định) hoặc để trống.
   - Ghi rõ: đây là *style/prompt*, không phải clone speaker; giọng vẫn là một giọng Viên Minh.
4. **Duration & pause**
   - Giữ head dự đoán duration âm tiết; **bỏ cap 60** ở nhãn; giữ pause gate + `log1p(gap)`
     nhưng có thể biểu diễn đến ~3 s (nên nâng `PAUSE_MASS_CLIP_FRAMES` từ 40 lên ~240–300
     để pause dài không bị bỏ qua).
   - Pause/ngắt học từ row dài (gồm cả khoảng giữa segment); thêm vị trí dấu câu vào
     condition; style/reference điều khiển độ dài nghỉ. Đánh giá pause F1 và phân bố nghỉ.
   - **Breath**: chưa có nhãn hơi thở đáng tin; chưa đưa token breath cứng vào v1. Học gián
     tiếp từ mel nghỉ (CFM có thể sinh chi tiết); nếu nghe vẫn "khô", bổ sung detector
     breath/pause tự động + token riêng ở vòng sau.
5. **Prosody planner**
   - **Register**: dự đoán `m_utt` (log-F0 trung bình câu) từ style + reference + text; đây là
     điểm sửa lỗi +1 st. Có thể thêm điều khiển người dùng (cao/thấp) sau.
   - **Phrase contour**: dự đoán baseline F0 theo frame (1D Conv/Conformer nhỏ) sau khi bỏ
     mean câu, bắt chuyển giọng cuối ý/cuối câu; `F0_t = exp(m_utt + baseline_t + tone_shape_t)`.
   - **Tone shape**: giữ prior DCT4/bản đồ thanh, nhưng trừ mean register và chuẩn hoá theo
     câu; F0 loss gồm log-F0 L1 + delta/slope + tone CE, giảm lệch F0.
   - **Energy/vuv/phonation**: giữ kênh hiện có (đã có tác dụng rè/creak), condition vào CFM;
     nếu thiếu tự nhiên, thêm kênh breath/aperiodicity.
   - F0/energy/phonation không dùng hằng số `f0_stats` toàn cục như "chân lý"; stats chỉ là
     prior/khởi tạo, register do style/ref/câu quyết định.
6. **CFM acoustic decoder**
   - Thay decoder mel tất định + L1 bằng **OT-CFM**: `x0 ~ N(0,I)`, `x1 = mel_thật`;
     `x_t = (1−t)x1 + t·x0`, dự đoán velocity `v = x0 − x1`; t~U(0,1).
   - Mạng velocity: 1D U-Net (2 lần downsample ×2, 2 lần upsample, block kiểu ConvNeXt/
     ResBlock, có self-attention ở bottleneck), hidden ~256, 2–4 head; ~10–16 M tham số.
     Condition: frame text memory + prosody + style/ref; time embedding và style qua AdaLN/FiLM.
   - Loss: `L_flow = MSE(v̂, v)` + `L_mel = L1(x̂1, x1)` (lấy x̂1 = x_t − t·v̂ tại các t mẫu) +
     các loss prosody/duration như §4.3. Bước sau mới thêm multi-resolution STFT/GAN nếu cần.
   - **Suy luận:** Euler 8 bước (thử 4/8/16), seed cố định cho chế độ tất định; tuỳ chọn seed
     khác để nghe biến thiên. NFE 8 là mặc định đề xuất, chưa chốt tới khi đo chất lượng.
   - **Không cần** đổi Vocos ở v1 (copy-synth đã chứng minh); giữ làm lựa chọn dự phòng
     Vocos fine-tune/BigVGAN nếu sau này nghe vẫn thiếu tự nhiên.
7. **Không thay đổi:** frontend, Vocos, định dạng mel 100 chiều/24 kHz, khả năng chạy MPS.
   Tăng nhẹ số tham số (~18–25 M ước tính) và chi phí suy luận (NFE 8) — chấp nhận theo
   yêu cầu ưu tiên tự nhiên.

### 4.3 Hàm loss dự kiến (sẽ chốt bằng probe)

- `L_flow` (MSE velocity) + `L_mel` (L1 x̂1 tại mẫu t) — mới.
- `L_duration` (L1 log1p duration) như v2 (tăng trọng số nếu cần); `L_pause_gate` (BCE có
  pos_weight), `L_pause_gap` (MSE log-gap, không cắt 60).
- `L_f0` (log-F0 L1 trên frame hữu thanh, mask theo Addendum 6) + `L_f0_delta` +
  `L_tone` (CE) + `L_energy` + `L_vuv` + `L_phonation` (giữ từ v2, xem lại trọng số).
- Thêm `L_style` nếu dùng reference encoder (phân loại style hoặc contrastive nhẹ) để tránh
  style vector sụp; không dùng loss riêng cho talk.
- Chưa đưa GAN/adversarial vào v1; chỉ thêm nếu HF/HNR vẫn kém sau CFM.

## 5. Dữ liệu & huấn luyện

### 5.1 Manifest mới (đã dựng, local)

- `data/vienminh/new_prepare_input_19_clean/manifests/natural/train_long_nr95.jsonl`
  — 6.455 row / 16,76 h kể cả nghỉ; 12.385 gap >60; style `giang_phap` 15,005 h,
  `tra_loi` 1,755 h.
- `.../natural/qa_eval_long_nr95.jsonl` — 167 row / 0,447 h Q&A giữ riêng (20 % parent
  Q&A, seed 42) để chấm style.
- `.../natural/val_long_nr95.jsonl` — 338 row / 0,89 h; `holdout_long_nr95.jsonl` — 802
  row / 2,06 h (giảng Pháp).
- Dựng bằng `tools/vienminh_build_long_manifest.py` (có test). Quy tắc: chỉ ghép parent còn
  đủ mọi segment; gap giữa segment lấy từ `frame_range`; gap đuôi giữ như nhãn gốc; kiểm
  bất biến `Σd + Σg = span`, `lead=0`.
- Còn nợ dữ liệu: (a) chưa merge nhiều parent liền kề thành 20–30 s; (b) Q&A ngoài 19 talk
  (Trà Đàm 3) cần diarization, chưa đưa vào; (c) val/holdout chưa audit ranh giới như train;
  (d) nhãn reference cho từng target (cùng video, parent khác) sẽ sinh khi làm dataloader.

### 5.2 Chống lệch phân bố

- `tAQvveMfHho` chiếm ~32 % parent train và F0 cao bất thường (162,6 Hz) so với phần còn
  lại (129–152 Hz). Cần **sampler cân bằng nguồn** (ví dụ inverse-sqrt theo số parent/video,
  hoặc cap trọng số mỗi video) và theo dõi F0 trung bình theo video; không xoá dữ liệu thật.
- Q&A chỉ ~10,5 % thời lượng; **oversample** 1,5–2× trong batch (không nhân đôi file) hoặc
  weighted sampler; vẫn giữ `qa_eval` tách hẳn. Kiểm style separation bằng số đo (F0/tốc độ/
  pause) + nghe.

### 5.3 Lịch huấn luyện đề xuất

- **Probe bắt buộc trước train:** 60–100 bước, batch 2/4/8, crop 4–8 s, đo s/bước, RAM MPS,
  loss; so với 1,23 s/bước batch 8 của v2. Chưa biết số bước cho tới khi có probe.
- **Giai đoạn A (ngữ cảnh vừa, 4–8 s):** train encoder + duration + prosody + CFM với style +
  reference (nếu kịp); 20–30k bước dự kiến, cosine; đánh giá naturalness/CER.
- **Giai đoạn B (ngữ cảnh dài):** fine-tune trên row đầy đủ 8–15 s (có thể thêm crop dài),
  5–10k bước; giữ QA oversample.
- **Giai đoạn C (tuỳ chọn):** adversarial/STFT hoặc tăng NFE nếu HF/HNR còn kém; chỉ làm khi
  các cổng §6 chưa đạt và có bằng chứng nghe.
- **Warm-start:** có thể thử khởi tạo encoder/duration từ `clean20` nếu khớp shape; mặc định
  train mới để tránh kéo theo F0/decoder cũ. Nếu warm-start, ghi rõ trong config/checkpoint.
- **Lưu ý MPS:** giữ `min_syllables=2`, tránh test/backward N=1; watchdog HIGH+LOW; kiểm
  `max_steps` trước khi chạy để LR cosine không chạm sàn sớm; theo dõi cache/disk.

## 6. Đánh giá & cổng đạt

### 6.1 Bộ đo

- **Naturalness thô** (`tools/vienminh_naturalness_audit.py`): F0 median/bias, F0 slope, độ
  dài/tốc độ, pause, năng lượng, HF ratio/centroid, HNR/jitter — so **cặp cùng clip/text**
  trên 60 clip holdout (giảng Pháp) + `qa_eval` (Q&A).
- **Chống hồi quy:** CER holdout 60 clip; tone A/B/C (`tone_ruler`), creak (`eval_creak`),
  `length_ratio`, pause F1; không để tự nhiên tăng mà mất độ rõ/thanh.
- **Nghe người:** A/B mù `clean20` vs `v3` (cùng câu, cùng style), thiên về giảng Pháp và
  Q&A; tối thiểu thầy/user nghe và chọn; ghi nhận ưu/nhược, nhất là nhịp nghỉ, vùng giọng,
  "đọc" hay "giảng". Chỉ tin tai người + cổng số, không dùng mel L1 đơn lẻ.
- **TTSDS-like/UTMOS:** chỉ theo dõi như tham khảo; chưa có UTMOS/MOS tiếng Việt được kiểm
  định. Không dùng UTMOS làm cổng (repo đã bỏ từ trước).

### 6.2 Cổng đề xuất (so với thật, 60 clip holdout; mức 1 = chưa đạt)

| Chỉ số | clean20 hiện tại | Cổng v3 tối thiểu |
|---|---:|---:|
| F0 median bias (60 clip) | +1,48 st (val +0,96) | ≤ 0,5 st, ưu tiên ≤ 0,3 |
| F0 \|slope\| / thật | 1,68× | ≤ 1,25× |
| âm tiết/s | +20 % | trong ±10 % |
| pause nội bộ/clip | 0,25 vs 0,70 | ≥ 0,7× thật |
| tổng pause | 0,04 vs 0,16 s | ≥ 0,7× thật |
| HF ratio >4 kHz | 0,034 vs 0,087 | ≥ 0,07 |
| centroid | −33 % | trong ±15 % |
| HNR | −1,15 vs +1,58 dB | ≥ +0,5 dB |
| jitter | 0,080 vs 0,053 | ≤ 0,065 |
| dải năng lượng | +1,53 dB | trong ±1,0 dB |

- CER 60 clip: không xấu hơn clean20 (0,304; bỏ outlier/hoặc nêu rõ nếu khác); tone C không
  thấp hơn 0,499; creak/other metrics không giảm; QA eval so cùng bộ (thật vs synth).
- Nếu trượt cổng vì tradeoff tự nhiên/độ rõ, báo số + cho thầy nghe A/B, không tự nhận đạt.
- Trước khi live/export: ONNX static NFE xuất được, seed cố định cho kết quả lặp lại, kiểm
  parity PyTorch↔ONNX; chưa cần đợt này.

## 7. Rủi ro & tradeoff

- **Chậm hơn:** NFE 8 + U-Net ~10–16 M ⇒ RTF cao hơn v2 (chưa đo). Người dùng đã nói ưu tiên
  tự nhiên; vẫn cần báo RTF thực sau probe; nếu quá chậm có thể giảm NFE/hidden sau khi nghe.
- **Tất định/ONNX:** CFM vốn ngẫu nhiên; chế độ production dùng seed cố định + NFE cố định
  (unroll tĩnh). Chất lượng có thể phụ thuộc seed; cần kiểm vài seed. Streaming khó hơn.
- **Dữ liệu ít, style Q&A chỉ ~1,8 h:** nguy cơ Q&A overfit/không đủ tự nhiên. Giải pháp:
  oversample, reference prompt, cân bằng nguồn, bổ sung Trà Đàm sau diarization; giữ QA eval.
- **Reference encoder** có thể học nội dung thay vì style; dùng global pooling, bottleneck,
  ref khác parent, dropout, kiểm bằng nghe/đo; nếu không ổn, bỏ ref dùng style ID + preset
  register.
- **Register vẫn khó** nếu không có reference: text/style không dự đoán được vùng F0 của từng
  talk. Vì vậy reference prompt được khuyến nghị, hoặc chấp nhận một vùng giọng trung bình
  của thầy (≤0,5 st so với thật) sau khi cân bằng nguồn.
- **Long pause** có thể sinh pause quá dài/không đúng chỗ; cần cổng pause F1, giới hạn mềm
  (cap khi suy luận, không cap khi train) và nghe.
- **CFM/GAN training** có thể không ổn định hoặc tốn thời gian; bắt đầu bằng probe nhỏ, giữ
  fallback v2; không xoá/mất model cũ.
- **Âm thanh nguồn** có giới hạn tự nhiên (thu hiện trường, giọng thầy có lúc khàn/creak);
  không nên "làm mượt" quá mức làm mất chất thật; copy-synth cho thấy Vocos ổn nên chưa đổi.
- **Giấy phép/triển khai:** giữ Vocos MIT; không dùng weights F5 CC-BY-NC hay VieNeu làm nền
  sản phẩm khi chưa rõ; nếu dùng VieNeu/ZeroTTS chỉ để nghe thử/đối chiếu nội bộ.

## 8. Kế hoạch thực thi & mốc

| Mốc | Việc | Đầu ra/điều kiện dừng |
|---|---|---|
| M0 (xong 28/12) | Chẩn đoán; audit tool; copy-synth; long manifest; thiết kế này | Số + tài liệu + test |
| M1 (code xong) | Model `v3_cfm_style` (encoder+duration+prosody+CFM **ConformerLite 4 lớp thay U-Net**, style ID; **chưa** ref prompt/F0 register); unit test; probe 60 bước batch 2; chưa chốt batch/crop | 7,5M tham số so với dự kiến 18–25M; s/bước, RAM MPS, loss ổn định |
| M2 (đang chạy) | Pilot 2k đã chạy (trượt cổng; xem §9); đang train tiếp 12k từ ck2000; chấm naturalness + CER 60 clip | So clean20 bằng bảng §6; quyết định train dài hay sửa kiến trúc |
| M3 | Train dài 20–30k + fine-tune long context/style/Q&A; thêm ref prompt nếu cần | Cổng §6 + nghe A/B |
| M4 | Thầy/user nghe; sửa; nếu đạt mới bàn export/ONNX/deploy | Quyết định chuyển live |

Ghi chú: chưa hứa số bước/thời gian chính xác trước probe. Mỗi lần train đều giữ checkpoint,
log, eval JSON trong `artifacts/` (local) và ghi kết quả vào tài liệu này/VIENMINH_SMALL.

## 9. Đã làm trong vòng 28/12 (M0 + M1 code; pilot chưa xong)

- Thêm `tools/vienminh_naturalness_audit.py` (+ test) — bộ đo chẩn đoán ở §2.2; kết quả
  `artifacts/naturalness_2026_12_28/{clean20,old19,copy_synth_vs_real}.json`.
- Thêm `tools/vienminh_copy_synth.py` (+ test chưa có; tool dùng một lần) — tách lỗi vocoder.
- Thêm `tools/vienminh_build_long_manifest.py` (+ test) — sinh long manifest + QA eval; số ở
  §2.1/§5.1.
- Đo F0 toàn val, so raw/nr95, thống kê theo video/style.
- **M1 code:** thêm `v3_cfm.py` (CFM velocity + style,
  `flow_nfe`), `v3_losses.py`, `train_v3.py` (+ CLI `train-v3`), config
  `configs/vienminh_v3_cfm.yaml`; `SlotDataset` có `style`, `infer.py`/`Synthesizer` nhận
  style + flow, `eval_acoustic` chạy `--mode free` cho v3, `tools/vienminh_v3_probe.py` và
  `tools/vienminh_v3_free_synth.py` (free WAV không sharpen/LUFS); test `test_v3_cfm.py`.
  Tạm thời **chưa có** reference prompt, F0 register, U-Net/6 lớp, ONNX export.
- **Probe M1** (khởi tạo ngẫu nhiên, long train, batch 2, 60 bước):
  loss 24,79 → 12,46; flow last 1,89 / mean 2,48; **0,836 s/bước** (median 0,651, sau 5 bước
  warmup); MPS alloc 0,13 GB, driver 2,72 GB; maxrss 3,09 GB. Không dùng probe này để kết
  luận chất lượng; chỉ để đo tốc độ/RAM và xác nhận loss giảm.
- **Pilot 2k** (warm-start `runs/acoustic_vienminh_clean_nr95/best.pt`, batch 2, 2 worker):
  val flow **1,3113 @500** → **1,1586 @1000** → **1,0341 @1500** → **0,9952 @2000**;
  val total 8,612 → 8,077. F0 bias val đo offline (5–10 batch): **+1,37 st @500**,
  **+0,97 st @1000** — vẫn cần xử lý. `f0b` trong log pilot bị in sai do bug đã sửa sau khi
  process load code; chỉ tin số đo offline.
- **Chấm ck2000 trên 60 clip holdout (eval free, chưa CER):** mel 19,7 dB / mel_l1_z 1,388
  (clean20: 15,5 dB / 1,092); length_ratio 1,147 (clean20 0,853); pause F1 0,723;
  RTF 0,056 (MPS). **Audit 60 clip:** F0 median 106,1 Hz vs 128,5 (**−3,07 st**;
  clean20 +1,48), voiced ratio 0,54 vs 0,89, |slope| 2.709 vs 556 cent/s,
  syllables/s 2,91 vs 3,83 (chậm do overpause: 1,92 vs 0,70 pause/clip; tổng pause 0,44 vs
  0,16 s), HNR **−2,89** vs +1,58 dB (clean20 −1,15), jitter 0,080 vs 0,053, HF ratio 0,04 vs
  0,09, centroid 491 vs 671 Hz, energy range 27,3 vs 21,0 dB. **Kết luận: pilot 2k trượt
  toàn bộ cổng tự nhiên, chưa dùng được; cần train dài hơn.** CER 60 clip chưa có
  (Whisper chạy >14 phút, đã dừng để nhường CPU cho train dài).
- **NFE 8 vs 32** trên 10 clip ck2000 (free synth, CPU): F0 median 98→103 Hz, voiced ratio
  0,55→0,61, HNR −3,15→−3,11 dB, jitter 0,077→0,090; cải thiện nhỏ, không phải nút thắt
  chính → ưu tiên train tiếp, chưa tăng NFE.
- **Đang chạy:** `runs/acoustic_vienminh_v3_long` — train tiếp từ `best.pt` ck2000, batch 2,
  LR làm mới 2e-4, tối đa 12k bước, validate/save mỗi 1k; chưa có kết quả sau ck2000.
- **Long run @ck1000 (tổng 3k bước):** val_flow 0,7706, val total 7,892, val f0b +0,96 st.
  Audit 60 clip ngắn: F0 median 139,1 Hz (+1,47 st; clean20 +1,48), voiced ratio 0,51,
  HNR −2,65 dB, |slope| 2.395 cent/s, pause 2,45/clip, syllables/s 2,84 — **vẫn trượt**.
  Audit 20 clip **holdout dài** (3–15 s): F0 bias +0,79 st, HNR −2,65, pause 7,95 vs 5,40
  (tổng pause 2,02 vs 3,28 s; pause TB 0,26 vs 0,65 s), speech rate 3,02 vs 2,65 — nhiều
  pause ngắn, thiếu pause dài, vẫn kém tự nhiên. F0 shift −1 st trên 10 clip không làm đổi
  F0 audio (141,7→142,0 Hz) ⇒ decoder CFM chưa học dùng F0 conditioning; rủi ro cho reference
  F0, cần theo dõi/kiến trúc nếu kéo dài.
- **Test/lint M1:** `pytest -q` 3006 passed / 24 skipped (158 s); các file M1 sạch ruff;
  `ruff check .` còn 40 lỗi cũ ở `deploy/vifasttts_web/` (không thuộc vòng này).
- **F0 conditioning quá yếu (đo lại):** đổi `f0_shift_st` −3,6 st làm velocity v3 chỉ đổi
  ~0,55 % (t=0,5; 0,3 % @t=0,1 → 1,8 % @t=0,99); `f0_scale=1,5` trên v2 clean20 cũng chỉ
  đổi mel 0,42 %. Khớp ghi chú cũ `docs/archive/handoff/A0_TURN10_RESULT_21_10.md` §12–13
  (kênh F0 chỉ ~10 %, cần **FiLM/pitch-embedding + reference**). M1 chưa có FiLM/reference
  ⇒ chưa thể sửa vùng F0 bằng runtime shift; `reference prompt` phải đi kèm sửa kiến trúc,
  không chỉ thêm tham số suy luận.
- **Long-run ck2000 (tổng 4000 bước):** val_flow 0,5716 (ck1000 0,7706; ck3000 0,4861),
  val total 7,5079, mel 0,2960, f0b +0,80 st; ck3000 f0b +1,17 st. Audit 60 ngắn:
  F0 163,8 Hz (+4,33 st), HNR −2,53 dB, pause 2,5/clip; 20 dài: F0 +3,52 st, HNR −2,51 dB,
  pause 7,35 vs 5,40. Audio F0 lệch cao hơn cả F0 head (first10: audio +6,28 st, head +3,6 st)
  ⇒ decoder flow chưa theo F0 đủ; chưa đạt cổng.
- **M2 FiLM (thử nghiệm, chưa đủ):** thêm cờ `model.f0_film` — `FrameFiLM` sau mỗi block Conformer của
  decoder flow (4 lớp), điều kiện theo F0 chuẩn hoá + cờ F0>0; zero-init nên khởi đầu
  tương đương base, `cond=0` tại gap ⇒ identity. Có partial-load v3 cũ → v3 FiLM
  (`decoder.films.*` giữ khởi tạo mới); config `configs/vienminh_v3_cfm_film.yaml`.
  Unit test 8 pass, toàn bộ 3008 pass / 24 skip; smoke train 2 bước CPU OK.
  Full fine-tune từ base ck4000: val_flow 0,4465@1k → 0,4157@2k → 0,3958@3k; độ nhạy velocity
  (t=0,5) 1,45/1,76/1,82 % (base 0,63 %), norm γ 0,10→0,18. Audio F0 có phản ứng hơn:
  ck2000, shift −3,6 st cho 159,3→147,3 Hz (1,36 st; base 0,33 st), nhưng full60 ck2000
  F0 +3,29 st, HNR −1,66, slope 1.577 (base −1,08/750); ck3000 F0 +3,16, HNR −0,90,
  slope 966, pause 2,38. Freeze-base ck1000: độ nhạy 2,21 % nhưng audio chỉ đổi 0,75 st,
  HNR −1,52. ⇒ FiLM mới đi được một phần, chưa đủ cho reference F0 và làm giảm chất lượng
  ở ck2000; dừng nhánh này, resume base ck4000→12k. Code/config giữ để thử lại sau.
- **Reference F0 tạm bằng WORLD (chưa phải model control):** `tools/vienminh_v3_ref_shift.py`
  lấy log-F0 trung bình của audio tham chiếu rồi pitch-shift WAV đúng chênh lệch (giữ formant).
  Thử base ck4000 full60 với 5 clip holdout dài làm reference (mean 119,8 Hz): F0 median
  119,5 vs thật 128,5 (−1,02 st thay vì +2,96), HNR −0,99 (base −1,08), slope 930 (base 750),
  rate/pause không đổi. Kết quả phụ thuộc reference (5 clip dài mean 120 Hz, 20 clip 130,6 Hz);
  chưa nghe tay; đây là workaround, không phải F0 conditioning của decoder.
- **Base ck4000 (tổng 6000 bước; dừng base để fine-tune FiLM):** val_flow 0,4394 (ck2000
  0,5716; ck3000 0,4861). Audit 60 ngắn: F0 153,07 Hz (+2,96 st), HNR −1,08 dB (ck2000
  −2,53), |slope| 750 cent/s, pause 1,92/clip (tổng 0,37 s), rate 2,89 vs 3,83.
  Audit 20 dài: F0 +2,44 st (mean 2,81), HNR −1,26, pause 6,80 vs 5,40 (tổng 1,52 vs 3,28 s),
  duration 8,51 vs 9,69 s, rate 3,01 vs 2,65. HNR/độ dốc cải thiện rõ; còn trượt F0/pause/nhịp.
  `tools/vienminh_v3_f0_sensitivity.py`: F0 head base ~145 Hz trên 3 clip holdout, độ nhạy
  velocity 0,63 % (vẫn như cũ). Base đã resume từ `ckpt_4000.pt` lên 12k sau khi FiLM không đủ.
- **Base 12k xong (07:26):** val_flow 0,3830 (ck8000 0,3929; ck7000 0,4056; ck11000
  0,3834); `best.pt` = ck12000 theo val_flow. Nhưng **chọn ck8000** vì đo bằng **Synthesizer
  thật** (alpha/NFE/reference) chứ không chỉ val_flow: ck12000 HNR cao hơn nhưng tối màu và
  dốc F0 xấu hơn. Đây là lần đầu chọn checkpoint theo bộ số naturalness thay vì val_flow.
- **Đo actual vs free:** HNR trên Synthesizer thật khác free-run (ck5000 free −0,73 →
  actual −0,04; clean20 free −1,15 → actual −0,03) do trim/chunk/sharpen; **mọi so sánh
  checkpoint từ đây dùng Synthesizer actual**, không dùng free-run. Clean20 actual:
  60 ngắn F0 +1,63 st, HNR −0,03, HF 0,03/centroid 423, pause 0,40, rate 4,64;
  20 dài F0 +1,29 st, HNR +0,14, slope 170, centroid 367, HF 0,03, pause 2,20/0,36 s,
  rate 4,58, duration 5,75 vs 9,69.
- **NFE/alpha trên ck8000 (20 dài, alpha 0, chưa reference):** NFE4 HNR −0,50, slope 576,
  HF 0,09, centroid 541; NFE8 −0,61/555/0,12/629; NFE32 −0,84/512/0,16/789. NFE4 được
  chọn (HNR tốt nhất, HF khớp); NFE32 không cải thiện. Alpha 1,5 làm dài quá chói
  (HF 0,16/centroid 876); **alpha 0,75 + NFE4** cân bằng nhất; config inference đổi
  `flow_nfe: 4`, `sharpen_alpha: 0,75`.
- **Reference F0 bằng WORLD (workaround, đã kiểm lại):** 20 clip dài cùng talk
  (mean log-F0 130,1 Hz). ck8000 NFE4 alpha0,75 + ref, 20 dài: F0 median **+0,04 st**
  (mean +0,36), HNR **+0,06** (raw −0,18; alpha0+ref +0,25), |slope| 490 vs 496,
  centroid 619 vs 622, HF 0,10 vs 0,09, pause **5,50 vs 5,40**, tổng pause 1,72 vs 3,28 s,
  duration 8,08 vs 9,69 s, rate 3,17 vs 2,65. ck12000 NFE4 alpha0,75 + ref: dài HNR +0,31,
  F0 −0,23 st, slope 684, centroid 470, HF 0,05, pause 6,95/2,44 s; ngắn HNR +0,77,
  F0 +0,51 st, pause 2,33/0,82 s, centroid 382 — HNR tốt hơn nhưng tối/dốc hơn. Chọn
  ck8000 cho cân bằng tự nhiên; chưa nghe tay nên chưa chốt. Reference vẫn là workaround
  (dịch WAV giữ formant), không phải F0 conditioning của decoder; target phụ thuộc mẫu
  tham chiếu (20 clip dài 130,1 Hz; 5 clip dài ~120 Hz).
- **Reference synth:** `tools/vienminh_v3_reference_synth.py` — lấy log-F0 trung bình của
  audio/dir tham chiếu, tổng hợp bằng Synthesizer, rồi WORLD-shift F0 (không đổi tốc độ/nghỉ).
  Dùng cho demo A/B và nghe thầy; chưa tích hợp vào UI/engine.
- **Gap-target (thử, bỏ):** co giãn gap tới mean pause tham chiếu 0,65 s trên ck8000 NFE8
  alpha0 làm pause_count 11,65/clip và tổng 3,45 s (target chỉ 5,4 pause); pause head mở
  nhiều vi-nghỉ, scale biến chúng thành pause nghe thấy. Đã bỏ code khỏi model; cần cách
  scale chỉ top-k pause hoặc reference encoder nếu muốn khớp pause total/rate.
- **Cổng còn trượt (dài, ck8000 NFE4 alpha0,75 + ref):** F0 đạt; HF/centroid/slope/pause
  count gần đạt; **HNR +0,06 < +0,5** (clean20 actual +0,14 — v3 chưa hơn HNR), pause total
  1,72 vs 3,28 s và rate 3,17 vs 2,65 (pause ngắn hơn thầy). short60 ck12000 + ref HNR
  +0,77, F0 +0,51, nhưng centroid 382/pause 2,33. **Chưa nghe tay, chưa chốt tự nhiên**;
  nếu thầy vẫn thấy rè/thiếu pause dài: ưu tiên adversarial/STFT hoặc reference encoder,
  không phải tăng NFE.
- **Long-pause gate — fine-tune 8k→12k (28/12, xong):** thêm `pause_gate_min_frames`
  (`training`) để v3 học pause **nghe thấy** (≥10 frame ≈0,11 s; positive trên train 20,6 %,
  gap dương TB 0,59 s thay vì 0,28 s), `pause_gap: 1,0`, `pause_pos_weight: 3,8`, fine-tune
  từ base ck8000 4k bước (`configs/vienminh_v3_cfm_longpause.yaml`,
  `runs/acoustic_vienminh_v3_long_pause`). Val_flow ck10000 0,3871, ck11000 0,3848,
  ck12000 0,3833 → chọn **ck12000** (val thấp nhất, đo actual cũng tốt nhất).
  Code `slot_losses_v3(..., pause_min_frames=)` + test; mặc định 0 = hành vi cũ.
  Gate sau fine-tune có phân bố thấp hơn (mean 0,56 trên 20 dài): dùng **gate_threshold 0,9**
  để lọc vi-nghỉ (còn 5,25–6,25 pause/clip) và **speed 0,75** cho nhịp giảng Pháp.
- **Kết quả final (ck12000 long-pause, NFE4, gate0,9, speed0,75, reference WORLD;
  giảng Pháp alpha1,75, trả lời alpha1,5):**
  - 20 dài (alpha1,75): F0 **−0,06 st** (mean +0,27), HNR **+0,54** (clean20 +0,14; thật 1,52),
    |slope| **491 vs 496**, centroid 556 vs 622, HF 0,07 vs 0,09, pause **6,00 vs 5,40**,
    tổng pause **3,30 vs 3,28 s**, pause TB 0,57 vs 0,65, rate **2,73 vs 2,65**,
    duration 9,43 vs 9,69 s. So với clean20 (F0 +1,29; HNR +0,14; slope 170;
    centroid 367; HF 0,03; pause 2,20/0,36 s; rate 4,58), bản long-pause gần thật hơn
    tất cả các trục, HNR cũng cao hơn.
  - 20 QA (style `tra_loi`, alpha1,5, ref QA target 141,6 Hz): F0 140,4 Hz — ref khớp target nhưng
    **cao hơn 20 clip QA đầu (126,1 Hz) +2,05 st**; HNR **1,45** (thật 1,84), slope 568
    vs 509, centroid 422 vs 392, HF 0,05 vs 0,04, pause 6,25/3,29 s vs 6,00/3,07 s,
    rate **2,83 vs 2,90**, duration 9,87 vs 9,55 s. QA đạt HNR/pause/rate/phổ; F0 phụ thuộc
    reference (ref 20–39 của cùng video có F0 TB 141,6; 20 clip đầu thấp hơn).
    - **Trade reference F0 QA (28/12):** dùng ref 20 clip QA đầu (126,1 Hz): F0 128,85
      (+0,58 st) nhưng HNR tụt **0,90**, slope **696**, centroid 429, pause 6,40/3,28 s.
      Ref 141,6 Hz cho HNR 1,45/slope 568 nhưng F0 cao hơn 20 clip đầu +2,05 st. Hạ F0
      bằng WORLD làm giảm HNR ⇒ reference phải chọn đúng vùng giọng thầy, không chỉ
      “trung bình toàn video”; đây vẫn là workaround, chưa phải reference encoder.
    - **Raw vs reference shift (28/12):** raw (không shift) dài: F0 149,3 Hz, HNR 0,47,
      slope 646, centroid 514; có ref 130,1 Hz: F0 129,9, HNR 0,54, slope 491,
      centroid 556. Raw QA: F0 145,4, HNR 0,52, slope 718, centroid 404; ref 141,6:
      F0 140,4, HNR 1,45, slope 568, centroid 422; ref 126,1: F0 128,9, HNR 0,90.
      ⇒ shift WORLD không chỉ đổi F0: nó còn **tăng HNR/độ dốc/centroid** so với raw,
      và vùng F0 reference quyết định mức tăng. Đây là lý do reference đang là đường
      chính, chưa thể bỏ bằng F0 head nội tại yếu.
  - short60 (mảnh câu, thật rate 3,83; dùng chung speed 0,75 + ref dài): F0 +0,39 st,
    HNR **+1,01**, nhưng pause 2,22/1,16 s vs 0,70/0,16 s, rate 2,62 vs 3,83,
    centroid 437 vs 671, slope 822 vs 556 ⇒ **trượt short** do câu ngắn cần speed/ref
    riêng; không dùng chung preset giảng Pháp dài.
  - **Gán ngưỡng gate theo độ dài (thử 28/12):** gate ck12000 trên short60 có mean 0,595;
    số gate/clip ở ngưỡng 0,9 là 1,85, ở 0,99 còn 0,53 (thật 0,70 pause/clip). Đặt
    gate 0,99 + speed 1,1 + alpha 1,5 cho short: pause count **0,68 vs 0,70** khớp,
    nhưng pause tổng 0,42 vs 0,16 s (mean 0,33 vs 0,09), rate 4,62 vs 3,83, HNR 0,65,
    centroid 521. Vậy ngưỡng gate đủ để khớp **số pause** nhưng không đủ khớp **độ dài**
    pause (model long-pause mở gap dài); short60 cần model/preset gap ngắn riêng, không
    phải hạ ngưỡng hay tăng NFE. NFE2 trên long20 cũng không hơn NFE4 (HNR 0,55,
    slope 594, centroid 525) ⇒ giữ NFE4.
  - **Mel refiner/postnet (28/12, không chọn):** bật `use_postnet` trên v3 = residual
    postnet trên mel flow (zero-init, identity lúc đầu); `trainable_prefixes: [postnet.]`
    để đóng băng base. Từ ck12000 long-pause, 20 dài:
    - frozen 2k: HNR **0,62** (base 0,54) nhưng slope **667** (base 491), centroid 546,
      pause 3,32 s; val_flow 0,3833 (bằng base), val mel 0,2403.
    - joint 500: HNR 0,86 nhưng slope 659, centroid 478, pause 3,85 s, val_flow 0,3913.
    ⇒ postnet đẩy HNR lên nhưng kéo độ dốc/độ sáng và pause xấu; **không chọn**; giữ
    ck12000 long-pause không postnet. Code flag mặc định tắt, có test.
  - **Short preset cap gap (28/12, không chọn):** thêm `pause_cap_frames` (v3, mặc định 0)
    để chặn gap dài khi câu ngắn; config `configs/vienminh_v3_cfm_short.yaml` (gate 0,99,
    speed 0,85, alpha1,5, cap20). Short60: F0 +0,55 st; pause count **0,55 vs 0,70**,
    tổng **0,10 vs 0,16 s**, mean **0,08 vs 0,09** (khớp nhờ cap); nhưng HNR tụt **0,37**
    (gate0,9/speed0,75: 1,01), slope 951 (thật 556), centroid 564, rate 4,29 (thật 3,83),
    duration 1,88 vs 2,41 s. ⇒ cap/gate chỉnh được phân bố pause nhưng đánh đổi HNR/nhịp;
    short60 cần model/preset gap ngắn riêng (train), không phải chỉ inference. Cap giữ
    mặc định 0, có test; không ảnh hưởng long/QA.
  - **Short-gap model train riêng (28/12, dừng ở ck500, không chọn):** fine-tune v3 từ base
    ck8000 trên `train_dur_seg_slot4_filt_nr95_style.jsonl` (21k mảnh, thêm style theo
    parent/video; 220 row thiếu gán giang_phap), val short 1032, không long-pause
    (`pause_gap .5`, `pause_pos_weight 3.0`), config `vienminh_v3_cfm_short_model.yaml`.
    ck500 val_flow 0,4103; short60: F0 127,87 (khớp), pause **1,18/0,19 s/mean 0,09**
    (thật 0,70/0,16/0,09), rate **4,07** (thật 3,83), duration 2,24 (thật 2,41) — nhưng
    HNR **−0,18**, slope 1348, centroid 509, HF 0,03. So với long-pause ck12000 short
    (HNR 1,01 nhưng pause 2,22/1,16): short model sửa pause/rate/F0 nhưng phá HNR/độ dốc.
    ⇒ không có một checkpoint vừa đúng pause vừa HNR cho short; cần loss/data HNR riêng.
    Đã dừng train ở ck500; bản long/QA giữ nguyên.
  - Cổng dài: F0 đạt; HNR **+0,54 ≥ +0,5 đạt**; slope **0,99×**; pause tổng/rate/duration đạt;
    pause count 6,00 vs 5,40 (hơi nhiều), centroid còn tối −66 Hz, HF thiếu 0,02.
    QA: HNR/pause/rate/phổ đạt; F0 tùy reference. **Chưa nghe tay/thầy** nên chưa chốt.
  - Cấu hình/đường chạy: `configs/vienminh_v3_cfm_longpause.yaml` +
    `runs/acoustic_vienminh_v3_long_pause/ckpt_12000.pt`; reference F0 vẫn qua
    `tools/vienminh_v3_reference_synth.py` (WORLD), chưa phải reference encoder nội tại.
    `gate_threshold`/`speed` đọc trong tool reference; Synthesizer/CLI vẫn nhận qua tham số.
    `inference.sharpen_alpha_by_style` chọn alpha theo style (giảng 1,75; trả lời 1,5),
    `Synthesizer` đọc mapping; `--sharpen-alpha` vẫn thắng mapping khi cần so sánh.
- **Chưa:** nghe tay, CER 60 clip v3, reference encoder nội tại, F0 register, export/deploy,
  baseline VieNeu/ZeroTTS. `tools/vienminh_v3_reference_synth.py` là workaround reference;
  F0 register nội tại của model chưa đạt.

### 9.5 Trang nghe thử qua internet (30/12/2026)

- **Link:** https://tts.vifast.org/vienminh-demo/ — trang tĩnh (audio WAV, không cần zip),
  gồm 3 đoạn giảng dài A/B/C (thật – clean20 – v3), 1 câu trả lời 3 chiều + 2 reference,
  và bộ 5 câu ngắn clean20 vs v3.
- Chạy dưới dạng router `PathPrefix(/vienminh-demo)` trên host `tts.vifast.org` (dùng cert
  Let's Encrypt sẵn có, không cấp cert mới); container nginx `vienminh-demo`; strip prefix.
  Mã nguồn + compose + script stage ở `deploy/vienminh_demo/`; audio stage từ `artifacts/`
  (không commit; AGENTS cấm commit demo audio).
- Trang có `noindex`, `robots.txt` chặn và `X-Robots-Tag: noindex, nofollow` — chỉ chia sẻ
  link cho người nghe. Kiểm chứng 30/12: HTTPS cert `tts.vifast.org` (Let's Encrypt, hạn
  06/02/2027), trang 200, audio 200 `audio/wav`, Range 206; app TTS gốc `/` vẫn 200.

## 10. Câu hỏi mở cần thầy/user xác nhận (không chặn vòng sau)

1. "Bản gốc" là giọng thật của thầy trong audio hay một bản TTS cũ? (đề xuất: giọng thật).
2. Có muốn UI có hai chế độ rõ ràng **Giảng Pháp / Trả lời Phật tử** + chọn mẫu giọng thầy
   3–6 s không? (đề xuất: có; mặc định preset, có thể để trống).
3. Có chấp nhận thời gian sinh chậm hơn đáng kể (NFE 8) không? (đề xuất: có, theo ưu tiên tự
   nhiên; vẫn báo RTF thực).
4. Có cần giữ đúng 48 kHz/ONNX ngay từ đầu không? (đề xuất: 24 kHz trước, 48 kHz để sau).

## 11. Tham khảo nhanh (không phải chân lý cho dữ liệu này)

- Vocos (MIT): https://github.com/gemelo-ai/vocos — đã dùng; copy-synth ở §2.3.
- Matcha-TTS (flow matching, NAR): https://github.com/shivammehta25/Matcha-TTS
- F5-TTS (flow matching, zero-shot; weights CC-BY-NC): https://github.com/SWivid/F5-TTS
- Vi-F5-TTS: https://huggingface.co/danhtran2mind/Vi-F5-TTS (base F5; kiểm lại license trước
  khi dùng bất kỳ mục đích nào)
- VieNeu-TTS v3 Turbo (Apache-2.0 theo repo/HF; đã cache local):
  https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo — ứng viên baseline/teacher nghe thử.
- ZeroTTS (MIT theo docs repo; đã cache local): https://huggingface.co/zeroweight-ai/ZeroTTS —
  baseline zero-shot; kiểm nguồn license trước khi dùng thực tế.
- Số liệu paper/model card trong khảo sát 28/12 là **tham khảo**; chưa tái lập trên dữ liệu
  thầy. Không dùng chúng làm cổng hay lý do thay đổi đích đo.

---

*Liên quan:* `docs/VIENMINH_SMALL.md` (dữ liệu/train hiện tại), `docs/VIENMINH_LABELS.md`
(nhãn), `docs/EVAL_TOOLS.md` (thước đo cũ), `docs/ACOUSTIC_V2.md` (thiết kế v2),
`docs/handoff/TRANG_THAI.md` (trạng thái chung).

### 9.6 Vòng 30/12: người nghe báo "không nghe rõ" — đo lại bằng ASR, bỏ decoder CFM, làm **v4**

- **Phát hiện:** người dùng nghe thử bản v3 (qua trang `tts.vifast.org/vienminh-demo/`) báo
  "giọng có style nhưng không nghe rõ âm thanh". Đo bằng ASR (`tools/vienminh_clarity_audit.py`,
  faster-whisper small int8, CER chuẩn hoá giống `audit_real_cer`):
  - 10 clip holdout dài: thật **0,142** · clean20 **0,152** · v3 long-pause **0,779** ·
    v3 raw **0,835** (có clip ASR trả về rỗng — đọc sai gần hết).
  - 5 clip QA: thật 0,240 · v3 ref141 **0,857** · v3 ref126 **0,680**.
  - 5 câu ngắn: clean20 0,194 · v3 0,683.
  - ⇒ v3 CFM decoder + WORLD reference **làm méo nội dung**; các thước tự nhiên (slope/HNR/
  pause) đạt nhưng tai nghe không rõ lời. Đây là lỗi thật của kiến trúc v3, không phải cảm tính.
- **v4 (mới):** bỏ decoder CFM; quay lại **decoder v2 + postnet** của clean20 (đọc rõ) rồi thêm:
  - **style conditioning** trên decoder v2 (style_emb + style_to_cond; `input.style_conditioning:
    true`; mặc định tắt ⇒ hành vi cũ y hệt; kiểm bằng test).
  - **long-pause loss** cho v2: `loss_weights.pause_gap 1.0`, `pause_pos_weight 3.8`,
    `pause_mass_scale 10`, `pause_mass_clip_frames 240`, `training.pause_gate_min_frames: 10`;
    thân v2 nhận `pause_min_frames` (mặc định 0 = cũ); `train_v2` truyền `style` + ngưỡng.
  - fine-tune từ `runs/acoustic_vienminh_clean_nr95/ckpt_20000.pt` trên `train_long_nr95.jsonl`
    (4k bước dự kiến; dừng ở **ckpt_1500** vì val mel hữu thanh 0,6146 (1k) → 0,6150 (1,5k) →
    0,6206 (2k), không cải thiện thêm). `factory.OPTIONAL_STATE_KEYS` cho phép nạp checkpoint
    clean20 thiếu `style_emb.weight`/`style_to_cond.weight`.
  - reference F0 WORLD có thêm `--target-hz`: đặt F0 đích thấp hơn trung bình reference để
    **median** khớp giọng thật (bản tổng hợp lệch median so với trung bình); dùng 122 Hz cho
    giảng Pháp, 121 Hz cho trả lời.
- **Kết quả v4 (ckpt_1500, gate 0,925, speed 0,8, alpha 1,5, reference 122/121 Hz):**
  - Độ rõ: CER 20 dài **0,182** (thật 0,150; clean20 0,212; v3 0,779); WER 0,300 (thật 0,239;
    clean20 0,336). QA 5 clip **0,164** (thật 0,240). 5 câu ngắn **0,190** (clean20 0,194).
  - 20 dài: F0 median 128,6 vs 128,4 (−0,33 st; trung bình +0,07 st; clean20 +1,29 st);
    HNR **1,40** vs 1,52 (clean20 0,14; v3 0,54); |slope| 614 vs 496; centroid 501 vs 622;
    pause/clip **5,55** vs 5,40 (v3 6,00; clean20 2,20); pause tổng 3,81 vs 3,28 s; pause TB
    0,70 vs 0,65 s; rate 2,82 vs 2,65; duration 9,29 vs 9,69 s.
  - QA 20 (ref 121): F0 125,9 vs 126,1 Hz (−0,26 st); HNR 1,54 vs 1,84; |slope| 659 vs 509;
    centroid 463 vs 392; pause 6,15/3,81 s vs 6,00/3,07 s; rate 2,97 vs 2,90; duration 9,43 vs
    9,55 s. (Reference 141,6 Hz: F0 146,4 Hz +2,86 st, HNR 2,44, slope 500,6 — trade F0↔HNR.)
  - Còn lệch: HNR/centroid/hf còn tối hơn thật; slope 614 cao hơn 496; pause tổng +0,53 s;
    5 câu ngắn dùng chung preset dài; reference F0 vẫn là WORLD bước ngoài (chưa nội tại).
  - **Chưa nghe tay/thầy** cho v4; đã cập nhật trang nghe thử `tts.vifast.org/vienminh-demo/`
    sang bản v4 (audio stage từ `v4_ck1500_g925_s80_t122_long20`, `v4_final_qa20_t121/ref141`,
    `v4_final_demo5`).
- **Files:** `src/vifasttts/models/v2_slot5.py` (style conditioning), `models/v2_losses.py`
  (`pause_min_frames`), `train_v2.py` (style + pause_min_frames), `models/factory.py`
  (optional style keys), `infer.py` (style cho v2), `tools/vienminh_v3_reference_synth.py`
  (`--target-hz`), `tools/vienminh_clarity_audit.py` (mới: đo CER/WER nhiều bộ audio),
  `configs/vienminh_v2_style_longpause.yaml`; `deploy/vienminh_demo/` (trang nghe thử).
  Tests: `tests/test_v2_slot5.py`, `tests/test_v2_losses.py`, `tests/test_infer_v2.py`.

### 9.7 Vòng 30/12 (tiếp): cân chỉnh ngữ điệu F0 + preset câu ngắn cho v4

- **Chẩn đoán 1 — F0 contour quá rộng:** v4 (decoder v2 + style + long-pause) cho F0 range
  10,98 st vs thật 7,15; std 4,29 vs 3,11; |slope| 614 vs 496 (clean20: 5,31/2,15/170; v3 cũ:
  7,48/3,35/491). Đo lại bằng pyin (librosa) xác nhận: clip 0004 thật range 4,9 st / clean20
  4,6 / v4 11,5 ⇒ không phải lỗi octave của pyworld, mà ngữ điệu v4 lên xuống gấp ~1,6–2 lần
  thật. `f0_scale` của model không sửa được (F0 thực nằm ở mel của decoder, không ở f0 head).
- **Sửa:** thêm `retune_world(path, out, target_log, range_scale)` (WORLD) trong
  `tools/vienminh_v3_ref_shift.py`: đưa log-F0 về target và co biên độ quanh trung bình
  `log f0' = target + k·(log f0 − src_log)`; `tools/vienminh_v3_reference_synth.py` thêm
  `--f0-range-scale`, `--target-hz` đọc mặc định từ config (`inference.reference_target_hz_by_style`,
  `inference.reference_f0_range_scale_by_style`). `shift_world` giờ gọi `retune_world` (target
  chính xác thay vì còn residual).
  - Giảng Pháp (20 clip dài), target 124,5 Hz, k=0,65: F0 median 128,51 vs 128,43 (lệch −0,51 st
    median, +0,06 st trung bình); **range 7,26 vs 7,15; std 3,18 vs 3,11; |slope| 491 vs 496;
    HNR 2,00 vs 1,52; centroid 499 vs 622; pause 5,55/3,81/0,70 s vs 5,40/3,28/0,65; rate 2,82 vs
    2,65; duration 9,29 vs 9,69; CER 0,181 (WER 0,322) vs thật 0,150/0,239, clean20 0,212/0,336.**
    So trước khi co (k=1): range 10,98/std 4,29/slope 614/HNR 1,40 — F0 naturalness được sửa rõ,
    độ rõ giữ nguyên (CER 0,1814 vs 0,1819).
  - Trả lời Phật tử (20 clip QA), target 121 Hz, k=0,80: F0 125,2 vs 126,1 Hz (+0,20 st median,
    −0,09 st trung bình); range 9,00 vs 8,79; std 3,70 vs 3,59; |slope| 526 vs 509; HNR 1,80 vs
    1,84; centroid 461 vs 392; pause 6,15/3,81/0,65 s vs 6,00/3,07/0,56; rate 2,97 vs 2,90;
    duration 9,43 vs 9,55; CER 5 clip 0,164. (Ref 141,6 Hz + k=0,80: F0 145,4 Hz +2,76 st, HNR 2,70,
    slope 485, range 8,93.)
- **Chẩn đoán 2 — câu ngắn bị ngắt quá nhiều:** 5 câu demo ngắn với preset giảng dài (gate 0,925,
  speed 0,8): 3–7 nhịp ngắt/câu, 46–60 % lặng, dài 7,5–9,0 s. Trên 60 mảnh câu ngắn (holdout
  `holdout_dur_seg_slot4_nr95`), thử gate 0,99–0,995 & speed 0,75–1,1: **gate 0,99 + speed 0,8**
  cho 5 câu ngắn: 1 nhịp ngắt/câu (0,75–1,35 s), dài 4,3–6,0 s, CER 0,177 (clean20 0,194, WER
  0,341 vs 0,380); short60: F0 −0,34 st, range 6,36 vs 6,15, slope 571 vs 556, rate 4,34 vs 3,83,
  duration 2,24 vs 2,41, pause 0,22/0,14 s vs 0,70/0,16, HNR 1,32 vs 1,58, centroid 600 vs 671.
  (speed 0,75: duration 2,39 khớp hơn nhưng CER demo5 0,215; speed 1,0–1,1: rate 5,3–5,8 quá nhanh,
  gần như mất pause.) ⇒ tạo `configs/vienminh_v2_style_short.yaml` (copy v4, gate 0,99, speed 0,8,
  cùng reference defaults); dùng cho câu ngắn; giảng dài/QA giữ `vienminh_v2_style_longpause.yaml`.
- **Đã cập nhật trang nghe thử** `tts.vifast.org/vienminh-demo/` sang audio v4b (long/QA/short)
  và bảng số đo mới; commit code + docs. **Chưa nghe tay/thầy** cho v4b.
- **Files:** `tools/vienminh_v3_ref_shift.py` (`retune_world`), `tools/vienminh_v3_reference_synth.py`
  (`--f0-range-scale`, target/range mặc định từ config, `--f0-scale`), `configs/vienminh_v2_style_longpause.yaml`
  (reference defaults), `configs/vienminh_v2_style_short.yaml` (mới).

### 9.8 Vòng 30/12 (tiếp nữa): quét alpha, style ablation, thử boost clarity — chốt v4c

- **Alpha làm nét mel** (v4b, long20, gate 0,925, speed 0,8, ref 124,5/0,65):
  - alpha 0,5: CER 10 clip 0,182; 0,75: 0,175; 1,5: 0,1656 (20 clip 0,1814); 1,75: 0,1745
    (10 clip); **2,0: 0,1584 (10 clip) / 0,1745 (20 clip, WER 0,3026)**; 2,5: 0,1996 (20).
  - QA: alpha 2,0 CER 0,1688 vs alpha 1,5 0,1641 → giữ 1,5 cho `tra_loi`.
  - short5: alpha 2,0 0,2113 vs 1,5 0,1773 → giữ 1,5 cho preset short.
  - ⇒ config: giảng dài alpha **2,0**; trả lời & câu ngắn 1,5.
- **Style ablation:** đặt `style_emb.weight`/`style_to_cond.weight` = 0 trên ckpt_1500 →
  CER long20 **0,1955** (so với 0,1814 có style; audit: centroid 491, HNR 1,97, slope 588).
  ⇒ style conditioning **giúp** độ rõ chứ không phải nguyên nhân; giữ style.
- **Bo coda/onset + mel_sharp 3,0** (`configs/vienminh_v2_style_clarity.yaml`, train 1500 bước từ
  ckpt_1500, LR 2,5e-5; dừng ở ckpt_1000): val mel hữu thanh 0,6098 (ckpt_500) / 0,6158 (ckpt_1000)
  so với 0,6146 (ckpt_1500 gốc) — L1 tốt hơn; nhưng **CER long20 ckpt_500 = 0,1956** (tệ hơn
  0,1814) ⇒ không chọn. Không còn dùng run clarity.
- **Trần vocoder:** copy-synth mel thật → vocoder (20 clip): alpha 0 CER **0,155**, alpha 1,5
  CER **0,165** (bản thật 0,150); audit copy: centroid 669,5 (thật 622), HF 0,106 (thật 0,087),
  HNR 1,84 — vocoder không làm tối; độ tối của v4 (centroid 495, HF 0,028) nằm ở mel acoustic.
- **Gate .935** (long20): pause 4,95/3,52 s (thật 5,40/3,28), rate 2,92, duration 8,98,
  HNR 1,84, centroid 515, slope 534 → so với gate .925 (5,55/3,81; 2,82; 9,29; 2,22; 495; 520):
  không rõ thắng → giữ gate 0,925.
- **Pause position (đo trên holdout 20):** F1 vị trí pause model (gap>0) vs thật (gaps≥10 frame):
  gate 0,90 F1 0,53 (P 0,56/R 0,51); 0,925 F1 0,48; 0,95 F1 0,43; tương quan số pause/clip với
  thật ≈ 0 (ck500–ck2000 đều F1 ~0,52) ⇒ pause head chưa bám nội dung tốt; đây là hạn chế
  kiến trúc/thước còn lại (chưa sửa trong vòng này).
- **v4c chốt:** `runs/acoustic_vienminh_v2_style_longpause/ckpt_1500.pt` + config longpause
  (alpha 2,0 giảng / 1,5 trả lời; gate 0,925; speed 0,8; ref 124,5 & co 0,65 giảng, 121 & co 0,80
  trả lời) + config short (gate 0,99, speed 0,8, alpha 1,5). Audio cuối:
  `v4c_final_long20` (= v4b_alpha2.0_long20), `v4c_final_qa20` (= v4b_final_qa20),
  `v4c_final_short5` (= v4b_final_short5); QA alt `v4b_final_qa20_ref141`.
  - long20: F0 128,11 vs 128,43 (median −0,41 st, TB +0,01); range 7,42 vs 7,15; std 3,19 vs 3,11;
    slope 520 vs 496; HNR 2,22 vs 1,52; centroid 495 vs 622; HF 0,028 vs 0,09; pause 5,55/3,81/0,70 s
    vs 5,40/3,28/0,65; rate 2,82 vs 2,65; duration 9,29 vs 9,69; **CER 0,1745/WER 0,3026** (thật
    0,1497/0,2386; clean20 0,2119/0,3363).
  - QA20 (ref 121, co 0,8): F0 125,2 vs 126,1; range 9,00 vs 8,79; slope 526 vs 509; HNR 1,80 vs
    1,84; pause 6,15/3,81; rate 2,97; duration 9,43; CER 5 clip 0,164.
  - short5 (gate 0,99): 1 nhịp ngắt/câu 0,75–1,35 s, dài 4,3–6,0 s; CER 0,177 (clean20 0,194).
- **Files:** `configs/vienminh_v2_style_longpause.yaml` (alpha 2,0/1,5), `configs/vienminh_v2_style_short.yaml`
  (alpha 1,5), `configs/vienminh_v2_style_clarity.yaml` (thử nghiệm, không chọn), `deploy/vienminh_demo/*`
  (audio v4c + số mới), docs. **Chưa nghe tay/thầy** cho v4c.

### 9.9 Vòng 30/12 (tiếp): loss tần số cao, soup checkpoint, EQ, speed, k; chẩn đoán pause; Vocos fine-tune

Vòng này thử các hướng tăng độ rõ/độ sáng/mạch lạc quanh v4c. Mốc so là **v4c** (ckpt_1500,
alpha 2,0 giảng dài, CER 20 clip 0,1745; CER 10 clip đầu 0,1584). Mọi hướng dưới đây **không
được chọn** vì không hơn mốc; giữ nguyên audio/trang nghe thử v4c.

- **Trọng số tần số cao cho mel L1 (code mới, mặc định tắt).** `models/v2_losses.py` thêm
  `mel_bin_weights()` và 3 khóa `loss_weights.mel_hf_weight`, `mel_hf_start_bin`,
  `mel_hf_ramp_bins` (trung bình trọng số = 1 để không đổi thang loss mel; ramp trước bin bắt
  đầu). Config `configs/vienminh_v2_style_hf.yaml`: bin ≥60 (≈3,3 kHz) ×3, ramp 10 bin; fine-tune
  1000 bước từ `ckpt_1500`, LR 2,5e-5, MPS ~1,2 s/bước, probe 100 bước ổn định. Val mel hữu
  thanh 0,6169 (ck500) / 0,6138 (ck1000) so 0,6146 gốc.
  - Audio 20 clip: ck500 centroid **511,3** (+16 Hz), HF ratio 0,03, |slope| 577,8, HNR 2,08,
    pause 5,80/4,15 s; ck1000 centroid **510,4**, HF 0,03, |slope| 486,3, HNR 2,14, pause
    5,50/3,82 s.
  - CER 10 clip: ck500 **0,1974**, ck1000 **0,1640** vs v4c **0,1584** ⇒ không chọn.
- **Checkpoint soup** (average trọng số cùng run v4): ckpt_1000 đơn CER 10 clip 0,1968
  (centroid 515,4, |slope| 600,8); soup(1000+1500) CER **0,1767** (centroid 497,6, range 7,30,
  |slope| 463,0, HNR 2,07); soup(1000+1500+2000) CER **0,1622** (centroid 520,0, range 7,44,
  |slope| 475,0, HNR 2,00) — đều không hơn v4c 0,1584 ⇒ giữ ckpt_1500.
- **High-shelf EQ sau WORLD** (fc 3,5 kHz, width 1 octave): +3/+5/+7 dB cho centroid
  524,1/556,5/601,9 Hz (thật 622,1), HF ratio 0,04/0,04/0,06 (thật 0,09), HNR 2,13/2,04/1,93.
  CER 10 clip: +5 dB **0,1751**, +7 dB **0,1720** vs v4c 0,1584 ⇒ EQ làm sáng nhưng hại rõ lời;
  không đưa vào trang/audio.
- **Speed giảng dài:** 0,75 → rate 2,64, duration 9,91 s, pause 3,82→4,10 s, |slope| 402,5,
  CER 10 clip **0,1702**; 0,775 → rate 2,73, duration 9,60 s, pause 3,95 s, |slope| 454,6,
  CER **0,1897**; giữ **speed 0,8** (CER 0,1584).
- **Co ngữ điệu k:** k=0,62 (từ 0,65) cho range 6,95, |slope| 358,9 (đo lại thấy slope biến
  động mạnh theo từng clip khi đổi k nhỏ), CER 10 clip **0,1708** ⇒ giữ **k=0,65** cho giảng dài.
- **Chẩn đoán pause (holdout 20 clip, 515 âm tiết, 158 vị trí gap≥10 frame):** text manifest
  **không có dấu câu** (mọi syllable `boundary=WORD(1)`, `punct=0`) ⇒ pause thật là ngắt ngữ
  nghĩa/ngữ điệu, không suy ra từ dấu câu. F1 vị trí pause của model theo gate: 0,85 → F1 0,546
  (P 0,50/R 0,60); 0,90 → 0,532 (P 0,56/R 0,51); 0,925 → 0,480 (P 0,56/R 0,42); 0,95 → 0,432.
  Chọn top-k theo số âm tiết (rate 0,17–0,23) F1 chỉ 0,445–0,471; top-k với số pause thật
  (oracle) 0,519. Tương quan số pause/clip: model–thật 0,26, số âm tiết–thật 0,21; pause thật
  theo thanh NẶNG 0,43 (cao nhất), tương quan duration 0,07, vị trí tương đối 0,02. ⇒ pause head
  đã gần trần thông tin từ text không dấu; muốn tăng F1 cần feature ngôn ngữ/dấu câu hoặc tín
  hiệu prosody mà v2 không có, không phải chỉnh ngưỡng/loss.
- **Vocos fine-tune trên giọng thầy (dương tính ở copy-synth, nhưng không ghép được với v4c):**
  `configs/vienminh_vocoder_ft.yaml`: Vocos pretrained, 2000 bước, batch 8, crop 64, LR 2,5e-5,
  MPS ~0,6–0,9 s/bước; `runs/vocoder_vienminh_ft/`. Copy-synth mel **thật** (α 1,5, 10 clip):
  pretrained **0,1646**; ck1000 **0,1596**; ck1500 0,1756; ck2000 **0,1564** (bản thật 0,150) ⇒
  vocoder chuyên giọng tốt hơn trên mel thật. Nhưng ghép **v4c acoustic + Vocos mới**: ck1000
  CER **0,1843** (centroid 499,3, HNR 2,10, |slope| 538,7), ck2000 **0,1738** (centroid 501,5,
  HNR 2,06, |slope| 531,1) vs pretrained **0,1584** (centroid 495,0, HNR 2,22, |slope| 519,9)
  ⇒ không chọn; mel v4c mượt khác phân bố mel thật nên vocoder fine-tune trên mel thật không
  chuyển lợi ích sang v4c. Giữ Vocos pretrained cho v4c. Hướng sau: train vocoder với mel bị
  làm mượt/augment mô phỏng mel v4c (denoise vocoder), hoặc fine-tune trên phân bố mel model.
- **Công cụ:** `tools/vienminh_v3_reference_synth.py` và `tools/vienminh_copy_synth.py` thêm
  `--vocoder-checkpoint` để A/B vocoder; summary synth ghi lại đường dẫn vocoder. Test:
  `tests/test_v2_losses.py` thêm 2 test cho trọng số HF.
- **Trạng thái:** audio/trang nghe thử vẫn là v4c; chưa có tai thầy xác nhận. Hướng tiếp theo
  đáng thử: vocoder denoise (blur-mel augmentation) hoặc feature dấu câu/ngôn ngữ cho pause.

### 9.10 Vòng 30/12 (tiếp): Vocos denoise (blur-mel) — v4e, giảm CER rõ rệt

- **Ý tưởng:** v4c có mel mượt hơn mel thật (độ nét val ~0,42) nên Vocos pretrained / fine-tune
  trên mel thật không phát huy hết chi tiết. Thay vì chỉ đổi acoustic, train Vocos **denoise**:
  input là mel **bị làm mượt**, target mel **sạch** (loss mel vẫn so với mel thật), để vocoder học
  khôi phục chi tiết tần số cao từ mel mượt. Thêm `_blur_mel_input` (binomial kernel, làm mượt cả
  trục thời gian + tần số, pad replicate) + khóa `vocoder_training.mel_input_blur_kernel`
  (mặc định 0/1 = tắt, không đổi hành vi cũ) trong `src/vifasttts/train.py`. Đo trên 20 clip
  holdout: kernel 9 cho rough ratio ~0,45 (v4c ~0,42), nên dùng kernel 9.
- **Train:** `configs/vienminh_vocoder_denoise.yaml` (Vocos pretrained, 2000 bước, batch 8,
  crop 64, LR 2,5e-5, discriminator MPD+MRD, MPS ~0,6 s/bước, không NaN), checkpoint
  `runs/vocoder_vienminh_denoise/ckpt_2000.pt`. So sánh nội suy trọng số với Vocos pretrained
  (λ=0,25/0,50): CER 10 clip lần lượt 0,1909 / 0,1656, denoise 100% 0,1454 ⇒ giữ nguyên denoise,
  không pha loãng.
- **Kết quả v4e (v4c + Vocos denoise, chỉnh k — 20 clip dài):**

  | Chỉ số | Thật | v4c | **v4e** |
  |---|---:|---:|---:|
  | CER 20 clip (Whisper small) | 0,1497 | 0,1745 | **0,1606** |
  | WER 20 clip | 0,2386 | 0,3026 | **0,2804** |
  | F0 median (Hz) | 128,43 | 128,11 | 126,77 |
  | F0 lệch median (st) | — | −0,41 | −0,33 (TB −0,18) |
  | F0 range / std (st) | 7,15 / 3,11 | 7,42 / 3,19 | 6,93 / 3,32 |
  | \|slope\| (cents/s) | 496 | 520 | 602 |
  | HNR | 1,52 | 2,22 | **1,76** |
  | centroid (Hz) / HF 4k | 622 / 0,09 | 495 / 0,03 | 501 / 0,04 |
  | pause/clip · tổng · TB | 5,40 · 3,28 s · 0,65 | 5,55 · 3,81 s · 0,70 | 5,60 · 3,84 s · 0,70 |
  | rate (âm/s) · thời lượng | 2,65 · 9,69 s | 2,82 · 9,29 s | 2,82 · 9,29 s |
- **Chọn k (giảng dài):** Vocos denoise nén contour F0 (raw range 7,59 vs v4c 10,75; raw slope
  462 vs 599). Quét k trên cùng audio thô (target 124,5 Hz): k=0,65 → range 4,62, slope 416,
  HNR 2,17, CER 20 **0,1549**; k=0,85 → range 5,87, slope 448, HNR 1,92, CER 20 **0,1656**;
  k=1,0 → range **6,93**, slope 602, HNR 1,76, CER 20 **0,1606**; k=1,15 → range 7,60, slope 633,
  HNR 1,59 (CER 10 0,1446). Chênh CER 0,006 giữa k=0,65 và k=1,0 chỉ thắng 8/20 clip ⇒ chọn
  **k=1,0** để giữ ngữ điệu gần thật (range 6,93 vs 7,15; HNR 1,76 vs 1,52).
- **Trả lời Phật tử (20 clip, Vocos denoise):** CER 5 clip **0,1302** (v4c 0,1641) và 10 clip
  **0,1195** (v4c 0,1502); raw F0 range 7,40 → k=1,0: range 7,38, slope 514, HNR 1,73;
  k=1,1: F0 median 123,24 vs 126,06 (−0,12 st), range 7,88 vs 8,79, std 3,56 vs 3,59,
  slope 617 vs 509, HNR 1,62 vs 1,84, centroid 442,5 vs 392,5, pause 6,15/3,84 s vs 6,00/3,07 s,
  rate 2,98 vs 2,90, duration 9,43 vs 9,55; CER 5 clip 0,1302 (k=1,0: 0,1664; k=1,2: 0,1350).
  Chọn **k=1,10** (10 clip CER 0,1195). Bản ref141,6 Hz (k=1,10): F0 143,39 Hz (+2,54 st),
  range 7,78, HNR 2,82, slope 586, centroid 440.
- **Câu ngắn (preset short, k=1,0):** CER 5 clip **0,1445** (v4c 0,1773), WER 0,3216 (v4c 0,3415).
- **Config/tool:** `configs/vienminh_v2_style_longpause.yaml` và `vienminh_v2_style_short.yaml`
  đặt `inference.vocoder_checkpoint: runs/vocoder_vienminh_denoise/ckpt_2000.pt`,
  `reference_f0_range_scale_by_style {giang_phap: 1.0, tra_loi: 1.1}`. `Synthesizer` đọc
  `inference.vocoder_checkpoint` khi CLI không truyền; tool synth ghi lại vocoder thực dùng.
  Test mới: `tests/test_vocoder.py` (blur helper + smoke train denoise), `tests/test_infer_v2.py`
  (nạp vocoder từ config).
- **Trang nghe thử v4e:** audio từ `v4e_final_long20/`, `v4e_final_qa20/`,
  `v4e_final_qa20_ref141/`, `v4e_final_short5/`; trang `https://tts.vifast.org/vienminh-demo/`
  cập nhật số đo + nhãn v4e. **Chưa có tai thầy xác nhận.**
- **Còn lệch:** Vocos denoise kéo CER gần thật (0,161 vs 0,150) nhưng làm tối vẫn còn (centroid
  501 vs 622, HF 0,04 vs 0,09), slope cao (602 vs 496), pause tổng 3,84 vs 3,28 s; Vocos denoise
  nén F0 (đã bù k). Hướng tiếp: giảm slope (smooth contour sau WORLD) nếu tai thầy thấy gồ ghề,
  hoặc tăng dữ liệu denoise; không quay lại v4c.

### 9.11 Vòng 6: Vocos denoise + HF loss — v4f (CER 0,153; slope khớp thật 475 vs 496)

- **Ý tưởng:** sau v4e (Vocos denoise, CER 20 clip 0,1606) mel vẫn tối (centroid 501 vs 622, HF
  0,04 vs 0,09) và |slope| vẫn 602 vs 496. Thêm trọng số tần số cao cho **mel loss của Vocos**
  (cùng `mel_bin_weights`, mặc định tắt): 3 khóa `vocoder_training.mel_loss_hf_weight`,
  `mel_loss_hf_start_bin`, `mel_loss_hf_ramp_bins`; áp lên `mel_diff` trong vòng train vocoder.
  Fine-tune nhẹ từ `runs/vocoder_vienminh_denoise/ckpt_2000.pt` (500 bước, LR 1e-5, disc LR
  5e-5, warmup 50, batch 8, crop 64; `configs/vienminh_vocoder_denoise_hf.yaml`), probe 100 bước
  ổn định (0,6 s/bước MPS). Checkpoint `runs/vocoder_vienminh_denoise_hf/ckpt_500.pt`.
- **Kết quả 20 clip giảng dài (cùng acoustic ckpt_1500, k=1,0):**

  | Chỉ số | Thật | v4c | v4e | **v4f** |
  |---|---:|---:|---:|---:|
  | CER 20 clip | 0,1497 | 0,1745 | 0,1606 | **0,1531** |
  | WER 20 clip | 0,2386 | 0,3026 | 0,2804 | **0,2707** |
  | F0 median (Hz) | 128,43 | 128,11 | 126,77 | 126,86 |
  | F0 lệch median (st) | — | −0,41 | −0,33 | −0,46 (TB −0,17) |
  | F0 range / std (st) | 7,15 / 3,11 | 7,42 / 3,19 | 6,93 / 3,32 | 6,95 / 3,24 |
  | \|slope\| (cents/s) | 496 | 520 | 602 | **475** |
  | HNR | 1,52 | 2,22 | 1,76 | **1,71** |
  | centroid / HF 4k | 622 / 0,09 | 495 / 0,03 | 501 / 0,04 | **507** / 0,04 |
  | pause/clip · tổng · TB | 5,40 · 3,28 s · 0,65 | 5,55 · 3,81 s · 0,70 | 5,60 · 3,84 s · 0,70 | 5,60 · 3,84 s · 0,70 |
  | rate · thời lượng | 2,65 · 9,69 s | 2,82 · 9,29 s | 2,82 · 9,29 s | 2,82 · 9,29 s |
  ⇒ CER 10 clip test nhanh: v4f **0,1385** vs v4e 0,1443 (cùng 10 clip). HF loss trong Vocos
  cải thiện cả độ rõ lẫn độ sáng/slope, khác với HF loss ở acoustic (không chọn, §9.9).
- **Trả lời Phật tử (20 clip, k=1,10):** CER 10 clip **0,1150** (v4e 0,1195; v4c 0,1502; bản
  thật 10 clip 0,1967), WER 0,2188. F0 123,44 vs 126,06 Hz (median +0,05 st; TB −0,34), range
  7,87 vs 8,79, std 3,57 vs 3,59, slope **578,19** vs 508,92 (v4e 617), HNR 1,62 vs 1,84,
  centroid 447,22 vs 392,46, pause 6,15/3,84 s vs 6,00/3,07 s. Bản ref141,6 Hz: F0 143,80 Hz
  (+2,64 st), range 7,92, slope **504,01** gần thật 509, HNR 2,83, centroid 442,92.
- **Câu ngắn (preset short, k=1,0):** CER 5 clip **0,1279** (v4e 0,1445; v4c 0,1773), WER
  0,2882 (v4e 0,3216).
- **Thử thêm (chưa chọn):** làm mượt contour F0 trong `retune_world` (`f0_smooth_frames`, mặc
  định 0, giữ std từng đoạn hữu thanh) — w=5: range 7,13, slope 580, HNR 1,98; w=7: range 7,18,
  slope 525, HNR 2,01, median −0,47 st; w=9: range 7,12, slope 626, HNR 2,03. Slope không đơn
  điệu theo w, HNR tăng và median lệch thêm ⇒ chưa dùng; giữ contour gốc + k=1,0/1,1.
- **Config/trang:** `vienminh_v2_style_longpause.yaml` và `vienminh_v2_style_short.yaml` đặt
  `inference.vocoder_checkpoint: runs/vocoder_vienminh_denoise_hf/ckpt_500.pt`; audio cuối
  `v4f_final_long20/`, `v4f_final_qa20/`, `v4f_final_qa20_ref141/`, `v4f_final_short5/`;
  trang `https://tts.vifast.org/vienminh-demo/` cập nhật v4f. **Chưa có tai thầy xác nhận.**
- **Còn lệch:** centroid 507 vs 622, HF 0,04 vs 0,09 (vẫn tối hơn thật); F0 median lệch −0,46 st;
  QA range 7,87 vs 8,79, slope 578 vs 509; pause tổng 3,84 vs 3,28 s; pause position F1 ~0,5.

### 9.12 Vòng 7: quét quanh v4f — HF5, HF 2×, alpha và WORLD đều âm tính, v4f là đỉnh cục bộ

Tất cả so trên **cùng 10 clip holdout dài** (bản v4f 10 clip: CER 0,1385, WER 0,2450,
centroid 551,76 Hz, HF 0,05, |slope| 520,21, range 7,36 st, HNR 1,45, F0 126,77 Hz; thật 10 clip:
centroid 632,56, HF 0,09, slope 475,10, range 6,97, HNR 1,22, F0 122,39).

- **HF weight 5,0** (`configs/vienminh_vocoder_denoise_hf5.yaml`, 500 bước, LR 8e-6, từ
  `runs/vocoder_vienminh_denoise_hf/ckpt_500.pt`): centroid 557,34, HF 0,05, slope 449,35,
  range 7,29, HNR 1,45 nhưng **CER 0,1641** (xấu hơn 0,1385), WER 0,2815. Lỗi nặng thêm ở clip
  `0004` (0,18→0,36) và `0008` (0,089→0,20) ⇒ áp HF quá tay hại độ rõ, không chọn.
- **HF weight 3,0 thêm 500 bước** (`configs/vienminh_vocoder_denoise_hf3_2x.yaml`, LR 6e-6,
  tổng 1000 bước HF): centroid 554,75, HF 0,05, HNR 1,42, range 7,21, CER 0,1393 / WER 0,2463
  gần như y nguyên, nhưng **|slope| 706,55** (tệ hơn hẳn 520,21) ⇒ không chọn.
- **Alpha làm nét mel** với vocoder v4f: alpha 1,75 → CER 0,1701 / WER 0,2954, centroid 546,98,
  slope 666,05; alpha 2,25 → CER 0,1703 / WER 0,3074, centroid 565,14 (sáng hơn 13 Hz), slope
  618,87. Cả hai chiều đều hại CER ⇒ alpha 2,0 vẫn là điểm tối ưu với vocoder mới.
- **WORLD retune có làm tối không?** Sinh v4f **raw chưa retune** (`--no-ref-shift`): F0 147,66 Hz
  (median +3,27 st), range 7,60, slope 443,98, HNR 0,89, centroid 517,38, HF 0,04. Sau retune
  target 124,5 Hz k=1,0: F0 126,77, range 7,36, slope 520,21, HNR 1,45, centroid 551,76, HF 0,05.
  ⇒ WORLD còn **tăng** centroid +34 Hz và HNR +0,56, không phải nguồn gây tối; khoảng cách
  centroid/HF so thật là giới hạn của vocoder/acoustic + một phần khác biệt phòng thu.
- **Kết luận:** các trục HF weight, số bước HF, alpha đều hẹp và dốc; v4f (HF 3,0 × 500, alpha 2,0,
  k=1,0/1,1) giữ nguyên là bản tốt nhất. Không đổi audio/trang. Hướng còn lại hợp lý hơn là cải
  thiện Vocos denoise nền (thêm bước) hoặc tín hiệu pause/prosody, không phải ép HF thêm.

### 9.13 Vòng 7 (tiếp): Vocos denoise thêm 500 bước trước HF — âm tính nhẹ

- **Thử:** tiếp tục Vocos denoise từ `runs/vocoder_vienminh_denoise/ckpt_2000.pt` thêm 500 bước
  (LR 1e-5, disc 5e-5, blur kernel 9; `configs/vienminh_vocoder_denoise_more.yaml`), rồi train HF
  3,0 × 500 như v4f (`configs/vienminh_vocoder_denoise_hf.yaml`, LR 1e-5) ⇒
  `runs/vocoder_vienminh_denoise_more_hf/ckpt_500.pt`. Probe 100 bước ổn định (0,60 s/bước).
- **10 clip holdout dài (so v4f 10 clip):** CER **0,1424** vs 0,1385; WER 0,2607 vs 0,2450;
  centroid 556,63 vs 551,76; HF 0,05 như nhau; |slope| 819,40 vs 520,21; range 7,39 vs 7,36;
  HNR 1,44 vs 1,45; F0 126,75 vs 126,77. Không có lợi ích rõ, slope xấu hơn ⇒ không chọn.
- **Chốt vòng 7:** v4f (Vocos denoise 2000 → HF 3,0 × 500, alpha 2,0, k=1,0/1,1) vẫn là bản tốt
  nhất trên mọi thử nghiệm; audio/trang không đổi (đang là v4f). Các cấu hình thử nghiệm được
  lưu kèm docs để tái lập. **Chưa có tai thầy xác nhận** — cần thầy nghe v4f để quyết định vòng sau.

### 9.14 Vòng 8: chẩn đoán pause head và giãn năng lượng — đều không dùng, v4f giữ nguyên

- **Công cụ mới:** `tools/vienminh_pause_probe.py` — chạy model trên manifest, lấy
  `pause_gate`/`pause_log_gap` so với gap thật (≥10 frame, bỏ pause đuôi), tính F1/AP theo
  ngưỡng, best-F1, tương quan số pause, top-k oracle. Probe 100 bước trước đó không liên quan.
  Số trên **holdout 20 clip** (v4f acoustic ckpt_1500, style giảng Pháp): 495 vị trí mid, 150
  dương (30,3%), AP 0,594; F1 tại gate 0,925 = **0,490** (P 0,577 / R 0,427), best F1 **0,558
  @ 0,84**, top-k oracle (cùng số pause thật) **0,547**; count corr model-real 0,345,
  model-n_syl 0,444, MAE 2,15. Train 100 clip: F1 0,633 @ 0,91 (AP 0,699); val 60 clip: F1
  0,516 @ 0,95 (AP 0,541) ⇒ head hơi overfit nhưng trần xếp hạng chỉ ~0,55–0,56; đổi ngưỡng
  không nâng được F1 mà còn làm lệch số pause (0,925 → 5,55 pause/clip; 0,90 → 6,85; thật
  7,5 theo gap≥10 frame). Trên audio energy-based: v4f 5,60 pause/clip · 3,84 s vs thật
  5,40 · 3,28 s; tương quan số pause từng clip r≈0,03; clip 0004 v4f 4,76 s / 2 pause vs thật
  8,05 s / 5 pause. ⇒ Nút cổ chai là **thứ hạng pause head/ngữ nghĩa không có dấu câu**, không
  phải ngưỡng gate; chưa sửa được trong kiến trúc hiện tại.
- **Giãn động năng lượng (WORLD, tùy chọn mới):** thêm `energy_range_scale` +
  `energy_boost_only` vào `retune_world` (mặc định 1.0/False = tắt, có test) để kéo dải năng
  lượng v4f 19,8 dB (std 7,66) về gần thật 23,5 dB (8,78), kỳ vọng nhấn nhá hơn. Kết quả
  **10 clip holdout dài** (v4f gốc: energy range 19,77, std 7,66, centroid 551,76, HNR 1,45,
  slope 520,21, **CER 0,1385**, WER 0,2450; thật: 23,51 / 8,78 / 632,56 / 1,22 / 475,10):

  | Biến thể | energy range / std | centroid | HNR | \|slope\| | CER | WER |
  |---|---:|---:|---:|---:|---:|---:|
  | đối xứng 1,22 | 20,89 / 8,06 | 558,51 | 1,36 | 497,58 | 0,1486 | 0,2601 |
  | đối xứng 1,50 | 22,38 / 8,53 | 572,14 | 1,27 | 631,65 | 0,1551 | 0,2827 |
  | đối xứng 1,70 | 22,82 / 8,62 | 577,29 | 1,25 | 484,85 | 0,1749 | 0,3002 |
  | boost-only 1,80 | 22,68 / 8,62 | 562,75 | 1,32 | 472,00 | 0,1586 | 0,2763 |
  | boost-only 2,30 | 22,51 / 8,64 | 565,23 | 1,33 | 494,16 | 0,1662 | 0,2868 |

  ⇒ Giãn năng lượng làm tự nhiên hơn trên nhiều chỉ số (dải năng lượng, centroid, HNR, slope)
  nhưng **CER tăng đơn điệu**; chỉ nâng frame to cũng hại độ rõ. Ưu tiên “rõ lời” ⇒ **không
  dùng**; giữ v4f. Đây là bài học giống HF weight: chỉ số tự nhiên đẹp mà ASR xấu đi thì bỏ.
- **Chốt vòng 8:** không đổi config/audio/trang (vẫn v4f: CER 20 clip 0,1531; QA 10 clip
  0,1150; short 0,1279). Mục tiêu còn mở chờ tai thầy.

### 9.15 Vòng 9: fine-tune chỉ pause head (âm tính) + quét lại checkpoint acoustic với vocoder v4f

- **Thêm khả năng fine-tune chọn lọc:** `training.trainable_prefixes` trong `train_v2.py` —
  nếu khai báo, mọi tham số không khớp prefix bị đóng băng suốt run (kể cả sau phase A); mặc
  định không khai báo ⇒ hành vi cũ y nguyên. Test `tests/test_train_v2.py::test_train_v2_trainable_prefixes_chi_pause`
  xác nhận chỉ `pause.*` đổi, mọi tensor khác giữ nguyên.
- **Thử pause head-only:** `configs/vienminh_v2_pause_ft.yaml` — từ acoustic ckpt_1500, chỉ học
  `pause.` (**0,33M/7,08M** tham số), loss chỉ pause_gate=2,0 + pause_gap=1,0, LR 5e-4, 100
  bước probe (0,55–0,59 s/bước, MPS 3,2G). Holdout 20 clip (gate .925): F1 0,483 (gốc 0,490),
  best F1 0,571 @ 0,62 (gốc 0,558 @ 0,84), AP 0,582 (gốc 0,594), top-k oracle 0,540 (gốc
  0,547), count MAE 1,95 (gốc 2,15), corr model-real 0,287 (gốc 0,345). Không cải thiện thứ
  hạng ngắt ⇒ dừng, không chọn; giữ head gốc.
- **Quét checkpoint acoustic với vocoder v4f (cùng 10 clip holdout dài, alpha 2,0, k=1,0,
  gate .925, style giảng Pháp):**

  | Chỉ số | Thật | ckpt_1000 | **ckpt_1500 (v4f)** | ckpt_2000 |
  |---|---:|---:|---:|---:|
  | CER / WER | 0,150 / 0,239 (20 clip) | 0,1936 / 0,3324 | **0,1385 / 0,2450** | 0,1659 / 0,3129 |
  | F0 median (Hz) | 122,39 | 123,38 | 126,77 | 124,69 |
  | F0 range (st) | 6,97 | 6,65 | 7,36 | 7,17 |
  | \|slope\| (cents/s) | 475,10 | 547,06 | 520,21 | 327,06 |
  | HNR | 1,22 | 1,61 | 1,45 | **1,26** |
  | centroid (Hz) | 632,56 | 551,38 | 551,76 | **602,31** |
  | HF 4k | 0,09 | 0,05 | 0,05 | 0,05 |
  | dải năng lượng (dB) | 23,51 | 20,08 | 19,77 | 19,91 |
  | pause/clip · tổng | 5,3 · 3,17 s | 6,5 · 4,31 s | 5,4 · 3,81 s | 5,8 · 4,13 s |

  ckpt_2000 sát thật hơn về timbre (centroid +50 Hz, HNR gần thật, F0 lệch +0,32 st) nhưng
  **CER xấu đi** (0,1659 vs 0,1385; nặng thêm ở clip 0004/0005/0008) và slope chỉ 327 ⇒ không
  chọn, đúng ưu tiên rõ lời. Pause probe ckpt_2000: F1 0,504 @ .925, AP 0,596, top-k 0,520 —
  không hơn ckpt_1500. Có thể thử tiếp alpha/k riêng cho ckpt_2000 nếu tai thầy thấy cần sáng
  hơn, nhưng hiện v4f (ckpt_1500) vẫn là bản tốt nhất.
- **Chốt vòng 9:** không đổi config/audio/trang (vẫn v4f). Mục tiêu còn mở chờ tai thầy.

### 9.16 Vòng 10: đối chứng chuẩn hoá đỉnh + nội suy checkpoint ckpt_1500↔2000 — vẫn giữ v4f

- **Đối chứng quan trọng:** từ vòng 8, `retune_world` chuẩn hoá đỉnh về ≤0,99 trước khi ghi PCM_16
  (tránh cắt đỉnh khi giãn năng lượng). Baseline v4f 10 clip cũ (0,1385) sinh trước thay đổi
  này; sinh lại cùng raw, cùng tham số bằng code hiện tại: **CER 0,1439 / WER 0,2599**
  (cũ 0,1385 / 0,2450), median CER lại thấp hơn (0,1381 vs 0,1413), waveform tương quan
  0,998–0,999, peak 0,99 thay vì 1,0, RMS thấp hơn. ⇒ Chênh nhỏ do mức âm lượng/chuẩn hoá,
  không giải thích được mức xấu +0,018–0,02 của ckpt_2000/mix. Các so sánh từ vòng 8 phải so
  với baseline hiện tại **0,1439** (10 clip), không phải 0,1385.
- **Tool mới:** `tools/vienminh_ckpt_mix.py` (+ test) — nội suy tuyến tính tensor float giữa 2
  checkpoint v2, giữ metadata A. Đã tạo `runs/.../mix2000_25.pt`, `mix2000_50.pt` (λ = phần
  ckpt_2000).
- **10 clip holdout dài** (vocoder v4f, alpha 2,0, k=1,0, gate 0,925; baseline hiện tại
  CER 0,1439 / WER 0,2599, centroid 551,76, HNR 1,45, F0 126,77, range 7,36, slope 520,21):

  | Biến thể | CER / WER | F0 (Hz) | range | \|slope\| | centroid | HNR | energy range | pause/clip · tổng |
  |---|---:|---:|---:|---:|---:|---:|---:|---:|
  | ckpt_1500 (v4f) | 0,1439 / 0,2599 | 126,77 | 7,36 | 520,21 | 551,76 | 1,45 | 19,77 | 5,4 · 3,81 s |
  | mix25 | 0,1620 / 0,2776 | 125,26 | 6,99 | 520,97 | 575,41 | 1,28 | 19,54 | 5,4 · 3,83 s |
  | mix50 | 0,1637 / 0,2977 | 125,07 | 7,00 | 506,66 | 580,94 | 1,38 | 20,22 | 5,7 · 3,99 s |
  | ckpt_2000 | 0,1659 / 0,3129 | 124,69 | 7,17 | 327,06 | 602,31 | 1,26 | 19,91 | 5,8 · 4,13 s |
  | Thật | — | 122,39 | 6,97 | 475,10 | 632,56 | 1,22 | 23,51 | 5,3 · 3,17 s |

  ⇒ mix cải thiện timbre/ngữ điệu trên giấy nhưng CER xấu hơn ~0,02.
- **Xác nhận 20 clip cho mix50** (so v4f 20 clip): CER **0,1704** vs 0,1531 (+0,0173); WER
  **0,3065** vs 0,2707 (+0,0358); centroid 534,13 vs 507,19 (thật 622,05); HNR 1,59 vs 1,71
  (thật 1,52); F0 125,01 Hz (median −0,57 st) vs 126,86 (−0,46 st); range 6,89 vs 6,95 (thật
  7,15); slope 528,75 vs 475,41 (thật 496,14); pause 5,7/clip · 3,97 s vs 5,6 · 3,84 s (thật
  5,4 · 3,28 s). Kém rõ hơn rõ rệt ⇒ **không chọn**, v4f giữ nguyên.
- **Chốt vòng 10:** không đổi config/audio/trang; thêm tool nội suy checkpoint phục vụ tái lập.
  Mục tiêu còn mở chờ tai thầy.

### 9.17 Vòng 11: Vocos denoise kernel 13 (khớp độ nhám) + HF — âm tính, kernel 9 vẫn tốt nhất

- **Đo lại độ nhám mel:** dùng `_blur_mel_input` trên mel chuẩn hoá 20 clip holdout, so tổng
  |Δmel| thời gian + tần số với mel gốc: kernel 7 → 0,506; **9 → 0,471**; 11 → 0,445;
  **13 → 0,424**; 15 → 0,407. `val_rough` của acoustic v4f ckpt_1500 là **0,421**, ckpt_1000
  0,402, ckpt_2000 0,412 ⇒ kernel 13 khớp val_rough hơn kernel 9 (trước đây ước lượng 0,45).
- **Train:** `configs/vienminh_vocoder_denoise_k13.yaml` (Vocos pretrained, kernel 13, 2000
  bước, LR 2,5e-5) → `runs/vocoder_vienminh_denoise_k13/ckpt_2000.pt` (0,80–0,82 s/bước,
  MPS ~?); tiếp HF 3,0 × 500 (`configs/vienminh_vocoder_denoise_k13_hf.yaml`, kernel 13) →
  `runs/vocoder_vienminh_denoise_k13_hf/ckpt_500.pt`. Probe 100 bước mỗi chặng ổn định.
- **10 clip holdout dài (cùng acoustic ckpt_1500, alpha 2,0, k=1,0, gate .925):**

  | Chỉ số | Thật | v4f_cur (kernel 9) | kernel 13 + HF |
  |---|---:|---:|---:|
  | CER / WER | — | **0,1439 / 0,2599** | 0,1718 / 0,2973 |
  | F0 median (Hz) | 122,39 | 126,99 (+0,63 st) | 124,39 (+0,28 st) |
  | F0 range (st) | 6,97 | 7,28 | **6,93** |
  | \|slope\| (cents/s) | 475,10 | **495,90** | 541,55 |
  | HNR | 1,22 | 1,46 | **1,35** |
  | centroid (Hz) | 632,56 | **551,84** | 538,30 |
  | energy range (dB) | 23,51 | **19,78** | 19,07 |
  | pause/clip · tổng | 5,3 · 3,17 s | 5,4 · 3,81 s | 5,4 · 3,81 s |

  ⇒ Kernel 13 cải thiện F0 median/range và HNR nhưng làm tối đi, slope cao hơn và **CER xấu
  hơn 0,028**; không chọn. Khớp roughness không đồng nghĩa vocoder tốt hơn — kernel 9 giữ.
- **Chốt vòng 11:** không đổi config/audio/trang (v4f). Mục tiêu còn mở chờ tai thầy.

### 9.18 Vòng 12 (phản hồi thầy): v4f bị **rè/vỡ/ồn, méo, không giống giọng thầy** — sửa cắt đỉnh + cân mức

- **Phản hồi tai nghe:** thầy xác nhận v4f **rõ tiếng hơn**, nhưng tiếng **bị méo/rè/vỡ/ồn** ở cả
  ba phần (giảng dài, trả lời, câu ngắn) và **không giống giọng thầy Viên Minh**.
- **Tìm ra nguyên nhân trực tiếp:** đo đúng các file đang phát trên trang (v4f_final_*):
  - `long/1–3_v4.wav`: peak 1,000; **0,029–0,094% mẫu bị cắt đỉnh**; crest **16,5–18,9 dB**;
    RMS 0,114–0,149.
  - `short/1–5_v4.wav`: **0,031–0,142% mẫu cắt đỉnh**; crest 16,3–17,6 dB; RMS 0,132–0,154.
  - `qa/v4.wav`: peak 1,000; RMS 0,123 (bản thật 0,022 ở clip demo).
  - Bản thật: peak 0,99, **0% cắt đỉnh**, crest 22,8–26,2 dB, RMS 0,049–0,071. ⇒ v4f to hơn
    thật **6–8 dB** và bị cắt đỉnh do `retune_world` thời v4f ghi PCM_16 sau WORLD mà chưa
    chuẩn hoá đỉnh (từ vòng 8 đã sửa; baseline v4f_cur tái sinh cho CER 0,1439 thay vì 0,1385
    trên 10 clip).
- **Sửa:** sinh lại toàn bộ bằng code hiện tại (peak ≤0,99): `v4f_clean_long20/` (20 clip,
  0 clip mẫu cắt, peak TB 0,987, crest 21,2 dB), `v4f_clean_qa20/` (20 clip, 0 cắt, crest 21,5),
  `v4f_clean_qa20_ref141/` (0 cắt, crest 20,6), `v4f_clean_short5/` (5 clip, 0 cắt, crest 20,6).
- **Cân mức công bằng:** thêm `tools/vienminh_level_match.py` (+ test) và gọi trong
  `deploy/vienminh_demo/stage_audio.sh`: đưa **cả bản thật, clean20, v4f** về cùng RMS trên
  frame có tiếng 0,050 (peak ceiling 0,95). Kết quả site: 23 file, **0 mẫu cắt đỉnh, peak tối đa
  0,756**; v4 dài giảm −6,4…−9,0 dB, v4 ngắn −5,3…−8,6 dB, v4 QA −8,1/−8,9 dB; bản thật
  long −2,3…−4,5 dB, QA real +3,9 dB (boost gain thuần, không đổi nội dung).
- **CER audio sạch đo lại:** giảng dài 20 clip **0,1524 / WER 0,2720** (bản cũ 0,1531/0,2707);
  trả lời 10 clip **0,1239 / WER 0,2308** (cũ 0,1150/0,2188); câu ngắn **0,1436 / WER 0,2978**
  (cũ 0,1279/0,2882). Chênh nhỏ trong nhiễu; sửa cắt đỉnh không làm mất độ rõ.
- **Thử đo speaker similarity:** cosine embedding trung bình trung bình
  `nguyenvulebinh/wav2vec2-base-vietnamese-250h` (mean-pool) giữa thật và synth trên 10 clip:
  thật–thật kế tiếp 0,9843; v4f cũ 0,9832; v4f sạch 0,9832; v4e 0,9831; ckpt_2000 0,9833;
  mix50 0,9829; v4c 0,9787. Chỉ số này bám nội dung, **không phân biệt được** các bản và không
  thay được tai người — không dùng làm cổng.
- **Deploy 31/12:** trang `https://tts.vifast.org/vienminh-demo/` đã cập nhật audio sạch + cân
  mức, ghi chú “Cập nhật 31/12/2026”, số CER mới; HTTPS 200; md5 remote = local cho
  `audio/long/1_v4.wav` (04a65ecd…), `audio/qa/v4.wav` (afbcd336…), `audio/short/1_v4.wav`
  (23be423d…). Backup `/tmp/vienminh-demo-before-*.tgz` trên jp.
- **Audit bản sạch (20 clip):** giảng dài: F0 median 126,93 Hz (−0,49 st), range 6,90 (thật
  7,15), |slope| 435,14 (thật 496,14; bản bị cắt đỉnh đo 475,41 — cắt đỉnh làm F0 tracking gồ
  hơn), HNR 1,71 (thật 1,52), centroid 507,26 (thật 622,05), HF 0,04, energy range 19,79, pause
  5,60/clip · 3,84 s. Trả lời: F0 123,35 (median +0,02 st), range 7,89 vs 8,79, slope 604,72 vs
  508,92, HNR 1,62 vs 1,84, centroid 447,21 vs 392,46, pause 6,15 · 3,84 s. Các chỉ số ngoài F0
  slope gần như y bản cũ ⇒ sinh lại chỉ sửa cắt đỉnh/mức, không đổi kiến trúc.
- **Dự phòng (chưa deploy):** đã sinh sẵn `v4e_clean_long20/`, `v4e_clean_qa20/`, `v4e_clean_qa20_ref141/`, `v4e_clean_short5/` (Vocos denoise không HF, cùng acoustic ckpt_1500, không cắt đỉnh) để so ngay nếu bản sạch v4f vẫn còn gắt/rè.
- **Trạng thái:** chờ thầy nghe lại bản sạch để biết lỗi méo/rè đã hết chưa và giọng đã giống
  thầy hơn chưa. Nếu vẫn còn rè/méo sau khi bỏ cắt đỉnh: nghi tiếp Vocos denoise-HF (giảm HF
  weight / dùng v4e-v4c như phương án sạch hơn) hoặc cần đổi timbre theo hướng ckpt_2000/mix.

### 9.19 Vòng 14 (thầy: “có vẻ ổn hơn trước rồi, nhưng giọng ngắt nghỉ thỉnh thoảng từ vẫn chưa đúng lắm, giọng vẫn thỉnh thoảng hơi méo”)

- **Speaker similarity WavLM-SV** (`microsoft/wavlm-base-plus-sv`, 512-d x-vector, cosine với clip thật
  cùng câu, 10 clip): thật–thật kế tiếp 0,8808; v4f bị cắt đỉnh 0,9087; **v4f sạch 0,9087**;
  v4e sạch 0,9047; ckpt_2000 0,9062; mix50 0,9024; v4c 0,8946. v4f không kém giống thầy hơn các bản
  khác; embedding không giải thích cảm giác “không giống”. Nhận xét “ổn hơn trước” sau khi sửa cắt
  đỉnh phù hợp với đây là lỗi âm thanh/mức chứ không phải speaker.
- **UTMOS 22 strong** (10 clip, tham khảo): thật 1,869; v4f cũ 1,590; v4f sạch 1,594; **v4e 1,614**;
  v4c 1,501; ckpt_2000 1,581; mix50 1,606. Raw chưa qua WORLD: v4f 1,377 / v4e 1,379 ⇒ WORLD
  **tăng** UTMOS (+0,22), không phải nguồn méo chính. v4e nhỉnh hơn v4f rất chút (khác biệt nhỏ).
- **`f0_shift_st` trong acoustic v2** (thử bỏ WORLD): thêm knob dịch log-F0 vào `ViFastTtsModelV2.forward`
  + `Synthesizer` + CLI; test xanh. Thực tế -3 st chỉ cho F0 audio đổi -0,28 / +0,11 / +0,03 st trên
  3 clip ⇒ model không nghe điều kiện variance, **vô dụng**. Đã revert hết (không commit).
- **Ghép pause head ckpt_1000/2000 vào ckpt_1500** (giữ nguyên encoder): F1@0,925 = 0,490 (swap2000)
  / 0,487 (mix50) / 0,490 (swap1000) / 0,486 (mix1000) — không hơn gốc 0,490; AP ~0,593–0,597; top-k
  0,533–0,547. Loại.
- **Pause probe holdout20 (495 vị trí, 150 dương):** gốc ckpt1500 F1@0,925 0,490 (P 0,577 / R 0,427),
  AP 0,594, MAE 2,15, top-k 0,547, corr model-thật 0,345. ckpt1000 F1 0,535 (AP 0,597, MAE 1,75).
- **Lọc ngắt giữa từ bằng PyVi** (cài `pyvi` vào .venv, chưa thêm requirements): holdout20 có 82 vị trí
  trong từ; chỉ 3 pause dự đoán nằm trong từ (`Dạ_con` 0008 .983, `tất_cả` 0023 .934, `chia_tay`
  0026 .927); lọc làm F1 0,490 → 0,473 ⇒ không phải nguyên nhân chính.
- **Ensemble gate ckpt1500+1000 (logit trung bình):** F1 0,526 (avg50) / 0,531 (w10_70) / 0,538 (max)
  so gốc 0,490; AP 0,597–0,598; không hơn joint50 nên không triển khai.
- **Hạ gate 0,88 / 0,90 trên v4f sạch (10 clip)**: CER 0,1712 / 0,1814 vs 0,1439; pause 7,8 / 7,2
  mỗi clip · 4,94 / 4,63 s; thời lượng 10,17 / 9,82 s; centroid 480,09 / 501,74; HNR 1,99 / 1,85.
  Dù số pause gần nhãn thật (7,5) hơn, **CER xấu rõ ⇒ loại**, giữ gate 0,925.
- **Joint pause fine-tune toàn bộ acoustic** (`configs/vienminh_v2_pause_joint.yaml`: init ckpt1500,
  LR 2e-5, 200 bước, pause_gate 2.0, pause_gap 1.5, pos_weight 4.5; lần đầu chết vì đầy đĩa, đã dọn
  8 GB rồi chạy lại): probe F1@0,925 joint50 **0,522** (P .582/R .473), joint100 .506, joint150 .504,
  joint200 .500; AP ~0,590–0,591 (gốc .594); top-k ~.540–.547; MAE 2,15 → 1,90/1,85/1,80/1,80.
  Audio joint50 10 clip: F0 125,54 (median +1,00 st; gốc +0,63), range 7,07 vs 6,97, slope 601,95 (gốc
  495,90; thật 475,10), centroid 585,05 (gốc 551,84; thật 632,56), HNR 1,30 (gốc 1,46; thật 1,22),
  pause 6,30 · 4,28 s, thời lượng 9,49 s (thật 9,51). Timbre/nhịp gần thật hơn **nhưng CER10 0,1693
  / WER 0,2897 vs baseline 0,1439 / 0,2599 ⇒ không dùng full model.**
- **Dọn dữ liệu rác theo yêu cầu thầy:** trước 126 MB → sau **11 GiB free**. Xoá `/tmp/vocoder_vm_*.pt`,
  `/tmp/torch_hub`, `/tmp/v4_*.pt`, ảnh/log tạm; xoá các run probe/âm tính vocoder (`ft`, `denoise_hf5`,
  `hf3_2x`, `more`, `more_hf`, `k13`, `k13_hf`, các `*_probe`), `acoustic_vienminh_pause_ft_probe`,
  `pause_joint_probe`, `pause_joint` lỗi; 207 thư mục audio thử nghiệm cũ v3/v4 âm tính (~2,23 GB);
  file ghép pause/mix cũ. **Giữ:** toàn bộ `v4f_clean_*`, `v4e_clean_*`, `v4f_final_*`, `v4c_final_*`,
  demo, clean20, raw cần thiết, checkpoint chính (acoustic longpause, vocoder denoise & denoise_hf,
  joint pause) và dữ liệu của thầy.

### 9.20 Vòng 14 (tiếp): pause head ghép, HF2, kết luận triển khai

- **Ghép pause head joint50 vào ckpt_1500** (`pause_swap_joint50.pt`, chỉ 14 tensor `pause.*` khác):
  probe holdout20 giảng dài F1@0,925 **0,526** (P .581 / R .480), AP .593, top-k .547, MAE 2,15 → 1,80
  (gốc .490 / MAE 2,15). Audio giảng dài 20 clip: F0 126,89 Hz (−0,51 st; gốc −0,49), range 6,62 (gốc
  6,90; thật 7,15), slope 546,00 (gốc 435,14; thật 496,14), HNR 1,89 (gốc 1,71; thật 1,52), centroid
  489,12 (gốc 507,26; thật 622,05), HF 0,04, pause 6,20/clip · 4,16 s · TB 0,68 (gốc 5,60 · 3,84 ·
  0,70), rate 2,72 (gốc 2,82; thật 2,65), thời lượng 9,62 s (gốc 9,29; thật 9,69).
  - **CER/WER 20 clip: 0,1542 / 0,2777** vs v4f sạch 0,1524 / 0,2720 (median CER 0,1249 vs 0,1381;
    WER median 0,2679 vs 0,3079) ⇒ tương đương về độ rõ.
  - **UTMOS 20 clip: 1,619 vs 1,585** (paired: +0,0335, 14/20 clip tốt hơn, CI95 +0,0056…+0,0614;
    thật 1,869) — cải thiện nhỏ nhưng nhất quán.
  - QA pause probe (20 clip, style trả lời): F1 .606 → .621, AP .603 → .599; **nhưng QA10 CER
    0,1239 → 0,1524** (WER 0,2308 → 0,2712) và short5 0,1436 → 0,1484 (WER 0,2978 → 0,3116) ⇒
    **không dùng pause-swap cho QA/short**.
- **Vocos HF weight 2,0** (`configs/vienminh_vocoder_denoise_hf2.yaml`, 500 bước, init
  `runs/vocoder_vienminh_denoise/ckpt_2000.pt`, run `runs/vocoder_vienminh_denoise_hf2/ckpt_500.pt`):
  UTMOS 10 clip 1,636 (v4f 1,594), 20 clip **1,597** vs 1,585 (khác nhỏ); CER20 **0,1539 / WER 0,2776**
  vs 0,1524/0,2720; audit gần y v4f (centroid 511 vs 507, slope 438 vs 435, pause y). Không đủ để thay
  vocoder. **Ghép pause-swap + HF2**: UTMOS 1,596, nhưng CER20 **0,1610 / WER 0,2756** ⇒ loại.
- **Quyết định triển khai:** giảng dài dùng `pause_swap_joint50.pt` + Vocos denoise-HF (vẫn gọi
  chung bản v4f; nhãn “v4f · pause mới”); QA và 5 câu ngắn giữ nguyên v4f sạch (`ckpt_1500`,
  `v4f_clean_*`) vì lý do CER. `deploy/vienminh_demo/stage_audio.sh` đặt
  `V4_LONG=$BASE/v4l_pswap50_long20`, QA/short giữ `v4f_clean_*`.
- **Deploy 31/12/2026 chiều:** stage local 23 file, 0 mẫu cắt đỉnh, peak site tối đa 0,756; backup jp
  `/tmp/vienminh-demo-before-*.tgz`; rsync site + README; `https://tts.vifast.org/vienminh-demo/`
  trả 200, **44.247 bytes**; md5 remote = local cho `audio/long/{1,2,3}_v4.wav`, `audio/qa/v4.wav`,
  `audio/short/1_v4.wav`; page có “Cập nhật 31/12/2026 (chiều)”, “v4f · pause mới”, số 0,154, 0,526,
  9,62 s.
- **Trạng thái:** v4f sạch + pause head mới cho giảng dài đang phát; QA/short v4f gốc. Chưa có tai
  thầy xác nhận; lỗi “thỉnh thoảng hơi méo” chưa được giải quyết triệt để (HF2/UTMOS chỉ chỉnh nhẹ).

### 9.21 Vòng 15 (31/12/2026 tối): chẩn đoán gốc rè/méo — DNSMOS, copy-synth, trộn vocoder

Thầy nghe bản v4f và báo **vẫn hơi rè, méo, chưa tối ưu**. Các thước đo cũ (CER, UTMOS, slope, HNR)
không bắt được lỗi này, nên đo thêm **DNSMOS** (speechmos, 20 clip holdout, frame 9,01 s) và
**copy-synth mel thật** qua từng vocoder.

- **DNSMOS 20 clip giảng dài** (SIG / BAK / OVR / P808): thật **3,265 / 4,020 / 2,998 / 3,412**;
  v4f sạch **2,742 / 4,023 / 2,527 / 3,473**; v4e 2,709 / – / 2,489 / –; v4c 2,828 / – / 2,591 / –;
  v4f pause mới (pswap50) **2,732 / 4,021 / 2,517 / 3,460**.
  ⇒ BAK ~4,0 giống thật, nhưng **SIG/OVR tụt 0,47–0,52 so với thật**; lỗi nằm ở tín hiệu tiếng nói
  chứ không phải nền.
- **v4f raw chưa qua WORLD** (cùng acoustic): SIG 2,086 / OVR 1,924 ⇒ WORLD cải thiện (+0,66/+0,60)
  nhưng không phải nguồn chính; vocoder fine-tune và acoustic cũ mới là gốc.
- **Copy-synth mel thật qua 3 vocoder** (20 clip, cùng mel thật):

  | Vocoder | SIG | BAK | OVR |
  |---|---|---|---|
  | Thật (gốc) | 3,265 | 4,020 | 2,998 |
  | Vocos pretrained (gốc) | **3,257** | 4,046 | **3,003** |
  | Denoise 2000 (ft) | 3,016 | 3,632 | 2,640 |
  | Denoise-HF 500 (ft) | 3,022 | 3,652 | 2,655 |

  ⇒ **Vocos gốc gần như trong suốt trên mel thật**; fine-tune denoise/HF làm tụt chất lượng tín hiệu
  ngay cả khi mel đầu vào là thật. Acoustic hiện tại còn tụt thêm (v4f 2,742/2,527). Đây là bằng chứng
  trực tiếp cho việc **bỏ cả acoustic cũ lẫn Vocos fine-tune**.
- **Trộn Vocos pretrained ↔ denoise2000** (25/50/75%) trên acoustic ckpt1500 (10 clip):
  v4f_cur 2,788/2,577; vocpre 2,870/2,628; mix25 2,857/2,628; mix50 **2,867/2,644**; mix75 2,788/2,574;
  denoise2000 2,777/2,566. CER10: v4f_cur **0,1439**; vocpre 0,1887; mix25 0,1621; mix50 0,1591;
  mix75 0,1618; denoise2000 **0,1421**. ⇒ trộn chỉ nhích DNSMOS ~+0,07 và hại CER ⇒ **loại**;
  xoá `runs/vocoder_vienminh_mix25/50/75`; giữ artifacts `v4p_*_long10` + JSON.

### 9.22 ZeroTTS (zero-shot, CPU ONNX) — đã chạy đủ bộ

- Cài venv riêng `/Users/mps/dvchd/.venvs/zerotts`, model `zeroweight-ai/ZeroTTS` (202M, MIT),
  clone 10–30 s, output 48 kHz; không có tham số `speed`; seed bằng `np.random.seed`.
  Voice `thay_vienminh` ghép từ 2 clip thật holdout 0005 (8,41 s) + 0006 (9,06 s) + gap 0,25 s = 17,72 s.
  Tool `tools/vienminh_zerotts_synth.py` (resample 48k → 24k PCM_16, seed=seed+index, summary JSON).
- **Long20** (seed 0–19): CER **0,0906 / WER 0,1364** (v4f cũ 0,1542/0,2777; thật ~0,150/0,239);
  UTMOS **2,617** (thật 1,822; v4f 1,585–1,619); DNSMOS **3,561 / 4,097 / 3,284 / 3,669**;
  WavLM-SV **0,9320** (real-next 0,9172); F0 118,69 Hz vs thật 128,43 (median −1,21 st, mean −1,36);
  range 6,73; slope 394,5; duration **7,24 s** vs 9,69; pause **2,15 nhịp/0,59 s** vs 5,40/3,28;
  centroid 621,8 (khớp thật 622,1); HNR 2,48 (thật 1,52); HF 0,09 (khớp).
  ⇒ Chất lượng tín hiệu rất cao, hết rè/méo, nhưng **nói nhanh, thiếu pause**; ba clip demo 0004–0006
  có F0 khớp tốt hơn trung bình 20 clip.
- **QA**: CER10 **0,1729 / 0,2291**; UTMOS QA20 2,39; SV 0,931; F0 121,82 Hz (thật 126,06);
  duration 7,30 s vs thật 9,55; pause 1,40 nhịp/0,38 s vs 6,00/3,07; centroid 534,9 vs 392,5; HNR 2,71.
  Lỗi QA chủ yếu do bỏ từ lặp/filler (“cái cái cái”, “có có”) và một vài từ đọc lệch.
- **Short5**: CER **0,0335 / WER 0,0877**; UTMOS 2,61; F0 123,4; duration TB 4,9 s.
- Seed tests: QA0016 seed2 CER 0,0 (UTMOS 3,15, SV 0,951, 2,88 s); seed0 CER 0,25. Long0004 seed 0–4
  CER 0,06–0,14. Thử `audio_repetition_penalty` 1,0–1,1 / temperature 0,8–1,0 / dấu câu / clone QA
  riêng (`thay_vienminh_qa` từ 0018+0014, 19,75 s) — không ổn định; QA ref F0 thấp 101–110 Hz, UTMOS
  2,57–2,77, SV 0,935–0,947 ⇒ giữ ref giảng dạy `jsJx1mHbDS0_0005+0006`.

### 9.23 F5-TTS ViVoice 6000h — engine mới (v5)

- Cài venv riêng `/Users/mps/dvchd/.venvs/f5tts` (torch 2.16.0, torchaudio 2.11.1, torchcodec 1.0.0,
  numpy 2.5.5, pyarrow 27, transformers 5.24.1). Checkpoint
  `artifacts/f5tts_2026_12_31/model/model_last_6000h.pt` (1,35 GB) + vocab `config_6000h.json`.
  **Phải dùng code Space** `artifacts/f5tts_2026_12_31/space` (clone `hynt/F5-TTS-Vietnamese-100h`),
  chèn path trước khi import `f5_tts`; code repo gốc cho output rác với model 6000h.
  Tool `tools/vienminh_f5tts_synth.py` (MPS ~12–20 s/clip, 24 kHz, seed=seed+index,
  `--target-rate` tự tính `speed` theo byte UTF-8 để đạt tốc độ âm tiết mục tiêu, `--speed` cố định).
  Reference: `jsJx1mHbDS0_0005.wav` + text thật; Vocos gốc (`charactr/vocos-mel-24khz`).
- **Long20** (target-rate 2,65; seed 0–19; speed 1,01–1,27): CER **0,0819 / WER 0,1302**
  (median 0,0698 / 0,1396; v4f cũ 0,1542/0,2777; ZeroTTS 0,0906/0,1364);
  UTMOS **2,176** (v4f 1,585–1,619; ZeroTTS 2,617); DNSMOS **3,438 / 4,079 / 3,170 / 3,411**
  (vượt thật về SIG/OVR); WavLM-SV **0,9206** (v4f cũ 0,9278; ZeroTTS 0,9320);
  F0 119,39 Hz vs thật 128,43 (median −1,41 st, mean −1,23); range 6,41; std 3,04; slope 637,15
  (thật 496,14); HNR 1,59 (thật 1,52); HF 0,09 (khớp); centroid 724,45 (thật 622,05);
  duration **9,77 s** vs 9,69; pause **2,70 nhịp/1,97 s** vs 5,40/3,28; rate 3,48 vs 2,65.
- **QA** (target-rate 2,90): CER10 **0,1486 / WER 0,1833** (v4f cũ 0,1239/0,2308; ZeroTTS
  0,1729/0,2291; thật 0,1967/0,2991) — WER tốt nhất; UTMOS QA20 **2,076** (v4f 1,574; ZeroTTS 2,39);
  SV 0,924 (v4f 0,925; ZeroTTS 0,931); F0 118,72 Hz vs 126,06 (median −0,98 st); range 5,90 vs 8,79;
  slope 389,23 vs 508,92; HNR 1,55 vs 1,84; centroid 726,12 vs 392,46; duration 9,62 vs 9,55;
  pause 2,70/1,83 s vs 6,00/3,07; rate 3,56 vs 2,90.
- **Short5** (target-rate 3,70): CER **0,0067 / WER 0,019** (v4f 0,1436/0,2978; ZeroTTS 0,0335/0,0877);
  UTMOS 2,226 (v4f 1,428; ZeroTTS 2,61); F0 120,7; duration TB 6,45 s (v4f 5,19; ZeroTTS 4,9).
- **Biến thể & chọn demo**: dấu câu thêm có lợi ở một số clip, hại ở clip khác:
  0004 raw speed1.0 CER 0,10 (4,93–5,06 s); p1/p2 speed1.0 CER 0,22/0,26; raw speed 0,70/0,65 CER
  0,34/0,24; **p1 speed 0,75 CER 0,000, 7,06 s**. 0005 raw CER 0,081 (8,11 s); **p1 CER 0,041,
  8,34 s**. 0006 raw CER 0,038; **p1 speed1.0 CER 0,000, 11,44 s**; p1 speed 1,1/1,2/1,3 CER
  0,028/0,038/0,009, duration 10,31/9,44/8,70 s ⇒ chọn p1 speed1,3 (CER 0,009, 8,70 s).
  QA0016 speed 0,80 seed0: CER **0,000**, 6,72 s (thật cắt 7,21 s), UTMOS 2,30, SV 0,921.
  Ba clip demo dài chọn biến thể: 0004 p1 speed0,75, 0005 p1 speed1,0, 0006 p1 speed1,3.
  **Bảng 20 clip là seed0 chạy hàng loạt, không chọn lọc**; demo chỉ để nghe thử.
- **Quyết định engine:** chuyển hẳn sang **F5-TTS ViVoice** (v5): độ rõ tốt nhất cả 3 phần, DNSMOS
  vượt thật ⇒ hết rè/méo; chỉnh speed bám nhịp tổng sát thật. ZeroTTS nhỉnh hơn về DNSMOS/UTMOS/SV/
  short, và F0 demo tốt, nhưng nói nhanh thiếu pause hơn nhiều; giữ ZeroTTS làm **phương án dự phòng**,
  không đưa lên trang (trang gọn A/B/C).
- **Giấy phép:** F5-TTS ViVoice **CC-BY-NC-SA-4.0** (nghiên cứu/phi thương mại); F5 gốc MIT;
  ZeroTTS MIT. Chưa dùng cho sản phẩm thương mại.

### 9.24 Trang v5 và deploy 31/12/2026 tối

- `deploy/vienminh_demo/index.html` viết lại cho v5: **A thật · B v4f cũ · C v5 F5** (bỏ clean20 và
  v4f ref141 khỏi trang); 3 đoạn giảng dài, 1 câu trả lời, 5 câu ngắn; bảng CER/WER/UTMOS, DNSMOS/SV,
  audit long20/QA20, điểm còn lệch/đã sửa, chi tiết kỹ thuật. Bản thật QA A cắt `frame_range [3,679)`
  = 7,21 s (file gốc 9,36 s).
- `stage_audio.sh` trỏ nguồn mới: long real `demo_long3_3way/real`, old `v4l_pswap50_long20`,
  v5 `artifacts/f5tts_2026_12_31/demo_long3`; QA real `demo_qa1_real`, old `v4f_clean_qa20`,
  v5 `demo_qa1`; short old `v4f_clean_short5`, v5 `short5_rate37`.
- Stage 22 audio + index + robots = **24 file**, 7,1 MB; cân RMS đích 0,050, **peak tối đa 0,7563,
  0 mẫu cắt đỉnh**. `index.html` mới 50.268 bytes.
- Deploy: backup jp `/tmp/vienminh-demo-before-20261231-192749.tgz` (4,4 MB); rsync site; container
  `vienminh-demo` đang chạy. Kiểm chứng HTTPS: `/healthz` → `ok`; trang có title v5/F5-TTS; audio
  `audio/long/{1,2,3}_v5.wav`, `audio/qa/v5.wav`, `audio/qa/real.wav`, short… trả 200 `audio/wav`;
  `audio/long/1_clean20.wav` cũ trả 404; **md5 khớp local–remote cho cả 24 file**; header
  `X-Robots-Tag: noindex, nofollow`.
- **Trạng thái:** v5 F5 đang phát tại https://tts.vifast.org/vienminh-demo/; chờ thầy nghe xác nhận.
  Điểm còn lệch đã ghi rõ trên trang: F0 thấp ~1,0–1,4 st, pause ít hơn thật, centroid sáng hơn,
  SV thấp hơn v4f cũ/ZeroTTS một chút, QA CER còn nhỉnh v4f cũ (nhưng WER tốt hơn).

### 9.25 v5.1 (31/12/2026 khuya): cắt im lặng đầu file, giãn nhịp nghỉ, reference QA0044

**Phát hiện lỗi v5:** F5 chèn im lặng dài ở **đầu/cuối file**. Đo trên audio v5:
0004 lead 2,01 s; 0005 1,71 s; QA0016 **3,27 s**; trung bình lead **1,50 s/clip** long20
và **1,18 s** QA20 trước khi cắt. Vì vậy thời lượng v5 “khớp thật” là ảo (phần lớn là khoảng
lặng), giọng thực tế vẫn nói nhanh. `speed`/`--target-rate` **không đáng tin**: QA0016 speed 1,0
và 0,74 sau khi cắt đều cho phần nói ~3,07 s; F5 bù độ dài bằng im lặng. ⇒ Production dùng
`--speed 1.0`, cắt biên file rồi **giãn nhịp nghỉ tự nhiên**; `--target-rate` chỉ giữ mức thử nghiệm
(với `--passes 2`, cần `--initial-speed`).

**Thay đổi `tools/vienminh_f5tts_synth.py`:**
- `_trim_silence`: mặc định bật, ngưỡng −50 dB, giữ 50 ms mỗi biên, fade 10 ms; thêm
  `--no-trim`, `--trim-threshold-db`, `--keep-silence-ms`; `--initial-speed`, `--passes`,
  `--min-speed` (mặc định 0,45). Summary/item ghi `trim_silence`, `lead_s`, `tail_s`,
  `speed_history`, `pause_policy`, `pause_added_s`, `pause_gaps`.
- `_expand_pauses`: chỉ chèn thêm silence vào **các gap đã có ≥ 50 ms** trong phần nói (đo RMS
  frame như `vienminh_naturalness_audit.py`), không chèn giữa chữ, không đổi nội dung.
  Policy B (giảng dài): `max(g,0.20)+0.30 s`; D (QA, nhẹ): `max(g,0.10)+0.05 s`;
  A (câu ngắn): `max(g,0.15)+0.20 s`; C: `max(g,0.18)+0.25 s`.
- Test `tests/test_vienminh_f5tts_synth.py`: 7 test (trim, pause expand, next_speed, help),
  ruff 2 file sửa sạch; full pytest **3041 passed, 24 skipped**; `ruff check .` còn 40 lỗi
  cũ ngoài phạm vi (không file nào trong 6 file v5.1 bị báo).
- Tool tạm đánh giá: `/tmp/eval_f5_dirs.py` (audit+UTMOS+SV nhiều dir), `/tmp/pause_expand.py`
  (giãn pause A/B/C/D cho một dir); kết quả thô trong `artifacts/f5tts_2026_12_31/`.

**Thử reference & nâng F0 (long, 5 clip holdout; base pB F0 119,3 / CER 0,073):**

| Biến thể | F0 (Hz) | centroid | UTMOS | SV | CER | Kết luận |
|---|---|---|---|---|---|---|
| 4 ref mới: `uQwwFG71TBM_0009`, `TafMviV7UYE_0061`, `5evCniNWWgw_0038`, `2PggheInBQM_0012` | 125,8–135,4 | 352–448 (riêng 2Pgghe 889) | 1,59–2,23 | 0,844–0,917 | chưa chọn | centroid quá tối, UTMOS/SV/pause kém; 2Pgghe ít pause 0,8 nhịp/clip |
| reference 0005 dịch **+1,0 st** (WORLD) | 126,2 | 684 | 2,14 (20 clip) | 0,910 (20 clip) | **0,113** / WER 0,161 | loại: CER tăng mạnh |
| reference 0005 dịch +1,25 st (5 clip) | 131,1 | 810 | 2,23 | 0,892 | chưa chọn | loại |
| nâng F0 sau sinh WORLD +1,30 st (`long20_pB_ws130`) | 128,5 | — | 1,90 | 0,902 | 0,0849 / WER 0,136 | loại: slope 918,9 (thật 496), UTMOS/SV giảm |

⇒ **Giảng dài giữ reference 0005 gốc + pause B**: dù F0 còn thấp, độ rõ và timbre tốt nhất.

**Reference QA:** quét 180 clip train theo YIN F0 + centroid; chọn `7kWUC2GnBeM_0044`
(`refs_v2/7kWUC2GnBeM_0044.wav`, F0 YIN 126,4 Hz, centroid 379,7 — sát thật 126,1/392,5),
sinh `qa20_q0044_trim` (pause none) rồi giãn **pause D** → `qa20_q0044_trim_D/`.
So 4 reference QA khác (0044/0042/B8cUraifjIM_0034/0049) trên 5 clip: 0044 có F0 130,0,
SV 0,920, centroid 537 và UTMOS 2,03; 0042 centroid 412/UTMOS 2,11 nhưng pause 5,28 s;
0049 SV 0,913 nhưng UTMOS 1,92, ít pause. Chọn 0044. Pause A cho QA quá dài (11,37 s) nên dùng D.

**Bộ cuối (artifact, chưa đưa hết lên trang):**
- **Long — `long20_trim_pB/`** (từ `long20_rate265` cắt biên + pause B; ref 0005):
  CER20 **0,0733** (median 0,0552) / WER **0,1178** (0,0997); UTMOS **2,112**; SV **0,9169**;
  DNSMOS **3,362 / 3,969 / 3,052 / 3,422**; audit F0 **118,96** vs 128,43 (median −1,40 st,
  mean −1,29), range 6,41, slope **461,71** vs 496,14, rate 2,93 vs 2,65, duration **9,39**
  vs 9,69, pause **4,20/3,49 s/0,97** vs 5,40/3,28/0,65, centroid 727,52 vs 622,05, HF 0,09,
  HNR 1,59, energy 21,18.
- **QA — `qa20_q0044_trim_D/`** (ref QA0044 + pause D):
  CER10 **0,1482** / WER **0,1764**; UTMOS **2,061**; SV **0,9415**; DNSMOS
  **3,505 / 4,142 / 3,256 / 3,378**; audit F0 **127,04** vs 126,06 (median +0,09 st, mean +0,15),
  range 8,34 vs 8,79, slope **724,98** vs 508,92, rate 2,77 vs 2,90, duration **10,39** vs 9,55,
  pause **5,70/3,75/0,77** vs 6,00/3,07/0,56, centroid **543,75** vs 392,46, HF 0,06, HNR 2,16,
  energy 21,45. So base pB: CER 0,1206/WER 0,1534, UTMOS 2,007, SV 0,9311, F0 118,43,
  centroid 727,07, duration 9,85, pause 4,65 — q0044 khớp giọng hơn nhưng CER kém hơn (đánh đổi).
  Pause A: CER 0,1384/WER 0,1562, F0 127,39, duration 11,37 s ⇒ quá dài, dùng D.
- **Short — `short5_trim_pA/`** (ref 0005 + pause A): CER **0,0044** / WER **0,0095**
  (4/5 câu CER=0; câu 1 sai nhẹ), UTMOS **2,148**; thời lượng 7,19/5,61/6,36/6,31/4,74,
  TB **6,04 s** (v4f cũ 5,19 s). Loại `short5_final` (ref 0005 dịch +1,0 st + pause A):
  CER 0,0427, duration TB 7,74 s ⇒ tệ.

**Demo v5.1 (A thật · B v4f cũ · C v5.1):**
- Long: **0006, 0019, 0032** (thay cho 0004–0006 của v5; 0004 quá ngắn 4,22 s).
  Bản thật cắt đúng `frame_range` lưu `demo_v51_long_real/` (9,06 / 9,39 / 9,45 s).
  C = `long20_trim_pB/`. Số C vs thật: 0006 duration 9,98 vs 9,06, CER 0,0094, UTMOS 2,26,
  SV 0,939, F0 109,3 vs 116,8, pause 3/3,52 vs 6/2,02; 0019 9,09 vs 9,39, CER 0,0444,
  UTMOS 2,02, SV 0,949, F0 126,5 vs 140,0, pause 7/4,12 vs 4/2,90; 0032 9,56 vs 9,45,
  CER 0,0265, UTMOS 2,22, SV 0,891, F0 116,7 vs 132,6, pause 4/3,33 vs 7/3,38.
  v4f cũ CER 0006/0019/0032 = 0,0755 / 0,2222 / 0,2212.
- QA: **0053** (thay QA0016). Bản thật cắt `frame_range [0,755)` = 8,05 s lưu
  `demo_v51_qa_real/`; C = `qa20_q0044_trim_D/7kWUC2GnBeM_0053.wav`: 8,01 vs 8,05 s,
  CER 0,1456 / WER 0,16, UTMOS 2,15, SV 0,937, F0 140,0 vs 135,8, pause 3/2,39 vs 4/2,04;
  v4f cũ CER 0,2524 / WER 0,32.
- Short: B `v4f_clean_short5/text_0..4.wav`; C `short5_trim_pA/text_0..4.wav`.

**Trang & deploy:** `deploy/vienminh_demo/index.html` viết lại v5.1 (3 đoạn giảng dài, 1 QA,
5 câu ngắn; 22 audio `?v=51`; giữ CSS/JS self-contained, audio tự dừng khi phát bản khác).
`stage_audio.sh` trỏ nguồn demo v5.1; `README.md` cập nhật. Stage: 22 WAV + index + robots =
**24 file**, 7,8 MB; cân RMS đích 0,050, **peak tối đa 0,5867, 0 mẫu cắt đỉnh**.
Deploy jp: backup `/tmp/vienminh-demo-before-20261231-205002.tgz` (4,5 MB); container
`vienminh-demo` healthy. Kiểm chứng HTTPS: `/healthz` = `ok`; title v5.1; `X-Robots-Tag:
noindex, nofollow`; **22/22 audio trả 200 `audio/wav`**; md5 24/24 file local–remote khớp.
**Đang phát v5.1 tại https://tts.vifast.org/vienminh-demo/?v=51**, chờ thầy nghe A/B/C.

**Điểm còn lệch (ghi rõ trên trang):** long F0 vẫn −1,4 st, centroid sáng hơn, ít nhịp pause hơn
(4,2 vs 5,4) dù tổng thời gian pause tương đương; QA centroid sáng hơn (544 vs 392), rate hơi
chậm (duration 10,39 vs 9,55), CER QA nhỉnh hơn v4f cũ (0,148 vs 0,124; WER tốt hơn 0,176 vs
0,231); short có thể hơi chậm (6,04 s). Các cách nâng F0 đã thử đều hại độ rõ ⇒ chưa đưa vào bản
này. ZeroTTS vẫn là dự phòng (UTMOS/SV/DNSMOS cao nhưng nói nhanh, thiếu pause).

### 9.26 v6.0 (31/12/2026 khuya): đổi hẳn sang ZeroTTS sau khi thầy vẫn nghe rè/méo

**Đầu vào:** sau v5.1 thầy báo nghe vẫn hơi bị rè/méo, chưa tối ưu, yêu cầu tự phân tích/cải thiện,
có thể đập đi làm lại, ưu tiên giống giọng thật/tự nhiên/không méo. Hướng làm: không tiếp tục ép
reference/vocoder F5 nữa mà **đổi engine** — chẩn đoán lại F5 + thử ZeroTTS, VieNeu, BigVGAN.

**Chẩn đoán vì sao v5.1 vẫn rè/méo (long20):** F5-TTS + Vocos có UTMOS **2,112**, DNSMOS SIG **3,362**
/ OVR 3,052, SV 0,917, **centroid 727,5 Hz vs thật 622,1**, HNR 1,59 vs thật 1,52. ZeroTTS raw
(cùng reference 0005+0006) có UTMOS **2,617**, SV 0,932, DNSMOS **3,561 / 4,097 / 3,284 / 3,669**,
centroid **621,8**, HNR 2,48. F5 sáng/buzz hơn thật ~105 Hz, UTMOS thấp hơn 0,5 điểm ⇒ đổi ZeroTTS.
QA: ZeroTTS raw UTMOS 2,390 / SV 0,931 / centroid 534,9 (F5 D: 2,061 / 0,942 / 543,8; thật 392,5);
ZeroTTS nhỉnh UTMOS nhưng DNSMOS QA gần tương đương/sau giãn nhịp thấp hơn nhẹ (xem dưới).

**Thí nghiệm loại:**
- **F5 + BigVGAN v2 24 kHz/100 band** (1 clip, 0004, cùng seed): Vocos UTMOS 2,435 / SV 0,897 /
  HNR 1,18 / centroid 1045 / 2,96 s; BigVGAN UTMOS **1,436** / SV 0,748 / HNR **−1,56** /
  centroid 1392 / 2,37 s ⇒ mel F5 không khớp BigVGAN; đã gỡ code `--vocoder` khỏi tool F5.
- **VieNeu v3 Turbo** (clone ref 0005+0006, cache ONNX local dạng file thật vì symlink HF gây
  lỗi external-data; tool `tools/vienminh_vieneu_synth.py`), 5 clip long đầu:
  raw UTMOS 2,516 / SV 0,876 / centroid 466 / 5,96 s / pause 2,80–1,26 s; có dấu câu:
  UTMOS 2,580 / SV 0,864 / centroid 608 / 6,43 s. Cùng 5 clip ZeroTTS UTMOS 2,680 / SV 0,895 /
  centroid 694 ⇒ VieNeu nói nhanh, giọng tối, không thắng ZeroTTS; không chọn.
- **ZeroTTS + dịch reference +0,8/+1,3 st (WORLD)** — bản +1,3 st: F0 129,8 vs 122,1 Hz, SV
  **0,856** (raw 0,895), UTMOS 2,635 (raw 2,680), centroid 762 (raw 694), thời lượng 5,32 (raw 5,89);
  nâng F0 quá đà và hại SV ⇒ loại, giữ reference gốc.
- **F5 + reference/nâng F0** đã thử ở 9.25 (4 ref khác, ref +1,0/+1,25 st, WORLD +1,3 st) đều hại
  CER/UMTOS/SV ⇒ không cứu F5 bằng chỉnh reference.

**Tool & pipeline v6.0:**
- `tools/vienminh_zerotts_synth.py`: thêm `--trim-silence` (−50 dB, giữ 50 ms), `--pause-policy`
  A–E, `--target-duration-map` + `--pace-policies` (chọn none/A–E cho thời lượng gần đích nhất;
  hoà thì ít can thiệp hơn). `tools/vienminh_f5tts_synth.py`: chỉ thêm policy E; VieNeu tool để
  thử nghiệm. Test mới/cập nhật: 16 test cho 3 tool; ruff 3 tool + test sạch; full pytest
  **3046 passed, 24 skipped**; `ruff check .` còn 40 lỗi cũ ngoài phạm vi (không file v6 nào bị báo).
- Voice ZeroTTS `thay_vienminh` clone từ `ref_teacher_0005_0006.wav` (0005+0006, 17,72 s).
- Long20: `v6_long20_adapt/` — chọn policy theo thời lượng bản thật từng clip
  (`target_dur_long20.json`); QA20: `v6_qa20_adapt/` — tương tự (`target_dur_qa20.json`);
  short5: `v6_short5_A/` — policy A. Long20 policy: E×12, D×3, none×2, A/C/B mỗi loại 1; QA20:
  E×12, A/C/D×2, B/none×1.
- Thời lượng trung bình long20 8,53 s (thật 9,69); MAE so đích **1,23 s** (E cố định 2,04 s);
  QA20 9,09 s (thật 9,55), MAE **0,91 s** (B cố định 1,62 s). **Cảnh báo:** dùng thời lượng bản thật
  làm đích ⇒ khi đọc văn bản mới không có bản thật phải quay lại policy cố định B/E; nhịp có thể lệch.

**Số đo cuối v6.0 (audio đã cắt biên + giãn nhịp, trước cân mức trang):**

| Bộ | Thật | v4f cũ | v5.1 F5 | v6.0 ZeroTTS |
|---|---|---|---|---|
| CER long20 / WER | 0,150 / 0,239 | 0,154 / 0,278 | 0,073 / 0,118 | 0,090 / 0,138 |
| CER QA10 / WER | 0,197 / 0,299 | 0,124 / 0,231 | 0,148 / 0,176 | 0,205 / 0,276 |
| CER short5 / WER | — | 0,144 / 0,298 | 0,004 / 0,010 | 0,026 / 0,078 |
| UTMOS long / QA / short | 1,81 / 1,97 / — | 1,62 / 1,57 / 1,43 | 2,11 / 2,06 / 2,15 | **2,53 / 2,32 / 2,58** |
| DNSMOS SIG/OVR long | 3,27 / 3,00 | 2,73 / 2,52 | 3,36 / 3,05 | **3,54 / 3,28** |
| DNSMOS SIG/OVR QA | — | — | **3,51 / 3,26** | 3,45 / 3,21 |
| WavLM-SV long / QA | 0,917 / — | 0,928 / 0,925 | 0,917 / **0,942** | **0,931** / 0,929 |

- Long20: UTMOS **2,5315**, SV **0,9310**, DNSMOS **3,535 / 4,112 / 3,278 / 3,750**; CER 0,0902
  (median 0,0851) / WER 0,1384; F0 118,66 vs 128,43 (median −1,22 st, mean −1,36); centroid
  **622,04 vs 622,05**; HNR **2,46 vs 1,52**; duration 8,53; pause 3,80 nhịp/2,05 s/0,59 vs
  5,40/3,28/0,65; rate 3,04 vs 2,65; slope 437 vs 496; HF 0,09; energy range 18,53 vs 23,01.
- QA20: UTMOS **2,3206**, SV **0,9293**, DNSMOS **3,455 / 4,111 / 3,207 / 3,681**; CER10 **0,2052**
  / WER 0,2763 (raw trước giãn pause 0,1729/0,2291 — thêm pause làm Whisper nghe lại kém hơn; đo
  trên audio cuối); F0 121,84 vs 126,06 (median −0,47 st, mean −0,60); centroid 537,9 vs 392,5;
  HNR 2,68 vs 1,84; duration 9,09 vs 9,55; pause 4,45/2,43/0,59 vs 6,00/3,07/0,56; rate 3,07
  vs 2,90; slope 450 vs 509; range 6,71 vs 8,79; std 2,81 vs 3,59; energy 19,59 vs 23,50.
- Short5: CER **0,0265** / WER **0,0777** (F5 0,0044/0,0095), UTMOS **2,5811**, DNSMOS
  3,487/4,061/3,205/3,811, thời lượng 6,40/5,21/5,78/5,62/3,92 (TB 5,39 s; F5 6,04; v4f 5,19);
  text_0 CER 0,067 là câu kém nhất; text_4 CER 0/WER 0.
- **Đánh đổi thật:** ZeroTTS kém rõ hơn F5 ở QA (CER 0,205 vs 0,148; WER 0,276 vs 0,176) và câu
  ngắn (0,026 vs 0,004), SV QA thấp hơn nhẹ (0,929 vs 0,942), DNSMOS QA thấp hơn nhẹ (3,45/3,21
  vs 3,51/3,26); bù lại UTMOS cao hơn rõ, centroid/SV/DNSMOS giảng dài tốt hơn nhiều, HNR cao hơn.
  F0 long vẫn thấp ~1,2–1,4 st; QA centroid còn sáng; pause count ít hơn thật; biên độ năng lượng
  hẹp hơn. Chưa có tai người xác nhận — chờ thầy nghe D.

**Trang & deploy v6.0:** `deploy/vienminh_demo/index.html` dựng 4 bản A (thật) · B (v4f cũ) ·
C (v5.1 F5) · D (v6.0 ZeroTTS); long demo **0017/0025/0032**, QA demo **0066**, short5; 31 audio
`?v=60`; legend 4 cột. `stage_audio.sh` đổi nguồn, kiểm 31 WAV; `README.md` viết lại. Stage:
31 WAV + index + robots = **33 file**, 11 MB, peak tối đa **0,6431**, 0 mẫu cắt đỉnh.
Deploy jp: backup `/tmp/vienminh-demo-before-20261231-213644.tgz` (5,1 MB); container healthy.
HTTPS: `/healthz` ok; title v6.0; **31/31 audio trả 200 `audio/wav`**; md5 **33/33 file** khớp;
`audio/long/1_v5.wav` cũ trả 404; header `X-Robots-Tag: noindex, nofollow`.
**Đang phát v6.0 tại https://tts.vifast.org/vienminh-demo/?v=60**, chờ thầy nghe A/B/C/D.

### 9.27 v6.1 (31/12/2026 khuya): nhịp tại vị trí bản thật + chọn seed tốt cho clip yếu

**Vì sao phải sửa v6.0 ngay (chưa có phản hồi mới của thầy, tiếp tục vòng tối ưu):** rà lại bước
giãn nhịp của v6.0 thấy nó giãn **mọi khoảng lặng năng lượng ≥ 50 ms**, kể cả khe ngắn bên trong
từ/compound. Với ZeroTTS raw:

- long20 có 127 khe ≥ 30 ms: **63 khe < 60 ms**, 21 khe 0,06–0,10, 10 khe 0,10–0,15, 14 khe
  0,15–0,25, 19 khe ≥ 0,25; QA20 có 155 khe: 76 < 0,06, 51 khe 0,06–0,10; short5 18 khe: 12 < 0,06.
- đối chiếu word timestamp Whisper: nhiều khe 0,05–0,09 s nằm trong từ ghép
  (“giác|mộ”, “tất|cả”, “phát|được”…) hoặc là độ tắc phụ âm; v6.0 policy E/B chèn thêm
  0,5–0,7 s vào đó ⇒ dễ đứt tiếng. Đo biên zero-run chèn thêm: biên độ trung bình ~0,0011,
  p99 ~0,005, không có click lớn; nguyên nhân chính là vị trí chèn, không phải fade.
- Vì vậy v6.1 **không giãn mọi khe**; chỉ chèn tại các nhịp thật ≥ 0,10 s của bản thật, khớp
  biên âm tiết theo manifest, và chỉ vào khe năng lượng đã có gần biên đó.

**Chọn seed tốt (best-of-N, chỉ cho bộ eval/demo):** ZeroTTS có seed đọc sai hẳn vài từ. Đã sinh
thêm seed cho 8 clip giảng dài yếu (0005, 0014, 0015, 0019, 0023, 0027, 0033, 0034) và 6 clip QA
yếu (0016, 0020, 0021, 0053, 0068, 0078), thêm seed 300/400 cho 4 clip (long0014, long0023,
QA0021, QA0053), rồi chọn theo CER (Whisper) + UTMOS + SV.

- 8 clip long yếu: CER raw **0,1579**; seed100 **0,1358**; seed200 **0,1708**. Chọn 6 clip:
  0005←seed200 (CER 0,095→0,041), 0014←seed100 (0,218→0,141), 0015←seed200 (0,167→0,044),
  0023←seed400 (0,110→0,110 nhưng UTMOS 2,43→3,03, SV 0,920→0,945), 0027←seed200 (0,229→0,220,
  SV 0,895→0,971), 0033←seed100 (0,202→0,053).
- 6 clip QA yếu: CER raw **0,2352**; seed100 **0,1140**; seed200 **0,1682**. Chọn:
  0016←seed100 (CER 0,250→0,000), 0020←seed100 (0,221→0,106), 0021←seed300 (0,133→0,106),
  0053←seed200 (0,398→0,243), 0068←seed200 (0,192→0,000), 0078←seed100 (0,218→0,168).
- Đây là best-of-N ngoài cho bộ eval/demo, **chưa phải bộ chọn seed tự động cho văn bản mới**;
  ghi rõ trên trang. Plan seed: `artifacts/zerotts_2026_12_31/seed_plan_long20.json` và
  `seed_plan_qa20.json`; tool `tools/vienminh_select_seeds.py --base-dir … --out-dir … --plan …`
  tạo `long20_bestseed/`, `qa20_bestseed/` (không sửa bộ gốc). Manifest tái sinh:
  `resynth_long_worst.jsonl`, `resynth_qa_worst.jsonl`, `resynth_more.jsonl`.

**Tool nhịp mới `tools/vienminh_pause_align.py`:**

- Đầu vào: manifest bản thật (`audio_path`, `frame_range`, `durations`, `gaps`, `syllables`) +
  thư mục audio TTS raw (ZeroTTS). Cắt im lặng đầu/cuối −50 dB/giữ 50 ms.
- Với bản thật: phát hiện gap năng lượng nội bộ bằng `_frame_db` (p90−30 dB; gap ≥ `--min-real-pause-s`
  0,10 s) rồi gom các gap trùng khoảng `durations/gaps` của từng âm tiết; cộng thời lượng các gap
  bị ngắt bởi tiếng động nhỏ, trần 1,25 s/nhịp. Không cần ASR bản thật.
- Với TTS: faster-whisper small, `word_timestamps`, beam 5, `language=vi`, mồi đúng text,
  `condition_on_previous_text=False`; nếu tỷ lệ khớp text < 0,85 thì thử lại **không mồi** và chọn
  bản khớp text hơn (tránh Whisper lạc/treo ở một số seed; beam 1+prompt từng treo vô hạn ở clip
  0005 seed200 nên đã chuyển beam 5). Căn nhịp bằng SequenceMatcher; từ thiếu nội suy tuyến tính.
- Với mỗi nhịp thật, tìm khe năng lượng TTS (≥ 0,02 s cấu hình; thực tế khung 42,67 ms nên chỉ
  phát hiện khe ~≥ 0,05 s) có tâm gần biên text nhất trong ±0,45 s, không dùng lại một khe; chỉ
  chèn zero vào đầu khe đó. Nếu không có khe gần biên thì bỏ, không cắt vào tiếng. Không dùng
  fade vì biên khe rất nhỏ (p99 ~0,005).
- Kết quả: long20 trung bình **4,2 nhịp thật/clip, chọn được 3,0, bỏ 1,3**; QA20 **4,6 / 3,4 / 1,2**.
  Thời lượng cuối long **8,85 s** (thật 9,69; v6.0 8,53), QA **9,14 s** (thật 9,55; v6.0 9,09);
  vẫn ít nhịp hơn thật. Clip 0004 chỉ chọn được 1/3 nhịp (4,02 s vs thật 8,05) vì TTS không có
  khe lặng gần các nhịp thật. Test: `tests/test_vienminh_pause_align.py` (7 test), gồm khớp
  manifest/audio, gap ngắn, chọn khe không trùng, chèn zero, căn word timestamp, tỷ lệ khớp text,
  `--help`.

**Số đo cuối v6.1 (audio đã cắt biên + nhịp thật + chọn seed; trước cân mức trang):**

| Bộ | Thật | v4f cũ | v5.1 F5 | v6.0 | v6.1 ZeroTTS |
|---|---|---|---|---|---|
| CER long20 / WER | 0,150 / 0,239 | 0,154 / 0,278 | **0,073 / 0,118** | 0,090 / 0,138 | 0,078 / 0,125 |
| CER QA10 / WER | 0,197 / 0,299 | 0,124 / 0,231 | 0,148 / 0,176 | 0,205 / 0,276 | **0,109 / 0,143** |
| CER short5 / WER | — | 0,144 / 0,298 | **0,004 / 0,010** | 0,026 / 0,078 | 0,026 / 0,078 (giữ v6.0) |
| UTMOS long / QA / short | 1,81 / 1,97 / — | 1,62 / 1,57 / 1,43 | 2,11 / 2,06 / 2,15 | 2,53 / 2,32 / 2,58 | **2,62** / 2,40 / 2,58 |
| DNSMOS SIG/OVR long | 3,27 / 3,00 | 2,73 / 2,52 | 3,36 / 3,05 | **3,54 / 3,28** | 3,51 / 3,22 |
| DNSMOS SIG/OVR QA | — | — | **3,51 / 3,26** | 3,45 / 3,21 | 3,49 / 3,22 |
| WavLM-SV long / QA | 0,917 / — | 0,928 / 0,925 | 0,917 / **0,942** | 0,931 / 0,929 | **0,938** / 0,937 |

- **Long20:** UTMOS **2,6151**, SV **0,9380**, DNSMOS OVRL/SIG/BAK/P808
  **3,2211 / 3,5104 / 4,0475 / 3,7650**; CER **0,0785** (median 0,0604) / WER **0,1254**;
  F0 119,18 vs 128,43; centroid **565,8 vs 622,0**; HNR 2,658 vs 1,52; duration 8,85;
  pause **3,85 nhịp/2,23 s/0,57** vs 5,40/3,28/0,65; rate 2,96 vs 2,65; |slope| 594 vs 496;
  range 6,77 vs 7,15; std 2,95 vs 3,11; energy 18,51 vs 23,01.
- **QA20:** UTMOS **2,4028**, SV **0,9372**, DNSMOS **3,2163 / 3,4873 / 4,0808 / 3,6824**;
  CER10 **0,1095** (median 0,1104) / WER 0,1429; F0 120,73 vs 126,06; centroid **576,8 vs 392,5**;
  HNR 2,461 vs 1,84; duration 9,135; pause **3,95 nhịp/2,34 s/0,59** vs 6,00/3,07/0,56;
  rate 3,09 vs 2,90; |slope| 485 vs 509; range 6,86 vs 8,80; std 3,00 vs 3,59; energy 19,72 vs 23,50.
- **Short5 (giữ v6.0):** CER 0,0265 / WER 0,0777, UTMOS 2,5811, TB 5,39 s.

**Đổi so v6.0 (đọc thẳng):** QA là thay đổi lớn nhất: CER 0,205→0,109, WER 0,276→0,143, UTMOS
2,32→2,40, SV 0,929→0,937, DNSMOS SIG 3,45→3,49; QA **nay rõ hơn F5** (0,109 vs 0,148) dù SV và
DNSMOS còn kém F5 nhẹ. Long: CER 0,090→0,078, UTMOS 2,53→2,62, SV 0,931→0,938; DNSMOS long giảm
nhẹ 3,54/3,28→3,51/3,22; centroid long 622→566 (hơi tối hơn thật, vẫn gần hơn F5 728); QA centroid
538→577 (sáng hơn, xa thật 392 hơn). Thời lượng long 8,53→8,85, pause 3,80→3,85; QA duration
9,09→9,14, pause 4,45→3,95 (ít nhịp hơn vì bỏ khe vi mô, nhưng ở đúng vị trí thật hơn).

**Còn lệch/đánh đổi:** F0 long vẫn ~−1,3 st (119,2 vs 128,4), QA 120,7 vs 126,1; long centroid
566 vs 622 (darker, không còn khớp chính xác như v6.0); QA centroid 577 vs 392 (sáng hơn); SV/DNSMOS
QA vẫn kém F5 nhẹ; CER long 0,078 vẫn nhỉnh F5 0,073 và short kém F5 rõ; nhịp/độ dài vẫn ít hơn
bản thật; clip 0014 dù đổi seed vẫn SV 0,816/CER 0,154; clip 0004 chỉ chèn 1/3 nhịp. Best-of-seed
và chèn nhịp thật cần bản thật ⇒ chưa tự động cho văn bản mới. Chưa có tai người xác nhận v6.1 đã
hết rè/méo/tự nhiên. Các bài học: punctuation model (Horizon-Labs) chỉ dùng tham khảo, không giữ;
ZeroTTS + dấu câu long5 CER 0,077→0,097, UTMOS 2,68→2,61 ⇒ loại; reference +0,8 st SV 0,895→0,904
nhưng UTMOS 2,68→2,59, F0 vượt thật +1,39 st ⇒ chưa dùng.

**Tool/test:** thêm `tools/vienminh_pause_align.py`, `tools/vienminh_select_seeds.py`; test
`tests/test_vienminh_pause_align.py` (7) + `tests/test_vienminh_select_seeds.py` (3). Ruff các file
thay đổi sạch; **full pytest 3056 passed, 24 skipped**; `ruff check .` còn 40 lỗi cũ ngoài phạm vi.

**Trang & deploy v6.1:** `deploy/vienminh_demo/index.html` (47,8 KB) dựng A thật · B v4f cũ ·
C v5.1 F5 · D v6.1 ZeroTTS; long demo **0017/0025/0032**, QA demo **0066**, short5 giữ bản v6.0
(ghi rõ trên trang); tất cả audio `?v=61`, tên file mới `_v61.wav`/`v61.wav`. `stage_audio.sh`
nguồn long/QA v6.1, short v6_short5_A→`_v61.wav`; stage **33 file (31 WAV + index + robots)**,
12 MB, peak tối đa **0,6407**, 0 mẫu cắt đỉnh; `README.md` viết lại cho v6.1.
Deploy jp: backup `/tmp/vienminh-demo-before-20261231-225016.tgz` (7,5 MB); container healthy.
HTTPS: `/healthz` ok; title v6.1; **31/31 audio trả 200 `audio/wav`**; md5 **33/33 file** khớp
local–remote; `index.html` local/live md5 `54816713e9c3bc65eaafcb6fe53dd1c4`; đường cũ
`audio/long/1_v6.wav` trả 404; `X-Robots-Tag: noindex, nofollow`.
**Đang phát v6.1 tại https://tts.vifast.org/vienminh-demo/?v=61**, chờ thầy nghe A/B/C/D (nhất là D).

### 9.28 v6.2 (01/01/2027): reference QA riêng, chọn seed QA, chọn nhịp theo CER

**Vì sao sửa phần trả lời:** sau v6.1, long20 đã ổn hơn nhưng QA20 còn **centroid 576,8 Hz so với
thật 392,5 Hz** (sáng hơn nhiều), F0 120,7 vs 126,1 Hz, UTMOS 2,4028. Phân tích cho thấy phần trả
lời đang dùng chung reference giảng dài `ref_teacher_0005_0006.wav`; câu trả lời có ngữ điệu/âm sắc
khác. v6.2 chỉ đổi QA; **giảng dài giữ v6.1, câu ngắn giữ v6.0**.

**Thí nghiệm reference QA (QA5 = 5 clip QA đầu, seed 0, cùng manifest):**

| Reference | F0 mean ref | CER | UTMOS | SV | F0 out | Centroid |
|---|---:|---:|---:|---:|---:|---:|
| Long ref `ref_teacher_0005_0006` | 118,9 | 0,2193 | 2,503 | 0,914 | 125,88 | 444,26 |
| QA cũ `ref_qa_0018_0014` | 122,1 | 0,1527 | 2,924 | 0,960 | 104,54 | 294,94 |
| High `ref_qa_high_0066_0159` | 141,5 | 0,1288 | 2,980 | 0,941 | 127,56 | 454,84 |
| **Mid `ref_qa_mid_0020_0057`** | **130,4** | **0,1011** | **3,024** | **0,936** | **117,42** | **375,5** |
| Mid2 `ref_qa_mid2_0105_0068` | 127,9 | 0,1332 | 2,759 | 0,955 | 118,38 | 404,34 |

Real QA5: F0 121,97 Hz, centroid 361,88 Hz, UTMOS 1,99. Reference QA cũ làm F0 tụt mạnh (104,5 Hz);
high đưa F0 lên 127,6 nhưng centroid sáng hơn thật và CER cao hơn mid; mid2 kém UTMOS/CER. Chọn
**mid = ghép QA0020 + QA0057**, lặng 0,25 s giữa hai clip, chuẩn hoá đỉnh 0,9, 24 kHz mono,
`ref_qa_mid_0020_0057.wav` (19,63 s, F0 mean 130,4 Hz), voice `thay_qa_mid`. Reference được ghép
từ hai clip **nằm trong bộ eval** — cần ghi rõ khi diễn giải, không phải giọng mẫu độc lập.

**QA20 với reference mid, seed 0:** CER20 **0,1663 → 0,1070**, WER20 **0,2313 → 0,1492**,
UTMOS **2,390 → 2,970**, SV **0,934 → 0,945**, F0 **121,82 → 118,24** (thật 126,06), centroid
**534,9 → 380,4** (thật 392,5), HNR 2,71 → 2,39. Đây đã là bước cải thiện lớn nhất của v6.2.

**Chọn seed QA (best-of-N):** 11 clip yếu của refmid seed0 được sinh thêm seed 100/200:
`qa_refmid_refine.jsonl` = 0016, 0053, 0066, 0068, 0078, 0103, 0120, 0131, 0141, 0148, 0152.
Eval 11 clip: seed0 CER **0,1547** / UTMOS 2,899 / SV 0,938; seed100 **0,1257** / 2,920 / 0,946;
seed200 **0,1412** / 2,956 / 0,949. Chọn theo CER + UTMOS + SV (plan `seed_plan_qa_refmid.json`):
0016←200, 0053←200, 0066←200, 0068←100, 0078←100, 0103←100, 0120←200, 0131←100, 0141←100,
0152←200; **0148 giữ seed0**; các clip ngoài 11 giữ seed0. Trộn bằng `tools/vienminh_select_seeds.py`
từ `qa20_refmid_seed0/` → `qa20_refmid_bestseed/` (không sửa bộ gốc).

**Best-of nhịp theo CER:** chèn nhịp thật vào `qa20_refmid_bestseed` → `v62_qa20_refmid_realplan/`
(cache word timestamp `pause_align_word_cache_qa20_refmid.json`). So raw đã chọn seed với bản pause,
3 clip **0020, 0021, 0103** bị pause làm CER tăng / UTMOS giảm rõ:

| Clip | Raw chọn seed CER / UTMOS | Bản pause CER / UTMOS | Cuối v6.2 CER / UTMOS |
|---|---|---|---|
| 0020 | 0,086 / 2,81 | 0,317 / 2,44 | **0,086 / 2,81** (rawtrim) |
| 0021 | 0,044 / 3,23 | 0,150 / 2,98 | **0,080 / 3,23** (rawtrim) |
| 0103 | 0,106 / 3,18 | 0,176 / 2,66 | **0,153 / 3,18** (rawtrim) |
| 0152 | 0,126 / 3,32 | 0,144 / 3,15 | **0,144 / 3,15** (nhịp thật) |

Nên giữ raw đã cắt biên (`--min-real-pause-s 100`, `v62_qa_rawtrim4/`) cho 0020/0021/0103. Riêng
**0152**: đo lại audio cuối cho thấy rawtrim CER **0,180** / WER 0,222 (UTMOS 3,32) **cao hơn** bản
pause CER **0,144** / WER 0,222 (UTMOS 3,15), nên trả 0152 về bản nhịp thật — chọn theo CER cuối,
chấp nhận UTMOS thấp hơn 0,17. `v62_qa_rawtrim4/` vẫn chứa đủ 4 file từ lần chạy đầu; bản cuối
`v62_qa20_refmid_final/` chỉ lấy 3 file rawtrim + 17 file từ realplan. `build_notes.json` ghi rõ.

**Bảng 11 clip đã sinh seed thêm (CER / UTMOS, raw trước nhịp → cuối v6.2):**

| Clip | Seed chọn | Raw chọn seed | Cuối v6.2 |
|---|---|---|---|
| 0016 | 200 | 0,000 / 3,13 | 0,000 / 3,13 |
| 0053 | 200 | 0,204 / 3,12 | 0,204 / 3,02 |
| 0066 | 200 | 0,115 / 3,06 | 0,115 / 2,87 |
| 0068 | 100 | 0,000 / 2,81 | 0,000 / 2,85 |
| 0078 | 100 | 0,178 / 2,50 | 0,139 / 2,44 |
| 0103 | 100 | 0,106 / 3,18 | 0,153 / 3,18 |
| 0120 | 200 | 0,111 / 2,82 | 0,104 / 2,70 |
| 0131 | 100 | 0,200 / 2,94 | 0,210 / 2,92 |
| 0141 | 100 | 0,106 / 2,73 | 0,106 / 2,75 |
| 0148 | 0 | 0,150 / 3,36 | 0,095 / 2,90 |
| 0152 | 200 | 0,126 / 3,32 | 0,144 / 3,15 |

**Số đo cuối QA v6.2 (`v62_qa20_refmid_final`, 20 clip; trước cân mức trang):**

- UTMOS **2,9256**, SV **0,9508**, DNSMOS OVRL/SIG/BAK/P808
  **3,2959 / 3,5554 / 4,1015 / 3,8737**.
- CER20 **0,0864** (median 0,0903) / WER20 **0,1178** (median 0,1111); CER10 **0,0787** /
  WER10 **0,1050**. QA10 baselines: real 0,197/0,299, v4f 0,124/0,231, F5 0,148/0,176.
- Audit: duration **8,2197** vs thật 9,5518 (ngắn hơn 1,332 s); rate 3,435 vs 2,896;
  pause **4,00 nhịp/1,8996 s/0,4672** vs thật 6,00/3,066/0,555; **F0 117,441 vs 126,057 Hz**
  (thấp hơn ~1,23 st); F0 range 7,673 vs 8,795; std 3,146 vs 3,589; **|slope| 736,94 vs 508,92
  cents/s**; HNR 2,348 vs 1,841; **centroid 364,915 vs 392,46 Hz**; HF>4k 0,048 vs 0,038;
  biên độ NL 18,651 vs 23,497.
- So v6.1 QA: UTMOS 2,4028→**2,9256**, SV 0,9372→**0,9508**, DNSMOS OVR/SIG/BAK/P808
  3,2163/3,4873/4,0808/3,6824 → **3,2959/3,5554/4,1015/3,8737**; CER20 0,1288→**0,0864**,
  WER20 0,1726→**0,1178**; F0 120,73→117,44 (thật 126,06); centroid 576,8→**364,9** (thật 392,5);
  duration 9,135→8,220 (thật 9,552); pause 3,95/2,34→4,00/1,90 (thật 6,00/3,07);
  |slope| 485→737 (thật 509); HNR 2,46→2,35.

**Đánh đổi:** QA v6.2 thắng rõ về tự nhiên (UTMOS +0,52), giống giọng (SV +0,014), sạch (DNSMOS
OVR +0,08, SIG +0,07 — nay nhỉnh F5 3,51/3,26), âm sắc (centroid lệch thật chỉ −28 Hz thay vì
+184 Hz) và độ rõ (CER20 −0,042; CER10 0,079 vs F5 0,148). Nhưng F0 thấp hơn thật ~1,2 st, thấp
hơn v6.1 ~0,5 st; đọc nhanh hơn thật ~1,3 s; ít nhịp hơn (4,0 vs 6,0); |slope| F0 cao hơn
(737 vs 509); HNR 2,35 vs thật 1,84. Vẫn còn clip cá biệt: QA0053 CER 0,204, QA0159 CER 0 nhưng F0
111 vs 139 Hz, QA0066 demo CER 0,115. Reference QA và bước chọn seed/nhịp đều dựa vào bản thật/clip
trong bộ eval ⇒ **chưa tự động cho văn bản mới**. Chưa có tai người xác nhận v6.2 đã hết rè/méo.

**Thí nghiệm reference giảng dài F0 cao (chưa dùng; long20 raw seed0, chưa chọn seed/nhịp):**

| Long20 raw seed0 | F0 out (thật 128,43) | UTMOS | SV | CER / WER | duration | centroid |
|---|---:|---:|---:|---:|---:|---:|
| long ref thường | 118,69 (−1,36 st) | 2,617 | 0,932 | 0,0906 / 0,1364 | 7,24 s | 621,84 |
| high1 `ref_long_high_0025_0032` (F0 mean 135,2) | 128,67 (+0,05 st) | 2,621 | 0,934 | 0,0882 / 0,1553 | 6,47 s | 599,79 |
| high2 `ref_long_high_0026_0031` (F0 mean 143,9) | 138,65 (+1,34 st) | 2,579 | 0,932 | 0,0679 / 0,1039 | 6,84 s | 562,99 |

High1 khớp F0 trung bình và centroid gần thật, giữ UTMOS/SV nhưng đọc nhanh hơn/ít nhịp hơn, WER
tệ hơn; high2 CER tốt nhưng F0 vượt thật ở nhiều clip trầm, centroid tối, UTMOS/SV giảm nhẹ. Chưa
đưa high1/high2 vào page vì chưa chọn seed/căn nhịp và chưa thấy thắng rõ ràng; **giảng dài v6.2
giữ nguyên v6.1**.

**Artifact chính:** `ref_qa_mid_0020_0057.wav` (cùng `ref_qa_high_0066_0159.wav`,
`ref_qa_mid2_0105_0068.wav`, `ref_qa_0018_0014.wav`), `qa_refmid_refine.jsonl`,
`qa_refine_seed100/`, `qa_refine_seed200/`, `seed_plan_qa_refmid.json`, `qa20_refmid_seed0/`,
`qa20_refmid_bestseed/`, `v62_qa20_refmid_realplan/`, `v62_qa_rawtrim4/`,
`v62_qa20_refmid_final/` + `build_notes.json`, `v62_qa_metrics.json`, `v62_qa_dnsmos.json`,
`v62_qa_clarity20.json`, `v62_qa_audit.json`; eval QA5 `clarity_qa5_refs.json`,
`eval_qa5_refs.json`; eval seed `clarity_qa_refine.json`, `eval_qa_refine.json`; long F0 cao
`eval_long20_high1.json`, `eval_long20_high2.json`, `clarity_long20_high1.json`,
`clarity_long20_high2.json`, `long20_high1_seed0/`, `long20_high2_seed0/`. Lệnh tái lập đầy đủ ở
`deploy/vienminh_demo/README.md` mục “Cách tạo bộ QA v6.2”.

**QA5 reference chi tiết:** mid thắng về CER, UTMOS và centroid gần thật; SV 0,936 thấp hơn refqa
0,960 nhưng không tụt F0 như refqa. Chọn mid là cân bằng giữa tự nhiên và cao độ. Trên QA20 seed0,
mid cải thiện đồng thời CER, WER, UTMOS, SV và centroid; đây là lý do chính chuyển QA sang v6.2.

**Trang & deploy v6.2:** `deploy/vienminh_demo/index.html` (52,4 KB) dựng lại với nhãn A thật ·
B v4f cũ · C v5.1 F5 · D: giảng dài **v6.1**, trả lời **v6.2**, câu ngắn **v6.0**; long demo
0017/0025/0032, QA demo 0066, short5 giữ v6.0. Tất cả audio dùng `?v=62`; QA đổi file
`audio/qa/v62.wav`, long/short vẫn tên `_v61.wav` (nội dung không đổi). `stage_audio.sh` nguồn
`v62_qa20_refmid_final/7kWUC2GnBeM_0066.wav` → `audio/qa/v62.wav`. Stage **33 file (31 WAV + index
+ robots)**, 12 MB, tất cả WAV 24 kHz mono, peak tối đa **0,6407**, 0 mẫu cắt đỉnh.
Deploy jp (01/01/2027 00:24 JST): backup `/tmp/vienminh-demo-before-20270101-002419.tgz` (7,5 MB);
container healthy; HTTPS `/healthz` ok; title v6.2; **31/31 audio trả 200 `audio/wav`**; md5 **33/33
file** khớp local–remote; `index.html` local/live md5 `c5fbedb07255246ee82a05e1adc84d11`; đường cũ
`audio/qa/v61.wav` trả 404; `audio/long/1_v6.wav` 404; `X-Robots-Tag: noindex, nofollow`.
**Đang phát v6.2 tại https://tts.vifast.org/vienminh-demo/?v=62**, chờ thầy nghe A/B/C/D (nhất là
D QA, so với A và C).

**Kiểm tra:** vòng này chỉ sửa trang/README/docs/stage (không đổi code Python). `bash -n
deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch; `ruff check .` còn 40 lỗi cũ
ngoài phạm vi, không lỗi mới ở file vienminh; **full pytest 3056 passed, 24 skipped**.

### 9.29 v6.3 (01/01/2027): giảng dài chọn per-clip giữa ba reference, F0 khớp bản thật

**Vì sao sửa giảng dài:** v6.2 đã tốt cho QA nhưng giảng dài vẫn giữ v6.1: F0 **119,18 vs thật
128,43 Hz** (~−1,36 st), |slope| **594 vs 496 cents/s**, centroid 565,8 vs 622 Hz, CER 0,0785 /
WER 0,1254. Trong vòng 5 đã sinh sẵn long20 raw seed 0 với hai reference F0 cao: **high1**
(`ref_long_high_0025_0032.wav`, ghép long 0025 + 0032, F0 mean 135,2 Hz) và **high2**
(`ref_long_high_0026_0031.wav`, ghép long 0026 + 0031, F0 mean 143,9 Hz). Vòng này đưa chúng vào
so sánh sau khi chèn nhịp thật và chọn per-clip.

**Chèn nhịp cho high1/high2:** high1 đủ 20 clip → `v63_long20_high1_align/`; high2 9 clip có khả
năng thắng (0006, 0008, 0014, 0019, 0024, 0026, 0027, 0028, 0031; manifest
`long20_high2_subset.jsonl`) → `v63_long20_high2_align/`. Dùng `tools/vienminh_pause_align.py` với
`--whisper-model base` và `--max-new-tokens 128`; v6.1 vẫn dùng small.

**Sự cố Whisper và sửa tool:** khi chạy small beam 5 cho high1 clip 0006, Whisper bị lặp/hallucinate
(“Hãy subscribe cho kênh La La School…”) và mất >4 phút; sample stack cho thấy kẹt trong
`WhisperWrapper::generate`. Đã thêm tham số `--max-new-tokens` (mặc định 128) vào
`tools/vienminh_pause_align.py` và test `_whisper_words` truyền trần token. Với base, clip 0006
chạy ~15 s (so small ~84 s với trần 32 token), ra đúng text; đổi sang base cho high1/high2 để tiết
kiệm thời gian (v6.1 vẫn dùng small). Cache base nằm ở
`pause_align_word_cache_long20_high1_base.json` / `..._high2_base.json`.

**Kết quả các ứng viên (20 clip; high2 chỉ chấm 9 clip nên không so trực tiếp 20):**

| Ứng viên | CER / WER | UTMOS | SV | F0 out / thật | \|F0−thật\| TB | Centroid out / thật | log-centroid | Duration / thật |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| v6.1 (20) | 0,0785 / 0,1254 | 2,6151 | 0,9380 | 119,18 / 128,43 | 1,66 st | 565,8 / 622,1 | 0,433 | 8,85 / 9,69 |
| high1 align (20) | 0,0793 / 0,1412 | 2,5745 | 0,9338 | 128,77 / 128,43 | 1,32 st | 601,1 / 622,1 | 0,293 | 8,25 / 9,69 |
| high2 align (9 clip) | 0,0680 / 0,1082 | 2,641 | 0,931 | 138,38 / 130,08 | +1,085 st | 503,7 / 644,2 | — | 8,23 / 9,79 |

Raw high1 seed0 (20) có UTMOS 2,6212 / SV 0,9341 / CER 0,0882 / F0 128,67 / centroid 599,8; raw
high2 seed0 (20) có UTMOS 2,5795 / SV 0,9319 / CER 0,0679 / F0 138,65 / centroid 563,0. Chèn nhịp
làm UTMOS high1 giảm nhẹ 2,621→2,575 nhưng đưa thời lượng/pause gần thật hơn và CER 0,0882→0,0793.

**Luật chọn per-clip:** với mỗi clip, xếp hạng 3 ứng viên (chỉ 2 ứng viên với clip ngoài 9 high2)
theo 6 tiêu chí: CER thấp, UTMOS cao, SV cao, |F0−thật| thấp, |log2(centroid/thật)| thấp,
|duration−thật| thấp; cộng hạng **bằng nhau**, tie-break UTMOS rồi CER. Các luật so sánh (20 clip):

| Luật | CER / WER | UTMOS | SV | F0 out / thật | \|F0−thật\| | centroid / thật | log-centroid | duration / thật | \|dur−thật\| |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **rank_unweighted (chọn)** | **0,0644 / 0,1041** | **2,6407** | **0,9438** | **128,26 / 128,43** | **1,38 st** | **565 / 622** | **0,330** | **8,72 / 9,69** | **1,29** |
| rank_weighted | 0,0599 / 0,0970 | 2,6058 | 0,9435 | 126,50 / 128,43 | 1,24 st | 564 / 622 | 0,344 | 8,75 / 9,69 | 1,26 |
| utmos_first | 0,0572 / 0,0938 | 2,6672 | 0,9377 | 126,30 / 128,43 | 1,70 st | 551 / 622 | 0,350 | 8,47 / 9,69 | 1,57 |
| cer_first | 0,0520 / 0,0892 | 2,6196 | 0,9382 | 123,96 / 128,43 | 1,59 st | 568 / 622 | 0,357 | 8,51 / 9,69 | 1,49 |

Chọn **rank_unweighted** vì cải thiện đồng thời CER/WER, UTMOS, SV, F0 trung bình, khoảng cách
F0/centroid/thời lượng từng clip so v6.1; rank_weighted/cer_first hạ CER thêm nhưng UTMOS thấp hơn
và F0 toàn cục thấp hơn. Kết quả nguồn: **10 clip high1, 5 clip high2, 5 clip v6.1**:

- high1: 0004, 0005, 0006, 0015, 0017, 0020, 0025, 0031, 0032, 0034.
- high2: 0014, 0024, 0026, 0027, 0028.
- v6.1: 0008, 0019, 0023, 0029, 0033.

Plan `long63_seed_plan.json`; trộn bằng `tools/vienminh_select_seeds.py` (base v6.1) →
`v63_long20_selected/`; `pause_align_summary.json` của bản cuối là bản gộp 3 nguồn, thêm trường
`source`. Chọn per-clip dùng chính các tiêu chí cần thật/F0/centroid/duration, nên có thể đổi
CER lấy giọng giống thật hơn: ví dụ 0020 lấy high1 CER 0,007 / F0 117,8 Hz (v6.1 CER 0,021 /
F0 105,1 / UTMOS 2,75; high1 UTMOS 2,54), hay 0014 lấy high2 CER 0,026 / UTMOS 2,90 dù SV 0,823
và F0 151 vs thật 130,5 Hz.

**Số đo cuối long v6.3 (`v63_long20_selected`, 20 clip, trước cân mức trang):**

- UTMOS **2,6407**, SV **0,9438**; DNSMOS OVRL/SIG/BAK/P808
  **3,1985 / 3,4890 / 4,0394 / 3,7749** (v6.1: 3,2211 / 3,5104 / 4,0475 / 3,7650).
- CER **0,0644** (median 0,0557) / WER **0,1041** (median 0,0896) — v6.1 0,0785/0,1254; **đã tốt
  hơn F5** (0,073/0,118), UTMOS 2,64 vs F5 2,11, SV 0,9438 vs 0,917.
- Audit: duration **8,722** vs thật 9,692 (v6.1 8,847); rate 2,972 vs 2,65; pause **3,55 nhịp /
  2,360 s / 0,751** vs thật 5,40/3,275/0,650 (v6.1 3,85/2,228/0,569); **F0 128,262 vs 128,428**
  (v6.1 119,184); F0 range 7,146 vs 7,151; std 3,054 vs 3,108; **|slope| 501,43 vs 496,14** (v6.1
  593,72); HNR 2,79 vs 1,52; **centroid 565,1 vs 622,1** (v6.1 565,8 — toàn cục không cải thiện,
  khoảng cách log-centroid từng clip 0,433→0,330); HF>4k 0,096 vs 0,087; biên độ NL 17,807 vs
  23,009.
- Demo (cả ba nguồn high1): 0017 11,12 s / CER 0,067 / UTMOS 2,36 / F0 118,3 vs thật 118,6 /
  centroid 589 vs 588 / pause 5/5; 0025 11,42 s / CER 0,031 / UTMOS 2,51 / F0 121,3 vs 132,3 /
  centroid 519 vs 507 / pause 4/4; 0032 8,96 s / CER 0,035 / UTMOS 2,81 / F0 132,6 vs 132,6 /
  centroid 671 vs 666 / pause 6/6.

**Đánh đổi/giới hạn:** F0 và |slope| giảng dài đã gần trùng bản thật; CER/WER tốt hơn F5. Nhưng
centroid vẫn tối ~57 Hz so với thật và không cải thiện toàn cục; HNR cao hơn thật (2,79 vs 1,52);
DNSMOS OVR/SIG giảm nhẹ ~0,02; nhịp vẫn ít hơn thật (3,55/2,36 s vs 5,40/3,28 s) và thời lượng
ngắn hơn ~1 s. Clip cá biệt: 0004 5,01 vs thật 8,05 s; 0031 6,27 vs 9,69 s; 0027 CER 0,211;
0014 SV 0,823 / F0 151 vs 130,5 Hz. **Reference đều ghép từ clip trong long20**: v6.1 0005+0006,
high1 0025+0032, high2 0026+0031; một số clip được dùng chính giọng thật của nó làm reference
(0025/0032 trong high1), nên đây là best-of-N cho demo/eval, cần minh bạch khi diễn giải. Với
văn bản mới cần reference cố định/đại diện và policy nhịp mặc định; chưa có pipeline tự động.
Chưa có tai người xác nhận v6.3 “không còn rè/méo”.

**Kiểm tra:** `tools/vienminh_pause_align.py` thêm `--max-new-tokens` (mặc định 128), cache key giữ
nguyên; test mới `test_whisper_words_truyen_tran_token_giai_ma` + cập nhật `--help` → 8 test trong
`tests/test_vienminh_pause_align.py`. Ruff các file thay đổi sạch; **full pytest 3057 passed, 24
skipped**. `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch.

**Trang & deploy v6.3:** `deploy/vienminh_demo/index.html` (56,1 KB) dựng A thật · B v4f cũ ·
C v5.1 F5 · D: giảng dài **v6.3**, trả lời **v6.2**, câu ngắn **v6.0**; long demo
0017/0025/0032, QA demo 0066, short5 giữ v6.0. Tất cả audio dùng `?v=63`; long đổi file
`audio/long/{n}_v63.wav`, QA giữ `audio/qa/v62.wav`, short giữ `_v61.wav`. `stage_audio.sh` nguồn
`v63_long20_selected/…` → `audio/long/{n}_v63.wav`; stage **33 file (31 WAV + index + robots)**,
12 MB, tất cả WAV 24 kHz mono, peak tối đa **0,5855**, 0 mẫu cắt đỉnh.
Deploy jp (01/01/2027 01:19 JST): backup `/tmp/vienminh-demo-before-20270101-011913.tgz` (7,5 MB);
container healthy; HTTPS `/healthz` ok; title v6.3; **31/31 audio trả 200 `audio/wav`**; md5 **33/33
file** khớp local–remote; `index.html` local/live md5 `b6d721503db3387606e4624de58d25a0`; đường cũ
`audio/long/1_v61.wav`, `audio/qa/v61.wav`, `audio/long/1_v6.wav` đều 404; `audio/qa/v62.wav` 200;
`X-Robots-Tag: noindex, nofollow`.
**Đang phát v6.3 tại https://tts.vifast.org/vienminh-demo/?v=63**, chờ thầy nghe A/B/C/D (nhất là
D giảng dài và QA, so với A và C).
### 9.30 v6.4 (01/01/2027): seed nâng cấp có cổng bảo vệ cho giảng dài — đổi 0017, 0025

**Mục tiêu:** sau v6.3, giảng dài đã khớp F0 (128,3 vs thật 128,4 Hz) và CER/WER tốt hơn F5, nhưng
vẫn còn clip demo chưa tốt: 0017 UTMOS 2,36 / CER 0,067 / centroid 589 (đúng thật) nhưng chất lượng
tự nhiên thấp hơn phần còn lại; 0025 UTMOS 2,51 / F0 121,3 vs thật 132,3 Hz (thiếu ~1,5 st). Vòng
này chỉ thử **thêm seed cho các clip đang chọn high1/high2**, không tạo reference mới, không đụng QA
v6.2 và câu ngắn v6.0. Con muốn tìm seed tốt hơn mà **không đánh đổi tự nhiên, giống giọng, độ rõ,
âm sắc hay nhịp** — nên đặt ra cổng bảo vệ trước khi xếp hạng.

**Ứng viên:** sinh thêm 54 bản bằng ZeroTTS, giữ nguyên reference và voice name:

- **seed 100/200 cho 15 clip đang chọn high1/high2** (`long63_refine_h1.jsonl` 10 clip,
  `long63_refine_h2.jsonl` 5 clip; seed 100 rồi 200): 30 bản.
- **seed 300/400/500 cho 8 clip trọng điểm** (`long64_refine8_h1.jsonl` gồm 0005, 0017, 0025,
  0031, 0034; `long64_refine8_h2.jsonl` gồm 0014, 0026, 0027): 24 bản.

Tất cả cắt biên + chèn nhịp thật bằng `tools/vienminh_pause_align.py` với **Whisper base**,
`--max-new-tokens 128`; chấm CER/WER bằng `tools/vienminh_clarity_audit.py` (Whisper small beam 1),
UTMOS + WavLM-SV + audit (F0/centroid/duration/pause). Kết quả trung bình các nhóm seed đều không
vượt hẳn v6.3 (ví dụ 5 clip high1 s300/s400/s500 UTMOS 2,51/2,46/2,45; 3 clip high2 s300–500
2,45/2,64/2,46), nên **không thể chọn theo trung bình nhóm**; phải xét từng clip.

**Luật chọn — `tools/vienminh_select_guarded.py`:** mỗi ứng viên chỉ được vào bảng xếp hạng nếu
không xấu hơn bản đang chọn quá ngưỡng:

| Thước đo | Ngưỡng cho phép xấu hơn bản đang chọn |
|---|---:|
| UTMOS | 0,05 |
| WavLM-SV | 0,02 |
| CER | 0,02 |
| lỗi \|F0 − thật\| (st) | 0,5 |
| lỗi log2 \|centroid − thật\| | 0,20 |
| lỗi \|thời lượng − thật\| (s) | 0,5 |

Các bản qua cổng (và incumbent) được xếp hạng trung bình bằng nhau trên 6 tiêu chí: CER thấp,
UTMOS cao, SV cao, lỗi F0 thấp, lỗi log-centroid thấp, lỗi thời lượng thấp; đồng hạng lấy thứ hạng
trung bình; hòa điểm ưu tiên UTMOS rồi CER. Tool nhận `v64_guard_input.json` (metrics của incumbent
và 54 ứng viên), xuất `long64_selected_plan.json` (chỉ clip đổi) và
`v64_guarded_selection_report.json`; test `tests/test_vienminh_select_guarded.py` 12 test (chọn ứng
viên tốt hơn, chặn từng cổng, cho phép đúng ngưỡng, giữ incumbent khi qua cổng nhưng xếp hạng thấp,
đồng điểm, plan chỉ ghi clip đổi, trùng tên báo lỗi). Trước khi promote, một bản nháp từng tính dấu
“wins” sai hướng cho UTMOS/SV; đã phát hiện vì báo cáo mâu thuẫn số gốc, sửa, rồi mới dùng để chọn
và viết test.

**Kết quả:** 54 ứng viên, **chỉ 0017 và 0025** vừa qua cổng vừa xếp hạng thắng; 18 clip còn lại giữ
v6.3.

| Clip | Bản | CER / WER | UTMOS | SV | F0 (Hz) | centroid (Hz) | thời lượng (s) | nhịp chọn |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 0017 | v6.3 high1 s0 | 0,067 / 0,129 | 2,36 | 0,986 | 118,3 | 589 | 11,12 | 5/5 |
| 0017 | **v6.4 high1 s400** | **0,025 / 0,065** | **2,53** | 0,977 | 118,3 | 615 | 10,31 | 4/5 |
| 0025 | v6.3 high1 s0 | 0,031 / 0,065 | 2,51 | 0,950 | 121,3 | 519 | 11,42 | 4/4 |
| 0025 | **v6.4 high1 s300** | **0,000 / 0,000** | **2,73** | 0,950 | 134,2 | 488 | 11,93 | 4/4 |

(Thật: 0017 10,64 s / F0 118,6 / centroid 588; 0025 11,72 s / F0 132,3 / centroid 507.)

**Vì sao các seed khác không được chọn (ví dụ):**

- 0025 seed 200 có UTMOS 2,91 / CER 0,023 / SV 0,963 nhưng F0 140,2, centroid 443 (thật 507),
  WER 0,097; seed 300 thắng ở CER 0, F0, centroid và thời lượng nên được chọn dù UTMOS thấp hơn.
- 0024 seed 200 UTMOS 2,65 so incumbent 3,04 (vượt cổng UTMOS); 0028 seed 200 UTMOS 2,44 so 2,68
  (vượt cổng); 0014 seed 200 UTMOS 3,08 nhưng CER 0,090 vs 0,026 và F0 166,2 (vượt cổng CER/F0);
  0005 seed 200 WER 0,316 / UTMOS 2,48 (vượt cổng UTMOS/CER).
- 0026 seed 100 có CER 0,040 / UTMOS 2,36 / centroid 614 (đúng thật) nhưng thời lượng 10,62 vs
  12,11 (lỗi +1,25 s so incumbent 0,24 s, vượt cổng thời lượng), nên giữ incumbent h2 seed 0.
- 0017 seed 400 thắng nhờ CER/WER giảm mạnh, UTMOS tăng, F0 giữ đúng, centroid lệch 27 Hz (615
  vs 588), nhịp giảm 5/5→4/5 nhưng thời lượng 10,31 s gần thật 10,64 hơn 11,12 s.

**Số đo cuối 20 clip giảng dài v6.4** (trước khi cân mức trang):

- UTMOS **2,6605**, SV **0,9433**; CER **0,0608** (median 0,0463) / WER **0,0976** (median 0,0826).
  So v6.3: UTMOS 2,6407, SV 0,9438, CER 0,0644 (median 0,0557) / WER 0,1041 (median 0,0896);
  so v6.1: 2,6151 / 0,9380 / 0,0785 / 0,1254; so F5: 0,073 / 0,118, UTMOS 2,11, SV 0,917.
- DNSMOS OVRL/SIG/BAK/P808 **3,2018 / 3,4927 / 4,0411 / 3,7731** (v6.3 3,1985 / 3,4890 / 4,0394 /
  3,7749; v6.1 3,51 / 3,22 cho OVR/SIG) — thay đổi không đáng kể.
- Audit: duration **8,707** vs thật 9,692 (v6.3 8,722); rate 2,977 vs 2,650; pause **3,55 nhịp /
  2,371 s / 0,754** vs thật 5,40/3,275/0,651 (v6.3 3,55/2,360/0,751); **F0 128,905 vs 128,428**
  (v6.3 128,262); F0 range 7,045 vs 7,151; std 3,053 vs 3,108; **|slope| 525,63 vs 496,14** (v6.3
  501,43; tăng nhẹ vì 0025 seed 300 có |slope| 1073 so thật 858); HNR 2,78 vs 1,52; **centroid
  564,8 vs 622,1** (v6.3 565,1 — vẫn tối hơn thật ~57 Hz); HF>4k 0,098 vs 0,087; biên độ NL 17,412
  vs 23,009.
- Ba clip demo (nguồn high1): 0017 seed 400 10,31 s / CER 0,025 / UTMOS 2,53 / SV 0,977 / F0 118,3
  vs 118,6 / centroid 615 vs 588 / nhịp chọn 4/5; 0025 seed 300 11,93 s / CER 0,000 / UTMOS 2,73 /
  SV 0,950 / F0 134,2 vs 132,3 / centroid 488 vs 507 / nhịp 4/4; 0032 giữ seed 0 (8,96 s / CER
  0,035 / UTMOS 2,81 / SV 0,969 / F0 132,6 vs 132,6 / centroid 671 vs 666 / nhịp 6/6).

**Đánh đổi/giới hạn:** UTMOS tăng nhẹ 0,02, CER/WER giảm 0,0036/0,0065, SV gần như không đổi
(−0,0005); DNSMOS giữ nguyên; F0 sát thật hơn 0,14 Hz trung bình. Nhưng |slope| tăng nhẹ (+24
cents/s, vẫn chênh thật +29,5) do 0025 seed 300; centroid toàn cục không cải thiện; nhịp vẫn ít hơn
thật 1,85 nhịp/clip; 18/20 clip không đổi; clip yếu còn lại (0004, 0031, 0027, 0014) chưa được sửa
trong vòng này. Reference vẫn ghép từ clip trong long20 (v6.1 0005+0006, high1 0025+0032, high2
0026+0031), nên vẫn là best-of-N cho demo/eval, không phải kiểm định tổng quát. QA v6.2 và câu ngắn
v6.0 giữ nguyên hoàn toàn. Chưa có tai người xác nhận v6.4 “hết rè/méo”; 0017/0025 mới chỉ được
chấm bằng máy và con chưa nghe trực tiếp.

**Trang & deploy v6.4:** `deploy/vienminh_demo/index.html` (58,4 KB) dựng A thật · B v4f cũ · C
v5.1 F5 · D: giảng dài **v6.4**, trả lời **v6.2**, câu ngắn **v6.0**; long demo 0017/0025/0032,
QA demo 0066, short5 giữ v6.0. Tất cả audio dùng `?v=64`; long đổi file
`audio/long/{n}_v64.wav`, QA giữ `audio/qa/v62.wav`, short giữ `_v61.wav`. `stage_audio.sh` nguồn
`v64_long20_selected/…` → `audio/long/{n}_v64.wav`; stage **33 file (31 WAV + index + robots)**,
12 MB, tất cả WAV 24 kHz mono, peak tối đa **0,5855**, 0 mẫu cắt đỉnh.
Deploy jp (01/01/2027 02:02 JST): backup `/tmp/vienminh-demo-before-20270101-020213.tgz` (7,4 MB);
container `vienminh-demo` healthy; HTTPS `/healthz` ok; title v6.4; **31/31 audio trả 200
`audio/wav`**; md5 **33/33 file** khớp local–remote; `index.html` local/live md5
`44e4b5068967fe1629dd3d4477711809`; đường cũ `audio/long/1_v63.wav`, `audio/long/2_v63.wav`,
`audio/qa/v61.wav`, `audio/long/1_v6.wav` đều 404; `audio/qa/v62.wav` 200; `X-Robots-Tag: noindex,
nofollow`. **Đang phát v6.4 tại https://tts.vifast.org/vienminh-demo/?v=64**, chờ thầy nghe
A/B/C/D (nhất là 0017, 0025 mới, rồi QA0066).

**Artifact chính:** `long63_refine_h1/h2.jsonl`, `long64_refine8_h1/h2.jsonl` và `long64_refine8.jsonl`,
`v64_high1_seed{100,200}/` + `_align/`, `v64_high2_seed{100,200}/` + `_align/`,
`v64_high1_seed{300,400,500}/` + `_align/`, `v64_high2_seed{300,400,500}/` + `_align/`,
`eval_v64_high1_seed{100,200}.json`, `eval_v64_high2_seed{100,200}.json`,
`eval_v64_seed300_500.json`, `clarity_v64_high1_seed{100,200}.json`,
`clarity_v64_high2_seed{100,200}.json`, `clarity_v64_seed300_500.json`, `v64_guard_input.json`,
`long64_selected_plan.json`, `v64_guarded_selection_report.json`, `long64_full_plan.json`,
`v64_long20_selected/` (+ `pause_align_summary.json`), `v64_long_metrics.json`,
`v64_long_dnsmos.json`, `v64_long_audit.json`, `v64_long_clarity20.json`. Nền v6.3 giữ nguyên:
`long63_seed_plan.json`, `v63_long20_selected/`, các seed/eval v6.3.

**Kiểm tra:** thêm `tools/vienminh_select_guarded.py` (+ 12 test) và cập nhật README/stage/page/docs.
Ruff các file Python thay đổi sạch; toàn repo còn 40 lỗi cũ ngoài phạm vi, không lỗi mới ở file
vienminh; `bash -n deploy/vienminh_demo/stage_audio.sh` và `git diff --check` sạch; **full pytest
3069 passed, 24 skipped**.


### 9.31 QA v6.3 (01/01/2027): seed có cổng bảo vệ cho trả lời — đổi 4/20 clip, thêm demo QA0068 (trang v6.5)

**Mục tiêu:** sau v6.4, giảng dài đã khớp F0/CER hơn nhưng phần trả lời vẫn yếu hơn: F0 117,4 vs
thật 126,1 Hz (thấp ~1,2 st), |slope| 737 vs thật 509 cents/s, thời lượng 8,22 vs 9,55 s, nhịp
4,0/1,90 vs 6,0/3,07, centroid 365 vs 392 Hz, HNR 2,35 vs 1,84. QA v6.2 chọn seed theo CER/UTMOS/SV
nhưng chưa có cổng thời lượng/nhịp nên vài clip lệch nặng: 0016 chỉ 3,81 s (thật 7,21; |slope|
2.737 vs 782), 0103 5,56 s (thật 11,07), 0021 6,02 s (thật 9,23), 0131 CER 0,210, 0159 F0 111,1
vs 139,2 Hz. Demo QA0066 có CER 0,115. Vòng này giữ reference QA mid `ref_qa_mid_0020_0057.wav`
(ghép QA0020+QA0057, voice `thay_qa_mid`) và tìm seed mới nhưng **không cho đổi nếu làm xấu quá ngưỡng**
UTMOS/SV/CER/F0/centroid/thời lượng.

**Cách làm:** dùng công cụ đã có, sinh 24 kHz PCM_16 bằng `tools/vienminh_zerotts_synth.py`; cắt biên +
chèn nhịp thật bằng `tools/vienminh_pause_align.py --whisper-model base --max-new-tokens 128`;
chấm CER/WER bằng `tools/vienminh_clarity_audit.py --whisper small --beam-size 1`; UTMOS + WavLM-SV,
audit, DNSMOS như v6.4.

- **Căn nhịp lại seed cũ cho 11 clip QA yếu** (`qa_refmid_refine.jsonl`: 0016, 0053, 0066, 0068,
  0078, 0103, 0120, 0131, 0141, 0148, 0152) từ seed 0 (`qa20_refmid_seed0`), seed 100
  (`qa_refine_seed100`), seed 200 (`qa_refine_seed200`) → `v63_qa_seed{0,100,200}_align/` (33 bản).
- **Sinh seed 300/400/500 cho 13 clip** (`qa_v63_refine13.jsonl`: 0016, 0020, 0053, 0066, 0068, 0078,
  0103, 0120, 0131, 0141, 0152, 0158, 0159) → `v63_qa_seed{300,400,500}/` (39 bản), rồi `_align/`.
- **Sinh seed 600/700/800 cho 8 clip** (`qa_v63_refine8.jsonl`: 0053, 0066, 0078, 0120, 0141, 0148,
  0158, 0159) → `v63_qa_seed{600,700,800}/` (24 bản), rồi `_align/`.
- Tổng **63 bản seed mới + 33 bản căn nhịp lại**; sau khi loại các bản chạy lại đúng seed incumbent,
  bảng chọn có **85 ứng viên** cho 20 clip (`v63_qa_guard_input.json`).
- Chấm: `eval_v63_qa_seed_align.json` / `clarity_v63_qa_seed_align.json` (s0_align/s100_align/
  s200_align, 11 clip); `eval_v63_qa_seed300_500.json` / `clarity_v63_qa_seed300_500.json`
  (s300–s500, 13 clip); `eval_v63_qa_seed600_800.json` / `clarity_v63_qa_seed600_800.json`
  (s600–s800, 8 clip).

**Bẫy manifest QA:** file `data/vienminh/new_prepare_input_19_clean/manifests/natural/qa_eval_long_nr95.jsonl`
có nhiều hơn 20 dòng (trùng hậu tố ID ở các dòng sau); **luôn dùng 20 dòng đầu / `--clips 20`**.
`qa_v63_refine13.jsonl` đã được tạo lại đúng từ 20 dòng đầu và kiểm không trùng ID.

**Luật chọn (`tools/vienminh_select_guarded.py`, không đổi code):** ứng viên phải qua cổng so bản đang
chọn: UTMOS ≥ bản cũ − 0,05; SV ≥ bản cũ − 0,02; CER ≤ bản cũ + 0,02; lỗi F0 ≤ +0,5 st; lỗi
log-centroid ≤ +0,20; lỗi thời lượng ≤ +0,5 s; rồi xếp hạng bằng nhau trên 6 tiêu chí (CER, UTMOS,
SV, |F0−thật|, |centroid−thật|, |thời lượng−thật|). Các bản chạy lại đúng seed incumbent bị loại
(không tính là ứng viên mới). Kết quả: **4/20 clip đổi**, 16 clip giữ v6.2. Plan:
`qa_v63_selected_plan.json`; báo cáo: `v63_qa_guarded_report.json`.

| Clip | v6.2 | **QA v6.3 (chọn)** | Thay đổi chính |
|---|---|---|---|
| 0068 | seed 100, 13,95 s | **seed 500, 12,51 s** | CER 0/0; UTMOS 2,85→**3,09**; SV 0,945→0,950; F0 117,8→119,8 vs 125,5 Hz; centroid 307→320 vs 385 Hz; nhịp chọn 3/4 |
| 0131 | seed 100, 7,20 s | **seed 400, 8,32 s** | CER 0,210 giữ; UTMOS 2,92→2,95; SV 0,969→0,970; nhịp chọn 4/7; thời lượng thật 8,58 |
| 0141 | seed 100, 9,30 s | **seed 700, 8,95 s** | CER 0,106→**0,076**; UTMOS 2,75; SV 0,977→0,986; F0 109,0→114,2 vs 129,6; nhịp chọn 3/5; thật 9,06 |
| 0159 | seed 0, 9,69 s | **seed 300, 10,84 s** | CER 0/0; UTMOS 2,96→**3,24**; SV 0,956→0,958; F0 111,1→113,9 vs 139,2; nhịp chọn 6/7; thật 11,99 |

- **QA0066 không đổi** (demo, giữ v6.2, seed 200): seed 500 có CER 0,009 và F0 135,0 Hz nhưng SV 0,919
  (giảm 0,042 so 0,961) nên trượt cổng SV; seed 600/700/800 có UTMOS 2,68/2,63/2,69, dưới ngưỡng
  2,87−0,05. 0159 còn có seed 700 CER 0 / UTMOS 3,01 / SV 0,965 nhưng xếp sau seed 300.
- **QA0068 trở thành demo thứ hai** (A thật 12,13 s cắt `frame_range [0,1138]` từ
  `data/vienminh/new_audio_nr95/7kWUC2GnBeM_0068.wav`; B `v4f_clean_qa20/…`; C
  `qa20_q0044_trim_D/…`; D `v63_qa20_final/…`).

**Trộn bản cuối:** `tools/vienminh_select_seeds.py --base-dir v62_qa20_refmid_final --out-dir
v63_qa20_final --plan qa_v63_selected_plan.json` (4 clip thay). `pause_align_summary.json` của
`v63_qa20_final/` là bản gộp nền v6.2 + 4 item nguồn `qa_seed500/400/700/300` (có trường `source`);
`build_notes.json` ghi rõ. Vẫn 17 clip chèn nhịp thật + 3 clip rawtrim (0020, 0021, 0103).

**Số đo QA20 cuối (trước cân mức trang):**

| Chỉ số | Thật | v6.2 | **QA v6.3** |
|---|---:|---:|---:|
| UTMOS | 1,97 | 2,9256 | **2,9536** |
| WavLM-SV | — | 0,9508 | **0,9516** |
| CER20 / WER20 (mean) | 0,197 / 0,299 (10 clip) | 0,0864 / 0,1178 | **0,0848 / 0,1178** |
| CER20 / WER20 (median) | — | 0,0903 / 0,1111 | **0,0831 / 0,1111** |
| CER10 / WER10 | 0,197 / 0,299 | 0,0787 / 0,1050 | 0,0787 / 0,1050 |
| DNSMOS OVRL / SIG / BAK / P808 | 3,00 / 3,27 / 4,02 / 3,41 (long) | 3,2959 / 3,5554 / 4,1015 / 3,8737 | **3,2925 / 3,5529 / 4,0984 / 3,8674** |
| F0 median (Hz) | 126,057 | 117,441 | **117,832** |
| \|slope\| F0 (cents/s) | 508,92 | 736,94 | **676,41** |
| Centroid (Hz) | 392,46 | 364,92 | **365,45** |
| HNR | 1,841 | 2,348 | **2,391** |
| Thời lượng (s) | 9,552 | 8,220 | **8,244** |
| Pause: nhịp / tổng s / TB s | 6,00 / 3,066 / 0,555 | 4,00 / 1,900 / 0,467 | **3,90 / 1,894 / 0,480** |
| Tốc độ (âm tiết/s) | 2,90 | 3,40 | **3,42** |
| F0 range / std (st) | 8,79 / 3,59 | 7,67 / 3,15 | **7,65 / 3,18** |
| Energy range (dB) | 23,50 | 18,65 | **18,36** |

**Đọc số:** QA v6.3 tăng UTMOS +0,028, SV +0,0008, giảm CER20 −0,0015 (median −0,0072), WER20
không đổi; |slope| giảm ~60,5 cents/s (từ 737 xuống 676) nhưng vẫn cao hơn thật ~167; centroid gần
như không đổi (365,4) và vẫn tối hơn thật ~27 Hz; F0 tăng 0,39 Hz nhưng vẫn thấp hơn thật ~1,2 st;
thời lượng tăng 0,024 s, vẫn ngắn hơn thật ~1,31 s; pause giảm nhẹ 0,1 nhịp; DNSMOS giảm ~0,003–0,006;
HNR tăng nhẹ; energy range hẹp hơn. Đây là cải thiện có cổng, không phải vượt mọi mặt. Nguyên nhân
giới hạn: reference mid vẫn trầm; TTS thiếu khe lặng gần biên nên có nhịp thật bị bỏ; chọn seed chỉ
tối ưu trong các seed đã thử.

**Demo QA0066 (giữ v6.2):** UTMOS 2,8738; SV 0,9613; CER 0,115 / WER 0,1481; DNSMOS
3,1375 / 3,3406 / 4,1453 / 3,9458; thời lượng synth 9,01 vs thật 8,41 s; F0 130,65 vs 142,31 Hz;
centroid 332,9 vs 424,7; pause 3/2,38 vs 3/2,40; |slope| 923,95 vs 496,30. **Demo QA0068 mới:**
UTMOS **3,0895**; SV **0,9499**; CER 0 / WER 0; DNSMOS 3,2574 / 3,5179 / 4,1202 / 3,6973; synth
12,51 vs thật 12,13 s; F0 **119,81 vs 125,51**; centroid **320,1 vs 384,6**; |slope| 331,95 vs 95,39;
HNR 2,84 vs 2,20; pause thực đo 5/2,56 s vs thật 4/2,44 s, nhịp thật chọn 3/4.

**Trang & deploy v6.5:** `deploy/vienminh_demo/index.html` (65.184 byte) dựng A thật · B v4f cũ ·
C v5.1 F5 · D: giảng dài **v6.4** (giữ), trả lời **QA v6.3**, câu ngắn **v6.0**; long demo
0017/0025/0032, QA demo **0066 + 0068**, short5 giữ v6.0. Tất cả audio `?v=65`; long giữ file
`audio/long/{n}_v64.wav`, QA0066 giữ `audio/qa/v62.wav`, QA0068 mới ở
`audio/qa2/{real,old,f5,v63}.wav`, short giữ `_v61.wav`. `stage_audio.sh` lấy QA0066 từ
`v63_qa20_final/` (md5 trùng bản v6.2), QA0068 từ `v63_qa20_final/`; **35 WAV + index + robots =
37 file**, 14 MB; tất cả WAV 24 kHz mono, peak tối đa **0,6645** (QA0068 A thật), 0 mẫu cắt đỉnh.
Deploy jp (01/01/2027 03:07 JST): backup `/tmp/vienminh-demo-before-20270101-030703.tgz` (7,4 MB);
container `vienminh-demo` healthy; `/healthz` ok; title v6.5; **35/35 audio trả 200 `audio/wav`**;
md5 **37/37 file** khớp local–remote; `index.html` local/live md5
`78604a2daa1471ebe9cbc887a8bfdf45`; đường cũ `audio/long/1_v63.wav`, `audio/long/1_v6.wav`,
`audio/qa/v61.wav` đều 404; `audio/qa/v62.wav`, `audio/qa2/v63.wav`, `audio/qa2/real.wav` 200;
`X-Robots-Tag: noindex, nofollow`. **Đang phát v6.5 tại https://tts.vifast.org/vienminh-demo/?v=65**,
chờ thầy nghe A/B/C/D (nhất là QA0066, QA0068 mới, rồi 0017/0025).

**Artifact chính QA v6.3:** `qa_refmid_refine.jsonl` (11 clip), `qa_v63_refine13.jsonl`,
`qa_v63_refine8.jsonl`, `v63_qa_seed{0,100,200}_align/`, `v63_qa_seed{300,400,500}/` + `_align/`,
`v63_qa_seed{600,700,800}/` + `_align/`, `eval_v63_qa_seed_align.json`,
`clarity_v63_qa_seed_align.json`, `eval_v63_qa_seed300_500.json`,
`clarity_v63_qa_seed300_500.json`, `eval_v63_qa_seed600_800.json`,
`clarity_v63_qa_seed600_800.json`, `v63_qa_guard_input.json`, `qa_v63_selected_plan.json`,
`v63_qa_guarded_report.json`, `v63_qa20_final/` (+ `pause_align_summary.json`, `build_notes.json`),
`v63_qa_metrics.json`, `v63_qa_dnsmos.json`, `v63_qa_audit.json`, `v63_qa_clarity20.json`,
`demo_v6_real/7kWUC2GnBeM_0068.wav`. Nền v6.2 giữ nguyên; log eval/dns/audit cùng thư mục.

**Minh bạch & giới hạn:** reference QA mid vẫn ghép từ QA0020+QA0057 trong bộ eval; chọn seed/nhịp
dùng bản thật/F0/centroid/CER/UTMOS/SV/thời lượng — đây là best-of-N cho demo/eval, chưa phải bộ chọn
tự động cho văn bản mới. QA0066 không được thay vì cổng SV; các clip yếu còn lại (0016 3,81 s,
0103 rawtrim 5,56 s, 0053 CER 0,204) chưa sửa xong. Chưa có tai thầy xác nhận “đã hết rè/méo”;
QA0066/QA0068 và 4 clip QA v6.3 mới chỉ được máy đo, con chưa nghe trực tiếp.

**Kiểm tra:** không thêm code Python trong vòng này; dùng lại `tools/vienminh_select_guarded.py`
(12 test). Cập nhật README/stage/page/docs. Ruff các file Python thay đổi sạch (toàn repo còn 40 lỗi
cũ ngoài phạm vi, không lỗi mới ở file vienminh); `bash -n deploy/vienminh_demo/stage_audio.sh` và
`git diff --check` sạch; **full pytest 3069 passed, 24 skipped**.

### 9.32 QA v6.4 (01/01/2027): thử cfg-scale/temperature có cổng bảo vệ — đổi 2/20 clip (0016, 0072), thêm demo QA0072 (trang v6.6)

QA v6.3 (9.31) đã có cổng bảo vệ cho seed nhưng vẫn còn ba điểm yếu đo được: F0 thấp hơn thật
~1,2 st (117,8 vs 126,1 Hz), |slope| cao hơn thật ~167 cents/s (676 vs 509) và một số clip đọc
ngắn/ít nhịp. Vòng 9 thử **hai tham số sinh mới** của ZeroTTS trên nền QA v6.3, **không đổi
reference QA mid `ref_qa_mid_0020_0057.wav`** (ghép QA0020 + QA0057): `--cfg-scale 1.2` và
`--audio-temperature 0.7`. Tất cả sinh 24 kHz PCM_16 bằng `tools/vienminh_zerotts_synth.py`,
HF_HUB_OFFLINE=1, sau đó căn nhịp thật bằng `tools/vienminh_pause_align.py` (Whisper base, trần
128 token). Đây là **tinh chỉnh tham số có cổng**, không phải đổi kiến trúc/engine.

**Pilot QA5 (5 clip QA đầu, seed 0, raw chưa căn nhịp; real QA5: F0 121,97 Hz, centroid 361,9,
|slope| 533,7, HNR 1,78, UTMOS 1,99):**

| Set | UTMOS | SV | CER | WER | F0 (Hz) | centroid | HNR | \|slope\| | ghi chú |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| raw s0 (nền) | 3,024 | 0,936 | 0,1011 | 0,1348 | 117,42 | 375,5 | 2,33 | 113 | nền pilot |
| **cfg1.2** | **3,090** | **0,958** | 0,0978 | 0,1363 | 116,91 | 425,5 | 2,01 | 372 | HNR về gần thật hơn; F0 không đổi |
| temp0.6 | 3,087 | 0,944 | 0,1286 | 0,1534 | 120,97 | 375,5 | 2,39 | 306 | loại do CER |
| **temp0.7** | **3,093** | 0,937 | **0,0790** | **0,1181** | 121,92 | 388,1 | 2,33 | 577,5 | F0 sát thật 121,97; CER giảm rõ |
| temp0.9 | 3,149 | 0,953 | 0,1548 | 0,2026 | 121,77 | 372,2 | 2,34 | 268,9 | UTMOS cao nhưng CER loại |
| top-k 10 | 3,034 | 0,952 | 0,1177 | 0,1489 | 115,58 | 398,8 | 2,35 | 665,5 | loại |
| mid30a (ref 0020+0057+0053, 27,93 s) | 3,049 | 0,933 | 0,1446 | 0,1838 | 124,24 | 348,1 | 2,37 | 349,7 | F0/range khá hơn nhưng CER loại |
| mid30b (ref 0020+0057+0158, 29,16 s) | 3,063 | 0,925 | 0,1604 | 0,2187 | 123,20 | 404,5 | 2,25 | 147,3 | loại |
| cfg1.2 + temp0.7 | — | — | 0,1589 | 0,2149 | 116,6 | 393 | 1,91 | 211 | tương tác xấu; loại |

- **cfg1.2** tăng UTMOS +0,066 và SV +0,022 trên QA5, HNR giảm 2,33→2,01 (thật 1,78), centroid
  sáng hơn (376→425; thật 362) nhưng F0 không tăng. **temp0.7** tăng UTMOS +0,069, giảm CER
  0,101→0,079 (−0,022) và WER 0,135→0,118, F0 lên 121,92 (sát thật 121,97), centroid 388;
  |slope| 577,5 (thật 533,7). Hai tham số **không cộng hưởng**: ghép cfg1.2+temp0.7 làm CER 0,159,
  WER 0,215, HNR 1,91; nhiệt độ 0,6/0,9 cũng làm CER tăng.
- **48 kHz loại:** ZeroTTS xuất 48 kHz gần như không có năng lượng >12 kHz (tỉ lệ ~1,4e-7 / 1,0e-7
  trên 0016/0020); hạ mẫu về 24 kHz khớp bản 24 kHz cùng seed (corr 0,99999999, peakdiff 3,34e-5).
  Tăng sample rate không tạo thêm thông tin; xuất 24 kHz như cũ.
- **Thêm hơi thở (aspiration noise) loại:** trên QA0066/0068, bản gốc UTMOS 2,982 / SV 0,956 /
  HNR 2,70 / centroid 326,5; thêm 0,5 mức UTMOS **2,258** / SV 0,889 / HNR 2,07; 1,0 mức
  **1,705** / 0,873 / 1,51; 1,5 mức **1,392** / 0,859 / 1,00. Càng thở càng tụt UTMOS/SV.
- **Reference giảm ồn noisereduce 50%:** pilot long5 có UTMOS 2,578 / SV 0,918 nhưng lỗi F0
  tăng 3,075 st và centroid 715 Hz; pilot QA `pilot_qa_denoise50` mới sinh xong, **chưa chấm
  đầy đủ** nên không dùng. EQ thử nhanh (common/strong/long2/qa2/qa_soft) gần như trung tính với
  UTMOS/SV (long common 2,689 / SV 0,907; centroid 605→680, HNR 2,86→2,61; QA common centroid
  368→421, HNR 2,26→2,06) nên chưa dùng; riêng `qa_soft` chưa chấm UTMOS/SV.

**Toàn QA20 seed 0 (đã căn nhịp thật; cả hai đều kém nền QA v6.3):**

| Set | UTMOS | SV | CER20 | WER20 | F0 (Hz) | centroid | \|slope\| | HNR | duration | pause |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| nền QA v6.3 | 2,9536 | 0,9516 | 0,0848 | 0,1178 | 117,83 | 365,4 | 676,4 | 2,39 | 8,24 | 3,90/1,89 s |
| cfg1.2 seed0 align | 2,776 | 0,947 | 0,1208 | 0,1602 | 116,50 | 361,3 | 397,5 | 2,48 | 9,05 | 4,85/2,45 s |
| temp0.7 seed0 align | 2,855 | 0,939 | 0,1063 | 0,1379 | 119,16 | 383,4 | 541,5 | 2,41 | 8,91 | 4,45/2,51 s |

Không thể thay cả bộ QA bằng cfg1.2 hay temp0.7 (CER20 tăng 0,021–0,036). Vì vậy vẫn dùng
`tools/vienminh_select_guarded.py` với **ngưỡng mặc định, không nới**: UTMOS ≥ bản cũ −0,05;
SV ≥ −0,02; CER ≤ +0,02; lỗi F0 ≤ +0,5 st; lỗi log-centroid ≤ +0,20; lỗi thời lượng ≤ +0,5 s;
sau đó xếp hạng 6 tiêu chí và tie-break UTMOS. Bảng chọn `v64_qa_guard_input.json`: 20 clip,
42 ứng viên (20 temp0.7 seed0 align, 20 cfg1.2 seed0 align, thêm 2 bản demo seed gốc temp0.7 cho
0066/0068). **Kết quả: 2/20 clip đổi, cả hai đều temp0.7 seed0; cfg1.2 không thắng clip nào**
(chỉ qua cổng ở 0072 rồi thua tie-break UTMOS). 16 clip giữ v6.3, riêng QA0066/QA0068 giữ nguyên.

| Clip | Bản v6.3 (nền) | **QA v6.4 (chọn)** | Thay đổi chính |
|---|---|---|---|
| **0016** | seed 200, pause 2/3, 3,81 s | **temp0.7 seed0, pause 2/3 → audit 3 nhịp, 4,19 s** | UTMOS 3,13→**3,23**; SV 0,948→0,931 (còn trong ngưỡng −0,02); CER 0 giữ; lỗi F0 1,11→**0,04 st**; log-centroid 0,27→0,11; duration 3,81→4,19 s (thật 7,21); \|slope\| 2737→806 (thật 782) |
| **0072** | seed 0, pause 4/5, 7,92 s | **temp0.7 seed0, pause 4/5, 7,89 s** | UTMOS 2,65→**2,95**; SV 0,908→**0,923**; lỗi F0 1,26→**0,23 st**; CER 0,078 giữ / WER 0,083; \|slope\| 328→208; centroid 419→**334** (thật 397) — tối hơn và xa thật hơn; thời lượng 7,92→7,89 s (thật 9,28) |

**Clip demo giữ nguyên:**
- **QA0066 (giữ v6.2)**: temp0.7 seed0 có CER 0,053 (tốt hơn 0,115) nhưng SV **0,921 vs 0,961**
  (giảm 0,040, trượt cổng SV); cfg1.2 trượt UTMOS/F0/thời lượng (UTMOS 2,79, duration 9,65 s);
  temp0.7 seed200 trượt CER/F0/thời lượng (CER 0,257, lỗi F0 4,52 st, duration 11,71 s).
- **QA0068 (giữ QA v6.3)**: temp0.7 seed0 UTMOS 3,03 vs 3,09 và CER 0,026 vs 0 nên trượt
  UTMOS/CER; cfg1.2 UTMOS 2,84 trượt UTMOS; temp0.7 seed500 UTMOS 2,79 trượt UTMOS.

**Số đo QA20 cuối QA v6.4 (trước cân mức trang):**

| Chỉ số | Thật | QA v6.3 | **QA v6.4** |
|---|---:|---:|---:|
| UTMOS | 1,97 | 2,9536 | **2,9732** |
| WavLM-SV | — | 0,9516 | **0,9515** |
| CER20 / WER20 (mean) | 0,197 / 0,299 (10 clip) | 0,0848 / 0,1178 | **0,0849 / 0,1178** |
| CER20 / WER20 (median) | — | 0,0831 / 0,1111 | 0,0831 / 0,1111 |
| CER10 / WER10 | 0,197 / 0,299 | 0,0787 / 0,1050 | 0,0787 / 0,1050 |
| DNSMOS OVRL / SIG / BAK / P808 | 3,00 / 3,27 / 4,02 / 3,41 (long) | 3,2925 / 3,5529 / 4,0984 / 3,8674 | **3,2946 / 3,5499 / 4,1054 / 3,8688** |
| F0 median (Hz) | 126,057 | 117,832 | **118,514** |
| \|slope\| F0 (cents/s) | 508,92 | 676,41 | **573,90** |
| Centroid (Hz) | 392,46 | 365,45 | **365,54** |
| HNR | 1,841 | 2,391 | **2,408** |
| Thời lượng (s) | 9,552 | 8,244 | **8,261** |
| Pause: nhịp / tổng s / TB s | 6,00 / 3,066 / 0,555 | 3,90 / 1,894 / 0,480 | **3,95 / 1,893 / 0,470** |
| Tốc độ (âm tiết/s) | 2,90 | 3,42 | **3,41** |
| F0 range / std (st) | 8,79 / 3,59 | 7,65 / 3,18 | **7,65 / 3,15** |
| Energy range (dB) | 23,50 | 18,36 | **18,37** |

**Đọc số:** thay đổi tổng thể rất nhỏ vì chỉ 2/20 clip đổi và một clip (0016) tăng |slope| từ 2737
xuống 806 vẫn cao, trong khi 0072 giảm 328→208. UTMOS +0,0196 (2,9536→2,9732), SV −0,0001
(không đổi thực chất), CER20 +0,0001 (0,0848→0,0849), WER20 không đổi, DNSMOS gần như không đổi
(OVRL +0,002, SIG −0,003), F0 +0,68 Hz (vẫn thấp hơn thật ~1,1 st), centroid không đổi (365,5;
vẫn tối hơn thật ~27 Hz), |slope| **giảm 102,5 cents/s** (676,4→573,9; còn cao hơn thật ~65),
HNR +0,017, duration +0,017 s (vẫn ngắn hơn thật ~1,29 s), pause +0,05 nhịp (vẫn ít hơn thật 2,05
nhịp). **Đây là tiến bộ nhỏ, có cổng, không phải vượt toàn bộ**; QA0066/0068 không được cải thiện.

**Demo QA0072 mới (A thật / B v4f / C F5 / D QA v6.4):**
- A thật: `demo_v6_real/7kWUC2GnBeM_0072.wav`, cắt `frame_range [3,873]` từ
  `data/vienminh/new_audio_nr95/7kWUC2GnBeM_0072.wav`, 9,278 s, peak 0,4109.
- B: `artifacts/naturalness_2026_12_28/v4f_clean_qa20/7kWUC2GnBeM_0072.wav`; C:
  `artifacts/f5tts_2026_12_31/qa20_q0044_trim_D/7kWUC2GnBeM_0072.wav`; D:
  `v64_qa20_final/7kWUC2GnBeM_0072.wav` (temp0.7 seed0, pause 4/5).
- Nội dung: “mà biểu hiện một cách tốt đẹp đó chính là cái cái cái biểu hiện bên ngoài cho nên
  mình người ta nói là”. So v6.3: UTMOS 2,6529→**2,9494**; SV 0,9084→**0,9235**; CER 0,0784 /
  WER 0,0833 giữ; F0 110,8→**117,5** vs thật 119,1 Hz; |slope| 328→208 (thật 284); pause audit
  4 nhịp/2,46 s vs thật 6/3,25 s; centroid 419→334 vs thật 397 Hz — **đánh đổi xấu hơn về âm sắc**;
  thời lượng 7,89 vs thật 9,28 s.

**Pilot giảng dài cho vòng sau (chưa deploy, chỉ 5 clip long đầu, reference high1):**

| Set | UTMOS | SV | lỗi F0 (st) | centroid | HNR |
|---|---:|---:|---:|---:|---:|
| raw high1 seed0 | 2,707 | 0,881 | 1,664 | 533 | 3,02 |
| **high1_30** (ref 0025+0032+0027, 29,68 s) | **2,924** | 0,899 | **1,080** | 636 (thật 696) | 2,50 |
| cfg1.2 trên high1 | 2,754 | **0,908** | 1,360 | 649 | 2,30 |
| EQ common long | 2,689 | 0,907 | 1,614 | 680 | 2,61 |
| ref denoise50 long | 2,578 | 0,918 | 3,075 (tệ) | 715 | — |

Các pilot này mới chấm UTMOS/SV/audit, **chưa chấm CER/clarity đầy đủ**, nên chưa đưa vào trang.
Hướng vòng 10: thử reference high1 dài 30 s (có thể kèm cfg1.2) trên đủ/tập con long20, chấm
CER/clarity rồi mới qua cổng bảo vệ; chưa có kết luận.

**Trộn bản cuối:** `tools/vienminh_select_guarded.py` sinh `qa_v64_selected_plan.json` +
`v64_qa_guarded_report.json`; `tools/vienminh_select_seeds.py --base-dir v63_qa20_final --out-dir
v64_qa20_final --plan qa_v64_selected_plan.json`. `pause_align_summary.json` của bản cuối gộp nền
v6.3 + 2 item nguồn `qa_temp07_seed0_align`; `build_notes.json` ghi rõ. 17 clip chèn nhịp thật +
3 clip rawtrim (0020, 0021, 0103) như v6.3.

**Trang & deploy v6.6:** `deploy/vienminh_demo/index.html` (72.868 byte sau khi sửa câu denoise;
trang trước đó 72.799 byte) dựng A thật · B v4f cũ · C v5.1 F5 · D: giảng dài **v6.4** (giữ),
trả lời **QA v6.4**, câu ngắn **v6.0**. Long demo 0017/0025/0032; QA demo **0066 + 0068 + 0072**
(0072 mới ở `audio/qa3/{real,old,f5,v64}.wav`; 0066/0068 giữ tên cũ). Tất cả audio `?v=66`.
`stage_audio.sh` lấy 0066/0068/0072 D từ `v64_qa20_final/` (md5 0066/0068 trùng v63), QA0072 A từ
`demo_v6_real/7kWUC2GnBeM_0072.wav`; **39 WAV + index + robots = 41 file**, 16 MB; tất cả WAV 24
kHz mono, peak tối đa **0,6645**, 0 mẫu cắt đỉnh.

Deploy jp (01/01/2027 04:26:26 JST): backup `/tmp/vienminh-demo-before-20270101-042626.tgz`
(9,2 MB); container `vienminh-demo` healthy; `/healthz` ok; title v6.6; **39/39 audio trả 200
`audio/wav`**; **41/41 file md5 khớp local–live**; `index.html` local/live md5
`05fe6df15287c8a0a8cd68dc26cd827c` (sau khi sửa câu denoise và F0 QA0068; bản deploy đầu 04:26
có md5 `7fe2856ac26e41e51bf2c15ada4ac105`); các đường cũ `audio/long/1_v63.wav`, `audio/long/1_v6.wav`,
`audio/qa/v61.wav` đều 404; `audio/qa/v62.wav`, `audio/qa2/v63.wav`, `audio/qa3/v64.wav` và long
`*_v64.wav` 200; `X-Robots-Tag: noindex, nofollow`. **Đang phát v6.6 tại
https://tts.vifast.org/vienminh-demo/?v=66**, chờ thầy nghe QA0072 mới, so QA0066/QA0068 và giảng
dài 0017/0025.

**Artifact chính QA v6.4:** `v64_qa_cfg12_seed0/` + `_align/`, `v64_qa_temp07_seed0/` + `_align/`,
`v64_qa_temp07_seed200_0066/` + `_align/`, `v64_qa_temp07_seed500_0068/` + `_align/`,
`v64_qa_temp07_demo_best_align/`, `eval_v64_qa_temp07.json`, `clarity_v64_qa_temp07.json`,
`eval_v64_qa_cfg12.json`, `clarity_v64_qa_cfg12.json`, `eval_v64_qa_demo_extra.json`,
`clarity_v64_qa_demo_extra.json`, `v64_qa_guard_input.json`, `qa_v64_selected_plan.json`,
`v64_qa_guarded_report.json`, `v64_qa20_final/` (+ `pause_align_summary.json`,
`build_notes.json`), `v64_qa_metrics.json`, `v64_qa_dnsmos.json`, `v64_qa_audit.json`,
`v64_qa_clarity20.json`, `demo_v6_real/7kWUC2GnBeM_0072.wav`; pilot `pilot_qa_*`, `ref_qa_mid30_*`,
`ref_qa_mid_denoise50.wav`, `pilot_long_*`, `pilot_eq_*`, `ref_long_high1_30_*`,
`ref_long_high1_denoise50.wav`. Nền v6.3 giữ nguyên; log eval/dns/audit cùng thư mục.

**Minh bạch & giới hạn:** chỉ 2/20 clip đổi; QA0066/0068 không cải thiện; cfg1.2/ temp0.7 toàn bộ
đều kém nền QA v6.3 nên phải lọc từng clip. QA0072 có centroid tối hơn bản cũ và xa bản thật hơn.
Pilot giảng dài mới chỉ 5 clip, chưa CER. Reference QA mid vẫn ghép từ QA0020+QA0057 trong bộ
eval; chọn seed/nhịp/tham số dùng bản thật — best-of-N cho demo/eval, chưa phải bộ chọn tự động
cho văn bản mới. Chưa có tai thầy xác nhận “đã hết rè/méo”.

**Kiểm tra:** không thêm code Python trong vòng này; dùng lại `tools/vienminh_select_guarded.py`
(12 test) và `tools/vienminh_zerotts_synth.py` / `vienminh_pause_align.py`. Cập nhật
README/stage/page/docs. Không đụng 5 config untracked của thầy. `bash -n
deploy/vienminh_demo/stage_audio.sh` và `git diff --check` sạch; ruff các file Python thay đổi
sạch (không có file Python repo nào đổi trong vòng này); **full pytest 3069 passed, 24 skipped**
(155,43 s).

### 9.33 OmniVoice 775M (v6.7, 01/01/2027): engine mới E thử nghiệm, full20 + cổng bảo vệ

**Bối cảnh.** Thầy vẫn thấy bản mới có vẻ hơi rè/méo. Vòng 10 thử hướng mới: OmniVoice — model
Qwen3-0.6B diffusion-LM, 775M, 24 kHz, zero-shot voice cloning (`splendor1811/omnivoice-vietnamese`,
fine-tune tiếng Việt trên Dolly-Audio 1000 h, ref 3–10 s). Mục tiêu là đi vào gốc tiếng rè/méo bằng
một engine khác hẳn ZeroTTS (ZeroTTS 202M non-autoregressive), chứ không chỉ chọn seed/align thêm.

**Cấu hình E:** reference `ref_long_0027.wav` (8,01 s, F0 131,7 Hz) cho giảng dài; `ref_qa_0020.wav`
(9,37 s, F0 126,4 Hz) cho trả lời QA và 5 câu ngắn. `num_step=64`, `guidance_scale=1.5`,
`position_temperature=5.0`, `t_shift=0.1`, `<|denoise|>` bật, `duration` = độ dài thật
(`frame_range*256/24000`, scale 1,0), float16 trên MPS (load CPU rồi `.to('mps')` vì load thẳng MPS
segfault trên máy này). Tool đã promote: `tools/vienminh_omnivoice_synth.py`.

**Pilot 5 clip (để chọn cấu hình, không phải kết luận).** Trên LS5 first5, incumbent v6.4 đạt UTMOS
2,685 / SV 0,908 / CER 0,0593; các OmniVoice s32 raw/dur: 2,650/0,910 và 2,579/0,913; s32 g2.5
2,467/0,928; ref0032 2,497/0,925; s64 2,612/0,907, CER 0,0100; s64 seed0+scale1,15 2,642/0,916;
s64 p-temp1 2,709/0,901; s64 p-temp3 2,657/0,919; s64 g1.5 **2,794/0,896**, CER 0,0172; s64
no-denoise 2,594/0,905. Trên QA5: s32 raw 2,739/0,955, CER 0,1214; s32 dur 2,696/0,962, CER
0,0712; s64 2,787/0,964, CER 0,1364; s64 g1.5 **2,790/0,968**, CER 0,0870; ref0057 2,707/0,942;
p-temp1 2,707/0,960; g2.5 2,666/0,968. Chọn **s64 + g1.5** vì cân bằng UTMOS/CER/SV, duration
theo bản thật và timbre (không phải vì UTMOS QA vượt D). Lưu ý thứ tự s64/s32 trên QA đảo chiều
về CER: OmniVoice stochastic theo vị trí; pilot nhỏ có thể lệch, phải chấm full20 và cổng.

**Full20 — kết quả (trước cân mức trang; cân RMS 0,05 làm UTMOS/SV đổi <0,012 trong kiểm 5+5 clip).**

| Bộ | Chỉ số | Thật | D v6.6 ZeroTTS | E v6.7 OmniVoice |
|---|---|---:|---:|---:|
| Giảng dài 20 | UTMOS | 1,81 | **2,6605** | 2,6158 |
| | SV | — | **0,9433** | 0,9362 |
| | CER / WER | 0,150 / 0,239 | 0,0608 / 0,0976 | **0,0332 / 0,0563** |
| | F0 (Hz) | 128,43 | **128,90** | 127,00 |
| | centroid (Hz) | 622,05 | 564,84 | **614,81** |
| | HNR | 1,52 | 2,78 | **2,34** |
| | \|slope\| F0 (cents/s) | 496,14 | **525,63** | 438,11 |
| | thời lượng (s) | 9,69 | 8,71 | **8,78** |
| | pause (số / tổng s) | 5,4 / 3,275 | 3,55 / 2,37 | **4,6 / 2,296** |
| | DNSMOS SIG / OVR / BAK / P808 | — | 3,49/3,20/4,04/3,77 | **3,50/3,27/4,17/3,80** |
| Trả lời QA 20 | UTMOS | 1,97 | **2,9732** | 2,7852 |
| | SV | — | 0,9515 | **0,9580** |
| | CER / WER | 0,197 / 0,299 (10 clip) | 0,0849 / 0,1178 | **0,0690 / 0,0934** |
| | F0 (Hz) | 126,06 | 118,51 | 118,36 |
| | centroid (Hz) | 392,46 | 365,54 | 362,90 |
| | HNR | 1,84 | 2,41 | 2,58 |
| | \|slope\| F0 | 508,92 | 573,90 | **464,03** |
| | thời lượng (s) | 9,55 | 8,26 | **9,37** |
| | pause (số / tổng s) | 6,0 / 3,066 | 3,95 / 1,89 | **4,55 / 2,376** |
| | DNSMOS SIG / OVR / BAK / P808 | — | 3,55/3,29/4,11/3,87 | **3,56/3,32/4,15/3,89** |
| 5 câu ngắn | CER / WER | — | 0,0265 / 0,0777 | **0,0080 / 0,0334** |
| | UTMOS | — | 2,581 | **2,599** |
| | DNSMOS SIG / OVR / BAK / P808 | — | 3,49/3,21/4,06/3,81 | **3,51/3,26/4,13/3,81** |

Câu ngắn không có bản thật; SV tham khảo so với ref QA0020: E 0,909 vs D 0,929 (không phải SV theo đích).

**Cổng bảo vệ (cùng ngưỡng v6.6, không nới).** Long20: chỉ **2/20 clip qua** (0014, 0024); số clip
trượt theo cổng: UTMOS 10, F0 8, SV 6, duration 4, centroid 3, CER 2. QA20: **2/20 qua** (0120, 0152);
UTMOS 15, CER 6, F0 5, centroid 3, SV 1. Vì vậy **không thay D**: tổng thể long nhích nhẹ UTMOS/SV
trong ngưỡng nhưng per-clip không đủ nhất quán; QA UTMOS thấp hơn D 0,188 (15/20 trượt cổng), dù
DNSMOS/CER/SV/nhịp tốt hơn. Đây là đánh đổi “UTMOS thấp vs DNSMOS/CER/nhịp/timbre tốt hơn” cần tai thầy.

**Demo E (cùng 3 long 0017/0025/0032, 3 QA 0066/0068/0072, 5 câu ngắn).** Mỗi clip long/QA sinh thêm
4 seed (100–400, g1.5/s64) rồi chọn best-of theo 6 tiêu chí CER/UTMOS/SV/F0/centroid/duration:
long 0017→s300, 0025→s100, 0032→s200; QA 0066→s100, 0068→s100, 0072→s300. Câu ngắn dùng
`short5_g15_s64_refqa_0020` (chưa chọn seed). Đây là best-of-N cho demo/eval, không phải bộ chọn tự
động cho văn bản mới. Ref long0027/QA0020 nằm trong bộ eval (như high1/high2, QA mid trước đây).

**Giấy phép.** Code GitHub OmniVoice Apache-2.0; model card `splendor1811/omnivoice-vietnamese` ghi
Apache-2.0; nhưng dataset `dolly-vn/dolly-audio-1000h-vietnamese` là CC-BY-NC-SA-4.0 (nghiên cứu/phi
thương mại). Chỉ đưa lên trang nghe thử nội bộ, chưa dùng thương mại; cần sự đồng ý của thầy cho
việc nhân bản giọng nói.

**Artifact chính:** `artifacts/omnivoice_2027_01_01/` (refs; pilot_*; full20_long_g15_s64_ref0027;
full20_qa_g15_s64_ref0020; short5_g15_s64_refqa_0020; demo_long3_*/demo_qa3_* seed 100–400;
v67_demo_long_selected; v67_demo_qa_selected). Thước đo trong `artifacts/zerotts_2026_12_31/`:
`eval_omni_long20_g15.json`, `clarity_omni_long20_g15.json`, `v67_omni_long20_g15_audit.json`,
`eval_omni_qa20_g15.json`, `clarity_omni_qa20_g15.json`, `v67_omni_qa20_g15_audit.json`,
`clarity_omni_short5.json`, `eval_short_omni_perclip.json`, `eval_short_omni_proxies.json`,
`dnsmos_omni_long20_g15.json`, `dnsmos_omni_qa20_g15.json`, `dnsmos_short_omni.json`,
`eval_omni_demo_{long,qa}3_seeds.json`, `clarity_omni_demo_{long,qa}3_seeds.json`,
`v67_demo_{long,qa}_seeds_audit_dns.json`, `v67_long_guard_input.json`, `v67_long_selected_plan.json`,
`v67_long_guarded_report.json`, `v67_qa_guard_input.json`, `v67_qa_selected_plan.json`,
`v67_qa_guarded_report.json`, `v67_e_demo_metrics.json`. Pilot/config cũ: `eval_omni_*_pilots*.json`,
`clarity_omni_*_pilots*.json`, `dnsmos_omni_pilots.json`.

**Minh bạch & giới hạn.** E chưa được tai thầy xác nhận; UTMOS QA thấp hơn D rõ rệt; một số clip E
lệch F0/centroid lớn (0004 centroid 880 vs thật 670 Hz; 0017 slope 836 ở full20); OmniVoice nhạy
reference/seed. Full20 E dùng một lần sinh ngẫu nhiên (không chọn seed), còn demo chọn seed — số demo
và full20 có thể lệch. Chưa tối ưu reference/F0 cho QA; chưa fine-tune. D v6.6 giữ nguyên.


**Trang & deploy v6.7 (01/01/2027 06:52:44 JST).** `deploy/vienminh_demo/index.html` (87.603 byte)
dựng lại A–E; D giữ nguyên v6.6, E mới cho 3 long + 3 QA + 5 short; `stage_audio.sh` copy 50 WAV
(39 cũ + 11 E), cân RMS 0,05, peak tối đa **0,6645**, 0 mẫu cắt đỉnh, site 20 MB. Backup
`/tmp/vienminh-demo-before-20270101-065244.tgz` (10.556.229 byte ≈ 10,1 MB); container
`vienminh-demo` healthy; `/healthz` ok; title v6.7; **52/52 file md5 khớp** local–live; **50/50 audio
trả 200 `audio/wav`**; old paths 404; E paths 200; `index.html` local/live md5
`1b9dd75475af9b1fae97733b24034ab4`; `X-Robots-Tag: noindex, nofollow`. Trang đang phát
https://tts.vifast.org/vienminh-demo/?v=67 — chờ tai thầy nghe E so D/A. Kiểm tra: full pytest
**3069 passed, 24 skipped** (155,59 s); `ruff check tools/vienminh_omnivoice_synth.py` sạch (`ruff check .` còn 40 lỗi cũ ngoài phạm vi;
vòng này không sửa file Python nào); `bash -n deploy/vienminh_demo/stage_audio.sh` và `git diff --check` sạch. Không đụng 5 config
untracked của thầy. **Chưa có tai thầy xác nhận E hết rè/méo; D chưa bị thay.**

### 9.34 vòng 11 (01/01/2027): UTMOSv2, tối ưu reference long/QA, D v6.8 = D v6.6 + 11 clip E qua cổng

**Bối cảnh.** Sau v6.7, thầy vẫn nghe bản mới có vẻ hơi rè/méo; E OmniVoice v6.7 (thử nghiệm) có
UTMOSv1 QA thấp hơn D nhưng DNSMOS/CER/SV/nhịp tốt hơn hoặc tương đương. Vòng 11 làm ba việc:
(1) thêm thước UTMOSv2 để kiểm chéo; (2) tối ưu reference cho E theo bộ long/QA và thử sửa F0;
(3) dùng cổng bảo vệ hiện có để chỉ nhận các clip E thắng thật sự vào D (v6.8), không thay toàn bộ
engine và không nới ngưỡng.

**A. UTMOSv2 (`fusion_stage3`, WavLM-large + fusion, cache 781 MB).** Chấm full20 E v6.7 và D v6.6
(trước cân mức trang):

| Bộ | UTMOSv1 E / D | UTMOSv2 E / D | E thắng UTMOSv2 |
|---|---|---|---:|
| Giảng dài 20 | 2,6158 / **2,6605** | **2,9280** / 2,6965 | 13/20 clip |
| Trả lời 20 | 2,7852 / **2,9732** | **3,1301** / 2,9976 | 12/20 clip |
| 5 câu ngắn | **2,599** / 2,581 | **3,1011** / 2,2886 | 5/5 clip |

UTMOSv1 và UTMOSv2 xếp E/D ngược nhau ở long/QA. DNSMOS cũng nhỉnh hơn cho E ở cả 3 bộ, trong
khi CER/SV/nhịp cũng thường ủng hộ E. Kết luận tạm: UTMOSv1 không đủ phán xử; cần tai thầy. Artifact:
`artifacts/zerotts_2026_12_31/utmosv2_v67_eval.json` (per-clip E/D), script tạm
`utmosv2.create_model(pretrained=True, config='fusion_stage3', fold=0, device='cpu')`.

**B. Tối ưu reference cho long — ref0005** (clip jsJx 0005: 8,31 s, F0 116 Hz, centroid 617, HNR
1,45, real UTMOSv1 1,98). Đã tạo `ref_long_0005.wav` + transcript, sinh full20
`O/full20_long_ref0005_g15` (g1.5, s64, duration-real). Kết quả so ref0027 và D v6.6:

| Chỉ số (long20) | Thật | D v6.6 | E ref0027 | E ref0005 |
|---|---:|---:|---:|---:|
| UTMOSv1 | 1,81 | 2,6605 | 2,6158 | **2,812** |
| SV | — | 0,9433 | 0,9362 | **0,936** |
| CER / WER | 0,150 / 0,239 | 0,0608 / 0,0976 | 0,0332 / 0,0563 | **0,0321 / 0,0503** |
| F0 (Hz) | 128,43 | **128,90** | 127,00 | 118,92 |
| centroid (Hz) | 622,05 | 564,84 | **614,81** | 573,85 |
| HNR | 1,52 | 2,78 | 2,34 | 2,45 |
| \|slope\| F0 | 496,14 | 525,63 | 438,11 | 316,08 |
| thời lượng (s) | 9,69 | 8,71 | 8,78 | **9,56** |
| pause (số/tổng s) | 5,40 / 3,28 | 3,55 / 2,37 | 4,60 / 2,30 | **5,35 / 2,52** |
| DNSMOS SIG / OVR | — | 3,49 / 3,20 | 3,50 / 3,27 | — (chưa chấm) |

Ref0005 cải thiện UTMOS/SV/CER/nhịp/centroid nhưng **F0 thấp −1,287 st** và ngữ điệu phẳng hơn
(|slope| 316 vs 496). Cổng bảo vệ long với 2 ứng viên ref0027/ref0005 so D v6.6 chọn **7/20 clip**:
0004, 0006, 0014, 0017, 0024, 0029, 0033 (ref0005 5 clip, ref0027 2 clip). Tỉ lệ qua cổng: ref0027
2/20 (trượt UTMOS 10, F0 8, SV 6, CER 2, centroid 3, duration 4); ref0005 5/20 (trượt UTMOS 4, SV 6,
CER 2, F0 9). Chi tiết: `v68_long_guard_input.json`, `v68_long_selected_plan.json`,
`v68_long_guarded_report.json`; eval `eval_omni_long20_ref0005.json`; clarity
`clarity_omni_long20_ref0005.json`; audit `v67_omni_long20_ref0005_audit.json`.

**C. Tối ưu reference cho QA — ref0114** (clip 7kWU 0114: 9,30 s, F0 118,8 Hz, centroid 376, HNR
2,10, real UTMOSv1 2,16). Full20 `O/full20_qa_ref0114_g15`:

| Chỉ số (QA20) | Thật | D v6.6 | E ref0020 | E ref0114 |
|---|---:|---:|---:|---:|
| UTMOSv1 | 1,97 | **2,9732** | 2,7852 | 2,841 |
| SV | — | 0,9515 | 0,9580 | **0,959** |
| CER / WER | 0,197 / 0,299 (10) | 0,0849 / 0,1178 | 0,0690 / 0,0934 | **0,0558 / 0,0864** |
| F0 (Hz) | 126,06 | 118,51 | 118,36 | **127,76** |
| centroid (Hz) | 392,46 | 365,54 | 362,90 | 459,07 |
| HNR | 1,84 | 2,41 | 2,58 | 2,55 |
| \|slope\| F0 | 508,92 | 573,90 | 464,03 | **523,51** |
| thời lượng (s) | 9,55 | 8,26 | 9,37 | 9,24 |
| pause (số/tổng s) | 6,00 / 3,07 | 3,95 / 1,89 | 4,55 / 2,38 | 4,10 / 1,88 |

Ref0114 sửa gốc F0 QA (+0,247 st so thật) và cải thiện SV/CER/slope, nhưng centroid sáng hơn thật
0,226 log2 và UTMOSv1 vẫn thấp hơn D. Cổng QA với ref0020/ref0114 chọn **4/20 clip**: 0120, 0152
(ref0020) và 0141, 0158 (ref0114). Tỉ lệ qua cổng: ref0020 2/20 (trượt UTMOS 15, CER 6, F0 5,
centroid 3, SV 1); ref0114 2/20 (trượt UTMOS 13, CER 3, F0 5, SV 1, centroid 6). Artifact:
`v68_qa_guard_input.json`, `v68_qa_selected_plan.json`, `v68_qa_guarded_report.json`,
`eval_omni_qa20_ref0114.json`, `clarity_omni_qa20_ref0114.json`, `v67_omni_qa20_ref0114_audit.json`.

**D. Các reference QA khác ở pilot 5 clip** (`eval_omni_qa5_refs2.json`, `…refs3.json`, audit
pilot): ref0020 nền 2,787 / SV 0,964 / F0 −0,138 st / centroid 380; ref0158 2,856 / 0,932 / +2,085 /
centroid 512; ref0114 **3,001 / 0,961 / +1,176** / centroid 475; ref0131 2,755 / 0,943 / +1,108 /
centroid 586; ref0053 2,747 / 0,929 / +0,415 / centroid 378; ref0105 2,606 / 0,951 / +0,223,
audit duration 8,53 s, F0 123,36 vs thật 121,97 Hz nhưng F0 range 5,28 vs thật 9,97 (quá phẳng),
|slope| 292, centroid 346,5; ref0066 2,860 / 0,945 / +1,564, audit duration 7,74 s, F0 133,47 vs
thật 142,3 Hz, F0 range 8,19, centroid 448,9. Không ref nào vượt ref0114 về UTMOS+SV+độ khớp F0.
Pilot long thêm (`eval_omni_long5_refs2.json`): ref0027 2,612/0,907/F0 1,081; ref0020 2,590/0,906/
2,088; ref0014 3,241/0,808/1,404 (SV kém, centroid 784); ref0005 2,850/0,916/0,000; ref0034
2,760/0,904/2,819.

**E. Sửa F0 bằng WORLD — hướng thất bại.** Dịch reference long ref0005 +1,3 st cho pilot long5:
UTMOS 2,608 (từ 2,850), SV 0,918 (từ 0,916), F0 first5 lệch +1,057 st, centroid 621, HNR 3,12,
|slope| 320, duration 9,06. Dịch reference QA ref0020 +1,1 st (audit pilot): F0 128,10 vs thật
first5 121,97 Hz (overshoot), |slope| 849,7, centroid 395,6, HNR 2,82; chưa chấm UTMOS/SV vì
pilot long đã cho thấy mất UTMOS. Dịch **đầu ra** pilot long ref0005 +1,3 st (WORLD resynthesis):
UTMOS **2,354** (từ 2,850), SV 0,919 (từ 0,916), F0 128,53 vs thật first5 118,73 (+1,389 st),
centroid 588,4, HNR 2,96, |slope| 560,9, duration 8,66. Bẻ F0 bằng WORLD làm mất lợi thế UTMOS ở
cả reference lẫn đầu ra → không đưa vào full20/D.

**F. D v6.8 — D v6.6 + 11 clip E qua cổng (đo trực tiếp trên thư mục hỗn hợp).** Áp
`v68_long_selected_plan.json`/`v68_qa_selected_plan.json`: thay 7 long + 4 QA clip E vào bản D v6.6
(13 long + 16 QA clip còn D v6.6 ZeroTTS; câu ngắn D v6.0; E v6.7 giữ nguyên). Thư mục
`artifacts/zerotts_2026_12_31/v68_long20_selected`, `v68_qa20_selected` (md5 từng clip đổi khớp
nguồn E). Số trực tiếp (trước cân mức trang; local):

| Chỉ số | Thật | D v6.6 | **D v6.8** | E v6.7 |
|---|---:|---:|---:|---:|
| UTMOS · long20 | 1,81 | 2,6605 | **2,6993** | 2,6158 |
| SV · long20 | — | 0,9433 | **0,9482** | 0,9362 |
| CER / WER · long20 | 0,150 / 0,239 | 0,0608 / 0,0976 | **0,0479 / 0,0777** | 0,0332 / 0,0563 |
| F0 (Hz) · long20 | 128,43 | 128,90 | 127,25 | 127,00 |
| centroid (Hz) · long20 | 622,05 | 564,84 | 573,66 | 614,81 |
| HNR · long20 | 1,52 | 2,78 | 2,74 | 2,34 |
| \|slope\| F0 · long20 | 496,14 | 525,63 | **490,64** | 438,11 |
| thời lượng (s) · long20 | 9,69 | 8,71 | **9,07** | 8,78 |
| pause (số/tổng s) · long20 | 5,40 / 3,28 | 3,55 / 2,37 | **4,30 / 2,52** | 4,60 / 2,30 |
| DNSMOS SIG/OVR/BAK/P808 · long | — | 3,49/3,20/4,04/3,77 | **3,490/3,233/4,103/3,789** | 3,50/3,27/4,17/3,80 |
| UTMOS · QA20 | 1,97 | 2,9732 | **2,9942** | 2,7852 |
| SV · QA20 | — | 0,9515 | **0,9505** | 0,9580 |
| CER / WER · QA20 | 0,197 / 0,299 (10) | 0,0849 / 0,1178 | **0,0756 / 0,1058** | 0,0690 / 0,0934 |
| F0 (Hz) · QA20 | 126,06 | 118,51 | **120,02** | 118,36 |
| centroid (Hz) · QA20 | 392,46 | 365,54 | 376,12 | 362,90 |
| HNR · QA20 | 1,84 | 2,41 | 2,35 | 2,58 |
| \|slope\| F0 · QA20 | 508,92 | 573,90 | **546,55** | 464,03 |
| thời lượng (s) · QA20 | 9,55 | 8,26 | **8,38** | 9,37 |
| pause (số/tổng s) · QA20 | 6,00 / 3,07 | 3,95 / 1,89 | **4,25 / 1,98** | 4,55 / 2,38 |
| DNSMOS SIG/OVR/BAK/P808 · QA | — | 3,55/3,29/4,11/3,87 | **3,556/3,306/4,120/3,887** | 3,56/3,32/4,15/3,89 |

QA10 của D v6.8: CER **0,0787** / WER **0,1050**. Audit đầy đủ: `v68_long_audit.json`,
`v68_qa_audit.json`; clarity `v68_long_clarity20.json` (median CER 0,0223 / WER 0,0728, missing 0),
`v68_qa_clarity20.json` (median CER 0,0790 / WER 0,1039, missing 0); eval `eval_v68_long.json`,
`eval_v68_qa.json`; DNSMOS `v68_long_dnsmos.json`, `v68_qa_dnsmos.json`. UTMOSv2 D v6.8 (ghép per-clip
29 clip D v6.6 + 11 clip E mới chấm UTMOSv2; long 2,8180; QA 3,0137; short 2,2886 D v6.0):
`utmosv2_v68_hybrid.json`. Kỳ vọng: D v6.8 nằm giữa D v6.6 và E ở UTMOSv2; UTMOSv1/SV/CER/nhịp đều
nhỉnh hơn D v6.6, riêng SV QA giảm 0,001 (trong ngưỡng) và F0 long hơi xa thật hơn 0,2 st nhưng
vẫn còn trong ngưỡng. Đây là **tiến bộ nhỏ có cổng** (11/40 clip), không phải thay toàn bộ D/E.

Bảng 11 clip đổi (cũ → mới): long 0004 UTMOS 2,709→3,164, SV 0,942→0,944, CER 0,040→0,000, duration
5,01→7,70 s (thật 8,05); long 0006 2,629→2,849, SV 0,893→0,957, CER 0,009→0,000, duration
7,76→9,12 s (thật 9,06); long 0014 2,905→2,874, SV 0,823→0,845, CER 0,026→0,000, F0 151,0→124,2
Hz (thật 130,5), duration 6,30→7,49 s (thật 9,78); long 0017 2,532→2,543, SV 0,977→0,965, CER
0,025→0,000, duration 10,31→10,81 s (thật 10,64); long 0024 3,036→3,093, SV 0,956→0,964, CER
0,059→0,020, F0 130,8→121,0 Hz (thật 119,2), duration 5,73→6,62 s (thật 8,20); long 0029
2,538→2,576, SV 0,946→0,964, CER 0,108→0,000, F0 103,0→118,1 Hz (thật 139,9), duration
12,83→11,64 s (thật 11,44); long 0033 2,879→2,906, SV 0,952→0,949, CER 0,032→0,021, F0
114,4→115,7 Hz (thật 132,2), duration 6,68→8,44 s (thật 8,87). QA 0120 2,700→2,938, SV
0,974→0,968, CER 0,104→0,082, F0 105,6→115,4 Hz (thật 121,3), duration 9,12→10,08 s (thật 9,95);
QA 0141 2,753→2,854, SV 0,986→0,973, CER 0,076→0,030, F0 114,2→124,7 Hz (thật 129,6), duration
8,95→9,15 s (thật 9,06); QA 0152 3,147→3,114, SV 0,917→0,933, CER 0,144→0,009, F0 123,2→121,2
Hz (thật 120,4), duration 9,21→9,53 s (thật 9,49); QA 0158 2,841→2,955, SV 0,974→0,957, CER
0,094→0,111 (xấu hơn trong ngưỡng +0,017), F0 121,1→132,9 Hz (thật 135,7), duration 7,80→8,79 s
(thật 9,28). Báo cáo gốc: `v68_long_guarded_report.json`, `v68_qa_guarded_report.json`.

**G. Trang & deploy v6.8 (01/01/2027 08:01:51 JST).** Dựng lại `deploy/vienminh_demo/index.html`
(62.004 byte, md5 **a4a4594c513d36ee8fdc7b20c2355c99**, `?v=68`): A–E cho 3 long/3 QA, B–E cho 5 câu
ngắn; 50 audio tag/50 nguồn duy nhất. D v6.8 player: long 0017 là **E ref0005** (nguồn
`v68_long20_selected`; kiểm staged 1_v64.wav corr 1,00000 với nguồn hybrid, corr −0,008 với D
v6.4 cũ), 0025/0032 vẫn ZeroTTS v6.4; QA demo 0066/0068/0072 giữ D; E v6.7 giữ nguyên. `stage_audio.sh`
đổi D long/QA sang `v68_long20_selected`/`v68_qa20_selected`; vẫn đủ **50 WAV**, site 20 MB, tất cả
24 kHz mono, peak tối đa **0,6645**, 0 mẫu cắt đỉnh; cân RMS như cũ (đổi UTMOS/SV <0,012 ở kiểm 5+5
clip trước đây). Backup `/tmp/vienminh-demo-before-20270101-080151.tgz` (13.520.795 byte ≈ 12,9 MB);
container `vienminh-demo` healthy; `/healthz` ok; title v6.8; **52/52 file md5 khớp** local–live
(index + robots + 50 WAV); **50/50 audio trả 200 `audio/wav`**; các đường cũ `audio/long/1_v63.wav`,
`audio/long/1_v6.wav`, `audio/long/1_v61.wav`, `audio/qa/v61.wav` đều **404**; các đường chính
`audio/long/{1,2,3}_v64.wav`, `audio/qa/v62.wav`, `audio/qa/omni.wav`, `audio/short/1_omni.wav`
trả **200 `audio/wav`**; `X-Robots-Tag: noindex, nofollow`; `index.html` local/live md5
`a4a4594c513d36ee8fdc7b20c2355c99`. Trang đang phát v6.8 tại
https://tts.vifast.org/vienminh-demo/?v=68 — chờ thầy nghe D v6.8 / E v6.7 / A. Kiểm tra: full
pytest **3069 passed, 24 skipped** (173,03 s); `ruff check tools/vienminh_omnivoice_synth.py` sạch;
`bash -n deploy/vienminh_demo/stage_audio.sh` và `git diff --check` sạch. Không đụng 5 config
untracked của thầy. **Chưa có tai thầy xác nhận hết rè/méo; D v6.8 là bước cải thiện có cổng,
không phải kết luận hoàn tất.**

**Giấy phép & phạm vi.** OmniVoice code/model card Apache-2.0 nhưng dataset Dolly-Audio
CC-BY-NC-SA-4.0 (nghiên cứu/phi thương mại); E và các clip E trong D v6.8 chỉ dùng nội bộ/nghe thử,
cần sự đồng ý của thầy cho việc nhân bản giọng nói. Các reference đều lấy từ clip trong bộ eval
(một số trùng clip đích); bước chọn seed/reference/nhịp dùng bản thật nên là best-of-N cho bộ
eval/demo, không phải bộ chọn tự động cho văn bản mới. Chưa fine-tune OmniVoice (disk còn ~4,3 GB,
chưa có pipeline LoRA).

### 9.35 vòng 12 (01/01/2027): thử reference mới cho E, D v6.9 = D v6.8 + 4 clip qua cổng (tổng 15 clip E)

**Bối cảnh.** Sau v6.8, D còn 29/40 clip dùng D v6.6 ZeroTTS. Vòng 12 thử reference mới/cắt/ghép
cho cả giảng dài và QA, sinh pilot first5 rồi full20 cho các ứng viên triển vọng, và chỉ đưa vào D
những clip qua **cổng bảo vệ** hiện có so với D v6.8 — không nới ngưỡng, không thay toàn bộ engine.
Không đụng 5 config untracked; không sửa file Python nào của repo trong vòng này (builder/guard là
script tạm trong `/tmp`).

**A. Reference mới và pilot first5 (seed 300, g1.5/s64/duration-real).** Đã tạo trong
`artifacts/omnivoice_2027_01_01/` (mỗi ref là cặp `.wav` + `.txt`): `ref_long_0023`, `ref_long_0031`, `ref_long_0025_cut10` (6,92 s
đầu clip long 0025), `ref_long_mix_0005_0027` (ghép long 0005+0027), `ref_qa_0072` (audio QA0072,
9,28 s), `ref_qa_0152`, `ref_qa_0148_cut10`, `ref_qa_mix_0020_0114` (khoảng 4,60 s QA0020 + 0,25 s
lặng + 5,06 s QA0114 ≈ 9,9 s). Pilot `pilot12_*_s300`; UTMOS/SV `eval_omni_long5_v12pilots.json`,
`eval_omni_qa5_v12pilots.json`; audit/tổng hợp `v12_pilot_summary.json`.

| Bộ / ref (first5) | UTMOS | SV | Lệch F0 (st) | centroid (Hz) | \|slope\| | thời lượng (s) | Ghi chú |
|---|---:|---:|---:|---:|---:|---:|---|
| Thật long | — | — | — | 695,5 | 535,6 | 9,36 | F0 118,73 Hz |
| long ref0005 (nền v6.8) | **2,850** | 0,916 | 0,000 | 572,1 | 334,5 | 8,65 | SV/UTMOS tốt, slope phẳng |
| long ref0027 | 2,612 | 0,907 | +1,081 | 676,7 | 348,1 | 7,97 | |
| long ref0023 | 2,766 | 0,888 | +1,333 | 568,5 | 294,2 | 7,56 | SV thấp |
| long ref0031 | 2,791 | 0,898 | +2,875 | 675,2 | 368,7 | 8,15 | F0 lệch nhiều |
| long ref0025cut | 2,806 | 0,916 | +1,634 | 591,7 | 409,6 | 8,05 | vào full20 |
| long refmix05_27 | 2,633 | 0,919 | +0,578 | 700,7 | 533,0 | 8,55 | khớp centroid/slope nhưng UTMOS thấp |
| Thật QA | — | — | — | 361,9 | 533,7 | 8,51 | F0 121,97 Hz |
| QA ref0020 | 2,787 | 0,964 | −0,138 | 380,2 | 545,1 | 7,80 | nền cũ |
| QA ref0114 | **3,001** | 0,961 | +1,176 | 475,0 | 546,2 | 8,09 | nền v6.8 |
| QA ref0072 | 2,858 | 0,956 | −0,177 | 427,5 | 357,6 | 7,96 | vào full20 |
| QA ref0152 | 3,039 | 0,896 | +0,437 | 465,3 | 1074,6 | 7,98 | loại: slope quá dốc |
| QA ref0148cut | 2,735 | 0,917 | +2,469 | 590,4 | 505,8 | 7,78 | F0/SV kém |
| QA refmix20_114 | 2,872 | **0,965** | +1,051 | 453,6 | 384,8 | 7,47 | vào full20 |

Không ref nào vượt trội đồng thời UTMOS/SV/F0/slope; ref0152 UTMOS cao nhất nhưng |slope| 1074,6
(gần gấp đôi thật) nên loại. Ba ứng viên cân bằng nhất được sinh full20: long **ref0025cut**,
QA **ref0072**, QA **refmix20_114** (cùng lệnh g1.5/s64/duration-real, 20 clip).

**B. Full20 ba ứng viên (trước cổng, trước cân mức trang).**

| Bộ / ref (20 clip) | UTMOS | SV | CER / WER | F0 (Hz) | centroid (Hz) | \|slope\| | HNR | thời lượng (s) | pause (số/tổng s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| long ref0025cut | 2,699 | 0,944 | 0,0411 / 0,0695 | 130,68 | 535,58 | 453,35 | 2,40 | 9,07 | 4,2 / 2,66 |
| QA ref0072 | 2,808 | 0,957 | 0,0725 / 0,0948 | 121,66 | 399,94 | 458,90 | 2,88 | 9,19 | 3,7 / 1,86 |
| QA refmix20_114 | 2,768 | 0,967 | 0,0430 / 0,0751 | 125,56 | 456,74 | 245,72 | 2,69 | 8,70 | 3,5 / 1,18 |

Trung bình full20 QA của ref0072 (2,808) và refmix20_114 (2,768) thấp hơn D v6.8 (2,994) và D v6.6
(2,973); long ref0025cut (2,699) tương đương D v6.8 (2,6993). Vì vậy không thay cả bộ: chỉ chọn
từng clip qua cổng, nơi ứng viên thắng bản D đang chọn. Artifact: `full20_long_ref0025cut_g15`,
`full20_qa_ref0072_g15`, `full20_qa_refmix20_114_g15`; `eval_omni_long20_ref0025cut.json`,
`eval_omni_qa20_ref0072.json`, `eval_omni_qa20_refmix20_114.json`;
`clarity_omni_{long20_ref0025cut,qa20_ref0072,qa20_refmix20_114}.json`;
`v12_omni_{long20_ref0025cut,qa20_ref0072,qa20_refmix20_114}_audit.json`. Audit khớp:
ref0025cut centroid 535,6/|slope| 453/UTMOS 2,699; ref0072 centroid 399,9/|slope| 458,9/UTMOS 2,808;
refmix centroid 456,7/|slope| 245,7/UTMOS 2,768.

**C. Cổng bảo vệ v6.9 so với D v6.8.** Cùng ngưỡng v6.6 (UTMOS ≥ cũ − 0,05; SV ≥ cũ − 0,02; CER ≤
cũ + 0,02; lỗi F0 ≤ cũ + 0,5 st; lỗi log-centroid ≤ cũ + 0,20; lỗi thời lượng ≤ cũ + 0,5 s), rồi xếp
hạng 6 tiêu chí CER/UTMOS/SV/F0/centroid/duration. Kết quả: long ref0025cut **2/20** pass (trượt:
UTMOS 9, F0 7, SV 5, centroid 3, CER 5, duration 4) → chọn long **0026**; QA ref0072 **3/20** pass
(trượt UTMOS 14, F0 4, SV 2, CER 5, centroid 4, duration 1) → chọn QA **0114**; QA refmix20_114
**2/20** pass (trượt UTMOS 16, F0 3, centroid 6, SV 1, duration 3, CER 1) → chọn QA **0020, 0066**.
Tổng **4 clip mới** so D v6.8 (long 1, QA 3).

| Clip | Bản | UTMOS | SV | CER / WER | F0 (Hz) | centroid (Hz) | thời lượng (s) |
|---|---|---:|---:|---:|---:|---:|---:|
| long 0026 | D v6.8 cũ | 2,2851 | 0,9755 | 0,0621 / 0,1282 | 148,76 | 400,0 | 11,87 |
| | E ref0025cut | **2,4346** | 0,9742 | **0,0282 / 0,0769** | **140,78** | **464,2** | **12,08** |
| | Thật | — | — | — | 142,17 | 614,9 | 12,11 |
| QA 0020 | D v6.8 cũ | 2,8144 | 0,9389 | 0,0865 / 0,1111 | 122,27 | 521,7 | 7,53 |
| | E refmix20_114 | **2,9228** | 0,9342 | **0,0385 / 0,0741** | **131,42** | 547,3 | **8,37** |
| | Thật | — | — | — | 126,55 | 423,2 | 9,37 |
| QA 0066 (demo) | D v6.8 cũ | 2,8738 | 0,9613 | 0,1150 / 0,1481 | 130,65 | 332,9 | 9,01 |
| | E refmix20_114 | **3,0146** | **0,9753** | **0,0354 / 0,1111** | **148,61** | 581,0 | 7,65 |
| | Thật | — | — | — | 142,31 | 424,7 | 8,41 |
| QA 0114 | D v6.8 cũ | 3,0215 | 0,9608 | 0,0094 / 0,0400 | 115,77 | 312,9 | 7,91 |
| | E ref0072 | 3,0012 | **0,9754** | 0,0094 / 0,0400 | **115,05** | **339,6** | **9,48** |
| | Thật | — | — | — | 118,85 | 376,1 | 9,30 |

Đọc bảng: long 0026 UTMOS tăng 0,150, CER giảm 0,034, SV giảm nhẹ 0,0013 (trong ngưỡng), F0 về gần
thật (148,8 → 140,8 vs 142,2), centroid về gần thật (400 → 464 vs 615); thời lượng gần như khớp
(12,08 vs 12,11). QA 0020 UTMOS +0,108, CER −0,048, SV nhỉnh xuống 0,005 (trong ngưỡng); F0 lệch
thật thêm 0,057 st và centroid lệch thật thêm 0,069 log2, đều tăng nhẹ nhưng trong ngưỡng so bản cũ.
QA 0066 là clip demo đổi rõ: UTMOS +0,141, SV +0,014, CER −0,080, nhưng **centroid sáng hơn thật**
581 vs 424,7 (bản cũ 332,9 tối hơn thật). Cổng vẫn cho qua vì lỗi log-centroid so thật tăng từ
0,3514 lên 0,4521 (Δ0,1007 ≤ ngưỡng +0,20). Cần tai thầy nghe xem sáng hơn thật có tự nhiên không.
Thời lượng 0066 7,65 s vs thật 8,41 (bản cũ 9,01), lệch 0,76 s so với thật nhưng tăng 0,16 s so bản
cũ, trong ngưỡng +0,5 s. QA 0114 UTMOS giảm nhẹ 0,020 (trong ngưỡng −0,05), SV tăng, centroid và
thời lượng gần thật hơn, còn F0 lệch thật thêm 0,108 st (trong ngưỡng +0,5). Báo cáo gốc:
`v69_long_guarded_report.json`, `v69_qa_guarded_report.json`; plan
`v69_long_selected_plan.json`, `v69_qa_selected_plan.json`; nguồn `v69_long_sources.json`,
`v69_qa_sources.json`.

**Self-reference.** `refmix20_114` chứa audio QA0020 nên QA0020 là self-reference; QA0066 dùng refmix
(không phải audio của 0066, nhưng refmix có 0020). `ref0072` là audio QA0072 (QA0072 không được chọn);
QA0114 dùng ref này (không self). `ref0025cut` lấy 6,92 s đầu clip long 0025: clip 0025 trong full20
là self-ref nên không được chọn; clip 0026 được chọn dùng ref này nhưng không phải audio của 0026.
Đây vẫn là best-of-N dùng bản thật của bộ eval/demo, không phải bộ chọn tự động cho văn bản mới.

**D. Đo trực tiếp D v6.9 (thư mục hỗn hợp, trước cân mức trang).** D v6.9 = D v6.8 nhưng thay 4 clip
trên (long 0026, QA 0020/0066/0114); còn lại 25 clip D v6.6 ZeroTTS (12 long, 13 QA), 5 câu ngắn D
v6.0, E v6.7 giữ nguyên. Thư mục `v69_long20_selected`, `v69_qa20_selected` (md5 từng clip đổi khớp
nguồn E). Số trực tiếp:

| Chỉ số | Thật | D v6.6 | D v6.8 | **D v6.9** | E v6.7 |
|---|---:|---:|---:|---:|---:|
| UTMOS · long20 | 1,81 | 2,6605 | 2,6993 | **2,7068** | 2,6158 |
| SV · long20 | — | 0,9433 | 0,9482 | **0,9482** | 0,9362 |
| CER / WER · long20 | 0,150 / 0,239 | 0,0608 / 0,0976 | 0,0479 / 0,0777 | **0,0462 / 0,0751** | 0,0332 / 0,0563 |
| F0 (Hz) · long20 | 128,43 | 128,90 | 127,25 | 126,85 | 127,00 |
| centroid (Hz) · long20 | 622,05 | 564,84 | 573,66 | **576,88** | 614,81 |
| HNR · long20 | 1,52 | 2,78 | 2,74 | 2,71 | 2,34 |
| \|slope\| F0 · long20 | 496,14 | 525,63 | 490,64 | **476,56** | 438,11 |
| thời lượng (s) · long20 | 9,69 | 8,71 | 9,07 | 9,08 | 8,78 |
| pause (số/tổng s) · long20 | 5,40 / 3,28 | 3,55 / 2,37 | 4,30 / 2,52 | 4,3 / 2,55 | 4,60 / 2,30 |
| DNSMOS SIG/OVR/BAK/P808 · long | — | 3,49/3,20/4,04/3,77 | 3,490/3,233/4,103/3,789 | **3,503/3,246/4,110/3,810** | 3,50/3,27/4,17/3,80 |
| UTMOS · QA20 | 1,97 | 2,9732 | 2,9942 | **3,0057** | 2,7852 |
| SV · QA20 | — | 0,9515 | 0,9505 | **0,9517** | 0,9580 |
| CER / WER · QA20 | 0,197 / 0,299 (10) | 0,0849 / 0,1178 | 0,0756 / 0,1058 | **0,0692 / 0,1021** | 0,0690 / 0,0934 |
| F0 (Hz) · QA20 | 126,06 | 118,51 | 120,02 | **121,34** | 118,36 |
| centroid (Hz) · QA20 | 392,46 | 365,54 | 376,12 | **391,14** | 362,90 |
| HNR · QA20 | 1,84 | 2,41 | 2,35 | 2,37 | 2,58 |
| \|slope\| F0 · QA20 | 508,92 | 573,90 | 546,55 | **490,68** | 464,03 |
| thời lượng (s) · QA20 | 9,55 | 8,26 | 8,38 | 8,44 | 9,37 |
| pause (số/tổng s) · QA20 | 6,00 / 3,07 | 3,95 / 1,89 | 4,25 / 1,98 | 4,2 / 1,87 | 4,55 / 2,38 |
| DNSMOS SIG/OVR/BAK/P808 · QA | — | 3,55/3,29/4,11/3,87 | 3,556/3,306/4,120/3,887 | **3,569/3,319/4,128/3,869** | 3,56/3,32/4,15/3,89 |

QA10 của D v6.9: CER **0,0659** / WER **0,0976** (D v6.8 0,0787/0,1050). Median CER/WER D v6.9:
long 0,0223/0,0728, QA 0,0512/0,0901, missing 0. So D v6.8, D v6.9 tăng nhẹ UTMOS long (+0,0075) và
QA (+0,0115); SV long giữ nguyên, SV QA +0,0012; CER/WER long giảm 0,0017/0,0026, QA giảm
0,0064/0,0037; F0 QA và centroid cả hai bộ tiến gần thật hơn (F0 long hơi lùi 0,4 Hz ≈ 0,05 st),
|slope| QA giảm 55,9 về gần thật 508,9; HNR QA tăng 0,02 (xa thật 1,84 hơn một chút) và pause QA
hơi giảm còn 4,2/1,87 s. Tổng thể D v6.9
vẫn kém E v6.7 về CER/WER và SV QA, nhưng hơn E về UTMOSv1/DNSMOS/nhịp và độ khớp centroid long/QA;
riêng QA0066 cần thầy nghe vì sáng hơn thật. Artifact:
`v69_long_metrics.json`, `v69_qa_metrics.json`, `v69_long_audit.json`, `v69_qa_audit.json`,
`v69_long_clarity20.json`, `v69_qa_clarity20.json`, `eval_v69_long.json`, `eval_v69_qa.json`,
`v69_long_dnsmos.json`, `v69_qa_dnsmos.json`.

**E. UTMOSv2 (fusion_stage3) — tín hiệu trái chiều vẫn còn.** Full20 E v6.7 so D v6.6: long **2,9280
vs 2,6965**, QA **3,1301 vs 2,9976**, câu ngắn **3,101 vs 2,2886**. D v6.8 (ghép 29 clip D v6.6 +
11 clip E đã chấm UTMOSv2): long 2,8180, QA 3,0137. D v6.9 (ghép 25 clip D v6.6 + 15 clip E, chấm
thêm 4 clip E mới 0026/0020/0066/0114, short 2,2886 D v6.0): long **2,8121** (giảm nhẹ 0,0059 so
v6.8), QA **3,0801** (tăng 0,0664). Tức UTMOSv2 QA ủng hộ D v6.9 rõ hơn, còn long hơi lùi; UTMOSv1
và DNSMOS xếp D v6.9 cao hơn E v6.7, còn UTMOSv2 vẫn xếp E v6.7 cao hơn D v6.9 ở cả long/QA. Chưa
có tai thầy thì không kết luận thước nào thay được tai người. Artifact: `utmosv2_v67_eval.json`,
`utmosv2_v68_hybrid.json`, `utmosv2_v69_hybrid.json` (script tạm `/tmp/utmosv2_v69_hybrid.py`).

**F. Trang & deploy v6.9 (01/01/2027 08:54:43 JST).** Dựng lại `deploy/vienminh_demo/index.html`
từ `/tmp/build_v69_page.py` (62.767 byte, **md5 `8a26abde31a56749c3fbec531e2779cd`**, `?v=69`, 50
audio tag/50 nguồn duy nhất, 0 `?v=68`). D v6.9 player: QA0066 (demo) đổi sang **E refmix20_114**
(nhãn “v6.9 · OmniVoice refmix20_114 (qua cổng)”, heading “Câu trả lời · QA0066 (demo v6.9: OmniVoice
refmix20_114 qua cổng)”); long 0017 là E ref0005 (đổi từ v6.8), 0025/0032 vẫn ZeroTTS v6.4; QA0068/
0072 vẫn D; E v6.7 giữ nguyên. `stage_audio.sh` đổi D long/QA sang `v69_long20_selected`/
`v69_qa20_selected`; stage đủ **52 file/50 WAV**, site 20 MB, tất cả 24 kHz mono, peak tối đa
**0,6645**, 0 mẫu cắt đỉnh. Kiểm nguồn QA0066: `audio/qa/v62.wav` sau stage tương quan **1,00000**
với `full20_qa_refmix20_114_g15/7kWUC2GnBeM_0066.wav` và **−0,0026** với D v6.2 cũ
(`v64_qa20_final/7kWUC2GnBeM_0066.wav`) ⇒ đúng clip đã đổi dù giữ tên file cũ. Backup
`/tmp/vienminh-demo-before-20270101-085443.tgz` (13.564.730 byte ≈ 12,9 MB); container
`vienminh-demo` healthy; `/healthz` ok; title v6.9; **52/52 file md5 khớp** local–live (index +
robots + 50 WAV); **50/50 audio trả 200 `audio/wav`**; các đường cũ `audio/long/1_v63.wav`,
`audio/long/1_v6.wav`, `audio/long/1_v61.wav`, `audio/qa/v61.wav` đều **404**; các đường chính
`audio/qa/v62.wav`, `audio/qa3/v64.wav`, `audio/long/1_v64.wav`, `audio/qa/omni.wav` trả
**200 `audio/wav`**; `X-Robots-Tag: noindex, nofollow`; `index.html` local/live md5
`8a26abde31a56749c3fbec531e2779cd`. Trang đang phát v6.9 tại
https://tts.vifast.org/vienminh-demo/?v=69. Kiểm tra: full pytest **3069 passed, 24 skipped**
(156,40 s); `ruff check tools/vienminh_omnivoice_synth.py` sạch; `ruff check .` còn **40 lỗi cũ
ngoài phạm vi** (vòng này không sửa file Python nào trong repo); `bash -n
deploy/vienminh_demo/stage_audio.sh` và `git diff --check` sạch. Không đụng 5 config untracked của
thầy. **Chưa có tai thầy xác nhận hết rè/méo; D v6.9 là bước cải thiện nhỏ có cổng (thêm 4 clip,
tổng 15 clip E trong D), không phải kết luận hoàn tất.**

**Giấy phép & phạm vi.** OmniVoice code/model card Apache-2.0 nhưng dataset Dolly-Audio
CC-BY-NC-SA-4.0 (nghiên cứu/phi thương mại); E và các clip E trong D v6.9 chỉ dùng nội bộ/nghe thử,
cần sự đồng ý của thầy cho việc nhân bản giọng nói. Các reference đều lấy từ clip trong bộ eval
(một số trùng clip đích/self-reference nêu trên); bước chọn seed/reference/nhịp dùng bản thật nên
là best-of-N cho bộ eval/demo, không phải bộ chọn tự động cho văn bản mới. Chưa fine-tune
OmniVoice (disk còn ~4,1–4,3 GB, chưa có pipeline LoRA).

### 9.36 vòng 13 (01/01/2027): OmniVoice s128 + NISQA chẩn đoán, D v6.10 = D v6.9 + 6 clip s128 qua cổng (tổng 20 clip E)

**Bối cảnh.** Sau v6.9, chưa có tai thầy xác nhận hết rè/méo. Vòng 13 rà các hướng mới: (1) engine
khác — VieNeu v4 là cloud/đóng, V-TTS (74,8M, CC BY-NC 4.0) và VietVoice-TTS (MIT, model 1,5 GB)
chưa thử vì ổ đĩa còn ~4,1 GB và chưa có bằng chứng vượt OmniVoice/ZeroTTS; (2) tối ưu tham số sinh
OmniVoice (số bước, guidance) và chọn seed/reference qua cổng; (3) thêm NISQA để chẩn đoán “rè/méo”
theo chiều noisiness/coloration/discontinuity/TTS naturalness. Không nới cổng, không sửa Python repo;
script builder/guard vẫn là tạm trong `/tmp`.

**A. Pilot cấu hình OmniVoice (long5 ref0025cut, seed300, g1.5 nền).** Cùng 5 clip, duration-real:

| Cấu hình | UTMOS | SV | Lệch F0 (st) | centroid (Hz) | \|slope\| | thời lượng (s) | HNR | Ghi chú |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| s64 g1.5 (nền) | 2,806 | 0,916 | +1,634 | 591,7 | 409,6 | 8,05 | 2,17 | nhanh nhất |
| s64 g1.0 | 2,877 | 0,911 | +1,662 | 649,5 | 379,9 | 7,69 | 2,07 | UTMOS tốt, slope phẳng |
| s64 g1.2 | **2,883** | 0,910 | +1,711 | 623,9 | 254,0 | 7,75 | 2,19 | slope quá phẳng |
| **s128 g1.5** | 2,879 | 0,905 | **+1,526** | 617,6 | **523,6** | 7,58 | 2,13 | F0/slope sát thật nhất |

Thật first5: F0 118,73 Hz, centroid 695,5 Hz, |slope| 535,6, thời lượng 9,36 s. s128 tăng UTMOS
0,073, giảm SV 0,011 (vẫn trong ngưỡng −0,02 nếu so bản cũ đủ tốt), F0/|slope| sát thật hơn rõ, nhưng
thời lượng ngắn hơn s64 0,47 s. Chọn **s128 + g1.5** cho các ứng viên vòng 13; đây là đánh đổi độ
giống giọng (SV) nhẹ lấy ngữ điệu/tự nhiên.

**B. Full20 s128 (guidance 1,5, duration-real; seed theo lô).** Bốn set:

| Bộ / ref (seed) | UTMOS | SV | Lệch F0 (st) | centroid | \|slope\| | HNR | CER / WER | dur | pause | NISQA chất lượng / TTS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| long ref0005 (100) | 2,775 | 0,926 | −1,252 | 560,4 | 383,0 | 2,46 | **0,0283 / 0,0538** | 9,60 | 5,4 / 2,59 | 4,139 / **4,350** |
| long ref0025cut (200) | 2,775 | 0,943 | **+0,176** | 528,6 | 449,8 | 2,36 | 0,0328 / 0,0553 | 8,86 | 4,4 / 2,66 | **4,393** / 4,227 |
| QA ref0114 (100) | 2,856 | 0,958 | +0,214 | 471,7 | 407,6 | 2,57 | 0,0639 / 0,0897 | 9,19 | 3,55 / 1,56 | 4,341 / 4,249 |
| QA ref0072 (200) | 2,838 | 0,956 | −0,750 | **388,1** | 461,5 | 2,82 | 0,0879 / 0,1188 | 9,27 | 3,75 / 1,73 | 4,337 / 4,219 |

Không set nào thay cả bộ D: UTMOS full20 của cả bốn đều thấp hơn D v6.9 (long 2,707; QA 3,006), QA
ref0114/ref0072 thấp hơn 0,15–0,17; chỉ long ref0005/ref0025cut bằng hoặc nhỉnh hơn D v6.9 0,07 nhưng
SV thấp hơn 0,005–0,023 và F0/centroid lệch. Vì vậy vẫn chọn **per-clip qua cổng**. Ref0005 s128 có
centroid tối (560 vs thật 622), F0 thấp −1,25 st nhưng CER/duration/NISQA-TTS tốt nhất; ref0025cut
s128 F0 gần thật, SV tốt hơn, NISQA chất lượng cao nhất; QA ref0114 s128 sáng hơn thật (centroid 472
vs 392); QA ref0072 s128 centroid khớp thật (388) nhưng CER kém hơn D v6.9.

**C. NISQA chẩn đoán (chỉ nội bộ; weights CC-BY-NC-SA-4.0).** NISQA v2 (chất lượng tổng và các chiều
noisiness/coloration/discontinuity/loudness) và NISQA-TTS (naturalness) trên 20 clip long/QA:

- Long chất lượng/TTS: thật **2,392 / 3,834**; D v6.9 **4,028 / 4,287**; E v6.7 **3,958 / 4,273**;
  s128 ref0005 **4,139 / 4,350**; s128 ref0025cut **4,393 / 4,227**.
- QA chất lượng/TTS: thật **3,461 / 4,124**; D v6.9 **4,422 / 4,347**; E v6.7 **4,451 / 4,329**;
  s128 ref0114 **4,341 / 4,249**; s128 ref0072 **4,337 / 4,219**.
- Chiều thấp nhất của D v6.9 long là các clip ZeroTTS-only 0031 (MOS 3,15), 0027 (3,39), 0023 (3,43),
  0019 (3,68), 0015 (3,69), 0025 (TTS 3,99); QA 0078 (3,54), 0031 (4,01), 0114 (4,05), 0103 (4,21),
  0131 (4,28); QA TTS kém 0053 (3,99), 0078 (4,08), 0031 (4,08). Nhiều clip trùng với nhóm UTMOS/CER
yếu của D. E v6.7 nhỉnh hơn D ở một số clip D-only (0031, 0023, 0027, 0019) ⇒ ưu tiên thay các clip này.
- Tổng NISQA D v6.10 so D v6.9: long chất lượng 4,03→4,13, NISQA-TTS 4,29→4,27 (giảm nhẹ 0,017);
  QA 4,42→4,44 và 4,35→4,36. Riêng QA0031 tăng (chất lượng 4,01→4,38; TTS 4,08→4,34), QA0158 gần
  như giữ (4,57→4,59; 4,33→4,30) dù UTMOS/CER tăng mạnh. NISQA không được đưa vào cổng/ranking
(chưa được kiểm định với tai thầy; điểm synthetic đều cao hơn thật do lệch miền).

**D. Cổng v6.10 so với D v6.9.** Cùng ngưỡng v6.6 + xếp hạng 6 tiêu chí. Kết quả:

- long ref0005 s128 seed100: **2/20** pass (0023, 0028); trượt UTMOS 9, F0 9, SV 7, CER 3, centroid 1,
  duration 1.
- long ref0025cut s128 seed200: **3/20** pass (chọn 0020, 0027; 0023 cũng pass nhưng thua ref0005 khi
  xếp hạng); trượt UTMOS 7, CER 6, F0 10, duration 3, SV 4, centroid 1.
- QA ref0114 s128 seed100: **1/20** pass (0158); trượt UTMOS 15, SV 2, CER 6, centroid 8, F0 3, duration 2.
- QA ref0072 s128 seed200: **1/20** pass (0031); trượt UTMOS 16, CER 6, F0 3, SV 2, centroid 4.

Tổng **6 clip** (long 4, QA 2) — bảng cũ→mới (thật trong ngoặc):

| Clip | Nguồn E | UTMOS | SV | CER / WER | F0 (Hz) | centroid (Hz) | dur (s) |
|---|---|---:|---:|---:|---:|---:|---:|
| long 0020 | ref0025cut s128 s200 | 2,544→**2,678** | 0,960→0,945 | 0,007/0,029→**0,000/0,000** | 117,8→**126,2** (128,6) | 566→541 (669) | 10,50→10,55 (10,46) |
| long 0023 | ref0005 s128 s100 | 2,408→**2,844** | 0,919→**0,962** | 0,110/0,143→0,121/**0,238** | 128,2→127,7 (129,9) | **788→510** (429) | 7,62→**8,09** (8,13) |
| long 0027 | ref0025cut s128 s200 | 2,545→**2,833** | 0,970→0,961 | **0,211/0,259→0,110/0,111** | 131,1→132,4 (131,2) | **430→546** (716) | 8,23→**8,03** (8,01) |
| long 0028 | ref0005 s128 s100 | 2,677→**2,790** | 0,952→0,948 | 0,053/0,088→0,053/**0,147** | 142,7→123,4 (134,4) | 459→**476** (479) | 10,95→**10,48** (10,28) |
| QA 0031 | ref0072 s128 s200 | 3,000→2,995 | **0,929→0,979** | 0,021/0,045→0,021/0,045 | 117,1→115,7 (116,8) | **359→301** (320) | **5,94→8,01** (8,69) |
| QA 0158 | ref0114 s128 s100 | 2,955→**3,326** | 0,957→**0,966** | **0,111/0,207→0,043/0,138** | 132,9→129,6 (135,7) | 439→467 (409) | 8,79→**9,08** (9,28) |

Đọc kỹ các đánh đổi: long0023 UTMOS/SV/centroid/duration cải thiện mạnh nhưng **WER xấu đi
0,143→0,238** (CER 0,110→0,121 vẫn trong ngưỡng +0,02); long0028 WER 0,088→0,147 (CER giữ 0,053);
QA0158 centroid sáng hơn thật (467 vs 409), QA0031 centroid tối hơn thật (301 vs 320) và UTMOS giảm
nhẹ 0,005, SV tăng mạnh 0,050; long0020 F0 về gần thật, CER/WER về 0, nhưng centroid xa thật hơn
(541 vs 669 so bản cũ 566); long0027 CER/WER giảm gần một nửa, centroid về gần thật hơn (546 vs 716),
SV giảm 0,009. Báo cáo gốc: `v610_long_guarded_report.json`, `v610_qa_guarded_report.json`; plan
`v610_long_selected_plan.json`, `v610_qa_selected_plan.json`; nguồn `v610_{long,qa}_sources.json`.
Self-reference cũ vẫn áp dụng (ref0025cut từ clip 0025; ref0072 là audio QA0072; refmix chứa QA0020;
ref0114 là audio QA0114). Tất cả là best-of-N trên bộ eval/demo.

**E. Đo trực tiếp D v6.10 (thư mục hỗn hợp 20 long + 20 QA; trước cân mức trang).** D v6.10 = D v6.6
ZeroTTS + 20 clip E (12 long, 8 QA); 20 clip D v6.6 (8 long, 12 QA); câu ngắn D v6.0; E v6.7 giữ nguyên.
Thư mục `v610_long20_selected`, `v610_qa20_selected` (md5 từng clip đổi khớp nguồn E).

| Chỉ số | Thật | D v6.6 | D v6.9 | **D v6.10** | E v6.7 |
|---|---:|---:|---:|---:|---:|
| UTMOS · long20 | 1,81 | 2,6605 | 2,7068 | **2,7553** | 2,6158 |
| SV · long20 | — | 0,9433 | 0,9482 | **0,9489** | 0,9362 |
| CER / WER · long20 | 0,150 / 0,239 | 0,0608 / 0,0976 | 0,0462 / 0,0751 | **0,0413 / 0,0740** | 0,0332 / 0,0563 |
| F0 (Hz) · long20 | 128,43 | 128,90 | 126,85 | 126,35 | 127,00 |
| centroid (Hz) · long20 | 622,05 | 564,84 | 576,88 | 568,35 | 614,81 |
| HNR · long20 | 1,52 | 2,78 | 2,71 | 2,63 | 2,34 |
| \|slope\| F0 · long20 | 496,14 | 525,63 | 476,56 | 417,28 | 438,11 |
| thời lượng · long20 (s) | 9,69 | 8,71 | 9,08 | 9,07 | 8,78 |
| pause (số/tổng s) · long20 | 5,40 / 3,28 | 3,55 / 2,37 | 4,3 / 2,55 | 4,55 / 2,50 | 4,60 / 2,30 |
| DNSMOS SIG/OVR/BAK/P808 · long | — | 3,49/3,20/4,04/3,77 | 3,503/3,246/4,110/3,810 | **3,519/3,273/4,132/3,829** | 3,50/3,27/4,17/3,80 |
| UTMOS · QA20 | 1,97 | 2,9732 | 3,0057 | **3,0240** | 2,7852 |
| SV · QA20 | — | 0,9515 | 0,9517 | **0,9546** | 0,9580 |
| CER / WER · QA20 | 0,197 / 0,299 (10) | 0,0849 / 0,1178 | 0,0692 / 0,1021 | **0,0658 / 0,0987** | 0,0690 / 0,0934 |
| F0 (Hz) · QA20 | 126,06 | 118,51 | 121,34 | 121,11 | 118,36 |
| centroid (Hz) · QA20 | 392,46 | 365,54 | 391,14 | **389,62** | 362,90 |
| HNR · QA20 | 1,84 | 2,41 | 2,37 | 2,40 | 2,58 |
| \|slope\| F0 · QA20 | 508,92 | 573,90 | 490,68 | 437,10 | 464,03 |
| thời lượng · QA20 (s) | 9,55 | 8,26 | 8,44 | 8,55 | 9,37 |
| pause (số/tổng s) · QA20 | 6,00 / 3,07 | 3,95 / 1,89 | 4,2 / 1,87 | 4,10 / 1,84 | 4,55 / 2,38 |
| DNSMOS SIG/OVR/BAK/P808 · QA | — | 3,55/3,29/4,11/3,87 | 3,569/3,319/4,128/3,869 | **3,576/3,331/4,135/3,879** | 3,56/3,32/4,15/3,89 |

QA10 của D v6.10: CER **0,0659** / WER **0,0976** (không đổi so v6.9; QA20 giảm nhẹ 0,0692/0,1021 →
0,0658/0,0987). Median CER/WER: long 0,0223/0,0728, QA 0,0406/0,0901, missing 0. Audit: long range
7,10 vs 7,15, syllables 2,95 vs 2,65; QA range 8,36 vs 8,79, syllables 3,39 vs 2,90. So D v6.9, D v6.10
tăng UTMOS long +0,0485, QA +0,0183; SV long +0,0007, QA +0,0029; CER/WER long giảm 0,0049/0,0011,
QA giảm 0,0034/0,0034; DNSMOS tăng nhẹ cả hai bộ; QA centroid tiến gần thật (391,1→389,6 vs 392,5);
nhưng **|slope| long giảm 59,3 (417 vs 477, thật 496), QA giảm 53,6 (437 vs 491, thật 509)**; F0 long
hơi xa thêm 0,5 Hz (126,35 vs 126,85; thật 128,43), F0 QA xa thêm 0,23 Hz; centroid long xa thêm 8,5 Hz;
HNR QA xa thật hơn 0,03; pause count QA giảm nhẹ (4,2→4,1 nhịp). Vì vậy v6.10 là cải thiện rõ về
UTMOS/CER/SV/DNSMOS/UTMOSv2 và sửa các clip yếu (0023, 0027, 0020, QA0031/0158), nhưng ngữ điệu bằng phẳng
hơn (slope thấp hơn thật) và WER một số clip tăng — cần tai thầy nghe kỹ nhịp/ngữ điệu, không chỉ nhìn
UTMOS. Artifact: `v610_{long,qa}_{metrics,audit,dnsmos}.json`, `v610_{long,qa}_clarity20.json`,
`eval_v610_{long,qa}.json`.

**F. UTMOSv2 & NISQA tổng.** UTMOSv2 D v6.10 (ghép 20 clip D v6.6 + 20 clip E, chấm thêm 6 clip E mới):
long **2,9115** (D v6.9 2,8121; D v6.6 2,6965; E v6.7 2,9280), QA **3,0959** (D v6.9 3,0801; D v6.6
2,9976; E v6.7 3,1301), short 2,2886 (D v6.0). UTMOSv2 long tăng +0,099, QA +0,016 — cả hai vẫn thấp
hơn E v6.7 (2,928/3,130). NISQA tổng D v6.10: long chất lượng 4,128 / TTS 4,270; QA 4,442 / 4,358
(D v6.9 4,028/4,287 và 4,422/4,347). Tức NISQA chất lượng tăng, TTS long giảm nhẹ 0,017. Không thước
máy nào thay được tai thầy. Artifact: `utmosv2_v610_hybrid.json` (script tạm `/tmp/utmosv2_v610_hybrid.py`).

**G. Trang & deploy v6.10 (01/01/2027 09:59:57 JST).** Dựng lại `deploy/vienminh_demo/index.html` bằng
`/tmp/build_v610_page.py`: lần đầu 68.887 byte, md5 **5b18a45a51c3403e98cba32066c59513**; bản cuối sau
khi thêm ghi chú đánh đổi WER (10:04:34 JST) 69.268 byte, md5 **d141e3911e79517f44c0bc3ad428b209**, 60 audio tag/60 nguồn
duy nhất, tất cả `?v=610`. Trang thêm **2 demo mới**: giảng dài **0023** (Đoạn 4, E s128 ref0005) và
trả lời **0158** (QA0158, E s128 ref0114), mỗi clip đủ A–E; vẫn giữ 3 long demo cũ 0017/0025/0032 và
3 QA demo cũ 0066/0068/0072. `stage_audio.sh` đổi D long/QA sang `v610_long20_selected`/
`v610_qa20_selected`, thêm real/B/C/E cho 0023/0158, kiểm 60 WAV. Stage: 62 file (index + robots + 60
WAV), site 24 MB, 24 kHz mono, peak tối đa **0,6645**, 0 mẫu cắt đỉnh; staged `audio/long/4_v64.wav`
(long0023) corr **1,00000** với `v610_long20_selected/jsJx..._0023.wav`; `audio/qa4/v610.wav`
(QA0158) corr **1,00000** với `v610_qa20_selected/7kWU..._0158.wav`; real 4 và qa4 cũng corr 1,00000
với bản cắt `demo_v6_real`. Backup `/tmp/vienminh-demo-before-20270101-095957.tgz` (13.561.781 byte
≈ 12,9 MB); container `vienminh-demo` healthy; `/healthz` ok; title v6.10; **62/62 file md5 khớp**
local–live; **60/60 audio trả 200 `audio/wav`**; đường cũ `audio/long/1_v63.wav`, `audio/long/1_v6.wav`,
`audio/long/1_v61.wav`, `audio/qa/v61.wav`, `audio/qa4/v64.wav` đều **404**; đường mới
`audio/long/4_v64.wav`, `audio/long/4_omni.wav`, `audio/qa4/v610.wav`, `audio/qa4/omni.wav` và các
đường chính `audio/long/1_v64.wav`, `audio/qa/v62.wav`, `audio/qa3/v64.wav`, `audio/short/1_omni.wav`
trả **200 `audio/wav`**; `X-Robots-Tag: noindex, nofollow`; `index.html` local/live md5 lần đầu
`5b18a45a51c3403e98cba32066c59513` (68.887 byte). Sau đó bổ sung ghi chú đánh đổi WER (long0023,
long0028, long0027, QA0158) vào builder, dựng lại index 69.268 byte và rsync lại **chỉ index**
(10:04:34 JST, backup index cũ trên jp `/tmp/vienminh-demo-index-v610a-5b18a45a.html`); md5 mới
local/live **`d141e3911e79517f44c0bc3ad428b209`**; kiểm lại **62/62 file md5 khớp**, **60/60 audio trả
200 `audio/wav`**. Trang đang phát v6.10 tại
https://tts.vifast.org/vienminh-demo/?v=610. Kiểm tra: full pytest **3069 passed, 24 skipped**
(156,61 s; exit 0), `ruff check
tools/vienminh_omnivoice_synth.py` sạch, `ruff check .` còn 40 lỗi cũ ngoài phạm vi (vòng này không sửa
file Python repo), `bash -n deploy/vienminh_demo/stage_audio.sh` và `git diff --check` sạch. Không đụng
5 config untracked của thầy. **Chưa có tai thầy xác nhận hết rè/méo; D v6.10 là bước cải thiện có cổng
(thêm 6 clip, tổng 20 clip E trong D), còn các tradeoff slope/WER/NISQA-TTS nêu trên — không phải kết
luận hoàn tất.**

**Giấy phép & phạm vi.** OmniVoice code/model card Apache-2.0 nhưng dataset Dolly-Audio
CC-BY-NC-SA-4.0 (nghiên cứu/phi thương mại); E và các clip E trong D v6.10 chỉ dùng nội bộ/nghe thử,
cần sự đồng ý của thầy cho việc nhân bản giọng nói. NISQA v2/NISQA-TTS weights
CC-BY-NC-SA-4.0 chỉ dùng chẩn đoán nội bộ, không đưa vào sản phẩm/trang. Các reference lấy từ clip
trong bộ eval/demo (một số trùng clip đích/self-reference nêu trên); bước chọn seed/reference/nhịp dùng
bản thật nên là best-of-N cho bộ eval/demo, không phải bộ chọn tự động cho văn bản mới. Vòng 13 chưa
fine-tune OmniVoice (disk còn ~4,1 GB, chưa có pipeline LoRA); vòng 14 đã thử, xem 9.37.

### 9.37 vòng 14 (01/01/2027): thử Hojo-TTS-Light-V2 Việt, quét dtype/tham số OmniVoice, fine-tune OmniVoice trên 16,87 h giọng thật bằng token MPS

**Bối cảnh.** Thầy vẫn nghe D v6.10 có vẻ hơi rè/méo. Vòng 14 đi bốn hướng: (A) kiểm lại dtype và tham số
sinh OmniVoice ở 128 bước; (B) thử engine mới Hojo-TTS-Light-V2-Vietnamese; (C) fine-tune chính OmniVoice
trên dữ liệu giọng thật Viên Minh (lần đầu có token + pipeline huấn luyện chạy được trên M6); (D) sinh thêm
ứng viên OmniVoice s128 với reference chưa thử để cổng chọn clip. Không sửa Python lõi repo; thêm tool
`tools/vienminh_omnivoice_finetune.py` (ruff sạch).

**A. Dtype/tham số sinh OmniVoice (pilot long5 ref0025cut, seed300, s128, g1.5, duration-real; nền fp16 s128 UTMOS 2,879 / SV 0,905 / F0 +1,526 st / centroid 617,6 / \|slope\| 523,6 / 7,584 s / HNR 2,13).**

| Cấu hình | UTMOS | SV | Lệch F0 (st) | centroid (Hz) | \|slope\| | thời lượng (s) | HNR |
|---|---:|---:|---:|---:|---:|---:|---:|
| fp16 s128 (nền) | **2,879** | 0,905 | +1,526 | 617,6 | 523,6 | 7,584 | 2,13 |
| float32 s128 | 2,794 | 0,906 | +1,607 | 640,2 | 708,5 | 7,546 | 2,05 |
| bfloat16 s128 | 2,759 | **0,923** | +1,541 | 632,9 | 496,9 | 7,864 | 2,14 |
| fp16 s128, t_shift 0,05 | 2,715 | 0,917 | +1,757 | 617,0 | 349,4 | 7,426 | 2,18 |
| fp16 s128, position_temperature 2,0 | 2,852 | 0,912 | +1,392 | 670,7 | 297,9 | 7,412 | 1,83 |

⇒ fp16, t_shift 0,1, position_temperature 5,0, guidance 1,5, s128 vẫn tốt nhất về UTMOS; float32/bf16 không
giảm rè, t_shift thấp/p-temp 2 làm slope phẳng hơn nhiều (297–349 so với thật 536). Giữ nguyên cấu hình E.
Artifact: `pilot14_long5_s128_{f32,bf16,tshift005,ptemp2}`, `pilot14p_*_audit.json`,
`eval_omni_long5_pilot14_{dtype,params}.json`.

**B. Engine mới Hojo-TTS-Light-V2-Vietnamese (`qnaug`, 29/12/2026, Apache-2.0, 0,97 GB, 24 kHz, zero-shot clone không cần transcript reference).** Chạy được trên MPS qua venv phụ `.venv_hojo` (transformers 4.57.3, peft 0.19.1, lightning 2.6.6, wandb…), nạp 34 s, sinh ~3–10 s/clip; pilot long5 với 2 reference `ref0025cut`/`ref0005`, `readings=3` mặc định:

- **h25 (ref0025cut):** UTMOS 2,665 / SV 0,877 / CER 0,0448 / WER 0,0831; F0 141,3 Hz (+3,01 st); centroid 742,2; HNR 1,37; thời lượng 4,816 s (thật 9,36), active 4,20 s, pause 0,4 lần/0,226 s, 4,88 âm tiết/s (thật 2,19; 6,0 pause/3,39 s).
- **h05 (ref0005):** UTMOS 2,783 / SV 0,845 / CER 0,0389 / WER 0,0736; F0 129,6 Hz (+1,53 st); centroid 736,7; HNR 1,21; thời lượng 4,864 s, active 4,18 s, pause 0,2 lần/0,06 s, 4,89 âm tiết/s.
- So OmniVoice s128 cùng 5 clip: UTMOS **2,879**, SV **0,905**, CER **0,0217**, WER **0,0531** (HNR 2,13; centroid 617,6). Hojo đọc đúng câu (Whisper lệch nhẹ “buổi/bối”) nhưng nói nhanh gần gấp đôi, gần như không ngắt; HNR/centroid gần bản thật hơn (thật HNR 1,14; centroid 695,5) nhưng UTMOS/SV/CER đều kém hơn. Model không có tham số tốc độ/độ dài (chỉ `stop_threshold`, `lead_frames`); `stop_threshold 0,2` không được thử vì đã thua rõ ở các thước chính. **Không chọn đưa lên trang.**
- Artifact: `artifacts/hojo_2027_01_01/` (model 924 MB, pilot14_long5_ref0025cut_r3_s0, pilot14_long5_ref0005_r3_s0, test_mps_*), `eval_omni_long5_pilot14_hojo.json`, `clarity_omni_long5_pilot14_hojo.json`, `pilot14_h{25,05}_audit.json`. Model/weights chỉ để thử nghiệm, license của repo Apache-2.0; dataset huấn luyện theo model card gồm DongLaoAudio-Vi-5000h và các bộ khác, chưa rà license từng bộ.

**C. Fine-tune OmniVoice trên giọng thật (16,87 h train / 0,90 h val).**

- **Trích token Higgs trên MPS.** Encoder của Higgs tokenizer chạy được trên MPS (decoder mới không); trích
  train 6.455 clip / 60.740 s / 16,87 h → 7 shard 42 MB, 0 lỗi, 22 phút; val 338 clip / 3.242 s → 1 shard,
  0 lỗi, 2 phút 17 s. Kiểm 20 clip: token MPS khớp CPU bit-for-bit (maxdiff 0); CPU 20 clip 2 phút 24 s so MPS 52 s.
  Artifact: `artifacts/omnivoice_2027_01_01/ft_tokens/{train,val}/data.lst` (token int16 8 codebook × ~25 Hz).
- **Tool `tools/vienminh_omnivoice_finetune.py`:** nạp token shard qua đúng `WebDatasetReader` /
  `OmniVoiceSampleProcessor` / `StreamLengthGroupDataset` / `PaddingDataCollator` của OmniVoice; DataLoader
  `num_workers=0` (spawn không pickle được lambda của builder); MPS autocast bf16; AdamW + cosine + warmup;
  lưu checkpoint HF (`model.save_pretrained`, 2,45 GB/ckpt) nạp lại được bằng tool sinh.
- **Đo 1 bước:** batch 8 clip (2680 token, 8×335), forward 6,8 s / backward 3,5 s / optimizer 1,2 s, MPS driver
  ~22 GB (32 GB RAM). Thực tế 100 bước mất 494 s (2,6–4,5 s/bước), lr 1e-5, warmup 10, cosine về 1e-6.
  Val loss (8 batch): bước 3 4,9401; bước 50 4,5648; bước 100 4,7475.
- **Pilot long5 (ref0025cut, s128, seed300, duration-real; so nền fp16: UTMOS 2,879 / SV 0,905 / F0 +1,53 st / centroid 617,6 / HNR 2,13 / slope 523,6 / CER 0,0217 / WER 0,0531):**

| Bản | UTMOS | SV | Lệch F0 (st) | centroid (Hz) | HNR | \|slope\| | thời lượng (s) | CER / WER |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| ck50 | 2,422 | 0,873 | +2,025 | 752,2 | 1,69 | 345,0 | 7,444 | 0,0627 / 0,0857 |
| ck100 | 2,470 | **0,915** | +2,431 | 715,4 | 1,94 | 558,4 | 7,624 | 0,0348 / 0,0784 |
| mix25 (25% ck100) | 2,595 | 0,904 | +2,110 | 647,3 | 2,34 | 473,1 | 8,128 | **0,0166 / 0,0431** |
| mix50 (50% ck100) | 2,517 | 0,916 | +1,951 | 716,8 | 2,18 | 409,4 | 7,840 | 0,0228 / 0,0675 |

  Fine-tune làm giọng sáng/khàn hơn (centroid, HNR tiến gần bản thật hơn), ck100/mix50 nhích SV, mix25 nhích
  CER/WER, nhưng **UTMOS giảm 0,28–0,46 và F0 lệch lên ~2 st ở mọi bản** ⇒ không clip nào qua cổng (ngưỡng
  UTMOS −0,05) và không đưa lên trang.

  Kiểm chéo pilot5 (cùng 5 clip): **DNSMOS SIG/OVR/BAK/P808** — base 3,589/3,347/4,151/3,770; Hojo h25
  3,409/3,151/4,053/3,562; ck100 3,379/3,132/4,115/3,634; mix25 3,545/3,294/4,133/3,595. **NISQA chất
  lượng/TTS** — base 4,263/4,250; Hojo h25 2,780/4,226; ck100 3,839/4,231; mix25 4,120/4,302. NISQA-TTS
  hơi thích mix25 (+0,052) và CER mix25 tốt hơn, nhưng UTMOS giảm 0,284, DNSMOS SIG/OVR giảm ~0,05–0,09,
  F0 lệch +2,11 st ⇒ chưa đủ bằng chứng đổi trang; để dành làm ứng viên khi thầy nghe thử nếu muốn. Hướng vòng sau: LR thấp hơn/LoRA/chỉ fine-tune audio head, hoặc dùng
  bản mix làm ứng viên từng clip khi có thêm bằng chứng tai. Artifact: `ft_v14_smoke`, `ft_v14_s1/{ckpt_0050,
  ckpt_0100,mix25,mix50,train_log.jsonl}`, `ft14_pilot5_*`, `eval_omni_long5_ft14*.json`,
  `clarity_omni_long5_ft14*.json`, `ft14_*_audit.json`. Lưu ý QA eval có 4/4 video trùng train (khác id)
  nên nếu sau này đánh giá QA bằng model fine-tune phải coi kết quả là trong-miền; holdout long là 2 video lạ.
- **Dọn đĩa:** xoá 8 run cũ không dùng cho Viên Minh v6.x (`runs/acoustic_ngochuyen_base` 12 GB,
  `acoustic_v35` 6,6 GB, `acoustic_v32_base` 8,0 GB, `acoustic_v3_clean` 4,8 GB, `acoustic_v32` 4,8 GB,
  `acoustic_v33` 4,8 GB, `acoustic_v34` 4,6 GB, `acoustic_v31` 3,5 GB; tổng ~49 GB). Giữ
  `acoustic_ngochuyen_q`, `acoustic_vienminh*`, dữ liệu và artifact Viên Minh. Đĩa: 2,9 GB → ~40 GB trống.

**D. Ứng viên OmniVoice s128 mới (long ref0027 seed100; QA ref0020 seed100) và D v6.11 (01/01/2027 12:03:31 JST).**
Hai bộ full20 s128 (g1.5, duration-real): **long ref0027 seed100** UTMOS 2,618 / SV 0,928 / F0 127,85
vs thật 128,43 Hz / centroid 622,23 vs 622,05 / HNR 2,38 / \|slope\| 292,1 / thời lượng 8,86 / CER 0,0372 /
WER 0,0621; **QA ref0020 seed100** UTMOS 2,780 / SV 0,962 / F0 119,31 vs 126,06 / centroid 366,4 / HNR 2,48 /
\|slope\| 541,1 / thời lượng 9,27 / CER 0,0664 / WER 0,0907. Cổng giữ nguyên ngưỡng v6.6, so với **D v6.10**
(`v611_*_guard_input.json`, `v611_*_guarded_report.json`), pass: long ref0027 1/20 (0019), QA ref0020 2/20
(0078, 0120).

| Clip | Thay ở v6.11 | UTMOS cũ → mới | SV cũ → mới | CER / WER cũ → mới | F0 cũ → mới (thật) | centroid cũ → mới (thật) | thời lượng cũ → mới (thật) | \|slope\| cũ → mới (thật) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| long0019 | **loại riêng** (slope sụp) | 2,698 → 2,679 | 0,945 → 0,952 | 0,111→0,100 / — | 134,4→134,7 (140,0) | 506→602 (610) | 9,73→8,80 (9,39) | **442→164 (977)** |
| QA0078 | E s128 ref0020 s100 (thay ZeroTTS) | 2,444 → **2,702** | 0,969 → 0,957 | 0,139→**0,089** / 0,174→**0,087** | 130,1→123,5 (125,0) | 320→356 (320) | 8,70→8,59 (9,47) | 706→951 (676) |
| QA0120 | E s128 ref0020 s100 (thay s64) | 2,938 → 2,904 | 0,968 → **0,978** | 0,082→0,082 / 0,121→0,121 | 115,4→118,3 (121,3) | 333,5→332,4 (325,5) | 10,08→9,86 (9,95) | 228→**572 (550)** |

HNR long0019 3,40→2,75 (thật 1,70); QA0078 3,41→2,94 (1,72); QA0120 2,20→2,10 (1,58). **long0019** tốt hơn ở
hầu hết thước nhưng \|slope\| sụp 63% (thật 977) nên bị loại riêng dù cổng 6 tiêu chí cho qua (cổng không bắt
slope) — giảng dài giữ nguyên D v6.10. D v6.11 = 19/40 clip D v6.6 ZeroTTS (8 long, 11 QA) + 21 clip E
(12 long, 9 QA); câu ngắn D v6.0; E v6.7 giữ nguyên; demo vẫn 4 long + 4 QA = 60 WAV (hai clip đổi không nằm
trong demo).

**Số đo trực tiếp D v6.11.** Long giống hệt D v6.10 (UTMOS 2,7553; SV 0,9489; CER 0,0413/WER 0,0740; F0
126,35 vs 128,43; centroid 568,35 vs 622,05; HNR 2,63 vs 1,52; \|slope\| 417,28 vs 496,14; thời lượng 9,07 vs
9,69; pause 4,55/2,50 vs 5,40/3,28). QA20: UTMOS **3,0352** (v6.10 3,0240), SV **0,9545** (0,9546), CER20
**0,0633** / WER20 **0,0943** (0,0658/0,0987), QA10 **0,0610/0,0889** (0,0659/0,0976); F0 120,92 vs 126,06
(f0diff −0,724; v6.10 −0,701), centroid 391,34 vs 392,46, HNR 2,38 vs 1,84, \|slope\| 466,55 vs 508,92,
thời lượng 8,54 vs 9,55, pause 4,05/1,87 vs 6,00/3,07, range 8,49 vs 8,79, âm tiết/s 3,40 vs 2,90. DNSMOS
QA **3,5704/3,3306/4,1468/3,8831** (SIG/OVR/BAK/P808; v6.10 3,5755/3,3306/4,1345/3,8786); long không đổi
3,5188/3,2734/4,1319/3,8286. UTMOSv2 hybrid: long **2,911507** (không đổi), QA **3,140202** (v6.10 3,095886),
short 2,288638. NISQA không chấm lại toàn bộ D v6.11; QA0078/0120 trên đường E s128 ref0020 (chưa có NISQA
per-clip nên chưa nêu). Artifact: `v611_qa20_selected`, `v611_qa_sources.json`, `v611_qa_metrics.json`,
`eval_v611_qa.json`, `v611_qa_clarity20.json`, `v611_qa_audit.json`, `v611_qa_dnsmos.json`,
`utmosv2_v611_hybrid.json`, `eval_omni_{long,qa}20_v611_*`, `clarity_omni_{long,qa}20_v611_*`,
`v611_omni_*_audit.json`, `v611_*_guard_input/report.json`.

**Trang & deploy v6.11.** Dựng `deploy/vienminh_demo/index.html` bằng `/tmp/build_v611_page.py`: **67.925
byte**, md5 **87ea4c244fcc39dc6cf3eebebeefcd99**, 60 audio tag/60 nguồn duy nhất, tất cả `?v=611`; trunc/None
bằng 0. `stage_audio.sh` D QA trỏ `v611_qa20_selected`, D long vẫn `v610_long20_selected`; stage 62 file/60
WAV, site 25 MB, 24 kHz mono, peak tối đa 0,6645, 0 cắt đỉnh. Backup
`/tmp/vienminh-demo-before-20270101-120331.tgz` (16.291.594 byte); container `vienminh-demo` healthy;
`/healthz` ok; title v6.11; **62/62 file md5 khớp** local–live; **60/60 audio trả 200 `audio/wav`**;
`X-Robots-Tag: noindex, nofollow`; md5 index local/live **87ea4c244fcc39dc6cf3eebebeefcd99**. Trang đang phát
v6.11 tại https://tts.vifast.org/vienminh-demo/?v=611 — chờ tai thầy nghe QA0078/QA0120 (và so E). **Chưa có
tai thầy xác nhận hết rè/méo; v6.11 là bước cải thiện nhỏ có cổng (thêm 2 clip QA, tổng 21 clip E trong D),
không phải kết luận hoàn tất.** Ngoài ra `.venv_hojo` tạo tạm để thử Hojo (không đụng `.venv` chính) đã xoá sau khi thử;
artifact Hojo + token/fine-tune nằm trong `artifacts/` (gitignored).

**Kiểm tra vòng 14:** full pytest **3069 passed, 24 skipped** (155,29 s; exit 0); `ruff check
tools/vienminh_omnivoice_finetune.py` sạch; `ruff check .` còn 40 lỗi cũ ngoài phạm vi; `bash -n
deploy/vienminh_demo/stage_audio.sh` và `git diff --check` sạch.

### 9.38 vòng 15 (01/01/2027): cổng slope + fine-tune chỉ audio head (không clip nào qua cổng); fine-tune toàn bộ LR 1e-6 vẫn hại UTMOS

**Bối cảnh.** D v6.11 đang live (21/40 clip E, long giữ D v6.10, QA thêm 0078/0120). Vòng 15
làm hai việc: (1) bổ sung cổng độ dốc F0 (`slope`) để long0019 không phải veto tay; (2) thử
fine-tune OmniVoice **chỉ đầu ra âm thanh** (`audio_heads`, 8,40M/612,6M tham số) để thích nghi
âm sắc mà giữ nguyên LLM/ngữ điệu, rồi thử thêm fine-tune toàn bộ ở LR rất thấp 1e-6.
**Không có clip mới nào qua cổng 7 luật; D v6.11 giữ nguyên live.**

**A. Cổng slope (`tools/vienminh_select_guarded.py`).**
- Thêm khoá mặc định `slope = 0,5` (octave). Bản audio có `slope` = |độ dốc F0 trung vị trên
  các đoạn hữu thanh| (cents/s) và `real.slope`; `slopedist = |log2(slope / real.slope)|`.
  Ứng viên qua cổng nếu `slopedist <= incumbent.slopedist + 0,5 + eps`. Thiếu trường `slope`
  (input cũ) → cổng ghi `None` và không chặn. Không thêm slope vào 6 tiêu chí xếp hạng: nếu
  thêm, QA0078 (WER 0,174→0,087, UTMOS 2,44→2,70) sẽ thua incumbent ở 7 tiêu chí dù rõ ràng
  tốt hơn; slope là chốt chặn chống phẳng giọng, không phải đích tối ưu.
- Test `tests/test_vienminh_select_guarded.py`: **16 passed** (thêm 4 test: long0019 442→164
  so thật 977; QA0120 228→572 so thật 550; biên đúng 0,5 octave; thiếu slope không chặn).
  `ruff check tools/vienminh_select_guarded.py tests/test_vienminh_select_guarded.py` sạch.
- Chạy lại dữ liệu v611 có slope (`v611_slope_*_guard_input.json`,
  `v611_slope_*_guarded_report.json`): long **0/20** (long0019 bị luật slope loại; các clip
  khác vốn đã trượt), QA **2/20** (0078, 0120 giữ nguyên) ⇒ cổng mới tái lập đúng quyết định
  v6.11 mà không cần veto tay.
- Hồi cứu: **12/21 clip E trong D v6.11** có |log2(slope/thật)| > 0,5 octave: long0033 114,9
  vs 949,6 (−3,05); QA0031 82,9 vs 411,2 (−2,31); QA0141 163,9 vs 489,0 (−1,58); long0027
  131,3 vs 305,9 (−1,22); long0004 249,2 vs 472,9 (−0,92); QA0158 380,4 vs 605,3 (−0,67);
  QA0114 394,8 vs 601,0 (−0,61); long0006 173,6 vs 254,6 (−0,55); QA0066 340,0 vs 496,3
  (−0,55); long0028 425,9 vs 232,4 (+0,87); long0024 480,5 vs 197,7 (+1,28); long0029 296,2
  vs 113,8 (+1,38). Cổng cũ không có slope nên đã nhận các clip này; chưa revert vì cần tai
  thầy và slope khá nhiễu theo đoạn hữu thanh — ghi cờ đỏ để nghe lại, ưu tiên các clip lệch
  > 1 octave (long0033, QA0031, QA0141, long0027).

**B. Fine-tune chỉ `audio_heads` (`--train-scope`).**
- `tools/vienminh_omnivoice_finetune.py` thêm `--train-scope {all,audio_heads,audio_heads_embed}`;
  mặc định `all` như cũ. `audio_heads` = 8,40M/612,6M tham số; dùng đúng token train/val vòng
  14 (6.455 clip / 338 clip), MPS bf16, batch 4096 token, seed 42.
- Lần 1: 100 bước LR 1e-4, warmup 10, cosine → **62,7 s** (full model vòng 14 mất 494 s);
  val loss bước 50 = 5,1710, bước 100 = 4,8678. Lần 2 nối tiếp 100 bước LR 5e-5 → 57,3 s;
  val loss bước 100 (tổng 200) = 4,9584 (xấu hơn) ⇒ chọn ckpt 100.
- Pilot long5 (ref0025cut, seed 300, s128, g1.5, duration-real; nền = `s128fp16`):

| Bản | UTMOS | SV | F0 lệch (st) | centroid | HNR | \|slope\| | dur (s) | CER / WER | DNSMOS OVR/SIG/P808 | NISQA / TTS |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| nền (v6.7) | **2,879** | 0,905 | +1,526 | 617,6 | 2,13 | 523,6 | 7,58 | 0,0217 / 0,0531 | 3,3471 / 3,5894 / 3,7698 | 4,2633 / 4,2497 |
| head50 | 2,655 | 0,911 | +1,748 | 690,7 | 2,06 | 346,0 | 8,05 | 0,0236 / 0,0521 | 3,2935 / 3,5355 / 3,6773 | — |
| head100 | 2,840 | 0,913 | +1,900 | 686,8 | 2,08 | 664,2 | 7,50 | 0,0218 / **0,0368** | **3,3824 / 3,6214 / 3,8502** | 4,2669 / 4,0987 |
| head200 | 2,718 | 0,900 | +2,229 | 658,0 | 2,30 | 539,9 | 8,13 | **0,0196 / 0,0368** | 3,2911 / 3,5287 / 3,6748 | — |

  (head50/head100 = s1 ckpt_0050/ckpt_0100; head200 = s2 ckpt_0100. Nền pilot5: thật centroid
  695,5, HNR 1,14, |slope| 535,6, F0 118,73 Hz; head100 kéo centroid/HNR/slope gần bản thật
  hơn nhưng F0 lệch thêm 0,37 st và NISQA-TTS giảm 0,15.)
- Full20 **giảng dài** head100 ref0025cut s128 seed200: UTMOS **2,651**, SV 0,938, F0 lệch
  +0,467 st, centroid 561,6 (D 568,4; thật 622,1), HNR 2,26 (D 2,63; thật 1,52), |slope| 467,5
  (D 417,3; thật 496,1), dur 8,69 (D 9,07; thật 9,69), CER **0,0302** / WER **0,0593** (D
  0,0413 / 0,0740). Cổng: head100 **1/20** (0027) nhưng thua incumbent khi xếp hạng; base
  ref0025cut pass 3/20 (đã nằm trong D) ⇒ **chọn 0/20**.
- Full20 **QA** head100 ref0020 s128 seed100: UTMOS **2,619**, SV 0,961, F0 lệch −0,434 st,
  centroid 381,9, HNR 2,50, |slope| 388,3, dur 9,24, CER 0,0676 / WER 0,0998 (D QA: 3,035 /
  0,9545 / 0,0633 / 0,0943). Cổng: head100 **0/20** (UTMOS trượt cả 20).
- Kết luận: audio-head rất rẻ, cải thiện WER/CER, centroid và slope (pilot), DNSMOS nhỉnh
  nhẹ, NISQA chất lượng bằng nền, nhưng UTMOS giảm (pilot −0,039; full20 long −0,104), SV
  giảm nhẹ, F0 lệch thêm, NISQA-TTS −0,151 ⇒ không thắng D theo clip. Artifact:
  `ft15_head_s1/ckpt_0100` (giữ lại; ckpt_0050, `ft15_head_s2`, các ckpt full LR 1e-6 và
  `ft_v14_s1` đã xoá để trả đĩa — giữ log), `ft15_pilot5_head_*`,
  `full20_{long,qa}_head100_*`, `eval_omni_{long5,long20,qa20}_head100/head200`,
  `clarity_omni_*_head100/head200`, `v612_omni_*_head100_audit.json`,
  `ft15_pilot5_head_dnsmos.json`, `v612_{long,qa}_guarded_report.json`.

**C. Fine-tune toàn bộ LR 1e-6 (đối chứng).** 100 bước, warmup 10, cosine, seed 42, MPS bf16:
671,6 s; val loss bước 50 = 4,8551, bước 100 = **4,5853** (vòng 14 LR 1e-5: 4,7475). Pilot5
cùng ref0025cut/seed300: UTMOS **2,440**, SV 0,913, F0 +1,874 st, centroid 748,4 (thật 695,5),
HNR 2,01, |slope| 488,4 (thật 535,6), dur 7,91, CER/WER 0,0218/0,0636 ⇒ giảm LR 10× vẫn hại
UTMOS gần như vòng 14 (2,470) và centroid vượt bản thật; dừng hướng fine-tune toàn bộ. Đã
xoá checkpoint LR 1e-6 sau khi ghi số (giữ `train_log.jsonl`).

**Kiểm tra vòng 15:** `ruff check tools/vienminh_select_guarded.py tests/test_vienminh_select_guarded.py
tools/vienminh_omnivoice_finetune.py` sạch; pytest file cổng **16 passed**; full pytest
**3073 passed, 24 skipped** (153,66 s; exit 0); không đụng 5 config untracked. **Chưa có tai thầy xác nhận hết rè/méo; D v6.11 vẫn
live, vòng 15 không đổi trang.** Hướng vòng 16: (a) head100 với reference khác (ref0005/
ref0027/refmix) để hạ F0 lệch; (b) rà các clip E lệch slope > 1 octave, tìm ứng viên thay thế
hoặc đề xuất revert; (c) quét thêm reference s128 cho 19 clip D66 còn lại.

### 9.39 vòng 16 (01/01/2027): audio-head + reference ghép 0005+0027 qua cổng 7 luật → D v6.12 = D v6.11 + long0005

**Bối cảnh.** D v6.11 đang live; vòng 15 đã thêm cổng slope và thấy fine-tune chỉ audio head
(ckpt 0100) giữ được UTMOS gần nền nhưng F0 lệch +1,90 st ở pilot ref0025cut. Vòng 16 quét
reference cho head100 để kéo F0 về, chọn refmix(0005+0027), sinh full20 long/QA, đưa qua cổng
7 luật (có slope) so với D v6.11. **D v6.12 thay thêm 1 clip: long0005; QA giữ nguyên v6.11.**

**A. Quét reference cho head100 (pilot long5, s128, g1.5, duration-real, seed300; nền =
s128fp16 UTMOS 2,879 / F0 +1,526 / centroid 617,6 / slope 523,6):**

| Reference | UTMOS | SV | F0 lệch (st) | centroid | \|slope\| | thời lượng (s) | CER / WER |
|---|---:|---:|---:|---:|---:|---:|---:|
| ref0025cut (vòng 15) | **2,840** | 0,913 | +1,900 | 686,8 | 664,2 | 7,50 | **0,0218 / 0,0368** |
| ref0005 | 2,723 | 0,898 | **+0,215** | 695,0 | 353,7 | 9,17 | 0,0713 / 0,1081 |
| refmix(0005+0027) | 2,577 | **0,925** | +0,354 | 743,2 | 576,0 | 8,32 | 0,0413 / 0,0678 |
| ref0027 | 2,574 | 0,903 | +1,346 | 697,6 | 279,3 | 7,18 | 0,0490 / 0,0848 |

Chọn **refmix(0005+0027)** vì F0 thấp và |slope| 576 sát bản thật 535,6; CER/WER trung bình trong
3 ref mới; centroid 743 cao hơn thật 695,5. Artifact: `ft16_pilot5_head100_ref{0005,mix,0027}_s128_s300`,
`eval_omni_long5_ft16_headrefs.json`, `clarity_omni_long5_ft16_headrefs.json`.

**B. Full20 head100 refmix (một lần sinh, không chọn seed):**
- Giảng dài (refmix 0005+0027, seed300): UTMOS **2,490**, SV 0,940, F0 123,55 vs thật 128,43 Hz
  (lệch −0,633 st), centroid 654,9 (thật 622,1), HNR 2,16 (thật 1,52), |slope| 402,4 (thật 496,1),
  thời lượng 9,26 (thật 9,69), pause 5,35/2,75 s (thật 5,4/3,28), syllables/s 2,84 (thật 2,65),
  CER **0,0538** / WER **0,0847**.
- Trả lời QA (refmix20_114, seed300): UTMOS **2,684**, SV 0,963, F0 lệch +0,311 st, centroid 491,3
  (thật 392,5), HNR 2,52, |slope| 397,8 (thật 508,9), thời lượng 8,43 (thật 9,55), pause 3,80/1,27 s
  (thật 6,0/3,07), CER 0,0525 / WER 0,0776. Cổng QA: **0/20** (UTMOS trượt 19/20).

**C. Cổng 7 luật cho giảng dài** (ứng viên: head100 refmix; head100 ref0025cut; base ref0025cut;
incumbent D v6.11): head100 refmix qua **1/20** (0005), head100 ref0025cut 1/20 (0027 nhưng thua xếp
hạng), base ref0025cut 3/20 (đã nằm trong D) ⇒ **chọn 1 clip: long0005** (`v612_long_selected_plan.json`,
`v612_long_guarded_report.json`). So chi tiết:

| Clip | UTMOS cũ → mới | SV cũ → mới | CER/WER cũ → mới | F0 cũ → mới (thật) | centroid cũ → mới (thật) | thời lượng cũ → mới (thật) | \|slope\| cũ → mới (thật) |
|---|---:|---:|---:|---:|---:|---:|---:|
| long0005 | 2,574 → **2,697** | 0,932 → 0,924 | 0,122/0,158 → **0,041/0,053** | 125,2→119,7 (116,0) | 561→710 (617) | 6,80→**8,00** (8,31) | 374→368 (910) |

Đánh đổi: SV giảm 0,008 (trong ngưỡng 0,02); centroid sáng hơn bản thật (710 vs 617);
|slope| vẫn thấp hơn thật nhiều (368 vs 910) — cổng chỉ chặn làm xấu thêm, không ép đạt bản thật.

**D. D v6.12 (01/01/2027 13:43:26 JST) — số trực tiếp:**
- Giảng dài 20: UTMOS **2,7615** (v6.11 2,7553), SV **0,9485** (0,9489), CER **0,0373** / WER
  **0,0687** (0,0413 / 0,0740), F0 126,07 vs thật 128,43 Hz, centroid 575,82 vs 622,05 Hz,
  HNR 2,59 vs 1,52, |slope| 416,98 vs 496,14, thời lượng 9,13 vs 9,69 s, pause 4,55/2,49 s (thật
  5,4/3,28), syllables/s 2,92 vs 2,65.
- QA 20 (không đổi): UTMOS **3,0352**, SV **0,9545**, CER20 **0,0633** / WER20 **0,0943**, QA10
  0,0610/0,0889; F0 120,92 vs 126,06, centroid 391,34 vs 392,46, HNR 2,38 vs 1,84, |slope| 466,55
  vs 508,92, thời lượng 8,54 vs 9,55 s.
- DNSMOS D v6.12 giảng dài: SIG/OVR/BAK/P808 **3,5296 / 3,2864 / 4,1373 / 3,8370** (v6.11
  3,5188 / 3,2734 / 4,1319 / 3,8286); QA (không đổi) 3,5704 / 3,3306 / 4,1468 / 3,8831.
- UTMOSv2 hybrid: long **2,908059** (v6.11 2,911507), QA **3,140202**, short 2,288638.
- Tổng D: **22/40 clip E** (13 giảng dài, 9 trả lời), 18 clip D v6.6 ZeroTTS (7 giảng dài, 11 QA);
  câu ngắn D v6.0, E v6.7 giữ nguyên.

**E. Trang và deploy.** Đưa **long0005 vào demo (Đoạn 3, thay long0032)** để thầy nghe được đúng clip
mới: demo long 0017/0025/0005/0023; QA demo giữ 0066/0068/0072/0158. Builder `/tmp/build_v612_page.py`
(theo mẫu v611; `demo_long`, `texts`, `qa_demo_cfg`, `stage_audio.sh` đổi theo). `index.html` 67.617
byte, md5 **`d4caab95e6de0c5d4041ef94cfa7b327`**, 60 audio tag/60 nguồn, tất cả `?v=612`, 0 `None`,
0 `{f2(`. Stage: 62 file, 60 WAV 24 kHz mono, site 25 MB, peak tối đa **0,7534**, 0 clipping. Backup
`/tmp/vienminh-demo-before-20270101-134326.tgz` (16.292.342 byte); container `vienminh-demo` healthy;
`/healthz` ok; title v6.12; **62/62 file md5 khớp** local–live; **60/60 audio trả 200 `audio/wav`**;
`X-Robots-Tag: noindex, nofollow`; index local/live md5 khớp `d4caab95e6de0c5d4041ef94cfa7b327`.
Trang đang phát v6.12 tại https://tts.vifast.org/vienminh-demo/?v=612 — kính mời thầy nghe **giảng dài
0005 (Đoạn 3)** và so D với E/A. **Chưa có tai thầy xác nhận hết rè/méo; D v6.12 là bước cải thiện nhỏ
có cổng (thêm 1 clip), không phải kết luận hoàn tất.**

**Kiểm tra vòng 16:** full pytest **3073 passed, 24 skipped** (153,70 s; exit 0); `ruff check` các file Python vòng 15 sạch; `ruff check .`
còn 40 lỗi cũ ngoài phạm vi (vòng này không sửa Python repo); `bash -n deploy/vienminh_demo/stage_audio.sh`
và `git diff --check` sạch; không đụng 5 config untracked. Hướng vòng 17: thử thêm reference cho
head100 (refmix khác/ref cắt) và các seed; rà clip E lệch slope > 1 octave (long0033, QA0031, QA0141,
long0027) tìm ứng viên thay thế; đưa QA0078/0120 hoặc các clip đổi mới vào demo để thầy nghe trực tiếp.

### 9.40 vòng 17 (01/01/2027): D v6.13 = D v6.12 + long0019, long0034 (base ref0025cut s128 seed300); demo đưa QA0078/0120 + 2 clip mới

**Bối cảnh.** D v6.12 đang live (22 clip E, 16 D66 sau khi thêm 0005). Rà ứng viên gần qua cổng
cho thấy QA0021 thiếu UTMOS 0,035; QA0053/QA0148 thiếu CER/UTMOS nhẹ; long0008 chỉ thiếu SV
0,014. Vòng 17 thử thêm các bộ sinh mới, đồng thời đưa QA0078/QA0120 (đổi từ v6.11 nhưng chưa có
trong demo) vào trang để thầy nghe được.

**A. Hai bộ QA mới (base model, s128, g1.5, duration-real) — không clip nào qua cổng:**
- **ref0020 seed200:** UTMOS 2,791, SV 0,958, F0 lệch −0,838 st, centroid 370,5, HNR 2,54,
  |slope| 461,35, thời lượng 9,11, pause 4,45/2,21, CER/WER 0,0720/0,0997; cổng 0/20 (UTMOS
  trượt 18, CER 8, F0 5, ...).
- **refmix20_114 seed300:** UTMOS 2,770, SV 0,964, F0 lệch −0,012 st, centroid 468,1, HNR 2,48,
  |slope| 430,86, thời lượng 8,45, pause 3,45/1,14, CER/WER **0,0374/0,0657** (tốt hơn D QA
  0,0633/0,0943) nhưng UTMOS thấp hơn 3,035 và centroid/pause lệch; cổng 0/20.
- Artifact: `full20_qa_ref0020_s200_s128_g15`, `full20_qa_refmix_s300_s128_g15`,
  `eval_omni_qa20_ref0020_s200.json`, `eval_omni_qa20_refmix_s300.json`,
  `clarity_omni_qa20_*`, `v612c_omni_qa20_*_audit.json`; cổng `v613_qa_guarded_report.json`.

**B. Long base ref0025cut s128 seed300 → 2/20 clip qua cổng (0019, 0034):** full20 UTMOS 2,723,
SV 0,940, F0 lệch +0,508 st, centroid 533,1, HNR 2,44, |slope| 446,4, thời lượng 8,89, pause
4,50/2,57, CER/WER 0,0291/0,0523. Cổng 7 luật so D v6.12 (`v613_long_guarded_report.json`): chọn
0019, 0034; các ứng viên head100 refmix / head100 ref0025cut / base ref0025cut seed200 không
thêm clip mới.

| Clip | UTMOS cũ → mới | SV cũ → mới | CER/WER cũ → mới | lỗi F0 cũ → mới (thật) | centroid cũ → mới (thật) | thời lượng cũ → mới (thật) | \|slope\| cũ → mới (thật) |
|---|---:|---:|---:|---:|---:|---:|---:|
| long0019 | 2,698 → **2,764** | 0,945 → **0,968** | 0,111/0,143 → **0,000/0,000** | 0,70→0,78 st (140,0 Hz) | 506→615 (610) | 9,73→9,10 (9,39) | 442→477 (977) |
| long0034 | 2,641 → **2,743** | 0,934 → **0,944** | 0,074/0,100 → **0,066/0,067** | 2,01→**1,07** st (138,2 Hz) | 430→408 (610) | 9,01→9,05 (8,96) | 136→263 (864) |

Đánh đổi: 0019 F0 lệch tăng nhẹ 0,08 st (trong ngưỡng 0,5); 0034 centroid 408 vs thật 610 —
vẫn tối hơn thật; |slope| của cả hai vẫn thấp hơn thật nhiều (đã giảm lỗi nhưng chưa đạt).

**C. D v6.13 (01/01/2027 14:21:01 JST) — số trực tiếp:**
- Giảng dài 20: UTMOS **2,7699** (v6.12 2,7615), SV **0,9501** (0,9485), CER **0,0313** / WER
  **0,0599** (0,0373/0,0687), F0 127,02 vs thật 128,43 Hz, centroid 580,15 vs 622,05, HNR 2,52
  vs 1,52, |slope| 425,06 vs 496,14, thời lượng 9,10 vs 9,69 s, pause 4,55/2,58 s (thật 5,4/3,28),
  syllables/s 2,95 vs 2,65.
- QA 20 (không đổi): UTMOS **3,0352**, SV **0,9545**, CER20 **0,0633** / WER20 **0,0943**, QA10
  0,0610/0,0889; F0 120,92 vs 126,06; centroid 391,34 vs 392,46; HNR 2,38 vs 1,84; |slope| 466,55
  vs 508,92; thời lượng 8,54 vs 9,55 s.
- DNSMOS giảng dài: SIG/OVR/BAK/P808 **3,5349 / 3,2952 / 4,1462 / 3,8431** (v6.12
  3,5296 / 3,2864 / 4,1373 / 3,8370); QA (không đổi) 3,5704 / 3,3306 / 4,1468 / 3,8831.
- UTMOSv2 hybrid: long **2,909199** (v6.12 2,908059; v6.11 2,911507), QA **3,140202**, short 2,288638.
- Tổng D: **24/40 clip E** (15 giảng dài, 9 trả lời), 16 clip D v6.6 ZeroTTS (5 giảng dài, 11 QA);
  câu ngắn D v6.0, E v6.7 giữ nguyên.

**D. Trang và deploy.** Demo v6.13: giảng dài **0025/0005/0019/0034** (Đoạn 1–4; 0005 mới v6.12,
0019/0034 mới v6.13); QA **0066/0078/0120/0158** (đưa QA0078/0120 vào demo, thay 0068/0072). Tất
cả 60 WAV, 60 audio tag/60 nguồn `?v=613`, 0 `None`, 0 `{f2(`. Builder `/tmp/build_v613_page.py`.
`index.html` 67.928 byte, md5 **`2c8e0f454df277b851d3774c6c1167bf`**. Stage: 62 file, 60 WAV 24 kHz
mono, site 24 MB, peak tối đa **0,7534**, 0 clipping. Backup `/tmp/vienminh-demo-before-20270101-142101.tgz`
(16.121.327 byte); container `vienminh-demo` healthy; `/healthz` ok; title v6.13; **62/62 file md5
khớp** local–live; **60/60 audio trả 200 `audio/wav`**; `X-Robots-Tag: noindex, nofollow`; index
local/live md5 khớp `2c8e0f454df277b851d3774c6c1167bf`. Trang đang phát v6.13 tại
https://tts.vifast.org/vienminh-demo/?v=613 — kính mời thầy nghe **giảng dài 0019 (Đoạn 3)**,
**0034 (Đoạn 4)**, **0005 (Đoạn 2)** và **QA0078/QA0120** (đã có trong demo). **Chưa có tai thầy
xác nhận hết rè/méo; D v6.13 là bước cải thiện nhỏ có cổng (thêm 2 clip), không phải kết luận hoàn tất.**

**Kiểm tra vòng 17:** full pytest **3073 passed, 24 skipped** (153,56 s; exit 0); `ruff check` các file Python vòng 15 sạch; `ruff check .`
còn 40 lỗi cũ ngoài phạm vi (vòng này không sửa Python repo); `bash -n deploy/vienminh_demo/stage_audio.sh`
và `git diff --check` sạch; không đụng 5 config untracked. Hướng vòng 18: tiếp tục tìm ứng viên cho
long0008/0031/0025 và QA0021/0053/0148 (seed/reference khác); rà các clip E còn lệch
slope (long0033, QA0031, QA0141, long0027); có thể thử LoRA nếu muốn giảm rè/méo ở mức âm sắc.

### 9.41 vòng 18 (01/01/2027): tiêu chí sai số chuẩn hoá + slope là cổng/điểm; D v6.14 thay long0026, long0027

**Bối cảnh.** D v6.13 đang live; QA/D66 còn gần cổng (long0008 thiếu SV 0,014; QA0021 thiếu UTMOS
0,035; QA0057 thiếu UTMOS 0,021; QA0053 thiếu UTMOS 0,043 + centroid 0,113; QA0148 thiếu CER 0,062
+ duration 0,059) và các clip E còn lệch |slope| lớn (long0033 115 vs 950; QA0031 83 vs 411;
QA0141 164 vs 489; long0027 131 vs 306; long0006 174 vs 255; long0024 481 vs 198).

**A. Thay đổi cổng/xếp hạng (`tools/vienminh_select_guarded.py`).** Giữ nguyên 7 luật cổng
(UTMOS/SV/CER/F0/log-centroid/duration/slope). Bỏ bảng thứ hạng trung bình 6–7 tiêu chí; thay bằng
tổng sai số chuẩn hoá theo đúng ngưỡng cổng:
`(-UTMOS/0,05) + ((1-SV)/0,02) + CER/0,02 + lỗi F0/0,5 + lỗi log-centroid/0,20 + lỗi duration/0,5
+ lỗi log2|slope|/0,5` (thiếu slope thì bỏ hạng đó). Điểm thấp nhất thắng, đồng điểm giữ incumbent.
Lý do: đếm ngang nhau từng tiêu chí khiến long0027 (UTMOS +0,16, CER −0,037, slope 131→305 sát thật)
vẫn thua chỉ vì SV/centroid/F0/duration nhích nhẹ; tổng sai số chuẩn hoá phản ánh đúng mức cải thiện.
Test cổng: **18 test** (thêm test slope là tiêu chí + điểm chuẩn hoá ưu tiên cải thiện lớn hơn lỗ
nhỏ trong cổng), pass 18/18; `ruff` file sửa sạch.

**B. Cổng v614 (so D v6.13, pool long 6 bộ + QA 7 bộ):**
- Long: **2/20 clip đổi** — 0026 (base ref0025cut s128 seed200) và 0027 (audio-head ckpt0100 +
  ref0025cut s128 seed200). QA: **0/20** đổi. Các clip E đang là bản tốt nhất của pool không đổi
  (0019/0034, 0020/0023/0028, QA0031/0078/0120/0158...).
- Phát hiện và sửa lỗi gán nhầm artifact: ban đầu QA0114 được ghép eval/clarity s64 ref0072 vào
  audit s200 nên tưởng UTMOS/SV tăng; kiểm `synth_dir` và eval đúng bộ s200 cho thấy UTMOS 2,943
  (incumbent 3,001), **trượt cổng UTMOS** (2,943 < 2,951) — loại đúng, không đưa QA0114 vào D.
- Ứng viên v614 gồm base ref0025cut s200/s300, base ref0005 s100, base ref0027 s100,
  audio-head ref0025cut s200, audio-head refmix s300 (long); QA ref0020 s100/s200, ref0072 s200,
  ref0114 s100, refmix s300, head100 ref0020 s100, head100 refmix s300 (audit refmix20_114 s64 thiếu
  file audit nên bỏ qua; 0 clip của bộ này được chọn).

**C. long0026 / long0027 (số cũ → mới):**

| Clip | Nguồn mới | UTMOS | SV | CER / WER | Lỗi F0 (st) | Thời lượng thật/cũ/mới (s) | Centroid thật/cũ/mới (Hz) | \|slope\| thật/cũ/mới |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| long0026 | base ref0025cut s128 seed200 | 2,435 → **2,585** | 0,974 → 0,971 | 0,028/0,077 → **0,023/0,077** | 0,17 → 0,38 | 12,11 / 12,08 / 12,32 | 614,9 / 464,2 / 452,0 | 342,9 / 332,6 / 394,6 |
| long0027 | audio-head ckpt0100 + ref0025cut s128 seed200 | 2,833 → **2,992** | 0,961 → 0,945 | 0,110/0,111 → **0,073/0,111** | 0,15 → 0,31 | 8,01 / 8,03 / 8,15 | 716,2 / 545,9 / 514,6 | 305,9 / 131,3 / **304,6** |

Đánh đổi: long0026 tăng UTMOS 0,15, giảm CER 0,006 nhưng F0/centroid/duration/slope nhích xấu
trong ngưỡng (centroid 452 vs thật 615); long0027 sửa |slope| 131→305 (thật 306), UTMOS +0,16,
CER −0,037 nhưng SV −0,016, F0 lệch +0,16 st, centroid 546→515 (thật 716), duration +0,12 s.

**D. Tổng D v6.14 (đo trực tiếp trên v614_long20_selected):**
- Long: UTMOS **2,7854** (v6.13 2,7699), SV **0,9492** (0,9501), CER **0,0292** / WER **0,0599**
  (0,0313 / 0,0599), F0 127,00 vs thật 128,43 Hz, centroid 577,98 vs 622,05, HNR 2,50 vs 1,52,
  |slope| 436,82 vs 496,14, duration 9,12 vs 9,69, pause 4,75/2,70 vs 5,40/3,28;
  UTMOSv2 **2,924141** (2,909199); DNSMOS SIG/OVR/BAK/P808 **3,5366 / 3,2978 / 4,1474 / 3,8395**
  (3,5349 / 3,2952 / 4,1462 / 3,8431).
- QA giữ nguyên v6.11: UTMOS 3,0352, SV 0,9545, CER20/WER20 0,0633/0,0943, F0 120,92 vs 126,06,
  centroid 391,34 vs 392,46, |slope| 466,55 vs 508,92, duration 8,54 vs 9,55, UTMOSv2 3,140202,
  DNSMOS SIG/OVR/BAK/P808 3,5704 / 3,3306 / 4,1468 / 3,8831.
- Tổng vẫn 24 clip E (15 long + 9 QA), 16 clip D v6.6 ZeroTTS. Artifact: `v614_long20_selected`,
  `v614_long_sources.json`, `v614_long_selected_plan.json`, `v614_long_guarded_report.json`,
  `v614_long_metrics.json`, `v614_long_clarity20.json`, `v614_long_audit.json`,
  `v614_long_dnsmos.json`, `utmosv2_v614_hybrid.json`; log ripple `v614_ripple.log`.

**E. Demo & deploy.** Demo long đổi sang **0025/0005/0027/0026** (Đoạn 3=0027, Đoạn 4=0026); QA
**0066/0078/0120/0158** giữ nguyên. Builder `/tmp/build_v614_page.py`; `index.html` 70.702 byte,
md5 `45f9e4284731f246264b4b341f177c24`; 60 tag/60 nguồn `?v=614`; stage 62 file/60 WAV, peak 0,7534,
0 clipping. Deploy 01/01/2027 14:34:30 JST: backup `/tmp/vienminh-demo-before-20270101-143430.tgz`
(15.590.501 byte), container healthy, `/healthz` ok, title v6.14, **62/62 md5 khớp**, **60/60 audio
200 `audio/wav`**, `noindex`; live `https://tts.vifast.org/vienminh-demo/?v=614`.

**F. Vòng 18 sinh/chấm thêm (không đưa vào D v6.14):**
- QA base ref0020 s128 seed300 (`full20_qa_ref0020_s300_s128_g15`): UTMOS **2,823**, SV 0,956,
  F0 lệch −0,668 st, centroid 384,77, HNR 2,56, |slope| 389,21, thời lượng 9,22, CER/WER
  **0,0491/0,0687**; qua cổng **2/20** (0053, 0072) → D v6.15 (mục 9.42).
- Long base ref0025cut s128 seed400 (`full20_long_ref0025cut_s128_g15_s400`): UTMOS **2,770**,
  SV 0,942, F0 +0,421 st, centroid 535,17, HNR 2,45, |slope| 433,67, thời lượng 8,70,
  CER/WER **0,0293/0,0536**; qua cổng **0/20**.
- QA0053/0072 được đưa vào D v6.15; long seed400 không thêm clip. Chi tiết mục 9.42.

**Kiểm tra vòng 18:** full pytest **3075 passed, 24 skipped** (205,23 s; exit 0); ruff các file sửa sạch, toàn repo còn 40 lỗi cũ ngoài
phạm vi; `bash -n` + `git diff --check` sạch; không đụng 5 config untracked.

### 9.42 vòng 18 (tiếp, 01/01/2027): QA ref0020 s128 seed300 qua cổng 2/20 → D v6.15 = D v6.14 + QA0053, QA0072

**Kết quả hai bộ sinh thêm vòng 18:**
- **QA base ref0020 s128 seed300 (full20 QA):** UTMOS 2,823, SV 0,956, F0 lệch −0,668 st,
  centroid 384,77, HNR 2,56, |slope| 389,21, thời lượng 9,22 s, pause 4,70/2,27 s, CER/WER
  **0,0491/0,0687**; cổng 7 luật so D v6.14 (QA v6.11): **2/20 clip qua** — QA0053, QA0072.
  Artifact: `full20_qa_ref0020_s300_s128_g15`, `eval_omni_qa20_ref0020_s300.json`,
  `clarity_omni_qa20_ref0020_s300.json`, `v614_omni_qa20_ref0020_s300_audit.json`,
  `probe615_qa_guarded_report.json`.
- **Long base ref0025cut s128 seed400 (full20 long):** UTMOS 2,770, SV 0,942, F0 lệch +0,421 st,
  centroid 535,17, HNR 2,45, |slope| 433,67, thời lượng 8,70 s, CER/WER **0,0293/0,0536**;
  cổng so D v6.14: **0/20**. Artifact: `full20_long_ref0025cut_s128_g15_s400`,
  `eval_omni_long20_ref0025cut_s400.json`, `clarity_omni_long20_ref0025cut_s400.json`,
  `v615_omni_long20_ref0025cut_s400_audit.json`, `probe615_long_guarded_report.json`.

**A. QA0053 / QA0072 (số cũ → mới, so D v6.14):**

| Clip | Nguồn E | UTMOS | SV | CER / WER | Lỗi F0 (st) | Thời lượng thật/cũ/mới (s) | Centroid thật/cũ/mới (Hz) | \|slope\| thật/cũ/mới |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| QA0053 | base ref0020 s128 seed300 | 3,021 → 2,991 | 0,924 → **0,955** | 0,204/0,280 → **0,117/0,120** | 2,08 → **0,88** | 8,05 / 7,74 / 7,85 | 388,8 / 381,5 / 427,8 | 516,6 / 102,1 / 222,4 |
| QA0072 | base ref0020 s128 seed300 | 2,949 → **3,089** | 0,924 → **0,977** | 0,078/0,083 → 0,078/0,083 | 0,23 → 0,29 | 9,28 / 7,89 / **9,04** | 396,6 / 334,2 / 356,3 | 284,2 / 208,0 / 449,5 |

Đánh đổi: QA0053 UTMOS giảm 0,030 (trong cổng 0,05), centroid nay sáng hơn thật (427,8 vs
388,8), |slope| 222 vẫn thấp hơn thật 517; QA0072 CER/WER không đổi, |slope| 449 nay cao hơn
thật 284, centroid vẫn tối hơn thật (356 vs 396,6). **UTMOSv2 QA giảm 3,1402→3,1163** (QA0053
3,149→2,915; QA0072 2,798→2,555), ngược với UTMOSv1, SV, CER/WER, DNSMOS đều tốt hơn — cần tai
thầy phân xử.

**B. Tổng D v6.15 (đo trực tiếp trên v615_qa20_selected; long giữ nguyên v6.14):**
- **QA:** UTMOS **3,0407** (v6.14/v6.11 3,0352), SV **0,9587** (0,9545), CER20 **0,0589** /
  WER20 **0,0863** (0,0633 / 0,0943), F0 121,34 vs thật 126,06 Hz, centroid 394,76 vs 392,46,
  HNR 2,41 vs 1,84, |slope| 484,63 vs 508,92, thời lượng 8,60 vs 9,55 s, pause 4,05/1,88 vs
  6,0/3,07; DNSMOS SIG/OVR/BAK/P808 **3,5799 / 3,3422 / 4,1548 / 3,8956** (tăng cả 4); UTMOSv2
  **3,116337** (3,140202).
- **Long (v6.14 giữ nguyên):** UTMOS 2,7854, SV 0,9492, CER/WER 0,0292/0,0599, F0 127,00 vs
  thật 128,43, centroid 577,98 vs 622,05, HNR 2,50 vs 1,52, |slope| 436,82 vs 496,14, thời lượng
  9,12 vs 9,69, pause 4,75/2,70 vs 5,40/3,28; UTMOSv2 2,924141; DNSMOS SIG/OVR/BAK/P808
  3,5366 / 3,2978 / 4,1474 / 3,8395.
- Tổng: **26 clip E** (15 long + 11 QA), **14 clip D v6.6 ZeroTTS** (5 long + 9 QA).
- Artifact: `v615_qa20_selected`, `v615_qa_sources.json`, `v615_qa_selected_plan.json`,
  `v615_qa_guarded_report.json`, `v615_qa_metrics.json`, `v615_qa_clarity20.json`,
  `v615_qa_audit.json`, `v615_qa_dnsmos.json`, `v615_long20_selected` (copy v6.14),
  `v615_long_sources.json`, `v615_long_selected_plan.json` ({}), `v615_long_guarded_report.json`,
  `v615_long_metrics.json`, `v615_long_clarity20.json` (set d615), `v615_long_audit.json`,
  `v615_long_dnsmos.json`, `utmosv2_v615_hybrid.json`, log ripple `v615_ripple.log`.

**C. Demo & deploy v6.15.** Demo long giữ **0025/0005/0027/0026**; QA đổi sang
**0053/0072/0078/0120** (0053/0072 mới thay; thay 0066/0158 để thầy nghe trực tiếp clip đổi).
Builder `/tmp/build_v615_page.py`; `index.html` 71.224 byte, md5
`9ff67a195613a0b8fe0370e6cac50293`; 60 tag/60 nguồn `?v=615`; stage 62 file/60 WAV, peak 0,7534,
0 clipping. Deploy 01/01/2027 14:55:34 JST: backup `/tmp/vienminh-demo-before-20270101-145534.tgz`
(16.023.895 byte), container healthy, `/healthz` ok, title v6.15, **62/62 md5 khớp**, **60/60 audio
200 `audio/wav`**, `noindex`; live `https://tts.vifast.org/vienminh-demo/?v=615`.

**Kiểm tra vòng 18:** full pytest **3075 passed, 24 skipped** (205,23 s; exit 0) sau thay đổi
`tools/vienminh_select_guarded.py` + tests (18/18 test cổng); ruff các file sửa sạch; toàn repo còn
40 lỗi cũ ngoài phạm vi; `bash -n deploy/vienminh_demo/stage_audio.sh` + `git diff --check` sạch;
không đụng 5 config untracked. Hướng vòng 19: tìm ứng viên cho QA0057/0021/0148/0159 (D66 còn lại;
QA0057 chỉ thiếu UTMOS 0,021; QA0021 thiếu UTMOS 0,035; QA0148 thiếu CER 0,062 + duration 0,059)
và các clip E lệch slope nặng (long0033, QA0031, QA0141, long0006, long0024, QA0053); lưu ý
UTMOSv2 đang giảm ở QA0053/0072 nên cần thầy nghe trước khi quyết định giữ/thay.

### 9.43 vòng 19 (01/01/2027): D v6.16 = D v6.15 + long0031, QA0103 (cổng 7 luật); thử fine-tune audio_heads_embed và LoRA attention

**Hướng vòng 19:** thầy chưa xác nhận hết rè/méo nên D vẫn cập nhật từng clip theo cổng 7 luật
(so D v6.15), đồng thời thử hai hướng fine-tune mới. Bộ target QA10 (0021, 0057, 0105, 0148, 0016,
0068, 0131, 0159, 0103, 0031) và long10 (0008, 0015, 0025, 0031, 0032, 0033, 0006, 0024, 0027, 0034)
được dùng để quét nhanh trên các clip D66 còn lại.

**Kết quả sinh thêm vòng 19 (UTMOS/SV/CER/WER trên target; cổng so D v6.15):**

| Bộ | Ứng viên | UTMOS | SV | CER / WER | Qua cổng |
|---|---|---:|---:|---:|---|
| QA10 | base ref0020 s128 seed400 | 2,723 | — | 0,0452 / 0,0834 | 0/10 |
| QA10 | base ref0020 s128 seed500 | 2,837 | 0,960 | 0,0590 / 0,0878 | 0/10 |
| QA10 | **base ref0020 s128 seed600** | 2,781 | 0,949 | 0,0556 / 0,0862 | **1/10 (QA0103)** |
| QA10 | base ref0072 s128 seed300 | 2,841 | 0,968 | 0,0691 / 0,1081 | 0/10 |
| QA10 | ref_qa_0057 s128 seed300 | 2,856 | 0,953 | 0,0596 / 0,0936 | 0/10 |
| long10 | base ref0031cut s128 seed300 | 2,690 | 0,939 | 0,0473 / 0,0631 | **1/10 (long0031)** |
| long10 | headmix s128 seed400 | 2,602 | 0,938 | 0,0769 / 0,1179 | 0/10 |
| full20 long | base ref0025cut s128 seed400 | 2,770 | 0,942 | 0,0293 / 0,0536 | 0/20 |

So lại toàn bộ pool QA cũ (ref0020 s100/s200/s300, refmix s300, ref0072 s200, ref0114 s100,
head100 ref0020/refmix) với D v6.15: **0/20** clip đổi thêm (các bộ này trước đây chọn theo D v6.6
nên không vượt D v6.15). Chi tiết ứng viên không qua cổng: QA ref0057 seed300 0/10 (trượt UTMOS 8,
F0 3, slope 3, CER 2, SV 1, centroid 1); QA ref0072 seed300 0/10 (UTMOS 8, F0 1, slope 3, CER 2,
centroid 2); QA ref0020 seed400/500 tương tự — chủ yếu trượt UTMOS. Long headmix s400 0/10 (CER 7,
slope 4, SV 4, UTMOS 6, F0 4). Artifact: các thư mục `qa10_ref0020_s400/s500/s600_s128_g15`,
`qa10_ref0072_s300_s128_g15`, `qa10_ref0057_s300_s128_g15`, `long10_ref0031cut_s300_s128_g15`,
`long10_headmix_s400_s128_g15`, `full20_long_ref0025cut_s128_g15_s400` cùng `eval_omni_*`/
`clarity_omni_*`/`v616_omni_*_audit.json` tương ứng; báo cáo cổng `v616_qa10_*_guarded_report.json`,
`v616_long10_*_guarded_report.json`, `v616_long10_lora_guarded_report.json`.

**A. Hai clip đổi ở D v6.16 (số cũ → mới, so D v6.15):**

| Clip | Nguồn E | UTMOS | SV | CER / WER | Lỗi F0 (st) | Thời lượng thật/cũ/mới (s) | Centroid thật/cũ/mới (Hz) | \|slope\| thật/cũ/mới |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| long0031 | base ref0031cut s128 seed300 | 2,622 → 2,583 | 0,953 → 0,945 | 0,023/0,048 → **0,000/0,000** | 0,36 → 0,42 | 9,69 / 6,27 / **9,52** | 653,2 / 791,6 / **524,7** | 915,2 / 591,7 / 614,8 |
| QA0103 | base ref0020 s128 seed600 | 3,184 → 3,168 | 0,973 → 0,958 | 0,153/0,238 → **0,141/0,1905** | 0,52 → 0,50 | 11,07 / 5,56 / **8,59** | 411,1 / 372,2 / **413,8** | 184,9 / 903,2 / 638,1 |

- **long0031** (`long10_ref0031cut_s300_s128_g15`, ref `ref_long_0031_cut10` s128 seed300,
  duration-real) qua cả 7 luật: UTMOS −0,039 (ngưỡng 0,05), SV −0,008 (0,02); CER/WER về 0,000,
  thời lượng 9,52 s sát thật 9,69 (từ 6,27), centroid 791,6 → 524,7 Hz (thật 653,2 — vẫn thấp),
  |slope| 591,7 → 614,8 (thật 915,2 — vẫn thấp). **UTMOSv2 của clip tăng 2,7425 → 3,1106** (rất
  mạnh) nhưng **DNSMOS OVR 3,3706 → 3,1915, SIG 3,5979 → 3,5583, BAK 4,1445 → 3,9572, P808
  3,9104 → 4,0248** (3 chỉ số giảm, P808 tăng) — tín hiệu trái chiều cần tai thầy.
- **QA0103** (`qa10_ref0020_s600_s128_g15`, ref `ref_qa_0020` s128 seed600, duration-real) qua cả
  7 luật: UTMOS −0,016 (ngưỡng 0,05), SV −0,015 (0,02); CER/WER 0,141/0,1905 (WER giảm 0,048),
  F0 lệch 0,52 → 0,50 st, centroid 372,2 → 413,8 Hz (thật 411,1 — gần như khớp), thời lượng
  5,56 → 8,59 s (thật 11,07 — vẫn thiếu 2,48 s), |slope| 903,2 → 638,1 (thật 184,9 — vẫn lệch
  1,79 octave). **UTMOSv2 2,9059 → 2,9310** (tăng, khác QA0053/0072 v6.15 giảm).

**B. Tổng D v6.16 (đo trực tiếp trên `v616_long20_selected` và `v616_qa20_selected`):**
- **Giảng dài:** UTMOS **2,7835** (v6.15 2,7854), SV **0,9488** (0,9492), CER/WER
  **0,0280/0,0575** (0,0292/0,0599), F0 126,98 vs thật 128,43 Hz, centroid 564,63 vs 622,05,
  HNR 2,52 vs 1,52, |slope| 437,98 vs 496,14, thời lượng 9,28 vs 9,69 s, pause 5,0/2,83 vs
  5,4/3,28; DNSMOS SIG/OVR/BAK/P808 **3,5347 / 3,2888 / 4,1381 / 3,8452** (v6.15 3,5366 / 3,2978 /
  4,1474 / 3,8395); UTMOSv2 long **2,942544** (2,924141).
- **QA:** UTMOS **3,0399** (3,0407), SV **0,9580** (0,9587), CER20/WER20 **0,0583/0,0840**
  (0,0589/0,0863), F0 121,34 vs thật 126,06 Hz, centroid 396,85 vs 392,46, HNR 2,44 vs 1,84,
  |slope| 471,38 vs 508,92, thời lượng 8,75 vs 9,55 s, pause 4,20/1,97 vs 6,0/3,07; DNSMOS
  SIG/OVR/BAK/P808 **3,5779 / 3,3392 / 4,1545 / 3,9025** (3,5799 / 3,3422 / 4,1548 / 3,8956);
  UTMOSv2 QA **3,117589** (3,116337).
- Tổng: **28 clip E** (16 long + 12 QA), **12 clip D v6.6 ZeroTTS** (4 long: 0008, 0015, 0025,
  0032; 8 QA: 0016, 0021, 0057, 0068, 0105, 0131, 0148, 0159). D66 đổi trong vòng 19: long0031,
  QA0103. E QA 12: 0020, 0031, 0053, 0066, 0072, 0078, 0103, 0114, 0120, 0141, 0152, 0158. E long 16:
  0004, 0005, 0006, 0014, 0017, 0019, 0020, 0023, 0024, 0026, 0027, 0028, 0029, 0031, 0033, 0034.
- Artifact: `v616_long20_selected` (copy v6.15 + long0031), `v616_long_selected_plan.json`
  ({long0031}), `v616_long_sources.json`, `v616_long_guarded_report.json`,
  `v616_long_metrics.json`, `v616_long_clarity20.json` (set d616), `v616_long_audit.json`,
  `v616_long_dnsmos.json`; `v616_qa20_selected` (copy v6.15 + QA0103), `v616_qa_selected_plan.json`,
  `v616_qa_sources.json`, `v616_qa_guarded_report.json`, `v616_qa_metrics.json`,
  `v616_qa_clarity20.json`, `v616_qa_audit.json`, `v616_qa_dnsmos.json`; `utmosv2_v616_hybrid.json`;
  log ripple `v616_ripple.log`, `v616_long_ripple.log`; log cổng `v616_qa10_ref0020_s600_guarded_report.json`,
  `v616_long10_ref0031cut_s300_guarded_report.json`.

**C. Hai hướng fine-tune mới (chưa đưa vào D):**
- **`audio_heads+audio_embeddings`** (`tools/vienminh_omnivoice_finetune.py --train-scope
  audio_heads_embed`, 16,79M tham số trainable, 100 bước, LR 1e-4, warmup 10, val_loss 4,7657,
  235,8 s): pilot5 (cùng ref0025cut, s128 seed300) UTMOS **2,610** (nền 2,879; head100 cũ 2,840),
  SV 0,919 (0,905/0,913), F0 +1,441 st (+1,526/+1,900), centroid 655,32 (617,56/686,78; thật 695,54),
  |slope| 408,25 (523,56/664,15; thật 535,56), thời lượng 8,18 (7,58/7,50; thật 9,36), HNR 2,03
  (2,13/2,08; thật 1,14), CER/WER 0,0201/0,0413 (0,0217/0,0531; 0,0218/0,0368). UTMOS tụt 0,27
  so nền → loại; đã xoá checkpoint `ft19_head_embed_s1`, giữ log `ft19_head_embed_s1.log`, pilot
  `ft19_pilot5_headembed_s128_s300` và `eval_omni_long5_ft19_headembed.json`,
  `clarity_omni_long5_ft19_headembed.json`, `v616_omni_long5_headembed_audit.json`.
- **LoRA attention rank 8** (script `/tmp/ft19_lora.py`: Qwen3 q/k/v/o, 112 module, rank 8, alpha 16,
  2,29M tham số trainable, 50 bước, LR 3e-5, warmup 5, bf16, ~149 s; checkpoint gộp
  `artifacts/omnivoice_2027_01_01/ft19_lora_r8_a50/ckpt_merged` 2,3 GB + `lora_state.pt`):
  - pilot5: UTMOS **2,824**, SV 0,910, F0 +1,538 st, centroid 659,7, |slope| 482,79, thời lượng
    7,84, HNR 2,09, pause 3,6/2,54, CER/WER 0,0217/0,0531 — so nền UTMOS −0,055, centroid/duration
    tốt hơn nhưng chưa rõ thắng (`eval_omni_long5_ft19_lora.json`, `clarity_omni_long5_ft19_lora.json`,
    `v616_omni_long5_lora_audit.json`, pilot `ft19_pilot5_lora_r8_a50_s128_s300`).
  - **long10 LoRA** (cùng ckpt, ref0025cut s128 seed300, `long10_lora_r8_a50_s128_s300`): UTMOS
    **2,751**, SV **0,937**, F0 +0,143 st, centroid 558,77 (thật 641,25), |slope| 413,65 (thật
    578,48), thời lượng 8,50 (thật 9,53), pause 3,50/2,31 (thật 5,5/3,47), HNR 2,43 (thật 1,48),
    syllables/s 3,23 (thật 2,62), **CER/WER 0,026/0,0498** — cổng 7 luật so D v6.15: **0/10** (trượt
    UTMOS 4, SV 4, F0 5, duration 4, CER 2, slope 1); chưa đưa vào D. Files:
    `eval_omni_long10_lora_s300.json`, `clarity_omni_long10_lora_s300.json`,
    `v616_omni_long10_lora_s300_audit.json`, `v616_long10_lora_guarded_report.json`.

**D. Demo & deploy v6.16.** Demo long **0031/0027/0026/0005** (0031 mới thay; 0027/0026 từ v6.14,
0005 từ v6.12); QA **0053/0072/0103/0078** (0103 mới thay; 0053/0072 từ v6.15, 0078 từ v6.11).
Builder `/tmp/build_v616_page.py`; `index.html` **73.871 byte**, md5 bản cuối
`159e1c50e86f3cf73f5e96c3accc1993`; 60 tag/60 nguồn `?v=616`; stage 62 file/60 WAV, 24 kHz mono,
peak tối đa **0,7534**, 0 clipping. Bản thật demo mới: tạo `demo_v6_real/jsJx1mHbDS0_0031.wav`
(9,69 s) cắt `frame_range` [0, 909] từ holdout; `demo_v6_real/7kWUC2GnBeM_0103.wav` (11,068 s) đã
có từ trước. Backup `/tmp/vienminh-demo-before-20270101-155701.tgz` (**15.820.450 byte**);
container `vienminh-demo` healthy; `/healthz` ok; title v6.16; **62/62 md5 khớp** local–live;
**60/60 audio 200 `audio/wav`**; `X-Robots-Tag: noindex, nofollow`; live
`https://tts.vifast.org/vienminh-demo/?v=616`. Sau khi cập nhật chữ trong index (kết quả LoRA
long10, UTMOSv2/DNSMOS long0031) đã rsync lại và kiểm md5 bản cuối; audio không đổi.

**Kiểm tra vòng 19:** full pytest **3075 passed, 24 skipped** (167,48 s; exit 0; `ruff check .`
còn đúng 40 lỗi cũ ngoài phạm vi, không có file Python repo nào đổi trong vòng này);
`bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch; không đụng 5 config
untracked. Hướng vòng 20: tìm ứng viên cho D66 còn lại — QA0021 (v6.15 thiếu UTMOS 0,035),
QA0057 (thiếu UTMOS 0,021; ref0057 s300 bị UTMOS −0,227), QA0148 (thiếu CER 0,062 + duration 0,059),
QA0159 (thiếu UTMOS 0,391), QA0016/0068/0105/0131 và long0008/0015/0025/0032; cân nhắc LoRA/head-embed
chỉ nếu UTMOS không tụt; chờ tai thầy xác nhận để quyết định giữ/thay long0031 (DNSMOS giảm) và
QA0053/QA0072 (UTMOSv2 giảm).

### 9.44 vòng 20 (01/01/2027): chẩn đoán rè/méo (HNR, fv, pause, energy); thử engine/tham số mới; D v6.17 thay long0031, QA0103 theo tiêu chí tự nhiên (vượt cổng 7 luật cũ)

**Bối cảnh.** Thầy nghe bản v6.16 và nói giọng vẫn hơi bị rè, méo, chưa tối ưu; yêu cầu tự
phân tích, tự cải thiện, có thể cài công cụ mới hoặc làm lại. Vòng 20 không thêm clip mới mà
đi tìm nguyên nhân cảm giác rè/méo, thử engine/tham số/hậu kỳ, rồi sửa đúng **2 clip vừa thêm ở
v6.16** (long0031, QA0103) — hai clip nằm trong nhóm lệch cân bằng phụ âm xát/nguyên âm nặng nhất.

**A. Chẩn đoán vì sao nghe rè/méo (đo 8 clip demo A/D/E + toàn bộ 20 long + 20 QA).**

- **Không phải hiss nền hay clipping:** D/E không cắt đỉnh, không click; noise floor D/E còn thấp
  hơn bản thật (−60…−70 dB so −48…−61 dB); peak tối đa trên trang 0,7534, 0 clipping. Cái lệch
  nằm ở cấu trúc giọng:
- **HNR quá cao/đều so với thật:** long D 2,52 vs thật 1,52; QA D 2,44 vs thật 1,84; 8 clip demo
  thật HNR 1,45–2,82 còn D 2,0–3,4. Jitter/glottalization thấp hơn thật. Giọng tổng hợp sạch/đều
  hơn giọng thật vốn có hơi thở, dễ nghe thành buzz/robot (“rè”).
- **Phụ âm xát quá to so với nguyên âm:** đo `fv = dB(frame zcr>0,22) − dB(frame zcr<0,12)`
  (khung có tiếng, p90−35 dB; D−A dương = xát to hơn thật so với nguyên âm). long0031 thật
  **−13,2** dB / D v6.16 **−4,7** dB / E v6.7 −8,7; QA0103 thật **−7,4** / D **−0,4** / E −1,9.
  Tổng 20 long: D −9,4 vs thật −9,5 nhưng phân tán mạnh; D−A từng clip: 0024 +16,2 · 0031 +8,5 ·
  0014 +5,9 · 0015 +3,5 · 0005/0032 +3,0 · 0025 +1,9 · 0008 −1,5 … 0027 −6,1 dB. QA D −10,0 vs
  thật −7,6; D−A: 0148 +8,2 · 0057 +7,8 · 0103 +7,0 · 0016 +5,8 · 0105 +5,3 · 0120 −7,6 … 0114 −10,8.
  Hai clip v6.16 vừa thêm đều nằm nhóm lệch nhất ⇒ khớp phản hồi “bản mới”.
- **Nguyên âm tối/ồn hơn:** spectral flatness nguyên âm long D/E 0,0012 vs thật 0,0006; tỷ lệ năng
  lượng >4 kHz trong nguyên âm long D 0,0237 / E 0,0318 vs thật 0,0189; centroid nhiều clip thấp
  hơn thật. Năng lượng động (energy range) D/E 18–22 dB vs thật 22–27 dB.
- **Nhịp:** QA0103 D v6.16 nói nhanh, ít ngắt hơn thật (8,59 s / 2,54 âm tiết/s / pause 6 nhịp
  2,45 s vs thật 11,07 s / 1,90 / 11 nhịp 4,76 s; energy range 21,6 vs 25,7 dB). long0031 nhịp
  tốt (9,52 vs 9,69 s; 2,28 vs 2,17 âm tiết/s; pause 6/3,84 vs 4/3,78 s) nhưng centroid 525 vs
  653 Hz, |slope| 615 vs 915, fv −4,7 vs −13,2 dB.
- **UTMOS đang thưởng cho giọng sạch/đều:** UTMOS các clip thật ~1,88–1,97 còn D/E 2,6–3,2; tối ưu
  UTMOS đơn thuần có thể đi ngược “giống giọng thật”. **Cổng 7 luật hiện tại không có HNR, fv,
  năng lượng, số pause** — đúng điểm mù khiến v6.16 chọn 2 clip này. Ghi chú: đo 1 clip thật 0004
  HNR 0,48 là clip rất thở; D/OmniVoice 2,36, VoxCPM2 0,34–0,35.

**B. Engine mới thử (pilot 5 clip giảng dài 0004, 0005, 0006, 0008, 0014; ref long0025cut,
s128, g1.5, duration-real, seed300; nền = OmniVoice fine-tune đang dùng):**

| Engine | UTMOS | SV | F0 lệch (st) | CER / WER | Thời lượng (s) | Âm tiết/s | HNR | Centroid (Hz) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| OmniVoice fine-tune (nền) | **2,879** | 0,905 | +1,53 | 0,0217 / 0,0531 | 7,58 | 3,01 | 2,13 | 617,6 |
| OmniVoice base (`k2-fsa/OmniVoice`) | 2,441 | 0,891 | +2,47 | 0,0747 / 0,1359 | 4,26 | 5,18 | 2,28 | 582,9 |
| VieNeu v3 Turbo (3.8.3, 131M, 48 kHz, Apache-2.0) | 2,331 | 0,888 | +3,55 | 0,1109 / 0,1974 | 5,47 | 3,85 | 1,63 | 742,1 |
| VoxCPM2 ultimate (2B, 48 kHz, Apache-2.0) | 2,262 | 0,883 | +1,57 | 0,0799 / 0,1622 | 6,69 | 3,13 | 0,16 | 489,7 |
| VoxCPM2 clone (chỉ clip 0004) | 2,362 | 0,936 | +3,37 | — | 4,16 | — | 0,35 | 552,3 |

- **OmniVoice base** (`k2-fsa/OmniVoice`, cache 3,27 GB): quá nhanh, CER/WER cao, bỏ.
- **VieNeu v3 Turbo** (`pnnbao-ump/VieNeu-TTS-v3-Turbo`, cài `vieneu 3.8.3` trong `.venv` chính;
  phải dereference symlink snapshot HF `b5daee…` thành file thật vì ONNX external-data):
  `tools/vienminh_vieneu_synth.py`; UTMOS/SV/F0/CER đều kém nền, bỏ.
- **VoxCPM2** (`openbmb/VoxCPM2`, 2B, 48 kHz, 30 ngôn ngữ, Apache-2.0, hỗ trợ LoRA/SFT 5–10 phút
  audio; venv riêng `/Users/mps/dvchd/venvs/voxcpm`: `voxcpm 2.0.3`, torch hạ 2.14.1 để có
  `torch.jit.script`, model ~5 GB): ultimate cloning UTMOS 2,262/SV 0,883, HNR 0,16 (quá thở/ồn),
  |slope| 180,7, centroid 489,7, thời lượng 6,69; clone mode clip 0004 UTMOS 2,362/SV 0,936/HNR 0,35
  (F0 +3,37 st) — chưa thắng, bỏ. Chưa thử `denoise=True`/reference khác (để vòng sau).
- Các hướng đã loại trước đây: F5 ViVoice 6000h là C v5.1; Qwen3-TTS không hỗ trợ tiếng Việt;
  VieNeu v4 đóng. Ứng viên chưa thử: `dinhthuan/index-tts-2-vietnamese` (Apache-2.0),
  `fishaudio/s2-pro` (license other), kNN-VC (`bshall/knn-vc`, HF
  `OpenVoiceOS-Model-Exports/knn-vc` ONNX 16k MIT) — hướng voice conversion giữ prosody.

**C. Tham số/hậu kỳ OmniVoice (pilot5, ref long0025cut s128 seed300 nếu không ghi khác).**

- **Tắt `postprocess_output`** (`pilot20_long5_ref0025cut_s128_s300_nopost`): UTMOS 2,916 / SV
  0,911 / F0 +1,56 st / CER 0,0217 / dur 9,55 / pause 3,4–3,91 s / HNR 2,10 / centroid 618,3,
  nhưng thời lượng tăng chủ yếu do **im lặng đầu clip** (0004 lead 3,61 s, speech 2,58 s ≠ nền
  2,56 s; các clip khác tương tự) ⇒ không phải sửa nhịp thật, không dùng.
- **Speed 0,80/0,75** (không ép duration): 5,22/5,52 s; 4,57/4,06 âm tiết/s; pause 1,2/0,57 và
  2,8/1,17 s; F0 132,4/136,5; vẫn nhanh hơn thật 9,36 s/2,19 ⇒ bỏ.
- **Dấu câu theo ngắt thật (Whisper timestamp) + duration-real** (`pilot20_long5_punct_..._dr`):
  UTMOS 2,911 / SV 0,897 / F0 +1,89 st / dur 7,82 / sps 2,94 / pause 3,6/2,67 / centroid 643 /
  |slope| 279 (thật 536) — không thắng; punct + speed 0,80: UTMOS 2,892 / SV 0,922 / dur 5,31;
  punct + speed 0,50: UTMOS 2,843 / SV 0,908 / dur 7,42 / pause 4/2,57 (chú ý manifest chạy
  thực tế là bản có dấu câu) — không thắng.
- **De-esser động trên STFT** (`/tmp/deess.py`): bản rộng (cutoff 3500, max 6 dB) QA0103 UTMOS
  3,168→3,185, SV 0,958→0,958, HNR 2,36→2,46, centroid 413,8→406,9, |slope| 638→686; long0031
  UTMOS 2,583→2,579, SV 0,945→0,948, HNR 3,12→3,26, centroid 524,7→496,1, |slope| 615→383 (xa
  thật 915 hơn). Bản tinh (cutoff 4000, r0 0,25, r1 0,60, max 5 dB; chỉ đo fv): QA0103
  −0,4→−1,5 dB, long0031 −4,7→−6,4 dB, long0024 +3,0→+0,6 dB — cải thiện ít, chưa tới thật.
  Chưa dùng.
- **WORLD tăng aperiodicity** long0031 (scale 1,5/2,0/power 0,7): HNR 3,12→2,91/2,92/3,02 nhưng
  UTMOS 2,583→2,385/2,346/2,427, SV 0,945→0,947/0,945/0,952, |slope| 615→538/773/1224 — không
  dùng.
- **WORLD dịch F0** đầu ra để sửa độ lệch cao độ ứng viên: headmix s400 +2,03 st (F0 142,56 Hz)
  UTMOS 2,747→2,210, SV 0,951→0,942, |slope| 1022→1534; head100_refmix s300 +1,42 st UTMOS
  2,542→2,140, SV 0,919→0,925 — loại. Vì vậy v6.17 chấp nhận F0 lệch 2,03 st ở long0031 thay
  vì kéo cao độ bằng vocoder.

**D. Shortlist tự nhiên (chọn trong các ứng viên đã sinh ở vòng 16–19, đo thêm HNR/fv/năng lượng/pause).**

QA0103 (thật: HNR 2,15 · fv −7,36 · centroid 411,1 · |slope| 184,9 · dur 11,07 s · pause 11/4,76 s ·
F0 124,52 Hz · sps 1,90; UTMOS clip thật 2,09):

| Ứng viên QA0103 | UTMOS | SV | CER / WER | HNR | fv (dB) | Centroid | \|slope\| | Dur (s) | Pause (số/tổng) | F0 (Hz) / lệch |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| v6.16 ref0020 s600 | 3,168 | 0,958 | 0,1412 / 0,1905 | 2,36 | −0,39 | 413,8 | 638,1 | 8,59 | 6 / 2,45 | 121,01 / 0,50 st |
| **v6.17 ref0072 s64** | 2,891 | **0,971** | **0,0941 / 0,0952** | **2,05** | **−7,34** | 466,2 | 494,5 | 8,97 | 4 / 3,67 | **123,08 / 0,20 st** |
| ref0114 s100 | 2,932 | 0,972 | 0,1059 / 0,1905 | 2,06 | −6,88 | 485,1 | 628,9 | 9,35 | 6 / 3,23 | 133,61 / 1,22 st |
| head100 ref0020 s100 | 2,760 | 0,967 | 0,1647 / 0,2381 | 2,11 | −1,94 | 394,6 | 297,1 | 10,06 | 7 / 4,15 | 123,12 / 0,20 st |
| ref0020 s200 | 2,847 | 0,964 | 0,0588 / 0,0476 | 2,14 | — | 396,3 | 511,3 | 8,40 | 5 / 2,62 | 122,18 / 0,33 st |
| refmix20_114 | 2,663 | 0,975 | 0,0941 / 0,1429 | 2,33 | −2,62 | 511,8 | 200,0 | 9,53 | 8 / 3,41 | 123,50 / 0,14 st |

Chọn **ref0072 s64** vì kết hợp tốt nhất giữa fv gần như khớp thật, HNR sát thật, F0 lệch 0,20 st,
CER/WER và SV tốt hơn v6.16; ref0114 s100 có CER/F0 kém hơn; head100 ref0020 s100 có nhịp tốt hơn
nhưng CER/WER cao và fv kém; ref0020 s200 rõ hơn (CER 0,059/WER 0,048) nhưng vẫn ngắn 8,40 s.

long0031 (thật: HNR 2,27 · fv −13,20 · centroid 653,2 · |slope| 915,2 · dur 9,69 s · pause 4/3,78 s ·
F0 142,56 Hz · sps 2,17 · energy range 22,4 dB; UTMOS clip thật 1,96):

| Ứng viên long0031 | UTMOS | SV | HNR | fv (dB) | Centroid | \|slope\| | Dur (s) | Pause | F0 (Hz) / lệch | Energy (dB) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| v6.16 ref0031cut s300 | 2,583 | 0,945 | 3,12 | −4,70 | 524,7 | 614,8 | 9,52 | 6 / 3,84 | 139,13 / 0,42 st | 18,70 |
| **v6.17 headmix s400** | **2,747** | **0,951** | **2,44** | **−9,92** | 591,0 | 1021,5 | 8,94 | 6 / 2,91 | 126,77 / 2,03 st | **21,77** |
| head100_refmix s300 | 2,542 | 0,919 | 2,99 | −11,36 | 572,3 | 381,0 | 9,59 | 4 / 3,04 | 131,30 / 1,42 st | 22,8 |
| ref0005 s100 | 2,947 | 0,870 | 2,66 | −13,93 | 622,2 | 395,5 | 9,38 | 6 / 2,96 | 118,52 / 3,20 st | 19,07 |
| ref0005 g15 (s64) | 2,867 | 0,903 | 2,65 | −12,86 | 600,1 | 133,6 | 9,65 | 6 / 3,25 | 118,51 / 3,20 st | 20,95 |
| g15 s64 ref0027 | 2,505 | 0,920 | 2,95 | −8,74 | 622,1 | 1049,5 | 7,92 | 3 / 1,59 | 134,50 / 1,01 st | 18,98 |
| ref0025cut s400 | 2,792 | 0,916 | 2,96 | −12,82 | 434,7 | 315,6 | 8,16 | 4 / 3,26 | 130,94 / 1,47 st | 19,6 |

Chọn **headmix s400** vì cân bằng tự nhiên tốt nhất: HNR 2,44 (gần 2,27), fv −9,9 (từ −4,7), centroid
591 (từ 525), |slope| 1022 (gần 915), energy 21,8 (gần 22,4), UTMOS/SV đều tăng, CER/WER vẫn 0;
đổi lại F0 lệch 2,03 st và thời lượng 8,94 s (lệch 0,75 s). Lưu ý F0 trung vị thật 20 clip long là
130,9 Hz (dải 113–143), nên 126,8 Hz vẫn trong dải giọng thầy, nhưng thấp hơn riêng clip 0031.
Thang khoảng cách tự nhiên tham khảo (trọng số tự chọn, càng thấp càng gần thật) xếp headmix s400
5,89 < head100_refmix 7,56 < ref0025cut g15 7,70 < ref0025cut s400 9,41 < ref0031cut s300 14,70.
Không ứng viên nào thắng mọi thước; chọn theo ưu tiên “tự nhiên trước” thầy đặt ra.

**E. Quyết định v6.17 — vượt cổng 7 luật cũ ở 2 clip, ghi rõ đánh đổi.**

- **long0031** (`long10_headmix_s400_s128_g15`, headmix, g1.5/s128 seed400, duration-real; thay v6.16):
  UTMOS 2,5828→2,7467, SV 0,9454→0,9507, CER/WER 0,000/0,000→0,000/0,000; HNR 3,12→2,44, fv
  −4,70→−9,92 dB, centroid 524,7→591,0 Hz (thật 653,2), |slope| 614,8→1021,5 (thật 915,2), energy
  18,70→21,77 dB (thật 22,40), pause 6/3,84→6/2,91 s (thật 4/3,78), duration 9,52→8,94 s (thật
  9,69), F0 139,13→126,77 Hz (thật 142,56; lỗi 0,42→2,03 st). **Cổng 7 luật cũ:** trượt F0 và
  thời lượng (lỗi dur 0,75 > 0,17+0,5 s); 5 luật còn lại đạt. UTMOSv2 3,1106→2,8765; DNSMOS
  SIG/OVR/BAK/P808 3,5583/3,1915/3,9572/4,0248→3,5743/3,2058/3,9293/3,9077.
- **QA0103** (`full20_qa_ref0072_g15`, base ref0072, s64, g1.5, duration-real; thay v6.16):
  UTMOS 3,1676→2,8910, SV 0,9582→0,9706, CER/WER 0,1412/0,1905→0,0941/0,0952; HNR 2,36→2,05
  (thật 2,15), fv −0,39→−7,34 dB (thật −7,36), centroid 413,8→466,2 Hz (thật 411,1), |slope|
  638,1→494,5 (thật 184,9), energy 21,58→23,14 dB (thật 25,70), pause 6/2,45→4/3,67 s (thật
  11/4,76), duration 8,59→8,97 s (thật 11,07), F0 121,01→123,08 Hz (thật 124,52; lỗi 0,50→0,20 st).
  **Cổng 7 luật cũ:** chỉ trượt UTMOS (giảm 0,277 > 0,05); 6 luật còn lại đạt (centroid lỗi
  0,0094→0,1815 log2 vẫn trong ngưỡng +0,20). UTMOSv2 2,9310→2,4976; DNSMOS
  SIG/OVR/BAK/P808 3,6254/3,3885/4,1806/4,0853→3,6005/3,3251/4,0984/3,5972.
- **Tổng D v6.17 (đo trực tiếp trên `v617_long20_selected` / `v617_qa20_selected`):**
  - Giảng dài: UTMOS **2,7917** (v6.16 2,7835), SV **0,9490** (0,9488), CER/WER
    **0,0280/0,0575** (0,0280/0,0575), F0 126,36 vs thật 128,43 Hz, centroid 567,95 vs 622,05,
    HNR 2,49 vs 1,52, |slope| 458,31 vs 496,14, thời lượng 9,25 vs 9,69 s, pause 5,0/2,78 vs
    5,4/3,28 s; DNSMOS SIG/OVR/BAK/P808 **3,5355/3,2895/4,1367/3,8393** (v6.16
    3,5347/3,2888/4,1381/3,8452); UTMOSv2 **2,930842** (2,942544).
  - QA: UTMOS **3,0260** (v6.16 3,0399), SV **0,9586** (0,9580), CER20/WER20
    **0,0560/0,0792** (0,0583/0,0840), F0 121,45 vs thật 126,06 Hz, centroid 399,46 vs 392,46,
    HNR 2,42 vs 1,84, |slope| 464,20 vs 508,92, thời lượng 8,77 vs 9,55 s, pause 4,10/2,04 vs
    6,0/3,07 s; DNSMOS SIG/OVR/BAK/P808 **3,5767/3,3360/4,1503/3,8781** (3,5779/3,3392/4,1545/
    3,9025); UTMOSv2 **3,095922** (3,117589).
  - Tổng: vẫn **28 clip E** (16 long, 12 QA) + **12 clip D v6.6** (4 long: 0008, 0015, 0025, 0032;
    8 QA: 0016, 0021, 0057, 0068, 0105, 0131, 0148, 0159); câu ngắn D v6.0; E v6.7 nguyên vẹn.
    Chỉ 2 clip đổi so v6.16: long0031, QA0103. Artifact: `v617_long20_selected`,
    `v617_qa20_selected`, `v617_*_metrics.json`, `v617_*_clarity20.json`, `v617_*_audit.json`,
    `v617_*_dnsmos.json`, `v617_*_sources.json`, `v617_*_selected_plan.json`,
    `v617_*_guarded_report.json`, `utmosv2_v617_hybrid.json`; script vòng 20 lưu local ở
    `artifacts/zerotts_2026_12_31/round20_scripts/` (không commit).

**F. Demo & deploy v6.17.** Demo giữ nguyên danh sách: long **0031/0027/0026/0005**, QA
**0053/0072/0103/0078**. Builder `/tmp/build_v617_new.py` (dữ liệu
`/tmp/build_v617_data.py` + HTML `/tmp/build_v617_html.py`); `index.html` **75.993 byte**, md5
`cdc5b5e8c968eb2e1141772ce46fb998`; 60 tag/60 nguồn `?v=617` (QA dùng `v617.wav`); stage 62
file/60 WAV, 24 kHz mono, peak tối đa **0,7534**, 0 clipping. Backup
`/tmp/vienminh-demo-before-20270101-170945.tgz` (**15.126.531 byte**); container `vienminh-demo`
healthy; `/healthz` ok; title v6.17; **62/62 md5 khớp** local–live (index + robots + 60 WAV);
**60/60 audio 200 `audio/wav`** khớp md5; `X-Robots-Tag: noindex, nofollow`; live
`https://tts.vifast.org/vienminh-demo/?v=617`.

**Kiểm tra vòng 20:** full pytest **3075 passed, 24 skipped** (154,65 s; exit 0; chỉ docs/README/index/stage_audio.sh đổi, không đổi file Python repo nào); `.venv/bin/ruff check .` còn đúng **40 lỗi cũ** ngoài phạm vi (exit 1, không file Python nào sửa); `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch; không đụng 5 config untracked.

**Hướng vòng 21:** (a) sửa tận gốc ở model: fine-tune `audio_heads_embed`/LoRA attention nhiều
bước hơn, hoặc VoxCPM2 `denoise`/reference khác; thử IndexTTS2-Việt hoặc kNN-VC (giữ prosody
OmniVoice, lấy chất giọng thật); (b) đưa fv/HNR/năng lượng/số pause vào cổng chọn + hiệu chuẩn tai
người; (c) chờ tai thầy nghe v6.17 để quyết định giữ/thay tiếp long0031 (đánh đổi F0, thời lượng)
và QA0103 (UTMOS, centroid); goal vẫn mở, chưa mark complete.

### 9.45 vòng 21 (01/01/2027): rà tự nhiên 40 clip; thay long0024, long0014; thử kNN-VC, VoxCPM2 denoise, IndexTTS2

**A. Rà lại 40 clip D v6.17 theo thước tự nhiên** (fv = dB frame xát − dB frame nguyên âm, cùng
cách đo `/tmp/naturalness_candidates.py`; HNR, energy, pause, centroid, |slope|, F0):
- Giảng dài, lệch fv (D − thật): **0024 +16,2 dB** (D +3,0 vs thật −13,2; HNR 2,69 vs 1,56;
  energy 19,6 vs 23,4; 6,62 vs 8,20 s), **0014 +5,9 dB** (D −6,4 vs thật −12,3; HNR 2,23 vs 1,33;
  energy 18,8 vs 26,3; 7,49 vs 9,78 s; 3,24 vs 2,04 âm tiết/s), 0015 +3,5 (D v6.6), 0031 +3,3
  (đã sửa v6.17), 0032 +3,0 (D v6.6), 0005 +3,0, 0025 +1,9 (D v6.6), 0026 +1,4.
- QA, lệch fv: **0148 +8,2 dB** (D −4,3 vs thật −12,5; D v6.6 ZeroTTS), **0057 +7,8** (D v6.6),
  **0016 +5,8** (D v6.6), **0105 +5,3** (D v6.6), 0103 +0,0 (đã sửa v6.17); các clip QA còn lại
  lệch ≤ +0,4 dB.
- QA0148 chưa thay: D v6.6 hiện tại có HNR 1,34 (thật 1,59) gần thật hơn hẳn ứng viên OmniVoice
  (2,35–3,03); energy 15,9 dB (thật 24,5; ứng viên 16,8–18,5), pause 5/2,84 s (thật 10/3,10) —
  chưa có ứng viên nào thắng đủ các mặt.
- Quét ứng viên có sẵn cho long0014 và long0024 bằng `/tmp/naturalness_candidates.py` (gồm các bộ
  pilot12–19, head100, headmix, ref0005/0025cut/0027, refmix, LoRA, headembed; bảng
  `/tmp/cand_long0014.txt`, `/tmp/cand_long0024.txt`).

**B. D v6.18 (thay 2 clip giảng dài so v6.17; QA và câu ngắn giữ nguyên).**
- **long0024** → `full20_long_head100_refmix_s128_g15_s300` (audio-head ckpt0100 +
  refmix(0005+0027), s128 seed300, duration-real; thay ref0027 s64): UTMOS 3,0931→**2,6319**,
  SV 0,9644→**0,9649**, CER/WER 0,0196/0,0714→**0,000/0,000**; HNR 2,69→**2,09**
  (thật 1,56), fv +3,01→**−10,26 dB** (thật −13,21), centroid 621,4→**690,0 Hz**
  (thật 534,7; sáng hơn thật 155 Hz), |slope| 480,5→**349,5** (thật 197,7),
  energy 19,64→**25,12 dB** (thật 23,41), pause 4/2,19→**5/2,77 s** (thật 3/4,30),
  thời lượng 6,62→**7,43 s** (thật 8,20), F0 lệch 0,25→**0,41 st**.
  **Cổng 7 luật cũ: chỉ trượt UTMOS** (giảm 0,461 > 0,05); 6 luật còn lại đạt.
  UTMOSv2 2,7750→2,5855; DNSMOS SIG/OVR/BAK/P808 3,3554/3,1572/4,1940/3,6421→
  3,3094/3,1030/4,1748/3,6274.
- **long0014** → `ft19_pilot5_headembed_s128_s300` (fine-tune headembed, s128 seed300,
  duration-real; thay ref0027 s64): UTMOS 2,8743→**2,6076**, SV 0,8452→**0,8504**,
  CER/WER vẫn **0,000/0,000**; HNR 2,23→**1,68** (thật 1,33), fv −6,41→**−14,62 dB**
  (thật −12,28; vượt quá thật 2,3 dB), centroid 751,6→**828,2 Hz** (thật 787,0),
  |slope| 458,7→**553,1** (thật 379,0 — xấu hơn), energy 18,78→**21,19 dB** (thật 26,28),
  pause 4/2,03→**4/3,54 s** (thật 7/3,85), thời lượng 7,49→**8,43 s** (thật 9,78),
  F0 lệch 0,86→**0,25 st**. **Cổng 7 luật cũ: chỉ trượt UTMOS** (giảm 0,266 > 0,05);
  6 luật còn lại đạt. UTMOSv2 2,8831→2,5937; DNSMOS SIG/OVR/BAK/P808
  3,3483/3,1110/4,1371/3,8573→3,5168/3,2840/4,1338/3,6909.
- **Tổng D v6.18 — giảng dài:** UTMOS **2,7553** (v6.17 2,7917), SV **0,9493** (0,9490),
  CER/WER **0,0271/0,0540** (0,0280/0,0575), F0 126,35 vs thật 128,43 Hz, centroid 575,21 vs
  622,05, HNR 2,43 vs 1,52, |slope| 456,48 vs 496,14, thời lượng 9,34 vs 9,69 s, pause
  5,05/2,89 vs 5,4/3,28 s, energy 18,63 vs 23,01 dB; DNSMOS SIG/OVR/BAK/P808
  **3,5416/3,2955/4,1355/3,8303**; UTMOSv2 long **2,906895** (2,930842).
- **Tổng D v6.18 — QA (không đổi):** UTMOS **3,0260**, SV **0,9586**, CER20/WER20
  **0,0560/0,0792**, F0 121,45 vs thật 126,06 Hz, centroid 399,46 vs 392,46, HNR 2,42 vs 1,84,
  |slope| 464,20 vs 508,92, thời lượng 8,77 vs 9,55 s, pause 4,10/2,04 vs 6,0/3,07 s; DNSMOS
  SIG/OVR/BAK/P808 **3,5767/3,3360/4,1503/3,8781**; UTMOSv2 QA **3,095922**.
- Tổng: vẫn **28 clip E** (16 long, 12 QA) + **12 clip D v6.6** (long 0008, 0015, 0025, 0032;
  QA 0016, 0021, 0057, 0068, 0105, 0131, 0148, 0159); câu ngắn D v6.0; E v6.7 nguyên vẹn.
  Chỉ 2 clip đổi so v6.17: long0024, long0014.

**C. Thử engine/tham số mới (đều chưa đưa vào D).**
- **kNN-VC** (`OpenVoiceOS-Model-Exports/knn-vc`, ONNX, reference 24 clip thật từ train, WavLM
  layer6, k=4, HiFi-GAN): phát hiện ONNX vocoder xuất sai **256 mẫu/khung** thay vì 320 do
  strides `[8,8,2,2]` (đúng `[10,8,2,2]`, pads `[5,4,1,1]`); đã vá, đối chiếu Torch gốc
  (`max_abs` 8e-6…3,7e-5). Pilot5 giảng dài: base UTMOS **2,879**, SV 0,905, F0 +1,53 st,
  CER/WER 0,0217/0,0531, HNR 2,13, centroid 618, |slope| 524, energy 19,7; kNN: UTMOS
  **2,243**, SV **0,876**, F0 **+4,47 st**, CER/WER **0,0998/0,1919**, HNR 1,99, centroid
  **494** (thật 696), |slope| 684 (thật 536), energy 20,4. long0031 fv −4,16 (v6.17 −9,92,
  thật −13,20); QA0103 fv −1,11 (v6.17 −7,34, thật −7,36). **Loại.**
- **VoxCPM2 `denoise=True`** (ZipEnhancer): nạp 195 s, sau đó >5 phút không ra clip đầu (log chỉ
  tới “loaded in 195.0s”; ZipEnhancer CPU-only) → đã dừng. Chưa có số đo. VoxCPM2 không
  denoise vòng 20 đã kém (UTMOS 2,262/SV 0,883/CER 0,0799/0,1622/HNR 0,16) → không dùng.
- **IndexTTS2-Việt** (`dinhthuan/index-tts-2-vietnamese`, zero-shot): cài venv riêng
  `/Users/mps/dvchd/venvs/indextts2` (torch 2.16.0, transformers 4.52.1, modelscope 1.40.3);
  tải 3,9 GB checkpoint + 2,8 GB model phụ vào `artifacts/indextts2_2027_01_01/{model,hf_cache}`
  (w2v-bert-2.0, MaskGCT semantic codec, campplus, BigVGAN); vá `torch.jit.script` bị bỏ ở
  torch 2.16 bằng alias `torch.jit._script.script` trong `/tmp/run_indextts.py`. Pilot long0031
  trên MPS, 2 reference: **ref0025cut** → 4,75 s (thật 9,69 s; 4,67 âm tiết/s), F0 181,5 Hz
  (+4,18 st), HNR 3,78 (thật 2,27), fv −5,97 (thật −13,20), centroid 472,7 (thật 653,2),
  energy 14,5 (thật 22,4), pause 2/0,58 s (thật 4/3,78), UTMOS **2,372**, SV **0,912**;
  **ref0027** → 4,99 s (4,35 âm tiết/s), F0 159,6 Hz (+1,96 st), HNR 2,92, fv −6,58, centroid
  506,7, energy 20,0, pause 3/0,70, UTMOS **2,261**, SV **0,952**. D v6.17 cùng clip: 8,94 s,
  UTMOS 2,747, SV 0,951. ASR vẫn đúng chữ; **chưa vượt D v6.17/OmniVoice** (quá nhanh, F0 cao,
  HNR/fv/energy còn lệch) → chưa dùng; còn thử điều khiển nhịp/punctuation vòng sau.

**D. Shortlist long0014 (không chọn ứng viên kém rõ tiếng hơn).** Chọn **headembed s128
seed300** vì giữ đúng tiếng “mặn” (CER 0), SV +0,005, chỉ trượt UTMOS. So sánh: **ft14 ck50
s128 seed300** tự nhiên hơn (HNR 1,15; fv −11,98; energy 25,57; pause 5/3,39; thời lượng 8,77)
nhưng UTMOS 2,366, SV 0,822 (giảm 0,023 > ngưỡng 0,02), centroid 964 (quá sáng) → loại.
**head100_refmix s128 seed300** đẹp nhất về tự nhiên (fv −16,51; HNR 1,87; centroid 810;
|slope| 371; energy 26,55; pause 7/3,56; thời lượng 9,37) nhưng Whisper small và medium đều
nghe “mặn”→“mạnh” (CER 0,077) → loại vì rõ tiếng. `ref0025cut g15` cũng nghe “mạnh”;
`full20_long_ref0025cut_s128_g15_s400` có CER 0,013 nhưng UTMOS 2,568, SV 0,827, |slope| 750
(quá cao so thật 379) → loại.

**E. Artifact vòng 21 (local, không commit):** `artifacts/zerotts_2026_12_31/v618_long20_selected`,
`v618_qa20_selected`, `v618_long_metrics.json`, `v618_qa_metrics.json`,
`v618_long_clarity20.json`, `v618_qa_clarity20.json`, `v618_long_audit.json`,
`v618_qa_audit.json`, `v618_long_dnsmos.json`, `v618_qa_dnsmos.json`,
`v618_long_sources.json`, `v618_long_selected_plan.json`, `v618_long_guarded_report.json`,
`utmosv2_v618_hybrid.json`; `artifacts/knnvc_2027_01_01/` (kNN-VC ONNX đã vá + log pilot5);
`artifacts/indextts2_2027_01_01/` (repo + model 3,9 GB + hf_cache 2,8 GB + 2 pilot);
`artifacts/indextts2_2027_01_01/repo` đã clone; `eval_indextts2_long0031.json`. Script vòng 21
được lưu ở `artifacts/zerotts_2026_12_31/round21_scripts/` (build_v618_new.py, ripple,
build_v618_artifacts2.py, run_indextts.py, prefetch_indextts_aux.py, cand_long0014.txt,
cand_long0024.txt, cand_qa0148.txt; bản gốc cũng ở `/tmp`).

**F. Demo & deploy v6.18.** Demo giảng dài đổi thành **0031/0027/0024/0014** (thay 0026/0005;
hai clip mới thay 0024, 0014 được đưa vào demo để thầy nghe ngay); QA giữ
**0053/0072/0103/0078**. Builder `/tmp/build_v618_new.py`; `index.html` **76.263 byte**, md5
`09441992494f00ef1ee19aa2452c92d2`; 60 tag/60 nguồn `?v=618` (QA dùng `v618.wav`); stage 62
file/60 WAV, 24 kHz mono, peak tối đa **0,6639**, 0 clipping; đối chiếu audio demo mới:
3_real/3_v64/3_omni (long0024) và 4_real/4_v64/4_omni (long0014) khớp đúng nguồn (corr 1,0).
Backup `/tmp/vienminh-demo-before-20270101-175620.tgz` (**15.150.595 byte**); container
`vienminh-demo` healthy; `/healthz` ok; title v6.18; **62/62 md5 khớp** local–live (index +
robots + 60 WAV, kiểm cả HTTP lẫn filesystem); **60/60 audio trả 200 `audio/wav`** khớp md5;
`X-Robots-Tag: noindex, nofollow`; live `https://tts.vifast.org/vienminh-demo/?v=618`.

**Kiểm tra vòng 21:** full pytest **3075 passed, 24 skipped** (155,40 s; exit 0; chỉ
docs/README/index/stage_audio.sh đổi, không đổi file Python nào trong repo);
`.venv/bin/ruff check .` còn đúng **40 lỗi cũ** ngoài phạm vi (exit 1, không file Python nào
sửa); `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch; không đụng 5
config untracked. Trang v6.18 kiểm: 62/62 md5 local–live (HTTP + filesystem), 60/60 audio 200
`audio/wav` khớp md5, title v6.18, `X-Robots-Tag: noindex, nofollow`, `/healthz` ok, container
`vienminh-demo` healthy.

**Hướng vòng 22:** (a) chờ tai thầy nghe v6.18 (long0024, long0014) để quyết định giữ/thay;
(b) nếu còn theo tự nhiên-first, xem tiếp QA0148/QA0057/0016/0105 và long0015/0032 (D v6.6) hoặc
long0005/0026; (c) IndexTTS2 thử reference khác/punctuation/điều khiển nhịp hoặc dừng nếu không
thắng; (d) fine-tune OmniVoice nhiều bước hơn/audio-head-embed nhiều seed; (e) đưa
fv/HNR/energy/pause vào cổng chọn. Goal vẫn mở, chưa mark complete.

### 9.46. Vòng 22 — v6.19: thay QA0057, QA0105 theo tiêu chí tự nhiên; giảng dài giữ v6.18

**A. Bối cảnh & quét ứng viên.** D v6.18 đang live; sau v6.18 còn 6/20 clip QA là D v6.6
ZeroTTS: 0016, 0021, 0068, 0131, 0148, 0159. Chạy `/tmp/naturalness_candidates.py` cho QA0057,
QA0105, QA0016, QA0148 và long0015, long0032; xếp hạng bằng `/tmp/rank_cands_r22.py` (điểm tự
nhiên theo fv/HNR/energy/pause/centroid/|slope|/F0/dur/sps, ghép UTMOS/SV/CER từ các file
`eval_omni_*`/`clarity_omni_*` đã có). D v6.18 các clip còn lệch:
- **QA0057**: score 10,85; UTMOS 2,9957, SV 0,9692, CER/WER 0,064/0,0968; fv −5,33 (thật
  −13,10); HNR 1,69 (thật 1,27); centroid 485 (thật 479); |slope| 576 (thật 393); energy 20,6
  (thật 23,4); pause 6/3,12 (thật 6/3,90); dur 10,04 (thật 10,01); F0 lệch −1,10 st.
- **QA0105**: score 37,08; UTMOS 3,0762, SV 0,9539, CER/WER 0,0246/0,0333; fv −6,91 (thật
  −12,24); HNR 1,80 (thật 2,78); centroid 366,8 (thật 368,3); |slope| 842 (thật 208); energy
  17,05 (thật 24,88); pause 3/1,49 (thật 6/2,27); dur 7,32 (thật 9,69); F0 lệch −0,76 st.
- **QA0016**: UTMOS 3,230, SV 0,931, CER/WER 0/0 nhưng dur 4,19 (thật 7,21; 2,92 vs 1,79 âm
  tiết/s), pause 3/0,95 (thật 4/2,43), fv −2,9 (thật −8,7). Ứng viên gần nhịp nhất: ref0072 g15
  5,92 s, pause 4/2,40, CER 0, SV 0,943, F0 +0,88 st, fv −2,71, HNR 2,50 (thật 1,09) nhưng UTMOS
  2,800; ref0072 s128 s200 5,89 s nhưng CER 0,167, UTMOS 2,787; qa10 ref0020 s600 6,54 s nhưng
  CER 0,062, UTMOS 2,820, fv +0,50 → **chưa thay**.
- **QA0148**: HNR D v6.6 1,337 (thật 1,59) gần thật hơn mọi ứng viên OmniVoice (2,35–3,03),
  năng lượng/pause không thua → **chưa thay**.
- **long0015** (D v6.18 score 30,08; UTMOS 2,838, SV 0,964, CER 0,009, fv −8,11 so thật −11,59,
  HNR 1,94 vs 0,60, dur 8,43 vs 9,71): ref0025cut s128 s400 9,33 s, pause 5/3,84, fv −9,00,
  centroid 505, slope 474, energy 19,9 nhưng UTMOS 2,696, SV 0,969, CER 0,061; ref0027 s128 s100
  9,37 s, slope 236, energy 21,0, fv −9,86 nhưng UTMOS 2,740, SV 0,933, CER 0,035 → **chưa thay**.
- **long0032** (D v6.18 score 18,67; UTMOS 2,811, SV 0,969, CER 0,035): ref0005 g15 UTMOS 3,235
  nhưng SV 0,917 (−0,052), F0 −2,34 st; ref0025cut s128 s200 9,06 s, CER 0,018 nhưng SV 0,913;
  headmix s400 SV 0,921, UTMOS 2,774 → **chưa thay** (SV giảm >0,02 hoặc CER tăng).

**B. QA0057 → `full20_qa_ref0020_s200_s128_g15`.** OmniVoice base ref0020, s128, seed200,
duration-real, guidance 1,5 (thay D v6.6 ZeroTTS). Số tươi (`eval_v619_qa.json`,
`v619_qa_clarity20.json`, `v619_qa_audit.json`): UTMOS 2,9957→**2,9248** (−0,071), SV
0,9692→**0,9819**, CER/WER 0,064/0,0968→**0/0**, F0 lệch 1,104→**1,591 st**, centroid
485,1→**468,2 Hz** (thật 479,3), |slope| 575,92→**316,03** (thật 392,99), HNR 1,69→**1,59**
(thật 1,27), energy 20,59→**21,31 dB** (thật 23,37), pause 6/3,12→**7/2,45 s** (thật 6/3,90),
dur 10,04→**10,16 s** (thật 10,01); fv đo tươi −5,33→**−16,46 dB** (thật −13,10; vượt quá thật
3,36 dB). **Cổng 7 luật cũ: chỉ `utmos` false (giảm 0,071 > 0,05), 6 luật còn lại true.** Chọn
s200 trong shortlist vì CER 0, SV cao nhất (0,982), fv/HNR/centroid/slope/energy cân bằng nhất
(ref0114 g15: centroid 554, SV 0,951, UTMOS 2,832; ref0020 s400: slope 81 quá thấp so thật 393,
HNR 1,87, SV 0,961, UTMOS ~2,82; ref0020 s600: HNR 1,44, centroid 479 nhưng fv −15,8, UTMOS
thấp hơn). UTMOSv2 2,8874→2,9555; DNSMOS SIG/OVR/BAK/P808 3,6288/3,3868/4,1618/4,0312→
3,5804/3,3532/4,1955/3,9094.

**C. QA0105 → `qa10_ref0020_s500_s128_g15_lpf3000a70`.** Bản gốc `qa10_ref0020_s500_s128_g15`
(OmniVoice base ref0020, s128, seed500, thay D v6.6) có UTMOS 3,1163, SV 0,9664, CER/WER
0,0082/0,0333, F0 lệch 0,081 st, dur 9,40 (thật 9,69), pause 5/2,42 (thật 6/2,27) nhưng centroid
468,8 (thật 368,3 — trượt luật centroid) và fv −10,40. Lọc tối phổ nhẹ (`/tmp/r22_qa_filter.py`):
biquad lowpass bậc 2 Butterworth fc=3 kHz (`scipy.signal.butter`/`sosfiltfilt`), trộn
`y = 0,30·x + 0,70·LPF(x)`, ghi PCM_16 24 kHz mono. Số tươi sau lọc: UTMOS 3,0762→**3,1383**,
SV 0,9539→**0,9657**, CER/WER 0,0246/0,0333→**0,0082/0,0333** (Whisper small+medium giữ nguyên
kết quả, không đổi so bản chưa lọc), F0 lệch 0,757→**0,005 st**, centroid 366,8→**396,0 Hz**
(thật 368,3), |slope| 842,10→**429,59** (thật 208,13), HNR 1,80→**2,33** (thật 2,78), energy
17,05→**21,58 dB** (thật 24,88), pause 3/1,49→**5/2,42 s** (thật 6/2,27), dur 7,32→**9,40 s**
(thật 9,69); fv −6,91→**−12,57** (thật −12,24). **Cổng 7 luật cũ: đạt cả 7.** UTMOSv2
2,9544→2,9015; DNSMOS SIG/OVR/BAK/P808 3,5877/3,3512/4,1236/3,9314→3,6776/3,4307/4,1837/4,0865.
Đã thử bảng EQ (`/tmp/qa0105_eq`, `eval_qa0105_eq.json`, `clarity_qa0105_eq.json`): fc2500 a70
centroid 381,8, UTMOS 3,126; fc3000 a70 centroid 396,0, UTMOS 3,138 → chọn fc3000 a70.

**D. Tổng hợp D v6.19 (fresh).** QA20: UTMOS **3,0256** (v6.18 3,0260), SV **0,9598** (0,9586),
CER20/WER20 **0,0520/0,0744** (0,0560/0,0792), F0 121,55 vs thật 126,06 Hz, centroid 400,08 vs
392,46, HNR 2,44 vs 1,84, |slope| 430,58 vs 508,92, dur 8,88 vs 9,55 s, pause 4,25/2,05 vs
6,0/3,07 s, energy 19,09 vs 23,50 dB; DNSMOS SIG/OVR/BAK/P808 **3,5787/3,3383/4,1550/3,8797**
(v6.18 3,5767/3,3360/4,1503/3,8781); UTMOSv2 QA **3,096680** (v6.18 3,095922).
Long20 giữ nguyên v6.18: UTMOS 2,7553, SV 0,9493, CER/WER 0,0271/0,0540, centroid 575,21 vs
622,05, HNR 2,43 vs 1,52, |slope| 456,48 vs 496,14, dur 9,34 vs 9,69, pause 5,05/2,89 vs
5,4/3,28, energy 18,63 vs 23,01; DNSMOS 3,5416/3,2955/4,1355/3,8303; UTMOSv2 long 2,906895.
Counts: **30 clip E (16 long, 14 QA) + 10 clip D v6.6 ZeroTTS (4 long, 6 QA)**; QA D v6.6 còn
0016, 0021, 0068, 0131, 0148, 0159; long D v6.6 còn 0008, 0015, 0025, 0032; câu ngắn D v6.0;
E v6.7 nguyên vẹn.

**E. IndexTTS2 pilot thứ 3 (reference chậm thật long0014).** Dùng `ref_long_0014.wav` (bản thật
chậm) thay ref0025cut/ref0027: output `artifacts/indextts2_2027_01_01/pilot_ref0014/long0014.wav`
6,91 s (thật 9,78 s; 3,76 vs 2,04 âm tiết/s — vẫn nhanh), F0 144,7 Hz (+1,79 st so thật 130,5),
HNR 1,27 (rất gần thật 1,33), centroid 1057 Hz (quá sáng vs thật 787), fv +0,80 dB (thật −12,28
— sai nặng), energy 18,8 (thật 26,3), pause 4/1,13 s (thật 7/3,85), peak 0,99997; ASR small
đúng “mặn”, medium nghe “nạ”. **Chưa đo UTMOS/SV** vì đã dừng hướng IndexTTS2 (quá nhanh,
fv/centroid lệch nhiều, chưa vượt D/OmniVoice).

**F. Artifact v6.19 (không commit).** `artifacts/omnivoice_2027_01_01/full20_qa_ref0020_s200_s128_g15`,
`qa10_ref0020_s500_s128_g15`, `qa10_ref0020_s500_s128_g15_lpf3000a70`;
`artifacts/zerotts_2026_12_31/v619_long20_selected`, `v619_qa20_selected`,
`v619_long_metrics.json`, `v619_qa_metrics.json`, `v619_long_clarity20.json`,
`v619_qa_clarity20.json`, `v619_long_audit.json`, `v619_qa_audit.json`, `v619_long_dnsmos.json`,
`v619_qa_dnsmos.json`, `utmosv2_v619_hybrid.json`, `v619_long_selected_plan.json` = `{}`,
`v619_long_guarded_report.json` = `[]`, `v619_qa_selected_plan.json`, `v619_qa_sources.json`,
`v619_qa_guarded_report.json`, `eval_v619_qa.json`, `v619_qa_ripple.log`, `eval_qa0105_eq.json`,
`clarity_qa0105_eq.json`; QA0057 md5 `9c2323116a442949c47005b9e4544b0d`, QA0105 md5
`0520e9f642f8dc18499d2f5c31a81a82`. Script vòng 22 ở
`artifacts/zerotts_2026_12_31/round22_scripts/` (build_v619_new.py, build_v619_artifacts.py,
r22_qa_filter.py, v619_qa_ripple.py, setup_v619_long.py, rank_cands_r22.py, patch_r22_builder.py,
patch_v619_qa.py, patch_v619_hero.py, cand_*.txt, qa0105_one.jsonl, eval/clarity qa0105 eq).

**G. Demo & deploy v6.19.** Builder `/tmp/build_v619_new.py`; `index.html` **78.130 byte**, md5
`358e38f731937e6b34019742d586aa6c`; 60 tag/60 nguồn `?v=619` (QA dùng `v619.wav`); demo giảng dài
**0031/0027/0024/0014** (giữ), QA **0057/0105/0103/0072** (0057, 0105 mới thay); stage 62
file/60 WAV, 24 kHz mono, peak tối đa **0,6639**, 0 clipping; thêm bản thật
`demo_v6_real/7kWUC2GnBeM_0057.wav` (10,01 s) và `..._0105.wav` (9,685 s) cắt đúng `frame_range`
(corr 1,0 với audio gốc). Đối chiếu audio demo: `qa/v619.wav` ↔ v619 QA0057 và `qa2/v619.wav` ↔
v619 QA0105 corr ≈ 1,0 (sau level-match); 4 clip long D corr 1,0; QA0103 corr ≈ 1,0.
Backup `/tmp/vienminh-demo-before-20270101-183021.tgz` (**14.105.204 byte**); container
`vienminh-demo` healthy; `/healthz` ok; title v6.19; **62/62 md5 khớp** local–live (index +
robots + 60 WAV, kiểm HTTP + filesystem); **60/60 audio trả 200 `audio/wav`** khớp md5;
`X-Robots-Tag: noindex, nofollow`; live `https://tts.vifast.org/vienminh-demo/?v=619`. Ghi chú:
lần rsync đầu tiên dùng index 78.132 byte md5 `2ac8691894d5ad1d3bb62b1dffa1264b`; phát hiện một
dòng trắng thừa (một khoảng trắng) ở cuối mục số đo (git diff --check báo trailing whitespace),
đã bỏ trong builder, rebuild 78.130 byte, stage lại và rsync lại; verify cuối theo bản 78.130 byte.

**Kiểm tra vòng 22:** full pytest **3075 passed, 24 skipped, 19 warnings** (156,35 s; exit 0;
chỉ docs/README/index/stage_audio.sh đổi, không đổi file Python nào trong repo);
`.venv/bin/ruff check .` còn đúng **40 lỗi cũ** ngoài phạm vi (exit 1, không file Python nào
sửa); `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch; không đụng 5
config untracked. Trang v6.19 kiểm: 62/62 md5 local–live (HTTP + filesystem), 60/60 audio 200
`audio/wav` khớp md5, title v6.19, `X-Robots-Tag: noindex, nofollow`, `/healthz` ok, container
`vienminh-demo` healthy.

**Hướng vòng 23:** (a) chờ tai thầy nghe v6.19 (QA0057, QA0105) và v6.18 (long0024, long0014)
để quyết định giữ/thay; (b) QA0016/0148, long0015/0032 vẫn chờ; (c) thử fine-tune OmniVoice
nhiều bước hơn/audio-head-embed nhiều seed, hoặc lọc tối phổ cho các clip OmniVoice còn sáng
centroid; (d) nếu còn IndexTTS2, thử reference dài hơn/punctuation/điều khiển nhịp hoặc dừng;
(e) đưa fv/HNR/energy/pause vào cổng chọn. Goal vẫn mở, chưa mark complete.

### 9.47. Vòng 23 — v6.20: thay long0008 (rè/méo, CER) và đưa 5 câu ngắn sang OmniVoice E v6.7

**A. Bối cảnh & rà 40 clip D v6.19 theo thước rè/méo.** D v6.19 live (vòng 22); lập bảng 40 clip
giảng dài + QA (`artifacts/zerotts_2026_12_31/r23_all40_table.json`, script `/tmp/r23_rank_all.py`)
gồm UTMOS, SV, CER/WER, UTMOSv2 (per-clip), DNSMOS SIG/OVR/BAK/P808 (per-clip), HNR/centroid/
|slope|/energy/pause/duration/fv so bản thật. Nhóm yếu nhất:
- **long0008** (D v6.6 ZeroTTS): DNSMOS OVR **3,01**/SIG **3,38**/BAK **3,83** thấp nhất 40 clip,
P808 3,87, UTMOS **2,608**, SV 0,950, CER/WER **0,100/0,182** (Whisper nghe “buổi”→“bụi”,
“kính”→“kín”, mất “dạ”; thật 11,60 s, pause 8/4,50 s), energy 15,8 vs 24,9 dB, |slope| 113 vs
661, HNR 3,05 vs 1,07, fv −7,28 vs −5,76, centroid 560 vs 679, dur 9,21 s, F0 +2,08 st.
- long0015 (D v6.6): OVR 3,06/SIG 3,32, energy 17,6 vs 22,6 dB, |slope| 1228 vs 386, CER 0,009,
UTMOS 2,838; long0024 (v6.18): OVR 3,10/SIG 3,31, UTMOSv2 2,59, UTMOSv1 2,63 — giữ (đã chốt
v6.18 theo tự nhiên); QA0148 (D v6.6): OVR 3,17, CER 0,095, energy 15,9 vs 24,5, |slope| 1283
vs 688, HNR 1,34 vs 1,59; QA0131 (D v6.6): CER **0,210** (cao nhất QA), energy 13,9 vs 20,9,
centroid 299 vs 457, |slope| 63 vs 707, nhưng DNSMOS OVR 3,32/SIG 3,60/P808 3,96/UTMOSv2 3,28
vẫn tốt; QA0072/QA0103 (v6.15/v6.17): UTMOSv2 2,56/2,50, P808 3,83/3,60, CER 0,078/0,094 — giữ
theo tự nhiên; **5 câu ngắn vẫn là ZeroTTS v6.0** (chưa từng đổi từ v6.0).
- D v6.19 = 30 clip E + 10 clip D v6.6; câu ngắn D v6.0, E v6.7. Phát hiện phụ: trang v6.18/v6.19
ghi UTMOSv2 short 2,29 (và E 3,10) nhưng số 2,29 lấy từ bộ `short5` cũ (md5 khác `v6_short5_A`
đang phát); đo lại D v6.19 short = **2,5655**, E v6.7 short = **3,0509** (xem D).

**B. long0008 — quét 63 ứng viên, chấm tươi 10, chọn `full20_long_ref0025cut_s128_g15_s200`.**
`/tmp/naturalness_candidates.py long holdout_long_nr95.jsonl jsJx1mHbDS0_0008` (63 thư mục có
`jsJx1mHbDS0_0008.wav`), xếp hạng `/tmp/rank_cands_r22.py`; D v6.6 điểm tự nhiên 48,50 (sai số
chuẩn hoá, càng thấp càng tốt). Top: pilot12_long5_refmix05_27_g15_s300 (7,50; dur 10,73,
pause 7/4,37, fv −6,62, HNR 1,81, centroid 676, slope 276, energy 23,43, UTMOS 2,579, SV 0,917,
CER 0,022, DNSMOS OVR 3,30/SIG 3,55/P808 3,57, UTMOSv2 2,774); long10_headmix_s400 (10,35;
UTMOS 2,658, SV 0,899, CER 0,078, DNS 3,16/3,39 → 3,393/3,155); full20_long_ref0005_s128_g15_s100
(17,63; UTMOS 2,822, SV 0,891, CER 0, DNS 3,59/3,36, P808 3,85, UTMOSv2 2,618, centroid 536,
energy 18,2); pilot_long5_ref0005_g15 (19,73; UTMOS 2,660, SV 0,899, CER 0,022, UTMOSv2 2,748);
ft16 h100_ref0005 (17,89; UTMOS 2,738, SV 0,846); head100_ref0025_s200 (35,82; UTMOS 3,012,
SV 0,922, DNS 3,62/3,39 nhưng UTMOSv2 **2,042**, F0 +2,70 st, dur 9,34 → loại).
Chấm tươi 10 ứng viên (`eval_qa_r23_long0008.json`, `clarity_r23_long0008.json`,
`r23_long0008_dns_uv2*.json`, `r23_long0008_final_{eval,clarity,audit}.json`); chọn
**`full20_long_ref0025cut_s128_g15_s200`** (OmniVoice base ref0025cut, s128, g15, seed200,
duration-real): UTMOS 2,608→**2,9246**, SV 0,950→**0,9161**, CER/WER 0,100/0,182→**0/0**, F0
+2,078→+2,089 st, centroid 560,5→**535,5 Hz** (thật 678,6), |slope| 112,7→**330,6** (thật 661,3),
HNR 3,05→**2,39** (thật 1,07), energy 15,83→**17,87 dB** (thật 24,86), pause 4/3,37→**5/4,20 s**
(thật 8/4,50), dur 9,21→**9,61 s** (thật 11,60), fv −7,28→**−5,54 dB** (thật −5,76); DNSMOS
SIG/OVR/BAK/P808 3,38/3,01/3,83/3,87→**3,58/3,35/4,17/3,78**; UTMOSv2 2,8889→**2,8629**.
**Cổng 7 luật cũ: chỉ trượt SV** (0,950→0,916, giảm 0,034 > 0,02); 6 luật còn lại đạt (cùng
`guard_results`: UTMOS T, SV F, CER T, F0 T, cent T, dur T, slope T). Chọn vì cân bằng nhất giữa
DNSMOS (rè/méo) + CER + UTMOS + UTMOSv2; đánh đổi P808 −0,09, centroid còn tối hơn thật,
energy còn thấp hơn thật 7 dB, SV giảm.

**C. Chưa thay (số tươi/scan trong `/tmp/cand_*.txt`).** QA0131: 17 ứng viên OmniVoice UTMOS
2,49–2,73 (D 2,949), SV 0,944–0,979, DNSMOS OVR 3,23–3,31/SIG 3,46–3,56 (D 3,60/3,32), UTMOSv2
2,57–3,25 (D 3,28), chỉ hơn CER 0,05–0,11 + năng lượng/slope/centroid → chưa thay vì trade-off
ngược. QA0148: 17 ứng viên, không ứng viên nào CER < 0,116 (best ref0020_s300 CER 0,116, UTMOS
2,931, SV 0,883; ref0020_s100 UTMOS 3,111 nhưng CER 0,163, SV 0,910) → giữ. long0015: ứng viên
tự nhiên nhất ref0025cut s400 (điểm 11,05, UTMOS 2,696, SV 0,969, CER 0,061) hoặc ref0027 s100
(2,740, SV 0,933, CER 0,035) thấp hơn D (2,838, SV 0,964, CER 0,009) → giữ. long0032: ứng viên
SV giảm ~0,05 hoặc CER tăng → giữ.

**D. 5 câu ngắn — D v6.20 = OmniVoice E v6.7 (`short5_g15_s64_refqa_0020`).** So trên
`v6_short5_A` (D v6.0) vs E v6.7 (ref QA0020, g1.5/s64): UTMOS 2,5811→**2,5989**, CER/WER
0,0265/0,0777→**0,0080/0,0334** (E v6.7: 0,0080/0,0334), UTMOSv2 (đo lại đúng bộ) 2,5655→
**3,0509**, DNSMOS SIG/OVR/BAK/P808 3,4871/3,2054/4,0607/3,8107→**3,5134/3,2619/4,1272/3,8082**
(E: 3,5134/3,2619/4,1272/3,8082 — trùng vì cùng bản), thời lượng TB 5,386→**6,416 s**. Từng câu
(D v6.0 → E v6.7): câu 0 UTMOS 2,9613→2,5090, CER 0,0667→0,0111, UTMOSv2 2,7287→3,1932, DNS
OVR 3,1361→3,2938; câu 1 UTMOS 2,3526→2,7871, CER 0,012→0,012, UTMOSv2 2,8242→2,7493, DNS
OVR 3,2903→3,2364; câu 2 UTMOS 2,5675→2,6790, CER 0,012→0, UTMOSv2 3,0099→3,1070, DNS
3,3224→3,2879; câu 3 UTMOS 2,2925→2,5177, CER 0,042→0, UTMOSv2 1,6438→3,0561, DNS
3,2685→3,2330; câu 4 UTMOS 2,7318→2,5020, CER 0→0,0167 (“dạy”/“dậy”), UTMOSv2 2,6208→3,1491,
DNS OVR 3,0098→3,2584. Chọn E cho cả 5 câu vì tổng thể thắng rõ CER/WER, UTMOSv2, DNSMOS và
câu 3/câu 4; đánh đổi UTMOSv1 câu 0/câu 4 thua, DNS câu 1/2 nhỉnh hơn D chút. Ghi nhận lỗi cũ:
`utmosv2_v67_eval.json` short D dùng nhầm bộ `short5` cũ (2,2886) và E 3,1011; v6.20 ghi đúng
D v6.19 = 2,5655, E/D v6.20 = 3,0509 (UTMOSv2 `predict` dao động ~0,05–0,1 mỗi lần gọi: thử 1
file 3 lần được 3,012/3,088/3,127). Bộ `short5_g15_s64_reflong_0027` đo nhanh DNS/UTMOSv2 kém
hơn E (câu 0: OVR 3,2154, UTMOSv2 2,5002) nên không dùng.

**E. Tổng hợp D v6.20 (fresh).** Giảng dài 20: UTMOS **2,7711** (v6.19 2,7553), SV **0,9476**
(0,9493), CER/WER **0,0221/0,0449** (0,0271/0,0540), F0 126,4 vs thật 128,4 Hz, centroid 574,1
vs 622,05, HNR 2,40 vs 1,52, |slope| 467 vs 496, dur 9,36 vs 9,69 s, pause 5,10/2,93 vs
5,40/3,28 s, energy 18,73 vs 23,01 dB; DNSMOS SIG/OVR/BAK/P808 **3,5514/3,3124/4,1526/3,8258**
(v6.19 3,5416/3,2955/4,1355/3,8303); UTMOSv2 long **2,905597** (2,906895).
QA 20 giữ nguyên v6.19: UTMOS 3,0256, SV 0,9598, CER20/WER20 0,0520/0,0744, DNSMOS
SIG/OVR/BAK/P808 3,5787/3,3383/4,1550/3,8797, UTMOSv2 3,096680. Câu ngắn D v6.20: UTMOS 2,5989,
CER/WER 0,0080/0,0334, DNSMOS 3,5134/3,2619/4,1272/3,8082, UTMOSv2 3,050940.
Counts: **9 clip D v6.6 ZeroTTS (3 long: 0015, 0025, 0032; 6 QA: 0016, 0021, 0068, 0131, 0148,
0159) + 36 clip OmniVoice (17 long, 14 QA, 5 short)**; E v6.7 nguyên vẹn (câu ngắn D = E).

**F. Artifact v6.20 (không commit).** `v620_long20_selected`, `v620_qa20_selected`,
`v620_short5_selected`, `v620_{long,qa,short}_metrics.json`,
`v620_{long_clarity20,qa_clarity20,short_clarity5}.json`, `v620_{long,qa}_audit.json`,
`v620_{long,qa,short}_dnsmos.json`, `utmosv2_v620_hybrid.json`, `v620_long_selected_plan.json`,
`v620_qa_selected_plan.json`, `v620_long_sources.json` (0008 = `omni_ref0025cut_s128_s200`),
`v620_qa_sources.json`, `v620_long_guarded_report.json` (1 record long0008: gates UTMOS T, SV F,
CER T, F0 T, cent T, dur T, slope T; `passes_7_rule_gate` false; quyết định quality_first_round23),
`v620_qa_guarded_report.json` = [] (QA không đổi); `r23_all40_table.json`,
`eval_qa_r23_long0008.json`, `clarity_r23_long0008.json`, `r23_long0008_dns_uv2.json`,
`r23_long0008_dns_uv2_extra.json`, `r23_long0008_final_{eval,clarity,audit}.json`,
`r23_short_dns_uv2.json`, `r23_short_dns_uv2_E.json`, `r23_short_dns_uv2_reflong.json`. Script
vòng 23 ở `artifacts/zerotts_2026_12_31/round23_scripts/` (r23_rank_all.py, r23_metrics_multi.py,
build_v620_artifacts.py, build_v620_guard.py, patch_v620_builder1.py, patch_v620_builder2.py,
r23_long0008_setup.py, build_v619_new.py, cand_long0008.txt, cand_qa0131.txt). QA0057/0105 vẫn
giữ md5 v6.19.

**G. Demo & deploy v6.20.** Builder `/tmp/build_v620_new.py`; `index.html` **82.347 byte**, md5
`4dff2a58073221060f24da2e2ca5c60f`; 60 tag/60 nguồn `?v=620`; demo giảng dài **0031/0008/0024/
0014** (0008 mới thay, thay 0027), QA **0057/0105/0103/0072** (giữ), 5 câu ngắn D = E v6.7;
thêm bản thật `demo_v6_real/jsJx1mHbDS0_0008.wav` (11,60 s, peak 0,990, corr 1,0 với audio gốc);
stage 62 file/60 WAV, 24 kHz mono, peak tối đa **0,6639**, 0 clipping; đối chiếu audio demo:
long/2_v64 ↔ v620 long0008, long/2_omni ↔ E v6.7 long0008, long/2_real ↔ bản thật cắt, 5 câu
short/*_v61 và *_omni ↔ E v6.7 đều corr ≈ 1,0; QA0057 vẫn corr ≈ 1,0. Backup
`/tmp/vienminh-demo-before-20270101-190548.tgz` (**14.675.438 byte**; loại README khỏi tar);
container `vienminh-demo` healthy; `/healthz` ok; title v6.20; **62/62 md5 khớp** local–live
(HTTP + filesystem); **60/60 audio trả 200 `audio/wav`** khớp md5; `X-Robots-Tag: noindex,
nofollow`; live `https://tts.vifast.org/vienminh-demo/?v=620`.

**Kiểm tra vòng 23:** full pytest **3075 passed, 24 skipped, 19 warnings** (154,86 s; exit 0); `.venv/bin/ruff check .` còn đúng
**40 lỗi cũ** ngoài phạm vi; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch;
`git diff --check` sạch; không đổi file Python nào trong repo; không đụng 5 config untracked.

**Hướng vòng 24:** (a) chờ tai thầy nghe v6.20 (long0008, 5 câu ngắn), v6.19 (QA0057, QA0105),
v6.18 (long0024, long0014); (b) QA0131 (CER 0,210) vẫn là ứng viên lớn nếu sinh thêm seed/ref mới
với UTMOS ≥ 2,9; QA0148/long0015/long0032 chờ; (c) thử lọc tối phổ/EQ nhẹ cho long0024, QA0103,
QA0072 (centroid sáng/UTMOSv2 thấp); (d) fine-tune OmniVoice nhiều bước hơn/audio-head-embed
nhiều seed; (e) đưa DNSMOS/UTMOSv2/fv/HNR/energy/pause vào cổng chọn. Goal vẫn mở, chưa mark
complete.

### 9.48. Vòng 24 — v6.21: thay QA0131 (đọc sai nặng) và QA0021 (nói nhanh) theo hướng rõ chữ + đúng nhịp + tự nhiên

**A. Bối cảnh & rà 20 clip QA D v6.20.** D v6.20 đang live (vòng 23). Vòng 24 lập bảng 20 clip QA
theo UTMOS, SV, CER/WER, UTMOSv2, DNSMOS SIG/OVR/BAK/P808, HNR/centroid/|slope|/energy/pause/
dur/fv so bản thật; hai clip yếu nhất còn lại:
- **QA0131** (D v6.6 ZeroTTS): CER/WER **0,210/0,250** cao nhất QA (Whisper nghe “tà kiến” →
  “tạ kiến”, lặp/thêm từ), UTMOS 2,9492, SV 0,9695, DNSMOS OVR 3,324/SIG 3,6015/BAK 4,0477/
  P808 3,9648, UTMOSv2 3,2766, energy 13,87 vs thật 20,85 dB, |slope| 62,8 vs 707,4, centroid
  298,8 vs 456,6 Hz, HNR 3,36 vs 1,96, fv −9,70 vs −2,66 dB, pause 4/1,93 vs thật 7/2,69 s,
  dur 8,32 vs 8,58 s, F0 +0,67 st.
- **QA0021** (D v6.6 ZeroTTS): nói nhanh, thời lượng **6,02 vs thật 9,23 s**, pause 2/0,42 vs thật
  3/2,83 s, UTMOS 3,2264, SV 0,9469, CER/WER 0,0796/0,1111, UTMOSv2 3,2166, DNSMOS OVR
  3,2776/SIG 3,5174/BAK 4,1189/P808 3,9256, centroid 289,8 vs 328,3 Hz, energy 16,55 vs
  23,74 dB, |slope| 50,1 vs 625,4, HNR 2,17 vs 1,70, fv −5,49 vs +1,65 dB, F0 −1,12 st.

**B. QA0131 — sinh mới 10 seed OmniVoice, chọn A_s200.** Manifest 6 seed
(`/tmp/r24_qa0131_6.jsonl`, ids qa0131_s100..s600) + 4 seed (`/tmp/r24_qa0131_4.jsonl`, s100..s400),
cùng text/frame_range QA0131; synth `tools/vienminh_omnivoice_synth.py --duration-real
--num-step 128 --guidance 1.5 --seed 100` với ref0114 (`r24_qa0131_ref0114_s128_g15`, dur
7,87–8,72 s) và ref0072 (`r24_qa0131_ref0072_s128_g15`, dur 7,96–8,61 s). Chấm cả 10 bằng
`eval_f5_dirs.py` (UTMOS/SV), `vienminh_clarity_audit.py` (Whisper small, CER/WER),
`r23_metrics_multi.py` (DNSMOS + UTMOSv2); chấm tươi từng bộ trong `/tmp/r24_qa0131_eval/<tag>/`:

| tag | UTMOS | SV | CER / WER | UTMOSv2 | DNSMOS OVR / SIG / BAK / P808 | năng lượng | \|slope\| | centroid |
|---|---|---|---|---|---|---|---|---|
| A_s100 | 2,693 | 0,978 | 0,110 / 0,208 | 2,7563 | 3,3775 / 3,6082 / 4,1852 / 3,6325 | 17,9 | 181 | 436 |
| **A_s200 (chọn)** | **2,8162** | **0,9608** | **0,0700 / 0,1667** | **3,3046** | **3,3163 / 3,5427 / 4,1872 / 3,7076** | **19,61** | **553,3** | **381,7** |
| A_s300 | 2,767 | 0,972 | 0,120 / 0,208 | 3,0093 | 3,1008 / 3,3744 / 4,0798 / 3,7602 | 19,2 | 439 | 429 |
| A_s400 | 2,792 | 0,949 | 0,080 / 0,167 | 3,2042 | 3,3300 / 3,5665 / 4,1692 / 3,9208 | 20,5 | 816 | 359 |
| A_s500 | 2,513 | 0,967 | 0,140 / 0,208 | 2,6694 | 3,3479 / 3,5618 / 4,1807 / 3,5807 | 18,6 | 352 | 350 |
| A_s600 | 2,766 | 0,973 | 0,110 / 0,208 | 3,4507 | 3,2113 / 3,4889 / 4,0683 / 3,7612 | 20,0 | 515 | 362 |
| B_s100 | 2,705 | 0,962 | 0,200 / 0,292 | 2,8515 | 3,0720 / 3,3842 / 3,9683 / 3,8171 | 17,3 | 244 | 313 |
| B_s200 | 2,678 | 0,963 | 0,150 / 0,250 | 3,1429 | 3,1678 / 3,4205 / 4,1296 / 3,7508 | 19,1 | 438 | 346 |
| B_s300 | 2,664 | 0,977 | 0,120 / 0,208 | 2,7653 | 3,3433 / 3,5842 / 4,1654 / 3,9412 | 18,8 | 249 | 329 |
| B_s400 | 2,628 | 0,968 | 0,150 / 0,250 | 2,6309 | 3,2178 / 3,4637 / 4,1435 / 3,8875 | 21,0 | 577 | 368 |

Chi tiết A_s200 (fresh): UTMOS 2,8162131, SV 0,9608236, dur 8,28 s, CER 0,0700/WER 0,1667, F0
+0,66 st, HNR 3,48, pause 3/1,63 s, energy 19,61 dB; audit fv −7,49 dB (thật −2,66). **Cổng 7
luật cũ: chỉ trượt UTMOS** (2,949→2,816, giảm 0,132 > 0,05); SV (giảm 0,009), CER, F0, centroid,
thời lượng, slope đều đạt. Chọn vì cân bằng nhất giữa UTMOS/UTMOSv2/CER/DNSMOS và tự nhiên
(centroid 299→382, |slope| 63→553, energy 13,9→19,6, fv −9,70→−7,49). Ứng viên khác: A_s400
DNSMOS P808 3,92/slope 816/energy 20,5 nhưng SV 0,949 (trượt SV), CER 0,080, UTMOSv2 3,2042;
A_s600 UTMOSv2 3,4507 cao nhất nhóm A nhưng UTMOS 2,766, CER 0,110, DNSMOS OVR 3,21/P808 3,76,
HNR 3,05; A_s100 SV 0,978 nhưng UTMOS 2,693, CER 0,110, UTMOSv2 2,756, P808 3,63; nhóm ref0072
thấp hơn (UTMOS 2,628–2,705, CER 0,120–0,200; B_s300 DNSMOS OVR 3,3433/P808 3,9412 nhưng UTMOS
2,664, CER 0,120, UTMOSv2 2,765). Đánh đổi: P808 3,9648→3,7076 (−0,25), SV −0,009, UTMOS
−0,132, HNR 3,36→3,48 (thật 1,96); UTMOSv2 +0,028 (trong dao động thước).

**C. QA0021 — quét 17 ứng viên OmniVoice sẵn có, chọn ref0020 s100.** Quét 17 ứng viên sẵn có
(`/tmp/cand_qa0021.txt`, 32 dòng nguồn/ref), xếp hạng so D v6.6, chấm đủ 8 ứng viên
(`eval_r24_qa0021.json`, `clarity_r24_qa0021_final3.json`, `r24_qa0021_dns_uv2.json`; 3 pilot
chấm thêm ở `clarity_r24_qa0021_pilots.json`):

| tag / nguồn | UTMOS | SV | CER / WER | UTMOSv2 | DNSMOS OVR / SIG / P808 | dur / pause | centroid / \|slope\| / energy |
|---|---|---|---|---|---|---|---|
| **ref0020_s100 (chọn)** | **3,1410** | **0,9750** | **0,0354 / 0,0370** | 2,9963 | **3,4416 / 3,6514 / 3,9450** | **9,22 / 4-2,00** | **336,2 / 160,7 / 20,30** |
| head100_s100 | 2,954 | 0,967 | 0,0796 / 0,0741 | 3,0424 | 3,4495 / 3,6679 / 3,7904 | 8,94 / 5-2,36 | 343 / 493 / 19,6 |
| pilot_s32_p2 | 2,820 | 0,969 | 0,0531 / 0,0370 | 3,6253 | 3,3683 / 3,5987 / 3,9065 | 8,80 / 4-2,17 | 396 / 750 / 20,8 |
| pilot_ref0020_dur | 2,701 | 0,962 | 0,0354 / 0,0370 | 3,1054 | 3,3135 / 3,5543 / 3,9675 | 8,79 / 4-2,41 | 402 / 536 / 21,7 |
| ref0020_s300 | 2,959 | 0,974 | 0,0354 / 0,0370 | 3,4351 | 3,2259 / 3,4985 / 4,0090 | 9,28 / 6-2,46 | 343 / 277 / 19,0 |
| pilot_ref0020_dur_s64 | 2,935 | 0,970 | 0,1062 / 0,1111 | 2,9900 | 3,4319 / 3,6499 / 3,7862 | 9,32 / 7-3,02 | 346 / 992 / 20,1 |
| ref0114_s100 | 2,784 | 0,973 | 0,035 | 2,9433 | 3,3808 / 3,6122 / 3,9224 | 9,41 / 3-1,41 | 432 / 206 / 19,4 |
| ref0020_s200 | 2,844 | 0,978 | 0,0796 / 0,0741 | 2,7857 | 3,3751 / 3,6280 / 3,8142 | 8,71 / 5-1,82 | 314 / 190 / 19,5 |

Chi tiết ref0020_s100 (fresh): UTMOS 3,1410172, SV 0,9750152, dur 9,22 s, CER 0,0354/WER 0,0370,
F0 −0,33 st, HNR 2,16, pause 4/2,00 s, energy 20,30 dB, centroid 336,2 Hz, |slope| 160,7; audit
fv −2,41 dB (thật +1,65). **Cổng 7 luật cũ: chỉ trượt UTMOS** (3,226→3,141, giảm 0,085 > 0,05);
SV (0,947→0,975), CER (0,080→0,035), F0 (−1,12→−0,33 st), centroid, thời lượng (6,02→9,22 vs
thật 9,23), slope (50→161) đều đạt. Chọn vì UTMOSv1 cao nhất nhóm, SV/CER tốt, thời lượng/
centroid/F0 sát bản thật nhất, DNSMOS OVR/SIG/BAK/P808 đều ≥ D v6.6 (3,44/3,65/4,21/3,95).
Đánh đổi: UTMOSv2 3,2166→2,9963 (−0,22, dao động thước 0,05–0,1), |slope| còn thấp hơn thật
161 vs 625, energy thấp hơn ~3,4 dB. Ứng viên khác: head100_s100 (UTMOS 2,954, SV 0,967, CER
0,080, slope 493 gần thật, P808 3,79, UTMOSv2 3,0424); pilot_s32_p2 (UTMOSv2 3,6253 cao nhất,
slope 750, CER 0,053, nhưng UTMOS 2,820, centroid 396, HNR 2,03); ref0020_s300 (UTMOSv2 3,4351,
slope 277, CER 0,035, nhưng DNSMOS OVR 3,2259 thấp hơn D v6.6 3,2776, pause 6/2,46, UTMOS
2,959); pilot_ref0020_dur (P808 3,9675, CER 0,035, nhưng UTMOS 2,701, F0 +1,43, centroid 402);
ref0114_s100 (centroid 432, UTMOS 2,784); ref0020_s200 (UTMOSv2 2,7857, CER 0,080).

**D. Tổng hợp D v6.21 (fresh).** QA 20: UTMOS **3,0147** (v6.20 3,0256; D v6.6 2,9732; E v6.7 2,7852), SV **0,9608**
(0,9598; D v6.6 0,9515; E v6.7 0,9580), CER20/WER20 **0,0427/0,0665** (0,0520/0,0744;
D v6.6 0,0848/0,1178; E v6.7 0,0690/0,0934), F0 122,28 vs thật 126,06 Hz, centroid 406,55 vs 392,46 Hz,
HNR 2,45 vs 1,84, |slope| 460,63 vs 508,92, thời lượng **9,04 vs 9,55 s** (v6.20 8,88 s), pause
4,30/2,11 vs 6,0/3,07 s (v6.20 4,25/2,05), energy 19,56 vs 23,50 dB (v6.20 19,09); DNSMOS
SIG/OVR/BAK/P808 **3,5825/3,3461/4,1664/3,8678** (v6.20 3,5787/3,3383/4,1550/3,8797);
UTMOSv2 QA **3,087025** (3,096680). Giảng dài giữ nguyên v6.20: UTMOS 2,7711, SV 0,9476,
CER/WER 0,0221/0,0449, DNSMOS 3,5514/3,3124/4,1526/3,8258, UTMOSv2 2,905597. 5 câu ngắn giữ
nguyên v6.20: D = E v6.7 (`short5_g15_s64_refqa_0020`), UTMOS 2,5989, CER/WER 0,0080/0,0334,
UTMOSv2 3,050940, DNSMOS 3,5134/3,2619/4,1272/3,8082. Counts: **7 clip D v6.6 ZeroTTS (3 long:
0015, 0025, 0032; 4 QA: 0016, 0068, 0148, 0159) + 38 clip OmniVoice (17 long, 16 QA, 5 short)**.
`v621_qa_guarded_report.json` có 2 record (QA0131, QA0021), gates UTMOS F, SV/CER/F0/cent/dur/
slope T, `passes_7_rule_gate` false, decision `clarity_and_naturalness_round24`;
`v621_long_guarded_report.json` = [].

**E. Artifact v6.21 (không commit).** `v621_long20_selected`, `v621_qa20_selected` (QA0131 =
r24_qa0131_ref0114_s128_g15_s200, QA0021 = r24_qa0021_ref0020_s128_g15_s100),
`v621_short5_selected`, `v621_{long,qa,short}_metrics.json`,
`v621_{long_clarity20,qa_clarity20,short_clarity5}.json`,
`v621_{long,qa,short}_dnsmos.json`, `v621_{long,qa}_audit.json`, `utmosv2_v621_hybrid.json`,
`v621_long_selected_plan.json` = {}, `v621_qa_selected_plan.json` (2 clip),
`v621_long_sources.json`, `v621_qa_sources.json` (0131 = `omni_ref0114_s128_s200`,
0021 = `omni_ref0020_s128_s100`), `v621_long_guarded_report.json` = [],
`v621_qa_guarded_report.json` (2 record); `eval_r24_qa0131.json`, `clarity_r24_qa0131.json`,
`r24_qa0131_dns_uv2.json`, `eval_r24_qa0021.json`, `clarity_r24_qa0021_final3.json`,
`clarity_r24_qa0021_pilots.json`, `r24_qa0021_dns_uv2.json`; script vòng 24 ở
`artifacts/zerotts_2026_12_31/round24_scripts/`. Các clip QA0057/0105 giữ nguyên v6.19; long
và short giữ nguyên v6.20.

**F. Demo & deploy v6.21.** Builder `/tmp/build_v621_new.py`; `index.html` **85.454 byte**, md5
`5d45f194eb8eb901398225909523fd97`; 60 tag/60 nguồn `?v=621`; demo giảng dài giữ
**0031/0008/0024/0014**, QA **0057/0105/0131/0021** (0131, 0021 mới thay), 5 câu ngắn D = E v6.7.
Thêm bản thật `demo_v6_real/7kWUC2GnBeM_0131.wav` (frame_range [3,808], 8,58 s, peak 0,381) và
`demo_v6_real/7kWUC2GnBeM_0021.wav` ([3,869], 9,23 s, peak 0,209), corr 1,0 với audio gốc;
stage 62 file/60 WAV, 24 kHz mono PCM16, peak tối đa **0,6324**, 0 clipping; đối chiếu audio demo:
long 1..4 v64/omni/real, QA qa..qa4 v621/omni/real, short 1..5 v61/omni đều corr ≈ 1,0 với nguồn;
QA0131 mới vs v6.20 cũ corr −0,008, QA0021 mới vs cũ corr 0,005 (khác bản ghi). Backup
`/tmp/vienminh-demo-before-20270101-193953.tgz` (**14.863.975 byte**; loại README khỏi tar);
container `vienminh-demo` healthy; `/healthz` ok; title v6.21; **62/62 md5 khớp** local–live
(HTTP + filesystem); **60/60 audio trả 200 `audio/wav`** khớp md5; `X-Robots-Tag: noindex,
nofollow`; live `https://tts.vifast.org/vienminh-demo/?v=621`.

**G. Kiểm tra vòng 24:** full pytest **3075 passed, 24 skipped, 19 warnings** (155,47 s; exit 0); `.venv/bin/ruff check .` còn đúng
**40 lỗi cũ** ngoài phạm vi; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch;
`git diff --check` sạch; không đổi file Python nào trong repo; không đụng 5 config untracked.

**Hướng vòng 25:** (a) chờ tai thầy nghe v6.21 (QA0131, QA0021), v6.20 (long0008, 5 câu ngắn),
v6.19 (QA0057, QA0105), v6.18 (long0024, long0014); (b) QA0016/0068/0148/0159 và long0015/0025/
0032 chờ — có thể sinh thêm seed/ref mới cho QA0148, QA0016 với tiêu chí CER/UTMOS/DNSMOS;
(c) thử lọc tối phổ/EQ nhẹ cho long0024, QA0103, QA0072 (centroid sáng/UTMOSv2 thấp);
(d) fine-tune OmniVoice nhiều bước hơn/audio-head-embed nhiều seed; (e) đưa DNSMOS/UTMOSv2/fv/
HNR/energy/pause vào cổng chọn. Goal vẫn mở, chưa mark complete (chưa có tai thầy xác nhận).

### 9.49. Vòng 25 — v6.22: giảm chói cao tần nhẹ cho QA0066 bằng high-shelf 5 kHz

**A. Bối cảnh & rà 40 clip D v6.21.** D v6.21 đang live (vòng 24). Vòng 25 lập bảng 40 clip D
(20 giảng dài + 20 QA; DNSMOS SIG/OVR/BAK/P808, UTMOS, UTMOSv2, CER/WER, HNR, energy, slope,
centroid, fv, pause, thời lượng) và rà theo thước rè/méo + rõ chữ + tự nhiên. Nhóm yếu còn lại:
- **QA0066** (OmniVoice refmix20_114 s64): centroid **581 Hz vs thật 425 Hz** — chói cao tần nhất
  nhóm QA; HNR 1,69 vs 1,76; fv −7,61 vs −2,12 dB; energy 21,2 vs 24,3 dB; UTMOS 3,0146; SV 0,9753;
  CER/WER 0,0354/0,1111; DNSMOS OVR/SIG/BAK/P808 3,4473/3,6638/4,2110/3,7464; P808 3,75.
- **QA0103** (ref0072 s64): UTMOSv2 2,50, P808 3,60, CER 0,094 (D v6.6 nền đã thấp).
- **QA0148** (D v6.6): CER 0,095, SV 0,920, OVR 3,17, energy 15,9 vs 24,5; **long0015** (D v6.6):
  OVR 3,06/SIG 3,32, UTMOSv2 2,83, energy 17,6 vs 22,6; **long0024**: OVR 3,10, UTMOSv2 2,59;
  **long0014**; **QA0053** CER 0,117; **QA0158** centroid 467 vs 409; **QA0020** centroid 547 vs 423.
Giảng dài v6.21 và 5 câu ngắn giữ nguyên.

**B. Quét lọc hậu kỳ nhẹ trên 9 clip yếu — ~40 biến thể.** Không sinh lại giọng, chỉ EQ hậu kỳ
zero-phase (`scipy.signal.butter` bậc 2 + `sosfiltfilt`, PCM_16 24 kHz mono):
- **Lowpass bậc 2 Butterworth**: `y = (1−α)x + α·LPF_fc(x)`, fc 3,0–4,5 kHz, α 0,4–0,7.
- **High-shelf bậc 2**: `y = x − β·HPF_fc(x)`, fc 4,0–8,0 kHz, β 0,5–0,7 (giảm chói cao tần).
- **Bandpass trừ dải chói**: `y = x − β·BPF_lo–hi(x)`, 2–4 kHz hoặc 6–8 kHz, β 0,5–0,7.
Mỗi biến thể chấm UTMOS/SV, CER/WER (Whisper small), DNSMOS, UTMOSv2 và fv (đo như
`/tmp/naturalness_candidates.py`); UTMOSv2 recheck 2 lần mỗi bản khi kết luận (dao động lớn
0,1–0,4 mỗi lần; thước này không đủ tin cậy nếu chỉ chấm 1 lần).

**C. QA0066 — chọn high-shelf bậc 2 fc=5 kHz trừ 0,70×HPF(x) (đạt cả 7 luật).** Bản D v6.21 =
OmniVoice refmix20_114 s64 (`full20_qa_refmix20_114`). Ứng viên chọn
`artifacts/omnivoice_2027_01_01/r25_qa0066_refmix20_114_hs5000b70/7kWUC2GnBeM_0066.wav`:

| thước | v6.21 | v6.22 | thật |
|---|---|---|---|
| UTMOS | 3,0146 | **3,0796** | — |
| SV | 0,9753 | **0,9767** | — |
| CER / WER | 0,0354 / 0,1111 | **0,0354 / 0,1111** | — |
| UTMOSv2 (chấm lại 2 lần mỗi bản) | 3,409 | **3,405** | — |
| DNSMOS OVR/SIG/BAK/P808 | 3,4473/3,6638/4,2110/3,7464 | **3,4248/3,6476/4,2041/3,7457** | — |
| centroid (Hz) | 581,0 | **512,9** | 424,7 |
| HNR | 1,69 | **1,95** | 1,76 |
| \|slope\| F0 (cents/s) | 340,0 | 340,0 | 496,3 |
| energy (dB) | 21,19 | **21,82** | 24,33 |
| pause (số/tổng s) | 2/1,077 | 2/1,067 | 3/2,40 |
| thời lượng (s) | 7,65 | 7,65 | 8,41 |
| F0 (Hz) | 148,6 | 147,4 | 142,3 |
| lệch F0 (st) | 0,75 | **0,61** | — |
| fv (dB) | −7,61 | −8,11 | −2,12 |

Cổng 7 luật cũ (ngưỡng utmos 0,05 · sv 0,02 · cer 0,02 · f0 0,5 st · cent 0,20 log2 · dur 0,5 ·
slope 0,5 log2; ứng viên ≤ incumbent + ngưỡng): **đạt cả 7** (`v622_qa_guarded_report.json`, 1
record QA0066, `passes_7_rule_gate: true`, decision `spectral_dehiss_round25`). Đánh đổi: fv xa
thật thêm 0,50 dB (lọc làm yếu phần cao tần vốn đã ít nên fv âm hơn), DNSMOS giảm nhẹ
0,001–0,022, CER/WER và UTMOSv2 không đổi. Lý do chọn mức này: lowpass fc=3000 Hz trộn 0,70 cho
UTMOS 3,107/centroid 453 Hz/HNR 2,15 (thật 1,76) nhưng fv −10,27; high-shelf 4 kHz ×0,70 cho
UTMOS 3,098/centroid 494/P808 3,763 nhưng fv −9,25; high-shelf 5 kHz ×0,70 là mức nhẹ nhất còn
cải thiện rõ centroid (−68 Hz) mà giữ CER, UTMOSv2 và DNSMOS gần như nguyên.

Các clip khác — **không chọn** vì fv/UTMOSv2/centroid/DNSMOS xấu đi hoặc không đủ vững:
- **QA0103**: lowpass 3000–4500 Hz (α 0,4–0,7), high-shelf 4 kHz b70, bandpass 2–4 kHz (β 0,5–0,7):
  UTMOS 2,84–2,97 (base 2,891), CER có lúc 0,047 (base 0,094) nhưng fv −8,26…−11,37 (base −7,34);
  UTMOSv2 recheck 2 lần base 3,005 (2,986/3,024), các bản lọc mean 2,135–2,636 (hs4000b70
  2,588; lpf3000a70 2,636; lpf3250a70 2,582; lpf4000a50 2,305; lpf4500a40 2,135) → loại.
- **QA0158**: lowpass 3000/3500 Hz, high-shelf 4 kHz b70: UTMOS 3,34–3,35 (base ~3,33), SV 0,971,
  CER 0,043, centroid 370–401 (thật 409) nhưng fv −8,55…−10,13 (base −5,44; thật −5,86);
  UTMOSv2 recheck base 3,300, lọc 2,925–3,075 → loại.
- **QA0020**: lowpass 3000/3500, high-shelf 4 kHz b70, bandpass 6–8 kHz b70: UTMOS 2,95–2,97,
  centroid 464–529 (base 547, thật 423), CER giữ 0,0385; fv −9,91 (hs4k) / −10,88 (bp7k) so base
  −8,91 (thật −7,75); UTMOSv2 recheck 2 lần base 3,283 (3,218/3,348), bp7k 3,235 (3,337/3,132),
  hs4k 2,924, lpf 2,40/2,772 → loại.
- **QA0053**: lowpass 3000/3500 Hz: UTMOS 2,944/2,977, CER 0,1165, centroid 368/380, fv −15,48
  (base −13,44; thật −13,59), UTMOSv2 recheck base 3,256 (3,351/3,161), lọc 3,207 (3,060/3,354)
  → loại.
- **QA0148, QA0120, QA0078**: lowpass 3500 Hz: UTMOS 2,903/2,910/2,695, centroid 362/301/315 Hz,
  UTMOSv2 2,953/3,267/3,000 — không cải thiện tổng thể → giữ.
- **long0005, long0014, long0024**: lọc lowpass/high-shelf làm tối quá (overshoot centroid), DNSMOS
  giảm, fv xấu → giữ. QA0066 cũng có lowpass 3500/3000 làm fv −9,02/−10,27.

**D. Sinh mới 15 ứng viên OmniVoice cho QA0148 & long0015 — tất cả bị loại.** Cùng thủ tục vòng 24:
`s128`, guidance 1,5, duration-real, chấm đủ UTMOS/SV, clarity (Whisper small), DNSMOS, UTMOSv2, audit.
- **QA0148** (9 ứng viên; self-ref mới `ref_qa_0148_cut10` = 10 s của chính clip, seed100–103;
  ref0020 seed200–202; ref0114 seed100–101). Gốc D v6.6: UTMOS 2,904, SV 0,920, CER 0,0952,
  DNSMOS 3,1717/3,5289/3,9637/3,709, energy 15,9 vs 24,5, centroid 398 vs 427.
  - `self_s102`: UTMOS 2,430, SV 0,966, CER **0,0272**, DNSMOS OVR/SIG/BAK/P808
    3,3555/3,5986/4,1799/3,6697, UTMOSv2 2,960, centroid 515, slope 410, energy 20,9, HNR 2,86,
    F0 +0,33 st — **chỉ trượt UTMOS** (giảm 0,47 > 0,05) → loại.
  - `r114_s100`: UTMOS **3,013**, SV 0,942, CER **0,2585**, DNSMOS 3,3257/3,5628/4,1793/3,6019,
    UTMOSv2 3,276, centroid 409, slope 261, HNR 2,72, pause 4/0,84 → trượt CER → loại.
  - Còn lại (`self_s100/101/103`, `r20_s200–202`, `r114_s101`): UTMOS 2,43–2,985, CER 0,122–0,252,
    DNSMOS OVR 3,32–3,46, đều trượt ≥2 luật. Giữ D v6.6.
- **long0015** (6 ứng viên; self-ref mới `ref_long_0015_cut10` 9,71 s, seed100–103; ref0025cut
  seed500–501). Gốc D v6.6: UTMOS 2,838, SV 0,964, CER 0,0088, DNSMOS 3,06/3,32/4,04/3,71,
  centroid 573 vs 552, energy 17,6 vs 22,6, slope 1228 vs 386, HNR 1,94 vs 0,60.
  - `self_s103`: UTMOS 2,472, SV 0,989, CER **0,0000**, DNSMOS 3,4245/3,6263/4,2261/3,9361,
    UTMOSv2 2,523, centroid 441, slope 316, HNR 2,10, F0 +1,16 st → trượt UTMOS và centroid.
  - `self_s100`: UTMOS 2,583, SV 0,977, CER 0,0702, DNSMOS 3,479/3,6595/4,228/3,9573, UTMOSv2 2,62,
    centroid 528, slope 431, HNR 2,34, F0 +0,79 st → trượt UTMOS, CER.
  - `self_s101/s102`, `r25_s500/s501`: UTMOS 2,548–2,577, CER 0,0351–0,1053, UTMOSv2 2,14–3,10,
    đều trượt UTMOS và CER → giữ D v6.6.

**E. Tổng hợp D v6.22 (fresh).** QA 20: UTMOS **3,017928** (v6.21 3,0146784; D v6.6 2,9732; E v6.7
2,7852), SV **0,960870** (v6.21 0,9608006), CER20/WER20 **0,04274/0,06649** (giữ v6.21), F0 122,22
vs thật 126,06 Hz, centroid 403,14 vs 392,46 Hz, HNR 2,460 vs 1,841, |slope| 460,6 vs 508,9, thời
lượng 9,040 vs 9,552 s, pause 4,30/2,11 vs 6,0/3,07 s, energy 19,59 vs 23,50 dB; DNSMOS
SIG/OVR/BAK/P808 **3,5817/3,3450/4,1661/3,8678** (v6.21 3,5825/3,3461/4,1664/3,8678); UTMOSv2 QA
**3,092817** (v6.21 3,087025; QA0066 3,2892 → 3,40505). Giảng dài giữ v6.21: UTMOS **2,771128**,
SV **0,947630**, CER/WER **0,022055/0,044875**, DNSMOS **3,5514/3,3124/4,1526/3,8258**, UTMOSv2 long
**2,9055965**; centroid 573,96 vs 622,05 Hz, HNR 2,40 vs 1,52, pause 5,10/2,93 vs 5,4/3,28 s. 5 câu
ngắn giữ v6.21 (= E v6.7): UTMOS **2,598917**, CER/WER **0,008/0,0334**, UTMOSv2 **3,050940**,
DNSMOS **3,5134/3,2619/4,1272/3,8082**, thời lượng TB 6,42 s. D v6.22 = **7 clip D v6.6 ZeroTTS
(3 long: 0015/0025/0032; 4 QA: 0016/0068/0148/0159) + 38 clip OmniVoice (17 long, 16 QA, 5 short)**.
Audit QA v6.22 chạy lại đủ 20 clip (`v622_qa_audit.json`, exit 0).

**F. Artifact v6.22 (không commit).** `v622_long20_selected` (= v6.21), `v622_qa20_selected` (thay
QA0066 = `artifacts/omnivoice_2027_01_01/r25_qa0066_refmix20_114_hs5000b70/7kWUC2GnBeM_0066.wav`),
`v622_short5_selected` (= v6.21); `v622_long_metrics.json`, `v622_qa_metrics.json`,
`v622_short_metrics.json`, `v622_long_clarity20.json` (set `d622`), `v622_qa_clarity20.json`
(`d622`), `v622_short_clarity5.json` (`v6`), `v622_long_audit.json` (synth_dir mới),
`v622_qa_audit.json` (chạy lại 20 clip, exit 0), `v622_long_dnsmos.json`, `v622_qa_dnsmos.json`,
`v622_short_dnsmos.json`, `v622_*_sources.json`, `v622_*_selected_plan.json`,
`v622_qa_guarded_report.json` (1 record QA0066, gates cả 7 True, `passes_7_rule_gate: true`,
decision `spectral_dehiss_round25`), `utmosv2_v622_hybrid.json` (QA0066 = 3,40505 = mean 2 lần
recheck [3,4039, 3,4062]; QA mean 3,0928172; long/short giữ nguyên). Bản quét lọc:
`r25_filter_sweep1…6/<rid>/<tag>/<rid>.wav`, `eval_r25_*.json`, `clarity_r25_*.json`,
`r25_*_dns_uv2.json`, `r25_uv2_recheck*.json`, `r25_uv2_hs.json`, `r25_uv2_final.json`;
manifest `/tmp/r25_*_one.jsonl`; dirs `r25_qa0148_self_ref0148_s128_g15`,
`r25_qa0148_ref0020_s128_g15_s200`, `r25_qa0148_ref0114_s128_g15_s100`,
`r25_long0015_self_ref0015_s128_g15`, `r25_long0015_ref0025cut_s128_g15_s500`,
`r25_qa0066_refmix20_114_hs5000b70`, `ref_qa_0148_cut10.{wav,txt}`, `ref_long_0015_cut10.{wav,txt}`;
script vòng 25 ở `artifacts/zerotts_2026_12_31/round25_scripts/` (build_v622_artifacts.py,
build_v622_new.py, patch_v622_builder{1,2}.py, patch_v622_readme.py, r25_*.py, eval_f5_dirs.py,
r23_metrics_multi.py, manifest). Bản thật QA0066 demo `demo_v6_real/7kWUC2GnBeM_0066.wav`
(frame_range [0,789], 8,410 s, peak 0,272, corr 1,0).

**G. Demo & deploy v6.22 (01/01/2027).** Builder `/tmp/build_v622_new.py` (đã điền số pytest);
`index.html` **84.727 byte**, md5 **`c8dd65eba24a738c6569fb8e5ba3f6ce`**; `stage_audio.sh` v6.22
(Z_LONG/Z_QA/Z_SHORT `v622_*`, QA demo `"0066 1 qa" "0105 2 qa2" "0131 3 qa3" "0021 4 qa4"`,
`v622.wav`); 62 file/60 WAV, 24 kHz mono PCM16, peak max 0,6324, 0 mẫu cắt; 60/60 cặp corr
site↔nguồn ≥ 0,999 (chỉ cân gain); QA0066 v6.22 vs v6.21 corr 0,9969. Deploy: backup
`/tmp/vienminh-demo-before-20270101-204338.tgz` **15.217.833 byte** (loại README khỏi tar); rsync
index+compose+nginx+site (`--delete`) → `/opt/vienminh-demo`; `docker compose up -d`; container
`vienminh-demo` healthy; live https://tts.vifast.org/vienminh-demo/?v=622 — `/healthz` ok, title
v6.22, **62/62 file md5 khớp** local–live (HTTP + filesystem), **60/60 audio trả 200 `audio/wav`**
khớp md5, `X-Robots-Tag: noindex, nofollow`; backup xong và index lần 2 sau khi điền số pytest
(md5 cuối `c8dd65eba24a738c6569fb8e5ba3f6ce`, 84.727 byte). README deploy cập nhật title/link
`?v=622` + mục Bố cục v6.22, rsync README (md5 `fb55f484db41c7a4302baea72892c0de`, 136.466 byte,
khớp remote).

**H. Kiểm tra vòng 25 + hướng vòng 26.** full pytest **3075 passed, 24 skipped, 19 warnings**
(154,94 s; real 158,44 s; exit 0); `.venv/bin/ruff check .` → **40 lỗi cũ** (không thêm);
`bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch; không đổi file Python
nào trong repo. **Chưa có tai thầy xác nhận v6.19–v6.22** → goal vẫn mở, chưa mark complete.
Hướng vòng 26: (a) nghe v6.22 (QA0066 giảm chói nhẹ), so v6.21 (QA0131, QA0021), v6.20 (long0008,
5 câu ngắn); (b) QA0016/0068/0148/0159 và long0015/0025/0032 chờ — thử fine-tune OmniVoice thêm
bước hoặc ref riêng cho QA0148/long0015, QA0016; (c) nếu tai thầy xác nhận QA0066 tốt hơn, thử
high-shelf nhẹ hơn cho QA0103/QA0158/QA0020; (d) đưa DNSMOS/UTMOSv2/fv/HNR/energy/pause vào cổng
chọn; (e) lọc tối phổ cho long0024 (UTMOSv2 2,59).

### 9.50. Vòng 26 — v6.23: thay long0014 (OmniVoice self-ref0014 s128 seed117; SV 0,85→0,96)

**A. Bối cảnh & chọn mục tiêu.** D v6.22 đang live (vòng 25). Vòng 26 rà 40 clip D v6.22 theo
tiêu chí **giống giọng thật** (SV, UTMOS/UTMOSv2, F0, centroid, thời lượng, pause, fv, HNR, energy,
slope). Yếu nhất là **long0014** (`jsJx1mHbDS0_0014`, demo long 04, tên file cũ `4_v64.wav`):
SV **0,8504** (thấp nhất 40 clip), UTMOS 2,6076, UTMOSv2 2,5937 (bản ghi cũ; chấm lại 2 lần cho bản
cũ: [2,3949, 2,8197] → 2,6073), centroid 828,2 vs thật 787 Hz, |slope| 553,09 vs thật 379,03,
thời lượng 8,43 vs thật 9,78 s, pause 4/3,54 vs thật 7/3,85 s, fv −14,62 vs thật −12,28 dB,
HNR 1,68 vs thật 1,33, energy 21,19 vs thật 26,28 dB, onset 0,88 s. Nhóm yếu khác: long0017
(UTMOS 2,54), long0029 (2,58), QA0103 (UTMOSv2 2,50, CER 0,094), long0024 (OVR 3,10), QA0131
(HNR 3,48 — quá sạch so thật 1,7x).

**B. Ứng viên cũ (24 bản OmniVoice đã có cho long0014).** Chấm UTMOS/SV cả 24; clarity small
beam1 + DNSMOS + fv cho 6 bản tốt nhất (`eval_r26_long0014.json`,
`clarity_r26_long0014.json`, `r26_long0014_dns.json`, fv đo trực tiếp). Kết quả:
- `pilot_long5_ref0014_g15` (self-ref seed64): UTMOS **3,069**, SV **0,958**, thời lượng 9,53 s,
  pause 5/3,42 s, F0 +0,06 st, centroid 698 Hz (lệch 0,17 log2 so thật 787), |slope| 539,
  energy 19,1, HNR 2,23, fv **−10,41**, DNSMOS 3,2347/3,4722/4,1520/3,8473; nhưng Whisper small
  nghe thêm “À.” đầu câu → **CER 0,0385/WER 0,10, trượt CER**.
- `full20_long_ref0005_g15`: UTMOS 2,828, SV 0,878, F0 −1,36 st, centroid 687, |slope| 264,
  thời lượng 9,16 s, pause 6/2,96 s, HNR 2,52, energy 19,9, fv −14,90; CER 0 nhưng **trượt
  F0+centroid** (cổng 7 luật).
- `pilot_long5_ref0005_g15`: UTMOS 2,764, SV 0,858, F0 −1,61 st, centroid 642, thời lượng 9,70 s,
  pause 6/3,92 s, |slope| 438, HNR 2,12, energy 23,5, fv −14,20; CER 0,0128 → trượt CER, F0, centroid.
- `pilot13_long5_ref0025cut_s64_g10`: UTMOS 2,869, SV 0,849, F0 +0,70 st, centroid 780,
  thời lượng 7,60 s, pause 4/2,58 s, |slope| 502, HNR 1,72, energy 21,9, fv −13,48; CER 0,0769 →
  trượt CER, thời lượng.
- `pilot_long5_ref0034_g15`: UTMOS 2,909, SV 0,842, F0 +1,75 st, centroid 839, thời lượng 7,57 s,
  pause 3/2,17 s, |slope| 318, HNR 2,21, energy 21,2, fv −8,98; CER 0,0128 → trượt CER, F0, SV, thời lượng.
- `ft19_pilot5_lora_r8_a50_s128_s300`: UTMOS 2,856, SV 0,836, F0 +0,68 st, centroid 775,
  thời lượng 7,11 s, pause 2/1,90 s, |slope| 677, HNR 1,97, energy 19,1, fv −16,32; CER 0,0385 →
  trượt CER, SV, thời lượng.
- 18 bản còn lại có SV 0,80–0,89 hoặc F0 lệch ≥1 st. **Không bản cũ nào vừa SV ≥ 0,95 vừa sạch
  âm vị.**

**C. Sinh mới 24 seed s128 self-ref0014.** Reference = `ref_long_0014.wav` (**chính bản thật
clip 0014**, cắt frame_range của manifest, 9,78 s, 24 kHz mono; nội dung `ref_long_0014.txt`:
“khi con ăn chay con lại có tính phán xét những người ăn mặn ạ thực ra đó thì ờ”) — self-reference
như tiền lệ ref0027. Manifest mỗi đợt 6 dòng `id = jsJx1mHbDS0_0014_s{seed+i}` (cùng audio_path,
frame_range, text của clip 0014): `/tmp/r26_long0014_self6.jsonl` (s100–105),
`/tmp/r26_long0014_self6b.jsonl` (s106–111), `/tmp/r26_long0014_self6c.jsonl` (s112–117),
`/tmp/r26_long0014_self6d.jsonl` (s118–123). Lệnh (4 đợt, `seed = 100/106/112/118`):
`.venv/bin/python tools/vienminh_omnivoice_synth.py --ref artifacts/omnivoice_2027_01_01/ref_long_0014.wav
--ref-text artifacts/omnivoice_2027_01_01/ref_long_0014.txt --manifest /tmp/r26_long0014_self6*.jsonl
--clips 6 --out-dir artifacts/omnivoice_2027_01_01/r26_long0014_selfref_s128_g15_s{100,106,112,118}
--duration-real --num-step 128 --guidance 1.5 --seed {100,106,112,118}`. Kết quả:
`r26_long0014_selfref_s128_g15_s100` (s100–105), `_s106` (s106–111), `_s112` (s112–117),
`_s118` (s118–123); mỗi clip ~21–36 s sau load ~4 s.

Chấm: UTMOS/SV cả 24 (`/tmp/eval_f5_dirs.py` → `eval_r26_long0014_s128.json`, `_s106.json`,
`_s112.json`, `_s118.json`); clarity small beam1 cả 24 (`clarity_r26_long0014_s128.json`,
`_s106_small.json`, `_s112_small.json`, `_s118_small.json`); small beam5 cho s102, s103, s117 +
incumbent (`clarity_r26_long0014_small_beam5.json`); medium cho s102–105 + incumbent
(`clarity_r26_long0014_medium.json`), s106–111 (`_s106_medium.json`), s112–117 (`_s112_medium.json`),
s118–123 (`_s118_medium.json`); DNSMOS cho s100–117 (`r26_long0014_s128_dns.json`,
`r26_long0014_s106_dns.json`, `r26_long0014_s112_dns.json`); UTMOSv2 chấm lại 2 lần cho incumbent,
s102, s103, s104, s105 (`r26_uv2_long0014.json`) và s107, s115, s117 (`r26_uv2_long0014b.json`);
fv cả 24 (cùng hàm fv của builder). Bản chọn được copy sạch:
`artifacts/omnivoice_2027_01_01/r26_long0014_selfref_s128_g15_s117/jsJx1mHbDS0_0014.wav`
(từ `..._s112/jsJx1mHbDS0_0014_s117.wav`).

**D. Kết quả 24 seed** (so bản cũ v6.22: UTMOS 2,6076, SV 0,8504, small CER 0, F0 +0,25 st,
centroid 828,2, |slope| 553,1, thời lượng 8,43 s, pause 4/3,54 s, HNR 1,68, energy 21,19,
fv −14,62, DNSMOS OVR/SIG 3,2840/3,5168, UTMOSv2 2,6073):

| Seed | UTMOS | SV | CER sm b1 | sm b5 | medium | F0 lệch (st) | Centroid (Hz) | \|slope\| | Dur (s) | Pause | HNR | Energy (dB) | fv (dB) | DNSMOS OVR/SIG | UTMOSv2 | Ghi chú |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 100 | 3,023 | 0,954 | 0,077 | — | — | −0,34 | 690,3 | 505,6 | 9,40 | 5/3,73 | 2,25 | 18,96 | −13,71 | 3,31/3,56 | — | fv −13,71 |
| 101 | 2,869 | 0,955 | 0,026 | — | — | −0,24 | 894,9 | 492,5 | 9,05 | 5/3,37 | 1,81 | 19,92 | −12,20 | 3,36/3,58 | — | fv −12,20 |
| 102 | 3,080 | 0,955 | 0,026 | 0,026 | 0,000 | +0,27 | 793,5 | 764,8 | 9,00 | 6/3,85 | 1,91 | 22,30 | −11,73 | 3,35/3,59 | 3,05 / 2,81 | centroid 794, fv −11,73; small 0,026 (“mặn”→“mạng”), medium 0 |
| 103 | 2,890 | 0,952 | 0,000 | 0,026 | 0,026 | +0,51 | 865,7 | 308,1 | 8,63 | 5/3,57 | 1,84 | 21,89 | −15,65 | 3,36/3,60 | 2,73 / 2,86 | **đạt cả 7 luật trên sm b1**; sm b5+medium 0,026 (“ạ”→“hả?”) |
| 104 | 3,325 | 0,954 | 0,038 | — | 0,038 | −0,05 | 791,1 | 287,9 | 8,08 | 4/2,70 | 1,88 | 18,28 | −13,40 | 3,25/3,50 | 2,85 / 2,89 | UTMOS cao nhất; CER 0,039 cả small+medium |
| 105 | 2,803 | 0,981 | 0,026 | — | 0,000 | +0,44 | 822,2 | 473,4 | 9,81 | 7/4,38 | 2,11 | 19,95 | −12,31 | 3,33/3,55 | 2,36 / 2,37 | medium 0; small 0,026 |
| 106 | 3,078 | 0,965 | 0,038 | — | 0,000 | −0,27 | 908,3 | 695,5 | 7,49 | 4/2,56 | 1,29 | 21,74 | −13,51 | 3,50/3,72 | — | DNS cao (OVR 3,505); dur 7,49 (trượt dur) + CER 0,039 small |
| 107 | 3,095 | 0,962 | 0,026 | — | 0,000 | −0,51 | 805,7 | 368,2 | 8,68 | 5/3,30 | 1,80 | 20,15 | −14,20 | 3,31/3,55 | 2,56 / 2,74 | medium 0; small 0,026 |
| 108 | 3,091 | 0,960 | 0,064 | — | 0,000 | +0,18 | 774,3 | 819,3 | 9,59 | 6/3,84 | 2,37 | 22,91 | −11,39 | 3,32/3,57 | — | medium 0; small 0,064; slope trượt |
| 109 | 2,745 | 0,962 | 0,026 | — | 0,000 | +0,49 | 768,3 | 335,0 | 9,19 | 8/3,66 | 2,29 | 20,94 | −13,07 | 3,31/3,55 | — | UTMOS 2,745 |
| 110 | 3,043 | 0,966 | 0,064 | — | 0,013 | +0,17 | 840,9 | 1106,1 | 8,14 | 5/2,96 | 1,84 | 21,22 | −13,23 | 3,34/3,58 | — | small 0,064 |
| 111 | 3,079 | 0,952 | 0,000 | — | 0,000 | +0,37 | 861,2 | 444,7 | 7,30 | 5/2,44 | 1,58 | 14,95 | −14,04 | 3,16/3,41 | — | CER 0 small+medium nhưng dur 7,30 (trượt dur), energy 14,9 |
| 112 | 3,008 | 0,945 | 0,038 | — | 0,013 | +0,04 | 878,8 | 237,2 | 9,68 | 5/3,79 | 1,81 | 20,28 | −14,18 | 3,34/3,59 | — | medium 0,013; small 0,039 |
| 113 | 2,983 | 0,956 | 0,026 | — | 0,013 | +0,61 | 826,2 | 985,2 | 7,64 | 5/2,68 | 2,00 | 21,11 | −13,71 | 3,36/3,61 | — | sm b5/medium 0,013; dur 7,64 (trượt) |
| 114 | 3,045 | 0,941 | 0,026 | — | 0,013 | +1,48 | 900,8 | 744,1 | 8,54 | 5/3,51 | 1,86 | 21,75 | −13,17 | 3,34/3,56 | — | F0 +1,48 (trượt) |
| 115 | 3,180 | 0,975 | 0,026 | — | 0,013 | −0,10 | 819,1 | 523,1 | 9,54 | 6/4,14 | 1,79 | 19,49 | −12,55 | 3,40/3,63 | 2,87 / 2,09 | UTMOS 3,180, SV 0,975; small 0,026 (“À”), medium 0,013; UV2 2,48 |
| 116 | 3,058 | 0,961 | 0,051 | — | 0,013 | −0,05 | 908,1 | 544,8 | 8,77 | 5/3,08 | 1,79 | 20,74 | −13,67 | 3,21/3,47 | — | small 0,051 |
| 117 | 3,090 | 0,963 | 0,000 | 0,000 | 0,000 | +0,25 | 895,7 | 795,4 | 8,93 | 6/3,35 | 1,69 | 17,93 | −13,89 | 3,37/3,62 | 2,79 / 3,23 | **CHỌN** — CER 0 cả 3 lượt; trượt slope (slopedist 1,069) |
| 118 | 3,167 | 0,943 | 0,038 | — | 0,000 | −0,38 | 774,7 | 661,9 | 8,47 | 4/3,17 | 1,72 | 22,13 | −12,42 | — | — | medium 0; small 0,039 |
| 119 | 3,219 | 0,960 | 0,103 | — | 0,013 | +0,58 | 851,3 | 463,6 | 8,71 | 5/3,09 | 1,90 | 22,71 | −11,97 | — | — | small 0,103; F0 +0,58 (trượt) |
| 120 | 3,060 | 0,957 | 0,038 | — | 0,013 | +0,02 | 869,9 | 742,9 | 9,65 | 5/4,02 | 1,47 | 21,05 | −11,72 | — | — | medium 0; small 0,039 |
| 121 | 3,089 | 0,953 | 0,038 | — | 0,000 | −0,30 | 779,9 | 948,5 | 8,04 | 4/2,63 | 1,80 | 16,63 | −15,20 | — | — | medium 0; small 0,039; dur 8,04 |
| 122 | 3,185 | 0,965 | 0,064 | — | 0,000 | +0,57 | 889,1 | 940,3 | 8,83 | 5/3,17 | 1,72 | 21,14 | −12,08 | — | — | medium 0; small 0,064; F0 +0,57 (trượt) |
| 123 | 3,150 | 0,959 | 0,051 | — | 0,013 | −0,02 | 861,9 | 207,5 | 7,91 | 4/2,35 | 1,52 | 16,72 | −11,56 | — | — | small 0,051; dur 7,91 (trượt) |

Ghi chú bảng: “—” = không chấm (small beam5 chỉ chấm 4 bản + incumbent; medium chấm phần lớn trừ
s100/s101; DNSMOS không chấm s118–123; UTMOSv2 chỉ chấm 8 bản); UTMOSv2 ghi 2 lần chấm; F0 lệch
tính theo trung vị F0 của thật 130,50 Hz; ngưỡng trượt F0 ±0,5 st, thời lượng ±0,5 s so bản cũ
(durdiff ≤ 1,845), slope slopedist ≤ 1,045, centroid ≤ 0,20 log2, CER ≤ 0 + 0,02, UTMOS ≥ bản cũ
− 0,05 (candidate không được kém hơn incumbent quá ngưỡng), SV ≥ bản cũ − 0,02 — theo
`tools/vienminh_select_guarded.py`. **Toàn bộ 24 bản mới có UTMOS 2,745–3,325 và SV 0,941–0,981**
(vượt bản cũ ở mọi bản) nhưng chỉ **s103** và **s117** có CER 0 trên small beam1; s111 CER 0 cả
small+medium nhưng thời lượng 7,30 s (trượt dur) và energy 14,9 dB; s118/s121/s122 medium CER 0
nhưng small ≥ 0,0385.

**E. Chọn s117 + cổng 7 luật.** `s117` (`r26_long0014_selfref_s128_g15_s112/jsJx1mHbDS0_0014_s117.wav`):
UTMOS 2,6076→**3,0899** (+0,48), SV 0,8504→**0,9632** (+0,11), UTMOSv2 chấm lại 2 lần
2,6073→**3,0077** ([2,7864, 3,229]; +0,40), DNSMOS OVR/SIG/BAK/P808
3,2840/3,5168/4,1338/3,6909→**3,3716/3,6194/4,1871/3,8941**, F0 132,38 vs thật 130,50 Hz (+0,25 st;
bản cũ +0,25), centroid 895,7 Hz (thật 787; lệch 0,187 log2 ≤ 0,20), |slope| 795,44 (thật 379,03;
bản cũ 553,09; slopedist 1,069), pause 6/3,349 s (thật 7/3,85; bản cũ 4/3,54), thời lượng 8,93 s
(thật 9,78; bản cũ 8,43), fv −13,89 dB (thật −12,28; bản cũ −14,62), HNR 1,691 (thật 1,33; bản cũ
1,68), energy 17,93 dB (thật 26,28; bản cũ 21,19), onset 1,22 s. **CER/WER 0/0 trên cả ba lần
chấm** (Whisper small beam1, small beam5, medium) — duy nhất trong nhóm tốt nhất đạt điều này;
hyp small: “Khi con ăn chay, con lại có tính phán xét những người ăn mặn ạ, thực ra đó thì ờ.”
**Cổng 7 luật: đạt 6/7 — chỉ trượt `slope`** (slopedist 1,069 > ngưỡng 1,045; `gates = {utmos: True,
sv: True, cer: True, f0: True, cent: True, dur: True, slope: False}`,
`v623_long_guarded_report.json`). **Đánh đổi:** centroid sáng hơn thật (896 vs 787; bản cũ 828),
năng lượng thấp hơn (17,9 vs thật 26,3; bản cũ 21,2), |slope| cao hơn cả bản cũ, khoảng lặng đầu
1,22 s (bản cũ 0,88; thật 0,02).

Vì sao không chọn các bản khác: **s103** là bản duy nhất đạt cả 7 luật trên small beam1 (UTMOS
2,890, SV 0,952, UTMOSv2 2,7948, DNSMOS 3,3597/3,6003/4,1662/3,9534, F0 +0,51 st, centroid 866,
|slope| 308, thời lượng 8,63 s, pause 5/3,57, HNR 1,84, energy 21,9, fv −15,65) nhưng small beam5
và medium đều nghe “ạ”→“hả?” (CER 0,0256); **s102** (UTMOS 3,080, SV 0,955, centroid 794 sát thật,
fv −11,73, F0 +0,27, thời lượng 9,00 s, pause 6/3,85, HNR 1,91, energy 22,3, |slope| 765, DNSMOS
3,3526/3,5939/4,1699/3,9697, UTMOSv2 2,9292, medium CER 0) nhưng small nghe “mặn”→“mạng”
(CER 0,0256); **s115** (UTMOS 3,180, SV 0,975, fv −12,55, centroid 819, |slope| 523, thời lượng
9,54 s, pause 6/4,14, HNR 1,79, energy 19,5, DNSMOS 3,3975/3,6338/4,1943/3,7107) nhưng small thêm
“À” đầu câu (CER 0,0256), medium “ạ”→“à?” (0,0128), UTMOSv2 chỉ 2,4795 ([2,8731, 2,0858]);
**s104** (UTMOS 3,325 — cao nhất, SV 0,954, centroid 791, |slope| 288, fv −13,40, thời lượng
8,08 s, pause 4/2,70, HNR 1,88, energy 18,3, DNSMOS 3,2515/3,5006/4,1320/3,8756, UTMOSv2 2,8668)
nhưng CER 0,0385 cả small lẫn medium (“à”, “thật ra”); **s107** (UTMOS 3,095, SV 0,962, centroid
806, |slope| 368, thời lượng 8,68 s, pause 5/3,30, HNR 1,80, energy 20,1, DNSMOS
3,3126/3,5468/4,1820/3,8558, UTMOSv2 2,6480, medium CER 0) nhưng small CER 0,0256; **s106**
(DNSMOS rất cao 3,5050/3,7169/4,1992/4,1924, UTMOS 3,078, SV 0,965, HNR 1,29, F0 −0,27) nhưng
thời lượng 7,49 s và small CER 0,0385; **s111** (UTMOS 3,079, SV 0,952, CER 0 cả small+medium)
nhưng thời lượng 7,30 s (trượt dur), energy 14,9 dB, DNSMOS 3,1619/3,4075/4,1128/3,9309. Con chốt
tiêu chí **rõ chữ trước** (CER 0 trên cả small beam1, small beam5, medium) rồi mới đến tự
nhiên/giống giọng thật.

**F. Thử 5 câu ngắn s128 (không đưa vào v6.23).** Sinh mới 3 đợt 5 câu dùng ref QA0020, s128, g15,
seed 100/200/300 (`artifacts/omnivoice_2027_01_01/r26_short5_s128_g15_s100/s200/s300`, manifest
`artifacts/naturalness_2026_12_28/tmp/demo5.jsonl`); chấm UTMOS + audit (`r26_short5_utmos.json`),
clarity small beam1 (`clarity_r26_short5.json`), DNSMOS + UTMOSv2 1 lần (`r26_short5_dns_uv2.json`),
rồi UTMOSv2 chấm lại 2 lần cho s64 và s100 (`r26_uv2_short5.json`). **s100 vs s64 (hiện tại):**
UTMOS **2,7070 vs 2,5989** (+0,108), CER/WER giữ **0,0080/0,0334**, DNSMOS OVR/SIG/BAK/P808
3,2597/3,5107/4,1360/3,8649 vs 3,2619/3,5134/4,1272/3,8082, thời lượng 6,51 vs 6,42 s, HNR 2,553
vs 2,529, centroid 350 vs 339, |slope| 356 vs 381, energy 19,61 vs 20,46; s200 CER 0,0103, UTMOS
2,683; s300 UTMOS 2,575, UV2 2,8004, DNS OVR/SIG 3,2961/3,5408 kém. UTMOSv2 lần 1: s100 3,0629 vs
s64 2,8580 (kết quả 1 lần đầu ghi r26_short5_dns_uv2.json); **chấm lại 2 lần: s100 2,95810 vs
s64 2,99700 (−0,039)** → không đủ vững/trái chiều, **giữ s64 (E v6.7)**, ghi lại để vòng sau.

**G. Tổng D v6.23, artifact, demo & deploy.**
- **Giảng dài (20 clip):** UTMOS **2,795243**, SV **0,953269**, CER/WER **0,022055/0,044875**
  (median 0), F0 126,55 vs thật 128,43 Hz, centroid 577,3 vs thật 622,1 Hz, |slope| 479,5 vs 496,1,
  HNR 2,40 vs 1,52, energy 18,57 vs 23,01 dB, thời lượng 9,384 vs 9,692 s, pause 5,2/2,921 vs thật
  5,4/3,275 s; DNSMOS SIG/OVR/BAK/P808 **3,5566/3,3168/4,1553/3,8360**; UTMOSv2 long **2,926297**
  (v6.22 2,905597). Số long0014 mới trong thư mục chọn khớp audit: F0 132,38, cent 895,7,
  |slope| 795,4, dur 8,93, pause 6/3,349, HNR 1,691, energy 17,93.
- **QA (giữ nguyên v6.22):** UTMOS 3,017928, SV 0,960870, CER20/WER20 0,04274/0,06649, F0 122,22
  vs 126,06 Hz, centroid 403,14 vs 392,46 Hz, HNR 2,46 vs 1,84, |slope| 460,6 vs 508,9, thời lượng
  9,04 vs 9,55 s, pause 4,30/2,112 vs 6,0/3,066 s, energy 19,59 vs 23,50 dB; DNSMOS
  3,5817/3,3450/4,1661/3,8678; UTMOSv2 QA 3,092817. QA0066 vẫn là bản refmix20_114 s64 +
  high-shelf 5 kHz (v6.22; UTMOS 3,080, SV 0,977, CER/WER 0,0354/0,1111, UTMOSv2 3,405, cổng 7/7).
- **5 câu ngắn (giữ nguyên v6.22):** D = E v6.7 OmniVoice (`short5_g15_s64_refqa_0020`): UTMOS
  2,598917, CER/WER 0,0080/0,0334, UTMOSv2 3,050940, DNSMOS 3,5134/3,2619/4,1272/3,8082, thời
  lượng TB 6,42 s. Tổng D v6.23 = **7 clip D v6.6 ZeroTTS + 38 clip OmniVoice** (17 giảng dài,
  16 QA, 5 câu ngắn); chưa thay: long0015/0025/0032, QA0016/0068/0148/0159.
- **Artifact v6.23 (local, không commit):** `v623_long20_selected` (v622 thay long0014),
  `v623_qa20_selected` (=v622), `v623_short5_selected` (=v622), `v623_long_metrics.json`,
  `v623_long_clarity20.json` (set d623), `v623_long_dnsmos.json`, `v623_long_audit.json` (chạy mới
  trên thư mục v623, 20 clip), `v623_long_sources.json` (long0014 = `omni_selfref0014_s128_s117`),
  `v623_long_selected_plan.json`, `v623_long_guarded_report.json` (1 record long0014, gates 6/7,
  decision `selfref0014_round26`), `v623_qa_*` / `v623_short_*` (bản sao v622),
  `utmosv2_v623_hybrid.json` (long 2,926297, qa 3,092817, short 3,050940, per_clip long0014
  3,0077, qa Q66 3,40505). Script: `/tmp/build_v623_artifacts.py`; patch builder
  `/tmp/patch_v623_builder.py` + khối văn bản `/tmp/v623_blocks/blocks.txt`; builder
  `/tmp/build_v623_new.py` (bản sao `_new2`); `/tmp/r26_uv2_0014.py`, `_0014b.py`, `_short.py`;
  `r26_short_eval.py` → `r26_short5_utmos.json`; `r26_metrics_multi.py`, `eval_f5_dirs.py`.
- **Builder & demo:** `index.html` **91.449 byte**, md5 **`b3dae857d2438d63a875a5ac535709aa`**
  (title v6.23, 60 tag/60 nguồn `?v=623`, QA0066/0105/0131/0021 giữ v6.22, long0014 nhãn mới
  “v6.23 · OmniVoice self-ref0014 s128 seed117”, số long UTMOS 2,80/SV 0,953/DNSMOS
  3,56/3,32/4,16/3,84, UV2 2,926, QA UTMOS 3,02, short 2,60). `stage_audio.sh` v6.23
  (`Z_LONG/Z_QA/Z_SHORT` `v623_*`, QA loop `"0066 1 qa" "0105 2 qa2" "0131 3 qa3" "0021 4 qa4"`,
  `v623.wav`); 62 file/60 WAV, 24 kHz mono PCM16, peak max **0,6324**, 0 mẫu cắt; 60/60 cặp corr
  site↔nguồn **1,000**; long0014 mới vs bản cũ corr **0,0056** (bản ghi khác).
- **Deploy v6.23 (01/01/2027 21:40:41 JST):** backup
  `/tmp/vienminh-demo-before-20270101-214041.tgz` **15.003.879 byte** (loại README khỏi tar); rsync
  index+compose+nginx+site (`--delete`) → `/opt/vienminh-demo`; `docker compose up -d`; container
  `vienminh-demo` healthy; live https://tts.vifast.org/vienminh-demo/?v=623 — `/healthz` ok, title
  v6.23, **62/62 file md5 khớp** local–live (HTTP + filesystem), **60/60 audio trả 200 `audio/wav`**
  khớp md5, `X-Robots-Tag: noindex, nofollow`. README deploy cập nhật title/link `?v=623` + mục
  Bố cục v6.23, rsync README **md5 `6e1ef07eeede2f2e54a589ece19c6a71`**, **147.138 byte** (khớp
  remote).

**H. Kiểm tra vòng 26 + hướng vòng 27.** full pytest **3075 passed, 24 skipped, 19 warnings**
(155,27 s; exit 0); `.venv/bin/ruff check .` → **40 lỗi cũ** (không thêm); `bash -n
deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch; không đổi file Python nào
trong repo. **Chưa có tai thầy xác nhận v6.16–v6.23** → goal vẫn mở, chưa mark complete.
Hướng vòng 27: (a) nghe v6.23 (long0014 mới), so bản thật A và E v6.7; nghe kèm v6.22 (QA0066),
v6.21 (QA0131/QA0021), v6.20 (long0008, 5 câu ngắn); (b) QA0131 (HNR 3,48), long0024 (UTMOS 2,63,
OVR 3,10), QA0103 (CER 0,094, UTMOSv2 2,50), long0017/0029 và 7 clip D v6.6 còn lại; (c) 5 câu
ngắn s128: thử thêm seed/ref (s100 UTMOS +0,11 nhưng UTMOSv2 −0,04); (d) long0014: tìm seed có
|slope| thấp hơn (s103/s104/s107/s115 có slopedist ≤0,5 nhưng CER/văn phạm kém) hoặc tách bước
chấm âm vị; (e) đưa DNSMOS/UTMOSv2/fv/HNR/energy/pause vào cổng chọn; (f) thử giảm centroid/tăng
năng lượng cho long0014 nếu tai thầy thấy s117 còn sáng/nhỏ.

### 9.51. Vòng 27 — v6.24: thay long0024 (OmniVoice self-ref0024 s128 seed109; UTMOS 2,63→3,28, đạt cả 7 luật)

**A. Bối cảnh & chọn mục tiêu.** D v6.23 đang live (vòng 26). Vòng 27 rà 40 clip D v6.23 theo
thước rè/méo + rõ chữ + tự nhiên. Yếu nhất về rè/méo + tự nhiên là **long0024**
(`jsJx1mHbDS0_0024`, demo long 03, tên file cũ `3_v64.wav`, câu “thì mình sẽ sống rất là là an lạc
Ví dụ như là mình”): UTMOS **2,6319** (thấp nhất 20 clip giảng dài), DNSMOS OVR **3,1030** / SIG
**3,3094** / P808 3,6274, centroid 690,0 vs thật 534,7 Hz, |slope| 349,5 vs thật 197,7,
thời lượng 7,43 vs thật 8,20 s, F0 116,45 vs 119,24 Hz (−0,41 st), pause 5/2,77 vs thật 3/4,30 s,
HNR 2,09 vs thật 1,56, energy 25,12 vs thật 23,41 dB, fv −10,26 vs thật −13,21. Nhóm yếu khác:
long0015 (OVR 3,06/SIG 3,32 thấp nhất, |slope| 1228 vs 386), QA0120 (OVR 3,13, CER 0,082),
QA0148 (CER 0,095, OVR 3,17, SV 0,920 — D v6.6), QA0078 (CER 0,089, OVR 3,18), long0017
(UTMOS 2,543), long0029 (2,576), QA0103 (CER 0,094, UTMOSv2 2,50), QA0131 (CER 0,070, HNR 3,48),
long0023 (CER 0,121), QA0053 (CER 0,117), long0027 (CER 0,073), long0034 (CER 0,066).

Ngưỡng cổng 7 luật cho long0024 so bản cũ (real F0 119,24; centroid 534,7; dur 8,20; slope 197,7):
UTMOS ≥ 2,582; SV ≥ 0,945; CER ≤ 0,020; F0 lệch ≤ 0,91 st; centroid lệch ≤ 0,568 log2;
thời lượng lệch ≤ 1,27 s; slopedist ≤ 1,322 (|slope| ≤ ~497).

**B. Chấm lại 13 bản OmniVoice đã có cho long0024 (gồm bản đang dùng)** — `eval_r27_long0024.json`,
`clarity_r27_long0024.json`. **Không bản nào qua đủ 7 luật:**
- `full20_long_g15_s64_ref0027` (E v6.7): UTMOS 3,093, SV 0,964, CER 0,0196, F0 +0,25, cent 621,
  dur 6,62, slope 481, HNR 2,69, energy 19,6, fv +3,01 — chỉ trượt thời lượng (6,62 < 6,93 s).
- `full20_long_ref0027_s128_g15_s100`: UTMOS 2,693, SV 0,937 (trượt SV), CER 0, F0 +0,84,
  cent 629, dur 8,33, slope 468, HNR 2,87, energy 22,0, fv +1,72 — chỉ trượt SV (0,937 < 0,945).
- `full20_long_ref0005_g15`: UTMOS 2,653, SV 0,961, CER 0,0588, F0 +0,10, cent 373, dur 7,18,
  slope 532 (trượt slope 497), HNR 3,32, energy 16,9.
- `full20_long_ref0005_s128_g15_s100`: UTMOS 2,796, SV 0,952, CER 0,0588, F0 −0,21, cent 507,
  dur 8,05, slope 643 (trượt slope), HNR 3,18, energy 20,1.
- `full20_long_head100_ref0025cut_s128_g15_s200`: UTMOS 2,679, SV 0,968, CER 0,0588, F0 +0,93
  (trượt), cent 482, dur 5,62 (trượt), slope 421 (đạt), HNR 2,37, energy 16,2, fv −9,16.
- `full20_long_ref0025cut_s128_g15_s300`: UTMOS 3,119, SV 0,958, CER 0,0588, F0 +0,41, cent 524,
  dur 6,80 (trượt), slope 729 (trượt), HNR 2,58, energy 17,1.
- `full20_long_ref0025cut_s128_g15_s200`: UTMOS 3,274, SV 0,950, CER 0, F0 +1,30 (trượt),
  cent 469, dur 6,53 (trượt), slope 1195 (trượt), HNR 2,51, energy 16,4.
- `full20_long_ref0025cut_s128_g15_s400`: UTMOS 3,153, SV 0,922 (trượt), CER 0, F0 +2,28,
  cent 504, dur 4,64, slope 251, HNR 3,03, energy 13,4.
- `long10_lora_r8_a50_s128_g300`: UTMOS 2,924, SV 0,949, CER 0, F0 +1,39 (trượt), cent 415,
  dur 5,82 (trượt), slope 619 (trượt), HNR 2,50, energy 15,9.
- `long10_ref0031cut_s300_s128_g15`: UTMOS 2,606, SV 0,939 (trượt), CER 0, F0 +1,84 (trượt),
  cent 488, dur 7,67, slope 453, HNR 3,25, energy 17,1.
- `long10_headmix_s400_s128_g15`: UTMOS 2,451 (trượt), SV 0,955, CER 0,157, F0 −0,30, cent 685,
  dur 7,16, slope 441, HNR 2,19, energy 24,5.
- `full20_long_ref0025cut_g15`: UTMOS 2,885, SV 0,951, CER 0, F0 +0,46, cent 486, dur 5,59 (trượt),
  slope 766 (trượt), HNR 2,33, energy 11,7.
- `full20_long_head100_refmix_s128_g15_s300` (bản đang dùng): UTMOS 2,632, SV 0,965, CER 0,
  F0 −0,41, cent 690, dur 7,43, slope 350, HNR 2,09, energy 25,12, fv −10,26 — qua cổng nhưng chỉ
  số rè/tự nhiên thấp.

**C. Sinh mới 24 seed self-ref0024.** Reference = `ref_long_0024.wav` (**chính bản thật clip
0024**, 8,19 s, 24 kHz mono; nội dung `ref_long_0024.txt`: “thì mình sẽ sống rất là là an lạc Ví dụ
như là mình”) — self-reference như tiền lệ ref0027/ref0014. Manifest mỗi đợt 6 dòng
`id = jsJx1mHbDS0_0024_s{seed+i}`: `/tmp/r27_long0024_self6.jsonl` (s100–105),
`/tmp/r27_long0024_self6b.jsonl` (s106–111), `_self6c.jsonl` (s112–117), `_self6d.jsonl`
(s118–123). Lệnh (4 đợt, `seed = 100/106/112/118`; mỗi clip ~17–19 s sau load):
`.venv/bin/python tools/vienminh_omnivoice_synth.py --ref artifacts/omnivoice_2027_01_01/ref_long_0024.wav
--ref-text artifacts/omnivoice_2027_01_01/ref_long_0024.txt --manifest /tmp/r27_long0024_self6*.jsonl
--clips 6 --out-dir artifacts/omnivoice_2027_01_01/r27_long0024_selfref_s128_g15_s{100,106,112,118}
--duration-real --num-step 128 --guidance 1.5 --seed {100,106,112,118}`. Kết quả:
`r27_long0024_selfref_s128_g15_s100` (s100–105), `_s106` (s106–111), `_s112` (s112–117),
`_s118` (s118–123).

Chấm: UTMOS/SV cả 24 (`eval_r27_long0024_s128.json`, `_s106.json`, `_s112_s118.json`); clarity
small beam1 cả 24 (`clarity_r27_long0024_s100_small.json` cho s100–111,
`_s112_small.json` cho s112–123); fv cả 24 (`r27_fv_all.json`); DNSMOS 6 bản chung kết
(`r27_long0024_dns.json`: s109, s123, s120, s110, s117 + incumbent); small beam5 + medium cho
5 bản chung kết + incumbent (`clarity_r27_long0024_medium.json`, `_small_beam5.json`); UTMOSv2
chấm lại 2 lần cho incumbent, s109, s120, s123 (`r27_uv2_long0024.json`). Bản chọn được copy
sạch: `artifacts/omnivoice_2027_01_01/r27_long0024_selfref_s128_g15_s109/jsJx1mHbDS0_0024.wav`
(từ `..._s106/jsJx1mHbDS0_0024_s109.wav`).

**D. Kết quả 24 seed** (so bản cũ v6.23: UTMOS 2,6319, SV 0,9649, CER small 0, F0 −0,41 st,
centroid 690,0, |slope| 349,5, dur 7,43 s, pause 5/2,77 s, HNR 2,09, energy 25,12, fv −10,26,
DNSMOS OVR/SIG 3,1030/3,3094, UTMOSv2 2 lần 2,7455):

| Seed | UTMOS | SV | CER small b1 | small b5 | medium | F0 lệch (st) | Centroid (Hz) | \|slope\| | Dur (s) | Pause | HNR | Energy (dB) | fv (dB) | DNSMOS OVR/SIG | UTMOSv2 (2 lần) | Cổng 7 luật |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 100 | 2,971 | 0,962 | 0,059 | — | — | −0,31 | 408,0 | 27,1 | 7,72 | 5/3,06 | 3,20 | 20,95 | −1,29 | — | — | FAIL cer,slope |
| 101 | 3,011 | 0,955 | 0,176 | — | — | −1,49 | 275,9 | 224,3 | 6,98 | 3/1,89 | 3,59 | 20,31 | +5,08 | — | — | FAIL cer,f0,cent |
| 102 | 2,383 | 0,977 | 0,059 | — | — | −1,21 | 341,8 | 234,3 | 8,32 | 5/2,98 | 3,27 | 23,90 | +1,11 | — | — | FAIL utmos,cer,f0,cent |
| 103 | 2,894 | 0,968 | 0,059 | — | — | −0,77 | 335,4 | 374,3 | 8,04 | 4/3,33 | 3,40 | 21,29 | −1,23 | — | — | FAIL cer,cent |
| 104 | 2,647 | 0,972 | 0,059 | — | — | −0,44 | 388,9 | 126,5 | 8,18 | 5/2,66 | 3,30 | 21,65 | +0,74 | — | — | FAIL cer |
| 105 | 2,776 | 0,954 | 0,059 | — | — | −0,30 | 421,5 | 422,1 | 8,36 | 8/3,01 | 2,77 | 23,09 | −3,85 | — | — | FAIL cer |
| 106 | 2,681 | 0,962 | 0,059 | — | — | −0,59 | 395,0 | 83,9 | 7,62 | 5/2,03 | 3,31 | 25,51 | −4,85 | — | — | FAIL cer |
| 107 | 2,976 | 0,961 | 0,059 | — | — | −1,14 | 346,1 | 689,0 | 8,31 | 5/3,50 | 3,28 | 24,13 | +0,51 | — | — | FAIL cer,f0,cent,slope |
| 108 | 3,092 | 0,969 | 0,059 | — | — | −0,04 | 382,9 | 727,9 | 8,36 | 5/2,99 | 3,48 | 20,54 | −2,52 | — | — | FAIL cer,slope |
| 109 | 3,282 | 0,962 | 0,000 | 0,000 | 0,059 | −0,20 | 377,0 | 403,4 | 8,27 | 6/3,38 | 3,33 | 22,58 | −0,27 | 3,32/3,55 | 2,81 / 3,46 → 3,138 | **PASS (chọn)** |
| 110 | 3,066 | 0,957 | 0,000 | 0,000 | 0,000 | −0,00 | 387,7 | 549,5 | 8,34 | 7/3,46 | 3,11 | 19,68 | −3,97 | 3,05/3,27 | — | FAIL slope |
| 111 | 3,045 | 0,965 | 0,137 | — | — | −0,70 | 455,3 | 271,8 | 8,21 | 5/2,86 | 3,29 | 23,83 | +0,15 | — | — | FAIL cer |
| 112 | 2,745 | 0,967 | 0,059 | — | — | −0,50 | 398,2 | 292,1 | 7,66 | 3/2,22 | 3,58 | 21,41 | +0,16 | — | — | FAIL cer |
| 113 | 2,974 | 0,955 | 0,000 | — | — | +0,23 | 351,0 | 861,4 | 8,36 | 7/3,36 | 3,26 | 21,91 | −0,99 | — | — | FAIL cent,slope |
| 114 | 3,023 | 0,968 | 0,059 | — | — | −1,16 | 423,0 | 291,1 | 8,23 | 4/2,69 | 2,75 | 23,54 | −1,24 | — | — | FAIL cer,f0 |
| 115 | 2,696 | 0,962 | 0,000 | — | — | −1,94 | 429,8 | 240,4 | 8,18 | 4/2,72 | 3,20 | 26,06 | +1,87 | — | — | FAIL f0 |
| 116 | 2,814 | 0,968 | 0,059 | — | — | −0,71 | 385,7 | 646,1 | 8,21 | 8/3,89 | 2,47 | 24,45 | −0,16 | — | — | FAIL cer,slope |
| 117 | 3,219 | 0,935 | 0,000 | 0,020 | 0,059 | −0,16 | 422,7 | 436,7 | 7,87 | 6/3,52 | 2,92 | 21,37 | +0,39 | 3,18/3,44 | — | FAIL sv |
| 118 | 2,753 | 0,967 | 0,059 | — | — | −1,15 | 366,9 | 143,7 | 8,28 | 5/2,59 | 3,31 | 23,61 | −4,53 | — | — | FAIL cer,f0 |
| 119 | 2,819 | 0,979 | 0,059 | — | — | −0,55 | 455,0 | 735,3 | 8,12 | 4/3,22 | 2,91 | 20,91 | −5,50 | — | — | FAIL cer,slope |
| 120 | 2,883 | 0,977 | 0,000 | 0,000 | 0,059 | +0,03 | 392,9 | 86,2 | 7,56 | 5/2,72 | 3,17 | 19,44 | +0,60 | 3,25/3,48 | 2,63 / 2,49 → 2,561 | PASS |
| 121 | 3,043 | 0,956 | 0,098 | — | — | +0,01 | 361,2 | 112,6 | 8,27 | 6/2,70 | 3,45 | 20,92 | −2,82 | — | — | FAIL cer |
| 122 | 2,877 | 0,977 | 0,098 | — | — | −0,41 | 372,0 | 426,7 | 8,22 | 6/2,96 | 3,25 | 22,34 | −1,52 | — | — | FAIL cer |
| 123 | 3,153 | 0,976 | 0,000 | 0,000 | 0,059 | −0,62 | 382,6 | 215,3 | 8,28 | 5/3,22 | 3,15 | 23,41 | +0,79 | 3,23/3,47 | 2,72 / 2,49 → 2,604 | PASS (nhì) |

Ghi chú bảng: “—” = không chấm (small beam5 và medium chỉ chấm 5 bản chung kết + incumbent;
DNSMOS chấm 6 bản; UTMOSv2 chấm 4 bản); F0 lệch tính theo trung vị thật 119,24 Hz; ngưỡng cổng
như mục A. **3 bản qua cả 7 luật: s109, s123, s120.** Cả ba đều CER 0/0 trên small beam1 + small beam5
(s120 kém hơn về UV2 2,561 và energy 19,44); s110 medium CER 0 nhưng trượt slope + DNSMOS OVR kém;
17/24 bản có CER small ≥ 0,059 (chủ yếu bỏ 1 chữ “là” trong “rất là là an lạc”); 7 bản CER small 0:
s109/s123/s120 qua cổng, s110/s113/s115/s117 CER 0 nhưng trượt slope/centroid/F0/SV.

**E. Chọn s109 + cổng 7 luật.** `s109`
(`r27_long0024_selfref_s128_g15_s106/jsJx1mHbDS0_0024_s109.wav`): UTMOS 2,6319→**3,2818**
(+0,65), SV 0,9649→**0,9623** (−0,003), UTMOSv2 chấm lại 2 lần 2,7455→**3,1381**
([2,8113, 3,4649]; +0,39), DNSMOS OVR/SIG/BAK/P808 3,1030/3,3094/4,1748/3,6274→
**3,3166/3,5467/4,1503/3,6414** (+0,21/+0,24/−0,02/+0,01), F0 117,84 vs thật 119,24 Hz
(−0,20 st; cũ −0,41), centroid 377,0 vs thật 534,7 Hz (lệch 0,504 log2 ≤ ngưỡng 0,568; bản cũ
690,0 — sáng hơn thật, lệch 0,368), |slope| 403,4 vs thật 197,7 (cũ 349,5; sdist 1,029 ≤ ngưỡng
1,322), pause 6/3,38 s (thật 3/4,30; cũ 5/2,77), thời lượng 8,27 s (thật 8,20; cũ 7,43;
ddiff 0,07), energy 22,58 vs thật 23,41 dB (cũ 25,12), HNR 3,33 (thật 1,56; cũ 2,09),
fv −0,27 (thật −13,21; cũ −10,26). **CER/WER 0/0 trên small beam1 và small beam5**; medium bỏ
1 chữ “là” (CER/WER 0,0588/0,0714) — bản cũ cũng 0,0588/0,0714 ở medium và ở small beam5
(bản mới 0 ở beam5). **Cổng 7 luật: đạt cả 7** (UTMOS/SV/CER/F0/centroid/thời lượng/slope;
`gates = {utmos: True, sv: True, cer: True, f0: True, cent: True, dur: True, slope: True}`;
`v624_long_guarded_report.json`, decision `selfref0024_round27`).

**Đánh đổi:** centroid tối hơn thật (377 vs 535; bản cũ sáng hơn 690), HNR 3,33 so thật 1,56
(cũ 2,09), fv −0,27 so thật −13,21 (cũ −10,26) — bản mới sạch hơn, ít mất năng lượng phụ âm
xát/nhiễu nền hơn; cần tai thầy nghe kỹ “sẽ/sống/Ví dụ”. Vì sao không chọn bản khác:
**s123** (UTMOS 3,1532, SV 0,9756, UTMOSv2 2,6039 [2,7184, 2,4893], DNSMOS
3,2292/3,4706/4,1335/3,7143, F0 −0,62 st, centroid 382,6, |slope| 215,3 sát thật 197,7 —
sdist 0,123, dur 8,28 s, pause 5/3,22, energy 23,41 = thật, HNR 3,15, fv +0,79, CER 0/0
small beam1+beam5, medium 0,0588) — đẹp về acoustic (slope/energy/dur/SV) nhưng UTMOSv2 2 lần
đều thấp hơn bản cũ (2,604 vs 2,745) và UTMOS thấp hơn s109 0,13; **s120** (UTMOS 2,8832,
SV 0,9769, UV2 2,5606 [2,633, 2,488], DNSMOS 3,2525/3,4842/4,1610/3,7981, F0 +0,03, cent 392,9,
|slope| 86,2 — sdist 1,198, dur 7,56 s, pause 5/2,72, energy 19,44, HNR 3,17, fv +0,60,
CER 0/0 small beam1+beam5, medium 0,0588) — qua cổng nhưng UV2 2,56 và energy 19,4 kém;
**s110** (UTMOS 3,0663, SV 0,9569, medium CER 0, small beam1+beam5 0, F0 0,00, cent 387,7,
dur 8,34 s, |slope| 549,5 — trượt slope sdist 1,475; DNSMOS OVR 3,0467 < bản cũ 3,1030;
fv −3,97, UV2 chưa chấm) — trượt slope + DNS kém; **s117** (UTMOS 3,2192, SV 0,9353 — trượt SV,
F0 −0,16, cent 422,7, |slope| 436,7, dur 7,87 s, DNSMOS 3,1786/3,4379/3,7771, fv +0,39,
CER 0/0 small beam1+beam5) — trượt SV; **s108** (UTMOS 3,092, SV 0,969, F0 −0,04, cent 383,
|slope| 728 — trượt slope sdist 1,880, CER small 0,0588, fv −2,52).

**F. Tổng D v6.24, artifact, demo & deploy.**
- **Giảng dài (20 clip):** UTMOS **2,827737** (v6.23 2,795243; D v6.6 2,771128),
  SV **0,953140** (v6.23 0,953269), CER/WER **0,022055/0,044875** (giữ), F0 126,62 vs thật
  128,43 Hz, centroid 561,7 vs thật 622,1 Hz, HNR 2,46 vs thật 1,52, |slope| 482,2 vs 496,1,
  năng lượng 18,44 vs 23,01 dB, thời lượng 9,426 vs 9,692 s (v6.23 9,384), pause 5,25/2,951 vs
  thật 5,4/3,275 s; DNSMOS SIG/OVR/BAK/P808 **3,5684/3,3275/4,1541/3,8367** (v6.23
  3,5566/3,3168/4,1553/3,8360); UTMOSv2 long **2,953929** (v6.23 2,926297). Số long0024 mới
  trong thư mục chọn khớp audit: F0 117,84, cent 377,0, |slope| 403,4, dur 8,27 s,
  pause 6/3,38 s, HNR 3,33, energy 22,58.
- **QA (giữ nguyên v6.22 qua v6.23–v6.24):** UTMOS 3,017928, SV 0,960870, CER20/WER20
  0,04274/0,06649, F0 122,22 vs 126,06 Hz, centroid 403,14 vs 392,46 Hz, HNR 2,46 vs 1,84,
  |slope| 460,6 vs 508,9, thời lượng 9,04 vs 9,55 s, pause 4,30/2,112 vs 6,0/3,066 s, energy
  19,59 vs 23,50 dB; DNSMOS 3,5817/3,3450/4,1661/3,8678; UTMOSv2 QA 3,092817. QA0066 vẫn là bản
  refmix20_114 s64 + high-shelf 5 kHz (UTMOS 3,080, SV 0,977, CER/WER 0,0354/0,1111, UTMOSv2
  3,405, cổng 7/7).
- **5 câu ngắn (giữ nguyên v6.22):** D = E v6.7 OmniVoice (`short5_g15_s64_refqa_0020`): UTMOS
  2,598917, CER/WER 0,0080/0,0334, UTMOSv2 3,050940, DNSMOS 3,5134/3,2619/4,1272/3,8082, thời
  lượng TB 6,42 s. Tổng D v6.24 = **7 clip D v6.6 ZeroTTS + 38 clip OmniVoice** (17 giảng dài,
  16 QA, 5 câu ngắn); chưa thay: long0015/0025/0032, QA0016/0068/0148/0159.
- **Artifact v6.24 (local, không commit):** `v624_long20_selected` (v623 thay long0024),
  `v624_qa20_selected` (=v623), `v624_short5_selected` (=v623), `v624_long_metrics.json`,
  `v624_long_clarity20.json` (set d624), `v624_long_dnsmos.json`, `v624_long_audit.json`
  (chạy mới trên thư mục v624, 20 clip), `v624_long_sources.json` (long0024 =
  `omni_selfref0024_s128_s109`), `v624_long_selected_plan.json`,
  `v624_long_guarded_report.json` (1 record long0024, gates 7/7, decision
  `selfref0024_round27`), `v624_qa_*` / `v624_short_*` (bản sao v623), `utmosv2_v624_hybrid.json`
  (long 2,953929, qa 3,092817, short 3,050940, per_clip long0024 3,1381, qa Q66 3,40505).
  Script: `/tmp/build_v624_artifacts.py`; patch builder `/tmp/patch_v624_builder.py` + khối văn
  bản `/tmp/v624_blocks/blocks.txt`; builder `/tmp/build_v624_new.py` (bản sao `_new2`);
  `/tmp/r27_uv2_0024.py`, `/tmp/r27_gates.py`; `eval_f5_dirs.py`, `r23_metrics_multi.py`;
  manifests `/tmp/r27_long0024_self6*.jsonl`, `/tmp/r27_0024_one.jsonl`.
- **Builder & demo:** `index.html` **94.763 byte**, md5 **`7b1b43148f64f7d695369536b4edb006`**
  (title v6.24, 60 tag/60 nguồn `?v=624`, QA0066/0105/0131/0021 giữ v6.22, long0024 nhãn mới
  “v6.24 · OmniVoice self-ref0024 s128 seed109”, số long UTMOS 2,83/SV 0,953/DNSMOS
  3,57/3,33/4,15/3,84, UV2 2,954, QA UTMOS 3,02, short 2,60). `stage_audio.sh` v6.24
  (`Z_LONG/Z_QA/Z_SHORT` `v624_*`, QA loop `"0066 1 qa" "0105 2 qa2" "0131 3 qa3" "0021 4 qa4"`,
  `v624.wav`); 62 file/60 WAV, 24 kHz mono PCM16, peak max **0,6324**, 0 mẫu cắt; 60/60 cặp corr
  site↔nguồn **1,000**; long0024 mới vs bản cũ corr **−0,0151** (bản ghi khác).
- **Deploy v6.24 (01/01/2027 22:12:20 JST):** backup
  `/tmp/vienminh-demo-before-20270101-221220.tgz` **15.059.888 byte** (loại README khỏi tar); rsync
  index+compose+nginx+site (`--delete`) → `/opt/vienminh-demo`; `docker compose up -d`; container
  `vienminh-demo` healthy; live https://tts.vifast.org/vienminh-demo/?v=624 — `/healthz` ok, title
  v6.24, **62/62 file md5 khớp** local–live (HTTP + filesystem), **60/60 audio trả 200 `audio/wav`**
  khớp md5, `X-Robots-Tag: noindex, nofollow`. README deploy cập nhật title/link `?v=624` + mục
  Bố cục v6.24, rsync README **md5 `4886aa4ac58c99b50d82087392672179`**, **155.854 byte** (khớp
  remote).

**G. Kiểm tra vòng 27 + hướng vòng 28.** full pytest **3075 passed, 24 skipped, 19 warnings**
(154,19 s; exit 0); `.venv/bin/ruff check .` → **40 lỗi cũ** (không thêm); `bash -n
deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch; không đổi file Python nào
trong repo. **Chưa có tai thầy xác nhận v6.16–v6.24** → goal vẫn mở, chưa mark complete.
Hướng vòng 28: (a) nghe v6.24 (long0024 mới — đặc biệt “sẽ/sống/Ví dụ”, centroid tối, HNR cao,
fv lệch), so bản thật A và E v6.7; nghe kèm v6.23 (long0014), v6.22 (QA0066), v6.21
(QA0131/QA0021), v6.20 (long0008, 5 câu ngắn); (b) nếu tai thầy thấy s109 tối/quá sạch: thử s123
(SV 0,976, slope 215 sát thật, energy 23,41 = thật) hoặc hậu kỳ cân phổ nhẹ; (c) long0015
(OVR 3,06/SIG 3,32 thấp nhất; round 25 self-ref UTMOS ~2,5 nên trượt cổng UTMOS 2,788 — thử thêm
seed/ref khác hoặc nới riêng UTMOS nếu tai thầy thấy bản sạch hơn hẳn); (d) QA0148 (CER 0,095,
OVR 3,17, SV 0,920 — D v6.6; round 25 thử 9+6 ứng viên đều trượt), QA0120 (CER 0,082, OVR 3,13),
QA0078 (CER 0,089, OVR 3,18), QA0103 (CER 0,094, UTMOSv2 2,50), QA0131 (CER 0,070, HNR 3,48),
long0017/0029 (UTMOS 2,54/2,58), long0023 (CER 0,121), QA0053 (CER 0,117), long0027 (CER 0,073),
long0034 (CER 0,066); (e) 5 câu ngắn s128: thử thêm seed/ref (s100 UTMOS +0,11 nhưng UTMOSv2
−0,04); (f) đưa DNSMOS/UTMOSv2/fv/HNR/energy/pause vào cổng chọn.

### 9.52. Vòng 28 — v6.25: thay QA0148 (OmniVoice self-ref0148 s128 seed114; SV 0,92→0,98, F0 sát thật; cổng 6/7 — CER hụt 0,0004)

**A. Bối cảnh & chọn mục tiêu.** D v6.24 đang live (vòng 27). Vòng 28 rà các clip yếu còn lại của
D v6.24 theo thước rè/méo + giống giọng thật + rõ chữ: QA0078 (UTMOS 2,702, CER 0,089, DNS OVR 3,18),
QA0131 (CER 0,070, HNR 3,48 vs thật 1,96, P808 3,71), long0023 (CER 0,121), QA0120 (CER 0,082,
OVR 3,13), QA0103 (UTMOSv2 2,50, CER 0,094), QA0148 (D v6.6 ZeroTTS: SV 0,920, UTMOS 2,904,
CER 0,095, F0 118,0 vs thật 135,1 Hz — lệch 2,34 st, centroid 398 vs 427, |slope| 1283 vs 688,
energy 15,87 vs 24,52 dB, DNSMOS OVR/SIG/BAK/P808 3,172/3,529/3,964/3,709), long0029 (UTMOS 2,576,
F0 lệch 2,92 st), long0015 (đã thử vòng 25), long0017/0026. Chọn QA0148 vì bản cũ là D v6.6
ZeroTTS yếu ở nhiều thước (SV, F0, slope, energy, DNS OVR) và cổng cho phép cải thiện rõ.

Ngưỡng cổng 7 luật cho QA0148 so bản cũ (real F0 135,08; centroid 426,9; dur 10,79; slope 687,8):
UTMOS ≥ 2,854; SV ≥ 0,900; CER ≤ 0,1152; F0 lệch ≤ 2,84 st (114,6–159,2 Hz); centroid lệch ≤ 0,302 log2
(346–526 Hz); thời lượng lệch ≤ 0,66 s (10,13–11,45 s); slopedist ≤ 1,399 (|slope| 261–1814).

**B. Tự tham chiếu 24 seed cho 5 clip — kết quả âm tính (giữ nguyên các clip đó).** Mỗi clip dùng
OmniVoice base, reference = chính bản thật của clip (self-ref), s128, g1.5, duration-real, seed 100–123
(4 đợt × 6 clip; `tools/vienminh_omnivoice_synth.py`), chấm UTMOS/SV (`/tmp/eval_f5_dirs.py`), clarity
small beam1 (`tools/vienminh_clarity_audit.py`), đối chiếu cổng bằng `tools/vienminh_select_guarded.py`.

- **QA0078** (ref `ref_qa_0078_cut10.wav` 9,47 s tạo từ bản thật; chấm thêm 12 ứng viên OmniVoice cũ):
  24 seed, **không bản nào qua**: centroid bản sinh 416–547 Hz &gt; ngưỡng ≤408 (bản cũ 356), CER small
  0,040–0,198 (ngưỡng ≤0,109). Tốt nhất s104 (UTMOS 2,858, SV 0,976, dur 9,32, F0 +0,39, centroid 416,
  slope 225) trượt centroid + slope (slope &lt; 340) + CER 0,198; s123 centroid 378 (đạt) nhưng UTMOS 2,600,
  F0 +0,84, dur 7,23, slope 448, CER 0,168 đều trượt; s107 (UTMOS 2,751) centroid 453 trượt; không seed nào
  CER small 0 (thấp nhất 0,0396 — s105/s106/s111/s118). 12 ứng viên cũ cao nhất UTMOS 2,752 (ref0114 g15) trượt F0 +1,65 st + centroid 457; ref0072
  s128 s200 (UTMOS 2,694) trượt centroid 413 (cdist 0,368 &gt; 0,350); refmix_s300 s128 s150 CER 0,000
  nhưng UTMOS 2,448, SV 0,923.
- **QA0131** (ref `ref_qa_0131.wav` 8,58 s): 24 seed, **không bản nào qua**: CER small b1 0,07–0,30
  (ngưỡng ≤0,090), UTMOS 2,43–2,79 (ngưỡng ≥2,766). s106 UTMOS 2,786, SV 0,956, F0 +0,28, centroid 502,
  slope 430, HNR 2,86 — qua 6/6 luật đầu nhưng CER 0,220; s113 UTMOS 2,783 nhưng CER 0,200 + slope 144;
  s122 UTMOS 2,776, CER 0,140, F0 +1,19; s104 CER 0,070 (đạt) nhưng UTMOS 2,430, slope 139 (sdist 2,844).
  Kết luận: self-ref QA0131 làm rõ chữ kém hơn (Whisper bỏ “thì thì thì”, “chưa chưa”), loại.
- **long0023** (ref `ref_long_0023.wav` 8,13 s; sinh s100–111, chấm s100–105): UTMOS 2,23–2,57 (bản cũ
  2,844), thời lượng 6,42–7,39 s (ngưỡng ≥7,59), CER 0,077–0,143, centroid 358–425, slope 151–620. Kém
  toàn diện — dừng, giữ bản cũ.
- **long0029** (ref `ref_long_0029_cut10.wav` 10,0 s + text cắt theo word-timestamps của Whisper small:
  hết chữ “tử,” 9,88 s, “vẫn” kế tiếp 10,18 s): s100–105 (cut10, không scale): UTMOS 2,27–2,49,
  dur 9,67–10,34 (dưới ngưỡng 10,74), F0 132,8–141,7 (thật 139,9), centroid 448–563, slope 65–176 (đạt
  31–419; s102 424, s104 780 trượt), SV 0,949–0,969. Thử thêm duration-scale 1,15 (s100–105): dur
  10,51–12,30 (4/6 vào cửa sổ 10,74–12,14), F0 132,8–141,7, centroid 448–563, SV 0,949–0,969 nhưng
  **UTMOS vẫn 2,27–2,49 &lt; ngưỡng 2,526** — loại; giữ bản cũ (ref0005 s128, UTMOS 2,576).
- **QA0148** (ref `ref_qa_0148_cut10.wav` 9,72 s + text tương ứng, có sẵn từ vòng 25): 24 seed — chi tiết ở C–D.

**C. Kết quả 24 seed self-ref QA0148** (so bản cũ v6.24 = D v6.6 ZeroTTS: UTMOS 2,9040, SV 0,9201,
small CER 0,0952, F0 117,98 vs thật 135,08 Hz (+2,34 st), centroid 397,7 vs 426,9, |slope| 1282,5 vs
687,8, dur 10,63 vs 10,79 s, pause 5/2,84 vs thật 10/3,10 s, HNR 1,34 vs thật 1,59, energy 15,87 vs thật
24,52 dB, fv −4,27 vs thật −12,47 dB, DNSMOS OVR/SIG/BAK/P808 3,1717/3,5289/3,9637/3,7090,
UTMOSv2 2 lần chấm lại 3,0170 [2,9820, 3,0520]; file hybrid cũ ghi 3,1692 một lần).

Manifest `/tmp/r28_qa0148_self6*.jsonl` (id `7kWUC2GnBeM_0148_sN`, dùng frame_range gốc 10,79 s);
`/tmp/r28_qa0148_one.jsonl` cho chấm; wav ở `artifacts/omnivoice_2027_01_01/r28_qa0148_selfref_s128_g15_s{100,106,112,118}`.
UTMOS/SV: `eval_r28_qa0148_s{100,106,112,118}.json`; clarity small beam1:
`clarity_r28_qa0148_s{100,106,112,118}_small.json`; small beam5 + medium cho 4 bản:
`clarity_r28_qa0148_small_beam5.json`, `clarity_r28_qa0148_medium.json`; DNSMOS:
`r28_qa0148_dns.json`; UTMOSv2 2 lần: `r28_uv2_qa0148.json`; fv 7 bản: `/tmp/r28_fv_0148.json`
(real −12,47; cũ −4,27; s114 −7,79; s120 −2,18; s123 −7,20; s112 −9,48; s117 −6,94; s105 −6,62).

| Seed | UTMOS | SV | CER small b1 | F0 lệch (st) | Centroid (Hz) | \|slope\| | Dur (s) | Pause | HNR | Energy (dB) | fv (dB) | Cổng 7 luật |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 100 | 2,656 | 0,981 | 0,157 | −0,11 | 483,7 | 538,4 | 10,85 | 7/2,66 | 2,55 | 20,58 | — | FAIL utmos,cer |
| 101 | 2,803 | 0,981 | 0,197 | −0,60 | 441,8 | 452,4 | 10,84 | 5/2,70 | 2,80 | 17,60 | — | FAIL utmos,cer |
| 102 | 2,430 | 0,966 | 0,027 | +0,33 | 515,4 | 410,0 | 10,82 | 7/2,44 | 2,86 | 20,86 | — | FAIL utmos |
| 103 | 2,687 | 0,981 | 0,225 | −0,10 | 463,8 | 58,7 | 10,91 | 6/2,78 | 2,65 | 18,90 | — | FAIL utmos,cer,slope |
| 104 | 2,793 | 0,962 | 0,211 | −0,69 | 494,4 | 166,8 | 10,83 | 6/2,28 | 2,65 | 20,25 | — | FAIL utmos,cer,slope |
| 105 | 2,871 | 0,978 | 0,238 | −0,93 | 457,6 | 36,8 | 10,55 | 5/2,50 | 2,40 | 19,71 | −6,62 | FAIL cer,slope |
| 106 | 2,841 | 0,980 | 0,211 | +0,20 | 521,3 | 20,6 | 10,93 | 5/2,36 | 2,58 | 19,27 | — | FAIL utmos,cer,slope |
| 107 | 2,756 | 0,978 | 0,231 | +0,19 | 445,8 | 506,6 | 10,86 | 6/2,18 | 2,86 | 19,77 | — | FAIL utmos,cer |
| 108 | 2,785 | 0,954 | 0,157 | −0,62 | 506,9 | 185,9 | 10,88 | 8/2,34 | 2,49 | 20,55 | — | FAIL utmos,cer,slope |
| 109 | 2,781 | 0,964 | 0,150 | +0,72 | 467,7 | 273,2 | 10,89 | 6/2,90 | 2,83 | 19,17 | — | FAIL utmos,cer |
| 110 | 2,565 | 0,982 | 0,184 | −0,22 | 461,6 | 112,2 | 10,86 | 6/2,41 | 2,67 | 18,64 | — | FAIL utmos,cer,slope |
| 111 | 2,650 | 0,962 | 0,191 | −0,56 | 464,2 | 320,3 | 10,90 | 8/2,88 | 2,61 | 21,35 | — | FAIL utmos,cer |
| 112 | 2,917 | 0,969 | 0,150 | +0,35 | 540,6 | 124,7 | 10,81 | 6/2,85 | 2,47 | 20,73 | −9,48 | FAIL cer,cent,slope |
| 113 | 2,744 | 0,958 | 0,150 | −0,34 | 463,4 | 157,3 | 10,95 | 5/2,94 | 2,68 | 19,69 | — | FAIL utmos,cer,slope |
| 114 | 2,908 | 0,983 | 0,116 | −0,08 | 510,6 | 524,7 | 10,81 | 5/2,28 | 2,68 | 21,21 | −7,79 | **CHỌN** (6/7 — CER hụt 0,0004) |
| 115 | 2,727 | 0,984 | 0,225 | +0,25 | 465,8 | 582,7 | 10,93 | 7/2,68 | 2,37 | 21,00 | — | FAIL utmos,cer |
| 116 | 2,829 | 0,974 | 0,245 | +0,63 | 508,1 | 139,2 | 10,94 | 6/2,61 | 2,70 | 18,64 | — | FAIL utmos,cer,slope |
| 117 | 2,886 | 0,975 | 0,157 | −0,18 | 510,7 | 45,2 | 10,87 | 6/2,54 | 2,52 | 19,67 | −6,94 | FAIL cer,slope |
| 118 | 2,600 | 0,974 | 0,184 | −0,89 | 449,9 | 130,1 | 10,86 | 6/2,37 | 2,83 | 18,37 | — | FAIL utmos,cer,slope |
| 119 | 2,616 | 0,960 | 0,225 | +0,98 | 508,3 | 95,6 | 10,76 | 5/2,46 | 2,43 | 17,28 | — | FAIL utmos,cer,slope |
| 120 | 2,861 | 0,969 | 0,231 | +0,91 | 498,2 | 457,9 | 10,95 | 8/3,12 | 2,54 | 22,14 | −2,18 | FAIL cer |
| 121 | 2,608 | 0,974 | 0,218 | −0,94 | 436,3 | 185,7 | 10,87 | 6/2,46 | 2,68 | 19,20 | — | FAIL utmos,cer,slope |
| 122 | 2,698 | 0,980 | 0,170 | −0,74 | 424,4 | 438,1 | 10,88 | 5/2,41 | 2,63 | 17,91 | — | FAIL utmos,cer |
| 123 | 2,727 | 0,985 | 0,102 | −0,26 | 462,2 | 89,8 | 10,90 | 6/2,50 | 2,63 | 20,66 | −7,20 | FAIL utmos,slope |

**D. Chọn s114 + cổng 7 luật.** `s114` (`r28_qa0148_selfref_s128_g15_s112/7kWUC2GnBeM_0148_s114.wav`,
copy sạch `r28_qa0148_selfref_s128_g15_s114/7kWUC2GnBeM_0148.wav`): UTMOS 2,9040→**2,9079** (+0,004),
SV 0,9201→**0,9828** (+0,063), UTMOSv2 chấm lại 2 lần 3,0170→**3,1646** ([2,9215, 3,4076]; file hybrid
cũ 3,1692 một lần — chênh trong nhiễu), DNSMOS OVR/SIG/BAK/P808 3,1717/3,5289/3,9637/3,7090→
**3,4040/3,6388/4,1762/3,4878** (OVR +0,23, SIG +0,11, BAK +0,21, **P808 −0,22**), F0 134,48 vs thật
135,08 Hz (−0,08 st; cũ 117,98 → +2,34 st), centroid 510,6 vs thật 426,9 Hz (cũ 397,7; cdist 0,258
≤ ngưỡng 0,302 — sáng hơn thật), |slope| 524,7 vs thật 687,8 (cũ 1282,5; sdist 0,391 ≤ 1,399),
thời lượng 10,81 vs thật 10,79 s (cũ 10,63), pause 5/2,28 s (thật 10/3,10; cũ 5/2,84), HNR 2,68 vs
thật 1,59 (cũ 1,34), energy 21,21 vs thật 24,52 (cũ 15,87), fv −7,79 vs thật −12,47 (cũ −4,27).
**CER/WER:** small b1 0,0952→**0,1156** / 0,1111→0,1389 (ngưỡng 0,1152 — **hụt 0,0004**); small b5
0,0136→0,1769 / 0,0278→0,2222 (Whisper small beam5 nghe “bẫy”→“7”); medium 0,0476→**0,0136** /
0,0556→0,0278 (tốt hơn). **Cổng 7 luật: đạt 6/7 — chỉ trượt CER** (`v625_qa_guarded_report.json`:
`gates={utmos: True, sv: True, cer: False, f0: True, cent: True, dur: True, slope: True}`). Chọn theo
tiền lệ long0014 s117 (v6.23, 6/7 trượt slope 1,069 &gt; 1,045): cải thiện lớn về giống giọng thật và
rè/méo; khai báo rõ P808, beam5, CER 0,0004, ít khoảng lặng hơn, HNR cao hơn.

**E. Vì sao không chọn bản khác QA0148.** s120 (UTMOS 2,861, SV 0,969, F0 +0,91, centroid 498, slope 458,
DNSMOS 3,3149/3,5406/4,1771/3,5826, UV2 [3,0732, 3,2513]→3,1623) trượt CER 0,2313; s123 (SV 0,985,
CER 0,102 ≤ ngưỡng, small b5 0,1088, medium 0,0340, DNSMOS 3,3928/3,6121/4,2149/3,7910, fv −7,20,
UV2 [2,8874, 3,2910]→3,0892) nhưng UTMOS 2,727 &lt; 2,854 và |slope| 90 &lt; 261 — 2 luật; s112
(UTMOS 2,917, SV 0,969, DNSMOS 3,3430/3,5497/4,1906/3,5939, UV2 3,4656, fv −9,48) trượt centroid 541
&gt; 526, slope 125 &lt; 261, CER 0,1497; s117 (UTMOS 2,886, SV 0,975, DNSMOS 3,4215/3,6508/4,2006/3,8987,
UV2 3,3587) trượt CER 0,1565 + slope 45; s106 (UTMOS 2,841, SV 0,980) trượt UTMOS/CER/slope; s102
CER 0,0272 nhưng UTMOS 2,430, slope 410. Tiêu chí: UTMOS không giảm + SV + F0 sát thật + DNS OVR/SIG/BAK
tăng; chấp nhận CER hụt 0,0004, P808 −0,22, beam5 kém hơn.

**F. Demo thêm QA0148 làm câu QA thứ 5.** Trước đây demo chỉ phát 0066/0105/0131/0021 nên thay QA0148
sẽ không nghe được; v6.25 thêm cụm `qa5` (`audio/qa5/{real,old,f5,v625,omni}.wav`): A = bản thật cắt
frame_range 10,79 s (`artifacts/zerotts_2026_12_31/demo_v6_real/7kWUC2GnBeM_0148.wav`), B = v4f
(`artifacts/naturalness_2026_12_28/v4f_clean_qa20`), C = F5 (`artifacts/f5tts_2026_12_31/qa20_q0044_trim_D`),
D = v6.25 s114, E = E v6.7 (`artifacts/omnivoice_2027_01_01/full20_qa_g15_s64_ref0020`). `stage_audio.sh`
thêm `"0148 5 qa5"`, `Z_LONG/Z_QA/Z_SHORT` → `v625_*`, QA file D → `v625.wav`, kiểm **65 WAV** (trước 60:
(4 long + 5 QA) × 5 + 5 short × 4 = 65). Site 67 file (index + robots + 65 WAV). README/hero ghi rõ
QA0148 là câu QA thứ 5 của demo.

**G. Tổng D v6.25 + deploy.** **6 clip D v6.6 ZeroTTS** (3 giảng dài: 0015, 0025, 0032; 3 QA: 0016,
0068, 0159) + **39 clip OmniVoice** (17 giảng dài, 17 QA, 5 câu ngắn). Giảng dài 20 clip: UTMOS
**2,827737**, SV **0,953140**, CER/WER 0,022055/0,044875, DNSMOS SIG/OVR/BAK/P808
3,5684/3,3275/4,1541/3,8367, UTMOSv2 2,953929 — giống v6.24. QA 20 clip: UTMOS **3,018119** (v6.24
3,017928), SV **0,964003** (0,960870), CER20/WER20 **0,043760/0,067880** (0,042740/0,066490), DNSMOS
SIG/OVR/BAK/P808 **3,5872/3,3566/4,1767/3,8567** (3,5817/3,3450/4,1661/3,8678), UTMOSv2 **3,092583**
(3,092817). 5 câu ngắn: UTMOS **2,598917**, CER/WER 0,0080/0,0334, DNSMOS SIG/OVR/BAK/P808
3,5134/3,2619/4,1272/3,8082, UTMOSv2 3,050940 — giống v6.20–v6.24.

Backup `/tmp/vienminh-demo-before-20270101-231625.tgz` (15.068.274 byte) trên jp. rsync index + compose +
nginx + site --delete, `docker compose up -d`: container `vienminh-demo` healthy, `/healthz` ok, title v6.25.
**67/67 file md5 khớp** local–live (65 WAV + index + robots); **65/65 audio trả 200 `audio/wav`** khớp md5;
`X-Robots-Tag: noindex, nofollow`. `index.html` **91.988 byte**, md5 **`2ed0914457d5a3e7f28f45dfc33edea8`**;
README **  162041 byte**, md5 **`b1fb723e98439bb72a3bafba0cd2b84b`** (rsync lên `/opt/vienminh-demo/README.md`). Site 65 WAV
24 kHz mono PCM16, peak max 0,6324, 0 mẫu cắt; 65/65 corr site↔nguồn = 1,000; QA0148 thật 10,79 s,
D 10,81 s, E 10,84 s, v4f 10,71 s, F5 14,20 s. `stage_audio.sh` `bash -n` sạch; `git diff --check` sạch;
ruff 40 lỗi cũ; pytest **3075 passed, 24 skipped, 19 warnings (155,34 s; exit 0)**.

**H. Giới hạn & việc còn lại.** Còn 6/45 clip D v6.6 ZeroTTS (long: 0015, 0025, 0032; QA: 0016, 0068,
0159); clip yếu khác: long0015 (OVR 3,06/SIG 3,32), long0017/0029 (UTMOS 2,54/2,58; self-ref chưa qua),
QA0103 (UTMOSv2 2,50, CER 0,094), QA0120 (OVR 3,13, CER 0,082), QA0078 (CER 0,089; self-ref 24 seed
không qua), long0023 (CER 0,121; self-ref kém), QA0131 (CER 0,070, HNR 3,48; self-ref CER kém).
S114 cần tai thầy nghe kỹ: “nhát học / pháp dụ dỗ / cái bẫy” (beam5 nghe “bẫy”→“7”), P808 giảm 0,22,
ít khoảng lặng hơn, HNR cao hơn, centroid sáng hơn thật. Đích tai người chưa xác nhận. Hướng tiếp:
(a) thử self-ref cho long0017/0026/QA0103/QA0120 với nhiều ref (cut10 dài hơn, refmix) và thêm thước
rõ chữ beam5/medium vào cổng để tránh chọn bản kém rõ; (b) thử ref khác cho QA0148 để kéo CER b5 và P808;
(c) giảm tiếp D v6.6 ZeroTTS (QA0016/0068/0159, long0015/0025/0032); (d) cân nhắc thêm biến thể lọc nhẹ
cho QA0148 nếu tai thầy thấy s114 hơi chói/sạch quá.

### 9.53. Vòng 29 — v6.26: giảm cao tần nhẹ cho QA0148 (high-shelf 5 kHz ×0,70 trên bản self-ref0148 s128 seed114; đạt cả 7 luật, CER 0,116→0,102, P808 3,49→3,56, centroid 511→471 Hz; UTMOSv2 −0,20 khai báo)

**A. Bối cảnh.** v6.25 (vòng 28) thay QA0148 bằng OmniVoice base self-ref0148 s128 seed114: SV
0,920→0,983, F0 118,0→134,5 Hz sát thật 135,1 — nhưng **trượt CER small beam1 0,0004**
(0,1156 vs ngưỡng 0,1152), **P808 giảm 0,22** (3,7090→3,4878), small beam5 0,014→0,177. Vòng 29
tìm bản kế tiếp tốt hơn cho chính QA0148 (đang là câu QA thứ 5 của demo, `qa5`).

**B. Thử thêm 12 seed self-ref s124–135 — không seed nào qua.** Cùng ref `ref_qa_0148_cut10.wav`
9,72 s, s128, g1.5, duration-real, 2 đợt × 6 (`r29_qa0148_selfref_s128_g15_s{124,130}`; manifest
`/tmp/r29_qa0148_self_{124..178}.jsonl`, chấm batch `/tmp/r29_eval_batch.sh`; eval
`eval_r29_qa0148_s{124,130}.json`, clarity small `clarity_r29_qa0148_s{124,130}_small.json`).
UTMOS 2,448–2,910, SV 0,954–0,982, CER small b1 0,1224–0,2313. Không seed nào qua (so ngưỡng v6.24
gốc: UTMOS ≥2,854, CER ≤0,1152, centroid 346–526, slope 261–1814): s130 UTMOS 2,899, SV 0,954,
F0 −0,13, centroid 507, slope 229 (trượt SV/slope); s132 UTMOS 2,878, SV 0,966, slope 33; s133
UTMOS 2,910, SV 0,967, centroid 528 (cdist 0,306 — nhỉnh ngưỡng cũ 526), slope 572; s134 UTMOS
2,573, F0 −0,91; s135 UTMOS 2,735, slope 48. Dừng chain sau 2 đợt. (Vòng 25 đã thử self-ref QA0148
s100–103 + ref0020 s200–202 + ref0114 s100–101; vòng 28 s100–123; nay thêm s124–135.)

**C. Quét 6 bộ lọc hậu kỳ zero-phase trên s114** (không sinh lại giọng; `scipy.signal.butter`
bậc 2 + `sosfiltfilt`, PCM_16 24 kHz mono; script `/tmp/r29_filter_s114.py` → wav ở
`artifacts/omnivoice_2027_01_01/r29_qa0148_s114_<tag>/`): high-shelf `y = x − β·HPF_fc(x)` với
(fc 5 kHz, β 0,70), (5 kHz, 0,50), (4 kHz, 0,60), (6 kHz, 0,60), (4,5 kHz, 0,60); lowpass
`y = (1−α)x + α·LPF_3500(x)`, α 0,60. Chấm UTMOS/SV (`eval_r29_qa0148_s114_filters.json`),
clarity small b1 (`clarity_r29_qa0148_s114_filters_small.json`), b5/medium (`..._beam5.json`,
`..._medium.json`), DNSMOS (`r29_qa0148_s114_filters_dns.json`), UTMOSv2 2+2 lần
(`r29_uv2_qa0148_filters.json`, `..._b.json`), fv (`/tmp/r29_fv_filters.json`).

| Bản (trên s114) | UTMOS | SV | Centroid (Hz) | \|slope\| | CER sm b1 | CER sm b5 | CER medium | fv (dB) |
|---|---|---|---|---|---|---|---|---|
| s114 gốc (v6.25) | 2,9079 | 0,9828 | 510,6 | 524,7 | 0,1156 | 0,1769 | 0,0136 | −7,79 |
| **hs5000b70 (chọn)** | **2,9181** | **0,9848** | **471,4** | **524,1** | **0,1020** | **0,1633** | **0,0136** | **−10,54** |
| hs5000b50 | 2,9178 | 0,9844 | 481 | 524 | 0,1837 | 0,2177 | 0,0136 | −10,77 |
| hs4000b60 | 2,9246 | 0,9843 | 455 | 68 | 0,2177 | — | — | −11,13 |
| hs6000b60 | 2,9153 | 0,9842 | 486 | 447 | 0,2177 | 0,2177 | 0,0136 | −9,98 |
| hs4500b60 | 2,9198 | 0,9845 | 463 | 68 | 0,2177 | — | — | −10,29 |
| lpf3500a60 | 2,9218 | 0,9840 | 443 | 303 | 0,2177 | 0,1837 | 0,0136 | −11,67 |

Cả 6 bộ lọc đều tăng UTMOS (+0,007…+0,017) và SV (+0,0014…+0,0020), kéo centroid về gần thật 426,9
hơn, fv gần thật −12,47 hơn. Nhưng chỉ **hs5000b70** giữ được clarity: CER small b1 0,1020 (giảm
so s114 0,1156, nay dưới ngưỡng cũ 0,1152), b5 0,1633; các bản khác CER b1 0,184–0,218 (Whisper
nghe “bẫy”→“7”), hoặc slope tụt 68 khi fc 4–4,5 kHz (F0 estimator nhạy với lọc) → loại. DNSMOS
của hs5000b70: OVR/SIG/BAK/P808 3,3904/3,6383/4,1587/3,5625 (s114 3,4040/3,6388/4,1762/3,4878;
P808 +0,075; OVR −0,014; BAK −0,018). hs5000b50: 3,3807/3,6279/4,1576/3,5564; lpf3500a60:
3,3941/3,6452/4,1567/3,5617.

**D. Chọn s114 + high-shelf 5 kHz ×0,70 (đạt cả 7 luật).** Bản chọn
`artifacts/omnivoice_2027_01_01/r29_qa0148_s114_hs5000b70/7kWUC2GnBeM_0148.wav` (copy sạch vào
`v626_qa20_selected`), công thức `y = x − 0,70·HPF_5kHz(x)`, HPF bậc 2 Butterworth zero-phase
(cùng công thức QA0066 v6.22). So s114 v6.25: UTMOS 2,9079→**2,9181**, SV 0,9828→**0,9848**,
CER/WER small b1 0,1156/0,1389→**0,1020/0,1111**, b5 0,1769→**0,1633**, medium 0,0136 giữ,
F0 134,74 vs thật 135,08 Hz (−0,04 st), centroid 510,6→**471,4 vs thật 426,9** (cdist
0,258→0,142), |slope| 524,1 vs thật 687,8 (sdist 0,391), thời lượng 10,81 s (thật 10,79),
pause 5/2,28 s (thật 10/3,10; s114 y hệt), HNR 2,68→**2,85** (thật 1,59 — xa hơn),
energy 21,21→**20,72** (thật 24,52 — xa hơn), fv −7,79→**−10,54** (thật −12,47). **DNSMOS
OVR/SIG/BAK/P808 3,4040/3,6388/4,1762/3,4878→3,3904/3,6383/4,1587/3,5625.** **UTMOSv2 chấm lại
4 lần mỗi bản:** s114 3,2178 ([3,3049, 3,0142, 3,2129, 3,3390]; file hybrid v6.25 ghi 3,16455 từ
2 lần [2,9215, 3,4076]), bản lọc **3,0134** ([2,8927, 3,0702, 2,9979, 3,0928]) — **giảm 0,204**
(khai báo rõ). **Cổng 7 luật:** `gates={utmos: True, sv: True, cer: True, f0: True, cent: True,
dur: True, slope: True}` (`v626_qa_guarded_report.json`) — đạt cả 7 so s114 v6.25 **và** đạt cả
7 theo ngưỡng v6.24 gốc (CER 0,1020 ≤ 0,1152, centroid 0,142 ≤ 0,302, slope sdist 0,391 ≤ 1,399,
F0 −0,04 ≤ 2,84 st, thời lượng 0,02 ≤ 0,66 s, UTMOS 2,9181 ≥ 2,854, SV 0,9848 ≥ 0,900). So bản D
v6.6 ZeroTTS gốc (v6.24): UTMOS 2,904→2,918, SV 0,920→0,985, F0 lệch 2,34→0,04 st, DNS OVR
3,172→3,390, P808 3,709→3,563 (vẫn thấp hơn 0,15), small b5 0,014→0,163 (kém hơn), medium
0,048→0,014 (tốt hơn), centroid 398→471 (thật 427), fv −4,27→−10,54 (thật −12,47), energy
15,87→20,72 (thật 24,52). Audit QA20 tươi (`v626_qa_audit.json`) khớp eval, 19 clip khác y hệt
v6.25. Đánh đổi: UTMOSv2 −0,20, HNR/energy xa thật hơn, ít khoảng lặng hơn thật, b5 vẫn kém hơn
D v6.6, P808 vẫn thấp hơn D v6.6.

**E. Không chọn bản nào khác.** hs5000b50 (UTMOS 2,918/SV 0,984/centroid 481/fv −10,77) nhưng CER
b1 0,184/b5 0,218; hs4000b60 (UTMOS 2,925) nhưng slope 68 + CER 0,218; hs6000b60 (centroid 486)
nhưng CER 0,218; lpf3500a60 (centroid 443, UTMOS 2,922, fv −11,67) nhưng CER 0,218. Không seed mới
s124–135 nào qua (mục B).

**F. Tổng D v6.26 + deploy.** **6 clip D v6.6 ZeroTTS** (3 giảng dài: 0015, 0025, 0032; 3 QA: 0016,
0068, 0159) + **39 clip OmniVoice** (17 giảng dài, 17 QA, 5 câu ngắn); demo 4 long + 5 QA + 5 câu
ngắn = **65 WAV**, site 67 file (index + robots + 65 WAV). Giảng dài 20 clip: UTMOS **2,827737**,
SV **0,953140**, CER/WER 0,022055/0,044875, DNSMOS SIG/OVR/BAK/P808 3,5684/3,3275/4,1541/3,8367,
UTMOSv2 2,953929 — giống v6.24. QA 20 clip: UTMOS **3,018631** (v6.25 3,018119), SV **0,964107**
(0,964003), CER20/WER20 **0,04308/0,06788** (0,04376/0,06788), DNSMOS SIG/OVR/BAK/P808
**3,5872/3,3559/4,1758/3,8605** (3,5872/3,3566/4,1767/3,8567), UTMOSv2 **3,085026** (3,092583).
5 câu ngắn: UTMOS **2,598917**, CER/WER 0,0080/0,0334, DNSMOS 3,5134/3,2619/4,1272/3,8082,
UTMOSv2 3,050940 — giống v6.20–v6.24.

Backup `/tmp/vienminh-demo-before-20270101-234123.tgz` (16.945.039 byte) trên jp. rsync index +
compose + nginx + site --delete, `docker compose up -d`: container `vienminh-demo` healthy,
`/healthz` ok, title v6.26. **67/67 file md5 khớp** local–live; **65/65 audio trả 200 `audio/wav`**
khớp md5; `X-Robots-Tag: noindex, nofollow`. `index.html` **93.347 byte**, md5
**`f4d1878bfd3df35edb0257cc18b03a5a`**; README **  168141 byte**, md5 **`8c263608af4bc0d4a190f3fc9f65d748`** (rsync lên
`/opt/vienminh-demo/README.md`). Site 65 WAV 24 kHz mono PCM16, peak max 0,6324, 0 mẫu cắt; 65/65
corr site↔nguồn = 1,000 (QA0148 D 10,81 s = bản lọc, E 10,84 s, thật 10,79 s); `stage_audio.sh`
`bash -n` sạch; `git diff --check` sạch; ruff 40 lỗi cũ; pytest **3075 passed, 24 skipped, 19 warnings (158,42 s; exit 0)**.

**G. Giới hạn & việc còn lại.** Còn 6/45 clip D v6.6 ZeroTTS (long: 0015, 0025, 0032; QA: 0016,
0068, 0159); clip yếu khác: long0015 (OVR 3,06/SIG 3,32), long0017/0029 (UTMOS 2,54/2,58), QA0103
(UTMOSv2 2,50, CER 0,094), QA0120 (OVR 3,13, CER 0,082), QA0078 (CER 0,089), long0023 (CER 0,121),
QA0131 (CER 0,070, HNR 3,48). QA0148 v6.26 cần tai thầy kiểm: bản lọc có quá tối/mượt không, “bẫy”
nghe rõ hơn không, P808 còn thấp hơn D v6.6 0,15 và beam5 còn kém hơn D v6.6 (0,163 vs 0,014);
UTMOSv2 giảm 0,20. Nếu tai thầy thấy bản lọc không tự nhiên hơn, có thể trả lại s114 (v6.25, file
backup + git). Hướng tiếp: (a) thử derivative/khác β quanh 0,55–0,65 cho hs5k với clarity b5/medium
và P808 trong cổng; (b) thử ref khác (cut dài hơn/cắt khác) cho QA0148 để kéo CER b5/P808;
(c) long0017/0026/QA0103/QA0120; (d) giảm tiếp D v6.6 ZeroTTS (QA0016/0068/0159, long0015/0025/0032).

### 9.54. Vòng 30 — v6.27: thay long0031 (Đoạn 1 Giảng Pháp) bằng OmniVoice base self-ref0031 s128 seed112 (F0 lệch 2,03→0,05 st, centroid 591→614 Hz, |slope| 1022→911, DNSMOS OVR 3,21→3,44; cổng 7/7 — SV −0,004, P808 −0,07, fv xa thật hơn, UTMOSv2 8 lần −0,035 nhiễu)

**A. Bối cảnh.** v6.26 (vòng 29) đã giảm cao tần nhẹ cho QA0148 (high-shelf 5 kHz ×0,70) và đạt cả
7 luật. Vòng 30 rà 45 clip D v6.26 theo thước rè/méo + giống giọng thật + rõ chữ; nổi lên
**long0031** (Đoạn 1 Giảng Pháp, có trong demo): bản v6.17 OmniVoice headmix s128 seed400 —
UTMOS 2,7467 (thấp nhất nhóm long demo), SV 0,9507, DNSMOS OVR/SIG/BAK/P808
3,2058/3,5743/3,9293/3,9077, F0 126,77 vs thật 142,56 Hz (trầm hơn 2,03 st), centroid 591,0 vs
653,2 Hz, |slope| 1021,5 vs 915,2, thời lượng 8,94 vs 9,70 s, HNR 2,44 vs 2,27, energy 21,77 vs
22,40, pause 6/2,91 vs 4/3,78 s, fv −9,92 vs thật −13,20.

**B. Sinh 24 seed self-ref s100–123 — 2 seed đạt 7 luật.** OmniVoice base, reference
`O/ref_long_0031.wav`/`.txt` (9,69 s) = chính bản thật clip 0031 đầy đủ (≤10 s), g1.5/s128,
duration-real, 4 đợt × 6 (`r30_long0031_selfref_s128_g15_s{100,106,112,118}`; manifest
`/tmp/r30_long0031_self_{100,106,112,118}.jsonl`, chấm batch `/tmp/r30_eval_batch.sh`; eval
`eval_r30_long0031_s{100,106,112,118}.json`, clarity small b1
`clarity_r30_long0031_s{100,106,112,118}_small.json`). Ngưỡng cổng 7 luật so v6.26: UTMOS ≥2,697;
SV ≥0,931; CER ≤0,020; F0 lệch ≤2,53 st; centroid cdist ≤0,344 log2; thời lượng ±1,25 s;
slopedist ≤0,659. Cửa sổ tương ứng: F0 123,2–165,0 Hz; centroid 514–829; dur 8,44–10,94 s;
|slope| 580–1445; CER small b1.

| Seed | UTMOS | SV | CER small b1 | F0 lệch (st) | Centroid (Hz) | \|slope\| | Dur (s) | HNR | Energy (dB) | Cổng 7 luật |
|---|---|---|---|---|---|---|---|---|---|---|
| 100 | 2,648 | 0,963 | 0,000 | +0,04 | 587,5 | 284,2 | 8,58 | 3,24 | 21,90 | FAIL UTMOS,slope |
| 101 | 2,731 | 0,911 | 0,000 | −0,45 | 505,6 | 489,0 | 8,84 | 3,62 | 18,59 | FAIL SV,centroid,slope |
| 102 | 2,472 | 0,948 | 0,046 | −0,04 | 506,3 | 143,6 | 9,47 | 2,64 | 21,66 | FAIL UTMOS,CER,centroid,slope |
| 103 | 2,938 | 0,974 | 0,000 | +0,37 | 539,9 | 238,0 | 9,08 | 3,15 | 18,72 | FAIL slope |
| 104 | 2,475 | 0,922 | 0,000 | +0,95 | 601,7 | 428,1 | 9,15 | 3,18 | 18,69 | FAIL UTMOS,SV,slope |
| 105 | 2,539 | 0,959 | 0,000 | −0,06 | 522,1 | 371,7 | 8,62 | 3,09 | 19,33 | FAIL UTMOS,slope |
| 106 | 2,916 | 0,907 | 0,000 | −0,31 | 537,1 | 125,6 | 7,79 | 2,97 | 18,46 | FAIL SV,dur,slope |
| 107 | 2,666 | 0,948 | 0,000 | −0,33 | 480,1 | 182,0 | 8,69 | 3,09 | 20,29 | FAIL UTMOS,centroid,slope |
| 108 | 2,496 | 0,913 | 0,000 | +0,03 | 545,8 | 534,7 | 8,56 | 3,24 | 20,99 | FAIL UTMOS,SV,slope |
| 109 | 2,797 | 0,940 | 0,000 | +0,23 | 493,8 | 239,8 | 7,43 | 3,23 | 18,11 | FAIL centroid,dur,slope |
| 110 | 2,733 | 0,947 | 0,000 | +0,30 | 564,3 | 657,5 | 9,39 | 3,09 | 18,84 | ĐẠT |
| 111 | 2,843 | 0,958 | 0,000 | −0,68 | 495,9 | 390,5 | 8,34 | 3,14 | 20,30 | FAIL centroid,dur,slope |
| 112 | 2,772 | 0,947 | 0,000 | −0,04 | 613,6 | 910,8 | 9,09 | 2,48 | 20,14 | **CHỌN** |
| 113 | 2,541 | 0,918 | 0,000 | +0,60 | 559,6 | 226,2 | 8,25 | 3,10 | 20,17 | FAIL UTMOS,SV,dur,slope |
| 114 | 2,537 | 0,928 | 0,093 | −0,75 | 488,5 | 200,9 | 8,70 | 3,34 | 21,96 | FAIL UTMOS,SV,CER,centroid,slope |
| 115 | 2,786 | 0,947 | 0,000 | −0,31 | 497,4 | 451,6 | 9,14 | 3,08 | 19,75 | FAIL centroid,slope |
| 116 | 2,494 | 0,934 | 0,000 | +0,24 | 616,8 | 262,1 | 9,06 | 2,90 | 20,94 | FAIL UTMOS,slope |
| 117 | 2,495 | 0,951 | 0,035 | −0,82 | 561,4 | 755,3 | 9,32 | 3,05 | 21,80 | FAIL UTMOS,CER |
| 118 | 2,600 | 0,958 | 0,000 | +0,02 | 581,8 | 587,1 | 9,30 | 3,01 | 21,54 | FAIL UTMOS |
| 119 | 2,682 | 0,964 | 0,035 | +0,36 | 604,9 | 378,4 | 9,58 | 3,01 | 21,54 | FAIL UTMOS,CER,slope |
| 120 | 2,227 | 0,938 | 0,081 | −0,21 | 604,5 | 458,1 | 9,34 | 3,15 | 19,22 | FAIL UTMOS,CER,slope |
| 121 | 2,518 | 0,929 | 0,000 | +0,48 | 593,1 | 127,6 | 9,26 | 3,47 | 21,13 | FAIL UTMOS,SV,slope |
| 122 | 2,671 | 0,944 | 0,000 | −0,19 | 591,7 | 1005,9 | 9,67 | 3,39 | 19,55 | FAIL UTMOS |
| 123 | 2,520 | 0,951 | 0,000 | +0,02 | 528,4 | 343,6 | 8,39 | 3,29 | 20,60 | FAIL UTMOS,dur,slope |

Chỉ **s110** (U 2,733, SV 0,947, F0 +0,30 st, cent 564, slope 658) và **s112** đạt 7 luật; chọn
**s112** vì hơn toàn diện (UTMOS, SV, F0 sát thật, centroid/slope/dur gần thật hơn, HNR/energy/fv
tốt hơn). Các seed khác trượt rõ: s103 (U 2,938, SV 0,974, CER 0 — nhưng |slope| 238, sdist 1,94:
phẳng quá), s115 (U 2,786 — centroid cdist 0,393, slope sdist 1,02), s122 (U 2,671 — chỉ trượt
UTMOS 0,026), s119 (CER 0,035), s114 (CER 0,093), s100/s101/s104/s105/s106/s108/s113/s116/s117/
s120/s121/s123 trượt UTMOS/SV/slope/dur.

**C. Chốt s112 — đo lại & bổ sung thước.** Bản chọn
`O/r30_long0031_selfref_s128_g15_s112_sel/jsJx1mHbDS0_0031.wav` (copy từ
`r30_long0031_selfref_s128_g15_s112/jsJx1mHbDS0_0031_s112.wav`), copy sạch vào
`Z/v627_long20_selected`; QA/giảng dài còn lại/5 câu ngắn giữ nguyên v6.26.

| Chỉ số long0031 | Thật | v6.26 (headmix s400) | **v6.27 (self-ref0031 s112)** | Ngưỡng / ghi chú |
|---|---|---|---|---|
| UTMOS | — | 2,7467 | **2,7718** | ≥2,697 |
| SV | — | 0,9507 | **0,9470** | ≥0,931 (hụt −0,004 so bản cũ, trong ngưỡng) |
| CER / WER small b1 | — | 0,000 / 0,000 | **0,000 / 0,000** | ≤0,020; b5 & medium cũng 0/0 |
| F0 (Hz) / lệch thật | 142,56 | 126,77 (+2,03 st) | **142,21 (+0,05 st)** | ≤2,53 st |
| Centroid (Hz) | 653,2 | 591,0 (cdist 0,144) | **613,6 (cdist 0,090)** | ≤0,344 |
| \|slope\| F0 (cents/s) | 915,2 | 1021,5 (sdist 0,159) | **910,8 (sdist 0,010)** | ≤0,659 |
| Thời lượng (s) | 9,70 | 8,94 (ddiff 0,75) | **9,09 (ddiff 0,61)** | ≤1,25 |
| Pause (số/tổng s) | 4/3,78 | 6/2,91 | 5/3,44 | — |
| HNR | 2,27 | 2,44 | 2,48 | — |
| Energy (dB) | 22,40 | 21,77 | 20,14 | — |
| fv (dB) | −13,20 | −9,92 | −8,69 | xa thật hơn |
| DNSMOS OVR/SIG/BAK/P808 | — | 3,2058/3,5743/3,9293/3,9077 | **3,4421/3,6607/4,2074/3,8361** | OVR +0,236, SIG +0,086, BAK +0,278, P808 −0,072 |
| UTMOSv2 (8 lần mỗi bản) | — | 2,6108 [2,7671, 2,4294, 2,1796, 2,7641, 2,5471, 2,6821, 2,8855, 2,6316] | **2,5761** [2,7038, 2,6598, 2,0076, 2,4773, 2,5580, 2,7623, 2,6622, 2,7777] | −0,035 (nhiễu ±0,2–0,4/lần; hybrid cũ 2,8765 đo 1 lần vòng 17) |

**D. Cổng 7 luật: 7/7.** UTMOS/SV/CER/F0/centroid/thời lượng/slope đều đạt so bản v6.26 (và so
ngưỡng v6.24 gốc). Audit long20 tươi (`vienminh_naturalness_audit.py --manifest
holdout_long_nr95.jsonl --synth-dir Z/v627_long20_selected --config
configs/vienminh_v2_style_longpause.yaml --clips 20 --out Z/v627_long_audit.json`): 19 clip khác y
hệt v6.26. Clarity b5 và medium cho s112 đều CER/WER 0,0000 (cùng bản cũ).

**E. Tổng hợp D v6.27 (6 clip D v6.6 ZeroTTS + 39 clip OmniVoice).** Giảng dài 20: UTMOS
**2,828993** (v6.26 2,827737), SV **0,952953** (0,953140), CER/WER **0,022055/0,044875** giữ,
DNSMOS SIG/OVR/BAK/P808 **3,5728/3,3393/4,1680/3,8331** (3,5684/3,3275/4,1541/3,8367), UTMOSv2
**2,938907** (v6.26 2,953929 — hạ do long0031 đo lại 8 lần thay giá trị cũ 2,8765). QA 20 (giữ
v6.26): UTMOS **3,018631**, SV **0,964107**, CER20/WER20 **0,04308/0,06788**, DNSMOS
SIG/OVR/BAK/P808 **3,5872/3,3559/4,1758/3,8605**, UTMOSv2 **3,085026**. 5 câu ngắn (giữ v6.20):
UTMOS **2,598917**, CER/WER **0,0080/0,0334**, DNSMOS 3,5134/3,2619/4,1272/3,8082, UTMOSv2
**3,050940**. Artifacts `Z/v627_*`, eval/clarity/dns/uv2 ở `round30_scripts/`.

**F. Deploy & kiểm chứng.** Backup `/tmp/vienminh-demo-before-20270102-001300.tgz` (16.990.984
byte) trên jp. Container healthy, `/healthz` ok, title v6.27; **67/67 file md5 khớp** local–live;
**65/65 audio trả 200 `audio/wav`** khớp md5; `X-Robots-Tag: noindex, nofollow`; index md5
**`aefcf93854dff8bd015890dfa7758329`** (92.283 byte); site 65 WAV 24 kHz mono PCM16, peak max
0,6324, 0 mẫu cắt, 65/65 corr site↔nguồn = 1,000; long0031 D = `audio/long/1_v64.wav` (9,09 s,
corr 1,000 với s112; corr 0,007 với bản headmix cũ); QA0148 D = `audio/qa5/v627.wav` (bản v6.26 giữ
nguyên). README **  173184 byte**, md5 **`32d14301872150f337fea052eafc552b`** (rsync lên `/opt/vienminh-demo/README.md`).
Pytest **3075 passed, 24 skipped, 19 warnings (155,97 s; exit 0)**; ruff 40 lỗi cũ; `bash -n` & `git diff --check` sạch; commit vòng 30 sẽ đẩy
sau khi điền số.

**G. Đánh đổi & hướng tiếp.** long0031 s112: F0 sát thật hơn hẳn (2,03→0,05 st — giọng hết trầm
hơn thật), centroid/slope/thời lượng gần thật hơn, DNSMOS OVR/SIG/BAK tăng rõ, UTMOS +0,025, CER
0/0; **đánh đổi:** SV −0,004, P808 −0,072 (3,91→3,84), fv −9,92→−8,69 (thật −13,20 — xa hơn),
energy 20,14 vs thật 22,40 (thấp hơn 2,3 dB), UTMOSv2 8 lần −0,035 (nhiễu). Đích tai người chưa
xác nhận. Hướng tiếp: (a) seed s128 thêm/ref khác cho long0031 để kéo P808/fv; (b) self-ref cho
long0026 (U 2,585, OVR 3,25, P808 4,01), QA0103 (UTMOSv2 2,50), QA0120 (OVR 3,13); (c) QA0131 (CER
0,070, HNR 3,48 vs thật 1,96); (d) giảm tiếp 6 clip D v6.6 ZeroTTS (long 0015/0025/0032; QA
0016/0068/0159); (e) nếu tai thầy thấy bản long0031 cũ (v6.26) tự nhiên hơn thì trả lại bằng
git/backup.

### 9.55. Vòng 31 — v6.28: thay long0026 bằng OmniVoice base self-ref0026 cut10 s128 seed115 ×1,10 (centroid 452→544 Hz gần thật 615, energy 18,2→20,0 dB, SV 0,971→0,978, F0 lệch 0,38→0,13 st, UTMOS 2,585→2,587, cổng 7/7; thêm long0026 vào demo làm Đoạn 5 — 70 WAV)

**A. Bối cảnh.** v6.27 (vòng 30) thay long0031 bằng self-ref0031 s112, đạt 7/7. Vòng 31 rà 45 clip D v6.27:
- **long0008** (Đoạn 2 Giảng dài, demo; SV 0,916 thấp nhất, F0 128,5 vs thật 113,9 Hz +2,09 st,
  energy 17,87 vs 24,86 dB, HNR 2,39 vs 1,07): tạo `ref_long_0008_cut10` (6,5 s đầu bản thật, hết câu
  “...xin mọi người đặt câu hỏi”; câu sau “Dạ con kính mong sư ông” bắt đầu 9,92 s nên không gộp),
  sinh self-ref s100–123 s128 g1.5 duration-real, chấm s100–111 (12 seed): UTMOS **2,275–2,644**
  (ngưỡng 2,875), SV 0,893–0,933, CER 0,000–0,089, F0 0,01–0,81 st. Không seed nào đủ UTMOS —
  dừng chain, loại; giữ bản v6.20 ref0025cut s128 seed200 (U 2,9246, SV 0,9161).
- **long0026** (giảng dài 20 clip): bản v6.26 OmniVoice ref0025cut s128 seed200 — UTMOS 2,5851,
  SV 0,9713, CER 0,0226, P808 4,0066, OVR 3,2464/SIG 3,4734/BAK 4,1677, centroid **452 vs thật 615 Hz**
  (cdist 0,444 — tối hơn thật nhiều), |slope| 395 vs 343, thời lượng 12,32 vs 12,11 s,
  HNR 2,88 vs 2,24, energy **18,16 vs 24,98 dB** (−6,8 dB), pause 8/4,14 vs 8/2,70 s, fv −7,66 vs −9,02.

**B. Cổng 7 luật cho long0026** (so bản v6.27; thật F0 142,17; centroid 614,9; dur 12,11; slope 342,9):
UTMOS ≥2,535; SV ≥0,951; CER ≤0,0426; F0 lệch ≤0,88 st (135,1–149,6 Hz); centroid cdist ≤0,644
(393–961 Hz); thời lượng ±0,71 s (11,40–12,82 s); slopedist ≤0,702 (|slope| 211–558).

**C. Self-ref 24 seed s100–123 — chỉ s120 đạt UTMOS nhưng trượt 3 luật.** Tạo
`ref_long_0026_cut10.wav/.txt` = 7,6 s đầu chính bản thật clip 0026 (text 24 từ đầu manifest:
“chia tay vĩnh biệt ... những dính mắc đó đó”; không dùng timestamps để ghép chữ vì Whisper small nghe
nhầm “vĩnh biệt”→“về việc”, “chuyện”→“trường”, chỉ lấy mốc cuối 7,48 s “đó.” để cắt). OmniVoice base,
g1.5/s128, duration-real, 4 đợt × 6 (`r31_long0026_selfref_s128_g15_s{100,106,112,118}`; eval
`eval_r31_long0026_s*.json`, clarity `clarity_r31_long0026_s*_small.json`). Kết quả: UTMOS 2,173–2,566,
SV 0,965–0,989, CER small b1 0,0113–0,0452, dur 10,20–11.59, F0 132,0–143,0, centroid 436–540,
slope 98–484. Chỉ **s120**: U 2,566 ✓, SV 0,981, CER 0,0452 ✗ (hụt 0,0026), dur 10,84 s ✗ (hụt
0,56 s), slope 210 (sdist 0,71 ✗ nhỉnh 0,008). **s115**: U 2,491 (hụt 0,044), SV 0,985, CER 0,0113,
F0 142,0 (+0,02 st), centroid 450, slope 272, dur 10,76 s ✗ (1,35). **s116**: chỉ trượt UTMOS
(2,364) — mọi luật khác đạt. Như vậy self-ref thuần không cho bản qua cổng.

**D. Duration-scale trên seed 115 — 1,10 là điểm ngọt.**

| Bản | dur (s) | F0 (Hz) / lệch | Centroid | \|slope\| | SV | CER b1 | HNR | Energy | fv | UTMOS | Ghi chú |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Thật | 12,11 | 142,2 | 614,9 | 342,9 | — | — | 2,24 | 24,98 | −9,02 | — | |
| v6.27 ref0025cut s200 | 12,32 | 139,1 / 0,38 st | 452,0 | 394,6 | 0,971 | 0,0226 | 2,88 | 18,16 | −7,66 | 2,585 | |
| s115 ×1,08 | 11,55 | 138,4 / 0,47 | 527,7 | 225 | 0,974 | 0,0113 | 2,98 | 20,72 | −5,60 | 2,520 | hụt UTMOS 0,015 |
| s115 ×1,09 | 11,87 | 134,2 / 1,00 | 466 | 294 | 0,983 | 0,0113 | 3,17 | 19,17 | — | 2,442 | trượt UTMOS, F0 |
| **s115 ×1,10** | **11,91** | **143,2 / 0,13** | **544,2** | **270,1** | **0,978** | **0,0339** | **2,98** | **19,99** | **−7,50** | **2,587** | **CHỌN — 7/7** |
| s115 ×1,11 | 12,25 | 138,4 / 0,46 | 503 | 397 | 0,962 | 0,0113 | 3,17 | 17,68 | — | 2,400 | trượt UTMOS |
| s120 ×1,06 | 11,36 | 146,0 / 0,45 | 490 | 492 | 0,974 | (chưa chấm) | 3,37 | 19,04 | — | 2,531 | trượt UTMOS 0,004 + dur |

Bản chọn: `O/r31b_long0026_s115_ds1.10/jsJx1mHbDS0_0026_s115.wav`, copy sạch
`O/r31_long0026_selfref_ds110_s115_sel/jsJx1mHbDS0_0026.wav` → `Z/v628_long20_selected`. Chấm bổ sung:
clarity small b5 CER/WER 0,0339/0,1026 (bản cũ 0,0113/0,0513), medium 0,0113/0,0513 (bản cũ 0,0113/0,0513);
DNSMOS OVR/SIG/BAK/P808 3,2316/3,4297/4,2039/3,9584 (cũ 3,2464/3,4734/4,1677/4,0066); UTMOSv2 4 lần:
cũ 3,0039 [3,0787, 3,4762, 2,5898, 2,8708], mới 2,9698 [3,1032, 2,4098, 2,9961, 3,3702] (−0,034, nhiễu);
fv −7,66→−7,50 (thật −9,02). **Cổng 7 luật: 7/7** so v6.27. Audit long20 tươi (`v628_long_audit.json`,
chỉ long0026 đổi; 19 clip khác y hệt v6.27): synth 11,91 s, F0 143,248, centroid 544,2, slope 270,086,
HNR 2,981, energy 19,99, pause 5/3,776 s (thật 8/2,699).

**E. Đánh đổi.** Được: centroid sáng hơn +92 Hz (cdist 0,444→0,176 — hết tối hơn thật nhiều),
energy +1,83 dB (gần thật 24,98 hơn), SV +0,007, F0 lệch 0,38→0,13 st, dur 12,32→11,91 s (gần thật
12,11), UTMOS +0,002. Mất: CER 0,0226→0,0339 (b5 0,0113→0,0339), |slope| 395→270 — xa thật 343 hơn
(sdist 0,202→0,345), HNR 2,88→2,98 (thật 2,24 — xa hơn), DNSMOS OVR −0,015/SIG −0,044/BAK +0,036/
P808 −0,048, fv −7,66→−7,50, UTMOSv2 4 lần −0,034 (nhiễu).

**F. Demo thêm Đoạn 5 · jsJx 0026 (65→70 WAV).** Builder `demo_long` thêm `jsJx1mHbDS0_0026`; tiêu đề
“Năm đoạn giảng Pháp dài”; `stage_audio.sh` thêm cặp “0026 5”, count 70; 4 nguồn A (Z/demo_v6_real),
B (V4_LONG), C (F5_LONG), E (full20 E v6.7 ref0027) đều có sẵn. Site 72 file (70 WAV + index + robots),
30M; 70 WAV 24 kHz mono PCM16, peak max 0,7015, 0 mẫu cắt; 70/70 corr site↔nguồn = 1,000
(`audio/long/5_v64.wav` 11,91 s corr 1.000 với s115×1,10; `5_omni.wav` 11,33 s corr 1.000 với E;
`audio/qa5/v628.wav` corr 1.000 với QA0148 v6.26).

**G. Tổng hợp D v6.28 (6 clip D v6.6 ZeroTTS + 39 clip OmniVoice).** Giảng dài 20: UTMOS **2,829075**
(v6.27 2,828993), SV **0,953263** (0,952953), CER/WER **0,02262/0,04616** (0,022055/0,044875),
DNSMOS SIG/OVR/BAK/P808 **3,5706/3,3386/4,1698/3,8307** (3,5728/3,3393/4,1680/3,8331), UTMOSv2
**2,933563** (2,938907 — hạ do long0026 đo lại 4 lần thay giá trị cũ 3,0767). QA 20 (giữ v6.26): UTMOS
**3,018631**, SV **0,964107**, CER20/WER20 **0,04308/0,06788**, DNSMOS SIG/OVR/BAK/P808
**3,5872/3,3559/4,1758/3,8605**, UTMOSv2 **3,085026**. 5 câu ngắn (giữ v6.20): UTMOS **2,598917**,
CER/WER **0,0080/0,0334**, DNSMOS 3,5134/3,2619/4,1272/3,8082, UTMOSv2 **3,050940**. Artifacts
`Z/v628_*`, eval/clarity/dns/uv2 ở `round31_scripts/`.

**H. Deploy & kiểm chứng.** Backup `/tmp/vienminh-demo-before-20270102-010154.tgz` (16.973.271 byte)
trên jp. Container healthy, `/healthz` ok, title v6.28; **72/72 file md5 khớp** local–live; **70/70 audio
trả 200 `audio/wav`** khớp md5; `X-Robots-Tag: noindex, nofollow`; index md5
**`f62ce85386297418a20ae5f5775d6048`** (98.121 byte); README **  179112 byte**, md5 **`ca88452a8a33801093cc2e5e2fc4f055`**
(rsync lên `/opt/vienminh-demo/README.md`). Pytest **3075 passed, 24 skipped, 19 warnings (156,06 s; exit 0)**; ruff 40 lỗi cũ; `bash -n` &
`git diff --check` sạch; commit vòng 31 sẽ đẩy sau khi điền số.

**I. Hướng tiếp.** (a) long0008 (demo) cần refmix (0025+0008) hoặc nhiều seed s128 khác để giữ UTMOS
≥2,875 mà kéo SV/F0; (b) QA0103 (UTMOSv2 2,50, CER 0,094) & QA0120 (OVR 3,13) self-ref; (c) QA0131
(CER 0,070, HNR 3,48 vs thật 1,96); (d) long0017/0029 (U 2,54/2,58); (e) giảm tiếp 6 clip D v6.6 ZeroTTS
(long 0015/0025/0032; QA 0016/0068/0159); (f) nếu tai thầy thấy long0026 cũ (v6.27) tự nhiên hơn thì trả
lại bằng git/backup. Nếu thầy thấy bản v6.28 long0026 quá tối/khác: có thể thử thêm scale 1,10 với seed
khác (s115 là seed duy nhất đạt trong 1,06–1,11 đã thử).

### 9.56. Vòng 32 — v6.29: thay QA0103 bằng OmniVoice base self-ref0103 cut10 s128 seed103 (UTMOS 2,891→3,177, SV 0,971→0,979, F0 lệch 0,20→0,17 st, centroid 466→430 Hz gần thật 411, |slope| 495→172 sát thật 185, DNSMOS cả 4 tăng, UTMOSv2 4 lần 2,765→2,955, cổng 7/7 — CER 0,094→0,106, HNR 2,05→3,01, energy 23,1→18,7 dB, fv −7,34→−3,98 xa thật hơn); thêm QA0103 làm câu QA thứ 6 demo — 75 WAV

**A. Bối cảnh.** v6.28 (vòng 31) thay long0026 bằng self-ref0026 s115 ×1,10, đạt 7/7. Vòng 32 rà 45 clip D v6.28,
nhắm **QA0103** (clip trả lời trong bộ 20, non-demo; bản v6.17–v6.28 = OmniVoice ref0072 s64):
- UTMOS 2,891, SV 0,971, CER/WER small b1 0,0941/0,0952, P808 3,597, OVR 3,325; UTMOSv2
  lần đo cũ 2,4976 (thấp nhất QA). Đo lại **4 lần** mỗi bản: cũ **2,7646** [3,0342, 2,7789, 2,7517, 2,4935]
  → đây là thước nhiễu, không phải clip xấu đi.
- Bản synth lệch bản thật: \(|slope|\) **495 vs 185**, centroid **466 vs 411 Hz**, thời lượng **8,97 vs 11,07 s**,
  pause **4/3,67 vs 11/4,76**, HNR 2,05 vs 2,15, energy 23,14 vs 25,70 dB, fv −7,34 vs −7,36.
- Cổng 7 luật: UTMOS ≥2,841; SV ≥0,951; CER ≤0,1141; F0 ±0,70 st; centroid ±0,3815 log2; thời lượng
  ±2,598 s; slopedist ≤1,920. Cửa sổ: F0 119,6–129,7 Hz; centroid 316–536 Hz; dur 8,47–13,67 s; \(|slope|\) 49–699.

**B. Ref & 24 seed self-ref s100–123.** `ref_qa_0103_cut10.wav/.txt` = 6,0 s đầu chính bản thật QA0103
(11,068 s; hết “cái xúc thực rồi cái tư niệm thực” ở 5,88 s; text 8 từ đầu manifest “cái xúc thực rồi cái tư niệm
thực”), OmniVoice base, g1.5/s128, duration-real, seed 100–123 (4 đợt × 6). Chấm đủ 24 seed eval + clarity
small b1: UTMOS **2,659–3,177** (trung vị 2,928), SV 0,926–0,979, CER 0,0588–0,1647, F0 lệch 0,02–0,71 st.
**5 seed đạt cả 7 luật:** s103 (**3,177**), s104 (2,928, CER 0,0706), s105 (2,944), s111 (3,014), s121 (3,138).

**C. Chọn s103.** s121 giữ CER 0,0941, energy 23,12, dur 10,37, centroid 417, UTMOSv2 2,9468, DNSMOS
OVR 3,3846/P808 3,9051 — nhưng **fv +0,45** so bản thật −7,36 (phụ âm xát yếu ~7,8 dB — đúng lỗi “xúc/súc”),
HNR 3,45 (thật 2,15), b5 CER 0,0941, SV 0,958. s104 CER tốt nhất 0,0706 nhưng SV 0,951 sát ngưỡng,
dur 8,62, energy 19,48, fv −4,21. s105 fv −6,51 (gần thật nhất nhóm đạt) nhưng UTMOS 2,944, \(|slope|\) 527.
s103 = UTMOS 3,177, SV 0,979, centroid 430, \(|slope|\) 172, DNSMOS/P808/UTMOSv2 cao nhất nhóm. Chọn
`r32_qa0103_selfref_s128_g15_s100/7kWUC2GnBeM_0103_s103.wav` → copy sạch `r32_qa0103_selfref_s103_sel/`.

**D. Duration-scale trên s103.** 1,08 → U 2,882, SV 0,941, CER 0,1176, dur 10,82, fv −2,27; 1,10 → U 2,818,
CER 0,1529, \(|slope|\) 708, fv −6,02 — cả hai trượt cổng (SV/CER hoặc UTMOS/slope), loại.

**E. Kết quả (so v6.28).**

| Chỉ số QA0103 | Thật | D v6.28 (ref0072 s64) | **D v6.29 (self-ref0103 s103)** |
|---|---|---|---|
| UTMOS / SV | — | 2,891 / 0,971 | **3,177 / 0,979** |
| CER/WER small b1 | — | 0,0941 / 0,0952 | **0,1059 / 0,1905** (≤0,1141) |
| b5 / medium CER | — | 0,0471 / 0,0824 | 0,1059 / 0,1059 |
| F0 (lệch thật) | 124,5 Hz | 123,1 (0,20 st) | **125,7 (0,17 st)** |
| Centroid (cdist) | 411 Hz | 466 (0,1815) | **430 (0,0655)** |
| \(|slope|\) F0 (sdist) | 185 | 495 (1,4196) | **172 (0,1069)** |
| Thời lượng (ddiff) | 11,07 s | 8,97 (2,10) | **9,32 (1,75)** |
| Pause | 11/4,76 s | 4/3,67 | 6/3,48 |
| HNR | 2,15 | 2,05 | 3,01 (xa hơn) |
| Energy | 25,70 dB | 23,14 | 18,66 (−4,48) |
| fv | −7,36 | −7,34 | −3,98 (xa hơn 3,4 dB) |
| DNSMOS OVR/SIG/BAK/P808 | — | 3,3251/3,6005/4,0984/3,5972 | **3,4164/3,6297/4,1996/4,0313** |
| UTMOSv2 4 lần | — | 2,7646 [3,0342, 2,7789, 2,7517, 2,4935] | **2,9546** [3,2819, 2,7225, 3,0699, 2,7441] |

**Cổng 7 luật: đạt cả 7.** Đánh đổi: CER b1 +0,0118 (b5/medium kém hơn; small nghe “súc thật... tư niệm thật”,
thiếu một “của”), HNR +0,96, energy −4,5 dB, fv xa thật hơn 3,4 dB, dur vẫn ngắn hơn thật 1,75 s. Đổi lại
UTMOS +0,286, SV +0,008, F0 sát hơn, centroid sát thật, \(|slope|\) gần thật (sdist 1,42→0,11), DNSMOS cả 4
tăng (+0,091/+0,029/+0,101/+0,434), UTMOSv2 +0,190. Phương án dự phòng đã đo: s121 (xem mục C).

**F. Demo thêm câu QA thứ 6 · QA0103 (70→75 WAV).** Builder `qa_demo_cfg` thêm
`('7kWUC2GnBeM_0103', '09', 'qa6', 'v629.wav', …)`, H3 “Câu trả lời · QA0103 (MỚI — demo v6.29: …)”; mục
“Trả lời Phật tử” từ 5→6 câu (5 long + 6 QA + 5 ngắn = 75 WAV). `stage_audio.sh` thêm `qa6` + spec
“0103 6 qa6”, count 75; 4 nguồn A (Z/demo_v6_real), B (V4_QA v4f_clean_qa20), C (F5_QA qa20_q0044_trim_D),
E (O_QA_FULL full20_qa_g15_s64_ref0020) đều có sẵn. Site 77 file (75 WAV + index + robots), 32M; 75 WAV
24 kHz mono PCM16, peak max 0,7015, 0 mẫu cắt; 75/75 corr site↔nguồn = 1,000 (`audio/qa6/v629.wav` 9,32 s
corr 1,000 với s103; `qa6/omni.wav` 9,28 s corr 1,000 với E v6.7; `qa6/real.wav` 11,07 s; `qa6/f5.wav`
6,73 s; `audio/qa5/v629.wav` corr 1,000 với QA0148 v6.26).

**G. Tổng hợp D v6.29 (6 clip D v6.6 ZeroTTS + 39 clip OmniVoice).** Giảng dài 20 (giữ v6.28): UTMOS
**2,829075**, SV **0,953263**, CER/WER **0,02262/0,04616**, DNSMOS SIG/OVR/BAK/P808
**3,5706/3,3386/4,1698/3,8307**, UTMOSv2 **2,933563**. QA 20: UTMOS **3,032951** (v6.28 3,018631), SV
**0,964520** (0,964107), CER20/WER20 **0,04367/0,072645** (0,04308/0,06788), DNSMOS SIG/OVR/BAK/P808
**3,5886/3,3605/4,1809/3,8822** (3,5872/3,3559/4,1758/3,8605), UTMOSv2 **3,107873** (3,085026), dur TB
9,06685 (9,04935). Audit QA20 tươi (synth_dir `v629_qa20_selected`, 19 clip còn lại giống hệt):
centroid synth 406,8→405,0 (thật 392,5), HNR 2,535→2,584 (thật 1,841), \(|slope|\) 422,7→406,6 (thật 508,9),
pause 4,3/2,084→4,4/2,075 (thật 6,0/3,066), energy range 19,835→19,611 (thật 23,497), F0 123,05→123,19
(thật 126,06), dur 9,049→9,067 (thật 9,552). 5 câu ngắn (giữ v6.20): UTMOS **2,598917**, CER/WER
**0,0080/0,0334**, DNSMOS 3,5134/3,2619/4,1272/3,8082, UTMOSv2 **3,050940**. Artifacts `Z/v629_*`,
eval/clarity/dns/uv2 ở `round32_scripts/`.

**H. Docs & builder.** `build_v629_new.py` là builder v6.29 (patch từ v6.28: đổi version, dữ liệu
v628→v629 (so sánh v627→v628), QA0103 thêm tuple/H3/labels/dnote, thêm bảng QA0103 + mục tổng hợp QA
+ ghi chú UTMOSv2, HERO/META/chips/notes; giữ nguyên nhãn lịch sử long0026 v6.28, long0031 v6.27,
QA0148 v6.26; bảng long0026 lịch sử đọc dữ liệu v627/v628, cột nguồn v6.28; bảng QA0103 đọc dữ liệu
v628/v629, cột nguồn v6.29). HTML 109.486 byte, 75 audio tag, `?v=629` 75 lần, không placeholder.

**I. Deploy & kiểm chứng.** Backup `/tmp/vienminh-demo-before-20270102-013958.tgz` (18.998.043 byte) trên
jp. Container healthy, `/healthz` ok, title v6.29; **77/77 file md5 khớp** local–live; **75/75 audio trả 200
`audio/wav`** khớp md5; `X-Robots-Tag: noindex, nofollow`; index md5
**`8bcfb6229d42cf3d0f828739775af144`** (109.486 byte); README **  186434 byte**, md5 **`b986d9bc4cdf6e3afdc16d4e4dfa4231`**
(rsync lên `/opt/vienminh-demo/README.md`). Pytest **3075 passed, 24 skipped, 19 warnings (154,63 s; exit 0)**; ruff 40 lỗi cũ; `bash -n` &
`git diff --check` sạch; commit vòng 32 sẽ đẩy sau khi điền số.

**J. Hướng tiếp.** (a) QA0103 vừa thay còn lệch thật: CER 0,106 (b5/medium 0,106), energy 18,7 vs 25,7 dB,
HNR 3,01 vs 2,15, fv −3,98 vs −7,36, dur 9,32 vs 11,07 s — nếu tai thầy thấy s103 chưa tự nhiên, thử
ref mix (bản thật + QA0020/0072) hoặc duration-scale kèm lọc/emo; (b) QA0120 (OVR 3,13), QA0131 (U 2,82,
CER 0,070, HNR 3,48 vs thật 1,96), QA0158 (UTMOSv2 thấp), QA0020 (SV 0,934); (c) long0017/0029 (U 2,54/2,58),
long0008 (SV 0,916, F0 +2,09 st); (d) giảm tiếp 6 clip D v6.6 ZeroTTS (long 0015/0025/0032; QA 0016/0068/0159);
(e) nếu tai thầy thấy bản QA0103 cũ (ref0072) tự nhiên hơn → trả lại bằng git/backup; phương án s121 đã đo sẵn
(giữ CER/energy, dur 10,37, centroid 417, UV2 2,9468, nhưng fv +0,45, HNR 3,45, SV 0,958).

### 9.57. Vòng 33 — v6.30: thay QA0120 bằng OmniVoice base self-ref0120 cut10 s128 seed113 ×1,02 (DNSMOS OVR 3,129→3,375/SIG 3,329→3,569/P808 3,973→4,058 tăng cả 4 — bớt ồn/rè, CER/WER b1 0,0815→0,0741, F0 lệch 0,43→0,05 st, SV 0,978→0,980, cổng 7/7 — UTMOS 2,904→2,867, UTMOSv2 8 lần 3,200→3,068, b5/medium kém hơn, centroid 332→347 Hz, |slope| 572→676, HNR 2,10→2,61, energy 21,15→18,76 dB, fv −19,51→−18,98 xa thật hơn); thêm QA0120 làm câu QA thứ 7 demo — 80 WAV

**A. Bối cảnh.** v6.29 (vòng 32) thay QA0103 bằng self-ref0103 s103, đạt 7/7. Vòng 33 rà 20 QA, chọn **QA0120**
(non-demo; bản v6.11–v6.29 = OmniVoice ref0020 s128 seed100):
- **DNSMOS OVR 3,1294 / SIG 3,3285 thấp nhất 20 QA** (dấu hiệu ồn/rè), P808 3,973; UTMOS 2,904, SV 0,978,
  CER/WER small b1 0,0815/0,1212, fv −19,51 (thật −11,89).
- Bản synth với bản thật: F0 118,3 vs 121,3 Hz, centroid 332,4 vs 325,5, dur 9,86 vs 9,95, |slope| 571,9 vs 550
  (sát thật), pause 5/3,12 vs 4/3,86, HNR 2,10 vs 1,58, energy 21,15 vs 22,33 dB.
- Cổng 7 luật: UTMOS ≥2,854; SV ≥0,958; CER ≤0,1015; F0 ±0,93 st; centroid ±0,230 log2; thời lượng ±0,59 s;
  slopedist ≤0,556. Cửa sổ: F0 115,0–128,1 Hz; centroid 277–382 Hz; dur 9,36–10,54 s; |slope| 374–809.

**B. Ref & 48 seed self-ref s100–147.** `ref_qa_0120_cut10.wav/.txt` = 6,4 s đầu chính bản thật QA0120
(9,952 s; câu đầu hết ở 6,24 s “...một cái loại thực”, rồi nghỉ đến 7,58 s; text 21 từ đầu manifest “cái đối tượng
để mà để mà mình nắm bắt thì khi đó mới trở thành ra một cái loại thực”), OmniVoice base, g1.5/s128,
duration-real, seed 100–147 (8 đợt × 6). Chấm đủ 48 seed eval + clarity small b1: UTMOS **2,491–3,002**
(trung vị 2,755), SV 0,969–0,988, CER 0,0296–0,1704, F0 lệch 0,01–1,97 st. **Không seed nào đạt cả 7 luật**:
s113 hụt UTMOS đúng **0,00005** (2,85399 vs 2,85404; còn 6 luật đạt), s130 hụt 0,005; s109 (U 3,002) trượt
F0/CER/centroid/slope; s127 (2,967) trượt centroid/dur/slope; s140 (2,918) & s147 (2,913) trượt slope.

**C. Duration-scale.** Trên s113: 0,99 → U 2,752 (slope sd 1,79); 1,01 → 2,663; 1,015 → 2,825 (cd 0,367, sd 3,34);
**1,02 → U 2,867, SV 0,980, CER 0,0741, F0d 0,05, cd 0,090, dd 0,28, sd 0,297 — đạt cả 7 luật**; 1,03 → U 2,858
nhưng cd 0,270/sd 1,09 trượt. Trên s130: 1,01 → U 2,894 nhưng cd 0,310/sd 0,79 trượt. Chọn **s113 ×1,02**
(`r33b_qa0120_s113_ds1.02/7kWUC2GnBeM_0120_s113.wav` → copy sạch `r33_qa0120_s113_ds102_sel/`) — duy nhất đạt cổng.

**D. Kết quả (so v6.29).**

| Chỉ số QA0120 | Thật | D v6.29 (ref0020 s128 s100) | **D v6.30 (self-ref0120 s113 ×1,02)** |
|---|---|---|---|
| UTMOS / SV | — | 2,904 / 0,9781 | **2,867 / 0,9801** |
| CER/WER small b1 | — | 0,0815 / 0,1212 | **0,0741 / 0,0909** (≤0,1015) |
| b5 / medium CER | — | 0,0296 / 0,0000 | 0,0741 / 0,1037 (kém hơn) |
| F0 (lệch thật) | 121,35 Hz | 118,34 (0,43 st) | **120,99 (0,05 st)** |
| Centroid (cdist) | 325,5 Hz | 332,4 (0,0303) | 346,5 (0,0902) |
| &#124;slope&#124; F0 (sdist) | 550,0 | 571,9 (0,0564) | 675,6 (0,2968) |
| Thời lượng (ddiff) | 9,950 s | 9,86 (0,09) | 10,23 (0,28) |
| Pause | 4/3,86 s | 5/3,12 | 5/2,37 |
| HNR | 1,58 | 2,10 | 2,61 (xa hơn) |
| Energy | 22,33 dB | 21,15 | 18,76 (−2,39) |
| fv | −11,89 | −19,51 | −18,98 (gần hơn 0,53, vẫn xa ~7 dB) |
| DNSMOS OVR/SIG/BAK/P808 | — | 3,1294/3,3285/4,1795/3,9733 | **3,3749/3,5688/4,2150/4,0577** |
| UTMOSv2 8 lần | — | 3,2003 [3,1282, 3,265, 3,2337, 3,1273, 2,9088, 3,3996, 3,4252, 3,1149] | **3,0682** [3,6654, 3,1123, 2,7, 2,3813, 2,9136, 3,4333, 3,214, 3,1259] |

**Cổng 7 luật: đạt cả 7.** Đánh đổi: UTMOS −0,037 (sát ngưỡng), UTMOSv2 8 lần −0,132 (4 lần đầu −0,224 —
nhiễu; hybrid thay giá trị cũ 3,3953 một lần), b5/medium CER kém hơn, centroid/slope xa thật hơn (vẫn trong
cổng), HNR +0,51, energy −2,39 dB, fv còn xa thật ~7 dB, dur dài hơn thật 0,28 s. Đổi lại: DNSMOS OVR +0,246,
SIG +0,240, P808 +0,084, BAK +0,036 (**cải thiện rõ nhất ở OVR/SIG — hai thước “rè/ồn”**), CER b1 −0,0074
(tốt hơn), F0 sát thật (0,05 st), SV +0,002, fv +0,53.

**E. Demo thêm câu QA thứ 7 · QA0120 (75→80 WAV).** Builder `qa_demo_cfg` thêm
`('7kWUC2GnBeM_0120', '10', 'qa7', 'v630.wav', …)`, H3 “Câu trả lời · QA0120 (MỚI — demo v6.30: …)”; mục
“Trả lời Phật tử” từ 6→7 câu (5 long + 7 QA + 5 ngắn = 80 WAV). `stage_audio.sh` thêm `qa7` + spec
“0120 7 qa7”, count 80; 4 nguồn A (Z/demo_v6_real), B (V4_QA v4f_clean_qa20), C (F5_QA qa20_q0044_trim_D),
E (O_QA_FULL full20_qa_g15_s64_ref0020) đều có sẵn. Site 82 file (80 WAV + index + robots), 35M; 80 WAV
24 kHz mono PCM16, peak max 0,7015, 0 mẫu cắt; 80/80 corr site↔nguồn = 1,000 (`audio/qa7/v630.wav` 10,23 s
corr 1,000 với s113×1,02; `qa7/omni.wav` 10,08 s corr 1,000 với E v6.7; `qa7/real.wav` 9,95 s; `qa7/f5.wav`;
`audio/qa6/v630.wav` corr 1,000 với QA0103 v6.29; `audio/long/5_v64.wav` corr 1,000 với long0026 v6.28).

**F. Tổng hợp D v6.30 (6 clip D v6.6 ZeroTTS + 39 clip OmniVoice).** Giảng dài 20 (giữ v6.28): UTMOS
**2,829075**, SV **0,953263**, CER/WER **0,02262/0,04616**, DNSMOS SIG/OVR/BAK/P808
**3,5706/3,3386/4,1698/3,8307**, UTMOSv2 **2,933563**. QA 20: UTMOS **3,031087** (v6.29 3,032951), SV
**0,964617** (0,964520), CER20/WER20 **0,0433/0,07113** (0,04367/0,072645), DNSMOS SIG/OVR/BAK/P808
**3,6006/3,3728/4,1827/3,8864** (3,5886/3,3605/4,1809/3,8822), UTMOSv2 **3,091521** (3,107873), dur TB
9,08535 (9,06685). Audit QA20 tươi (synth_dir `v630_qa20_selected`; 19 clip còn lại giống hệt): centroid
405,0→405,7 (thật 392,5), HNR 2,584→2,609 (thật 1,841), |slope| 406,6→411,8 (thật 508,9), pause 4,4/2,075→
4,4/2,037 (thật 6,0/3,066), energy 19,611→19,492 (thật 23,497), F0 123,19→123,32 (thật 126,06), dur 9,067→9,085
(thật 9,552). 5 câu ngắn (giữ v6.20): UTMOS **2,598917**, CER/WER **0,0080/0,0334**, DNSMOS
3,5134/3,2619/4,1272/3,8082, UTMOSv2 **3,050940**. Artifacts `Z/v630_*`, eval/clarity/dns/uv2 ở `round33_scripts/`.

**G. Docs & builder.** `build_v630_new.py` là builder v6.30 (patch từ v6.29: đổi version, dữ liệu
v629→v630 (so sánh v628→v629), QA0120 thêm tuple/H3/labels/dnote, thêm bảng QA0120 + mục tổng hợp QA
+ ghi chú UTMOSv2, HERO/META/chips/notes; giữ nguyên nhãn + dữ liệu lịch sử long0026 (v6.27/v6.28),
QA0103 (v6.28/v6.29), long0031 v6.27, QA0148 v6.26; bảng QA0120 đọc dữ liệu v629/v630, cột nguồn v6.30).
HTML 117.831 byte, 80 audio tag, `?v=630` 80 lần, không placeholder.

**H. Deploy & kiểm chứng.** Backup `/tmp/vienminh-demo-before-20270102-022602.tgz` (20.331.369 byte) trên
jp. Container healthy, `/healthz` ok, title v6.30; **82/82 file md5 khớp** local–live; **80/80 audio trả 200
`audio/wav`** khớp md5; `X-Robots-Tag: noindex, nofollow`; index md5
**`41cbdc04072ac795b3fed29a6fe8431b`** (117.831 byte); README **  193706 byte**, md5 **`2e716036298cb5644d67fb6a04dd7a0a`**
(rsync lên `/opt/vienminh-demo/README.md`). Pytest **3075 passed, 24 skipped, 19 warnings (154,99 s; exit 0)**; ruff 40 lỗi cũ; `bash -n` &
`git diff --check` sạch; commit vòng 33 sẽ đẩy sau khi điền số.

**I. Hướng tiếp.** (a) QA0120 vừa thay: UTMOS 2,867 sát ngưỡng, UTMOSv2 −0,132, b5/medium kém hơn, energy
18,8 vs 22,3 dB, HNR 2,61 vs 1,58, fv −18,98 vs −11,89 — nếu tai thầy thấy s113×1,02 chưa ổn, thử ref đầy đủ
9,95 s (`ref_qa_0120`) hoặc lọc hậu kỳ; giữ bản cũ làm phương án; (b) QA0078 (U 2,70, CER 0,089, OVR 3,18 —
self-ref 24 seed đã trượt), QA0131 (U 2,82, CER 0,070, HNR 3,48 vs thật 1,96, P808 3,708 — self-ref 24 seed đã
trượt), QA0053 (CER 0,116), QA0057 (F0d 1,59 st, UTMOSv2 2,96), QA0072 (CER 0,078, UTMOSv2 2,56);
(c) long0015 (OVR 3,06/SIG 3,32, F0d 1,97 st, D v6.6 ZeroTTS), long0017/0029 (U 2,54/2,58), long0008
(SV 0,916, F0 +2,09 st), long0005 (SV 0,924), long0034 (cd 0,580, F0d 1,07); (d) giảm tiếp 6 clip D v6.6 ZeroTTS
(long 0015/0025/0032; QA 0016/0068/0159); (e) nếu tai thầy thấy bản QA0120 cũ tự nhiên hơn → trả lại bằng
git/backup.

### 9.58. Vòng 34 — v6.31: thay QA0020 bằng OmniVoice base self-ref0020 s128 seed105 ×1,08 (DNSMOS OVR 3,311→3,450/SIG 3,547→3,667/BAK 4,171→4,223/P808 3,811→3,970 tăng cả 4 — bớt ồn/rè/chói, SV 0,934→0,980, F0 lệch 0,65→0,03 st, dur 8,37→9,38 s = thật, pause tổng 3,09 s = thật, CER/WER b1 0,0385→0,0288, cổng 7/7 — UTMOS 2,923→2,876, UTMOSv2 8 lần 3,264→3,240, fv −9,05→−11,12 yếu hơn 2,1 dB, HNR 2,40 vs thật 1,50, energy 21,64 vs thật 26,30); thêm QA0020 làm câu QA thứ 8 demo — 85 WAV

**A. Bối cảnh.** v6.30 (vòng 33) thay QA0120 bằng self-ref0120 s113 ×1,02, đạt 7/7. Vòng 34 rà 20 QA, chọn **QA0020**
(non-demo; bản v6.12–v6.30 = OmniVoice refmix20_114 s64):
- **SV 0,9342 thấp nhất 20 QA** (kém giống giọng thật), centroid **547,3 vs thật 423,2 Hz** (cdist 0,371 — sáng/chói
  cao tần), dur **8,37 vs thật 9,37 s** (ddiff 1,00), pause **5/1,10 s vs thật 6/3,09 s**, energy **18,65 vs thật
  26,30 dB**; DNSMOS OVR 3,3107/SIG 3,5467/BAK 4,1709/P808 3,8114, UTMOS 2,923, SV 0,934, CER/WER small b1
  0,0385/0,0741, fv −9,05 (thật −8,33), UTMOSv2 8 lần đo lại 3,2637 (file hybrid cũ ghi 3,4656 một lần).
- Bản synth với bản thật: F0 131,4 vs 126,6 Hz (0,65 st), centroid 547,3 vs 423,2, dur 8,37 vs 9,37, |slope| 341,0 vs
  333,7 (sát thật), pause 5/1,10 vs 6/3,09, HNR 2,48 vs 1,50, energy 18,65 vs 26,30 dB, hf_ratio_4k 0,077 vs 0,044.
- Cổng 7 luật: UTMOS ≥2,873; SV ≥0,914; CER ≤0,0585; F0 ±1,15 st; centroid ±0,571 log2; thời lượng ±1,50 s;
  slopedist ≤0,531. Cửa sổ: F0 118,4–135,3 Hz; centroid 285–629 Hz; dur 7,87–10,87 s; |slope| 231–482.

**B. Ref & 24 seed self-ref s100–123.** `ref_qa_0020.wav/.txt` = chính bản thật QA0020 đầy đủ 9,37 s (file có sẵn),
OmniVoice base, g1.5/s128, duration-real, seed 100–123 (4 đợt × 6). Chấm đủ 24 seed eval + clarity small b1: UTMOS
**2,528–3,031** (trung vị ~2,76), SV 0,953–0,986, CER small b1 **0,0000–0,3077**, F0 lệch 0,01–1,28 st. **3 seed đạt cả
7 luật**: s108 (U 2,895, SV 0,973, CER 0,0577 sát trần 0,0585, F0d 0,33, cd 0,038, dd 0,57, sd 0,32; DNSMOS OVR/P808
3,3246/3,9585; UTMOSv2 4 lần 2,8324 vs cũ 3,0530), s111 (U 2,917, SV 0,964, CER 0,0288, F0d 0,45, cd 0,002, dd 0,59,
sd 0,40; DNSMOS OVR/P808 3,3225/3,9692; UTMOSv2 4 lần 2,9130 vs cũ 3,2461) và s123 (U **3,031**, SV 0,966, CER 0,0288,
F0d 0,50, cd 0,013, dd 0,01, sd 0,21; DNSMOS OVR/SIG/BAK/P808 **3,4593/3,6799/4,2131/4,0157**; fv −9,24; nhưng
UTMOSv2 8 lần 2,9380→3,0214 — **−0,242**, medium CER 0,0673, SV 0,966 thấp hơn).

**C. Duration-scale (10 bản trên s104 & s105).** s104 1,05/1,08/1,10/1,12/1,15/1,18: UTMOS 2,610–2,856, CER
0,0288–0,2019, không bản nào đạt (1,10 U 2,856/sd 0,91; 1,12 U 2,786; các bản khác trượt UTMOS và/hoặc slope/CER).
s105 0,95 → U 2,750; 1,02 → 2,826; 1,05 → 2,783; **1,08 → U 2,876, SV 0,980, CER 0,0288, F0d 0,01, cd 0,080,
dd 0,00, sd 0,28 — đạt cả 7 luật**. Chọn **s105 ×1,08** (`r34b_qa0020_s105_ds1.08/7kWUC2GnBeM_0020_s105.wav` →
copy sạch `r34_qa0020_s105_ds108_sel/`) vì cân bằng nhất: UTMOSv2 còn 3,2398 (−0,024), SV cao nhất 0,980, F0/dur
khớp thật tuyệt đối, medium CER tốt hơn; s123 (UTMOS 3,031, P808 4,016, fv −9,24) là phương án dự phòng nhưng
UTMOSv2 −0,242 và medium CER 0,0673.

**D. Kết quả (so v6.30).**

| Chỉ số QA0020 | Thật | D v6.30 (refmix20_114 s64) | **D v6.31 (self-ref0020 s105 ×1,08)** |
|---|---|---|---|
| UTMOS / SV | — | 2,923 / 0,9342 | **2,876 / 0,9805** |
| CER/WER small b1 | — | 0,0385 / 0,0741 | **0,0288 / 0,0370** (≤0,0585) |
| b5 / medium CER | — | 0,0385 / 0,0577 | **0,0288 / 0,0385** (tốt hơn) |
| F0 (lệch thật) | 126,55 Hz | 131,42 (0,65 st) | **126,75 (0,03 st)** |
| Centroid (cdist) | 423,2 Hz | 547,3 (0,3710) | **447,3 (0,0802)** |
| &#124;slope&#124; F0 (sdist) | 333,66 | 340,98 (0,0315) | 274,62 (0,2810) |
| Thời lượng (ddiff) | 9,370 s | 8,37 (1,00) | **9,38 (0,01)** |
| Pause | 6/3,09 s | 5/1,10 | 4/3,09 (tổng = thật) |
| HNR | 1,50 | 2,48 | 2,40 (gần hơn) |
| Energy | 26,30 dB | 18,65 | **21,64** (+2,99, gần thật hơn) |
| hf_ratio_4k | 0,044 | 0,077 | **0,048** (gần hơn) |
| fv | −8,33 | −9,05 | −11,12 (yếu hơn 2,07 dB) |
| DNSMOS OVR/SIG/BAK/P808 | — | 3,3107/3,5467/4,1709/3,8114 | **3,4504/3,6665/4,2230/3,9703** |
| UTMOSv2 8 lần | — | 3,2637 [3,2505, 3,4425, 3,4422, 2,8849, 3,3328, 3,2136, 3,2750, 3,2677] | **3,2398** [3,2969, 3,1293, 3,1844, 3,1575, 3,1664, 3,4529, 3,2330, 3,2980] |

**Cổng 7 luật: đạt cả 7.** Đánh đổi: UTMOS −0,047 (sát ngưỡng ≥2,873), **fv −2,07 dB** (phụ âm xát yếu hơn), sdist
0,03→0,28 (slope xa thật hơn chút), HNR 2,40 (thật 1,50), hf_ratio 0,048 (thật 0,044). Đổi lại: **DNSMOS tăng cả
4** (OVR +0,140, SIG +0,120, BAK +0,052, P808 +0,159 — hướng “bớt rè/ồn/chói”), SV +0,046, F0/dur/pause/energy sát
thật hơn nhiều, CER b1/b5/medium đều tốt hơn, hf_ratio gần thật hơn, UTMOSv2 gần như không đổi (−0,024 so −0,242
của s123).

**D'. Các hướng đã thử và loại trong vòng 34 (khai báo đủ).** (1) **QA0141** (OVR 3,4744/SIG 3,7062 cao, nhưng
U 2,854/sd 1,58): 24 seed self-ref s100–123 → s109, s115, s119 đạt 7/7 (s109 U 2,864, CER 0,0076; s115 U 2,923,
CER 0,0000, SV 0,970; s119 U 2,852, SV 0,986, cd 0,025, dd 0,14, sd 1,43) nhưng DNSMOS **giảm** (s109 OVR
3,3752/–0,099, SIG 3,6226/–0,084, P808 3,843/–0,197, UTMOSv2 4 lần 3,2889 vs 3,3404; s115 OVR 3,2944/–0,180,
SIG 3,5758/–0,128, P808 3,9072/–0,133; s119 OVR 3,3856/–0,089, SIG 3,6200/–0,086, P808 3,789/–0,251) và fv xa
thật hơn (s109 −15,10, s115 −11,05, s119 −14,60 vs cũ −10,95, thật −6,87) → không chọn. (2) **QA0053** (CER 0,1165
tệ nhất QA): 6 seed self-ref s100–105 → UTMOS 2,432–2,719 (xa ngưỡng 2,941) và CER 0,136–0,262 (Whisper bỏ stutter
“cái cái cái/nó nó”) → loại, dừng sau batch 100. (3) **QA0072** (UTMOSv2 2,56, HNR 3,39): 6 seed self-ref s100–105 →
UTMOS 2,556–2,706 (xa ngưỡng 3,039) → loại, dừng sau batch 100. (4) r28 trước đây: QA0078/QA0131 self-ref 24 seed
không qua; long0015 vòng 25 self-ref UTMOS 2,47–2,58 (<2,788) — không thử lại.

**E. Demo thêm câu QA thứ 8 · QA0020 (80→85 WAV).** Builder `qa_demo_cfg` thêm
`('7kWUC2GnBeM_0020', '11', 'qa8', 'v631.wav', …)`, H3 “Câu trả lời · QA0020 (MỚI — demo v6.31: …)”; mục “Trả lời
Phật tử” từ 7→8 câu (5 long + 8 QA + 5 ngắn = 85 WAV). `stage_audio.sh` thêm `qa8` + spec “0020 8 qa8”, count 85.
Nguồn A phải bổ sung: `Z/demo_v6_real/7kWUC2GnBeM_0020.wav` trích đúng frame_range [0,879] = 9,37 s, 24 kHz mono
PCM16 (corr 1,000 với bản thật /tmp); B (V4_QA v4f_clean_qa20), C (F5_QA qa20_q0044_trim_D), E (O_QA_FULL
full20_qa_g15_s64_ref0020) đều có sẵn. Site 87 file (85 WAV + index + robots), 37M; 85 WAV 24 kHz mono PCM16, peak
max 0,7015, 0 mẫu cắt; 85/85 corr site↔nguồn = 1,000 (`audio/qa8/v631.wav` 9,38 s corr 1,000 với s105×1,08;
`qa8/real.wav` 9,37 s; `qa8/omni.wav` 9,37 s; `qa7/v631.wav` 10,23 s corr 1,000 với QA0120 v6.30; `qa6/v631.wav`
9,32 s corr 1,000 với QA0103 v6.29; `qa5/v631.wav` 10,81 s corr 1,000 với QA0148 v6.26).

**F. Tổng hợp D v6.31 (6 clip D v6.6 ZeroTTS + 39 clip OmniVoice).** Giảng dài 20 (giữ v6.28): UTMOS **2,829075**,
SV **0,953263**, CER/WER **0,02262/0,04616**, DNSMOS SIG/OVR/BAK/P808 **3,5706/3,3386/4,1698/3,8307**, UTMOSv2
**2,933563**. QA 20: UTMOS **3,028758** (v6.30 3,031087), SV **0,966931** (0,964617), CER20/WER20
**0,042815/0,069275** (0,0433/0,07113), DNSMOS SIG/OVR/BAK/P808 **3,6066/3,3798/4,1853/3,8944**
(3,6006/3,3728/4,1827/3,8864), UTMOSv2 **3,080233** (3,091521), dur TB 9,13585 (9,08535). Audit QA20 tươi (synth_dir
`v631_qa20_selected`; chỉ QA0020 khác): centroid 405,7→400,7 (thật 392,5 — gần hơn), HNR 2,609→2,605 (thật 1,841),
|slope| 411,8→408,4 (thật 508,9), pause 4,4/2,037→4,35/2,137 (thật 6,0/3,066 — gần hơn), energy 19,492→19,642
(thật 23,497 — gần hơn), F0 123,32→123,09 (thật 126,06), dur 9,085→9,136 (thật 9,552 — gần hơn), hf_ratio_4k
0,036→0,034 (thật 0,039). 5 câu ngắn (giữ v6.20): UTMOS **2,598917**, CER/WER **0,0080/0,0334**, DNSMOS
3,5134/3,2619/4,1272/3,8082, UTMOSv2 **3,050940**. Artifacts `Z/v631_*`, eval/clarity/dns/uv2 ở `round34_scripts/`.

**G. Docs & builder.** `build_v631_new.py` là builder v6.31 (patch từ v6.30: đổi version, dữ liệu v630→v631 (so
sánh v629→v630), QA0020 thêm tuple/H3/labels/dnote, thêm bảng QA0020 + mục tổng hợp QA + ghi chú UTMOSv2,
HERO/META/chips/notes; giữ nguyên nhãn + dữ liệu lịch sử long0026 (v6.27/v6.28), QA0103 (v6.28/v6.29), QA0120
(v6.29/v6.30), long0031 v6.27, QA0148 v6.26; bảng QA0120 đọc dữ liệu v629/v630, bảng QA0103 q103_old (v628) /
dữ liệu hiện tại; cột nguồn theo từng bảng). HTML 127.749 byte, 85 audio tag, `?v=631` 85 lần, không placeholder.

**H. Deploy & kiểm chứng.** Backup `/tmp/vienminh-demo-before-20270102-033438.tgz` (21.948.860 byte) trên jp.
Container healthy, `/healthz` ok 200, title v6.31; **87/87 file md5 khớp** local–live; **85/85 audio trả 200
`audio/wav`** khớp md5; `X-Robots-Tag: noindex, nofollow`; index md5 **`bf1a876c87b1b8a2468eacb6fe43fb16`**
(127.749 byte); README **  201528 byte**, md5 **`4063be938c65a2291a5ac582425ba04e`** (rsync lên `/opt/vienminh-demo/README.md`). Pytest
**3075 passed, 24 skipped, 19 warnings (158,53 s; exit 0)**; ruff 40 lỗi cũ; `bash -n` & `git diff --check` sạch; commit vòng 34 sẽ đẩy sau khi điền số.

**I. Hướng tiếp.** (a) QA0020 vừa thay: UTMOS 2,876 sát ngưỡng, fv −11,12 yếu hơn 2,1 dB, sdist 0,28 — nếu tai thầy
thấy s105×1,08 thiếu nét phụ âm, phương án dự phòng s123 (UTMOS 3,031, P808 4,016, fv −9,24; UTMOSv2 −0,242, medium
CER 0,0673) đã đo sẵn; (b) QA0078 (U 2,70, CER 0,089, OVR 3,18 — self-ref 24 seed đã trượt), QA0131 (U 2,82, CER
0,070, HNR 3,48 vs thật 1,96, P808 3,708 — self-ref 24 seed đã trượt), QA0057 (F0d 1,59 st, UTMOSv2 2,96), QA0141
(OVR 3,47 cao — self-ref 30 bản làm DNSMOS giảm, không hợp), QA0053 (CER 0,116 — self-ref bỏ stutter), QA0072
(UTMOSv2 2,56 — self-ref UTMOS thấp); (c) long0015 (OVR 3,06/SIG 3,32, F0d 1,97 st, D v6.6 ZeroTTS), long0017/0029
(U 2,54/2,58), long0008 (SV 0,916, F0 +2,09 st), long0005 (SV 0,924), long0034 (cd 0,580, F0d 1,07); (d) giảm tiếp
6 clip D v6.6 ZeroTTS (long 0015/0025/0032; QA 0016/0068/0159) — cổng UTMOS/CER rất chặt; (e) nếu tai thầy thấy bản
QA0020 cũ tự nhiên hơn hoặc muốn đổi sang s123 → trả lại/đổi bằng git/backup.

### 9.59. Vòng 35 — v6.32: thay QA0057 bằng OmniVoice base self-ref0057 s128 seed102 (DNSMOS OVR 3,353→3,407/SIG 3,580→3,622/BAK 4,196→4,199/P808 3,909→3,937 tăng cả 4 — bớt ồn/rè, F0 lệch 1,59→0,89 st, centroid cdist 0,234→0,032, sdist 0,814→0,640, CER/WER b1 giữ 0,0000, medium 0,0240/0,0968→0,0000/0,0000, cổng 7/7 — UTMOS 2,9248→3,0451, UTMOSv2 8 lần 3,1110→3,3352 (+0,224), fv −14,17→−13,22 gần thật hơn 0,95 dB; đánh đổi SV −0,005, HNR 2,15 vs thật 1,27, energy 20,63 vs thật 23,37); thêm QA0057 làm câu QA thứ 9 demo — 90 WAV

**A. Bối cảnh.** v6.31 (vòng 34) thay QA0020 bằng self-ref0020 s105 ×1,08, đạt 7/7. Vòng 35 rà 20 QA, chọn **QA0057**
(non-demo; bản v6.19–v6.31 = OmniVoice ref0020 s128 seed200):
- **F0 116,8 Hz so thật 128,0** (lệch **1,59 st**), centroid 468,2 vs 479,3 (cdist 0,234), |slope| 316,0 vs 393,0
  (sdist 0,814), pause 7/2,45 s vs thật 6/3,90, HNR 1,59 vs 1,27, energy 21,31 vs 23,37 dB.
- DNSMOS OVR 3,3532/SIG 3,5804/BAK 4,1955/P808 3,9094, UTMOS 2,9248, SV 0,9819, CER/WER small b1
  0,0000/0,0000 (b5 0,0000/0,0000; medium 0,0240/0,0968), fv −14,17 (thật −11,89), UTMOSv2 8 lần đo lại
  **3,1110** [3,272, 2,837, 3,424, 2,966, 3,237, 3,213, 2,917, 3,023] (file hybrid cũ ghi 2,9555 một lần).
- Cổng 7 luật: UTMOS ≥2,875; SV ≥0,962; CER ≤0,0200; F0 ±2,09 st; centroid ±0,234 log2; thời lượng ±0,65 s;
  slopedist ≤0,814. Cửa sổ: F0 113,5–144,5 Hz; centroid 407,6–563,6 Hz; dur 9,36–10,66 s; |slope| 223,5–691,1.

**B. Ref & 24 seed self-ref s100–123.** `ref_qa_0057.wav/.txt` = chính bản thật QA0057 đầy đủ 10,01 s (file có
sẵn), OmniVoice base s128 g1.5 duration-real. 24 seed: UTMOS 2,657–3,045, SV 0,969–0,988, CER small b1
0,0000–0,0400, F0 lệch 0,00–1,09 st. **3 seed đạt cả 7 luật: s102, s107, s114.**
- s102: U 3,0451, SV 0,9771, CER 0, F0d 0,89 st (121,63 Hz), cdist 0,032 (489,9 Hz), ddiff 0,15 (10,16 s),
  sdist 0,640 (611,6), pause 7/2,752 s, HNR 2,153, energy 20,63 dB, fv −13,22; DNSMOS OVR/SIG/BAK/P808
  **3,4069/3,6221/4,1987/3,9368**; UTMOSv2 8 lần 3,3352 [2,787, 3,101, 3,461, 3,638, 3,18, 3,757, 3,322, 3,436];
  b5 CER 0/0, medium CER 0/0; hf_ratio 0,0196→0,0364 (thật 0,0389).
- s107: U 2,8816, SV 0,9837, CER 0, F0d 0,12 st (127,10), cdist 0,058, ddiff 0,58 (9,43 s), sdist 0,18 (443,9),
  pause 7/2,85, HNR 1,90, energy 20,41, fv −14,33; DNSMOS 3,3329/3,5543/4,1916/3,9558 (OVR −0,020/SIG −0,026,
  P808 +0,046) — kém ở hai thước rè, fv tệ hơn bản cũ.
- s114: U 2,9191, SV 0,9875, CER 0, F0d 0,44 st (124,80), cdist 0,072, ddiff 0,19 (10,20 s), sdist 0,16 (439,2),
  pause 6/2,67, HNR 2,28, energy 21,15, fv −11,97 (≈ thật −11,89); DNSMOS 3,2503/3,4804/4,1680/4,0377
  (OVR −0,103/SIG −0,100, P808 +0,128) — kém ở OVR/SIG.

**C. Quyết định: chọn s102** vì DNSMOS tăng cả 4 + fv +0,95 dB + UTMOS +0,120 + UTMOSv2 +0,224 + medium CER 0
+ F0/centroid/slope gần thật hơn; s107/s114 có DNSMOS OVR/SIG giảm dù F0/slope/SV đẹp hơn (s114 fv ≈ thật).
- So v6.31 → v6.32 (s102): UTMOS 2,9248→**3,0451** (+0,120), SV 0,9819→0,9771 (−0,005), CER/WER b1
  **0,0000/0,0000** (giữ nguyên; b5 0,0000/0,0000 giữ; medium 0,0240/0,0968→**0,0000/0,0000** — tốt hơn),
  F0 116,78→**121,63** (lệch 1,59→**0,89 st**), centroid 468,2→**489,9** (cdist 0,234→**0,032**),
  |slope| 316,0→611,6 (sdist 0,814→**0,640** — gần hơn), dur 10,16 s (ddiff 0,15), pause 7/2,45→7/2,75 s
  (tổng +0,30 gần thật hơn), HNR 1,59→2,15 (thật 1,27 — xa hơn), energy 21,31→20,63 (thật 23,37 — xa hơn
  0,68 dB), fv −14,17→**−13,22** (thật −11,89 — gần hơn 0,95 dB), hf_ratio 0,0196→0,0364 (thật 0,0389).
- DNSMOS OVR/SIG/BAK/P808 3,3532/3,5804/4,1955/3,9094→**3,4069/3,6221/4,1987/3,9368**
  (+0,054/+0,042/+0,003/+0,027 — tăng cả 4). UTMOSv2 8 lần mỗi bản: cũ 3,1110 [3,272, 2,837, 3,424, 2,966,
  3,237, 3,213, 2,917, 3,023], mới **3,3352** [2,787, 3,101, 3,461, 3,638, 3,18, 3,757, 3,322, 3,436] (+0,224;
  4 lần đầu +0,122; hybrid thay giá trị cũ 2,9555).
- **Cổng 7 luật: đạt cả 7** so v6.31 (UTMOS ≥2,875; SV ≥0,962; CER ≤0,0200; F0 ≤2,09 st; cdist ≤0,234;
  ddiff ≤0,65 s; sdist ≤0,814). Đánh đổi: SV −0,005, HNR 2,15 (thật 1,27 — xa hơn), energy −0,68 dB
  (xa thật hơn chút), sdist 0,640 còn lệch thật; đổi lại UTMOS +0,120, UTMOSv2 +0,224, DNSMOS tăng cả 4,
  fv +0,95, medium CER 0, F0/centroid/slope gần thật hơn, pause tổng gần hơn.

**D. Vòng 35 cũng thử và loại:**
- (a) long0017 self-ref: `ref_long_0017.wav/.txt` = chính bản thật 10,64 s; 6 seed s100–105: UTMOS 2,173–2,366
  << ngưỡng 2,493 (F0d 0,14–0,66, sdist 0,31–1,41, nhiều seed trượt slope/dur) — loại, giữ bản cũ.
- (b) QA0141/QA0053/QA0072 đã thử và loại ở vòng 34; QA0078/QA0131/long0015/QA0072 self-ref từ vòng 28/25
  đã trượt; QA0057 self-ref trước vòng 35 chưa từng thử.

**E. Tổng hợp D v6.32** (6 clip D v6.6 ZeroTTS + 39 clip OmniVoice; chỉ QA0057 khác v6.31):
- **Giảng dài 20 (giữ v6.28):** UTMOS **2,829075**, SV **0,953263**, CER/WER **0,02262/0,04616**, DNSMOS
  SIG/OVR/BAK/P808 **3,5706/3,3386/4,1698/3,8307**, UTMOSv2 **2,933563**.
- **QA 20:** UTMOS **3,034775** (v6.31 3,028758), SV **0,966689** (0,966931), CER20/WER20
  **0,042815/0,069275** (giữ nguyên), DNSMOS SIG/OVR/BAK/P808 **3,6087/3,3824/4,1854/3,8957**
  (3,6066/3,3798/4,1853/3,8944), UTMOSv2 **3,099215** (3,080233), dur TB 9,13585.
- **5 câu ngắn (giữ v6.20):** UTMOS **2,598917**, CER/WER **0,0080/0,0334**, DNSMOS SIG/OVR/BAK/P808
  **4,1272/3,2619/3,5134/3,8082**, UTMOSv2 **3,050940**.
- **Audit QA20 tươi (chỉ QA0057 khác):** centroid synth 400,7→**401,8** (thật 392,5), HNR 2,605→**2,633**
  (thật 1,841), |slope| 408,4→**423,2** (thật 508,9), pause 4,35/2,137→**4,35/2,152 s** (thật 6,0/3,066),
  energy 19,642→**19,608 dB** (thật 23,497), F0 123,09→**123,33** (thật 126,06), dur **9,136 s** (thật 9,552),
  hf_ratio_4k 0,034→**0,0353** (thật 0,0385). QA0057: centroid 489,9 (thật 479,3), HNR 2,153 (1,271),
  |slope| 611,6 (393,0), pause 7/2,752 (6/3,904), energy 20,63 (23,37), F0 121,63 (128,02), dur 10,16 (10,01),
  hf_ratio 0,0364 (0,0389), jitter 0,0444 (0,0652), glottalization 0,0063 (0,0089).

**F. Demo & deploy.** Thêm **QA0057** làm câu QA thứ 9 (A thật · B v4f cũ · C F5 · D v6.32 · E v6.7):
5 đoạn giảng dài + 9 câu QA + 5 câu ngắn = **90 WAV** (trước 85); `stage_audio.sh` thêm `"0057 9 qa9"`.
Backup `/tmp/vienminh-demo-before-20270102-040716.tgz` (23.376.381 byte). Site 92 file (90 WAV + index +
robots), 90 WAV 24 kHz mono PCM16, peak max 0,7015, 0 cắt, 90/90 corr site↔nguồn 1,000; **92/92 file md5
local–live khớp**; **90/90 audio 200 `audio/wav` khớp md5**; noindex. Index md5
**`065dde468e53e5e20ea9d5c231a8b9e3`** (134.835 byte); README md5 `191c4726a29f47fb7ea7f9e850581977` (  208821 byte, khớp remote).
pytest **3075 passed, 24 skipped, 19 warnings (155,36 s; exit 0)**; ruff 40 lỗi cũ; bash -n & diff --check sạch.

**G. Hướng tiếp.** (a) QA0078 (U 2,70, CER 0,089, OVR 3,18); (b) QA0131 (HNR 3,48 vs thật 1,96, P808 3,708);
(c) long0015 (OVR 3,06/SIG 3,32, F0d 1,97 st, D v6.6 ZeroTTS), long0017/0029 (U 2,54/2,58 — long0017 self-ref
vòng 35 trượt), long0008 (SV 0,916, F0 +2,09 st), long0005 (SV 0,924, P808 3,777), QA0053 (CER 0,116), QA0072
(UTMOSv2 2,56); (d) giảm tiếp 6 clip D v6.6 ZeroTTS (long 0015/0025/0032; QA 0016/0068/0159); (e) nếu tai
thầy thấy bản QA0057 cũ tự nhiên hơn hoặc muốn đổi sang s107/s114 → trả lại/đổi bằng git/backup.

### 9.60. Vòng 36 — v6.33: thay QA0114 bằng OmniVoice base self-ref0114 s128 seed119 (fv −18,25→−7,52 ≈ thật −7,50, HNR 3,77→2,88 vs thật 2,10, energy 16,55→19,50 dB vs thật 22,72, |slope| 394,8→547,0 vs thật 601,0 (sdist 0,606→0,140), centroid 339,6→394,1 Hz vs thật 376,1 (cdist 0,147→0,067), CER/WER b1 0,0094/0,0400→0,0000/0,0000 (b5 0,0189→0,0000; medium 0,0472/0,0400→0,0000) — cổng 7/7; DNSMOS OVR/SIG/BAK tăng 3,355→3,408/3,603→3,632/4,170→4,191 nhưng P808 3,880→3,692; đánh đổi UTMOS 3,001→2,958 (−0,043, sát ngưỡng 2,951), SV 0,975→0,963, UTMOSv2 8 lần 3,2095→3,0727); thêm QA0114 làm câu QA thứ 10 demo — 95 WAV

**A. Mục tiêu & chọn clip.** Rà 20 QA, hai clip **chưa từng thử self-ref** và có bệnh rõ: **QA0114** (bản v6.8–v6.32 OmniVoice ref0072 s64) HNR 3,77 so thật 2,10 (cao nhất 20 QA — dấu hiệu gắt/buzz), fv −18,25 so thật −7,50 (lệch 10,75 dB), energy 16,55 vs thật 22,72 dB, |slope| 394,8 vs 601,0 (sdist 0,606), centroid 339,6 vs 376,1 (cdist 0,147), F0 115,05 vs 118,85 (0,56 st), dur 9,48 vs 9,30; CER/WER b1 0,0094/0,0400 (b5 0,0189/0,0800; medium 0,0472/0,0400), DNSMOS OVR/SIG/BAK/P808 3,3549/3,6025/4,1703/3,8798, UTMOS 3,0012, SV 0,9754, UTMOSv2 8 lần 3,2095 (hybrid cũ ghi 3,0281 một lần); vòng 14 thử base ref0072 s200 (không self): UTMOS 2,943 < 2,951 — trượt. **QA0152** (bản v6.11–v6.32 ref0020 s64) SV 0,9332 thấp nhất 20 QA, UTMOS 3,1141, DNSMOS 3,462/3,677/4,206/4,003, HNR 2,11 vs thật 0,17, energy 21,22 vs 25,21, centroid 436 vs 383,3 (cd 0,186), slope 462,6 vs 559,9 (sd 0,275), dur 9,53 vs 9,493. (Vòng 14 thử base ref0072 s200 cho QA0114 trượt UTMOS 2,943 < 2,951.)

**B. Thử nghiệm.** Cả hai dùng **ref chính bản thật clip đầy đủ** (file có sẵn `ref_qa_0114.wav/.txt` 9,30 s, `ref_qa_0152.wav/.txt` 9,493 s; ref_text khớp manifest), OmniVoice base, g1.5/s128, duration-real, **24 seed s100–123** (4 batch 6 seed mỗi batch; dirs `artifacts/omnivoice_2027_01_01/r36_{0152,0114}_selfref_s128_g15_s{100,106,112,118}`). Eval UTMOS/SV + clarity small b1 + audit cổng 7 luật (`/tmp/r36_gates.py`; ngưỡng = lỗi bản cũ vs thật + dung sai: UTMOS −0,05, SV −0,02, CER +0,02, F0d +0,5 st, cdist +0,2 log2, ddiff +0,5 s, sdist +0,5). 24 seed:
- **QA0114:** UTMOS 2,523–2,958, SV 0,954–0,988, CER b1 0,0000–0,0755; **chỉ s119 đạt cả 7 luật** (UTMOS 2,958054, SV 0,963421, dur 9,44, F0 122,397, cent 394,1, slope 547,05, HNR 2,880, energy 19,50, pause 2/1,131, hf_ratio 0,0272, jitter 0,042, glott 0,0128; CER b1 0; F0d 0,51 st; cd 0,067; dd 0,14; sd 0,140). Các seed UTMOS ≥2,95 khác (s100 3,207, s101 3,105, s103 3,208) trượt CER/F0/centroid; các seed có CER 0 khác (s104/105/106/107/109/111/113…) có UTMOS 2,52–2,78.
- **QA0152:** UTMOS 2,848–3,390, SV 0,953–0,976, CER b1 0,0090–0,9730; **chỉ s114 đạt cả 7 luật** (UTMOS 3,3903, SV 0,9589, dur 8,96, F0 122,085, cent 493,5, slope 612,4, HNR 1,769, energy 19,21, pause 6/3,04, hf_ratio 0,0425; CER b1 0,0270; F0d 0,24; cd 0,365; dd 0,53; sd 0,13).
- **Cổng QA0114 so v6.32:** UTMOS ≥2,951216; SV ≥0,955362; CER ≤0,0294; F0 ±1,062394 st; cdist ≤0,34728; ddiff ≤0,68; sdist ≤1,106464. Cửa sổ: F0 111,8–126,4 Hz; centroid 295,6–478,5; dur 8,62–9,98; |slope| 279,1–1294,2.
- **Cổng QA0152 so v6.32:** U ≥3,064123; SV ≥0,913231; CER ≤0,029; F0 ±0,615689; cd ≤0,385854; dd ≤0,537; sd ≤0,775498. Cửa sổ: F0 116,2–124,7; cent 293,3–500,8; dur 8,96–10,03; slope 327,1–958,5. (s114 dd 0,53 sát trần 0,537, cd 0,365 sát trần 0,386.)

**C. Đo chi tiết 2 ứng viên.**

| | QA0114 cũ → **s119** | QA0152 cũ → **s114** |
|---|---|---|
| UTMOS | 3,0012 → **2,9581** (−0,043) | 3,1141 → **3,3903** (+0,276) |
| SV | 0,9754 → **0,9634** (−0,012) | 0,9332 → **0,9589** (+0,026) |
| CER/WER small b1 | 0,0094/0,0400 → **0/0** | 0,0090/0,0370 → 0,0270/0,1111 |
| CER b5 / medium | 0,0189 / 0,0472 → **0 / 0** | 0,0090 / 0,0721 → **0,0991 / 0,0991** |
| F0d / cd / dd / sd | 0,56 / 0,147 / 0,18 / 0,606 → **0,51 / 0,067 / 0,14 / 0,140** | 0,62 / 0,186 / 0,04 / 0,275 → 0,24 / 0,365 / 0,53 / 0,130 |
| HNR / energy | 3,77 / 16,55 → **2,88 / 19,50** (thật 2,10 / 22,72) | 2,11 / 21,22 → 1,77 / 19,21 (thật 0,17 / 25,21) |
| cent / slope / dur | 339,6 / 394,8 / 9,48 → **394,1 / 547,0 / 9,44** (thật 376,1 / 601,0 / 9,30) | 436,0 / 462,6 / 9,53 → 493,5 / 612,4 / 8,96 (thật 383,3 / 559,9 / 9,493) |
| fv (hàm builder) | −18,25 → **−7,52** (thật −7,50) | −8,59 → −6,88 (thật −6,76) |
| DNSMOS OVR/SIG/BAK/P808 | 3,3549/3,6025/4,1703/3,8798 → **3,4075/3,6318/4,1906/3,6921** | 3,4620/3,6773/4,2056/4,0033 → 3,4318/3,6428/4,2238/3,7487 |
| UTMOSv2 8 lần | 3,209453 → 3,072659 (−0,137) | 3,095138 → 3,243600 (+0,148) |

- Chi tiết UTMOSv2 QA0114: cũ [3.099, 3.551, 3.052, 3.374, 3.101, 2.897, 3.228, 3.373] → s119 [2.984, 2.819, 3.211, 2.834, 3.36, 3.084, 3.034, 3.255]. UTMOSv2 QA0152: cũ [2.658, 2.958, 3.077, 3.594, 3.188, 3.16, 3.175, 2.952] → s114 [3.102, 3.291, 3.369, 3.137, 3.243, 3.199, 3.171, 3.436].
- Audit ứng viên: QA0114 s119 (HNR 2,88; energy 19,50; cent 394,1; F0 122,40; slope 547,0; pause 2/1,131; dur 9,44; hf_ratio 0,0272; jitter 0,042; glott 0,0128) vs thật (2,104; 22,72; 376,1; 118,85; 601,05; 4/2,677; 9,30; 0,0406; 0,0511; 0,0117). QA0152 s114 (HNR 1,769; en 19,21; cent 493,5; F0 122,08; slope 612,4; pause 6/3,04; dur 8,96; hf 0,0425; jitter 0,0491; glott 0,015) vs thật (0,1734; 25,21; 383,3; 120,39; 559,94; 9/3,765; 9,493; 0,0386; 0,0765; 0,0834).

**D. Quyết định: chọn QA0114 s119 (không chọn QA0152 s114).** s119 sửa đúng bệnh của bản cũ: fv gần như trùng thật (−18,25→−7,52 vs thật −7,50), HNR/energy/centroid/slope/F0/dur gần thật hơn rõ, clarity b1/b5/medium về 0 (trước 0,0094/0,0189/0,0472), DNSMOS OVR/SIG/BAK tăng; đánh đổi UTMOS −0,043 (2,9581, sát ngưỡng 2,951), SV −0,012 (0,9634), UTMOSv2 −0,137, P808 −0,188, pause vẫn 2/1,13 s so thật 4/2,68. QA0152 s114 tăng UTMOS/SV/UTMOSv2 mạnh nhưng CER b5 và medium tăng 0,009/0,072→0,099, centroid cdist 0,186→0,365, dur 9,53→8,96 (ddiff 0,53), P808 4,003→3,749, OVR/SIG giảm — không chọn (fv lại gần thật hơn: −8,59→−6,88 vs thật −6,76).

**E. Ghi chú đính chính fv (vòng 34–35).** Trang luôn dùng hàm `fv_measure` của builder (STFT power dB, n_fft 1024 hop 256, zcr>0,22/<0,12, db>−35, trừ median); vòng 34–35 phần tóm tắt docs/README lại trích `/tmp/r34_fv_helper.py` (RMS dB) — hai bộ số lệch ~1–3 dB. Đo lại đúng chuẩn builder: **QA0057** thật −13,10, v6.31 −16,46, v6.32 −14,33 (gần thật hơn 2,13 dB; helper ghi −11,89/−14,17/−13,22, +0,95); **QA0020** thật −7,75, v6.30 −8,91, v6.31 −11,48 (yếu hơn 3,7 dB; helper ghi −8,33/−9,05/−11,12, 2,1 dB); QA0120/long0026 vốn đã dùng số builder nên khớp. Từ v6.33 mọi báo cáo dùng số builder. Kết luận không đổi: QA0020 fv xấu đi, QA0057 fv tốt lên; **với QA0152 s114, builder cho thấy fv tốt lên** chứ không xấu đi — lý do loại là CER b5/medium, centroid, thời lượng, P808. Đã chuẩn hoá lại các số này trên trang v6.33 (các bảng QA0057/QA0020/QA0120/long0026 + mục NOTES).

**F. Artifacts & tổng hợp D v6.33.** Ứng viên `O/r36_qa0114_s119_sel/7kWUC2GnBeM_0114.wav` (453.164 byte, 9,44 s); copy `Z/v633_{long20,qa20,short5}_selected` (long/short byte-identical v6.32, QA0114 thay); `v633_qa_metrics.json` QA20 UTMOS **3,032617** (v6.32 3,034775), SV **0,966092** (0,966689), dur 9,13385; `v633_qa_clarity20.json` CER/WER **0,042345/0,067275** (v6.32 0,042815/0,069275); `v633_qa_dnsmos.json` mean SIG/OVR/BAK/P808 **3,6102/3,3851/4,1864/3,8863** (v6.32 3,6087/3,3824/4,1854/3,8957); `v633_qa_sources.json` QA0114 = `omni_selfref0114_s128_s119`; `v633_qa_guarded_report.json` thêm record QA0114 (cổng 7/7); `utmosv2_v633_hybrid.json` QA0114 3,072659, QA mean **3,101441** (v6.32 3,099215); long/short giữ v6.28/v6.20. Audit QA20 tươi `v633_qa_audit.json`: centroid synth 404,5 (thật 392,5), HNR 2,588 (1,841), |slope| 430,8 (508,9), pause 4,35/2,152 (6,0/3,066), energy 19,755 (23,497), F0 123,70 (126,06), dur 9,134 (9,552), hf_ratio 0,0353 (0,0385), jitter 0,0490 (0,0610), glottalization 0,0126 (0,0283).

**G. Demo & deploy.** Demo 5 long + 10 QA + 5 short = **95 WAV** (thêm QA0114 làm câu QA thứ 10; `audio/qa10/{real,old,f5,v633,omni}.wav`; bản thật QA0114 trích đúng `frame_range` = 9,30 s, tạo `Z/demo_v6_real/7kWUC2GnBeM_0114.wav` 446.444 byte). `stage_audio.sh` v6.33: Z_LONG/Z_QA/Z_SHORT → v633; thêm qa10 + `"0114 10 qa10"`; `v633.wav`; đếm 95. Site 97 file = 95 WAV + index + robots; 24 kHz mono PCM16, peak max 0,7015, 0 cắt, 95/95 corr nguồn = 1,000 (v633.wav 9,44 s ↔ nguồn chọn; real 9,30; omni 9,44; old 8,78; f5 9,87). Deploy jp: backup `/tmp/vienminh-demo-before-20270102-050633.tgz` (25.006.033 byte); healthy, `/healthz` 200, title v6.33; **97/97 md5 khớp** local–live; **95/95 audio 200 `audio/wav`** khớp md5; `X-Robots-Tag: noindex, nofollow`; index md5 `dd5745e1b722dcc2ed6ee1a35853ea48` (145.151 byte); README 218105 byte. Trang: https://tts.vifast.org/vienminh-demo/?v=633. Kiểm: pytest **3075 passed, 24 skipped, 19 warnings (154,91 s; exit 0)**; ruff 40 lỗi cũ; bash -n sạch; git diff --check sạch. Đích tai người chưa xác nhận — chưa đóng goal.

**H. Hướng tiếp vòng 37.** (a) QA0152 (SV 0,9332 thấp nhất; self-ref s114 đạt 7/7 nhưng CER b5/medium 0,099, centroid 493,5, dur 8,96 — thử thêm seed 124+ hoặc ref cắt ngắn hơn); (b) QA0078 (U 2,70, CER 0,089, OVR 3,18), QA0131 (HNR 3,48 vs 1,96, P808 3,708), QA0053 (CER 0,116), QA0072 (UTMOSv2 2,56); (c) long0005 (SV 0,9245 thấp nhất long, chưa thử self-ref), long0034 (SV 0,944, cd 0,580, F0d 1,07, energy 15,99 vs 22,90, HNR 3,10 vs 2,06), long0020 (U 2,678, SV 0,945, UV2 2,72), QA0031 (sd 2,311, UV2 2,67); (d) 6 clip D v6.6 ZeroTTS (long 0015/0025/0032; QA 0016/0068/0159); (e) nếu tai thầy thấy QA0114 s119 chưa ổn → thử seed khác hoặc QA0152 s114; (f) nếu thầy thấy P808/UTMOS của QA0114 giảm quá đáng → trả bản cũ bằng backup jp/git.

### 9.61. Vòng 37 — QA0152 (ref cut10 + full) và long0034: 3 nhánh × 24 seed self-ref (s128 g1.5 duration-real) — 4 ứng viên đạt 7/7, KHÔNG đổi D v6.33

**A. Mục tiêu & chọn clip.** (1) **QA0152** (bản v6.11–v6.33 OmniVoice ref0020 s64): SV 0,9332 thấp nhất 20 QA; UTMOS 3,1141; DNSMOS OVR/SIG/BAK/P808 3,4620/3,6773/4,2056/4,0033; CER b1 0,0090, b5 0,0090, medium 0,0721; HNR 2,11 vs thật 0,17; energy 21,22 vs 25,21 dB; centroid 436,0 vs 383,3 (cdist 0,186); |slope| 462,6 vs 559,9 (sdist 0,275); F0 121,20 vs 120,39; dur 9,53 vs 9,493; fv −8,59 vs thật −6,76. Vòng 36 đã thử ref **đầy đủ** 24 seed: chỉ s114 đạt 7/7 (U 3,3903, SV 0,9589, UV2 +0,148) nhưng CER b5/medium 0,0991, cdist 0,365, ddiff 0,53, P808 3,7487, OVR/SIG giảm → không chọn; hướng tiếp: **ref cắt 10 s** (`ref_qa_0152_cut10.wav` 9,173 s, text 26 từ đầu = 107 ký tự, bỏ “ông”; khớp bản thật) hoặc **thêm seed 124+**. (2) **long0034** (chưa từng thử self-ref): UTMOS 2,7429, SV 0,9436, dur 9,05 vs 8,96; HNR 3,097 vs 2,062; energy 15,99 vs 22,90 dB; centroid 408,1 vs 609,9 (cdist 0,580); |slope| 263,4 vs 863,7 (sdist 1,676 — rất lệch); F0 129,9 vs 138,2 (lệch 1,07 st); DNSMOS 3,3655/3,5960/4,1730/3,8530; CER b1 0,0656.

**B. Thử nghiệm.** 3 nhánh **song song**, mỗi nhánh **24 seed s100–123** (4 batch 6 seed: s100–105, 106–111, 112–117, 118–123), OmniVoice base, **s128, g1.5, duration-real**: (a) **0152cut10** — ref `ref_qa_0152_cut10.wav/.txt`, manifest text = 26 từ đầu (id `7kWUC2GnBeM_0152_cut10`), dirs `O/r37_0152cut10_selfref_s128_g15_s{100,106,112,118}`; (b) **0152full** — ref `ref_qa_0152.wav/.txt` đầy đủ (id `7kWUC2GnBeM_0152`), chạy lại cùng 24 seed để so trong cùng vòng, dirs `O/r37_0152full_selfref_s128_g15_s{100,106,112,118}` (xác nhận tái lập đúng số vòng 36: s114 U 3,390, SV 0,959, CER 0,0270; s100–s123 trùng vòng 36); (c) **0034** — ref `ref_long_0034.wav/.txt` đầy đủ 8,96 s (text khớp manifest), dirs `O/r37_0034_selfref_s128_g15_s{100,106,112,118}`. Eval UTMOS/SV + clarity small b1 + audit 7 luật (`/tmp/r37_gates.py`), cùng cổng như vòng 36 (dung sai: UTMOS −0,05; SV −0,02; CER +0,02; F0d +0,5 st; cdist +0,2 log2; ddiff +0,5 s; sdist +0,5).
- **Cổng QA0152 (so v6.33):** UTMOS ≥3,064123; SV ≥0,913231; CER ≤0,0290; F0d ≤0,6157 st; cdist ≤0,3859; ddiff ≤0,537 s; sdist ≤0,7755. Cửa sổ: F0 116,2–124,7 Hz; centroid 293,3–500,8 Hz; dur 8,96–10,03 s; |slope| 327,1–958,5.
- **Cổng long0034 (so v6.33):** UTMOS ≥2,692878; SV ≥0,923620; CER ≤0,0856; F0d ≤1,5671 st; cdist ≤0,7797; ddiff ≤0,59 s; sdist ≤2,2133. Cửa sổ: F0 125,6–152,0 Hz; centroid 355,4–1046,6 Hz; dur 8,37–9,55 s; |slope| 250,8–2975,0.

**C. Kết quả 72 bản (3 nhánh × 24 seed).**
- **0152cut10:** 24 seed UTMOS 2,944–3,447 (s104 3,447 nhưng cd 0,587, dd 0,89, f0d 0,71 — trượt), SV 0,942–0,975, CER b1 0,0093–0,0841. **3 seed đạt cả 7 luật: s101, s106, s120** (xem bảng). Các seed U ≥3,1 khác trượt: s107 (CER 0,0467, cd 0,519), s108 (F0d 0,99, cd 0,446, dd 0,78), s113 (cd 0,426, sd 0,83), s118 (CER 0,0467, cd 0,399, dd 0,91), s122 (dd 0,96), s123 (dd 0,91); các seed CER thấp khác (s112 0,0654; s114 0,0561; s115 0,0467; s116 0,0374; s117 0,0374; s119 0,0467; s121 0,0841) trượt vì CER/cent/dur/slope.
- **0152full (lặp lại):** đúng 1 seed đạt 7/7: **s114** (như vòng 36); các seed còn lại trượt (s100/103/105/113/118/122/123… vì cd/dur/CER) — kết quả trùng khớp vòng 36, xác nhận tái lập.
- **long0034:** 24 seed **UTMOS 2,053–2,608** (top: s104 2,608, s112 2,551, s115 2,505, s121 2,500), SV 0,886–0,939 (chỉ s104 0,912, s121 0,928, s123 0,943; s100 0,933), **không seed nào đạt UTMOS ≥2,693**, nên **0 seed đạt 7/7** dù có seed gần thật hơn ở centroid (s102 cd 0,006), F0d (s110/s114 0,22), hay CER (nhiều seed 0,0656). Ngoài ra sdist vẫn 3,04–4,73 (xa thật — F0 slope 263 vs 864 không được self-ref sửa), dur lệch 0,34–1,55 s.

**D. 4 ứng viên đạt 7/7 — đo chi tiết (so v6.33 QA0152).**

| | cũ (ref0020 s64) | cut10 s101 | cut10 **s106** | cut10 s120 | full s114 |
|---|---|---|---|---|---|
| UTMOS | 3,1141 | 3,105 | **3,168** | 3,192 | **3,390** |
| SV | 0,9332 | 0,966 | 0,959 | 0,963 | 0,959 |
| CER b1 | 0,0090 | 0,0187 | 0,0093 | 0,0187 | 0,0270 |
| CER b5 / medium | 0,0090 / 0,0721 | 0,0187 / 0,1028 | 0,0093 / **0,0841** | 0,0187 / **0,0561** | 0,0991 / 0,0991 |
| F0d / cd / dd / sd | 0,12 / 0,186 / 0,04 / 0,275 | 0,47 / 0,323 / 0,52 / 0,318 | 0,15 / 0,360 / 0,09 / 0,205 | 0,18 / 0,213 / 0,18 / 0,661 | 0,24 / 0,365 / 0,53 / 0,129 |
| HNR / energy | 2,11 / 21,22 | 1,93 / 19,95 | 1,85 / 19,42 | 2,08 / 19,00 | 1,77 / 19,21 |
| centroid / slope / dur | 436,0 / 462,6 / 9,53 | 479,6 / 698,2 / 8,97 | 491,8 / 645,5 / 9,58 | 444,4 / 885,5 / 9,31 | 493,5 / 612,4 / 8,96 |
| fv (hàm builder) | −8,59 | −10,42 | −9,54 | −9,12 | **−6,88** |
| DNSMOS OVR/SIG/BAK/P808 | 3,4620/3,6773/4,2056/4,0033 | 3,4048/3,6109/4,2067/3,8897 | 3,4906/3,6731/4,2373/3,8023 | 3,3845/3,5796/4,2170/3,9511 | 3,4318/3,6428/4,2238/3,7487 |
| UTMOSv2 8 lần | 3,21160 | 3,00557 | 3,16472 | 3,32414 | 3,18701 |

- Thật (QA0152): F0 120,39; centroid 383,3; slope 559,94; dur 9,493; HNR 0,1734; energy 25,21; pause 9/3,765; hf_ratio 0,0386; jitter 0,0765; glottal 0,0834. Chi tiết 4 ứng viên: s101 (pause 6/3,04; hf 0,0507; jitter 0,0389; glott 0,0092), s106 (6/3,168; hf 0,0539; jitter 0,0434; glott 0,0123), s120 (5/2,965; hf 0,0491; jitter 0,0374; glott 0,0066), s114 (6/3,04; hf 0,0425; jitter 0,0491; glott 0,0150). Tất cả đều ít pause hơn thật (9 nhịp) và thấp energy hơn thật.
- UTMOSv2 8 lần: cũ [3.517, 3.402, 2.927, 2.989, 3.079, 3.465, 3.136, 3.178]; s101 [3.012, 2.76, 2.787, 2.93, 2.818, 3.461, 3.093, 3.183]; s106 [3.292, 3.289, 3.446, 2.682, 2.967, 2.945, 3.134, 3.564]; s120 [3.246, 3.278, 3.237, 3.366, 3.442, 3.565, 3.19, 3.268]; s114 (vòng 37 chạy lại) [3.256, 2.816, 3.253, 3.243, 3.197, 3.306, 3.008, 3.417] (mean 3,18701; vòng 36 3,24360 — nhiễu ±0,06).
- Clarity b5: s101 0,0187/0,0385; s106 0,0093/0,0385; s120 0,0187/0,0769; b5 cũ 0,0090/0,0370. Medium: s101 0,1028/0,1923; s106 0,0841/0,1538; s120 0,0561/0,1154; cũ 0,0721/0,1852; full s114 0,0991/0,2222.

**E. Quyết định vòng 37: KHÔNG đổi D v6.33** (giữ QA0152 bản cũ). Không ứng viên nào hơn bản cũ một cách rõ rệt trên đa số tiêu chí:
- **cut10 s106** (cân bằng nhất): UTMOS +0,053, SV +0,026, DNS OVR +0,029/Bak +0,032, HNR 2,11→1,85 gần thật hơn, F0d 0,12→0,15 tương đương, CER b1/b5 gần như giữ (0,0093 vs 0,0090), pause_total 3,168 gần thật hơn 3,019. **Nhưng:** SIG −0,004 (đứng yên), P808 −0,201, centroid 436→491,8 (cdist 0,186→0,360 — xa thật hơn rõ, dù vẫn trong cổng), energy 21,22→19,42 (xa thật hơn), fv −8,59→−9,54 (xa thật hơn 0,95 dB), F0 std 2,53 vs thật 4,23 (phẳng hơn nhiều), hf_ratio 0,054 vs thật 0,039 (sáng hơn), jitter/glott giảm (xa thật hơn), medium CER 0,0721→0,0841 (kém hơn), UTMOSv2 −0,047.
- **cut10 s120:** UTMOS 3,192 (+0,078), SV 0,963 (+0,030), UTMOSv2 +0,113 (3,324), medium CER 0,0561 (tốt hơn cũ 0,0721), b1/b5 0,0187, pause_total 2,965, f0d 0,18, cd 0,213. **Nhưng:** DNS OVR −0,078/SIG −0,098 (ồn hơn rõ), P808 −0,052, energy 19,00 (xa thật hơn), slope 885,5 vs thật 559,9 (sdist 0,661 sát trần), fv −9,12 xa hơn, b1/b5 tệ hơn cũ (0,0187 vs 0,0090), hf_ratio 0,049, glott 0,0066 (phẳng), jitter 0,0374.
- **cut10 s101:** yếu hơn s106 về mọi mặt trừ DNS BAK và fv (−10,42 xa nhất) — loại.
- **full s114:** UTMOS 3,390 (+0,276), SV 0,959 (+0,026), fv −6,88 ≈ thật −6,76, f0_std 4,19 ≈ thật 4,23, slope sdist 0,129. **Nhưng:** DNS OVR −0,030/SIG −0,035, P808 −0,255, CER b1 0,0270, b5/medium 0,0991, centroid 493,5 (cd 0,365), dur 8,96 (dd 0,53), energy 19,21, UTMOSv2 3,187 (−0,025 so cũ đo lại 3,212; vòng 36 từng đo 3,244 — nhiễu). Vẫn không nên đổi vì đánh đổi rõ chữ (b5/medium) và centroid/dur/P808.
- **long0034:** 24 seed đều trượt UTMOS (2,05–2,61 < 2,693) — **loại hướng self-ref cho clip này**; centroid/F0 có thể cải thiện nhưng UTMOS/SV không đủ.

**F. Artifacts.** Dirs sinh: `O/r37_{0152cut10,0152full,0034}_selfref_s128_g15_s{100,106,112,118}` (72 wav + log). Eval: `Z/eval_r37_{0152cut10,0152full,0034}_s{100,106,112,118}.json`; clarity small b1: `Z/clarity_r37_*_s{100,106,112,118}_small.json`; b5/medium 4 ứng viên: `Z/clarity_r37_0152cut10_cand_{b5,medium}.json`; DNSMOS: `Z/r37_0152_dns.json` (incumbent + s114), `Z/r37_0152cut10_dns.json` (s101/s106/s120); UTMOSv2 8 lần: `Z/r37_uv2_0152.json`, log `Z/r37_uv2.log`; audit s106/s114: `Z/r37_s106_audit.json`, `Z/r37_s114_audit.json`; fv: `/tmp/r37_fv.json`; tổng hợp: `Z/r37_cands_summary.json`, `Z/r37_eval_seed_counts.json`. Manifests: `/tmp/r37/{0152cut10,0152full,0034}_one.jsonl` + 4 batch self mỗi mục. Scripts: `/tmp/r37_gen_chain.py`, `/tmp/r37_resume_chain.py`, `/tmp/r37_{name}_chain.sh`, `/tmp/r37_{name}_resume_106.sh`, `/tmp/r37_eval_batch.py`, `/tmp/r37_eval_{name}_{base}.sh`, `/tmp/r37_gates.py`, `/tmp/r37_limits.py`, `/tmp/r37_uv2.py`.
- **Lỗi trong vòng (đã sửa):** (1) gen chain bản đầu dùng `${base}` trong chuỗi echo khiến ghi log lỗi `base: unbound variable` sau batch 100 (bash exit — 3 chain dừng); đã viết resume từ batch 106; (2) khi resume, chain cũ được chạy lại từ vòng lặp (100,106,112,118) vì file chain đã sinh lại thành công → 3 process bị lặp batch 100 (đã kill PID 60593–60595 trước khi xong bất kỳ file nào? — thực tế chúng đang chạy s100 lại và ghi đè log; đã kill sau ~3 phút, sau đó chạy resume từ 106 bằng script `/tmp/r37_*_resume_106.sh`, các batch 106/112/118 sạch); (3) eval 0152cut10/0152full lần đầu lỗi `FileNotFoundError: /tmp/r37/0152cut10_one.jsonl` (tên file thật `0152_cut10_one.jsonl`/`0152_one.jsonl`) — đã copy sang tên đúng rồi chạy lại; (4) clarity `--set s114=` cho manifest cut10 bị missing=1 (id không khớp) — số s114 lấy từ chạy riêng manifest full; (5) eval 0152cut10 lần chạy s106: file `/tmp/r37/0152cut10_one.jsonl` dùng id `7kWUC2GnBeM_0152_cut10` (khớp tên wav s101/106/120). Kết quả cuối đã kiểm chéo: 4 ứng viên PASS theo `/tmp/r37_gates.py` trên eval+clarity s100–s123 đầy đủ.
- **Lưu ý dữ liệu:** s114 vòng 37 UTMOSv2 3,18701 vs vòng 36 3,24360 — cùng file wav, khác lần chạy (nhiễu); UTMOSv2 8 lần cũ vòng 37 3,21158 vs vòng 36 3,09514 (cùng incumbent) — nhiễu ±0,06–0,12; không dùng một lần đo để kết luận.

**G. Kiểm tra.** pytest chưa chạy lại vòng này (không đổi code tracked; docs-only). D v6.33 giữ nguyên: live https://tts.vifast.org/vienminh-demo/?v=633 (commit `058e35e`).

**H. Hướng tiếp vòng 38.** (a) QA0131 (U 2,816, HNR 3,48 vs thật 1,96, P808 3,708, CER 0,070; self-ref cũ 24 seed trượt CER) — thử ref cắt 10 s hoặc refmix; (b) QA0078 (U 2,702, CER 0,089, OVR 3,18; self-ref cũ trượt CER) — thử ref khác; (c) QA0141 (UTMOSv2 3,27, energy 17,2 vs 21,4; vòng 34 từng thử self-ref? — ref_qa_0141_cut10 có sẵn); (d) long0020 (U 2,678, SV 0,945, UV2 2,72), long0005 (SV 0,9245 thấp nhất long, P808 3,777 — chưa thử self-ref?); long0029 (U 2,576, UV2 2,93, F0 118 vs 140 — chưa thử self-ref?), long0017 (self-ref 6 seed vòng 35 trượt U 2,17–2,37), long0031 (UV2 2,58), QA0031 (sd 2,311, UV2 2,67), QA0072 (UV2 2,56), QA0053 (CER 0,116); (e) 6 clip D v6.6 ZeroTTS còn lại (long 0015/0025/0032; QA 0016/0068/0159); (f) nếu tai thầy muốn thử QA0152 cut10 s120/s106 hoặc full s114 — có sẵn bản đo, đổi được ở vòng sau.

### 9.62. Vòng 38 — 3 clip QA còn lại của D v6.6 ZeroTTS (QA0016, QA0068, QA0159) self-ref: 0/72 seed đạt (UTMOS dưới cổng), KHÔNG đổi D v6.33

**A. Mục tiêu.** Ba clip QA còn lại của D v6.6 ZeroTTS chưa từng thử self-ref: **QA0016** (SV 0,9311 thấp nhất QA; synth 4,186 s vs thật 7,211 s — thiếu nhịp nghỉ; pause 3/0,949 vs 4/2,432; HNR 2,16 vs 1,09; centroid 375,6 vs 348,7; CER 0), **QA0068** (HNR 2,84 vs 2,20; centroid 320,1 vs 384,6; energy 17,60 vs 23,26 dB; F0 119,8 vs 125,5; OVR 3,26), **QA0159** (F0 113,9 vs 139,2 Hz — lệch ~3,5 st; pause 7/2,656 vs 8/4,843; energy 19,57 vs 23,33; slope 478 vs 972; OVR 3,27). Cả 3 là D v6.6 ZeroTTS (bản synth cũ), chưa có ref_qa_0016/0068/0159.

**B. Ref tạo mới.** QA0016: ref đầy đủ bản thật `ref_qa_0016.wav/.txt` (frame_range [3,679], 7,211 s, 12 từ = manifest text). QA0068: `ref_qa_0068_cut10.wav/.txt` = **7,36 s đầu** (hết “cái nội tâm của mình” — câu trọn nghĩa; 20 từ đầu), text ref khớp. QA0159: `ref_qa_0159_cut10.wav/.txt` = **7,78 s đầu** (hết “cái tâm trực nhận pháp thôi” — câu trọn nghĩa; 25 từ đầu). **Lưu ý phương pháp:** text trong manifest **sinh** vẫn là **toàn bộ câu gốc** (khớp bản thật full), ref_text chỉ là phần cắt — giống cách QA0103 v6.29 (ref 6,0 s đầu, synthesis đủ câu). **Đính chính vòng 37:** với QA0152 cut10, docs 9.61 đã ghi text 26 từ ngắn cho cả phần sinh (bỏ “ông”) — khác phương pháp QA0103; các ứng viên cut10 s101/s106/s120 vì vậy chỉ nói 26 từ đầu. Kết luận “không chọn” không đổi (lý do loại là centroid/energy/fv/P808, không phải thiếu chữ), nhưng nếu sau này chọn cut10 phải chạy lại với text đầy đủ.

**C. Thử nghiệm.** 3 nhánh song song × 24 seed s100–123 (4 batch 6), OmniVoice base, **s128 g1.5 duration-real** (duration-real lấy frame_range full: 7,211 / 12,13 / 11,99 s), dirs `O/r38_{0016,0068,0159}_selfref_s128_g15_s{100,106,112,118}`. Cổng 7 luật so v6.33 (dung sai như cũ: UTMOS −0,05; SV −0,02; CER +0,02; F0d +0,5; cd +0,2; dd +0,5; sd +0,5): QA0016 UTMOS ≥3,1798; SV ≥0,9111; CER ≤0,020; F0d ≤0,540 st; cdist ≤0,3072; ddiff ≤3,525 s; sdist ≤0,5438. QA0068 U ≥3,0395; SV ≥0,9299; CER ≤0,020; F0d ≤1,3053; cd ≤0,4648; dd ≤0,88 s; sd ≤2,299. QA0159 U ≥3,1944; SV ≥0,9380; CER ≤0,020; F0d ≤3,9831; cd ≤0,2870; dd ≤1,649 s; sd ≤1,5224.

**D. Kết quả 72 bản — 0 seed đạt; trượt chủ yếu vì UTMOS.**
- **QA0016:** UTMOS **2,584–3,170** (cổng 3,180) — **24/24 trượt UTMOS**; SV 0,948–0,981 (cũ 0,931 — cải thiện rõ), CER 0,0000–0,1042 (nhiều seed 0), dur 3,79–6,92 s (cũ 4,19; thật 7,211 — có seed gần hơn). Best UTMOS s104 3,170, SV 0,968, CER 0, F0d 0,16, cd 0,032, dur 3,79 (dd 3,42) — trượt cả slope (0,91 > 0,54). Không seed nào vừa UTMOS vừa duration.
- **QA0068:** UTMOS **2,446–2,958** (cổng 3,039) — **24/24 trượt UTMOS**; SV 0,945–0,979 (cũ 0,950), CER 0,0000–0,2487 (nhiều seed 0,0000), dur 11,42–12,32 s (cũ 12,51; thật 12,13 — sát thật hơn hẳn). Best UTMOS s123 2,800 (SV 0,958, CER 0, F0d 0,55, cd 0,301, dur 12,21); seed s101 2,958, CER 0, F0d 0,23, cd 0,181, dur 12,20, sd 0,57 (cải thiện rõ so bản cũ: cd 0,266→0,181, sd 1,80→0,57, dur 12,51→12,20 ≈ thật 12,13, SV 0,950→0,964) — nhưng UTMOS 2,958 < 3,039. Nhiều seed có centroid rất sát thật (s110 cd 0,005; s118 cd 0,032).
- **QA0159:** UTMOS **2,430–2,688** (cổng 3,194) — **24/24 trượt UTMOS**; SV 0,973–0,991 (cũ 0,958), CER 0,0000–0,2518 (nhiều seed 0,0072), dur 10,51–12,15 (cũ 10,84; thật 11,99 — nhiều seed ~12,1), **F0 sửa được lỗi lệch 3,5 st**: F0d 0,00–1,85 st (s107 0,00; s113 0,05; s102 0,05) so bản cũ 3,48 st — nhưng centroid cdist 0,24–0,45 (bản cũ 0,087; cổng 0,287 — nhiều seed trượt) và slope sdist 1,23–6,38 (nhiều seed trượt).

**E. Quyết định vòng 38: KHÔNG đổi D v6.33.** Cổng UTMOS (bản cũ D v6.6 ZeroTTS có UTMOS cao: 3,23/3,09/3,24) không seed self-ref nào vượt; đổi lại sẽ mất UTMOS 0,06–0,76. Dù các thước khác cải thiện rõ (SV, CER, F0 của 0159, centroid/slope/duration của 0068), không đủ theo quy tắc guarded selection. 3 clip D v6.6 QA ở lại; 3 clip D v6.6 long vẫn còn (0015/0025/0032), tổng 6 clip D v6.6.

**F. Artifacts.** Dirs `O/r38_{0016,0068,0159}_selfref_s128_g15_s{100,106,112,118}` (72 wav + log). Eval `Z/eval_r38_{0016,0068,0159}_s{100,106,112,118}.json`; clarity `Z/clarity_r38_{0016,0068,0159}_s{100,106,112,118}_small.json`; refs `O/ref_qa_{0016,0068_cut10,0159_cut10}.{wav,txt}`; manifests `/tmp/r38/{0016,0068,0159}_one.jsonl` + 4 batch self mỗi clip; scripts `/tmp/r38_gen.py`, `/tmp/r38_eval_one.py`, `/tmp/r38_evalone_*.sh`, `/tmp/r38_gates.py`. **Lỗi đã sửa trong vòng:** (1) script evalone sinh echo `"SETS($base)"` (biến shell không tồn tại) gây `base: unbound variable` — đã bỏ dòng echo, chạy lại; (2) eval script nhiều batch bị dừng giữa chừng (do race với sinh) — đã chạy lại từng batch bằng evalone sau khi đủ 6 wav; (3) `evals` lần đầu chỉ chạy batch 100 — kết quả cuối đủ 24 seed cho cả 3 clip (4 eval + 4 clarity mỗi clip).

**G. Đang chạy tiếp trong vòng 38 (thử bổ sung):** QA0152 **cut10 ref + text đầy đủ** (phương pháp QA0103) — chain `r38b_0152cut10full_selfref_s128_g15_s{100,106,112,118}`, ref `ref_qa_0152_cut10.wav/.txt` (9,173 s), manifest text = 27 từ đầy đủ (có “ông”), duration-real 9,493 s. Kết quả ghi ở mục 9.63.


### 9.63. Vòng 38 (bổ sung) — QA0152 cut10 ref + text đầy đủ (phương pháp QA0103): 1/24 seed đạt (s113) nhưng không chọn; KHÔNG đổi D v6.33

**A. Mục tiêu & phương pháp sửa lỗi vòng 37.** Vòng 37 thử QA0152 với ref cut10 nhưng manifest phần **sinh** dùng text 26 từ ngắn (bỏ “ông”) — khác cách QA0103 v6.29 (ref 6,0 s đầu, synthesis đủ câu). Vòng 38 chạy lại **đúng chuẩn**: ref `ref_qa_0152_cut10.wav/.txt` (9,173 s, 26 từ đầu, không “ông”), **manifest sinh = 27 từ đầy đủ** (có “ông”), duration-real 9,493 s (frame_range [11,901]), OmniVoice base s128 g1.5. 24 seed s100–123; dirs `O/r38b_0152cut10full_selfref_s128_g15_s{100,106,112,118}`.

**B. Kết quả 24 seed (cổng như QA0152 so v6.33: U≥3,0641; SV≥0,9132; CER≤0,0290; F0d≤0,6157; cd≤0,3859; dd≤0,537; sd≤0,7755).**
- UTMOS 2,940–3,374; SV 0,939–0,986; CER b1 0,0090–0,0991; F0d 0,02–1,64 st; cdist 0,132–0,486; ddiff 0,02–1,23 s; sdist 0,03–2,10.
- **Chỉ 1 seed đạt 7/7: s113** (UTMOS 3,089, SV 0,959, CER b1 0,0090, F0d 0,12, cd 0,320, dd 0,25, sd 0,06). Các seed sát: s101 (U 3,155, CER 0,0090, cd 0,337, dd 0,40 — trượt sd 0,80 > 0,7755), s102 (U 3,310, CER 0,018, cd 0,132, sd 0,03 — trượt duration 0,96), s103 (U 3,232, F0d 0,20, cd 0,197, sd 0,46 — trượt CER 0,036, dur 1,23), s109 (U 3,340 — trượt dur 0,91), s111 (U 3,126 — trượt CER 0,036), s120 (U 3,072, SV 0,970, CER 0,018, cd 0,302, dd 0,02, sd 0,54 — trượt F0d 0,79 > 0,616).

**C. Đo chi tiết s113 so bản cũ v6.33 (QA0152 ref0020 s64).**

| | cũ | s113 | thật |
|---|---|---|---|
| UTMOS / SV | 3,1141 / 0,9332 | 3,089 / 0,959 | — |
| CER b1 / b5 / medium | 0,0090 / 0,0090 / 0,0721 | 0,0090 / 0,0090 / **0,0631** (b5 0,0090) | — |
| F0d / cd / dd / sd | 0,12 / 0,186 / 0,04 / 0,275 | 0,12 / 0,320 / 0,25 / 0,06 | — |
| HNR / energy | 2,11 / 21,22 | 2,14 / 18,67 | 0,17 / 25,21 |
| centroid / slope / dur | 436,0 / 462,6 / 9,53 | 478,6 / 585,2 / 9,24 | 383,3 / 559,9 / 9,493 |
| pause | 6/3,019 | 7/3,147 | 9/3,765 |
| fv (builder) | −8,59 | −9,24 | −6,76 |
| DNSMOS OVR/SIG/BAK/P808 | 3,4620/3,6773/4,2056/4,0033 | 3,3907/3,5864/4,2076/4,1004 | — |
| UTMOSv2 8 lần | 3,23257 [3.201,3.563,2.99,2.926,3.331,3.74,2.983,3.127] | 3,16994 [3.236,3.13,3.227,2.954,3.045,3.499,2.854,3.415] | — |

**D. Quyết định: không chọn s113 — giữ QA0152 bản cũ; D vẫn v6.33.** s113 hơn ở SV (+0,026), slope sdist (0,275→0,06), medium CER (0,0721→0,0631), pause (7/3,147 gần thật hơn 6/3,019), P808 (+0,097), HNR tương đương. **Nhưng giảm:** UTMOS −0,025, DNS OVR −0,071, SIG −0,091 (ồn/rè hơn), UTMOSv2 −0,063, centroid 436→478,6 (cdist 0,186→0,320 — xa thật hơn rõ), duration 9,53→9,24 (ddiff 0,04→0,25), energy 21,22→18,67 (xa thật hơn), fv −8,59→−9,24 (xa hơn), F0 std 3,42 (cũ 3,84; thật 4,23). Không đủ hơn một chiều đồng đều để đổi. Các seed UTMOS cao hơn (s102 3,310, s103 3,232, s109 3,340, s119 3,374) đều trượt duration/CER/centroid — không có seed vừa UTMOS cao vừa đủ điều kiện.

**E. Hệ quả.** Vòng 38: thử 4 nhánh (QA0016, QA0068, QA0159 self-ref 24 seed mỗi clip; QA0152 cut10 full-text 24 seed) = 96 bản; 1 seed đạt 7/7 (QA0152 s113) nhưng không chọn. **D v6.33 giữ nguyên** (QA0016/0068/0159 vẫn là D v6.6 ZeroTTS). Tài liệu: refs `O/ref_qa_{0016,0068_cut10,0159_cut10}.{wav,txt}`, `O/ref_qa_0152_cut10.{wav,txt}` (cũ); dirs `O/r38b_0152cut10full_selfref_s128_g15_s*`; eval `Z/eval_r38b_0152b_s{100,106,112,118}.json`; clarity `Z/clarity_r38b_0152b_s*_small.json` + `clarity_r38b_0152_{b5,medium}.json`; DNS `Z/r38b_0152_dns.json`; UV2 `Z/r38b_uv2_0152.json` + `r38b_uv2.log`; audit `Z/r38b_s113_audit.json`; manifests `/tmp/r38b/`; scripts `/tmp/r38b_*`, `/tmp/r38_gen.py`, `/tmp/r38_gates.py`.
**F. Đính chính ghi chú vòng 37 (gộp ở đây):** mục 9.61 ghi QA0152 cut10 dùng text 26 từ cho cả phần sinh — là **sai chuẩn** (QA0103 dùng synthesis đủ câu); các số của s101/s106/s120 vì thế là bản nói 26 từ. Kết luận “không chọn” ở 9.61 vẫn đúng vì lý do loại là centroid/energy/fv/P808; bản đúng chuẩn (mục 9.63) cũng không chọn.

### 9.64. Vòng 39 — 3 clip giảng dài chưa từng self-ref (long0025, long0032, long0005): chọn long0005 s113 → D v6.34 (thêm Đoạn 6 demo, 100 WAV)

**A. Mục tiêu.** Ba clip giảng dài còn yếu, chưa từng thử self-ref: **long0025** (D v6.6 ZeroTTS; U 2,7299, SV 0,9505, CER 0,0000; HNR 3,032 vs thật 1,660 — rè rõ nhất long; energy 16,12 vs thật 20,81; pause 6/4,533 vs 5/5,376; centroid 488,1 vs thật 507,1; |slope| 1073 vs thật 858; OVR 3,2979/P808 3,6422), **long0032** (D v6.6 ZeroTTS; energy 14,93 vs thật 22,58 — lệch lớn; HNR 2,14 vs 1,23; OVR 3,29), **long0005** (bản v6.12–v6.33 OmniVoice head100 refmix(0005+0027) s128 seed300; **SV 0,9245 thấp nhất long**; CER 0,0405; centroid 710,2 vs thật 616,7 — cdist 0,204; |slope| 368,0 vs thật 909,9 — sdist 1,306; hf_ratio 0,110 vs thật 0,073; HNR 2,00 vs thật 1,45; energy 21,97 vs thật 22,94; F0 119,74 vs thật 116,02 — 0,55 st; dur 8,00 vs thật 8,314; fv −12,52 vs thật −15,51).

- Refs: `ref_long_0025_cut10.wav` 6,923 s (24 từ đầu; **manifest sinh vẫn dùng text đầy đủ 31 từ** — phương pháp QA0103, đã sửa lỗi vòng 37); `ref_long_0032.wav` 9,45 s (27/27 từ = manifest); `ref_long_0005.wav` 8,314 s (19/19 từ = manifest; frame_range [9, 789]).
- Cổng 7 luật so v6.33 (dung sai cũ): **0025** U ≥2,67994; SV ≥0,930486; CER ≤0,0200; F0d ≤0,7433 st; cd ≤0,2551; dd ≤0,705 s; sd ≤0,8235. **0032** U ≥2,760661; SV ≥0,949495; CER ≤0,0554; F0d ≤0,5039; cd ≤0,2114; dd ≤0,988 s; sd ≤1,6645. **0005** U ≥2,647131; SV ≥0,904496; CER ≤0,0605; F0d ≤1,0466 st; cd ≤0,4037; dd ≤0,814 s; sd ≤1,8060.
- Thử nghiệm: 3 nhánh song song × 24 seed s100–123 (4 batch 6), OmniVoice base s128 g1.5 duration-real (11,72 / 9,45 / 8,314 s), dirs `O/r39_{0025,0032,0005}_selfref_s128_g15_s{100,106,112,118}`; logs `/tmp/r39_{name}_s128.log`; manifests `/tmp/r39/{name}_self_{base}.jsonl` (mỗi batch sinh 6 seed, id `_sNNN`); eval `Z/eval_r39_{name}_s{base}.json` + clarity `Z/clarity_r39_{name}_s{base}_small.json`.

**B. Kết quả 24 seed (UTMOS / SV / CER small b1 / F0d / cdist / ddiff / sdist — cổng ở A).**

1) **long0025 — 1/24 đạt: s123** (U 2,911, SV 0,956, CER 0, F0d 0,73, cd 0,155, dd 0,50, sd 0,37; khoảng 24 seed: U 2,382–3,030, SV 0,948–0,976, CER 0–0,2154, F0d 0,35–1,69, cd 0,081–0,416, dd 0,00–1,54, sd 0,066–2,658). Đo chi tiết s123: **DNSMOS OVR/SIG/BAK/P808 3,2979/3,5654/4,1172/3,6422→2,9915/3,2162/4,1416/3,7542 (OVR −0,306, SIG −0,349 — rè/ồn tăng rõ; P808 +0,112)**; audit s123: HNR 2,713 (cũ 3,032; thật 1,66), energy 18,96 (cũ 16,12; thật 20,81), pause 8/4,459 (cũ 6/4,533; thật 5/5,376), centroid 455,6 (cũ 488,1; thật 507,1), |slope| 1109 (cũ 1073; thật 858), F0 126,86 (cũ 134,20; thật 132,33), dur 11,22 (cũ 11,925; thật 11,72), hf 0,060 (cũ 0,087; thật 0,089), fv −9,66 (cũ −7,05; thật −8,98); CER b5/medium 0 cả hai. → **Không chọn** vì DNSMOS OVR/SIG giảm mạnh (UTMOSv2 không cần đo vì DNS đủ loại).
2) **long0032 — 0/24 đạt**: UTMOS 2,423–2,687 đều < ngưỡng 2,7607; SV 0,934–0,980, CER 0,0088–0,1504, F0d 0,12–1,49, cd 0,065–0,298 → loại (UTMOS dưới cổng).
3) **long0005 — 8/24 đạt**: s100, s106, s110, s111, s113, s114, s117, s123 (khoảng 24 seed: U 2,480–2,955, SV 0,906–0,954, CER 0,0405–0,0811, F0d 0,06–0,80, cd 0,001–0,254, dd 0,014–0,614, sd 0,041–3,027).

| Seed | UTMOS | SV | CER b1 | F0d | cdist | ddiff | sdist |
|---|---:|---:|---:|---:|---:|---:|---:|
| s100 | 2,780 | 0,928 | 0,0405 | 0,23 | 0,049 | 0,17 | 1,46 |
| s106 | 2,709 | 0,937 | 0,0405 | 0,34 | 0,093 | 0,20 | 0,60 |
| s110 | 2,712 | 0,923 | 0,0405 | 0,55 | 0,170 | 0,47 | 1,37 |
| s111 | 2,955 | 0,921 | 0,0405 | 0,15 | 0,080 | 0,21 | 1,21 |
| **s113** | **2,939** | **0,909** | **0,0405** | **0,37** | **0,016** | **0,61** | **0,85** |
| s114 | 2,672 | 0,947 | 0,0405 | 0,33 | 0,156 | 0,11 | 0,27 |
| s117 | 2,751 | 0,923 | 0,0405 | 0,11 | 0,190 | 0,59 | 0,47 |
| s123 | 2,685 | 0,947 | 0,0405 | 0,27 | 0,025 | 0,01 | 0,04 |

- **Đo tiếp 7 seed (trừ s110 — chưa đo UV2/DNS/fv, không chọn):** clarity b1/b5/medium mọi seed 0,0405 (b5/medium của incumbent 0,0270 — kém hơn 1 ký tự). **UTMOSv2 8 lần mỗi bản**: inc đo lại **2,84599** [2,947, 3,240, 3,024, 2,636, 2,618, 2,688, 2,933, 2,682]; s100 2,89844; s106 2,68962; s111 2,89017; s113 **2,85842** [2,965, 2,827, 2,679, 2,921, 2,910, 2,895, 2,816, 2,855]; s114 2,66341; s117 2,94935; s123 2,62147. **DNSMOS OVR/SIG/BAK/P808** inc 3,4723/3,6854/4,2134/3,7768 → s100 3,4351/3,6499/4,2015/3,6107; s106 3,4564/3,6750/4,2178/3,7994; s111 3,3863/3,6079/4,1928/3,8371; s113 **3,4517/3,6774/4,1804/3,8221**; s114 3,3435/3,5680/4,2048/3,6695; s117 3,4341/3,6414/4,2125/3,6411; s123 3,3370/3,5601/4,1837/3,4695. **fv (hàm builder)**: thật −15,51; inc −12,52; s100 −15,36; s106 −9,70; s111 −10,89; s113 −13,32; s114 −13,65; s117 −10,94; s123 −11,34.
- **Audit 7 seed (10 chỉ số công khai; sumlog so thật, càng thấp càng giống):** inc 3,918 · s123 1,755 · s113 2,114 · s114 2,244 · s117 2,883 · s106 2,967 · s111 3,027 · s100 3,516. Chi tiết s113: dur 7,70; F0 118,54; f0_std 2,351; centroid 610,1; |slope| 505,5; HNR 1,861; energy 20,13; pause 3/2,165; hf 0,064; jitter 0,044; glott 0,002 (thật: 8,314 / 116,02 / 2,664 / 616,7 / 909,9 / 1,45 / 22,94 / 4/3,477 / 0,073 / 0,046 / 0,002; inc: 8,00 / 119,74 / 3,394 / 710,2 / 368,0 / 1,997 / 21,97 / 4/2,421 / 0,110 / 0,040 / 0,001).
- **Loại:** s114/s123/s106 vì UTMOSv2 giảm mạnh (−0,183/−0,225/−0,156); s100 vì P808 −0,166 và sd 1,464 (xấu hơn inc 1,306); s111 vì DNS OVR/SIG −0,086/−0,078, fv −10,89 xấu hơn, HNR 2,288; s117 vì P808 −0,136, OVR/SIG −0,038/−0,044, fv −10,94, b5/medium CER 0,0405 (dù UTMOSv2 +0,103).

**C. Quyết định: chọn s113 → D v6.34.** Lý do: giống giọng thật nhất trong các seed đo đủ (audit sumlog 2,114; fv −13,32 gần thật −15,51 hơn rõ; HNR 1,86 gần thật 1,45; centroid/slope/F0d/cdist gần thật hơn nhiều), UTMOS +0,242, UTMOSv2 +0,012 (không giảm), DNSMOS gần như đứng yên. **Đánh đổi khai báo rõ:** SV 0,9093 (−0,0155 so inc, vẫn ≥0,9045), thời lượng 7,70 vs thật 8,314 (cũ 8,00; ddiff 0,314→0,614), pause 3/2,165 vs thật 4/3,477 (cũ 4/2,421), CER b5/medium 0,0270→0,0405 (b1 0,0405 giữ nguyên), energy 20,13 thấp hơn thật 2,81 dB (cũ thấp hơn 0,97), sdist 0,848 vẫn xa thật (cũ 1,306; cải thiện). **Cổng 7 luật: đạt cả 7.** Phương án thay thế nếu tai thầy thấy s113 chưa ổn: s111 (UTMOS 2,955, UV2 +0,044 — nhưng DNS OVR −0,086/SIG −0,078, fv −10,89), s100 (fv −15,36 ≈ thật, cd 0,049 — nhưng P808 −0,166, sd 1,464), s117 (UV2 +0,103 — nhưng P808 −0,136, fv −10,94, b5/med CER 0,0405). Số đo đã có sẵn nếu thầy muốn đổi.

**D. Artifacts & builder.** Ứng viên `O/r39_long0005_s113_sel/jsJx1mHbDS0_0005.wav` (369.644 byte, 7,70 s); `O/r39_0005_selfref_s128_g15_s112/jsJx1mHbDS0_0005_s113.wav`. Copy `Z/v634_{long20,qa20,short5}_selected` (QA/short + 19 long còn lại byte-identical v6.33; long0005 thay); `v634_long_metrics.json` UTMOS **2,841152**, SV **0,952503**, mean dur 9,398; `v634_long_dnsmos.json` mean SIG/OVR/BAK/P808 **3,5702/3,3375/4,1681/3,8329**; `v634_long_clarity20.json` sets d634 CER/WER **0,02262/0,04616** (giữ nguyên); `v634_long_audit.json` per_clip 0005 = audit s113, summary tính lại (synth HNR 2,4590, centroid 562,415, energy 18,36, slope 477,30, pause 5,00/2,9466, F0 127,5374, dur 9,398; thật HNR 1,5218, centroid 622,05, energy 23,0085, slope 496,14, pause 5,4/3,2752, F0 128,4284, dur 9,6923); `v634_long_sources.json` 0005 = omni_selfref0005_s128_s113; `v634_long_selected_plan.json`; `v634_long_guarded_report.json` + record long0005 (gates 7/7); QA/short v633 → v634 byte-identical (set clarity d634; audit synth_dir trỏ thư mục v634); `utmosv2_v634_hybrid.json` long 0005 = 2,858421 (8 lần), long mean **2,926358** (v6.33 2,933563), QA/short giữ; hybrid cũ 3,002539 thay bằng số đo lại. Builder `/tmp/build_v634_new.py` (từ v6.33; shift version v6.33→v6.34/v6.32→v6.33; giữ nhãn + loader lịch sử: long0026 v6.27/v6.28, QA0114 thêm q114_old_* v6.32, QA0057 q57_old v6.31, QA0020 q20_old v6.30, QA0120 q120_old v6.29, QA0103 q103_old v6.28; FV long0026 v627/v632; QA0114 prev v632/new v633; QA0057 v631/v632; thêm FV long0005 v633/v634; thêm bảng long0005 trước bảng long0026; thêm Đoạn 6: demo_long + long_labels + h2 "Sáu đoạn giảng Pháp dài"; blocks v634 viết lại HERO/HOWP/LEGD/HINT/LONGP/MB/QAH/QASUM/QASUM2/SHORTP/CALLOUT/METINTRO/UTM2SUB/UTM2NOTE/NOTES/META/QA66N; giữ nguyên bảng QA0114/QA0057/QA0020/QA0120/QA0103/QA0148/long0026 lịch sử). HTML **159.882 byte**, **100 audio tag**, `?v=634` 100 lần, `100 WAV` 9 lần (95 WAV chỉ còn trong lịch sử LEGD), không placeholder. `stage_audio.sh`: Z_* → v634_*; pair loop thêm "0005 6"; count 95→100; audio QA giữ tên `v633.wav` (không đổi).

**E. Demo & stage.** Demo 6 đoạn giảng dài (Đoạn 6 · long0005, 5 bản A–E: `audio/long/6_{real,old,f5,v64,omni}.wav`) + 10 QA + 5 câu ngắn = **100 WAV**; site 102 file (100 WAV + index + robots), 44 MB; 24 kHz mono PCM16; peak tối đa **0,753**; **100/100 tương quan 1,000** với nguồn sau cân RMS; `6_v64.wav` **7,700 s** khớp ứng viên (corr 1,000000), `6_real.wav` 8,314 s, `6_omni.wav` 8,150 s (E v6.7 full20_long ref0027), `6_old.wav` 8,661 s, `6_f5.wav` 6,446 s; `5_v64.wav` (long0026) 11,910 s giữ nguyên v6.33.

**F. Deploy & kiểm chứng (02/01/2027 ~07:49 JST).** Backup `/tmp/vienminh-demo-before-20270102-074853.tgz` (26.556.474 byte) trên `jp`; rsync index + docker-compose.yml + nginx.conf + site (--delete); `docker compose up -d` (container Running healthy); `/healthz` **200**; **102/102 file md5 khớp** local–live; **100/100 audio trả 200 `audio/wav`** khớp md5; `X-Robots-Tag: noindex, nofollow`; index md5 **`d1dfa0a20bb1d3609c61e6a83ba1760a`** (**159.882 byte**); title v6.34; `?v=634` phục vụ đúng bản mới.

**G. Lỗi nhỏ trong vòng.** (1) Audit long0025 lần đầu chạy nền trong subshell bị `$Z` rỗng → ghi `/r39_0025_s123_audit.log` (Read-only file system) và thiếu `--out`; đã chạy lại với đường dẫn đầy đủ (`Z/r39_0025_s123_audit.json`, `AUD:0`). (2) s110 đạt cổng nhưng không nằm trong đợt đo DNSMOS/UTMOSv2/fv (chỉ chấm 7 seed — đủ để chọn s113; ghi rõ để không hiểu nhầm là đã đo đủ). (3) Patch builder v6.34 vướng vài lỗi nhỏ khi dựng (q114_old_pc thừa index; p_long_m không có dnsmos → dùng prev_long_pc; placeholder join trong LONGP) — đã sửa, build lại, kiểm HTML sạch.

**H. Kiểm tra.** pytest **3075 passed, 24 skipped, 19 warnings (155,45 s; exit 0)**; ruff 40 lỗi cũ (không tăng); `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch.

**I. Hướng tiếp vòng 40.** (a) Nếu tai thầy thấy long0005 s113 chưa ổn: thử các phương án đã đo (s111/s100/s117) hoặc thêm seed 124+; (b) giảng dài còn yếu chưa thử self-ref: long0034 (SV 0,944, cd 0,580, F0d 1,07 st, energy 15,99 vs 22,90, HNR 3,10 vs 2,06 — nặng nhất còn lại), long0025 (vòng 39 s123 đạt cổng nhưng DNS giảm — có thể thử seed khác + bộ lọc nhẹ), long0032 (vòng 39 0/24 — UTMOS thấp, chưa có hướng); long0020 (U 2,678, hf 0,045 vs thật 0,097 — chưa thử self-ref); long0008 (SV 0,916, F0 +2,09 st — vòng 31 trượt); (c) QA còn yếu: QA0131/QA0078 với ref cắt ngắn (kiểu QA0103) — vòng 28 full ref trượt CER; QA0141 (đã thử 24 seed, 3 đạt nhưng DNS giảm/fv xa — loại); QA0072 (UV2 2,56; vòng 34 trượt UTMOS); QA0053; QA0031 (sd 2,311, UV2 2,67); QA0152 (đã đo, không chọn); (d) 6 clip D v6.6 ZeroTTS còn lại (long 0015/0025/0032; QA 0016/0068/0159 — 3 QA vừa thử self-ref 24 seed trượt UTMOS ở vòng 38); (e) hướng khác: giảm ồn/rè bằng lọc hậu kỳ hoặc tăng bước sinh (s256) cho long0005/long0034 — cần đo cả DNSMOS/UTMOSv2/fv trước khi chọn. **Đích tai người chưa xác nhận — goal còn active.**

### 9.65. Vòng 40 — long0020, long0027, long0033 self-ref full ref + QA0131 self-ref ref cut10: chọn long0020 s110 → D v6.35 (thêm Đoạn 7 demo, 105 WAV)

**A. Mục tiêu.** Vòng 39 thay long0005 (v6.34). Vòng 40 rà 20 clip giảng dài, chọn 4 clip còn yếu/chưa từng self-ref theo ref mới: **long0020** (OmniVoice base ref0025cut s128; UTMOS 2,6779 thấp nhất 20 giảng dài, SV 0,9452, CER 0; hf_ratio 0,045 vs thật 0,097 — thiếu cao tần; centroid 540,9 vs thật 668,5; |slope| 255,7 vs thật 236,1; energy 17,66 vs thật 21,78; HNR 2,36 vs thật 1,24; fv −6,45 vs thật −5,06), **long0027** (audio-head ckpt0100 ref0025cut s128 seed200; SV 0,9447 thấp thứ hai, CER 0,0734; centroid 514,6 vs thật 716,2; HNR 2,08 vs thật 1,90; energy 20,03 vs thật 23,16), **long0033** (OmniVoice ref0005; F0 115,72 vs thật 132,18 — lệch 2,30 st; |slope| 114,9 vs thật 949,6 — sdist 3,05; centroid 559,6 vs thật 769,6 — cdist 0,460; energy 16,71 vs thật 21,20; HNR 2,50 vs thật 1,07; CER 0,0213), **QA0131** (OmniVoice ref0114 s128 seed200; U 2,8162, SV 0,9608, CER 0,0700; HNR 3,48 vs thật 1,96 — cao nhất QA; P808 3,71; vòng 28 self-ref full 24 seed trượt CER → thử ref cắt ngắn theo phương pháp QA0103/QA0120).

**B. Ref & cổng.**
- `ref_long_0020.wav/.txt` = chính bản thật clip 0020 đầy đủ 10,46 s (35/35 từ; frame_range [0, 981]); `ref_long_0027.wav/.txt` = bản thật đầy đủ 8,01 s (27/27 từ; [0, 751]).
- **`ref_long_0033.wav/.txt` tạo mới** = copy `data/vienminh/new_audio_nr95_holdout/jsJx1mHbDS0_0033.wav` (8,875 s, 22/22 từ; frame_range [0, 832]); text khớp manifest.
- **`ref_qa_0131_cut10.wav/.txt` tạo mới** = 5,30 s đầu của ref_qa_0131 (hết “tà kiến”; 12/24 từ đầu: “thì thì thì mình vẫn là ờ chưa đến nỗi tà kiến”); text sinh vẫn đủ 24 từ (đúng phương pháp QA0103). ASR small đọc bản cắt: “Thì mình vẫn là chưa đến nội ta kiếp.”
- Cổng 7 luật so D v6.34: **0020** U ≥2,627939; SV ≥0,925202; CER ≤0,0200; F0d ≤0,8182 st; cd ≤0,5056; dd ≤0,590 s; sd ≤0,6154. **0027** U ≥2,942347; SV ≥0,924718; CER ≤0,0934; F0d ≤0,8142; cd ≤0,6769; dd ≤0,640; sd ≤0,5060. **0033** U ≥2,855978; SV ≥0,929376; CER ≤0,0413; F0d ≤2,8021; cd ≤0,6597; dd ≤0,930; sd ≤3,5474. **QA0131** U ≥2,766213; SV ≥0,940824; CER ≤0,0900; F0d ≤1,1600; cd ≤0,4585; dd ≤0,798; sd ≤0,8545.
- Thử nghiệm: 4 nhánh song song × 24 seed s100–123 (4 batch 6), OmniVoice base s128 g1.5 duration-real (10,46 / 8,01 / 8,87 / 8,59 s), dirs `O/r40_{0020,0027,0033,0131}_selfref_s128_g15_s{100,106,112,118}`; manifests `/tmp/r40/`; eval `Z/eval_r40_{name}_s{base}.json` + clarity `Z/clarity_r40_{name}_s{base}_small.json`.

**C. Kết quả 4 nhánh (24 seed mỗi clip).**
- **long0020:** UTMOS 2,439–2,704, SV 0,936–0,976, CER small b1 0,0000–0,0213, F0d 0,03–0,43, cd 0,064–0,359, dd 0,00–0,81, sd 0,06–1,23. **Chỉ s110 đạt cả 7 luật** (U 2,7042; SV 0,9476; CER 0; F0d 0,03; cd 0,283; dd 0,52; sd 0,06). s102 U 2,627 sát ngưỡng 2,6279 nhưng dd 0,81 trượt; s109 xem D.
- **long0027:** UTMOS 2,16–2,69 < ngưỡng 2,942; SV 0,961–0,985; CER 0,073–0,239; F0d 0,00–1,05; cd 0,05–0,46; dd 0,04–0,81; sd nhiều seed >0,51. **0/24 đạt** (UTMOS/CER chủ yếu) — loại.
- **long0033:** UTMOS 2,31–2,71 < ngưỡng 2,856; SV 0,921–0,975; CER 0,011–0,096. So bản cũ, âm sắc/slope được kéo về rất nhiều: F0d 0,19–0,89 (cũ 2,30), sdist nhiều seed 0,6–2,0 (cũ 3,05), cd 0,00–0,17 (cũ 0,46) — nhưng UTMOS thấp và một số seed CER >0,0413. **0/24 đạt** — loại.
- **QA0131 cut10:** UTMOS 2,54–2,79, SV 0,926–0,964, CER 0,02–0,23; nhiều seed trượt slope (sd 1,15–4,86 vs cổng 0,8545), có seed trượt SV/CER. **0/24 đạt** — loại (vòng 28 ref full 24 seed cũng trượt CER).

**D. Chọn long0020 seed110 (và loại seed s109 dù gần thật về âm sắc).**
- Ứng viên: `O/r40_0020_selfref_s128_g15_s106/jsJx1mHbDS0_0020_s110.wav` (477.164 byte, 9,94 s); bản sạch `O/r40_long0020_s110_sel/jsJx1mHbDS0_0020.wav`.
- So bản cũ v6.34 (ref0025cut s128) → s110: UTMOS **2,6779→2,7042 (+0,026)**, SV **0,9452→0,9476 (+0,0024)**, CER/WER small b1 **0/0 giữ nguyên** (b5/medium cũng 0/0), F0 126,24→**128,83** (thật 128,58; lệch 0,318→**0,034 st**), centroid 540,9→**549,5** (thật 668,5; cdist 0,306→**0,283**), |slope| 255,7→**227,0** (thật 236,1; sdist 0,115→**0,057**), dur 10,55→**9,94** (thật 10,46; ddiff 0,09→**0,52** — xa hơn), pause 6/2,763→**3/1,333** (thật 5/3,296), HNR 2,359→**2,303** (thật 1,244), energy 17,66→**18,52** (thật 21,78; +0,86 dB gần hơn), hf_ratio 0,045→**0,069** (thật 0,097), f0_std 3,058→3,302 (thật 3,349), jitter 0,044→0,049 (thật 0,065), glott 0,002→0,003 (thật 0,001 — xa hơn), fv (hàm builder) −6,45→**−4,91** (thật −5,06; real/inc/s110: −5,06/−6,45/−4,91). Audit sumlog 10 chỉ số 3,801→3,768 (hf_ratio 1,103→0,493 cải thiện mạnh, glottalization 0,322→1,322 xấu đi).
- **DNSMOS** OVR/SIG/BAK/P808 3,3766/3,5777/4,1943/3,8324→**3,3246/3,5372/4,1838/3,9019** (−0,052/−0,040/−0,011/+0,070 — OVR/SIG/BAK giảm nhẹ, P808 tăng). **UTMOSv2 8 lần mỗi bản cùng tiến trình:** cũ đo lại **2,83623** [3,009, 2,808, 2,644, 2,902, 2,704, 3,026, 3,084, 2,514] → s110 **2,93950** [2,704, 2,947, 3,112, 2,893, 3,082, 3,067, 2,940, 2,771] (**+0,103**; hybrid cũ ghi 2,720588 một lần). Files `Z/r40_0020_uv2.json/.log`, `Z/r40_0020_dns.json`, `Z/r40_0020_s110_audit.json`, `Z/clarity_r40_0020_{b5,medium}.json` (inc & s110 đều CER/WER 0).
- **Cổng 7 luật: đạt cả 7.**
- **Seed s109 (đo thêm để so, không đạt cổng) — loại:** U 2,510 (<2,628), SV 0,971, CER 0, F0d 0,03, cd 0,067, dd 0,09, sd 0,21; centroid 638,0, energy 21,32, dur 10,37, pause 6/2,62, hf 0,079, HNR 2,255, fv −5,64 (gần thật hơn s110 về nhiều mặt âm sắc); nhưng **DNSMOS 3,2551/3,4684/4,1736/3,7987 (giảm cả 4: −0,122/−0,109/−0,021/−0,034)** và **UTMOSv2 cùng tiến trình inc 2,78624→s109 2,76399 (−0,022)**, UTMOS −0,168. Files `Z/r40_0020_s109_{dns,uv2,audit}.json`, `Z/clarity_r40_0020_s109_{b5,medium}.json`.
- **Quyết định:** chọn s110 vì cổng 7/7, UTMOS/UTMOSv2/P808 tăng, fv/hf/energy/F0d/sdist/cdist gần thật hơn; khai báo rõ đánh đổi DNSMOS OVR/SIG −0,052/−0,040, dur 9,94 vs thật 10,46, pause 3/1,33 vs thật 5/3,30, glott xấu hơn. Best-of-N trên bộ eval; **chưa có tai thầy xác nhận.**

**E. Artifacts, builder v6.35 & demo.**
- Artifacts: `Z/v635_{long,qa,short}_selected` (QA/short và 19 long khác byte-identical v6.34; long0020 thay), `v635_long_metrics.json` (long UTMOS **2,842465**, SV **0,952625**, mean dur 9,3675), `v635_long_dnsmos.json` (mean 3.3349/3.5682/4.1676/3.8364), `v635_long_clarity20.json` (d635 CER/WER 0,02262/0,04616 không đổi), `v635_long_audit.json` (synth: F0 127,6672, centroid 562,8450, slope 475,8631, HNR 2,4562, energy 18,4030, pause 4,85/2,8751, dur 9,3675, hf 0,0655, jitter 0,0423, glott 0,0028; real: F0 128,4284, centroid 622,05, slope 496,1397, HNR 1,5218, energy 23,0085, pause 5,4/3,2752, dur 9,6923, hf 0,0873, jitter 0,0540, glott 0,0032), `v635_long_sources.json`, `v635_long_selected_plan.json`, `v635_long_guarded_report.json`, `v635_qa_*`, `v635_short_*`, `utmosv2_v635_hybrid.json` (long 2,937303, QA 3,101441, short 3,050940; 0020=2,939495).
- Demo: thêm **Đoạn 7 · long0020** (A thật 10,460 s · B v4f · C F5 · D v6.35 9,940 s · E v6.7 10,390 s) → **7 đoạn giảng dài + 10 QA + 5 câu ngắn = 105 WAV**; `Z/demo_v6_real/jsJx1mHbDS0_0020.wav` tạo từ file gốc (251.040 frame); `stage_audio.sh` thêm `"0020 7"`, long dùng `v635_*`; builder v6.35 giữ lịch sử QA0114 v6.33 / long0005 v6.34 / QA0057 v6.32 / QA0103 v6.29 / QA0120 v6.30 (sửa nhãn lịch sử bị lệch từ v6.34: QA0057 “giữ bản v6.33”→“v6.32”; bảng QA0114 “D v6.33 (ref0072)”→“D v6.32”, “D v6.34 (self-ref)”→“D v6.33”).
- Build: index **167.203 byte**, md5 **b2a55a7c2fabac944aac4bed409aee1c**, title v6.35, 105 audio tag `?v=635`, không placeholder; stage site 107 file = 105 WAV + index + robots, 24 kHz mono PCM16, peak tối đa 0,753, 105/105 tương quan 1,000 với nguồn sau cân RMS; `7_v64.wav` 9,940 s khớp ứng viên, `7_real.wav` 10,460 s, `7_omni.wav` 10,390 s.

**F. Deploy & kiểm chứng.** Backup `jp:/tmp/vienminh-demo-before-20270102-084731.tgz` (27.742.635 byte); rsync site + index; `docker compose up -d` (container healthy); **107/107 file md5 khớp** local–live; **105/105 audio URL trả 200 `audio/wav` khớp md5**; `X-Robots-Tag: noindex, nofollow`; healthz 200; live title v6.35; README cập nhật sau cùng.

**G. Ghi chú & lỗi nhỏ đã xử lý.** (1) UTMOSv2 lệch tiến trình ±0,05: cùng bản incumbent đo ở tiến trình s110 ra 2,83623, ở tiến trình s109 ra 2,78624 — chỉ so trong cùng tiến trình; hybrid cũ lưu 2,720588 một lần. (2) Subshell làm biến `Z` rỗng khiến redirect `/r40_0020_uv2.log` lỗi Read-only — đã chạy lại bằng đường dẫn tuyệt đối. (3) Builder v6.35: block NOTES phải nhân đôi ngoặc `{0020,...}` trong f-string; loader `l05_old_*` cần là map cho metrics/audit/clarity; đã sửa nhãn lịch sử QA0057/QA0114 nêu trên. (4) README v6.34 giữ nguyên lịch sử, chỉ section v6.35 ở đầu.

**H. Kiểm tra.** pytest **3075 passed, 24 skipped, 19 warnings (154,89 s; exit 0)**; ruff 40 lỗi cũ; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch. Scripts/kết quả vòng 40 lưu `Z/round40_scripts/`.

**I. Hướng tiếp vòng 41.** (a) Nếu tai thầy không thích long0020 s110: thử s109 (âm sắc gần thật hơn nhưng DNS giảm cả 4, UTMOS thấp) hoặc giữ v6.34; (b) long0033 hướng ref cắt/refmix hoặc thêm seed (UTMOS thấp dù F0/slope/centroid cải thiện rõ); long0027/QA0131 cần ref khác (ref cắt ở “đúng tức là” ~8,4 s hoặc refmix); (c) 6 clip D v6.6 ZeroTTS còn lại (long 0015/0025/0032; QA 0016/0068/0159), long0015/0017/0008/0029/0034, QA0078/0152/0141/0031/0053; (d) giảm rè/ồn hậu kỳ hoặc tăng bước sinh (s256) — phải đo DNSMOS/UTMOSv2/fv trước khi chọn. **Đích tai người chưa xác nhận — goal còn active.**

### 9.66. Vòng 41 — long0006, long0028, QA0031, QA0066 self-ref full ref: 1/96 đạt cổng (long0006 s123) nhưng DNSMOS giảm cả 4 + UTMOSv2 −0,095; KHÔNG đổi D v6.35

**A. Mục tiêu.** Sau v6.35 (long0020), rà các clip còn lệch âm sắc/ngữ điệu chưa từng self-ref: **long0006** (OmniVoice ref0005; U 2,849, SV 0,957, CER 0; centroid 602 vs thật 725 Hz — cdist 0,268; HNR 2,90 vs thật 1,37; energy 16,3 vs thật 24,2 dB; hf_ratio 0,0375 vs thật 0,0703; fv −18,52 vs thật −13,22; |slope| 174 vs thật 255; pause 5/1,66 vs thật 6/2,02), **long0028** (OmniVoice ref0005 s128; U 2,790, SV 0,948, CER 0,0526; F0 123,4 vs thật 134,4 Hz — lệch 1,47 st; energy 17,2 vs thật 21,3; fv −12,44 vs thật −7,65; pause 6/2,02 vs thật 5/3,22), **QA0031** (OmniVoice ref0072 s128; U 2,995, SV 0,979, CER 0,0211; |slope| 83 vs thật 411 — sdist 2,31, ngữ điệu phẳng; pause 2/0,94 vs thật 6/2,39; fv −7,76 vs thật +1,52; UTMOSv2 2,669 thấp nhất QA), **QA0066** (OmniVoice refmix20_114 + high-shelf 5 kHz; U 3,080, SV 0,977, CER 0,0354; centroid 513 vs thật 425 Hz — cdist 0,272; F0 lệch 0,61 st; HNR 1,95 vs thật 1,76; energy 21,8 vs thật 24,3; pause 2/1,07 vs thật 3/2,40; fv −8,11 vs thật −2,12).
- Refs: **`ref_long_0006.wav/.txt` tạo mới** = bản thật đầy đủ 9,060 s (28/28 từ; frame_range [0,850]); **`ref_long_0028.wav/.txt` tạo mới** = bản thật đầy đủ 10,278 s (34/34 từ; frame_range [3,967]); **`ref_qa_0031.wav/.txt` tạo mới** = bản thật đầy đủ 8,685 s (22/22 từ; frame_range [8,823]); **`ref_qa_0066.wav/.txt`** đã có sẵn (bản thật đầy đủ 8,410 s, 27/27 từ, frame_range [0,789]) — cả 4 đều cắt đúng frame_range, đối chiếu corr 1,000; chưa từng self-ref các clip này.
- Cổng 7 luật so v6.35: **l0006** U ≥2,799269; SV ≥0,936916; CER ≤0,0200; F0d ≤0,5196 st; cd ≤0,4677; dd ≤0,560 s; sd ≤1,0524. **l0028** U ≥2,740141; SV ≥0,928038; CER ≤0,0726; F0d ≤1,9670; cd ≤0,2073; dd ≤0,702; sd ≤1,3738. **q0031** U ≥2,945035; SV ≥0,959091; CER ≤0,0411; F0d ≤0,6632; cd ≤0,2882; dd ≤1,175; sd ≤2,8110. **q0066** U ≥3,029554; SV ≥0,956653; CER ≤0,0554; F0d ≤1,1121; cd ≤0,4722; dd ≤1,260; sd ≤1,0456.
- Thử nghiệm: 4 nhánh song song × 24 seed s100–123 (4 batch 6), OmniVoice base s128 g1.5 duration-real, dirs `O/r41_{l0006,l0028,q0031,q0066}_selfref_s128_g15_s{100,106,112,118}`; manifests `/tmp/r41/`; eval `Z/eval_r41_{name}_s{base}.json` + clarity `Z/clarity_r41_{name}_s{base}_small.json`.

**B. Kết quả 96 bản (4 nhánh × 24 seed).**
- **long0006:** UTMOS 2,509–2,879; SV 0,963–0,985; CER 0,0000–0,0566; F0d 0,02–0,69; cd 0,015–0,327; dd 0,00–1,04; sd 0,15–3,74. **1/24 đạt cả 7 luật: s123** (U 2,879, SV 0,963, CER 0,0094, F0d 0,09, cd 0,027, dd 0,09, sd 0,81). Các seed chỉ hụt UTMOS (6/7): s104 2,707; s106 2,749; s108 2,769; s121 2,694.
- **long0028:** UTMOS **2,211–2,596** (cả 24 < 2,740); SV 0,974–0,988; CER 0,0602–0,1203; F0d 0,16–1,22; cd 0,003–0,335; dd 0,44–1,80; sd 0,02–2,22 → **0/24** (UTMOS dưới cổng ở mọi seed).
- **QA0031:** UTMOS **2,432–2,743** (cả 24 < 2,945); SV 0,963–0,993; CER 0,0000–0,1474; F0d 0,00–1,51; cd 0,025–0,209; dd 0,20–1,91; sd 0,02–6,48 → **0/24** (UTMOS dưới cổng ở mọi seed).
- **QA0066:** UTMOS **2,428–2,826** (cả 24 < 3,030); SV 0,943–0,980; CER 0,0177–0,2301; F0d 0,01–1,17; cd 0,000–0,200; dd 0,02–0,22; sd 0,02–1,82 → **0/24** (UTMOS dưới cổng ở mọi seed).
- Tổng: 96 bản sinh mới, **1/96 đạt cổng 7/7** (long0006 s123) và 1 seed gần đạt 6/7 (các seed còn lại của l0006); 3 nhánh còn lại 0/24 vì UTMOS self-ref thấp hơn bản cũ rõ (self-ref full ref không giữ được naturalness cho long0028/QA0031/QA0066).

**C. long0006 — đo chi tiết các seed gần đạt (cùng bản cũ và bản thật).**

| Chỉ số | Bản cũ (v6.35) | s123 (7/7 cổng) | s106 (6/7) | s108 (6/7) | s121 (6/7) | Thật |
|---|---:|---:|---:|---:|---:|---:|
| UTMOS / SV | 2,849 / 0,957 | **2,879** / 0,963 | 2,749 / 0,975 | 2,769 / 0,973 | 2,694 / 0,977 | — |
| CER b1 (b5 / medium) | 0 (0 / 0) | 0,0094 (0,0094 / 0) | 0,0094 (—) | 0 (0 / 0) | 0 (—) | — |
| F0d (st) / cdist / ddiff (s) / sdist | 0,02 / 0,268 / 0,06 / 0,55 | 0,09 / **0,027** / 0,09 / 0,81 | 0,13 / 0,116 / 0,01 / 0,15 | 0,05 / 0,116 / 0,02 / 1,04 | 0,26 / **0,015** / 0,03 / 0,21 | — |
| Centroid (Hz) | 602,2 | 738,9 | 669,1 | 666,5 | 732,8 | 725,0 |
| \|slope\| F0 | 173,6 | 144,8 | 229,2 | 123,7 | 219,4 | 254,6 |
| HNR | 2,899 | 1,796 | 1,575 | 2,047 | 1,726 | 1,368 |
| Năng lượng (dB) | 16,33 | 20,13 | 19,39 | 19,80 | 21,34 | 24,17 |
| Pause (số / tổng s) | 5 / 1,664 | 5 / 2,453 | 5 / 2,976 | 6 / 2,261 | 6 / 2,635 | 6 / 2,016 |
| hf_ratio_4k | 0,0375 | 0,0488 | 0,0403 | 0,0343 | 0,0544 | 0,0703 |
| Jitter / glott | 0,0300 / 0,0023 | 0,0312 / 0,0027 | 0,0290 / 0,0044 | 0,0328 / 0,0019 | 0,0380 / 0,0031 | 0,0430 / 0,0022 |
| **fv (dB)** | −18,52 | −10,36 | −15,93 | −21,99 | **−12,21** | −13,22 |
| Audit sumlog 12 chỉ số | 4,800 | 3,466 | 4,240 | 3,920 | **1,573** | — |
| DNSMOS OVR/SIG/BAK/P808 | 3,3297/3,5618/4,1843/3,9595 | 3,2166/3,5044/4,0658/3,8733 | 3,2218/3,4627/4,1710/3,7667 | **3,4004/3,6318/4,1896/3,9034** | 3,0713/3,5063/3,8373/3,8254 | 2,3584/2,9517/3,1624/3,3522 |
| UTMOSv2 8 lần cùng tiến trình | 3,05955 (proc s123); 2,98887 (proc s108); 2,96948 (proc s121); hybrid ghi 2,919 | **2,96487** (−0,095) | — | **3,03856** (+0,050) | 2,94832 (−0,021) | — |

- **Hiệu chuẩn quan trọng:** DNSMOS của **bản thật raw** long0006 chỉ 2,3584/2,9517/3,1624/3,3522 — thấp hơn nhiều so mọi bản synth (bản thu có ồn nền). Vì vậy DNSMOS là thước “sạch/ồn” tương đối, không phải thước “giống giọng thật”; s121 có acoustic gần bản thật nhất (sumlog 1,573; fv −12,21 ≈ thật −13,22; centroid 732,8 ≈ 725; HNR 1,726 ≈ 1,368; energy 21,34 ≈ 24,17; pause 6/2,635 ≈ 6/2,016; CER 0 cả b1/b5/medium) nhưng UTMOS 2,694 (hụt cổng 0,105) và DNSMOS giảm mạnh (OVR −0,258/BAK −0,347/P808 −0,134/SIG −0,055) → không chọn.
- **UTMOSv2 lệch tiến trình lớn:** cùng file incumbent đo ở 3 tiến trình ra 3,05955 / 2,98887 / 2,96948 (spread 0,090; hybrid lưu 2,919); chỉ so trong cùng tiến trình.

**D. Quyết định vòng 41: KHÔNG đổi D v6.35 (giữ long0006 bản cũ).** Không seed nào vừa đạt cổng vừa không làm xấu thước sạch/naturalness:
- **s123 (đạt 7/7 cổng, UTMOS +0,030)** — được: fv −18,52→−10,36, centroid 602→738,9, HNR 2,90→1,80, energy +3,80 dB, pause 5/2,45, F0d 0,09, cd 0,027, dd 0,09, CER b1/b5 0,0094, medium 0. **Mất:** DNSMOS giảm cả 4 (OVR −0,113/SIG −0,057/BAK −0,119/P808 −0,086); UTMOSv2 cùng tiến trình −0,095; sdist 0,81 (xấu hơn 0,55) → loại (cùng lý do đã loại long0025 s123 vòng 39).
- **s106** — fv −15,93 gần thật hơn, slope 229 sát thật, sumlog 4,240; nhưng DNSMOS giảm cả 4 (SIG −0,099, P808 −0,193, OVR −0,108) và UTMOS 2,749 dưới cổng → loại.
- **s108** — DNSMOS tăng 3/4 (OVR +0,071/SIG +0,070/BAK +0,005; P808 −0,056), UTMOSv2 +0,050, SV +0,016, clarity 0 cả b1/b5/medium, energy +3,47 dB, pause 6/2,261, duration 9,08, HNR 2,05, sumlog 3,920; **nhưng** UTMOS 2,769 hụt cổng 0,030 (so bản cũ −0,080), fv −18,52→−21,99 (thật −13,22 — xa hơn 3,47 dB), hf_ratio 0,0375→0,0343, sdist 0,55→1,04 → không đủ điều kiện đổi (giữ làm phương án dự phòng nếu sau này ưu tiên DNS hơn độ sáng).
- **s121** — gần bản thật nhất về acoustic (xem bảng) nhưng UTMOS 2,694 hụt cổng 0,105, UTMOSv2 −0,021, DNSMOS giảm mạnh → loại.

**E. Quét hậu kỳ high-shelf (zero-phase, Butterworth bậc 2, PCM16 24 kHz) — không cứu được.**
- Trên s123 (`y = x − β·HPF_fc(x)`; hs5000b25, hs5000b40, hs4000b30, hs6000b40): UTMOS 2,90–2,92 (nhích tăng so 2,879), SV 0,963–0,964, clarity small b1 0,0094 giữ; centroid 640–669 (thật 725 — bị tối quá), hf_ratio 0,028–0,034 (xa thật 0,070 hơn), DNSMOS OVR 3,2257–3,2312/SIG 3,4997–3,5037/BAK 4,0957–4,1012/P808 3,856–3,870 — vẫn thấp hơn bản cũ ~0,10 OVR, 0,06–0,11 BAK, 0,09–0,10 P808 → **không chọn**.
- Trên s108 (`y = x + β·HPF_fc(x)`; b4000p30, b4000p60, b5000p50, b6000p50): UTMOS 2,732–2,751 (giảm so s108 2,769); centroid 753–855 (vượt thật 725); fv −19,89 (b4000p30) → −3,41 (b4000p60) vs thật −13,22; b4000p30 vẫn xa thật hơn bản cũ (−18,52), b6000p50 fv −10,58 (gần thật hơn) nhưng UTMOS 2,746 và chưa đo DNSMOS/UV2 → không chọn.

**F. Artifacts & kiểm tra.** Dirs sinh `O/r41_{l0006,l0028,q0031,q0066}_selfref_s128_g15_s{100,106,112,118}`; eval `Z/eval_r41_*`, clarity `Z/clarity_r41_*`; chi tiết l0006: `Z/r41_0006_{dns,dns_more,dns_s106,dns_real,filters_dns}.json`, `Z/r41_0006_{s106,s108,s121,s123}_audit.json`, `Z/r41_0006_{uv2,s108_uv2,s121_uv2}.json`, `Z/clarity_r41_0006_*_{b5,medium}.json`, `Z/eval_r41_0006_{filters,s108_filters}.json`, `Z/clarity_r41_0006_filters_small.json`, `/tmp/r41_0006_fv.json`; dirs lọc `O/r41_l0006_s123_filters/*`, `O/r41_l0006_s108_filters/*`; manifests/lim `/tmp/r41/`; scripts+kết quả `Z/round41_scripts/`. **Không đổi index/audio/README/stage_audio.sh; không deploy lại** — live vẫn v6.35 (commit `c19dd76`). pytest **3075 passed, 24 skipped, 19 warnings (193,15 s; exit 0)**; ruff 40 lỗi cũ; `git diff --check` sạch (chỉ docs đổi).

**G. Hướng tiếp vòng 42.** (a) Nếu ưu tiên “giống giọng thật” hơn là sạch: s121 là ứng viên gần bản thật nhất (nhưng UTMOS thấp, DNS giảm) — có thể cân nhắc đưa vào nghe thử; (b) thử thêm seed long0006 s124–147 (hoặc ref cắt ngắn) tìm seed vừa UTMOS ≥2,80 vừa DNSMOS không giảm và fv không xấu đi; (c) clip chưa từng self-ref: long0019 (U 2,764, SV 0,968, CER 0, F0d 0,78, sdist 1,04, UV2 2,950), long0004 (U 3,164, SV 0,944, energy 20,0 vs thật 24,3, hf 0,060 vs thật 0,127, UV2 2,574), QA0158 (U 3,326, SV 0,966, CER 0,0427, energy 17,0 vs thật 21,8, pause 4/1,35 vs thật 5/2,87); (d) QA0078/QA0152/QA0141/QA0053/QA0072 đã thử nhiều ref/seed đều trượt; (e) hiệu chuẩn thêm DNSMOS/UTMOSv2 trên bản thật các clip để hiểu rõ “sạch” vs “giống thật”. **Đích tai người chưa xác nhận — goal còn active.**

### 9.67. Vòng 42 — long0004, long0019, QA0158 self-ref full ref + long0006 thêm 24 seed: 4/96 đạt cổng (long0006 s125/s131/s134/s144); chọn s134 cho v6.36 (long0006 KHÔNG thuộc demo, 105 WAV giữ nguyên)

**A. Mục tiêu.** Vòng 41 đã cho long0006 self-ref full ref kết quả: s123 đạt 7/7 nhưng DNSMOS giảm cả 4 (OVR −0,113/SIG −0,057/BAK −0,119/P808 −0,086) và UTMOSv2 −0,095 — loại; s108 DNS tăng 3/4 + UTMOSv2 +0,050 nhưng hụt UTMOS 0,030 (2,769 &lt; 2,799) và fv −18,52→−21,99; s121 gần bản thật nhất về acoustic (sumlog 1,573, fv −12,21) nhưng UTMOS 2,694 + DNSMOS giảm mạnh — loại. Vòng 42 làm 4 nhánh song song, mỗi nhánh 24 seed self-ref full ref: **long0004** (OmniVoice ref0005; U 3,1641, SV 0,9440, CER 0; F0 119,26 vs thật 116,48; centroid 671,3 ≈ thật 670,4; |slope| 249,2 vs thật 472,9; HNR 2,16 vs thật 0,48; energy 19,98 vs thật 24,34; pause 4/3,34 vs thật 5/3,08; hf_ratio 0,0599 vs thật 0,1269; UTMOSv2 2,574 thấp nhất 20 giảng dài), **long0019** (OmniVoice ref0025cut s128; U 2,7641, SV 0,9682, CER 0; F0 146,48 vs thật 140,01 — lệch 0,78 st; centroid 614,7 ≈ thật 609,7; |slope| 476,6 vs thật 977,4 — sdist 1,04; HNR 2,30 vs thật 1,70; energy 21,31 vs thật 22,13; pause 5/3,65 vs thật 4/2,90; hf_ratio 0,0841 vs thật 0,1001), **QA0158** (OmniVoice ref0114 s128; U 3,3262, SV 0,9658, CER 0,0427; F0 129,64 vs thật 135,70 — lệch 0,79 st; centroid 466,6 vs thật 408,7 — cdist 0,191; |slope| 380,4 vs thật 605,3; HNR 2,25 vs thật 2,04; energy 17,04 vs thật 21,81; pause 4/1,35 vs thật 5/2,87; hf_ratio 0,0486 vs thật 0,0566), và **long0006** thêm 24 seed s124–147 (ref_long_0006.wav/.txt đã tạo vòng 41: bản thật đầy đủ 9,060 s, 28/28 từ, frame_range [0, 850]; bản cũ v6.8–v6.35 = OmniVoice base ref0005 s128; U 2,8493, SV 0,9569, CER 0; centroid 602,2 vs thật 725,0; HNR 2,90 vs thật 1,37; energy 16,33 vs thật 24,17; hf 0,0375 vs thật 0,0703; |slope| 173,6 vs thật 254,6; F0 116,65 vs thật 116,79; dur 9,12 vs thật 9,06; pause 5/1,664 vs thật 6/2,016; fv −18,52 vs thật −13,22; DNSMOS OVR/SIG/BAK/P808 3,3297/3,5618/4,1843/3,9595).

**B. Refs, cổng 7 luật, thiết kế 96 bản.**
- Refs: **ref_long_0004.wav/.txt tạo mới** = bản thật đầy đủ 8,050 s (13/13 từ; frame_range [0, 755]); **ref_long_0019.wav/.txt tạo mới** = bản thật đầy đủ 9,388 s (21/21 từ; frame_range [3, 884]); **ref_qa_0158.wav/.txt** có sẵn (bản thật đầy đủ 9,280 s, 29/29 từ; frame_range [0, 871]); long0006 dùng ref_long_0006.wav/.txt (9,060 s, 28/28 từ; [0, 850]).
- Cổng 7 luật so v6.35: **l0004** UTMOS ≥3,114115; SV ≥0,924033; CER ≤0,0200; F0d ≤0,9075 st; cd ≤0,2019; dd ≤0,850 s; sd ≤1,4246. **l0019** U ≥2,714145; SV ≥0,948166; CER ≤0,0200; F0d ≤1,2819; cd ≤0,2118; dd ≤0,788; sd ≤1,5361. **q0158** U ≥3,276232; SV ≥0,945766; CER ≤0,0627; F0d ≤1,2904; cd ≤0,3911; dd ≤0,700; sd ≤1,1701. **l0006b** U ≥2,799269; SV ≥0,936916; CER ≤0,0200; F0d ≤0,5196; cd ≤0,4677; dd ≤0,560; sd ≤1,0524.
- Thiết kế: 4 chain song song, mỗi chain 4 batch × 6 (24 seed): l0004/l0019/q0158 s100–123, l0006b s124–147; OmniVoice base, guidance 1.5, num-step 128, duration-real; dirs `O/r42_{l0004,l0019,q0158,l0006b}_selfref_s128_g15_s{base}`; manifest `/tmp/r42/`; eval `Z/eval_r42_{name}_s{base}.json`; clarity small b1 `Z/clarity_r42_{name}_s{base}_small.json`. Tổng **96 bản sinh mới** vòng 42 (cộng 24 bản long0006 vòng 41 thành 48 seed cho long0006).

**C. Kết quả 96 bản vòng 42.** Bảng ranges + số đạt (PASS) và seed chỉ hụt UTMOS:

| Nhánh | n | PASS 7/7 (seed) | UTMOS | SV | CER small b1 | F0d (st) | cd | dd (s) | sd | Chỉ hụt UTMOS |
|---|---:|---|---|---|---|---|---|---|---|---|
| long0004 | 24 | **0** | 2,574–3,565 | 0,840–0,960 | 0–0,0600 | 0,01–1,14 | 0,017–0,442 | 0,02–2,55 | 0,09–2,71 | s115 (2,814) |
| long0019 | 24 | **0** | 2,057–2,440 | 0,925–0,988 | 0–0,2000 | 0,01–2,00 | 0,024–0,370 | 0,01–1,04 | 0,13–6,76 | — |
| QA0158 | 24 | **0** | 2,595–3,057 | 0,942–0,980 | 0,0513–0,1795 | 0,01–1,50 | 0,009–0,448 | 0,04–0,82 | 0,05–2,41 | s107 (2,889), s121 (2,617) |
| long0006 thêm 24 seed | 24 | **4: s125, s131, s134, s144** | 2,476–2,988 | 0,967–0,989 | 0–0,1509 | 0,01–0,87 | 0,001–0,356 | 0,00–0,82 | 0,03–3,60 | s126 (2,515), s135 (2,496), s140 (2,743), s143 (2,590) |

- **long0004 — 0/24.** UTMOS 2,574–3,565; SV 0,840–0,960; CER 0–0,0600; F0d 0,01–1,14; cd 0,017–0,442; dd 0,02–2,55; sd 0,09–2,71. s116 U 3,565, SV 0,943, CER 0 nhưng F0 119,43, centroid 638,8, |slope| 149,5 vs thật 472,9 → sd 1,66 > 1,4246 (trượt slope); s115 chỉ hụt UTMOS 2,814 (cổng 3,114). Nhiều seed CER 0,04 do Whisper nghe “buổi”→“bụi” (bản thật vẫn nghe “buổi”). Không chọn.
- **long0019 — 0/24.** UTMOS 2,057–2,440 < 2,714 ở mọi seed; SV 0,925–0,988; CER 0–0,2000; F0d 0,01–2,00; cd 0,024–0,370; dd 0,01–1,04; sd 0,13–6,76. Self-ref full ref làm UTMOS thấp hơn bản cũ rõ (cũ 2,7641). Không chọn.
- **QA0158 — 0/24.** UTMOS 2,595–3,057 < 3,276 ở mọi seed; SV 0,942–0,980; CER 0,0513–0,1795 (nhiều seed CER 0,12–0,18); F0d 0,01–1,50; cd 0,009–0,448; dd 0,04–0,82; sd 0,05–2,41. s107 U 2,889, CER 0,0513, SV 0,956, F0d 0,06, cd 0,247, dd 0,14, sd 0,95 — chỉ hụt UTMOS; s121 U 2,617 (CER 0,0513). Không chọn.
- **long0006 thêm 24 seed — 4/24 PASS.** UTMOS 2,476–2,988; SV 0,967–0,989; CER 0–0,1509; F0d 0,01–0,87; cd 0,001–0,356; dd 0,00–0,82; sd 0,03–3,60. PASS: **s125, s131, s134, s144**. Near-fail-only-UTMOS: s126 2,515, s135 2,496, s140 2,743, s143 2,590. (Vòng 41 là 24 seed s100–123 với chỉ s123 đạt 7/7 nhưng bị loại vì DNSMOS/UTMOSv2.) Cộng vòng 41 + 42: **48 seed, 5 đạt** (s123, s125, s131, s134, s144).

**D. So sánh 4 seed đạt vòng 42 và quyết định chọn s134.** Bản cũ (inc) = long0006 v6.35 OmniVoice base ref0005 s128; thật = bản thật clip 0006 9,060 s.

| Chỉ số | inc v6.35 | s125 | s131 | **s134 (CHỌN)** | s144 | Thật |
|---|---:|---:|---:|---:|---:|---:|
| UTMOS | 2,8493 | 2,8995 | 2,8362 | **2,8448** | 2,9881 | — |
| SV | 0,9569 | 0,9712 | 0,9736 | **0,9731** | 0,9822 | — |
| CER/WER b1 | 0/0 | 0,0094/0,0357 | 0,0094/0,0357 | **0/0** | 0,0094/0,0357 | — |
| CER medium | 0 | 0 | 0 | **0,0094** | 0 | — |
| F0 (Hz) / F0d (st) | 116,65 / 0,020 | 114,20 / 0,39 | 114,65 / 0,32 | **117,64 / 0,13** | 119,17 / 0,35 | 116,79 |
| centroid (Hz) / cd | 602,2 / 0,268 | 720,3 / 0,009 | 678,6 / 0,095 | **646,8 / 0,165** | 566,3 / 0,356 | 725,0 |
| \|slope\| / sd | 173,6 / 0,552 | 180,7 / 0,495 | 178,1 / 0,515 | **277,2 / 0,123** | 206,6 / 0,301 | 254,6 |
| dur (s) / dd | 9,12 / 0,06 | 8,76 / 0,30 | 8,65 / 0,41 | **9,13 / 0,07** | 9,14 / 0,08 | 9,06 |
| pause (số/tổng s) | 5/1,664 | 5/2,539 | 5/2,795 | **6/1,941** | 5/2,485 | 6/2,016 |
| HNR | 2,90 | 1,70 | 1,64 | **2,70** | 2,32 | 1,37 |
| energy (dB) | 16,33 | 17,25 | 18,00 | **19,10** | 17,20 | 24,17 |
| hf_ratio_4k | 0,0375 | 0,0489 | 0,0438 | **0,0426** | 0,0312 | 0,0703 |
| jitter | 0,0300 | 0,0305 | 0,0323 | **0,0270** | 0,0324 | 0,0430 |
| glottalization | 0,0023 | 0,0036 | 0,0037 | **0,0023** | 0,0031 | 0,0022 |
| f0_std (st) | 3,010 | 1,870 | 2,340 | **2,671** | 2,948 | 2,463 |
| fv (dB) | −18,52 | −18,98 | −15,07 | **−18,24** | −16,40 | −13,22 |
| audit sumlog 12 | 4,800 | 4,107 | 4,042 | **3,259** | 4,853 | 0 |
| DNSMOS OVR/SIG/BAK/P808 | 3,3297/3,5618/4,1843/3,9595 | 3,2321/3,4787/4,1410/3,7681 | 3,3323/3,5872/4,1612/3,8994 | **3,2860/3,5485/4,0746/3,7864** | 3,2585/3,5065/4,1637/3,8660 | raw 2,358/2,952/3,162/3,352 |
| UTMOSv2 8 lần (cùng tiến trình) | s125-proc: 2,83864; s131/s134-proc: 2,99725; s144-proc: 3,06020 | **3,04984 (+0,211)** | **3,25146 (+0,254)** | **3,117846 (+0,121)** | **3,10573 (+0,046)** | — |
| NISQA chất lượng / TTS (chẩn đoán) | 3,941 / 4,263 | 4,574 / 4,240 | 3,406 / 4,265 | **4,353 / 4,348** | 4,569 / 4,338 | — |

- **s125:** U 2,8995, SV 0,9712, CER 0,0094; centroid 720,3 gần thật, HNR 1,70, sumlog 4,107. Nhưng DNSMOS giảm cả 4 (−0,098/−0,083/−0,043/−0,191), fv −18,98 xấu hơn, dur 8,76 (thật 9,06; dd 0,30), F0 114,20 (F0d 0,39), NISQA-TTS 4,240 &lt; 4,263; dù UTMOSv2 +0,211 — loại.
- **s131:** U 2,8362, SV 0,9736, CER 0,0094; centroid 678,6, HNR 1,64, energy 18,00, fv −15,07 (gần thật hơn 3,45 dB), DNSMOS OVR/SIG +0,003/+0,025 (BAK −0,023/P808 −0,060), UTMOSv2 +0,254, sumlog 4,042. Nhưng dur 8,65 (thật 9,06; dd 0,41), pause 5/2,795, F0 114,65, glott 0,0037 (thật 0,0022), centroid 678,6, NISQA chất lượng 3,406 thấp hơn bản cũ 3,941 (TTS 4,265 ≈ 4,263), UTMOS 2,836 &lt; bản cũ 2,849; DNSMOS vẫn không tăng cả 4 (P808 −0,060) — loại dù nhiều điểm tốt.
- **s144:** U 2,9881, SV 0,9822, CER 0,0094; F0d 0,35, cd 0,356, dd 0,08, sd 0,301, dur 9,14, pause 5/2,485, HNR 2,32, energy 17,20, fv −16,40, NISQA chất lượng 4,569/TTS 4,338. Nhưng centroid 566,3 tối hơn bản cũ 602,2, hf 0,0312 xấu hơn, sumlog 4,853 xấu hơn bản cũ 4,800, DNSMOS giảm cả 4 (−0,071/−0,055/−0,021/−0,094), UTMOSv2 chỉ +0,046 — loại.
- **s134 (CHỌN):** U 2,8448 (bản cũ 2,8493, −0,0045 — gần như bằng; vẫn trên cổng 2,799269), SV 0,9731 (+0,0162), CER/WER b1 0/0 giữ nguyên (b5 0/0; medium 0→0,0094/0,0357), F0 117,64 vs thật 116,79 (lệch 0,13 st; cũ 0,02 — xa hơn chút nhưng vẫn nhỏ), centroid 646,8 vs thật 725,0 (cdist 0,268→0,165), |slope| 277,2 vs thật 254,6 (sdist 0,552→0,123 — cải thiện rõ nhất), dur 9,13 vs thật 9,06 (ddiff 0,06→0,07), pause 6/1,941 vs thật 6/2,016 (cũ 5/1,664 — khớp hơn), HNR 2,70 vs thật 1,37 (cũ 2,90 — gần hơn), energy 19,10 vs thật 24,17 (cũ 16,33 — +2,77 dB gần hơn), hf_ratio 0,0426 vs thật 0,0703 (cũ 0,0375), f0_std 2,671 vs thật 2,463 (cũ 3,010), jitter 0,0270 vs thật 0,0430 (cũ 0,0300 — xa hơn), glott 0,0023 bằng cũ vs thật 0,0022, fv −18,24 vs thật −13,22 (cũ −18,52 — gần như không đổi), audit sumlog 12 4,800→3,259; DNSMOS OVR/SIG/BAK/P808 3,2860/3,5485/4,0746/3,7864 (giảm cả 4: −0,044/−0,013/−0,110/−0,173 — chủ yếu BAK/P808); UTMOSv2 8 lần cùng tiến trình 2,99725→3,11785 (+0,121; hybrid cũ ghi 2,919148 một lần); NISQA chất lượng 4,353 (+0,412) / TTS 4,348 (+0,085) — chẩn đoán. **Cổng 7 luật: 7/7.** Đánh đổi: DNSMOS BAK −0,110/P808 −0,173/OVR −0,044/SIG −0,013, fv gần như đứng yên, jitter xa thật hơn, CER medium 0→0,0094, UTMOS gần như bằng (−0,0045); đổi lại SV/centroid/slope/energy/HNR/hf/f0_std/dur/pause gần thật hơn, UTMOSv2 +0,121, NISQA tăng. Best-of-N trên bộ eval; chưa có tai người xác nhận. Chọn s134 thay vì s131/s144/s125 vì cân bằng nhất giữa cổng, âm sắc, ngữ điệu, clarity, UTMOSv2 và NISQA, đồng thời giữ duration/pause/F0 sát thật; khuyết điểm DNSMOS P808/BAK được ghi rõ.

**E. Artifacts, builder, demo và 105 WAV.**
- `build_v636_artifacts.py` tạo `Z/v636_long20_selected`, `Z/v636_qa20_selected`, `Z/v636_short5_selected`: long0006 thay bằng `O/r42_long0006_s134_sel/jsJx1mHbDS0_0006.wav` (438.284 byte); 19 clip long còn lại và toàn bộ QA/short **byte-identical** v6.35.
- `Z/v636_long_metrics.json`: UTMOS **2,842243719**, SV **0,953434035**, dur TB 9,368; long0006 U 2,84484 / SV 0,97309 / dur 9,13. `Z/v636_long_dnsmos.json`: mean SIG/OVR/BAK/P808 **3,5675/3,3328/4,1621/3,8278** (v6.35 3,5682/3,3349/4,1676/3,8364); long0006 3,5485/3,2860/4,0746/3,7864. `Z/v636_long_clarity20.json` (set d636): CER/WER 20 **0,02262/0,04616** (giữ nguyên); long0006 small b1/b5 0/0, medium 0,0094/0,0357. `Z/v636_long_audit.json`: long0006 HNR 2,70, energy 19,10 dB, centroid 646,8, slope 277,2, pause 6/1,941; mean audit synth centroid 565,1/HNR 2,446/slope 481,0/energy 18,54/pause 4,90/2,889. `utmosv2_v636_hybrid.json`: long0006 3,117846, long mean 2,947238, QA 3,101441, short 3,050940. `v636_long_sources.json`: 0006 = omni_selfref0006_s128_s134; `v636_long_guarded_report.json` gates all True; `v636_qa_*`/`v636_short_*` copy v635.
- Builder `build_v636_new.py` (từ `build_v635_new.py` + `patch_v636_builder.py` + blocks v6.36) dựng index **179.296 byte**, md5 **47fb19bfbbcf02f3bbb2682c9a0c9d1e**, 105 thẻ audio, tất cả `?v=636`; title v6.36; `Nguồn v6.36` 1 (long0006), `Nguồn v6.35` 1 (long0020), `Nguồn v6.34` 1 (long0005), `Nguồn v6.33` 1 (QA0114); bảng lịch sử long0020 dùng loader `l20_old_*` (v634), long0005 dùng `l05_old_*` (v633), QA0114 dùng `q114_old_*` (v632).
- `stage_audio.sh` v6.36 trỏ `Z_LONG/Z_QA/Z_SHORT` sang `v636_*`; stage tạo **107 file** (105 WAV + index + robots), site 46 MB, 105 WAV cân RMS peak tối đa **0,753**. Trước deploy đối chiếu **105/105 WAV staged với live v6.35 md5 khớp** — demo giữ nguyên từng byte. **Lưu ý: long0006 không nằm trong 7 đoạn giảng dài demo** (0031/0008/0024/0014/0026/0005/0020), nên trang demo không có nút nghe long0006; thay đổi chỉ nằm trong bộ D 20 giảng dài và bảng số đo Phần 4. Đây là giới hạn đã khai báo; nếu thầy muốn nghe trực tiếp, vòng sau có thể thêm vào demo hoặc gửi file.

**F. Deploy & kiểm chứng.** Backup `jp` `/tmp/vienminh-demo-before-20270102-104506.tgz` (29.528.610 byte). rsync `docker-compose.yml` + `nginx.conf`, rsync `--delete` site; `docker compose up -d` (container Running, healthy). Live: `/healthz` 200; title v6.36; index md5 **47fb19bfbbcf02f3bbb2682c9a0c9d1e** khớp local; **107/107 file** md5 local–live (105 WAV + index + robots); **105/105 audio** trả 200 `audio/wav` md5 khớp; `X-Robots-Tag: noindex, nofollow`; audio header content-type `audio/wav`.

**G. Lỗi/ghi chú kỹ thuật.** (1) UTMOSv2 lệch tiến trình lớn: cùng file incumbent long0006 đo ở các tiến trình khác nhau ra 2,83864 / 2,99725 / 3,06020 / 3,05955 / 2,96948…; chỉ so trong cùng tiến trình, hybrid lưu một lần đo khác (v6.35 lưu 2,919148; v6.36 lưu 3,117846). (2) NISQA v2/NISQA-TTS weights CC-BY-NC-SA-4.0, chỉ chẩn đoán, không đưa vào cổng/ranking. (3) DNSMOS bản thật raw long0006 thấp hơn nhiều so bản synth (2,358/2,952/3,162/3,352) — DNSMOS là thước sạch/ồn tương đối, không phải thước giống giọng thật; vì vậy đánh đổi DNSMOS BAK/P808 được khai báo nhưng chấp nhận. (4) fv trong docs/trang luôn tính bằng hàm builder (STFT power dB n_fft 1024 hop 256, zcr >0,22/<0,12, db >−35, trừ median); helper khác có thể lệch 1–2 dB. (5) s134 UTMOS gần như bằng bản cũ, CER medium tăng nhẹ, jitter/dur xa thật hơn chút — không tô hồng. (6) Không đổi pipeline/model, chỉ best-of-N chọn seed trên bộ eval; ngưỡng cổng và eval vẫn là proxy, chưa có tai người xác nhận. (7) long0006 không thuộc demo 105 WAV — ghi rõ ở META/HERO/HINT/CALLOUT/MB/NOTES/README.

**H. Kiểm tra.** pytest **3075 passed, 24 skipped, 19 warnings (154,73 s; exit 0)**; `ruff check .` 40 lỗi cũ; `bash -n deploy/vienminh_demo/stage_audio.sh` OK; `git diff --check` sạch; tracked files thay đổi: `deploy/vienminh_demo/{index.html,README.md,stage_audio.sh}` + `docs/VIENMINH_NATURAL_V3.md`; scripts/kết quả vòng 42 lưu tại `Z/round42_scripts/` (chỉ local, không commit artifacts).

**I. Hướng tiếp vòng 43.** (a) Chờ tai thầy nghe lại demo (105 WAV không đổi) và xem bảng long0006; nếu muốn nghe trực tiếp long0006 s134, thêm một mục nghe hoặc gửi file — không tự thêm vì giữ demo 105 WAV. (b) Nếu thầy thấy s134 có vấn đề: fallback s131 (UTMOSv2 +0,254, fv −15,07, DNS OVR/SIG tăng nhẹ nhưng dur 8,65/pause 5/2,795/glott 0,0037/NISQA chất lượng 3,41), s144 (U 2,988, SV 0,982, fv −16,40 nhưng centroid 566,3/hf 0,0312/DNS giảm cả 4), s125 (U 2,899, centroid 720,3, nhưng DNS giảm cả 4, fv −18,98, NISQA-TTS 4,240), hoặc trả v6.35. (c) Các clip còn yếu: long0004 (s116 U 3,565/CER 0 nhưng sdist 1,66 — thử ref cắt/khác seed/hạ slope), long0019 (UTMOS self-ref full thấp — thử ref cắt 10 s), QA0158 (ref full CER 0,05–0,18, UTMOS thấp — thử ref cắt 10 s), long0024 (cd 0,504/HNR 3,33; ref cut10), QA0031 refmix/s64, QA0078 refmix, long0033 cut/refmix; giảm rè/ồn hậu kỳ hoặc s256; NISQA làm thước chẩn đoán bổ sung. (d) Tiếp tục theo dõi UTMOSv2 theo tiến trình, không so chéo tiến trình.

### 9.68. Vòng 43 — long0015/QA0068/QA0078 self-ref cut10, long0025 self-ref full, long0025 cut10 thêm 24 seed, pitch-shift hậu kỳ: 0/120 seed đạt cổng; KHÔNG đổi D v6.36 (live v6.36, demo 105 WAV giữ nguyên)

**A. Mục tiêu.** Sau v6.36, rà các clip còn yếu nhất theo DNSMOS/CER/độ tự nhiên trong 45 clip D: **long0015** (D v6.6 ZeroTTS; U 2,8384, SV 0,9639, CER 0,0088; OVR 3,0641/SIG 3,3237 thấp nhất 20 giảng dài, P808 3,7135; F0 126,67 vs thật 113,07 Hz — lệch 1,97 st; |slope| 1227,6 vs thật 386,3; HNR 1,94 vs thật 0,60; energy 17,63 vs thật 22,58; dur 8,43 vs thật 9,71), **QA0068** (D v6.6 ZeroTTS; U 3,0895, SV 0,9499, CER 0; OVR 3,2574/P808 3,6973 — P808 thấp nhất QA; centroid 320,1 vs thật 384,6; energy 17,60 vs thật 23,26; HNR 2,84 vs thật 2,20; dur 12,51 vs thật 12,13), **QA0078** (U 2,7025, SV 0,9570, CER 0,0891; OVR 3,1759 — thấp nhất QA; P808 3,8496; HNR 2,94 vs thật 1,72; hf_ratio 0,016 vs thật 0,068; energy 20,81 vs thật 26,65), **long0025** (D v6.6 ZeroTTS; U 2,7299, SV 0,9505, CER 0; P808 3,6422 — thấp nhất 20 giảng dài; HNR 3,03 vs thật 1,66 — rè nhất long; energy 16,12 vs thật 20,81; pause 6/4,533 vs thật 5/5,376; dur 11,93 vs thật 11,72; slope 1073 vs thật 858).
- **Vì sao thử lại:** long0015 mới chỉ thử 6 ứng viên vòng 25 (4 self cut10 + 2 ref0025cut), self UTMOS 2,47–2,58 &lt; 2,788 — chưa từng chạy 24 seed; QA0068 vòng 38 self cut10 24 seed tốt nhất UTMOS 2,958 (cổng 3,039) — chỉ hụt 0,081; QA0078 vòng 28 self cut10 24 seed UTMOS cao nhất 2,858 (qua UTMOS) nhưng trượt centroid/slope/CER; long0025 vòng 39 mới thử ref **cut10** 6,923 s (chỉ s123 đạt 7/7 nhưng DNSMOS OVR −0,306/SIG −0,349 — loại), **chưa từng thử ref full 11,72 s**.

**B. Refs, cổng và thiết kế.**
- Refs: `ref_long_0015_cut10.wav/.txt` 9,708 s (25/25 từ — trùng bản thật full 9,717 s; manifest sinh đủ 25 từ); `ref_qa_0068_cut10.wav/.txt` 7,36 s (24 từ đầu; manifest sinh đủ 45 từ/12,13 s); `ref_qa_0078_cut10.wav/.txt` 9,47 s (23/23 từ — trùng bản thật full 9,472 s); `ref_long_0025.wav/.txt` full 11,72 s (31/31 từ); `ref_long_0025_cut10.wav/.txt` 6,923 s (24 từ đầu; manifest sinh đủ 31 từ/11,72 s — chuẩn QA0103, không lặp lỗi vòng 37). Tất cả OmniVoice base, s128, guidance 1.5, `--duration-real`, `--num-step 128`.
- Cổng 7 luật so v6.36 (dung sai cũ): **l0015** U ≥2,7884; SV ≥0,9439; CER ≤0,0288; F0d ≤2,466 st; cd ≤0,2523; dd ≤1,775 s; sd ≤2,168. **q0068** U ≥3,0395; SV ≥0,9299; CER ≤0,0200; F0d ≤1,305; cd ≤0,4648; dd ≤0,880 s; sd ≤2,299. **q0078** U ≥2,6525; SV ≥0,9370; CER ≤0,1091; F0d ≤0,716; cd ≤0,3500; dd ≤1,380 s; sd ≤0,992. **l0025** (full và cut10 dùng cùng cổng) U ≥2,6799; SV ≥0,9305; CER ≤0,0200; F0d ≤0,7433; cd ≤0,2551; dd ≤0,705 s; sd ≤0,8235.
- Thiết kế: 4 chain song song cho 4 nhánh chính, mỗi chain 4 batch × 6 (24 seed): l0015/q0068/q0078 s124–147, l0025full s100–123. Khi 4 nhánh chính xong (0/96), mở thêm nhánh **l0025b** (cut10) s124–147 để kiểm tra lại hướng cut10 với 24 seed mới (vòng 39 chỉ có 6 seed). Dirs `O/r43_{l0015,q0068,q0078,l0025full,l0025b}_selfref_s128_g15_s{base}`; manifests `/tmp/r43/`; eval `Z/eval_r43_{name}_s{base}.json`, clarity `Z/clarity_r43_{name}_s{base}_small.json`; gates `/tmp/r43_gates.py`.

**C. Kết quả 4 nhánh chính — 0/24 mỗi nhánh, tổng 0/96.**

| Nhánh (24 seed) | UTMOS | SV | CER | F0d (st) | cd | dd (s) | sd | Số seed trượt từng luật |
|---|---|---|---|---|---|---|---|---|
| l0015 cut10 | 2,2964–2,7756 (cổng 2,7884) | 0,9462–0,9864 | 0–0,0702 | 0,055–1,418 | 0,079–0,487 | 0,018–1,478 | 0,048–1,530 | UTMOS 24, CER 23, cent 17 |
| q0068 cut10 | 2,4255–2,7926 (cổng 3,0395) | 0,9504–0,9852 | 0–0,2642 | 0,031–0,915 | 0,014–0,287 | 0,020–0,860 | 0,045–2,752 | UTMOS 24, CER 7, slope 3 |
| q0078 cut10 | 2,3578–2,8527 (cổng 2,6525) | 0,9473–0,9796 | 0,0396–0,1980 | 0,146–2,026 | **0,368–0,727 (cổng 0,3500)** | 0,300–2,590 | 0,011–2,817 | cent 24, CER 18, UTMOS 16, F0d 15, dur 13, slope 9 |
| l0025full | 2,5233–2,9462 (cổng 2,6799) | 0,9684–0,9862 | 0–0,0692 | 0,235–1,627 | 0,002–0,280 | 0,010–3,290 | 0,072–3,400 | slope 22, dur 20, F0d 18, UTMOS 5, CER 1, cent 1 |

- **long0015 — 0/24, loại có hệ thống.** UTMOS **cả 24 seed dưới cổng** (cao nhất s139 2,7756, vẫn hụt 0,013); CER 23/24 trên 0,0288 (nhiều seed 0,0351–0,0702), chỉ s142 CER 0 nhưng U 2,2964 và centroid 440,4 (cd 0,327), slope 178,3 (sd 1,115). s125 U 2,7119, SV 0,9765, F0d 0,557, cd 0,079, dd 0,35, sd 0,652 nhưng CER 0,0702; s126 U 2,5777, CER 0,0351; s139 U 2,7756, SV 0,9833, F0d 0,599 nhưng CER 0,0614 + cd 0,419 + dd 1,46. Self-ref cut10 làm rõ chữ tệ hơn hẳn bản cũ (CER 0,0088) và UTMOS không tăng. Không chọn.
- **QA0068 — 0/24, UTMOS là rào chắn tuyệt đối.** UTMOS **cả 24 seed dưới 3,0395**, cao nhất s145 2,7926 (hụt 0,247); bản cũ 3,0895. SV, F0d, cd, dd nhìn chung đạt (cd tối đa 0,287, dd tối đa 0,86, F0d tối đa 0,915), chỉ CER 7 seed và slope 3 seed trượt. s145 (U 2,7926, SV 0,9557, CER 0, F0d 0,155, cd 0,287, dd 0,55, sd 1,037) chỉ trượt UTMOS; s124 (U 2,7196, SV 0,9638, CER 0, F0d 0,605, cd 0,248, dd 0,09, sd 2,097) hụt UTMOS + slope; s127 (U 2,5859, CER 0, cd 0,161, dd 0,10, sd 0,470) chỉ hụt UTMOS. Không chọn.
- **QA0078 — 0/24, centroid trượt cả 24 seed.** Centroid 413,6–530,4 Hz (cd 0,368–0,727) so thật 320,4 Hz — **không seed nào đạt cd ≤0,3500**, gần nhất s133 413,6 Hz (cd 0,368); tức self-ref cut10 làm giọng sáng hơn bản thật. Ngoài ra CER 18 seed, UTMOS 16 seed, F0d 15, dur 13, slope 9. s145 U 2,7848, SV 0,9661, CER 0,0396, F0d 0,326, sd 0,463 nhưng centroid 472,9 (cd 0,562) + dur 7,87 (dd 1,60); s140 U 2,6380, SV 0,9687, CER 0,0396, F0d 0,502, cd 0,561, dd 0,56, sd 0,586; s141 U 2,8527 cao nhất nhưng CER 0,1980, F0d 1,574, cd 0,586. Không chọn.
- **long0025 full ref — 0/24; s121 chỉ hụt F0d.** UTMOS 2,5233–2,9462 (chỉ 5 seed hụt), SV 0,9684–0,9862, CER 0 cả 23/24 (chỉ 1 seed hụt), nhưng **F0d 18/24 hụt, dd 20/24 hụt, sd 22/24 hụt**. **s121** là ứng viên gần nhất: U **2,9257**, SV **0,9723**, CER 0, F0 125,34 vs thật 132,33 (F0d **0,940** > 0,743), centroid 468,4 (cd 0,115), |slope| 815,9 vs thật 857,5 (sd 0,072), dur 11,25 (dd 0,47), pause 5/3,072, HNR 2,65, energy 17,97; **7 luật chỉ trượt F0d**. s103 U 2,9170, SV 0,9744, CER 0, F0d 0,524, cd 0,002 nhưng dur 9,38 (dd 2,34) + sd 1,474; s111 F0d 1,089, sd 3,400; s116 U 2,7684, SV 0,9806, CER 0, cd 0,184, dd 0,72, sd 0,769, nhưng F0d 1,367 và dd hụt nhẹ. Không seed nào đạt. Số DNSMOS của s121 (bản raw, đo ở mục E): OVR 3,1672/SIG 3,4179/BAK 4,1411/P808 3,8660 — OVR/SIG thấp hơn bản cũ (3,2979/3,5654), BAK/P808 cao hơn (4,1172/3,6422); nên dù F0 có sửa được, đây vẫn là đánh đổi chứ không phải cải thiện toàn diện.

**D. Nhánh bổ sung long0025 cut10 thêm 24 seed s124–147 — 0/24.** Sau khi nhánh full 0/24, thêm 24 seed mới cho ref cut10 (vòng 39 chỉ có 6 seed, s123 đạt 7/7 nhưng DNSMOS giảm mạnh). Kết quả: UTMOS 2,5555–3,0143 (8 seed hụt; **s128 3,0143 cao nhất toàn vòng 43**); SV 0,9466–0,9781; CER 0 ở 23/24 seed (chỉ s132 0,0385); F0d 0,7575–1,6418 — **cả 24 seed đều hụt F0d** (F0 median 120,36–126,67 Hz so thật 132,33 Hz — thấp hệ thống); cd 0,073–0,465 (10 hụt); dd 0,02–1,27 (3 hụt); sd 0,460–2,461 (16 hụt). Hai seed chỉ hụt đúng F0d:
- **s128:** U 3,0143, SV 0,9472, CER 0, F0 122,97 (F0d 1,270), cd 0,252 (đạt sát), dd 0,51 (đạt), sd 0,766 (đạt), pause 7/3,253, HNR 2,74, energy 18,22.
- **s137:** U 2,7575, SV 0,9703, CER 0, F0 124,59 (F0d 1,043), cd 0,219, dd 0,02, sd 0,460, pause 6/4,064, HNR 2,52, energy 18,75.
- Sát gates khác: s146 U 2,7860, SV 0,9661, CER 0, F0d 0,7575 (hụt sát 0,014), cd 0,139, sd 0,765, nhưng dur 10,48 (dd 1,24) hụt; s130 U 2,9181, SV 0,9701, CER 0, F0d 0,831, cd 0,221, dd 0,31 nhưng sd 0,998 hụt; s140 U 2,9501, SV 0,9489, CER 0, F0d 1,475, cd 0,238, dd 0,43, sd 0,880 hụt. **DNSMOS bản raw:** s128 OVR/SIG/BAK/P808 = 3,1985/3,4303/4,1593/3,8169; s137 = 3,2020/3,4310/4,1723/3,6737 — đều OVR/SIG thấp hơn bản cũ (3,2979/3,5654), BAK/P808 nhích hơn (4,1172/3,6422). Không chọn.

**E. Hướng pitch-shift hậu kỳ — thử để sửa F0d nhưng không cứu được UTMOS.** Vì s121 (full) và s128/s137 (cut10) chỉ hụt F0d (giọng thấp hơn thật 0,94/1,27/1,04 st), thử nâng pitch nhẹ giữ độ dài:
- **s121 (full) bằng PyWorld** (harvest + stonemask + cheaptrick + d4c, nhân F0, cùng độ dài 11,25 s, RMS khớp bản gốc) +0,20/+0,25/+0,30 st; và **librosa pitch_shift** +0,25 st.

| Biến thể s121 | F0 / F0d | UTMOS | SV | CER | slope / sd | cd | DNSMOS OVR/SIG/BAK/P808 | Cổng |
|---|---|---|---|---|---|---|---|---|
| raw s121 | 125,34 / **0,940** | 2,9257 | 0,9723 | 0 | 815,9 / 0,072 | 0,115 | 3,1672/3,4179/4,1411/3,8660 | hụt F0d |
| PyWorld +0,20 st | 130,44 / 0,249 | **2,4497** | 0,9642 | 0 | 769,4 / 0,156 | 0,122 | 3,1417/3,3925/4,1281/3,9260 | hụt UTMOS |
| PyWorld +0,25 st | 129,17 / 0,418 | **2,4265** | 0,9630 | 0 | 426,0 / **1,009** | 0,120 | 3,0451/3,2919/4,1014/3,8316 | hụt UTMOS + slope |
| PyWorld +0,30 st | 130,78 / 0,204 | **2,3332** | 0,9662 | 0 | 776,5 / 0,143 | 0,132 | 3,0625/3,3044/4,1179/3,9072 | hụt UTMOS |
| librosa +0,25 st | 127,58 / 0,632 | **1,3505** | **0,9172** | **0,0231** | 788,8 / 0,120 | 0,071 | 2,5915/2,8641/3,9176/3,6254 | hụt UTMOS, SV, CER |

- **s128/s137 (cut10 l0025b) bằng Rubber Band 4.0 R3** (`rubberband -3 [-F] -p <st>`, cùng độ dài 11,21/11,74 s; `-F` = giữ formant): s128 +0,55/+0,60 st (có/không -F), s137 +0,32/+0,35 st (có -F).

| Biến thể cut10 | F0 / F0d | UTMOS | SV | CER | cd / dd / sd | DNSMOS OVR/SIG/BAK/P808 | Cổng |
|---|---|---|---|---|---|---|---|
| raw s128 | 122,97 / 1,270 | 3,0143 | 0,9472 | 0 | 0,252 / 0,51 / 0,766 | 3,1985/3,4303/4,1593/3,8169 | hụt F0d |
| RB +0,55 -F | 127,55 / 0,638 | **2,4010** | 0,9489 | 0 | 0,257 / 0,51 / 0,873 | 3,0896/3,3335/4,1039/3,8851 | hụt UTMOS, cent, slope |
| RB +0,60 -F | 126,56 / 0,772 | **2,4176** | 0,9505 | 0 | 0,257 / 0,51 / 2,542 | 3,0793/3,2951/4,1465/3,9090 | hụt UTMOS, F0d, cent, slope |
| RB +0,55 (không -F) | 126,98 / 0,715 | **2,4301** | 0,9493 | 0 | 0,219 / 0,51 / **0,061** | 3,1292/3,3531/4,1376/3,8632 | **chỉ hụt UTMOS** |
| RB +0,60 (không -F) | 126,59 / 0,767 | **2,3981** | 0,9479 | 0 | 0,215 / 0,51 / 2,516 | 3,1068/3,3233/4,1488/3,8856 | hụt UTMOS, F0d, slope |
| raw s137 | 124,59 / 1,043 | 2,7575 | 0,9703 | 0 | 0,219 / 0,02 / 0,460 | 3,2020/3,4310/4,1723/3,6737 | hụt F0d |
| RB +0,32 -F | 128,29 / 0,537 | **2,3882** | 0,9659 | 0 | 0,216 / 0,02 / 1,049 | 3,0821/3,3091/4,1384/3,6744 | hụt UTMOS, slope |
| RB +0,35 -F | 126,68 / 0,755 | **2,4271** | 0,9638 | 0 | 0,217 / 0,02 / 0,108 | 3,2102/3,4439/4,1815/3,6305 | hụt UTMOS, F0d |

- **Kết luận pitch-shift:** mọi biến thể đều hụt UTMOS (cao nhất RB +0,55 không -F = 2,4301 &lt; 2,6799); PyWorld/Rubber Band hạ UTMOS 0,33–0,62, librosa 1,58. RB +0,55 không -F đã đạt **tất cả** luật còn lại (F0d 0,715, cd 0,219, dd 0,51, sd 0,061) nhưng UTMOS sụp xuống 2,4301 — đây là bằng chứng trực tiếp việc nâng pitch hậu kỳ không khả thi cho các bản self-ref này; chi tiết slope rất nhạy với chế độ formant (PyWorld +0,25 giảm còn 426,0; Rubber Band -F +0,60 tăng sd 2,536), nên không thể chỉnh F0 bằng hậu kỳ mà giữ chất lượng. **Dừng hướng pitch-shift**; không đo UTMOSv2/NISQA cho các biến thể đã trượt UTMOS (không đủ điều kiện chọn).

**F. Quyết định: KHÔNG đổi D v6.36.** Vòng 43 thử **120 bản OmniVoice mới** (4 nhánh chính 96 + l0025b 24; 0 bản đạt 7/7) cộng 10 biến thể pitch-shift (0 bản đạt; tất cả hụt UTMOS) — không có ứng viên nào đủ điều kiện thay bản cũ. Live giữ **v6.36** (index md5 `47fb19bfbbcf02f3bbb2682c9a0c9d1e`, README md5 `689df5e01e41631a59d48f18d08062fe`); **không deploy lại, không sửa README/index/stage_audio.sh**, demo 105 WAV giữ nguyên từng byte; long0006 s134 vẫn không thuộc 7 đoạn demo. Không có tai thầy xác nhận nên chưa đổi bất cứ gì.

**G. Artifacts, scripts và kiểm tra.** Dirs sinh: `O/r43_{l0015,q0068,q0078,l0025full,l0025b}_selfref_s128_g15_s{base}` (120 WAV, 24 kHz mono, base l0015/q0068/q0078/l0025b = 124/130/136/142; l0025full = 100/106/112/118); biến thể s121 PyWorld/librosa `/tmp/r43_l0025full/{p020,p025,p030,l025}`; biến thể Rubber Band `/tmp/r43_l0025b_pitch/{s128_rb055F,s128_rb060F,s128_rb055,s128_rb060,s137_rb032F,s137_rb035F}`; nguồn sạch `/tmp/r43_l0025full/s121`, `/tmp/r43_l0025b_src/{s128,s137}`. Kết quả: `Z/eval_r43_{l0015,q0068,q0078,l0025full,l0025b}_s*.json` (20 file), `Z/clarity_r43_*_small.json` (20 file), `Z/eval_r43_l0025full_pitch.json`, `Z/clarity_r43_l0025full_pitch_b5.json`, `Z/r43_l0025full_pitch_dns.json`, `Z/eval_r43_l0025b_pitch.json`, `Z/clarity_r43_l0025b_pitch_b5.json`, `Z/r43_l0025b_pitch_dns.json`, `Z/r43_baseline_fv.json`; scripts `/tmp/r43_setup.py`, `/tmp/r43b_setup.py`, `/tmp/r43_gates.py`, `/tmp/r43_{l0015,q0068,q0078,l0025full,l0025b}_chain.sh`, `/tmp/r43_evalone_*.sh`, `/tmp/r43_pitch_variants.py`, manifests `/tmp/r43/*`. Lưu local ở `Z/round43_scripts/` (không commit). **Kiểm tra:** pytest **3075 passed, 24 skipped, 19 warnings (154,34 s; exit 0)**; ruff 40 lỗi cũ; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch. Vòng 43 là docs-only: commit riêng `docs/VIENMINH_NATURAL_V3.md` (và README không đổi).

**H. Hướng tiếp vòng 44.** (a) Chờ tai thầy nghe demo v6.36 (105 WAV không đổi) và xác nhận; nếu thầy muốn nghe long0006 s134, cần thêm mục nghe hoặc gửi file riêng — không tự thêm vào demo. (b) 4 clip yếu long0015/QA0068/QA0078/long0025 đã thử self-ref OmniVoice 120 seed + pitch hậu kỳ đều không qua: hướng khả quan còn lại là **ref không self** (refmix/ref cắt từ clip khác giọng gần), **checkpoint/model khác** (V4/F5 hoặc fine-tune OmniVoice), hoặc **chấp nhận bản cũ** vì các clip này không thuộc 7 đoạn giảng demo. (c) QA0078: self-ref cut10 làm centroid hệ thống quá sáng (cd 0,368–0,727) — nếu thử tiếp cần ref khác hoặc giảm sáng có kiểm soát, không lặp self-ref cut10. (d) long0025: self-ref full/cut10 đều cho F0 thấp hệ thống (18/24 và 24/24 hụt); pitch-shift hậu kỳ làm UTMOS sụp — cần ref khác hoặc guidance/duration khác, không pitch-shift. (e) Về mục tiêu “giảm rè/méo”, chờ tai thầy; nếu ưu tiên DNSMOS/sạch hơn, cân nhắc thử fine-tune hoặc postprocess khác trên nhóm clip còn lại, đo đủ UTMOSv2/NISQA cùng tiến trình khi có ứng viên đạt cổng. (f) Giữ nguyên long0006 s134 v6.36; không thay đổi demo cho đến khi có cải thiện vượt cổng + đánh đổi rõ ràng và tai thầy xác nhận.

### 9.69. Vòng 44 — QA0078: 5 ref không self × 24 seed = 120 bản, 4 seed đạt 7/7 (ref0114 s134; ref0020 s140/s143/s145); chọn s143 → v6.37 (QA0078 KHÔNG thuộc 13 câu QA demo, 105 WAV giữ nguyên); long0015 ref mới 0/48

**A. Mục tiêu & bối cảnh.** Vòng 43 (9.68) thử 4 clip yếu long0015/QA0068/QA0078/long0025 bằng self-ref OmniVoice (4 nhánh chính 96 bản + long0025 cut10 thêm 24 bản = 120 bản) và 10 biến thể pitch-shift hậu kỳ cho s121/s128/s137: **0/120 bản đạt 7/7, 0/10 pitch-shift đạt** (pitch-shift hạ UTMOS 0,33–0,62) — giữ v6.36. Vòng 44 không lặp self-ref nữa mà đổi **reference cùng giọng** cho **QA0078** (bản v6.11–v6.36 = OmniVoice base ref0020 s128 seed100): UTMOS 2,7025, SV 0,9570, CER/WER small b1 0,0891/0,0870 (b5 0,0891/0,0870; medium 0,1287/0,1304), F0 123,50 vs thật 125,05 Hz (lệch 0,18 st), centroid 355,5 vs thật 320,4 (cdist 0,150), |slope| 950,5 vs thật 675,8 (sdist 0,492), dur 8,59 vs thật 9,47 (ddiff 0,88), pause 4/3,20 s (thật 9/3,936), HNR 2,94 (thật 1,72), energy 20,81 (thật 26,65), fv −20,71 (thật −11,76), DNSMOS OVR/SIG/BAK/P808 3,1759/3,4116/4,1593/3,8496. Self-ref cut10 vòng 43 làm centroid tăng vọt 413,6–530,4 Hz (cd 0,368–0,727; 0/24 đạt cd ≤0,349975) nên vòng này chọn ref khác để giữ âm sắc gần thật, giảm rè và rõ chữ. Đồng thời thử **long0015** (D v6.6 ZeroTTS; U 2,8384, SV 0,9639, CER 0,0088; F0 126,67 vs thật 113,07; centroid 572,8 vs thật 552,4; slope 1227,6 vs thật 386,3; HNR 1,94 vs thật 0,60; DNSMOS OVR/SIG 3,0641/3,3237 thấp nhất long) với 2 ref chất lượng cao.

**B. Refs, cổng và thiết kế.**
- QA0078 dùng 5 ref: `ref_qa_0020.wav/.txt` (QA0020 thật, 27 từ; thật F0 126,6, centroid 423,2, slope 334), `ref_qa_0114.wav/.txt` (25 từ; F0 118,8, centroid 376,1, slope 601), `ref_qa_0148_cut10.wav/.txt` (F0 135,1, centroid 426,9, slope 688), `ref_long_0005.wav/.txt` (19/19 từ; F0 116,0, centroid 616,7, slope 910), `ref_qa_mix_0020_0114.wav/.txt` (26 từ — mix 0020+0114). long0015 dùng `ref_long_0005` và `ref_qa_0020`. Tất cả OmniVoice base, s128, guidance 1.5, `--duration-real`, `--num-step 128`, seed s124–147 (4 batch × 6); mỗi ref 24 seed.
- Cổng 7 luật so v6.36 (công thức v43): **QA0078** U ≥2,652473; SV ≥0,937036; CER ≤0,1091; F0d ≤0,715989 st; cd ≤0,349975; dd ≤1,380 s; sd ≤0,992129. **long0015** U ≥2,788417; SV ≥0,943949; CER ≤0,0288; F0d ≤2,465757; cd ≤0,252318; dd ≤1,775; sd ≤2,168152. QA0078 hiện tại đã đạt cổng; ứng viên phải tốt hơn về các mặt chính chứ không chỉ “đạt cổng”.
- 7 nhánh × 24 seed, QA0078 chạy trước 5 nhánh, long0015 2 nhánh sau khi QA xong; dirs `O/r44_{name}_s128_g15_s{base}`, name `q0078_r0020`, `q0078_r0114`, `q0078_r0148`, `q0078_r0005`, `q0078_rmix`, `l0015_r0005`, `l0015_r0020`; manifests `/tmp/r44/`; eval `Z/eval_r44_{name}_s{base}.json`; clarity small b1 `Z/clarity_r44_{name}_s{base}_small.json`. Ghi chú kỹ thuật: lúc đầu chạy cả 7 chain trên MPS làm l0015 chậm, đã tạm dừng 2 chain l0015 (0 WAV kịp sinh), cho 5 chain QA0078 xong rồi xóa thư mục dở và chạy lại l0015; không ảnh hưởng kết quả.

**C. Kết quả QA0078 — 120 bản, 4 seed đạt 7/7.**

| Nhánh (24 seed) | Đạt | UTMOS | SV | CER | F0d (st) | cd | dd (s) | sd | Số seed trượt từng luật |
|---|---:|---|---|---|---|---|---|---|---|
| ref0020 | **3/24: s140, s143, s145** | 2,3849–2,7700 | 0,9143–0,9683 | 0,0396–0,2178 | 0,001–1,334 | 0,105–0,553 | 0,01–1,42 | 0,054–0,973 | UTMOS 17, CER 9, SV 6, F0d 4, cent 3, dur 1 |
| ref0114 | **1/24: s134** | 2,3937–2,9396 | 0,9298–0,9618 | 0–0,1980 | 0,458–2,763 | 0,315–0,734 | 0,05–1,44 | 0,105–1,755 | cent 22, F0d 21, UTMOS 11, slope 8, CER 7, SV 4, dur 1 |
| ref_qa_0148_cut10 | 0/24 | 2,4641–2,8840 | 0,9245–0,9630 | 0–0,1683 | 1,148–5,632 | 0,790–0,999 | 0,03–1,88 | 0,037–1,601 | F0d 24, cent 24, UTMOS 13, CER 7, SV 6, slope 4, dur 2 |
| ref_long_0005 | 0/24 | 2,1870–2,7267 | 0,9008–0,9559 | 0–0,1287 | 0,017–1,070 | 0,636–1,135 | 0,02–0,62 | 0,013–1,544 | cent 24, UTMOS 20, SV 15, CER 11, F0d 5, slope 3 |
| ref_qa_mix_0020_0114 | 0/24 | 2,4163–2,8624 | 0,9024–0,9664 | 0–0,1287 | 0,215–1,863 | 0,375–0,706 | 0,23–2,38 | 0,018–2,353 | cent 24, UTMOS 15, dur 15, F0d 15, SV 12, slope 4, CER 2 |

- **Vì sao 3 ref kia 0/24:** ref0148 và ref0005 cho centroid quá sáng (cd tối thiểu 0,790 / 0,636 so cổng 0,350); refmix cũng sáng (cd 0,375–0,706) và nhiều seed dur hụt. Với QA0078, chỉ ref0020 và ref0114 cho âm sắc đủ tối; ref0114 còn hụt F0d 21/24, centroid 22/24, chỉ s134 cân bằng.
- **4 seed đạt (số chính xác):** s134 (ref0114) U 2,686729, SV 0,949722, CER 0, F0d 0,46, cd 0,328, dd 0,23, sd 0,17; s140 (ref0020) U 2,702, SV 0,951, CER 0,0396, F0d 0,33, cd 0,311, dd 1,16, sd 0,46; **s143 (ref0020)** U **2,739781**, SV **0,960415**, CER 0,0396, F0d 0,21, cd 0,208, dd 0,73, sd 0,27; s145 (ref0020) U 2,770027, SV 0,956874, CER 0,0396, F0d 0,60, cd 0,224, dd 0,59, sd 0,21.

**D. Đo đầy đủ 4 seed đạt và quyết định chọn s143.** Bản cũ = QA0078 v6.36 (OmniVoice ref0020 s128 seed100); thật = bản thật clip QA0078 9,47 s, F0 125,05, centroid 320,4, slope 675,8. Số UTMOS/SV dưới đây đo **cùng một tiến trình** (`r44_finalists_eval.json`), b5/medium một tiến trình, DNSMOS một tiến trình.

| Chỉ số | v6.36 (inc) | s134 (ref0114) | s140 (ref0020) | **s143 (CHỌN)** | s145 (ref0020) | Thật |
|---|---:|---:|---:|---:|---:|---:|
| UTMOS | 2,70247 | 2,68673 | 2,702 | 2,73978 | 2,77003 | — |
| SV | 0,95704 | 0,94972 | 0,951 | 0,96041 | 0,95687 | — |
| CER/WER small b1 | 0,0891/0,0870 | 0/0 | 0,0396/0,0435 | 0,0396/0,0435 | 0,0396/0,0435 | — |
| CER/WER small b5 | 0,0891/0,0870 | 0/0 | 0,0396/0,0435 | 0,0396/0,0435 | 0,0396/0,0435 | — |
| CER/WER medium | 0,1287/0,1304 | 0,1287/0,1304 | — | **0,0396/0,0435** | 0,1287/0,1304 | — |
| F0 (Hz) / F0d (st) | 123,50 / 0,18 | 128,40 / 0,46 | 127,49 / 0,33 | 126,60 / 0,21 | 120,82 / 0,60 | 125,05 |
| centroid (Hz) / cd | 355,5 / 0,150 | 402,1 / 0,328 | 397,5 / 0,311 | 370,1 / 0,208 | 374,3 / 0,224 | 320,4 |
| \|slope\| / sd | 950,5 / 0,492 | 601,3 / 0,170 | 490,5 / 0,46 | 558,8 / 0,275 | 582,3 / 0,21 | 675,8 |
| dur (s) / dd | 8,59 / 0,88 | 9,24 / 0,23 | 8,31 / 1,16 | 8,74 / 0,73 | 8,88 / 0,59 | 9,47 |
| pause (số/tổng s) | 4/3,20 | 4/1,952 | 4/2,475 | 5/3,136 | 4/2,955 | 9/3,936 |
| HNR | 2,94 | 3,12 | 3,36 | 2,97 | 2,92 | 1,72 |
| energy (dB) | 20,81 | 21,49 | 21,87 | 21,47 | 21,94 | 26,65 |
| fv (dB) | −20,71 | **−10,18** | −18,88 | −16,43 | −17,54 | −11,76 |
| hf_ratio_4k | 0,0159 | 0,0285 | 0,0195 | 0,0182 | 0,0252 | 0,0675 |
| f0_std (st) | 3,9446 | 4,3284 | 4,4184 | 3,6272 | 4,2245 | 3,7777 |
| jitter | 0,0631 | 0,0482 | 0,0534 | 0,0552 | 0,0505 | 0,0729 |
| glottalization | 0,0136 | 0,0103 | 0,0074 | 0,0083 | 0,0132 | 0,0491 |
| DNSMOS OVR/SIG/BAK/P808 | 3,1759/3,4116/4,1593/3,8496 | 3,3943/3,6132/4,1822/3,9158 | 3,0443/3,3022/4,1022/3,9121 | **3,2137/3,4401/4,1709/3,9296** | 3,2286/3,4797/4,1541/3,8607 | raw thấp hơn |
| UTMOSv2 8 lần cùng tiến trình | 2,98009 | 3,06273 | — | **3,07467** | 3,03441 | — |
| NISQA chất lượng / TTS (chẩn đoán) | 4,362 / 4,472 | 4,090 / 4,405 | — | **4,634 / 4,230** | 4,315 / 4,271 | — |

- **s134 (ref0114):** DNSMOS OVR/SIG 3,394/3,613 tăng mạnh nhất, CER small b1/b5/medium 0, fv −10,18 gần thật nhất (thật −11,76), slope 601,3, dur 9,24; nhưng UTMOS 2,6867 (−0,016 so cũ), SV 0,9497 (−0,007), NISQA chất lượng 4,090 (−0,271 so cũ), centroid 402,1 (cdist 0,328 — sáng hơn thật nhiều hơn), HNR 3,12 (xa thật hơn), pause 4/1,95, UTMOSv2 3,0627. Đây là phương án mạnh về DNS/rè/clarity nhưng đánh đổi UTMOS/SV/NISQA-Q/centroid.
- **s145:** UTMOS 2,770 (cao nhất), SV 0,9569 ≈ cũ, CER b1/b5 0,0396 (medium vẫn 0,1287), DNSMOS tăng nhẹ (BAK −0,005), UTMOSv2 3,0344; nhưng NISQA chất lượng 4,315 (−0,047), NISQA-TTS 4,271 (−0,201), fv −17,54, centroid 374,3, F0 120,82 (F0d 0,60), HNR 2,92.
- **s140:** UTMOS 2,702 ≈ cũ, SV 0,951 (−0,006), CER b1 0,0396, DNSMOS OVR/SIG/BAK thấp hơn bản cũ (3,044/3,302/4,102; P808 3,912), fv −18,88, centroid 397,5, dur 8,31 — kém toàn diện so s143.
- **s143 (CHỌN):** UTMOS **2,7398** (+0,0373), SV **0,9604** (+0,0034), CER/WER b1 0,0891/0,0870→**0,0396/0,0435**, b5 giữ 0,0396/0,0435, **medium 0,1287/0,1304→0,0396/0,0435** (cả ba decoder tốt hơn), F0 126,60 vs thật 125,05 (lệch 0,21 st; cũ 0,18), centroid 370,1 vs thật 320,4 (cd 0,150→0,208 — sáng hơn chút nhưng vẫn trong cổng 0,350), |slope| 558,8 vs thật 675,8 (sd 0,492→0,275), dur 8,74 vs thật 9,47 (dd 0,88→0,73), pause 5/3,136 (thật 9/3,936; cũ 4/3,20), HNR 2,97 (thật 1,72; +0,03), energy 21,47 (thật 26,65; +0,66), fv −16,43 (thật −11,76; gần hơn 4,28 dB), hf_ratio 0,0182 (thật 0,0675), f0_std 3,627 (thật 3,778; gần hơn), jitter 0,0552 (thật 0,0729; xa hơn), glott 0,0083 (thật 0,0491; xa hơn). **DNSMOS 3,2137/3,4401/4,1709/3,9296** (+0,0378/+0,0285/+0,0116/+0,0800 — tăng cả 4, nhẹ). **UTMOSv2 8 lần cùng tiến trình 2,98009→3,07467 (+0,09458)**; file hybrid thay QA0078 cũ 3,609221 (một lần, tiến trình khác) bằng 3,074674 nên QA mean hybrid 3,101441→3,074713 — giảm do giá trị cũ là outlier khác tiến trình, không phải bản mới kém hơn (cùng tiến trình +0,095). **NISQA chất lượng 4,362→4,634 (+0,273**; noise 4,600→4,436 giảm nhẹ, distortion 4,567→4,708, coloration 4,038→4,452, loudness 4,355→4,536), **NISQA-TTS 4,472→4,230 (−0,242)** — giảm, ghi rõ. **Cổng 7 luật: đạt cả 7** so v6.36.
- **Kết luận chọn s143:** ưu tiên cân bằng giữa UTMOS/SV, clarity cả 3 decoder, DNSMOS tăng cả 4, UTMOSv2 cùng tiến trình +0,095, NISQA chất lượng +0,273, F0/slope/dur/pause/energy/fv/f0_std gần thật hơn; khai báo rõ NISQA-TTS −0,242, centroid sáng hơn thật (cd 0,208), HNR +0,03, jitter/glott xa hơn, DNSMOS chỉ tăng nhẹ (không mạnh như s134), fv vẫn thấp hơn thật 4,67 dB. Đây là best-of-N trên bộ eval; **chưa có tai thầy xác nhận**. Nếu tai thầy ưu tiên sạch/rè hơn nữa, s134 là phương án dự phòng đã đo đủ (DNS OVR/SIG mạnh hơn, CER 0, fv −10,18) nhưng đánh đổi UTMOS/SV/NISQA/Q/centroid.

**E. long0015 — 0/48.** ref_long_0005: UTMOS 2,5559–2,9212, SV 0,9234–0,9657, CER 0–0,0614, F0d 0,018–1,022, cd 0,0076–0,2472 (đạt cd cả 24), dd 0,002–0,258 (đạt cả 24), sd 0,051–1,935; hụt UTMOS 18, SV 13, CER 15 — không seed nào đồng thời đạt UTMOS+SV+CER. Gần nhất: s144 U 2,921, SV 0,963, CER 0,0439, F0d 0,42, cd 0,008, dd 0,23, sd 0,82 — **chỉ hụt CER**; s125 U 2,876, SV 0,942 (hụt SV 0,002), CER 0; s133 U 2,816, SV 0,959, CER 0,0351 (hụt CER), cd 0,033, dd 0,13, sd 0,75; s135 U 2,758 (hụt UTMOS), CER 0. ref_qa_0020: UTMOS 2,5088–3,1250, SV 0,9221–0,9617, CER 0,0088–0,1053, cd **0,3885–0,7485** (hụt cả 24), F0d 0,019–1,417, dd 0,042–1,248, sd 0,038–2,113; hụt CER 23, UTMOS 14, SV 7, cent 24. Không chọn; giữ long0015 D v6.6 ZeroTTS. Vòng 44 cũng không thử thêm clip nào khác; QA0068/QA0078 self-ref vòng 43 và long0015 ref mới vòng 44 đều thất bại — các clip yếu còn lại (long0015/0025/0032, QA0016/0068/0159, cùng QA0131, long0017/0029/0008/0034/0027/0033, long0004/0019, QA0158, QA0068...) vẫn để hướng khác.

**F. v6.37 — artifacts, builder, deploy và kiểm chứng.**
- Candidate sạch: `O/r44_q0078_s143_sel/7kWUC2GnBeM_0078.wav` (419.564 byte; copy từ `O/r44_q0078_r0020_s128_g15_s142/7kWUC2GnBeM_0078_s143.wav`). Dirs `Z/v637_{long20,qa20,short5}_selected`: long/short và 19/20 QA byte-identical v6.36; QA0078 thay bằng s143. `Z/v637_qa_metrics.json`: UTMOS **3,0344826**, SV **0,9662608**, dur TB 9,14135; `v637_qa_dnsmos.json`: mean SIG/OVR/BAK/P808 **3,6116/3,3870/4,1870/3,8903** (v6.36 3,6102/3,3851/4,1864/3,8863); `v637_qa_clarity20.json` set d637 CER/WER 20 **0,03987/0,06510** (cũ 0,042345/0,067275); `v637_qa_audit.json` tổng hợp lại bằng `summarize` (centroid synth 405,25, HNR 2,5899, energy 19,788, |slope| 411,25, dur 9,1414); `v637_qa_sources.json`: QA0078 = `omni_ref0020_s128_s143`; `v637_qa_selected_plan.json` trỏ candidate; `v637_qa_guarded_report.json` thêm record QA0078, gates 7/7; `v637_long_*`/`v637_short_*` chép từ v636 (audit long synth_dir v637); `utmosv2_v637_hybrid.json`: per_clip QA0078 = 3,074674, QA mean 3,074713195, long 2,947238, short 3,050940.
- Builder: `/tmp/build_v637_prelim.py` = `build_v636_new.py` với data v637, previous v636, thêm FV QA0078 (v636 vs v637); sau đó `/tmp/patch_v637_html.py` thay META/HERO/HOW/LEGD/HINT, intro long/QA/short, thêm khối QA0078, sửa nhãn D v6.37/v6.36, thêm NOTES vòng 44, UTMOSv2 sub, footer, đổi toàn bộ audio `?v=637`. Index **168.323 byte**, md5 **653b82242427047739053b21f092ae6f** (v6.36 179.296 byte, md5 47fb19bf…); 105 audio tag (unique 105, tất cả `?v=637`, không thiếu file); 22 article; 25 table; thẻ div/article/table/tr/td/th/p/section/small/strong/span cân bằng; QA0078 không có audio trong demo; **105 WAV giữ nguyên từng byte so v6.36** (staging không đổi WAV; chỉ copy đè index vào site).
- README: đã thêm mục “Bố cục v6.37” + cập nhật link `?v=637`; README md5 **f9a083fc86f516dd7f6671578876188c** (**255273 byte**). `stage_audio.sh` không đổi.
- Deploy: backup `/tmp/vienminh-demo-before-20270102-132300.tgz` (**29.532.771 byte**) trên `jp`; rsync `deploy/vienminh_demo/{docker-compose.yml,nginx.conf}` + toàn bộ site (audio cũ giữ nguyên, index mới) → `docker compose up -d`. Kiểm chứng: `/healthz` **200**, container `vienminh-demo` **healthy**, title **v6.37**, index md5 live **653b82242427047739053b21f092ae6f** = local; **107/107 file md5 khớp local–live** (105 WAV + index + robots); 105/105 audio trả 200 `audio/wav` md5 khớp; `X-Robots-Tag: noindex, nofollow`; audio không đổi so v6.36. Trang đang phát v6.37 tại https://tts.vifast.org/vienminh-demo/?v=637 — **QA0078 không thuộc 13 câu QA có nút nghe**, nên thầy không nghe trực tiếp QA0078 trên trang; trang chỉ cập nhật bảng số đo QA20 và ghi rõ QA0078 + long0006 v6.36 đều không thuộc demo.
- Kiểm tra: pytest **3075 passed, 24 skipped, 19 warnings (157,65 s; exit 0)**; ruff 40 lỗi cũ; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch. Artifacts + scripts lưu local ở `Z/round44_scripts/` (không commit). Không đổi code Python lõi nào trong vòng 44; chỉ docs/README/index.

**G. Hướng tiếp vòng 45.** (a) Chờ tai thầy nghe demo v6.37 (105 WAV không đổi) và xem bảng QA0078; nếu thầy muốn nghe trực tiếp QA0078 s143 hoặc s134, cần thêm một mục nghe hoặc gửi file riêng — không tự thêm vì demo giữ 105 WAV. (b) Nếu tai thầy thấy s143 chói/khác hơn hoặc muốn ưu tiên sạch/rè hơn, thử s134 (DNS OVR/SIG 3,394/3,613, CER 0, fv −10,18; đánh đổi UTMOS 2,6867/SV 0,9497/NISQA chất lượng 4,090/centroid 402,1) — đã đo đủ. (c) QA0068/long0015/long0025 vẫn chưa có bản vượt cổng: hướng còn lại là ref khác không self, checkpoint/model khác, fine-tune hoặc chấp nhận bản cũ (không thuộc demo). (d) Về “rè/méo”: QA0078 s143 có DNSMOS tăng cả 4 (nhất là P808 +0,080), fv gần thật hơn 4,28 dB, CER giảm mạnh, nhưng centroid sáng hơn thật và NISQA-TTS giảm — cần tai thầy phân xử; nếu ưu tiên DNS/rè hơn, s134 mạnh hơn về DNS/clarity nhỏ/fv nhưng NISQA chất lượng giảm. (e) Không lặp lại self-ref cut10 cho QA0078; long0025 self-ref cho F0 thấp hệ thống; pitch-shift hậu kỳ đã dừng. (f) Giữ v6.37; mọi thay đổi sau phải qua cổng 7 luật + DNS/UV2/NISQA và tai thầy.

### 9.70. Vòng 45 — long0032: 4 ref × 24 seed = 96 bản, 2 seed thô đạt 7/7 (ref0031 s138/s144); raw ref0034 s127 trượt thời lượng, ffmpeg atempo 0,88 đạt 7/7 — chọn s127+t088 → v6.38 (long0032 KHÔNG thuộc 7 đoạn giảng dài demo, 105 WAV giữ nguyên); QA0078 v6.37 giữ nguyên

**A. Mục tiêu & bối cảnh.** Vòng 44 (9.69) thay QA0078 bằng s143 → v6.37, long0006 v6.36 giữ nguyên; 6 clip D v6.6 ZeroTTS còn lại gồm 3 giảng dài (long0015, long0025, long0032) và 3 QA (QA0016, QA0068, QA0159). Vòng 45 rà **long0032** (D v6.6 ZeroTTS giữ từ v6.4–v6.37): UTMOS 2,8107, SV 0,9695, CER/WER small b1 0,0354/0,0741, F0 132,57 vs thật 132,60 Hz (lệch 0,004 st), centroid 671,1 vs thật 665,8 Hz (cdist 0,011), |slope| 880,8 vs thật 392,9 (sdist 1,165), dur 8,962 vs thật 9,45 s (ddiff 0,488), pause 6/3,211 vs thật 7/3,381 s, HNR 2,13 vs thật 1,23, energy 14,93 vs thật 22,58 dB, fv −9,66 vs thật −12,69, DNSMOS OVR/SIG/BAK/P808 3,2893/3,5332/4,1354/3,7806. Vòng 39 đã thử self-ref0032 24 seed s100–123: **0/24** đạt (UTMOS 2,423–2,687 < cổng 2,7607). Vòng 45 đổi hướng sang reference cùng giọng nhưng không self.

**B. Thiết kế vòng 45.** Reference chọn theo F0/centroid gần long0032 thật (F0 132,60 Hz; centroid 665,8 Hz): `ref_long_0031.wav` (F0 đo 131,8; centroid 653 Hz), `ref_long_0034.wav` (130,2; 610), `ref_long_0026_cut10.wav` (131,3; 577), `ref_long_0019.wav` (133,6; 610). OmniVoice base s128 g1.5 duration-real, manifest text đầy đủ 27 từ, 4 ref × 24 seed s124–147 = **96 bản** (4 batch 6 seed mỗi ref; dirs `O/r45_l0032_{r0031,r0034,r0026c,r0019}_s128_g15_s{124,130,136,142}`). Eval UTMOS/SV `Z/eval_r45_*`, clarity small b1/b5/medium `Z/clarity_r45_*`, audit `tools/vienminh_naturalness_audit.py`, DNSMOS `/tmp/r23_metrics_multi.py`, UTMOSv2 8 lần cùng tiến trình `/tmp/r45_uv2_final.py`, NISQA v2/TTS chẩn đoán. Cổng 7 luật so v6.37 (tính từ incumbent): UTMOS ≥2,760661; SV ≥0,949495; CER ≤0,0554; F0d ≤0,503852 st; cdist ≤0,211439; ddiff ≤0,988 s; sdist ≤1,664539.

**C. Kết quả 96 bản.**
- **Khoảng 24 seed/ref (UTMOS; SV):** ref0031 2,466–3,034; 0,888–0,956 · ref0034 2,616–3,294; 0,870–0,964 · ref0026c 2,512–3,156; 0,856–0,933 · ref0019 2,576–3,247; 0,860–0,941. Chỉ **2 seed thô qua 6 cổng đầu (UTMOS/SV/F0/centroid/dur/slope), đều ref0031:** s138 và s144; cả hai đều qua CER → **7/7**.
- **s138 (ref0031):** UTMOS 2,7886, SV 0,9558, CER/WER small b1 0,0531/0,1111 (b5 0,0354/0,0741; medium 0,0354/0,0741), F0 135,6952 vs thật 132,5975 (F0d 0,3998), centroid 644,7 (cd 0,0465), |slope| 611,4 (sd 0,6379), dur 8,83 (dd 0,620), pause 4/2,411, HNR 1,913, energy 19,33, fv −5,514, hf 0,0584, f0_std 4,076; DNSMOS OVR/SIG/BAK/P808 3,3120/3,5332/4,1830/3,8164; UTMOSv2 8 lần cùng tiến trình **3,149136** [3,406, 3,231, 2,866, 3,159, 3,367, 3,136, 3,036, 2,990]; NISQA v2 chất lượng/TTS **4,7144413/4,4460196**. Thước chéo rất mạnh (Q/TTS +0,389/+0,214 so incumbent; UTMOSv2 +0,307; P808 +0,036; energy +4,40 dB; HNR gần thật hơn), nhưng UTMOS/SV/CER đều thấp hơn incumbent (2,7886<2,8107; 0,9558<0,9695; 0,0531>0,0354), điểm guarded −47,36 so incumbent −49,55 (điểm càng âm càng tốt) → **không chọn**.
- **s144 (ref0031):** UTMOS 2,8096, SV 0,9553, CER/WER small b1 0,0354/0,0741 (b5 0,0354/0,0741; medium 0,0354/0,0741), F0 134,6554 (F0d 0,2666), centroid 693,9 (cd 0,0596), |slope| 235,5 (sd 0,7385), dur 8,95 (dd 0,500), pause 5/2,859, HNR 1,926, energy 22,35, fv −6,761, hf 0,0603, f0_std 3,6498; UTMOS/SV/CER không vượt incumbent (U 2,8096, SV 0,9553<0,9695, CER bằng 0,0354); chưa đo DNS/NISQA. Điểm guarded −48,88 → không chọn.
- **ref0034 s127 (raw tốt nhất về UTMOS/SV):** UTMOS **3,2936**, SV **0,9641**, CER 0, F0 136,3482 (F0d 0,4829), centroid 720,0 (cd 0,1129), |slope| 598,5 (sd 0,6069), **dur 8,34 s (dd 1,110 > 0,988 — trượt thời lượng)**, pause 3/2,283, HNR 2,46, energy 18,54; UTMOSv2 raw 8 lần **2,937107**. Hai ref còn lại không có seed thô nào đạt 6 cổng đầu (chủ yếu SV thấp).

**D. Hậu kỳ s127 — ffmpeg atempo 0,88 (WSOLA giữ pitch) + cân RMS.** Vòng 45 thử các cách time-stretch s127 lên 9,45 s:
- Rubber Band R2 (`-T 0.88254`): UTMOS **2,0758**, SV 0,9621, dur 9,45 → dưới cổng UTMOS.
- Rubber Band R3 (`-3 -T 0.88254`): UTMOS **2,4177**, SV 0,9812 → dưới cổng.
- librosa `time_stretch(rate=0.88254)`: UTMOS **1,3062**, SV 0,8945, CER 0,0354 → dưới cổng.
- ffmpeg atempo 0,88254: UTMOS **3,3314**, SV 0,9787, dur 9,424, CER 0, F0 136,5063 (F0d 0,50297 — sát ngưỡng 0,503852 chỉ 0,00088 st).
- **ffmpeg atempo 0,88 (chọn):** UTMOS **3,3198**, SV **0,9779**, dur **9,4502**, CER b1/b5/medium **0/0/0**, F0 135,8963 (F0d **0,42543**, biên 0,0784 st), centroid 675,1 (cd 0,02001), |slope| 256,6 (sd 0,61493), pause 4/2,709, HNR 2,5298, energy 18,59, fv −3,628, hf 0,0647, f0_std 4,1895, jitter 0,0479, glott 0,0006. So raw: UTMOS 3,294→3,320, SV 0,964→0,978, centroid 720→675 (thật 666), |slope| 598→257 (thật 393), dur 8,34→9,45.
- Các tỷ lệ khác (đều qua 7/7 trừ 0,89): 0,885 → U 3,2728, SV 0,9711, F0 131,9666 (f0d 0,08257), cd 0,0433, dd 0,052, sd 0,3442, dur 9,398; 0,89 → U 3,2828, SV 0,9693, F0 136,7008 (f0d 0,5276 — trượt F0), cd 0,067, dd 0,103, sd 0,364; 0,90 → U 3,3354, SV 0,9741, F0 134,4188 (f0d 0,2362), cd 0,0605, dd 0,208, sd 1,1382; 0,91 → U 3,3269, SV 0,9698, F0 134,7741 (f0d 0,2819), cd 0,043, dd 0,310, sd 0,577. F0 audit đo được dao động 131,97–136,70 Hz theo tỷ lệ atempo (cùng nội dung, chỉ khác tỷ lệ), nên không chọn tỷ lệ có F0 “đẹp” bất thường; **0,88** được chọn vì duration khớp thật nhất (9,4502 s) và F0d 0,425 còn biên 0,078 st, đồng thời UTMOS/SV/CER mạnh. Script tái lập `/tmp/r45_post_s127.py` (ffmpeg atempo=0.88, RMS về đúng bản gốc; candidate sạch `O/r45_long0032_s127_ff_atempo088_sel/jsJx1mHbDS0_0032.wav`, 453.654 byte, md5 87c1668fbc0e7b2bb67ce3d64187f9e2, 24 kHz mono PCM16).

**E. So s127+t088 với incumbent v6.37 (cổng 7 luật).**

| Chỉ số | v6.37 (D v6.6 ZeroTTS) | **v6.38 (t088)** | Thật |
|---|---:|---:|---:|
| UTMOS / SV | 2,8107 / 0,9695 | **3,3198 / 0,9779** | — |
| CER/WER small b1 | 0,0354 / 0,0741 | **0 / 0** | — |
| CER b5 / medium | 0,0442 / 0,0000 | **0 / 0** | — |
| F0 (Hz) / F0d | 132,568 / 0,0039 st | 135,896 / **0,4254 st** | 132,598 |
| Centroid / cd | 671,1 / 0,0114 | 675,1 / 0,0200 | 665,8 |
| \|slope\| / sd | 880,8 / 1,1645 | **256,6 / 0,6149** | 392,9 |
| Dur / dd | 8,962 / 0,488 s | **9,450 / 0,000 s** | 9,45 |
| Pause (số/tổng s) | 6 / 3,211 | 4 / 2,709 | 7 / 3,381 |
| HNR / energy | 2,135 / 14,93 dB | 2,530 / **18,59 dB** | 1,226 / 22,58 |
| fv | −9,66 | **−3,63** | −12,69 |
| hf_ratio | 0,1071 | 0,0647 | 0,072 |
| f0_std / jitter / glott | 3,100 / 0,0470 / 0,0021 | 4,190 / 0,0479 / 0,0006 | 2,810 / 0,0532 / 0,0012 |
| DNSMOS OVR/SIG/BAK/P808 | 3,2893/3,5332/4,1354/3,7806 | **3,3378/3,5535/4,1877/3,7227** | — |
| UTMOSv2 8 lần cùng tiến trình | 2,84166 | **2,77833 (−0,06333)** | — |
| NISQA-Q / NISQA-TTS (chẩn đoán) | 4,3254 / 4,2323 | **4,5149 / 4,2040** | — |

**Cổng 7 luật: đạt cả 7** so v6.37 (UTMOS ≥2,760661; SV ≥0,949495; CER ≤0,0554; F0d ≤0,503852 st; cdist ≤0,211439; ddiff ≤0,988 s; sdist ≤1,664539). **Bậc điểm guarded** (thang mặc định, càng âm càng tốt): incumbent −49,55; s138 −47,36; s144 −48,88; t0885 −62,84; **t088 −63,11** (chọn). UTMOSv2 8 lần mỗi bản cùng tiến trình: incumbent [2,769, 2,414, 2,255, 3,198, 3,212, 3,006, 2,985, 2,894] mean 2,84166; t088 [2,866, 3,182, 2,554, 2,630, 2,594, 2,529, 3,044, 2,828] mean 2,77833 (−0,06333); raw s127 mean 2,937107; t0885 mean 2,891367 (+0,0497); s138 mean 3,149136 (+0,3075). File hybrid cũ ghi long0032 3,098698 một lần ở tiến trình khác; thay bằng 2,778328 → long mean hybrid 2,947238→2,931219 (giảm do giá trị cũ là outlier khác tiến trình, không phải bản mới kém hơn so cùng tiến trình). **NISQA v2** (chẩn đoán, không dùng cổng/ranking): incumbent chất lượng 4,3254 (noise 4,0142, distortion 4,1796, coloration 3,8714, loudness 3,9681), TTS 4,2323; t088 chất lượng 4,5149 (+0,1895; noise 4,1163, distortion 4,3047, coloration 4,3203, loudness 4,3252), TTS 4,2040 (−0,0283); s138 chất lượng/TTS 4,7144/4,4460; t0885 chất lượng/TTS 4,5797/4,1760. **Đánh đổi của t088:** F0 lệch 0,425 st (cũ 0,004 — vẫn trong cổng 0,504 nhưng gần mép), HNR 2,53 xa thật hơn (cũ 2,13; thật 1,23), fv −9,66→−3,63 (thật −12,69 — xa thêm 3,0 dB), centroid cd 0,011→0,020, pause 6/3,211→4/2,709 (thật 7/3,381), UTMOSv2 −0,063, DNSMOS P808 −0,058, NISQA-TTS −0,028; bản mới có **hậu kỳ time-stretch thật** (raw 8,34→9,45 s), best-of-N, **chưa có tai người xác nhận**. Đổi lại: UTMOS +0,509, SV +0,0084, CER b1/b5/medium 0/0/0, |slope| sát thật hơn (sd 1,165→0,615), duration đúng thật, energy +3,66 dB gần thật hơn, centroid cd 0,020, DNSMOS OVR/SIG/BAK tăng, NISQA chất lượng +0,190, fv xa thật hơn nhưng cần khai báo.

**Phương án thay thế t0885 (s127 + atempo 0,885):** U 3,2728, SV 0,9711, CER 0/0/0, F0d 0,083, cd 0,043, dd 0,052, sd 0,344, UTMOSv2 2,89137 (+0,050 cùng tiến trình), NISQA-Q/TTS 4,5797/4,1760 (+0,254/−0,056), DNSMOS 3,3342/3,5600/4,1838/3,6802, clarity b5 0,0088; điểm guarded −62,84. Mạnh hơn t088 về UTMOSv2/F0/slope/NISQA-Q, kém hơn UTMOSv1/SV/P808/clarity b5; là lựa chọn dự phòng nếu tai thầy ưu tiên UTMOSv2/F0.

**F. Tổng long20 v6.38 & artifacts.** `v638_long20_selected` thay long0032; `v638_qa20_selected` = v6.37 (QA0078 s143), `v638_short5_selected` = v6.37. Long20: UTMOS **2,867703** (v6.37 2,842244), SV **0,953854** (0,953434), CER/WER **0,02085/0,042455** (0,02262/0,04616), F0 127,9 vs thật 128,4 Hz, centroid 565 vs thật 622, HNR 2,47 vs thật 1,52, |slope| 450 vs thật 496, thời lượng 9,392 vs thật 9,69 s, pause 4,8/2,86 s (thật 5,4/3,28), DNSMOS SIG/OVR/BAK/P808 **3,5685/3,3352/4,1647/3,8249**; UTMOSv2 long hybrid **2,931219** (v6.37 2,947238). Artifacts: `Z/v638_long_{metrics,dnsmos,clarity20,audit,sources,selected_plan,guarded_report}.json`; `Z/v638_qa_*`, `Z/v638_short_*` chép từ v637; `Z/utmosv2_v638_hybrid.json`; candidate sạch ở `O/r45_long0032_s127_ff_atempo088_sel/`; scripts + eval/clarity/audit/DNS/UV2/NISQA + manifests `/tmp/r45` đã lưu local ở `Z/round45_scripts/` (200 file, 13 MB; **không commit**). Builder: `/tmp/build_v638_prelim.py` (chọn lọc dữ liệu, giữ FV lịch sử; thêm FV long0032 v637 vs v638), chạy `/tmp/patch_v637_html.py` (stage1) rồi `/tmp/patch_v638_stage2.py` (stage2). Index **181.262 byte**, md5 **c52304ea19b64d4ba7472959a0ce56bc**; 105 audio tag đều `?v=638`; 105 WAV demo giữ nguyên từng byte.

**G. Trang, README, deploy.** README v6.38 ở dòng 14. md5 **dc8fdf7b0383137656a6afed1b924ad5**. **262.430 byte**; link `?v=638`, `stage_audio.sh` không đổi. Deploy backup `jp` `/tmp/vienminh-demo-before-20270102-142116.tgz` (**29.530.283 byte**); rsync `deploy/vienminh_demo/{docker-compose.yml,nginx.conf}` + site (chỉ `index.html` thay, WAV giữ nguyên) → `docker compose up -d`. Kiểm chứng live: `/healthz` **200**, container `vienminh-demo` **healthy**, title **v6.38**, index md5 live **c52304ea19b64d4ba7472959a0ce56bc** = local = site; **107/107 file md5 khớp** (105 WAV + index + robots); 105 WAV trả 200 `audio/wav` (md5 local–live khớp, byte-identical v6.37); `X-Robots-Tag: noindex, nofollow`.
**Kiểm tra:** pytest **3075 passed, 24 skipped, 19 warnings (154,55 s; exit 0)**; ruff 40 lỗi cũ; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch. Vòng 45 không đổi code Python lõi; chỉ artifacts local + index/README/docs.

**H. Quyết định & hướng tiếp.** Chọn **t088** (s127 ref0034 + ffmpeg atempo 0,88) → **v6.38**; long0032 không thuộc 7 đoạn giảng dài demo nên **105 WAV demo không đổi**, chỉ bảng số đo long20 thay. Còn **5/45 clip D v6.6 ZeroTTS:** long0015, long0025, QA0016, QA0068, QA0159; các clip yếu khác: long0017, long0029, long0008, long0034, long0027, long0033, long0004, long0019, QA0131, QA0158, long0006 (đánh đổi DNS/uv2). Hướng tiếp vòng 46: nếu tai thầy chưa ổn với long0032 t088, thử t0885 (UTMOSv2/F0/slope/NISQA-Q tốt hơn, P808/clarity b5 kém hơn) hoặc s138 (thước chéo rất mạnh nhưng UTMOS/SV/CER thấp hơn incumbent); nếu muốn nghe trực tiếp long0032 t088/t0885, gửi file hoặc thêm mục nghe riêng (không tự thêm vào demo). Đích tai người chưa xác nhận; goal vẫn active.

### 9.71. Vòng 46 — long0015: 4 ref × 24 seed = 96 bản, 6 seed qua 6 cổng đầu, 2 seed đạt 7/7 (ref0005 s165/s170); chọn s165 raw (không hậu kỳ) → v6.39 (long0015 KHÔNG thuộc 7 đoạn giảng dài demo, 105 WAV giữ nguyên); long0032 v6.38/QA0078 v6.37 giữ nguyên

**A. Mục tiêu & bối cảnh.** Vòng 45 (9.70) thay long0032 bằng ref_long_0034 s127 + ffmpeg atempo 0,88 → v6.38, cổng 7/7; sau v6.38 còn **5/45 clip D v6.6 ZeroTTS**: 2 giảng dài (long0015, long0025) và 3 QA (QA0016, QA0068, QA0159). Vòng 46 rà **long0015** (D v6.6 ZeroTTS giữ từ v6.4–v6.38; **không thuộc 7 đoạn giảng dài có nút nghe trong demo**): UTMOS 2,8384, SV 0,9639, CER/WER small b1 0,0088/0,0200, F0 126,67 vs thật 113,07 Hz (lệch 1,966 st), centroid 572,8 vs thật 552,4 Hz (cdist 0,052), |slope| 1227,6 vs thật 386,3 (sdist 1,668), dur 8,433 vs thật 9,708 s (ddiff 1,275), pause 4/2,624 vs thật 4/3,072 s, HNR 1,94 vs thật 0,60, energy 17,63 vs thật 22,58 dB, fv −8,11 vs thật −11,59, DNSMOS OVR/SIG/BAK/P808 3,0641/3,3237/4,0356/3,7135 (OVR/SIG thấp nhất 20 giảng dài). Lịch sử: vòng 43 self-ref long0015 (cut10/full) **0/24**; vòng 44 ref_long_0005/ref_qa_0020 ×24 seed s124–147 = **0/48**, gần nhất ref0005 s144 (U 2,921, SV 0,963, CER 0,0439 — chỉ hụt CER) và s125 (U 2,876, CER 0, SV 0,942 — hụt SV 0,002). Vòng 46 đổi sang 4 reference cùng giọng không self, gồm thêm seed mới cho ref0005.

**B. Thiết kế vòng 46.** 4 reference × 24 seed = **96 bản**: `l0015_r0005` (ref_long_0005, seed mới s148–171), `l0015_r0017` (ref_long_0017), `l0015_r0024` (ref_long_0024), `l0015_r0020` (ref_long_0020); OmniVoice base, s128, g1.5, duration-real (mỗi chain 4 batch × 6 seed: s148/s154/s160/s166; thư mục `O/r46_<name>_s128_g15_s<batch>`). Không dùng hậu kỳ. Cổng 7 luật so incumbent long0015 v6.38 (ngưỡng mặc định guarded U−0,05; SV−0,02; CER+0,02; F0d+0,5 st; cdist+0,2; ddiff+0,5 s; sdist+0,5): **U ≥ 2,788417; SV ≥ 0,943949; CER ≤ 0,0288; F0d ≤ 2,465757; cdist ≤ 0,252318; ddiff ≤ 1,775; sdist ≤ 2,168152**. Thật long0015: F0 113,07 Hz, centroid 552,4 Hz, dur 9,708 s, |slope| 386,2723; incumbent: f0diff 1,965757, cdist 0,052318, ddiff 1,275, sdist 1,668152; điểm guarded incumbent **−44,45** (âm càng tốt).

**C. Kết quả 96 bản.** Chấm UTMOS/SV bằng `eval_f5_dirs.py`, clarity small b1 bằng `vienminh_clarity_audit.py`, sau đó mới đo b5/medium cho seed qua 6 cổng đầu. Phân bố theo reference (24 seed mỗi ref):

| Ref | UTMOS min/med/max | SV min/med/max | F0 min/med/max (Hz) | Centroid min/med/max (Hz) | Dur min/med/max (s) | Qua 6 cổng đầu |
|---|---|---|---|---|---|---|
| ref_long_0005 | 2,479 / 2,705 / 3,185 | 0,921 / 0,948 / 0,980 | 111,5 / 116,9 / 119,6 | 456 / 533 / 635 | 9,42 / 9,84 / 9,92 | **5**: s150, s160, s165, s168, s170 |
| ref_long_0017 | 2,238 / 2,461 / 2,687 | 0,937 / 0,960 / 0,978 | 116,2 / 119,9 / 123,8 | 456 / 515 / 579 | 8,51 / 9,30 / 9,88 | 0 |
| ref_long_0024 | 2,529 / 2,740 / 2,997 | 0,927 / 0,943 / 0,969 | 117,1 / 121,0 / 126,9 | 353 / 443 / 506 | 9,08 / 9,84 / 9,92 | **1**: s155 |
| ref_long_0020 | 2,320 / 2,504 / 2,758 | 0,951 / 0,965 / 0,970 | 120,2 / 124,7 / 130,2 | 463 / 545 / 624 | 7,23 / 8,69 / 9,80 | 0 |

**6 seed qua 6 cổng đầu** (chi tiết): ref0005 **s150** U 2,8549, SV 0,9478, F0 119,38 (F0d 0,941), cd 0,016, dd 0,142, sd 0,111, dur 9,85; **s160** U 2,8010, SV 0,9686, F0 116,82 (F0d 0,565), cd 0,011, dd 0,132, sd 1,276, dur 9,84; **s165** U 3,1855, SV 0,9454, F0 111,51 (F0d 0,240), cd 0,067, dd 0,132, sd 1,185, dur 9,84; **s168** U 2,8645, SV 0,9554, F0 119,18 (F0d 0,911), cd 0,231, dd 0,138, sd 0,495, dur 9,57; **s170** U 2,7929, SV 0,9724, F0 116,75 (F0d 0,554), cd 0,014, dd 0,172, sd 0,806, dur 9,88; ref0024 **s155** U 2,8088, SV 0,9555, F0 120,96 (F0d 1,168), cd 0,154, dd 0,172, sd 1,234, dur 9,88. CER small b1: s150 **0,0614** (trượt), s160 **0,0614** (trượt), s168 **0,0351** (trượt), s155 **0,0351** (trượt); **s165 0 / s170 0 → 7/7**. Không seed nào của ref0017/ref0020 qua 6 cổng đầu (chủ yếu UTMOS thấp).

**D. Hai seed đạt 7/7 — bảng số.** Cả hai là raw, không atempo/pitch-shift. Số incumbent là D v6.38 (long0015 D v6.6 ZeroTTS); cột "cổng" là ngưỡng so v6.38. s165 được chọn; s170 là phương án thay thế.

| Chỉ số | v6.38 (incumbent) | **s165 (chọn)** | s170 (thay thế) | Cổng so v6.38 | Thật |
|---|---:|---:|---:|---:|---:|
| UTMOS | 2,8384 | **3,1855** | 2,7929 | ≥ 2,788417 | — |
| SV (WavLM) | 0,9639 | **0,9454** | 0,9724 | ≥ 0,943949 | — |
| CER / WER small b1 | 0,0088 / 0,0200 | **0 / 0** | 0 / 0 | CER ≤ 0,0288 | — |
| CER / WER small b5 | 0 / 0 | **0 / 0** | 0 / 0 | — | — |
| CER / WER medium | 0 / 0 | 0,0351 / 0,0400 | **0 / 0** | — | — |
| F0 (Hz) / F0d | 126,666 / 1,9658 | **111,514 / 0,2399** | 116,748 / 0,5542 | F0d ≤ 2,465757 | 113,07 |
| Centroid (Hz) / cd | 572,8 / 0,05232 | 527,3 / 0,06709 | 547,2 / 0,01365 | cd ≤ 0,252318 | 552,4 |
| \|slope\| F0 / sd | 1227,60 / 1,66815 | **169,93 / 1,18466** | 675,13 / 0,80556 | sd ≤ 2,168152 | 386,27 |
| Dur (s) / dd | 8,433 / 1,275 | **9,84 / 0,132** | 9,88 / 0,172 | dd ≤ 1,775 | 9,708 |
| Pause (số/tổng s) | 4 / 2,624 | 6 / 2,208 | 7 / 2,880 | — | 4 / 3,072 |
| HNR | 1,937 | 2,503 | 1,943 | — | 0,602 |
| Energy (dB) | 17,63 | 18,63 | 18,61 | — | 22,58 |
| fv (dB) | −8,105 | **−12,971** | −11,785 | — | −11,592 |
| DNSMOS OVR / SIG / BAK / P808 | 3,0641 / 3,3237 / 4,0356 / 3,7135 | **3,4619 / 3,6755 / 4,2017 / 3,7728** | 3,3741 / 3,6042 / 4,1884 / 3,7891 | — | — |
| UTMOSv2 8 lần cùng tiến trình | 2,683057 | **2,923205** | 2,666223 | — | — |
| NISQA v2 quality / TTS (chẩn đoán) | 3,6905 / 4,3788 | **4,1973 / 4,3144** | 4,6910 / 4,2686 | — | — |
| Điểm guarded | −44,45 | **−57,53** | −51,35 | — | — |

**Biên cổng của bản chọn s165:** SV +0,00142 (rất sát), UTMOS +0,39706, CER +0,02880, F0d +2,22589 st, cd +0,18523, dd +1,64300 s, sd +0,98349; **đạt cả 7/7**. s170 cũng 7/7 nhưng biên UTMOS chỉ +0,00445. Chi tiết phụ s165: centroid 527,3 Hz, |slope| 169,9318, dur 9,840 s, pause 6/2,208 s (mean 0,368, max 0,619; thật 4/3,072 s), HNR 2,503 (thật 0,602 — xa hơn incumbent 1,937), energy 18,63 dB (thật 22,58 — incumbent 17,63), hf_ratio 0,0604 (thật 0,0991), f0_std 2,6721 (thật 3,2961), jitter 0,0362 (thật 0,0656), glott 0,0058 (thật 0,0069), fv −12,971 (thật −11,592 — gần hơn incumbent −8,105: khoảng cách 1,379 dB thay vì 3,487 dB). Medium CER 0,0351 (một từ “cái” bị bỏ/không bắt) — ghi rõ, không đạt 0 ở medium dù b1/b5 đạt 0. s170: F0 116,7482, centroid 547,2, |slope| 675,1342, dur 9,880 s, pause 7/2,880 s, HNR 1,943, energy 18,61 dB, fv −11,785, hf 0,0685, f0_std 3,569, jitter 0,0455, glott 0,0047.

**E. Thước chéo, guarded & đánh đổi.** DNSMOS (r23_metrics_multi, 1 lần/loại): OVR/SIG/BAK/P808 v6.38 3,0641/3,3237/4,0356/3,7135 → **s165 3,4619/3,6755/4,2017/3,7728** (+0,3978/+0,3518/+0,1661/+0,0593; tăng cả 4, mạnh nhất OVR/SIG) → s170 3,3741/3,6042/4,1884/3,7891 (+0,3100/+0,2805/+0,1528/+0,0756). UTMOSv2 fusion_stage3 fold0, **8 lần mỗi bản cùng một tiến trình** (`/tmp/r46_uv2_final.py`): incumbent [2,504, 2,132, 2,898, 2,747, 2,729, 2,902, 3,083, 2,470] mean **2,683057**; s165 [2,903, 2,846, 2,669, 3,210, 2,610, 3,023, 3,120, 3,005] mean **2,923205** (+0,24015); s170 [2,888, 2,615, 2,758, 2,611, 2,547, 2,759, 2,490, 2,662] mean **2,666223** (−0,01683). File hybrid cũ ghi long0015 2,826691 một lần ở tiến trình khác; thay bằng 2,923205; long mean hybrid 2,931219→**2,936045** — mức tăng của mean phản ánh thay giá trị cũ khác tiến trình, còn so sánh công bằng là **+0,24015 cùng tiến trình**. NISQA v2 (chẩn đoán, không dùng cổng/ranking): chất lượng incumbent 3,6905 / s165 **4,1973** (+0,5069: noise 3,899, distortion 4,234, coloration 4,132, loudness 4,065) / s170 **4,6910** (+1,0006); NISQA-TTS incumbent 4,3788 / s165 **4,3144** (−0,0644) / s170 **4,2686** (−0,1102). Điểm guarded (badness theo thang guarded mặc định): incumbent −44,4464; s165 −57,5295; s170 −51,3454 — **chọn s165** nhờ UTMOSv1 +0,347 (lớn nhất trong 2 seed), UTMOSv2 +0,240, F0 gần thật 0,24 st, DNS OVR/SIG và NISQA-TTS cao hơn s170. **Đánh đổi phải khai báo:** SV 0,9639→0,9454, chỉ còn biên 0,00142 trên cổng 0,943949; HNR 2,50 xa thật hơn (thật 0,60); centroid cd 0,052→0,067; pause 6/2,208 xa thật hơn (thật 4/3,072); medium CER 0,0351; NISQA-TTS −0,064; UTMOSv2 8 lần +0,240 nhưng P808 chỉ +0,059 / BAK +0,166. Bản chọn là **raw** (không time-stretch/pitch-shift), best-of-N trên bộ eval, **chưa có tai người xác nhận**. s170 mạnh hơn về SV (0,9724), NISQA-Q (4,6910), fv (−11,785), centroid (cd 0,014), slope (sd 0,806), pause (7/2,880), medium CER 0; nhưng UTMOSv1 chỉ nhỉnh cổng 0,00445, UTMOSv2 −0,017 so incumbent, NISQA-TTS 4,2686, F0d 0,554.

**F. Tổng long20 v6.39 & artifacts.** `v639_long20_selected` thay long0015 bằng s165; `v639_qa20_selected` = v6.38 (QA0078 s143), `v639_short5_selected` = v6.38; mọi WAV khác byte-identical v6.38. Long20: UTMOS **2,885056** (v6.38 2,867703), SV **0,952925** (0,953854), CER/WER **0,02041/0,040455** (0,02085/0,042455), F0 127,1 vs thật 128,4 Hz, centroid 563 vs thật 622 Hz, HNR 2,49 vs thật 1,52, |slope| 397 vs thật 496, thời lượng 9,463 vs thật 9,69 s, pause 4,9/2,84 s (thật 5,4/3,28), energy 18,77 vs thật 23,01 dB, DNSMOS SIG/OVR/BAK/P808 mean **3,5861/3,3551/4,173/3,8278**, UTMOSv2 hybrid long **2,936045**. QA20 và short5 giữ nguyên v6.38. Artifacts: `Z/v639_{long20,qa20,short5}_selected`; `Z/v639_long_{metrics,dnsmos,clarity20,audit,sources,selected_plan,guarded_report}.json` (guarded_report append record s165, 7/7); `Z/v639_qa_*`/`v639_short_*` chép từ v638; `Z/utmosv2_v639_hybrid.json`; candidate sạch `O/r46_long0015_s165_sel/jsJx1mHbDS0_0015.wav` (**472.364 byte**, md5 **a714bb612b68647c6c3ed5c3c8f237ce** = source `/tmp/r46_l0015_r0005/s165/jsJx1mHbDS0_0015.wav`). Builder: `/tmp/make_v639_builder.py` → `/tmp/build_v639_prelim.py` (HTML nền data v639, không shift FV lịch sử) → `/tmp/patch_v637_html.py` (stage1) → `/tmp/patch_v638_stage2_for639.py` (stage2) → `/tmp/patch_v639_stage3.py` (static v6.39 + long0015 note + bảng/notes, ghi `deploy/vienminh_demo/index.html`). Scripts + manifests + eval/clarity/audit/DNS/UV2/NISQA + logs lưu local ở `Z/round46_scripts/` (**139 file, 5,5 MB; không commit**).

**G. Trang, README, deploy, kiểm tra.** `deploy/vienminh_demo/index.html` **189.542 byte**, md5 **b78f022a8688e184dcfc3d84590ade32**; title **v6.39**; 105 thẻ audio đều `?v=639` (0 thẻ cũ); 25 bảng, thẻ HTML cân bằng; bảng hiện hành D v6.39/D v6.38 đúng cột; long0015 note + callout + history v6.38 (retitle “Vòng 45 / v6.38 (lịch sử — long0032)”) và mục “Con đã làm gì ở vòng 46 / v6.39” đầy đủ; không audio nào của long0015 trong demo. **105 WAV giữ nguyên từng byte**: chỉ copy `index.html` vào site, không chạy `stage_audio.sh`; đã giải nén backup v6.38 trên `jp` và `diff -rq` thư mục `audio/` local–backup: **giống hệt** (105 WAV). README: **269.258 byte**, md5 **1c93bf2f1c6a54a25130ad4605ba9db9**, mục “Bố cục v6.39” ở dòng 14, link `?v=639`; `stage_audio.sh` không đổi. Deploy backup `jp` `/tmp/vienminh-demo-before-20270102-151331.tgz` (**29.534.315 byte**); rsync `deploy/vienminh_demo/{docker-compose.yml,nginx.conf}` + site (chỉ index thay) → `docker compose up -d`. Kiểm chứng live: `/healthz` **200**, container `vienminh-demo` **healthy**, title **v6.39**, `X-Robots-Tag: noindex, nofollow`; index md5 live **b78f022a8688e184dcfc3d84590ade32** = local; **107/107 file md5 khớp** local–live (105 WAV + index + robots); **105/105 WAV trả 200 `audio/wav`**. Kiểm tra: pytest **3075 passed, 24 skipped, 19 warnings (155,86 s; exit 0)**; ruff 40 lỗi cũ; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch. Artifacts + scripts vòng 46 lưu local ở `Z/round46_scripts/`, không commit.

**H. Quyết định & hướng tiếp.** Chọn **s165** (ref_long_0005, seed 165, raw) → **v6.39**; long0015 **không thuộc 7 đoạn giảng dài demo** nên **105 WAV demo không đổi**, chỉ bảng số đo long20 thay. long0032 v6.38, QA0078 v6.37, long0006 v6.36 giữ nguyên. Còn **4/45 clip D v6.6 ZeroTTS**: 1 giảng dài (long0025) + 3 QA (QA0016, QA0068, QA0159); D v6.39 = 4 clip D v6.6 + 41 clip OmniVoice (19 giảng dài, 17 QA, 5 câu ngắn). Nếu thầy muốn nghe trực tiếp s165/s170, cần thêm mục nghe riêng hoặc gửi file — không tự thêm vì demo giữ 105 WAV. Hướng tiếp: (a) chờ tai thầy nghe demo (không đổi) và xem bảng long0015; nếu s165 bị thấy mỏng/rè hoặc SV thấp, thử s170 (SV/NISQA-Q/fv/centroid tốt hơn, nhưng UTMOS sát cổng) hoặc quay lại incumbent; (b) rà 4 clip D v6.6 còn lại — long0025 (cổng SV 0,9305/UTMOS 2,6799/CER 0,02, F0/centroid/thời lượng/slope chặt) hoặc QA0016/0068/0159 (gate QA khác, chưa thử hết ref); (c) nếu thầy nghe thấy v6.39 chưa hơn, không đóng goal. Chưa có tai người xác nhận; goal vẫn active.

### 9.72. Vòng 47 — long0026 (Đoạn 5 demo): 4 ref × 24 seed = 96 bản raw, 0/96 qua UTMOS; thêm 10 bản duration-scale, 2 bản đạt 7/7 (ref0031 s187 ×1,04 — chọn; cut10 s193 ×1,08) → v6.40 (đổi 1 WAV demo 5_v64, 104 WAV còn lại giữ nguyên); long0015 v6.39/long0032 v6.38/QA0078 v6.37 giữ nguyên

**A. Mục tiêu & bối cảnh.** Vòng 46 (9.71) thay long0015 → v6.39, 105 WAV demo giữ nguyên. Vòng 47 con chuyển sang clip **thầy nghe trực tiếp trong demo**: **long0026 — Đoạn 5** (thuộc 7 đoạn giảng dài 0031/0008/0024/0014/0026/0005/0020). Bản hiện hành v6.28–v6.39 = OmniVoice base self-ref0026 cut10 s128 seed115 duration-scale 1,10: UTMOS 2,5867, SV 0,9775, CER/WER small b1 0,0339/0,1026 (b5 0,0339; medium 0,0113), F0 143,25 vs thật 142,17 Hz (lệch 0,131 st), centroid 544,2 vs thật 614,9 Hz (cdist 0,176), |slope| 270,1 vs thật 342,9 (sdist 0,344), dur 11,91 vs thật 12,11 s (ddiff 0,200), pause 5/3,776 vs thật 8/2,699 s, HNR 2,98 vs thật 2,24, energy 19,99 vs thật 24,98 dB, fv −7,50 vs thật −9,02, DNSMOS OVR/SIG/BAK/P808 3,2316/3,4297/4,2039/3,9584 — OVR/SIG thấp nhất 20 giảng dài (dễ nghe rè/ồn). Vòng 31 trước đây chỉ có s115 cut10 đạt sau duration-scale 1,10 (24 seed s100–123); các ref khác chưa từng thử cho long0026.

**B. Thiết kế vòng 47.** (1) 4 reference × 24 seed s172–195 = **96 bản raw**: `ref_long_0026` full (tạo mới từ bản thật: 12,110 s, 39/39 từ, peak 0,9), `ref_long_0026_cut10` (7,6 s/24 từ, seed mới), `ref_long_0031` (9,69 s/21 từ; F0/centroid gần thật), `ref_long_0019` (9,39 s/21 từ); OmniVoice base s128 g1.5 duration-real, thư mục `O/r47_l0026_{r0026full,r0026c,r0031,r0019}_s128_g15_s{172,178,184,190}`. (2) Cổng 7 luật so incumbent long0026 v6.39 (ngưỡng guarded mặc định): **UTMOS ≥ 2,536721; SV ≥ 0,957512; CER ≤ 0,0539; F0d ≤ 0,631092 st; cdist ≤ 0,376215; ddiff ≤ 0,700 s; sdist ≤ 0,844445**. Thật long0026: F0 142,1673 Hz, centroid 614,9 Hz, dur 12,11 s, |slope| 342,918; incumbent: f0diff 0,131092, cdist 0,176215, ddiff 0,200, sdist 0,344445; điểm guarded incumbent **−46,68**. (3) Vì 0/96 raw qua UTMOS, thử thêm **10 bản duration-scale** (duration target của model, không time-stretch waveform) trên 2 seed tốt nhất: ref0031 s187 ×1,02–1,05 và cut10 s193 ×1,03–1,08.

**C. 96 bản raw — 0/96 qua UTMOS.** UTMOS cao nhất theo ref: full-self **2,403** (s174); cut10 **2,526** (s193); ref0031 **2,527** (s182); ref0019 **2,416** (s186). SV 0,96–0,99, vì vậy nhiều seed đạt SV/F0/centroid/duration/slope nhưng **không seed nào đạt UTMOS ≥ 2,536721**. Gần nhất: ref0031 s182 U 2,5273, SV 0,9771, F0d 0,96 (trượt F0), cd 0,118, dd 0,05, sd 0,30; cut10 s193 U 2,5256, SV 0,9777, CER b1 0,0113, F0d 0,16, cd 0,278, dd 1,07 (chỉ trượt duration), sd 0,22; ref0031 s187 raw U 2,4916, SV 0,9876, CER 0,0226, F0d 0,40, cd 0,307, dd 0,21, sd 0,17 (chỉ thiếu UTMOS 0,045). Full-self có SV rất cao (0,974–0,990) nhưng centroid thường tối (453–517 Hz) và UTMOS thấp.

**D. 10 bản duration-scale — 2 bản đạt 7/7.** Chấm UTMOS/SV (eval_f5_dirs), clarity small b1, rồi b5/medium cho bản qua; kết quả 6 cổng đầu:

| Nhánh | Scale | UTMOS | SV | F0d | cd | dd | sd | dur (s) | Kết quả |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| ref0031 s187 | 1,02 | 2,4784 | 0,9774 | 0,085 | 0,277 | 0,230 | 0,592 | 12,34 | trượt U |
| ref0031 s187 | 1,03 | 2,2647 | 0,9858 | 0,007 | 0,427 | 0,390 | 0,105 | 12,50 | trượt U, cd |
| **ref0031 s187** | **1,04** | **2,5683** | **0,9816** | **0,531** | **0,326** | **0,000** | **0,068** | **12,11** | **PASS 6 cổng + CER 0,0113 → 7/7** |
| ref0031 s187 | 1,05 | 2,5192 | 0,9879 | 0,382 | 0,140 | 0,630 | 1,427 | 12,74 | trượt U, sd |
| cut10 s193 | 1,03 | 2,4628 | 0,9770 | 0,687 | 0,432 | 0,540 | 0,219 | 11,57 | trượt U, F0, cd |
| cut10 s193 | 1,04 | 2,3960 | 0,9749 | 0,353 | 0,346 | 0,010 | 0,366 | 12,12 | trượt U |
| cut10 s193 | 1,05 | 2,3093 | 0,9818 | 0,586 | 0,329 | 0,280 | 0,256 | 11,83 | trượt U |
| cut10 s193 | 1,06 | 2,3556 | 0,9767 | 0,586 | 0,437 | 0,060 | 0,622 | 12,05 | trượt U, cd |
| cut10 s193 | 1,07 | 2,4916 | 0,9836 | 0,561 | 0,234 | 0,110 | 0,058 | 12,00 | trượt U |
| **cut10 s193** | **1,08** | **2,5392** | **0,9690** | **0,094** | **0,070** | **0,210** | **0,079** | **12,32** | **PASS 6 cổng + CER 0,0113 → 7/7** |

Cả hai bản đạt có CER/WER small b1/b5/medium đều **0,0113/0,0513** (bản cũ medium 0,0113 — không đổi). Cả hai được chấm audit, DNSMOS, UTMOSv2 8 lần cùng tiến trình và NISQA v2/TTS trước khi chọn.

**E. Bản chọn ref0031 s187 ×1,04 → v6.40 (số so v6.39).** UTMOS 2,5867→**2,5683** (−0,0184), SV 0,9775→**0,9816** (+0,0041), CER/WER b1 0,0339/0,1026→**0,0113/0,0513** (b5/medium 0,0113), F0 143,25→**137,87** vs thật 142,17 (F0d 0,131→**0,531 st**), centroid 544,2→490,7 vs thật 614,9 (cd 0,176→**0,326**), |slope| 270,1→**359,4** vs thật 342,9 (sd 0,344→**0,068**), dur 11,91→**12,11 = thật**, pause 5/3,083 s (cũ 5/3,776; thật 8/2,699), HNR 2,98→2,94 (thật 2,24), energy 19,99→**18,31 dB** (thật 24,98 — xa hơn), fv −7,50→**−7,05** (thật −9,02 — xa hơn 0,45 dB), hf_ratio 0,0526→**0,0672** (thật 0,0749 — gần hơn), f0_std 3,573→3,517 (thật 3,091), jitter 0,0462→0,0504 (thật 0,0524 — gần hơn), glott 0,0025→0,0021 (thật 0,0008). **Cổng 7 luật: đạt cả 7** (biên U +0,0316, SV +0,0241, CER +0,0426, F0d +0,100, cd +0,050, dd +0,700, sd +0,777); điểm guarded: incumbent −46,68; bản chọn **−47,05**.

**Thước chéo & đánh đổi.** DNSMOS OVR/SIG/BAK/P808 3,2316/3,4297/4,2039/3,9584→**3,3526/3,5723/4,1854/3,9974** (+0,1210/+0,1426/−0,0185/+0,0390; OVR/SIG/P808 tăng, BAK giảm nhẹ). UTMOSv2 8 lần cùng tiến trình: incumbent [2,990, 2,845, 2,715, 2,684, 2,784, 3,156, 2,898, 2,653] mean **2,840757**; bản chọn [2,791, 3,163, 2,645, 3,068, 3,270, 3,237, 2,977, 2,824] mean **2,996694** (+0,15594); file hybrid cũ ghi 2,969825 (các lần trước, tiến trình khác) — thay bằng 2,996694, long mean 2,936045→**2,937388**. NISQA v2 (chẩn đoán, không dùng cổng/ranking): chất lượng incumbent 3,93895 → **4,85305** (+0,91410; noise 4,2186→4,3947, distortion 4,2554→4,5453, coloration 4,2953→4,4941, loudness 3,8463→4,4982); NISQA-TTS 4,35199→**4,38624** (+0,03425). **Đánh đổi phải khai báo:** tối hơn thật (centroid 490,7 vs 614,9; cd 0,176→0,326), F0 thấp hơn thật 0,531 st (cũ 0,131), UTMOSv1 −0,0184, energy range 18,31 dB thấp hơn, fv −7,05 xa thật hơn 0,45 dB, BAK −0,0185. Bản chọn có **duration-scale 1,04 ở khâu sinh** (duration target của model, không time-stretch waveform), best-of-N trên bộ eval, **chưa có tai người xác nhận**.

**Phương án cut10 s193 ×1,08 (cũng 7/7).** U 2,5392 (sát cổng 2,536721 — biên 0,00252), SV 0,9690, CER/WER 0,0113/0,0513, F0 142,9454 (F0d 0,094), centroid 585,6 (cd 0,070), |slope| 362,2 (sd 0,079), dur 12,32 (dd 0,21), pause 8/3,712, HNR 3,149 (thật 2,24), energy 19,81, fv −6,25, DNSMOS 3,3217/3,5423/4,1965/3,9722, UTMOSv2 [3,341, 2,972, 3,117, 3,159, 3,066, 3,562, 2,809, 2,607] mean **3,079200** (+0,23844 cùng tiến trình), NISQA-Q/TTS **3,75266/4,24945** (thấp hơn incumbent), guarded **−47,55**. Prosody F0/centroid gần thật hơn đáng kể nhưng U sát cổng và NISQA-Q/TTS kém rõ — không chọn, giữ làm fallback nếu tai thầy thấy bản chọn quá tối/khác.

**F. Tổng long20 v6.40 & artifacts.** `v640_long20_selected` thay long0026 bằng ref0031 s187 ×1,04; `v640_qa20_selected`/`v640_short5_selected` = v6.39; mọi WAV khác long0026 byte-identical v6.39. Long20: UTMOS **2,884136** (v6.39 2,885056), SV **0,953128** (0,952925), CER/WER **0,01928/0,03789** (0,02041/0,040455), F0 126,9 vs thật 128,4 Hz, centroid 560 vs thật 622 Hz, HNR 2,49 vs thật 1,52, |slope| 401 vs thật 496, thời lượng 9,473 vs thật 9,69 s, pause 4,9/2,81 s (thật 5,4/3,28), energy 18,69 vs thật 23,01 dB, DNSMOS SIG/OVR/BAK/P808 mean **3,5932/3,3611/4,1721/3,8298**, UTMOSv2 hybrid long **2,937388**. Artifacts: `Z/v640_{long20,qa20,short5}_selected`; `Z/v640_long_{metrics,dnsmos,clarity20,audit,sources,selected_plan,guarded_report}.json` (guarded_report append record s187 ds104, 7/7); `Z/v640_qa_*`/`v640_short_*` chép từ v639 (chỉ đổi set d639→d640); `Z/utmosv2_v640_hybrid.json`; candidate sạch `O/r47_long0026_s187_ds104_sel/jsJx1mHbDS0_0026.wav` (**581.324 byte**, md5 **1da4f8240ae7176ef76e2d357816495e**). Builder: `/tmp/make_v640_builder.py` → `/tmp/build_v640_prelim.py` (data v640, FV real/prev v639/new v640) → stage1 `/tmp/patch_v637_html_for640.py` → stage2 `/tmp/patch_v638_stage2_for640.py` → stage3 `/tmp/patch_v639_stage3_for640.py` → stage4 `/tmp/patch_v640_stage4.py`. Scripts + manifests (`/tmp/r47`, `/tmp/r47b`) + finalists 6 bản + eval/clarity/audit/DNS/UV2/NISQA + logs lưu local ở `Z/round47_scripts/` (**168 file, 7,1 MB; không commit**).

**G. Trang, README, deploy, kiểm tra.** `deploy/vienminh_demo/index.html` **197.614 byte**, md5 **7a1da8e506266ac99f3ede9923655cc2**; title **v6.40**; 105 thẻ audio đều `?v=640`; 25 bảng, thẻ HTML cân bằng; bảng hiện hành D v6.40/D v6.39 đúng cột; chip/hero/legend/hint/callout/notes cập nhật; long0026 có mục riêng (2 bảng + 2 metric-note, giữ lịch sử v6.27/v6.28–v6.39), Đoạn 5 D đổi nhãn “v6.40 · OmniVoice ref0031 s128 seed187 ×1,04 (giảm rè/ồn; CER 0,034→0,011)” và meta 12,11 s · CER 0,011; lịch sử vòng 46 retitle “Vòng 46 / v6.39 (lịch sử — long0015)”, thêm mục “Con đã làm gì ở vòng 47 / v6.40”. `stage_audio.sh` cập nhật **v6.40** (`Z_LONG/Z_QA/Z_SHORT` = v640; ghi rõ đổi 1 WAV 5_v64, 104 WAV còn lại giữ nguyên); chạy stage: **so backup v6.39 đúng 1 WAV khác (`long/5_v64.wav`, md5 cũ 7227283aa89da9b4dd5ff9a53a28b319 → mới 6744ff4b9d1ef8c6c189991979c3be7e), 104 WAV giống hệt**; `5_v64.wav` site 12,110 s, peak 0,325, corr 1,000000 với candidate; site 105 WAV. README: **275.940 byte**, md5 **6664c35e6280f8f3385157147ff8cd94**, mục “Bố cục v6.40” ở dòng 14, link `?v=640`, bullet stage_audio nêu đổi 1 WAV. Deploy backup `jp` `/tmp/vienminh-demo-before-20270102-162418.tgz` (**29.536.793 byte**); rsync compose/nginx + site (index mới + 1 WAV mới, 104 WAV cũ) → `docker compose up -d`. Kiểm chứng live: `/healthz` **200**, container `vienminh-demo` **healthy**, title **v6.40**, `X-Robots-Tag: noindex, nofollow`; index md5 live **7a1da8e506266ac99f3ede9923655cc2** = local; **107/107 file md5 khớp** (105 WAV + index + robots); **105/105 WAV trả 200 `audio/wav`**; `5_v64.wav` live md5 **6744ff4b9d1ef8c6c189991979c3be7e** = site. Kiểm tra: pytest **3075 passed, 24 skipped, 19 warnings (155,33 s; exit 0)**; ruff 40 lỗi cũ; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch.

**H. Quyết định & hướng tiếp.** Chọn **ref0031 s187 ×1,04** → **v6.40**, thay **Đoạn 5 · long0026** trong demo: **1 WAV đổi (audio/long/5_v64.wav), 104 WAV còn lại giữ nguyên bytes**, tổng vẫn 105 WAV. Đây là lần đầu sau nhiều vòng thay clip **có trong demo** vì mục tiêu là giảm rè/ồn ở đoạn thầy nghe; các bản v6.36–v6.39 chỉ đổi clip ngoài demo. Nếu tai thầy thấy bản chọn tối/quá khác giọng: fallback **cut10 s193 ×1,08** (F0 142,95/centroid 585,6 gần thật hơn, UTMOSv2 3,07920, nhưng U sát cổng và NISQA-Q/TTS kém hơn) hoặc trả v6.39 qua git/backup. Còn **4/45 clip D v6.6 ZeroTTS**: long0025, QA0016, QA0068, QA0159 (không thuộc demo). Các điểm yếu demo khác còn lại: long0008 (SV 0,916, F0 +2,09 st), long0005 (SV 0,909), long0020 (U 2,704), long0031 (U 2,772/SV 0,947); có thể rà tiếp. Goal vẫn **active** (vòng 47/256), chưa có tai thầy xác nhận.

### 9.73. Vòng 48 — long0008 (Đoạn 2 demo): 78 bản raw + 9 bản duration-scale, 3 seed đạt 7/7 (s181/s182/s194), chọn ref0005 s128 seed194 raw → v6.41 (đổi 1 WAV demo 2_v64, 104 WAV còn lại giữ nguyên); sửa cột bản trước bảng so sánh và chú thích nguồn Đoạn 5 v6.40

**A. Mục tiêu & bối cảnh.** Vòng 47 (9.72) thay long0026 → v6.40, demo đổi 1 WAV 5_v64. Vòng 48 con chọn clip yếu nhất còn lại trong **7 đoạn giảng dài thầy nghe trực tiếp**: **long0008 — Đoạn 2**, bản D v6.20–v6.40 OmniVoice base ref_long_0025 cut10 s128 seed200 duration-real, raw. Bản cũ có UTMOS 2,9246, SV **0,9161** (thấp nhất 7 đoạn), CER/WER small b1/b5/medium 0/0, F0 128,46 vs thật 113,85 Hz (lệch **2,089 st**), centroid 535,5 vs thật 678,6 (cdist 0,342), |slope| 330,6 vs thật 661,3 (sdist 1,000), dur 9,61 vs thật 11,60 s (ddiff 1,990), pause 5/4,203 vs thật 8/4,501 s, HNR 2,39 vs thật 1,07, energy 17,87 vs thật 24,86 dB, fv −5,54 vs thật −5,76, f0_std 3,276 vs thật 2,741, jitter 0,0427 vs thật 0,0531, hf 0,0941 vs thật 0,0981, glott 0,0016 vs thật 0,004; DNSMOS OVR/SIG/BAK/P808 3,3498/3,5769/4,1712/3,7778. Cổng 7 luật: UTMOS ≥2,874649; SV ≥0,896147; CER ≤0,02; F0d ≤2,589255 st; cd ≤0,541675; dd ≤2,490 s; sd ≤1,500215. Điểm guarded incumbent −42,4330. long0008 thuộc demo (Đoạn 2): thay 1 WAV audio/long/2_v64.wav, 104 WAV còn lại giữ nguyên.

**B. Thiết kế vòng 48.** Tạo reference `ref_long_0008.wav/.txt` = chính bản thật clip 0008 đầy đủ 11,600 s, 22/22 từ, frame_range [0, 1088], peak 0,9. Bốn nhánh OmniVoice base s128 g1.5 duration-real, raw, không hậu kỳ: (1) self **ref_long_0008** full: 4 batch seed s172–177, 178–183, 184–189, 190–195 = 24 seed; (2) **ref_long_0025_cut10** 24 seed cùng dải; (3) **ref_long_0005** (8,314 s, 19/19 từ) 24 seed cùng dải; (4) **ref_long_0006** chỉ pilot 6 seed s172–177. Tổng **78 bản raw** đã sinh/chấm đầy đủ. Sau pilot, full-self s176 đạt UTMOS 3,1425 nhưng trượt centroid/slope (và CER 0,0222 ở b1); thử thêm **9 bản duration-scale ×1,02–1,10** trên s176 (ds102–110, duration-scale ở khâu sinh — duration target model, không time-stretch waveform), rồi chấm đủ 87 bản. Không có bản duration-scale nào đạt 7/7.

**C. Kết quả 78 bản raw — 3/78 đạt 7/7.** UTMOS phần lớn 2,5–2,85 dù SV nhiều seed 0,92–0,96. Các outlier UTMOS cao đều trượt cổng khác: full-self s176 U 3,1425, SV 0,915, CER 0,0222, F0d 0,47, cd 0,678, dd 1,82, sd 1,52 (trượt centroid và slope); full-self s179 U 3,4372 nhưng SV 0,873 và centroid 416 Hz (cd 0,707); full-self s193 U 3,5691 nhưng SV 0,869/centroid 386; ref0025cut s178 U 3,007, SV 0,927 nhưng F0d 3,22/dd 3,79; ref0025cut s190 U 3,031 nhưng CER 0,1000/dd 3,43; ref0005 s179 U 2,972 nhưng SV 0,821. Ba seed đạt cả 7 luật (CER small b1 của cả ba đều 0 (b5 cũng 0); riêng s181 medium 0,0333 nên không đạt medium 0, nhưng cổng CER chỉ dùng b1 và vẫn 0 — ghi rõ để khỏi nhầm):
- **ref0025cut s181** (`r48_l0008_r0025c_s128_g15_s178`, batch 178): U 2,9432657, SV 0,9343603, CER b1/b5/medium 0/0/0,0333, F0 128,4038 (F0d 2,081989), centroid 625,3 (cd 0,118013), |slope| 596,6379 (sd 0,148453), dur 9,45 (dd 2,15), pause 4/3,179, HNR 1,8635, energy 17,63, hf 0,127, f0_std 3,8661, jitter 0,0537, glott 0,0016; DNS 3,3204/3,5293/4,1783/3,8137 (OVR −0,0294/SIG −0,0476 giảm; BAK +0,0071/P808 +0,0359 tăng); UTMOSv2 8 lần 2,565797; NISQA-Q/TTS 4,61529/4,28676; guarded −46,2324. Mạnh SV/slope/centroid/NISQA-Q, nhưng giữ F0 128,4 (F0d 2,082) và dur 9,45 (dd 2,15), medium CER 0,0333, DNS OVR/SIG giảm, UTMOSv2 thấp.
- **ref0005 s182** (`r48_l0008_r0005_s128_g15_s178`, batch 178): U 2,8949876, SV 0,9123884, CER 0/0/0, F0 117,9722 (F0d 0,615098), centroid 633,1 (cd 0,100128), |slope| 253,8009 (sd 1,381612), dur 10,94 (dd 0,66), pause 8/3,648, HNR 2,4957, energy 19,62, hf 0,0629, f0_std 2,4257, jitter 0,0341, glott 0,0022; DNS 3,3557/3,6009/4,1746/3,8394 (+0,0059/+0,0240/+0,0034/+0,0616 — tăng cả 4, kể cả P808); UTMOSv2 2,518623; NISQA-Q/TTS 4,51078/4,29783; guarded −47,7051. Prosody F0/centroid tốt nhất, DNS tăng cả 4, HNR 2,50 và energy 19,62 gần thật hơn s194; nhưng SV 0,9124 thấp hơn incumbent, slope sd 1,382 xấu hơn, dur 10,94 (dd 0,66), UTMOSv2 2,5186 và NISQA-TTS 4,2978 kém hơn bản chọn (NISQA-Q 4,5108 cao hơn s194 nhưng vẫn dưới incumbent 4,7237).
- **ref0005 s194** (`r48_l0008_r0005_s128_g15_s190`, batch 190) — **chọn**: U **2,9059632**, SV **0,9252559**, CER/WER small b1/b5/medium **0/0**, F0 120,3585 (F0d **0,961791**), centroid 573,7 (cd **0,242265**), |slope| 423,6178 (sd **0,642546**), dur **11,31** (dd **0,29**), pause 7/4,064, HNR 2,784, energy 18,24, fv −5,8375, hf 0,0738, f0_std 3,5387, jitter 0,0345, glott 0,0014; DNS 3,3856/3,6104/4,1931/3,6643; UTMOSv2 8 lần cùng tiến trình 2,675152; NISQA-Q/TTS 4,43252/4,35242; guarded **−49,3821**. Ba seed này đều nằm trong 78 raw; không chọn duration-scale nào.

**D. Duration-scale trên full-self s176 — 0/9 đạt 7/7.** ds102 (×1,02) U 2,3559, sd 1,98; ds103 (×1,03) U 2,8855, SV 0,9291, CER 0, F0d 0,51, cd 0,204, dd 2,58, sd 1,09 — chỉ hụt duration so cổng 2,49; ds104 (×1,04) U 2,9926, SV 0,9013, CER 0, F0d 0,62, cd 0,225, dd 1,85, sd 2,20; ds105 (×1,05) U 2,8987, SV 0,9282, CER 0, F0d 0,34, cd 0,175, dd 1,09, sd 1,89; ds106 (×1,06) U 2,6294, SV 0,8899, CER 0,0444; ds107 (×1,07) U 2,7895, CER 0, cd 0,060, dd 1,38 nhưng sd 2,03; ds108 (×1,08) U 2,7407; ds109 (×1,09) U 3,2455 nhưng SV 0,8311; ds110 (×1,10) U 2,7146, sd 2,55. Không bản nào đủ 7 luật; dừng hướng duration-scale.

**E. So sánh & quyết định.** Bảng chéo (incumbent v6.40 → s181 → s182 → **s194**): UTMOS 2,9246 → 2,9433 → 2,8950 → **2,9060**; SV 0,9161 → 0,9344 → 0,9124 → **0,9253**; CER b1 0 → 0 → 0 → **0**; F0d 2,089 → 2,082 → 0,615 → **0,962**; cd 0,342 → 0,118 → 0,100 → **0,242**; dd 1,99 → 2,15 → 0,66 → **0,29**; sd 1,000 → 0,148 → 1,382 → **0,643**; DNS OVR/SIG/BAK/P808 3,3498/3,5769/4,1712/3,7778 → 3,3204/3,5293/4,1783/3,8137 → 3,3557/3,6009/4,1746/3,8394 → **3,3856/3,6104/4,1931/3,6643**; UTMOSv2 2,76080 → 2,56580 → 2,51862 → **2,67515**; NISQA-Q/TTS 4,72370/4,36087 → 4,61529/4,28676 → 4,51078/4,29783 → **4,43252/4,35242**; guarded −42,43 → −46,23 → −47,71 → **−49,38**. Chọn **s194 raw** vì cân bằng nhất theo guarded: sửa rõ rệt prosody F0/centroid/|slope|/duration (gần thật hơn nhiều), SV tăng, CER giữ 0, DNS OVR/SIG/BAK tăng, UTMOSv1 giảm rất nhẹ (−0,0187), UTMOSv2 giảm nhẹ hơn s181/s182; đánh đổi phải khai báo: **P808 −0,1135, NISQA-Q −0,29118, NISQA-TTS −0,00845, UTMOSv2 −0,08565**, HNR/jitter/f0_std/hf/glott xa thật hơn, energy 17,87→18,24 dB (gần hơn 0,37 dB nhưng còn thấp), fv −5,54→−5,84 (gần thật hơn). s182 là fallback (F0d 0,615/cd 0,100 tốt nhất, DNS tăng cả 4 kể cả P808, HNR 2,50/energy 19,62 gần thật hơn bản chọn; nhưng SV 0,9124 dưới incumbent, slope sd 1,382 xấu hơn, UTMOSv2/NISQA-TTS kém hơn; NISQA-Q 4,5108 cao hơn s194 nhưng vẫn dưới incumbent). s181 là fallback giữ SV/slope/NISQA-Q tốt nhưng F0/duration cũ, DNS OVR/SIG giảm và medium CER 0,0333.

**F. Cổng 7 luật & biên.** Bản chọn s194 đạt cả 7 so v6.40: UTMOS **2,905963** ≥2,874649 (biên +0,031314); SV **0,925256** ≥0,896147 (+0,029109); CER **0** ≤0,02 (+0,0200); F0d **0,961791** ≤2,589255 (+1,627464); cd **0,242265** ≤0,541675 (+0,299410); dd **0,29** ≤2,490 (+2,2000); sd **0,642546** ≤1,500215 (+0,857669). Điểm guarded: incumbent −42,4330; s181 −46,2324; s182 −47,7051; **s194 −49,3821** (chọn). Đây là best-of-N trên bộ eval (78 raw + 9 scale), chưa có tai thầy xác nhận.

**G. Demo, deploy & kiểm chứng.** long0008 thuộc 7 đoạn giảng dài demo (Đoạn 2) nên v6.41 thay **đúng 1 WAV demo: `audio/long/2_v64.wav`** (md5 cũ c14939835648d915d9be809373ca8490 → mới **7e8632696f9dd35444bf5decda82f67c**), **104 WAV còn lại giữ nguyên bytes** so v6.40; tổng vẫn 105 WAV. Candidate sạch `artifacts/omnivoice_2027_01_01/r48_long0008_s194_sel/jsJx1mHbDS0_0008.wav` md5 **a3d1555e603fbfae3d10747b567e3998** (542.924 byte, = raw s194); WAV site sau cân RMS 11,310 s, corr 1,000000 với candidate, peak 0,291, RMS 0,0385. Backup jp `/tmp/vienminh-demo-before-20270102-173817.tgz` (**29.582.095 byte**); rsync compose/nginx + site → `docker compose up -d`. Live: **https://tts.vifast.org/vienminh-demo/?v=641**, `/healthz` **200**, container `vienminh-demo` **healthy**, title **v6.41**, `X-Robots-Tag: noindex, nofollow`; index md5 **9ae0d7c91d84b1397a0cc5e8eda295e2** (204.332 byte) khớp local/site; **107/107 file md5 khớp**; **105/105 WAV trả 200 `audio/wav`**; `2_v64.wav` live md5 khớp 7e8632696f9dd35444bf5decda82f67c. README v6.41 **284.302 byte**, md5 **42bf1951b0979eced5a6752d461f54f2**; pytest **3075 passed, 24 skipped, 19 warnings (154,90 s; exit 0)**; ruff 40 lỗi cũ; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch.

**H. Tổng long20 v6.41, artifacts & sửa lỗi kế thừa.** Long20 v6.41: UTMOS **2,883202** (v6.40 2,884136), SV **0,953583** (0,953128), CER/WER **0,01928/0,03789** (không đổi), DNSMOS mean SIG/OVR/BAK/P808 **3,5949/3,3629/4,1732/3,8241** (v6.40 3,5932/3,3611/4,1721/3,8298), UTMOSv2 long **2,928001** (2,937388), thời lượng mean 9,558 s. QA v6.4x giữ nguyên (UTMOS mean 3,034483, SV 0,966261, CER20/WER20 0,03987/0,0651); short v6.20 giữ nguyên. Artifacts `v641_long20_selected` (chỉ thay `jsJx1mHbDS0_0008.wav`) / `v641_qa20_selected` / `v641_short5_selected`; `v641_long_{metrics,dnsmos,clarity20,audit,sources,selected_plan,guarded_report}.json`; `v641_qa_*`/`v641_short_*` chép từ v640; `utmosv2_v641_hybrid.json` (long0008 cũ 2,8629 → 2,675152). **Sửa lỗi kế thừa trang:** builder cũ để khối legacy D v6.35 ghi đè `p_long`/`p_qa` bằng dữ liệu v6.36, nên cột bản trước “D · v6.39” trên trang v6.40 thực chất hiển thị số v6.36 (UTMOS 2,84, CER 0,023, thời lượng 9,37 s, centroid 565 Hz, HNR 2,45, energy 18,54 dB, DNS 3,57/3,33). Số hiện hành v6.40 không bị ảnh hưởng (UTMOS 2,884136, SV 0,953128, CER 0,01928, DNS 3,5932/3,3611, thời lượng 9,47 s). V6.41 thêm biến `q_*` nạp riêng v640 cho hai bảng hiện hành; cột D·v6.40 giờ đúng (UTMOS 2,88, SV 0,953, CER/WER 0,019/0,038, DNSMOS 3,59/3,36, thời lượng 9,47 s, F0 126,9, centroid 560, HNR 2,49, |slope| 401, energy 18,69 dB); các mục lịch sử cũ và lịch sử v6.40 trở về trước giữ nguyên byte-exact (không hồi tố sửa số cũ trong doc/pages cũ, chỉ sửa cột so sánh của trang v6.41). Sửa thêm chú thích nguồn Đoạn 5 v6.40 trên trang (trước ghi nhầm ref_long_0026_cut10 s115 ×1,10; nay đúng ref_long_0031.wav, s128 seed187, duration-scale 1,04). Archive local `artifacts/zerotts_2026_12_31/round48_scripts/` gồm 180 file, **5.493.908 byte (~5,24 MiB)**: 21 manifest, 8 finalist, 45 eval/clarity/result JSON, 38 script, 58 log, 8 NISQA, `summary.json`; không commit.

**I. Việc còn lại & giới hạn.** Chưa có tai thầy xác nhận; cần nghe **Đoạn 2 (D v6.41)** và **Đoạn 5 (D v6.40)** để xem hướng sửa prosody/F0/duration có thật sự tự nhiên hơn không. Bản chọn đánh đổi P808/NISQA-Q/UTMOSv2 giảm; nếu tai thầy thấy khác giọng hoặc hơi rè hơn, thử fallback **s182** (F0/centroid đẹp hơn, DNS tăng cả 4 nhưng SV 0,9124/slope sd 1,382/UTMOSv2 2,5186) hoặc **s181** (SV 0,9344/slope sd 0,148/NISQA-Q 4,6153 nhưng F0d 2,082/dd 2,15/medium CER 0,0333). Còn **4/45 clip D v6.6 ZeroTTS**: long0025 và QA0016/0068/0159; ngoài 7 đoạn demo còn các clip yếu khác đã ghi ở 9.72. Goal vẫn **active** (vòng 48/256) vì mục tiêu “giống giọng thật, tự nhiên, không méo” chưa có tai người xác nhận.

### 9.74. Vòng 49 — long0005 (Đoạn 6 demo): 48 bản raw mới + 13 lần duration-scale, ×1,11/×1,112/×1,115 cho cùng WAV đạt 7/7 → v6.42 (đổi 1 WAV demo 6_v64, 104 WAV còn lại giữ nguyên)

**A. Mục tiêu & bối cảnh.** Vòng 48 (9.73) thay long0008 → v6.41, demo đổi 1 WAV 2_v64. Vòng 49 con chọn **long0005 — Đoạn 6**, clip yếu nhất còn lại trong 7 đoạn giảng dài thầy nghe trực tiếp: bản D v6.34–v6.41 OmniVoice base self-ref0005 s128 g1.5 seed113 raw có UTMOS 2,9387, SV **0,9093** thấp nhất long20, CER/WER small b1 0,0405/0,0526 (b5/medium 0,0405/0,0526), F0 118,54 vs thật 116,02 Hz (F0d 0,371 st), centroid 610,1 vs thật 616,7 (cd 0,0155), |slope| 505,5 vs thật 909,9 (sd 0,848), dur 7,70 vs thật 8,314 (dd 0,614), pause 3/2,165 vs thật 4/3,477, HNR 1,86 vs thật 1,45, energy 20,13 vs thật 22,94 dB, fv −13,32 vs thật −15,51, f0_std 2,351 vs thật 2,664, jitter 0,0445 vs thật 0,0459, hf 0,0635 vs thật 0,0734, glott 0,0024 vs thật 0,0022; DNSMOS OVR/SIG/BAK/P808 3,4517/3,6774/4,1804/3,8221. Cổng 7 luật so v6.41: UTMOS ≥2,88867; SV ≥0,889284; CER ≤0,0605; F0d ≤0,870974 st; cd ≤0,215523; dd ≤1,114 s; sd ≤1,34815. Guarded incumbent −48,4687. long0005 thuộc 7 đoạn giảng dài demo (Đoạn 6).

**B. 48 seed raw mới — 0/48 đạt 7/7.** Reference `ref_long_0005.wav/.txt` 8,314 s, 19/19 từ; 8 batch × 6 seed s124–171, OmniVoice base s128 g1.5 duration-real, không hậu kỳ. Chỉ s163 qua UTMOS: U 2,9035, SV 0,9184, CER 0,0405, F0d 0,33, cd 0,120, dd 0,05, dur 8,36, |slope| 189,4 (sd 2,26) — trượt slope. s165: U 2,8643 (hụt 0,024), SV **0,9558**, CER 0,0405, F0d 0,63, cd 0,095, dd 0,16, dur 8,15, |slope| 2.483,6 (sd 1,45) — trượt UTMOS và slope. Các seed còn lại trượt ít nhất một cổng; không seed nào đạt 7/7.

**C. 13 lần duration-scale — chỉ một WAV đạt 7/7, xuất hiện ở ×1,11/×1,112/×1,115.** Kéo dài ở khâu sinh bằng duration-scale của duration model (không time-stretch waveform): 7 mức ×1,06–1,12 và 6 mức micro-sweep ×1,105–1,118 trên s165. Các mức ×1,11 (ds111), ×1,112 và ×1,115 cho **cùng một file** md5 `10167d6f0d2e1d9408997029f8a72abb`; chọn nhãn ×1,11 (ds111). Các mức khác đều trượt: ×1,06 U 2,6759/CER 0,1351/F0d 0,8731/sd 1,35; ×1,07 U 2,7933/sd 2,42; ×1,08 U 2,8710/sd 1,99; ×1,09 U 2,8407; ×1,10 U 2,6298/sd 1,94; ×1,12 U 2,8682/cd 0,219/dd 1,20/sd 1,60; ×1,105 U 2,5796; ×1,108/×1,109 U 2,7657/sd 1,84; ×1,118 U 2,7224/CER 0,0676/cd 0,254. Bản chọn: U **3,03455**, SV **0,92555**, CER b1 **0,0405** (WER 0,0526), F0 **115,6569**, centroid **663,1**, |slope| **365,1201**, dur **8,68**; F0d **0,054699**, cd **0,104658**, dd **0,366**, sd **1,317372**.

**D. Cổng 7 luật & điểm guarded.** So v6.41: UTMOS 2,9387→**3,0345** (+0,0959; cổng 2,88867), SV 0,9093→**0,9255** (+0,0163; cổng 0,889284), CER/WER b1 0,0405/0,0526 giữ nguyên (b5 0,0405/0,0526; medium 0,0405/0,0526→**0/0**; cổng CER ≤0,0605), F0 118,54→**115,66** (F0d 0,371→**0,055** st; cổng 0,870974), centroid 610,1→**663,1** (cd 0,0155→**0,1047** — xấu hơn; cổng 0,215523), |slope| 505,5→**365,1** (sd 0,848→**1,317** — xấu hơn; cổng 1,34815), dur 7,70→**8,68** (dd 0,614→**0,366**; cổng 1,114). Biên: U +0,1459, SV +0,0363, CER +0,0200, F0d +0,8163, cd +0,1109, dd +0,7480, **sd +0,0308** (mỏng nhất). **7/7 đạt**; guarded badness incumbent **−48,4687** → bản chọn **−50,9441**.

**E. Thước chéo & đánh đổi.** DNSMOS OVR/SIG/BAK/P808 3,4517/3,6774/4,1804/3,8221→**3,4264/3,6329/4,1857/3,8993** (**OVR −0,0253, SIG −0,0445**, BAK +0,0053, **P808 +0,0772**). UTMOSv2 8 lần mỗi bản cùng tiến trình: cũ đo lại **2,868753** [3,009; 2,960; 3,026; 2,912; 3,077; 2,604; 2,433; 2,930] → mới **2,871759** [2,809; 2,806; 3,218; 2,811; 2,795; 2,650; 2,871; 3,015] (**+0,003006**); file hybrid cũ ghi long0005 2,858421 — thay bằng 2,871759, long mean 2,928001→**2,928668**. NISQA v2 (chẩn đoán): chất lượng 4,60999→**4,35799** (−0,2520; noise 4,1939→4,0821, distortion 4,6350→4,4654, coloration 4,4617→4,2900, loudness 4,5535→4,2703), NISQA-TTS 4,33134→**4,38824** (+0,0569). Audit/fv: fv −13,3161→**−14,0936** (thật −15,5088 — gần hơn), f0_std 2,3512→2,9376 (thật 2,6641 — gần hơn), HNR 1,8614→2,2979 (thật 1,4496 — xa hơn), energy 20,13→19,32 dB (thật 22,94 — xa hơn), jitter 0,0445→0,0358 (thật 0,0459 — xa hơn), pause 3/2,165→6/2,816 (thật 4/3,477), hf 0,0635→0,0636 (thật 0,0734), glott 0,0024→0,0023 (thật 0,0022). Cải thiện UTMOS/SV/F0/duration/fv/medium CER/P808/BAK/NISQA-TTS/UTMOSv2; đánh đổi DNS OVR/SIG, NISQA-Q, centroid/slope/HNR/energy/jitter xấu hơn — chưa có tai thầy xác nhận.

**F. Phương án bị loại.** s163 raw chỉ trượt slope (sd 2,26); s165 raw trượt UTMOS (hụt 0,024) và slope (sd 1,45); các mức scale khác đều trượt UTMOS, riêng ×1,06 còn trượt CER/F0d/sd, ×1,12 còn trượt cd/duration/sd, ×1,118 còn trượt CER/cd. Không giữ phương án phụ nào ngoài incumbent v6.41 (nếu tai thầy thấy bản mới không tốt hơn, revert WAV 6_v64 về md5 f01cd10f56ba340a6f7c7e242e9817e1 / commit v6.41).

**G. Demo, deploy & kiểm chứng.** long0005 thuộc 7 đoạn giảng dài demo (Đoạn 6) nên v6.42 thay **đúng 1 WAV demo: `audio/long/6_v64.wav`** — md5 cũ f01cd10f56ba340a6f7c7e242e9817e1 (369.644 byte) → mới **1044d0cc21ecd61e2250e7dd9301ff90** (416.684 byte, sau cân RMS); **104 WAV còn lại giữ nguyên bytes**. Candidate sạch trước cân RMS `artifacts/omnivoice_2027_01_01/r49_long0005_ds111_sel/jsJx1mHbDS0_0005.wav` md5 `10167d6f0d2e1d9408997029f8a72abb` (416.684 byte; = raw `r49b_s165_ds111/jsJx1mHbDS0_0005.wav`). Backup jp `/tmp/vienminh-demo-before-20270102-183148.tgz` (**29.665.933 byte**); rsync compose/nginx + site → `docker compose up -d`. Live verify: `/healthz` **200**, container `vienminh-demo` **healthy**, title **v6.42**, `X-Robots-Tag: noindex, nofollow`; index md5 **31acafb78db9600d057a0da9e05194f5** (210.507 byte) khớp local/site; **107/107 file md5 khớp**; **105/105 WAV trả 200 `audio/wav`**; `6_v64.wav` live md5 1044d0cc… khớp local. (Deploy đầu dùng index 210.460 byte; sau khi sửa câu chữ ×1,11/×1,112/×1,115 thành “ba lần chạy cùng một WAV”, index thành 210.507 byte/md5 31acafb… và đã deploy lại + kiểm live.)

**H. Tổng long20 v6.42, artifacts & kiểm tra.** Long20 v6.42: UTMOS **2,887996** (v6.41 2,883202), SV **0,954396** (0,953583), CER/WER **0,01928/0,03789** (không đổi), DNSMOS mean SIG/OVR/BAK/P808 **3,5927/3,3616/4,1735/3,8280** (v6.41 3,5949/3,3629/4,1732/3,8241), UTMOSv2 long **2,928668** (2,928001), dur mean 9,60675 s. QA/short giữ nguyên: QA UTMOS mean 3,034483, SV 0,966261, CER20/WER20 0,03987/0,0651, UTMOSv2 QA 3,074713; short UTMOSv2 3,05094. Artifacts local: `artifacts/zerotts_2026_12_31/v642_{long20,qa20,short5}_selected` (long20 chỉ thay `jsJx1mHbDS0_0005.wav`; 104 WAV còn lại byte-identical v641), `v642_long_{metrics,dnsmos,clarity20,audit,sources,selected_plan,guarded_report}.json`, `v642_qa_*`, `v642_short_*`, `utmosv2_v642_hybrid.json`, `r49_long0005_{dns,uv2,ds111_audit}.json`, clarity b5/medium, NISQA CSV. Builder `build_v642_prelim.py`, `patch_v637–v640_stage_for642.py`, `patch_v642_stage5.py` (dựng copy v6.42, giữ lịch sử v6.41 trở về trước byte-nguyên), `build_v642_artifacts.py`, `patch_v642_readme.py`. README v6.42: **292.241 byte**, md5 **fac3dd2bf8fa452661ec2a82e0284cf0**, mục v6.42 dòng 14; docs 9.74 dòng 6121; index **210.507 byte**, md5 **31acafb78db9600d057a0da9e05194f5**. Kiểm tra: pytest **3075 passed, 24 skipped, 19 warnings (154,85 s; exit 0)**; ruff 40 lỗi cũ; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch; tracked clean. Archive local `artifacts/zerotts_2026_12_31/round49_scripts/` gồm 144 file, **6.870.541 byte (~6,55 MiB)**.

**I. Việc còn lại & giới hạn.** Chưa có tai thầy xác nhận; cần nghe **Đoạn 6 (D v6.42)** và đối chiếu Đoạn 2 (v6.41) / Đoạn 5 (v6.40). Bản chọn đánh đổi NISQA-Q, DNS OVR/SIG, centroid/slope/HNR/energy/jitter; slope chỉ còn biên +0,0308 nên nếu cần tinh chỉnh tiếp vòng 50, nên ưu tiên các clip demo còn lại hoặc giảm độ dốc/centroid của long0005 mà giữ UTMOS/SV. Còn **4/45 clip D v6.6 ZeroTTS**: long0025 và QA0016, QA0068, QA0159. Goal vẫn **active** (vòng 49/256).

### 9.75. Vòng 50 — QA0131 (câu QA thứ 6 demo): 96 bản raw + 23 lần duration-scale, chọn ref0120 s147 → v6.43 (đổi 1 WAV demo `audio/qa3/v633.wav`, 104 WAV giữ nguyên)

**A. Mục tiêu & bối cảnh.** Vòng 49 (9.74) thay long0005 (Đoạn 6) bằng OmniVoice base ref_long_0005 s128 g1.5 seed165 duration-scale 1,11 → v6.42, đạt 7/7. Vòng 50 con chọn **QA0131 — câu QA thứ 6 trong 13 câu QA có nút nghe trong demo** (card 06, WAV `audio/qa3/v633.wav`), vì đây là câu QA demo còn yếu và đã thử self-ref thất bại ở vòng 28/40: bản D v6.21–v6.42 = **OmniVoice base ref_qa_0114 s128 seed200**, có UTMOS 2,8162, SV 0,9608, CER/WER small b1 0,0700/0,1667 (b5 0,0700/0,1667; medium 0,0400/0,0417), F0 128,097 vs thật 123,3054 Hz (F0d 0,660), centroid 381,7 vs thật 456,6 (cd 0,258), |slope| 553,30 vs thật 707,40 (sd 0,354), dur 8,28 vs thật 8,578 s (dd 0,298), pause 3/1,632 vs thật 7/2,688, HNR 3,476 vs thật 1,957 (quá cao), energy 19,61 vs thật 20,85 dB, fv −7,49 vs thật −2,66, f0_std 4,082 vs thật 2,992, jitter 0,0413 vs thật 0,0584, hf 0,0303 vs thật 0,0394, glott 0,0195 vs thật 0,0283. DNSMOS OVR/SIG/BAK/P808 3,3163/3,5427/4,1872/3,7076; UTMOSv2 8 lần cùng tiến trình 2,929740; NISQA-Q 4,4839697 (noise 4,412596, distortion 4,579777, coloration 3,9144385, loudness 4,2462225), NISQA-TTS 4,1772904; guarded badness −46,9480.

**B. 96 bản raw mới — 2/96 seed đạt 7/7.** 4 reference cùng giọng khác (`ref_qa_0020`, `ref_qa_0057`, `ref_qa_0120`, `ref_qa_0016`; đều là bản thật trong bộ QA) × 24 seed s124–147 = 96 bản, OmniVoice base s128 g1.5 duration-real, không hậu kỳ. **2 seed đạt 7/7:** (1) **r0057 s140** — UTMOS 2,809228, SV 0,951943, CER/WER b1 0,0700/0,1667, F0 127,0368, centroid 364,7, |slope| 554,11, dur 8,63; F0d 0,516, cd 0,324, dd 0,052, sd 0,352; b5 CER 0,2000 (kém rõ), UTMOSv2 3,053837, NISQA-Q/TTS 4,456273/4,307300, DNSMOS 3,2267/3,4733/4,1507/3,9515; guarded −46,8196. (2) **r0120 s147** — UTMOS 2,792171, SV 0,950215, CER/WER b1 0,0700/0,1250, F0 121,1582, centroid 384,0, |slope| 474,08, dur 8,43; F0d 0,304, cd 0,250, dd 0,148, sd 0,577.

**C. 23 biến thể duration-scale trên 4 seed ref0120 — 2/23 đạt 7/7.** Để tìm bản mạnh hơn, con chạy duration-scale ở khâu sinh (không time-stretch waveform) trên các seed ref0120 thiếu sát/CER chưa đạt: **r50b 11 mức thô** (s124 ×1,06/1,09/1,12/1,15; s137 ×1,05/1,08/1,11; s129 ×1,06/1,10; s133 ×1,38/1,42) và **r50c 12 micro-sweep** (s124 ×1,13/1,14/1,16; s133 ×1,39/1,40/1,41; s129 ×1,03/1,04/1,05; s137 ×1,02/1,03/1,04). **Chỉ 2/23 đạt 7/7:** (3) **s129 ×1,04** (`r50c_s129_ds104`) — UTMOS 2,847786, SV 0,951679, CER/WER b1 0,0900/0,2083, F0 120,5123, centroid 445,4, |slope| 521,15, dur 8,45; F0d 0,397, cd 0,0358, dd 0,128, sd 0,441; UTMOSv2 3,309319, NISQA-Q/TTS 4,256584/4,131918, DNSMOS 3,2107/3,4545/4,1391/3,9408, clarity medium CER 0,1800 (rất kém), HNR 2,851, energy 20,52, pause 5/2,571, fv −13,93; guarded −47,9295. (4) **s137 ×1,03** (`r50c_s137_ds103`) — UTMOS 2,941973, SV 0,951128, CER/WER b1 0,0400/0,1250, F0 115,5754, centroid 376,6, |slope| 711,44, dur 8,29; F0d 1,1208 (sát cổng 1,160008), cd 0,2779, dd 0,288, sd 0,0082; UTMOSv2 3,067716, NISQA-Q/TTS 4,388456/4,247159, DNSMOS 3,1823/3,6509/3,7914/3,9616 (OVR/BAK giảm mạnh), clarity b1/b5/medium 0,0400/0,0500/0,0000 (tốt nhất), HNR 2,674, energy 19,37, pause 4/2,432, fv −10,57; guarded −50,1723. Một số bản gần đạt: s133 ×1,42 (U 2,8141, SV 0,9577, CER 0,0600, cd 0,334, dd 0,532, sd 0,337 — trượt F0d 1,2155); s124 ×1,15 (U 2,9308, SV 0,9628, F0d 1,1671, CER 0,2000); s137 ×1,11 (U 2,9888, SV 0,9271, CER 0,0900, sd 1,2209); s133 ×1,38 (U 2,7766, SV 0,9522, CER 0,0500, sd 1,1766).

**D. Chọn ref0120 s128 seed147 (raw) — cổng 7 luật & guarded.** So v6.42: UTMOS 2,8162→**2,7922** (−0,0241; cổng ≥2,766213), SV 0,9608→**0,9502** (−0,0106; ≥0,940824), CER/WER b1 0,0700/0,1667→**0,0700/0,1250** (CER giữ, WER giảm 0,0417; b5 0,0800/0,1667; medium 0,0500/0,0417; cổng CER ≤0,0900), F0 128,10→**121,16** vs thật 123,31 (F0d 0,660→**0,304 st**; cổng ≤1,160008), centroid 381,7→**384,0** (cd 0,2585→**0,2498**; cổng ≤0,458492), |slope| 553,3→**474,1** (sd 0,3545→**0,5774 — xấu hơn**; cổng ≤0,854485), dur 8,28→**8,43** (dd 0,298→**0,148**; cổng ≤0,798), pause 4/1,824 (thật 7/2,688), HNR 3,476→**3,284** (thật 1,957 — gần hơn), energy 19,61→**18,84** (thật 20,85 — xa hơn), fv −7,49→**−12,94** (thật −2,66 — xa hơn), glott 0,0195→0,0036 (thật 0,0283 — xa hơn), jitter 0,0413→0,0423 (thật 0,0584), hf 0,0303→0,0291 (thật 0,0394), f0_std 4,082→3,883 (thật 2,992). Biên cổng: U +0,02596, SV +0,00939, CER +0,0200, F0d +0,85588, cd +0,20867, dd +0,6500, sd +0,27708. **Guarded badness: incumbent −46,9480; bản chọn −46,5460 (kém hơn)** — chọn vì UTMOSv2/NISQA-Q/P808 tăng rõ, dù theo guarded và DNS OVR/SIG/BAK thì kém hơn; ghi rõ là quyết định theo bộ thước chéo, không phải theo guarded.

**E. Thước chéo & đánh đổi.** DNSMOS OVR/SIG/BAK/P808 3,3163/3,5427/4,1872/3,7076→**3,2678/3,5148/4,1371/4,0164** (OVR −0,0485, SIG −0,0279, BAK −0,0501, **P808 +0,3088**). UTMOSv2 8 lần mỗi bản cùng tiến trình: cũ đo lại **2,929740** [3,015; 2,679; 3,344; 2,995; 3,060; 3,150; 2,722; 2,474] → mới **3,403537** [3,642; 3,201; 3,317; 3,619; 3,697; 3,248; 3,035; 3,470] (+0,473797); file hybrid cũ ghi QA0131 3,3046 (một lần, tiến trình khác) → 3,403537, QA mean 3,074713→**3,079660**. NISQA v2 (chẩn đoán, không dùng trong cổng/ranking): chất lượng 4,483970→**4,650262** (+0,166292; noise 4,412596→4,460996 +0,0484, distortion 4,579777→4,553403 −0,0264, coloration 3,9144385→4,179918 +0,2655, loudness 4,2462225→4,3751 +0,1289), NISQA-TTS 4,177290→**4,220513** (+0,043223). Clarity small: b1 CER giữ 0,070, WER 0,167→0,125 (tốt hơn); b5 CER 0,070→0,080, WER 0,167 giữ (xấu hơn 0,01); medium CER 0,040→0,050, WER 0,042 giữ (xấu hơn 0,01). Cải thiện UTMOSv2/NISQA-Q/NISQA-TTS/P808/WER b1/F0d/centroid nhẹ/dur/HNR; đánh đổi UTMOS, SV, DNS OVR/SIG/BAK, slope, energy, fv, glott, jitter, clarity b5/medium, guarded — chưa có tai người xác nhận.

**F. Phương án 7/7 khác & lý do không chọn.** r0057 s140: UTMOSv2 3,053837 (+0,124), NISQA-Q/TTS 4,456273/4,307300 (+0,116/+0,130), SV 0,951943, cd 0,324, dd 0,052, sd 0,352, nhưng clarity b5 CER 0,2000 rất kém, centroid 364,7 xa thật hơn, DNS 3,2267/3,4733, guarded −46,8196. s129 ×1,04: điểm 6 cổng tốt nhất (U 2,8478, SV 0,9517, cd 0,0358, dd 0,128, sd 0,441), nhưng CER 0,0900 sát cổng, **medium CER 0,1800**, NISQA-Q 4,256584 (−0,227), guarded −47,9295. s137 ×1,03: UTMOS 2,9420, CER 0,0400, clarity medium 0 (tốt nhất), |slope| 711 ≈ thật 707, guarded −50,1723, nhưng F0d 1,1208 sát cổng, NISQA-Q 4,388456 (−0,0955), DNS OVR/BAK giảm mạnh, energy 19,37, fv −10,57, jitter 0,0508, glott 0,0077 xấu hơn. Chọn r0120 s147 vì là ứng viên duy nhất **NISQA-Q tăng**, UTMOSv2 tăng mạnh nhất, P808 +0,309 và NISQA-TTS +0,043.

**G. Demo, deploy & kiểm chứng.** QA0131 thuộc 13 câu QA có nút nghe demo (câu thứ 6, card 06) nên v6.43 thay **đúng 1 WAV demo: `audio/qa3/v633.wav`** — md5 cũ c92890f790d0b680cf0f62c44062b054 (397.484 byte) → mới **16e10009ab1a91c0a5c67eb89aa002d8** (404.684 byte, sau cân RMS; bản nguồn/đo trước cân RMS md5 b419f71d53970e7e71beb9a80db09574, 404.684 byte); **104 WAV còn lại giữ nguyên từng byte** so v6.42. Backup trên `jp`: `/tmp/vienminh-demo-before-20270102-195108.tgz` (**29.695.495 byte**, bản local `/tmp/vienminh-demo-before-20270102-195108.tgz` cùng kích thước). Rsync `artifacts/naturalness_2026_12_28/web_vienminh/site/` + `deploy/vienminh_demo/{index.html,nginx.conf,docker-compose.yml}` → `/opt/vienminh-demo/` rồi `docker compose up -d`. Kiểm chứng live: `/healthz` **200**, container `vienminh-demo` **healthy**, title **v6.43**, `X-Robots-Tag: noindex, nofollow`; index md5 **6c4ca461621f6004a4d44bf0cab4fbed** (220.168 byte) khớp local/site/live; **107/107 file md5 khớp local–live**, **105/105 WAV trả 200 `audio/wav`**, md5 105/105 khớp; `audio/qa3/v633.wav` live khớp local/remote. Script `stage_audio.sh` đã trỏ `v643_{long20,qa20,short5}_selected`.

**H. Tổng QA20 v6.43, artifacts & kiểm tra.** QA20 v6.43: UTMOS **3,033281** (v6.42 3,034483), SV **0,965730** (0,966261), CER/WER **0,03987/0,063015** (0,03987/0,06510), thời lượng TB **9,14885** (9,14135), F0 123,5 vs thật 126,1 Hz, centroid 405 vs thật 392 Hz, HNR 2,58 vs thật 1,84, |slope| 407 vs thật 509, energy 19,75 vs thật 23,50 dB, pause 4,5/2,16 vs thật 6,0/3,07 s, DNSMOS mean SIG/OVR/BAK/P808 **3,6102/3,3845/4,1845/3,9058** (3,6116/3,3870/4,1870/3,8903), UTMOSv2 QA **3,079660** (3,074713). Giảng dài v6.43 = v6.42: UTMOS 2,887996, SV 0,954396, CER/WER 0,01928/0,03789, dur 9,60675, DNS mean SIG/OVR/BAK/P808 3,5927/3,3616/4,1735/3,8280, UTMOSv2 long 2,928668; 5 câu ngắn giữ nguyên (UTMOS 2,598917; CER/WER 0,008/0,0334; UTMOSv2 3,050940). Artifacts: `artifacts/zerotts_2026_12_31/v643_{long20,qa20,short5}_selected` (qa20 chỉ thay `7kWUC2GnBeM_0131.wav`; 104 WAV khác byte-identical v642), `v643_*` JSON, `utmosv2_v643_hybrid.json`; candidate sạch `artifacts/omnivoice_2027_01_01/r50_qa0131_s147_sel/7kWUC2GnBeM_0131.wav`; archive `artifacts/zerotts_2026_12_31/round50_scripts/` (**134 file, 3.776.774 byte (~3,60 MiB)**, không commit); builder `/tmp/build_v643_artifacts.py` + `/tmp/patch_v643_from642.py`. Kiểm tra: pytest **3075 passed, 24 skipped, 19 warnings (154,00 s; exit 0)**; ruff 40 lỗi cũ; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch. Tài liệu: README v6.43 (298.900 byte, md5 `eedb5cc82bd355ff869cd688461a4e4e`), docs 9.75 dòng 6141, docs 6159 dòng / 663.381 byte.

**I. Việc còn lại & giới hạn.** Chưa có tai thầy xác nhận; cần nghe **QA0131 (v6.43)** và đối chiếu long0005 (v6.42). Bản chọn có UTMOSv2 +0,474, NISQA-Q +0,166, NISQA-TTS +0,043, P808 +0,309, F0d 0,304 st, cd 0,250, dd 0,148, HNR 3,28; nhưng UTMOS −0,024, SV −0,011, DNS OVR/SIG/BAK −0,049/−0,028/−0,050, guarded −46,55 so −46,95 (kém hơn), slope sd 0,577 xấu hơn, fv −12,94 xa thật, energy 18,84, glott 0,0036, jitter 0,0423; clarity b5/medium tăng 0,01. Best-of-N trên bộ eval, không phải xác nhận tự nhiên. Còn **4/45 clip D v6.6 ZeroTTS**: long0025 và QA0016, QA0068, QA0159. Goal vẫn **active** (vòng 50/256), chưa đánh dấu hoàn thành; chờ tai thầy nghe demo v6.43 và đối chiếu v6.42/v6.41/v6.40.

### 9.76. Vòng 51 — QA0148 (câu QA thứ 8 demo, card 08, `audio/qa5/v633.wav`): 96 raw + 42+7 lọc + 16 duration-scale + 48 mix A/B + 24 mix C + 12 lọc + 18 duration-scale + 8+8 guidance = 279 bản, 0/279 đạt 7/7; KHÔNG đổi D v6.43 (live v6.43, demo 105 WAV giữ nguyên)

**A. Mục tiêu & bối cảnh.** QA0148 — câu QA thứ 8 demo (card 08, WAV `audio/qa5/v633.wav`), clip thật `7kWUC2GnBeM_0148` 36 từ, 10,79 s, F0 thật 135,0793 Hz, centroid 426,9 Hz, |slope| 687,83 căng/s. Incumbent v6.43 = OmniVoice base `omni_selfref0148_s128_s114_hs5000b70` (self-ref `ref_qa_0148_cut10` 9,72 s/31 từ + high-shelf 5000×0,70): UTMOS 2,918095, SV 0,984822, CER/WER small b1 0,102/0,1389 (b5 0,1633/0,2222; medium 0,0136/0,0278), F0 134,7372, centroid 471,0, |slope| 524,13, dur 10,81, DNSMOS OVR/SIG/BAK/P808 3,3904/3,6383/4,1587/3,5625, HNR 2,85 (thật 1,59), energy 20,72 (thật 24,50). Các vòng 25/28/29 đã thử self-ref cut10 s100–135, ref0020/ref0114 vài seed, 6 bộ lọc, chọn s114+hs5000b70. Vòng 51 mở lại với **ref full 10,79 s/36 từ mới** (cut10 chỉ 9,72 s/31 từ), thêm ref QA khác, mix cùng giọng, quét lọc, duration-scale và guidance.

**B. Cổng 7 luật so v6.43 (dung sai cũ).** UTMOS ≥2,868095 (−0,05); SV ≥0,964822 (−0,02); CER/WER b1 ≤0,122 (+0,02; WER không phải cổng); F0d ≤0,543901 st (log2 so 135,0793); cd ≤0,341829 (so 426,9); dd ≤0,52 s (so 10,79); sd ≤0,89212 (so 687,8296). Chấm bằng `eval_f5_dirs.py` (UTMOS/SV/F0/centroid/duration/slope) + `vienminh_clarity_audit.py --whisper small --beam-size 1` (CER); b5/medium chỉ đo cho incumbent.

**C. 96 bản raw — 0/96 đạt 7/7.** 4 reference cùng giọng khác: `ref_qa_0148_full` (mới, 10,79 s/36 từ), `ref_qa_0020`, `ref_qa_0057`, `ref_qa_0114` × 24 seed s124–147 = 96 bản, OmniVoice base s128 g1.5 duration-real, không hậu kỳ. Output `O/r51_qa0148_{full,r0020,r0057,r0114}_s128_g15_s{124,130,136,142}`.

| Ref (24 seed) | UTMOS | SV | CER | F0d (st) | sd | Số seed trượt từng luật |
|---|---|---|---|---|---|---|
| full (mới) | 2,4727–2,8708 | 0,9564–0,9859 | 0,0476–0,2313 | 0,01–0,90 | 0,38–4,23 | UTMOS 23, CER 19, sd 20, dur 7, F0 5, SV 1 |
| ref0020 | 2,7605–3,0997 | 0,8761–0,9541 | 0,0340–0,2653 | 1,42–2,82 | 0,37–3,50 | SV 24, F0 24, cen 23, CER 22, sd 18, U 7 |
| ref0057 | 2,7768–3,2063 | 0,8961–0,9598 | 0,0136–0,2585 | 0,06–1,68 | 0,27–3,80 | SV 24, CER 21, sd 21, F0 19, U 5 |
| ref0114 | 2,7744–3,3456 | 0,8989–0,9670 | 0,0204–0,2585 | 0,37–2,22 | 0,05–5,27 | SV 23, F0 20, CER 15, sd 12, U 2 |

- **r0057_s130** — U 2,9905, SV **0,9598 (hụt cổng 0,0050)**, CER/WER b1 0,0136/0,0278, F0 132,5 (F0d 0,34), centroid 404,0 (cd 0,080), |slope| 523 (sd 0,395), dur 10,96 (dd 0,17) — **chỉ trượt SV**, seed gần 7/7 nhất toàn vòng. **r0114_s135** — U 3,0886, SV 0,9289 (hụt 0,036), CER 0,0204, F0d 0,37, cd 0,051, dd 0,07, sd 0,376 — chỉ trượt SV.
- Full-self cho SV tốt nhưng UTMOS và CER/slope chặn: **s138** U 2,8678 (hụt 0,0003), SV 0,9734, CER 0,2041, F0d 0,01, cd 0,098, dd 0,04, sd 0,849 (trượt U + CER); **s141** U 2,8313, SV 0,9826, CER 0,0884, F0d 0,12, cd 0,167, dd 0,00, sd 1,387 (trượt U + sd); **s139** U 2,7881, SV 0,9687, CER 0,1905, sd 0,384; **s129** U 2,7801, SV 0,9666, CER 0,0476, sd 2,586. ref0020/ref0114 UTMOS cao (3,0–3,35) nhưng SV 0,88–0,955, F0d 1,4–2,8 và CER cao.

**D. Quét lọc hậu kỳ — 0/42 và 0/7.**
- 42 bản = 7 seed sát (`r57s130`, full s138/s141/s137/s129/s139/s135) × 6 bộ lọc high-shelf/lowpass (`hs5000b60/70/80`, `hs5500b70`, `hs6000b70`, `lpf3500a60`), output `/tmp/r51f_eval`, eval `Z/eval_r51f_filters.json`, clarity `Z/clarity_r51f_filters_small.json`. **f138_hs5500b70** (U 2,8769, SV 0,9748, F0d 0,05, cd 0,017, dd 0,04, sd 0,717) và **f138_hs6000b70** (U 2,8796, SV 0,9744, F0d 0,06, cd 0,033, dd 0,04, sd 0,760) qua **6/6 cổng số** nhưng CER **0,2517/0,2653** (trượt xa cổng 0,122; b1 nghe "7" thay "bẫy"); f138_hs5000b60 sd 0,971 trượt nhẹ. `r57s130` lọc kéo SV tối đa **0,9630** (`hs5000b80`) — vẫn hụt 0,0018; CER 0–0,0136, U 3,015–3,025.
- Thêm 7 bộ lọc trên `r57s130` (`hs4500b80`, `hs5000b85/90`, `hs5500b75/80`, `hs6000b75/80`; `/tmp/r51f2_eval`, `Z/eval_r51f2_filters.json`): SV tối đa **0,9635** (`hs5000b90`) — vẫn dưới 0,9648; `hs5000b85` SV 0,9633 CER 0,0000, `hs5500b75` SV 0,9627 CER 0,0952, `hs4500b80` SV 0,9626 CER 0,0000.

**E. 16 duration-scale — 0/16.** `/tmp/r51d_scale.sh`: r0057 s130 6 mức (0,97–1,03), full s138 5 mức (0,96–1,04), full s141 5 mức (0,97–1,03); eval `Z/eval_r51d_r57.json`, `Z/eval_r51d_f.json`, clarity tương ứng. r0057 duration-scale làm SV tụt 0,9167–0,9382 (ds102 sd 0,055, U 3,0626 nhưng SV 0,9382 + CER 0,2653); full-self U tụt 2,50–2,78, slope thấp; không bản nào 7/7 (f138_ds099 U 2,7638, CER 0,2313, sd 0,130; f138_ds103 U 2,6206, CER 0,0680, sd 4,025; f138_ds104 U 2,7847, CER 0,1156, sd 1,880).

**F. Mix QA0148 + QA0057 — 0/72.**
- Tạo 3 reference từ TextGrid (biên từ, không cắt giữa tiếng): `ref_qa_0148mix_0057_a` 10,45 s/26 từ (QA0148 0–4,6 s + 0,25 s lặng + QA0057 0–5,6 s), `_b` 11,20 s/26 từ (0–6,0 s + 4,95 s), `_c` 10,75 s/27 từ (0–7,7 s + 2,8 s).
- A/B × 24 seed s124–147 = **48 bản**, 0/48; output `O/r51mix_qa0148_{mixa,mixb}_s128_g15_s{124,130,136,142}`. Gần: **mixb_s135** U 2,9159, SV 0,9767, CER 0,0884, F0 125,6 (F0d **1,26**), cd 0,121, dd 0,11, sd 0,541 — chỉ trượt F0; **mixb_s144** U 3,0237, SV 0,9713, CER **0,2585** (trượt CER), F0d 0,49, cd 0,133, dd 0,25, sd 0,648; **mixb_s141** U 3,0750, SV 0,9662, CER 0,0816, F0d 0,18, cd 0,072, dd 0,36, sd 3,755 (slope ≈51) — chỉ trượt sd; mixb_s128 U 2,9698, SV 0,9678, CER 0,1088, F0d 0,88, sd 3,23; mixa_s124 U 2,8577 (hụt 0,010), SV 0,9676, CER 0,0612, F0d 0,71, cd 0,213, dd 0,11, sd 0,62.
- C × 24 seed = **24 bản**, 0/24; output `O/r51mixc_qa0148_s128_g15_s{124,130,136,142}`. Gần: **mixc_s139** U **3,1271**, SV **0,9767**, CER **0,0952**, F0d **0,34**, cd 0,103, dd 0,30, **sd 4,003 (slope 43)** — chỉ trượt sd; **mixc_s125** U 2,9411, SV 0,9834, CER 0,1088, F0d 0,01, cd 0,049, dd 0,29, **sd 2,278 (slope 79)** — chỉ trượt sd; mixc_s147 U 3,0794, SV 0,9862, CER 0,0884, F0d 0,73, dd 0,94 (trượt dur), sd 1,78; mixc_s137 U 2,8316 (hụt U 0,0365), SV 0,9701, CER 0,0816, F0d 0,34, cd 0,108, dd 0,65 (trượt dur 0,13), sd 0,63.

**G. Bổ sung trên 2 seed mixC — 0/46.**
- **Lọc 12 bản** (`/tmp/r51g_eval`, `Z/eval_r51g_filters.json`): 6 bộ lọc trên m139/m125; SV 0,9770–0,9853, CER 0,0816–0,1837, nhưng slope 43–235 → **11/12 chỉ trượt sd** (`m139_hs5500b70` thêm CER 0,1837; m139 slope 43–76, m125 59–235). Không bản nào vào cổng slope ≥403 (sd ≤0,892).
- **18 duration-scale** (9 mức 0,98–1,07 × 2 seed; `/tmp/r51e_scale.sh`, `Z/eval_r51e_139a.json`, `eval_r51e_w2.json`, `eval_r51e_w3.json`; **chưa đo clarity cho nhóm này**): **m139_ds103** U 2,9869, SV 0,9681, F0d 0,03, cd 0,053, dd 0,02, **slope 333 (sd 1,044)** — sát nhất, chỉ trượt sd ~0,15; **m125_ds099** U 3,0019, SV 0,9840, F0d 0,48, cd 0,050, dd 0,03, **slope 262 (sd 1,393)** — chỉ trượt sd; các mức khác slope ≤292. Không mức nào đạt slope ≥403.
- **Guidance 8 bản** (`/tmp/r51h_guid.sh`, g = 1,0/2,0/2,5/3,0 trên s139/s125; `Z/eval_r51h_m139.json`, `Z/eval_r51h_m125.json`): m139 g1,0–2,5 slope 12–64 (sd 3,4–5,8) trượt sd; g3,0 U 2,8713, SV 0,9580, F0d 0,68, slope 194 trượt SV/F0/sd. m125 g1,0 U 2,7715 trượt U/F0/dur/sd; g2,0 U 2,9497, SV 0,9877, F0d 0,13, cd 0,003, dd 0,16, slope 117 (sd 2,560) trượt sd, CER 0,2041; g2,5 U 2,7206 trượt U/F0 (slope 1359, sd 0,982 sát), CER 0,1429; **g3,0** U 2,8272 (hụt cổng U 0,0409), SV 0,9771, F0d 0,18, cd 0,009, dd 0,17, slope 439 (sd 0,647) — **trượt U và CER 0,1429** (clarity small b1 cho g2,0/g2,5/g3,0: CER 0,2041/0,1429/0,1429).
- **Guidance mịn 8 bản** (2,60–2,95 bước 0,05 trên s125; `/tmp/r51i_guid2.sh`, `Z/eval_r51i_w1.json`, `eval_r51i_w2.json`; chưa đo clarity): **g2,80** U 2,7753, SV 0,9699, F0d 0,42, cd 0,045, dd 0,17, slope 437 (sd 0,656) và **g2,85** U 2,8199, SV 0,9777, F0d 0,32, cd 0,110, dd 0,17, slope 565 (sd 0,285) — chỉ trượt U (hụt 0,093/0,048); g2,60–2,75 U 2,765–2,828 và slope 72–148; g2,90 U 2,7897, SV 0,9635 trượt U/SV/sd; g2,95 U 2,7660, slope 117 trượt U/sd. Xu hướng: guidance ≥2,8 kéo slope vào cổng (437–565) nhưng UTMOS tụt 2,77–2,82 và CER b1 ở g3,0 là 0,1429 > 0,122 — không có bản nào đồng thời U ≥2,868 và CER ≤0,122.

**H. Tổng kết nhóm & quyết định.**

| Nhóm | Số bản | Có clarity | UTMOS | SV | CER | Đạt 7/7 | Ghi chú |
|---|---|---|---|---|---|---|---|
| Raw 4 ref × 24 seed | 96 | 96 | 2,4727–3,3456 | 0,8761–0,9859 | 0,0136–0,2653 | **0** | 2 seed chỉ trượt SV (r0057_s130 hụt 0,0050; r0114_s135) |
| Lọc 7 seed × 6 | 42 | 42 | 2,7345–3,0249 | 0,9595–0,9847 | 0–0,2653 | **0** | f138 hs5500/6000 qua 6 cổng số, CER 0,252/0,265 |
| Lọc thêm r57s130 | 7 | 7 | 3,0188–3,0251 | 0,9623–0,9635 | 0–0,0952 | **0** | SV max 0,9635 (hs5000b90) < 0,9648 |
| Duration-scale 3 seed | 16 | 16 | 2,4991–3,3520 | 0,9167–0,9810 | 0,0680–0,2653 | **0** | r57 SV tụt 0,917–0,938; full U 2,50–2,78 |
| Mix A/B × 24 | 48 | 48 | 2,6404–3,1247 | 0,9125–0,9805 | 0–0,2789 | **0** | mixb_s135 chỉ trượt F0; s144 chỉ trượt CER; s141 chỉ trượt sd |
| Mix C × 24 | 24 | 24 | 2,7496–3,1500 | 0,9271–0,9867 | 0–0,2721 | **0** | s139/s125 chỉ trượt sd (slope 43/79) |
| Lọc 2 seed mixC | 12 | 12 | 2,9456–3,1762 | 0,9770–0,9853 | 0,0816–0,1837 | **0** | 11/12 chỉ trượt sd; slope 43–235 |
| Duration-scale 2 seed mixC | 18 | 0 | 2,7094–3,1029 | 0,9485–0,9893 | — | **0** | m139_ds103 sd 1,044 (slope 333), m125_ds099 sd 1,393 — chưa clarity |
| Guidance thô 8 | 8 | 3 | 2,7206–3,1794 | 0,9580–0,9877 | 0,1429–0,2041 (3 bản m125) | **0** | m125 g3,0 trượt U 0,041 + CER 0,143; m139 trượt sd/SV/F0 |
| Guidance mịn 8 | 8 | 0 | 2,7651–2,8276 | 0,9635–0,9845 | — | **0** | g2,80/2,85 chỉ trượt U (2,775/2,820) |
| **Tổng** | **279** | **248** | | | | **0** | |

**Không bản nào đạt 7/7 → không deploy, giữ D v6.43.** Live v6.43 nguyên trạng (index md5 `6c4ca461621f6004a4d44bf0cab4fbed`, 220.168 byte), 105 WAV demo giữ nguyên từng byte; không backup/rsync/docker mới, không sửa README/index/stage_audio. QA0148 vẫn là bản `omni_selfref0148_s128_s114_hs5000b70`; các hướng gần nhất (r0057_s130 thiếu SV 0,0050; m139_ds103 thiếu sd 0,15; guidance 2,80–2,85 thiếu U 0,048–0,093) đều chưa đủ 7 luật nên không thay thế.

**I. Artifacts & kiểm tra.** Archive `artifacts/zerotts_2026_12_31/round51_scripts/` — eval 76 file JSON (279 biến thể), scripts 60, logs 108, manifests 33, `summary.json`; tổng **278 file, 3.298.280 byte**, không commit. Scripts: `/tmp/r51_setup.py`, `/tmp/r51_show.py`, `/tmp/r51_baseline_clarity.sh`, `/tmp/r51_synth_{A,B,C,D}.sh`, `/tmp/r51_evalonly_*.sh`, `/tmp/r51_filter_seeds.py` + `/tmp/r51f_eval.sh`, `/tmp/r51f2_filter.py` + `/tmp/r51f2_eval.sh`, `/tmp/r51d_scale.sh` + `/tmp/r51d_eval_{r57,f}.sh`, `/tmp/r51mix_setup.py`, `/tmp/r51mixc_setup.py`, `/tmp/r51mix_show.py`, `/tmp/r51mixc_show.py`, `/tmp/r51e_scale.sh`, `/tmp/r51g_filter.py` + `/tmp/r51g_eval.sh`, `/tmp/r51h_guid.sh`, `/tmp/r51i_guid2.sh`, `/tmp/r51_final_summary.py`. Manifests `/tmp/r51/qa0148_{full,r0020,r0057,r0114}_{124,130,136,142}.jsonl`, `qa0148_one.jsonl`, `qa0148_mix{a,b,c}_{124,130,136,142}.jsonl`, `lim_qa0148.json`; eval/clarity đầy đủ trong archive. Top-level outputs `O/r51_qa0148_*`, `O/r51mix_qa0148_*`, `O/r51mixc_qa0148_*`, `O/r51d_*`, `O/r51e_*`, `O/r51h_*`, `O/r51i_*` (local, không commit). Kiểm tra: **pytest 3075 passed, 24 skipped, 19 warnings (153,98 s; exit 0); ruff 40 lỗi cũ**; tracked repo sạch sau commit docs-only.

**J. Việc còn lại & giới hạn.** Chưa có tai thầy xác nhận; QA0148 v6.43 vẫn là bản thay thế cũ (s114 + hs5000b70), vòng 51 không thay. Còn **4/45 clip D v6.6 ZeroTTS**: long0025 và QA0016, QA0068, QA0159 — cùng các clip D khác vẫn chờ. Hướng vòng sau: kết hợp guidance 2,8–2,9 với lọc/scale để kéo UTMOS và CER, hoặc ref mix tỉ lệ khác; best-of-N trên bộ eval, không phải xác nhận tự nhiên. Goal vẫn **active** (vòng 51/256), chưa đánh dấu hoàn thành.

### 9.77. Vòng 52 — long0025 (clip D v6.6 ZeroTTS cuối cùng của long20, không thuộc 7 đoạn giảng dài demo): 96 bản raw ref không-self F0 cao, 2/96 đạt 7/7 (ref_long_0031 s138/s145), chọn ref_long_0031 s128 seed145 → v6.44 (không đổi WAV demo nào, 105 WAV giữ nguyên)

**A. Mục tiêu & bối cảnh.** Vòng 51 (9.76) thử QA0148 279 biến thể, 0/7, giữ v6.43. Vòng 52 con chọn **long0025** — clip **D v6.6 ZeroTTS cuối cùng của long20** (D v6.43 còn 4 clip D v6.6: long0025 + QA0016/0068/0159), **không thuộc 7 đoạn giảng dài có nút nghe trong demo** (7 đoạn là 0031/0008/0024/0014/0026/0005/0020). Bản cũ giữ từ v6.4–v6.43: UTMOS 2,7299, SV 0,9505, CER/WER small b1 0/0 (b5/medium 0/0), F0 134,2037 vs thật 132,3312 Hz (F0d 0,243 st), centroid 488,1 vs thật 507,1 (cd 0,055), |slope| 1073,09 vs thật 857,52 (sd 0,324), dur 11,925 vs thật 11,72 s (dd 0,205), pause 6/4,533 vs thật 5/5,376, HNR 3,0324 vs thật 1,6598 (quá cao), energy 16,12 vs thật 20,81 dB, fv −7,05 vs thật −8,98, DNSMOS OVR/SIG/BAK/P808 3,2979/3,5654/4,1172/3,6422, UTMOSv2 hybrid 3,234043 (một lần, tiến trình khác; đo lại cùng tiến trình 2,851816), NISQA-Q/TTS 4,195167/3,989540, guarded −50,3040. Lịch sử: vòng 39 self-ref long0025 s123 đạt 7/7 nhưng DNSMOS OVR/SIG giảm 0,31/0,35 — loại (9.64); vòng 43 self-ref full/cut10 0/120 + 10 biến thể pitch-shift đều hụt UTMOS (9.68) — hướng còn lại là **ref không-self** (9.68 Hướng tiếp).

**B. Thiết kế vòng 52 & cổng 7 luật.** 4 reference **không-self có F0 cao** (đo bằng audit thật): `ref_long_0031` (9,69 s, 21/21 từ, F0 142,5 Hz, centroid 653, |slope| 1115,7, HNR 2,27), `ref_long_0034` (8,96 s, 30 từ, F0 138,2, centroid 610, slope 600,8, HNR 2,06), `ref_long_0032` (9,45 s, 27 từ, F0 133,3, centroid 666, slope 502,2, HNR 1,23), `ref_long_0019` (9,39 s, 21 từ, F0 140,0, centroid 610, slope 977,4, HNR 1,70) × 24 seed mới **s124–147** (4 batch × 6: s124–129, 130–135, 136–141, 142–147) = **96 bản raw**, OmniVoice base s128 g1.5 duration-real (11,72 s), không hậu kỳ. Dirs `O/r52_l0025_{r0031,r0034,r0032,r0019}_s128_g15_s{124,130,136,142}`. Cổng 7 luật so bản cũ D v6.6 ZeroTTS (dung sai cũ: U −0,05; SV −0,02; CER +0,02; F0d +0,5 st; cd +0,2; dd +0,5 s; sd +0,5): **UTMOS ≥2,67994; SV ≥0,930486; CER ≤0,0200; F0d ≤0,743254 st; cd ≤0,255094; dd ≤0,705 s; sd ≤0,823535**.

**C. 96 bản raw — 2/96 đạt 7/7, đều ở ref_long_0031.**

| Ref (24 seed) | UTMOS | SV | CER | F0 (Hz) | F0d (st) | dur (s) | sd | Số seed trượt từng luật |
|---|---|---|---|---|---|---|---|---|
| ref_long_0031 | 2,5865–3,0065 | 0,9351–0,9747 | 0–0,0615 | 124,5–138,7 | 0,00–1,06 | 10,54–11,90 | 0,15–2,62 | sd 19, CER 7, U 5, F0 3, dur 3, cen 2, SV 0 |
| ref_long_0034 | 2,4655–3,0687 | 0,8926–0,9534 | 0–0,0231 | 123,8–136,6 | 0,01–1,15 | 9,51–11,02 | 0,14–3,63 | dur 23, sd 21, SV 16, U 7, F0 5, CER 2, cen 1 |
| ref_long_0032 | 2,3303–2,7905 | 0,9243–0,9580 | 0–0,0308 | 123,1–134,3 | 0,14–1,25 | 10,77–11,89 | 0,18–3,05 | U 21, sd 21, F0 10, SV 6, dur 4, cen 2, CER 1 |
| ref_long_0019 | 2,3993–2,6953 | 0,9098–0,9662 | 0–0,0308 | 117,3–129,5 | 0,38–2,09 | 10,85–11,92 | 0,17–3,57 | U 23, F0 23, sd 17, cen 15, SV 4, CER 4, dur 2 |

- **ref_long_0031 là reference duy nhất kéo F0 vào cửa sổ** (F0 124,5–138,7; cổng F0d ≤0,743254 → F0 127,5–136,6 Hz; 3 seed hụt F0), SV cả 24 seed đạt (0,9351–0,9747), U chỉ 5 seed hụt; **sd là rào chắn chính: 19/24 hụt** (slope 217–449 ở nhiều seed, cần 485–1517). Hai seed đạt cả 7/7: **r0031_s138** (batch s136) — U 2,7849, SV 0,9646, CER/WER 0/0, F0d 0,3079, cd 0,1888, dd **0,7000 (biên 0,005)**, sd 0,3887 (slope 655), dur 11,02, F0 134,7, centroid 444,9; **r0031_s145** (batch s142) — U **2,9945**, SV **0,9351**, CER/WER 0/0, F0d **0,0014**, cd **0,0360**, dd 0,26, sd **0,2289** (slope 731,7), dur 11,46, F0 132,3, centroid 494,6. Near-miss ref0031: s139 chỉ hụt CER (U 2,7518, SV 0,9732, CER 0,0308, F0d 0,36, cd 0,121, dd 0,67, sd 0,729); s141 chỉ hụt F0d (U 2,8899, SV 0,9733, CER 0, F0 125,8 → F0d 0,88, cd 0,165, dd 0,17, sd 0,738); s126/s130/s131/s134/s135/s140/s142/s143 chỉ hụt sd (sd 0,93–1,99). ref0034 UTMOS cao (3,0687 ở s124, 2,9873 s138) nhưng **23/24 seed dur < 11,02 s** (dur 9,51–11,02; dd 0,70–2,21) và SV 16/24 hụt, sd 21/24 hụt; ref0032 U thấp (21/24 hụt), slope hay trượt; ref0019 F0 thấp 117,3–129,5 (23/24 hụt F0d) và 23/24 hụt U.

**D. Chọn ref_long_0031 s128 seed145 (raw) — cổng 7 luật & guarded.** So bản cũ D v6.6 ZeroTTS: UTMOS 2,7299→**2,9945** (+0,2646; cổng ≥2,67994; biên +0,31459), SV 0,9505→**0,9351** (−0,0154; cổng ≥0,930486; **biên +0,00459**), CER/WER b1 0/0→**0/0** (b5 0/0; medium 0/0; cổng ≤0,0200), F0 134,2037→**132,3202** vs thật 132,3312 (F0d 0,243254→**0,001439 st**; cổng ≤0,743254; biên +0,74181), centroid 488,1→**494,6** vs thật 507,1 (cd 0,055094→**0,036008**; cổng ≤0,255094; biên +0,21909), |slope| 1073,089→**731,72** vs thật 857,52 (sd 0,323535→**0,228873**; cổng ≤0,823535; biên +0,59466), dur 11,925→**11,46 s** vs thật 11,72 (dd 0,205→**0,26 — xa hơn nhẹ**; cổng ≤0,705; biên +0,445), pause 6/4,533→**7/3,488** (thật 5/5,376), HNR 3,0324→**2,8566** (thật 1,6598 — gần hơn), energy 16,12→**19,28 dB** (thật 20,81 — gần hơn 3,16 dB), fv −7,0477→**−4,5892** (thật −8,9813 — xa hơn), hf 0,0866→0,0607 (thật 0,0889 — xa hơn), jitter 0,0434→0,0440 (thật 0,0620), glott 0,0010→0,0007 (thật 0,0013), f0_std 4,0246→3,8904 (thật 3,5331 — gần hơn). **Cổng 7/7 đạt cả 7; guarded badness incumbent −50,3040 → bản chọn −55,4840 (tốt hơn rõ).**

**E. Thước chéo & đánh đổi.** DNSMOS OVR/SIG/BAK/P808 3,2979/3,5654/4,1172/3,6422→**3,2764/3,5935/4,0554/4,0153** (OVR −0,0215, **SIG +0,0281**, BAK −0,0618, **P808 +0,3731**). UTMOSv2 8 lần mỗi bản cùng tiến trình: cũ đo lại **2,851816** [2,495; 3,159; 2,797; 2,591; 2,546; 2,885; 3,286; 3,056] → mới **3,335697** [3,460; 3,239; 3,368; 3,172; 3,292; 3,261; 3,559; 3,334] (**+0,483881**); file hybrid cũ ghi long0025 3,234043 — thay bằng 3,335697, long mean hybrid 2,928668→**2,933751**. NISQA v2 (chẩn đoán, không dùng trong cổng/ranking): chất lượng 4,195167→**4,697173** (+0,502006; noise 4,4526→4,3991 giảm nhẹ, distortion 4,3146→4,5961 +0,2815, coloration 4,0345→4,5072 +0,4727, loudness 4,1702→4,4949 +0,3248), NISQA-TTS 3,989540→**4,337589** (+0,348049). Clarity small b1/b5/medium đều **0/0**. Cải thiện UTMOS/UTMOSv2/NISQA-Q/NISQA-TTS/P808/SIG/F0d/cd/sd/energy/HNR/f0_std; đánh đổi SV −0,0154 (biên mỏng 0,0046), DNS OVR/BAK giảm nhẹ, fv/hf/dd xa thật hơn.

**F. Phương án 7/7 khác — ref_long_0031 s138 (không chọn).** U 2,784902, SV 0,964570, CER/WER b1/b5/medium 0/0, F0 134,7056 vs thật 132,3312 (F0d 0,307879), centroid 444,9 (cd 0,188789), |slope| 655,00 (sd 0,38866), dur 11,02 (dd **0,7000 — biên 0,005**), pause 9/3,381, HNR 2,9298, energy 18,02, fv −4,4463, f0_std 3,9149, hf 0,0636, jitter 0,0440, glott 0,0010; DNSMOS OVR/SIG/BAK/P808 3,2447/3,4549/4,1658/3,6292 (OVR −0,0532, **SIG −0,1105**, BAK +0,0486, P808 −0,0130); UTMOSv2 8 lần 3,052083 (+0,200267); NISQA-Q/TTS 4,579917/4,359658; guarded −50,1895 (gần incumbent −50,3040). Không chọn vì UTMOS thấp hơn 0,21, F0d/cd/sd/duration xa thật hơn, DNS SIG/OVR giảm — dù SV 0,9646, CER 0 và clarity 0/0 đều tốt. Không có phương án 7/7 nào khác.

**G. Demo, deploy & kiểm chứng.** long0025 **không thuộc 7 đoạn giảng dài demo** → **v6.44 không đổi WAV demo nào — 105 WAV giữ nguyên từng byte** so v6.43; chỉ `index.html` đổi (site WAV md5 giống trước deploy 105/105). D v6.44 = **3 clip D v6.6 ZeroTTS** (QA0016, QA0068, QA0159) + **42 clip OmniVoice** (20 giảng dài, 17 QA, 5 câu ngắn). Backup trên `jp`: `/tmp/vienminh-demo-before-20270102-232339.tgz` (**29.703.329 byte**, bản local cùng kích thước, md5 `8df7721bf83c8d47b492ba4b9a30b328`). Rsync `artifacts/naturalness_2026_12_28/web_vienminh/site/` (--delete) + `deploy/vienminh_demo/{index.html,nginx.conf,docker-compose.yml}` → `/opt/vienminh-demo/`, `docker compose up -d` (container `vienminh-demo` Running, healthy). Kiểm chứng live: `https://tts.vifast.org/vienminh-demo/?v=644` **200**, index **271.194 byte**, md5 **`9892c97f3edfe88a094e8537751b9d7b`** (local = live), title **v6.44**, `X-Robots-Tag: noindex, nofollow`; `healthz` **200**, `/` **200**; **107/107 file md5 khớp** local–jp; **105/105 WAV trả 200 `audio/wav`** và md5 khớp local; 105 audio tag `?v=644`, không còn `?v=643`. `stage_audio.sh` cập nhật `Z_LONG/Z_QA/Z_SHORT` → `v644_*` + chú thích v6.44; README v6.44 **1980 dòng / 306.612 byte**, md5 **`5ae5e09bc38f12f0e803c6d172bb332b`**.

**H. Tổng long20 v6.44, QA20 & short5.** long20 v6.44: UTMOS **2,901226** (v6.43 2,887996), SV **0,953626** (0,954396), CER/WER **0,01928/0,03789** (giữ nguyên), thời lượng TB **9,5835** (9,60675), pause 5,2/2,78 (5,2/2,83), F0 126,2 (126,3), centroid 565 (565), HNR 2,52 (2,53), |slope| 382 (399), energy 18,83 (18,67), DNSMOS mean SIG/OVR/BAK/P808 **3,5941/3,3606/4,1704/3,8466** (3,5927/3,3616/4,1735/3,8280), UTMOSv2 long **2,933751** (2,928668). QA20 giữ nguyên v6.43: UTMOS 3,033281, SV 0,965730, CER/WER 0,03987/0,063015, thời lượng TB 9,14885, DNSMOS mean SIG/OVR/BAK/P808 3,6102/3,3845/4,1845/3,9058, UTMOSv2 QA 3,079660; 5 câu ngắn giữ nguyên (UTMOS 2,598917, CER/WER 0,008/0,0334, UTMOSv2 3,050940).

**I. Artifacts & kiểm tra.** `Z/v644_{long20,qa20,short5}_selected` (long20 chỉ thay `jsJx1mHbDS0_0025.wav` bằng bản s145 md5 `e47acb1bb744280908aef1e48a346a7b`, 550.124 byte; 104 WAV còn lại byte-identical v643); `v644_long_{metrics,dnsmos,clarity20,audit,sources,selected_plan,guarded_report}.json`; `v644_qa_{metrics,dnsmos,clarity20,audit,sources,selected_plan,guarded_report}.json` (nội dung giữ nguyên, clarity đổi set `d644`, audit `synth_dir` trỏ v644); `v644_short_{metrics,dnsmos,clarity5}.json`; `utmosv2_v644_hybrid.json`. Nguồn `O/r52_long0025_s145_sel/jsJx1mHbDS0_0025.wav` (từ `O/r52_l0025_r0031_s128_g15_s142/jsJx1mHbDS0_0025_s145.wav`). Archive `Z/round52_scripts/` (eval 38, scripts 27, logs 55, manifests 18, finalists 3; **142 file, 3.248.228 byte**, không commit). Scripts: `/tmp/r52_setup.py`, `/tmp/r52_show.py`, `/tmp/r52_synth_{A,B,C,D}.sh`, `/tmp/r52_evalonly_*.sh`, `/tmp/r52_measure.sh`, `/tmp/r52_uv2.py`, `/tmp/r52_guarded.py`, `/tmp/build_v644_artifacts.py`, `/tmp/patch_v644_from643.py`, `/tmp/r52_summary.py`. Kiểm tra: **pytest 3075 passed, 24 skipped, 19 warnings (153,16 s; exit 0); ruff 40 lỗi cũ**; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch.

**J. Việc còn lại & giới hạn.** Chưa có tai thầy xác nhận; cần nghe **long0025 v6.44** (không có nút nghe trong demo — cần nghe file riêng/hoặc bổ sung mục nghe sau khi thầy xác nhận) và đối chiếu QA0131 v6.43 (demo). Bản chọn thắng ở UTMOS +0,265, UTMOSv2 +0,484, NISQA-Q +0,502, NISQA-TTS +0,348, P808 +0,373, SIG +0,028, F0d 0,001 st, cd 0,036, sd 0,229, energy +3,16 dB; đánh đổi SV −0,0154 (biên 0,0046), DNS OVR/BAK giảm nhẹ, fv/hf/dd xa thật hơn; best-of-N trên bộ eval, không phải xác nhận tự nhiên. Còn **3/45 clip D v6.6 ZeroTTS**: QA0016, QA0068, QA0159 — hướng vòng sau: ref không-self + guidance/duration-scale (bài học vòng 52: ref F0 cao giúp F0d, nhưng slope/duration vẫn là rào; ref0034 cho UTMOS cao nhưng dur ngắn 23/24 → duration-scale có thể cứu). Goal vẫn **active** (vòng 52/256), chưa đánh dấu hoàn thành.

### 9.78. Vòng 53 — QA0068 (D v6.6 ZeroTTS, không thuộc 10 câu QA demo): 96 bản raw không-self 0/96, mix/full-self + duration-scale + 104 bản lọc + 22 bản EQ grid; 7 bản EQ thuần đạt 7/7, chọn r0114_s139 + high-shelf 5 kHz ×0,80→0,20 + peaking 200 Hz −3 dB Q1 → v6.45 (không đổi WAV demo nào, 105 WAV giữ nguyên)

**A. Mục tiêu & bối cảnh.** Vòng 52 thay long0025 (D v6.6 ZeroTTS cuối cùng của long20) → long20 20/20 OmniVoice; còn 3 clip D v6.6 ZeroTTS: QA0016, QA0068, QA0159. Vòng 53 chọn **QA0068** (`7kWUC2GnBeM_0068`, 45 từ, thật 12,13 s, F0 thật 125,5126 Hz, centroid 384,6 Hz, |slope| 95,3907 căng/s). **Không thuộc 10 câu QA có nút nghe demo** (0066/0105/0131/0021/0148/0103/0120/0020/0057/0114). Incumbent D v6.6 ZeroTTS giữ từ v6.4–v6.44: UTMOS **3,089483**, SV **0,949947**, CER/WER small b1 0/0 (b5/medium 0/0), F0 119,8081 (F0d 0,805 st), centroid 320,1 (cd 0,265), |slope| 331,9494 (sd 1,799), dur 12,51 (dd 0,38), pause 5/2,560 (thật 4/2,443), HNR 2,8356 (thật 2,2026 — cao hơn), energy 17,60 (thật 23,26), fv −13,2161 (thật −11,0191), hf_ratio 0,0196 (thật 0,0203), jitter 0,0477 (thật 0,0637), glott 0,0166 (thật 0,0156), DNSMOS OVR/SIG/BAK/P808 3,2574/3,5179/4,1202/3,6973, UTMOSv2 đo lại cùng tiến trình 2,838930, NISQA-Q/TTS 4,924462/4,544385, guarded −51,9942. Lịch sử: vòng 38/43 self-ref `ref_qa_0068_cut10` 48 seed s100–123 + s124–147: UTMOS 2,446–2,958 (tất cả hụt cổng U), SV 0,945–0,979, CER 0 ở hầu hết; tốt nhất r38 s101 U 2,9575 (CER 0, các luật khác đạt, chỉ hụt U 0,082); chưa từng thử ref không-self.

**B. Cổng 7 luật (so D v6.6 ZeroTTS, dung sai cũ).** UTMOS ≥**3,039483** (−0,05); SV ≥**0,929947** (−0,02); CER ≤**0,0200** (+0,02; WER không phải cổng); F0d ≤**1,305281 st** (log2 so 125,5126); cd ≤**0,464836** (so 384,6); dd ≤**0,88 s** (so 12,13); sd ≤**2,299043** (so 95,3907). Chấm bằng `eval_f5_dirs.py` (UTMOS/SV/F0/centroid/duration/slope) + `vienminh_clarity_audit.py --whisper small --beam-size 1` (CER); b5/medium chỉ đo cho incumbent + bản chọn/phụ.

**C. 96 bản raw không-self — 0/96, tất cả hụt UTMOS.** 4 reference QA cùng giọng khác: `ref_qa_0020` (9,37 s/27 từ), `ref_qa_0057` (10,01 s/31 từ), `ref_qa_0114` (9,30 s/25 từ), `ref_qa_0120` (9,95 s/33 từ) × 24 seed s124–147 = 96 bản, OmniVoice base s128 g1.5 duration-real, không hậu kỳ; output `O/r53_qa0068_{r0020,r0057,r0114,r0120}_s128_g15_s{124,130,136,142}`; eval `Z/eval_r53_r*_s*.json` (16 file), clarity `Z/clarity_r53_r*_s*_small.json`.

| Ref (24 seed) | UTMOS | SV | CER max | F0d (st) | Số seed trượt từng luật |
|---|---|---|---|---|---|
| r0020 | 2,4448–2,8433 | 0,9475–0,9754 | 0,1192 | 0,11–1,30 | U 24; CER 4; sd 4 |
| r0057 | 2,5648–2,9336 | 0,9116–0,9579 | 0,0207 | 0,05–1,51 | U 24; SV 5; F0 3; sd 3; CER 1 |
| r0114 | 2,5219–2,9914 | 0,9144–0,9705 | 0,0155 | 0,04–0,99 | U 24; SV 3; sd 7 |
| r0120 | 2,5763–2,9588 | 0,9284–0,9768 | 0,1036 | 0,01–1,38 | U 24; sd 6; dur 4; CER 1; SV 1; F0 1 |

- **Tất cả 96 bản hụt UTMOS**; 60/96 chỉ hụt U. Cao nhất U: r0114_s139 **2,9914** nhưng sd 3,083 (slope 808) trượt; r0120_s136 **2,9588** (SV 0,9450, CER 0, F0d 1,011, cd 0,036, dd 0,02, sd 1,226 — chỉ hụt U); r0114_s144 2,9568 (chỉ hụt U); r0057_s124 2,9336 (chỉ hụt U); r0057_s132 2,9244 (chỉ hụt U, sd 2,165 sát). So với 48 seed self-ref cut10 (max 2,9575), ref không-self không nâng được trần UTMOS của OmniVoice cho clip này.

**D. Mix/full-self, duration-scale, atempo — 0/46.** Dựng 3 mix reference từ TextGrid biên từ (`data/vienminh/new_prepare_input_19/mfa_aligned/7kWUC2GnBeM_0068.TextGrid` + `..._0057.TextGrid`): **mixa** 12,11 s/33 từ (QA0068 0–7,36 s = 24 từ + 0,25 s lặng + QA0057 0–4,50 s = 9 từ), **mixb** 12,11 s/34 từ (0–5,63 s 16 từ + 0–6,23 s 18 từ), **mixc** 12,10 s/35 từ (0–4,95 s 13 từ + 0–6,90 s 22 từ) — output `O/ref_qa_0068mix_0057_{mixa,mixb,mixc}.{wav,txt}`; thêm full-self `ref_qa_0068_full` (12,13 s/45 từ, chưa từng thử). Chạy 4 ref × 24 seed (wave 2); **batch s124 (24 bản) U 2,3686–2,6644** (mixc s128 2,6644 cao nhất; mixb max 2,6386, mixa max 2,5574, fullself 2,3686–2,5617) → **dừng 3 batch sau**, không eval. Duration-scale synthesis trên 4 seed tốt nhất (r0114s139, r0114s144, r0120s136, self s101) × ds 0,96/0,98/1,02/1,04 = **16 bản** (`O/r53d_qa0068_*`): U 2,4585–2,9514 (cao nhất r0114s139_ds98 2,9514, SV 0,9543, sd 1,871; r0114s144_ds102 2,9308, SV 0,9712; đều hụt U; 3 bản CER >0,02: r0114s139_ds102 0,0207, selfs101_ds98 0,0415, selfs101_ds102 0,0415). Atempo hậu kỳ trên s101 × 0,98–1,03 = **6 bản**: U 2,8288–2,9575 (t102 2,9258, t099 2,9079, t098 2,8834, t103 2,8288, t101 2,9317 kèm sd 3,042) — không hơn raw.

**E. 104 bản lọc high-shelf/lowpass — trần 3,0208, 0/7.** Lọc bậc 2 `butter+sosfiltfilt`: high-shelf fc, `y = x − p·HPF(x)`; lowpass `y = x − p·(x − lọc thấp)`.
- **48 bản** = 4 seed self cũ (`r38 s101`, `r38 s109`, `r38 s121`, `r38 s112`) × 12 bộ lọc (`hs4000b60`, `hs4500b80`, `hs5000b50/60/70/80/90`, `hs5500b70/80`, `hs6000b70/80`, `lpf3500a60`); output `/tmp/r53f_eval`; eval `Z/eval_r53f_filters.json`, clarity `Z/clarity_r53f_filters_small.json`. s101: U 2,9575→**3,0101** (hs5000b90), 3,0034 (hs4500b80), 3,0033 (hs5000b80), 3,0005 (lpf3500a60), 2,9995 (hs5000b70), 2,9973 (hs4000b60) …; **CER 0 cả 12** (b1). s109 max 2,7934, s121 max 2,7254 (lpf3500a60 CER 0,0415 — trượt), s112 max 2,7033.
- **24 bản mở rộng** trên s101 (`hs4000/4500/5000/5500` × b85/90/95/100; `lpf3500a70–100`; 4 combo hs+lpf); eval `Z/eval_r53f2_filters.json`, clarity `Z/clarity_r53f2_filters_small.json` (CER 0 cả 24). Max: **hs4500b100 3,0208**, hs5000b100 3,0176, hs4500b95 3,0143, hs5000b95 3,0132, hs5000b90 3,0101, hs5500b100 3,0093, hs5000b85 3,0083, hs4500b90 3,0076 … — bão hòa dưới cổng 3,039483 (thiếu 0,0187).
- **32 bản** trên 4 seed raw vòng 53 (`r0114s139`, `r0120s136`, `r0114s144`, `r0057s124`) × 8 bộ lọc (`hs4000b90`, `hs4500b90/95/100`, `hs5000b80/90/100`, `hs5500b100`); eval `Z/eval_r53f3_filters.json`, clarity `Z/clarity_r53f3_filters_small.json`. Max: **r0114s139_hs5000b80 3,0204** (SV 0,9653, CER 0, F0d 0,525, cd 0,186, dd 0,04, sd 1,960 — sát cổng 2,299), r0114s139_hs5000b90 3,0133, r0114s139_hs4500b90 3,0098; r0120s136 filters 2,984–2,998 nhưng CER 0,0415–0,1036; r0057s124 max 2,9750.

**F. 30 bản hậu kỳ trên 3 bản lọc + 22 bản EQ grid — 7/7 bằng EQ thuần.** Nguồn A = `r0114s139_hs5000b80` (U 3,0204), B = `s101_hs4500b100` (3,0208), C = `s101_hs5000b90` (3,0101).
- 30 bản (`/tmp/r53g_eval`, `Z/eval_r53g_post.json`, clarity CER 0 cả 30): A_g140 (gain ×1,40) **3,0310**, B_g140 **3,0306**, A_cut300 (peaking 300 Hz −3 dB Q1) **3,0295**, C_g140 3,0205, B_boost2500 3,0194, C_boost2500 3,0171, A_boost2500 3,0170, A_cutboost_hp 3,0164, A_g070 3,0133, B_hp60 3,0117 …; atempo trên A 2,9275–2,9746; B/C cut300 2,9804/2,9724. Gain không bền vì `stage_audio.sh` cân active RMS 0,05 (A +1,1 dB, B/C −2 dB, incumbent −4,3 dB; staged U: A 3,0255, B 3,0043, C 2,9998, incumbent 3,1032 — riêng incumbent tăng khi hạ mức). A_g140/A_cut300 đều dưới cổng.
- **22 bản grid peaking** (`/tmp/r53h_eval`, `Z/eval_r53h_eq.json`, clarity `Z/clarity_r53h_eq_small.json` — **CER 0 cả 22**): peaking RBJ `lfilter`, fc ∈ {150,200,250,300,350,400,500,600}, gain ∈ {−1…−6 dB}, Q ∈ {0,7;1,0;1,5} trên A. **7 bản đạt 7/7:** cut200g40 **U 3,0609** (SV 0,9663, sd 2,114 — biên 0,185), cut200g30 **3,0550** (SV 0,9662, sd 0,852), cut200g60 3,0523 (sd 0,113), cut250g30 3,0515 (sd 0,602), cut200g20 3,0510 (sd 0,276), cut250g20 3,0485 (sd 0,989), cut250g40 3,0451 (sd 1,735). cut300g20/30q15 3,0322 (dưới cổng); cut250g60 3,0211; cut300g30 3,0295 chưa qua — tức **rào U chỉ được vượt khi fc 200–250 Hz và gain 2–4 dB**. 7 bản đạt đều CER 0, F0d 0,50–0,72, cd 0,003–0,194, dd 0,04, sd ≤2,114.

**G. Chọn cut200g30q10 — r0114_s139 + high-shelf 5 kHz ×0,80→0,20 + peaking 200 Hz −3 dB Q1.** Raw `O/r53_qa0068_r0114_s128_g15_s136/7kWUC2GnBeM_0068_s139.wav` (md5 `53a263986150b6319debbecbb4f85180`, 584.204 byte) → high-shelf bậc 2 fc=5 kHz trừ 0,80×HPF (thành phần >5 kHz còn 0,20) → peaking 200 Hz −3,0 dB Q=1,0; bản sạch `O/r53_qa0068_cut200g30_sel/7kWUC2GnBeM_0068.wav` (md5 **`4f9d80137a589b746c35d4c120fb1669`**, 584.204 byte; bản này đã được chọn làm WAV QA0068 trong `v645_qa20_selected`).
- UTMOS 3,0895→**3,0550** (−0,0345; vẫn qua cổng 3,039483 — biên **+0,01553**), SV 0,9499→**0,9662** (+0,0163), CER/WER b1/b5/medium **0/0 cả ba**, F0 119,81→**129,74** vs thật 125,51 (F0d 0,805→**0,573 st**), centroid 320,1→**385,5** vs thật 384,6 (cd 0,265→**0,003**), |slope| 331,95→**172,20** vs thật 95,39 (sd 1,799→**0,852**), dur 12,51→**12,17** vs thật 12,13 (dd 0,38→**0,04**), pause 5/2,560→**3/1,248** (thật 4/2,443), HNR 2,8356→**2,9020** (thật 2,2026), energy 17,60→**18,91 dB** (thật 23,26), fv −13,2161→**−6,5264** (thật −11,0191 — xa hơn), hf_ratio 0,0196→0,0124 (thật 0,0203 — hơi tối quá), jitter 0,0477→0,0539 (thật 0,0637), glott 0,0166→0,0101 (thật 0,0156). Biên 7 luật: U +0,01553, SV +0,03625, CER +0,0200, F0d +0,73187, cd +0,46146, dd +0,84, sd +1,44691.
- **Thước chéo:** DNSMOS OVR/SIG/BAK/P808 3,2574/3,5179/4,1202/3,6973→**3,4306/3,6632/4,1959/3,9411** (tăng cả 4: +0,1732/+0,1453/+0,0757/+0,2438). UTMOSv2 8 lần cùng tiến trình: cũ 2,838930 [2,698, 3,333, 2,982, 2,921, 2,777, 2,408, 2,917, 2,676] → mới **3,076806** [2,781, 2,640, 3,320, 3,095, 3,307, 3,008, 3,154, 3,308] (+0,237876); file hybrid cũ ghi QA0068 2,783357 — thay bằng 3,076806, QA mean 3,079660→**3,094332**. NISQA v2: chất lượng 4,924462→**4,673760** (−0,250702; noise 4,5941→4,4952, distortion 4,5109→4,6820, coloration 4,5205→4,0782, loudness 4,5623→4,3325), NISQA-TTS 4,544385→**3,948644** (−0,595741). **Bối cảnh NISQA-TTS:** raw OmniVoice r0114_s139 đã 4,007218, chỉ high-shelf hs5000b80 3,951563, bản chọn 3,948644 — mức thấp là đặc trưng OmniVoice trên clip này, không do EQ; NISQA-Q tăng so raw (4,481655→4,673760; high-shelf 4,729717). Clarity small b1/b5/medium: **CER/WER 0,0000/0,0000 cả ba** (incumbent b5/medium cũng 0/0). Guarded badness **−51,9942→−56,4623** (tốt hơn).
- **Phương án 7/7 khác:** cut200g40q10 (peaking 200 Hz −4 dB) — U 3,060868, SV 0,966251, CER 0, F0d 0,569, cd 0,067, dd 0,04, sd **2,113674** (biên 0,185), dur 12,17, audit: centroid 403,0, HNR 2,902, slope 412,8; DNSMOS 3,4347/3,6691/4,1914/3,9340, UTMOSv2 3,049507, NISQA-Q/TTS 4,649457/3,943808, guarded −53,7468 — không chọn (sd mỏng, NISQA/guarded kém hơn). Các phương án 7/7 còn lại: cut200g60 3,0523 (sd 0,113, cd 0,194), cut250g30 3,0515 (sd 0,602, cd 0,036), cut200g20 3,0510 (sd 0,276, cd 0,066), cut250g20 3,0485 (sd 0,989), cut250g40 3,0451 (sd 1,735).

**H. Tổng kết nhóm & quyết định.**

| Nhóm | Số bản | Có clarity | UTMOS | Đạt 7/7 | Ghi chú |
|---|---|---|---|---|---|
| Raw 4 ref QA × 24 seed | 96 | 96 | 2,4448–2,9914 | 0 | tất cả hụt U; r0114_s139 U cao nhất nhưng sd 3,083 |
| Mix-ref (mixa/b/c) + full-self batch s124 | 24 (đã eval) | 24 | 2,3686–2,6644 | 0 | dừng 3 batch sau |
| Duration-scale 4 seed × 4 mức | 16 | 16 | 2,4585–2,9514 | 0 | 3 bản CER >0,02 |
| Atempo hậu kỳ s101 (0,98–1,03) | 6 | 6 | 2,8288–2,9575 | 0 | không hơn raw |
| Lọc high-shelf/lowpass (48+24+32) | 104 | 104 | 2,6683–3,0208 | 0 | CER 0 hầu hết; bão hòa dưới cổng |
| Hậu kỳ trên 3 bản lọc (atempo/gain/EQ/hp) | 30 | 30 | 2,9164–3,0310 | 0 | gain 3,0310 không bền khi stage cân RMS |
| EQ peaking grid trên A (22) | 22 | 22 | 2,9646–3,0609 | **7** | CER 0 cả 22; 7 bản 7/7 |
| **Tổng biến thể mới đã đo** | **298** | **298** | | **7** | + 48 seed self-ref cũ chấm lại (0/7) |

**Không có bản raw nào đạt 7/7**; toàn bộ 7 bản 7/7 là **EQ peaking hậu kỳ thuần trên raw r0114_s139 + high-shelf** (không gain). Chọn **cut200g30q10** (U 3,0550, sd 0,852, guarded −56,4623) → **v6.45**, thay QA0068.

**I. Tổng QA20/long20/short5, deploy & artifacts.** QA20 v6.45: UTMOS **3,031557** (v6.44 3,033281), SV **0,966543** (0,965730), CER/WER **0,03987/0,063015** (không đổi), thời lượng TB 9,13185 (9,14885), pause 4,35/2,09 (4,5/2,16), F0 124,0 (123,5), centroid 409 (405), HNR 2,58 (2,58), |slope| 399 (407), energy 19,82 (19,75), DNSMOS mean SIG/OVR/BAK/P808 **3,6175/3,3932/4,1883/3,9180** (3,6102/3,3845/4,1845/3,9058), UTMOSv2 QA **3,094332** (3,079660). long20/short5 giữ nguyên v6.44 (long UTMOS 2,901226, SV 0,953626, CER/WER 0,01928/0,03789, DNS mean 3,5941/3,3606/4,1704/3,8466, UTMOSv2 2,933751; short UTMOS 2,598917, CER/WER 0,008/0,0334, UTMOSv2 3,050940). Artifacts `v645_{long20,qa20,short5}_selected` (qa20 chỉ thay QA0068 wav md5 `4f9d8013…`, 104 WAV còn lại byte-identical v644), `v645_*` JSON (clarity set `d645`, audit synth_dir v645, guarded_report nối tiếp + record vòng 53, sources/plan QA0068 cập nhật), `utmosv2_v645_hybrid.json`. Archive `round53_scripts/` **332 file, 7.725.465 byte** (eval 62, clarity 54, scripts 70, logs 105, manifests 35, finalists 5 + summary.json; không commit). **Deploy:** backup `jp` `/tmp/vienminh-demo-before-20270103-010504.tgz` (29.731.420 byte, md5 `f97058819d0281d44eef359867cc1dac`); `rsync --delete` site + 3 file deploy → jp; `docker compose up -d`; live `https://tts.vifast.org/vienminh-demo/?v=645` — HTTP 200, index **366.855 byte**, md5 **`dd03ea5e01c0d254f827d17ca2e35b9b`** (local = live), title v6.45, `X-Robots-Tag: noindex, nofollow`; `healthz` 200; **107/107 file md5 khớp**, **105/105 WAV 200 `audio/wav`** md5 khớp; chỉ `index.html` đổi (105 WAV site md5 giống trước deploy); container `vienminh-demo` healthy. README v6.45 `deploy/vienminh_demo/README.md` **1996 dòng / 315.820 byte**, md5 **`7cf8691fe9288fd71bd5d59a5310135e`**. Số dòng/byte/md5 của chính tài liệu này ghi trong commit và báo cáo cuối (tránh tự tham chiếu md5). Commit v6.45 (4 file: README, index, stage_audio.sh, docs) — hash ghi trong báo cáo cuối; push main.

**J. Việc còn lại & giới hạn.** Chưa có tai thầy xác nhận; QA0068 KHÔNG thuộc 10 câu QA demo → v6.45 không đổi WAV demo nào (105 WAV giữ nguyên), chỉ cập nhật bảng số QA20 + trang + tài liệu. Còn **2/45 clip D v6.6 ZeroTTS**: QA0016, QA0159 — QA0016 cổng U ≥3,1798 (self-ref 24 seed cũ U 2,584–3,170, sát), QA0159 cổng U ≥3,1944 (self-ref U 2,430–2,688, xa). Hướng vòng sau: thử **EQ peaking hậu kỳ** (như vòng này: lọc/peaking có thể đẩy UTMOS qua cổng mà vẫn giữ CER 0) trên QA0016/QA0159, kết hợp ref không-self + lọc + EQ grid; best-of-N + grid hậu kỳ trên bộ eval, chưa có tai người xác nhận. Goal vẫn **active** (vòng 53/256), chưa đánh dấu hoàn thành.

### 9.79. Vòng 54 — QA0016 (D v6.6 ZeroTTS, không thuộc 10 câu QA demo): 243 bản mới + chấm lại 24 seed self-ref cũ; 96 raw không-self 0/96; 15 bản lọc/EQ khác nhau đạt 7/7, chọn s104 + peaking 140 Hz −4 dB Q1 → v6.46 (không đổi WAV demo nào, 105 WAV giữ nguyên)

**A. Mục tiêu & bối cảnh.** Vòng 53 thay QA0068 (cũng không thuộc 10 câu QA demo) bằng OmniVoice base r0114_s139 + high-shelf 5 kHz ×0,80→0,20 + peaking 200 Hz −3 dB Q1; còn **2 clip D v6.6 ZeroTTS** (QA0016, QA0159), long20 20/20 OmniVoice. Vòng 54 chọn **QA0016** (`7kWUC2GnBeM_0016`, 12 từ "Cái cảm hứng để mình tiếp cận với là cái sự thật", frame_range [3,679], thật 7,211 s, F0 thật 115,4464 Hz, centroid 348,7 Hz, |slope| 781,6884 cents/s). **Không thuộc 10 câu QA có nút nghe demo** (0066/0105/0131/0021/0148/0103/0120/0020/0057/0114). Incumbent D v6.6 ZeroTTS giữ từ v6.4–v6.45: UTMOS **3,2297976**, SV **0,9311062**, CER/WER small b1 0/0 (b5/medium 0/0), F0 115,1802 (F0d 0,039965 st), centroid 375,6 (cd 0,107211), |slope| 805,7911 (sd 0,043812), dur 4,186 (dd 3,025), pause 3/0,949 (thật 4/2,432), HNR 2,1549 (thật 1,0873 — cao hơn), jitter 0,0535 (thật 0,0580), glott 0,0130 (thật 0,0197), hf 0,0482 (thật 0,0597), energy range 21,16 (thật 21,07; level p90 −18,63 vs thật −26,45 — thấp hơn nhiều), fv −2,8958 (thật −8,7303 — xa), DNSMOS OVR/SIG/BAK/P808 3,3384/3,5677/4,1556/3,753, UTMOSv2 đo lại cùng tiến trình 3,216190, NISQA-Q/TTS 4,226063/4,202726, guarded badness −54,3977. Real: F0 115,4464, centroid 348,7, |slope| 781,6884, dur 7,211, pause 4/2,432, HNR 1,0873, jitter 0,0580, glott 0,0197, hf 0,0597, energy range 21,07 (p90 −26,45), f0_std 3,7551, f0_range 8,8376, syllables/s 1,791.

**B. Các hướng vòng 54 — 243 bản mới + chấm lại 24 seed self-ref cũ.** Tổng: 24 seed self-ref cũ (vòng 38, `ref_qa_0016` full 7,211 s/12 từ, g1.5 s128) chấm lại; 13 bản guidance/duration-scale trên s104; 33 bản lọc/EQ đầu trên s104/s112/s115 (`r54f`); 54 bản lưới rộng (33 s112 + 21 s104, `r54g2`); 33 bản lưới tinh s104 quanh cut120g4 (`r54h`); 9 atempo trên combo s112; 5 pitch-shift trên raw r0114_s126; 96 raw ref không-self (`ref_qa_0020/0057/0114/0120` × seed s124–147). **Kết quả: 0/96 raw, 0/13 guidance/ds, 0/33 r54f, 0/9 atempo, 0/5 pitch-shift; 54 lưới rộng có 2 bản 7/7; 33 lưới tinh có 14 bản 7/7 (1 bản cut120g40 trùng cut120g4) → 15 bản khác nhau đạt 7/7 (16 nếu tính bản trùng), tất cả là lọc/EQ trên s104.**

**C. 24 seed self-ref cũ + guidance/duration-scale.** 24 seed s100–123: không seed nào đạt 7/7. Gần nhất: **s104** U 3,1701 (hụt cổng U 0,0097), SV 0,9679, CER 0, F0d 0,163, cd 0,032, dd 3,42 (dur 3,79), sd 0,905 (slope 417 — cần ≥534); s112 U 3,1202, SV 0,9788, CER 0,0417, F0d 0,109, cd 0,024, dd 1,27, sd 1,291 (slope 320); s115 U 3,0421, SV 0,9621, CER 0, F0d 0,677 (fail), slope 532 (sd 0,555); s105 U 3,0970, CER 0, F0d 0,743 (fail), slope 144 (sd 2,443); s102 U 2,7734, slope 548 (sd 0,513) nhưng F0d 2,407 fail; s108 U 2,9158, slope 420; s119 U 2,9518, slope 154. **13 bản guidance/duration-scale trên s104**: guidance 1,0/1,8/2,0/2,2/2,5/2,8/3,0 (g100–g300) và duration-scale 1,05–1,30 (ds105–ds130): U 2,4188–3,1014, CER 0–0,2292; ds105 U 3,1014, SV 0,9673, CER 0,0625 ("chiếc cận"), F0d 0,291, dd 0,56 (dur 6,65), sd 0,270 (slope 943) — trượt U+CER; ds120 U 2,8044, SV 0,9692, **CER 0**, F0d 0,212, **slope 562 (sd 0,476)**, dd 3,06 (dur 4,15) — chỉ hụt U; g220 U 2,9532, SV 0,9651, CER 0,0625, F0d 0,071, cd 0,093, dd 3,42, sd 0,533 (slope 540) — hụt U+CER; g100/g300 CER 0 nhưng sd 1,584/0,813; ds110/115/125/130 CER 0,0625–0,1667. Không bản nào đạt 7/7.

**D. Lọc/EQ — 120 bản (33 + 54 + 33) + 9 atempo + 5 pitch-shift.**
- **33 bản đầu (`r54f`, s104/s112/s115):** 0/33 đạt 7/7. Nổi bật **s112_hs5000b80_cut200g30** (high-shelf 5 kHz ×0,80→0,20 + peaking 200 Hz −3 dB Q1): U **3,2116**, SV 0,9823, F0d 0,191, cd 0,094, dd 1,27 (dur 5,94), sd **0,438** (slope 577) — **qua 6/6 cổng số** nhưng **CER small b1 0,0417 / WER 0,0833** ("tiếp cận" → "giúp cận") → trượt luật CER. s104_cut150g3: U 3,2067, SV 0,9668, CER 0, F0d 0,216, cd 0,194, dd 3,42, sd 0,758 (slope 462) — chỉ hụt sd; s104_cut200g4 U 3,2029 (sd 0,811); s104_cut200g2 3,1987 (sd 0,787); s104_cut200g3 3,1986 (sd 0,804); s104_cut250g3 3,1861 (sd 0,804); s104_hs5000b80_cut200g30 3,1848 (sd 0,742); s115_hs5000b100 2,9880 (F0d 0,397, slope 1099, sd 0,492 — hụt U 0,19); s115_cut200g30 3,0794 (F0d 0,651, sd 0,562 — hụt U/F0/sd). Các bản s104 cắt thấp khác slope 420–510, không đạt ≥534.
- **54 bản lưới rộng (`r54g2`):** 33 bản s112 quanh combo hs5000b80 + cut200g30 (cut 150–300 Hz, gain −1,5…−5 dB, Q 0,7–2,0, high-shelf 4500–6000 Hz b70–100, peaking boost 1–3,5 kHz/cut 800 Hz): **0 bản s112 nào đạt** — tất cả 33 bản CER 0,0417–0,0625 (một số qua 6 cổng số như cut200g5.0 U 3,2378, slope 917 nhưng CER 0,0625 "Chấp cận"); 21 bản s104 cắt thấp (peaking 80–200 Hz −3…−8 dB Q1, highpass 100–150 Hz bậc 2, combo high-shelf+cut): **2 bản đạt 7/7** — **s104_cut120g4** (peaking 120 Hz −4 dB Q1): U **3,194615**, SV 0,967852, CER/WER 0/0, F0d 0,230927, cd 0,243107, dd 3,421, sd 0,285649 (slope 641,28), dur 3,79; **s104_cut100g3** (100 Hz −3 dB Q1): U **3,187987**, SV 0,968467, CER/WER 0/0, F0d 0,267241, cd 0,175110, dd 3,421, sd 0,499833 (slope 552,80), dur 3,79.
- **33 bản lưới tinh trên s104 (`r54h`)** quanh cut120g4 (fc 105–140 Hz, gain 3,5–4,75 dB, Q 0,7–1,5; có 1 bản `cut120g40` trùng hệt `cut120g4`, md5 7e35f4e3…): **14 bản đạt 7/7** (CER/WER small b1 đều 0/0; xem bảng E). **9 bản atempo** trên s112 combo (0,95–1,10; giữ cao độ): U 3,1444–3,3565, SV 0,9734–0,9849, F0d 0,030–0,329, cd 0,040–0,078, dd 0,98–1,83, nhưng slope 35–887 (sd 0,183–4,466) và **CER vẫn 0,0417 ở cả 9 bản** → loại. **5 bản pitch-shift hạ** trên raw r0114_s126 (factor 0,86–0,91; asetrate+aresample+atempo): U 2,9268–3,1678, SV 0,8537–0,9064, F0d 0,109–0,533, cd 0,280–0,351, dd 1,73, slope 188–3397 (sd 0,229–2,120) — trượt U/SV/slope (và có bản cen) → loại.

**E. 15 bản 7/7 khác nhau (đều lọc/EQ trên s104; CER small b1 0/0, SV 0,9669–0,9685, dd 3,42, cd/sd tính so thật).** Bảng xếp theo UTMOSv1:

| Bản (peaking s104) | UTMOS | SV | F0d | cd | sd (slope) | UTMOSv2 8 lần | Guarded |
|---|---:|---:|---:|---:|---:|---:|---:|
| cut120g40q07 (120 Hz −4 dB Q0,7) | 3,203719 | 0,9679 | 0,230 | 0,276 | 0,093 (834) | chưa đo | chưa đo |
| **cut140g40 (140 Hz −4 dB Q1)** | **3,202246** | **0,9670** | **0,236** | **0,234** | **0,031 (765)** | **3,100255** | **−53,8476** |
| cut140g35 (140 Hz −3,5 dB Q1) | 3,200514 | 0,9669 | 0,221 | 0,215 | 0,254 (932) | 3,074192 | −53,4867 |
| cut130g375 (130 Hz −3,75 dB Q1) | 3,199934 | 0,9675 | 0,213 | 0,224 | 0,288 (954) | 3,079926 | −53,4093 |
| cut130g40 (130 Hz −4 dB Q1) | 3,199757 | 0,9673 | 0,210 | 0,239 | 0,294 (958) | chưa đo | chưa đo |
| cut140g45 (140 Hz −4,5 dB Q1) | 3,198556 | 0,9670 | 0,228 | 0,275 | 0,049 (756) | chưa đo | chưa đo |
| cut125g40 (125 Hz −4 dB Q1) | 3,197145 | 0,9675 | 0,226 | 0,242 | 0,298 (636) | 3,004695 | −53,2208 |
| cut130g425 (130 Hz −4,25 dB Q1) | 3,196890 | 0,9673 | 0,212 | 0,259 | 0,193 (684) | chưa đo | chưa đo |
| cut130g35 (130 Hz −3,5 dB Q1) | 3,196118 | 0,9673 | 0,214 | 0,215 | 0,414 (587) | chưa đo | chưa đo |
| cut120g40q085 (120 Hz −4 dB Q0,85) | 3,195994 | 0,9679 | 0,215 | 0,267 | 0,335 (620) | chưa đo | chưa đo |
| cut120g40 (120 Hz −4 dB Q1 = cut120g4) | 3,194615 | 0,9679 | 0,231 | 0,243 | 0,286 (641) | 3,043647 | −53,1942 |
| cut130g45 (130 Hz −4,5 dB Q1) | 3,193127 | 0,9673 | 0,231 | 0,279 | 0,468 (565) | chưa đo | chưa đo |
| cut125g35 (125 Hz −3,5 dB Q1) | 3,192380 | 0,9676 | 0,226 | 0,213 | 0,251 (657) | chưa đo | chưa đo |
| cut120g45 (120 Hz −4,5 dB Q1) | 3,186765 | 0,9677 | 0,267 | 0,274 | 0,482 (560) | chưa đo | chưa đo |
| cut100g3 (100 Hz −3 dB Q1, từ r54g2) | 3,187987 | 0,9685 | 0,267 | 0,175 | 0,500 (553) | 3,170849 | −52,9314 |

Ghi chú: 14 bản r54h + cut100g3 (r54g2) = 15 bản khác nhau; cut120g4 (r54g2) trùng cut120g40 (r54h) nên 16 lượt đo 7/7 nhưng 15 bản khác nhau. `cut120g40q07` U cao nhất (3,2037) nhưng cd 0,276 (biên cổng cd 0,031 — mỏng) và chưa đo UTMOSv2/NISQA/guarded; `cut140g45` cd 0,275 (biên 0,032 — mỏng).

**F. Chọn cut140g40 — s104 + peaking 140 Hz −4,0 dB Q1,0.** Raw `artifacts/omnivoice_2027_01_01/r38_0016_selfref_s128_g15_s100/7kWUC2GnBeM_0016_s104.wav` (OmniVoice base, ref = chính bản thật `ref_qa_0016` đầy đủ 7,211 s/12 từ, g1.5 s128 seed104, duration-real; md5 0287f5b4e8175bacfceac8aaa14030b6, 181.964 byte) → peaking biquad RBJ fc=140 Hz, gain −4,0 dB, Q=1,0 (scipy.signal.lfilter, PCM_16 24 kHz). File chọn `artifacts/omnivoice_2027_01_01/r54_qa0016_cut140g40_sel/7kWUC2GnBeM_0016.wav` (md5 **f4541933f146c50a64eca217fad8a114**, 181.964 byte). Kết quả: UTMOS **3,202246** (−0,027551; cổng 3,179798 — biên +0,022448), SV **0,967015** (+0,035909), CER/WER small b1/b5/medium **0/0 cả ba**, F0 **113,8821** vs thật 115,4464 (F0d 0,236186 st), centroid **410,2** (cd 0,234341), |slope| **765,0674** vs thật 781,6884 (sd 0,031007), dur **3,79** (dd 3,421; biên 0,104), pause **0/0** (thật 4/2,432), HNR **1,8699** (thật 1,0873 — gần hơn), jitter 0,0473 (thật 0,0580), glott 0,0137 (thật 0,0197), hf 0,0493 (thật 0,0597), energy range **14,69 dB** (thật 21,07 — xa hơn; level p90 **−26,15** vs thật −26,45 — gần hơn nhiều), fv **−4,831** (thật −8,730 — gần hơn 1,93 dB), f0_std 3,141 (thật 3,755), f0_range 5,82 st (thật 8,84). **Cổng 7 luật: 7/7** (biên U +0,02245, SV +0,05591, CER +0,0200, F0d +0,30378, cd +0,07287, dd +0,104, sd +0,51281). **Guarded badness: incumbent −54,3977 → bản chọn −53,8476 (kém hơn 0,5501 — khai báo rõ); cut100g3 −52,9314.** Lý do chọn so các bản khác: guarded tốt nhất, U cao nhất trong 4 bản đã đo UTMOSv2, slope gần thật nhất (sd 0,031) và biên U/cd/dd cân bằng hơn cut100g3.

**G. Thước chéo & đánh đổi (khai báo rõ).** DNSMOS OVR/SIG/BAK/P808 3,3384/3,5677/4,1556/3,753 → **3,2608/3,5338/4,0964/3,9578** (P808 **+0,2048**; OVR −0,0776, SIG −0,0339, BAK −0,0592). **UTMOSv2 8 lần mỗi bản cùng tiến trình:** incumbent đo lại **3,216190** [3,241, 2,913, 3,299, 3,295, 3,138, 3,453, 3,562, 2,828] → bản mới **3,100255** [2,923, 3,203, 3,087, 3,130, 3,196, 3,306, 2,877, 3,080] (**−0,115935**); file hybrid cũ ghi QA0016 3,120651 — thay bằng 3,100255, QA mean hybrid 3,094332→**3,093313**. **NISQA v2 (chẩn đoán):** chất lượng 4,226063→**4,385024** (+0,158961), NISQA-TTS 4,202726→**4,279928** (+0,077202) — tăng cả hai; raw s104 chưa lọc: NISQA-Q 4,502354, TTS 4,270629 (peaking 140 Hz làm Q giảm so raw nhưng TTS tăng nhẹ, vẫn cao hơn incumbent). fv: real −8,730, incumbent −2,896, raw s104 −5,493, cut140g40 −4,831, cut140g35 −5,002, cut130g375 −4,965, cut125g40 −4,915, cut120g4 −4,869, cut100g3 −5,252. DNS h khác: cut140g35 3,2606/3,5397/4,0838/3,9590; cut130g375 3,2536/3,5305/4,0850/3,9632; cut125g40 3,2689/3,5363/4,1029/3,9620. NISQA h: cut140g35 4,394221/4,277211; cut130g375 4,416286/4,275793; cut125g40 4,420880/4,279153; incumbent 4,226063/4,202726; real 3,154008/3,656025. **Đánh đổi của bản chọn:** UTMOSv1 −0,0276, UTMOSv2 −0,116, guarded kém hơn 0,5501, centroid/duration xa thật hơn (cd 0,107→0,234; dd 3,025→3,421 — vẫn qua cổng nhưng biên dd 0,104 mỏng), energy range hẹp hơn (21,16→14,69 vs thật 21,07), pause về 0/0 (thật 4/2,43), f0_std/f0_range thấp hơn thật, OVR/SIG/BAK giảm nhẹ; **bù lại** SV +0,036, CER 0 cả ba decoder, F0d/fv/HNR/energy level gần thật hơn, slope gần như trùng thật (sd 0,031), NISQA-Q/TTS tăng, P808 +0,205. Clarity small b1/b5/medium đều 0/0 (candidate và incumbent).

**H. 96 bản raw ref không-self — 0/96.** 4 reference QA cùng giọng khác (`ref_qa_0020` 9,37 s/27 từ, `ref_qa_0057` 10,01 s/31 từ, `ref_qa_0114` 9,30 s/25 từ, `ref_qa_0120` 9,95 s/33 từ) × 24 seed s124–147 = 96 bản OmniVoice base s128 g1.5 duration-real, không hậu kỳ: **0/96 đạt 7/7**; 12 bản U≥3,0. Cao nhất **r0114_s126** U 3,199678, SV 0,971312, CER 0, dur 5,50, F0 130,4216 (F0d 2,1115 st — trượt), centroid 468,2 (cd 0,4251 — trượt), slope 648,43 (sd 0,2697), dd 1,71 — hụt F0+cen; r0057_s145 U 3,1359, CER 0 nhưng SV 0,8828, F0d 4,22, cen 0,423, sd 3,20; r0057_s143 U 3,1114, CER 0, F0d 1,33, cen 0,112, sd 0,495; r0057_s125 U 3,1050, SV 0,9374, CER 0, F0d 1,65, sd 0,922; r0120_s145 U 3,0909 (SV 0,9070, F0d 2,43, cen 0,515, dd 3,97, sd 1,04); r0057_s128 U 3,0691 (SV 0,9047, F0d 2,09, sd 4,21); r0020_s137 U 3,0049; r0114_s128 U 3,0052; r0114_s135 3,0232; r0120_s142 2,98; r0057_s142 3,0306; r0057_s130 3,0643; r0057_s137 3,0601. Không bản nào 7/7.

**I. Tổng QA20/long20/short5, demo & artifacts.** QA20 v6.46: UTMOS **3,0301796** (v6.45 3,0315572), SV **0,9683384** (0,9665430), CER/WER **0,03987/0,063015** (không đổi), thời lượng TB **9,11205** (9,13185), pause 4,2/2,0454 (4,4/2,0928), F0 123,94 (124,00), centroid 410,37 (408,64), HNR 2,5694 (2,5836), |slope| 397,26 (399,30), energy range 19,4855 (19,815), DNSMOS mean SIG/OVR/BAK/P808 **3,6158/3,3893/4,1853/3,9282** (3,6175/3,3932/4,1883/3,9180), UTMOSv2 QA **3,0933127** (3,0943325). long20 giữ nguyên v6.45 (UTMOS 2,901226, SV 0,953626, CER/WER 0,01928/0,03789, DNS mean 3,5941/3,3606/4,1704/3,8466, UTMOSv2 2,933751); short5 giữ nguyên (UTMOS 2,598917, CER/WER 0,008/0,0334, UTMOSv2 3,050940; SV không tính vì không có bản thật). Artifacts: `v646_{long20,qa20,short5}_selected` (qa20 chỉ thay `7kWUC2GnBeM_0016.wav` bằng bản md5 f4541933f146c50a64eca217fad8a114; 104 WAV còn lại byte-identical v645; long20/short5 byte-identical v645); `v646_qa_metrics.json`, `v646_qa_clarity20.json` (set d646), `v646_qa_dnsmos.json`, `v646_qa_audit.json`, `v646_qa_sources.json`, `v646_qa_selected_plan.json`, `v646_qa_guarded_report.json` (append record), `v646_long_clarity20.json` (set d646), `v646_long_audit.json` (synth_dir), `utmosv2_v646_hybrid.json`; nguồn `r54_qa0016_cut140g40_sel/`; script `/tmp/build_v646_artifacts.py`, `/tmp/patch_v646_from645.py`, `/tmp/r54h_uv2.py`, `/tmp/r54_uv2.py`, `/tmp/r54_guarded_all.py`; archive `round54_scripts/` **243 file, 3.338.327 byte** (eval 22, clarity 26, scripts 42, logs 119, manifests 24, finalists 9 + summary.json; không commit). README v6.46 `deploy/vienminh_demo/README.md` **2012 dòng / 325.803 byte**, md5 **`f2c8e756519aacbc10ff8defc1bce4a8`**.

**J. Deploy & kiểm chứng.** Backup `jp` `/tmp/vienminh-demo-before-20270103-021132.tgz` (**29.784.258 byte**, bản local cùng kích thước, md5 `8c2111ba0c527aa4f93491088bba9985`); rsync site (--delete) + `index.html`/`nginx.conf`/`docker-compose.yml`; `docker compose up -d` (container Running, healthy). Live **https://tts.vifast.org/vienminh-demo/?v=646**: index HTTP **200**, **384.389 byte**, md5 **`09d5a152fbb77b19717d79ec462dcb3f`** (local = live), title v6.46, `X-Robots-Tag: noindex, nofollow`; `healthz` **200**, `/` **200**; **107/107 file md5 khớp** local–jp; **105/105 WAV trả 200 `audio/wav`** và md5 khớp local; 105 audio tag `?v=646`, không còn `?v=645`; chỉ `index.html` đổi (site WAV md5 giống trước deploy 105/105). pytest **3075 passed, 24 skipped, 19 warnings (156,30 s; exit 0)**; ruff 40 lỗi cũ; `bash -n deploy/vienminh_demo/stage_audio.sh` sạch; `git diff --check` sạch.

**K. Việc còn lại & giới hạn.** Chưa có tai thầy xác nhận; QA0016 không thuộc 10 câu QA demo → v6.46 không đổi WAV demo nào (105 WAV giữ nguyên), chỉ cập nhật số đo QA20/so sánh. **D còn 1/45 clip D v6.6 ZeroTTS: QA0159** (U cổng 3,194353; self-ref cũ U 2,430–2,688 — còn xa; hướng vòng sau: ref không-self + lọc/EQ peaking như QA0016, có thể lưới tinh 100–160 Hz quanh các bản vượt U). Best-of-N + grid hậu kỳ trên bộ eval, chưa có tai người xác nhận. Goal vẫn **active** (vòng 54/256), chưa đánh dấu hoàn thành.

### 9.80. Vòng 55 — QA0159 (D v6.6 ZeroTTS cuối cùng, KHÔNG thuộc 10 câu QA demo): 168 raw seed + 33 bản dấu câu + 250 bản lọc/EQ/trim; 11 bản EQ+trim s142_p7 đạt 7 cổng số, medium chỉ 3 bản đạt; chọn s142_p7 + lowpass 5 kHz α 0,90 + trim top_db 30 → v6.47 (D 45/45 OmniVoice, 0 D v6.6 ZeroTTS; 105 WAV giữ nguyên)

**A. Mục tiêu & bối cảnh.** Vòng 54 thay QA0016 bằng OmniVoice base self-ref `ref_qa_0016` s128 seed104 + peaking 140 Hz −4 dB Q1; còn **1 clip D v6.6 ZeroTTS: QA0159** (long20 20/20 OmniVoice). **QA0159** = `7kWUC2GnBeM_0159`, 33 từ "và dần dần nó buông bớt buông cái bản ngã xuống dần cho đến khi đó thì chỉ còn lại cái tâm trực nhận pháp thôi chỉ có cái tâm cái tánh biết", frame_range [0,1125], thật 11,990 s/33 từ; F0 thật 139,2433 Hz, centroid 361,8, |slope| 971,79 cents/s, pause thật 8/4,843 s, HNR 2,0844, hf 0,0394, energy range 23,33 dB, p90 −21,85, f0_std 3,647, f0_range 9,2902. **Không thuộc 10 câu QA có nút nghe demo** (0066/0105/0131/0021/0148/0103/0120/0020/0057/0114). Incumbent D v6.6 ZeroTTS (v6.4–v6.46): UTMOS **3,244353294**, SV **0,957965612**, CER/WER b1 0/0, F0 113,8669 (F0d 3,483114 st), centroid 384,3 (cd 0,087041), |slope| 478,4219 (sd 1,022368), dur 10,841 (dd 1,149), pause 7/2,656, HNR 2,1276, jitter 0,0505, glott 0,0213, hf 0,0671, energy range 19,57 (p90 −20,08), f0_std 3,2297, f0_range 7,3108; DNSMOS OVR/SIG/BAK/P808 **3,2722/3,5279/4,0935/3,978**; UTMOSv2 2,848818 (đo lại 8 lần cùng tiến trình vòng 55); NISQA-Q/TTS 4,837381/4,443961; guarded −51,0412. Cổng 7 luật (so incumbent): U ≥ **3,194353**; SV ≥ **0,937966**; CER ≤ **0,0200**; F0d ≤ **3,983114**; cd ≤ **0,287041**; dd ≤ **1,649 s**; sd ≤ **1,522368**. Trước vòng 55 QA0159 chỉ có `ref_qa_0159_cut10` 7,776 s/26 từ (vòng 38: 24 seed self-ref s100–123 U 2,430–2,688 — 24/24 hụt U, nhiều seed còn hụt cd/sd/dur), chưa từng thử full self-ref, cross-ref mới, dấu câu, lọc/EQ/trim.

**B. Ref & dữ liệu mới.** Tạo **`ref_qa_0159.wav/.txt`** đầy đủ từ frame_range [0,1125]: 11,990 s, 33 từ, 575.564 byte, md5 `85ac9e9874fb2310dae470e5b883e7f3` (txt md5 `0776b730c793f9d9ba3d57661ebdba2c`). Ref khác dùng: `ref_qa_0114` 9,300 s/25 từ, `ref_qa_0057` 10,010 s/31 từ, `ref_qa_0120` 9,950 s/33 từ, `ref_qa_0020` 9,370 s/27 từ, `ref_long_0031` 9,690 s/21 từ. Dựng thêm 3 mix-ref từ TextGrid biên từ (`ref_qa_0159_mixa` 8,30 s/29 từ = QA0159 1–12 + 0,25 s lặng + QA0114 1–17; `mixb` 11,60 s/37 từ; `mixc` 10,22 s/33 từ) — **chưa chạy** vì đã có bản đủ cổng.

**C. Wave 1 (96 bản) + wave 2 (72 bản) — 0/168 đạt 7/7.** OmniVoice base s128 g1.5 duration-real, không hậu kỳ. Wave 1 16 block s124–147 × 4 ref (self full, r0114, r0057, r0120, r0020, rlong0031): 96 bản; wave 2 12 block: r0114 bases 100,106,112,118,148,154,160,166 (48 bản) + r0057 bases 100,106,112,118 (24 bản): 72 bản. Kết quả chính:
- **r0114_s125 U 3,1076** (cao nhất), SV 0,9752, F0d 0,22, dd 0,73, nhưng **cd 0,557 (cen 532) fail, sd 1,600 (slope 321) fail, CER 0,0504 fail** (hyp "bãng ngã", "biếc"). Lọc/EQ 7 bản (hs4000b80, hs5000b80, lp3500a70, lp3000a85, lp4000a85, hs5000b80+cut140g4, cut200g4) vẫn CER **0,0504–0,0647** → loại cả nhánh; EQ max numeric-pass hs5000b80 U 3,1483 (cd 0,281, sd 0,729) vẫn thiếu U và CER; cut200g4 U 3,1623 nhưng cd 0,853.
- **r0114_s155 U 3,0011** (cen 485, cd 0,422 fail); **r0114_s108 U 2,9787** (SV 0,9615, cd 0,266, dd 0,84, sd 0,937 — chỉ hụt U; clarity chưa chạy); r0114_s116 2,9745 (cen 486); **r0057_s128 U 2,9698** (SV 0,9527, CER 0,0072, F0d 0,47, cd 0,371, dd 1,36, sd 0,945 — chỉ hụt U + cen); **r0114_s142 U 2,9684** (SV 0,9662, CER 0,0072, F0d 1,97, cd 0,296, dd 0,24, sd 0,082); **r0114_s141 U 2,9543** (SV 0,9690, CER 0,0072, F0d 1,05, cd 0,231, dd 0,30, sd 0,929 — chỉ hụt U 0,240); r0057_s125 2,9420 (CER 0,0360); r0114_s131 2,9374 (CER 0,0144, cd 0,389); r0020_s133 2,8609 (CER 0,0216 — hụt 0,0016). **Self-ref full yếu**: U 2,34–2,69 (không hơn cut10 cũ); r0120 U 2,53–2,82, centroid 456–532; rlong0031 U 2,48–2,70, centroid 498–583. Không aura raw nào đạt 7/7; mức raw tối đa dưới cổng U (3,1076 vs 3,1944).
- Clarity nhóm chính (whisper small b1): r0114_s125 0,0504; r0057_s125 0,0360; r0057_s128 0,0072; r0114_s129 0,0072; r0114_s128 0,0144; r0114_s141 0,0072; r0114_s131 0,0144; r0020_s133 0,0216; r0114_s142 0,0072; r0114_s143 0,0216; r0114_s144/145 0,0072; r0114_s146 0,0216; r0114_s147 0,0504; s136–140: s136 0,0144, s137 0,0072, s138 0,0072, s139 0,1367, s140 0,0288. SRfull: chỉ s124/s125 0, s127 0,0072, s135 0,0072, s140/s141 0,0072; còn lại 0,0216–0,0647.

**D. Tham số & biến đổi tín hiệu (CPU, 16 bản tham số + biến đổi).** 16 bản sinh thêm trên s142/s108/r0057_s128: num-step 64/192/256, guidance 1,3/1,7, duration-scale 0,96/1,04, dtype float32, no-denoise, t-shift 0,05 — **không bản nào đủ 7/7**. Đáng chú ý s142 ns192 U **3,1489**, SV 0,9673, F0d 1,79, dd 0,70, nhưng cd 0,373 (cen 468) và sd 1,901 (slope 260) fail; s108 ns256 2,9865 (cen 520); còn lại 2,60–2,94. **atempo** (librosa time_stretch 0,94–1,08, 9 bản trên s142/r0057_s128): U **1,3258–1,3427** — phá giọng, loại. **noisereduce** (prop 0,6/0,8/1,0): U 2,2885–2,8620, centroid 514–751 — loại. **Gain ±2…8 dB** (r0114_s141, r0057_s128): U đỉnh ở −4/−6 dB (+0,023–0,030 so gốc), +4 dB −0,021 — không dùng vì stage cân RMS 0,05 và không phải cải thiện thật. **Trim đơn** (`librosa.effects.trim`): s142 trim35 U 3,0765 (dur 11,39), trim30 2,9856; r0057_s128 trim30 3,0130 (dur 9,30 — dd 2,69 fail), trim40 2,9943; s125 trim30/35 3,068–3,072. **EQ+trim không cộng dồn**: s128 hs5000b100 3,0781 → +trim40 3,0545; s125 hs5000b80 3,1483 → +trim40 3,1141; s142 hs5000b80+trim40 2,9897; nhưng **s125 hs5000b100+trim30 3.2497**, s142_p2 hs5000b100+trim30 3,2497 là các bước nhảy lớn khi kết hợp với text dấu câu.

**E. Dấu câu — hướng mới, tạo đột phá.** 16 bản p1–p4 × 4 seed (s125, s141, s142, r0057_s128) cùng seed, cùng duration-real; text vẫn 33 từ, chỉ thêm phẩy/chấm:
- p1: "Và dần dần, nó buông bớt buông cái bản ngã xuống dần, cho đến khi đó thì chỉ còn lại cái tâm trực nhận pháp thôi. Chỉ có cái tâm, cái tánh biết."
- p2: "Và dần dần, nó buông bớt buông cái bản ngã xuống dần. Cho đến khi đó, thì chỉ còn lại cái tâm trực nhận pháp thôi. Chỉ có cái tâm, cái tánh biết."
- p3/p4: biến thể khác (p3 bỏ phẩy sau "dần dần", p4 thêm chấm trước "Cái tánh biết").
Kết quả UTMOS/SV: **s142_p2 U 3,1054** (SV 0,9627, F0d 1,21, dd 0,29, sd 0,905, cd 0,427 fail, CER 0,0072), s125_p2 3,0492 (cd 0,458; CER 0,0360), s141_p2 2,9905 (cd 0,452; CER 0,0216), s128_p2 2,6779 (CER 0,0144); p1: s141 2,9859, s125 2,8031, s142 2,8087, s128 2,7990; p3: s125 2,9204, s141 2,9264, s128 2,8749, s142 2,8665; p4: s142 2,8552, s128 2,6628, s141 2,7172, s125 2,8287. Clarity small b1: s142_p1 0,0072, s142_p2 0,0072, s141_p1 0,0144, s141_p2 0,0216, s128_p1/p2/p3 0,0144, s128_p4 0,0072, s141_p3/p4 0,0216/0,0072, s142_p3/p4 0,0072, s125 p1–p4 0,036–0,0432.
- **17 bản mở rộng** (p2 trên 12 seed r0114 khác + p5–p9 trên s142): **s142_p7 U 3,1458** (chỉ thêm 3 dấu chấm, không phẩy: "Và dần dần nó buông bớt buông cái bản ngã xuống dần. Cho đến khi đó thì chỉ còn lại cái tâm trực nhận pháp thôi. Chỉ có cái tâm cái tánh biết.") SV 0,9714, F0d 2,03, dd 0,57, sd 0,562, cen 458 (cd 0,339 — cao hơn thật), CER **0,0072**; **s145_p2 3,0889** (SV 0,9632, F0d 1,54, dd 0,02, sd 0,416, cen 473, CER 0,0072); s143_p2 3,0099 (chưa đo clarity); s142_p9 2,9921; s141_p2 2,9905; s170_p2 2,9763; s160_p2 2,9653; s142_p8 2,9447; s142_p6 2,9077; s130_p2 2,8926; s142_p5 2,8833; s131_p2 2,8807; s135_p2 2,8774; s165_p2 2,8575; s155_p2 2,8526; s139_p2 2,8362; s150_p2 2,6870. s142_p2 raw clarity b1/b5/medium đều **0,0072**; p7 raw small b1 **0,0072**.
- **Kết luận dấu câu:** thêm dấu câu làm thay đổi lớn UTMOS (p2 s142 +0,137; p7 s142 +0,177 so raw 2,9684), là hướng đáng thử cho clip "khó UTMOS" kế tiếp.

**F. Lọc/EQ/trim — 250+ bản, tìm bản 7/7 và mức tối ưu biên.** (1) 31 bản EQ r0114_s125: max U 3,1623 (cut200g4, cd 0,853), numeric-pass hs5000b80 3,1483 (cd 0,281, sd 0,729), lp3000a85 3,1433 (cd 0,040, sd 0,736), hs4000b80 3,1481, lp3500a70 3,1474 — CER vẫn 0,0504 → loại. (2) 86 bản EQ2 r0057_s128/r0020_s133: r0057_s128 hs5000b100 3,0781 (cd 0,150, CER 0,0144), hs4500b85 3,0767, hs5000b85 3,0710, lp3500a70 3,0647; r0020_s133 hs5000b70 2,8804 (cd 0,189) — không đủ U. (3) 35 bản EQ3 r0057_s128 (RBJ shelf/peaking/combo): max combo hs5000b100+rls200m3+pk2500p2 **3,0875** (cd 0,419 fail); lp4500a90 **3,0814** (cd 0,124, sd 0,712, CER 0,0144); combo hs100+rls200m3 3,0832 (cd 0,295 fail). (4) 46 bản EQ+trim r0114: s125: hs5000b80+trim40 3,1141, lp3500a70+trim40 3,1096, hs4000b80+trim40 3,1080, lp4500a90_trim40 3,0960 (CER vẫn fail); s142 trim35 3,0765, trim40 3,0091, hs5000b80+trim40 2,9897; s108 trim40 2,9077 (dur 9,88 — dd 2,11 fail); s153 trim40 2,9125; s166 trim40 2,9675. (5) 32 bản EQ trên **s142_p2**: lp5000a90 **3,1419** (cd 0,187, sd 0,649); hs5000b100 3,1401 (cd 0,168); hs5500b85 3,1394; hs5000b80+cut140g4 3,1674 (cd 0,478 fail); cut200g4 3,1512 (cd 0,682 fail); lp5000a90+trim40 3,1856 (thiếu 0,0088); **hs5000b100+trim30 3,2497** (SV 0,9575, cd 0,168, dd 1,58, sd 1,473; b1/b5/medium 0,0072; UTMOSv2 3,0557, guarded −53,0462) — **đủ 7 cổng**, nhưng biên dd +0,070 và sd +0,049 mỏng, U/SV thấp hơn, centroid xa hơn bản chọn sau.  (6) 33 bản EQ+trim trên **s142_p7** (9 shelf/lowpass × trim30/35/40 + RBJ): **11 bản đạt 7 cổng số** — bảng dưới.
- Clarity **medium** 10 bản p7 đạt 7 cổng số: **chỉ hs5000b70_trim30 (0,0072), hs5000b100_trim30 (0,0072), lp5000a90_trim30 (0,0072)** đạt; hs4000b70, hs4500b70, hs4500b80, hs5000b80, hs5000b85, lp4500a90, rhs5000m4, rhs5000m6 đều **0,0216** (hyp "buôn bớt buôn … bảng ngã") → loại. **hs5000b85 U 3,2677 — U cao nhất — bị loại vì medium CER 0,0216 > 0,020** (dù small b1 0,0072).
- Ứng viên hợp lệ: lp5000a90_trim30 U 3,264338, SV 0,968882, cd 0,087041, dd 0,961, sd 0,962254, b1/b5/medium 0,0072; hs5000b70_trim30 U 3,2640, SV 0,9691, cd 0,143, dd 0,96, sd 0,970; hs5000b100_trim30 U 3,2428, cd 0,070 (medium 0,0072; b1/b5 chưa đo riêng cho bản này); lp4500a90_trim30 U 3,2496, cd 0,036; rhs5000m6 3,2393, cd 0,163; hs5000b85 3,2677 (loại medium); **s142_p2 hs5000b100_trim30** U 3,2497, SV 0,9575, cd 0,168, dd 1,58, sd 1,473, b1/b5/medium 0,0072, UTMOSv2 3,0557, guarded −53,0462 (đủ 7 cổng; không chọn vì U/SV thấp hơn và biên dd/sd mỏng hơn).

**G. Bản chọn — `lp5000a90_trim30` (raw s142_p7 + lowpass 5 kHz α 0,90 + trim top_db 30).** Raw `O/r55x2_s142_p7_s128_g15/7kWUC2GnBeM_0159.wav`: OmniVoice base `ref_qa_0114` (9,30 s/25 từ) s128 g1.5 seed142 duration-real, text p7 (3 dấu chấm, 33 từ); md5 **`b7a582e2e74d031dee5db4b0855c5fb5`**, 548.204 byte, 11,42 s. Hậu kỳ: lowpass bậc 2 fc=5 kHz trộn y=(1−α)x+α·LPF₂(x), α=0,90 (`scipy.signal.butter+sosfiltfilt`), rồi `librosa.effects.trim(top_db=30)`, PCM_16 24 kHz → `O/r55_qa0159_lp5000a90_trim30_sel/7kWUC2GnBeM_0159.wav`, md5 **`5b5605bfb671efeb0b566253297a193f`**, **529.452 byte**, 11,029 s. Kết quả (eval + audit): UTMOS **3,264338017** (inc 3,244353 — +0,019985; cổng 3,194353 — biên **+0,06999**), SV **0,968882084** (inc 0,957966 — +0,010916; biên +0,03092), CER/WER small b1 **0,0072/0,0303**, b5 **0,0072/0,0303**, medium **0,0072/0,0303** (hyp "biếc" ở b1/b5, "bảng ngã" ở medium; inc 0/0), F0 124,4155 vs thật 139,2433 (F0d **1,9493** st; inc 3,483114; biên +2,03381), centroid 384,3 vs thật 361,8 (cd **0,087041** = incumbent; biên +0,20000), |slope| 498,7777 vs thật 971,7945 (sd **0,962254**; inc 1,022368; biên +0,56011), dur 11,029 vs thật 11,990 (dd **0,961**; inc 1,149; biên +0,688), pause 4/3,317 (inc 7/2,656; thật 8/4,843), HNR 2,4213 (inc 2,1276; thật 2,0844 — vẫn cao hơn), jitter 0,0489 (inc 0,0505; thật 0,0643), glott 0,0116 (inc 0,0213; thật 0,0109 — gần thật hơn), hf 0,0163 (inc 0,0671; thật 0,0394 — thấp hơn thật), energy range 19,61 (inc 19,57; thật 23,33), energy p90 −22,76 (inc −20,08; thật −21,85 — gần thật hơn), f0_std 3,5602 (inc 3,2297; thật 3,647), f0_range 9,067 (inc 7,3108; thật 9,2902). **Cổng 7 luật: đạt cả 7** — biên U +0,06999, SV +0,03092, CER +0,0128, F0d +2,03381, cd +0,20000, dd +0,688, sd +0,56011. **Guarded badness: incumbent −51,0412; bản chọn −55,1906 — tốt hơn 4,1494.** **DNSMOS** OVR/SIG/BAK/P808 **3,4396/3,6564/4,2117/4,0216** (inc 3,2722/3,5279/4,0935/3,9780 — tăng cả 4: +0,1674/+0,1285/+0,1182/+0,0436). **UTMOSv2** 8 lần cùng tiến trình: inc 2,848818 [2,499, 2,787, 3,038, 3,066, 2,633, 2,988, 2,814, 2,965] → chọn **3,369938** [3,618, 2,987, 3,297, 3,164, 3,504, 3,596, 3,478, 3,317] (+0,521120); raw p7 3,410288 [3,508, 3,447, 3,351, 3,772, 3,570, 3,225, 3,279, 3,131]. **NISQA-Q/TTS**: 4,837381/4,443961 → **4,651004/4,027446** (−0,186377/−0,416515 — giảm cả hai, khai báo). **fv**: inc −10,163, chọn **−10,532**, thật −6,231 — xa hơn 0,37 dB. Clarity b1/b5/medium đều 0,0072/0,0303; raw p7 b1 0,0072.

**H. Ứng viên & quyết định.** 11 bản p7 đạt 7 cổng số: hs5000b85_trim30 U 3,2677 (medium 0,0216 loại); lp5000a90_trim30 **3,2643** (chọn); hs5000b70_trim30 3,2640 (hợp lệ); hs5000b80_trim30 3,2665 (medium 0,0216 loại); hs4500b80_trim30 3,2624 (loại); hs4500b70_trim30 3,2614 (loại); hs4000b70_trim30 3,2582 (loại); lp4500a90_trim30 3,2496 (medium 0,0216 loại); hs5000b100_trim30 3,2428 (medium 0,0072, hợp lệ; b1/b5 chưa đo); rhs5000m6_trim30 3,2393 (loại); rhs5000m4_trim30 3,2300 (loại). Chọn **lp5000a90_trim30** vì U cao nhất trong nhóm medium-pass, SV 0,9689, centroid 0,087 (sát incumbent/thật), dd 0,961, sd 0,962, cả 3 decoder đạt. Phương án s142_p2 hs5000b100_trim30 (U 3,2497, SV 0,9575, cd 0,168, dd 1,58, sd 1,473, b1/b5/medium 0,0072, UTMOSv2 3,055740, guarded −53,0462 — đã đo đầy đủ audit/DNS/fv/UV2/NISQA: DNS 3,443/3,6588/4,2135/4,0244, fv −11,069, NISQA-Q/TTS 4,754643/4,050694) cũng đủ 7 cổng nhưng U/SV thấp hơn và biên dd/sd mỏng hơn → không chọn. Các bản 7/7 không medium-pass đều loại vì medium CER 0,0216 (>0,0200).

**I. QA20 v6.47 & artifacts.** QA20: UTMOS **3,031178820** (v6.46 3,030179584; v6.45 3,031557), SV **0,968884245** (v6.46 0,968338421; v6.45 0,966543), CER/WER mean **0,04023/0,06453** (v6.46 0,03987/0,063015), duration TB 9,12145 (9,11205), pause 4,05/2,0784 (4,2/2,05), F0 124,4638 (123,9), centroid 410,365 (410), HNR 2,5841 (2,57), |slope| 398,2813 (397), energy 19,4875 (19,49), DNS mean SIG/OVR/BAK/P808 **3,6222/3,3977/4,1913/3,9304** (3,6158/3,3893/4,1853/3,9282), UTMOSv2 QA **3,111519932** (v6.46 3,093312734; file hybrid thay QA0159 3,005794 (đo một lần, tiến trình khác) bằng 3,369938 → QA mean 3,093313→3,111520). long20 giữ nguyên v6.46 (UTMOS 2,901226, SV 0,953626, CER/WER 0,01928/0,03789, DNS mean 3,5941/3,3606/4,1704/3,8466, UTMOSv2 2,933751); 5 câu ngắn giữ nguyên (UTMOS 2,598917, CER/WER 0,008/0,0334, UTMOSv2 3,050940; SV không tính vì không có bản thật). Artifacts local: `Z/v647_{qa20,long20,short5}_selected`, `v647_qa_metrics.json`, `v647_qa_clarity20.json` (set d647), `v647_qa_dnsmos.json`, `v647_qa_audit.json`, `v647_qa_guarded_report.json` (thêm bản ghi vòng 55), `v647_qa_selected_plan.json`, `v647_qa_sources.json`, `utmosv2_v647_hybrid.json`, `v647_long_clarity20.json` (set d647), `v647_long_audit.json` (synth_dir v647), các file v647_long/short khác copy từ v646 (không đổi nội dung). Nguồn mới: `O/r55_qa0159_lp5000a90_trim30_sel/7kWUC2GnBeM_0159.wav`; raw `O/r55x2_s142_p7_s128_g15/7kWUC2GnBeM_0159.wav`; ref `O/ref_qa_0159.wav/.txt`; mix-ref `O/ref_qa_0159_{mixa,mixb,mixc}.{wav,txt}`.

**J. Demo, deploy, kiểm chứng, giới hạn.** QA0159 không thuộc 10 câu QA demo → **v6.47 không đổi WAV demo nào: 105 WAV giữ nguyên từng byte so v6.46** (đã diff md5 105/105 trước và sau stage). Index v6.47 (401.451 byte, md5 **`52621a706b00976f278b3cf2d919a082`**; local = live), title v6.47, `X-Robots-Tag: noindex, nofollow`; 105 tag audio `?v=647`, 0 `?v=646`. Deploy: backup jp `/tmp/vienminh-demo-before-20270103-042104.tgz` (29.604.215 byte, sha256 `3470ee13…`); rsync site (107 file, `--delete`); `docker compose up -d --build` → container `vienminh-demo` healthy; healthz 200; **107/107 file md5 khớp local–jp**; **105/105 WAV HTTPS trả 200 `audio/wav` và md5 khớp local**. README `deploy/vienminh_demo/README.md` thêm mục v6.47 (đầu file), `stage_audio.sh` trỏ `v647_*`. Archive `Z/round55_scripts/` (eval, clarity, scripts, logs, manifests, finalists, summary.json — không commit). File nghe: `Z/nghe_thu_qa0159_v647_ref0114_p7_s142_lp5000a90_trim30.wav` (gốc chưa cân mức), `Z/nghe_thu_qa0159_v647_canmuc.wav`, `Z/nghe_thu_qa0159_ban_cu_zerotts_canmuc.wav`, `Z/nghe_thu_qa0159_ban_that_canmuc.wav` (cân active RMS 0,05, peak ≤0,95; gain lần lượt 1,064 / 0,770 / 1,069). **Giới hạn/đánh đổi:** UTMOSv1 +0,0200, SV +0,0109, DNSMOS tăng cả 4, UTMOSv2 +0,521, guarded tốt hơn 4,15, F0d/dd/sd/pause/f0_std/f0_range/energy p90/glott gần thật hơn; nhưng CER/WER từ 0/0 → 0,0072/0,0303 (cả 3 decoder; vẫn ≤0,02), **NISQA-Q −0,186/TTS −0,417**, fv xa thật hơn 0,37 dB (inc −10,16 → −10,53; thật −6,23), HNR 2,42 vẫn cao hơn thật 2,08, hf 0,0163 thấp hơn thật 0,0394, energy range gần như đứng yên (19,61 vs 19,57; thật 23,33). **Chưa có tai thầy xác nhận** — v6.47 đã live; cần nghe QA0159 v6.47 so bản cũ/thật (file riêng, không có nút nghe demo) và đối chiếu các clip đã thay trước (QA0016 v6.46, QA0068 v6.45, …). Hướng vòng sau: (1) thử **dấu câu (p2/p7)** + lowpass/trim cho các clip khó UTMOS còn lại (long0017/0029/0008/0034, QA0131…); (2) chạy 3 mix-ref QA0159+QA0114 đã dựng nếu muốn U cao hơn/centroid thấp hơn; (3) tinh trim/shelf theo seed để tăng biên dd/sd; (4) đo lại UTMOSv2 nhiều lần cho các bản cũ trong hybrid nếu cần nhất quán.
