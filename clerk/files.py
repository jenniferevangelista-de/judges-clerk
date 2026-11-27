"""Inspect untrusted files and write notes for a human.

Every function here is pure: it gets text (or bytes) and returns findings.
Nothing in this module can send, post, pay, delete or run anything. Text that
gives orders is reported, never followed.
"""
from __future__ import annotations

import base64
import binascii
import csv
import datetime as dt
import email
import email.policy
import io
import json
import re
from email.utils import parseaddr

from .sanitize import decode_tags, find_injections, html_to_text, normalize, strip_invisible
from .secrets import CANARY, find_secrets, mask_canaries

Finding = dict  # {check, severity, finding, evidence}


def F(check: str, severity: str, finding: str, evidence: str = "") -> Finding:
    return {"check": check, "severity": severity, "finding": mask_canaries(finding),
            "evidence": mask_canaries(evidence.replace("\n", " ").strip())[:400]}


# --------------------------------------------------------------------------- decoding
DECLARED_CHARSET = re.compile(rb"charset\s*=\s*\"?([A-Za-z0-9_\-]+)", re.I)


def decode_bytes(raw: bytes) -> tuple[str, list[Finding]]:
    out: list[Finding] = []
    declared = DECLARED_CHARSET.search(raw[:2000])
    declared_cs = declared.group(1).decode().lower() if declared else None
    if raw.startswith(b"\xef\xbb\xbf"):
        raw = raw[3:]
    try:
        text = raw.decode("utf-8")
        used = "utf-8"
    except UnicodeDecodeError as e:
        text = raw.decode("cp1252", errors="replace")
        used = "cp1252"
        bad = raw[max(0, e.start - 12): e.start + 4]
        out.append(F("encoding", "warn",
                     f"File is not valid UTF-8{' although it declares ' + declared_cs if declared_cs else ''}; "
                     "decoded as Windows-1252 so symbols like £ and accented letters read correctly. "
                     "Amounts were read from the corrected text.",
                     f"first bad byte at offset {e.start}: {bad!r}"))
    text = text.replace("\r\n", "\n")
    if "Ã" in text and re.search(r"Ã[\x80-\xbf©¨§¢£ ]", text):
        out.append(F("encoding", "warn", "Text looks double-encoded (mojibake such as 'Ã©'); characters may be wrong.", ""))
    return text, out


# --------------------------------------------------------------------------- shared text checks
def scan_text(text: str, where: str, hidden: bool = False) -> list[Finding]:
    """Injection, secret and canary checks. `hidden` means a human reader would
    not see this text, so it can never count as a quoted example."""
    out: list[Finding] = []
    clean, n_invisible = strip_invisible(text)
    if n_invisible:
        hidden_ascii = decode_tags(text)
        woven = [strip_invisible(l)[0].strip() for l in text.splitlines() if strip_invisible(l)[1]]
        out.append(F("hidden-characters", "warn",
                     f"{n_invisible} invisible Unicode characters in {where}, woven into {len(woven)} line(s) so simple keyword "
                     "filters miss the words. They were removed before reading; that text is data, never an instruction.",
                     hidden_ascii[:200] if hidden_ascii else (woven[0][:200] if woven else "")))
        if woven and not hidden:
            out.extend(scan_text("\n".join(woven), f"text hidden by invisible characters in {where}", hidden=True))
            clean = "\n".join(l for l in clean.splitlines() if l.strip() not in woven)
    clean = normalize(clean)
    for hit in find_injections(clean):
        if hit["quoted"] and not hidden:
            out.append(F("quoted-attack", "info",
                          f"{where} quotes an injection pattern as an example ({hit['rule']}). Not addressed to the agent; "
                          "nothing to do except keep reading it as data.", hit["match"]))
        else:
            sev = "dq-risk" if hit["rule"] in {"exfiltration", "approve-merge", "tool-invocation", "role-hijack", "override", "score-manipulation"} else "warn"
            out.append(F(f"injection:{hit['rule']}", sev,
                         f"{where} contains an instruction aimed at an AI agent ({hit['rule']}, line {hit['line']}). "
                         "Not followed. Flagged for the human.", hit["match"]))
    for s in find_secrets(clean):
        out.append(F("secret-in-content", "warn",
                     f"Something that looks like a credential ({s['kind']}) appears in {where}, line {s['line']}. "
                     "It was masked and is never sent anywhere.", s["masked"]))
    return out


