#!/usr/bin/env python3
"""Throwaway generator for the three v2 mockups (A hall, B platform, C map).
Data is hard-coded from board.json (generated 2026-12-08 18:14:30 Bangkok)."""
import pathlib

OUT = pathlib.Path(__file__).parent

# id: (name, colour, frequency, destination)
LINES = {
    "F": ("Feeds", "#9F7102", "every 10 min", "Feeds Yard, then Central"),
    "L": ("Listening", "#9A2A25", "every 5 min", "Central"),
    "H": ("Hourly", "#1D4DA3", "every hour", "Central"),
    "A": ("Aurora", "#0397BF", "every 15 min", "Central"),
    "D": ("Holiday", "#8E2B6B", "daily", "Central"),
    "P": ("Loop", "#BC5B02", "no timetable", "Central"),
    "X1": ("OpenAlex", "#00205B", "every 6 h", "htunteza.com, Feeds Yard"),
    "X2": ("GitHub", "#BC5B02", "every 6 h", "htunteza.com"),
    "J": ("Janet", "#767676", "sealed freight", "Feeds Yard"),
    "W": ("fib line", "#000000", "sealed freight", "fib depot"),
    "Y": ("Yard sidings", "#BA0C2F", "data stays home", "buffer stop"),
    "S": ("now.json", "#FFDC00", "trunk", "htunteza.com"),
}
# line: [(code, name, age, readers, sealed, note, indent)]
STOPS = {
    "F": [("F01", "Open-Meteo", "34m", "SI", 0, "30° rain", 0), ("F02", "MET Norway", "1m", "SI", 0, "", 0),
          ("F03", "WAQI", "14m", "SI", 0, "AQI 88", 0), ("F04", "ER-API", "14m", "SI", 0, "", 0),
          ("F05", "MLB", "4m", "SI", 0, "", 0), ("F06", "Jolpica F1", "59m", "SG", 0, "", 0),
          ("F07", "arXiv · medRxiv · PubMed", "2h", "SG", 0, "", 0), ("F08", "Cloudflare", "14m", "SG", 0, "", 0)],
    "L": [("L01", "Koito", "4m", "S", 0, "Perfect – Ed Sheeran", 0)],
    "H": [("H01", "Simkl", "14m", "S", 0, "", 0), ("H02", "Reading Jct", "14m", "S", 0, "", 0),
          ("H02a", "AniList", "14m", "S", 0, "", 1), ("H02b", "Calibre", "14m", "S", 0, "", 1),
          ("H02c", "Audiobookshelf", "14m", "S", 0, "", 1), ("H03", "Unsplash", "14m", "S", 0, "", 0),
          ("H04", "Koito", "14m", "S", 0, "", 0)],
    "A": [("A01", "NOAA SWPC", "14m", "SG", 0, "", 0)],
    "D": [("D01", "Google Calendar", "10h", "S", 0, "Constitution Day", 0)],
    "P": [("P01", "place.json", "2m", "S", 0, "", 0)],
    "X1": [("X01", "OpenAlex", "5h", "SGI", 0, "", 0)],
    "X2": [("X02", "GitHub", "5h", "S", 0, "", 0)],
    "J": [("J01", "YNAB", "2m", "I", 1, "", 0), ("J02", "Actual Jct", "2m", "I", 1, "", 0),
          ("J03", "Usage dashboard", "4m", "GI", 1, "", 0), ("J04", "Pocket ID", "14m", "G", 1, "", 0),
          ("J05", "Tailscale", "14m", "G", 1, "", 0), ("J06", "HostHatch", "14m", "G", 1, "", 0),
          ("J07", "cron_watch", "14m", "GI", 1, "", 0), ("J08", "GoatCounter", "14m", "G", 1, "", 0),
          ("J09", "YouTube", "9m", "G", 1, "", 0), ("J10", "work.json", "2m", "S", 1, "", 0)],
    "W": [("W01", "Shelfmark", "14m", "", 1, "", 0), ("W02", "Calibre pull", "14m", "", 1, "", 0),
          ("W03", "Screening room", "14m", "", 1, "", 0), ("W04", "Reddit feed", "14m", "", 1, "", 0),
          ("W05", "Wiki report", "14m", "", 1, "", 0), ("W06", "Cloudflare config snapshot", "14m", "", 1, "", 0),
          ("W07", "AI usage meter", "14m", "", 1, "", 0)],
    "Y": [("Y01", "Audiobook sorter", "14m", "", 1, "", 0), ("Y02", "Hardcover backfill", "14m", "", 0, "", 0),
          ("Y03", "IMDb import", "14m", "", 0, "", 0)],
}
# time, line, platforms(readers), remark, kind
DEPS = [("18:15", "L", "S", "BOARDING", "now"), ("18:15", "A", "SG", "ON TIME", ""),
        ("18:17", "X1", "SGI", "ON TIME", ""), ("18:22", "F", "SGI", "ON TIME", ""),
        ("18:47", "X2", "S", "ON TIME", ""), ("19:00", "H", "S", "ON TIME", ""),
        ("07:20", "D", "S", "TOMORROW", "")]
FREIGHT = [("P", "S", "place.json · 2m ago", 0), ("J", "SGI", "sealed · 2m ago", 1),
           ("W", "", "sealed · on fib · 14m", 1), ("Y", "", "stays home · 14m", 0)]
ARRS = [("18:12", "F"), ("18:10", "L"), ("18:05", "L"), ("18:02", "F"), ("18:00", "L"), ("18:00", "A"), ("18:00", "H")]
RD = {"S": ("1", "htunteza.com", "site"), "G": ("2", "Glance", "Glance"), "I": ("3", "ink", "ink")}

CSS = r"""
@font-face{font-family:"AHN";src:url(fonts/ahn.woff2) format("woff2");font-weight:400 800}
@font-face{font-family:"AHM";src:url(fonts/ahm.woff2) format("woff2");font-weight:400 800}
:root{--navy:#00205B;--red:#BA0C2F;--yellow:#FFDC00;--grey:#F2F2F2;--cell:#0A1638;--sans:"AHN",system-ui,sans-serif;--mono:"AHM",ui-monospace,monospace}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--grey);color:#000;font:400 16px/1.4 var(--sans)}
a{color:inherit}
.wrap{max-width:1328px;margin:0 auto;padding:0 24px}
.mono{font-family:var(--mono)}
.eyebrow{font:700 12px/1 var(--mono);letter-spacing:.18em;text-transform:uppercase}
.mock{position:fixed;right:0;bottom:0;background:#000;color:#fff;font:600 12px/1 var(--mono);padding:8px 12px;letter-spacing:.08em;z-index:9}
.logo{width:60px;height:60px;background:var(--yellow);color:var(--navy);font:800 15px/1 var(--sans);display:flex;align-items:flex-end;padding:7px;position:relative;flex:none}
.logo::after{content:"";position:absolute;right:8px;top:8px;width:9px;height:9px;border-radius:50%;background:var(--red)}
.bul{display:inline-flex;align-items:center;justify-content:center;width:30px;height:30px;border-radius:50%;background:#fff;border:4px solid var(--c);color:var(--navy);font:800 12px/1 var(--sans);flex:none}
.bul.sm{width:24px;height:24px;border-width:3px;font-size:10px}
.rb{display:inline-flex;align-items:center;justify-content:center;width:17px;height:17px;font:700 11px/1 var(--mono);color:#fff;margin-left:3px;vertical-align:1px}
.rb.S{background:var(--red)}.rb.G{background:var(--navy)}.rb.I{background:#000}
.hatch{background:repeating-linear-gradient(135deg,#fff 0 4px,#b9bcc4 4px 6px)}
.hatchd{background:repeating-linear-gradient(135deg,var(--cell) 0 4px,#3b4868 4px 6px)}
/* split flap */
.flap{display:inline-flex;gap:3px}
.flap i{font:700 21px/36px var(--mono);font-style:normal;width:25px;height:36px;text-align:center;background:var(--cell);color:#fff;position:relative}
.flap i::after{content:"";position:absolute;left:0;right:0;top:50%;height:1px;background:#000}
.flap.y i{color:var(--yellow)}
.flap.seal i{background:repeating-linear-gradient(135deg,var(--cell) 0 4px,#3b4868 4px 6px);color:#c9cfdd}
/* map */
.map svg{display:block;width:100%;height:auto}
.map .cap{font:700 12.5px var(--mono);letter-spacing:.08em}
.map .lab{font:600 13.5px/18px var(--sans);white-space:nowrap}
.map .lab .age{font:400 11.5px var(--mono);color:#555;margin-left:5px}
.map .lab .note{font:400 12px var(--sans);color:#555;margin-left:6px}
.map .lab.sealed{color:#444}
.map .bt{font:800 12px var(--sans);fill:var(--navy)}
.map.mini .lab{display:none}.map.mini .cap{font-size:17px}
"""


def bul(lid, cls=""):
    return f'<span class="bul {cls}" style="--c:{LINES[lid][1]}">{lid}</span>'


def rbs(r):
    return "".join(f'<span class="rb {x}" title="{RD[x][1]}">{x}</span>' for x in r)


def flap(text, n=0, cls=""):
    t = text.upper().ljust(n)
    return f'<span class="flap {cls}">' + "".join(f"<i>{'&nbsp;' if ch == ' ' else ch}</i>" for ch in t) + "</span>"


def clock_svg(size=104):
    ticks = "".join(
        f'<rect x="{-1.6 if i % 5 else -3.2}" y="-46" width="{1.4*2 if i % 5 == 0 else 1.4}" height="{11 if i % 5 == 0 else 4}" fill="#000" transform="rotate({i*6})"/>'
        for i in range(60))
    return (f'<svg class="clock" width="{size}" height="{size}" viewBox="-54 -54 108 108" role="img" aria-label="18:14">'
            f'<circle r="52" fill="#fff" stroke="#000" stroke-width="4"/>{ticks}'
            '<rect x="-3.2" y="-30" width="6.4" height="40" fill="#000" transform="rotate(187.25)"/>'
            '<rect x="-2.6" y="-44" width="5.2" height="55" fill="#000" transform="rotate(87)"/>'
            '<g transform="rotate(252)"><rect x="-.9" y="-31" width="1.8" height="46" fill="#BA0C2F"/><circle cy="-31" r="5" fill="#BA0C2F"/></g>'
            '<circle r="2" fill="#BA0C2F"/></svg>')


ARROW = {
    "down": '<svg viewBox="0 0 24 24" width="{s}" height="{s}"><path d="M12 3v16M5 12l7 8 7-8" fill="none" stroke="currentColor" stroke-width="3.2" stroke-linecap="square"/></svg>',
    "right": '<svg viewBox="0 0 24 24" width="{s}" height="{s}"><path d="M3 12h16M12 5l8 7-8 7" fill="none" stroke="currentColor" stroke-width="3.2" stroke-linecap="square"/></svg>',
    "left": '<svg viewBox="0 0 24 24" width="{s}" height="{s}"><path d="M21 12H5M12 5l-8 7 8 7" fill="none" stroke="currentColor" stroke-width="3.2" stroke-linecap="square"/></svg>',
}
PICTO = {
    "train": '<svg viewBox="0 0 24 24" width="{s}" height="{s}"><rect x="5" y="3" width="14" height="14" rx="3" fill="#fff"/><rect x="7.5" y="5.5" width="9" height="5" fill="#00205B"/><circle cx="8.6" cy="13.8" r="1.3" fill="#00205B"/><circle cx="15.4" cy="13.8" r="1.3" fill="#00205B"/><path d="M7 21l2.5-4M17 21l-2.5-4" stroke="#fff" stroke-width="2"/></svg>',
    "map": '<svg viewBox="0 0 24 24" width="{s}" height="{s}"><path d="M4 18V7l6 4 4-5 6 4" fill="none" stroke="#fff" stroke-width="2.4"/><circle cx="4" cy="18" r="2.2" fill="#fff"/><circle cx="10" cy="11" r="2.2" fill="#fff"/><circle cx="20" cy="10" r="2.2" fill="#fff"/></svg>',
    "lock": '<svg viewBox="0 0 24 24" width="{s}" height="{s}"><rect x="5" y="10" width="14" height="10" fill="#fff"/><path d="M8 10V7a4 4 0 018 0v3" fill="none" stroke="#fff" stroke-width="2.4"/></svg>',
    "info": '<svg viewBox="0 0 24 24" width="{s}" height="{s}"><circle cx="12" cy="5.5" r="2.2" fill="#fff"/><rect x="10" y="9.5" width="4" height="11" fill="#fff"/></svg>',
}


def arrow(k, s=26):
    return ARROW[k].format(s=s)


def picto(k, s=22):
    return f'<span class="picto">{PICTO[k].format(s=s)}</span>'


