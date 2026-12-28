"""Acoustic v3 thử nghiệm (`arch="v3_cfm_style"`) — style + CFM decoder (28/12/2026).

Mục tiêu: giữ encoder/duration/F0 của v2 nhưng thay decoder L1 bằng **flow matching**
(OT-CFM) để sinh chi tiết mel tự nhiên hơn, đồng thời thêm **style ID** cho giảng Pháp / trả
lời Phật tử. Đây là M1: chưa thay F0 toàn cục, chưa có reference prompt — probe trước khi
commit vào đường train chính thức.

Quy ước flow (khớp `models/v3_losses.py`):
- `t` ~ U(0,1); `x_t = (1-t)·mel_thật + t·nhiễu`; target velocity `v = nhiễu − mel_thật`.
- Suy luận: bắt đầu ở `t=1` (nhiễu), Euler `x ← x − Δt·v(x,t)` về `t=0` (mel).
- Loss bắt buộc mask frame pad (`frame_lengths`) — pad không được kéo velocity/mel.

Vì sao dùng Conformer full-resolution thay U-Net ở M1: tái dùng `ConformerLite` (mask hoá, MPS,
`MAX_POSITIONS`), đo nhanh NFE/RAM trước; U-Net 2 down/up là bước tối ưu sau nếu probe đạt.
"""

from __future__ import annotations

import math

import torch
from torch import nn

from vifasttts.models.conformer import (
    ConformerLite,
    ConformerLiteBlock,
    SinusoidalPositionalEncoding,
)
from vifasttts.models.slot_ops import build_f0_contour, distribute_slots, slot_positions
from vifasttts.models.v2_slot5 import NUCLEUS, ViFastTtsModelV2

ARCH_V3 = "v3_cfm_style"


class TimeEmbedding(nn.Module):
    """Nhúng thời gian scalar `t` bằng Fourier + MLP nhỏ (ổn định hơn Linear(1,H))."""

    def __init__(self, hidden: int, freqs: int = 16) -> None:
        """`hidden`: chiều ra; `freqs`: số tần số mỗi nhánh sin/cos."""
        super().__init__()
        self.register_buffer("freqs", torch.pow(2.0, torch.linspace(0.0, 8.0, freqs)))
        self.net = nn.Sequential(
            nn.Linear(2 * freqs, hidden), nn.SiLU(), nn.Linear(hidden, hidden),
        )

    def forward(self, t: torch.Tensor) -> torch.Tensor:
        """`t [B]` trong [0,1] → `[B, hidden]`."""
        angles = t.to(self.freqs.dtype).unsqueeze(-1) * self.freqs.unsqueeze(0)
        features = torch.cat([torch.sin(angles), torch.cos(angles)], dim=-1)
        output: torch.Tensor = self.net(features)
        return output


class FrameFiLM(nn.Module):
    """FiLM theo frame (chuẩn hoá F0 + cờ hữu thanh) — buộc decoder dùng đường F0.

    Khởi tạo 0 (γ=β=0) ⇒ lúc đầu là identity, có thể warm-start từ checkpoint v3 cũ;
    tại gap `cond = 0` nên FiLM cũng identity. Cần vì concat qua `variance_proj` quá yếu
    (đo ~0,5 % velocity cho -3,6 st; xem `docs/VIENMINH_NATURAL_V3.md` §9).
    """

    def __init__(self, hidden: int, cond_dim: int = 2) -> None:
        """`hidden`: chiều hidden; `cond_dim`: số kênh điều kiện theo frame."""
        super().__init__()
        self.to_gamma = nn.Linear(cond_dim, hidden)
        self.to_beta = nn.Linear(cond_dim, hidden)
        nn.init.zeros_(self.to_gamma.weight)
        nn.init.zeros_(self.to_gamma.bias)
        nn.init.zeros_(self.to_beta.weight)
        nn.init.zeros_(self.to_beta.bias)

    def forward(self, x: torch.Tensor, cond: torch.Tensor) -> torch.Tensor:
        """`x [B,T,H]`, `cond [B,T,C]` → `x·(1+γ)+β`."""
        voiced = cond[..., 1:2]  # kênh 1 = cờ F0>0; gap → FiLM identity kể cả khi có bias
        gamma = self.to_gamma(cond) * voiced
        beta = self.to_beta(cond) * voiced
        return x * (1.0 + gamma) + beta


