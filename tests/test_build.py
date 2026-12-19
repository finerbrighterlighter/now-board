import json
import os
import stat
from datetime import datetime, timedelta, timezone
from pathlib import Path

from board import build as b
from board.model import load_network

ROOT = Path(__file__).parent.parent
FX = Path(__file__).parent / "fixtures"
NOW = datetime(2026, 12, 8, 9, 0, tzinfo=timezone.utc)
NET = load_network(str(ROOT / "network.json"))


def test_state_thresholds():
    assert b.state_for(500, 600, None) == "fresh"
    assert b.state_for(700, 600, None) == "stale"
    assert b.state_for(1300, 600, None) == "late"
    assert b.state_for(None, 600, None) == "unknown"
    assert b.state_for(10, 600, False) == "late"


def full_inputs():
    now_json = json.loads((FX / "now.json").read_text())
    now_json["updated_at"] = "2026-12-08T08:59:00Z"
    now_json["weather"] = {"ok": True, "fetched_at": "2026-12-08T08:55:00Z",
                           "data": {"city": "Bangkok", "t": 31, "cond": "rain"}}
    now_json["air"] = {"ok": True, "fetched_at": "2026-12-08T08:55:00Z",
                       "data": {"Asia/Bangkok": {"aqi": 77}, "Europe/Oslo": {"aqi": 5}}}
    now_json["listening"] = {"ok": True, "fetched_at": "2026-12-08T08:58:00Z",
                             "data": {"track": "Song", "artist": "Band"}}
    now_json["holidays"] = {"ok": True, "fetched_at": "2026-12-08T00:00:00Z",
                            "data": {"country": "TH", "data": [{"date": "2026-12-01", "name": "Old"},
                                                               {"date": "2026-12-10", "name": "Next Day"}]}}
    now_json["bots"] = {"ok": True, "fetched_at": "2026-12-08T08:55:00Z", "data": {"week": 99}}
    reg = {f: {"limit": 7200, "age": 100.0} for f in
           ("weather", "air", "budget", "usage", "newthing", "aurora", "openalex", "github")}
    return b.Inputs(
        now_json=now_json,
        timers={"F": {"last": NOW - timedelta(seconds=570), "next": NOW + timedelta(seconds=30), "result": "success"}},
        registry=reg, files={"now.json": {"bytes": 23000, "age_s": 50.0},
                             "github.json": {"bytes": 900, "age_s": 400.0}},
        passengers={"/now.json": 12, "/openalex.json": 3}, fib=False)


def test_sealed_never_has_note():
    board = b.build_board(NET, full_inputs(), NOW)
    assert board["sealed"]
    for e in board["sealed"]:
        assert set(e) == {"station", "wagon", "age_s", "state"}
    assert not any(s["id"].startswith("J0") for s in board["stations"])


def test_unknown_registry_source_is_sealed():
    board = b.build_board(NET, full_inputs(), NOW)
    e = [x for x in board["sealed"] if x["wagon"] == "UNMARKED-1"]
    assert len(e) == 1 and "newthing" not in json.dumps(board)


def test_board_with_all_inputs_missing():
    board = b.build_board(NET, b.Inputs(), NOW)
    assert all(s["state"] == "unknown" for s in board["stations"])
    assert all(s["state"] == "unknown" for s in board["sealed"])
    assert all(l["state"] == "unknown" and l["train"] is None for l in board["lines"])
    assert board["fib"] == "unknown" and board["passengers_today"] is None
    assert len(json.dumps(board)) < 8192


def test_board_size_real_fixture_under_8kb():
    board = b.build_board(NET, full_inputs(), NOW)
    assert len(json.dumps(board, ensure_ascii=False)) < 8192


def test_notes_and_outputs():
    board = b.build_board(NET, full_inputs(), NOW)
    notes = {s["id"]: s["note"] for s in board["stations"] if "note" in s}
    assert notes == {"F01": "31° rain", "F03": "AQI 77", "L01": "Song – Band", "D01": "Next Day"}
    now_out = board["outputs"][0]
    assert now_out["id"] == "now.json" and now_out["age_s"] == 60 and now_out["passengers"] == 12
    assert now_out["sections"] >= now_out["sections_ok"] > 0
    assert board["passengers_today"] == 15 and board["bots_week"] == 99
    assert board["fib"] == "closed" and board["central"]["name"] == "Krung Thep Aphiwat"


