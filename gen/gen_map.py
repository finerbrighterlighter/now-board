"""Map generator for now_board: network.json -> web/map-wide.svg, web/strip.html, web/hall.html; station -> web/index.html, web/station.js.

Stdlib only. The drawing follows mockup A4 (the departure hall wall map): solid lines, a caption on
each line, station tables (name, grey subtitle, age column, reader tags) and one legend row.
The page updates the output by element id, so the hooks are stable:
st-{ID} (+ text.age), line-{ID} (in the group ln-{ID}), head-{ID} (arrowhead into a hub or terminus),
g.train[data-line] (the freight train of line J holds text.wg), #countdown, #central-name, #next-train,
#trunk-note, term-{id} (+ text.pax in term-site), depot-fib (+ two text.state rows).
The phone list holds details.line[data-line] (+ .line-name, .sum-age, .lcap) and li[data-station] (+ .age).
The page gets its board rows from here too: li.row[data-line] (+ .flap cells, .pt, .pn, .lamps b.on, em.rem)
and the "calling here" bullets of the platform tiles.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import math
import pathlib
import re
import sys
from html import escape

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from board.model import PLATFORM_CODE, PLATFORMS, Line, Network, Station, load_network  # noqa: E402

NAVY, YELLOW, RED = "#00205B", "#FFDC00", "#BA0C2F"
W = 10          # line width
RADIUS = 10     # corner radius
BULLET_IN = 40  # bullet distance along a line that starts on a box edge
ROW = 30        # a label under or over a horizontal line sits one row away
LEGEND_H = 44   # the legend row sits under the canvas of network.json
DASH = {"dashed": "12 7", "dotted": "0.1 12"}
ORDER = ["J", "Y", "W", "H", "P", "D", "A", "X2", "X1", "L", "F"]  # later lines lie on top
FREIGHT = "J"  # the sealed line: its train has no timetable and shows one wagon code name

# Reader tags: terminus id -> (word, symbol id, width, fill). The widths fit 11 px mono text.
TAGS = {"site": ("web", "tw", 32, RED), "glance": ("dash", "td", 40, NAVY), "ink": ("ink", "ti", 32, "#000")}
TAG_GAP = 4
# A <use> copy does not take the #map rules, so the tag text carries its own style.
TAG_STYLE = "font:700 11px 'Atkinson Hyperlegible Mono',monospace;fill:#fff;text-anchor:middle;letter-spacing:.04em"
TERM_SUB = {"site": "the public site", "glance": "private dashboard", "ink": "e-ink tablet"}
TERM_FILL = {"site": RED, "glance": NAVY, "ink": "#000"}
YARD_NOTE = "dash and ink read straight from here"
# Lines whose map caption is the name only: no room for more, or a note next to the line says it.
PLAIN_CAPTION = {"P", "D", "Y"}
READ_STROKE = 'fill="none" stroke="#7a8296" stroke-width="2.5" stroke-dasharray="7 6"'  # L5: a reader polls a hub

# Advance widths of Atkinson Hyperlegible Next at weight 700, per 1000 em, for U+0020 to U+007E.
# Calm type (2026-12-18): map names are 700 (were 600); weights 400 and 700 only.
_ADV = [312, 303, 390, 765, 610, 969, 725, 210, 335, 335, 485, 595, 271, 373, 272, 440, 659, 440, 579, 600,
        624, 607, 626, 537, 624, 571, 272, 272, 569, 612, 569, 547, 781, 678, 643, 658, 688, 597, 566, 718,
        701, 424, 561, 663, 552, 858, 717, 746, 629, 756, 650, 610, 607, 686, 644, 886, 685, 650, 618, 340,
        440, 344, 582, 400, 288, 552, 596, 510, 596, 563, 365, 593, 571, 300, 259, 555, 318, 882, 571, 576,
        596, 599, 376, 508, 376, 567, 530, 740, 539, 521, 505, 381, 254, 381, 537]
NAME_PX, SUB_PX, SUB_GAP, AGE_W, COL_GAP, INDENT = 14.5, 13, 9, 34, 10, 16

STYLE = (
    "#map text{font:700 14.5px 'Atkinson Hyperlegible Next',sans-serif}"
    "#map .age,#map .lc,#map .pax,#map .mono,#map .wg{font-family:'Atkinson Hyperlegible Mono',monospace}"
    "#map .sb,#map .on,#map .note{font-size:13px;font-weight:400;fill:#666}"
    "#map .note{fill:#555}"
    "#map .age{font-size:12.5px;font-weight:400;fill:#333;text-anchor:end}"
    "#map .lc{font-size:12.5px;font-weight:700;letter-spacing:.1em}"
    "#map .bt{font-size:12px;font-weight:700;fill:#00205B;text-anchor:middle}"
    "#map .m{text-anchor:middle}"
    "#map .w{fill:#fff}"
    "#map .big{font-size:20px;font-weight:700}"
    "#map .sub{font-size:13px;font-weight:400}"
    "#map .pax{font-size:10px;font-weight:700}"
    "#map .state{font-size:12px;font-weight:400;fill:#555}"
    "#map .wg{font-size:10px;font-weight:700;text-anchor:middle}"
    "#map .ln{fill:none;stroke-width:10;stroke-linejoin:round}"
    "#map .buf{stroke:#000;stroke-width:6}"
)


def _f(v: float) -> str:
    return f"{v:.1f}".rstrip("0").rstrip(".")


def rnd(pts, r: float = RADIUS) -> str:
    """Octilinear polyline with rounded corners. The radius shrinks when a neighbour segment is short."""
    d = f"M{pts[0][0]} {pts[0][1]}"
    for i in range(1, len(pts) - 1):
        (x0, y0), (x1, y1), (x2, y2) = pts[i - 1], pts[i], pts[i + 1]
        la, lb = math.hypot(x0 - x1, y0 - y1), math.hypot(x2 - x1, y2 - y1)
        rr = min(r, la / 2, lb / 2)
        ax, ay = (x0 - x1) / la, (y0 - y1) / la
        bx, by = (x2 - x1) / lb, (y2 - y1) / lb
        d += (f" L{_f(x1 + ax * rr)} {_f(y1 + ay * rr)}"
              f" Q{x1} {y1} {_f(x1 + bx * rr)} {_f(y1 + by * rr)}")
    return d + f" L{pts[-1][0]} {pts[-1][1]}"


def schedule(ln: Line) -> str:
    """Schedule text of a line: 'every 10 min', 'every hour', 'daily', 'every 6 h'."""
    if ln.every_s:
        s = ln.every_s
        if s == 86400:
            return "daily"
        if s == 3600:
            return "every hour"
        if s % 3600 == 0:
            return f"every {s // 3600} h"
        return f"every {s // 60} min"
    if ln.cron:
        hour = ln.cron.split()[1]
        if hour.startswith("*/"):
            return f"every {hour[2:]} h"
        return "daily"
    return ""


def readers(net: Network, st: Station) -> list[str]:
    return net.station_readers(st)


def onward_note(st: Station) -> str:
    """The onward note of a station as shown: 'to Google Drive' -> '→ Google Drive'."""
    t = st.onward or ""
    return "→ " + (t[3:] if t.startswith("to ") else t) if t else ""


def map_caption(ln: Line) -> str:
    """Caption on the map: 'NOW PLAYING · 5 min'. The short form of the line caption follows the name."""
    name = ln.display.upper()
    if ln.id in PLAIN_CAPTION:
        return name
    short = re.split(r": | · ", ln.caption)[0]
    short = "hourly" if short == "every hour" else short.removeprefix("every ")
    return f"{name} · {short}"


def text_w(s: str, px: float) -> float:
    """Estimated width of a sans text. A character outside the table counts as 0.6 em."""
    return sum(_ADV[ord(c) - 32] if 32 <= ord(c) < 127 else 600 for c in s) * px / 1000


def _on_box_edge(net: Network, x: float, y: float) -> bool:
    return any(b.x <= x <= b.x + b.w and b.y <= y <= b.y + b.h
               for b in (*net.hubs.values(), *net.termini.values(), *net.depots.values()))


def _plen(pts) -> float:
    return sum(math.hypot(x1 - x0, y1 - y0) for (x0, y0), (x1, y1) in zip(pts, pts[1:]))


def _at(pts, s: float) -> tuple[float, float, float, float]:
    """Point and unit direction at distance `s` along a polyline."""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        ln = math.hypot(x1 - x0, y1 - y0)
        if s <= ln:
            break
        s -= ln
    ux, uy = (x1 - x0) / ln, (y1 - y0) / ln
    return x0 + ux * s, y0 + uy * s, ux, uy


def _where(pts, x: float, y: float) -> float | None:
    """Distance along a polyline of a point that lies on it, else None."""
    done = 0.0
    for a, b in zip(pts, pts[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        t = max(0.0, min(1.0, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy)))
        if math.hypot(x - a[0] - t * dx, y - a[1] - t * dy) < 0.5:
            return done + math.hypot(x - a[0], y - a[1])
        done += math.hypot(dx, dy)
    return None


def _bullet_at(net: Network, ln: Line) -> tuple[float, float]:
    x, y = ln.path[0]
    return _at(ln.path, BULLET_IN)[:2] if _on_box_edge(net, x, y) else (x, y)


def _head(pts) -> str:
    """Arrowhead path data: the tip sits on the last point of the polyline."""
    x, y, ux, uy = _at(pts, _plen(pts))
    bx, by = x - ux * 13, y - uy * 13
    return f"M{_f(x)} {_f(y)}L{_f(bx - uy * 10)} {_f(by + ux * 10)}L{_f(bx + uy * 10)} {_f(by - ux * 10)}Z"


def _wants_head(net: Network, to: str | None) -> bool:
    """An arrowhead marks a line that enters a box. The Feeds Yard is a ring, so it takes none."""
    return to is not None and to != "yard"


def _stroke(d: str, ln: Line, ident: str = "") -> str:
    dash = DASH.get(ln.pattern)
    extra = (f' stroke-dasharray="{dash}"' + (' stroke-linecap="round"' if ln.pattern == "dotted" else "")
             if dash else "")
    idattr = f' id="{ident}"' if ident else ""
    return f'<path{idattr} class="ln" d="{d}" stroke="{ln.colour}"{extra}/>'


def _freight_at(net: Network, ln: Line) -> float:
    """Where the freight train parks: the middle of the longest clear stretch, as a share of the path."""
    total = _plen(ln.path)
    stops = sorted({0.0, total, *(s for st in net.stations.values() if st.line == ln.id
                                  for s in [_where(ln.path, st.x, st.y)] if s is not None)})
    a, b = max(zip(stops, stops[1:]), key=lambda g: g[1] - g[0])
    return (a + b) / 2 / total


def _train() -> str:
    return (f'<rect x="-15" y="-7" width="30" height="14" rx="5" fill="#fff" stroke="{NAVY}" stroke-width="2.5"/>'
            + "".join(f'<rect x="{x}" y="-3" width="5" height="5" fill="{NAVY}"/>' for x in (-10, -2.5, 5)))


def _side(st: Station) -> str:
    """Where the label table of a station sits: 'below', 'above' or 'right' (every other label)."""
    return st.label if st.label in ("below", "above") else "right"


def _mark(st: Station, colour: str) -> str:
    x, y = st.x, st.y
    if st.sealed:
        ring = 'stroke="#000" stroke-width="2.5"' if st.kind == "transfer" else 'stroke="#555" stroke-width="1.5"'
        return f'<circle class="mark" cx="{x}" cy="{y}" r="8" fill="url(#hatch)" {ring}/>'
    if st.kind == "transfer":
        return f'<circle class="mark" cx="{x}" cy="{y}" r="7" fill="#fff" stroke="#000" stroke-width="3"/>'
    box = {"below": (x - 3.5, y + 5, 7, 9), "above": (x - 3.5, y - 14, 7, 9), "right": (x + 5, y - 3.5, 9, 7)}[_side(st)]
    return '<rect class="mark" x="{:g}" y="{:g}" width="{:g}" height="{:g}" fill="{}"/>'.format(*box, colour)


def _name_w(st: Station) -> float:
    extra = st.subtitle or onward_note(st)
    return (st.indent * INDENT + text_w(st.name, NAME_PX)
            + (SUB_GAP + text_w(extra, SUB_PX) if extra else 0))


def _tags_w(tags: list[str]) -> int:
    return sum(TAGS[t][2] for t in tags) + TAG_GAP * max(0, len(tags) - 1)


def _blocks(net: Network) -> dict[str, tuple[float, int]]:
    """Table columns per station: (name column width, tag column width).

    Stations of one line on one vertical run share their columns, so ages and tags line up.
    """
    groups: dict[tuple, list[Station]] = {}
    for st in net.stations.values():
        key = (st.line, st.x) if _side(st) == "right" else (st.id,)
        groups.setdefault(key, []).append(st)
    out = {}
    for sts in groups.values():
        cols = (math.ceil(max(_name_w(s) for s in sts)) + 4, max(_tags_w(readers(net, s)) for s in sts))
        for s in sts:
            out[s.id] = cols
    return out


def _station(net: Network, st: Station, cols: tuple[float, int], age: str) -> str:
    """One station: its mark and a table row (name and grey subtitle, age, reader tags)."""
    name_w, tags_w = cols
    side = _side(st)
    if side == "right":
        tx, y = st.x + 22, st.y
    else:  # the table is centred on the mark, one row away from the line
        total = name_w + COL_GAP + AGE_W + (COL_GAP + tags_w if tags_w else 0)
        tx, y = round(st.x - total / 2), st.y + (ROW if side == "below" else -ROW)
    ax = tx + name_w + COL_GAP + AGE_W
    extra = (f'<tspan class="sb" dx="{SUB_GAP}">{escape(st.subtitle)}</tspan>' if st.subtitle
             else f'<tspan class="on" dx="{SUB_GAP}">{escape(onward_note(st))}</tspan>' if st.onward else "")
    p = [f'<g id="st-{st.id}">', _mark(st, net.lines[st.line].colour),
         f'<text x="{tx + st.indent * INDENT:g}" y="{y + 5}">{escape(st.name)}{extra}</text>',
         f'<text class="age" x="{ax:g}" y="{y + 4.5:g}">{age}</text>']
    x = ax + COL_GAP
    for t in readers(net, st):
        p.append(f'<use href="#{TAGS[t][1]}" x="{x:g}" y="{y}"/>')
        x += TAGS[t][2] + TAG_GAP
    p.append("</g>")
    return "".join(p)


def _caption(net: Network, ln: Line) -> str:
    """Line bullet and caption. The caption sits beside a vertical line and over a horizontal line."""
    x, y = _bullet_at(net, ln)
    _, _, ux, uy = _at(ln.path, 0)
    if abs(ux) < 0.5:
        cx, cy, anchor = x + 26, y + 5, "start"
    elif ux > 0:
        cx, cy, anchor = x + 26, y - 18, "start"
    else:
        cx, cy, anchor = x - 24, y - 18, "end"
    fill = NAVY if ln.colour.upper() == YELLOW else ln.colour  # yellow is never text on a light ground
    return (f'<circle cx="{x:g}" cy="{y:g}" r="15" fill="#fff" stroke="{ln.colour}" stroke-width="4.5"/>'
            f'<text class="bt" x="{x:g}" y="{y + 4.5:g}">{ln.id}</text>'
            f'<text class="lc" x="{cx:g}" y="{cy:g}" text-anchor="{anchor}" fill="{fill}">'
            f'{escape(map_caption(ln))}</text>')


def _legend(net: Network, y: int, w: int) -> list[str]:
    """One legend row under the map: stop, interchange, sealed, and the three reader tags."""
    by = y + 28  # text baseline
    p = ['<g id="legend">', f'<path d="M24 {y + 4}H{w - 24}" stroke="#ccc" stroke-width="1.5"/>']
    x = 24.0

    def word(s: str, gap: int = 28, cls: str = "") -> None:
        nonlocal x
        p.append(f'<text{cls} x="{x:g}" y="{by}">{escape(s)}</text>')
        x += text_w(s, NAME_PX) + gap

    blue = net.lines["H"].colour if "H" in net.lines else NAVY
    p.append(f'<path d="M{x:g} {by - 5}h26" stroke="{blue}" stroke-width="6"/>'
             f'<rect x="{x + 10:g}" y="{by - 2}" width="6" height="6" fill="{blue}"/>')
    x += 35
    word("stop")
    p.append(f'<circle cx="{x + 9:g}" cy="{by - 5}" r="7" fill="#fff" stroke="#000" stroke-width="3"/>')
    x += 26
    word("interchange")
    p.append(f'<circle cx="{x + 9:g}" cy="{by - 5}" r="8" fill="url(#hatch)" stroke="#555" stroke-width="1.5"/>')
    x += 26
    word("sealed: name and time only")
    p.append(f'<path d="M{x:g} {by - 5}h30" {READ_STROKE}/>')
    x += 38
    word("reads a hub")
    word("read by", 12)
    for t, b in net.termini.items():
        if t in TAGS:
            p.append(f'<use href="#{TAGS[t][1]}" x="{x:g}" y="{by - 5}"/>')
            x += TAGS[t][2] + 8
            word(TERM_SUB[t] if t == "ink" else b.name, 22)
    p.append("</g>")
    return p


def render_svg(net: Network, demo: bool = False) -> str:
    """Return the wall map. `demo` fills sample ages for layout checks."""
    w, h = net.canvas
    age = "14m" if demo else ""
    tags = "".join(f'<g id="{sym}"><rect y="-8" width="{tw}" height="16" fill="{fill}"/>'
                   f'<text x="{tw / 2:g}" y="4" style="{TAG_STYLE}">{word}</text></g>'
                   for word, sym, tw, fill in TAGS.values())
    p = [f'<svg id="map" viewBox="0 0 {w} {h + LEGEND_H}" xmlns="http://www.w3.org/2000/svg" role="img"'
         f' aria-label="Network map">',
         f"<style>{STYLE}</style>",
         '<defs><pattern id="hatch" width="5" height="5" patternUnits="userSpaceOnUse"'
         ' patternTransform="rotate(45)"><rect width="5" height="5" fill="#fff"/>'
         f'<rect width="2" height="5" fill="#8a8f98"/></pattern>{tags}</defs>',
         f'<rect width="{w}" height="{h + LEGEND_H}" fill="#fff"/>']

    # ---- lines: solid, one colour each; the page sets data-state on the group ln-{ID} ----
    heads = []
    p.append('<g id="lines">')
    for k in net.links:
        ln = net.lines[k.line]
        p.append(_stroke(rnd(k.path), ln, f"link-{k.id}"))
        if _wants_head(net, k.to):
            heads.append(f'<path id="head-{k.id}" d="{_head(k.path)}" fill="{ln.colour}"/>')
    for lid in [i for i in ORDER if i in net.lines] + [i for i in net.lines if i not in ORDER]:
        ln = net.lines[lid]
        p.append(f'<g id="ln-{lid}">' + "".join(_stroke(rnd(b.path), ln) for b in ln.branches)
                 + _stroke(rnd(ln.path), ln, f"line-{lid}") + "</g>")
        if _wants_head(net, ln.to):
            heads.append(f'<path id="head-{lid}" d="{_head(ln.path)}" fill="{ln.colour}"/>')
        if ln.to is None:  # buffer stop: a bar across the end of the line
            x, y, ux, uy = _at(ln.path, _plen(ln.path))
            p.append(f'<path class="buf" d="M{_f(x - uy * 14)} {_f(y + ux * 14)}L{_f(x + uy * 14)} {_f(y - ux * 14)}"/>')
    p.append("</g>")
    # ---- read links (L5): a reader polls a hub; nothing runs on them ----
    p.append('<g id="reads">')
    for r in net.reads:
        p.append(f'<path d="M{"L".join(f"{x} {y}" for x, y in r.path)}" {READ_STROKE}/>')
        if r.text:
            (x0, y0), (x1, _) = r.path[0], r.path[-1]
            p.append(f'<text class="note" x="{(x0 + x1) / 2:g}" y="{y0 - 8}" text-anchor="middle">{escape(r.text)}</text>')
    p.append("</g>")
    p += ['<g id="heads" stroke="#fff" stroke-width="1.5" stroke-linejoin="round">', *heads, "</g>"]

    # ---- hubs ----
    for b in net.hubs.values():
        cx, cy = b.x + b.w / 2, b.y + b.h / 2
        if b.id == "central":
            p.append(f'<g id="hub-central"><rect x="{b.x}" y="{b.y}" width="{b.w}" height="{b.h}" rx="10" fill="{NAVY}"/>'
                     f'<text id="central-name" class="lc m" x="{cx:g}" y="{b.y + 34}" fill="{YELLOW}">CENTRAL STATION</text>'
                     f'<text class="mono m w" x="{cx:g}" y="{b.y + 55}" style="font-size:12.5px;font-weight:400">{escape(b.note or "")}</text>'
                     f'<text id="countdown" class="mono m" x="{cx:g}" y="{b.y + 112}" fill="{YELLOW}"'
                     f' style="font-size:44px;font-weight:700">0:00</text>'
                     f'<text id="next-train" class="sub m w" x="{cx:g}" y="{b.y + 144}">{"next train: Now playing" if demo else ""}</text>'
                     "</g>")
        else:  # the Feeds Yard: an interchange ring, its name to the left over line F (line A leaves upwards)
            lx = cx - 22
            p.append(f'<g id="hub-{b.id}"><circle cx="{cx:g}" cy="{cy:g}" r="10" fill="#fff" stroke="#000" stroke-width="3.5"/>'
                     f'<text x="{lx:g}" y="{cy - 38:g}" text-anchor="end" style="font-size:15px;font-weight:700">{escape(b.name)}'
                     f'<tspan class="sb" dx="6">{escape(b.note or "")}</tspan></text>'
                     + (f'<text class="note" x="{lx:g}" y="{cy - 19:g}" text-anchor="end">{YARD_NOTE}</text>' if b.id == "yard" else "")
                     + "</g>")
    # ---- termini: platform tiles ----
    number = {t: n for n, t in PLATFORMS.items()}
    for b in net.termini.values():
        cx = b.x + b.w / 2
        cap = "#fff" if b.id == "site" else YELLOW
        tall = b.h >= 100
        y1, y2, y3 = (30, 62, 86) if tall else (24, 49, 68)
        p.append(f'<g id="term-{b.id}"><rect x="{b.x}" y="{b.y}" width="{b.w}" height="{b.h}" rx="10"'
                 f' fill="{TERM_FILL.get(b.id, NAVY)}"/>'
                 f'<text class="lc m" x="{cx:g}" y="{b.y + y1}" fill="{cap}">PLATFORM {PLATFORM_CODE.get(number.get(b.id), "")}</text>'
                 f'<text class="big m w" x="{cx:g}" y="{b.y + y2}">{escape(b.name)}</text>'
                 f'<text class="sub m w" x="{cx:g}" y="{b.y + y3}">{escape(b.note or TERM_SUB.get(b.id, ""))}</text>'
                 + (f'<text class="pax m w" x="{cx:g}" y="{b.y + 118}">{"1,374 passengers today" if demo else ""}</text>'
                    if b.id == "site" else "") + "</g>")
    # fib is the hub box at the end of line W. The hook stays `depot-fib`; the page writes text.state.
    for b in net.depots.values():
        cx = b.x + b.w / 2
        p.append(f'<g id="depot-{b.id}"><rect x="{b.x}" y="{b.y}" width="{b.w}" height="{b.h}" rx="8"'
                 f' fill="#fff" stroke="#000" stroke-width="3.5"/>'
                 f'<text class="m" x="{cx:g}" y="{b.y + 21}" style="font-size:17px;font-weight:700">{escape(b.name)}</text>'
                 f'<text class="state m" x="{cx:g}" y="{b.y + 37}">{"open" if demo else ""}</text>'
                 f'<text class="state s2" x="{b.x - 10}" y="{b.y + b.h / 2 + 4:g}" text-anchor="end"/></g>')

    # ---- stations ----
    cols = _blocks(net)
    p.append('<g id="stations">')
    for st in net.stations.values():
        p.append(_station(net, st, cols[st.id], age))
    for lb in net.labels:
        p.append(f'<text class="note" x="{lb["x"]}" y="{lb["y"]}" text-anchor="{lb.get("anchor", "start")}">'
                 f'{escape(lb["text"])}</text>')
    for r in net.reads:  # the page writes the size and age of now.json under the site's read link
        if r.frm == "central" and r.to == "site":
            (x0, y0), (x1, _) = r.path[0], r.path[-1]
            p.append(f'<text id="trunk-note" class="note" x="{(x0 + x1) / 2:g}" y="{y0 + 20}" text-anchor="middle">'
                     f'{"now.json · 23.4 KB · 2 min old" if demo else ""}</text>')
    p.append("</g>")

    # ---- bullets and captions ----
    p.append('<g id="bullets">')
    p += [_caption(net, ln) for ln in net.lines.values()]
    p.append("</g>")

    # ---- trains (the page moves them with offset-distance) ----
    p.append('<g id="trains">')
    for ln in net.lines.values():
        if ln.every_s or ln.cron:  # cron lines (X1, X2) run on their main path
            p.append(f'<g class="train" data-line="{ln.id}" style="offset-path:path(\'{rnd(ln.path)}\');'
                     f'offset-distance:{60 if demo else 0}%;offset-rotate:auto">{_train()}</g>')
        elif ln.id == FREIGHT:  # parked; the page writes the wagon code name into text.wg
            p.append(f'<g class="train" data-line="{ln.id}" style="offset-path:path(\'{rnd(ln.path)}\');'
                     f'offset-distance:{_freight_at(net, ln) * 100:.1f}%;offset-rotate:auto">{_train()}'
                     f'<text class="wg" y="20">{"WAGON" if demo else ""}</text></g>')
    p.append("</g>")

    p += _legend(net, h, w)
    p.append("</svg>")
    return "\n".join(p) + "\n"


def render_strip(net: Network) -> str:
    """Return the phone line list: one folded <details> per line, plain semantic HTML."""
    boxes = {**net.hubs, **net.termini, **net.depots}
    by_line: dict[str, list[Station]] = {lid: [] for lid in net.lines}
    for st in net.stations.values():
        by_line[st.line].append(st)
    out = []
    for lid, ln in net.lines.items():
        sts = by_line[lid]
        if not sts:  # the trunk has no stations: nothing to fold
            continue
        n = len(sts)
        if all(st.sealed for st in sts):
            count = f"{n} sealed · "
        else:
            count = f"{n} stop{'s' if n > 1 else ''} · {'oldest ' if n > 1 else ''}"
        out.append(f'<details class="line" data-line="{lid}">')
        out.append(f'<summary><span class="bullet">{lid}</span>'
                   f'<h3 class="line-name">{escape(ln.display)}</h3>'
                   f'<small class="sum">{count}<span class="sum-age"></span></small>'
                   '<i class="chev"></i></summary>')
        out.append(f'<p class="lcap">{escape(ln.caption)}</p>')
        out.append("<ol>")
        for st in sts:
            cls = [st.kind]
            if st.sealed:
                cls.append("sealed")
            if st.indent:
                cls.append("ind")
            sub = (f'<span class="sb">{escape(st.subtitle)}</span>' if st.subtitle
                   else f'<span class="on">{escape(onward_note(st))}</span>' if st.onward else "")
            rd = "".join(f'<span class="tg tg-{r}" title="{escape(boxes[r].name)}">{TAGS[r][0]}</span>'
                         for r in readers(net, st))
            out.append(f'<li data-station="{st.id}" class="{" ".join(cls)}"><i class="mk"></i>'
                       f'<span class="nm"><span class="name">{escape(st.name)}</span>{sub}</span>'
                       f'<span class="tgs">{rd}</span>'
                       '<span class="age"></span></li>')
        out.append("</ol>")
        out.append("</details>")
    return "\n".join(out) + "\n"


FLAP_CELLS = 15  # cells of a train name on the board; app.css sizes the column for this count


def _flap(text: str, cells: int, cls: str = "") -> str:
    """Return a split-flap row: one <b> per cell. The plain text beside it serves screen readers and the phone."""
    body = "".join(f"<b>{escape(c)}</b>" for c in text[:cells].ljust(cells))
    return f'<span class="flap{" " + cls if cls else ""}" aria-hidden="true">{body}</span>'


def _lamps(net: Network, lid: str) -> str:
    """Return the platform lamps 1, 2A and 2B of a line: lit when that terminus reads the line."""
    on = net.readers(lid)
    words = ", ".join(PLATFORM_CODE[n] for n in on) or "none"
    cells = "".join(('<b class="on">' if n in on else "<b>") + f"{PLATFORM_CODE[n]}</b>" for n in PLATFORMS)
    return f'<span class="lamps" role="img" aria-label="platforms: {words}">{cells}</span>'


def board_lines(net: Network) -> tuple[list[Line], list[Line]]:
    """Return (lines with a timetable, other services). A line without stations and without a timer or cron
    has no row."""
    used = {st.line for st in net.stations.values()}
    lines = [ln for ln in net.lines.values() if ln.id in used or ln.every_s or ln.cron]
    timed = [ln for ln in lines if ln.every_s or ln.cron]
    return timed, [ln for ln in lines if ln not in timed]


def _wagons(net: Network, line_id: str) -> str:
    """The wagons of a yard train, hub-nearest first. The page lights a wagon when its stop has new cargo."""
    stops = net.wagon_stops(line_id)
    if not stops:
        return ""
    cars = "".join(f'<i data-st="{st.id}" title="{escape(st.name)}"></i>' for st in stops)
    return f'<span class="wagons"><span class="cars" aria-hidden="true">{cars}</span><small class="cargo"></small></span>'


def render_rows(net: Network, lines: list[Line], rem: str = "st") -> str:
    """Return the board rows of `lines`. The page fills the time and the remarks (`em.rem`), and sorts the rows.

    `rem` is the remark style: "st" is a status chip (timetable rows), "txt" is plain text (other services)."""
    out = []
    for ln in lines:
        mine = [st for st in net.stations.values() if st.line == ln.id]
        sealed = bool(mine) and all(st.sealed for st in mine)
        seal = " seal" if sealed else ""
        # What the "other services" remark says: only data that reaches Central arrives.
        verb = ("arrived" if all(net.reaches_central(st) for st in mine)
                else "pushed" if ln.to in net.depots else "loaded")
        out.append(
            f'<li class="row{" sl" if sealed else ""}" data-line="{ln.id}" data-verb="{verb}">'
            f'<span class="t">{_flap("--:--", 5, "y" + seal)}<b class="pt">--:--</b></span>'
            f'<span class="bul">{ln.id}</span>'
            f'<span class="tr">{_flap(ln.board, FLAP_CELLS, seal.strip())}<b class="pn">{escape(ln.display)}</b></span>'
            f'{_lamps(net, ln.id)}<em class="rem {rem}"></em>{_wagons(net, ln.id)}</li>')
    return "\n".join(out)


def render_calling(net: Network, platform: int) -> str:
    """Return the line bullets of the lines that a platform reads."""
    timed, other = board_lines(net)
    return "".join(f'<span class="bul" data-line="{ln.id}" title="{escape(ln.display)}">{ln.id}</span>'
                   for ln in timed + other if platform in net.readers(ln.id))


def render_hall(net: Network, template: str) -> str:
    """Return the departure hall: the template with the map, the line list, the board rows and the line colours inlined."""
    css = "".join(f'[data-line="{lid}"]{{--c:{ln.colour}}}' for lid, ln in net.lines.items())
    timed, other = board_lines(net)
    out = (template.replace("/*LINECSS*/", css)
           .replace("<!--MAP-->", render_svg(net).strip())
           .replace("<!--STRIP-->", render_strip(net).strip())
           .replace("<!--ROWS-->", render_rows(net, timed))
           .replace("<!--OTHER-->", render_rows(net, other, "txt"))
           .replace("<!--NOTHER-->", str(len(other))))
    for n in PLATFORMS:
        out = out.replace(f"<!--CALL{n}-->", render_calling(net, n))
    return bust_cache(with_header(out, "hall"), ROOT / "web")


def bust_cache(html: str, webdir: pathlib.Path) -> str:
    """Append ?v=<8 hex of sha256> to the asset URLs, so a deploy never serves a stale file. Ducks become data URIs."""
    def tag(m: re.Match) -> str:
        f = webdir / m.group(2)
        if not f.exists():
            return m.group(0)
        if m.group(2).startswith("ducks/"):
            # the live Caddy allowlist has no /ducks/*: inline each duck as a data URI
            return f'{m.group(1)}data:image/svg+xml;base64,{base64.b64encode(f.read_bytes()).decode()}"'
        return f'{m.group(1)}{m.group(2)}?v={hashlib.sha256(f.read_bytes()).hexdigest()[:8]}"'
    return re.sub(r'((?:href|src|data-replay)=")(app\.js|app\.css|map-wide\.svg|duck\.svg|station\.js|replay\.js|ducks/[\w-]+\.svg)"', tag, html)


def _v(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:8]


# The header of both pages: one source (web/header.tmpl.html), so the move between the pages shows one header that stays.
HEADER_PAGES = {
    "station": {"BACK": "", "STATUSROLE": ""},
    "hall": {"STATUSROLE": ' role="status"',
             "BACK": '<a id="tostation" href="./"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M21 12H5M12 5l-8 7 8 7" '
                     'fill="none" stroke="currentColor" stroke-width="3.2" stroke-linecap="square"/></svg>Station</a>'},
}


def _bare(script: str) -> str:
    """The header script without its comments (they stay in web/header.tmpl.html): both pages carry it inline, so each byte
    counts twice. The block markers (/* name:begin */, /* name:end */) stay: the tests cut the rules out by them."""
    script = re.sub(r"/\*(?! *[\w]+:(?:begin|end) \*/).*?\*/\n?", "", script, flags=re.S)
    return re.sub(r"^ *//.*\n", "", script, flags=re.M)


def with_header(page: str, which: str) -> str:
    """Fill <!--HEADER:HEAD--> (style and script) and <!--HEADER:BODY--> (the header) with web/header.tmpl.html.
    The status ducks go in as inline SVG: gzip packs them far better than base64 data URIs."""
    part = (ROOT / "web" / "header.tmpl.html").read_text(encoding="utf-8")
    cut = part.index("<header ")
    head, body = part[:cut].strip(), part[cut:].strip()
    head = re.sub(r"<script>.*?</script>", lambda m: _bare(m.group(0)), head, flags=re.S)
    for key, val in HEADER_PAGES[which].items():
        body = body.replace(f"<!--{key}-->\n", val + "\n" if val else "").replace(f"<!--{key}-->", val)  # an empty line slot goes
    def duck(m: re.Match) -> str:
        svg = (ROOT / "web" / "ducks" / f"{m.group(1)}.svg").read_text(encoding="utf-8").strip()
        return svg.replace("<svg ", f'<svg data-duck="{m.group(1)}" aria-hidden="true" ', 1)
    body = re.sub(r"<!--DUCK:([\w-]+)-->", duck, body)
    def mark(m: re.Match) -> str:  # the owner's house-style mark, inline: the server allowlist has no path for it
        svg = (ROOT / "station" / "house-style" / f"{m.group(1)}.svg").read_text(encoding="utf-8").strip()
        return svg.replace("<svg ", f'<svg class="{m.group(2)}" aria-hidden="true" ', 1)
    body = re.sub(r"<!--MARK:([\w-]+) (\w+)-->", mark, body)
    return page.replace("<!--HEADER:HEAD-->", head, 1).replace("<!--HEADER:BODY-->", body, 1)


def render_station(template: str) -> str:
    """Return the front page (the pixel station): the template with the header, asset hashes and the hall files to prefetch."""
    web = ROOT / "web"
    assets = ["hall.html", f"app.css?v={_v(web / 'app.css')}", f"app.js?v={_v(web / 'app.js')}"]
    page = template.replace("/*HALLASSETS*/", ", ".join(f'"{a}"' for a in assets))
    return bust_cache(with_header(page, "station"), web)


ESBUILD = ["npx", "--yes", "esbuild@0.24.2"]
NODE_BIN = pathlib.Path.home() / ".config/nvm/versions/node/v25.9.0/bin"


def station_banner(src: pathlib.Path, ducks: pathlib.Path) -> str:
    """First line of web/station.js: the hashes of its source and of the duck bundles, so a test can see a stale build."""
    core = ducks.with_name("ducks-core.json")
    return f"/* now_board station.js: minified from station/station.js sha {_v(src)}; ducks.json {_v(ducks)}; ducks-core.json {_v(core)} */\n"


def build_station(src: pathlib.Path, ducks: pathlib.Path) -> str:
    """Minify the station script with esbuild (a build tool on fib only; the page has no build step at run time).
    The core duck bundle (web/ducks-core.json, porters and tile cargo) goes in as a literal: the first draw needs no fetch."""
    import os
    import subprocess
    env = dict(os.environ, PATH=f"{NODE_BIN}{os.pathsep}{os.environ.get('PATH', '')}")
    out = subprocess.run([*ESBUILD, str(src), "--minify", "--target=es2020", "--legal-comments=none", "--log-level=warning"],
                         check=True, capture_output=True, text=True, env=env).stdout
    core = ducks.with_name("ducks-core.json").read_text(encoding="utf-8").strip()
    assert out.count("__DUCKS_CORE__") == 1
    return station_banner(src, ducks) + out.replace("__DUCKS_V__", _v(ducks)).replace("__DUCKS_CORE__", core)


def replay_net(net) -> str:
    """The network facts that replay.js needs to build a board from events.json: j (sealed stop id -> station name, as
    board.json sealed[].station) and l (station key -> line; the key is the name for a sealed station, as in board.json)."""
    st = list(net.stations.values())
    j = {s.id: s.name for s in st if s.sealed}
    line = {(s.name if s.sealed else s.id): s.line for s in st}
    return json.dumps({"j": j, "l": line}, separators=(",", ":"), ensure_ascii=False)


def replay_banner(src: pathlib.Path, network: pathlib.Path) -> str:
    """First line of web/replay.js: the hashes of its source and of network.json, so a test can see a stale build."""
    return f"/* now_board replay.js: minified from station/replay.js sha {_v(src)}; network.json {_v(network)} */\n"


def build_replay(src: pathlib.Path, network: pathlib.Path) -> str:
    """Minify the replay module (an ES module: the pages load it with import() when the visitor opens the replay)."""
    import os
    import subprocess
    env = dict(os.environ, PATH=f"{NODE_BIN}{os.pathsep}{os.environ.get('PATH', '')}")
    out = subprocess.run([*ESBUILD, str(src), "--minify", "--format=esm", "--target=es2020", "--legal-comments=none",
                          "--log-level=warning"], check=True, capture_output=True, text=True, env=env).stdout
    assert out.count("__NET__") == 1
    return replay_banner(src, network) + out.replace("__NET__", replay_net(load_network(str(network))))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--network", default=str(ROOT / "network.json"))
    ap.add_argument("--svg", default=str(ROOT / "web" / "map-wide.svg"))
    ap.add_argument("--strip", default=str(ROOT / "web" / "strip.html"))
    ap.add_argument("--hall-tmpl", default=str(ROOT / "web" / "hall.tmpl.html"))
    ap.add_argument("--hall", default=str(ROOT / "web" / "hall.html"))
    ap.add_argument("--station-tmpl", default=str(ROOT / "web" / "station.tmpl.html"))
    ap.add_argument("--index", default=str(ROOT / "web" / "index.html"))
    ap.add_argument("--no-js", action="store_true", help="skip the esbuild step for web/station.js")
    ap.add_argument("--demo", action="store_true", help="fill sample ages (layout check only)")
    a = ap.parse_args(argv)
    net = load_network(a.network)
    def write(path: str, text: str) -> None:
        pathlib.Path(path).parent.mkdir(parents=True, exist_ok=True)
        pathlib.Path(path).write_text(text, encoding="utf-8")
        print(f"wrote {path} ({len(text.encode())} bytes)")

    write(a.svg, render_svg(net, a.demo))
    write(a.strip, render_strip(net))
    if a.demo:  # the pages never hold demo ages
        return 0
    if not a.no_js:  # before the pages: they hold its hash (data-replay)
        write(str(ROOT / "web" / "replay.js"), build_replay(ROOT / "station" / "replay.js", pathlib.Path(a.network)))
    tmpl = pathlib.Path(a.hall_tmpl)
    if tmpl.is_file():  # its asset hashes need the new map
        write(a.hall, render_hall(net, tmpl.read_text(encoding="utf-8")))
    if not a.no_js:
        write(str(ROOT / "web" / "station.js"), build_station(ROOT / "station" / "station.js", ROOT / "web" / "ducks.json"))
    st = pathlib.Path(a.station_tmpl)
    if st.is_file():  # after station.js and app.*: the page holds their hashes
        write(a.index, render_station(st.read_text(encoding="utf-8")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
