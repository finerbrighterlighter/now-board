#!/usr/bin/env python3
"""Keep the station ducks in step with the duck mascot kit (stamp/1, see tools/STAMP.md).

    sync_ducks.py check   report whether a duck this project uses changed in the kit (exit 1 if so)
    sync_ducks.py sync    trim the ducks from the kit, write the bundles web/ducks-core.json and web/ducks.json
                          and the header ducks web/ducks/<name>.svg, then the lock

The kit stamp covers all its variants. The station uses only the ones listed in station/ducks.json
("core", "used" and "header"), so `check` says "behind" only when one of those changed, was removed, or a
written file differs from the trimmed kit file. Each duck is trimmed with tools/make_duck.py: no shadow
(the scene draws its own) and whole coordinates at 1/k size. A bundle duck keeps the full square box,
so the feet stay where the scene expects them. The core bundle (porters and tile cargo) goes inside
web/station.js at build (gen/gen_map.py), so the first draw needs no fetch; station.js fetches the
other bundle, web/ducks.json, after the first draw. A header duck keeps the tight box (the header shows it);
station.js puts the full box back when it draws one in the scene, so both renders use the same paths.
Copied from pixel_station/tools/sync_ducks.py (2026-12-12) and changed to trim and bundle.
Standard library only.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import make_duck  # noqa: E402
import stamp  # noqa: E402  (the stamp/1 tool, a copy kept identical across repos)

CONF = ROOT / "station" / "ducks.json"
BUNDLE = ROOT / "web" / "ducks.json"
CORE = ROOT / "web" / "ducks-core.json"  # not served: the build puts it inside web/station.js
LOCK = ROOT / "stamps" / "duck-mascot.json"
HEADER = ROOT / "web" / "ducks"
KIT_BOX = 512  # the kit draws every duck in a 512 x 512 box


def conf() -> dict:
    return json.loads(CONF.read_text())


def trimmed(c: dict, name: str, tight: bool = False) -> str:
    k = int(c.get("k", 2))
    src = (Path(c["svg_dir"]).expanduser() / f"{name}.svg").read_text()
    return make_duck.trim(src, "shadow", k, None if tight else (0, 0, KIT_BOX // k, KIT_BOX // k))


def header_file(name: str) -> str:
    p = HEADER / f"{name}.svg"
    return p.read_text() if p.exists() else ""


def bundle(path: Path = BUNDLE) -> dict:
    return json.loads(path.read_text()) if path.exists() else {}


def write_bundle(path: Path, out: dict) -> None:
    path.write_text(json.dumps(out, separators=(",", ":")) + "\n")


def check() -> int:
    c = conf()
    src = Path(c["stamp"]).expanduser()
    if not src.exists():
        print(f"duck-mascot: skipped ({c['stamp']} is not on this machine)")
        return 0
    if not LOCK.exists():
        print("duck-mascot: no lock yet; run: tools/sync_ducks.py sync")
        return 1
    lock, cur, have, core = json.loads(LOCK.read_text()), stamp.read_stamp(src), bundle(), bundle(CORE)
    svg = Path(c["svg_dir"]).expanduser()
    problems = []
    for name in c["core"] + c["used"] + c["header"]:
        old, new = lock["items"].get(name), cur["items"].get(name)
        if new is None:
            problems.append(f"{name}: removed from the kit")
        elif old != new:
            problems.append(f"{name}: replaced in the kit ({old} -> {new})")
        if not (svg / f"{name}.svg").exists():
            continue
        if name in c["core"] and core.get(name) != trimmed(c, name):
            problems.append(f"{name}: web/ducks-core.json differs from the trimmed kit file")
        if name in c["used"] and have.get(name) != trimmed(c, name):
            problems.append(f"{name}: web/ducks.json differs from the trimmed kit file")
        if name in c["header"] and header_file(name) != trimmed(c, name, tight=True):
            problems.append(f"{name}: web/ducks/{name}.svg differs from the trimmed kit file")
    extra = sorted(set(have) - set(c["used"]))
    problems += [f"{name}: in web/ducks.json but not used" for name in extra]
    problems += [f"{name}: in web/ducks-core.json but not core" for name in sorted(set(core) - set(c["core"]))]
    if problems:
        print(f"duck-mascot: behind for {len(problems)} item(s); run: tools/sync_ducks.py sync")
        for p in sorted(set(problems)):
            print(f"  {p}")
        return 1
    other = "" if lock["hash"] == cur["hash"] else f" (the kit moved {lock['hash']} -> {cur['hash']}, but no used duck changed)"
    print(f"duck-mascot: in sync, {len(c['core'])} core, {len(c['used'])} bundle and {len(c['header'])} header ducks{other}")
    return 0


def sync() -> int:
    c = conf()
    write_bundle(CORE, {name: trimmed(c, name) for name in c["core"]})
    out = {name: trimmed(c, name) for name in c["used"]}
    write_bundle(BUNDLE, out)
    for name in c["header"]:
        (HEADER / f"{name}.svg").write_text(trimmed(c, name, tight=True))
    lock = stamp.sync(Path(c["stamp"]).expanduser(), LOCK.parent)
    print(f"trimmed {len(c['core'])} ducks into {CORE.relative_to(ROOT)}, {len(out)} into {BUNDLE.relative_to(ROOT)} and {len(c['header'])} into web/ducks/; lock {lock.relative_to(ROOT)}")
    print("next: python3 gen/gen_map.py (web/station.js holds the core bundle and the hash of web/ducks.json)")
    return 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd not in ("check", "sync"):
        print(__doc__)
        sys.exit(2)
    sys.exit(check() if cmd == "check" else sync())
