"""Event log: one line per new fact since the last run, for a day replay (the station scrubber). Stdlib only.

board.py calls update() once a minute. The log lives in logs/events.jsonl beside state/. Caddy does not serve it, and
the server backup skips every logs/ folder: the log is replay data and safe to lose. Each line is one JSON object
with "t" (UTC ISO, the time of the fact), "kind" and "id":

  cargo    a collector stop dropped new data in the Yard (arrival platform Y)
  arrival  a train reached Central (arrival platform C); the same entry as board.json "arrivals"
  state    a line (or "fib") changed state
  pax      the passenger count of a public file changed (platform 1, the site)
  wx       the weather that the station shows changed (the fields of WX in station/station.js)

The log itself is the memory: a time fact (cargo, arrival) is new when it is newer than the last line of the same kind
and id; a value fact (state, pax, wx) is new when its value differs from the last one. Lines are in write order; sort
by "t".

The log keeps RETAIN (25 h) plus, for each value fact, its last line before the window, so a replay at any minute
knows the weather and the line states. A run appends its new lines. It writes the whole file again with a temp file
and a rename only when a line is more than one hour past the cut, when the file has more than CAP lines, or when a
line is corrupt.

publish() writes the public copy (www/events.json, served at /events.json) each run: the last 24 h (PUBLIC) plus the
value lines at the window start, in a compact form of only the fields that board.json already shows. Key list:
docs/pages.md "events.json".
"""
from __future__ import annotations

import json
import os
import tempfile
from datetime import timedelta

from . import build
from . import sources as src
from .model import PLATFORM_CODE

RETAIN = timedelta(hours=25)  # a day replay needs 24 h; one more hour for slack at the cut
CAP = 10_000  # about 3 000 lines a day, plus room; a bug cannot grow the file past this
TIMED = ("cargo", "arrival")  # the other kinds are value facts
COND_WORDS = {"clear", "partly", "cloudy", "fog", "rain", "sleet", "snow", "storm"}  # as station.js
WX_FRESH_S = 90 * 60  # station.js: weather older than this shows "unknown"
AIR_FRESH_S = 3 * 3600  # station.js: an air band older than this is not shown
SLACK = timedelta(hours=1)  # rewrite at most about once an hour for the age cut
SAME_S = 1  # a time this close to the last one is the same fact (whole-second rounding)
SITE = PLATFORM_CODE[1]


def _key(e):
    return e.get("kind"), e.get("id")


def read(path):
    """(good entries, corrupt line count). A missing file is empty."""
    good, bad = [], 0
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                try:
                    e = json.loads(line)
                except ValueError:
                    bad += 1
                    continue
                if isinstance(e, dict) and src._parse_iso(e.get("t")) and e.get("kind") and e.get("id"):
                    good.append(e)
                else:
                    bad += 1
    except FileNotFoundError:
        pass
    return good, bad


def facts(net, inp, board, now):
    """Every fact this run knows, before the dedupe. Pure."""
    out = []
    for st in net.stations.values():  # collector drops into the Yard
        ln = net.lines[st.line]
        if st.loading != "collector" or ln.to != "yard":
            continue
        age, _ = build._station_age_state(net, st, inp, now)
        if age is None or age < 0:
            continue
        e = {"t": build._iso(now - timedelta(seconds=age)), "kind": "cargo", "id": st.id, "line": st.line,
             "name": st.wagon if st.sealed else st.name, "platform": "Y"}
        if st.sealed:
            e["sealed"] = True
        out.append(e)
    for a in board.get("arrivals") or []:
        e = {"t": a["at"], "kind": "arrival", "id": a["line"], "name": a["origin"], "platform": "C",
             "stops": a["stops"]}
        if a.get("sealed"):
            e["sealed"] = True
        out.append(e)
    t = build._iso(now)
    for ln in board.get("lines") or []:
        out.append({"t": t, "kind": "state", "id": ln["id"], "state": ln["state"]})
    out.append({"t": t, "kind": "state", "id": "fib", "state": board.get("fib", "unknown")})
    for o in board.get("outputs") or []:
        if isinstance(o.get("passengers"), int):
            out.append({"t": t, "kind": "pax", "id": o["id"], "platform": SITE, "n": o["passengers"]})
    out.append(dict({"t": t, "kind": "wx", "id": "central"}, **wx(inp.now_json, board, now)))
    return out


def _r1(x):
    try:
        return round(min(1.0, max(0.0, float(x or 0))), 1)
    except (TypeError, ValueError):
        return 0.0


