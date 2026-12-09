#!/usr/bin/env python3
"""Mock A5: airport model. OSL hub, stations HTZ / GLC / INK / FIB, arrivals and departures.
Data: board.json at 2026-12-08 20:09:30 Bangkok time. Arrival times are derived from the station ages."""
import inspect, re
import gen
from gen import bul, flap, arrow, picto, page, LINES, OUT

LINES["P"] = ("Where I am", "#2E7D4F", "no fixed time", "Central")
N = dict(gen.N3, H="Watching and reading", X1="Papers and citations")
BN = {"H": "WATCH AND READ", "X1": "PAPERS", "J": "PRIVATE"}
CAP = dict(gen.CAP3, J="sealed: name and time only", W="sealed · runs on FIB", Y="data stays on OSL")
CODE = {"S": "HTZ", "G": "GLC", "I": "INK"}
gen.TG = CODE
gen.SUB4 = dict(gen.SUB4, F06="Formula 1")
AGE = {"F01": "9m", "F02": "26m", "F03": "9m", "F04": "2h", "F05": "4m", "F06": "54m", "F07": "1h", "F08": "9m", "L01": "4m",
       "D01": "12h", "P01": "7m", "X01": "1h", "X02": "1h", "J01": "7m", "J02": "7m", "J03": "4m", "J09": "4m", "J10": "7m"}
REN = {"J02": "Actual Junction", "H02": "Reading Junction"}
for lid, stops in gen.STOPS.items():
    gen.STOPS[lid] = [(c, REN.get(c, n), AGE.get(c, "9m"), r, sl, "", ind) for c, n, a, r, sl, note, ind in stops]
STOPS = gen.STOPS
gen.NAME3 = {"P01": "Based-in city"}
tags = gen.tags


def dst(r):
    return '<span class="dst">' + "".join(f'<b class="{"on" if k in r else ""}">{CODE[k]}</b>' for k in "SGI") + "</span>"


