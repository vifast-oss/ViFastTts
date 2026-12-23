#!/usr/bin/env python3
"""Web nghe thử nội bộ cho bản small Viên Minh (mới vs cũ).

Chỉ chạy cục bộ, không deploy production. Nạp sẵn hai model PyTorch
(acoustic + vocoder pretrained) rồi phục vụ:

    GET  /?k=<token>       trang nghe thử
    GET  /health           health check
    GET  /api/info         thông tin model + metric tham khảo
    POST /api/tts          JSON {text, model: new|old, speed} → WAV

Token lấy từ `--token` (hoặc sinh ngẫu nhiên) để link tạm qua tunnel không bị
dùng bừa. Muốn đổi/không dùng token thì truyền `--token ''` khi chạy nội bộ.
"""

from __future__ import annotations

import argparse
import json
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from vifasttts import __version__
from vifasttts.config import load_config
from vifasttts.server import TtsEngine

ROOT = Path(__file__).resolve().parents[1]
NEW_CONFIG = ROOT / "runs/acoustic_vienminh_19/resolved_config.json"
NEW_CHECKPOINT = ROOT / "runs/acoustic_vienminh_19/ckpt_19000.pt"
OLD_CONFIG = ROOT / "configs/small_vienminh.yaml"
OLD_CHECKPOINT = ROOT / "runs/acoustic_vienminh/best.pt"
MAX_TEXT_CHARS = 500

DEFAULT_TEXT = (
    "Kính thưa đại chúng, hôm nay chúng ta cùng nhau tìm hiểu về sự tu tập "
    "và chuyển hóa khổ đau."
)
PRESETS = [
    "Kính thưa đại chúng, hôm nay chúng ta cùng nhau tìm hiểu về sự tu tập và chuyển hóa khổ đau.",
    "Khi tâm được tĩnh lặng, chúng ta mới có thể thấy rõ những gì đang diễn ra trong mình.",
    "Chúng ta hãy kiên nhẫn quan sát hơi thở, để cho mọi ý niệm lắng xuống một cách tự nhiên.",
    "Mỗi người đều có những nỗi khổ riêng, nhưng khổ đau nào cũng có thể được nhìn thấy và chuyển hóa.",
    "Dạ thầy ơi, con có một câu hỏi muốn được thầy chỉ dạy cho con.",
]


