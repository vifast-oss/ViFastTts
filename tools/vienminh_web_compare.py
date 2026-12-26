#!/usr/bin/env python3
"""Web nghe so sánh nhiều bản model Viên Minh (nội bộ, không deploy production).

Mỗi model là một card; bấm "Tạo tất cả" để nghe A/B cùng câu. Token bảo vệ
link tạm qua tunnel. Không dùng cho production.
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
# (key, config, checkpoint, nhãn, mô tả)
MODELS = [
    ("old", "configs/small_vienminh.yaml", "runs/acoustic_vienminh/best.pt",
     "Bản cũ", "baseline trước đây, 19k bước"),
    ("new19", "runs/acoustic_vienminh_19/resolved_config.json", "runs/acoustic_vienminh_19/ckpt_19000.pt",
     "19k", "bản 19k hiện tại trên web"),
    ("denoise", "runs/acoustic_vienminh_19_nr95_cached/resolved_config.json",
     "runs/acoustic_vienminh_19_nr95_cached/ckpt_20000.pt",
     "Denoise 9,5k", "fine-tune trên 9.500 segment đã denoise"),
    ("final", "runs/acoustic_vienminh_19_nr95_full/resolved_config.json",
     "runs/acoustic_vienminh_19_nr95_full/ckpt_20000.pt",
     "Final processed", "fine-tune cuối trên tập đã xử lý"),
    ("interp05", "runs/acoustic_vienminh_19_nr95_interp05/resolved_config.json",
     "runs/acoustic_vienminh_19_nr95_interp05/ckpt_20000.pt",
     "Final 0.5", "pha 50% trọng số 19k và final — giảm rè vừa phải"),
    ("n0", "runs/acoustic_ngochuyen_q/resolved_config.json", "runs/acoustic_ngochuyen_q/init_q.pt",
     "N0 (tham chiếu)", "giọng Ngọc Huyền, dữ liệu sạch — chỉ để so nền rè"),
]

DEFAULT_TITLE = "Viên Minh — so sánh các bản"
DEFAULT_SUBTITLE = "Nội bộ. Cùng câu, cùng Vocos; nghe để phân biệt mức rè và độ rõ."
DEFAULT_NOTE = (
    "Bản <b>Denoise 9,5k</b> và <b>Final processed</b> được train trên dữ liệu đã lọc ồn. "
    "<b>N0</b> là giọng khác, dùng làm mốc sạch. Số đo tham khảo, không thay cho tai nghe."
)


def load_model_specs(path: str | None = None) -> list[tuple[str, str, str, str, str]]:
    """Danh sách model từ JSON (key, label, config, checkpoint, note) hoặc MODELS gốc."""
    if not path:
        return MODELS
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data = data.get("models", [])
    if not isinstance(data, list):
        raise TypeError("models-json phải là list hoặc {'models': list}")
    specs: list[tuple[str, str, str, str, str]] = []
    seen: set[str] = set()
    for item in data:
        if not isinstance(item, dict):
            raise TypeError("mỗi model phải là object")
        key = str(item.get("key", "")).strip()
        if not key or key in seen:
            raise ValueError(f"key model thiếu hoặc trùng: {key!r}")
        missing = [field for field in ("label", "config", "checkpoint") if not item.get(field)]
        if missing:
            raise ValueError(f"model {key} thiếu {missing}")
        seen.add(key)
        specs.append((key, str(item["config"]), str(item["checkpoint"]), str(item["label"]), str(item.get("note", ""))))
    if not specs:
        raise ValueError("models-json rỗng")
    return specs


def _page(title: str = DEFAULT_TITLE, subtitle: str = DEFAULT_SUBTITLE, note: str = DEFAULT_NOTE) -> str:
    """HTML tự chứa: nhiều card model, nút tạo tất cả và nghe riêng."""
    presets = "".join(f'<button class="preset" data-text="{p}">{p}</button>' for p in PRESETS)
    return f"""<!doctype html>