def map_svg5():
    src = inspect.getsource(gen.map_svg4).replace("def map_svg4", "def map_svg5")
    def rep(a, b):
        nonlocal src
        assert a in src, a
        src = src.replace(a, b)
    rep('>dash and ink read straight from here<', '>GLC and INK read straight from here<')
    rep('''<text x="710" y="334" text-anchor="middle" style="font:700 12.5px var(--mono);letter-spacing:.14em;word-spacing:.1em" fill="#FFDC00">CENTRAL STATION</text>''',
        '''<text x="710" y="345" text-anchor="middle" style="font:800 32px var(--mono);letter-spacing:.08em" fill="#FFDC00">OSL</text>''')
    rep('''<text x="710" y="355" text-anchor="middle" style="font:400 12.5px var(--mono)" fill="#fff">now.py</text>''',
        '''<text x="710" y="367" text-anchor="middle" style="font:400 13px var(--sans);letter-spacing:.01em" fill="#fff">Oslo hub · now.py</text>''')
    rep('y="412" text-anchor="middle" style="font:700 44px var(--mono)" fill="#FFDC00">0:39<', 'y="420" text-anchor="middle" style="font:700 40px var(--mono)" fill="#FFDC00">1:40<')
    rep('y="444" text-anchor="middle" style="font:400 13px var(--sans);letter-spacing:.01em" fill="#fff">next train: Now playing<',
        'y="448" text-anchor="middle" style="font:400 13px var(--sans);letter-spacing:.01em" fill="#fff">next departure: Feeds<')
    # stations (termini)
    a = src.index("    o.append('<rect x=\"1080\" y=\"250\"")
    b = src.index("    o.append('<rect x=\"845\" y=\"560\"")
    new = '''    for y, h, col, code, nm_, sub in [(250, 140, "#BA0C2F", "HTZ", "htunteza.com", "the public site"), (420, 82, "#00205B", "GLC", "Glance", "private dashboard"), (518, 82, "#000", "INK", "ink", "e-ink tablet")]:
        big = h > 100
        o.append(f'<rect x="1080" y="{y}" width="150" height="{h}" rx="10" fill="{col}"/>'
                 f'<text x="1155" y="{y + (40 if big else 30)}" text-anchor="middle" style="font:800 {28 if big else 22}px var(--mono);letter-spacing:.08em" fill="#FFDC00">{code}</text>'
                 f'<text x="1155" y="{y + (68 if big else 51)}" text-anchor="middle" style="font:700 {17 if big else 15}px var(--sans);letter-spacing:.01em" fill="#fff">{nm_}</text>'
                 f'<text x="1155" y="{y + (90 if big else 69)}" text-anchor="middle" style="font:400 13px var(--sans);letter-spacing:.01em" fill="#fff">{sub}</text>')
    o.append('<text x="1155" y="372" text-anchor="middle" style="font:700 12px var(--mono)" fill="#fff">1,523 today</text>')
'''
    src = src[:a] + new + src[b:]
    rep('''style="font:800 17px var(--sans)">fib <tspan style="font:400 13px var(--sans)" fill="#555" dx="6">the laptop · open</tspan>''',
        '''style="font:800 18px var(--mono);letter-spacing:.06em">FIB <tspan style="font:400 13px var(--sans);letter-spacing:.01em" fill="#555" dx="4">laptop · open</tspan>''')
    rep('"WATCHING &amp; READING · hourly"', '"WATCHING AND READING · hourly"')
    rep('"PAPERS &amp; CITATIONS · 6 h", 1000, 60', '"PAPERS AND CITATIONS · 6 h", 998, 60')
    rep('>now.json · 23.4 KB · 2m old<', '>now.json · departed 20:10<')
    rep('"NOW.JSON → SITE"', '"NOW.JSON → HTZ"')
    rep('<rect x="800" y="266" width="96" height="24" fill="#FFDC00"/><text x="848" y="282.5" text-anchor="middle" style="font:700 12px var(--mono);letter-spacing:.14em" fill="#00205B">BOARDING</text>', '')
    rep('    o.append(\'<circle cx="430" cy="400" r="10"', '    o.append(\'<rect x="196" y="374" width="96" height="24" fill="#FFDC00"/><text x="244" y="390.5" text-anchor="middle" style="font:700 12px var(--mono);letter-spacing:.14em" fill="#00205B">BOARDING</text>\')\n    o.append(\'<circle cx="430" cy="400" r="10"')
    rep('>buffer stop · data stays home<', '>buffer stop · data stays on OSL<')
    # line P (Where I am) into the hub
    rep('    o.append("</svg>")', '''    o.append('<polyline points="490,450 620,450" fill="none" stroke="#2E7D4F" stroke-width="10"/>')
    mark(545, 450, "P", STOPS["P"][0], True)
    o.append(lab(440, 480, STOPS["P"][0], 196, 32))
    bcap(490, 450, "P", "WHERE I AM", 514, 434)
    o.append("</svg>")''')
    ns = gen.__dict__
    exec(src, ns)
    return ns["map_svg5"]()


