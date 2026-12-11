"""Ground surface of the pixel station: wet, snow and frost amounts (0 to 1) that grow and fade with the weather.

Ported on 2026-12-12 from pixel_station/serve.py (design 7.4 of that project). board.py calls update() once a minute with
now.json; the 24 h history lives in state/wx_history.json. The file is small and rebuildable: a lost file starts again
at half the amount of the current weather. Stdlib only.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone


def _iso(s):
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00")).timestamp()
    except (TypeError, ValueError):
        return None


def targets(cond):
    """The amounts a cond holds at in the long run (used after a restart with no history)."""
    return {"wet": 1.0 if cond in ("rain", "sleet", "storm") else 0.0,
            "snow": 1.0 if cond == "snow" else 0.5 if cond == "sleet" else 0.0, "frost": 0.0}


def step(st, cond, t, dt_min):
    """Integrate wet, snow and frost over dt_min minutes while cond and t hold."""
    w, sn, fr = st["wet"], st["snow"], st["frost"]
    if cond in ("rain", "sleet"):
        w += dt_min / 15
    elif cond == "storm":
        w += dt_min / 5
    elif sn <= 0.3 and t is not None:
        w -= dt_min / (60 * min(2, max(0.5, (30 - t) / 20)))
    if cond == "snow":
        sn += dt_min / 180
    elif cond == "sleet":
        sn += dt_min / 360
    if t is not None and t > 0:
        sn -= dt_min / (180 / max(1, t))
    if t is not None and t <= 0 and cond != "rain" and cond is not None:
        fr += dt_min / 60
    elif t is not None and t > 1:
        fr -= dt_min / 30

    def clip(x):
        return round(min(1.0, max(0.0, x)), 4)
    return {"wet": clip(w), "snow": clip(sn), "frost": clip(fr)}


def update(path, now_json, now_ts):
    """Add (time, cond, t) to the history at `path`, integrate the amounts, keep 24 h, return the surface block."""
    w = (now_json or {}).get("weather") or {}
    wd = w.get("data") or {}
    fresh = (_iso(w.get("fetched_at")) or 0) > now_ts - 90 * 60
    cond, temp = (wd.get("cond") if fresh else None), wd.get("t")
    try:
        with open(path, encoding="utf-8") as f:
            hist = json.load(f)
    except (OSError, ValueError):
        hist = None
    if not isinstance(hist, dict) or "state" not in hist:
        hist = {"samples": [], "state": dict(targets(cond), t=now_ts)}
        for k in ("wet", "snow", "frost"):
            hist["state"][k] /= 2  # a restart with no history starts at half the value of the current cond
    st = hist["state"]
    prev = hist["samples"][-1] if hist["samples"] else [st["t"], cond, temp]
    dt_min = max(0.0, (now_ts - st["t"]) / 60)
    if dt_min > 0:
        held_cond, held_t = prev[1], prev[2]
        while dt_min > 0:  # one-minute steps, so the clamps act in time
            d = min(1.0, dt_min)
            st.update(step(st, held_cond, held_t, d))
            dt_min -= d
        st["t"] = now_ts
    if not hist["samples"] or now_ts - hist["samples"][-1][0] >= 55:
        hist["samples"].append([round(now_ts), cond, temp])
    hist["samples"] = [x for x in hist["samples"] if x[0] > now_ts - 86400]
    try:  # a failed write keeps this minute's surface (as serve.py did); the next run tries again
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(hist, f)
        os.replace(tmp, path)
    except OSError:
        pass
    at = datetime.fromtimestamp(now_ts, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {k: round(st[k], 2) for k in ("wet", "snow", "frost")} | {"at": at}
