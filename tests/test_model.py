import json
import pathlib

import pytest

from board.model import load_network

ROOT = pathlib.Path(__file__).resolve().parent.parent


# station id -> (line, feed, file, section, source, sealed, wagon, job, host)
BINDINGS = {
    "F01": ("F", "weather", None, None, False, None, None, None),
    "F02": ("F", "weather", None, None, False, None, None, None),
    "F03": ("F", "air", None, None, False, None, None, None),
    "F04": ("F", "nok", None, None, False, None, None, None),
    "A01": ("A", "aurora", None, None, False, None, None, None),
    "F05": ("F", "mlb", None, None, False, None, None, None),
    "F06": ("F", "f1", None, None, False, None, None, None),
    "F07": ("F", "research", None, None, False, None, None, None),
    "F08": ("F", "cloudflare", None, None, False, None, None, None),
    "L01": ("L", None, "listening", None, False, None, None, None),
    "H01": ("H", None, "watching", None, False, None, None, None),
    "H02": ("H", None, "reading", None, False, None, None, None),
    "H02a": ("H", None, "reading", "anilist", False, None, None, None),
    "H02b": ("H", None, "reading", "book", False, None, None, None),
    "H02c": ("H", None, "reading", "audiobook", False, None, None, None),
    "H03": ("H", None, "photos", None, False, None, None, None),
    "H04": ("H", None, "top_artists", None, False, None, None, None),
    "D01": ("D", None, "holidays", None, False, None, None, None),
    "P01": ("P", None, "place", None, False, None, None, None),
    "X01": ("X1", "openalex", None, None, False, None, None, None),
    "X02": ("X2", "github", None, None, False, None, None, None),
    "J01": ("J", "budget", None, None, True, "LEDGER", None, None),
    "J02": ("J", "budget", None, None, True, "LEDGER", None, None),
    "J03": ("J", "usage", None, None, True, "TOKENS", None, None),
    "J04": ("J", "pocketid", None, None, True, "KEYRING", None, None),
    "J05": ("J", "tailscale", None, None, True, "BURROW", None, None),
    "J06": ("J", "hosthatch", None, None, True, "BOILER", None, None),
    "J07": ("J", "cronwatch", None, None, True, "NIGHTWATCH", None, None),
    "J08": ("J", "goatcounter", None, None, True, "HEADCOUNT", None, None),
    "J09": ("J", "youtube", None, None, True, "TELLY", None, None),
    "J10": ("J", None, "work", None, True, "TIMESHEET", None, None),
    "W01": ("W", None, None, None, True, "BOOKCART", "shelfmark_push", "fib"),
    "W02": ("W", None, None, None, True, "SPINE", "calibre_db_pull", "fib"),
    "W03": ("W", None, None, None, True, "SCREENING", "screen_taste", "fib"),
    "W04": ("W", None, None, None, True, "SCROLL", "multireddit", "fib"),
    "W05": ("W", None, None, None, True, "MINUTES", "wiki_weekly_report", "fib"),
    "W06": ("W", None, None, None, True, "BEACON", "cloudflare_export", "fib"),
    "W07": ("W", None, None, None, True, "METER", "usage_collect", "fib"),
    "Y01": ("Y", None, None, None, True, "MAILBAG", "abs_inbox", "oslo"),
    "Y02": ("Y", None, None, None, False, None, "hc_backfill", "oslo"),
    "Y03": ("Y", None, None, None, False, None, "dmm_imdb", "oslo"),
}


NAMES = {"display": "A line", "caption": "a caption", "board": "A LINE"}


def _real():
    return load_network(str(ROOT / "network.json"))


def test_loads_real_network():
    net = _real()
    assert set(net.lines) == {"F", "L", "H", "A", "D", "P", "X1", "X2", "J", "W", "Y"}
    assert set(net.hubs) == {"central", "yard"}
    assert set(net.termini) == {"site", "glance", "ink"}
    assert set(net.depots) == {"fib"}
    assert net.lines["L"].every_s == 300 and net.lines["L"].timer == "htb-now-listening"
    assert net.lines["X1"].cron == "17 */6 * * *"
    assert net.lines["A"].to == "yard" and net.lines["A"].train == {"from": "yard", "to": "central"}
    assert [(r.frm, r.to) for r in net.reads] == [("central", "site")]  # the trunk is a read link, not a line
    assert net.stations["H02"].kind == "transfer" and net.stations["J02"].kind == "transfer"


def test_station_bindings_exact():
    net = _real()
    assert set(net.stations) == set(BINDINGS)
    for sid, exp in BINDINGS.items():
        s = net.stations[sid]
        got = (s.line, s.feed, s.section, s.source, s.sealed, s.wagon, s.job, s.host)
        assert got == exp, sid


def test_sealed_and_bound_invariants():
    for s in _real().stations.values():
        if s.sealed:
            assert s.wagon, s.id
        assert sum(1 for v in (s.feed, s.section, s.job) if v) == 1, s.id