class FiLMConformerLite(nn.Module):
    """ConformerLite + FiLM sau mỗi block; cùng key `pos.*`/`blocks.*` như bản gốc."""

    def __init__(self, layers: int, hidden: int, heads: int, ffn: int, kernel: int,
                 dropout: float, max_positions: int = 4096, cond_dim: int = 2) -> None:
        """`layers`: số block; `cond_dim`: chiều điều kiện FiLM theo frame."""
        super().__init__()
        self.pos = SinusoidalPositionalEncoding(hidden, max_positions)
        self.blocks = nn.ModuleList([
            ConformerLiteBlock(hidden, heads, ffn, kernel, dropout) for _ in range(layers)
        ])
        self.films = nn.ModuleList([FrameFiLM(hidden, cond_dim) for _ in range(layers)])

    def forward(self, x: torch.Tensor, padding_mask: torch.Tensor | None = None,
                cond: torch.Tensor | None = None) -> torch.Tensor:
        """x [B,T,H] → [B,T,H]; `cond` [B,T,2] (None → bỏ FiLM, giống ConformerLite)."""
        x = self.pos(x)
        for block, film in zip(self.blocks, self.films):
            x = block(x, padding_mask)
            if cond is not None:
                x = film(x, cond)
        return x


class ViFastTtsModelV3(ViFastTtsModelV2):
    """v3 thử nghiệm: style embedding + decoder flow matching, các head prosody giữ như v2."""

    def __init__(self, config: dict, vocab_sizes: list[int]) -> None:
        """Dựng nền v2 rồi thay decoder bằng velocity net và thêm style embedding."""
        super().__init__(config, vocab_sizes)
        m = config["model"]
        h = int(m["hidden_size"])
        self.arch = ARCH_V3
        self.use_postnet = False
        # v3 dùng postnet như *mel refiner* (residual trên mel flow), không thay decoder.
        # Khi tắt (mặc định) giữ state_dict y hệt v3 cũ; khi bật, khởi tạo 0 ⇒ bản đầu identity.
        self.use_mel_refiner = bool(m.get("use_postnet", False))
        self.style_conditioning = bool(config.get("input", {}).get("style_conditioning", True))
        self.num_styles = int(m.get("num_styles", 2))
        self.flow_nfe = int(m.get("flow_nfe", 8))
        self.flow_layers = int(m.get("flow_layers", 4))
        self.f0_film = bool(m.get("f0_film", False))
        # bỏ postnet (v3 dùng CFM; tránh tham số chết + lệch state_dict) — trừ khi bật refiner.
        if self.use_mel_refiner and hasattr(self, "postnet"):
            nn.init.zeros_(self.postnet[-1].weight)
            nn.init.zeros_(self.postnet[-1].bias)
        elif hasattr(self, "postnet"):
            del self.postnet
        # decoder cũ (L1) → backbone velocity; `mel` (Linear H→n_mels) dùng làm đầu ra v.
        if self.f0_film:
            self.decoder = FiLMConformerLite(
                self.flow_layers, h, m["attention_heads"], m["ffn_size"],
                m["conv_kernel_size"], m["dropout"],
                max_positions=int(m.get("max_positions", 4096)),
            )
        else:
            self.decoder = ConformerLite(
                self.flow_layers, h, m["attention_heads"], m["ffn_size"],
                m["conv_kernel_size"], m["dropout"],
                max_positions=int(m.get("max_positions", 4096)),
            )
        self.flow_in = nn.Linear(int(config["mel"]["n_mels"]) + h, h)
        self.time_embed = TimeEmbedding(h)
        self.style_emb = nn.Embedding(self.num_styles, h)
        nn.init.normal_(self.style_emb.weight, mean=0.0, std=0.02)
        # style cần tác động cả khi chỉ dùng decoder flow; cộng vào conditioning trước CFM.
        self.style_to_cond = nn.Linear(h, h, bias=False)
        nn.init.zeros_(self.style_to_cond.weight)

    def _velocity(
        self,
        x: torch.Tensor,
        conditioning: torch.Tensor,
        frame_mask: torch.Tensor,
        t: torch.Tensor,
        style_vec: torch.Tensor,
        f0_cond: torch.Tensor | None = None,
    ) -> torch.Tensor:
        """Velocity `[B,T,n_mels]` tại `(x_t, t)`; pad được zero hoá."""
        hidden = self.flow_in(torch.cat([x, conditioning], dim=-1))
        hidden = hidden + self.time_embed(t).unsqueeze(1)
        hidden = hidden + self.style_to_cond(style_vec).unsqueeze(1)
        if self.f0_film:
            hidden = self.decoder(hidden, frame_mask, f0_cond)
        else:
            hidden = self.decoder(hidden, frame_mask)
        velocity = self.mel(hidden)
        return velocity * frame_mask.unsqueeze(-1)

    def _refine_mel(self, mel: torch.Tensor, frame_mask: torch.Tensor) -> torch.Tensor:
        """Residual postnet trên mel flow; mask pad sau refiner để pad không bị kéo."""
        if not self.use_mel_refiner:
            return mel
        refined = mel + self.postnet(mel.transpose(1, 2)).transpose(1, 2)
        return refined * frame_mask.to(refined.dtype).unsqueeze(-1)

    def _sample_mel(
        self,
        conditioning: torch.Tensor,
        frame_mask: torch.Tensor,
        style_vec: torch.Tensor,
        nfe: int,
        seed: int | None,
        f0_cond: torch.Tensor | None = None,
    ) -> torch.Tensor:
        """Sinh mel từ nhiễu bằng Euler `nfe` bước (t=1 → 0)."""
        batch, frames, _ = conditioning.shape
        if seed is None:
            noise = torch.randn(batch, frames, self.mel.out_features,
                                dtype=conditioning.dtype, device=conditioning.device)
        else:
            generator = torch.Generator(device="cpu").manual_seed(int(seed))
            noise = torch.randn(batch, frames, self.mel.out_features,
                                generator=generator, dtype=torch.float32).to(conditioning.device)
        mask = frame_mask.to(conditioning.dtype).unsqueeze(-1)
        x = noise * mask
        steps = max(1, int(nfe))
        delta = 1.0 / steps
        for index in range(steps):
            t_value = 1.0 - index * delta
            t = torch.full((batch,), t_value, dtype=conditioning.dtype, device=conditioning.device)
            velocity = self._velocity(x, conditioning, frame_mask, t, style_vec,
                                      f0_cond=f0_cond)
            x = x - delta * velocity
            x = x * mask
        return x

    def forward(
        self,
        features: torch.Tensor,
        durations: torch.Tensor | None = None,
        seg_durations: torch.Tensor | None = None,
        gaps: torch.Tensor | None = None,
        lead: torch.Tensor | None = None,
        speed: torch.Tensor | None = None,
        input_lengths: torch.Tensor | None = None,
        gate_threshold: float | torch.Tensor = 0.5,
        variance_override: torch.Tensor | None = None,
        f0_scale: float = 1.0,
        gate: torch.Tensor | None = None,
        style: torch.Tensor | None = None,
        mel_target: torch.Tensor | None = None,
        flow_t: float | torch.Tensor | None = None,
        flow_seed: int | None = None,
        flow_nfe: int | None = None,
        f0_shift_st: float = 0.0,
        pause_cap_frames: int = 0,
    ) -> dict[str, torch.Tensor]:
        """Giống v2 + `style`/`mel_target`/`flow_nfe`/`flow_seed`.

        - Có `mel_target` (train): một bước flow ngẫu nhiên (hoặc cố định `flow_t`/`flow_seed`
          khi validate), trả thêm `flow_vel`, `flow_target`, `flow_t`, `flow_mask`;
          `mel` là `x̂1` (để L1 phụ).
        - Không có `mel_target` (suy luận): Euler `flow_nfe` bước, `mel` là kết quả.
        """
        batch, syllables = features.shape[0], features.shape[1]
        padding_mask = None
        if input_lengths is not None:
            steps = torch.arange(syllables, device=features.device)
            padding_mask = steps.view(1, -1) < input_lengths.unsqueeze(1)
        x = self.encoder(self.embedding(features), padding_mask)
        if style is None:
            style_ids = torch.zeros(batch, dtype=torch.long, device=features.device)
        else:
            style_ids = style.long().reshape(-1)
            if style_ids.numel() != batch:
                raise ValueError(f"style phải có {batch} phần tử, nhận {style_ids.numel()}")
        style_vec = self.style_emb(style_ids)
        if self.style_conditioning:
            x = x + style_vec.unsqueeze(1)

        # ── phần prosody/duration/pause: sao chép v2, giữ nguyên hành vi ────────
        active = self._active_mask(features)
        segment_in = self._segment_features(features, x)
        ratio_logits = self.ratio_mlp(segment_in).squeeze(-1)
        ratio = torch.softmax(ratio_logits.masked_fill(active < 0.5, -1e9), dim=-1) * active
        ratio = ratio / ratio.sum(dim=-1, keepdim=True).clamp_min(1e-6)

        log_d = self.duration(x).squeeze(-1)
        free = durations is None
        speed_value: torch.Tensor | None = None
        if speed is not None:
            speed_value = speed.to(torch.float32).reshape(()).clamp_min(0.1)
        if free:
            predicted = torch.round((torch.exp(log_d) - 1.0).clamp_min(1)).long()
            if speed_value is not None:
                predicted = torch.round(predicted.to(torch.float32) / speed_value).clamp_min(1).long()
        else:
            predicted = durations.long()
        d_syl = predicted
        if seg_durations is not None:
            d_seg = seg_durations.long()
        else:
            d_seg = distribute_slots(d_syl, ratio, active)

        pause_heads = self.pause(x.detach() if self.pause_detach_encoder else x)
        gate_prob = torch.sigmoid(pause_heads[..., 0])
        log_gap = pause_heads[..., 1]
        if gaps is None:
            gap = torch.round((torch.exp(log_gap) - 1.0).clamp_min(1)).long()
            if speed_value is not None:
                gap = torch.round(gap.to(torch.float32) / speed_value).clamp_min(1).long()
            gap = torch.where(gate_prob > gate_threshold, gap, torch.zeros_like(gap))
            if pause_cap_frames and pause_cap_frames > 0:
                # Short preset: chặn gap dài của long-pause model khi câu/mảnh ngắn.
                gap = torch.minimum(gap, torch.full_like(gap, int(pause_cap_frames)))
        else:
            gap = gaps.long()

        lead_frames = torch.zeros(batch, 1, dtype=torch.long, device=features.device)
        if lead is not None:
            lead_frames = lead.view(batch, 1).long()
        slot_5 = torch.cat([d_seg, gap.unsqueeze(-1)], dim=-1).reshape(batch, -1)
        slot_durations = torch.cat([lead_frames, slot_5], dim=1)
        gap_flat = torch.cat([torch.ones(batch, 1, dtype=torch.bool, device=features.device),
                              (torch.arange(5 * syllables, device=features.device) % 5 == 4)
                              .view(1, -1).expand(batch, -1)], dim=1)

        gap_vectors = self._gap_vectors(features)
        slots = torch.cat([self.slot_expander(segment_in), gap_vectors.unsqueeze(2)], dim=2)
        hidden_slots = torch.cat([self._lead_vector().view(1, 1, -1).expand(batch, -1, -1),
                                  slots.reshape(batch, -1, self.hidden_size)], dim=1)
        expanded, lengths, frame_mask = self.length_regulator(hidden_slots, slot_durations)
        positions = slot_positions(slot_durations, gap_flat)
        index = self._frame_slot_index(slot_durations, expanded.size(1))
        gap_expanded = torch.gather(gap_flat.to(torch.float32), 1, index).unsqueeze(-1)

        segment_out = self.variance_mlp(segment_in)
        shape_z = segment_out[..., :4]
        shape_natural = shape_z * self.shape_std.view(1, 1, 1, 4) + self.shape_mean.view(1, 1, 1, 4)

        def segment_to_slot(values: torch.Tensor) -> torch.Tensor:
            shape = list(values.shape)
            zeros = torch.zeros(*shape[:2], 1, *shape[3:], dtype=values.dtype, device=values.device)
            padded = torch.cat([values, zeros], dim=2).reshape(batch, -1, *shape[3:])
            head = torch.zeros(batch, 1, *shape[3:], dtype=values.dtype, device=values.device)
            return torch.cat([head, padded], dim=1)

        shape_slots = segment_to_slot(shape_natural)
        contour_shape = build_f0_contour(shape_slots, slot_durations, positions)
        f0_frames = (self.f0_log_mean + self.f0_log_std * contour_shape) * (1.0 - gap_expanded.squeeze(-1))
        if f0_scale != 1.0:
            voiced_mask = ((f0_frames > 0) & (gap_expanded.squeeze(-1) < 0.5)).to(f0_frames.dtype)
            log_f0 = torch.log(f0_frames.clamp_min(1e-6))
            denom = voiced_mask.sum(dim=-1, keepdim=True).clamp_min(1.0)
            mean_log = (log_f0 * voiced_mask).sum(dim=-1, keepdim=True) / denom
            scaled = torch.exp(mean_log + float(f0_scale) * (log_f0 - mean_log))
            f0_frames = torch.where(voiced_mask > 0.5, scaled, f0_frames)
        if f0_shift_st:
            # Dịch cả register log-F0 (semitone) — knob suy luận, không train; 0 = tắt.
            voiced = (f0_frames > 0).to(f0_frames.dtype)
            f0_frames = f0_frames + float(f0_shift_st) * (math.log(2.0) / 12.0) * voiced
        f0_cond = None
        if self.f0_film:
            # FiLM chỉ thấy F0 chuẩn hoá + cờ khác 0; gap (f0=0) ⇒ cond=0 ⇒ FiLM identity.
            voiced_f0 = (f0_frames > 0).to(f0_frames.dtype)
            f0_norm = ((f0_frames - self.f0_log_mean) / self.f0_log_std.clamp_min(1e-6)
                       * voiced_f0)
            f0_cond = torch.stack([f0_norm, voiced_f0], dim=-1)

        variance_parts = [f0_frames.unsqueeze(-1)]
        for values in (segment_out[..., 4], segment_out[..., 5]):
            expanded_values, _, _ = self.length_regulator(segment_to_slot(values).unsqueeze(-1),
                                                          slot_durations)
            variance_parts.append(expanded_values * (1.0 - gap_expanded))
        if self.use_phonation:
            phonation_slots = segment_to_slot(segment_out[..., 6:9])
            expanded_phonation, _, _ = self.length_regulator(phonation_slots, slot_durations)
            variance_parts.append(expanded_phonation * (1.0 - gap_expanded))
        variance = (variance_override if variance_override is not None
                    else torch.cat(variance_parts, dim=-1))

        conditioning = (expanded + self.variance_proj(variance)
                        + self.position_proj(positions.unsqueeze(-1)))
        if self.style_conditioning:
            conditioning = conditioning + self.style_to_cond(style_vec).unsqueeze(1)
        if gate is not None and self.gate_conditioning:
            conditioning = conditioning + self.gate_bias(gate.view(-1)).unsqueeze(1)

        mel_dim = self.mel.out_features
        outputs: dict[str, torch.Tensor] = {
            "log_duration": log_d,
            "durations": d_syl,
            "f0": f0_frames,
            "vuv_logits": segment_out[..., 4][..., NUCLEUS],
            "energy": segment_out[..., 5][..., NUCLEUS],
            "tone_logits": self.tone_classifier(x),
            "lengths": lengths,
            "slot_durations": slot_durations,
            "pause_gate": gate_prob,
            "pause_logits": pause_heads[..., 0],
            "pause_log_gap": log_gap,
            "seg_ratio": ratio,
            "seg_ratio_logits": ratio_logits,
            "seg_shape": shape_z,
            "seg_shape_natural": shape_natural,
            "seg_vuv_logits": segment_out[..., 4],
            "seg_energy": segment_out[..., 5],
        }
        if self.use_phonation:
            outputs["phonation"] = segment_out[..., 6:9][..., NUCLEUS, :]
            outputs["seg_phonation"] = segment_out[..., 6:9]

        frames = conditioning.size(1)
        if mel_target is not None:
            target = mel_target[:, :frames]
            if target.size(1) < frames:
                target = torch.nn.functional.pad(target, (0, 0, 0, frames - target.size(1)))
            if target.size(2) != mel_dim:
                raise ValueError(f"mel_target có {target.size(2)} bin, model cần {mel_dim}")
            mask = frame_mask.to(target.dtype).unsqueeze(-1)
            target = target * mask
            if flow_seed is None:
                noise = torch.randn_like(target) * mask
            else:
                generator = torch.Generator(device="cpu").manual_seed(int(flow_seed))
                noise = torch.randn(target.shape, generator=generator, dtype=torch.float32)
                noise = noise.to(target.device, dtype=target.dtype) * mask
            if flow_t is None:
                t = torch.rand(batch, dtype=target.dtype, device=target.device)
            else:
                t = torch.as_tensor(flow_t, dtype=target.dtype, device=target.device).reshape(-1)
                if t.numel() == 1:
                    t = t.expand(batch).clone()
                elif t.numel() != batch:
                    raise ValueError(f"flow_t phải là scalar hoặc {batch} phần tử")
            t_view = t.view(batch, 1, 1)
            x_t = (1.0 - t_view) * target + t_view * noise
            velocity = self._velocity(x_t, conditioning, frame_mask, t, style_vec,
                                      f0_cond=f0_cond)
            x1_pred = (x_t - t_view * velocity) * mask
            mel_pred = self._refine_mel(x1_pred, frame_mask) if self.use_mel_refiner else x1_pred
            outputs.update({
                "mel": mel_pred,
                "flow_vel": velocity,
                "flow_target": (noise - target) * mask,
                "flow_t": t,
                "flow_mask": frame_mask,
            })
        else:
            mel = self._sample_mel(conditioning, frame_mask, style_vec,
                                   self.flow_nfe if flow_nfe is None else flow_nfe, flow_seed,
                                   f0_cond=f0_cond)
            if self.use_mel_refiner:
                mel = self._refine_mel(mel, frame_mask)
            outputs["mel"] = mel
        return outputs