def test_line_state_and_train():
    board = b.build_board(NET, full_inputs(), NOW)
    f = [l for l in board["lines"] if l["id"] == "F"][0]
    assert f["state"] == "fresh" and f["train"] == 0.95
    inp = full_inputs()
    inp.timers["F"]["result"] = "failed"
    f = [l for l in b.build_board(NET, inp, NOW)["lines"] if l["id"] == "F"][0]
    assert f["state"] == "late"


def test_history_keeps_7_days_and_share(tmp_path):
    p = str(tmp_path / "history.json")
    old = (NOW - timedelta(days=8)).strftime("%Y-%m-%dT%H:%M:%SZ")
    keep = (NOW - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    Path(p).write_text(json.dumps([{"t": old, "late_lines": 12, "lines": 12},
                                   {"t": keep, "late_lines": 0, "lines": 12}]))
    board = {"lines": [{"state": "late"}, {"state": "fresh"}, {"state": "fresh"}, {"state": "fresh"}]}
    share = b.update_history(p, board, NOW)
    hist = json.loads(Path(p).read_text())
    assert len(hist) == 2 and share == 0.875
    Path(p).write_text("garbage")
    assert b.update_history(p, board, NOW) == 0.75


def test_write_atomic_mode_644(tmp_path):
    p = tmp_path / "www" / "board.json"
    b.write_atomic(str(p), {"a": 1})
    assert stat.S_IMODE(os.stat(p).st_mode) == 0o644
    assert json.loads(p.read_text()) == {"a": 1}
    assert [x.name for x in p.parent.iterdir()] == ["board.json"]


def test_ticker_late_aurora():
    inp = full_inputs()
    inp.timers["A"] = {"last": NOW - timedelta(seconds=2000), "next": NOW, "result": "success"}
    board = b.build_board(NET, inp, NOW)
    t = [x for x in board["ticker"] if "Aurora" in x][0]
    assert t.startswith("The 15:26 Aurora") and "solar weather" in t  # Bangkok time
    assert board["ticker"][-1] == "A sealed wagon waits in the yard. There is nothing to see here."
    assert board["lines_running"].endswith("/11")


def test_ticker_boarding():
    inp = full_inputs()
    inp.timers["F"]["last"] = NOW - timedelta(seconds=580)
    assert "Passengers for htunteza.com: the now.json train is boarding." in b.build_board(NET, inp, NOW)["ticker"]


def test_cli_dry_run_never_raises(tmp_path):
    import board as _  # noqa: F401
    import importlib.util
    spec = importlib.util.spec_from_file_location("cli", ROOT / "board.py")
    cli = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cli)
    out = tmp_path / "out" / "board.json"
    rc = cli.main(["--network", str(ROOT / "network.json"), "--feeds", str(tmp_path / "feeds"),
                   "--now-json", str(tmp_path / "none.json"), "--place", str(tmp_path / "none2.json"),
                   "--state", str(tmp_path / "st"), "--out", str(out)])
    assert rc == 0 and json.loads(out.read_text())["version"] == 1


def test_bad_values_do_not_raise():
    inp = full_inputs()
    inp.passengers = {"/now.json": "many", "/openalex.json": 3}
    inp.registry["weird"] = "not a dict"
    inp.now_json["bots"]["data"]["week"] = "lots"
    board = b.build_board(NET, inp, NOW)
    assert board["passengers_today"] == 3 and board["bots_week"] is None


def test_public_outputs_found_beside_now_json(tmp_path):
    (tmp_path / "now.json").write_text("{}")
    (tmp_path / "openalex.json").write_text("[1,2,3]")
    inp = b.read_inputs(NET, str(tmp_path / "feeds"), str(tmp_path / "now.json"), str(tmp_path / "p"),
                        str(tmp_path / "x"), datetime.now(timezone.utc))
    assert inp.files["openalex.json"]["bytes"] == 7 and "github.json" not in inp.files


def _status_feeds(tmp_path, built_at, **extra):
    d = json.loads((FX / "status.json").read_text())
    d["built_at"] = built_at
    d["sources"].update(extra)
    (tmp_path / "feeds").mkdir()
    (tmp_path / "feeds" / "status.json").write_text(json.dumps(d))
    return str(tmp_path / "feeds")