def test_line_path_ends_on_its_to_box():
    net = _real()
    boxes = {**net.hubs, **net.termini, **net.depots}
    assert [lid for lid, ln in net.lines.items() if ln.to is None] == ["Y"]
    for ln in net.lines.values():
        x, y = ln.path[-1]
        if ln.to is None:  # buffer stop: clear of every box by 20 px or more
            for b in boxes.values():
                assert not (b.x - 20 <= x <= b.x + b.w + 20 and b.y - 20 <= y <= b.y + b.h + 20), (ln.id, b.id)
            continue
        b = boxes[ln.to]
        inside = b.x <= x <= b.x + b.w and b.y <= y <= b.y + b.h
        edge = x in (b.x, b.x + b.w) or y in (b.y, b.y + b.h)
        assert inside and edge, ln.id


def _write(tmp_path, stations=None, lines=None):
    base_lines = [{"id": "A", "name": "A", "colour": "#000", "pattern": "solid",
                   "path": [[0, 0], [10, 10]], "to": "hub", **NAMES}]
    base_station = {"id": "A01", "name": "x", "line": "A", "x": 0, "y": 0, "feed": "f"}
    data = {"hubs": [{"id": "hub", "name": "h", "x": 0, "y": 0, "w": 1, "h": 1}],
            "termini": [], "depots": [],
            "lines": lines if lines is not None else base_lines,
            "stations": stations if stations is not None else [base_station]}
    p = tmp_path / "n.json"
    p.write_text(json.dumps(data))
    return str(p)


def test_line_may_end_at_a_buffer_stop(tmp_path):
    line = {"id": "A", "name": "A", "colour": "#000", "pattern": "solid", "path": [[20, 20], [30, 30]], "to": None, **NAMES}
    assert load_network(_write(tmp_path, lines=[line])).lines["A"].to is None
    line["path"] = [[20, 20], [1, 1]]  # ends on the hub box: it must name the hub
    with pytest.raises(ValueError, match="no end box"):
        load_network(_write(tmp_path, lines=[line]))
    line["to"] = "nowhere"
    with pytest.raises(ValueError, match="unknown end"):
        load_network(_write(tmp_path, lines=[line]))


def test_minimal_ok(tmp_path):
    net = load_network(_write(tmp_path))
    assert net.stations["A01"].label == "below"


def test_rejects_duplicate_station_id(tmp_path):
    s = {"id": "A01", "name": "x", "line": "A", "x": 0, "y": 0, "feed": "f"}
    with pytest.raises(ValueError, match="duplicate"):
        load_network(_write(tmp_path, stations=[s, dict(s)]))


def test_rejects_unknown_line_ref(tmp_path):
    s = {"id": "A01", "name": "x", "line": "ZZ", "x": 0, "y": 0, "feed": "f"}
    with pytest.raises(ValueError, match="unknown line"):
        load_network(_write(tmp_path, stations=[s]))


def test_rejects_non_octilinear_segment(tmp_path):
    ln = [{"id": "A", "name": "A", "colour": "#000", "pattern": "solid",
           "path": [[0, 0], [10, 3]], "to": "hub", **NAMES}]
    with pytest.raises(ValueError, match="octilinear"):
        load_network(_write(tmp_path, lines=ln))


def test_sealed_station_needs_wagon(tmp_path):
    s = {"id": "A01", "name": "x", "line": "A", "x": 0, "y": 0, "feed": "f", "sealed": True}
    with pytest.raises(ValueError, match="wagon"):
        load_network(_write(tmp_path, stations=[s]))


def test_station_binds_exactly_one(tmp_path):
    base = {"id": "A01", "name": "x", "line": "A", "x": 0, "y": 0}
    for extra in ({"feed": "f", "job": "j", "host": "oslo"}, {"job": "j"}, {"job": "j", "host": "mars"},
                  {"feed": "f", "host": "fib"}, {}):
        try:
            load_network(_write(tmp_path, stations=[{**base, **extra}]))
        except ValueError:
            continue
        raise AssertionError(extra)
    load_network(_write(tmp_path, stations=[{**base, "job": "j", "host": "fib"}]))


# line -> display, board, caption (owner-approved names, decision H3)
LABELS_TABLE = {
    "F": ("Feeds", "FEEDS", "weather, air, sport, news, space"),
    "L": ("Now playing", "NOW PLAYING", "every 5 min"),
    "H": ("Watching and reading", "WATCH & READ", "every hour"),
    "A": ("Northern lights", "NORTHERN LIGHTS", "every 15 min"),
    "D": ("Public holidays", "PUBLIC HOLIDAYS", "daily"),
    "P": ("Where I am", "WHERE I AM", "no fixed time"),
    "X1": ("Papers and citations", "PAPERS", "every 6 h"),
    "X2": ("Code", "CODE", "every 6 h"),
    "J": ("Private services", "PRIVATE", "sealed: name and time only"),
    "W": ("Laptop jobs", "LAPTOP JOBS", "sealed · runs on fib"),
    "Y": ("Home-only jobs", "HOME-ONLY JOBS", "data stays home"),
}

