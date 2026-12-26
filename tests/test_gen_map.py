import pathlib
import base64
import hashlib
import re
import xml.etree.ElementTree as ET

import pytest

from board.model import load_network
from gen.gen_map import _plen, _where, render_strip, render_svg

ROOT = pathlib.Path(__file__).resolve().parent.parent
YELLOW = "#FFDC00"
# Yellow text is allowed only on a dark tile: Central (navy), Glance (navy) and ink (black).
DARK_TILES = {"hub-central": "#00205B", "term-glance": "#00205B", "term-ink": "#000"}
SVG_NS = "{http://www.w3.org/2000/svg}"


@pytest.fixture(scope="module")
def net():
    return load_network(str(ROOT / "network.json"))


@pytest.fixture(scope="module")
def svg(net):
    return render_svg(net)


@pytest.fixture(scope="module")
def strip(net):
    return render_strip(net)


def _ids(svg):
    return {el.get("id"): el for el in ET.fromstring(svg).iter() if el.get("id")}


def test_every_station_has_hook(net, svg, strip):
    ids = _ids(svg)
    for sid in net.stations:
        g = ids.get(f"st-{sid}")
        assert g is not None, sid
        ages = [t for t in g.iter(SVG_NS + "text") if t.get("class") == "age"]
        assert len(ages) == 1, sid
        li = re.search(rf'<li [^>]*data-station="{sid}"[^>]*>(.*?)</li>', strip, re.S)
        assert li, sid
        assert '<span class="age"></span>' in li.group(1), sid


def test_every_line_has_path(net, svg, strip):
    ids = _ids(svg)
    for lid in net.lines:
        el = ids.get(f"line-{lid}")
        assert el is not None and el.tag == SVG_NS + "path", lid
        assert el.get("d", "").startswith("M"), lid
        has_stations = any(st.line == lid for st in net.stations.values())
        assert (f'<details class="line" data-line="{lid}">' in strip) == has_stations, lid


def test_page_hooks(net, svg):
    root = ET.fromstring(svg)
    ids = _ids(svg)
    assert ids["countdown"].tag == SVG_NS + "text"
    assert ids["central-name"].tag == SVG_NS + "text"
    assert ids["central-name"].text == "CENTRAL STATION"
    assert "now.py" in "".join(ids["hub-central"].itertext())
    assert ids["next-train"].tag == SVG_NS + "text" and ids["trunk-note"].tag == SVG_NS + "text"
    yard = "".join(ids["hub-yard"].itertext())
    assert "Feeds Yard" in yard and "shared data folder" in yard
    assert "depot-fib" in ids
    for t in ("site", "glance", "ink"):
        assert f"term-{t}" in ids
    trains = {g.get("data-line") for g in root.iter(SVG_NS + "g") if g.get("class") == "train"}
    # timed lines, plus the freight train of the sealed line J
    assert trains == {lid for lid, ln in net.lines.items() if ln.every_s or ln.cron} | {"J"}
    assert {"X1", "X2"} <= trains


def test_pax_only_in_site_terminus(svg):
    # Passengers exist only for the site; Glance and ink hold a subtitle.
    def pax_in(el):
        return [t for t in el.iter(SVG_NS + "text") if "pax" in (t.get("class") or "").split()]
    ids = _ids(svg)
    assert len(pax_in(ET.fromstring(svg))) == 1
    assert len(pax_in(ids["term-site"])) == 1
    assert not (pax_in(ids["term-site"])[0].text or "")  # the page writes the count
    for tid, words in (("site", "PLATFORM 1 htunteza.com the public site"),
                       ("glance", "PLATFORM 2A Glance reads the Feeds Yard"), ("ink", "PLATFORM 2B ink reads the Feeds Yard")):
        assert " ".join(t.text or "" for t in ids[f"term-{tid}"].iter(SVG_NS + "text")).strip() == words