def _html() -> str:
    """Trang HTML tự chứa: một ô nhập, chọn model và so sánh A/B."""
    presets = "".join(
        f'<button type="button" class="preset" data-text="{text}">{text}</button>'
        for text in PRESETS
    )
    return f"""<!doctype html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Viên Minh — Nghe thử bản small</title>
<style>
  :root {{ --bg:#f4f1e9; --card:#fffdf8; --ink:#2b241d; --muted:#7c7064;
           --accent:#8f4b2e; --accent2:#2f6f5e; --border:#e5dccd; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--bg); color:var(--ink);
          font-family: system-ui, -apple-system, "Segoe UI", sans-serif; }}
  main {{ max-width: 980px; margin: 0 auto; padding: 24px 16px 64px; }}
  header {{ margin-bottom: 20px; }}
  h1 {{ margin: 0 0 4px; font-size: clamp(24px, 4vw, 34px); letter-spacing: -0.02em; }}
  .sub {{ color: var(--muted); margin: 0; }}
  .note {{ font-size: 13px; color: var(--muted); line-height: 1.5; margin-top: 8px; }}
  .card {{ background: var(--card); border: 1px solid var(--border);
           border-radius: 18px; padding: 18px; margin-top: 16px;
           box-shadow: 0 8px 28px rgba(73, 45, 20, 0.06); }}
  textarea {{ width: 100%; min-height: 108px; resize: vertical; border: 1px solid var(--border);
              border-radius: 12px; padding: 12px; font: inherit; background: #fffefb; }}
  label {{ display: block; font-size: 13px; color: var(--muted); margin-bottom: 6px; }}
  .presets {{ display: flex; flex-wrap: wrap; gap: 8px; margin-top: 10px; }}
  .preset {{ border: 1px solid var(--border); background: #faf6ee; color: var(--ink);
             border-radius: 999px; padding: 6px 11px; font-size: 12px; cursor: pointer; }}
  .preset:hover {{ border-color: #cbbda8; }}
  .row {{ display: flex; gap: 14px; align-items: center; flex-wrap: wrap; margin-top: 14px; }}
  .speed {{ display: flex; align-items: center; gap: 8px; }}
  .speed input {{ width: 140px; }}
  .btn {{ border: 0; border-radius: 999px; padding: 10px 16px; font-weight: 650;
          cursor: pointer; background: var(--accent); color: white; }}
  .btn.secondary {{ background: #e9e0d2; color: #3b3127; }}
  .btn.outline {{ background: transparent; color: var(--accent2); border: 1px solid var(--accent2); }}
  .btn:disabled {{ opacity: .55; cursor: wait; }}
  .status {{ font-size: 13px; color: var(--muted); margin-top: 10px; min-height: 20px; }}
  .grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-top: 16px; }}
  .model {{ border: 1px solid var(--border); border-radius: 14px; padding: 14px; }}
  .model.new {{ border-color: #b7d4c9; background: #f5fbf8; }}
  .model h2 {{ margin: 0 0 2px; font-size: 17px; }}
  .tag {{ display: inline-block; font-size: 11px; border-radius: 999px; padding: 2px 8px;
          background: #e7f1ed; color: #2f6f5e; margin-left: 6px; vertical-align: middle; }}
  .tag.old {{ background: #f0e8db; color: #76533a; }}
  .model p {{ margin: 4px 0 10px; font-size: 13px; color: var(--muted); line-height: 1.4; }}
  audio {{ width: 100%; height: 38px; }}
  .download {{ display: inline-block; margin-top: 8px; font-size: 12px; color: var(--accent2); }}
  .warn {{ border-left: 3px solid #c58a44; padding-left: 10px; font-size: 12px; color: #6d563d;
           line-height: 1.5; margin-top: 14px; }}
  .metrics {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-top: 10px; }}
  .metric {{ border: 1px solid var(--border); border-radius: 10px; padding: 8px; }}
  .metric b {{ display: block; font-size: 17px; }}
  .metric span {{ font-size: 11px; color: var(--muted); }}
  footer {{ color: var(--muted); font-size: 12px; margin-top: 20px; line-height: 1.5; }}
  @media (max-width: 720px) {{ .grid {{ grid-template-columns: 1fr; }} .metrics {{ grid-template-columns: 1fr 1fr; }} }}
</style>
</head>
<body>
<main>
  <header>
    <h1>Viên Minh · nghe thử bản small</h1>
    <p class="sub">Bản nội bộ — chưa deploy. So sánh bản mới (19k) và bản cũ.</p>
    <p class="note">Nhập chữ rồi bấm nghe. Đây là giọng tổng hợp, không phải bản ghi thật.</p>
  </header>

  <section class="card">
    <label for="text">Câu cần đọc</label>
    <textarea id="text" maxlength="{MAX_TEXT_CHARS}" spellcheck="false">{DEFAULT_TEXT}</textarea>
    <div class="presets">{presets}</div>
    <div class="row">
      <div class="speed">
        <label for="speed" style="margin:0">Tốc độ</label>
        <input id="speed" type="range" min="0.8" max="1.2" step="0.05" value="1">
        <span id="speedVal">1.00×</span>
      </div>
      <button class="btn" id="btnNew">Nghe bản mới</button>
      <button class="btn secondary" id="btnOld">Nghe bản cũ</button>
      <button class="btn outline" id="btnBoth">So sánh A/B</button>
    </div>
    <div class="status" id="status">Sẵn sàng. Lần đầu có thể chờ vài giây để nạp model.</div>
  </section>

  <section class="grid">
    <article class="model new">
      <h2>Bản mới <span class="tag">19k</span></h2>
      <p>19k: CER/free tốt hơn 14k; output còn ngắn hơn bản cũ.</p>
      <audio id="audioNew" controls preload="none"></audio>
      <a class="download" id="dlNew" download="vienminh_new.wav" style="display:none">Tải WAV</a>
    </article>
    <article class="model">
      <h2>Bản cũ <span class="tag old">baseline</span></h2>
      <p>Bản trước đó, đã train 19k bước.</p>
      <audio id="audioOld" controls preload="none"></audio>
      <a class="download" id="dlOld" download="vienminh_old.wav" style="display:none">Tải WAV</a>
    </article>
  </section>

  <section class="card">
    <h2 style="margin:0 0 4px;font-size:16px">Tham khảo (cùng 60 clip kiểm tra)</h2>
    <div class="metrics">
      <div class="metric"><b>11,22 dB</b><span>mel MAE — bản mới 19k (cũ 13,82)</span></div>
      <div class="metric"><b>0,376</b><span>CER — bản mới 19k (cũ 0,426)</span></div>
      <div class="metric"><b>0,897</b><span>length_ratio — cũ 1,015</span></div>
    </div>
    <div class="warn">Chưa nghe lại bằng tai; số đo trên 60 clip, chưa phải kết luận toàn bộ.
      Bản mới đang ngắn hơn bản cũ; nếu nghe thấy nuốt chữ hoặc sai thanh, báo lại.</div>
  </section>
  <footer>ViFastTts · nội bộ · bản mới: 19.000 bước (14.000 best val nhưng free-run kém hơn) · không deploy production.</footer>
</main>
<script>
const $ = (id) => document.getElementById(id);
const textEl = $('text'), speedEl = $('speed'), speedVal = $('speedVal');
let busy = false;
speedEl.addEventListener('input', () => {{ speedVal.textContent = Number(speedEl.value).toFixed(2) + '×'; }});
document.querySelectorAll('.preset').forEach((b) => b.addEventListener('click', () => {{
  textEl.value = b.dataset.text; textEl.focus();
}}));
function setStatus(msg) {{ $('status').textContent = msg; }}
function setBusy(v) {{
  busy = v;
  for (const id of ['btnNew','btnOld','btnBoth']) $(id).disabled = v;
}}
async function synth(model) {{
  const text = textEl.value.trim();
  if (!text) {{ setStatus('Chưa có câu để đọc.'); return; }}
  const t0 = performance.now();
  setStatus((model === 'new' ? 'Đang tạo bản mới…' : 'Đang tạo bản cũ…'));
  const res = await fetch('/api/tts', {{
    method: 'POST', headers: {{ 'Content-Type': 'application/json' }},
    body: JSON.stringify({{ text, model, speed: Number(speedEl.value) }}),
  }});
  if (!res.ok) {{
    let msg = 'Lỗi ' + res.status;
    try {{ msg += ': ' + (await res.json()).error; }} catch (_) {{}}
    throw new Error(msg);
  }}
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const audio = $(model === 'new' ? 'audioNew' : 'audioOld');
  const dl = $(model === 'new' ? 'dlNew' : 'dlOld');
  if (audio.dataset.url) URL.revokeObjectURL(audio.dataset.url);
  audio.src = url; audio.dataset.url = url;
  dl.href = url; dl.style.display = 'inline-block';
  const sec = ((performance.now() - t0) / 1000).toFixed(1);
  return {{ audio, sec }};
}}
async function run(model) {{
  if (busy) return;
  setBusy(true);
  try {{
    const r = await synth(model);
    await r.audio.play();
    setStatus((model === 'new' ? 'Đã tạo bản mới' : 'Đã tạo bản cũ') + ` · ${{r.sec}} giây`);
  }} catch (e) {{ setStatus(e.message || String(e)); }}
  finally {{ setBusy(false); }}
}}
$('btnNew').addEventListener('click', () => run('new'));
$('btnOld').addEventListener('click', () => run('old'));
$('btnBoth').addEventListener('click', async () => {{
  if (busy) return;
  setBusy(true);
  try {{
    setStatus('Đang tạo bản mới…');
    const a = await synth('new');
    setStatus('Đang tạo bản cũ…');
    const b = await synth('old');
    a.audio.play();
    setStatus(`Xong: mới ${{a.sec}}s · cũ ${{b.sec}}s`);
  }} catch (e) {{ setStatus(e.message || String(e)); }}
  finally {{ setBusy(false); }}
}});
</script>
</body>
</html>"""