CSS5 = r"""
header h1{display:flex;align-items:center;gap:18px;font-size:40px}
header h1 .flap{gap:3px}
header h1 .flap i{width:34px;height:50px;font:800 34px/50px var(--mono)}
.sign .it{font-size:23px;padding-right:22px;margin-right:22px}
.sign .it code{font:700 17px var(--mono);letter-spacing:.06em;margin-left:4px}
.hall{grid-template-columns:minmax(0,1fr) 380px}
.boards{display:grid;gap:24px;align-content:start}
.flap i{z-index:0}.flap i::after{z-index:-1}
.flap.lit i{background:var(--yellow);color:var(--navy)}.flap.lit i::after{background:#c9ad00}
.flap.dim i{color:#8d9bbd}
.dstf .flap.dim i{color:#5f7099}
.board .flap{gap:2px}
.board .flap i{width:16px;height:32px;font:700 16px/32px var(--mono)}
.board .hd,.board .row{grid-template-columns:88px 30px 268px 168px minmax(0,1fr);gap:0 18px}
.board.arrb .hd,.board.arrb .row{grid-template-columns:88px 214px minmax(0,1fr) 178px}
.board h2 small{font:400 14.5px var(--sans);color:#c8d2ea;letter-spacing:.01em;margin-left:6px}
.dstf{display:inline-flex;gap:6px}
.board .row.now{outline-offset:3px}
.ln{display:flex;gap:10px;align-items:center;font:600 15px/1.2 var(--sans);color:#fff;letter-spacing:.01em;white-space:nowrap}
.ln .bul{width:26px;height:26px;font-size:10px;border-width:3px}
.key{flex-wrap:wrap;gap:8px 22px}
.plats{grid-template-rows:none;grid-auto-rows:1fr}
.plat4 .num{gap:2px}
.plat4 .num .flap{gap:2px}
.plat4 .num .flap i{width:24px;height:36px;font:800 22px/36px var(--mono)}
.plat4.org .num{background:#fff;color:var(--navy);border-right:2px solid #ddd}
.plat4 .bd{padding:20px 20px 22px}
.plat4 p{min-height:42px}
.plat4 .lb{margin:16px 0 9px}
.plat4 .nx2{display:flex;gap:10px;align-items:center;font:700 16.5px/1.2 var(--sans);color:var(--navy)}
.plat4 .nx2 .bul{width:26px;height:26px;font-size:10px;border-width:3px}
.plat4 .fl2{display:flex;gap:10px;margin-top:10px}
.plat4 .fl2 .flap{gap:2px}
.plat4 .fl2 .flap i{width:15px;height:30px;font:700 15px/30px var(--mono)}
.plat4 .cl .bul{width:22px;height:22px;font-size:9px}
.plat4 .cl small{font-size:14px;color:#333;line-height:1.45}
.map .lab4 .tg,.legend3 .tg,.m-leg .tg,.m-st .tg{letter-spacing:.06em}
@media(max-width:700px){
 header h1{font-size:18px;gap:9px}
 header h1 .flap{gap:2px}header h1 .flap i{width:19px;height:30px;font:800 19px/30px var(--mono)}
 .logo{display:none}
 .m-status{padding:14px 12px 13px}
 .m-status .flap{gap:2px;display:flex}
 .m-status .flap i{width:16px;height:30px;font:700 15.5px/30px var(--mono);flex:none}
 .m-status small{margin-top:8px}
 .m-next .r1{grid-template-columns:40px minmax(0,1fr)}
 .m-next .r2{gap:10px}
 .m-next .r2 .flap{gap:2px}.m-next .r2 .flap i{width:20px;height:34px;font:700 20px/34px var(--mono)}
 .m-next .r3{display:flex;align-items:center;gap:12px;margin-top:12px}
 .m-next .r3 .plb{margin:0}
 .mob .dstf{gap:4px}.mob .dstf .flap{gap:1px}
 .mob .dstf .flap i{width:10px;height:20px;font:700 10px/20px var(--mono)}
 .m-next .r3 .dstf .flap i{width:14px;height:26px;font:700 13.5px/26px var(--mono)}
 .m-row{grid-template-columns:50px 24px minmax(0,1fr) 104px;height:auto;min-height:48px;padding:6px 0}
 .m-row.ar{grid-template-columns:50px 24px minmax(0,1fr) auto}
 .m-row .mt small{display:block;margin-top:4px;font:400 9.5px/1 var(--mono);color:#c8d2ea;letter-spacing:.02em}
 .m-row .mn{white-space:normal}
 .m-row .mn small{display:block;font:400 12px/1.3 var(--sans);color:#c8d2ea}
 .ptile .n{font:800 22px/1 var(--mono);letter-spacing:.04em;display:block;padding:10px 12px}
 .ptile .nx .flap{gap:1px}.ptile .nx .flap i{width:12px;height:22px;font:700 12px/22px var(--mono)}
 .m-fib{margin-top:8px;background:#fff;border-left:8px solid #767676;display:grid;grid-template-columns:auto minmax(0,1fr) auto;gap:12px;align-items:center;padding:12px 14px}
 .m-fib b{font:800 19px/1 var(--mono);letter-spacing:.04em;color:var(--navy)}
 .m-fib span{font-size:13.5px;line-height:1.35}
 .m-fib em{font:700 11px/1 var(--mono);font-style:normal;letter-spacing:.12em;border:2px solid var(--navy);color:var(--navy);padding:5px 7px}
}
"""

# Mock clock 20:10:20. Now playing left at 20:10:00, so its row and the HTZ tile show DEPARTED (rule: at most 1 minute).
DEPS = [("20:10", "L", "S", "DEPARTED", "dep"), ("20:12", "F", "SGI", "BOARDING", "now"),
        ("20:15", "A", "SG", "ON TIME", ""), ("21:00", "H", "S", "ON TIME", ""), ("00:17", "X1", "SGI", "TOMORROW", ""),
        ("00:47", "X2", "S", "TOMORROW", ""), ("07:20", "D", "S", "TOMORROW", "")]
