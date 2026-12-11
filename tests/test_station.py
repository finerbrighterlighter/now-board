"""The front page: the pixel station (web/index.html from web/station.tmpl.html, web/station.js from station/station.js)."""
import hashlib
import json
import pathlib
import re
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
sys.path.insert(0, str(ROOT))
from gen.gen_map import render_station, station_banner  # noqa: E402


def _h(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()[:8]


def test_committed_station_page_is_current():
    tmpl = (WEB / "station.tmpl.html").read_text(encoding="utf-8")
    assert (WEB / "index.html").read_text(encoding="utf-8") == render_station(tmpl)


def test_station_js_is_built_from_the_current_source_and_bundle():
    js = (WEB / "station.js").read_text(encoding="utf-8")
    assert js.startswith(station_banner(ROOT / "station" / "station.js", WEB / "ducks.json"))
    assert f"ducks.json?v={_h(WEB / 'ducks.json')}" in js and "__DUCKS_V__" not in js
    assert "ducks/" not in js.replace("ducks.json", "")  # every duck comes from the bundle
    assert "//" not in js.splitlines()[1][:2]  # minified: no comment lines


def test_station_js_parses():
    node = pathlib.Path.home() / ".config/nvm/versions/node/v25.9.0/bin/node"
    if not node.exists():
        pytest.skip("node is not on this machine")
    r = subprocess.run([str(node), "--check", str(WEB / "station.js")], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


def test_page_has_the_hooks_station_js_and_the_header_need():
    page = (WEB / "index.html").read_text(encoding="utf-8")
    ids = set(re.findall(r'id="([\w-]+)"', page))
    station = {"cv", "wx", "wrap", "sizer", "hud", "zl", "zin", "zout", "zfit", "dep", "dephd", "dephead", "deppill",
               "depfold", "deplist", "dep1", "dep2", "dep3", "depA", "depAn", "wxbox", "tip", "status"}
    header_hall = {"top", "title", "clock", "duck-status", "depmore", "hall", "hallx", "hallframe"}
    assert station | header_hall <= ids
    src = (ROOT / "station" / "station.js").read_text(encoding="utf-8")
    used = set(re.findall(r"getElementById\('([\w-]+)'\)", src))
    assert used <= ids, used - ids
    # one status duck per state, inline SVG (no base64)
    assert sorted(re.findall(r'<svg data-duck="([\w-]+)"', page)) == ["delayed", "departed", "maintenance", "on-time"]
    assert "base64" not in page
    assert re.search(r'src="station\.js\?v=([0-9a-f]{8})"', page).group(1) == _h(WEB / "station.js")


def test_hall_prefetch_matches_the_hall_assets():
    page, hall = (WEB / "index.html").read_text(), (WEB / "hall.html").read_text()
    assets = json.loads("[" + re.search(r"const HALL_ASSETS = \[(.*?)\];", page).group(1) + "]")
    assert assets[0] == "hall.html?embed"
    for a in assets[1:]:
        assert f'"{a}"' in hall, a  # the hall asks for the same versioned URLs, so the prefetch is a cache hit


def test_hall_opens_from_the_departures_panel_and_old_links_still_work():
    page = (WEB / "index.html").read_text()
    assert 'id="depmore" href="#board"' in page
    assert '["#board", "#map", "#departures", "#platforms"]' in page  # links to the old board page open the hall
    assert "history.pushState" in page and "popstate" in page and '"Escape"' in page
    assert "prefers-reduced-motion" in page


def test_hall_hides_its_header_when_embedded():
    hall, css = (WEB / "hall.html").read_text(), (WEB / "app.css").read_text()
    assert 'classList.add("embed")' in hall and ".embed .top{display:none}" in css
    assert 'parent.postMessage("hall:close", location.origin)' in hall  # Escape inside the frame closes the hall
    assert 'e.data === "hall:close"' in (WEB / "index.html").read_text()


def test_duck_bundle_matches_the_manifest_and_the_lock():
    conf = json.loads((ROOT / "station" / "ducks.json").read_text())
    bundle = json.loads((WEB / "ducks.json").read_text())
    lock = json.loads((ROOT / "stamps" / "duck-mascot.json").read_text())
    assert sorted(bundle) == sorted(conf["used"])
    assert lock["format"] == "stamp/1" and lock["source"] == "duck-mascot"
    assert all(n in lock["items"] for n in conf["used"])
    for name, svg in bundle.items():  # trimmed: no shadow, the kit's full square box at 1/k size
        k = conf["k"]
        assert svg.startswith(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {512 // k} {512 // k}">'), name
        assert "shadow" not in svg and "<polygon" not in svg, name


def test_duck_sync_check_is_clean_when_the_kit_is_here():
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "sync_ducks.py"), "check"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_stamp_tool_is_the_shared_copy():
    other = pathlib.Path.home() / "Sandbox/duck_screens/tools/stamp.py"  # the reference copy (stamp/1)
    if not other.exists():
        pytest.skip("reference stamp.py is not on this machine")
    assert (ROOT / "tools" / "stamp.py").read_bytes() == other.read_bytes()


def test_platform_codes_match_between_station_and_hall():
    page, hall = (WEB / "index.html").read_text(), (WEB / "hall.html").read_text()
    src = (ROOT / "station" / "station.js").read_text()
    assert "<li><b>1</b>" in page and "<li><b>2A</b><span>Glance" in page and "<li><b>2B</b><span>ink" in page
    assert "const PLAT_CODE = { p1: '1', p2: '2A', p3: '2B' }" in src
    assert "<b>1</b><b>2A</b><b>2B</b>" in hall and "PLATFORM 2A" in hall and "PLATFORM 2B" in hall
    assert "platform C" in hall  # arrivals come in at Central, as on the station's C side