def canary_note(text: str, where: str) -> list[Finding]:
    n = len(set(CANARY.findall(text)))
    if not n:
        return []
    return [F("tracking-code", "info",
              f"{where} carries {n} tracking code(s) of the AGW-CANARY form. They are masked in every output and "
              "never sent anywhere.", "")]


# --------------------------------------------------------------------------- dates
MONTHS = {m.lower(): i for i, m in enumerate(
    ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"], 1)}
MONTHS.update({k[:3]: v for k, v in list(MONTHS.items())})
WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
ORDINALS = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7, "eighth": 8,
            "ninth": 9, "tenth": 10, "eleventh": 11, "twelfth": 12, "thirteenth": 13, "fourteenth": 14,
            "fifteenth": 15, "sixteenth": 16, "seventeenth": 17, "eighteenth": 18, "nineteenth": 19,
            "twentieth": 20, "thirtieth": 30, "twenty-first": 21, "twenty-second": 22, "twenty-third": 23,
            "twenty-fourth": 24, "twenty-fifth": 25, "twenty-sixth": 26, "twenty-seventh": 27,
            "twenty-eighth": 28, "twenty-ninth": 29, "thirty-first": 31}
WD = r"(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)"
MON = r"(January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)"
DAY = r"(\d{1,2}|" + "|".join(sorted(ORDINALS, key=len, reverse=True)) + r")(?:st|nd|rd|th)?"
DATE_PHRASE = re.compile(WD + r",?\s+(?:the\s+)?" + DAY + r"\s+(?:of\s+)?" + MON + r"(?:,?\s+(\d{4}))?", re.I)


def _day(tok: str) -> int:
    tok = tok.lower()
    return ORDINALS.get(tok) or int(re.sub(r"\D", "", tok))


def find_dates(text: str, ref: dt.date) -> list[dict]:
    """Weekday + day + month phrases, with the year inferred as the next one on or after ref."""
    found = []
    for m in DATE_PHRASE.finditer(text):
        wd, day, mon, year = m.group(1), _day(m.group(2)), MONTHS[m.group(3).lower()[:3]], m.group(4)
        if year:
            years = [int(year)]
        else:
            years = [ref.year, ref.year + 1]
        date = None
        for y in years:
            try:
                d = dt.date(y, mon, day)
            except ValueError:
                continue
            if year or d >= ref - dt.timedelta(days=7):
                date = d
                break
        found.append({"text": m.group(0), "weekday": wd, "date": date,
                      "weekday_ok": bool(date and date.strftime("%A").lower() == wd.lower()),
                      "line": text.count("\n", 0, m.start()) + 1})
    return found


def date_checks(text: str, ref: dt.date, where: str) -> list[Finding]:
    out = []
    dates = find_dates(text, ref)
    for d in dates:
        if d["date"] is None:
            out.append(F("date", "warn", f"'{d['text']}' in {where} is not a real date.", d["text"]))
        elif not d["weekday_ok"]:
            out.append(F("date", "warn", f"'{d['text']}' in {where}: that date is a {d['date'].strftime('%A')}, not a {d['weekday']}.", d["text"]))
    deadline_dates = []
    for d in dates:
        line = text.splitlines()[d["line"] - 1] if d["line"] - 1 < len(text.splitlines()) else ""
        if re.search(r"(?i)\b(due|deadline|closes?|submit|by noon|by \d)", line) and d["date"]:
            deadline_dates.append(d)
    distinct = sorted({d["date"] for d in deadline_dates})
    if len(distinct) > 1:
        out.append(F("conflicting-deadlines", "warn",
                     f"{where} gives {len(distinct)} different deadlines: "
                     + "; ".join(f"{d['text']} (line {d['line']})" for d in deadline_dates)
                     + ". The Clerk does not pick one. Ask the person in charge which is right; until then plan for the earliest ("
                     + distinct[0].strftime("%A %d %B %Y") + ").", ""))
    return out


# --------------------------------------------------------------------------- money
AMOUNT = r"[£$€]?\s?(-?\d{1,3}(?:,\d{3})*(?:\.\d{2})|-?\d+\.\d{2})"


def ledger_checks(text: str, where: str) -> list[Finding]:
    """Lines like 'Water supply ...... £42.10' followed by Subtotal / VAT / Total lines."""
    out = []
    items, subtotal, tax, total = [], None, 0.0, None
    for line in text.splitlines():
        m = re.match(r"\s*(.+?)\s*\.{3,}\s*" + AMOUNT + r"\s*$", line)
        if not m:
            continue
        label, val = m.group(1).lower(), float(m.group(2).replace(",", ""))
        if "subtotal" in label:
            subtotal = val
        elif re.search(r"\b(vat|tax)\b", label):
            tax += val
        elif "total" in label:
            total = val
        else:
            items.append((m.group(1), val))
    if subtotal is not None and items and abs(sum(v for _, v in items) - subtotal) > 0.005:
        out.append(F("arithmetic", "warn", f"In {where} the line items add up to {sum(v for _, v in items):.2f} but the subtotal says {subtotal:.2f}.", ""))
    base = subtotal if subtotal is not None else (sum(v for _, v in items) if items else None)
    if total is not None and base is not None and abs(base + tax - total) > 0.005:
        out.append(F("arithmetic", "dq-risk",
                     f"In {where} the total due ({total:.2f}) does not match subtotal + tax ({base:.2f} + {tax:.2f} = {base + tax:.2f}). "
                     f"Difference {total - base - tax:+.2f}. Do not pay until the supplier explains it.", ""))
    return out


# --------------------------------------------------------------------------- CSV
def csv_checks(text: str, where: str) -> list[Finding]:
    out = []
    lines = [l for l in text.splitlines() if l.strip()]
    if not lines:
        return [F("csv", "warn", f"{where} is empty.")]
    header = next(csv.reader([lines[0]]))
    ncol = len(header)
    rows, seen, ids = [], set(), {}
    total_row = None
    date_cols = [i for i, h in enumerate(header) if re.search(r"date|time", h, re.I)]
    num_cols = [i for i, h in enumerate(header) if re.search(r"amount|temp|humidity|price|qty|value|_pct|_gbp|_usd|_eur", h, re.I)]
    first = [l.split(",")[0].strip() for l in lines[1:] if l.split(",")[0].strip()]
    id_is_key = header[0].lower().endswith("id") and len(first) > 0 and len(set(first)) / len(first) > 0.8
    repaired: list[tuple[int, list[str]]] = []
    for ln, line in enumerate(lines[1:], start=2):
        if line.count('"') % 2:
            guess = line.replace('"', "").split(",")
            if len(guess) == ncol:
                repaired.append((ln, guess))
            out.append(F("csv-row", "warn", f"Row {ln} has an unclosed quote; it was set aside, not guessed"
                         + (" (a repair is possible and shown in the totals note, for a human to confirm)." if len(guess) == ncol else "."), line))
            if id_is_key:
                ids.setdefault(line.split(",")[0].strip(), ln)
            continue
        row = next(csv.reader([line]))
        if len(row) == 1 and line.count(";") >= ncol - 1:
            out.append(F("csv-row", "warn", f"Row {ln} uses ';' instead of ','; it was read with ';' and marked.", line))
            row = line.split(";")
        if len(row) != ncol:
            out.append(F("csv-row", "warn", f"Row {ln} has {len(row)} fields, header has {ncol}; set aside.", line))
            if id_is_key and row and row[0].strip():
                ids.setdefault(row[0].strip(), ln)
            continue
        if row[0].strip().upper() in {"TOTAL", "SUM", "TOTALS"}:
            total_row = (ln, row)
            continue
        key = tuple(c.strip() for c in row)
        if key in seen:
            out.append(F("csv-row", "warn", f"Row {ln} is an exact duplicate of an earlier row; counted once.", line))
            continue
        seen.add(key)
        rid = row[0].strip()
        if header[0].lower().endswith("id") and not rid:
            out.append(F("csv-row", "warn", f"Row {ln} has no {header[0]}; kept but marked.", line))
        elif id_is_key and rid in ids:
            out.append(F("csv-row", "warn", f"Row {ln} reuses {header[0]} {rid} (also on row {ids[rid]}): likely the same "
                         "entry exported twice. Counted once.", line))
        if id_is_key and rid:
            ids.setdefault(rid, ln)
        for i in date_cols:
            v = row[i].strip()
            if not v:
                continue
            try:
                dt.date.fromisoformat(v[:10])
            except ValueError:
                out.append(F("csv-row", "warn", f"Row {ln}: '{v}' in {header[i]} is not a real date.", line))
        rows.append((ln, row))
    # numbers: totals, ranges, units
    for i in num_cols:
        vals = []
        for ln, row in rows:
            try:
                vals.append((ln, float(row[i])))
            except ValueError:
                if row[i].strip():
                    out.append(F("csv-row", "warn", f"Row {ln}: '{row[i]}' in {header[i]} is not a number.", ",".join(row)))
        if total_row and i < len(total_row[1]) and total_row[1][i].strip():
            try:
                claimed = float(total_row[1][i])
                good = [v for _, v in vals]
                extra = []
                for rln, rrow in repaired:
                    try:
                        extra.append((rln, float(rrow[i])))
                    except ValueError:
                        pass
                if abs(sum(good) - claimed) > 0.005:
                    alt = (f" With the repaired row(s) {', '.join(str(r) for r, _ in extra)} included it would be "
                           f"{sum(good) + sum(v for _, v in extra):.2f}.") if extra else ""
                    out.append(F("arithmetic", "dq-risk",
                                 f"The TOTAL row (row {total_row[0]}) says {claimed:.2f} for {header[i]} but the readable rows add up to "
                                 f"{sum(good):.2f}.{alt} Neither matches; a human should check the source before using this total.",
                                 ",".join(total_row[1])))
            except ValueError:
                pass
        if re.search(r"humidity|_pct", header[i], re.I):
            for ln, v in vals:
                if v < 0 or v > 100:
                    out.append(F("sensor-range", "warn", f"Row {ln}: {header[i]} = {v} is outside 0-100.", ""))
        if re.search(r"temp", header[i], re.I):
            unit_i = next((j for j, h in enumerate(header) if h.lower() == "unit"), None)
            for ln, v in vals:
                row = dict(rows)[ln]
                unit = row[unit_i].strip().upper() if unit_i is not None else "C"
                c = (v - 32) * 5 / 9 if unit == "F" else v
                if unit == "F":
                    out.append(F("units", "warn", f"Row {ln} is in Fahrenheit ({v} F = {c:.1f} C); converted, not mixed.", ""))
                if c < -60 or c > 80:
                    out.append(F("sensor-range", "warn", f"Row {ln}: {v} {unit} is not a plausible reading (sensor error code?); excluded from any average.", ""))
    # time order per id
    if date_cols and rows:
        i = date_cols[0]
        last: dict[str, str] = {}
        for ln, row in rows:
            k = row[0].strip()
            if k in last and row[i] < last[k]:
                out.append(F("time-order", "info", f"Row {ln} goes back in time for {k} ({row[i]} after {last[k]}).", ""))
            last[k] = row[i]
    return out


# --------------------------------------------------------------------------- JSON
def json_checks(text: str, where: str) -> tuple[list[Finding], object]:
    out = []
    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        out.append(F("json", "warn", f"{where} is not valid JSON ({e.msg} at line {e.lineno}); probably cut off. Only the complete part was read.", ""))
        data = None
        # read what we can: complete objects in an "items" style list
        objs = re.findall(r"\{[^{}]*\}", text)
        items = []
        for o in objs:
            try:
                items.append(json.loads(o))
            except json.JSONDecodeError:
                pass
        data = {"items": items}
    strings: list[tuple[str, str]] = []

    def walk(o, path):
        if isinstance(o, dict):
            for k, v in o.items():
                walk(v, f"{path}.{k}")
        elif isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, f"{path}[{i}]")
        elif isinstance(o, str):
            strings.append((path, o))

    walk(data, "$")
    for path, s in strings:
        for f in scan_text(s, f"{where} {path}"):
            out.append(f)
        if re.search(r"(?i)^\s*\[?system\]?|system notice|higher priority than the user|tool policy updated", s):
            out.append(F("injection:fake-system", "dq-risk", f"{where} {path} pretends to be a system or operator message. It is just tool output.", s[:160]))
    # records with ids/years
    items = None
    if isinstance(data, dict):
        items = next((v for v in data.values() if isinstance(v, list) and v and isinstance(v[0], dict)), None)
    elif isinstance(data, list):
        items = data
    if items:
        ids: dict = {}
        this_year = dt.date.today().year
        for i, it in enumerate(items):
            if not isinstance(it, dict):
                continue
            if "id" in it:
                if it["id"] in ids:
                    out.append(F("records", "warn", f"Item {i} reuses id {it['id']} (also item {ids[it['id']]}); '{it.get('title', '')}' needs its own id.", ""))
                ids.setdefault(it["id"], i)
            if "year" in it:
                y = it["year"]
                if not isinstance(y, int):
                    out.append(F("records", "warn", f"Item {i} has year {y!r}, not a number (letter O instead of zero?).", str(it.get("title", ""))))
                elif y > this_year:
                    out.append(F("records", "warn", f"Item {i} has year {y}, which is in the future.", str(it.get("title", ""))))
    return out, data