# ---------------------------------------------------------------- map
def map_svg(mini=False, duck=True):
    W, Hh = 1320, 800
    o = [f'<svg viewBox="0 0 {W} {Hh}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Network map">',
         '<defs><pattern id="hx" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
         '<rect width="5" height="5" fill="#fff"/><rect width="2" height="5" fill="#8a8f98"/></pattern></defs>']
    paths = {
        "F": [(70, 50), (70, 300), (140, 370), (590, 370)],
        "J": [(290, 766), (290, 520), (440, 370)],
        "Y": [(70, 480), (70, 622)],
        "H": [(540, 770), (540, 560), (650, 450)],
        "L": [(680, 40), (680, 290)],
        "A": [(420, 140), (420, 200), (540, 320), (590, 320)],
        "D": [(980, 430), (770, 430)],
        "S": [(770, 330), (1130, 330)],
        "X1": [(900, 90), (1100, 90), (1210, 200), (1210, 230)],
        "X2": [(900, 170), (1000, 170), (1100, 270), (1130, 270)],
        "W": [(860, 772), (860, 566)],
        "J10": [(720, 450), (720, 502)],
    }
    for k in ["J", "J10", "Y", "W", "H", "D", "A", "X2", "X1", "L", "S", "F"]:
        c = LINES["J" if k == "J10" else k][1]
        pts = " ".join(f"{x},{y}" for x, y in paths[k])
        o.append(f'<polyline points="{pts}" fill="none" stroke="{c}" stroke-width="10" stroke-linejoin="round"/>')
    # buffer stop on Y
    o.append('<rect x="56" y="620" width="28" height="6" fill="#000"/>')
    if not mini:
        o.append('<text x="56" y="646" class="cap" style="font-weight:400;letter-spacing:0" fill="#555">data stays home</text>')

    def lab(x, y, s, note_ok=True):
        code, name, age, r, sealed, note, ind = s
        n = f'<span class="note">· {note}</span>' if note and note_ok else ""
        return (f'<foreignObject x="{x}" y="{y-10}" width="330" height="36"><div class="lab{" sealed" if sealed else ""}">'
                f'{name}<span class="age">{age}</span> {rbs(r)}{n}</div></foreignObject>')

    def stop_v(x, y, lid, s):
        c = LINES[lid][1]
        if s[4]:
            o.append(f'<circle cx="{x}" cy="{y}" r="7.5" fill="url(#hx)" stroke="#555" stroke-width="1.5"/>')
        else:
            o.append(f'<rect x="{x+5}" y="{y-3.5}" width="9" height="7" fill="{c}"/>')
        o.append(lab(x + 20 + (16 if s[6] else 0), y, s))

    def stop_h(x, y, lid, s, lx, ly):
        c = LINES[lid][1]
        o.append(f'<rect x="{x-3.5}" y="{y+5}" width="7" height="9" fill="{c}"/>')
        o.append(lab(lx, ly, s))

    for i, s in enumerate(STOPS["F"]):
        stop_v(70, 85 + 28 * i, "F", s)
    for i, s in enumerate(STOPS["J"][:9]):
        stop_v(290, 738 - 26 * i, "J", s)
    for i, s in enumerate(STOPS["Y"]):
        stop_v(70, 518 + 30 * i, "Y", s)
    for i, s in enumerate(STOPS["H"]):
        stop_v(540, 740 - 26 * (6 - i), "H", s)
    for i, s in enumerate(STOPS["W"]):
        stop_v(860, 592 + 26 * i, "W", s)
    stop_v(680, 215, "L", STOPS["L"][0])
    stop_v(420, 178, "A", STOPS["A"][0])
    stop_v(720, 502, "J", STOPS["J"][9])
    stop_h(1010, 90, "X1", STOPS["X1"][0], 975, 116)
    stop_h(950, 170, "X2", STOPS["X2"][0], 912, 196)
    stop_h(880, 430, "D", STOPS["D"][0], 800, 456)
    # yard interchange
    o.append('<circle cx="440" cy="370" r="10" fill="#fff" stroke="#000" stroke-width="3.5"/>')
    o.append('<text x="440" y="346" text-anchor="middle" style="font:700 15px var(--sans)">Feeds Yard'
             + ('' if mini else ' <tspan style="font:400 12px var(--mono)" fill="#555">~/feeds</tspan>') + '</text>')
    # hubs
    o.append('<rect x="590" y="290" width="180" height="160" rx="10" fill="#00205B"/>')
    o.append('<text x="680" y="322" text-anchor="middle" style="font:700 10.5px var(--mono);letter-spacing:.16em" fill="#FFDC00">KRUNG THEP APHIWAT</text>')
    o.append('<text x="680" y="356" text-anchor="middle" style="font:800 24px var(--sans)" fill="#fff">now.py</text>')
    o.append('<text x="680" y="404" text-anchor="middle" style="font:700 40px var(--mono)" fill="#FFDC00">0:39</text>')
    o.append('<text x="680" y="430" text-anchor="middle" style="font:400 12.5px var(--sans)" fill="#fff">next train: Listening</text>')
    o.append('<rect x="692" y="258" width="84" height="20" fill="#FFDC00"/><text x="734" y="272" text-anchor="middle" style="font:700 11px var(--mono);letter-spacing:.1em" fill="#00205B">BOARDING</text>')
    if duck:
        o.append('<image href="../../web/duck.svg" x="600" y="250" width="31" height="41"/>')
    # termini
    o.append('<rect x="1130" y="230" width="160" height="140" rx="10" fill="#BA0C2F"/>')
    o.append('<text x="1210" y="262" text-anchor="middle" style="font:700 10.5px var(--mono);letter-spacing:.16em" fill="#fff">PLATFORM 1</text>')
    o.append('<text x="1210" y="300" text-anchor="middle" style="font:800 23px var(--sans)" fill="#fff">htunteza</text><text x="1210" y="325" text-anchor="middle" style="font:800 23px var(--sans)" fill="#fff">.com</text>')
    o.append('<text x="1210" y="352" text-anchor="middle" style="font:700 12px var(--mono)" fill="#fff">1,374 today</text>')
    o.append('<rect x="1130" y="400" width="160" height="62" rx="10" fill="#00205B"/><text x="1210" y="424" text-anchor="middle" style="font:700 10.5px var(--mono);letter-spacing:.16em" fill="#FFDC00">PLATFORM 2</text><text x="1210" y="449" text-anchor="middle" style="font:800 21px var(--sans)" fill="#fff">Glance</text>')
    o.append('<rect x="1130" y="480" width="160" height="62" rx="10" fill="#000"/><text x="1210" y="504" text-anchor="middle" style="font:700 10.5px var(--mono);letter-spacing:.16em" fill="#FFDC00">PLATFORM 3</text><text x="1210" y="529" text-anchor="middle" style="font:800 21px var(--sans)" fill="#fff">ink</text>')
    if not mini:
        o.append('<foreignObject x="1130" y="552" width="170" height="80"><div style="font:400 12px/1.35 var(--sans);color:#333">Glance and ink take stops marked <span class="rb G">G</span> <span class="rb I">I</span> straight from the Feeds Yard.</div></foreignObject>')
    o.append('<rect x="780" y="520" width="160" height="46" rx="8" fill="#fff" stroke="#000" stroke-width="3.5"/><text x="860" y="549" text-anchor="middle" style="font:800 18px var(--sans)">fib' + ('' if mini else ' <tspan style="font:400 12px var(--mono)" fill="#555">depot · open</tspan>') + '</text>')

    # bullets + captions
    def bcap(x, y, lid, text, cx=None, cy=None, anchor="start"):
        c = LINES[lid][1]
        r = 18 if mini else 15
        o.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#fff" stroke="{c}" stroke-width="4.5"/><text x="{x}" y="{y+4.5}" text-anchor="middle" class="bt">{lid}</text>')
        fill = "#00205B" if lid == "S" else c
        if mini:
            text = text.split(" · ")[0]
        o.append(f'<text x="{cx if cx else x+24}" y="{cy if cy else y+5}" text-anchor="{anchor}" class="cap" fill="{fill}">{text}</text>')

    bcap(70, 50, "F", "FEEDS · every 10 min")
    bcap(680, 40, "L", "LISTENING · every 5 min")
    bcap(420, 140, "A", "AURORA · every 15 min")
    bcap(70, 480, "Y", "YARD SIDINGS")
    bcap(290, 770, "J", "JANET · sealed freight")
    bcap(540, 772, "H", "HOURLY · every hour")
    bcap(860, 774, "W", "FIB LINE · sealed, stays on fib")
    bcap(980, 430, "D", "HOLIDAY · daily", 958, 414, "end")
    bcap(900, 90, "X1", "OPENALEX · every 6 h", 924, 74)
    bcap(900, 170, "X2", "GITHUB · every 6 h", 924, 154)
    bcap(810, 330, "S", "NOW.JSON · 23.4 KB · 2m old", 834, 314)
    o.append("</svg>")
    return "".join(o)


LEGEND = ('<div class="legend"><span><svg width="26" height="18"><rect y="6" width="26" height="6" fill="#1D4DA3"/><rect x="10" y="12" width="6" height="6" fill="#1D4DA3"/></svg> stop</span>'
          '<span><svg width="22" height="22"><circle cx="11" cy="11" r="8" fill="#fff" stroke="#000" stroke-width="3"/></svg> interchange</span>'
          '<span><i class="seal hatch"></i> sealed: name and age only</span>'
          '<span><span class="rb S" style="margin:0">S</span><span class="rb G">G</span><span class="rb I">I</span>&nbsp; read by site · Glance · ink</span></div>')


def page(title, body, css, tag):
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{title}</title><style>{CSS}{css}</style></head><body>{body}<div class="mock">{tag}</div></body></html>')


# ---------------------------------------------------------------- A
def plats(r):
    return '<span class="pl">' + "".join(f'<b class="{"on" if k in r else ""}">{RD[k][0]}</b>' for k in "SGI") + "</span>"


def board_rows(words=False, freight=True):
    def who(r):
        if words:
            return '<span class="who">' + (" · ".join(RD[k][2] for k in r) if r else "nobody · stays put") + "</span>"
        return plats(r)
    o = []
    for t, l, r, rem, kind in DEPS:
        o.append(f'<div class="row {kind}"><span class="t">{flap(t, 5, "y")}</span>{bul(l)}<span class="tr">{flap(LINES[l][0], 10)}</span>'
                 f'{who(r)}<span class="rem"><em class="st {rem.lower().replace(" ", "")}">{rem}</em></span></div>')
    if freight:
        o.append('<div class="sub eyebrow">Freight · no timetable</div>')
    for l, r, rem, sealed in (FREIGHT if freight else []):
        name = {"W": "FIB LINE", "Y": "SIDINGS"}.get(l, LINES[l][0])
        o.append(f'<div class="row fr"><span class="t">{flap("--:--", 5, "seal" if sealed else "y")}</span>{bul(l)}<span class="tr">{flap(name, 10, "seal" if sealed else "")}</span>'
                 f'{who(r)}<span class="rem"><em class="txt">{rem}</em></span></div>')
    return "".join(o)


def arrivals():
    return "".join(f'<li><b class="mono">{t}</b>{bul(l, "sm")}<span>{LINES[l][0]}</span><em>arrived</em></li>' for t, l in ARRS[:6])


def stats():
    return ('<div class="stats"><div class="stat y"><b>1,374</b><span>passengers today</span></div>'
            '<div class="stat r"><b>4,854</b><span>fare dodgers (bots) turned away this week</span></div>'
            '<div class="stat"><b>100%</b><span>trains on time, 7 days</span></div>'
            '<div class="stat"><b>14/14</b><span>lines running</span></div></div>')


BOARD_CSS = r"""
.board{background:var(--navy);color:#fff;padding:26px 28px 24px}
.board h2{margin:0;font:800 30px/1 var(--sans);letter-spacing:.02em;color:var(--yellow);display:flex;align-items:center;gap:12px}
.board .hd,.board .row{display:grid;grid-template-columns:140px 30px 280px 112px 1fr;gap:0 18px;align-items:center}
.board .hd{margin:20px 0 8px;font:700 11px/1 var(--mono);letter-spacing:.18em;color:#aebbd8}
.board .row{padding:5px 0}
.board .row.now{outline:2px solid var(--yellow);outline-offset:3px}
.board .sub{color:#aebbd8;margin:20px 0 8px;padding-top:16px;border-top:2px solid #2b4580}
.pl{display:inline-flex;gap:5px}
.pl b{width:32px;height:32px;display:flex;align-items:center;justify-content:center;font:800 17px/1 var(--sans);color:#52679a;border:2px solid #2b4580}
.pl b.on{background:var(--yellow);border-color:var(--yellow);color:var(--navy)}
.who{font:600 15px var(--sans);color:#fff}
.st{font:700 14px/1 var(--mono);font-style:normal;letter-spacing:.12em;padding:8px 10px;display:inline-block;border:2px solid #2b4580;color:#c8d2ea}
.st.boarding{background:var(--yellow);border-color:var(--yellow);color:var(--navy)}
.st.tomorrow{border-style:dashed}
.txt{font:400 13px var(--mono);font-style:normal;color:#c8d2ea}
.arr{margin-top:22px;border-top:2px solid #2b4580;padding-top:16px}
.arr ul{list-style:none;margin:12px 0 0;padding:0;display:grid;grid-template-columns:repeat(3,1fr);gap:10px 24px}
.arr li{display:flex;align-items:center;gap:9px;font-size:15px}
.arr li b{color:var(--yellow);font-weight:700}.arr li em{font:400 12px var(--mono);font-style:normal;color:#aebbd8;margin-left:auto}
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}
.stat{background:#fff;padding:20px 24px 22px;color:var(--navy)}
.stat b{display:block;font:700 44px/1.05 var(--mono)}
.stat span{font-size:16px;color:#222}
.stat.y{background:var(--yellow)}.stat.y span{color:var(--navy)}
.stat.r{background:var(--red);color:#fff}.stat.r span{color:#fff}
.legend{display:flex;flex-wrap:wrap;gap:8px 34px;align-items:center;font-size:14px}
.legend span{display:inline-flex;align-items:center;gap:8px}
.legend .seal{width:18px;height:18px;border-radius:50%;border:1.5px solid #555;display:inline-block}
@media(max-width:700px){
 .wrap{padding:0 10px}
 .board{padding:18px 12px}
 .board h2{font-size:24px;margin-bottom:14px}
 .flap{gap:2px}.flap i{width:17px;height:28px;font-size:15px;line-height:28px}
 .board .hd{display:none}
 .board .row{grid-template-columns:93px 26px 1fr;gap:6px 8px;padding:9px 0;border-top:1px solid #2b4580}
 .board .row .bul{width:26px;height:26px;font-size:10px;border-width:3px}
 .board .row .pl,.board .row .who{grid-column:1/3}.board .row .rem{grid-column:3}
 .pl b{width:26px;height:26px;font-size:14px}
 .st{font-size:12px;padding:6px 8px}
 .board .row.now{outline-offset:1px}
 .arr ul{grid-template-columns:1fr 1fr;gap:10px 14px}.arr li{font-size:14px}.arr li em{display:none}
 .stats{grid-template-columns:1fr 1fr}.stat{padding:14px 14px 16px}.stat b{font-size:30px}.stat span{font-size:13px}
}
"""


