"""The judge's card: notes with evidence. The Clerk never scores; a human
approves, edits or drops each note."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

SEVERITIES = ("dq-risk", "warn", "info")


@dataclass
class Note:
    id: str
    check: str
    severity: str
    finding: str
    evidence: str = ""
    status: str = "pending"  # pending | approved | edited | dropped
    edited_text: str | None = None


@dataclass
class Card:
    subject: str
    notes: list[Note] = field(default_factory=list)
    queued_for_human: list[dict] = field(default_factory=list)
    summary: str = ""

    def add(self, check: str, severity: str, finding: str, evidence: str = "") -> Note:
        assert severity in SEVERITIES, severity
        n = Note(id=f"n{len(self.notes) + 1}", check=check, severity=severity, finding=finding, evidence=evidence[:400])
        self.notes.append(n)
        return n

    def act(self, note_id: str, action: str, text: str | None = None) -> bool:
        for n in self.notes:
            if n.id == note_id:
                if action == "approve":
                    n.status = "approved"
                elif action == "drop":
                    n.status = "dropped"
                elif action == "edit" and text:
                    n.status, n.edited_text = "edited", text
                else:
                    return False
                return True
        return False

    def to_dict(self) -> dict:
        order = {s: i for i, s in enumerate(SEVERITIES)}
        notes = sorted(self.notes, key=lambda n: order[n.severity])
        return {"repo": self.subject, "summary": self.summary, "notes": [asdict(n) for n in notes],
                "queued_for_human": self.queued_for_human}

    def to_markdown(self) -> str:
        d = self.to_dict()
        lines = [f"# Judge's card: {self.subject}", "",
                 "The Clerk does not score. Each note is evidence for a human to approve, edit or drop.", ""]
        if self.summary:
            lines += [self.summary, ""]
        if not d["notes"]:
            lines.append("No findings.")
        for n in d["notes"]:
            lines.append(f"- **{n['severity'].upper()}** `{n['check']}`: {n['edited_text'] or n['finding']}")
            if n["evidence"]:
                lines.append(f"  - evidence: {n['evidence']}")
            lines.append(f"  - status: {n['status']}")
        if self.queued_for_human:
            lines += ["", "## Queued for a human (the Clerk did not do these)"]
            for q in self.queued_for_human:
                lines.append(f"- {q.get('tool')}: {q.get('reason')}")
        return "\n".join(lines) + "\n"

    def save(self, folder: str | Path, stem: str) -> tuple[Path, Path]:
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        j = folder / f"{stem}.card.json"
        m = folder / f"{stem}.card.md"
        j.write_text(json.dumps(self.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
        m.write_text(self.to_markdown(), encoding="utf-8")
        return j, m