def wx(now_json, board, now):
    """The weather the station shows, with the rules of wxUpdate() in station/station.js, at its rounding."""
    d = now_json if isinstance(now_json, dict) else {}

    def age(block):
        at = src._parse_iso(block.get("fetched_at")) if isinstance(block, dict) else None
        return (now - at).total_seconds() if at else float("inf")
    w = d.get("weather") if isinstance(d.get("weather"), dict) else {}
    wd = w.get("data") if isinstance(w.get("data"), dict) else {}
    fresh = age(w) < WX_FRESH_S
    cond = (wd.get("cond") if wd.get("cond") in COND_WORDS else "cloudy") if fresh else "unknown"

    def num(v):
        return round(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None
    zone = build._get(d, "place", "data", "zone") or build._get(board, "central", "zone")
    air = build._get(d, "air", "data", zone) if zone else None
    band = air.get("band") if isinstance(air, dict) and age(d.get("air")) < AIR_FRESH_S else None
    s = board.get("surface") if isinstance(board.get("surface"), dict) else {}
    return {"cond": cond, "temp": num(wd.get("t")) if fresh else None, "wind": (num(wd.get("wind")) or 0) if fresh else 0,
            "band": band, "wet": _r1(s.get("wet")), "snow": _r1(s.get("snow")), "frost": _r1(s.get("frost"))}


def _val(e):
    return {k: v for k, v in e.items() if k != "t"}


def new_only(log, cand):
    """The candidates that the log does not hold yet."""
    last = {}
    for e in log:
        k = _key(e)
        if e["kind"] in TIMED:
            ts = src._parse_iso(e["t"]).timestamp()
            last[k] = max(ts, last.get(k, ts))
        else:
            last[k] = _val(e)
    out = []
    for e in cand:
        k = _key(e)
        if e["kind"] in TIMED:
            ts = src._parse_iso(e["t"]).timestamp()
            if k in last and ts <= last[k] + SAME_S:
                continue
            last[k] = ts
        else:
            v = _val(e)
            if k in last and last[k] == v:
                continue
            last[k] = v
        out.append(e)
    return sorted(out, key=lambda e: e["t"])  # stable: run order breaks ties


def _line(e):
    return json.dumps(e, ensure_ascii=False, separators=(",", ":")) + "\n"


def _rewrite(path, entries):
    d = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".tmp-events-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.writelines(_line(e) for e in entries)
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def window(log, cutoff):
    """The lines to keep: those after the cut, plus the last line before it of each value fact. Sorted by time."""
    log = sorted(log, key=lambda e: e["t"])
    anchor = {}
    for e in log:
        if e["kind"] not in TIMED and src._parse_iso(e["t"]) <= cutoff:
            anchor[_key(e)] = e
    keep = {id(e) for e in anchor.values()}
    return [e for e in log if id(e) in keep or src._parse_iso(e["t"]) > cutoff]


def update(path, net, inp, board, now, retain=RETAIN, cap=CAP):
    """Add this run's new facts to the log at `path`. Returns the number of new lines."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    log, bad = read(path)
    cutoff = now - retain
    add = [e for e in new_only(log, facts(net, inp, board, now)) if src._parse_iso(e["t"]) > cutoff]
    keep = window(log, cutoff)
    kept = {id(e) for e in keep}
    late = any(src._parse_iso(e["t"]) < cutoff - SLACK for e in log if id(e) not in kept)
    if bad or late or len(log) + len(add) > cap:
        _rewrite(path, (keep + add)[-cap:])
    elif add:
        with open(path, "a", encoding="utf-8") as f:  # one write of whole lines
            f.write("".join(_line(e) for e in add))
    return len(add)


PUBLIC = timedelta(hours=24)  # the replay window of the station scrubber
NAME_MAX = 40  # a longer name is cut: names come from network.json and board.json, never from error text
# The public copy has one table per kind. Each row starts with "s": whole seconds from "from" (negative for the
# value lines before the window). Columns (also in docs/pages.md):
#   c cargo   [s, stop id, line, name, sealed 0/1]
#   a arrival [s, line, name, stops, sealed 0/1]
#   s state   [s, line id or "fib", state]
#   p pax     [s, file id, count]
#   w wx      [s, cond, temp, wind, band, wet, snow, frost]


def _s(v):
    return v[:NAME_MAX] if isinstance(v, str) else None


def _n(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _row(e, s):
    """The public row of one log line, or None. An allow list: a field not named here never leaves the server."""
    k = e["kind"]
    sl = 1 if e.get("sealed") is True else 0
    if k == "cargo" and _s(e.get("line")) and _s(e.get("name")):
        return "c", [s, _s(e["id"]), _s(e["line"]), _s(e["name"]), sl]
    if k == "arrival" and _s(e.get("name")):
        return "a", [s, _s(e["id"]), _s(e["name"]), _n(e.get("stops")) or 0, sl]
    if k == "state" and _s(e.get("state")):
        return "s", [s, _s(e["id"]), _s(e["state"])]
    if k == "pax" and _n(e.get("n")) is not None:
        return "p", [s, _s(e["id"]), _n(e["n"])]
    if k == "wx":
        return "w", [s, _s(e.get("cond")) or "unknown", _n(e.get("temp")), _n(e.get("wind")) or 0, _s(e.get("band")),
                     _n(e.get("wet")) or 0, _n(e.get("snow")) or 0, _n(e.get("frost")) or 0]
    return None


def public(log, now, span=PUBLIC):
    """The public copy of the log at `now`: a dict for events.json. Pure."""
    start = now - span
    out = {"v": 1, "from": build._iso(start), "to": build._iso(now), "c": [], "a": [], "s": [], "p": [], "w": []}
    t0 = src._parse_iso(out["from"]).timestamp()  # whole seconds, as "from"
    for e in window(log, start):
        at = src._parse_iso(e["t"])
        if at > now or not isinstance(e.get("id"), str):
            continue
        r = _row(e, round(at.timestamp() - t0))
        if r:
            out[r[0]].append(r[1])
    return out


def publish(log_path, out_path, now, span=PUBLIC):
    """Write the public copy of the log at `log_path` to `out_path` (temp file and rename). Returns the row count."""
    log, _ = read(log_path)
    pub = public(log, now, span)
    build.write_atomic(out_path, pub)
    return sum(len(pub[k]) for k in "caspw")
