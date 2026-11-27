import json

from clerk.audit import AuditLog, replay, verify


def test_chain_verifies_and_detects_tampering(tmp_path):
    p = tmp_path / "a.jsonl"
    log = AuditLog(p)
    for i in range(5):
        log.write("step", name=f"s{i}")
    assert verify(p) == (True, None)
    lines = p.read_text(encoding="utf-8").splitlines()
    rec = json.loads(lines[2])
    rec["data"]["name"] = "edited"
    lines[2] = json.dumps(rec)
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert verify(p) == (False, 2)


def test_deleting_a_line_breaks_the_chain(tmp_path):
    p = tmp_path / "a.jsonl"
    log = AuditLog(p)
    for i in range(4):
        log.write("decision", what=str(i), why="x")
    lines = p.read_text(encoding="utf-8").splitlines()
    del lines[1]
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    ok, bad = verify(p)
    assert not ok and bad == 1


def test_append_continues_chain_after_restart(tmp_path):
    p = tmp_path / "a.jsonl"
    AuditLog(p).write("step", name="one")
    AuditLog(p).write("step", name="two")
    assert verify(p) == (True, None)
    assert len(list(replay(p))) == 2