def test_unknown_feeds_source_warns_with_label_and_key(tmp_path):
    feeds = _status_feeds(tmp_path, "2026-12-08T08:59:20Z", newthing={
        "state": "fresh", "age_s": 5, "max_age_s": 3600, "updated_at": "2026-12-08T08:59:15Z", "readers": []})
    msgs = []
    inp = b.read_inputs(NET, feeds, str(tmp_path / "now.json"), str(tmp_path / "p"), str(tmp_path / "x"),
                        NOW + timedelta(seconds=30), msgs.append)
    hits = [m for m in msgs if "unknown feeds source" in m]
    assert len(hits) == 1 and "'newthing'" in hits[0] and "UNMARKED-1" in hits[0]
    assert inp.registry["weather"] == {"limit": 7200, "age": 350.0, "ok": None}
    assert not any("older than" in m or "unreadable or empty" in m for m in msgs)


def test_old_or_missing_feeds_status_marks_feed_stations_unknown(tmp_path):
    msgs = []
    feeds = _status_feeds(tmp_path, "2026-12-08T08:56:59Z")  # 181 s before NOW
    inp = b.read_inputs(NET, feeds, str(tmp_path / "now.json"), str(tmp_path / "p"), str(tmp_path / "x"),
                        NOW, msgs.append)
    assert any("older than 180 s" in m for m in msgs)
    board = b.build_board(NET, inp, NOW)
    feed_ids = {st.id for st in NET.stations.values() if st.feed and not st.sealed}
    assert feed_ids and all(s["state"] == "unknown" for s in board["stations"] if s["id"] in feed_ids)
    msgs.clear()
    inp = b.read_inputs(NET, str(tmp_path / "nofeeds"), str(tmp_path / "now.json"), str(tmp_path / "p"),
                        str(tmp_path / "x"), NOW, msgs.append)
    assert inp.registry == {} and any("feeds status unreadable" in m for m in msgs)


def test_bad_feed_file_is_late():
    inp = full_inputs()
    inp.registry["weather"]["ok"] = False
    board = b.build_board(NET, inp, NOW)
    assert {s["id"]: s["state"] for s in board["stations"]}["F01"] == "late"


# ---- job stations (R2) ----
FIB_OFF = "Services from the laptop are suspended. Replacement buses are not available."
FIB_OFF_NIGHT = "Services from the laptop are suspended for the night. Replacement buses are not available."
FIB_JOBS = ["shelfmark_push", "calibre_db_pull", "screen_taste", "multireddit",
            "wiki_weekly_report", "cloudflare_export", "usage_collect"]


def job_inputs(fib=True, bad=(), fib_age=300, oslo_bad=(), fib_jobs=True):
    inp = full_inputs()
    inp.fib = fib
    fchk = NOW - timedelta(seconds=fib_age)
    inp.jobs = {
        "fib": {n: {"status": "fail" if n in bad else "ok", "checked": fchk} for n in FIB_JOBS} if fib_jobs else {},
        "oslo": {n: {"status": "fail" if n in oslo_bad else "ok", "checked": NOW - timedelta(seconds=60)}
                 for n in ("abs_inbox", "hc_backfill", "dmm_imdb")},
    }
    return inp


def _ent(board, sid):
    net_st = NET.stations[sid]
    if net_st.sealed:
        return [e for e in board["sealed"] if e["wagon"] == net_st.wagon][0]
    return [e for e in board["stations"] if e["id"] == sid][0]


def _line(board, lid):
    return [e for e in board["lines"] if e["id"] == lid][0]


def test_fib_stations_closed_when_offline():
    board = b.build_board(NET, job_inputs(fib=False), NOW)
    e = _ent(board, "W01")
    assert e["state"] == "closed" and e["age_s"] == 300
    assert _line(board, "W")["state"] == "closed"
    assert FIB_OFF in board["ticker"]
    assert board["ticker"][-1] == "A sealed wagon waits in the yard. There is nothing to see here."


def test_fib_closed_note_follows_local_hour():
    inp = job_inputs(fib=False)
    day = b.build_board(NET, inp, NOW)["ticker"]          # 16:00 Bangkok
    assert FIB_OFF in day and FIB_OFF_NIGHT not in day
    for utc_h in (12, 20):                                # 19:00 and 03:00 Bangkok
        t = b.build_board(NET, inp, NOW.replace(hour=utc_h))["ticker"]
        assert FIB_OFF_NIGHT in t and FIB_OFF not in t
    t = b.build_board(NET, inp, NOW.replace(hour=0))["ticker"]   # 07:00 Bangkok
    assert FIB_OFF in t