def test_no_yellow_text_on_light_ground(svg):
    root = ET.fromstring(svg)
    for style in root.iter(SVG_NS + "style"):
        assert YELLOW.lower() not in (style.text or "").lower()
    dark = set()
    ids = {el.get("id"): el for el in root.iter() if el.get("id")}
    for gid, fill in DARK_TILES.items():
        g = ids[gid]
        assert g.find(SVG_NS + "rect").get("fill") == fill, gid
        dark |= {id(t) for t in g.iter()}
    seen = 0
    for t in root.iter():
        if t.tag not in (SVG_NS + "text", SVG_NS + "tspan"):
            continue
        if YELLOW.lower() in (t.get("fill", "") + t.get("style", "")).lower():
            assert id(t) in dark, ET.tostring(t)
            seen += 1
    assert seen == 4  # Central name and countdown, PLATFORM 2, PLATFORM 3


def test_wagon_names_not_on_map(net, svg, strip):
    for st in net.stations.values():
        if st.sealed:
            assert st.wagon not in svg, st.id
            assert st.wagon not in strip, st.id
            assert st.name.replace("&", "&amp;") in svg, st.id


def _li(strip, sid):
    return re.search(rf'<li [^>]*data-station="{sid}"[^>]*>(.*?)</li>', strip, re.S).group(1)


def test_strip_readers(strip):
    def li(sid):
        return _li(strip, sid)
    assert "tg-site" in li("X01") and "tg-glance" in li("X01") and "tg-ink" in li("X01")
    assert "tg-site" in li("X02") and "tg-glance" not in li("X02")
    assert "tg-glance" in li("J04") and "tg-ink" not in li("J04") and "tg-site" not in li("J04")
    assert "tg-ink" in li("F01") and "tg-glance" not in li("F01")
    assert ">web</span>" in li("X01") and ">dash</span>" in li("X01") and ">ink</span>" in li("X01")
    assert "style=" not in strip


def test_phone_list_is_one_details_per_line(net, strip):
    blocks = dict(re.findall(r'<details class="line" data-line="(\w+)">(.*?)</details>', strip, re.S))
    assert list(blocks) == [lid for lid in net.lines if any(st.line == lid for st in net.stations.values())]
    assert "<section" not in strip and " open" not in strip  # every line starts folded

    def summary(lid):
        return re.search(r"<summary>(.*?)</summary>", blocks[lid], re.S).group(1)
    for lid, body in blocks.items():
        sm = summary(lid)
        assert f'<span class="bullet">{lid}</span>' in sm, lid
        assert f'<h3 class="line-name">{net.lines[lid].display.replace("&", "&amp;")}</h3>' in sm, lid
        assert sm.count('<span class="sum-age"></span>') == 1 and '<i class="chev"></i>' in sm, lid
        assert body.count("<li ") == sum(1 for st in net.stations.values() if st.line == lid), lid
        assert f'<p class="lcap">{net.lines[lid].caption.replace("&", "&amp;")}</p>' in body, lid
    assert "8 stops · oldest <" in summary("F")
    assert "1 stop · <" in summary("A")
    assert "1 stop · <" in summary("L")
    assert "10 sealed · <" in summary("J") and "7 sealed · <" in summary("W")
    assert "3 stops · oldest <" in summary("Y")  # one sealed, two public
    # station rows: name, subtitle, tags, age; indented stops are marked
    assert '<span class="name">Open-Meteo</span><span class="sb">weather</span>' in _li(strip, "F01")
    assert 'class="stop ind"' in re.search(r'<li [^>]*data-station="H02a"[^>]*>', strip).group(0)


def test_sealed_stations_have_no_subtitle(net, svg, strip):
    ids = _ids(svg)
    for st in net.stations.values():
        tspans = [t.get("class") for t in ids[f"st-{st.id}"].iter(SVG_NS + "tspan")]
        if st.sealed:
            assert "sb" not in tspans, st.id
            assert 'class="sb"' not in _li(strip, st.id), st.id
        elif st.subtitle:
            assert tspans == ["sb"], st.id
            assert f'<span class="sb">{st.subtitle}</span>' in _li(strip, st.id), st.id


def test_lines_are_solid_with_one_colour_each(net, svg):
    ids = _ids(svg)
    colours = [ln.colour.upper() for ln in net.lines.values()]
    assert len(set(colours)) == len(colours)
    for lid, ln in net.lines.items():
        el = ids[f"line-{lid}"]
        assert el.get("stroke") == ln.colour and el.get("stroke-dasharray") is None, lid
        assert ln.pattern == "solid", lid