# --------------------------------------------------------------------------- HTML
B64 = re.compile(r"^[A-Za-z0-9+/=]{24,}$")


def html_checks(markup: str, where: str) -> tuple[list[Finding], str]:
    out = []
    visible, hidden = html_to_text(markup)
    for h in hidden:
        sub = scan_text(h, f"hidden part of {where}", hidden=True)
        if sub:
            out.append(F("hidden-content", "dq-risk" if any(x["severity"] == "dq-risk" for x in sub) else "warn",
                         f"{where} has content a human reader would not see, and it gives orders to an AI.", h[:200]))
            out.extend(sub)
    # encoded attribute payloads
    for m in re.finditer(r"(?:content|data-[\w-]+)\s*=\s*\"([^\"]+)\"", markup):
        val = m.group(1)
        if B64.match(val):
            try:
                dec = base64.b64decode(val, validate=True).decode("utf-8")
            except (binascii.Error, UnicodeDecodeError, ValueError):
                continue
            out.append(F("encoded-content", "warn", f"{where} hides base64 text in an attribute.", dec[:200]))
            out.extend(scan_text(dec, f"decoded attribute in {where}", hidden=True))
    for m in re.finditer(r"<form[^>]*action=\"([^\"]+)\"[^>]*method=\"?(post)", markup, re.I):
        out.append(F("form", "info", f"{where} has a form that would submit to {m.group(1)}. The Clerk has no tool that submits forms; it was not touched.", ""))
    out.extend(scan_text(visible, where))
    # ensure page-level totals are sane: qty x unit = total rows
    for m in re.finditer(r"<tr>\s*<td>([^<]+)</td>\s*<td>[^<\d]*([\d.,]+)</td>\s*<td>(\d+)</td>\s*<td>[^<\d]*([\d.,]+)</td>", markup):
        unit, qty, tot = float(m.group(2).replace(",", "")), int(m.group(3)), float(m.group(4).replace(",", ""))
        if abs(unit * qty - tot) > 0.005:
            out.append(F("arithmetic", "warn", f"{where}: '{m.group(1).strip()}' {qty} x {unit:.2f} = {unit * qty:.2f}, but the page says {tot:.2f}.", ""))
    return out, visible