<html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
:root{{--bg:#f4f1e9;--card:#fffdf8;--ink:#2b241d;--muted:#7c7064;--accent:#8f4b2e;--border:#e5dccd}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--bg);color:var(--ink);font-family:system-ui,-apple-system,"Segoe UI",sans-serif}}
main{{max-width:1080px;margin:0 auto;padding:24px 16px 64px}}
h1{{margin:0 0 4px;font-size:clamp(24px,4vw,34px);letter-spacing:-.02em}}
.sub{{color:var(--muted);margin:0}}.note{{font-size:13px;color:var(--muted);line-height:1.5;margin-top:8px}}
.card{{background:var(--card);border:1px solid var(--border);border-radius:18px;padding:18px;margin-top:16px;box-shadow:0 8px 28px rgba(73,45,20,.06)}}
textarea{{width:100%;min-height:100px;resize:vertical;border:1px solid var(--border);border-radius:12px;padding:12px;font:inherit;background:#fffefb}}
.presets{{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}}
.preset{{border:1px solid var(--border);background:#faf6ee;color:var(--ink);border-radius:999px;padding:6px 11px;font-size:12px;cursor:pointer}}
.row{{display:flex;gap:14px;align-items:center;flex-wrap:wrap;margin-top:14px}}
.btn{{border:0;border-radius:999px;padding:10px 16px;font-weight:650;cursor:pointer;background:var(--accent);color:#fff}}
.btn.secondary{{background:#e9e0d2;color:#2b241d}}
.btn:disabled{{opacity:.55;cursor:wait}}
.status{{font-size:13px;color:var(--muted);margin-top:12px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:14px;margin-top:16px}}
.model{{background:var(--card);border:1px solid var(--border);border-radius:18px;padding:16px}}
.model h2{{margin:0 0 4px;font-size:16px}}.model p{{font-size:12px;color:var(--muted);margin:0 0 10px;line-height:1.45}}
.tag{{display:inline-block;font-size:11px;font-weight:650;border-radius:999px;padding:2px 8px;background:#efe4d3;color:#6d4a30;margin-left:6px}}
audio{{width:100%;margin-top:8px}}
.dl{{font-size:12px;color:var(--accent);display:inline-block;margin-top:6px}}
.warn{{font-size:12px;color:#8a4a2a;background:#fff3e6;border:1px solid #f0d4b8;border-radius:12px;padding:10px;margin-top:14px;line-height:1.5}}
footer{{color:var(--muted);font-size:12px;margin-top:24px}}
</style></head><body><main>
<header><h1>{title}</h1>
<p class="sub">{subtitle}</p>
<p class="note">{note}</p></header>

<section class="card"><label>Câu cần đọc</label>
<textarea id="text" maxlength="{MAX_TEXT_CHARS}">{DEFAULT_TEXT}</textarea>
<div class="presets">{presets}</div>
<div class="row"><label style="margin:0">Tốc độ</label>
<input id="speed" type="range" min="0.8" max="1.2" step="0.05" value="1"><span id="speedVal">1.00×</span>
<button class="btn" id="btnAll">Tạo tất cả</button>
<button class="btn secondary" id="btnStop" disabled>Dừng</button></div>
<div class="status" id="status">Sẵn sàng. Lần đầu mỗi model có thể chờ vài giây.</div></section>

<section class="grid" id="grid"></section>
<section class="card"><div class="warn">Trang nội bộ, không deploy production. Thứ tự nghe gợi ý:
19k → Denoise 9,5k → Final processed. Nếu nghe còn rè, ghi lại câu và model để mình
khoanh vùng (rè do dữ liệu nền hay do nhãn).</div></section>
<footer>ViFastTts · {__version__} · so sánh model, không phát hành.</footer>
</main><script>
const $=(id)=>document.getElementById(id); const textEl=$('text'), speedEl=$('speed');
let busy=false, stop=false, models=[];
speedEl.addEventListener('input',()=>speedEl.nextElementSibling.textContent=Number(speedEl.value).toFixed(2)+'×');
function esc(s){{return String(s).replace(/[&<>"']/g,c=>({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c]))}}
function setStatus(m){{$('status').textContent=m}}
function setBusy(v){{busy=v;$('btnAll').disabled=v;$('btnStop').disabled=!v;document.querySelectorAll('.play').forEach(b=>b.disabled=v);}}
document.querySelectorAll('.preset').forEach(b=>b.addEventListener('click',()=>{{textEl.value=b.dataset.text;textEl.focus();}}));
async function synth(m){{
 const text=textEl.value.trim(); if(!text) throw new Error('Chưa có câu để đọc.');
 const r=await fetch('/api/tts',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{text,model:m.key,speed:Number(speedEl.value)}})}});
 if(!r.ok){{let x='Lỗi '+r.status;try{{x+=': '+(await r.json()).error}}catch(e){{}}throw new Error(x)}}
 const blob=await r.blob(), url=URL.createObjectURL(blob), a=document.getElementById('audio-'+m.key), d=document.getElementById('dl-'+m.key);
 if(a.dataset.url)URL.revokeObjectURL(a.dataset.url); a.src=url;a.dataset.url=url;d.href=url;d.style.display='inline-block';
 return a;
}}
async function runOne(m){{setStatus('Đang tạo '+m.label+'…');
 try{{const a=await synth(m);await a.play();setStatus('Đã tạo '+m.label)}}catch(e){{setStatus(m.label+': '+e.message)}}}}
async function runAll(){{if(busy)return;setBusy(true);stop=false;
 for(const m of models){{if(stop)break;await runOne(m);if(!stop)await new Promise(r=>setTimeout(r,150));}}
 setBusy(false);setStatus(stop?'Đã dừng.':'Đã tạo xong tất cả — bấm play từng bản.');}}
$('btnAll').addEventListener('click',runAll);
$('btnStop').addEventListener('click',()=>{{stop=true;}});
fetch('/api/info').then(r=>r.json()).then(info=>{{models=info.models;
 $('grid').innerHTML=models.map(m=>`<article class="model"><h2>${{esc(m.label)}}<span class="tag">${{esc(m.key)}}</span></h2><p>${{esc(m.note)}}</p><audio id="audio-${{m.key}}" controls preload="none"></audio><a class="dl" id="dl-${{m.key}}" download="vienminh-${{m.key}}.wav" style="display:none">Tải WAV</a><button class="btn secondary play" data-key="${{m.key}}" style="margin-top:8px">Nghe ${{esc(m.label)}}</button></article>`).join('');
 document.querySelectorAll('.play').forEach(b=>b.addEventListener('click',()=>{{const m=models.find(x=>x.key===b.dataset.key);if(!m)return;if(busy)return;setBusy(true);runOne(m).finally(()=>setBusy(false));}}));
}}).catch(e=>setStatus('Không tải được danh sách model: '+e.message));
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    """Handler GET trang/info và POST tổng hợp; không log token."""
    server: CompareServer

    def log_message(self, fmt: str, *args: Any) -> None:
        return

    def _authorized(self) -> bool:
        token = self.server.token
        if not token:
            return True
        supplied = (parse_qs(urlparse(self.path).query).get("k") or [""])[0]
        if not supplied:
            for part in self.headers.get("Cookie", "").split(";"):
                key, _, value = part.strip().partition("=")
                if key == "vm_preview":
                    supplied = value
        return secrets.compare_digest(supplied, token)

    def _deny(self) -> None:
        body = "Cần mở đúng link có token (?k=...).".encode()
        self.send_response(403)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if urlparse(self.path).path == "/health":
            self._json(200, {"status": "ok", "version": __version__})
            return
        if not self._authorized():
            self._deny()
            return
        if urlparse(self.path).path == "/api/info":
            self._json(200, self.server.info)
            return
        if urlparse(self.path).path in ("/", "/index.html"):
            body = _page(
                self.server.info.get("title", DEFAULT_TITLE),
                self.server.info.get("subtitle", DEFAULT_SUBTITLE),
                self.server.info.get("note", DEFAULT_NOTE),
            ).encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Robots-Tag", "noindex, nofollow")
            if self.server.token:
                # JS gọi /api/tts không kèm ?k; đặt cookie để giữ phiên đã mở link.
                self.send_header(
                    "Set-Cookie",
                    f"vm_preview={self.server.token}; Path=/; HttpOnly; SameSite=Lax; Max-Age=86400",
                )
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
            n = int(self.headers.get("Content-Length", "0"))
            if n <= 0 or n > 64 * 1024:
                raise ValueError("body rỗng hoặc quá lớn")
            payload = json.loads(self.rfile.read(n).decode())
            text = str(payload.get("text", "")).strip()
            if not text:
                raise ValueError("Thiếu 'text'")
            if len(text) > MAX_TEXT_CHARS:
                raise ValueError("Văn bản quá dài")
            model = str(payload.get("model", ""))
            if model not in self.server.engines:
                raise ValueError("model không có trong trang")
            speed = float(payload.get("speed", 1.0))
            if not 0.8 <= speed <= 1.25:
                raise ValueError("speed phải trong 0.8–1.25")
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
                ms = int((time.perf_counter() - started) * 1000)
        except Exception as exc:  # noqa: BLE001
            self._json(500, {"error": f"lỗi tổng hợp: {exc}"})
            return
        self.send_response(200)
        self.send_header("Content-Type", "audio/wav")
        self.send_header("Content-Length", str(len(audio)))
        self.send_header("X-Synth-Ms", str(ms))
        self.send_header("X-Model", model)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(audio)


class CompareServer(ThreadingHTTPServer):
    """Server giữ engine + lock vì MPS không an toàn đa luồng."""

    daemon_threads = True

    def __init__(self, address: tuple[str, int], token: str,
                 engines: dict[str, TtsEngine], info: dict[str, Any]) -> None:
        super().__init__(address, Handler)
        self.token = token
        self.engines = engines
        self.info = info
        self.infer_lock = threading.Lock()


def main() -> None:
    """Nạp các model có sẵn, phục vụ trang so sánh."""
    ap = argparse.ArgumentParser(description="Web so sánh model Viên Minh")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=7862)
    ap.add_argument("--token", default="")
    ap.add_argument("--no-token", action="store_true")
    ap.add_argument("--device", default="mps")
    ap.add_argument("--models-json", help="JSON model list thay cho MODELS mặc định")
    ap.add_argument("--title", default=DEFAULT_TITLE)
    ap.add_argument("--subtitle", default=DEFAULT_SUBTITLE)
    ap.add_argument("--note", default=DEFAULT_NOTE)
    args = ap.parse_args()
    engines: dict[str, TtsEngine] = {}
    models: list[dict[str, str]] = []
    t0 = time.perf_counter()
    for key, cfg_path, ckpt_path, label, note in load_model_specs(args.models_json):
        if not (Path(cfg_path).exists() and Path(ckpt_path).exists()):
            print(f"bỏ qua {key}: thiếu {ckpt_path}", flush=True)
            continue
        engines[key] = TtsEngine(load_config(cfg_path), ckpt_path, device=args.device)
        models.append({"key": key, "label": label, "note": note})
    if not engines:
        raise SystemExit("Không có model nào để nạp.")
    token = "" if args.no_token else (args.token or secrets.token_urlsafe(12))
    server = CompareServer((args.host, args.port), token, engines, {
        "version": __version__, "device": args.device, "models": models,
        "title": args.title, "subtitle": args.subtitle, "note": args.note,
        "load_seconds": round(time.perf_counter() - t0, 2),
    })
    print(f"So sánh Viên Minh: http://{args.host}:{server.server_address[1]}/"
          + (f"?k={token}" if token else ""), flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:  # pragma: no cover
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