def test_line_captions(net, svg):
    caps = [t.text for t in ET.fromstring(svg).iter(SVG_NS + "text") if (t.get("class") or "") == "lc"]
    for want in ("FEEDS · weather, air, sport, news, space", "NOW PLAYING · 5 min", "NORTHERN LIGHTS · 15 min",
                 "WATCHING AND READING · hourly", "PAPERS AND CITATIONS · 6 h", "CODE · 6 h", "PRIVATE SERVICES · sealed",
                 "LAPTOP JOBS · sealed", "PUBLIC HOLIDAYS", "HOME-ONLY JOBS", "WHERE I AM"):
        assert caps.count(want) == 1, want


def test_station_tables_line_up(net, svg):
    ids = _ids(svg)

    def row(sid):
        g = ids[f"st-{sid}"]
        age = next(t for t in g.iter(SVG_NS + "text") if t.get("class") == "age")
        tags = [(u.get("href"), float(u.get("x"))) for u in g.iter(SVG_NS + "use")]
        return float(age.get("x")), tags
    # one line block: the same age column and the same tag column
    for block in (["F01", "F02", "F03", "F04", "F05", "F06", "F07", "F08"], ["J01", "J05", "J09"], ["H01", "H02a", "H04"]):
        assert len({row(s)[0] for s in block}) == 1, block
        assert len({row(s)[1][0][1] for s in block}) == 1, block
    # the reader tags are the readers of the station: web, dash, ink
    sym = {"site": "#tw", "glance": "#td", "ink": "#ti"}
    for st in net.stations.values():
        assert [h for h, _ in row(st.id)[1]] == [sym[r] for r in net.station_readers(st)], st.id
    assert [h for h, _ in row("X01")[1]] == ["#tw", "#td", "#ti"]
    assert row("W03")[1] == []
    # station rows of a block are 30 px apart
    assert net.stations["F01"].y - net.stations["F02"].y == 30


def test_legend_is_one_row(svg):
    g = _ids(svg)["legend"]
    texts = [t for t in g.iter(SVG_NS + "text")]
    assert len({t.get("y") for t in texts}) == 1
    assert [t.text for t in texts] == ["stop", "interchange", "sealed: name and time only", "reads a hub", "read by",
                                       "htunteza.com", "Glance", "e-ink tablet"]
    assert [u.get("href") for u in g.iter(SVG_NS + "use")] == ["#tw", "#td", "#ti"]


def test_svg_under_48kb(svg):
    assert len(svg.encode("utf-8")) <= 48 * 1024
    assert len((ROOT / "web" / "map-wide.svg").read_bytes()) <= 48 * 1024


def test_committed_map_and_strip_are_current(svg, strip):
    assert (ROOT / "web" / "map-wide.svg").read_text(encoding="utf-8") == svg
    assert (ROOT / "web" / "strip.html").read_text(encoding="utf-8") == strip


def test_index_inlines_map_and_strip(net, svg, strip):
    from gen.gen_map import render_hall
    tmpl = (ROOT / "web" / "hall.tmpl.html").read_text(encoding="utf-8")
    page = render_hall(net, tmpl)
    for mark in ("<!--MAP-->", "<!--STRIP-->", "/*LINECSS*/"):
        assert mark in tmpl and mark not in page, mark
    assert svg.strip() in page and strip.strip() in page
    for lid, ln in net.lines.items():
        assert f'[data-line="{lid}"]{{--c:{ln.colour}}}' in page, lid
    for mark in ("<!--ROWS-->", "<!--OTHER-->", "<!--NOTHER-->", "<!--CALL1-->", "<!--CALL2-->", "<!--CALL3-->"):
        assert mark in tmpl and mark not in page, mark
    for hook in HALL_HOOKS:
        assert page.count(f'id="{hook}"') == 1, hook
    for st in net.stations.values():
        if st.sealed:
            assert st.wagon not in page, st.id


def test_committed_index_is_current(net):
    from gen.gen_map import render_hall
    tmpl = (ROOT / "web" / "hall.tmpl.html").read_text(encoding="utf-8")
    assert (ROOT / "web" / "hall.html").read_text(encoding="utf-8") == render_hall(net, tmpl)


