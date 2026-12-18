"""hook_server.py —— 接收 B 站页面按钮投递的链接，写入全局队列。

只用标准库。启动后监听 127.0.0.1:8765，只接受带正确 token 的 POST /hook。

代码在技能仓里（webhook/），数据在固定的全局目录（与工作区无关）：

    %USERPROFILE%\\.dsh\\video-notes-hook\\queue.jsonl

环境变量 VIDEO_NOTES_QUEUE_DIR 可覆盖数据目录。

  python hook_server.py            # 前台运行
  python hook_server.py --port 8765
"""
from __future__ import annotations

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
    if os.path.exists(TOKEN_FILE):
        return open(TOKEN_FILE, encoding="utf-8").read().strip()
    value = os.urandom(16).hex()
    with open(TOKEN_FILE, "w", encoding="utf-8") as f:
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


def counts() -> dict:
    pending = done = 0
    if os.path.exists(QUEUE):
        with open(QUEUE, encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                try:
                    status = json.loads(line).get("status")
                except Exception:  # noqa: BLE001
                    continue
                if status == "pending":
                    pending += 1
                elif status == "done":
                    done += 1
    return {"pending": pending, "done": done}


class Handler(BaseHTTPRequestHandler):
    server_version = "dsh-bili-hook/1.1"

    def _cors(self) -> None:
        origin = self.headers.get("Origin", "")
        if origin in ALLOW_ORIGINS or origin.startswith("https://www.bilibili.com"):
            self.send_header("Access-Control-Allow-Origin", origin)
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Token")

    def _json(self, code: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self._cors()
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self) -> None:  # noqa: N802
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802
        if self.path.split("?")[0] != "/health":
            self.send_response(404)
            self.end_headers()
            return
        self._json(200, {"ok": True, "queue": QUEUE, "data_dir": DATA, **counts()})

    def do_POST(self) -> None:  # noqa: N802
        if self.path.split("?")[0] != "/hook":
            self.send_response(404)
            self.end_headers()
            return
        if self.headers.get("X-Token", "") != token():
            self.send_response(403)
            self.end_headers()
            self.wfile.write(b'{"ok":false,"error":"bad token"}')
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) or b"{}"
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:      # 某些终端发 GBK，别让服务直接 500
                text = raw.decode("gbk", "replace")
            payload = json.loads(text or "{}")
        except Exception as exc:  # noqa: BLE001
            self._json(400, {"ok": False, "error": str(exc)})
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
        ensure_data_dir()
        try:
            store.enqueue(QUEUE, record)
        except (OSError, ValueError) as err:
            self._json(500, {"ok": False, "error": str(err)})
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
    log(f"hook server on http://127.0.0.1:{port}  queue={QUEUE}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        log("stopped")


if __name__ == "__main__":
    main()