class PreviewServer(ThreadingHTTPServer):
    """ThreadingHTTPServer kèm token, hai engine và lock suy luận."""

    daemon_threads = True

    def __init__(self, address: tuple[str, int], token: str, engines: dict[str, TtsEngine],
                 info: dict[str, Any]) -> None:
        super().__init__(address, PreviewHandler)
        self.token = token
        self.engines = engines
        self.info = info
        self.infer_lock = threading.Lock()


class PreviewHandler(BaseHTTPRequestHandler):
    """Handler trang nghe thử + API WAV; tắt log mặc định."""

    server: PreviewServer

    def _authorized(self) -> bool:
        """Token từ query/cookie/header; token rỗng = mở nội bộ."""
        token = self.server.token
        if not token:
            return True
        query = parse_qs(urlparse(self.path).query)
        supplied = (query.get("k") or [""])[0]
        if not supplied:
            cookie = self.headers.get("Cookie", "")
            for part in cookie.split(";"):
                key, _, value = part.strip().partition("=")
                if key == "vm_preview":
                    supplied = value
        if not supplied:
            supplied = self.headers.get("X-Preview-Key", "")
        return secrets.compare_digest(supplied, token)

    def _deny(self) -> None:
        """Trả 403 gọn thay vì lộ nội dung khi thiếu token."""
        body = "Cần mở đúng link có token (?k=...).".encode()
        self.send_response(403)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/health":
            self._json(200, {"status": "ok", "version": __version__})
            return
        if not self._authorized():
            self._deny()
            return
        if path == "/api/info":
            self._json(200, self.server.info)
            return
        if path in ("/", "/index.html"):
            query = parse_qs(urlparse(self.path).query)
            token = self.server.token
            body = _html().encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Robots-Tag", "noindex, nofollow")
            if token and (query.get("k") or [""])[0] == token:
                self.send_header("Set-Cookie", f"vm_preview={token}; Path=/; HttpOnly; SameSite=Lax; Max-Age=86400")
            self.end_headers()
            self.wfile.write(body)
            return
        self._json(404, {"error": "not found"})

    def do_POST(self) -> None:
        if urlparse(self.path).path != "/api/tts":
            self._json(404, {"error": "not found"})
            return
        if not self._authorized():
            self._deny()
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 64 * 1024:
                raise ValueError("body rỗng hoặc quá lớn")
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            if not isinstance(payload, dict):
                raise TypeError("body phải là JSON object")
            text = str(payload.get("text", "")).strip()
            if not text:
                raise ValueError("Thiếu 'text'")
            if len(text) > MAX_TEXT_CHARS:
                raise ValueError(f"Văn bản quá dài (>{MAX_TEXT_CHARS} ký tự)")
            model = str(payload.get("model", "new"))
            if model not in self.server.engines:
                raise ValueError("model phải là 'new' hoặc 'old'")
            speed = float(payload.get("speed", 1.0))
            if not 0.8 <= speed <= 1.25:
                raise ValueError("speed phải trong khoảng 0.8–1.25")
        except (ValueError, TypeError, json.JSONDecodeError) as exc:
            self._json(400, {"error": str(exc)})
            return
        try:
            with self.server.infer_lock:
                started = time.perf_counter()
                audio = self.server.engines[model].synthesize_bytes({
                    "text": text, "speed": speed, "max_chars": 400,
                    "peak_normalize": True,
                })
                elapsed_ms = int((time.perf_counter() - started) * 1000)
        except Exception as exc:  # noqa: BLE001 - server phải trả 500 thay vì sập
            self._json(500, {"error": f"lỗi tổng hợp: {exc}"})
            return
        self.send_response(200)
        self.send_header("Content-Type", "audio/wav")
        self.send_header("Content-Length", str(len(audio)))
        self.send_header("X-Synth-Ms", str(elapsed_ms))
        self.send_header("X-Model", model)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(audio)

    def log_message(self, *args: Any) -> None:
        """Tắt log mặc định để tránh ồn khi chạy nội bộ."""


