"""Event log: one line per new fact since the last run, for a later day replay. Stdlib only.

board.py calls update() once a minute. The log lives in state/events.jsonl (never served). Each line is one JSON
object with "t" (UTC ISO, the time of the fact) and "kind":

  cargo    a collector stop dropped new data in the Yard (arrival platform Y)
  arrival  a train reached Central (arrival platform C); the same entry as board.json "arrivals"
  state    a line (or "fib") changed state
  pax      the passenger count of a public file changed (platform 1, the site)

The log itself is the memory: a fact is new when it is newer than the last line of the same kind and id
(cargo, arrival), or when its value differs from the last one (state, pax). Lines are in write order; sort by "t".

A run appends its new lines. When lines are older than RETAIN_DAYS (plus one hour of slack), when the file has more
than CAP lines, or when a line is corrupt, the run writes the whole file again with a temp file and a rename.
"""
from __future__ import annotations

import json
import os
import tempfile
from datetime import timedelta

from . import build
from . import sources as src
from .model import PLATFORM_CODE

RETAIN_DAYS = 14
CAP = 50_000  # about 3 000 lines a day x 14 days, plus room; a bug cannot grow the file past this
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
    return out


def new_only(log, cand):
    """The candidates that the log does not hold yet."""
    last = {}
    for e in log:
        k = _key(e)
        if e["kind"] in ("cargo", "arrival"):
            ts = src._parse_iso(e["t"]).timestamp()
            last[k] = max(ts, last.get(k, ts))
        else:
            last[k] = e.get("state", e.get("n"))
    out = []
    for e in cand:
        k = _key(e)
        if e["kind"] in ("cargo", "arrival"):
            ts = src._parse_iso(e["t"]).timestamp()
            if k in last and ts <= last[k] + SAME_S:
                continue
            last[k] = ts
        else:
            v = e.get("state", e.get("n"))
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


def update(path, net, inp, board, now, retain_days=RETAIN_DAYS, cap=CAP):
    """Add this run's new facts to the log at `path`. Returns the number of new lines."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    log, bad = read(path)
    cutoff = now - timedelta(days=retain_days)
    add = [e for e in new_only(log, facts(net, inp, board, now)) if src._parse_iso(e["t"]) > cutoff]
    oldest = min((src._parse_iso(e["t"]) for e in log), default=now)
    if bad or oldest < cutoff - SLACK or len(log) + len(add) > cap:
        keep = sorted((e for e in log if src._parse_iso(e["t"]) > cutoff), key=lambda e: e["t"]) + add
        _rewrite(path, keep[-cap:])
    elif add:
        with open(path, "a", encoding="utf-8") as f:  # one write of whole lines
            f.write("".join(_line(e) for e in add))
    return len(add)