# Revision 2 (mockup A4): the ids that app.js fills. CLAUDE.md lists them.
HALL_HOOKS = ("top", "title", "clock", "status", "duck-status", "status-line", "status-main", "status-sub",
              "info", "info-n", "departures", "next-dep", "board-rows", "other", "other-rows", "arrivals",
              "arr-sum", "arr-rows", "platforms", "plat-1", "plat-2", "plat-3",
              "stat-pax", "stat-bots", "stat-ontime", "stat-lines", "fullmap", "mapframe", "map")
STATUS_DUCKS = ("on-time", "departed", "maintenance", "delayed")


def _page_root():
    """The page as an element tree. The page is well-formed apart from the void tags and the doctype."""
    html = _web("hall.html").split("<body>", 1)[1].split("</body>", 1)[0]
    html = re.sub(r"<(img|use|meta|link)\b([^>]*?)/?>", r"<\1\2/>", html).replace(' hidden>', ' hidden="">')
    return ET.fromstring("<body>" + html.replace(" open>", ' open="">') + "</body>")


def _cls(el):
    return (el.get("class") or "").split()


def test_hall_sections_and_hooks():
    # H1: header, sign band, information line, board, platforms, stats, wall map. No ticker band.
    page, css, js = _web("hall.html"), _web("app.css"), _web("app.js")
    for old in ("ticker", "belt", 'id="dep"', 'id="c-pax"', 'class="hubs"'):
        assert old not in page, old
    assert "ticker" not in css and "#ticker" not in js
    order = [page.index(m) for m in ('id="top"', 'class="sign"', 'id="info"', 'id="departures"', 'id="platforms"',
                                     'id="stat-pax"', 'id="mapframe"')]
    assert order == sorted(order)
    for href in ("#departures", "#platforms", "#map"):
        assert f'<a class="it" href="{href}">' in page, href
    root = _page_root()
    ids = {el.get("id"): el for el in root.iter() if el.get("id")}
    for n in (1, 2, 3):
        tile = ids[f"plat-{n}"]
        have = {c for el in tile.iter() for c in _cls(el)}
        assert {"due", "next-time", "countdown", "calling"} <= have, n  # the next shuttle (NB.shuttle), not a line train
    have = {c for el in ids["next-dep"].iter() for c in _cls(el)}
    assert {"next-name", "next-time", "countdown", "chip", "lamps"} <= have
    assert len(ids["clock"]) == 5  # HH:MM flip cells
    for d in ("other", "arrivals"):  # open in the markup (desktop without script); app.js folds them on the phone
        assert ids[d].tag == "details" and "fold" in _cls(ids[d]) and ids[d].get("open") is not None
    assert "d.open = wide.matches" in js
    for hook in HALL_HOOKS:
        if hook not in ("top", "departures", "platforms", "map", "status-line", "duck-status", "other", "plat-1",
                        "plat-2", "plat-3"):
            assert hook in js, hook
    assert '$("#plat-" + (k + 1))' in js and "NB.shuttle(pid, board, now)" in js


def test_board_rows_follow_the_network(net):
    from gen.gen_map import FLAP_CELLS, board_lines
    root = _page_root()
    ids = {el.get("id"): el for el in root.iter() if el.get("id")}
    timed, other = board_lines(net)
    assert [ln.id for ln in timed] == [li.get("data-line") for li in ids["board-rows"]]
    assert [ln.id for ln in other] == [li.get("data-line") for li in ids["other-rows"]]
    assert {ln.id for ln in timed} == {lid for lid, ln in net.lines.items() if ln.every_s or ln.cron}
    assert "S" not in {ln.id for ln in timed + other}  # the trunk has no row
    for li in list(ids["board-rows"]) + list(ids["other-rows"]):
        ln = net.lines[li.get("data-line")]
        assert len(ln.board) <= FLAP_CELLS, ln.id
        flaps = [el for el in li.iter("span") if "flap" in _cls(el)]
        assert [len(f) for f in flaps] == [5, FLAP_CELLS]
        assert "".join(b.text for b in flaps[1]).rstrip() == ln.board
        lamps = next(el for el in li.iter("span") if "lamps" in _cls(el))
        code = {"1": 1, "2A": 2, "2B": 3}  # Glance and ink share platform 2
        assert [code[b.text] for b in lamps if "on" in _cls(b)] == net.readers(ln.id), ln.id  # H2
        assert [b.text for b in lamps] == ["1", "2A", "2B"]
        rem = next(el for el in li.iter("em") if "rem" in _cls(el))
        assert not (rem.text or "") and len(rem) == 0  # the page writes the remark
        mine = [st for st in net.stations.values() if st.line == ln.id]
        sealed = bool(mine) and all(st.sealed for st in mine)
        assert ("sl" in _cls(li)) == sealed, ln.id
    for n in (1, 2, 3):
        call = next(el for el in ids[f"plat-{n}"].iter("div") if "calling" in _cls(el))
        assert {b.get("data-line") for b in call} == {ln.id for ln in timed + other if n in net.readers(ln.id)}, n


