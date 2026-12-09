import json
import os
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from board import sources as s

FX = Path(__file__).parent / "fixtures"
NOW = datetime(2026, 12, 8, 9, 0, tzinfo=timezone.utc)


def load(name):
    return json.loads((FX / name).read_text())


def test_feed_age_missing_is_none(tmp_path):
    assert s.feed_age(str(tmp_path), "nope.json", NOW) is None


def test_feed_age_present(tmp_path):
    f = tmp_path / "a.json"
    f.write_text("{}")
    t = NOW.timestamp() - 90
    os.utime(f, (t, t))
    assert s.feed_age(str(tmp_path), "a.json", NOW) == 90


def test_registry_limits_ok():
    assert s.registry_limits(str(FX / "registry.json")) == {"weather": 7200, "github": 21600}


def test_registry_limits_bad_json_is_empty(tmp_path):
    p = tmp_path / "r.json"
    p.write_text("{nope")
    assert s.registry_limits(str(p)) == {}
    assert s.registry_limits(str(tmp_path / "missing.json")) == {}


def test_section_info_plain():
    age, ok = s.section_info(load("now.json"), "music", None, NOW)
    assert age == 3600 and ok is True


def test_section_info_reading_source():
    age, ok = s.section_info(load("now.json"), "reading", "anilist", NOW)
    assert age == 3 * 3600 and ok is True
    age, ok = s.section_info(load("now.json"), "reading", "book", NOW)
    assert age == 2 * 3600 and ok is False


def test_section_info_missing_section():
    assert s.section_info(load("now.json"), "nope", None, NOW) == (None, None)
    assert s.section_info(load("now.json"), "reading", "audiobook", NOW) == (None, None)
    assert s.section_info({}, "music", None, NOW) == (None, None)


def test_parse_systemctl_show():
    d = s.parse_systemctl_show((FX / "systemctl_show.txt").read_text())
    assert d["Result"] == "success"
    assert d["LastTriggerUSec"] == "Tue 2026-12-08 16:12:29 +07"


def _runner(timer_text, svc_text):
    def run(cmd, **kw):
        out = svc_text if cmd[-1:] == ["Result"] or "Result" in " ".join(cmd) else timer_text
        return subprocess.CompletedProcess(cmd, 0, stdout=out, stderr="")
    return run


def test_timer_state_ok():
    run = _runner(
        "NextElapseUSecRealtime=Tue 2026-12-08 16:22:06 +07\nLastTriggerUSec=Tue 2026-12-08 16:12:29 +07\n",
        "Result=success\n",
    )
    st = s.timer_state("htb-now-feeds", run=run)
    assert st["last"] == datetime(2026, 12, 8, 9, 12, 29, tzinfo=timezone.utc)
    assert st["next"] == datetime(2026, 12, 8, 9, 22, 6, tzinfo=timezone.utc)
    assert st["result"] == "success"


def test_timer_state_unset_times():
    run = _runner("NextElapseUSecRealtime=n/a\nLastTriggerUSec=\n", "Result=success\n")
    st = s.timer_state("htb-now-feeds.timer", run=run)
    assert st == {"last": None, "next": None, "result": "success"}


def test_timer_state_when_systemctl_fails():
    def run(cmd, **kw):
        raise FileNotFoundError("systemctl")
    assert s.timer_state("x", run=run) == {"last": None, "next": None, "result": None}


def test_cron_last_next_every_6h():
    last, nxt = s.cron_last_next("17 */6 * * *", NOW)
    assert last == datetime(2026, 12, 8, 6, 17, tzinfo=timezone.utc)
    assert nxt == datetime(2026, 12, 8, 12, 17, tzinfo=timezone.utc)


def test_cron_last_next_hourly_and_fixed():
    last, nxt = s.cron_last_next("5 * * * *", NOW)
    assert last == datetime(2026, 12, 8, 8, 5, tzinfo=timezone.utc)
    assert nxt == datetime(2026, 12, 8, 9, 5, tzinfo=timezone.utc)
    last, nxt = s.cron_last_next("30 4 * * *", NOW)
    assert last == datetime(2026, 12, 8, 4, 30, tzinfo=timezone.utc)
    assert nxt == datetime(2026, 12, 9, 4, 30, tzinfo=timezone.utc)


def test_cron_last_next_local_plus_07():
    # oslo's cron runs in Asia/Bangkok (+07): 09:00Z is 16:00 local, so the runs are 12:17 and 18:17 local
    from datetime import timedelta as td
    now = datetime(2026, 12, 8, 9, 0, tzinfo=timezone.utc)
    last, nxt = s.cron_last_next_local("17 */6 * * *", now, timezone(td(hours=7)))
    assert last == datetime(2026, 12, 8, 5, 17, tzinfo=timezone.utc) and last.utcoffset() == td(0)
    assert nxt == datetime(2026, 12, 8, 11, 17, tzinfo=timezone.utc) and nxt.utcoffset() == td(0)


