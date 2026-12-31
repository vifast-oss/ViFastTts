#!/usr/bin/env python3
"""Trộn các clip đã chọn seed vào một bộ audio gốc (best-of-N cho demo/eval).

Plan JSON: {"<id>": "<đường dẫn wav đã chọn>", ...}. Tool copy toàn bộ bộ gốc
sang thư mục đích rồi thay các clip trong plan; không sửa bộ gốc.
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path


def _load_plan(path: str | Path) -> dict[str, Path]:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise TypeError("plan phải là JSON object {id: đường dẫn wav}")
    plan: dict[str, Path] = {}
    for key, value in raw.items():
        wav = Path(str(value))
        if not wav.exists():
            raise FileNotFoundError(f"không có audio đã chọn cho {key}: {wav}")
        plan[str(key)] = wav
    return plan


def merge_seed_plan(base_dir: str | Path, out_dir: str | Path, plan: dict[str, Path]) -> dict:
    """Copy base → out rồi thay các clip trong plan; trả summary để ghi log."""
    base = Path(base_dir)
    out = Path(out_dir)
    if not base.is_dir():
        raise FileNotFoundError(f"không có bộ gốc: {base}")
    base_ids = {path.stem for path in base.glob("*.wav")}
    missing = sorted(set(plan) - base_ids)
    if missing:
        raise ValueError(f"plan có id không nằm trong bộ gốc: {missing}")
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)
    for wav in sorted(base.glob("*.wav")):
        shutil.copy2(wav, out / wav.name)
    replaced: list[dict] = []
    for rid, source in sorted(plan.items()):
        shutil.copy2(source, out / f"{rid}.wav")
        replaced.append({"id": rid, "source": str(source)})
    summary = {
        "base_dir": str(base), "out_dir": str(out), "base_clips": len(base_ids),
        "replaced": len(replaced), "items": replaced,
    }
    (out / "seed_select_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8",
    )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base-dir", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--plan", required=True, help="JSON {id: đường dẫn wav}")
    args = parser.parse_args()
    summary = merge_seed_plan(args.base_dir, args.out_dir, _load_plan(args.plan))
    print(f"đã trộn {summary['replaced']}/{summary['base_clips']} clip → {summary['out_dir']}")


if __name__ == "__main__":
    main()
