#!/usr/bin/env python3
"""now_board CLI: write www/board.json. Runs every 60 s. Always exits 0 after writing."""
import argparse
import os
import sys
import time
from datetime import datetime, timezone

from board import build, events, surface
from board.model import load_network


HERE = os.path.dirname(os.path.abspath(__file__))


def load_env(path):
    """Read KEY=VALUE lines from an untracked .env file. Values already in the
    environment win. A missing file is fine: the defaults below apply."""
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip("'\""))
    except OSError:
        pass
    if "TZ" in os.environ and hasattr(time, "tzset"):
        time.tzset()


def env_path(key, default):
    return os.path.expanduser(os.environ.get(key, default))


def warn(msg):
    print(f"board.py: {msg}", file=sys.stderr)


def main(argv=None):
    load_env(os.path.join(HERE, ".env"))
    p = argparse.ArgumentParser()
    p.add_argument("--network", default="network.json")
    p.add_argument("--feeds", default=env_path("NOW_BOARD_FEEDS", "~/feeds"))
    p.add_argument("--now-json", default=env_path("NOW_BOARD_NOW_JSON", "~/duck_now/public/now.json"))
    p.add_argument("--place", default=env_path("NOW_BOARD_PLACE", "~/duck_now/cache/place.json"))
    p.add_argument("--passengers", default=None, help="default: <feeds>/cloudflare/now_host.json")
    p.add_argument("--state", default="state/")
    p.add_argument("--out", default="www/board.json")
    p.add_argument("--events", default=None, help="default: logs/events.jsonl beside the state folder")
    a = p.parse_args(argv)
    now = datetime.now(timezone.utc)
    net = load_network(a.network)
    pax = a.passengers or os.path.join(a.feeds, "cloudflare", "now_host.json")
    try:
        inp = build.read_inputs(net, a.feeds, a.now_json, a.place, pax, now, warn)
    except Exception as e:  # never fail the run on a bad input
        warn(f"read_inputs failed: {e!r}")
        inp = build.Inputs()
    try:
        board = build.build_board(net, inp, now)
    except Exception as e:
        warn(f"build_board failed: {e!r}")
        board = build.build_board(net, build.Inputs(), now)
    try:
        board["on_time_7d"] = build.update_history(os.path.join(a.state, "history.json"), board, now)
    except Exception as e:
        warn(f"history failed: {e!r}")
    try:  # wet, snow and frost on the pixel station's ground, from 24 h of weather
        board["surface"] = surface.update(os.path.join(a.state, "wx_history.json"), inp.now_json, now.timestamp())
    except Exception as e:
        warn(f"surface failed: {e!r}")
    log = a.events or os.path.join(os.path.dirname(os.path.abspath(a.state)), "logs", "events.jsonl")
    try:  # arrivals, yard drops, state, passenger and weather changes, for the day replay
        events.update(log, net, inp, board, now)
    except Exception as e:
        warn(f"events failed: {e!r}")
    try:  # the public copy for the station scrubber: last 24 h, public fields only
        events.publish(log, os.path.join(os.path.dirname(os.path.abspath(a.out)), "events.json"), now)
    except Exception as e:
        warn(f"events.json failed: {e!r}")
    build.write_atomic(a.out, board)
    return 0


if __name__ == "__main__":
    sys.exit(main())
