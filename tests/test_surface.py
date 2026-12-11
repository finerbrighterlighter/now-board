import json

from board import surface

T0 = 1_765_000_000.0


def _now(cond, t, fetched=T0):
    from datetime import datetime, timezone
    at = datetime.fromtimestamp(fetched, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"weather": {"fetched_at": at, "data": {"cond": cond, "t": t}}}


def test_a_lost_history_starts_at_half_the_current_weather(tmp_path):
    out = surface.update(str(tmp_path / "wx.json"), _now("rain", 20), T0)
    assert out["wet"] == 0.5 and out["snow"] == 0 and out["frost"] == 0 and out["at"].endswith("Z")
    assert json.loads((tmp_path / "wx.json").read_text())["samples"][0][1:] == ["rain", 20]


def test_rain_wets_the_ground_and_sun_dries_it(tmp_path):
    p = str(tmp_path / "wx.json")
    surface.update(p, _now("rain", 20), T0)
    wet = surface.update(p, _now("rain", 20, T0 + 600), T0 + 600)["wet"]  # 10 min of rain: +10/15
    assert wet == 1.0
    dry = surface.update(p, _now("clear", 25, T0 + 1200), T0 + 1200)["wet"]  # the rain held until this sample
    assert dry == 1.0
    later = surface.update(p, _now("clear", 25, T0 + 3600), T0 + 3600)["wet"]
    assert later < 1.0


def test_stale_weather_counts_as_unknown(tmp_path):
    out = surface.update(str(tmp_path / "wx.json"), _now("snow", -5, T0 - 3 * 3600), T0)
    assert out["snow"] == 0  # weather older than 90 min holds no cond


def test_history_keeps_one_day(tmp_path):
    p = str(tmp_path / "wx.json")
    for i in range(0, 26 * 60, 60):
        surface.update(p, _now("clear", 10, T0 + i * 60), T0 + i * 60)
    samples = json.loads(open(p).read())["samples"]
    assert samples[-1][0] - samples[0][0] < 86400


def test_a_failed_write_still_returns_the_surface(tmp_path):
    blocker = tmp_path / "file"
    blocker.write_text("x")
    out = surface.update(str(blocker / "wx.json"), _now("rain", 20), T0)  # the folder cannot be made
    assert out["wet"] == 0.5