def main() -> None:
    """Nạp hai model, mở server; in URL kèm token để mở ngay."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=7861)
    parser.add_argument("--device", default="mps")
    parser.add_argument("--new-config", default=str(NEW_CONFIG))
    parser.add_argument("--new-checkpoint", default=str(NEW_CHECKPOINT))
    parser.add_argument("--old-config", default=str(OLD_CONFIG))
    parser.add_argument("--old-checkpoint", default=str(OLD_CHECKPOINT))
    parser.add_argument("--token", default=None, help="Token truy cập; bỏ trống = sinh ngẫu nhiên")
    parser.add_argument("--no-old", action="store_true", help="Không nạp model cũ")
    parser.add_argument("--no-token", action="store_true", help="Tắt token (chỉ nên dùng với Tailscale)")
    args = parser.parse_args()

    engines: dict[str, TtsEngine] = {}
    t0 = time.perf_counter()
    engines["new"] = TtsEngine(load_config(args.new_config), args.new_checkpoint,
                               device=args.device)
    if not args.no_old:
        engines["old"] = TtsEngine(load_config(args.old_config), args.old_checkpoint,
                                   device=args.device)
    token = "" if args.no_token else (args.token or secrets.token_urlsafe(12))
    info = {
        "version": __version__,
        "device": args.device,
        "new": {"checkpoint": args.new_checkpoint, "label": "19k",
                "mel_mae_db": 11.22, "cer": 0.376, "length_ratio": 0.897},
        "old": {"checkpoint": args.old_checkpoint, "label": "baseline",
                "mel_mae_db": 13.82, "cer": 0.426, "length_ratio": 1.015},
        "load_seconds": round(time.perf_counter() - t0, 2),
        "max_text_chars": MAX_TEXT_CHARS,
    }
    server = PreviewServer((args.host, args.port), token, engines, info)
    print(f"Viên Minh preview: http://{args.host}:{server.server_address[1]}/"
          + (f"?k={token}" if token else ""), flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:  # pragma: no cover
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