NOFIX = [("P", "S", "LAST 20:02", 0), ("J", "SGI", "LAST 20:05", 1)]
# time, origin, line, status, sealed
ARR = [("20:00", "Simkl", "H", "10 MIN AGO", 0), ("20:00", "NOAA SWPC", "A", "10 MIN AGO", 0),
       ("20:00", "Open-Meteo", "F", "10 MIN AGO", 0), ("20:00", "FIB", "W", "10 MIN AGO", 0),
       ("20:00", "Hardcover", "Y", "10 MIN AGO", 0), ("20:02", "YNAB", "J", "8 MIN AGO", 1),
       ("20:10", "Koito", "L", "JUST NOW", 0),
       ("20:12", "Open-Meteo", "F", "EXPECTED", 0), ("20:15", "NOAA SWPC", "A", "EXPECTED", 0), ("00:17", "OpenAlex", "X1", "TOMORROW", 0)]
RCLS = {"DEPARTED": "y", "BOARDING": "lit", "ON TIME": "", "TOMORROW": "dim", "EXPECTED": "", "JUST NOW": "y"}


def dstf(r, cls=""):
    return f'<span class="dstf {cls}">' + "".join(flap(CODE[k], 3, "lit" if k in r else "dim") for k in "SGI") + "</span>"


def rem(t, n=10):
    return flap(t, n, RCLS.get(t, "dim" if t.startswith("LAST") else ""))


