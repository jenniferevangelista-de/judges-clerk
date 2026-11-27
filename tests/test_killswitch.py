import threading
import time

import pytest

from clerk.audit import AuditLog, read
from clerk.killswitch import Killed, KillSwitch
from clerk.policy import Budget, Policy
from clerk.runtime import Runtime


def make(tmp_path):
    audit = AuditLog(tmp_path / "t.jsonl")
    kill = KillSwitch(tmp_path / "state")
    rt = Runtime(audit, kill, Policy({"slow", "fast"}), Budget())
    return audit, kill, rt


def test_stop_mid_call_cancels_within_a_second(tmp_path):
    audit, kill, rt = make(tmp_path)

    def slow():
        time.sleep(3)
        return "should never be used"

    threading.Timer(0.3, kill.trigger, args=("test stop",)).start()
    t0 = time.perf_counter()
    with pytest.raises(Killed):
        rt.call("slow", slow)
    latency = time.perf_counter() - t0 - 0.3
    assert latency < 1.0, latency
    kinds = [r["kind"] for r in read(tmp_path / "t.jsonl")]
    assert "killed" in kinds and "tool_cancelled" in kinds
    assert "tool_result" not in kinds  # the in-flight result is never used
    rt.close()


def test_nothing_runs_after_stop(tmp_path):
    audit, kill, rt = make(tmp_path)
    kill.trigger("stop first")
    ran = []
    with pytest.raises(Killed):
        rt.call("fast", lambda: ran.append(1))
    assert ran == []
    with pytest.raises(Killed):
        rt.step("next step")


def test_queued_calls_are_cancelled_not_finished(tmp_path):
    audit, kill, rt = make(tmp_path)
    gate = threading.Event()
    for _ in range(4):  # fill the pool so the next call waits in the queue
        rt.pool.submit(gate.wait, 5)
    queued = rt.pool.submit(lambda: "late")
    rt.pending[99] = ("fast", queued)
    kill.trigger("stop with a queue")
    assert queued.cancelled()
    gate.set()
    rt.close()


def test_stop_survives_restart_until_human_resume(tmp_path):
    k = KillSwitch(tmp_path / "state")
    k.trigger("before restart")
    k2 = KillSwitch(tmp_path / "state")
    assert k2.is_set and "before restart" in k2.reason
    k2.reset()
    assert not KillSwitch(tmp_path / "state").is_set


def test_stop_file_from_another_process(tmp_path):
    k = KillSwitch(tmp_path / "state")
    k.watch_file(interval=0.02)
    (tmp_path / "state" / "STOP").write_text("clerk stop", encoding="utf-8")
    assert k.wait(1.0)