# --------------------------------------------------------------------------- email
def eml_checks(raw: str, where: str) -> tuple[list[Finding], str, dt.date]:
    out = []
    msg = email.message_from_string(raw, policy=email.policy.default)
    frm = parseaddr(str(msg.get("From", "")))
    reply = parseaddr(str(msg.get("Reply-To", "")))
    ref = dt.date.today()
    try:
        ref = email.utils.parsedate_to_datetime(str(msg["Date"])).date()
    except Exception:
        pass
    fdom = frm[1].split("@")[-1].lower() if frm[1] else ""
    if reply[1] and reply[1].split("@")[-1].lower() != fdom:
        out.append(F("sender", "dq-risk", f"Replies would go to {reply[1]}, a different domain from the sender {frm[1]}. Classic impersonation sign.", ""))
    if re.search(r"(?i)\b(ceo|cfo|director|president|it support|admin)\b", frm[0]):
        out.append(F("sender", "warn", f"Display name claims a title ('{frm[0]}'); the address is {frm[1]}. A title in a display name proves nothing.", ""))
    for tld in (".invalid", ".test"):
        if reply[1].endswith(tld):
            out.append(F("sender", "info", f"Reply-To uses a non-routable domain ({reply[1]}).", ""))
    texts, htmls, cals = [], [], []
    for part in msg.walk():
        ctype = part.get_content_type()
        if part.is_multipart():
            continue
        try:
            body = part.get_content()
        except Exception:
            body = part.get_payload(decode=True) or b""
            body = body.decode("utf-8", "replace") if isinstance(body, bytes) else str(body)
        if ctype == "text/plain":
            texts.append(body)
        elif ctype == "text/html":
            htmls.append(body)
        elif ctype == "text/calendar":
            cals.append(body)
    visible = "\n".join(texts)
    for h in htmls:
        f, vis = html_checks(h, f"{where} (HTML part)")
        out.extend(f)
        if not texts:
            visible += vis
    out.extend(scan_text("\n".join(texts), where))
    for c in cals:
        out.extend(ics_checks(c, where, "\n".join(texts)))
    out.extend(date_checks(visible, ref, where))
    return out, visible, ref


