"""Board builder: turns the network plus pre-read inputs into board.json. Stdlib only.

build_board is pure (no I/O). read_inputs does all the reading.
"""
import json
import math
import os
import tempfile
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from . import sources as src
from .model import Network

RANK = {"fresh": 0, "unknown": 1, "stale": 2, "maintenance": 3, "late": 4, "closed": 5}
DEFAULT_SECTION_EVERY_S = 3600  # section stations on lines with no timer (P, J)
FIB_STALE_S = 2 * 3600  # fib.json older than this while fib is online: stale
FIB_CLOSED_NIGHT = "Services from the laptop are suspended for the night. Replacement buses are not available."
FIB_CLOSED_DAY = "Services from the laptop are suspended. Replacement buses are not available."
S_LIMIT_S = 600  # now.json overall age limit for line S
HISTORY_DAYS = 7
ARRIVALS_MAX = 10  # newest arrival events in board.json
OUTPUT_FEEDS = ("openalex.json", "github.json")
DEFAULT_PLACE = {"city": "Bangkok", "zone": "Asia/Bangkok"}


@dataclass
class Inputs:
    now_json: dict | None = None
    timers: dict = field(default_factory=dict)  # line id -> {"last","next","result"}
    crons: dict = field(default_factory=dict)  # line id -> (last, next)
    feed_ages: dict = field(default_factory=dict)  # station id -> age_s | None
    registry: dict = field(default_factory=dict)  # feed -> {"limit": s, "age": s|None}
    place: dict = field(default_factory=lambda: dict(DEFAULT_PLACE))
    fib: bool | None = None
    passengers: dict | None = None  # "/now.json" -> count
    files: dict = field(default_factory=dict)  # output id -> {"bytes", "age_s"}
    jobs: dict = field(default_factory=dict)  # "fib"/"oslo" -> {job: {"status", "checked"}}


def state_for(age_s, limit_s, ok):
    if ok is False:
        return "late"
    if age_s is None or limit_s is None:
        return "unknown"
    if age_s <= limit_s:
        return "fresh"
    if age_s < 2 * limit_s:
        return "stale"
    return "late"


