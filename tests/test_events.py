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
    inp.feed_ages = {"F05": 120.0, "J03": 60.0}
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


def test_retention_cut(tmp_path):
    p = tmp_path / "events.jsonl"
    old = (NOW - timedelta(days=15)).strftime("%Y-%m-%dT%H:%M:%SZ")
    keep = (NOW - timedelta(days=13)).strftime("%Y-%m-%dT%H:%M:%SZ")
    p.write_text(json.dumps({"t": old, "kind": "state", "id": "Z", "state": "late"}) + "\n"
                 + json.dumps({"t": keep, "kind": "state", "id": "Z", "state": "fresh"}) + "\n")
    run(p)
    got = lines(p)
    assert old not in {e["t"] for e in got} and keep in {e["t"] for e in got}
    assert all(b.src._parse_iso(e["t"]) > NOW - timedelta(days=14) for e in got)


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
            "--registry", str(tmp_path / "none3.json"), "--out", str(tmp_path / "out" / "board.json")]
    assert cli.main(args + ["--state", str(tmp_path / "st")]) == 0
    assert any(e["kind"] == "state" for e in lines(tmp_path / "st" / "events.jsonl"))
    (tmp_path / "blocked").write_text("a file, not a folder")
    assert cli.main(args + ["--state", str(tmp_path / "blocked")]) == 0  # warns, board.json still written
    assert (tmp_path / "out" / "board.json").exists()