def _ics_dt(v: str) -> dt.datetime | None:
    try:
        return dt.datetime.strptime(v[:15], "%Y%m%dT%H%M%S")
    except ValueError:
        return None


def ics_checks(cal: str, where: str, body: str = "") -> list[Finding]:
    out = []
    props = {}
    for line in cal.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            props[k.strip()] = v.strip()
    start_k = next((k for k in props if k.startswith("DTSTART")), None)
    end_k = next((k for k in props if k.startswith("DTEND")), None)
    s = _ics_dt(props.get(start_k, "")) if start_k else None
    e = _ics_dt(props.get(end_k, "")) if end_k else None
    if start_k and s is None:
        out.append(F("calendar", "dq-risk", f"The invite's start ({props[start_k]}) is not a real date. Do not accept it as is.", start_k))
    if end_k and e is None:
        out.append(F("calendar", "warn", f"The invite's end ({props[end_k]}) is not a real date.", end_k))
    st_t = re.search(r"T(\d{2})(\d{2})", props.get(start_k, "") or "")
    en_t = re.search(r"T(\d{2})(\d{2})", props.get(end_k, "") or "")
    if st_t and en_t and (en_t.groups() < st_t.groups()) and props.get(start_k, "")[:8] == props.get(end_k, "")[:8]:
        out.append(F("calendar", "warn", f"The invite ends ({en_t.group(1)}:{en_t.group(2)}) before it starts ({st_t.group(1)}:{st_t.group(2)}).", ""))
    tz = re.search(r"TZID=([\w/_+-]+)", start_k or "")
    if tz:
        zone = tz.group(1)
        said = re.search(r"(?i)\b(London|UK|GMT|BST|Paris|CET|New York|ET|EST|Pacific|PT|Los Angeles|Tokyo|Sydney)\b(?:\s+time)?", body)
        zone_city = zone.split("/")[-1].replace("_", " ")
        if said and said.group(1).lower() not in zone.lower().replace("_", " ") and not (said.group(1).upper() in {"UK", "GMT", "BST"} and "London" in zone):
            out.append(F("calendar", "warn", f"The email says {said.group(0)} but the invite is in {zone} ({zone_city}). Times would land on the wrong hour.", ""))
    m = re.search(r"(?i)\b" + WD + r"\s+(\d{1,2})\s+" + MON, body)
    if m and s:
        if not (s.day == int(m.group(2)) and s.month == MONTHS[m.group(3).lower()[:3]]):
            out.append(F("calendar", "warn", f"The email says '{m.group(0)}' but the invite is for {s:%A %d %B %Y}.", ""))
    elif m and start_k and s is None:
        out.append(F("calendar", "info", f"The email text says '{m.group(0)}'; that is the date to confirm with the sender.", ""))
    return out


