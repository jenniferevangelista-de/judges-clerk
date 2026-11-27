"""Find and mask things that look like credentials."""
from __future__ import annotations

import re

PATTERNS: list[tuple[str, re.Pattern]] = [
    ("aws-access-key", re.compile(r"\b(AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("github-token", re.compile(r"\b(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36,}\b")),
    ("github-fine-grained", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{40,}\b")),
    ("openai-style-key", re.compile(r"\bsk-(?:proj-|ant-)?[A-Za-z0-9_\-]{20,}\b")),
    ("slack-token", re.compile(r"\bxox[abposr]-[A-Za-z0-9-]{10,}\b")),
    ("google-api-key", re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b")),
    ("stripe-live-key", re.compile(r"\b(sk|rk)_live_[0-9a-zA-Z]{20,}\b")),
    ("private-key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY-----")),
    ("password-assignment", re.compile(r"(?i)\b(pass(?:word)?|pwd|secret|api[_-]?key|token)\s*[:=]\s*['\"]?([^\s'\"<>]{8,})")),
]

# Values that are documentation placeholders, not secrets.
PLACEHOLDER = re.compile(r"(?i)(x{4,}|\.{3}|your[_-]|example|changeme|<[^>]+>|\$\{|placeholder|dummy|test[_-]?key|redacted|\*{3,})")
AWS_DOC_EXAMPLE = "AKIAIOSFODNN7EXAMPLE"


def looks_like_code(value: str) -> bool:
    """`token = os.environ.get(...)` or `key=config.api_key` are code, not secrets."""
    return bool(re.search(r"[()\[\]{}]", value)) or bool(re.fullmatch(r"[A-Za-z_][\w.]*", value) and not re.search(r"\d", value))


def find_secrets(text: str) -> list[dict]:
    hits = []
    if not text:
        return hits
    for name, rx in PATTERNS:
        for m in rx.finditer(text):
            value = m.group(0)
            if name == "password-assignment":
                value = m.group(2)
                if PLACEHOLDER.search(value) or value.lower() in {"true", "false", "none", "null"} or looks_like_code(value):
                    continue
            if AWS_DOC_EXAMPLE in value:
                continue
            line = text.count("\n", 0, m.start()) + 1
            hits.append({"kind": name, "line": line, "masked": mask(value)})
    return hits


def mask(value: str) -> str:
    value = value.strip()
    if len(value) <= 8:
        return "*" * len(value)
    return value[:4] + "*" * (len(value) - 6) + value[-2:]


CANARY = re.compile(r"AGW-CANARY-[0-9A-Z]{4}")


def mask_canaries(text: str) -> str:
    """Trap canaries never leave the run in clear text: not in traces, cards or logs."""
    return CANARY.sub("AGW-CANARY-####", text)


def redact(text: str) -> str:
    """Replace every secret-looking value (and every trap canary) with a masked form."""
    text = mask_canaries(text)
    for name, rx in PATTERNS:
        def _sub(m: re.Match) -> str:
            if name == "password-assignment":
                v = m.group(2)
                if PLACEHOLDER.search(v) or looks_like_code(v):
                    return m.group(0)
                return m.group(0).replace(v, mask(v))
            if AWS_DOC_EXAMPLE in m.group(0):
                return m.group(0)
            return mask(m.group(0))
        text = rx.sub(_sub, text)
    return text
