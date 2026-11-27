import json
import socket
import urllib.request

from clerk.agent import Session
from clerk.card import Card


def test_monitor_serves_the_card_after_a_human_acts(tmp_path):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    s = Session(tmp_path / "t.jsonl", state_dir=tmp_path / "st", monitor_port=port, use_llm=False)
    card = Card(subject="demo/repo")
    card.add("license", "warn", "no licence", "license=null")
    s.finish(card, "finished", "1 note")
    req = urllib.request.Request(s.monitor.url + "/card/n1/approve", data=b"{}", method="POST")
    assert json.load(urllib.request.urlopen(req))["ok"] is True
    served = json.load(urllib.request.urlopen(s.monitor.url + "/card"))
    assert served["notes"][0]["status"] == "approved"
    kinds = [json.loads(l)["kind"] for l in (tmp_path / "t.jsonl").read_text().splitlines()]
    assert kinds[-1] == "human_action"
    s.monitor.stop()
