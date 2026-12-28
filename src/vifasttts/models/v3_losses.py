"""Loss v3 thử nghiệm: CFM velocity + các thành phần prosody của v2 (28/12/2026).

`slot_losses_v3` = `slot_losses` (v2) + MSE velocity flow. `mel`/`mel_sharp` của v2 được
tính trên `x̂1` (một bước flow) — chỉ là L1 phụ, không thay loss flow. Trọng số mặc định
đặt `mel=0.5`, `mel_sharp=0.5`, `flow=1.0` để flow là đòn chính.
"""

from __future__ import annotations

import torch

from vifasttts.models.v2_losses import DEFAULT_WEIGHTS, slot_losses

V3_DEFAULT_WEIGHTS: dict[str, float] = {
    **DEFAULT_WEIGHTS,
    "mel": 0.5,
    "mel_sharp": 0.5,
    "flow": 1.0,
    "mel_pre": 0.0,
}


def flow_mse(outputs: dict[str, torch.Tensor]) -> torch.Tensor:
    """MSE `flow_vel` vs `flow_target` trên frame hợp lệ (mask `flow_mask`)."""
    velocity = outputs["flow_vel"]
    target = outputs["flow_target"]
    mask = outputs.get("flow_mask")
    if mask is None:
        raise ValueError("outputs thiếu flow_mask — không thể mask loss flow")
    mask = mask.to(velocity.dtype).unsqueeze(-1)
    error = (velocity - target) ** 2
    return (error * mask).sum() / (mask.sum() * velocity.size(-1)).clamp_min(1e-6)


def slot_losses_v3(
    outputs: dict[str, torch.Tensor],
    batch: dict[str, torch.Tensor],
    weights: dict | None = None,
    *,
    shape_mean: torch.Tensor,
    shape_std: torch.Tensor,
    tone_prior: torch.Tensor | None = None,
    pause_min_frames: int = 0,
) -> tuple[torch.Tensor, dict[str, torch.Tensor]]:
    """Trả `(loss tổng đã nhân trọng số, dict thành phần)`; thêm `flow` vào dict.

    `pause_min_frames` > 0: huấn luyện pause gate/gap chỉ trên các gap **nghe thấy**
    (≥ ngưỡng frame), thay vì mọi gap ≥3 frame của v2. Lý do: v3 học trung bình gap
    dương tính ngắn (~0,28 s) nên pause tổng thiếu; ngưỡng 10 frame (≈0,11 s) cho
    gap dương tính trung bình ~0,59 s. Mặc định 0 = giữ hành vi cũ.
    """
    if "flow_vel" not in outputs:
        raise ValueError("slot_losses_v3 cần outputs['flow_vel'] (train với mel_target)")
    merged = {**V3_DEFAULT_WEIGHTS, **(weights or {})}
    flow_weight = float(merged.pop("flow", 1.0))
    if pause_min_frames > 0 and "pause_log_gap" in batch and "pause_gate" in batch:
        import torch

        # Batch là dict thường; copy nông để không sửa batch của caller/val.
        batch = dict(batch)
        gap_frames = torch.expm1(batch["pause_log_gap"].to(torch.float32).clamp_min(0.0))
        batch["pause_gate"] = (gap_frames >= float(pause_min_frames)).to(batch["pause_gate"].dtype)
    total, parts = slot_losses(
        outputs, batch, merged,
        shape_mean=shape_mean, shape_std=shape_std, tone_prior=tone_prior,
    )
    flow = flow_mse(outputs)
    total = total + flow_weight * flow
    parts["flow"] = flow
    return total, parts