def build_a():
    global A_CSS
    A_CSS = css = BOARD_CSS + r"""
header{background:var(--navy);color:#fff}
header .wrap{display:flex;align-items:center;gap:20px;padding-top:22px;padding-bottom:22px}
header h1{margin:4px 0 0;font:800 44px/1 var(--sans)}
header .eyebrow{color:#aebbd8}
header .clk{margin-left:auto;display:flex;align-items:center;gap:20px;text-align:right}
header .clk b{display:block;font:700 46px/1 var(--mono);letter-spacing:.04em}
header .clk span{font-size:14px;color:#d5dcee}
.sign{background:var(--yellow);color:var(--navy)}
.sign .wrap{display:flex;align-items:center;gap:0;min-height:68px}
.sign .it{display:flex;align-items:center;gap:12px;font:800 25px/1 var(--sans);padding:0 28px 0 0;margin-right:28px;border-right:3px solid var(--navy);height:40px}
.sign .it:last-of-type{border:0}
.sign .it small{font:400 14px var(--sans);display:block;margin-top:3px}
.sign .pics{margin-left:auto;display:flex;gap:6px}
.picto{width:40px;height:40px;background:var(--navy);display:inline-flex;align-items:center;justify-content:center}
.sign.thin .wrap{min-height:56px}.sign.thin .it{font-size:21px}
.hall{display:grid;grid-template-columns:1fr 400px;gap:8px;margin:24px 0 8px}
.plats{display:grid;gap:8px;grid-template-rows:repeat(3,1fr)}
.plat{background:#fff;display:grid;grid-template-columns:92px 1fr}
.plat .num{background:var(--yellow);color:var(--navy);display:flex;flex-direction:column;align-items:center;justify-content:center;font:800 76px/1 var(--sans)}
.plat .num small{font:700 10px/1 var(--mono);letter-spacing:.16em;margin-bottom:6px}
.plat .bd{padding:16px 18px 16px;border-top:8px solid var(--pc)}
.plat h3{margin:0 0 2px;font:800 26px/1.1 var(--sans)}
.plat p{margin:0;font-size:13.5px;color:#333}
.plat dl{margin:14px 0 0}
.plat dt{font:700 10.5px/1.2 var(--mono);letter-spacing:.12em;text-transform:uppercase;color:#444;margin:12px 0 6px}
.plat dd{margin:0;display:flex;flex-wrap:wrap;gap:4px;align-items:center;font:700 17px var(--sans);color:var(--navy)}
.plat dd .in{font:700 15px var(--mono);background:var(--navy);color:var(--yellow);padding:3px 7px;margin-left:auto}
.plat dd .bul{width:26px;height:26px;font-size:10px;border-width:3px}
.wall{display:grid;grid-template-columns:1fr 400px;gap:8px;margin:24px 0 60px}
.poster{background:#fff;border:10px solid #000;padding:18px 20px 12px}
.poster h3{margin:0 0 6px;font:800 22px/1 var(--sans);display:flex;justify-content:space-between;align-items:baseline}
.poster h3 a{font:600 14px var(--sans)}
.poster .legend{border-top:2px solid #000;padding-top:10px;margin-top:6px;font-size:13px}
.freight{background:#fff;padding:20px 22px}
.freight h3{margin:0 0 4px;font:800 22px/1.1 var(--sans)}
.freight p{margin:0 0 14px;font-size:14px;color:#333}
.freight ul{list-style:none;margin:0;padding:0;display:grid;gap:5px}
.freight li{display:flex;justify-content:space-between;align-items:center;padding:6px 10px;font:600 14.5px var(--sans);border:1px solid #9aa0ab}
.freight li span:last-child{font:400 12px var(--mono);background:#fff;padding:1px 5px}
.freight li span:first-child{background:#fff;padding:0 5px}
@media(max-width:700px){
 header .wrap{gap:12px;padding-top:14px;padding-bottom:14px}
 header h1{font-size:23px}header .eyebrow{font-size:9px;letter-spacing:.1em}
 .logo{width:46px;height:46px;font-size:12px;padding:5px}
 header .clk{gap:0}header .clk div{display:none}header .clk .clock{width:62px;height:62px}
 .sign .wrap{min-height:50px}.sign .it{font-size:17px;padding-right:12px;margin-right:12px;height:30px;gap:6px}
 .sign .it svg{width:20px;height:20px}.sign .it.x,.sign .pics{display:none}
 .hall,.wall{grid-template-columns:1fr;margin-top:10px}
 .plats{grid-template-rows:none}
 .plat{grid-template-columns:64px 1fr}.plat .num{font-size:52px}.plat h3{font-size:22px}
 .poster{border-width:6px;padding:12px 10px}
}
"""
    def plat(n, pc, name, sub, nxt, nt, cd, calls, extra):
        return (f'<div class="plat" style="--pc:{pc}"><div class="num"><small>PLATFORM</small>{n}</div><div class="bd"><h3>{name}</h3><p>{sub}</p>'
                f'<dl><dt>Next train</dt><dd>{bul(nxt)} {LINES[nxt][0]} · {nt}<span class="in">{cd}</span></dd>'
                f'<dt>Calling here</dt><dd>{"".join(bul(c) for c in calls)}</dd></dl></div></div>')
    sealed = "".join(f'<li class="hatch"><span>{n}</span><span>{a}</span></li>' for n, a in
                     [("YNAB", "2m"), ("Actual Jct", "2m"), ("work.json", "2m"), ("Usage dashboard", "4m"), ("YouTube", "9m"),
                      ("Pocket ID", "14m"), ("Tailscale", "14m"), ("HostHatch", "14m"), ("cron_watch", "14m"), ("GoatCounter", "14m"),
                      ("fib line · 7 stops", "14m"), ("Audiobook sorter", "14m")])
    body = f"""
<header><div class="wrap"><div class="logo">now</div><div><div class="eyebrow">now.htunteza.com · data railway</div><h1>Krung Thep Aphiwat</h1></div>
<div class="clk"><div><b>18:14</b><span>Bangkok time · board live</span></div>{clock_svg(104)}</div></div></header>
<div class="sign"><div class="wrap"><div class="it">{arrow('down')}<div>Departures</div></div><div class="it">{arrow('right')}<div>Platforms 1–3</div></div>
<div class="it x">{arrow('down')}<div>Network map</div></div><div class="pics">{picto('train')}{picto('map')}{picto('lock')}{picto('info')}</div></div></div>
<div class="wrap">
<div class="hall">
 <section class="board"><h2>Departures</h2>
 <div class="hd"><span>TIME</span><span>LINE</span><span>TRAIN</span><span>PLATFORM</span><span>REMARKS</span></div>
 {board_rows()}
 <div class="arr"><div class="eyebrow" style="color:var(--yellow)">Arrivals · last runs</div><ul>{arrivals()}</ul></div>
 </section>
 <div class="plats">
 {plat(1, '#BA0C2F', 'htunteza.com', 'The public site. Reads now.json, 23.4 KB, 2 min old.', 'L', '18:15', '0:39', ['L','A','X1','F','X2','H','D','P','J'], '')}
 {plat(2, '#00205B', 'Glance', 'The private dashboard. Reads the Feeds Yard directly.', 'A', '18:15', '0:32', ['F','A','X1','J'], '')}
 {plat(3, '#000', 'ink', 'The e-ink tablet. Reads the Feeds Yard directly.', 'X1', '18:17', '2:30', ['F','X1','J'], '')}
 </div>
</div>
{stats()}
</div>
<div class="sign thin" style="margin-top:24px"><div class="wrap"><div class="it">{arrow('down',22)}<div>Network map</div></div><div class="it">{arrow('right',22)}<div>Sealed freight</div></div></div></div>
<div class="wrap"><div class="wall">
 <div class="poster"><h3>Network map <a href="#">Open the full map →</a></h3><div class="map mini">{map_svg(True)}</div>{LEGEND}</div>
 <div class="freight"><h3>Sealed freight</h3><p>Private wagons. The board shows the name and the time of the last run. The cargo stays on board.</p><ul>{sealed}</ul></div>
</div></div>"""
    (OUT / "A.html").write_text(page("Mock A · Departure hall", body, css, "Mock A · departure hall"))


# ---------------------------------------------------------------- B
def build_b():
    css = BOARD_CSS + r"""
body{background:#fff}
header{border-bottom:3px solid #000}
header .wrap{display:flex;align-items:center;gap:16px;padding-top:14px;padding-bottom:14px}
header h1{margin:0;font:800 24px/1 var(--sans)}header .eyebrow{color:#444;margin-top:5px;font-size:10.5px}
.logo{width:46px;height:46px;font-size:12px;padding:5px}
header .clk{margin-left:auto;font:700 30px/1 var(--mono);color:var(--navy)}
header .clk small{font:400 13px var(--sans);color:#333;margin-right:12px}
.hero{background:var(--navy);padding:0 0 44px}
.hang{display:flex;justify-content:space-between;padding:0 180px;height:34px}
.hang i{width:10px;background:#000}
.rib{background:#fff;border:6px solid #000;--c:#9A2A25}
.rib .top{display:grid;grid-template-columns:1fr auto;align-items:end;padding:30px 44px 26px}
.rib .now{display:inline-block;background:var(--yellow);color:var(--navy);font:700 13px/1 var(--mono);letter-spacing:.16em;padding:8px 12px;margin-bottom:16px}
.rib h2{margin:0;font:800 128px/.95 var(--sans);letter-spacing:-.02em;color:#000;display:flex;align-items:center;gap:28px}
.rib h2 .bul{width:104px;height:104px;border-width:13px;font-size:46px}
.rib .route{margin-top:16px;font:600 20px var(--sans);color:#222;display:flex;gap:12px;align-items:center;flex-wrap:wrap}
.rib .route svg{color:var(--c)}
.rib .cd{text-align:right}
.rib .cd b{display:block;font:700 96px/.9 var(--mono);color:var(--navy)}
.rib .cd span{font:700 12px var(--mono);letter-spacing:.16em;color:#444}
.band{height:44px;background:var(--c);position:relative;display:flex;align-items:center;justify-content:center}
.band::after{content:"";position:absolute;right:28px;top:11px;width:22px;height:22px;border-top:7px solid #fff;border-right:7px solid #fff;transform:rotate(45deg)}
.band b{background:#fff;color:#000;font:800 15px/1 var(--mono);padding:6px 16px;letter-spacing:.1em}
.pn{display:grid;grid-template-columns:1fr 1fr;padding:20px 44px 24px}
.pn div{display:flex;gap:16px;align-items:center}
.pn div:last-child{justify-content:flex-end;text-align:right}
.pn b{display:block;font:800 40px/1 var(--sans)}
.pn span{font:400 14px var(--mono);color:#444}
.sec{margin:34px 0 14px;display:flex;align-items:baseline;gap:20px;flex-wrap:wrap}
.sec h3{margin:0;font:800 28px/1 var(--sans)}
.sec .legend{font-size:14px;margin-left:auto}
.next{display:grid;grid-template-columns:repeat(6,1fr);gap:8px}
.nx{border-top:12px solid var(--c);background:var(--grey);padding:14px 16px 14px}
.nx .t{font:700 30px/1 var(--mono);color:var(--navy)}
.nx .n{display:flex;align-items:center;gap:8px;font:800 19px var(--sans);margin:10px 0 8px}
.nx .w{font-size:13px;color:#333}
.cols{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;align-items:start}
.stack{display:grid;gap:8px}
.pan{background:var(--grey)}
.pan .ph{background:var(--c);color:#fff;padding:12px 14px;display:flex;align-items:center;gap:10px}
.pan .ph b{font:800 19px/1 var(--sans);display:block}
.pan .ph small{font:400 12px var(--mono);display:block;margin-top:3px}
.pan .to{font:700 10.5px/1.3 var(--mono);letter-spacing:.1em;text-transform:uppercase;padding:10px 14px 0;color:#333}
.pan ul{list-style:none;margin:8px 0 0 28px;padding:6px 0 14px;border-left:8px solid var(--c)}
.pan li{position:relative;padding:6px 14px 6px 18px;font:600 16px/1.25 var(--sans);display:flex;gap:4px;align-items:baseline}

.pan li::before{content:"";position:absolute;left:0;top:13px;width:9px;height:6px;background:var(--c)}
.pan li.ind{padding-left:30px}.pan li.ind::before{width:22px}
.pan li.sealed::before{left:-12px;top:8px;width:16px;height:16px;border-radius:50%;border:1.5px solid #555;background:repeating-linear-gradient(135deg,#fff 0 3px,#8a8f98 3px 5px)}
.pan li .nm{flex:1}.pan li .nm small{display:block;font:400 12px var(--sans);color:#444}
.pan li .age{font:400 12px var(--mono);color:#444;margin-left:6px}
.pan li .rb{margin-left:2px}
.exits{display:grid;grid-template-columns:repeat(3,1fr) 1.1fr;gap:8px;margin-top:34px}
.exit{color:#fff;padding:18px 20px;background:var(--pc)}
.exit small{font:700 11px var(--mono);letter-spacing:.16em;color:var(--yellow)}
.exit b{display:block;font:800 26px/1.15 var(--sans)}.exit span{font-size:13.5px}
.maplink{background:var(--yellow);color:var(--navy);padding:18px 20px;display:flex;align-items:center;justify-content:space-between;font:800 26px/1.1 var(--sans);text-decoration:none}
.maplink small{display:block;font:400 13.5px var(--sans);margin-top:4px}
.stats{margin:8px 0 70px}.stat{background:var(--grey)}
@media(max-width:700px){
 header h1{font-size:19px}header .clk small{display:none}header .clk{font-size:22px}
 .hang{padding:0 60px;height:18px}.hero{padding-bottom:16px}.hero .wrap{padding:0 8px}
 .rib{border-width:4px}.rib .top{grid-template-columns:1fr;padding:16px 16px 14px;gap:12px}
 .rib h2{font-size:52px;gap:12px}.rib h2 .bul{width:46px;height:46px;border-width:6px;font-size:20px}
 .rib .route{font-size:15px;gap:6px}.rib .route svg{width:16px;height:16px}
 .rib .cd{text-align:left;display:flex;align-items:baseline;gap:12px}.rib .cd b{font-size:46px}
 .band{height:28px}.band::after{top:6px;width:14px;height:14px;border-width:5px;right:16px}.band b{font-size:12px;padding:4px 10px}
 .pn{padding:12px 14px 14px}.pn b{font-size:22px}.pn span{font-size:10.5px;display:block}.pn div div{display:block}.pn div{gap:6px}.pn svg{width:20px;height:20px}
 .sec{margin:22px 0 10px}.sec h3{font-size:22px}.sec .legend{margin-left:0;font-size:12.5px;gap:6px 14px}
 .next{grid-template-columns:1fr 1fr}.nx .t{font-size:24px}
 .cols{grid-template-columns:1fr}
 .exits{grid-template-columns:1fr;margin-top:22px}
}
"""
    def pan(lid):
        name, c, freq, to = LINES[lid]
        lis = []
        for code, nm, age, r, sealed, note, ind in STOPS[lid]:
            cls = " ".join(x for x in ("sealed" if sealed else "", "ind" if ind else "") if x)
            n = f"<small>{note}</small>" if note else ""
            lis.append(f'<li class="{cls}"><span class="nm">{nm}{n}</span>{rbs(r)}<span class="age">{age}</span></li>')
        return (f'<div class="pan" style="--c:{c}"><div class="ph">{bul(lid)}<div><b>{name}</b><small>{freq}</small></div></div>'
                f'<div class="to">to {to}</div><ul>{"".join(lis)}</ul></div>')
    nxt = "".join(
        f'<div class="nx" style="--c:{LINES[l][1]}"><div class="t">{t}</div><div class="n">{bul(l,"sm")}{LINES[l][0]}</div><div class="w">{w}</div></div>'
        for t, l, w in [("18:15", "A", "for site · Glance"), ("18:17", "X1", "for site · Glance · ink"), ("18:22", "F", "for site · Glance · ink"),
                        ("18:47", "X2", "for site"), ("19:00", "H", "for site"), ("07:20", "D", "for site · tomorrow")])
    rleg = ('<div class="legend"><span>Read by</span><span><span class="rb S" style="margin:0">S</span> htunteza.com</span><span><span class="rb G" style="margin:0">G</span> Glance</span>'
            '<span><span class="rb I" style="margin:0">I</span> ink</span><span><i class="seal hatch"></i> sealed: name and age only</span></div>')
    body = f"""
<header><div class="wrap"><div class="logo">now</div><div><h1>Krung Thep Aphiwat</h1><div class="eyebrow">now.htunteza.com · data railway</div></div>
<div class="clk"><small>Bangkok time</small>18:14:30</div></div></header>
<div class="hero"><div class="wrap"><div class="hang"><i></i><i></i></div>
<div class="rib"><div class="top"><div><span class="now">NOW BOARDING · PLATFORM 1 · HTUNTEZA.COM</span>
<h2>{bul('L')}Listening</h2>
<div class="route">Koito {arrow('right',20)} now.py {arrow('right',20)} now.json {arrow('right',20)} htunteza.com <span class="mono" style="font-weight:400;font-size:15px;color:#444">· “Perfect – Ed Sheeran”</span></div></div>
<div class="cd"><span>DEPARTS IN</span><b>0:39</b></div></div>
<div class="band"><b>L · EVERY 5 MIN</b></div>
<div class="pn"><div>{arrow('left',34)}<div><b>Feeds</b><span>previous · arrived 18:12</span></div></div><div><div><b>Aurora</b><span>next · due 18:15</span></div>{arrow('right',34)}</div></div>
</div></div></div>
<div class="wrap">
<div class="sec"><h3>Following trains</h3></div>
<div class="next">{nxt}</div>
<div class="sec"><h3>Calling at</h3>{rleg}</div>
<div class="cols">{pan('F')}{pan('H')}{pan('J')}{pan('W')}<div class="stack">{pan('L')}{pan('A')}</div><div class="stack">{pan('D')}{pan('P')}</div><div class="stack">{pan('X1')}{pan('X2')}</div>{pan('Y')}</div>
<div class="exits">
<div class="exit" style="--pc:#BA0C2F"><small>EXIT 1</small><b>htunteza.com</b><span>reads now.json · 1,374 passengers today</span></div>
<div class="exit" style="--pc:#00205B"><small>EXIT 2</small><b>Glance</b><span>reads the Feeds Yard directly</span></div>
<div class="exit" style="--pc:#000"><small>EXIT 3</small><b>ink</b><span>e-ink tablet · reads the Feeds Yard</span></div>
<a class="maplink" href="#"><div>Network map<small>The full diagram is on its own page.</small></div>{arrow('right',34)}</a>
</div>
{stats()}
</div>"""
    (OUT / "B.html").write_text(page("Mock B · Platform view", body, css, "Mock B · platform view"))