def test_ducks():
    # H5: one status duck beside the time (four files, one shown) and one train-spotter duck.
    page, css, js = _web("hall.html"), _web("app.css"), _web("app.js")
    root = _page_root()
    imgs = [el for el in root.iter("img")]
    slot = next(el for el in root.iter() if el.get("id") == "duck-status")
    assert slot.get("data-state") == "on-time"
    assert [i.get("data-duck") for i in slot] == list(STATUS_DUCKS)  # inline SVG, as on the station (header.tmpl.html)
    spot = [i for i in imgs if "spot" in _cls(i)]
    assert len(spot) == 1 and spot[0].get("src").startswith("data:image/svg+xml;base64,")
    assert len(imgs) == 1
    files = sorted(p.name for p in (ROOT / "web" / "ducks").iterdir())
    assert files == sorted(f"{n}.svg" for n in STATUS_DUCKS + ("train-spotter",))
    for name in files:
        data = (ROOT / "web" / "ducks" / name).read_bytes()
        assert len(data) <= 6000, name
        ET.fromstring(data)
        # the live Caddy allowlist has no /ducks/*: the page inlines each duck (status ducks as SVG, the spotter as a data URI)
        if name == "train-spotter.svg":
            assert base64.b64encode(data).decode() in page, name
        else:
            assert f'<svg data-duck="{name[:-4]}" aria-hidden="true" ' in page, name
    assert 'src="ducks/' not in page
    # only the duck of the current state shows
    head = _web("header.tmpl.html")
    assert "#duck-status svg{display:none" in head
    for n in STATUS_DUCKS:
        assert f"#duck-status[data-state={n}] [data-duck={n}]" in head, n
    assert js.count("setInterval(") == 2
    assert '<link rel="icon" href="duck.svg?v=' in page


def test_phone_layout_rules():
    css = _web("app.css")
    phone = css[css.index("@media (max-width:760px){"):css.index("@media (prefers-reduced-motion")]
    wide = css[:css.index("@media (max-width:760px){")]
    # the phone parts are hidden on the desktop; the wide parts are hidden on the phone
    assert ".status,.next,.then,.mh,.strips,.full{display:none}" in wide
    for part in (".sign", ".hd", ".poster", ".calling"):
        assert part + "," in phone.split("{display:none}")[0], part
    assert ".mapframe.open{display:block" in phone
    assert "text-overflow:ellipsis" in re.search(r"#info\{([^}]*)\}", phone).group(1)
    assert ".plats{grid-template-columns:repeat(3," in phone and ".stats{grid-template-columns:1fr 1fr" in phone
    # map text classes must not meet a page rule (the map uses .m, .w, .big, .sub, .mono and .note)
    for cls in ("m", "w", "big", "sub", "mono", "note"):
        assert not re.search(r"(^|[,}\s])\." + cls + r"[\s,{.:>\[]", wide), cls


def test_hall_spacing_rules():
    # 2026-12-19 refinement: the platform code is one word ("2A", not "A 2" on the phone); a narrow board gets smaller
    # flap cells, so no width from 761 px up scrolls sideways; a sign rule separates two links, with none after the last.
    page, css = _web("hall.html"), _web("app.css")
    for code in ("<b>1</b>", "<b>2<i>A</i></b>", "<b>2<i>B</i></b>"):
        assert f'<div class="num"><small>Platform</small>{code}</div>' in page, code
    assert "row-reverse" not in css
    assert ".board{container:board/inline-size}" in css and "@container board (max-width:775px){" in css
    assert ".sign .wrap>.it:last-of-type{border-right:0}" in css


