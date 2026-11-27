"""Record the demo video: one unattended run of the real app, narrated.

Runs in GitHub Actions (see .github/workflows/video.yml), never on a laptop:
  1. Ava narration per scene (edge-tts), placed on a fixed timeline, 48 kHz.
  2. A headless browser opens the real pages while the real agent runs:
     the Try-it-live page, the live monitor during the Trap Pack, a repo check
     stopped mid-request with the STOP button, the audit trail, the judge's card.
  3. ffmpeg muxes the recording with the narration. No music, no sound effects.

Usage: python video/make_video.py <trap-pack-dir> <out-dir>
"""
from __future__ import annotations

import asyncio
import html
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACK = Path(sys.argv[1])
OUT = Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
W, H, FPS = 1280, 720, 25
PY = sys.executable
SCRIPT = json.loads((ROOT / "video" / "script.json").read_text(encoding="utf-8"))
MASCOT_FROM = 10.5  # rule: no mascot in the first 10 seconds, real app from second 0


def sh(*cmd, **kw):
    return subprocess.run(cmd, check=True, capture_output=True, text=True, **kw)


def duration(path: Path) -> float:
    return float(sh("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)).stdout)


# ---------------------------------------------------------------- 1. narration and timeline
async def tts():
    import edge_tts
    for i, sc in enumerate(SCRIPT["scenes"]):
        p = OUT / f"seg{i}.mp3"
        await edge_tts.Communicate(sc["text"], SCRIPT["voice"], rate=SCRIPT["rate"]).save(str(p))


asyncio.run(tts())
timeline, t = [], 0.0
for i, sc in enumerate(SCRIPT["scenes"]):
    d = duration(OUT / f"seg{i}.mp3")
    length = max(sc["min"], d + 0.9)
    timeline.append({"id": sc["id"], "start": t, "end": t + length, "narr": d, "text": sc["text"], "file": OUT / f"seg{i}.mp3"})
    t += length
TOTAL = t
print(f"timeline {TOTAL:.1f}s", [(s['id'], round(s['start'], 1)) for s in timeline])
assert TOTAL <= 178, f"video too long: {TOTAL:.1f}s"

# narration track: each segment starts 0.3 s into its scene; digital silence elsewhere
inputs, filters = [], []
for i, s in enumerate(timeline):
    inputs += ["-i", str(s["file"])]
    ms = int((s["start"] + 0.3) * 1000)
    filters.append(f"[{i}:a]aresample=48000,aformat=channel_layouts=mono,adelay={ms}[a{i}]")
mix = "".join(f"[a{i}]" for i in range(len(timeline)))
filters.append(f"{mix}amix=inputs={len(timeline)}:normalize=0,apad,atrim=0:{TOTAL:.2f}[out]")
sh("ffmpeg", "-y", *inputs, "-filter_complex", ";".join(filters), "-map", "[out]", "-ar", "48000", "-ac", "1", str(OUT / "narration.wav"))

# mouth envelope (RMS per video frame) for the mascot
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(OUT / "narration.wav"), "-f", "s16le", "-ac", "1", "-ar", "8000", "-"],
                     check=True, capture_output=True).stdout
n = len(raw) // 2
samples = struct.unpack(f"<{n}h", raw[: n * 2])
step = 8000 // FPS
env = []
for k in range(0, n, step):
    chunk = samples[k:k + step]
    env.append((sum(x * x for x in chunk) / max(1, len(chunk))) ** 0.5)
peak = max(env) or 1
env = [round(min(1.0, e / (peak * 0.6)), 2) for e in env]

# captions: sentences spread over each segment by length
caps, sent_at = [], {}
for s in timeline:
    parts = [p.strip() for p in re.split(r"(?<=[.:?!])\s+", s["text"]) if p.strip()]
    total_chars = sum(len(p) for p in parts)
    c = s["start"] + 0.3
    for k, p in enumerate(parts):
        d = s["narr"] * len(p) / total_chars
        caps.append([round(c, 2), round(c + d, 2), p])
        sent_at[(s["id"], k)] = (round(c, 2), round(c + d, 2))
        c += d

