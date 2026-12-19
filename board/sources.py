"""Readers for oslo state. Standard library only. No reader raises on bad input."""
import json
import os
import re
import subprocess
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo


def _load(path):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _parse_iso(s):
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except (AttributeError, ValueError):
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


STATUS_V = 1  # feeds status.json format version (owner: feeds; contract test on tests/fixtures/status.json)
STATUS_MAX_LAG_S = 180  # status.json is written every minute; older than this, every feed age is unknown


def feed_status(path, now):
    """feeds status.json -> {source: {"limit": s, "age": s|None, "ok": bool|None}}.

    The feeds project owns the freshness rule; this reads its result. A missing, bad or other-version file gives {}.
    A file older than STATUS_MAX_LAG_S keeps the source names and limits, but every age is None (state unknown).
    State "bad" (the file does not parse) gives ok False."""
    data = _load(path)
    if not isinstance(data, dict) or data.get("v") != STATUS_V or not isinstance(data.get("sources"), dict):
        return {}
    built = _parse_iso(data.get("built_at"))
    live = built is not None and (now - built).total_seconds() <= STATUS_MAX_LAG_S
    out = {}
    for name, e in data["sources"].items():
        if not isinstance(e, dict):
            continue
        at = _parse_iso(e.get("updated_at")) if live else None
        lim = e.get("max_age_s")
        out[name] = {"limit": lim if isinstance(lim, (int, float)) and not isinstance(lim, bool) else None,
                     "age": (now - at).total_seconds() if at else None,
                     "ok": False if e.get("state") == "bad" else None}
    return out


def section_info(now_json, section, source, now):
    sec = now_json.get(section) if isinstance(now_json, dict) else None
    if not isinstance(sec, dict):
        return None, None
    if section == "reading" and source:
        try:
            sec = sec["data"]["sources"][source]
        except (KeyError, TypeError):
            return None, None
        if not isinstance(sec, dict):
            return None, None
    fetched = _parse_iso(sec.get("fetched_at"))
    age = (now - fetched).total_seconds() if fetched else None
    return age, sec.get("ok")


def parse_systemctl_show(text):
    out = {}
    for line in (text or "").splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip()
    return out


_ABBR = {"UTC": 0, "GMT": 0, "CET": 1, "CEST": 2, "ICT": 7, "WIB": 7}
_TS = re.compile(r"^\w{3} (\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) (\S+)$")


def _parse_systemd_time(v):
    m = _TS.match(v or "")
    if not m:
        return None
    try:
        naive = datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S")
        tz = m.group(2)
        sm = re.fullmatch(r"([+-])(\d{2})(\d{2})?", tz)
        if sm:
            off = timedelta(hours=int(sm.group(2)), minutes=int(sm.group(3) or 0))
            if sm.group(1) == "-":
                off = -off
            return (naive - off).replace(tzinfo=timezone.utc)
        if tz in _ABBR:
            return (naive - timedelta(hours=_ABBR[tz])).replace(tzinfo=timezone.utc)
        return naive.replace(tzinfo=ZoneInfo(tz)).astimezone(timezone.utc)
    except Exception:
        return None


def timer_state(unit, run=subprocess.run):
    empty = {"last": None, "next": None, "result": None}
    base = unit.rsplit(".", 1)[0] if unit.endswith((".timer", ".service")) else unit
    env = {**os.environ, "TZ": "UTC"}
    try:
        t = run(["systemctl", "--user", "show", base + ".timer",
                 "-p", "LastTriggerUSec", "-p", "NextElapseUSecRealtime"],
                capture_output=True, text=True, timeout=5, env=env)
        r = run(["systemctl", "--user", "show", base + ".service", "-p", "Result"],
                capture_output=True, text=True, timeout=5, env=env)
        td = parse_systemctl_show(t.stdout)
        rd = parse_systemctl_show(r.stdout)
        return {
            "last": _parse_systemd_time(td.get("LastTriggerUSec")),
            "next": _parse_systemd_time(td.get("NextElapseUSecRealtime")),
            "result": rd.get("Result") or None,
        }
    except Exception:
        return empty