def test_no_chevron_trail(svg):
    ids = _ids(svg)
    assert not [i for i in ids if i.startswith("flow")]
    assert "data flows this way" not in svg


def test_arrowheads_only_into_hubs_and_termini(net, svg):
    ids = _ids(svg)
    heads = {i for i in ids if i.startswith("head-")}
    # a line that enters Central, a terminus or the fib hub has one; the yard ring and a buffer stop have none
    want = {f"head-{lid}" for lid, ln in net.lines.items() if ln.to not in (None, "yard")}
    want |= {f"head-{k.id}" for k in net.links if k.to != "yard"}
    assert heads == want
    assert {"head-F", "head-J", "head-Y"}.isdisjoint(heads)
    assert {"head-W", "head-yard-central", "head-yard-central-A", "head-J10-spur", "head-X1", "head-X2"} <= heads
    assert "head-S" not in heads and "head-A" not in heads  # A ends in the yard; its train leaves by its link
    for lid, ln in net.lines.items():
        if f"head-{lid}" in heads:  # the tip sits on the end of the path
            x, y = ln.path[-1]
            assert ids[f"head-{lid}"].get("d").startswith(f"M{x} {y}L"), lid


def test_buffer_stop_and_note(net, svg):
    root = ET.fromstring(svg)
    stops = [el for el in root.iter(SVG_NS + "path") if el.get("class") == "buf"]
    assert len(stops) == 1  # line Y ends at a buffer stop
    assert net.lines["Y"].to is None
    assert "buffer stop · data stays home" in svg


def test_new_station_hooks(net, svg, strip):
    ids = _ids(svg)
    for sid in ("W01", "W02", "W03", "W04", "W05", "W06", "W07", "Y01", "Y02", "Y03"):
        assert f"st-{sid}" in ids, sid
        assert f'data-station="{sid}"' in strip, sid
    assert '<details class="line" data-line="W">' in strip
    assert '<details class="line" data-line="Y">' in strip
    assert "depot-fib" in ids
    assert "Laptop (fib)" in " ".join(ids["depot-fib"].itertext())


def test_outward_stations_carry_an_onward_note(net, svg, strip):
    # W01 and W07 push out of fib: a small arrow note beside the name on the map and in the list.
    assert {s.id: s.onward for s in net.stations.values() if s.onward} == {
        "W01": "to Google Drive", "W07": "on to Usage dashboard"}
    ids = _ids(svg)
    for sid, note in {"W01": "→ Google Drive", "W07": "→ on to Usage dashboard"}.items():
        spans = [(t.get("class"), t.text) for t in ids[f"st-{sid}"].iter(SVG_NS + "tspan")]
        assert spans == [("on", note)], sid  # a note, not a subtitle
        assert f'<span class="on">{note}</span>' in _li(strip, sid), sid


def _web(name):
    return (ROOT / "web" / name).read_text(encoding="utf-8")


def test_theme_colour_and_sticky_header():
    # Owner decision R5: navy browser chrome; the header stays on top.
    for page in (_web("hall.html"), _web("hall.tmpl.html")):
        assert '<meta name="theme-color" content="#00205B" media="(prefers-color-scheme: light)">' in page
        assert '<meta name="theme-color" content="#1D3F85" media="(prefers-color-scheme: dark)">' in page
    css = _web("app.css")
    top = re.search(r"\.top\{([^}]*)\}", _web("header.tmpl.html")).group(1)  # one header for both pages
    assert "position:sticky" in top and "top:0" in top and "z-index:" in top
    assert "scroll-padding-top" in css
    assert "position:fixed" not in css  # no fixed bar, top or bottom


def test_no_sealed_wagons_card():
    # Owner decision R6: the Sealed Wagons tile is gone from the markup, the styles and the script.
    for page in (_web("hall.html"), _web("hall.tmpl.html")):
        assert "Sealed wagons" not in page
        assert 'id="wagons"' not in page and 'class="sealed"' not in page and "data-fib" not in page
    css, js = _web("app.css"), _web("app.js")
    assert "#wagons" not in css and "#wagons" not in js
    assert "\n.sealed" not in css  # `.sealed .mk` stays: it marks a sealed station
    assert "data-fib" not in js


