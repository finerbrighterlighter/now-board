#!/usr/bin/env python3
"""Page weight check: tools/weight.py web/

The page has two views and one late bundle. Each total is the gzip size of the files it downloads:
  station  index.html, station.js, duck.svg              (the front page, on the first visit; station.js holds the core ducks)
  ducks    ducks.json                                    (the other station ducks, fetched after the first draw)
  hall     hall.html, app.js, app.css, map-wide.svg       (the departure hall, fetched when the browser is idle)
  replay   replay.js                                     (the replay; fetched only when the visitor opens it, with events.json)
The font total is the plain size of every woff2 file (both views share the two fonts). Templates do not count.
Exit code 1 when a total is over its budget, or a view file is missing. Stdlib only.
"""
import gzip
import pathlib
import sys

VIEWS = {
    "station": (["index.html", "station.js", "duck.svg"], 71680),
    "ducks": (["ducks.json"], 12800),
    "hall": (["hall.html", "app.js", "app.css", "map-wide.svg"], 61440),
    "replay": (["replay.js"], 8192),
}
FONT_BUDGET = 35000


def measure(root, report=None):
    """Return ({view: gzip bytes}, font bytes) for the tree at `root`. A missing view file raises FileNotFoundError."""
    root = pathlib.Path(root)
    views = {}
    for view, (names, _) in VIEWS.items():
        total = 0
        for name in names:
            n = len(gzip.compress((root / name).read_bytes(), 9))
            total += n
            if report:
                report(f"{n:>7}  {view:<8} {name}")
        views[view] = total
    fonts = sum(p.stat().st_size for p in sorted(root.rglob("*.woff2")))
    return views, fonts


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    root = pathlib.Path(argv[0] if argv else "web")
    try:
        views, fonts = measure(root, print)
    except FileNotFoundError as e:
        print(f"missing: {e.filename}")
        return 1
    ok = fonts <= FONT_BUDGET
    for view, total in views.items():
        print(f"{view:<8} gzip {total} / {VIEWS[view][1]}")
        ok = ok and total <= VIEWS[view][1]
    print(f"fonts    {fonts} / {FONT_BUDGET}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