def _field(f, lo, hi):
    """Return the allowed values of a minute/hour field: N, *, or */N."""
    if f == "*":
        return set(range(lo, hi + 1))
    m = re.fullmatch(r"\*/(\d+)", f)
    if m and int(m.group(1)) > 0:
        return {v for v in range(lo, hi + 1) if (v - lo) % int(m.group(1)) == 0}
    if re.fullmatch(r"\d+", f) and lo <= int(f) <= hi:
        return {int(f)}
    raise ValueError(f"unsupported cron field: {f}")


def cron_last_next(expr, now):
    parts = expr.split()
    if len(parts) != 5 or any(p != "*" for p in parts[2:]):
        raise ValueError(f"unsupported cron expression: {expr}")
    minutes, hours = _field(parts[0], 0, 59), _field(parts[1], 0, 23)
    base = now.replace(second=0, microsecond=0)
    cands = []
    for d in range(-2, 3):
        day = base + timedelta(days=d)
        for h in hours:
            for m in minutes:
                cands.append(day.replace(hour=h, minute=m))
    last = max(c for c in cands if c <= now)
    nxt = min(c for c in cands if c > now)
    return last, nxt


def cron_last_next_local(expr, now, tz=None):
    """cron_last_next in the zone the cron daemon uses (tz; None = this system's local zone,
    set by TZ in .env). Returns UTC datetimes."""
    local = now.astimezone(tz) if tz is not None else now.astimezone()
    last, nxt = cron_last_next(expr, local)
    return last.astimezone(timezone.utc), nxt.astimezone(timezone.utc)


def job_status(path):
    """cron_watch status file -> {job name: {"status", "checked"}}. "checked" is the file's top
    `checked` time (UTC datetime or None), not the file mtime. Bad file gives {}."""
    data = _load(path)
    try:
        checked = _parse_iso(data.get("checked"))
        return {j["name"]: {"status": j.get("status"), "checked": checked}
                for j in data["jobs"] if isinstance(j, dict) and isinstance(j.get("name"), str)}
    except (AttributeError, KeyError, TypeError):
        return {}


def fib_online(run=subprocess.run, host=None):
    """True/False when the laptop node is on/off the tailnet, None when unknown.
    The node name comes from NOW_BOARD_LAPTOP_HOST (see .env.example)."""
    host = host or os.environ.get("NOW_BOARD_LAPTOP_HOST", "laptop")
    try:
        r = run(["tailscale", "status", "--json"], capture_output=True, text=True, timeout=5)
        for peer in json.loads(r.stdout).get("Peer", {}).values():
            if peer.get("HostName") == host:
                online = peer.get("Online")
                return online if isinstance(online, bool) else None
    except Exception:
        pass
    return None


def current_place(place_cache, now):
    default = {"city": "Bangkok", "zone": "Asia/Bangkok"}
    try:
        return _current_place(place_cache, now)
    except Exception:
        return default


def _current_place(place_cache, now):
    """Moves count in date order, each from local midnight in the zone BEFORE it
    (the rule of duck_station now.py place_at and the site's based-in.ts)."""
    zone, city = place_cache["zone"], place_cache["city"]
    ZoneInfo(zone)
    moves = []
    for mv in place_cache.get("moves", []):
        try:
            ZoneInfo(mv["zone"])
            frm = datetime.strptime(mv["from"], "%Y-%m-%d").date().isoformat()
        except Exception:
            continue
        if not mv.get("city"):
            continue
        moves.append((frm, mv))
    moves.sort(key=lambda m: m[0])
    for frm, mv in moves:
        if now.astimezone(ZoneInfo(zone)).date().isoformat() >= frm:
            zone, city = mv["zone"], mv["city"]
    return {"city": city, "zone": zone}


def central_name(city):
    return {"Bangkok": "Krung Thep Aphiwat", "Trondheim": "Trondheim S"}.get(city, f"{city} Central")


def passengers(path):
    data = _load(path)
    try:
        paths = data["paths"]
        if isinstance(paths, dict) and all(isinstance(v, int) for v in paths.values()):
            return dict(paths)
    except (TypeError, KeyError):
        pass
    return None
