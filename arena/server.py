"""Local spectator UI. Uploaded modules are ephemeral and run in a fresh child."""

import base64
import json
import mimetypes
import os
import subprocess
import sys
import threading
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from .board import MODES, metadata
from .compiler import ROOT, presets
from .match import play

BUSY = threading.BoundedSemaphore(2)
WEB = ROOT / "web"
STATIC = {"/" + f.name: f for f in WEB.iterdir() if f.is_file()}
STATIC["/"] = WEB / "index.html"
STATIC.update(
    {
        "/sdk/junqi.h": ROOT / "sdk/junqi.h",
        "/examples/starter.c": ROOT / "examples/starter.c",
        "/PROMPT.md": ROOT / "PROMPT.md",
        "/docs/RULES.md": ROOT / "docs/RULES.md",
        "/docs/ABI.md": ROOT / "docs/ABI.md",
    }
)


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode()


@lru_cache(maxsize=1)
def demo():
    p = presets()
    return encode(play([(key, p[key]) for key in ["strong"] * 3 + ["weak"] * 15]))


def worker(payload):
    form = json.loads(payload)
    mode, seed, limit = form["mode"], int(form["seed"]), int(form["limit"])
    if mode not in MODES or not 1 <= limit <= 10000 or not 0 <= seed < 2**31:
        raise ValueError
    modules = {k: (k, v) for k, v in presets().items()}
    if len(form["custom"]) > 18 or len(form["seats"]) != 18:
        raise ValueError
    for i, item in enumerate(form["custom"]):
        modules[str(i)] = (str(item["name"])[:80], base64.b64decode(item["data"], validate=True))
    return encode(play([modules[key] for key in form["seats"]], mode, seed, limit))


class Handler(BaseHTTPRequestHandler):
    def send(self, data, mime="application/json", status=200):
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        route = urlsplit(self.path).path
        if route == "/api/map":
            return self.send(encode(metadata()))
        if route == "/api/demo":
            return self.send(demo())
        path = STATIC.get(route)
        if path and path.is_file():
            return self.send(path.read_bytes(), mimetypes.guess_type(path)[0] or "text/plain")
        self.send_error(404)

    def do_POST(self):
        if self.path != "/api/play" or self.headers.get_content_type() != "application/json":
            return self.send_error(400)
        if not BUSY.acquire(blocking=False):
            return self.send(encode({"error": "对局队列已满，请稍后重试"}), status=429)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 1024 * 1024 * 98:
                return self.send_error(413)
            payload = self.rfile.read(size)
            proc = subprocess.run(
                [sys.executable, "-m", "arena.server"],
                cwd=ROOT,
                input=payload,
                capture_output=True,
                check=False,
                timeout=120,
                env=os.environ.copy(),
            )
            if proc.returncode:
                return self.send(encode({"error": "对局参数或参赛模块有误"}), status=400)
            self.send(proc.stdout)
        except subprocess.TimeoutExpired:
            self.send(encode({"error": "网页单局超过 120 秒，请用命令行测试"}), status=408)
        except ValueError:
            self.send_error(400)
        finally:
            BUSY.release()


def serve(host, port):
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"十八国军棋 · http://{host}:{port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    sys.stdout.buffer.write(worker(sys.stdin.buffer.read()))
