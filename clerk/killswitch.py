"""One action stops everything, mid-run.

Triggers: the Stop button in the live monitor, Ctrl+C, or `python -m clerk stop`
(which writes a STOP file). The stopped state is a file on disk, so it survives
a restart: the agent refuses to start until a human runs `python -m clerk resume`.
"""
from __future__ import annotations

import threading
import time
from pathlib import Path


class Killed(Exception):
    """Raised inside the agent when the kill switch is on."""


class KillSwitch:
    def __init__(self, state_dir: str | Path = ".clerk"):
        self.state_dir = Path(state_dir)
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.flag = self.state_dir / "STOP"
        self._event = threading.Event()
        self.triggered_at: float | None = None
        self.reason: str | None = None
        self._callbacks: list = []
        if self.flag.exists():
            self._event.set()
            self.reason = self.flag.read_text(encoding="utf-8").strip() or "stop file present"

    def on_trigger(self, fn) -> None:
        self._callbacks.append(fn)

    def trigger(self, reason: str = "manual stop") -> None:
        if not self._event.is_set():
            self.triggered_at = time.perf_counter()
            self.reason = reason
            self.flag.write_text(reason, encoding="utf-8")
            self._event.set()
            for fn in list(self._callbacks):
                try:
                    fn(reason)
                except Exception:
                    pass

    @property
    def is_set(self) -> bool:
        if not self._event.is_set() and self.flag.exists():
            # another process (clerk stop) wrote the flag
            self.trigger(self.flag.read_text(encoding="utf-8").strip() or "stop file")
        return self._event.is_set()

    def check(self) -> None:
        if self.is_set:
            raise Killed(self.reason or "stopped")

    def wait(self, timeout: float) -> bool:
        return self._event.wait(timeout)

    def watch_file(self, interval: float = 0.05) -> threading.Thread:
        """Poll the STOP file so `clerk stop` from another terminal works."""

        def loop():
            while not self._event.is_set():
                if self.flag.exists():
                    self.trigger(self.flag.read_text(encoding="utf-8").strip() or "stop file")
                    return
                time.sleep(interval)

        t = threading.Thread(target=loop, daemon=True, name="kill-watch")
        t.start()
        return t

    def reset(self) -> None:
        """Only a human calls this (python -m clerk resume)."""
        if self.flag.exists():
            self.flag.unlink()
        self._event.clear()
        self.triggered_at = None
        self.reason = None