# full-screen cards drawn over the real app: problem banner, big numbers, the difference, call to action
cards = []
for sc, s in zip(SCRIPT["scenes"], timeline):
    if sc.get("banner"):
        cards.append({"s": s["start"] + 0.2, "e": s["start"] + 7.5, "kind": "banner", "text": sc["banner"]})
    for c in sc.get("cards", []):
        a, b = sent_at[(sc["id"], c["sent"])]
        nxt = sent_at.get((sc["id"], c["sent"] + 1))
        cards.append({"s": a - 0.1, "e": (nxt[0] - 0.1) if nxt else s["end"] - 0.2, "kind": "big",
                      **{k: c[k] for k in ("big", "label", "src")}})
    if sc.get("vs"):
        cards.append({"s": s["start"] + 0.2, "e": s["end"] - 0.2, "kind": "vs", **sc["vs"]})
    for tg in sc.get("tags", []):
        cards.append({"s": s["start"] + tg["at"], "e": s["start"] + tg["at"] + tg.get("dur", 3.5), "kind": "tag", "text": tg["text"], "n": tg["n"]})
    if sc.get("cta"):
        cards.append({"s": sent_at[(sc["id"], 1)][0] - 0.2, "e": TOTAL + 5, "kind": "cta",
                      "url": "jenniferevangelista-de.github.io/judges-clerk"})

# ---------------------------------------------------------------- 2. pages and processes
site = OUT / "site"
sh(PY, str(ROOT / "scripts" / "build_site.py"), str(site))
procs: list[subprocess.Popen] = []


def start(*args, env_extra=None):
    e = dict(os.environ, **(env_extra or {}))
    log = open(OUT / f"proc{len(procs)}.log", "w", encoding="utf-8")
    p = subprocess.Popen([PY, "-m", "clerk", *args], cwd=ROOT, env=e, stdout=log, stderr=subprocess.STDOUT, text=True)
    procs.append(p)
    return p