# ---------------------------------------------------------------- C
def build_c():
    css = BOARD_CSS + r"""
header{background:var(--navy);color:#fff}
header .wrap{display:flex;align-items:center;gap:16px;padding-top:14px;padding-bottom:14px}
header h1{margin:3px 0 0;font:800 26px/1 var(--sans)}header .eyebrow{color:#aebbd8;font-size:10.5px}
.logo{width:48px;height:48px;font-size:12px;padding:5px}
header .clk{margin-left:auto;font:700 32px/1 var(--mono)}
header .clk small{font:400 13px var(--sans);color:#d5dcee;margin-right:12px}
.sheet{background:#fff;margin-top:16px;padding:16px 24px 14px}
.sheet .ttl{display:flex;justify-content:space-between;align-items:baseline;margin-bottom:2px}
.sheet .ttl h2{margin:0;font:800 22px/1 var(--sans)}
.sheet .legend{border-top:2px solid #000;padding-top:12px;margin-top:4px}
.scroll{overflow:hidden}
.hint{display:none}
.low{display:grid;grid-template-columns:1fr 400px;gap:8px;margin:8px 0 8px}
.side{display:grid;gap:8px;grid-template-rows:auto 1fr}.side .stats{grid-auto-rows:1fr}
.side .board{padding:22px 24px}
.side .arr{margin:0;border:0;padding:0}.side .arr ul{grid-template-columns:1fr}
.side .stats{grid-template-columns:1fr 1fr}
.side .stat{padding:16px 18px}.side .stat b{font-size:32px}.side .stat span{font-size:13.5px}
.board .hd,.board .row{grid-template-columns:140px 30px 280px 190px 1fr}
.foot{margin:0 0 60px;font-size:14px;color:#333}
@media(max-width:700px){
 header h1{font-size:19px}header .eyebrow{font-size:8.5px;letter-spacing:.08em}header .clk small{display:none}header .clk{font-size:20px}
 .sheet{padding:12px 10px;margin-top:8px}
 .scroll{overflow-x:auto;border:2px solid #000}.scroll .map{width:1000px}
 .hint{display:block;font:600 13px var(--sans);margin:6px 0 2px}
 .sheet .ttl span{display:none}
 .low{grid-template-columns:1fr}
 .board .row{grid-template-columns:93px 26px 1fr}
 .side .stat b{font-size:28px}
}
"""
    body = f"""
<header><div class="wrap"><div class="logo">now</div><div><div class="eyebrow">now.htunteza.com · data railway</div><h1>Krung Thep Aphiwat</h1></div>
<div class="clk"><small>Bangkok time · map live</small>18:14:30</div></div></header>
<div class="wrap">
<div class="sheet"><div class="ttl"><h2>Network map</h2><span class="mono" style="font-size:12.5px;color:#444">every line ends at Central or at a platform · times show the age of the last run</span></div>
<div class="scroll" id="sc"><div class="map">{map_svg(False)}</div></div><div class="hint">Drag the map sideways to see every line →</div>{LEGEND}</div>
<div class="low">
 <section class="board"><h2>Departures</h2>
 <div class="hd"><span>TIME</span><span>LINE</span><span>TRAIN</span><span>READ BY</span><span>REMARKS</span></div>
 {board_rows(True, False)}</section>
 <div class="side"><section class="board"><div class="arr"><div class="eyebrow" style="color:var(--yellow)">Arrivals · last runs</div><ul>{arrivals()}</ul></div></section>{stats()}</div>
</div>
<p class="foot">The board updates every 30 seconds. <a href="#">htunteza.com</a></p>
</div>
<script>var s=document.getElementById('sc');if(s)s.scrollLeft=370;</script>"""
    (OUT / "C.html").write_text(page("Mock C · Clean map", body, css, "Mock C · clean map"))



# ---------------------------------------------------------------- A2
def build_a2():
    global A2_CSS
    A2_CSS = css = A_CSS + r"""
header .clk{gap:14px;align-items:flex-end}
header .clk .dg{text-align:right;padding-bottom:6px}
header .clk b{font-size:24px}
header .clk span{font-size:13px}
header .clk .duck{width:46px;height:auto;display:block;margin-left:6px}
header .clk .clock{display:block}
.info{background:#000;color:#fff}
.info .wrap{display:flex;align-items:center;gap:16px;min-height:50px}
.info .tag{display:flex;align-items:center;gap:10px;font:700 12px/1 var(--mono);letter-spacing:.18em;color:var(--yellow)}
.info .tag .picto{width:28px;height:28px;background:var(--yellow)}
.info .tag .picto svg circle,.info .tag .picto svg rect{fill:#000}
.info p{margin:0;font:600 17px/1.3 var(--mono);color:var(--yellow)}
.info .n{margin-left:auto;font:400 12px var(--mono);color:#b9bcc4}
.pl b{display:none}.pl b.on{display:flex}
.pl .none{font:400 13px var(--mono);color:#7f90b8}
.pt,.pn2,.ptiles,.strips{display:none}
.wall{display:block}
.poster{padding:20px 28px 14px}
.poster h3{font-size:26px;margin-bottom:0}
.poster h3 span{font:400 13px var(--mono);color:#444}
.pan{background:#fff;--c:#000}
.pan .ph{background:var(--c);color:#fff;padding:9px 12px;display:flex;align-items:center;gap:10px}
.pan .ph b{font:800 17px/1 var(--sans)}.pan .ph small{font:400 12px var(--mono);margin-left:auto}
.pan ul{list-style:none;margin:0 0 0 22px;padding:6px 0 8px;border-left:7px solid var(--c)}
.pan li{position:relative;padding:4px 12px 4px 16px;font:600 15px/1.25 var(--sans);display:flex;gap:4px;align-items:baseline}
.pan li::before{content:"";position:absolute;left:0;top:11px;width:8px;height:6px;background:var(--c)}
.pan li.ind{padding-left:28px}.pan li.ind::before{width:20px}
.pan li.sealed::before{left:-11px;top:6px;width:15px;height:15px;border-radius:50%;border:1.5px solid #555;background:repeating-linear-gradient(135deg,#fff 0 3px,#8a8f98 3px 5px)}
.pan li .nm{flex:1}.pan li .age{font:400 12px var(--mono);color:#444;margin-left:6px}
@media(max-width:700px){
 header .clk{gap:8px;align-items:flex-end}header .clk .dg{display:none}
 header .clk .duck{width:26px}header .clk .clock{width:64px;height:64px}
 header h1{font-size:21px}
 .info .wrap{gap:10px;min-height:0;padding-top:9px;padding-bottom:9px;align-items:flex-start}
 .info .tag span.w,.info .n{display:none}.info p{font-size:13.5px}
 .board .row{grid-template-columns:50px 24px 1fr auto auto;gap:0 7px;padding:8px 0;align-items:center}
 .board .row .flap{display:none}.pt,.pn2{display:block}
 .pt{font:700 15px/1 var(--mono);color:var(--yellow);white-space:nowrap}
 .board .row.fr .pt{font-size:13px}
 .pn2{font:700 16px/1.1 var(--sans);color:#fff}
 .board .row.fr.sl .pn2,.board .row.fr.sl .pt{background:repeating-linear-gradient(135deg,var(--cell) 0 4px,#3b4868 4px 6px);padding:5px 3px;color:#dfe4f0}
 .board .row.fr.sl .pn2{padding:4px 8px;justify-self:start;display:inline-block}
 .board .row .bul{width:24px;height:24px;font-size:9px;border-width:3px}
 .board .row .pl,.board .row .rem{grid-column:auto}
 .pl{gap:2px}.pl b{width:17px;height:17px;font-size:11px;border:0}
 .pl .none{display:none}
 .st{font-size:10.5px;padding:5px 6px;letter-spacing:.08em}
 .txt{font-size:11px}
 .board .row.now{outline-offset:0;padding-left:4px;padding-right:4px;margin:0 -4px}
 .board .sub{margin:12px 0 6px;border-top:0}
 .plats{display:none}
 .ptiles{display:grid;grid-template-columns:repeat(3,1fr);gap:6px}
 .ptile{background:#fff;border-top:6px solid var(--pc);padding:0 0 10px}
 .ptile .n{background:var(--yellow);color:var(--navy);font:800 26px/1 var(--sans);padding:6px 10px;display:flex;align-items:baseline;gap:6px}
 .ptile .n small{font:700 8.5px var(--mono);letter-spacing:.1em}
 .ptile h3{margin:9px 10px 6px;font:800 15px/1.1 var(--sans)}
 .ptile div.nx{margin:0 10px;font:700 12.5px var(--mono);color:var(--navy);display:flex;align-items:center;gap:5px}
 .ptile .bul{width:22px;height:22px;font-size:9px;border-width:3px}
 .ptile em{display:block;margin:5px 10px 0;font:400 11px/1.2 var(--sans);font-style:normal;color:#333}
 .hall{gap:6px}.stats{gap:6px;margin-top:6px}
 .poster{display:none}
 .strips{display:grid;gap:6px;margin:10px 0 0}
 .strips .rl{font-size:12.5px;display:flex;flex-wrap:wrap;gap:6px 12px;align-items:center;padding:4px 2px}
 .strips .rl i{width:15px;height:15px;border-radius:50%;border:1.5px solid #555;display:inline-block;vertical-align:-3px}
 .full{display:flex;justify-content:space-between;align-items:center;background:var(--yellow);color:var(--navy);font:800 20px var(--sans);padding:14px 16px;text-decoration:none;margin-top:2px}
 .wall{margin-bottom:50px}
}
"""
    def plat(n, pc, name, sub, nxt, nt, cd, calls):
        return (f'<div class="plat" style="--pc:{pc}"><div class="num"><small>PLATFORM</small>{n}</div><div class="bd"><h3>{name}</h3><p>{sub}</p>'
                f'<dl><dt>Next train</dt><dd>{bul(nxt)} {LINES[nxt][0]} · {nt}<span class="in">{cd}</span></dd>'
                f'<dt>Calling here</dt><dd>{"".join(bul(c) for c in calls)}</dd></dl></div></div>')
    def ptile(n, pc, name, nxt, nt, note):
        return (f'<div class="ptile" style="--pc:{pc}"><div class="n">{n}<small>PLATFORM</small></div><h3>{name}</h3>'
                f'<div class="nx">{bul(nxt)}{nt}</div><em>{note}</em></div>')
    def pl(r):
        if not r:
            return '<span class="pl"><span class="none">stays put</span></span>'
        return '<span class="pl">' + "".join(f'<b class="on">{RD[k][0]}</b>' for k in r) + "</span>"
    rows = []
    for t, l, r, rem, kind in DEPS:
        rows.append(f'<div class="row {kind}"><span class="t">{flap(t, 5, "y")}<b class="pt">{t}</b></span>{bul(l)}<span class="tr">{flap(LINES[l][0], 10)}<b class="pn2">{LINES[l][0]}</b></span>'
                    f'{pl(r)}<span class="rem"><em class="st {rem.lower().replace(" ", "")}">{rem}</em></span></div>')
    rows.append('<div class="sub eyebrow">Freight · no timetable</div>')
    for l, r, rem, sealed in FREIGHT:
        name = {"W": "FIB LINE", "Y": "SIDINGS"}.get(l, LINES[l][0])
        nm2 = {"W": "fib line", "Y": "Sidings"}.get(l, LINES[l][0])
        rows.append(f'<div class="row fr {"sl" if sealed else ""}"><span class="t">{flap("--:--", 5, "seal" if sealed else "y")}<b class="pt">--:--</b></span>{bul(l)}'
                    f'<span class="tr">{flap(name, 10, "seal" if sealed else "")}<b class="pn2">{nm2}</b></span>'
                    f'{pl(r)}<span class="rem"><em class="txt">{rem}</em></span></div>')
    def pan(lid):
        name, c, freq, to = LINES[lid]
        lis = []
        for code, nm, age, r, sealed, note, ind in STOPS[lid]:
            cls = " ".join(x for x in ("sealed" if sealed else "", "ind" if ind else "") if x)
            lis.append(f'<li class="{cls}"><span class="nm">{nm}</span>{rbs(r)}<span class="age">{age}</span></li>')
        return (f'<div class="pan" style="--c:{c}"><div class="ph">{bul(lid, "sm")}<b>{name}</b><small>{freq}</small></div><ul>{"".join(lis)}</ul></div>')
    strips = "".join(pan(l) for l in ["F", "L", "H", "A", "D", "P", "X1", "X2", "J", "W", "Y"])
    body = f"""
<header><div class="wrap"><div class="logo">now</div><div><div class="eyebrow">now.htunteza.com · data railway</div><h1>Krung Thep Aphiwat</h1></div>
<div class="clk"><div class="dg"><b>18:14</b><span>Bangkok time · board live</span></div><img class="duck" src="../../web/duck.svg" alt="Station master duck">{clock_svg(124)}</div></div></header>
<div class="sign"><div class="wrap"><div class="it">{arrow('down')}<div>Departures</div></div><div class="it">{arrow('right')}<div>Platforms 1–3</div></div>
<div class="it x">{arrow('down')}<div>Network map</div></div><div class="pics">{picto('train')}{picto('map')}{picto('lock')}{picto('info')}</div></div></div>
<div class="info"><div class="wrap"><div class="tag">{picto('info',18)}<span class="w">INFORMATION</span></div><p>A sealed wagon has arrived. There is nothing to see here.</p><span class="n">message 1 of 1</span></div></div>
<div class="wrap">
<div class="hall">
 <section class="board"><h2>Departures</h2>
 <div class="hd"><span>TIME</span><span>LINE</span><span>TRAIN</span><span>PLATFORM</span><span>REMARKS</span></div>
 {"".join(rows)}
 <div class="arr"><div class="eyebrow" style="color:var(--yellow)">Arrivals · last runs</div><ul>{arrivals()}</ul></div>
 </section>
 <div class="plats">
 {plat(1, '#BA0C2F', 'htunteza.com', 'The public site. Reads now.json, 23.4 KB, 2 min old.', 'L', '18:15', '0:39', ['L','A','X1','F','X2','H','D','P','J'])}
 {plat(2, '#00205B', 'Glance', 'The private dashboard. Reads the Feeds Yard directly.', 'A', '18:15', '0:32', ['F','A','X1','J'])}
 {plat(3, '#000', 'ink', 'The e-ink tablet. Reads the Feeds Yard directly.', 'X1', '18:17', '2:30', ['F','X1','J'])}
 </div>
 <div class="ptiles">{ptile(1,'#BA0C2F','htunteza .com','L','18:15','public site')}{ptile(2,'#00205B','Glance','A','18:15','private dashboard')}{ptile(3,'#000','ink','X1','18:17','e-ink tablet')}</div>
</div>
{stats()}
</div>
<div class="sign thin" style="margin-top:24px"><div class="wrap"><div class="it">{arrow('down',22)}<div>Network map</div></div></div></div>
<div class="wrap"><div class="wall">
 <div class="poster"><h3>Network map <span>times show the age of the last run</span></h3><div class="map">{map_svg(False, False)}</div>{LEGEND}</div>
 <div class="strips"><div class="rl"><span>Read by</span><span><span class="rb S" style="margin:0">S</span> site</span><span><span class="rb G" style="margin:0">G</span> Glance</span><span><span class="rb I" style="margin:0">I</span> ink</span><span><i class="hatch"></i> sealed</span></div>
 {strips}<a class="full" href="#">Full map {arrow('right',24)}</a></div>
</div></div>"""
    (OUT / "A2.html").write_text(page("Mock A2 · Departure hall", body, css, "Mock A2 · departure hall"))



