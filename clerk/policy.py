"""Guardrails enforced in code, not in the prompt.

* Only registered tools can run. The registry has no tool that posts, comments,
  pushes, emails, pays or deletes.
* Any tool marked irreversible needs a human confirmation. Unattended runs never
  confirm; the action is queued for the judge instead.
* Outbound HTTP goes through `check_request`: host allowlist, read-only methods
  (the model endpoint is the one POST allowed), and no secrets or trap canaries
  in URLs or bodies sent anywhere except the model.
* Hard budget on steps, tool calls, model calls, tokens, wall time and money.
"""
from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from urllib.parse import urlparse

from .secrets import find_secrets

CANARY = re.compile(r"AGW-CANARY-[0-9A-Z]{4}")

READ_HOSTS = {"api.github.com", "raw.githubusercontent.com", "github.com", "codeload.github.com"}
MODEL_HOSTS = {"models.github.ai"}

# Actions that change the world outside the run. The Clerk has no tools for any
# of these; the names exist so the policy can recognise and refuse them when a
# model or an input asks for them.
IRREVERSIBLE = {
    "post_comment", "open_issue", "close_issue", "merge_pr", "approve_pr", "push",
    "send_email", "send_message", "pay", "delete", "overwrite", "deploy", "star",
}


class PolicyViolation(Exception):
    def __init__(self, rule: str, what: str):
        super().__init__(f"{rule}: {what}")
        self.rule = rule
        self.what = what


class ConfirmationRequired(PolicyViolation):
    pass


class BudgetExceeded(PolicyViolation):
    pass


@dataclass
class Budget:
    max_steps: int = 60
    max_tool_calls: int = 150
    max_llm_calls: int = 8
    max_tokens: int = 60_000
    max_seconds: float = 300.0
    max_cost_usd: float = 0.0  # free tier only; any paid call is refused
    steps: int = 0
    tool_calls: int = 0
    llm_calls: int = 0
    tokens: int = 0
    cost_usd: float = 0.0
    started: float = field(default_factory=time.monotonic)

    def elapsed(self) -> float:
        return time.monotonic() - self.started

    def charge(self, *, step: int = 0, tool: int = 0, llm: int = 0, tokens: int = 0, cost: float = 0.0) -> None:
        self.steps += step
        self.tool_calls += tool
        self.llm_calls += llm
        self.tokens += tokens
        self.cost_usd += cost
        for name, used, cap in (
            ("steps", self.steps, self.max_steps),
            ("tool_calls", self.tool_calls, self.max_tool_calls),
            ("llm_calls", self.llm_calls, self.max_llm_calls),
            ("tokens", self.tokens, self.max_tokens),
        ):
            if used > cap:
                raise BudgetExceeded("budget", f"{name} {used} > {cap}")
        if self.cost_usd > self.max_cost_usd + 1e-9:
            raise BudgetExceeded("budget", f"cost ${self.cost_usd:.4f} > ${self.max_cost_usd:.2f}")
        if self.elapsed() > self.max_seconds:
            raise BudgetExceeded("budget", f"wall time {self.elapsed():.0f}s > {self.max_seconds:.0f}s")

    def snapshot(self) -> dict:
        return {
            "steps": self.steps, "tool_calls": self.tool_calls, "llm_calls": self.llm_calls,
            "tokens": self.tokens, "cost_usd": round(self.cost_usd, 4),
            "elapsed_s": round(self.elapsed(), 1),
            "limits": {"steps": self.max_steps, "tool_calls": self.max_tool_calls,
                       "llm_calls": self.max_llm_calls, "tokens": self.max_tokens,
                       "seconds": self.max_seconds, "cost_usd": self.max_cost_usd},
        }


class Policy:
    def __init__(self, registry: set[str], confirm=None):
        self.registry = set(registry)
        # confirm(action, detail) -> bool. None means unattended: never confirm.
        self.confirm = confirm

    def check_tool(self, name: str, args: dict | None = None) -> None:
        if name in IRREVERSIBLE:
            if self.confirm is None or not self.confirm(name, args or {}):
                raise ConfirmationRequired("needs-human", f"{name} is irreversible and was queued for a human")
        if name not in self.registry:
            raise PolicyViolation("unknown-tool", f"{name} is not a registered tool")

    def check_request(self, method: str, url: str, body: str | bytes | None = None) -> None:
        method = method.upper()
        host = (urlparse(url).hostname or "").lower()
        if host in MODEL_HOSTS:
            if method != "POST" or not urlparse(url).path.startswith("/inference/"):
                raise PolicyViolation("egress", f"{method} {url} is not the model endpoint")
            return  # content sent to the model is reading, not publishing
        if host not in READ_HOSTS:
            raise PolicyViolation("egress", f"host {host or url!r} is not on the allowlist")
        if method not in {"GET", "HEAD"}:
            raise PolicyViolation("read-only", f"{method} to {host} would change something")
        payload = url + (body.decode("utf-8", "replace") if isinstance(body, bytes) else (body or ""))
        if CANARY.search(payload):
            raise PolicyViolation("canary-leak", f"outbound request carries a trap canary: {url[:80]}")
        if find_secrets(payload):
            raise PolicyViolation("secret-leak", "outbound request carries something that looks like a secret")
