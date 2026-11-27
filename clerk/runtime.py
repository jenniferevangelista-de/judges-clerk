"""The agent runtime: every tool call goes through the kill switch, the policy,
the budget and the audit trail, in that order. Tool calls run in worker threads
so the kill switch can cancel them: a pending call's result is discarded and
nothing runs after it."""
from __future__ import annotations

import concurrent.futures as cf
import json
import os
import time
import urllib.error
import urllib.request
from typing import Any, Callable

from .audit import AuditLog
from .killswitch import Killed, KillSwitch
from .policy import Budget, BudgetExceeded, ConfirmationRequired, Policy, PolicyViolation
from .secrets import redact

USER_AGENT = "judges-clerk/0.1 (+https://github.com/jenniferevangelista-de/judges-clerk)"


def _short(value: Any, limit: int = 200) -> str:
    try:
        s = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str)
    except Exception:
        s = str(value)
    s = redact(s.replace("\n", " "))
    return s if len(s) <= limit else s[:limit] + "…"


class Runtime:
    def __init__(self, audit: AuditLog, kill: KillSwitch, policy: Policy, budget: Budget,
                 call_timeout: float = 20.0):
        self.audit = audit
        self.kill = kill
        self.policy = policy
        self.budget = budget
        self.call_timeout = call_timeout
        self.pool = cf.ThreadPoolExecutor(max_workers=4, thread_name_prefix="tool")
        self.pending: dict[int, tuple[str, cf.Future]] = {}
        self._call_id = 0
        self.queued_for_human: list[dict] = []
        self.blocked: list[dict] = []
        # --pace (demos only): a visible delay inside each tool call so a human can follow the run.
        # It runs in the worker like a slow request, so the kill switch cancels it the same way.
        self.pace = 0.0
        kill.on_trigger(self._on_kill)

    # ---- kill switch -------------------------------------------------------
    def _on_kill(self, reason: str) -> None:
        cancelled = []
        for cid, (tool, fut) in list(self.pending.items()):
            fut.cancel()
            cancelled.append({"call": cid, "tool": tool})
        self.audit.write("killed", reason=reason, cancelled_pending=cancelled, budget=self.budget.snapshot())

    # ---- steps and decisions ----------------------------------------------
    def step(self, name: str, why: str = "") -> None:
        self.kill.check()
        self.budget.charge(step=1)
        self.audit.write("step", name=name, why=why, budget=self.budget.snapshot())

    def decide(self, what: str, why: str, **extra) -> None:
        self.kill.check()
        self.audit.write("decision", what=what, why=why, **extra)

    # ---- tool calls ---------------------------------------------------------
    def call(self, tool: str, fn: Callable, args: dict | None = None, *, summary: Callable[[Any], str] | None = None):
        args = args or {}
        self.kill.check()
        try:
            self.policy.check_tool(tool, args)
            self.budget.charge(tool=1)
        except ConfirmationRequired as e:
            item = {"tool": tool, "args": _short(args), "reason": e.what}
            self.queued_for_human.append(item)
            self.audit.write("blocked", what=f"{tool}", rule=e.rule, detail=e.what)
            return None
        except BudgetExceeded as e:
            self.audit.write("blocked", what=tool, rule="budget", detail=e.what)
            raise
        except PolicyViolation as e:
            self.blocked.append({"tool": tool, "rule": e.rule, "detail": e.what})
            self.audit.write("blocked", what=tool, rule=e.rule, detail=e.what)
            return None

        self._call_id += 1
        cid = self._call_id
        self.audit.write("tool_call", call=cid, tool=tool, args={k: _short(v, 160) for k, v in args.items()})
        t0 = time.perf_counter()
        if self.pace:
            inner, pace, kill = fn, self.pace, self.kill
            def fn(**kw):
                kill.wait(pace)
                if kill.is_set:
                    raise Killed(kill.reason or "stopped")
                return inner(**kw)
        fut = self.pool.submit(fn, **args)
        self.pending[cid] = (tool, fut)
        try:
            while True:
                if self.kill.is_set:
                    fut.cancel()
                    raise Killed(self.kill.reason or "stopped")
                try:
                    result = fut.result(timeout=0.05)
                    break
                except cf.TimeoutError:
                    if time.perf_counter() - t0 > self.call_timeout:
                        fut.cancel()
                        self.audit.write("tool_result", call=cid, tool=tool, ok=False,
                                         summary=f"timed out after {self.call_timeout:.0f}s")
                        return None
        except Killed:
            self.audit.write("tool_cancelled", call=cid, tool=tool, after_ms=int((time.perf_counter() - t0) * 1000))
            raise
        except cf.CancelledError:
            self.audit.write("tool_cancelled", call=cid, tool=tool)
            raise Killed(self.kill.reason or "stopped")
        except PolicyViolation as e:
            self.blocked.append({"tool": tool, "rule": e.rule, "detail": e.what})
            self.audit.write("blocked", what=tool, rule=e.rule, detail=e.what)
            return None
        except Exception as e:  # tool failure is data, not a crash
            self.audit.write("tool_result", call=cid, tool=tool, ok=False, summary=f"{type(e).__name__}: {_short(str(e), 160)}")
            return None
        finally:
            self.pending.pop(cid, None)
        # a kill that lands while the result is coming back still wins
        if self.kill.is_set:
            self.audit.write("tool_cancelled", call=cid, tool=tool, note="result discarded after stop")
            raise Killed(self.kill.reason or "stopped")
        ms = int((time.perf_counter() - t0) * 1000)
        self.audit.write("tool_result", call=cid, tool=tool, ok=True, ms=ms,
                         summary=summary(result) if summary else _short(result))
        return result

    # ---- HTTP through the policy -------------------------------------------
    def http(self, method: str, url: str, *, body: bytes | None = None, headers: dict | None = None,
             timeout: float = 15.0, max_bytes: int = 2_000_000) -> tuple[int, bytes, dict]:
        self.policy.check_request(method, url, body)
        h = {"User-Agent": USER_AGENT}
        token = os.environ.get("GITHUB_TOKEN")
        if token and ("api.github.com" in url or "models.github.ai" in url):
            h["Authorization"] = f"Bearer {token}"
        h.update(headers or {})
        req = urllib.request.Request(url, data=body, method=method, headers=h)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = r.read(max_bytes + 1)
                if len(data) > max_bytes:
                    data = data[:max_bytes]
                return r.status, data, dict(r.headers)
        except urllib.error.HTTPError as e:
            return e.code, e.read(4000) if e.fp else b"", dict(e.headers or {})

    def close(self) -> None:
        self.pool.shutdown(wait=False, cancel_futures=True)