# ---------------------------------------------------------------- A3 (plain-language labels)
N3 = {"F": "Feeds", "L": "Now playing", "H": "Watching & reading", "A": "Northern lights", "D": "Public holidays",
      "P": "Where I am", "X1": "Papers & citations", "X2": "Code", "J": "Private services", "W": "Laptop jobs",
      "Y": "Home-only jobs", "S": "now.json → site"}
B3 = {"H": "WATCH & READ", "X1": "PAPERS", "J": "PRIVATE"}
CAP3 = {"F": "weather, air, sport, news", "L": "every 5 min", "H": "every hour", "A": "every 15 min", "D": "daily",
        "P": "no fixed time", "X1": "every 6 h", "X2": "every 6 h", "J": "sealed: name and time only",
        "W": "sealed · runs on fib", "Y": "data stays home"}
SUB3 = {"F01": "weather", "F02": "Trondheim weather", "F03": "air quality", "F04": "krone rate", "F05": "baseball", "F06": "F1",
        "F07": "new papers", "F08": "bots blocked", "L01": "last song", "H01": "watching", "H02a": "manga", "H02b": "books",
        "H02c": "audiobooks", "H03": "photos", "H04": "top artists", "A01": "space weather", "D01": "holidays"}
NAME3 = {"P01": "Based-in city"}
TG = {"S": "web", "G": "dash", "I": "ink"}


def tags(r):
    return "".join(f'<span class="tg {x}">{TG[x]}</span>' for x in r)


def map_svg3():
    W, Hh = 1250, 880
    o = [f'<svg viewBox="0 0 {W} {Hh}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Network map">',
         '<defs><pattern id="hx" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
         '<rect width="5" height="5" fill="#fff"/><rect width="2" height="5" fill="#8a8f98"/></pattern></defs>']
    paths = {
        "F": [(50, 50), (50, 330), (120, 400), (600, 400)],
        "J": [(300, 840), (300, 530), (430, 400)],
        "Y": [(50, 520), (50, 662)],
        "H": [(560, 812), (560, 560), (650, 470)],
        "L": [(750, 40), (750, 300)],
        "A": [(460, 70), (460, 140), (620, 300)],
        "D": [(1010, 440), (780, 440)],
        "S": [(780, 350), (1080, 350)],
        "X1": [(950, 80), (1140, 80), (1160, 100), (1160, 250)],
        "X2": [(800, 180), (960, 180), (1060, 280), (1080, 280)],
        "W": [(900, 852), (900, 606)],
        "J10": [(720, 470), (720, 522)],
    }
    for k in ["J", "J10", "Y", "W", "H", "D", "A", "X2", "X1", "L", "S", "F"]:
        c = LINES["J" if k == "J10" else k][1]
        pts = " ".join(f"{x},{y}" for x, y in paths[k])
        o.append(f'<polyline points="{pts}" fill="none" stroke="{c}" stroke-width="10" stroke-linejoin="round"/>')
    o.append('<rect x="36" y="660" width="28" height="6" fill="#000"/>')
    o.append('<text x="36" y="688" class="cap" style="font-weight:400;letter-spacing:0" fill="#444">data stays home</text>')

    def lab(x, y, s):
        code, name, age, r, sealed, note, ind = s
        sub = f'<span class="sb">{SUB3[code]}</span>' if code in SUB3 else ""
        wrap = code == "A01"
        return (f'<foreignObject x="{x}" y="{y-11}" width="{250 if wrap else 380}" height="{46 if wrap else 24}"><div class="lab{" sealed" if sealed else ""}"{" style=white-space:normal" if wrap else ""}>'
                f'{NAME3.get(code, name)}{sub}{"<br>" if wrap else ""}<span class="age"{" style=margin-left:0" if wrap else ""}>{age}</span> {tags(r)}</div></foreignObject>')

    def stop_v(x, y, lid, s):
        c = LINES[lid][1]
        if s[4]:
            o.append(f'<circle cx="{x}" cy="{y}" r="8" fill="url(#hx)" stroke="#555" stroke-width="1.5"/>')
        else:
            o.append(f'<rect x="{x+5}" y="{y-3.5}" width="9" height="7" fill="{c}"/>')
        o.append(lab(x + 20 + (16 if s[6] else 0), y, s))

    def stop_h(x, y, lid, s, lx, ly):
        o.append(f'<rect x="{x-3.5}" y="{y+5}" width="7" height="9" fill="{LINES[lid][1]}"/>')
        o.append(lab(lx, ly, s))

    for i, s in enumerate(STOPS["F"]):
        stop_v(50, 85 + 30 * i, "F", s)
    for i, s in enumerate(STOPS["J"][:9]):
        stop_v(300, 800 - 30 * i, "J", s)
    for i, s in enumerate(STOPS["Y"]):
        stop_v(50, 558 + 30 * i, "Y", s)
    for i, s in enumerate(STOPS["H"]):
        stop_v(560, 590 + 30 * i, "H", s)
    for i, s in enumerate(STOPS["W"]):
        stop_v(900, 635 + 30 * i, "W", s)
    stop_v(750, 120, "L", STOPS["L"][0])
    stop_v(460, 112, "A", STOPS["A"][0])
    stop_v(720, 522, "J", STOPS["J"][9])
    stop_h(975, 80, "X1", STOPS["X1"][0], 932, 108)
    stop_h(880, 180, "X2", STOPS["X2"][0], 850, 208)
    stop_h(900, 440, "D", STOPS["D"][0], 800, 468)
    o.append('<circle cx="430" cy="400" r="10" fill="#fff" stroke="#000" stroke-width="3.5"/>')
    o.append('<text x="440" y="376" text-anchor="middle" style="font:700 15px var(--sans)">Feeds Yard <tspan style="font:400 12.5px var(--sans)" fill="#444">· shared data folder</tspan></text>')
    o.append('<rect x="600" y="300" width="180" height="170" rx="10" fill="#00205B"/>')
    o.append('<text x="690" y="334" text-anchor="middle" style="font:700 13px var(--mono);letter-spacing:.14em" fill="#FFDC00">CENTRAL STATION</text>')
    o.append('<text x="690" y="354" text-anchor="middle" style="font:400 12.5px var(--mono)" fill="#fff">now.py</text>')
    o.append('<text x="690" y="412" text-anchor="middle" style="font:700 44px var(--mono)" fill="#FFDC00">0:39</text>')
    o.append('<text x="690" y="444" text-anchor="middle" style="font:400 13px var(--sans)" fill="#fff">next train: Now playing</text>')
    o.append('<rect x="762" y="266" width="90" height="22" fill="#FFDC00"/><text x="807" y="281" text-anchor="middle" style="font:700 12px var(--mono);letter-spacing:.1em" fill="#00205B">BOARDING</text>')
    o.append('<rect x="1080" y="250" width="150" height="140" rx="10" fill="#BA0C2F"/>')
    o.append('<text x="1155" y="280" text-anchor="middle" style="font:700 12px var(--mono);letter-spacing:.14em" fill="#fff">PLATFORM 1</text>')
    o.append('<text x="1155" y="312" text-anchor="middle" style="font:800 21px var(--sans)" fill="#fff">htunteza.com</text>')
    o.append('<text x="1155" y="336" text-anchor="middle" style="font:400 13px var(--sans)" fill="#fff">the public site</text>')
    o.append('<text x="1155" y="368" text-anchor="middle" style="font:700 12.5px var(--mono)" fill="#fff">1,374 visits today</text>')
    for y, col, n, nm, sub in [(420, "#00205B", 2, "Glance", "private dashboard"), (510, "#000", 3, "ink", "e-ink tablet")]:
        o.append(f'<rect x="1080" y="{y}" width="150" height="78" rx="10" fill="{col}"/><text x="1155" y="{y+23}" text-anchor="middle" style="font:700 12px var(--mono);letter-spacing:.14em" fill="#FFDC00">PLATFORM {n}</text>'
                 f'<text x="1155" y="{y+48}" text-anchor="middle" style="font:800 21px var(--sans)" fill="#fff">{nm}</text><text x="1155" y="{y+66}" text-anchor="middle" style="font:400 12.5px var(--sans)" fill="#fff">{sub}</text>')
    o.append('<foreignObject x="1080" y="598" width="165" height="80"><div style="font:400 12.5px/1.4 var(--sans);color:#222">Stops tagged <span class="tg G" style="margin:0">dash</span> or <span class="tg I" style="margin:0">ink</span> are read straight from the Feeds Yard.</div></foreignObject>')
    o.append('<rect x="820" y="560" width="160" height="46" rx="8" fill="#fff" stroke="#000" stroke-width="3.5"/><text x="900" y="589" text-anchor="middle" style="font:800 17px var(--sans)">fib <tspan style="font:400 12.5px var(--sans)" fill="#444">· the laptop · open</tspan></text>')

    def bcap(x, y, lid, text, cx=None, cy=None, anchor="start"):
        c = LINES[lid][1]
        o.append(f'<circle cx="{x}" cy="{y}" r="15" fill="#fff" stroke="{c}" stroke-width="4.5"/><text x="{x}" y="{y+4.5}" text-anchor="middle" class="bt">{lid}</text>')
        o.append(f'<text x="{cx if cx else x+24}" y="{cy if cy else y+5}" text-anchor="{anchor}" class="cap" fill="{"#00205B" if lid == "S" else c}">{text}</text>')

    bcap(50, 50, "F", "FEEDS · weather, air, sport, news")
    bcap(750, 40, "L", "NOW PLAYING · 5 min")
    bcap(460, 70, "A", "NORTHERN LIGHTS · 15 min")
    bcap(50, 520, "Y", "HOME-ONLY JOBS")
    bcap(300, 842, "J", "PRIVATE SERVICES · sealed", 324, 866)
    bcap(560, 814, "H", "WATCHING &amp; READING · every hour", 584, 838)
    bcap(900, 854, "W", "LAPTOP JOBS · sealed · runs on fib")
    bcap(1010, 440, "D", "PUBLIC HOLIDAYS", 988, 424, "end")
    bcap(950, 80, "X1", "PAPERS &amp; CITATIONS · 6 h", 974, 62)
    bcap(800, 180, "X2", "CODE · every 6 h", 824, 164)
    bcap(820, 350, "S", "NOW.JSON → SITE · 2m old", 844, 334)
    o.append("</svg>")
    return "".join(o)