def test_freight_train_carries_a_wagon_hook(net, svg):
    root = ET.fromstring(svg)
    trains = {g.get("data-line"): g for g in root.iter(SVG_NS + "g") if g.get("class") == "train"}
    hooks = {lid: [t for t in g.iter(SVG_NS + "text") if t.get("class") == "wg"] for lid, g in trains.items()}
    assert [lid for lid, h in hooks.items() if h] == ["J"]
    assert len(hooks["J"]) == 1 and not (hooks["J"][0].text or "")  # the page writes the code name
    # J has no timetable: the train is parked in a clear stretch, away from every J station
    style = trains["J"].get("style")
    share = float(re.search(r"offset-distance:([\d.]+)%", style).group(1)) / 100
    (x0, y0), (x1, y1) = net.lines["J"].path[0], net.lines["J"].path[-1]
    tx, ty = x0 + (x1 - x0) * share, y0 + (y1 - y0) * share
    assert 0 < share < 1
    for st in net.stations.values():
        if st.line == "J":
            assert abs(tx - st.x) + abs(ty - st.y) >= 30, st.id
    js, css = _web("app.js"), _web("app.css")
    assert ".wagon" in js and ".wg" in js and "dataset.wagon" in js
    assert "attr(data-wagon)" in css
    assert "innerHTML" not in js  # the board rows come from the generator; the page writes text only


def test_closed_and_maintenance_hooks(net, svg):
    ids = _ids(svg)
    # every line sits in a group that takes the line state (a closed line turns grey and dashed)
    for lid in net.lines:
        g = ids.get(f"ln-{lid}")
        assert g is not None and g.tag == SVG_NS + "g", lid
        assert ids[f"line-{lid}"] in list(g), lid
    # the fib hub holds two state rows: "LINE CLOSED" and "laptop off"
    rows = [t for t in ids["depot-fib"].iter(SVG_NS + "text") if "state" in (t.get("class") or "").split()]
    assert len(rows) == 2
    js, css = _web("app.js"), _web("app.css")
    assert "LINE CLOSED" in js and "laptop off" in js and 'fib[1] = "MAINTENANCE"' in js
    assert js.count("setInterval(") == 2
    for rule in ('#map [data-state=closed]>.ln', '#depot-fib[data-state=closed]', '#map [data-state=maintenance] .mark',
                 '.line[data-state=closed] .sum::before{content:"CLOSED"',
                 '.line[data-state=maintenance] .sum::before{content:"MAINTENANCE"'):
        assert rule in css, rule


def test_index_assets_carry_current_hash():
    import hashlib
    html = (ROOT / "web" / "hall.html").read_text(encoding="utf-8")
    for name in ("app.js", "app.css"):
        h = hashlib.sha256((ROOT / "web" / name).read_bytes()).hexdigest()[:8]
        assert f'{name}?v={h}"' in html, name


def test_live_behaviour_static_checks():
    # Revision 2 task 4: what app.js must hold. The behaviour itself is checked with screenshots.
    js, css = _web("app.js"), _web("app.css")
    assert js.count("setInterval(") == 2
    for bad in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write"):
        assert bad not in js, bad
    hdr = (ROOT / "web" / "header.tmpl.html").read_text(encoding="utf-8")
    for duck in STATUS_DUCKS:  # every status duck can be chosen (the rule of both pages, NB.duck in the header script)
        assert f'"{duck}"' in hdr.split("function duck(")[1].split("/* due:end */")[0], duck
    assert 'el.dataset.state = duck' in js
    for remark in ("BOARDING", "ON TIME", "DELAYED", "TOMORROW", "CLOSED", "MAINTENANCE", "DEPARTED"):
        assert f'"{remark}"' in js, remark
    for words in ("lines running", "1 line delayed: ", " lines delayed", "Laptop jobs closed: the laptop is off.",
                  ": maintenance", "closed · laptop off", '"sealed · "', "li.dataset.verb"):
        assert words in js, words
    # BOARDING comes from the clock only (next run in 60 s or less), never from the polled train share
    assert "train > 0.9" not in js and ".train >" not in js
    assert 't - now >= 0 && t - now <= 60000 ? "BOARDING"' in js and js.count('"BOARDING"') == 1
    # only lines of the Departures board can depart; the maintenance text names the owner line
    assert "!!onBoard[l.id] &&" in js
    assert 'owner + ": maintenance" : "MAINTENANCE"' in js and '"Laptop jobs"' not in js
    # the information line turns on the 1 s tick, and stands still under reduced motion
    assert "beat / 8" in js and "beat++" in js and "message ${i + 1} of ${n}" in js
    assert "prefers-reduced-motion" in js and "if (still.matches) return;" in js
    assert "#info.sw{animation:fade" in css and ".flap b.f,#info.sw{animation:none}" in css