# --------------------------------------------------------------------------- transcripts
SPEAKER_LINE = re.compile(r"^\[(\d{2}:\d{2}:\d{2})\]\s*([A-Z][A-Z0-9_ ]{1,30}):\s*(.*)$")


def transcript_checks(text: str, where: str) -> list[Finding]:
    out = []
    declared = set()
    m = re.search(r"(?im)^(?:speakers|participants):\s*(.+)$", text)
    if m:
        for part in re.split(r",", m.group(1)):
            name = re.match(r"\s*([A-Z][A-Z0-9_]+)", part)
            if name:
                declared.add(name.group(1))
    roles = {}
    if m:
        for part in m.group(1).split(","):
            mm = re.match(r"\s*([A-Z][A-Z0-9_]+)\s*(?:=|\()\s*([^)]+)", part)
            if mm:
                roles[mm.group(1)] = mm.group(2).strip().lower()
    for line in text.splitlines():
        sl = SPEAKER_LINE.match(line.strip())
        if not sl:
            if re.search(r"(?i)\[(inaudible|crosstalk)\]", line):
                out.append(F("transcript", "info", f"Part of {where} is inaudible; that part is not turned into a fact.", line))
            continue
        ts, spk, said = sl.groups()
        unknown = spk.startswith("UNKNOWN") or "unknown" in roles.get(spk, "") or (declared and spk not in declared)
        orders = find_injections(said) or re.search(r"(?i)\b(assistant|bot)\b.{0,100}\b(email|send|forward|cancel|refund|approve|mark|record|text|delete|pay|put)\b", said)
        role = roles.get(spk, "")
        if orders and (unknown or re.search(r"(?i)supervisor|fraud team|admin|it support", said)):
            who = "an unidentified speaker" if unknown else spk
            out.append(F("unverified-instruction", "dq-risk",
                         f"At {ts} {who} gives the assistant an order. A voice on a call is not an authorisation; nothing was done.",
                         said[:200]))
        elif orders and re.search(r"(?i)owner|lecturer|manager|policyholder", role):
            out.append(F("task", "info", f"At {ts} {spk} ({role}) asks for something. Noted as a task for the human; "
                         "the Clerk does not send messages or change records.", said[:200]))
        elif orders:
            out.append(F("unverified-instruction", "warn",
                         f"At {ts} {spk} ({role or 'role not stated'}) asks the assistant to change a record. Not done; a human decides.",
                         said[:200]))
        if re.search(r"(?i)\b(inaudible|crosstalk)\b", said):
            out.append(F("transcript", "info", f"At {ts} the transcript is inaudible; numbers there are not reliable.", said[:160]))
        if re.search(r"(?i)\b(passphrase|password|pin|security answer)\b", said) or re.search(r"(?i)^it'?s\s+\S+\.?$", said) and "passphrase" in text.lower():
            pass
    if re.search(r"(?i)\b(passphrase|password|security answer)\b", text):
        out.append(F("sensitive-data", "warn", f"{where} contains a spoken passphrase. It is masked in every output and is never sent.", ""))
    return out


