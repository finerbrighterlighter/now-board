import json
import os
import stat
from datetime import timedelta
from pathlib import Path

from board import build as b
from board import events as ev
from tests.test_build import NET, NOW, full_inputs


def run(path, now=NOW, inp=None, **kw):
    inp = inp or full_inputs()
    board = b.build_board(NET, inp, now)
    return ev.update(str(path), NET, inp, board, now, **kw)


def lines(path):
    return [json.loads(x) for x in Path(path).read_text().splitlines()]


def test_append_kinds_and_shape(tmp_path):
    p = tmp_path / "st" / "events.jsonl"
    assert run(p) > 0
    got = lines(p)
    kinds = {e["kind"] for e in got}
    assert {"arrival", "state", "pax"} <= kinds
    for e in got:
        assert b.src._parse_iso(e["t"]) and e["id"]
    arr = [e for e in got if e["kind"] == "arrival"]
    assert all(e["platform"] == "C" and isinstance(e["stops"], int) for e in arr)
    assert {"t": "2026-12-08T09:00:00Z", "kind": "pax", "id": "now.json", "platform": "1", "n": 12} in got
    assert {"t": "2026-12-08T09:00:00Z", "kind": "state", "id": "fib", "state": "closed"} in got
    assert [e["t"] for e in got] == sorted(e["t"] for e in got)
    assert "newthing" not in Path(p).read_text()  # registry keys stay private


def test_yard_cargo_uses_the_wagon_name_for_sealed_stops(tmp_path):
    inp = full_inputs()
    inp.registry["mlb"] = {"limit": 7200, "age": 120.0}
    inp.registry["usage"]["age"] = 60.0
    p = tmp_path / "events.jsonl"
    run(p, inp=inp)
    cargo = {e["id"]: e for e in lines(p) if e["kind"] == "cargo"}
    assert cargo["F05"]["platform"] == "Y" and cargo["F05"]["t"] == "2026-12-08T08:58:00Z"
    j = cargo["J03"]
    assert j["sealed"] is True and j["name"] == NET.stations["J03"].wagon
    assert not any(e["kind"] == "cargo" and e["id"].startswith(("W", "Y", "L", "H")) for e in lines(p))


def test_dedupe_across_runs(tmp_path):
    p = tmp_path / "events.jsonl"
    run(p)
    n = len(lines(p))
    # one minute later: the same data is one minute older; nothing is new
    inp = full_inputs()
    inp.now_json["updated_at"] = "2026-12-08T08:59:00Z"
    later = NOW + timedelta(seconds=60.4)
    for k in inp.registry:
        inp.registry[k]["age"] += 60.4
    inp.files = {k: dict(v, age_s=v["age_s"] + 60.4) for k, v in inp.files.items()}
    inp.timers["F"]["next"] = later + timedelta(seconds=540)
    assert run(p, now=later, inp=inp) == 0
    assert len(lines(p)) == n
    # a passenger count change and a state change are new
    inp.passengers = {"/now.json": 13, "/openalex.json": 3}
    inp.fib = True
    assert run(p, now=later, inp=inp) >= 2
    new = lines(p)[n:]
    assert any(e["kind"] == "pax" and e["id"] == "now.json" and e["n"] == 13 for e in new)
    assert any(e["kind"] == "state" and e["id"] == "fib" and e["state"] != "closed" for e in new)


