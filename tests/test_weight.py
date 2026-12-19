import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
STATION_BUDGET = 71680  # gzip: index.html, station.js (with the core ducks), duck.svg (the first visit)
DUCKS_BUDGET = 12800    # gzip: ducks.json (the other station ducks, fetched after the first draw; 12,449 B on 2026-12-19)
HALL_BUDGET = 61440     # gzip: hall.html, app.js, app.css, map-wide.svg (fetched when idle)
REPLAY_BUDGET = 8192    # gzip: replay.js (fetched only when the visitor opens the replay)
FONT_BUDGET = 35000     # woff2 total, shared


def test_page_weight():
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "weight.py"), str(ROOT / "web")],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    sys.path.insert(0, str(ROOT))
    from tools.weight import measure
    views, fonts = measure(ROOT / "web")
    assert 0 < views["station"] <= STATION_BUDGET
    assert 0 < views["ducks"] <= DUCKS_BUDGET
    assert 0 < views["hall"] <= HALL_BUDGET
    assert 0 < views["replay"] <= REPLAY_BUDGET
    assert 0 < fonts <= FONT_BUDGET