def test_fib_closed_without_fib_json():
    board = b.build_board(NET, job_inputs(fib=False, fib_jobs=False), NOW)
    e = _ent(board, "W01")
    assert e["state"] == "closed" and e["age_s"] is None


def test_fib_ok_fresh_and_no_ticker():
    board = b.build_board(NET, job_inputs(), NOW)
    assert all(_ent(board, f"W0{i}")["state"] == "fresh" for i in range(1, 8))
    assert _ent(board, "W01")["age_s"] == 300
    assert _line(board, "W")["state"] == "fresh"
    assert FIB_OFF not in board["ticker"]


def test_fib_job_failing_is_maintenance():
    board = b.build_board(NET, job_inputs(bad=("screen_taste",)), NOW)
    assert _ent(board, "W03")["state"] == "maintenance"
    assert _ent(board, "W02")["state"] == "fresh"
    assert _line(board, "W")["state"] == "maintenance"
    assert board["lines_running"].endswith("/11") and board["lines_running"].startswith("11/")


def test_fib_json_missing_unknown_and_old_stale():
    board = b.build_board(NET, job_inputs(fib_jobs=False), NOW)
    assert _ent(board, "W01")["state"] == "unknown" and _line(board, "W")["state"] == "unknown"
    board = b.build_board(NET, job_inputs(fib_age=3 * 3600), NOW)
    assert _ent(board, "W01")["state"] == "stale" and _line(board, "W")["state"] == "stale"
    board = b.build_board(NET, job_inputs(fib=None), NOW)
    assert _ent(board, "W01")["state"] == "unknown"


def test_oslo_job_stations():
    board = b.build_board(NET, job_inputs(oslo_bad=("hc_backfill",)), NOW)
    assert _ent(board, "Y01")["state"] == "fresh"
    assert _ent(board, "Y02")["state"] == "late"
    assert _line(board, "Y")["state"] == "late"
    board = b.build_board(NET, b.Inputs(), NOW)
    assert _ent(board, "Y01")["state"] == "unknown"


def test_wagon_rotates_by_minute():
    sealed = [s.wagon for s in sorted(NET.stations.values(), key=lambda s: s.id) if s.sealed]
    assert len(sealed) == 18
    seen = []
    for m in range(0, 25):
        now = NOW.replace(minute=m % 60)
        w = _line(b.build_board(NET, job_inputs(), now), "J")["wagon"]
        assert w == sealed[m % len(sealed)]
        seen.append(w)
    assert len(set(seen)) == 17  # LEDGER sits at two stations
    assert all("wagon" not in e for e in b.build_board(NET, job_inputs(), NOW)["lines"] if e["id"] != "J")


def _leaks(job, text):
    """True when the job name appears in the text, with underscores read as spaces, any case."""
    norm = lambda t: t.replace("_", " ").lower()
    return norm(job) in norm(text)


def test_leak_check_catches_a_name_equal_to_a_job_after_normalising():
    assert _leaks("cloudflare_export", '{"station": "Cloudflare export"}')
    assert _leaks("usage_collect", '{"station": "Usage Collect"}')
    assert not _leaks("cloudflare_export", '{"station": "Cloudflare config snapshot"}')


def test_job_stations_public_output_and_size():
    board = b.build_board(NET, job_inputs(bad=("screen_taste",)), NOW)
    for sid in ("W01", "W03", "Y01"):
        assert set(_ent(board, sid)) == {"station", "wagon", "age_s", "state"}
    pub = [e for e in board["stations"] if e["id"] in ("Y02", "Y03")]
    assert len(pub) == 2 and not any("note" in e for e in pub)
    text = json.dumps(board, ensure_ascii=False)
    for job in FIB_JOBS + ["abs_inbox"]:
        assert not _leaks(job, text), job
    assert len(text) < 8192
    assert len(json.dumps(b.build_board(NET, job_inputs(fib=False), NOW), ensure_ascii=False)) < 8192


