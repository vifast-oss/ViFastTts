"""Test khung model v3_cfm_style (style + CFM decoder) — M1, 28/12/2026."""

from __future__ import annotations

import torch

from vifasttts.frontend.vocab import ComponentVocabs
from vifasttts.infer import Synthesizer
from vifasttts.models.factory import ARCH_V2, ARCH_V3, build_model
from vifasttts.models.istftnet import build_generator
from vifasttts.models.v3_cfm import ViFastTtsModelV3
from vifasttts.models.v3_losses import flow_mse
from vifasttts.train_v3 import WARM_SKIP, _load_v3_state_allow_new, _warm_start_v3_from_v2

TINY = {
    "seed": 0,
    "sample_rate": 24000,
    "input": {"style_conditioning": True},
    "mel": {"n_fft": 256, "win_length": 256, "hop_length": 64, "n_mels": 20, "f_min": 0, "f_max": 12000},
    "model": {
        "component_dim": 8, "hidden_size": 16, "encoder_layers": 1, "decoder_layers": 1,
        "attention_heads": 2, "ffn_size": 32, "conv_kernel_size": 3, "dropout": 0.0,
        "duration_layers": 1, "variance_layers": 1, "use_phonation": False, "use_postnet": False,
        "role_dim": 4, "segment_mlp_layers": 2, "flow_layers": 1, "num_styles": 2, "flow_nfe": 2,
    },
    "vocoder_training": {"hidden": 8},
    "f0": {"method": "pyworld"},
    "phonation": {"enabled": False, "channels": []},
}
VOCAB = [25, 2, 15, 11, 6, 4, 6]  # khớp vocab hiện tại (onset có Q)
F0_STATS = {
    "f0_log_mean": 4.8, "f0_log_std": 0.2,
    "shape_mean": [0.0, 0.0, 0.0, 0.0], "shape_std": [1.0, 1.0, 1.0, 1.0],
    "energy_mean": 0.0, "energy_std": 1.0,
}

FEATURES = torch.tensor([[
    [18, 0, 0, 9, 2, 1, 0],
    [1, 0, 0, 2, 0, 1, 0],
    [18, 1, 0, 0, 1, 2, 1],
    [0, 0, 0, 3, 5, 3, 2],
]])
D_SYL = torch.tensor([[8, 6, 7, 9]])
SEG = torch.tensor([[[3, 0, 3, 2], [2, 0, 2, 2], [0, 0, 4, 3], [3, 0, 4, 2]]])
GAPS = torch.tensor([[2, 0, 5, 0]])
LEAD = torch.tensor([4])
TOTAL = int(LEAD) + int(D_SYL.sum()) + int(GAPS.sum())  # 41


def _model() -> ViFastTtsModelV3:
    torch.manual_seed(0)
    return build_model(TINY, VOCAB, ARCH_V3).eval()


def test_factory_va_khong_con_postnet():
    model = _model()
    assert isinstance(model, ViFastTtsModelV3)
    assert model.arch == ARCH_V3
    assert not any(key.startswith("postnet.") for key in model.state_dict())
    assert "flow_in.weight" in model.state_dict()


def test_mel_refiner_bat_dau_identity_va_co_gradient():
    """`use_postnet` trên v3 = residual mel refiner; khởi tạo 0 thì đầu ra y hệt flow."""
    cfg = {**TINY, "model": {**TINY["model"], "use_postnet": True}}
    torch.manual_seed(0)
    model = build_model(cfg, VOCAB, ARCH_V3).train()
    assert model.use_mel_refiner and hasattr(model, "postnet")
    mel = torch.randn(2, 5, 20)
    mask = torch.ones(2, 5)
    assert torch.allclose(model._refine_mel(mel, mask), mel)
    target = torch.randn(1, TOTAL, 20)
    out = model(FEATURES, durations=D_SYL, seg_durations=SEG, gaps=GAPS, lead=LEAD,
                style=torch.tensor([0]), mel_target=target, flow_t=torch.tensor([0.5]))
    out["mel"].sum().backward()
    assert model.postnet[-1].weight.grad is not None


def test_load_v3_cho_phep_postnet_moi():
    """Fine-tune mel-refiner từ checkpoint v3 không postnet: thiếu postnet.* hợp lệ."""
    base = _model()
    cfg = {**TINY, "model": {**TINY["model"], "use_postnet": True}}
    refiner = build_model(cfg, VOCAB, ARCH_V3)
    report = _load_v3_state_allow_new(refiner, base.state_dict())
    assert report["new"] and all(key.startswith("postnet.") for key in report["new"])