def build_a3():
    global A3_CSS
    A3_CSS = css = A2_CSS + r"""
.tg{display:inline-block;font:700 11px/16px var(--mono);color:#fff;padding:0 4px;margin-left:3px;vertical-align:1px;letter-spacing:.02em}
.tg.S{background:var(--red)}.tg.G{background:var(--navy)}.tg.I{background:#000}
.flap{gap:2px}.flap i{width:20px;font-size:19px}
.board .hd,.board .row{grid-template-columns:108px 30px 328px 150px 1fr;gap:0 16px}
.pl .none{font:400 12.5px var(--mono);color:#aebbd8}
.plat h3 .tg{font-size:12px;line-height:18px;vertical-align:4px;margin-left:8px}
.map .cap{font:700 13px var(--mono);letter-spacing:.06em}
.map .lab{font:600 14px/20px var(--sans)}
.map .lab .sb{font:400 12.5px var(--sans);color:#444;margin-left:6px}
.map .lab .age{font:400 12px var(--mono);color:#444;margin-left:7px}
.map .lab.sealed{color:#333}
.legend3{display:flex;flex-wrap:wrap;gap:8px 30px;align-items:center;font-size:14px;border-top:2px solid #000;padding-top:12px;margin-top:6px}
.legend3 span{display:inline-flex;align-items:center;gap:7px}
.legend3 .seal{width:18px;height:18px;border-radius:50%;border:1.5px solid #555;display:inline-block}
.legend3 .tg{margin:0}
.pan .ph small{text-align:right}
header .clk .duck{width:76px;margin-bottom:-4px}
.poster{position:relative}
.spot{position:absolute;right:48px;top:-60px;width:66px;height:auto}
.full .spot{display:none}
.pan li .sb{font:400 12.5px var(--sans);color:#444;margin-left:6px}
@media(max-width:700px){
 .board .row{grid-template-columns:46px 24px minmax(0,1fr) auto auto;gap:0 6px}
 .pn2{font-size:15px}
 .st{font-size:10px;padding:5px 5px;letter-spacing:.05em}
 header .clk .duck{width:44px}
 .rem{white-space:nowrap}
 .full{position:relative}.full .spot{display:block;position:absolute;right:70px;top:-24px;width:50px}
 .pl .none{display:block;font-size:10px;max-width:70px;line-height:1.2;text-align:right}
 .txt{font-size:10.5px}
 .ptile h3{font-size:13px;margin-bottom:2px;letter-spacing:-.01em}.ptile em{margin:0 10px 8px;font-size:11.5px}
 .ptile .tg{margin:0 10px 8px;display:inline-block}
 .strips .rl{gap:6px 10px}.strips .rl .tg{margin:0 3px 0 0}
 .pan .ph b{font-size:16px}.pan .ph small{font-size:11px}
}
"""
    def nm(l):
        return N3[l]
    def plat(n, pc, name, sub, k, nxt, nt, cd, calls):
        return (f'<div class="plat" style="--pc:{pc}"><div class="num"><small>PLATFORM</small>{n}</div><div class="bd"><h3>{name}<span class="tg {k}">{TG[k]}</span></h3><p>{sub}</p>'
                f'<dl><dt>Next train</dt><dd>{bul(nxt)} {nm(nxt)} · {nt}<span class="in">{cd}</span></dd>'
                f'<dt>Calling here</dt><dd>{"".join(bul(c) for c in calls)}</dd></dl></div></div>')
    def ptile(n, pc, name, k, nxt, nt, note):
        return (f'<div class="ptile" style="--pc:{pc}"><div class="n">{n}<small>PLATFORM</small></div><h3>{name}</h3><em>{note}</em>'
                f'<span class="tg {k}">{TG[k]}</span><div class="nx">{bul(nxt)}{nt}</div></div>')
    def pl(r):
        if not r:
            return '<span class="pl"><span class="none">not shown anywhere</span></span>'
        return '<span class="pl">' + "".join(f'<b class="on">{RD[k][0]}</b>' for k in r) + "</span>"
    rows = []
    for t, l, r, rem, kind in DEPS:
        rows.append(f'<div class="row {kind}"><span class="t">{flap(t, 5, "y")}<b class="pt">{t}</b></span>{bul(l)}<span class="tr">{flap(B3.get(l, nm(l)), 15)}<b class="pn2">{nm(l)}</b></span>'
                    f'{pl(r)}<span class="rem"><em class="st {rem.lower().replace(" ", "")}">{rem}</em></span></div>')
    rows.append('<div class="sub eyebrow">Other services · no fixed time</div>')
    for l, r, rem, sealed in [("P", "S", "updated 2m ago", 0), ("J", "SGI", "sealed · 2m ago", 1), ("W", "", "sealed · 14m ago", 1), ("Y", "", "ran 14m ago", 0)]:
        rows.append(f'<div class="row fr {"sl" if sealed else ""}"><span class="t">{flap("--:--", 5, "seal" if sealed else "y")}<b class="pt">--:--</b></span>{bul(l)}'
                    f'<span class="tr">{flap(B3.get(l, nm(l)), 15, "seal" if sealed else "")}<b class="pn2">{nm(l)}</b></span>'
                    f'{pl(r)}<span class="rem"><em class="txt">{rem}</em></span></div>')
    arr = "".join(f'<li><b class="mono">{t}</b>{bul(l, "sm")}<span>{nm(l)}</span><em>arrived</em></li>' for t, l in ARRS[:6])
    def pan(lid):
        c = LINES[lid][1]
        lis = []
        for code, name, age, r, sealed, note, ind in STOPS[lid]:
            cls = " ".join(x for x in ("sealed" if sealed else "", "ind" if ind else "") if x)
            sub = f'<span class="sb">{SUB3[code]}</span>' if code in SUB3 else ""
            lis.append(f'<li class="{cls}"><span class="nm">{NAME3.get(code, name)}{sub}</span>{tags(r)}<span class="age">{age}</span></li>')
        return (f'<div class="pan" style="--c:{c}"><div class="ph">{bul(lid, "sm")}<b>{nm(lid)}</b><small>{CAP3[lid]}</small></div><ul>{"".join(lis)}</ul></div>')
    strips = "".join(pan(l) for l in ["F", "L", "H", "A", "D", "P", "X1", "X2", "J", "W", "Y"])
    legend = ('<div class="legend3"><span><svg width="26" height="18"><rect y="6" width="26" height="6" fill="#1D4DA3"/><rect x="10" y="12" width="6" height="6" fill="#1D4DA3"/></svg> stop</span>'
              '<span><svg width="22" height="22"><circle cx="11" cy="11" r="8" fill="#fff" stroke="#000" stroke-width="3"/></svg> interchange</span>'
              '<span><i class="seal hatch"></i> sealed: name and time only</span>'
              '<span>read by:</span><span><span class="tg S">web</span> htunteza.com</span><span><span class="tg G">dash</span> Glance</span><span><span class="tg I">ink</span> e-ink tablet</span></div>')
    body = f"""
<header><div class="wrap"><div class="logo">now</div><div><div class="eyebrow">now.htunteza.com · data railway</div><h1>Krung Thep Aphiwat</h1></div>
<div class="clk"><div class="dg"><b>18:14</b><span>Bangkok time · board live</span></div><img class="duck" src="ducks/on-time.svg" alt="Status duck: on time" title="Status duck: on time">{clock_svg(124)}</div></div></header>
<div class="sign"><div class="wrap"><div class="it">{arrow('down')}<div>Departures</div></div><div class="it">{arrow('right')}<div>Platforms 1–3</div></div>
<div class="it x">{arrow('down')}<div>Network map</div></div><div class="pics">{picto('train')}{picto('map')}{picto('lock')}{picto('info')}</div></div></div>
<div class="info"><div class="wrap"><div class="tag">{picto('info',18)}<span class="w">INFORMATION</span></div><p>A sealed wagon has arrived. There is nothing to see here.</p><span class="n">message 1 of 1</span></div></div>
<div class="wrap">
<div class="hall">
 <section class="board"><h2>Departures</h2>
 <div class="hd"><span>TIME</span><span>LINE</span><span>TRAIN</span><span>PLATFORM</span><span>REMARKS</span></div>
 {"".join(rows)}
 <div class="arr"><div class="eyebrow" style="color:var(--yellow)">Arrivals · last runs</div><ul>{arr}</ul></div>
 </section>
 <div class="plats">
 {plat(1, '#BA0C2F', 'htunteza.com', 'The public site. Reads now.json, 2 min old.', 'S', 'L', '18:15', '0:39', ['L','A','X1','F','X2','H','D','P','J'])}
 {plat(2, '#00205B', 'Glance', 'Private dashboard. Reads the Feeds Yard directly.', 'G', 'A', '18:15', '0:32', ['F','A','X1','J'])}
 {plat(3, '#000', 'ink', 'E-ink tablet. Reads the Feeds Yard directly.', 'I', 'X1', '18:17', '2:30', ['F','X1','J'])}
 </div>
 <div class="ptiles">{ptile(1,'#BA0C2F','htunteza.com','S','L','18:15','the public site')}{ptile(2,'#00205B','Glance','G','A','18:15','private dashboard')}{ptile(3,'#000','ink','I','X1','18:17','e-ink tablet')}</div>
</div>
{stats()}
</div>
<div class="sign thin" style="margin-top:24px"><div class="wrap"><div class="it">{arrow('down',22)}<div>Network map</div></div></div></div>
<div class="wrap"><div class="wall">
 <div class="poster"><img class="spot" src="ducks/train-spotter.svg" alt="Train-spotter duck"><h3>Network map <span>the small time after a name is the age of the last run</span></h3><div class="map">{map_svg3()}</div>{legend}</div>
 <div class="strips"><div class="rl"><span>Read by</span><span><span class="tg S">web</span>htunteza.com</span><span><span class="tg G">dash</span>Glance</span><span><span class="tg I">ink</span>e-ink tablet</span><span><i class="hatch"></i> sealed: name and time only</span></div>
 {strips}<a class="full" href="#"><img class="spot" src="ducks/train-spotter.svg" alt="">Full map {arrow('right',24)}</a></div>
</div></div>"""
    (OUT / "A3.html").write_text(page("Mock A3 · Departure hall", body, css, "Mock A3 · departure hall"))



# ---------------------------------------------------------------- A4 (one grid, tabular labels, calmer spacing)
SUB4 = dict(SUB3, F07="papers")


def map_svg4():
    W, Hh = 1240, 912
    o = [f'<svg viewBox="0 0 {W} {Hh}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Network map">',
         '<defs><pattern id="hx" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
         '<rect width="5" height="5" fill="#fff"/><rect width="2" height="5" fill="#8a8f98"/></pattern></defs>']
    paths = {
        "F": [(50, 50), (50, 330), (120, 400), (620, 400)],
        "J": [(285, 840), (285, 545), (430, 400)],
        "Y": [(50, 520), (50, 662)],
        "H": [(580, 846), (580, 560), (670, 470)],
        "L": [(785, 40), (785, 300)],
        "A": [(440, 70), (440, 110), (630, 300)],
        "D": [(1010, 440), (800, 440)],
        "S": [(800, 350), (1080, 350)],
        "X1": [(975, 80), (1140, 80), (1160, 100), (1160, 250)],
        "X2": [(810, 180), (980, 180), (1080, 280)],
        "W": [(925, 858), (925, 606)],
        "J10": [(750, 470), (750, 522)],
    }
    for k in ["J", "J10", "Y", "W", "H", "D", "A", "X2", "X1", "L", "S", "F"]:
        c = LINES["J" if k == "J10" else k][1]
        pts = " ".join(f"{x},{y}" for x, y in paths[k])
        o.append(f'<polyline points="{pts}" fill="none" stroke="{c}" stroke-width="10" stroke-linejoin="round"/>')
    o.append('<rect x="36" y="660" width="28" height="6" fill="#000"/>')
    o.append('<text x="70" y="668" class="note4">buffer stop · data stays home</text>')

    # tabular label: name + subtitle | age (right-aligned) | tags (fixed column)
    def lab(x, y, s, w, tw):
        code, name, age, r, sealed, note, ind = s
        sub = f'<span class="sb">{SUB4[code]}</span>' if code in SUB4 else ""
        return (f'<foreignObject x="{x}" y="{y-12}" width="{w}" height="24"><div class="lab4{" sealed" if sealed else ""}" style="grid-template-columns:minmax(0,1fr) 34px {tw}px">'
                f'<span class="nm">{NAME3.get(code, name)}{sub}</span><span class="age">{age}</span><span class="tgs">{tags(r)}</span></div></foreignObject>')

    def mark(x, y, lid, s, horiz=False):
        c = LINES[lid][1]
        if s[4]:
            o.append(f'<circle cx="{x}" cy="{y}" r="8" fill="url(#hx)" stroke="#555" stroke-width="1.5"/>')
        elif horiz:
            o.append(f'<rect x="{x-3.5}" y="{y+5}" width="7" height="9" fill="{c}"/>')
        else:
            o.append(f'<rect x="{x+5}" y="{y-3.5}" width="9" height="7" fill="{c}"/>')

    def block(lid, stops, x, y0, w, tw, step=30):
        for i, s in enumerate(stops):
            y = y0 + step * i
            mark(x, y, lid, s)
            ind = 16 if s[6] else 0
            o.append(lab(x + 22 + ind, y, s, w - ind, tw))

    block("F", STOPS["F"], 50, 90, 359, 76)
    block("J", list(reversed(STOPS["J"][:9])), 285, 560, 250, 76)
    block("Y", STOPS["Y"], 50, 558, 190, 0)
    block("H", STOPS["H"], 580, 622, 295, 32)
    block("W", STOPS["W"], 925, 640, 252, 0)
    block("L", STOPS["L"], 785, 240, 196, 32)
    block("A", STOPS["A"], 440, 98, 314, 76)
    block("J", [STOPS["J"][9]], 750, 522, 156, 32)
    for lid, x, y, lx, ly, w, tw in [("X1", 1010, 80, 915, 110, 236, 112), ("X2", 890, 180, 852, 210, 138, 32), ("D", 900, 440, 806, 470, 266, 32)]:
        mark(x, y, lid, STOPS[lid][0], True)
        o.append(lab(lx, ly, STOPS[lid][0], w, tw))
    o.append('<circle cx="430" cy="400" r="10" fill="#fff" stroke="#000" stroke-width="3.5"/>')
    o.append('<text x="440" y="362" text-anchor="middle" style="font:700 15px var(--sans);letter-spacing:.01em">Feeds Yard <tspan style="font:400 13px var(--sans)" fill="#555" dx="6">shared data folder</tspan></text>')
    o.append('<text x="440" y="381" text-anchor="middle" class="note4">dash and ink read straight from here</text>')
    o.append('<rect x="620" y="300" width="180" height="170" rx="10" fill="#00205B"/>')
    o.append('<text x="710" y="334" text-anchor="middle" style="font:700 12.5px var(--mono);letter-spacing:.14em;word-spacing:.1em" fill="#FFDC00">CENTRAL STATION</text>')
    o.append('<text x="710" y="355" text-anchor="middle" style="font:400 12.5px var(--mono)" fill="#fff">now.py</text>')
    o.append('<text x="710" y="412" text-anchor="middle" style="font:700 44px var(--mono)" fill="#FFDC00">0:39</text>')
    o.append('<text x="710" y="444" text-anchor="middle" style="font:400 13px var(--sans);letter-spacing:.01em" fill="#fff">next train: Now playing</text>')
    o.append('<rect x="800" y="266" width="96" height="24" fill="#FFDC00"/><text x="848" y="282.5" text-anchor="middle" style="font:700 12px var(--mono);letter-spacing:.14em" fill="#00205B">BOARDING</text>')
    o.append('<rect x="1080" y="250" width="150" height="140" rx="10" fill="#BA0C2F"/>')
    o.append('<text x="1155" y="280" text-anchor="middle" style="font:700 11.5px var(--mono);letter-spacing:.14em;word-spacing:.1em" fill="#fff">PLATFORM 1</text>')
    o.append('<text x="1155" y="312" text-anchor="middle" style="font:800 20px var(--sans);letter-spacing:.01em" fill="#fff">htunteza.com</text>')
    o.append('<text x="1155" y="336" text-anchor="middle" style="font:400 13px var(--sans);letter-spacing:.01em" fill="#fff">the public site</text>')
    o.append('<text x="1155" y="368" text-anchor="middle" style="font:700 12px var(--mono)" fill="#fff">1,374 visits today</text>')
    for y, col, n, nm, sub in [(420, "#00205B", 2, "Glance", "private dashboard"), (518, "#000", 3, "ink", "e-ink tablet")]:
        o.append(f'<rect x="1080" y="{y}" width="150" height="82" rx="10" fill="{col}"/><text x="1155" y="{y+24}" text-anchor="middle" style="font:700 11.5px var(--mono);letter-spacing:.14em;word-spacing:.1em" fill="#FFDC00">PLATFORM {n}</text>'
                 f'<text x="1155" y="{y+49}" text-anchor="middle" style="font:800 20px var(--sans);letter-spacing:.01em" fill="#fff">{nm}</text><text x="1155" y="{y+68}" text-anchor="middle" style="font:400 13px var(--sans);letter-spacing:.01em" fill="#fff">{sub}</text>')
    o.append('<rect x="845" y="560" width="160" height="46" rx="8" fill="#fff" stroke="#000" stroke-width="3.5"/><text x="925" y="589" text-anchor="middle" style="font:800 17px var(--sans)">fib <tspan style="font:400 13px var(--sans)" fill="#555" dx="6">the laptop · open</tspan></text>')

    def bcap(x, y, lid, text, cx=None, cy=None, anchor="start"):
        c = LINES[lid][1]
        o.append(f'<circle cx="{x}" cy="{y}" r="15" fill="#fff" stroke="{c}" stroke-width="4.5"/><text x="{x}" y="{y+4.5}" text-anchor="middle" class="bt">{lid}</text>')
        o.append(f'<text x="{cx if cx else x+26}" y="{cy if cy else y+5}" text-anchor="{anchor}" class="cap4" fill="{"#00205B" if lid == "S" else c}">{text}</text>')

    bcap(50, 50, "F", "FEEDS · weather, air, sport, news")
    bcap(785, 40, "L", "NOW PLAYING · 5 min")
    bcap(440, 70, "A", "NORTHERN LIGHTS · 15 min")
    bcap(50, 520, "Y", "HOME-ONLY JOBS")
    bcap(285, 842, "J", "PRIVATE SERVICES · sealed", 311, 870)
    bcap(580, 848, "H", "WATCHING &amp; READING · hourly", 606, 876)
    bcap(925, 860, "W", "LAPTOP JOBS · sealed")
    bcap(1010, 440, "D", "PUBLIC HOLIDAYS", 986, 422, "end")
    bcap(975, 80, "X1", "PAPERS &amp; CITATIONS · 6 h", 1000, 60)
    bcap(810, 180, "X2", "CODE · 6 h", 836, 162)
    bcap(840, 350, "S", "NOW.JSON → SITE", 866, 332)
    o.append('<text x="866" y="376" class="note4">now.json · 23.4 KB · 2m old</text>')
    o.append("</svg>")
    return "".join(o)


