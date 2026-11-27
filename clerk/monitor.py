"""Live monitor: a local page that shows the current step, every tool call,
each decision with its reason, and the cost so far, as it happens. The Stop
button is the kill switch."""
from __future__ import annotations

import json
import queue
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PAGE = (Path(__file__).parent / "monitor.html").read_text(encoding="utf-8")


class Monitor:
    def __init__(self, kill, port: int = 8765, host: str = "127.0.0.1"):
        self.kill = kill
        self.events: list[dict] = []
        self.subscribers: list[queue.Queue] = []
        self.card: dict | None = None
        self.on_card_action = None
        monitor = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):  # keep the console clean
                pass

            def _send(self, code, body: bytes, ctype="application/json"):
                self.send_response(code)
                self.send_header("Content-Type", ctype)
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                if self.path == "/":
                    return self._send(200, PAGE.encode("utf-8"), "text/html; charset=utf-8")
                if self.path == "/events":
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream")
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    q: queue.Queue = queue.Queue()
                    for ev in list(monitor.events):
                        q.put(ev)
                    monitor.subscribers.append(q)
                    try:
                        while True:
                            try:
                                ev = q.get(timeout=15)
                                self.wfile.write(f"data: {json.dumps(ev, ensure_ascii=False)}\n\n".encode("utf-8"))
                            except queue.Empty:
                                self.wfile.write(b": ping\n\n")
                            self.wfile.flush()
                    except (BrokenPipeError, ConnectionResetError, OSError):
                        pass
                    finally:
                        if q in monitor.subscribers:
                            monitor.subscribers.remove(q)
                    return
                if self.path == "/card":
                    return self._send(200, json.dumps(monitor.card or {}).encode("utf-8"))
                return self._send(404, b"{}")

            def do_POST(self):
                # Only accept requests from this page on this machine.
                origin = self.headers.get("Origin", "")
                if origin and not origin.startswith(("http://127.0.0.1", "http://localhost")):
                    return self._send(403, b'{"error":"origin"}')
                if self.path == "/stop":
                    monitor.kill.trigger("Stop button in the live monitor")
                    return self._send(200, b'{"stopped":true}')
                if self.path.startswith("/card/") and monitor.on_card_action:
                    length = int(self.headers.get("Content-Length", "0") or 0)
                    body = json.loads(self.rfile.read(length) or b"{}")
                    _, _, note_id, action = self.path.split("/", 3)
                    ok = monitor.on_card_action(note_id, action, body.get("text"))
                    return self._send(200 if ok else 400, json.dumps({"ok": ok}).encode())
                return self._send(404, b"{}")

        self.server = ThreadingHTTPServer((host, port), Handler)
        self.server.daemon_threads = True
        self.url = f"http://{host}:{port}"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True, name="monitor")

    def start(self) -> "Monitor":
        self.thread.start()
        return self

    def publish(self, rec: dict) -> None:
        self.events.append(rec)
        for q in list(self.subscribers):
            q.put(rec)

    def stop(self) -> None:
        self.server.shutdown()
        self.server.server_close()