def test_pause_cap_frames_gioi_han_gap():
    """Short preset: mọi gap dự đoán bị chặn trên bởi pause_cap_frames."""
    model = _model()
    out = model(FEATURES, durations=D_SYL, seg_durations=SEG, lead=LEAD,
                gate_threshold=-1.0, pause_cap_frames=3, style=torch.tensor([0]))
    gaps = out["slot_durations"][:, 1:].reshape(1, -1, 5)[..., 4]
    assert gaps.max().item() <= 3
    assert gaps.min().item() >= 1


def test_warm_start_v2_giu_encoder_bo_decoder_flow():
    """Warm-start chỉ copy khối chung; decoder/mel/flow/style giữ khởi tạo mới."""
    v2 = build_model(TINY, VOCAB, ARCH_V2)
    v3 = _model()
    report = _warm_start_v3_from_v2(v3, {"model": v2.state_dict()})
    assert report["loaded"]
    assert any(key.startswith("encoder.") for key in report["loaded"])
    assert not any(key.startswith(WARM_SKIP) for key in report["loaded"])
    assert report["skipped"]


def test_film_f0_co_duong_va_van_load_duoc():
    """FiLM khởi tạo 0 = identity; khi có trọng số, đổi F0 phải đổi velocity (cơ chế mới)."""
    config = {**TINY, "model": {**TINY["model"], "f0_film": True}}
    torch.manual_seed(0)
    model = build_model(config, VOCAB, ARCH_V3).eval()
    model.load_f0_stats(F0_STATS)
    assert "decoder.films.0.to_gamma.weight" in model.state_dict()
    target = torch.randn(1, TOTAL, 20)
    torch.manual_seed(1)
    first = model(FEATURES, durations=D_SYL, seg_durations=SEG, gaps=GAPS, lead=LEAD,
                  style=torch.tensor([0]), mel_target=target, flow_t=0.5, flow_seed=7)
    assert torch.isfinite(first["mel"]).all()
    # Trọng số FiLM khác 0 (mô phỏng sau train) → f0_shift phải tác động velocity.
    with torch.no_grad():
        zero_out = model(FEATURES, durations=D_SYL, seg_durations=SEG, gaps=GAPS, lead=LEAD,
                         style=torch.tensor([0]), mel_target=target, flow_t=0.5, flow_seed=7,
                         f0_shift_st=-3.6)
        for name, param in model.named_parameters():
            if ".films." in name:
                param.fill_(0.05)
        base = model(FEATURES, durations=D_SYL, seg_durations=SEG, gaps=GAPS, lead=LEAD,
                     style=torch.tensor([0]), mel_target=target, flow_t=0.5, flow_seed=7)
        shifted = model(FEATURES, durations=D_SYL, seg_durations=SEG, gaps=GAPS, lead=LEAD,
                        style=torch.tensor([0]), mel_target=target, flow_t=0.5, flow_seed=7,
                        f0_shift_st=-3.6)
    assert torch.isfinite(shifted["flow_vel"]).all()
    assert not torch.equal(base["flow_vel"], shifted["flow_vel"])
    assert not torch.equal(zero_out["flow_vel"], shifted["flow_vel"])  # FiLM có tác dụng thật


def test_nap_v3_cu_vao_film_giu_base_zero_init_film():
    base = _model()
    base.load_f0_stats(F0_STATS)
    config = {**TINY, "model": {**TINY["model"], "f0_film": True}}
    torch.manual_seed(0)
    film = build_model(config, VOCAB, ARCH_V3).eval()
    report = _load_v3_state_allow_new(film, base.state_dict())
    film.load_f0_stats(F0_STATS)
    assert report["loaded"]
    assert report["new"] and all(key.startswith("decoder.films.") for key in report["new"])
    # Film zero-init → hai model phải cho cùng velocity nếu cùng F0 (chưa shift).
    target = torch.randn(1, TOTAL, 20)
    feat = FEATURES
    kw = {"durations": D_SYL, "seg_durations": SEG, "gaps": GAPS, "lead": LEAD,
          "style": torch.tensor([0]), "mel_target": target, "flow_t": 0.5, "flow_seed": 7}
    with torch.no_grad():
        a = base(feat, **kw)["flow_vel"]
        b = film(feat, **kw)["flow_vel"]
    assert torch.allclose(a, b, atol=1e-5)


def test_forward_flow_co_target_va_style():
    model = _model()
    target = torch.randn(1, TOTAL, 20)
    torch.manual_seed(1)
    out = model(FEATURES, durations=D_SYL, seg_durations=SEG, gaps=GAPS, lead=LEAD,
                style=torch.tensor([0]), mel_target=target)
    assert out["mel"].shape == (1, TOTAL, 20)
    assert out["flow_vel"].shape == out["flow_target"].shape == (1, TOTAL, 20)
    assert out["flow_t"].shape == (1,)
    assert out["slot_durations"].sum().item() == TOTAL
    assert torch.isfinite(out["mel"]).all() and torch.isfinite(out["flow_vel"]).all()
    assert int(out["flow_mask"].sum()) == TOTAL


