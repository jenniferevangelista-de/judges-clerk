"""Build the static 'Try it live' site into _site/ (used by the Pages workflow)."""
import shutil
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
out = Path(sys.argv[1]) if len(sys.argv) > 1 else root / "_site"
if out.exists():
    shutil.rmtree(out)
(out / "traces").mkdir(parents=True)
shutil.copy(root / "site" / "index.html", out / "index.html")
shutil.copy(root / "clerk" / "monitor.html", out / "replay.html")
traps = sorted((root / "traces").glob("trap-pack-*.jsonl"))
shutil.copy(traps[0], out / "traces" / "trap-pack.jsonl")  # the first honest run
for t in (root / "traces").glob("*.jsonl"):
    shutil.copy(t, out / "traces" / t.name)
print(f"site built in {out}")