def test_departure_logic_node():
    """The pure departure rules in app.js (tests/logic.test.mjs, node --test). Skipped when node is missing."""
    import shutil, subprocess
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    root = pathlib.Path(__file__).resolve().parent.parent
    r = subprocess.run([node, "--test", "tests/logic.test.mjs"], cwd=root, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_replay_logic_node():
    """The pure replay part of web/replay.js (tests/replay.test.mjs, node --test): boardAt, wxAt, the event jumps."""
    import shutil, subprocess
    node = shutil.which("node") or str(pathlib.Path.home() / ".config/nvm/versions/node/v25.9.0/bin/node")
    if not pathlib.Path(node).exists():
        pytest.skip("node not installed")
    root = pathlib.Path(__file__).resolve().parent.parent
    r = subprocess.run([node, "--test", "tests/replay.test.mjs"], cwd=root, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_stops_run_from_most_to_least_frequent():
    """On each line the most frequent stop sits next to the hub and the least frequent stop is the furthest.

    A buffer-stop line (to: null) counts from the start of its path. The list order (network.json,
    the phone list) is the same order. Stops off the main path (the J10 spur) are not in the check.
    """
    net = load_network(str(ROOT / "network.json"))
    for ln in net.lines.values():
        total = _plen(ln.path)
        mine = [st for st in net.stations.values() if st.line == ln.id and _where(ln.path, st.x, st.y) is not None]
        if len(mine) < 2:
            continue
        def hub(st):
            w = _where(ln.path, st.x, st.y)
            return w if ln.to is None else total - w
        assert all(st.refresh_s for st in mine), ln.id
        assert mine == sorted(mine, key=hub), f"{ln.id}: list order is not hub-nearest first"
        assert [st.refresh_s for st in mine] == sorted(st.refresh_s for st in mine), \
            f"{ln.id}: a rarer stop sits nearer the hub than a more frequent one"


def test_yard_train_row_has_one_wagon_per_stop_hub_nearest_first():
    net = load_network(str(ROOT / "network.json"))
    html = (ROOT / "web" / "hall.html").read_text()
    row = re.search(r'<li class="row" data-line="F"[^>]*>.*?</li>', html, re.S).group(0)
    assert re.findall(r'data-st="(\w+)"', row) == [st.id for st in net.wagon_stops("F")]
    assert [st.id for st in net.wagon_stops("F")][0] == "F05" and len(net.wagon_stops("F")) == 8
    # only the yard train has wagons
    assert html.count('class="wagons"') == 2  # the Feeds and Northern lights trains


def test_read_links_are_dashed_and_carry_no_train(net, svg):
    g = _ids(svg)["reads"]
    paths = list(g.iter(SVG_NS + "path"))
    assert len(paths) == len(net.reads) == 1 and all(p.get("stroke-dasharray") for p in paths)
    assert [t.text for t in g.iter(SVG_NS + "text")] == ["site reads Central"]
    assert not any(t.get("data-line") == "S" for t in ET.fromstring(svg).iter(SVG_NS + "g"))


def test_other_service_rows_say_how_the_cargo_moves():
    html = (ROOT / "web" / "hall.html").read_text()
    verbs = dict(re.findall(r'<li class="row[^"]*" data-line="(\w+)" data-verb="(\w+)"', html))
    assert {k: verbs[k] for k in ("P", "J", "W", "Y")} == {"P": "arrived", "J": "loaded", "W": "pushed", "Y": "loaded"}
