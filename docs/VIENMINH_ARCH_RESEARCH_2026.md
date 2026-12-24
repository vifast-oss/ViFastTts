# Nghiên cứu kiến trúc lại từ đầu — Viên Minh (24/12/2026)

> Câu hỏi: rè còn vì kiến trúc, hay vì dữ liệu/nhãn? Nếu cần đổi kiến trúc thì
> đổi sang họ nào, với ràng buộc một giọng, deterministic, ONNX, CPU?

## 1. Bằng chứng trước khi bàn kiến trúc

- Cùng Vocos + cùng kiểu checkpoint: N0 synth p10 **−120 dB**, SNR **106,7**;
  Viên Minh 19k p10 **−44,2 dB**, SNR **25,7**. Cùng một câu, cùng engine.
- Nguồn Viên Minh: p10 **−48,9 dB**; N0 **−107,4 dB** (audit 300 segment).
- MFA giữ **100%** segment N0, chỉ **80,5%** Viên Minh; caption YouTube auto.
- Denoise 0,95 đưa nền output xuống **−55,4 dB** nhưng val mel **1,11** so với
  **0,468** của 19k; subset 9.500 segment chưa phải full.

⇒ Ở mức hiện tại, **kiến trúc không phải biến số chính**. Đổi kiến trúc trước khi
xử lý xong dữ liệu sẽ chỉ chuyển rè từ chỗ này sang chỗ khác, và mất mốc so sánh.

## 2. Rà lại các họ kiến trúc (từ gốc)

| Họ | Đại diện | deterministic / ONNX | Rủi ro với dự án | Vai trò |
|---|---|---|---|---|
| NAR feed-forward + variance | FastSpeech 2, JETS, kiến trúc v2 hiện tại | **Có / rất tốt** | Cần aligner, chất lượng phụ thuộc target | **Đường chính giữ** |
| End-to-end VAE/GAN | VITS, VITS2 [VITS2](https://www.isca-archive.org/interspeech_2023/kong23_interspeech.pdf) | Không mặc định (duration/prior ngẫu nhiên); ONNX được (Piper) | Stochastic, khó debug, dữ liệu phải sạch | Tham chiếu / thử sau |
| Flow matching | Matcha-TTS [repo](https://github.com/shivammehta25/Matcha-TTS), F5-TTS [paper](https://arxiv.org/abs/2410.06885), VieNeu Nano | Deterministic nếu cố định nhiễu/solver; **N bước ODE**; ONNX có | NFE, nhiễu trong graph, chậm hơn 1 forward | **Nhánh nghiên cứu kế tiếp** |
| Codec LM / AR | VieNeu Turbo [repo](https://github.com/pnnbao97/VieNeu-TTS), CosyVoice 2 | Không (sampling); ONNX nặng | Cần hàng nghìn–chục nghìn giờ, RTF CPU 0,35–0,62 | **Không thay**; chỉ làm baseline ngoài |
| Vocoder | Vocos, HiFi-GAN, iSTFTNet | Có | Vocos đã chứng minh sạch trên N0 | Giữ Vocos; **không fine-tune trước** |

**Kết luận họ:** không có lý do đổi sang AR/codec LM/flow matching ngay. Với
một giọng + dữ liệu vừa phải, NAR feed-forward + variance tường minh + Vocos
vẫn là điểm cân bằng đúng; các họ mới giải bài toán *đa giọng/zero-shot* mà
dự án không cần, bằng chi phí dữ liệu và tính ngẫu nhiên lớn.

## 3. Ba hướng kiến trúc đáng thử, theo thứ tự

### A. Giữ v2_slot5 + thêm ràng buộc quang phổ (khuyến nghị trước)
- Thêm **postnet/spectral loss** hoặc **discriminator nhẹ** ở giai đoạn fine-tune
  để phạt năng lượng ngoài vùng/đuôi (rè là lỗi băng tần cao, không phải lỗi
  pronunciation). Không đổi ONNX contract.
- Cần thước: p10 nền, SNR, mel, CER; không dùng CER đơn lẻ.
- Ưu điểm: giữ deterministic, 1 forward, tái dùng checkpoint 19k. Rủi ro: nếu
  rè do nhãn/noise vẫn còn, loss chỉ làm mượt, không sửa gốc.

### B. JETS-style joint fine-tune acoustic + Vocos (giai đoạn 5)
- Joint fine-tune trên **denoised + nhãn đã sửa** để mel và vocoder khớp nhau,
  giảm lệch phân bố do denoise. Không thay Vocos bằng decoder mới.
- Cần: discriminator tách khỏi graph inference; giữ export ONNX.

### C. Matcha-TTS style OT-CFM (nhánh nghiên cứu)
- Thay decoder mel bằng flow matching U-Net nhẹ; giữ syllable encoder,
  duration target, Vocos. Deterministic nếu fixed noise + Euler, nhưng **N bước**
  (8–16) và RTF cao hơn; cần đo lại CPU.
- Chỉ bắt đầu khi: (1) dữ liệu đã denoise + sửa nhãn; (2) v2 đã có mốc rè/CER
  ổn định; (3) có máy/ngân sách đo NFE. Không dùng làm đường production ngay.

## 4. Quyết định cho vòng này

1. **Training cuối trên tập đã xử lý**: fine-tune tiếp từ 19k trên full denoised
   (không train from scratch 60k với dữ liệu chưa sửa nhãn — sẽ lặp lại lỗi).
2. **Trang nghe**: so 4 bản (cũ, 19k, denoise 9,5k, final processed) + N0 làm mốc.
3. **Kiến trúc**: ghi nhận hướng A/B/C; chưa đổi production. Bước kế tiếp là đo
   postnet/spectral loss trên cùng tập val trước khi quyết định.

## 5. Tài liệu tham khảo
- [Matcha-TTS (ICASSP 2024)](https://github.com/shivammehta25/Matcha-TTS)
- [VITS2 (Interspeech 2023)](https://www.isca-archive.org/interspeech_2023/kong23_interspeech.pdf)
- [F5-TTS (2024)](https://arxiv.org/abs/2410.06885)
- [VieNeu-TTS (Vietnamese, on-device)](https://github.com/pnnbao97/VieNeu-TTS)
- Khảo sát nền của repo: `docs/TTS_ARCHITECTURE_RESEARCH.md`
