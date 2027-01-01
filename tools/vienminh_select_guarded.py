#!/usr/bin/env python3
"""Chọn nâng cấp seed per-clip có cổng bảo vệ chất lượng (giảng dài Viên Minh).

Mỗi clip có một bản đang chọn (incumbent) và các seed ứng viên. Ứng viên chỉ được
vào bảng xếp hạng nếu không làm giảm quá ngưỡng các thước đo tự nhiên/giống giọng/
độ rõ/âm sắc/nhịp/độ dốc F0 so với bản đang chọn. Sau đó các bản qua cổng (cùng
incumbent) được xếp hạng bằng nhau trên 6 tiêu chí: CER thấp, UTMOS cao, SV cao,
lỗi |F0−thật| thấp, lỗi log-centroid thấp, lỗi thời lượng thấp. Điểm thấp nhất thắng.

Cổng ``slope`` (vòng 15): lỗi log2 của |độ dốc F0| so bản thật không được xấu hơn
incumbent quá 0,5 octave (≈1,41×). Vòng 14 đã gặp long0019: mọi thước khác tốt hơn
nhưng |slope| 442 → 164 cents/s (thật 977), rất dễ nghe phẳng; cổng cũ không bắt
được nên phải veto tay. ``slope`` là trường tuỳ chọn trong ``real``/``incumbent``/
``candidates``; thiếu trường thì cổng ghi ``None`` và không chặn (input cũ).

Input JSON:
{
  "guards": {"utmos": 0.05, "sv": 0.02, "cer": 0.02, "f0": 0.5, "cent": 0.20, "dur": 0.5},
  "clips": [{
    "id": "...",
    "real": {"f0": 128.4, "cent": 622.0, "dur": 9.7, "slope": 496.1},
    "incumbent": {"name": "INC", "path": "...", "cer": 0.06, "wer": 0.1,
                  "utmos": 2.6, "sv": 0.94, "f0": 128.0, "cent": 565.0, "dur": 8.7,
                  "slope": 417.3},
    "candidates": [{"name": "h1_s300", "path": "...", ...}]
  }]
}
`guards` có thể bỏ qua để dùng mặc định. `--plan` chỉ ghi các clip đổi sang ứng viên mới
(map id → đường dẫn wav); clip giữ incumbent không xuất hiện để trộn bằng
`tools/vienminh_select_seeds.py`.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

DEFAULT_GUARDS = {
    "utmos": 0.05,  # không giảm quá 0,05 điểm tự nhiên
    "sv": 0.02,     # không giảm quá 0,02 tương đồng giọng
    "cer": 0.02,    # không tăng quá 0,02 CER
    "f0": 0.5,      # lỗi F0 (semitones) không lớn hơn bản cũ quá 0,5 st
    "cent": 0.20,   # lỗi log2 centroid không lớn hơn bản cũ quá 0,20
    "dur": 0.5,     # lỗi thời lượng không lớn hơn bản cũ quá 0,5 s
    "slope": 0.5,   # lỗi log2 |độ dốc F0| so bản thật không xấu hơn bản cũ quá 0,5 octave
}
_EPS = 1e-9  # tránh sai số dấu phẩy động đúng ngay ngưỡng (vd 2.6 - 0.05)
CRITERIA = ("cer", "utmos", "sv", "f0diff", "centdist", "durdiff")


def compute_errors(candidate: dict, real: dict) -> dict:
    """Tính lỗi so bản thật cho một bản audio; không sửa dict gốc."""
    out = dict(candidate)
    out["f0diff"] = abs(12.0 * math.log2(out["f0"] / real["f0"]))
    out["centdist"] = abs(math.log2(out["cent"] / real["cent"]))
    out["durdiff"] = abs(out["dur"] - real["dur"])
    if out.get("slope") is not None and real.get("slope") is not None:
        out["slopedist"] = abs(math.log2(max(out["slope"], 1e-9) / max(real["slope"], 1e-9)))
    return out


def guard_results(candidate: dict, incumbent: dict, thresholds: dict | None = None) -> dict[str, bool]:
    """Cổng so ứng viên (đã enrich) với incumbent (đã enrich)."""
    t = dict(DEFAULT_GUARDS)
    if thresholds:
        t.update(thresholds)
    gates = {
        "utmos": candidate["utmos"] >= incumbent["utmos"] - t["utmos"] - _EPS,
        "sv": candidate["sv"] >= incumbent["sv"] - t["sv"] - _EPS,
        "cer": candidate["cer"] <= incumbent["cer"] + t["cer"] + _EPS,
        "f0": candidate["f0diff"] <= incumbent["f0diff"] + t["f0"] + _EPS,
        "cent": candidate["centdist"] <= incumbent["centdist"] + t["cent"] + _EPS,
        "dur": candidate["durdiff"] <= incumbent["durdiff"] + t["dur"] + _EPS,
    }
    if "slopedist" in candidate and "slopedist" in incumbent:
        gates["slope"] = candidate["slopedist"] <= incumbent["slopedist"] + t["slope"] + _EPS
    else:
        gates["slope"] = None  # input cũ không có |slope| → không đủ dữ liệu, không chặn
    return gates


def _avg_ranks(pool: list[dict], key: str, higher: bool) -> dict[str, float]:
    """Thứ hạng trung bình khi đồng điểm (0 là tốt nhất)."""
    ordered = sorted(pool, key=lambda row: row[key], reverse=higher)
    ranks: dict[str, float] = {}
    i = 0
    while i < len(ordered):
        j = i + 1
        while j < len(ordered) and ordered[j][key] == ordered[i][key]:
            j += 1
        avg = (i + j - 1) / 2.0
        for k in range(i, j):
            ranks[ordered[k]["name"]] = avg
        i = j
    return ranks


def select_clip(real: dict, incumbent: dict, candidates: list[dict],
                thresholds: dict | None = None) -> tuple[dict, dict, list[dict]]:
    """Trả (bản thắng, incumbent đã enrich, các ứng viên đã enrich/có cổng)."""
    inc = compute_errors(incumbent, real)
    cands = []
    seen = {inc["name"]}
    for raw in candidates:
        cand = compute_errors(raw, real)
        if cand["name"] in seen:
            raise ValueError(f"trùng tên ứng viên: {cand['name']}")
        seen.add(cand["name"])
        gates = guard_results(cand, inc, thresholds)
        cand["guards"] = gates
        cand["passes"] = all(gate is not False for gate in gates.values())
        cands.append(cand)
    pool = [inc] + [cand for cand in cands if cand["passes"]]
    ranks = {
        "cer": _avg_ranks(pool, "cer", higher=False),
        "utmos": _avg_ranks(pool, "utmos", higher=True),
        "sv": _avg_ranks(pool, "sv", higher=True),
        "f0diff": _avg_ranks(pool, "f0diff", higher=False),
        "centdist": _avg_ranks(pool, "centdist", higher=False),
        "durdiff": _avg_ranks(pool, "durdiff", higher=False),
    }
    for row in pool:
        row["score"] = float(sum(ranks[key][row["name"]] for key in CRITERIA))
    best = min(pool, key=lambda row: (row["score"], -row["utmos"], row["cer"]))
    return best, inc, cands


def select_all(data: dict) -> tuple[dict[str, str], list[dict]]:
    """Chọn toàn bộ clip; trả plan chỉ gồm clip đổi và báo cáo đầy đủ."""
    thresholds = dict(DEFAULT_GUARDS)
    thresholds.update(data.get("guards", {}))
    plan: dict[str, str] = {}
    report = []
    for clip in data["clips"]:
        incumbent = dict(clip["incumbent"])
        incumbent.setdefault("name", "INC")
        best, inc, cands = select_clip(clip["real"], incumbent, clip.get("candidates", []), thresholds)
        if best["name"] != inc["name"]:
            plan[clip["id"]] = best["path"]
        report.append({
            "id": clip["id"], "real": clip["real"], "chosen": best["name"],
            "chosen_path": best["path"], "inc": inc, "candidates": cands,
            "passing": [c["name"] for c in cands if c["passes"]],
        })
    return plan, report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--input", required=True, help="JSON gồm guards + clips (incumbent, candidates)")
    parser.add_argument("--plan", required=True, help="JSON {id: wav} chỉ cho clip đổi")
    parser.add_argument("--report", default="", help="JSON báo cáo đầy đủ (tuỳ chọn)")
    args = parser.parse_args()
    data = json.loads(Path(args.input).read_text(encoding="utf-8"))
    plan, report = select_all(data)
    Path(args.plan).write_text(json.dumps(plan, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if args.report:
        Path(args.report).write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    changed = [row["id"].split("_")[-1] for row in report if row["chosen"] != row["inc"]["name"]]
    print(f"chọn {len(plan)}/{len(data['clips'])} clip: {' '.join(changed) if changed else '(không)'}")


if __name__ == "__main__":
    main()
