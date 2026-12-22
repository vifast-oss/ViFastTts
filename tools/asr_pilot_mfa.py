#!/usr/bin/env python3
"""Chạy MFA trên cùng audio với nhiều biến thể text (caption/ASR) để so điểm align.

Mục đích: caption YouTube bị cắt ngắn/sai từ; ASR có thể bổ sung nhưng cũng có lỗi
riêng. Cùng một audio, MFA chấm `alignment_log_likelihood / num_frames`; so sánh trên
cùng bộ clip cho biết biến thể nào khớp âm thanh hơn. Đây là bằng chứng bổ sung, không
thay quyết định nghe tay.

Chạy trong `.venv` của repo; MFA dùng env riêng `/Users/mps/mfa_env`.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.asr_crosscheck import normalize_text

DEFAULT_MFA = "/Users/mps/mfa_env/bin/mfa"
DEFAULT_ACOUSTIC = (
    "/Users/mps/Documents/MFA/pretrained_models/acoustic/vietnamese_mfa.zip"
)
DEFAULT_BASE_DICT = (
    "/Users/mps/Documents/MFA/pretrained_models/dictionary/vietnamese_mfa.dict"
)
DEFAULT_G2P = (
    "/Users/mps/Documents/MFA/pretrained_models/g2p/vietnamese_mfa_g2p"
)
MFA_ROOT = Path("/Users/mps/Documents/MFA")


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sample", type=Path, required=True)
    p.add_argument(
        "--transcripts", type=Path, nargs="*", default=[],
        help="JSONL ASR; caption lấy từ sample. Mỗi file 1 biến thể.",
    )
    p.add_argument("--out-dir", type=Path, required=True)
    p.add_argument("--mfa", default=DEFAULT_MFA)
    p.add_argument("--acoustic", default=DEFAULT_ACOUSTIC)
    p.add_argument("--base-dict", default=DEFAULT_BASE_DICT)
    p.add_argument("--g2p-model", default=DEFAULT_G2P)
    p.add_argument("--num-jobs", type=int, default=6)
    p.add_argument("--limit", type=int, default=0)
    return p.parse_args()


def known_words(dict_path: Path) -> set[str]:
    return {
        line.split("\t", 1)[0]
        for line in dict_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    }


def make_corpus(
    out: Path, label: str, rows: list[dict], texts: dict[str, str]
) -> Path:
    corpus = out / f"corpus_{label}"
    if corpus.exists():
        shutil.rmtree(corpus)
    corpus.mkdir(parents=True)
    for row in rows:
        wid = row["id"]
        src = Path(row["audio_path"])
        if not src.exists():
            raise FileNotFoundError(src)
        (corpus / f"{wid}.wav").symlink_to(src.resolve())
        (corpus / f"{wid}.lab").write_text(
            normalize_text(texts[wid]) + "\n", encoding="utf-8"
        )
    return corpus


def build_dict(
    out: Path, label: str, texts: dict[str, str], base: Path, g2p_model: str
) -> Path:
    """Tạo dict = base + G2P cho các từ OOV của biến thể."""
    base_words = known_words(base)
    words = {w for t in texts.values() for w in normalize_text(t).split()}
    oov = sorted(words - base_words)
    dict_path = out / f"dict_{label}.dict"
    if not oov:
        shutil.copyfile(base, dict_path)
        return dict_path
    oov_txt = out / f"oov_{label}.txt"
    oov_dict = out / f"oov_{label}.dict"
    oov_txt.write_text("\n".join(oov) + "\n", encoding="utf-8")
    env = os.environ.copy()
    env["PATH"] = f"{Path(DEFAULT_MFA).parent}:{env.get('PATH', '')}"
    subprocess.run(
        [DEFAULT_MFA, "g2p", str(oov_txt), g2p_model, str(oov_dict)],
        check=True, env=env, stdout=subprocess.DEVNULL,
    )
    dict_path.write_text(
        base.read_text(encoding="utf-8") + oov_dict.read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    return dict_path


def run_align(
    corpus: Path, dict_path: Path, acoustic: str, aligned: Path, num_jobs: int
) -> None:
    if aligned.exists():
        shutil.rmtree(aligned)
    env = os.environ.copy()
    env["PATH"] = f"{Path(DEFAULT_MFA).parent}:{env.get('PATH', '')}"
    subprocess.run(
        [
            DEFAULT_MFA, "align", str(corpus), str(dict_path), acoustic, str(aligned),
            "--single_speaker", "--num_jobs", str(num_jobs),
            "--beam", "100", "--retry_beam", "400", "--clean",
        ],
        check=True, env=env,
    )


def read_scores(db_path: Path) -> dict[str, float]:
    con = sqlite3.connect(str(db_path))
    try:
        rows = con.execute(
            "select f.name, u.alignment_log_likelihood, u.num_frames "
            "from utterance u join file f on f.id = u.file_id "
            "where u.alignment_log_likelihood is not null and u.num_frames > 0"
        ).fetchall()
    finally:
        con.close()
    return {
        Path(str(path)).stem: float(ll) / float(n)
        for path, ll, n in rows
        if path is not None and n
    }


def main() -> None:
    args = parse_args()
    out = args.out_dir
    out.mkdir(parents=True, exist_ok=True)
    sample = [
        json.loads(line)
        for line in args.sample.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if args.limit:
        sample = sample[: args.limit]
    ids = [r["id"] for r in sample]

    variants: dict[str, dict[str, str]] = {
        "caption": {r["id"]: r["text_norm"] for r in sample}
    }
    for path in args.transcripts:
        rows = {
            r["id"]: r
            for r in (
                json.loads(line)
                for line in path.read_text(encoding="utf-8").splitlines()
                if line.strip()
            )
        }
        variants[path.stem] = {
            wid: (rows.get(wid, {}).get("text") or "") for wid in ids
        }

    results: dict[str, dict] = {}
    for label, texts in variants.items():
        print(f"[mfa-pilot] {label}: {len(texts)} clip", flush=True)
        corpus = make_corpus(out, label, sample, texts)
        dict_path = build_dict(out, label, texts, Path(args.base_dict), args.g2p_model)
        aligned = out / f"aligned_{label}"
        run_align(corpus, dict_path, args.acoustic, aligned, args.num_jobs)
        db_path = MFA_ROOT / f"corpus_{label}" / f"corpus_{label}.db"
        if not db_path.exists():
            # MFA có thể đặt DB theo tên corpus; tìm dự phòng.
            found = sorted(MFA_ROOT.glob(f"corpus_{label}/*.db"))
            if not found:
                raise FileNotFoundError(f"không thấy MFA DB cho {label}")
            db_path = found[0]
        scores = read_scores(db_path)
        per = {wid: scores.get(wid) for wid in ids}
        vals = [v for v in per.values() if v is not None]
        results[label] = {
            "n": len(vals),
            "mean_score": sum(vals) / len(vals) if vals else None,
            "per_clip": per,
        }
        print(
            f"[mfa-pilot] {label}: n={len(vals)} "
            f"mean={results[label]['mean_score']}",
            flush=True,
        )

    (out / "scores.json").write_text(
        json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    labels = list(results)
    lines = [
        "# MFA pilot — caption vs ASR (cùng audio)",
        "",
        "Điểm = `alignment_log_likelihood / num_frames` (cao hơn = khớp âm thanh hơn).",
        "",
        "| biến thể | n | mean score |",
        "| --- | ---: | ---: |",
    ]
    for label in labels:
        r = results[label]
        lines.append(f"| {label} | {r['n']} | {r['mean_score']:.5f} |")
    lines += ["", "## Theo clip", "", "| clip | " + " | ".join(labels) + " |"]
    lines.append("| --- | " + " | ".join(["---:"] * len(labels)) + " |")
    for wid in ids:
        vals = []
        for label in labels:
            v = results[label]["per_clip"].get(wid)
            vals.append("" if v is None else f"{v:.5f}")
        lines.append(f"| {wid} | " + " | ".join(vals) + " |")
    (out / "compare.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"[mfa-pilot] xong: {out / 'compare.md'}", flush=True)


if __name__ == "__main__":
    main()