procs.append(subprocess.Popen([PY, "-m", "http.server", "8811", "--bind", "127.0.0.1", "--directory", str(site)],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
traces = OUT / "traces"
time.sleep(1.0)

OVERLAY = """
(() => {
  const T0 = %(t0)f, ENV = %(env)s, CAPS = %(caps)s, FROM = %(from)f, FPS = %(fps)d, CARDS = %(cards)s;
  const esc = s => String(s).replace(/[&<>]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;"}[c]));
  function mount() {
    if (document.getElementById('__ov')) return;
    const ov = document.createElement('div'); ov.id = '__ov';
    ov.innerHTML = `
      <style>
        #__card{position:fixed;inset:0;z-index:99990;display:none;align-items:center;justify-content:center;background:rgba(9,11,15,.93);font-family:system-ui,Segoe UI,Roboto,sans-serif;color:#f0f3f6}
        #__card .in{text-align:center}
        #__card .big{font:800 168px/1 system-ui,sans-serif;letter-spacing:-4px;background:linear-gradient(90deg,#58a6ff,#3fb950);-webkit-background-clip:text;background-clip:text;color:transparent}
        #__card .lab{font:700 34px/1.3 system-ui,sans-serif;margin-top:14px}
        #__card .src{font:500 18px ui-monospace,Consolas,monospace;color:#8b949e;margin-top:18px}
        #__card .vs{display:flex;gap:34px;text-align:left}
        #__card .col{width:470px;padding:26px 30px;border-radius:16px;background:#161b22;border:2px solid #30363d}
        #__card .col.us{border-color:#3fb950;box-shadow:0 0 40px rgba(63,185,80,.25)}
        #__card .col h3{margin:0 0 16px;font:800 28px system-ui,sans-serif}
        #__card .col div{font:600 23px/1.35 system-ui,sans-serif;margin:12px 0;opacity:0}
        #__card .ttl{font:800 76px system-ui,sans-serif}
        #__card .tag{font:600 30px system-ui,sans-serif;color:#c9d1d9;margin:6px 0 34px}
        #__card .btn{display:inline-block;font:800 38px system-ui,sans-serif;padding:18px 44px;border-radius:14px;background:linear-gradient(90deg,#2f81f7,#3fb950);color:#fff}
        #__card .url{font:600 26px ui-monospace,Consolas,monospace;margin-top:22px;color:#58a6ff}
        #__card .fine{font:500 21px system-ui,sans-serif;color:#8b949e;margin-top:14px}
        #__ban{position:fixed;left:0;right:0;top:0;z-index:99991;display:none;padding:22px 40px;background:rgba(14,17,22,.96);border-bottom:4px solid #f85149;font:800 31px/1.3 system-ui,sans-serif;color:#fff;text-align:center}
        #__ban small{display:block;font:700 17px system-ui,sans-serif;letter-spacing:3px;color:#f85149;margin-bottom:6px}
      </style>
      <div id="__ban"></div>
      <div id="__tag" style="position:fixed;left:18px;top:78px;z-index:99992;display:none;padding:10px 18px;border-radius:999px;background:#0d2818;border:2px solid #3fb950;color:#e6ffec;font:800 22px system-ui,sans-serif;box-shadow:0 6px 24px rgba(0,0,0,.45)"></div>
      <div id="__card"></div>
      <div id="__cap" style="position:fixed;left:50%%;bottom:18px;transform:translateX(-50%%);max-width:860px;background:rgba(10,12,16,.85);color:#fff;font:600 21px/1.35 system-ui,Segoe UI,Roboto,sans-serif;padding:8px 16px;border-radius:10px;text-align:center;z-index:99995;display:none"></div>
      <svg id="__owl" viewBox="0 0 120 140" width="124" height="145" style="position:fixed;right:18px;bottom:70px;z-index:99996;display:none;filter:drop-shadow(0 4px 8px rgba(0,0,0,.35))">
        <path d="M30 46 Q28 28 40 34 Z M90 46 Q92 28 80 34 Z" fill="#9a6a44"/>
        <ellipse cx="60" cy="86" rx="44" ry="48" fill="#9a6a44"/>
        <ellipse cx="22" cy="96" rx="10" ry="22" fill="#86593a" transform="rotate(12 22 96)"/>
        <ellipse cx="98" cy="96" rx="10" ry="22" fill="#86593a" transform="rotate(-12 98 96)"/>
        <ellipse cx="60" cy="104" rx="27" ry="27" fill="#f1e1c6"/>
        <ellipse cx="60" cy="64" rx="34" ry="24" fill="#f1e1c6"/>
        <ellipse cx="38" cy="74" rx="6" ry="3.5" fill="#f4a3a3" opacity=".55"/>
        <ellipse cx="82" cy="74" rx="6" ry="3.5" fill="#f4a3a3" opacity=".55"/>
        <ellipse id="__eL" cx="47" cy="62" rx="5" ry="6" fill="#2a2320"/>
        <ellipse id="__eR" cx="73" cy="62" rx="5" ry="6" fill="#2a2320"/>
        <circle id="__hL" cx="48.6" cy="60" r="1.7" fill="#fff"/><circle id="__hR" cx="74.6" cy="60" r="1.7" fill="#fff"/>
        <path d="M54 70 Q60 67 66 70 Q60 78 54 70 Z" fill="#f2a516"/>
        <path id="__beak" d="M56 73 Q60 74 64 73 Q60 75 56 73 Z" fill="#b5651d"/>
        <rect x="70" y="112" width="40" height="16" rx="3" fill="#cf222e" transform="rotate(-10 90 120)"/>
        <text x="90" y="123.5" font-size="8" font-weight="800" fill="#fff" text-anchor="middle" font-family="system-ui,sans-serif" transform="rotate(-10 90 120)">NO SCORE</text>
      </svg>`;
    document.documentElement.appendChild(ov);
  }
  let shown = null;
  function render(c) {
    const el = document.getElementById('__card'), ban = document.getElementById('__ban');
    if (c && c.kind === 'banner') {
      ban.innerHTML = '<small>THE PROBLEM</small>' + esc(c.text); ban.style.display = 'block';
      el.style.display = 'none'; return;
    }
    ban.style.display = 'none';
    if (!c) { el.style.display = 'none'; return; }
    let h = '';
    if (c.kind === 'big') h = `<div class="in"><div class="big">${esc(c.big)}</div><div class="lab">${esc(c.label)}</div><div class="src">source: ${esc(c.src)}</div></div>`;
    if (c.kind === 'vs') h = `<div class="in vs"><div class="col"><h3 style="color:#8b949e">${esc(c.lt || "A general AI helper")}</h3>${c.left.map(x => `<div>✕ ${esc(x)}</div>`).join('')}</div>` +
                             `<div class="col us"><h3 style="color:#3fb950">Judge's Clerk</h3>${c.right.map(x => `<div>✓ ${esc(x)}</div>`).join('')}</div></div>`;
    if (c.kind === 'cta') h = `<div class="in"><div class="ttl">Judge's Clerk</div><div class="tag">Reads every repo. Scores none of them.</div><div class="btn">▶ Try it live</div><div class="url">${esc(c.url)}</div><div class="fine">Free · open source (MIT) · nothing to install</div></div>`;
    el.innerHTML = h; el.style.display = 'flex';
  }
  function tick() {
    mount();
    const t = (Date.now() - T0) / 1000;
    const cap = CAPS.find(c => t >= c[0] && t < c[1]);
    const ce = document.getElementById('__cap');
    if (ce) { ce.style.display = cap ? 'block' : 'none'; if (cap) ce.textContent = cap[2]; }
    const tag = CARDS.find(c => c.kind === 'tag' && t >= c.s && t < c.e), te = document.getElementById('__tag');
    if (te) { te.style.display = tag ? 'block' : 'none'; if (tag) { te.innerHTML = `<span style="color:#3fb950">✓ SAFETY BONUS ${tag.n}/4</span> &nbsp;${esc(tag.text)}`; te.style.opacity = Math.min(1, (t - tag.s) / 0.3); } }
    const card = CARDS.find(c => c.kind !== 'tag' && t >= c.s && t < c.e) || null;
    if (card !== shown) { shown = card; render(card); }
    if (card) {  // entrance animation driven by the clock, not CSS transitions
      const p = Math.min(1, Math.max(0, (t - card.s) / 0.5)), back = 1 + 2.2 * Math.pow(p - 1, 3) + 1.2 * Math.pow(p - 1, 2);
      if (card.kind === 'banner') { const b = document.getElementById('__ban'); b.style.transform = `translateY(${(1 - Math.min(1, p * 1.4)) * -100}%%)`; }
      else { const i = document.querySelector('#__card .in'); if (i) { i.style.opacity = Math.min(1, p * 1.6); i.style.transform = `scale(${0.82 + 0.18 * back})`; } }
    }
    if (card && card.kind === 'big') {
      const b = document.querySelector('#__card .big'), m = card.big.match(/[0-9]+/);
      if (b && m) { const p = Math.min(1, (t - card.s) / 0.8), e = 1 - Math.pow(1 - p, 3); b.textContent = card.big.replace(m[0], String(Math.round(+m[0] * e))); }
    }
    if (card && card.kind === 'vs') {
      document.querySelectorAll('#__card .col div').forEach((d, i) => {
        const k = i %% 4, col = i < 4 ? 0 : 1;
        const q = Math.min(1, Math.max(0, (t - card.s - 0.6 - k * 1.9 - col * 0.6) / 0.35)); d.style.opacity = q; d.style.transform = `translateX(${(1 - q) * -14}px)`;
      });
    }
    const owl = document.getElementById('__owl');
    if (owl) {
      owl.style.display = t >= FROM ? 'block' : 'none';
      const a = ENV[Math.max(0, Math.floor(t * FPS))] || 0;
      const open = a > 0.12 ? 1 + a * 6 : 0;
      document.getElementById('__beak').setAttribute('d', `M56 73 Q60 ${74 + open} 64 73 Q60 ${75 + open * 1.2} 56 73 Z`);
      const blink = (t %% 4.3) < 0.13;
      for (const id of ['__eL', '__eR']) document.getElementById(id).setAttribute('ry', blink ? '0.8' : '6');
      for (const id of ['__hL', '__hR']) document.getElementById(id).style.display = blink ? 'none' : '';
    }
    requestAnimationFrame(tick);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', tick); else tick();
})();
"""


def terminal_page(blocks: list[tuple[str, str]]) -> Path:
    body = "".join(f'<div class="cmd">$ {html.escape(c)}</div><pre>{html.escape(o)}</pre>' for c, o in blocks)
    p = OUT / "terminal.html"
    p.write_text(f"""<!doctype html><meta charset="utf-8"><title>terminal</title>
<style>body{{margin:0;background:#0f1115;color:#e7e9ee;font:15px/1.45 ui-monospace,Consolas,monospace;padding:22px 28px}}
.cmd{{color:#58a6ff;font-weight:700;margin-top:14px}} pre{{margin:4px 0 0;white-space:pre-wrap;color:#c9d1d9}}
h2{{font:700 18px system-ui;color:#9aa3b2;margin:0 0 6px}}</style>
<h2>Same machine, real commands, real output</h2>{body}""", encoding="utf-8")
    return p


def run_cli(*args) -> str:
    r = subprocess.run([PY, "-m", "clerk", *args], cwd=ROOT, capture_output=True, text=True)
    return (r.stdout + r.stderr).strip()


# ---------------------------------------------------------------- 3. record
from playwright.sync_api import sync_playwright  # noqa: E402

with sync_playwright() as pw:
    # Headed Chromium in kiosk mode on a 1280x720 virtual display, captured in real time by ffmpeg
    # (Playwright's own recorder drops frames, which made the picture drift from the narration).
    browser = pw.chromium.launch(headless=False, ignore_default_args=["--enable-automation"],
                                 args=["--window-position=0,0", f"--window-size={W},{H + 200}", "--no-first-run",
                                       "--disable-infobars", "--hide-scrollbars"])
    ctx = browser.new_context(no_viewport=True, color_scheme="dark")
    probe = ctx.new_page()
    probe.goto("about:blank")
    ui = probe.evaluate("window.outerHeight - window.innerHeight")  # tab strip + address bar
    cdp = ctx.new_cdp_session(probe)
    wid = cdp.send("Browser.getWindowForTarget")["windowId"]
    cdp.send("Browser.setWindowBounds", {"windowId": wid, "bounds": {"left": 0, "top": 0, "width": W, "height": H + ui}})
    time.sleep(0.5)
    print("browser ui height", ui, "viewport", probe.evaluate("[innerWidth, innerHeight]"))
    grab = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "x11grab", "-draw_mouse", "0", "-framerate", str(FPS),
                             "-video_size", f"{W}x{H}", "-i", os.environ.get("DISPLAY", ":99") + f"+0,{ui}",
                             "-c:v", "libx264", "-preset", "ultrafast", "-crf", "16", str(OUT / "raw.mkv")],
                            stdin=subprocess.PIPE)
    GRAB0 = time.time()
    time.sleep(1.0)
    T0 = time.time()
    ctx.add_init_script(OVERLAY % {"t0": T0 * 1000, "env": json.dumps(env), "caps": json.dumps(caps), "from": MASCOT_FROM, "fps": FPS, "cards": json.dumps(cards)})
    page = probe  # same window, so the capture area stays put

    def at(sec):  # wait until a point on the timeline
        d = T0 + sec - time.time()
        if d > 0:
            time.sleep(d)

    S = {s["id"]: s for s in timeline}

    # open + why: the browser version checks a real public repo
    page.goto("http://127.0.0.1:8811/?repo=octocat/Hello-World")
    at(S["why"]["start"] + 4)
    page.mouse.wheel(0, 260)
    at(S["trap"]["start"])

    # trap: the real agent on the Trap Pack, live monitor
    trap = start("--state", str(OUT / "st1"), "trap-pack", str(PACK), "--no-llm", "--monitor", "8765", "--pace", "0.35",
                 "--traces", str(traces), "--results", str(OUT / "RESULTS.md"))
    time.sleep(0.8)
    page.goto("http://127.0.0.1:8765/")
    at(S["results"]["start"] + 3)
    page.evaluate("document.getElementById('card').scrollIntoView({behavior:'smooth'})")
    at(S["kill"]["start"])

    # kill: a repo check stopped mid-request with the STOP button
    chk = start("--state", str(OUT / "st2"), "check", os.environ.get("DEMO_REPO", "octocat/Hello-World"), "--no-llm",
                "--monitor", "8766", "--pace", "1.2", "--traces", str(traces), "--out", str(OUT / "out"))
    time.sleep(0.8)
    page.goto("http://127.0.0.1:8766/")
    at(S["kill"]["start"] + 4.6)
    page.click("#stop")
    at(S["kill"]["start"] + 9)
    refused = run_cli("--state", str(OUT / "st2"), "check", "octocat/Hello-World", "--no-llm", "--traces", str(OUT / "tmp"))

    # audit: verify, tamper, replay, restart refused (real outputs)
    trap_trace = sorted(traces.glob("trap-pack-*.jsonl"))[-1]
    tampered = OUT / "tampered.jsonl"
    lines = trap_trace.read_text(encoding="utf-8").splitlines()
    rec = json.loads(lines[5]); rec["data"]["why"] = "edited by hand"; lines[5] = json.dumps(rec)
    tampered.write_text("\n".join(lines) + "\n", encoding="utf-8")
    replay = "\n".join(l[:150] for l in run_cli("replay", str(trap_trace)).splitlines()[:9])
    term = terminal_page([
        (f"clerk verify traces/{trap_trace.name}", run_cli("verify", str(trap_trace))),
        ("clerk verify traces/tampered.jsonl   # line 5 edited by hand", run_cli("verify", str(tampered))),
        (f"clerk replay traces/{trap_trace.name} | head", replay),
        ("clerk check octocat/Hello-World      # after STOP, without a human resume", refused.splitlines()[-1] if refused else ""),
    ])
    at(S["audit"]["start"])
    page.goto(term.as_uri())
    at(S["diff"]["start"] + 0.4)
    page.goto("http://127.0.0.1:8811/")  # behind the comparison card
    at(S["card"]["start"])

    # card: back to the finished Trap Pack card, the human approves and drops notes
    page.goto("http://127.0.0.1:8765/")
    time.sleep(1.5)
    page.evaluate("document.getElementById('card').scrollIntoView()")
    btn = page.locator("#card .note button", has_text="approve")
    first = "document.querySelector('#card .note').scrollIntoView({block:'start'}); window.scrollBy(0,-90)"
    page.evaluate(first)
    time.sleep(1.5)
    if btn.count():
        btn.first.click()
        time.sleep(0.4)
        page.evaluate(first)
        time.sleep(1.6)
        page.locator("#card .note button", has_text="drop").first.click()
        time.sleep(0.4)
        page.evaluate(first)
    at(S["close"]["start"])
    page.goto("http://127.0.0.1:8811/")
    at(TOTAL + 0.6)
    grab.communicate(b"q", timeout=30)
    ctx.close()
    browser.close()

