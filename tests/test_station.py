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
from gen.gen_map import _bare, render_station, replay_banner, station_banner  # noqa: E402


def _h(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()[:8]


def test_ground_before_the_first_frame_is_one_colour():
    # The document is wider than body on a phone (the scene pans), so html shows beside body until the scene is up.
    page = (WEB / "index.html").read_text(encoding="utf-8")
    html, body = (re.search(sel + r"\{margin:0;height:100%;[^}]*background:(#\w+)", page).group(1) for sel in ("\nhtml", "\nbody"))
    assert html == body


def test_committed_station_page_is_current():
    tmpl = (WEB / "station.tmpl.html").read_text(encoding="utf-8")
    assert (WEB / "index.html").read_text(encoding="utf-8") == render_station(tmpl)


def test_station_js_is_built_from_the_current_source_and_bundle():
    js = (WEB / "station.js").read_text(encoding="utf-8")
    assert js.startswith(station_banner(ROOT / "station" / "station.js", WEB / "ducks.json"))
    assert f"ducks.json?v={_h(WEB / 'ducks.json')}" in js and "__DUCKS_V__" not in js and "__DUCKS_CORE__" not in js
    assert (WEB / "ducks-core.json").read_text(encoding="utf-8").strip() in js  # the core ducks: no fetch before the first draw
    assert "ducks/" not in js.replace("ducks.json", "")  # every duck comes from the bundle
    assert "//" not in js.splitlines()[1][:2]  # minified: no comment lines


def test_replay_js_is_built_from_the_current_source_and_network():
    js = (WEB / "replay.js").read_text(encoding="utf-8")
    assert js.startswith(replay_banner(ROOT / "station" / "replay.js", ROOT / "network.json"))
    assert "__NET__" not in js and '"J03":"Usage dashboard"' in js
    assert "//" not in js.splitlines()[1][:2]  # minified


def test_replay_loads_only_when_the_visitor_opens_it():
    # first paint: the Replay button and the versioned module URL only; no events.json, no module preload
    page, hall = (WEB / "index.html").read_text(), (WEB / "hall.html").read_text()
    v = _h(WEB / "replay.js")
    for p in (page, hall):
        assert f'data-replay="replay.js?v={v}"' in p
        assert "events.json" not in p and "modulepreload" not in p
    assert '<button class="rb" id="zrp" type="button" aria-label="Replay"' in page
    src = (ROOT / "station" / "station.js").read_text()
    assert "import('./' + byId('top').dataset.replay)" in src and "fetch('events.json'" not in src
    app = (WEB / "app.js").read_text()
    assert 'import("./" + $("#top").dataset.replay)' in app and 'fetch("events.json"' not in app
    # one button style: every control of the zoom column and the deck is Raised (.rb), in the shared header
    assert len(re.findall(r'<button class="rb', page)) == 6  # Replay, +, -, Fit, Sound, Stop
    rp = (ROOT / "station" / "replay.js").read_text()
    assert rp.count('class="rb') == 2 and "<button" in rp  # transport (one template), hall LIVE; the speed is a fader
    assert 'type="range" id="rpsp"' in rp and 'id="rpct"' in rp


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
    header_hall = {"top", "title", "clock", "duck-status", "depmore"}
    assert station | header_hall <= ids
    assert not {"hall", "hallx", "hallframe", "tostation"} & ids  # the hall is its own page (2026-12-18): no frame here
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
    assert assets[0] == "hall.html"
    for a in assets[1:]:
        assert f'"{a}"' in hall, a  # the hall asks for the same versioned URLs, so the prefetch is a cache hit
    # a plain fetch: Cloudflare Speed Brain gives 503 to "Sec-Purpose: prefetch" requests that miss its cache
    assert 'rel = "prefetch"' not in page and "fetch(u, { priority: \"low\" })" in page


def test_hall_is_a_page_and_old_links_go_there():
    page, hall, js = (WEB / "index.html").read_text(), (WEB / "hall.html").read_text(), (WEB / "app.js").read_text()
    assert 'id="depmore" href="hall.html"' in page
    # old links (index.html#board, #map, #departures, #platforms) go to the hall page, first thing in the head
    head = page.split("<head>", 1)[1]
    assert head.index("location.replace(") < head.index("<title>")
    assert "/^#(board|map|departures|platforms)$/" in page
    # the hall page: its own scroll, navy bars at the top, the way back in the header
    assert 'viewport-fit=cover' in hall and '<meta name="theme-color" content="#00205B" media="(prefers-color-scheme: light)">' in hall
    assert '<a id="tostation" href="./">' in hall and '<span class="here">Departure hall</span>' in hall  # the sign names the place
    assert "traverseTo" in js and '"Escape"' in js
    for gone in ("embed", "hallframe", "postMessage", "hall:close", "frameGo", "inert", "PS.pause", "padding-bottom:110px"):
        for name, text in (("index.html", page), ("hall.html", hall), ("app.js", js), ("app.css", (WEB / "app.css").read_text())):
            assert gone not in text, (gone, name)
    assert "pause" not in (ROOT / "station" / "station.js").read_text()


def test_one_header_on_both_pages():
    # One source (header.tmpl.html): the same style and script in both heads, the same header apart from the slots.
    part = (WEB / "header.tmpl.html").read_text()
    # the pages carry the header script without its comments (_bare)
    head = re.sub(r"<script>.*?</script>", lambda m: _bare(m.group(0)), part[:part.index("<header ")].strip(), flags=re.S)
    page, hall = (WEB / "index.html").read_text(), (WEB / "hall.html").read_text()
    assert head in page and head in hall
    assert '<html lang="en" data-page="station">' in page and '<html lang="en" data-page="hall">' in hall
    top = lambda html: re.search(r'<header class="top" id="top"[^>]*>.*?</header>', html, re.S).group(0)
    a, b = top(page), top(hall)
    assert "eyebrow" not in a + b  # the mark stands alone in the bar (owner, 2026-12-19)
    assert re.sub(r'<a id="tostation".*?</a>\n', "", b).replace(' role="status"', "") == a
    # the move: a cross-document view transition, none for reduced motion, the header named so it stays
    assert "@media (prefers-reduced-motion:no-preference){@view-transition{navigation:auto}}" in head
    assert "view-transition-name:top" in head and "pagereveal" in head and "pageswap" in head


def test_duck_bundle_matches_the_manifest_and_the_lock():
    conf = json.loads((ROOT / "station" / "ducks.json").read_text())
    bundle = json.loads((WEB / "ducks.json").read_text())
    core = json.loads((WEB / "ducks-core.json").read_text())
    assert list(core) == conf["core"] and not set(core) & set(bundle)
    assert set(conf["core"]) == {"porter", "porter-new-data", "porter-sealed-new", "cargo-new", "cargo-new-sealed",
                                 "cargo-old", "cargo-old-sealed"}  # what the scene needs at the first draw (DUCK in station.js)
    src_js = (ROOT / "station" / "station.js").read_text(encoding="utf-8")
    assert set(re.findall(r"'([\w-]+)'", re.search(r"^const DUCK = \{(.*)\};$", src_js, re.M).group(1))) == set(conf["core"])
    lock = json.loads((ROOT / "stamps" / "duck-mascot.json").read_text())
    assert sorted(bundle) == sorted(conf["used"])
    assert lock["format"] == "stamp/1" and lock["source"] == "duck-mascot"
    assert all(n in lock["items"] for n in conf["core"] + conf["used"] + conf["header"])
    k = conf["k"]
    for name, svg in {**core, **bundle}.items():  # trimmed: no shadow, the kit's full square box at 1/k size
        assert svg.startswith(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {512 // k} {512 // k}">'), name
        assert "shadow" not in svg and "<polygon" not in svg and "z" not in svg.split(">", 1)[1], name  # m pairs, no z
    # the status ducks come once: inline in the header (the tight box), and station.js draws the scene copy from there
    assert conf["header"] == ["on-time", "departed", "maintenance", "delayed"]
    assert not set(conf["header"]) & set(bundle)
    page = (WEB / "index.html").read_text(encoding="utf-8")
    for name in conf["header"]:
        svg = (WEB / "ducks" / f"{name}.svg").read_text()
        assert svg.startswith('<svg xmlns="http://www.w3.org/2000/svg" viewBox="') and "<polygon" not in svg, name
        assert svg.split(">", 1)[1] in page, name  # the same paths inline
    src = (ROOT / "station" / "station.js").read_text(encoding="utf-8")
    assert f'viewBox="0 0 {512 // k} {512 // k}">\' + el.innerHTML' in src  # the full box again, as in the bundle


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


def test_station_and_hall_read_one_rule_for_shared_facts():
    # The next shuttle per platform, the next line train and the status duck: one pure rule in the header script (window.NB),
    # in both pages; tests/logic.test.mjs runs it on the board fixture and a fixed clock.
    page, hall, js = (WEB / "index.html").read_text(), (WEB / "hall.html").read_text(), (WEB / "app.js").read_text()
    for html in (page, hall):
        assert html.count("window.NB = (() => {") == 1 and "/* due:begin */" in html
    assert "NB.duck(b, Date.now())" in page and "function duckState" not in page
    assert "NB.shuttle(pid, board, now)" in js and "NB.nextLine(board, now)" in js and "NB.duck(b, now)" in js
    assert "function period(" not in js and "const nextAt" not in js
    # the scene tiles are NB.TILES in the same order: one coordinate row per tile
    src = (ROOT / "station" / "station.js").read_text(encoding="utf-8")
    hdr = (WEB / "header.tmpl.html").read_text(encoding="utf-8")
    xy = src.split("const SLOT_XY = [")[1].split("];")[0]
    tiles = hdr.split("const TILES = [")[1].split(".map(")[0]
    assert xy.count("['") == tiles.count('["p') == 23


def test_live_tab_title_is_wired_on_both_pages():
    # One title rule in the shared header script (tests/logic.test.mjs checks tabState); each page gives it its numbers.
    page, hall, js = (WEB / "index.html").read_text(), (WEB / "hall.html").read_text(), (WEB / "app.js").read_text()
    for html in (page, hall):
        assert "window.nowTop = " in html and "/* tab:begin */" in html and "/* age:begin */" in html
        assert re.search(r'<link rel="icon" href="duck\.svg\?v=[0-9a-f]{8}" type="image/svg\+xml">', html)  # calm: the plain duck
    assert "nowTop(b || null)" in page and "nowTop(board)" in js and "document.title" not in js  # one rule, no waiting count
    # one age rule (NB.age): no page keeps its own "board old" limit or its own board fetch
    assert "OLD_MIN" not in page + js and "fetch(\"board.json\"" not in js and "NB.load()" in js
    src = (ROOT / "station" / "station.js").read_text(encoding="utf-8")
    # quiet station: carry and clear holds the shuttle (busy hook) with a time limit; a hidden tab polls the board once a
    # minute and its scene stays paused (no work without frames)
    assert "busy: t => t.pending > 0 && NOW - t.loadAt < 90000" in src
    assert "Date.now() - lastPoll < 55000" in src and "document.hidden) return;" not in src
    assert "porter-old-data" not in src and "porter-sealed-old" not in src  # delivered cargo has no duck


def test_parcels_crew_follow_sound_and_signs_are_wired():
    page = (WEB / "index.html").read_text()
    src = (ROOT / "station" / "station.js").read_text(encoding="utf-8")
    # parcels wait on their tiles (sl.box); two crew ducks per platform load the shuttles; no hidden tile porters
    assert "const waitsOn = sl => sl.box === 1;" in src and "sl.box = 1; sl.refreshed = d.cargo.at" in src
    assert "for (const k of [0, 1])" in src and "d.crew = c" in src
    assert "d.hidden" not in src and "FADE_MS" not in src and "homeTile" not in src
    # follow mode: the chip with the line code, one sentence and a raised Stop button; it is in the tab order
    assert '<div class="fol" id="fol" aria-live="polite" hidden><button id="folt" type="button"></button><button class="rb" id="fols" type="button">Stop</button></div>' in page
    assert "function folTick(dt)" in src and "work(dt); folTick(dt);" in src
    # sound: on by default; the Mute toggle in the zoom column (pressed = muted), remembered; Web Audio only (no audio files), silent while hidden
    assert '<button class="rb" id="zsnd" type="button" aria-pressed="false" aria-label="Mute" title="Mute">' in page
    assert "SKEY = 'station2-mute'" in src and "localStorage.getItem(SKEY) !== '1'" in src and "if (document.hidden || !SND" in src
    assert not re.search(r"\.(mp3|ogg|wav|m4a)\b", src + page)
    # destination signs: LED plates on the portal hoods, with cards (BOARDS entries)
    assert "{ id: 's1', plane: 'i', f: SITE_I" in src and "{ id: 's2', plane: 'j', f: GI_J" in src


def test_shuttles_only_for_due_cargo_tile_cargo_and_crew_spots():
    src = (ROOT / "station" / "station.js").read_text(encoding="utf-8")
    # one rule (due) for "a shuttle comes" and "the shuttle takes it" (tests/logic.test.mjs checks the rule itself)
    assert "if (!SL.some(sl => sl.pid === pid && due(sl))) return;" in src
    assert "if (sl.pid !== pid || !due(sl)) continue;" in src
    # the rule is the one of both pages (header script NB, tests/logic.test.mjs): the scene follows the data, so the station
    # and the hall show the same next shuttle; no scene-only state (sl.checked) and no local copy of the tables
    assert "const due = sl => waitsOn(sl) && !!BOARD && NB.takenAt(sl, BOARD, NOW) >= sl.refreshed;" in src
    assert "sl.checked" not in src and "const LINE_STATIONS" not in src and "Open-Meteo" not in src
    assert "const nextDue = pid => NB.shuttle(pid, BOARD, NOW);" in src and "nextDeparture" not in src
    assert "now boarding" not in src  # the panel shows the data answer; the plates show the shuttle that stands there
    assert "NB.nextLine(BOARD, NOW)" in src
    # tile cargo is the kit cargo of the data porters (no canvas carton): new while it waits (sl.box), old when delivered
    # (sl.taken, drawn only after the crew put it in); sealed for line J
    assert "n: 'cargo-new', ns: 'cargo-new-sealed', o: 'cargo-old', os: 'cargo-old-sealed' }" in src
    assert "duckRaster[(sl.box ? 'n' : 'o') + (sl.sealed ? 's' : '')]" in src and "if (sl.box || sl.taken) items.push(" in src
    assert "sl.ops" not in src and "sl.dops" not in src
    assert "t.pending--; sl.taken = NOW;" in src
    # platform 2 crew: behind the last front tiles, each with its own way to the edge (the last gap, or past the last tile)
    assert "at: k => [11.4 + k * 1.85, 12.25], via: k => [11.4 + k * 1.85, EDGE_J]" in src
