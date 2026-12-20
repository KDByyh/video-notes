"""hook_server.py —— 接收 B 站页面按钮投递的链接，写入全局队列。

只用标准库。启动后监听 127.0.0.1:8765，只接受带正确 token 的 POST /hook。

代码在技能仓里（webhook/），数据在固定的全局目录（与工作区无关）：

    %USERPROFILE%\\.dsh\\video-notes-hook\\queue.jsonl

环境变量 VIDEO_NOTES_QUEUE_DIR 可覆盖数据目录。

  python hook_server.py            # 前台运行
  python hook_server.py --port 8765
"""
from __future__ import annotations

import hmac
import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE, "..", "scripts"))
import queue_store as store
from public_source import public_url, public_title

DATA = os.environ.get("VIDEO_NOTES_QUEUE_DIR") or os.path.join(
    os.path.expanduser("~"), ".dsh", "video-notes-hook"
)
QUEUE = os.path.join(DATA, "queue.jsonl")
TOKEN_FILE = os.path.join(DATA, "token.txt")
LOG = os.path.join(DATA, "hook.log")

ALLOW_ORIGINS = {"https://www.bilibili.com", "https://bilibili.com"}


def ensure_data_dir() -> None:
    os.makedirs(DATA, exist_ok=True)


def token() -> str:
    with store.locked(QUEUE):
        try:
            with open(TOKEN_FILE, encoding="utf-8") as f:
                return f.read().strip()
        except FileNotFoundError:
            value = os.urandom(16).hex()
            fd = os.open(TOKEN_FILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(value + "\n")
            return value


def log(msg: str) -> None:
    """pythonw.exe 下 sys.stdout 为 None，print 会抛异常，所以两边都做保护。"""
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}"
    try:
        if sys.stdout is not None:
            print(line, flush=True)
    except Exception:  # noqa: BLE001
        pass
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:  # noqa: BLE001
        pass


class Handler(BaseHTTPRequestHandler):
    server_version = "video-notes-hook"

    def _allowed(self, path: str) -> bool:
        self._cors_origin = None
        if self.path.partition("?")[0] != path:
            self._json(404, {"ok": False, "error": "not found"})
            return False
        # Missing Origin is normal for local clients. Never grant CORS to them.
        origins = self.headers.get_all("Origin", [])
        if origins and (len(origins) != 1 or origins[0] not in ALLOW_ORIGINS):
            self._json(403, {"ok": False, "error": "origin denied"})
            return False
        if origins and path == "/hook":
            self._cors_origin = origins[0]
        return True

    def _finish_headers(self) -> None:
        self.send_header("Cache-Control", "no-store")
        self.send_header("Vary", "Origin")
        if self._cors_origin:
            self.send_header("Access-Control-Allow-Origin", self._cors_origin)
            if self.command == "OPTIONS":
                self.send_header("Access-Control-Allow-Methods", "POST")
                self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Token")
        self.end_headers()

    def _json(self, code: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self._finish_headers()
        self.wfile.write(body)

    def do_OPTIONS(self) -> None:  # noqa: N802
        if self._allowed("/hook"):
            self.send_response(204)
            self._finish_headers()

    def do_GET(self) -> None:  # noqa: N802
        if self._allowed("/health"):
            self._json(200, {"ok": True})

    def do_POST(self) -> None:  # noqa: N802
        if not self._allowed("/hook"):
            return
        keys = self.headers.get_all("X-Token", [])
        try:
            expected = token()
        except (OSError, UnicodeError):
            self._json(503, {"ok": False, "error": "token unavailable"})
            return
        if not expected or len(keys) != 1 or not hmac.compare_digest(keys[0].encode(), expected.encode()):
            self._json(403, {"ok": False, "error": "bad token"})
            return
        try:
            sizes = self.headers.get_all("Content-Length", [])
            if len(sizes) != 1 or "Transfer-Encoding" in self.headers:
                raise ValueError("expected a fixed length")
            length = int(sizes[0])
            if not 0 < length <= 65536:
                raise ValueError("invalid size")
            raw = self.rfile.read(length)
            if len(raw) != length:
                raise ValueError("incomplete request")
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:      # 某些终端发 GBK，别让服务直接 500
                text = raw.decode("gbk", "replace")
            payload = json.loads(text or "{}")
        except (ValueError, OSError, RecursionError):
            self._json(400, {"ok": False, "error": "invalid request"})
            return

        try:
            url = public_url(str(payload.get("url", "")).strip())
            title = public_title(str(payload.get("title", "")))
        except (ValueError, AttributeError):
            self._json(400, {"ok": False, "error": "invalid source"})
            return
        if not url.startswith("https://"):
            self._json(400, {"ok": False, "error": "url must be https"})
            return

        record = {
            "id": store.new_id(),
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "url": url,
            "title": title,
            "status": "pending",
        }
        try:
            store.enqueue(QUEUE, record)
        except (OSError, ValueError):
            self._json(500, {"ok": False, "error": "queue unavailable"})
            return
        log(f"queued {record['id']}")
        self._json(200, {"ok": True, "queued": record})

    def log_message(self, fmt: str, *args) -> None:  # 关掉默认的每请求打屏
        return


def main() -> None:
    port = 8765
    argv = sys.argv[1:]
    if "--port" in argv:
        port = int(argv[argv.index("--port") + 1])
    ensure_data_dir()
    with store.locked(QUEUE):
        if not os.path.exists(QUEUE):
            open(QUEUE, "a", encoding="utf-8").close()
    try:
        server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    except OSError as exc:
        log(f"端口 {port} 绑定失败（可能已有一个实例在跑）：{exc}")
        sys.exit(1)
    with server:
        if not token():
            sys.exit("本地令牌为空，服务未启动")
        log(f"hook server on http://127.0.0.1:{server.server_port}")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            log("stopped")


if __name__ == "__main__":
    main()