def test_cron_unsupported():
    import pytest
    with pytest.raises(ValueError):
        s.cron_last_next("0 0 * * 1", NOW)
    with pytest.raises(ValueError):
        s.cron_last_next("garbage", NOW)


def _ts(payload):
    def run(cmd, **kw):
        return subprocess.CompletedProcess(cmd, 0, stdout=payload, stderr="")
    return run


def test_fib_online_true_false_none():
    data = load("tailscale.json")
    assert s.fib_online(run=_ts(json.dumps(data)), host="laptop") is True
    data["Peer"]["k1"]["Online"] = False
    assert s.fib_online(run=_ts(json.dumps(data)), host="laptop") is False
    del data["Peer"]["k1"]
    assert s.fib_online(run=_ts(json.dumps(data)), host="laptop") is None

    def boom(cmd, **kw):
        raise FileNotFoundError("tailscale")
    assert s.fib_online(run=boom, host="laptop") is None
    assert s.fib_online(run=_ts("not json"), host="laptop") is None


def test_place_switches_at_local_midnight():
    cache = load("place.json")
    # the move counts from midnight in the zone before it: Bangkok 2027-01-19 00:00 = 2027-01-18T17:00Z
    before = datetime(2027, 1, 18, 16, 59, tzinfo=timezone.utc)
    after = datetime(2027, 1, 18, 17, 0, tzinfo=timezone.utc)
    assert s.current_place(cache, before) == {"city": "Bangkok", "zone": "Asia/Bangkok"}
    assert s.current_place(cache, after) == {"city": "Trondheim", "zone": "Europe/Oslo"}


def test_central_name():
    assert s.central_name("Bangkok") == "Krung Thep Aphiwat"
    assert s.central_name("Trondheim") == "Trondheim S"
    assert s.central_name("Lyon") == "Lyon Central"


def test_passengers(tmp_path):
    assert s.passengers(str(FX / "now_host.json")) == {"/now.json": 12, "/openalex.json": 3}
    assert s.passengers(str(tmp_path / "missing.json")) is None
    p = tmp_path / "b.json"
    p.write_text("{bad")
    assert s.passengers(str(p)) is None
    p.write_text('{"paths": [1]}')
    assert s.passengers(str(p)) is None


def test_systemd_time_abbreviations():
    f = s._parse_systemd_time
    assert f("Tue 2026-07-07 18:00:00 CEST") == datetime(2026, 7, 7, 16, 0, tzinfo=timezone.utc)
    assert f("Tue 2026-12-08 18:00:00 CET") == datetime(2026, 12, 8, 17, 0, tzinfo=timezone.utc)
    assert f("Tue 2026-12-08 18:00:00 WIB") == datetime(2026, 12, 8, 11, 0, tzinfo=timezone.utc)
    assert f("Tue 2026-12-08 18:00:00 ZZZ") is None


def test_timer_state_passes_tz_utc_and_timeout():
    calls = []

    def run(cmd, **kw):
        calls.append(kw)
        return subprocess.CompletedProcess(cmd, 0, stdout="Result=success\n", stderr="")
    s.timer_state("x", run=run)
    assert len(calls) == 2
    assert all(c["env"]["TZ"] == "UTC" and c["timeout"] == 5 for c in calls)


def test_section_info_naive_fetched_at():
    now_json = {"music": {"ok": True, "fetched_at": "2026-12-08T08:00:00"}}
    assert s.section_info(now_json, "music", None, NOW) == (3600, True)


def test_current_place_bad_input_defaults():
    d = {"city": "Bangkok", "zone": "Asia/Bangkok"}
    assert s.current_place(None, NOW) == d
    assert s.current_place({"city": "X"}, NOW) == d
    bad = {"zone": "Asia/Bangkok", "city": "Bangkok", "moves": ["junk", None, {"from": "2020-01-01"}]}
    assert s.current_place(bad, NOW) == d


def test_job_status(tmp_path):
    p = tmp_path / "fib.json"
    p.write_text(json.dumps({"checked": "2026-12-08T17:00:01+07:00",
                             "jobs": [{"name": "a", "status": "ok"}, {"name": "b", "status": "fail"}, {"x": 1}]}))
    got = s.job_status(str(p))
    assert got["a"]["status"] == "ok" and got["b"]["status"] == "fail" and set(got) == {"a", "b"}
    assert got["a"]["checked"].astimezone(timezone.utc).isoformat() == "2026-12-08T10:00:01+00:00"
    assert s.job_status(str(tmp_path / "none.json")) == {}
    p.write_text("not json")
    assert s.job_status(str(p)) == {}
    p.write_text('{"jobs": 3}')
    assert s.job_status(str(p)) == {}