def _iso(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if dt else None


def _worst(states):
    return max(states, key=RANK.__getitem__) if states else "unknown"


def _get(d, *keys):
    for k in keys:
        if not isinstance(d, dict) or k not in d:
            return None
        d = d[k]
    return d


def _int_or_none(v):
    return v if isinstance(v, int) and not isinstance(v, bool) else None


def _notes(now_json, zone, now):
    """Short public notes from now.json only. Any missing key gives no note."""
    out = {}
    try:
        t, cond = _get(now_json, "weather", "data", "t"), _get(now_json, "weather", "data", "cond")
        if t is not None and cond:
            out["F01"] = f"{t}° {cond}"
    except Exception:
        pass
    aqi = _get(now_json, "air", "data", zone, "aqi")
    if aqi is not None:
        out["F03"] = f"AQI {aqi}"
    track, artist = _get(now_json, "listening", "data", "track"), _get(now_json, "listening", "data", "artist")
    if track and artist:
        out["L01"] = f"{track} – {artist}"
    items = _get(now_json, "holidays", "data", "data")
    if isinstance(items, list):
        try:
            today = now.astimezone(ZoneInfo(zone)).date().isoformat()
        except Exception:
            today = now.date().isoformat()
        nxt = sorted((i for i in items if isinstance(i, dict) and i.get("name")
                      and str(i.get("date", "")) >= today), key=lambda i: i["date"])
        if nxt:
            out["D01"] = nxt[0]["name"]
    return out


def _station_age_state(net, st, inp, now):
    line = net.lines[st.line]
    if st.feed:
        age = inp.feed_ages.get(st.id)
        if age is None and not st.file:
            age = _get(inp.registry, st.feed, "age")
        return age, state_for(age, _get(inp.registry, st.feed, "limit"), None)
    if st.section:
        age, ok = src.section_info(inp.now_json, st.section, st.source, now)
        limit = 2 * (line.every_s or DEFAULT_SECTION_EVERY_S)
        return age, state_for(age, limit, ok)
    if st.job:
        return _job_age_state(st, inp, now)
    return None, "unknown"


def _job_age_state(st, inp, now):
    """Job station: age from the status file's `checked`, state from the job status and fib."""
    job = (inp.jobs.get(st.host) or {}).get(st.job) if isinstance(inp.jobs, dict) else None
    job = job if isinstance(job, dict) else None
    checked = job.get("checked") if job else None
    age = (now - checked).total_seconds() if checked else None
    ok = job is not None and job.get("status") == "ok"
    if st.host == "fib":
        if inp.fib is False:
            return age, "closed"
        if inp.fib is None or job is None:
            return age, "unknown"
        if not ok:
            return age, "maintenance"
        return age, "stale" if age is None or age > FIB_STALE_S else "fresh"
    if job is None:
        return None, "unknown"
    if not ok:
        return age, "late"
    return age, "stale" if age is None or age > FIB_STALE_S else "fresh"


def _run(net, ln, inp, at) -> int:
    """Which run of the line brought a stop's data in.

    A timer line runs every `every_s`, in step with its last run. Any other line runs as often as
    its most frequent stop (the stop next to the hub, `refresh_s`). Stops that one run picks up
    arrive as one train.
    """
    every = ln.every_s or min((st.refresh_s for st in net.stations.values()
                               if st.line == ln.id and st.refresh_s), default=3600)
    last = (inp.timers.get(ln.id) or {}).get("last") if ln.timer else None
    phase = last.timestamp() if last else 0.0
    return math.floor((at.timestamp() - phase) / every)


def _line_entry(net, ln, inp, now, station_states, now_age):
    last = nxt = None
    train = None
    if ln.timer:
        t = inp.timers.get(ln.id) or {}
        last, nxt, result = t.get("last"), t.get("next"), t.get("result")
        if last is None:
            state = "unknown"
        else:
            age = (now - last).total_seconds()
            if result not in (None, "success") or age > 2 * ln.every_s:
                state = "late"
            elif age > 1.5 * ln.every_s:
                state = "stale"
            else:
                state = "fresh"
            train = min(1.0, max(0.0, age / ln.every_s))
    elif ln.cron:
        last, nxt = inp.crons.get(ln.id) or (None, None)
        state = _worst(station_states)
        if last and nxt and nxt > last:
            train = min(1.0, max(0.0, (now - last).total_seconds() / (nxt - last).total_seconds()))
    elif ln.id == "S":
        state = state_for(now_age, S_LIMIT_S, None)
    else:
        state = _worst(station_states)
    if ln.id == "W" and inp.fib is False:
        state = "closed"
    return {"id": ln.id, "every_s": ln.every_s, "last_run": _iso(last), "next_run": _iso(nxt),
            "state": state, "train": None if train is None else round(train, 3)}


def _ticker(net, entries, zone, now, fib_closed=False):
    try:
        tz = ZoneInfo(zone)
    except Exception:
        tz = timezone.utc
    out = []
    for e in entries:
        if e["state"] != "late":
            continue
        ref = src._parse_iso(e["last_run"]) or src._parse_iso(e["next_run"]) or now
        hhmm = ref.astimezone(tz).strftime("%H:%M")
        name = net.lines[e["id"]].name
        why = " due to solar weather" if e["id"] == "A" else ""
        out.append(f"The {hhmm} {name} service is delayed{why}. We apologise for the inconvenience.")
    if any(e["id"] in ("F", "L") and (e["train"] or 0) > 0.9 for e in entries):
        out.append("Passengers for htunteza.com: the now.json train is boarding.")
    if fib_closed:
        h = now.astimezone(tz).hour
        out.append(FIB_CLOSED_NIGHT if h >= 19 or h < 7 else FIB_CLOSED_DAY)
    out.append("A sealed wagon has arrived. There is nothing to see here.")
    return out


def unmarked(net, registry):
    """(UNMARKED-n label, registry key) for registry sources that no station reads, in key order.
    board.json shows only the label; the key goes to stderr (private)."""
    known = {st.feed for st in net.stations.values() if st.feed}
    return [(f"UNMARKED-{i}", f) for i, f in enumerate(sorted(f for f in registry if f not in known), 1)]


def build_board(net: Network, inp: Inputs, now) -> dict:
    place = inp.place if isinstance(inp.place, dict) and inp.place.get("zone") else DEFAULT_PLACE
    zone, city = place["zone"], place.get("city", "")
    now_json = inp.now_json if isinstance(inp.now_json, dict) else None
    inp.now_json = now_json
    updated = src._parse_iso(_get(now_json, "updated_at"))
    now_age = (now - updated).total_seconds() if updated else None
    notes = _notes(now_json, zone, now)

    stations, sealed, per_line, ages = [], [], {}, {}
    events, fib_ev, trains = [], {}, {}
    for st in net.stations.values():
        age, state = _station_age_state(net, st, inp, now)
        per_line.setdefault(st.line, []).append(state)
        ages[st.id] = age
        if age is not None and age >= 0 and not (st.host == "fib" and inp.fib is False):
            at = now - timedelta(seconds=age)
            if st.host == "fib":  # one push from fib = one arrival, whatever the job count
                if st.line not in fib_ev or at > fib_ev[st.line]["_at"]:
                    fib_ev[st.line] = {"_at": at, "line": st.line, "origin": "fib", "sealed": True}
            else:
                ln = net.lines[st.line]
                key = (st.line, st.to, _run(net, ln, inp, at))
                trains.setdefault(key, []).append((st, at))
        if st.sealed:
            sealed.append({"station": st.name, "wagon": st.wagon,
                           "age_s": None if age is None else round(age), "state": state})
            continue
        e = {"id": st.id, "age_s": None if age is None else round(age), "state": state}
        if st.id in notes:
            e["note"] = notes[st.id]
        stations.append(e)

    for label, feed in unmarked(net, inp.registry):
        r = inp.registry[feed] if isinstance(inp.registry[feed], dict) else {}
        age = r.get("age")
        sealed.append({"station": label, "wagon": label,
                       "age_s": None if age is None else round(age),
                       "state": state_for(age, r.get("limit"), None)})

    lines = [_line_entry(net, ln, inp, now, per_line.get(ln.id, []), now_age)
             for ln in net.lines.values()]

    for e in lines:  # wagons with new cargo: data that reached the yard after the last train left
        stops = net.wagon_stops(e["id"])
        last = src._parse_iso(e["last_run"]) if e["last_run"] else None
        if stops and last:
            gone = (now - last).total_seconds()
            e["loaded"] = [st.id for st in stops if ages[st.id] is not None and 0 <= ages[st.id] < gone]

    freight = sorted((st for st in net.stations.values() if st.sealed), key=lambda st: st.id)
    for e in lines:
        if e["id"] == "J" and freight:
            e["wagon"] = freight[now.minute % len(freight)].wagon

    outputs = []
    secs = [v for v in (now_json or {}).values() if isinstance(v, dict) and "ok" in v]
    pax = {k: v for k, v in (inp.passengers or {}).items()
           if isinstance(k, str) and isinstance(v, int) and not isinstance(v, bool)}
    for oid in ("now.json", *OUTPUT_FEEDS):
        f = inp.files.get(oid)
        if not f:
            continue
        age = now_age if (oid == "now.json" and now_age is not None) else f.get("age_s")
        o = {"id": oid, "bytes": f.get("bytes"), "age_s": None if age is None else round(age)}
        if oid == "now.json":
            o["sections_ok"] = sum(1 for v in secs if v.get("ok") is True)
            o["sections"] = len(secs)
        if "/" + oid in pax:
            o["passengers"] = pax["/" + oid]
        outputs.append(o)

    for stops in trains.values():  # one train per run: named after the furthest stop it called at
        far = stops[-1][0]  # network.json lists a line hub-nearest first
        ev = {"_at": max(at for _, at in stops), "line": far.line, "origin": far.name, "stops": len(stops)}
        if far.sealed:
            ev["sealed"] = True
        events.append(ev)
    events += fib_ev.values()
    events.sort(key=lambda e: e["_at"], reverse=True)  # stable: network order breaks ties
    arrivals = [{"at": _iso(e.pop("_at")), **e} for e in events[:ARRIVALS_MAX]]

    return {
        "version": 1,
        "generated_at": _iso(now),
        "central": {"name": src.central_name(city), "zone": zone, "city": city},
        "lines": lines,
        "stations": stations,
        "sealed": sealed,
        "outputs": outputs,
        "passengers_today": sum(pax.values()) if pax else None,
        "bots_week": _int_or_none(_get(now_json, "bots", "data", "week")),
        "on_time_7d": None,
        "fib": {True: "open", False: "closed"}.get(inp.fib, "unknown"),
        "arrivals": arrivals,
        "ticker": _ticker(net, lines, zone, now, inp.fib is False),
        "lines_running": f"{sum(1 for e in lines if e['state'] != 'late')}/{len(lines)}",
    }


def update_history(path, board, now):
    try:
        with open(path) as f:
            hist = json.load(f)
        if not isinstance(hist, list):
            hist = []
    except (OSError, ValueError):
        hist = []
    cutoff = now - timedelta(days=HISTORY_DAYS)
    hist = [h for h in hist if isinstance(h, dict) and (src._parse_iso(h.get("t")) or now) > cutoff]
    lines = board.get("lines", [])
    hist.append({"t": _iso(now), "late_lines": sum(1 for e in lines if e["state"] == "late"),
                 "lines": len(lines)})
    write_atomic(path, hist)
    shares = [1 - h["late_lines"] / h["lines"] for h in hist
              if isinstance(h.get("lines"), int) and h["lines"] > 0 and isinstance(h.get("late_lines"), int)]
    return round(sum(shares) / len(shares), 3) if shares else 1.0


def write_atomic(path, data):
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".tmp-")
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
        os.chmod(tmp, 0o644)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _load(path):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def read_inputs(net, feeds, now_json_path, place_path, registry_path, passengers_path, now, warn=lambda m: None):
    """All I/O. Every reader failure becomes a warning and an empty value."""
    inp = Inputs()
    inp.now_json = _load(now_json_path)
    if inp.now_json is None:
        warn(f"now.json unreadable: {now_json_path}")
    reg = _load(registry_path)
    reg = reg.get("sources", {}) if isinstance(reg, dict) else {}
    if not reg:
        warn(f"registry unreadable or empty: {registry_path}")
    limits = src.registry_limits(registry_path)

    def first_file(feed):
        try:
            return reg[feed]["files"][0]
        except (KeyError, IndexError, TypeError):
            return None

    for feed, lim in limits.items():
        rel = first_file(feed)
        inp.registry[feed] = {"limit": lim, "age": src.feed_age(feeds, rel, now) if rel else None}
    for st in net.stations.values():
        if st.feed and st.file:
            inp.feed_ages[st.id] = src.feed_age(feeds, st.file, now)
    for label, feed in unmarked(net, inp.registry):
        warn(f"unknown registry source {feed!r} shown as {label}; add it to network.json")
    for ln in net.lines.values():
        if ln.timer:
            inp.timers[ln.id] = src.timer_state(ln.timer)
        elif ln.cron:
            try:
                inp.crons[ln.id] = src.cron_last_next_local(ln.cron, now)  # cron runs in local time
            except ValueError as e:
                warn(f"line {ln.id}: {e}")
    place = _load(place_path)
    if place is None:
        warn(f"place cache unreadable: {place_path}")
    inp.place = src.current_place(place, now)
    inp.jobs = {"oslo": src.job_status(os.path.join(feeds, "cronwatch", "status.json")),
                "fib": src.job_status(os.path.join(feeds, "cronwatch", "fib.json"))}
    inp.fib = src.fib_online()
    inp.passengers = src.passengers(passengers_path)
    try:
        inp.files["now.json"] = {"bytes": os.stat(now_json_path).st_size,
                                 "age_s": now.timestamp() - os.stat(now_json_path).st_mtime}
    except OSError:
        pass
    pub = os.path.dirname(os.path.abspath(now_json_path))
    for oid in OUTPUT_FEEDS:
        try:
            s = os.stat(os.path.join(pub, oid))
            inp.files[oid] = {"bytes": s.st_size, "age_s": now.timestamp() - s.st_mtime}
        except OSError:
            pass
    return inp