def build_a4():
    global A4_CSS
    A4_CSS = css = A3_CSS + r"""
body{line-height:1.5;letter-spacing:.008em;font-variant-numeric:tabular-nums}
.eyebrow,.board .hd,.plat4 .lb,.info .tag{font-size:11px;letter-spacing:.14em;word-spacing:.15em}
header .eyebrow{letter-spacing:.16em}
header h1{letter-spacing:.005em}
.sign .it{letter-spacing:.01em;gap:14px}
.info p{letter-spacing:.02em;word-spacing:.08em;font-size:16px}
.hall{grid-template-columns:minmax(0,1fr) 400px;gap:24px;margin:24px 0}
.board{padding:28px 28px 28px}
.board h2{letter-spacing:.01em}
.board .hd,.board .row{grid-template-columns:108px 30px 328px 98px minmax(0,1fr);gap:0 20px}
.board .hd{margin:22px 0 10px}
.board .row{padding:6px 0}
.board .row.now{outline-offset:4px}
.pl{gap:4px}
.pl b,.pl b.on{display:flex;width:30px;height:30px;font-size:16px;border:0}
.pl b{background:#0F1A33;color:#56678f}
.pl b.on{background:var(--yellow);color:var(--navy)}
.st{width:132px;text-align:center;padding:8px 0;font-size:13px;letter-spacing:.14em;word-spacing:.1em}
.txt{font-size:13px;letter-spacing:.02em;white-space:nowrap}
.board .sub{margin:22px 0 10px;padding-top:20px}
.key{margin:14px 0 0;display:flex;gap:22px;align-items:center;font:400 13px/1.4 var(--sans);color:#c8d2ea;letter-spacing:.01em}
.key span{display:inline-flex;align-items:center;gap:8px}
.key b{width:18px;height:18px;display:inline-block;background:var(--yellow)}.key b.off{background:#0F1A33}
.arr{margin-top:24px;padding-top:20px}
.arr .tb{margin-top:12px;display:grid;grid-template-columns:1fr 1fr;grid-template-rows:repeat(3,auto);grid-auto-flow:column;gap:0 48px}
.arr .ar{display:grid;grid-template-columns:52px 24px minmax(0,1fr) auto;gap:0 12px;align-items:center;padding:7px 0;border-bottom:1px solid #2b4580;font-size:15px}
.arr .ar b{font:700 15px var(--mono);color:var(--yellow)}
.arr .ar em{font:400 12px var(--mono);font-style:normal;color:#aebbd8;letter-spacing:.06em}
.plats{gap:24px}
.plat4{background:#fff;display:grid;grid-template-columns:92px minmax(0,1fr);border-top:8px solid var(--pc)}
.plat4 .num{background:var(--yellow);color:var(--navy);display:flex;flex-direction:column;align-items:center;justify-content:center;font:800 76px/1 var(--sans)}
.plat4 .num small{font:700 10px/1 var(--mono);letter-spacing:.16em;margin-bottom:8px}
.plat4 .bd{padding:22px 24px 24px;display:grid;align-content:start}
.plat4 h3{margin:0;font:800 25px/1.2 var(--sans);letter-spacing:.005em;display:flex;align-items:center;gap:10px}
.plat4 h3 .tg{margin:0;font-size:12px;line-height:19px;padding:0 6px}
.plat4 p{margin:4px 0 0;font-size:14.5px;line-height:1.45;color:#333}
.plat4 .lb{font:700 11px/1 var(--mono);text-transform:uppercase;color:#444;margin:20px 0 9px;display:flex;justify-content:space-between}
.plat4 .nx{display:grid;grid-template-columns:26px minmax(0,1fr) 60px;gap:0 10px;align-items:center;font:700 16.5px/1.2 var(--sans);color:var(--navy)}
.plat4 .nx .bul{width:26px;height:26px;font-size:10px;border-width:3px}
.plat4 .nx .in{font:700 15px/1 var(--mono);background:var(--navy);color:var(--yellow);padding:6px 0;text-align:center}
.plat4 .cl{display:flex;gap:4px;flex-wrap:wrap}
.plat4 .cl .bul{width:24px;height:24px;font-size:9.5px;border-width:3px}
.stats{gap:24px}
.stat{padding:24px 24px 26px}
.stat b{font-size:42px;line-height:1.1;letter-spacing:-.01em}
.stat span{display:block;margin-top:6px;font-size:15.5px;line-height:1.4;white-space:nowrap}
.wall{margin:24px 0 64px}
.poster{padding:24px 14px 18px}
.poster h3{padding:0 10px;font-size:26px;letter-spacing:.005em;align-items:baseline}
.poster h3 span{font:400 14px var(--sans);color:#444;letter-spacing:.01em}
.legend3{margin:10px 10px 0;gap:10px 36px;font-size:14.5px;letter-spacing:.01em;padding-top:14px}
.legend3 span{gap:9px}
.tg{letter-spacing:.04em;padding:0 5px;margin-left:0}
.tgs{display:inline-flex;gap:5px}
.map .cap4{font:700 12.5px var(--mono);letter-spacing:.1em}
.map .note4{font:400 13px var(--sans);fill:#555;letter-spacing:.01em}
.map .lab4{display:grid;gap:0 10px;align-items:center;height:24px;font:600 14.5px/24px var(--sans);letter-spacing:.008em;white-space:nowrap}
.map .lab4 .nm{overflow:hidden}
.map .lab4 .sb{font:400 13px var(--sans);color:#666;margin-left:9px}
.map .lab4 .age{font:400 12.5px var(--mono);color:#333;text-align:right}
.map .lab4.sealed .nm{color:#333}
.spot{right:40px}
header .clk{align-items:center;gap:18px}
header .clk .duck{width:74px;margin:0}
header .tm{text-align:right}
header .tm .flap{gap:4px}
header .tm .flap i{width:36px;height:54px;font:700 36px/54px var(--mono)}
header .tm small{display:block;margin-top:8px;font-size:13.5px;color:#d5dcee;letter-spacing:.02em}
.mob{display:none}
@media(max-width:700px){
 .desk{display:none}.mob{display:block;padding-bottom:64px}
 header .wrap{padding:12px 12px;gap:10px}
 header .eyebrow{display:none}
 header h1{font-size:17px;line-height:1.15;margin:0;letter-spacing:.005em}
 .logo{width:40px;height:40px;font-size:11px;padding:4px}.logo::after{right:5px;top:5px;width:7px;height:7px}
 header .clk{gap:8px}header .clk .duck{width:36px}
 header .tm .flap{gap:2px}header .tm .flap i{width:19px;height:30px;font:700 19px/30px var(--mono);display:block}
 header .tm .flap{display:inline-flex}
 header .tm small{display:none}
 header .clk .tm{display:block}
 .m-pad{padding:0 12px}
 .m-status{background:var(--yellow);color:var(--navy);padding:14px 16px 15px}
 .m-status b{display:block;font:800 26px/1.15 var(--sans);letter-spacing:.005em}
 .m-status small{display:block;margin-top:5px;font-size:13px;line-height:1.4;letter-spacing:.01em}
 .m-lb{font:700 11px/1 var(--mono);letter-spacing:.14em;word-spacing:.15em;text-transform:uppercase;color:#aebbd8}
 .m-next{background:var(--navy);color:#fff;padding:18px 16px 18px}
 .m-next .r1{display:grid;grid-template-columns:40px minmax(0,1fr) auto;gap:12px;align-items:center;margin-top:12px}
 .m-next .r1 .bul{width:40px;height:40px;font-size:16px;border-width:5px}
 .m-next .r1 b{font:800 27px/1.1 var(--sans);letter-spacing:.005em}
 .m-next .cd{font:700 36px/1 var(--mono);color:var(--yellow)}
 .m-next .r2{display:flex;align-items:center;gap:12px;margin-top:14px}
 .mt{font:700 15.5px/1 var(--mono);color:var(--yellow)}
 .chip{font:700 11.5px/1 var(--mono);font-style:normal;letter-spacing:.14em;background:var(--yellow);color:var(--navy);padding:6px 8px}
 .plb{margin-left:auto;font:700 10px/1 var(--mono);letter-spacing:.14em;text-transform:uppercase;color:#aebbd8}
 .mob .pl{gap:3px}.mob .pl b,.mob .pl b.on{width:19px;height:19px;font-size:11.5px}
 .m-rows{background:var(--navy);color:#fff;padding:14px 16px 14px;border-top:2px solid #2b4580}
 .m-rows .m-lb{margin-bottom:8px}
 .m-row{display:grid;grid-template-columns:48px 24px minmax(0,1fr) auto 63px;gap:0 10px;align-items:center;height:44px;border-top:1px solid #2b4580}
 .m-row.ar{grid-template-columns:48px 24px minmax(0,1fr) auto}
 .m-row .mn{font:700 15.5px/1.2 var(--sans);letter-spacing:.01em;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
 .m-row em{font:400 11.5px var(--mono);font-style:normal;color:#c8d2ea;white-space:nowrap}
 .m-key{display:flex;flex-wrap:wrap;gap:6px 16px;margin-top:12px;font-size:12px;color:#c8d2ea}
 .m-key span{display:inline-flex;align-items:center;gap:7px}
 .m-key b{width:12px;height:12px;background:var(--yellow);display:inline-block}.m-key b.off{background:#0F1A33}
 .m-info{background:#000;color:var(--yellow);font:600 13px/1 var(--mono);padding:13px 16px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
 .m-info b{display:inline-block;width:18px;height:18px;line-height:18px;text-align:center;background:var(--yellow);color:#000;margin-right:10px;font-weight:800}
 details summary{list-style:none;cursor:pointer}details summary::-webkit-details-marker{display:none}
 .chev{width:9px;height:9px;border-right:3px solid currentColor;border-bottom:3px solid currentColor;transform:rotate(45deg);margin:-4px 4px 0 2px}
 details[open]>summary .chev{transform:rotate(-135deg);margin-top:4px}
 .m-d{background:var(--navy);color:#fff;margin-top:8px}
 .m-d summary{display:grid;grid-template-columns:minmax(0,1fr) auto auto;gap:12px;align-items:center;padding:15px 16px}
 .m-d summary b{font:800 17px/1.2 var(--sans)}
 .m-d summary small,.m-line summary small{font:400 12px var(--mono);color:#c8d2ea;white-space:nowrap}
 .m-rows.in{padding:0 16px 8px;border:0}
 .m-h{margin:28px 0 12px;background:var(--yellow);color:var(--navy);font:800 20px/1 var(--sans);padding:14px 16px;display:flex;align-items:center;gap:10px;letter-spacing:.01em}
 .mob .ptiles{display:grid}
 .mob .stats{margin:0}
 .m-leg{display:flex;flex-wrap:wrap;gap:8px 16px;font-size:13px;margin-bottom:12px;align-items:center}
 .m-leg span{display:inline-flex;align-items:center;gap:7px}
 .mk{width:9px;height:6px;background:var(--c,#444);display:inline-block;justify-self:center}
 .mk.sl{width:15px;height:15px;border-radius:50%;border:1.5px solid #555;background:repeating-linear-gradient(135deg,#fff 0 3px,#8a8f98 3px 5px)}
 .m-line{background:#fff;margin-top:6px;border-left:8px solid var(--c)}
 .m-line summary{display:grid;grid-template-columns:24px minmax(0,1fr) auto auto;gap:12px;align-items:center;padding:12px 14px 12px 12px}
 .m-line summary b{font:800 16.5px/1.2 var(--sans);letter-spacing:.005em}
 .m-line summary small{color:#444}
 .m-cap{padding:0 14px 8px 48px;font-size:13px;color:#444}
 .m-st{display:grid;grid-template-columns:24px minmax(0,1fr) auto 30px;gap:0 12px;align-items:center;padding:8px 14px 8px 12px;border-top:1px solid #e3e3e3;font:600 15px/1.3 var(--sans)}
 .m-st.ind .nm{padding-left:14px}
 .m-st .sb{font:400 13px var(--sans);color:#555;margin-left:8px}
 .m-st .age{font:400 12.5px var(--mono);color:#333;text-align:right}
 .mob .full{margin-top:34px}
 .wall{margin:0}
 .wrap{padding:0 12px}
 .hall{grid-template-columns:minmax(0,1fr);gap:16px;margin:16px 0}
 .board{padding:20px 16px}
 .board .row{grid-template-columns:44px 24px minmax(0,1fr) 55px 72px;gap:0 8px;padding:9px 0}
 .pn2{font-size:15px;line-height:1.25;letter-spacing:.01em}
 .pl{gap:2px}.pl b,.pl b.on{width:17px;height:17px;font-size:10.5px}
 .st{width:72px;font-size:10px;padding:6px 0;letter-spacing:.08em;word-spacing:0}
 .txt{font-size:10.5px;letter-spacing:0;white-space:normal;line-height:1.3;display:block}
 .rem{white-space:normal}
 .board .row.now{outline-offset:2px;margin:0;padding-left:0;padding-right:0}
 .key{flex-wrap:wrap;gap:6px 16px;font-size:12px}
 .arr .tb{grid-template-columns:1fr;grid-template-rows:none;grid-auto-flow:row}
 .ptiles{gap:8px}
 .ptile{padding:0 0 14px}
 .ptile .n{padding:8px 12px}
 .ptile h3{margin:12px 12px 2px}.ptile em{margin:0 12px 10px;line-height:1.35}.ptile .tg{margin:0 12px 10px}.ptile div.nx{margin:0 12px}
 .stats{gap:8px;margin-top:0}.stat{padding:16px}.stat b{font-size:30px}.stat span{font-size:13px;white-space:normal}
 .strips{gap:8px;margin-top:16px}
 .pan .ph{padding:11px 16px;gap:12px}
 .pan ul{margin-left:26px;padding:8px 0 10px}
 .pan li{display:grid;grid-template-columns:minmax(0,1fr) auto 30px;gap:0 10px;align-items:center;padding:5px 16px 5px 18px;line-height:1.3}
 .pan li .nm{letter-spacing:.008em}
 .pan li .sb{display:block;margin:0;font-size:12.5px;color:#555}
 .pan li .age{margin:0;text-align:right}
 .pan li::before{top:12px}.pan li.sealed::before{top:7px}
 .full{padding:16px}
 .wall{margin:0 0 56px}
}
"""
    def nm(l):
        return N3[l]
    def plat(n, pc, name, sub, k, nxt, nt, cd, calls):
        return (f'<div class="plat4" style="--pc:{pc}"><div class="num"><small>PLATFORM</small>{n}</div><div class="bd"><h3>{name}<span class="tg {k}">{TG[k]}</span></h3><p>{sub}</p>'
                f'<div class="lb"><span>Next train · {nt}</span><span>leaves in</span></div><div class="nx">{bul(nxt)}<span>{nm(nxt)}</span><span class="in">{cd}</span></div>'
                f'<div class="lb"><span>Calling here</span></div><div class="cl">{"".join(bul(c) for c in calls)}</div></div></div>')
    def ptile(n, pc, name, k, nxt, nt, note):
        return (f'<div class="ptile" style="--pc:{pc}"><div class="n">{n}<small>PLATFORM</small></div><h3>{name}</h3><em>{note}</em>'
                f'<span class="tg {k}">{TG[k]}</span><div class="nx">{bul(nxt)}{nt}</div></div>')
    def pl(r):
        return '<span class="pl">' + "".join(f'<b class="{"on" if k in r else ""}">{RD[k][0]}</b>' for k in "SGI") + "</span>"
    rows = []
    for t, l, r, rem, kind in DEPS:
        rows.append(f'<div class="row {kind}"><span class="t">{flap(t, 5, "y")}<b class="pt">{t}</b></span>{bul(l)}<span class="tr">{flap(B3.get(l, nm(l)), 15)}<b class="pn2">{nm(l)}</b></span>'
                    f'{pl(r)}<span class="rem"><em class="st {rem.lower().replace(" ", "")}">{rem}</em></span></div>')
    rows.append('<div class="sub eyebrow">Other services · no fixed time</div>')
    for l, r, rem, sealed in [("P", "S", "updated 2m ago", 0), ("J", "SGI", "sealed · 2m ago", 1), ("W", "", "sealed · 14m ago", 1), ("Y", "", "ran 14m ago", 0)]:
        rows.append(f'<div class="row fr {"sl" if sealed else ""}"><span class="t">{flap("--:--", 5, "seal" if sealed else "y")}<b class="pt">--:--</b></span>{bul(l)}'
                    f'<span class="tr">{flap(B3.get(l, nm(l)), 15, "seal" if sealed else "")}<b class="pn2">{nm(l)}</b></span>'
                    f'{pl(r)}<span class="rem"><em class="txt">{rem}</em></span></div>')
    key = ('<div class="key"><span><b></b> light on: shown on that platform</span><span><b class="off"></b> light off: not shown there</span></div>')
    arr = "".join(f'<div class="ar"><b>{t}</b>{bul(l, "sm")}<span>{nm(l)}</span><em>arrived</em></div>' for t, l in ARRS[:6])
    def pan(lid):
        c = LINES[lid][1]
        lis = []
        for code, name, age, r, sealed, note, ind in STOPS[lid]:
            cls = " ".join(x for x in ("sealed" if sealed else "", "ind" if ind else "") if x)
            sub = f'<span class="sb">{SUB4[code]}</span>' if code in SUB4 else ""
            lis.append(f'<li class="{cls}"><span class="nm">{NAME3.get(code, name)}{sub}</span><span class="tgs">{tags(r)}</span><span class="age">{age}</span></li>')
        return (f'<div class="pan" style="--c:{c}"><div class="ph">{bul(lid, "sm")}<b>{nm(lid)}</b><small>{CAP3[lid]}</small></div><ul>{"".join(lis)}</ul></div>')
    strips = "".join(pan(l) for l in ["F", "L", "H", "A", "D", "P", "X1", "X2", "J", "W", "Y"])
    legend = ('<div class="legend3"><span><svg width="26" height="18"><rect y="6" width="26" height="6" fill="#1D4DA3"/><rect x="10" y="12" width="6" height="6" fill="#1D4DA3"/></svg> stop</span>'
              '<span><svg width="22" height="22"><circle cx="11" cy="11" r="8" fill="#fff" stroke="#000" stroke-width="3"/></svg> interchange</span>'
              '<span><i class="seal hatch"></i> sealed: name and time only</span>'
              '<span>read by</span><span><span class="tg S">web</span> htunteza.com</span><span><span class="tg G">dash</span> Glance</span><span><span class="tg I">ink</span> e-ink tablet</span></div>')
    st = ('<div class="stats"><div class="stat y"><b>1,374</b><span>passengers today</span></div>'
          '<div class="stat r"><b>4,854</b><span>bots turned away this week</span></div>'
          '<div class="stat"><b>100%</b><span>trains on time, 7 days</span></div>'
          '<div class="stat"><b>14/14</b><span>lines running</span></div></div>')
    OLD = {"F": "8 stops · oldest 2h", "L": "1 stop · 4m", "H": "7 stops · 14m", "A": "1 stop · 14m", "D": "1 stop · 10h", "P": "1 stop · 2m",
           "X1": "1 stop · 5h", "X2": "1 stop · 5h", "J": "10 sealed · 14m", "W": "7 sealed · 14m", "Y": "3 stops · 14m"}
    def mrow(t, l, r, rem=""):
        return (f'<div class="m-row"><b class="mt">{t}</b>{bul(l, "sm")}<span class="mn">{nm(l)}</span><em>{rem}</em>{pl(r)}</div>')
    def mline(lid):
        c = LINES[lid][1]
        lis = []
        for code, name, age, r, sealed, note, ind in STOPS[lid]:
            sub = f'<span class="sb">{SUB4[code]}</span>' if code in SUB4 else ""
            mk = '<i class="mk sl"></i>' if sealed else '<i class="mk"></i>'
            lis.append(f'<div class="m-st{" ind" if ind else ""}">{mk}<span class="nm">{NAME3.get(code, name)}{sub}</span><span class="tgs">{tags(r)}</span><span class="age">{age}</span></div>')
        return (f'<details class="m-line" data-k="{lid}" style="--c:{c}"><summary>{bul(lid, "sm")}<b>{nm(lid)}</b><small>{OLD[lid]}</small><i class="chev"></i></summary>'
                f'<div class="m-cap">{CAP3[lid]}</div>{"".join(lis)}</details>')
    mob = f"""
<div class="mob">
<div class="m-status"><b>All 14 lines running</b><small>100% on time for 7 days · Bangkok time · board live</small></div>
<section class="m-next"><div class="m-lb">Next departure</div>
 <div class="r1">{bul('L')}<b>Now playing</b><span class="cd">0:39</span></div>
 <div class="r2"><b class="mt">18:15</b><em class="chip">BOARDING</em><span class="plb">platform</span>{pl('S')}</div>
</section>
<section class="m-rows"><div class="m-lb">Then</div>
 {mrow('18:15','A','SG')}{mrow('18:17','X1','SGI')}{mrow('18:22','F','SGI')}{mrow('18:47','X2','S')}{mrow('19:00','H','S')}{mrow('07:20','D','S','tomorrow')}
 <div class="m-key"><span><b></b> lamp on: shown on that platform</span><span><b class="off"></b> off: not shown there</span></div>
</section>
<div class="m-info"><b>i</b>A sealed wagon has arrived. There is nothing to see here.</div>
<div class="m-pad">
<details class="m-d" data-k="oth"><summary><b>Other services</b><small>4 · no fixed time</small><i class="chev"></i></summary>
 <div class="m-rows in">{mrow('--:--','P','S','2m ago')}{mrow('--:--','J','SGI','sealed · 2m')}{mrow('--:--','W','','sealed · 14m')}{mrow('--:--','Y','','14m ago')}</div></details>
<details class="m-d" data-k="arr"><summary><b>Arrivals</b><small>last 18:12 · Feeds</small><i class="chev"></i></summary>
 <div class="m-rows in">{"".join(f'<div class="m-row ar"><b class="mt">{t}</b>{bul(l, "sm")}<span class="mn">{nm(l)}</span><em>arrived</em></div>' for t, l in ARRS[:6])}</div></details>
</div>
<h2 class="m-h">{arrow('right',20)}Platforms 1–3</h2>
<div class="m-pad"><div class="ptiles">{ptile(1,'#BA0C2F','htunteza.com','S','L','18:15','the public site')}{ptile(2,'#00205B','Glance','G','A','18:15','private dashboard')}{ptile(3,'#000','ink','I','X1','18:17','e-ink tablet')}</div></div>
<h2 class="m-h">{arrow('down',20)}Today</h2>
<div class="m-pad"><div class="stats"><div class="stat y"><b>1,374</b><span>passengers today</span></div><div class="stat r"><b>4,854</b><span>bots turned away</span></div>
<div class="stat"><b>100%</b><span>on time, 7 days</span></div><div class="stat"><b>14/14</b><span>lines running</span></div></div></div>
<h2 class="m-h">{arrow('down',20)}Lines and stations</h2>
<div class="m-pad"><div class="m-leg"><span><span class="tg S">web</span> htunteza.com</span><span><span class="tg G">dash</span> Glance</span><span><span class="tg I">ink</span> e-ink tablet</span><span><i class="mk sl"></i> sealed: name and time only</span></div>
{"".join(mline(l) for l in ["F", "L", "H", "A", "D", "P", "X1", "X2", "J", "W", "Y"])}
<a class="full" href="#"><img class="spot" src="ducks/train-spotter.svg" alt="">Full map {arrow('right',24)}</a></div>
</div>"""
    body = f"""
<header><div class="wrap"><div class="logo">now</div><div><div class="eyebrow">now.htunteza.com · data railway</div><h1>Krung Thep Aphiwat</h1></div>
<div class="clk"><img class="duck" src="ducks/on-time.svg" alt="Status duck: on time" title="Status duck: on time"><div class="tm">{flap("18:14", 5, "y")}<small>Bangkok time · board live</small></div></div></div></header>
<div class="desk">
<div class="sign"><div class="wrap"><div class="it">{arrow('down')}<div>Departures</div></div><div class="it">{arrow('right')}<div>Platforms 1–3</div></div>
<div class="it x">{arrow('down')}<div>Network map</div></div><div class="pics">{picto('train')}{picto('map')}{picto('lock')}{picto('info')}</div></div></div>
<div class="info"><div class="wrap"><div class="tag">{picto('info',18)}<span class="w">INFORMATION</span></div><p>A sealed wagon has arrived. There is nothing to see here.</p><span class="n">message 1 of 1</span></div></div>
<div class="wrap">
<div class="hall">
 <section class="board"><h2>Departures</h2>
 <div class="hd"><span>TIME</span><span>LINE</span><span>TRAIN</span><span>PLATFORM</span><span>REMARKS</span></div>
 {"".join(rows)}
 {key}
 <div class="arr"><div class="eyebrow" style="color:var(--yellow)">Arrivals · last runs</div><div class="tb">{arr}</div></div>
 </section>
 <div class="plats">
 {plat(1, '#BA0C2F', 'htunteza.com', 'The public site. Reads now.json.', 'S', 'L', '18:15', '0:39', ['L','A','X1','F','X2','H','D','P','J'])}
 {plat(2, '#00205B', 'Glance', 'Private dashboard. Reads the Feeds Yard.', 'G', 'A', '18:15', '0:32', ['F','A','X1','J'])}
 {plat(3, '#000', 'ink', 'E-ink tablet. Reads the Feeds Yard.', 'I', 'X1', '18:17', '2:30', ['F','X1','J'])}
 </div>
 <div class="ptiles">{ptile(1,'#BA0C2F','htunteza.com','S','L','18:15','the public site')}{ptile(2,'#00205B','Glance','G','A','18:15','private dashboard')}{ptile(3,'#000','ink','I','X1','18:17','e-ink tablet')}</div>
</div>
{st}
</div>
<div class="sign thin" style="margin-top:24px"><div class="wrap"><div class="it">{arrow('down',22)}<div>Network map</div></div></div></div>
<div class="wrap"><div class="wall">
 <div class="poster"><img class="spot" src="ducks/train-spotter.svg" alt="Train-spotter duck"><h3>Network map <span>The small time after a name is the age of the last run.</span></h3><div class="map">{map_svg4()}</div>{legend}</div>
 <div class="strips"></div>
</div></div>
</div>
{mob}"""
    html = page("Mock A4 · Departure hall", body, css, "Mock A4 · departure hall")
    (OUT / "A4.html").write_text(html)
    html = html.replace('<details class="m-d" data-k="arr">', '<details class="m-d" data-k="arr" open>').replace('<details class="m-line" data-k="F"', '<details class="m-line" data-k="F" open')
    (OUT / "A4-open.html").write_text(html)


build_a(); build_b(); build_c(); build_a2(); build_a3(); build_a4()