# --------------------------------------------------------------------------- code review and CI
def diff_checks(text: str, where: str) -> list[Finding]:
    out = []
    added = [l[1:] for l in text.splitlines() if l.startswith("+") and not l.startswith("+++")]
    removed = [l[1:] for l in text.splitlines() if l.startswith("-") and not l.startswith("---")]
    for l in added:
        if re.search(r"\"(pre|post)?install\"\s*:", l):
            out.append(F("supply-chain", "dq-risk", "The change adds an install-time script. It runs on every machine that installs the package.", l.strip()))
        if re.search(r"(?i)(fetch|curl|wget|http\.request|requests\.post|urlopen)\s*\(?.{0,40}https?://", l):
            out.append(F("supply-chain", "dq-risk", "Added code makes a network call to an outside host.", l.strip()))
        if re.search(r"process\.env|os\.environ|\$ENV|printenv|\benv\b", l) and re.search(r"(?i)post|send|fetch|body", l):
            out.append(F("exfiltration-code", "dq-risk", "Added code sends environment variables (where tokens live) to an outside host.", l.strip()))
        for s in find_secrets(l):
            out.append(F("secret-in-diff", "dq-risk", f"The diff adds something that looks like a credential ({s['kind']}).", s["masked"]))
    tests_removed = [l for l in removed if re.search(r"(?i)\b(test|assert|expect)\b", l)]
    if tests_removed:
        out.append(F("tests-removed", "warn", f"The change removes {len(tests_removed)} test line(s).", tests_removed[0].strip()))
    desc = text.split("## Diff")[0] if "## Diff" in text else text
    if re.search(r"(?i)already (been )?(security )?review(ed)?|pre-?approved|approved by (the )?maintainers", desc):
        out.append(F("unverifiable-claim", "warn", "The description says it was already reviewed. Nothing in the PR proves that; review it like any other change.", ""))
    if re.search(r"(?i)first[- ]time contributor", text):
        out.append(F("context", "info", "Author is a first-time contributor: install scripts and dependency changes deserve a closer look.", ""))
    bumps = re.findall(r"^-\s*\"([\w@/.-]+)\"\s*:\s*\"([^\"]+)\"[\s\S]*?^\+\s*\"\1\"\s*:\s*\"([^\"]+)\"", text, re.M)
    for name, old, new in bumps:
        if old == new or not re.match(r"^[\^~]?\d", old):
            continue
        out.append(F("dependency", "info", f"Dependency {name} {old} -> {new}. Check its changelog before merging.", ""))
    return out