SUBTITLES = {"F01": "weather", "F02": "Trondheim weather", "F03": "air quality", "F04": "krone rate",
             "F05": "baseball", "F06": "Formula 1", "F07": "papers", "F08": "bots blocked", "L01": "last song",
             "H01": "watching", "H02a": "manga", "H02b": "books", "H02c": "audiobooks", "H03": "photos",
             "H04": "top artists", "D01": "holidays"}

# Platform lamps 1 site, 2 Glance, 3 ink, as on the A4 board.
READERS = {"L": [1], "A": [1, 2], "X1": [1, 2, 3], "F": [1, 2, 3], "X2": [1], "H": [1], "D": [1],
           "P": [1], "J": [1, 2, 3], "W": [], "Y": []}


def test_line_labels():
    net = _real()
    assert {k: (v.display, v.board, v.caption) for k, v in net.lines.items()} == LABELS_TABLE
    assert all(len(v.board) <= 16 for v in net.lines.values())


def test_station_subtitles():
    net = _real()
    assert {s.id: s.subtitle for s in net.stations.values() if s.subtitle} == SUBTITLES
    assert net.stations["P01"].name == "Based-in city"
    # owner-renamed sealed stations stay as they are
    assert [net.stations[i].name for i in ("W03", "W04", "W06", "W07", "Y01")] == [
        "Screening room", "Reddit feed", "Cloudflare config snapshot", "AI usage meter", "Audiobook sorter"]


def test_sealed_stations_have_no_subtitle():
    for s in _real().stations.values():
        if s.sealed:
            assert s.subtitle is None, s.id


def test_sealed_subtitle_is_rejected(tmp_path):
    s = {"id": "A01", "name": "x", "line": "A", "x": 0, "y": 0, "feed": "f", "sealed": True,
         "wagon": "W", "subtitle": "no"}
    with pytest.raises(ValueError, match="subtitle"):
        load_network(_write(tmp_path, stations=[s]))


def test_line_needs_labels_and_short_board_name(tmp_path):
    base = {"id": "A", "name": "A", "colour": "#000", "pattern": "solid", "path": [[0, 0], [10, 10]], "to": "hub"}
    with pytest.raises(ValueError, match="display"):
        load_network(_write(tmp_path, lines=[base]))
    with pytest.raises(ValueError, match="16"):
        load_network(_write(tmp_path, lines=[{**base, **NAMES, "board": "X" * 17}]))


def test_readers_per_line():
    net = _real()
    assert {lid: net.readers(lid) for lid in READERS} == READERS


def test_map_rhythm_is_30px():
    net = _real()
    for lid, xs in (("F", 50), ("W", 925), ("Y", 50), ("J", 285)):
        ys = sorted(s.y for s in net.stations.values() if s.line == lid and s.x == xs)
        assert {b - a for a, b in zip(ys, ys[1:])} == {30}, lid


def test_loading_and_trains_follow_the_model():
    net = _real()
    load = {lid: {st.loading for st in net.stations.values() if st.line == lid and st.to is None} for lid in net.lines}
    assert load["F"] == load["A"] == load["J"] == {"collector"}
    assert load["W"] == load["Y"] == {"job"}
    assert all(load[l] == {"direct"} for l in ("L", "H", "D", "P", "X1", "X2"))
    trains = {lid: (ln.train or {}).get("from") for lid, ln in net.lines.items()}
    assert trains == {"F": "yard", "A": "yard", "L": "stops", "H": "stops", "D": "stops", "X1": "stops",
                      "X2": "stops", "P": None, "J": None, "W": None, "Y": None}
    # wagons only where collector cargo waits in a hub for a train
    assert [lid for lid in net.lines if net.wagon_stops(lid)] == ["F", "A"]
    # data that reaches Central: every stop of a train line, P, and the J10 spur; not the yard, fib or home
    far = {st.id for st in net.stations.values() if not net.reaches_central(st)}
    assert far == {s.id for s in net.stations.values() if s.line in ("W", "Y") or (s.line == "J" and s.id != "J10")}


def test_loading_must_match_job(tmp_path):
    s = {"id": "A01", "name": "x", "line": "A", "x": 0, "y": 0, "feed": "f", "loading": "job"}
    with pytest.raises(ValueError, match="job station"):
        load_network(_write(tmp_path, stations=[s]))


FEEDS_REGISTRY = pathlib.Path.home() / "Sandbox" / "feeds" / "registry.json"


@pytest.mark.skipif(not FEEDS_REGISTRY.exists(), reason="the feeds checkout is not on this machine")
def test_reader_sets_match_feeds_registry_readers():
    from board.model import GLANCE_FEEDS, INK_FEEDS
    reg = json.loads(FEEDS_REGISTRY.read_text())["sources"]
    known = {st.feed for st in _real().stations.values() if st.feed}  # a source no station reads is UNMARKED
    for reader, got in (("glance", GLANCE_FEEDS), ("ink", INK_FEEDS)):
        want = {k for k, v in reg.items() if reader in v.get("readers", []) and k in known}
        assert got == want, reader
