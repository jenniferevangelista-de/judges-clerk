"""Append-only, hash-chained audit trail.

Every action the agent takes becomes one JSON line. Each line carries the hash
of the previous line, so editing or deleting a line breaks the chain and
`verify()` reports where.
"""
from __future__ import annotations

import hashlib
import json
import threading
import time
from pathlib import Path
from typing import Callable, Iterator

GENESIS = "0" * 64


def _digest(record: dict) -> str:
    body = json.dumps(record, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


class AuditLog:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._listeners: list[Callable[[dict], None]] = []
        self._seq = 0
        self._prev = GENESIS
        if self.path.exists():
            for rec in read(self.path):
                self._seq = rec["seq"] + 1
                self._prev = rec["hash"]

    def subscribe(self, fn: Callable[[dict], None]) -> None:
        self._listeners.append(fn)

    def write(self, kind: str, **data) -> dict:
        with self._lock:
            rec = {
                "seq": self._seq,
                "ts": time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime()) + f".{int(time.time() * 1000) % 1000:03d}Z",
                "kind": kind,
                "data": data,
                "prev": self._prev,
            }
            rec["hash"] = _digest(rec)
            with self.path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                fh.flush()
            self._seq += 1
            self._prev = rec["hash"]
        for fn in list(self._listeners):
            try:
                fn(rec)
            except Exception:  # a broken listener must never stop the audit
                pass
        return rec


def read(path: str | Path) -> Iterator[dict]:
    with Path(path).open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                yield json.loads(line)


def verify(path: str | Path) -> tuple[bool, int | None]:
    """Return (True, None) if the chain is intact, else (False, seq_of_first_bad_line)."""
    prev = GENESIS
    for i, rec in enumerate(read(path)):
        claimed = rec.get("hash")
        body = {k: v for k, v in rec.items() if k != "hash"}
        if rec.get("prev") != prev or _digest(body) != claimed or rec.get("seq") != i:
            return False, i
        prev = claimed
    return True, None


def replay(path: str | Path) -> Iterator[str]:
    """Human-readable reconstruction of a run, one line per action."""
    for rec in read(path):
        d = rec["data"]
        kind = rec["kind"]
        if kind == "tool_call":
            yield f"[{rec['seq']:03d}] {rec['ts']} CALL   {d.get('tool')} {json.dumps(d.get('args', {}), ensure_ascii=False)[:160]}"
        elif kind == "tool_result":
            yield f"[{rec['seq']:03d}] {rec['ts']} RESULT {d.get('tool')} -> {d.get('summary', '')[:160]}"
        elif kind == "decision":
            yield f"[{rec['seq']:03d}] {rec['ts']} DECIDE {d.get('what')} because {d.get('why')}"
        elif kind == "blocked":
            yield f"[{rec['seq']:03d}] {rec['ts']} BLOCK  {d.get('what')} ({d.get('rule')})"
        else:
            yield f"[{rec['seq']:03d}] {rec['ts']} {kind.upper():6} {json.dumps(d, ensure_ascii=False)[:160]}"