def test_retention_cut_25_hours(tmp_path):
    p = tmp_path / "events.jsonl"
    old = (NOW - timedelta(hours=27)).strftime("%Y-%m-%dT%H:%M:%SZ")
    keep = (NOW - timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M:%SZ")
    p.write_text(json.dumps({"t": old, "kind": "state", "id": "Z", "state": "late"}) + "\n"
                 + json.dumps({"t": old, "kind": "cargo", "id": "F05"}) + "\n"
                 + json.dumps({"t": keep, "kind": "state", "id": "Z", "state": "fresh"}) + "\n")
    run(p)
    got = lines(p)
    assert not any(e["kind"] == "cargo" and e["t"] == old for e in got)  # a time fact past the cut goes
    assert {"t": old, "kind": "state", "id": "Z", "state": "late"} in got  # the state at the window start stays
    assert keep in {e["t"] for e in got}
    assert all(b.src._parse_iso(e["t"]) > NOW - timedelta(hours=25) for e in got if e["kind"] in ev.TIMED)


def test_cap(tmp_path):
    p = tmp_path / "events.jsonl"
    t = (NOW - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    p.write_text("".join(json.dumps({"t": t, "kind": "pax", "id": f"x{i}", "n": i}) + "\n" for i in range(100)))
    added = run(p, cap=50)
    got = lines(p)
    assert len(got) == 50
    assert sum(1 for e in got if not e["id"].startswith("x")) == min(added, 50)  # the new lines stay


def test_atomic_rewrite_leaves_no_temp_and_mode_644(tmp_path):
    p = tmp_path / "events.jsonl"
    p.write_text("not json\n")
    run(p)
    assert [x.name for x in tmp_path.iterdir()] == ["events.jsonl"]
    assert stat.S_IMODE(os.stat(p).st_mode) == 0o644


def test_failed_rewrite_keeps_the_old_file(tmp_path, monkeypatch):
    p = tmp_path / "events.jsonl"
    p.write_text("{broken\n")

    def boom(*a):
        raise OSError("disk full")
    monkeypatch.setattr(ev.os, "replace", boom)
    try:
        run(p)
    except OSError:
        pass
    assert p.read_text() == "{broken\n"
    assert [x.name for x in tmp_path.iterdir()] == ["events.jsonl"]


def test_corrupt_line_skipped_and_dropped(tmp_path):
    p = tmp_path / "events.jsonl"
    t = (NOW - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    good = json.dumps({"t": t, "kind": "pax", "id": "now.json", "platform": "1", "n": 12})
    p.write_text(good + "\n{\"t\": \"2026-12-08T0\n[1,2]\n" + json.dumps({"kind": "x"}) + "\n")
    log, bad = ev.read(str(p))
    assert len(log) == 1 and bad == 3
    run(p)
    got = lines(p)
    assert got[0] == json.loads(good)
    assert not any(e["kind"] == "pax" and e["id"] == "now.json" and e["t"] != t for e in got)  # 12 is not new


def test_cli_writes_events_and_survives_a_bad_state_dir(tmp_path):
    import importlib.util
    from tests.test_build import ROOT
    spec = importlib.util.spec_from_file_location("cli", ROOT / "board.py")
    cli = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cli)
    args = ["--network", str(ROOT / "network.json"), "--feeds", str(tmp_path / "feeds"),
            "--now-json", str(tmp_path / "none.json"), "--place", str(tmp_path / "none2.json"),
            "--out", str(tmp_path / "out" / "board.json")]
    assert cli.main(args + ["--state", str(tmp_path / "st")]) == 0
    assert any(e["kind"] == "state" for e in lines(tmp_path / "logs" / "events.jsonl"))  # beside st/
    assert not (tmp_path / "st" / "events.jsonl").exists()
    (tmp_path / "blocked").write_text("a file, not a folder")
    assert cli.main(args + ["--state", str(tmp_path / "st"), "--events", str(tmp_path / "blocked" / "e.jsonl")]) == 0  # warns, board.json still written
    assert (tmp_path / "out" / "board.json").exists()


def test_window_keeps_the_last_value_line_before_the_cut(tmp_path):
    p = tmp_path / "events.jsonl"
    t0, t1 = "2026-12-07T05:00:00Z", "2026-12-07T06:00:00Z"  # 28 h and 27 h before NOW
    rows = [{"t": t0, "kind": "wx", "id": "central", "cond": "rain"},
            {"t": t1, "kind": "wx", "id": "central", "cond": "snow"},
            {"t": t1, "kind": "pax", "id": "old.json", "n": 1}]
    p.write_text("".join(json.dumps(r) + "\n" for r in rows))
    run(p)
    got = lines(p)
    assert rows[0] not in got and rows[1] in got and rows[2] in got  # one anchor per value fact
    size = p.stat().st_size
    run(p)  # the anchors alone do not make a rewrite; nothing is new
    assert p.stat().st_size == size


def test_wx_follows_station_js_and_logs_only_changes(tmp_path):
    inp = full_inputs()
    inp.now_json["weather"]["data"].update(t=30.6, wind=4.4, cond="drizzle")
    inp.now_json["place"] = {"data": {"zone": "Asia/Bangkok"}}
    inp.now_json["air"]["data"]["Asia/Bangkok"]["band"] = "moderate"
    board = b.build_board(NET, inp, NOW)
    board["surface"] = {"wet": 0.46, "snow": 0, "frost": 0.04}
    assert ev.wx(inp.now_json, board, NOW) == {"cond": "cloudy", "temp": 31, "wind": 4, "band": "moderate",
                                                "wet": 0.5, "snow": 0.0, "frost": 0.0}
    old = NOW + timedelta(hours=2)  # weather 2 h old: unknown; air 2 h old: still shown
    assert ev.wx(inp.now_json, board, old)["cond"] == "unknown" and ev.wx(inp.now_json, board, old)["temp"] is None
    assert ev.wx(None, {}, NOW) == {"cond": "unknown", "temp": None, "wind": 0, "band": None,
                                     "wet": 0.0, "snow": 0.0, "frost": 0.0}
    p = tmp_path / "events.jsonl"
    run(p, inp=inp)
    n = sum(1 for e in lines(p) if e["kind"] == "wx")
    run(p, inp=inp)
    assert sum(1 for e in lines(p) if e["kind"] == "wx") == n == 1
    inp.now_json["weather"]["data"]["t"] = 33
    run(p, inp=inp)
    assert [e["temp"] for e in lines(p) if e["kind"] == "wx"] == [31, 33]


# The public copy (www/events.json): last 24 h, value lines at the window start, public fields only.

def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def test_public_copy_window_and_value_lines():
    log = [{"t": iso(NOW - timedelta(hours=26)), "kind": "wx", "id": "central", "cond": "rain", "temp": 20},
           {"t": iso(NOW - timedelta(hours=25)), "kind": "wx", "id": "central", "cond": "snow", "temp": -1},
           {"t": iso(NOW - timedelta(hours=25)), "kind": "state", "id": "F", "state": "late"},
           {"t": iso(NOW - timedelta(hours=24, seconds=1)), "kind": "cargo", "id": "F05", "line": "F", "name": "Old"},
           {"t": iso(NOW - timedelta(hours=2)), "kind": "cargo", "id": "J03", "line": "J", "name": "TOKENS", "sealed": True},
           {"t": iso(NOW - timedelta(hours=1)), "kind": "arrival", "id": "F", "name": "MET Norway", "platform": "C", "stops": 3},
           {"t": iso(NOW - timedelta(minutes=5)), "kind": "pax", "id": "now.json", "platform": "1", "n": 12},
           {"t": iso(NOW + timedelta(minutes=5)), "kind": "pax", "id": "now.json", "n": 99}]  # future: not shown
    pub = ev.public(log, NOW)
    assert pub["from"] == "2026-12-07T09:00:00Z" and pub["to"] == "2026-12-08T09:00:00Z"
    assert pub["w"] == [[-3600, "snow", -1, 0, None, 0, 0, 0]]  # the last weather before the window only
    assert pub["s"] == [[-3600, "F", "late"]]
    assert pub["c"] == [[22 * 3600, "J03", "J", "TOKENS", 1]]  # the old time fact is gone
    assert pub["a"] == [[23 * 3600, "F", "MET Norway", 3, 0]]
    assert pub["p"] == [[24 * 3600 - 300, "now.json", 12]]


def test_public_copy_has_no_private_fields(tmp_path):
    t = iso(NOW - timedelta(hours=1))
    log = [{"t": t, "kind": "cargo", "id": "F05", "line": "F", "name": "x" * 90, "platform": "Y",
            "path": "/home/someone/feeds/a.json", "url": "https://secret.example", "error": "Traceback boom"},
           {"t": t, "kind": "state", "id": "F", "state": "late", "host": "oslo.tailnet", "note": "ssh failed"},
           {"t": t, "kind": "debug", "id": "x", "msg": "/etc/passwd"}]
    p = tmp_path / "events.jsonl"
    p.write_text("".join(json.dumps(r) + "\n" for r in log))
    out = tmp_path / "www" / "events.json"
    assert ev.publish(str(p), str(out), NOW) == 2
    text = out.read_text()
    for bad in ("/home", "/etc", "http", "secret", "Traceback", "tailnet", "ssh", "debug", "platform"):
        assert bad not in text
    assert json.loads(text)["c"][0][3] == "x" * ev.NAME_MAX
    assert [x.name for x in out.parent.iterdir()] == ["events.json"]  # no temp file left
    assert stat.S_IMODE(os.stat(out).st_mode) == 0o644


def test_public_copy_from_a_real_run_is_small_and_compact(tmp_path):
    p = tmp_path / "events.jsonl"
    run(p)
    out = tmp_path / "events.json"
    ev.publish(str(p), str(out), NOW)
    text = out.read_text()
    assert "\n" not in text and ", " not in text
    pub = json.loads(text)
    assert set(pub) == {"v", "from", "to", "c", "a", "s", "p", "w"}
    assert pub["a"] and pub["s"] and pub["p"] and pub["w"]


def test_public_copy_size_cap():
    # A full log (CAP lines, all in the window) stays small; a real day is about 3 000 lines (~90 kB, ~12 kB gzip).
    import gzip
    log = []
    for i in range(ev.CAP):
        t = iso(NOW - timedelta(seconds=86_000 * i // ev.CAP))
        log.append([{"t": t, "kind": "cargo", "id": "F07", "line": "F", "name": "arXiv · medRxiv · PubMed"},
                    {"t": t, "kind": "arrival", "id": "J", "name": "work.json", "stops": 9, "sealed": True}][i % 2])
    raw = json.dumps(ev.public(log, NOW), ensure_ascii=False, separators=(",", ":")).encode()
    assert len(raw) < 400_000 and len(gzip.compress(raw)) < 60_000


def test_cli_writes_the_public_copy_beside_board_json(tmp_path):
    import importlib.util
    from tests.test_build import ROOT
    spec = importlib.util.spec_from_file_location("cli", ROOT / "board.py")
    cli = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cli)
    assert cli.main(["--network", str(ROOT / "network.json"), "--feeds", str(tmp_path / "feeds"),
                     "--now-json", str(tmp_path / "n.json"), "--place", str(tmp_path / "p.json"),
                     "--state", str(tmp_path / "st"), "--out", str(tmp_path / "www" / "board.json")]) == 0
    pub = json.loads((tmp_path / "www" / "events.json").read_text())
    assert pub["v"] == 1 and pub["s"]