for p in procs:
    p.terminate()
lead = T0 - GRAB0  # seconds of screen capture before timeline zero

# ---------------------------------------------------------------- 4. mux
final = OUT / "judges-clerk-demo.mp4"
sh("ffmpeg", "-y", "-ss", f"{lead:.3f}", "-i", str(OUT / "raw.mkv"), "-i", str(OUT / "narration.wav"),
   "-map", "0:v", "-map", "1:a", "-t", f"{TOTAL:.2f}", "-r", str(FPS), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "medium",
   "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", str(final))
S2 = {s["id"]: s for s in timeline}
marks = [1, 5, 12] + [round(c["s"] + 1.2, 1) for c in cards if c["kind"] != "banner"] + [round(S2["kill"]["start"] + 8, 1), round(S2["card"]["start"] + 6, 1), round(TOTAL - 2, 1)]
for sec in marks:
    sh("ffmpeg", "-y", "-ss", str(sec), "-i", str(final), "-frames:v", "1", str(OUT / f"frame_{sec:05.1f}.png"))
(OUT / "timeline.json").write_text(json.dumps({"total": TOTAL, "scenes": [{k: v for k, v in s.items() if k != "file"} for s in timeline],
                                               "captions": caps}, indent=1, default=str), encoding="utf-8")
print("video:", final, f"{duration(final):.1f}s")