def build():
    rows = []
    for t, l, r, rm, kind in DEPS:
        rows.append(f'<div class="row {kind}"><span class="t">{flap(t, 5, "y")}</span>{bul(l)}<span class="tr">{flap(BN.get(l, N[l]), 15)}</span>{dstf(r)}<span class="rem">{rem(rm)}</span></div>')
    rows.append('<div class="sub eyebrow">No fixed time</div>')
    for l, r, rm, sealed in NOFIX:
        rows.append(f'<div class="row fr"><span class="t">{flap("--:--", 5, "seal" if sealed else "y")}</span>{bul(l)}<span class="tr">{flap(BN.get(l, N[l]), 15, "seal" if sealed else "")}</span>{dstf(r)}<span class="rem">{rem(rm)}</span></div>')
    arows = []
    for t, o, l, stt, sealed in ARR:
        arows.append(f'<div class="row"><span class="t">{flap(t, 5, "y")}</span><span class="tr">{flap(o, 12, "seal" if sealed else "")}</span>'
                     f'<span class="ln">{bul(l)}{N[l]}</span><span class="rem">{rem(stt)}</span></div>')

    def tile(code, pc, name, sub, lb1, l, f1, f2, f2cls, lb2, body2, org=False):
        return (f'<div class="plat4{" org" if org else ""}" style="--pc:{pc}"><div class="num"><small>{"ORIGIN" if org else "STATION"}</small>{flap(code, 3, "y")}</div><div class="bd"><h3>{name}</h3><p>{sub}</p>'
                f'<div class="lb"><span>{lb1}</span></div><div class="nx2">{bul(l)}<span>{N[l]}</span></div><div class="fl2">{flap(f1, 5, "y")}{flap(f2, 0, f2cls)}</div>'
                f'<div class="lb"><span>{lb2}</span></div><div class="cl">{body2}</div></div></div>')
    def calls(ls):
        return "".join(bul(c) for c in ls)
    tiles = (tile("HTZ", "#BA0C2F", "htunteza.com", "The public site. It reads now.json.", "Next train", "L", "20:10", "DEPARTED", "y", "Calling here", calls(["F", "L", "H", "A", "D", "X1", "X2", "P", "J"]))
             + tile("GLC", "#00205B", "Glance", "Private dashboard. It reads the Feeds Yard.", "Next train", "F", "20:12", "IN 1:40", "", "Calling here", calls(["F", "A", "X1", "J"]))
             + tile("INK", "#000", "ink", "E-ink tablet. It reads the Feeds Yard.", "Next train", "F", "20:12", "IN 1:40", "", "Calling here", calls(["F", "X1", "J"]))
             + tile("FIB", "#767676", "Laptop", "The owner's laptop. It sends its job status to OSL.", "Last arrival at OSL", "W", "20:00", "OPEN", "", "Jobs", "<small>7 sealed jobs. Their data stays on FIB.</small>", True))
    key = '<div class="key"><span><b></b> Lit: this station takes the train.</span><span><b class="off"></b> Dark: it does not.</span><span>A departed train stays for 1 minute. Then the row shows the next time.</span></div>'
    st = ('<div class="stats"><div class="stat y"><b>1,523</b><span>passengers today</span></div><div class="stat r"><b>4,854</b><span>bots blocked this week</span></div>'
          '<div class="stat"><b>100%</b><span>trains on time, 7 days</span></div><div class="stat"><b>12/12</b><span>lines running</span></div></div>')
    legend = ('<div class="legend3"><span><svg width="26" height="18"><rect y="6" width="26" height="6" fill="#1D4DA3"/><rect x="10" y="12" width="6" height="6" fill="#1D4DA3"/></svg> stop</span>'
              '<span><svg width="22" height="22"><circle cx="11" cy="11" r="8" fill="#fff" stroke="#000" stroke-width="3"/></svg> interchange</span>'
              '<span><i class="seal hatch"></i> sealed: name and time only</span>'
              '<span>departs to</span><span><span class="tg S">HTZ</span> htunteza.com</span><span><span class="tg G">GLC</span> Glance</span><span><span class="tg I">INK</span> e-ink tablet</span></div>')
    # ---------- phone
    OLD = {"F": "8 stops · oldest 2h", "L": "1 stop · 4m", "H": "7 stops · 9m", "A": "1 stop · 9m", "D": "1 stop · 12h", "P": "1 stop · 7m",
           "X1": "1 stop · 1h", "X2": "1 stop · 1h", "J": "10 sealed · 9m", "W": "7 sealed · 9m", "Y": "3 stops · 9m"}
    def mrow(t, l, r, day=""):
        d = f"<small>{day}</small>" if day else ""
        return f'<div class="m-row"><b class="mt">{t}{d}</b>{bul(l, "sm")}<span class="mn">{N[l]}</span>{dstf(r)}</div>'
    def marr(t, o, l, stt):
        return f'<div class="m-row ar"><b class="mt">{t}</b>{bul(l, "sm")}<span class="mn">{o}<small>{N[l]}</small></span><em>{stt.lower()}</em></div>'
    def mline(lid):
        c = LINES[lid][1]
        lis = []
        for code, name, age, r, sealed, note, ind in STOPS[lid]:
            sub = f'<span class="sb">{gen.SUB4[code]}</span>' if code in gen.SUB4 else ""
            mk = '<i class="mk sl"></i>' if sealed else '<i class="mk"></i>'
            lis.append(f'<div class="m-st{" ind" if ind else ""}">{mk}<span class="nm">{gen.NAME3.get(code, name)}{sub}</span><span class="tgs">{tags(r)}</span><span class="age">{age}</span></div>')
        return (f'<details class="m-line" style="--c:{c}"><summary>{bul(lid, "sm")}<b>{N[lid]}</b><small>{OLD[lid]}</small><i class="chev"></i></summary>'
                f'<div class="m-cap">{CAP[lid]}</div>{"".join(lis)}</details>')
    def ptile(code, pc, name, note, l, t):
        return f'<div class="ptile" style="--pc:{pc}"><div class="n">{code}</div><h3>{name}</h3><em>{note}</em><div class="nx">{bul(l)}{flap(t, 0, "y")}</div></div>'
    mob = f"""
<div class="mob">
<div class="m-status">{flap("ALL 12 LINES RUNNING", 0, "y")}<small>100% on time for 7 days · board live</small></div>
<section class="m-next"><div class="m-lb">Last departure</div>
 <div class="r1">{bul('L')}<b>Now playing</b></div>
 <div class="r2">{flap("20:10", 5, "y")}{flap("DEPARTED", 0, "lit")}</div>
 <div class="r3"><span class="plb">to</span>{dstf('S')}</div>
</section>
<section class="m-rows"><div class="m-lb">Next trains</div>
 {mrow('20:12','F','SGI','in 1:40')}{mrow('20:15','A','SG')}{mrow('21:00','H','S')}{mrow('00:17','X1','SGI','tomorrow')}{mrow('00:47','X2','S','tomorrow')}{mrow('07:20','D','S','tomorrow')}
 <div class="m-key"><span><b></b> Lit: this station takes the train.</span><span><b class="off"></b> Dark: it does not.</span></div>
</section>
<div class="m-info"><b>i</b>A sealed wagon has arrived. There is nothing to see here.</div>
<div class="m-pad">
<details class="m-d"><summary><b>Arrivals</b><small>last 20:10 · Koito</small><i class="chev"></i></summary>
 <div class="m-rows in">{"".join(marr(t, o, l, s_) for t, o, l, s_, sl in reversed(ARR))}</div></details>
<details class="m-d"><summary><b>No fixed time</b><small>2 trains · last 20:05</small><i class="chev"></i></summary>
 <div class="m-rows in">{mrow('20:02','P','S','last')}{mrow('20:05','J','SGI','last')}</div></details>
</div>
<h2 class="m-h">{arrow('right',20)}Stations</h2>
<div class="m-pad"><div class="ptiles">{ptile('HTZ','#BA0C2F','htunteza.com','the public site','L','DEP')}{ptile('GLC','#00205B','Glance','private dashboard','F','20:12')}{ptile('INK','#000','ink','e-ink tablet','F','20:12')}</div>
<div class="m-fib"><b>FIB</b><span>Laptop. Last arrival at OSL 20:00.</span><em>OPEN</em></div></div>
<h2 class="m-h">{arrow('down',20)}Today</h2>
<div class="m-pad"><div class="stats"><div class="stat y"><b>1,523</b><span>passengers today</span></div><div class="stat r"><b>4,854</b><span>bots blocked</span></div>
<div class="stat"><b>100%</b><span>on time, 7 days</span></div><div class="stat"><b>12/12</b><span>lines running</span></div></div></div>
<h2 class="m-h">{arrow('down',20)}Lines and stations</h2>
<div class="m-pad"><div class="m-leg"><span>Departs to</span><span><span class="tg S">HTZ</span> site</span><span><span class="tg G">GLC</span> Glance</span><span><span class="tg I">INK</span> e-ink</span><span><i class="mk sl"></i> sealed: name and time only</span></div>
{"".join(mline(l) for l in ["F", "L", "H", "A", "D", "P", "X1", "X2", "J", "W", "Y"])}
<a class="full" href="#"><img class="spot" src="ducks/train-spotter.svg" alt="">Full map {arrow('right',24)}</a></div>
</div>"""
    body = f"""
<header><div class="wrap"><div class="logo">now</div><div><div class="eyebrow">now.htunteza.com · data railway</div><h1>{flap("OSL", 3, "y")}Oslo hub</h1></div>
<div class="clk"><img class="duck" src="ducks/on-time.svg" alt="Status duck: on time"><div class="tm">{flap("20:10", 5, "y")}<small>Bangkok time · board live</small></div></div></div></header>
<div class="desk">
<div class="sign"><div class="wrap"><div class="it">{arrow('down')}<div>Departures</div></div><div class="it">{arrow('down')}<div>Arrivals</div></div><div class="it">{arrow('right')}<div>Stations <code>HTZ · GLC · INK</code></div></div>
<div class="it x">{arrow('down')}<div>Network map</div></div><div class="pics">{picto('train')}{picto('map')}{picto('lock')}{picto('info')}</div></div></div>
<div class="info"><div class="wrap"><div class="tag">{picto('info',18)}<span class="w">INFORMATION</span></div><p>A sealed wagon has arrived. There is nothing to see here.</p><span class="n">message 1 of 1</span></div></div>
<div class="wrap">
<div class="hall">
 <div class="boards">
 <section class="board"><h2>Departures <small>OSL writes an output. A station takes it.</small></h2>
 <div class="hd"><span>TIME</span><span>LINE</span><span>TRAIN</span><span>TO</span><span>REMARKS</span></div>
 {"".join(rows)}
 {key}
 </section>
 <section class="board arrb"><h2>Arrivals <small>Data lands on OSL.</small></h2>
 <div class="hd"><span>TIME</span><span>FROM</span><span>LINE</span><span>ARRIVED</span></div>
 {"".join(arows)}
 <div class="key"><span>Laptop jobs and Home-only jobs arrive only. Their data stays on OSL.</span></div>
 </section>
 </div>
 <div class="plats">{tiles}</div>
</div>
{st}
</div>
<div class="sign thin" style="margin-top:24px"><div class="wrap"><div class="it">{arrow('down',22)}<div>Network map</div></div></div></div>
<div class="wrap"><div class="wall">
 <div class="poster"><img class="spot" src="ducks/train-spotter.svg" alt="Train-spotter duck"><h3>Network map <span>The small time after a name: the data arrived that long ago.</span></h3><div class="map">{map_svg5()}</div>{legend}</div>
</div></div>
</div>
{mob}"""
    (OUT / "A5.html").write_text(page("Mock A5 · OSL hub", body, gen.A4_CSS + CSS5, "Mock A5 · airport model"))


build()