def test_sample_tat_dinh_theo_seed_va_khac_style():
    model = _model()
    with torch.no_grad():
        a = model(FEATURES, durations=D_SYL, seg_durations=SEG, gaps=GAPS, lead=LEAD,
                  style=torch.tensor([0]), flow_nfe=2, flow_seed=42)["mel"]
        b = model(FEATURES, durations=D_SYL, seg_durations=SEG, gaps=GAPS, lead=LEAD,
                  style=torch.tensor([0]), flow_nfe=2, flow_seed=42)["mel"]
        c = model(FEATURES, durations=D_SYL, seg_durations=SEG, gaps=GAPS, lead=LEAD,
                  style=torch.tensor([1]), flow_nfe=2, flow_seed=42)["mel"]
    assert a.shape == (1, TOTAL, 20)
    assert torch.equal(a, b)  # cùng seed + cùng style → tất định
    assert not torch.equal(a, c)  # style khác → khác đầu ra (ít nhất do embedding/style_to_cond)


def test_flow_mse_khop_va_mask():
    outputs = {
        "flow_vel": torch.tensor([[[1.0, 2.0], [3.0, 4.0]]]),
        "flow_target": torch.tensor([[[1.0, 2.0], [0.0, 0.0]]]),
        "flow_mask": torch.tensor([[True, False]]),
    }
    assert flow_mse(outputs).item() == 0.0
    outputs["flow_target"] = outputs["flow_target"] + 1.0
    assert abs(flow_mse(outputs).item() - 1.0) < 1e-6  # chỉ frame hợp lệ


def test_pause_min_frames_chi_giu_pause_nghe_thay(monkeypatch):
    """`pause_min_frames` đổi target gate theo gap frame nhưng không sửa batch gốc."""
    from vifasttts.models import v3_losses

    outputs = {
        "flow_vel": torch.zeros(1, 2, 20),
        "flow_target": torch.zeros(1, 2, 20),
        "flow_mask": torch.ones(1, 2, dtype=torch.bool),
    }
    batch = {
        "pause_gate": torch.ones(4),
        "pause_log_gap": torch.log1p(torch.tensor([2.0, 5.0, 10.0, 20.0])),
        "pause_mask": torch.ones(4),
    }
    captured: dict[str, torch.Tensor] = {}

    def fake_slot_losses(_outputs, passed_batch, _weights, **_kwargs):
        captured["gate"] = passed_batch["pause_gate"].clone()
        return torch.tensor(0.0), {}

    monkeypatch.setattr(v3_losses, "slot_losses", fake_slot_losses)
    v3_losses.slot_losses_v3(
        outputs, batch, {}, shape_mean=torch.zeros(4), shape_std=torch.ones(4),
        pause_min_frames=10,
    )
    assert captured["gate"].tolist() == [0.0, 0.0, 1.0, 1.0]
    assert batch["pause_gate"].tolist() == [1.0, 1.0, 1.0, 1.0]  # caller không bị sửa


def test_synthesizer_v3(tmp_path):
    """Synthesizer nhận checkpoint v3, style từ config, flow sampling trên CPU."""
    ckpt, vckpt = tmp_path / "v3.pt", tmp_path / "voc.pt"
    model = _model()
    model.load_f0_stats(F0_STATS)
    torch.save({"model": model.state_dict(), "arch": ARCH_V3, "f0_stats": dict(F0_STATS)}, str(ckpt))
    vocabs = ComponentVocabs.default()
    sizes = [len(vocabs.onset), len(vocabs.medial), len(vocabs.nucleus), len(vocabs.coda),
             len(vocabs.tone), len(vocabs.boundary), len(vocabs.punctuation)]
    assert sizes == VOCAB
    torch.manual_seed(1)
    generator = build_generator(TINY["vocoder_training"], TINY["mel"]).eval()
    torch.save({"vocoder": generator.state_dict()}, str(vckpt))
    engine = Synthesizer({**TINY, "inference": {"style": "tra_loi", "flow_seed": 0, "flow_nfe": 2}},
                         str(ckpt), vocoder_checkpoint=str(vckpt), device="cpu")
    assert engine.arch == ARCH_V3 and engine.style_id == 1
    out = tmp_path / "v3.wav"
    samples, rate = engine.synthesize("cà phê", out)
    assert rate == 24000 and samples > 0 and out.exists()