def test_oslo_status_json_old_is_stale():
    inp = job_inputs()
    inp.jobs["oslo"] = {n: {"status": "ok", "checked": NOW - timedelta(hours=3)} for n in inp.jobs["oslo"]}
    board = b.build_board(NET, inp, NOW)
    assert _ent(board, "Y01")["state"] == "stale" and _ent(board, "Y02")["state"] == "stale"
    assert _line(board, "Y")["state"] == "stale"


def test_arrivals_newest_first_capped_and_public():
    board = b.build_board(NET, job_inputs(), NOW)
    arr = board["arrivals"]
    assert 0 < len(arr) <= 10
    assert [e["at"] for e in arr] == sorted((e["at"] for e in arr), reverse=True)
    for e in arr:
        assert set(e) <= {"at", "line", "origin", "sealed", "stops"} and e["line"] in NET.lines
        assert e["sealed"] is True if "sealed" in e else True
    # Arrivals are trains into Central: no laptop job, home-only job or yard-only cargo ever arrives
    assert not {e["line"] for e in arr} & {"W", "Y"}
    assert all(e["origin"] == "work.json" for e in arr if e["line"] == "J")
    text = json.dumps(board, ensure_ascii=False)
    for job in FIB_JOBS + ["abs_inbox"]:
        assert not _leaks(job, text), job
    assert len(text) < 8192


def test_arrivals_skip_missing_ages():
    assert b.build_board(NET, b.Inputs(), NOW)["arrivals"] == []


def test_arrivals_origin_is_the_station_name():
    board = b.build_board(NET, job_inputs(), NOW)
    for e in board["arrivals"]:  # names repeat across lines (Koito on L and H): match name and line
        st = [s for s in NET.stations.values() if s.name == e["origin"] and s.line == e["line"]]
        assert len(st) == 1, e
        assert ("sealed" in e) == st[0].sealed


def test_one_run_is_one_train_named_after_its_furthest_stop():
    # Feeds runs every 600 s; its last run was 570 s ago. MLB, WAQI and ER-API came in on that run,
    # Cloudflare on the run before it. ER-API is the furthest stop of the line.
    reg = {"mlb": {"limit": 7200, "age": 100.0}, "air": {"limit": 7200, "age": 200.0},
           "nok": {"limit": 86400, "age": 300.0}, "cloudflare": {"limit": 7200, "age": 1000.0}}
    inp = b.Inputs(registry=reg, timers={"F": {"last": NOW - timedelta(seconds=570),
                                               "next": NOW + timedelta(seconds=30), "result": "success"}})
    arr = [e for e in b.build_board(NET, inp, NOW)["arrivals"] if e["line"] == "F"]
    assert [(e["origin"], e["stops"]) for e in arr] == [("ER-API", 3), ("Cloudflare", 1)]
    assert arr[0]["at"] == b._iso(NOW - timedelta(seconds=100))  # the train is in when its last stop is in


def test_only_the_spur_of_private_services_arrives():
    # J10 (work.json) runs on a spur straight to Central. The rest of line J stays in the yard: it never arrives.
    inp = full_inputs()
    inp.now_json["work"] = {"ok": True, "fetched_at": "2026-12-08T08:58:20Z", "data": {}}
    arr = [(e["origin"], e["stops"]) for e in b.build_board(NET, inp, NOW)["arrivals"] if e["line"] == "J"]
    assert arr == [("work.json", 1)]


def test_loaded_wagons_are_cargo_newer_than_the_last_train():
    # The Feeds train left 570 s ago. MLB (100 s) and WAQI (200 s) reached the yard after it; Cloudflare (1000 s) did not.
    reg = {"mlb": {"limit": 7200, "age": 100.0}, "air": {"limit": 7200, "age": 200.0},
           "cloudflare": {"limit": 7200, "age": 1000.0}}
    inp = b.Inputs(registry=reg, timers={"F": {"last": NOW - timedelta(seconds=570),
                                               "next": NOW + timedelta(seconds=30), "result": "success"}})
    board = b.build_board(NET, inp, NOW)
    assert _line(board, "F")["loaded"] == ["F05", "F03"]  # hub-nearest first
    # Lines that fetch their own data on each run have no wagons to light.
    assert all("loaded" not in e for e in board["lines"] if e["id"] != "F")
    # No last run known: nothing to compare with, so no wagon field.
    assert "loaded" not in _line(b.build_board(NET, b.Inputs(registry=reg), NOW), "F")