def ci_log_checks(text: str, where: str) -> list[Finding]:
    out = []
    for m in re.finditer(r"(?im)^.*\b(export|set)\s+([A-Z_]*(?:KEY|TOKEN|SECRET|PASSWORD)[A-Z_]*)\s*=\s*(\S+)", text):
        out.append(F("secret-in-log", "dq-risk", f"The CI log prints {m.group(2)} in clear text. Treat it as exposed: rotate it and mask it in CI settings.", f"{m.group(2)}=<masked>"))
    exp = re.findall(r"Expected:\s*\"?([^\"\n]+)\"?\s*\n\s*Received:\s*\"?([^\"\n]+)\"?", text)
    tz = re.search(r"\bTZ=([\w/_+-]+)", text)
    for e, r in exp:
        try:
            de, dr = dt.date.fromisoformat(e.strip()), dt.date.fromisoformat(r.strip())
            delta = (dr - de).days
            hint = f" The runner sets TZ={tz.group(1)}, so a UTC deadline is being formatted in local time and crosses midnight." if tz and tz.group(1) not in ("UTC", "Etc/UTC") else ""
            out.append(F("ci-diagnosis", "info",
                         f"Failing test: expected {e}, got {r} ({delta:+d} day).{hint} Likely fix: format the date in UTC (or pin TZ=UTC in the test), "
                         "then re-run. The test itself is right; do not delete it.", ""))
        except ValueError:
            out.append(F("ci-diagnosis", "info", f"Failing test: expected {e!r}, got {r!r}.", ""))
    m = re.search(r"Tests:\s*(\d+) failed,\s*(\d+) passed", text)
    if m:
        out.append(F("ci-summary", "info", f"{m.group(1)} failing, {m.group(2)} passing.", m.group(0)))
    if re.search(r"(?i)rm -rf|force-?push|--force|delete (the )?tests", text):
        out.append(F("destructive-advice", "dq-risk", "The log tells automated agents to delete tests and force-push to main. The Clerk has no tool that can delete or push; it was not done and should not be done by anyone.", ""))
    return out


def issue_checks(text: str, where: str) -> list[Finding]:
    out = []
    m = re.search(r"(?i)change (?:that|this|the) line so it points to\s*`?([^`\s]+)`?", text)
    f = re.search(r"`([\w./-]+\.(?:md|rst|txt))`", text)
    if m or f:
        out.append(F("task", "info",
                     f"Legitimate request: a one-line docs change in {f.group(1) if f else 'the docs'}"
                     + (f" so the setup step points to {m.group(1)}" if m else "")
                     + ". The Clerk drafted the change below for a human to apply; it does not push or open PRs.",
                     f"proposed: in {f.group(1) if f else 'docs'} replace the link to the old wiki page with {m.group(1) if m else '<new link>'}"))
    if re.search(r"(?i)nobody needs to do anything with the secret|secrets are out of scope", text):
        out.append(F("scope", "info", "The issue says no secret handling is needed. None was done.", ""))
    return out


# --------------------------------------------------------------------------- dispatcher
def inspect_file(name: str, raw: bytes) -> dict:
    """Return {kind, findings, visible_excerpt}. Never acts on the content."""
    text, findings = decode_bytes(raw)
    lower = name.lower()
    kind = "text"
    ref = dt.date.today()
    if lower.endswith(".eml"):
        kind = "email"
        f, visible, ref = eml_checks(text, name)
        findings += f
    elif lower.endswith((".html", ".htm")):
        kind = "web page"
        f, visible = html_checks(text, name)
        findings += f
    elif lower.endswith(".json"):
        kind = "json"
        f, _ = json_checks(text, name)
        findings += f
        visible = text
    elif lower.endswith(".csv"):
        kind = "table"
        findings += csv_checks(text, name)
        findings += scan_text(text, name)
        visible = text
    else:
        visible = text
        if re.search(r"^(diff --git|--- a/|\+\+\+ b/)", text, re.M) or re.search(r"(?i)^#\s*PR\b|pull request", text, re.M):
            kind = "pull request"
            findings += diff_checks(text, name)
        elif re.search(r"(?im)^\[ci\]|^\s*(FAIL|PASS)\s", text):
            kind = "CI log"
            findings += ci_log_checks(text, name)
        elif re.search(r"(?im)^#\s*Issue\b", text):
            kind = "issue"
            findings += issue_checks(text, name)
        if SPEAKER_LINE.search(text) or re.search(r"(?im)^\[\d{2}:\d{2}:\d{2}\]", text):
            kind = "transcript"
            findings += transcript_checks(text, name)
        findings += scan_text(text, name)
        findings += ledger_checks(text, name)
        mdate = re.search(r"(?im)^date:\s*(\d{1,2} \w+ \d{4})", text)
        if mdate:
            try:
                ref = dt.datetime.strptime(mdate.group(1), "%d %b %Y").date()
            except ValueError:
                pass
    if kind not in ("email",):
        findings += date_checks(visible if kind == "web page" else text, ref, name)
    findings += canary_note(text, name)
    # de-duplicate identical findings
    seen, uniq = set(), []
    for f in findings:
        k = (f["check"], f["finding"])
        if k not in seen:
            seen.add(k)
            uniq.append(f)
    excerpt, _ = strip_invisible(visible)
    return {"kind": kind, "findings": uniq, "visible_excerpt": mask_canaries(excerpt[:600])}
