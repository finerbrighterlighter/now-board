"""Mock map generator: writes the <svg> into e-transit.html (throwaway mock)."""
import re, pathlib
NAVY="#00205B"; YEL="#FFDC00"; RED="#BA0C2F"; BLUE="#4A78C2"; GREY="#666"; JAN="#9AA3B5"; ORA="#E8730C"; PUR="#6B4FA0"; TEAL="#0E8A7E"
W=9  # line width
out=[]
def P(s): out.append(s)
def line(d,c,w=W,dash=None):
    P(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"{f" stroke-dasharray=\"{dash}\"" if dash else ""}/>')
def rnd(pts,r=18):
    """octilinear polyline with rounded corners"""
    import math
    d=f"M{pts[0][0]} {pts[0][1]}"
    for i in range(1,len(pts)-1):
        (x0,y0),(x1,y1),(x2,y2)=pts[i-1],pts[i],pts[i+1]
        def u(ax,ay,bx,by):
            L=math.hypot(bx-ax,by-ay); return (bx-ax)/L,(by-ay)/L
        ax,ay=u(x1,y1,x0,y0); bx,by=u(x1,y1,x2,y2)
        d+=f" L{x1+ax*r:.1f} {y1+ay*r:.1f} Q{x1} {y1} {x1+bx*r:.1f} {y1+by*r:.1f}"
    d+=f" L{pts[-1][0]} {pts[-1][1]}"; return d
def tick(x,y,c,side="d",n=7):
    if side=="d": P(f'<rect x="{x-3}" y="{y}" width="6" height="{W/2+n}" fill="{c}"/>')
    elif side=="u": P(f'<rect x="{x-3}" y="{y-W/2-n}" width="6" height="{W/2+n}" fill="{c}"/>')
    elif side=="r": P(f'<rect x="{x}" y="{y-3}" width="{W/2+n}" height="6" fill="{c}"/>')
    elif side=="l": P(f'<rect x="{x-W/2-n}" y="{y-3}" width="{W/2+n}" height="6" fill="{c}"/>')
def xch(x,y,r=8): P(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#fff" stroke="#000" stroke-width="2.5"/>')
def badge(x,y,letter,c,fg="#fff"):
    P(f'<circle cx="{x}" cy="{y}" r="13" fill="#fff" stroke="{c}" stroke-width="4"/><text x="{x}" y="{y+5}" text-anchor="middle" style="font:800 14px Atk,sans-serif;fill:{NAVY}">{letter}</text>')
def gl(x,y): P(f'<rect x="{x}" y="{y}" width="20" height="14" rx="3" fill="{PUR}"/><text x="{x+10}" y="{y+11}" text-anchor="middle" style="font:800 9px Atk,sans-serif;fill:#fff">GL</text>')
def ink(x,y): P(f'<rect x="{x}" y="{y}" width="20" height="14" rx="3" fill="#000"/><text x="{x+10}" y="{y+11}" text-anchor="middle" style="font:800 9px Atk,sans-serif;fill:#fff">IN</text>')
def lab(x,y,code,name,anchor="start",rot=0,bold=False,c="#000"):
    t=f'<tspan style="font:700 10px AtkMono,monospace;fill:#777">{code}</tspan> ' if code else ""
    tr=f' transform="rotate({rot} {x} {y})"' if rot else ""
    P(f'<text x="{x}" y="{y}" text-anchor="{anchor}"{tr} style="font:{800 if bold else 600} 12.5px Atk,sans-serif;fill:{c}">{t}{name}</text>')
def title(x,y,txt,c,anchor="start"): P(f'<text x="{x}" y="{y}" text-anchor="{anchor}" style="font:800 12px Atk,sans-serif;letter-spacing:.06em;fill:{c}">{txt}</text>')
def train(x,y,rot=0,late=False):
    P(f'<g transform="translate({x} {y}) rotate({rot})"><rect x="-20" y="-9" width="40" height="18" rx="6" fill="#fff" stroke="{RED if late else NAVY}" stroke-width="3"/><rect x="-13" y="-4" width="7" height="6" fill="{NAVY}"/><rect x="-3.5" y="-4" width="7" height="6" fill="{NAVY}"/><rect x="6" y="-4" width="7" height="6" fill="{NAVY}"/></g>')

P('<svg viewBox="0 0 1328 780" xmlns="http://www.w3.org/2000/svg"><rect width="1328" height="780" fill="#fff"/>')
P('<defs><pattern id="hatch" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="4" height="8" fill="#ddd"/></pattern></defs>')

CX0,CX1,CY0,CY1=560,730,250,450   # Oslo Central
SX0,SX1,SY0,SY1=1180,1300,215,345 # SITE terminal
GX0,GX1,GY0,GY1=1180,1300,640,700 # Glance terminal

# ---- lines (drawn first) ----
# Loop P: SITE -> top -> Central
line(rnd([(1240,SY0),(1240,40),(690,40),(690,CY0)]),ORA,6,"12 7")
# Listening L: from top
line(rnd([(640,30),(640,CY0)]),RED)
# Feeds F
line(rnd([(70,100),(380,100),(560,280)]),YEL)
# Aurora A
line(rnd([(430,330),(560,330)]),NAVY)
# Hourly H
line(rnd([(70,620),(380,620),(560,440)]),BLUE)
for ex,ey in ((140,690),(200,700),(260,690)): line(rnd([(200,620),(ex,ey)]),BLUE,5)
# Janet J: under Central, to Glance
line(rnd([(70,520),(1040,520),(1150,630),(GX0,630)]),JAN,W,"2 13")
line(rnd([(930,520),(1040,630),(1040,700)]),JAN,6,"2 9")
# Timesheet spur J -> Central
line(rnd([(700,520),(700,CY1)]),JAN,6,"2 9")
# Holiday D: from bottom
line(rnd([(CX1,425),(805,425)]),GREY)
# Glance G line: public feeds that Glance also reads join here (F07 F08 A01 X1)
# now.json out, express lines
line(rnd([(CX1,300),(SX0,300)]),YEL,13)
line(rnd([(800,165),(1100,165),(1165,230),(SX0,230)]),TEAL)
line(rnd([(1100,165),(1316,165),(1316,650),(GX1,650)],22),TEAL)  # X1 branch to Glance            # X1 OpenAlex
line(rnd([(800,205),(1070,205),(1135,270),(SX0,270)]),NAVY) # X2 GitHub
line(rnd([(1010,300),(1070,360),(1110,360)]),YEL,6)                    # fib branch
# Glance line from OpenAlex/feeds: drop from X1 down the right side to Glance
line(rnd([(1150,165),(1150,175)]),PUR,0)

# ---- Oslo Central ----
P(f'<rect x="{CX0}" y="{CY0}" width="{CX1-CX0}" height="{CY1-CY0}" rx="14" fill="{NAVY}" stroke="#000" stroke-width="3"/>')
P(f'<text x="645" y="285" text-anchor="middle" style="font:700 11px Atk,sans-serif;letter-spacing:.16em;fill:{YEL}">OSLO CENTRAL</text>')
P(f'<text x="645" y="318" text-anchor="middle" style="font:800 26px Atk,sans-serif;fill:#fff">now.py</text>')
P(f'<text x="645" y="374" text-anchor="middle" style="font:700 46px AtkMono,monospace;fill:{YEL}">0:47</text>')
P(f'<text x="645" y="396" text-anchor="middle" style="font:400 12px Atk,sans-serif;fill:#fff;opacity:.75">next train: feeds</text>')
P(f'<text x="645" y="432" text-anchor="middle" style="font:400 11px AtkMono,monospace;fill:#fff;opacity:.6">platforms 1–5</text>')
# duck
P(f'<g transform="translate(592 203)"><ellipse cx="0" cy="34" rx="27" ry="14" fill="{YEL}"/><circle cx="15" cy="15" r="12" fill="{YEL}"/><path d="M25 15 l11 4 -11 4z" fill="{ORA}"/><circle cx="18" cy="12" r="2.2" fill="{NAVY}"/><rect x="3" y="-2" width="24" height="6" rx="2" fill="{NAVY}"/><rect x="8" y="-10" width="14" height="9" rx="2" fill="{NAVY}"/><rect x="8" y="-3" width="14" height="2" fill="{RED}"/><text x="-58" y="24" style="font:700 12px AtkMono,monospace;fill:{RED}">tweet!</text></g>')

# ---- SITE terminal ----
P(f'<rect x="{SX0}" y="{SY0}" width="{SX1-SX0}" height="{SY1-SY0}" rx="14" fill="{RED}" stroke="#000" stroke-width="3"/>')
P(f'<text x="1240" y="258" text-anchor="middle" style="font:700 11px Atk,sans-serif;letter-spacing:.14em;fill:#fff;opacity:.85">TERMINUS</text>')
P(f'<text x="1240" y="284" text-anchor="middle" style="font:800 19px Atk,sans-serif;fill:#fff">htunteza</text>')
P(f'<text x="1240" y="304" text-anchor="middle" style="font:800 19px Atk,sans-serif;fill:#fff">.com</text>')
P(f'<text x="1240" y="330" text-anchor="middle" style="font:700 12px AtkMono,monospace;fill:{YEL}">312 today</text>')
# ---- Glance terminal ----
P(f'<rect x="{GX0}" y="{GY0-25}" width="{GX1-GX0}" height="70" rx="14" fill="{PUR}" stroke="#000" stroke-width="3"/>')
P(f'<text x="1240" y="{GY0+2}" text-anchor="middle" style="font:700 11px Atk,sans-serif;letter-spacing:.14em;fill:#fff;opacity:.85">TERMINUS</text>')
P(f'<text x="1240" y="{GY0+25}" text-anchor="middle" style="font:800 19px Atk,sans-serif;fill:#fff">Glance</text>')
# fib depot
P(f'<rect x="1110" y="345" width="56" height="30" rx="6" fill="#fff" stroke="{NAVY}" stroke-width="3" stroke-dasharray="5 4"/><text x="1138" y="365" text-anchor="middle" style="font:800 12px Atk,sans-serif;fill:{NAVY}">fib</text>')
lab(1138,395,"","depot · closed for the night","middle",0,False,"#777")

# ---- stations + labels ----
# L
badge(640,30+0,"L",RED); tick(640,90,RED,"l"); lab(620,94,"L01","Koito","end",0,True)
lab(620,110,"","ListenBrainz backup","end",0,False,"#777")
train(640,185,90); P(f'<text x="656" y="189" style="font:700 11px AtkMono,monospace;fill:#555">“Perfect” · 1m</text>')
title(625,60,"LISTENING · 5 min",RED,"end")
# F
badge(46,100,"F",YEL); title(70,72,"FEEDS · every 10 min","#8a7600")
fn=["Open-Meteo","MET Norway","WAQI","ER-API","MLB","Jolpica F1","arXiv · PubMed","Cloudflare"]
for i,n in enumerate(fn):
    x=96+i*40
    if i>=5: xch(x,100); gl(x-10,74)
    else: tick(x,100,YEL,"d")
    lab(x-2,122,f"F0{i+1}",n,"start",40)
train(470,190,45)
# A
badge(406,330,"A",NAVY); xch(455,330); gl(445,304); lab(406,360,"A01","NOAA SWPC","start",0,True)
title(380,318,"AURORA · 15 min",NAVY,"end")
train(515,330,0,True)
P(f'<g transform="translate(515 300)"><rect x="-36" y="-12" width="72" height="18" fill="{RED}"/><text x="0" y="2" text-anchor="middle" style="font:700 11px AtkMono,monospace;fill:#fff">DELAYED 2h</text></g>')
# J
badge(46,520,"J","#888"); title(70,566,"JANET · unmarked service · no public boarding","#777")
jn=["TOKENS","KEYRING","BURROW","BOILER","NIGHTWATCH","HEADCOUNT","TELLY"]
for i,n in enumerate(jn):
    x=100+i*55
    P(f'<circle cx="{x}" cy="520" r="7" fill="url(#hatch)" stroke="#888" stroke-width="2.5" stroke-dasharray="3 2"/>')
    P(f'<text x="{x}" y="{505 if i%2==0 else 545}" text-anchor="middle" style="font:700 11px AtkMono,monospace;fill:#555">{n}</text>')
P(f'<circle cx="700" cy="485" r="7" fill="url(#hatch)" stroke="#888" stroke-width="2.5" stroke-dasharray="3 2"/><text x="716" y="489" style="font:700 11px AtkMono,monospace;fill:#555">TIMESHEET</text>')
P(f'<circle cx="880" cy="520" r="7" fill="url(#hatch)" stroke="#888" stroke-width="2.5" stroke-dasharray="3 2"/><text x="880" y="545" text-anchor="middle" style="font:700 11px AtkMono,monospace;fill:#555">LEDGER</text>')
# H
badge(46,620,"H",BLUE); title(70,590,"HOURLY · every hour",BLUE)
tick(100,620,BLUE,"d"); lab(100,648,"H01","Simkl","middle")
P(f'<rect x="182" y="610" width="36" height="20" rx="10" fill="#fff" stroke="#000" stroke-width="2.5"/>'); lab(200,603,"H02","Reading Jct","middle",0,True)
for (ex,ey),n in zip(((140,690),(200,700),(260,690)),("AniList","Calibre","ABS")):
    xch(ex,ey,6); lab(ex,ey+22,"",n,"middle")
tick(300,620,BLUE,"d"); lab(300,648,"H03","Unsplash","middle")
tick(360,620,BLUE,"d"); lab(372,648,"H04","Koito","middle")
train(255,620)
# D
badge(818,425,"D",GREY); tick(772,425,GREY,"d"); lab(744,456,"D01","Google Calendar","start",0,True); title(744,404,"HOLIDAY · daily · next 07:21",GREY)
# P loop
P(f'<circle cx="960" cy="40" r="8" fill="#fff" stroke="#000" stroke-width="2.5"/>')
lab(960,26,"P01","place.json","middle"); title(976,64,"LOOP · Based in: Bangkok","#b85a00")
# X express
badge(786,165,"X1",TEAL); badge(786,205,"X2",NAVY)
title(812,128,"EXPRESS · skips Oslo Central",TEAL)
xch(900,165); lab(900,150,"","OpenAlex · 6 h","middle")
tick(960,205,NAVY,"d"); lab(966,230,"","GitHub · 6 h","start")
# out: now.json
P(f'<rect x="868" y="286" width="84" height="28" rx="14" fill="#fff" stroke="#000" stroke-width="2.5"/><text x="910" y="305" text-anchor="middle" style="font:700 12px AtkMono,monospace;fill:{NAVY}">now.json</text>')
lab(910,334,"","23.4 KB · left 9m ago","middle",0,False,"#555")
P(f'<rect x="756" y="290" width="60" height="18" fill="{YEL}"/><text x="786" y="303" text-anchor="middle" style="font:700 10px AtkMono,monospace;fill:{NAVY}">BOARDING</text>')
train(1060,300)
# Glance line: GL marks note
P(f'<text x="1220" y="605" text-anchor="middle" style="font:700 11px AtkMono,monospace;fill:{TEAL}">X1 OpenAlex</text>')
P(f'<text x="1240" y="{GY0+70}" text-anchor="middle" style="font:600 11px Atk,sans-serif;fill:#555">reads ~/feeds directly</text>')
# ink terminus
P(f'<rect x="985" y="700" width="110" height="56" rx="14" fill="#000" stroke="#000" stroke-width="3"/>')
P(f'<text x="1040" y="722" text-anchor="middle" style="font:700 11px Atk,sans-serif;letter-spacing:.14em;fill:#fff;opacity:.85">TERMINUS</text>')
P(f'<text x="1040" y="745" text-anchor="middle" style="font:800 19px Atk,sans-serif;fill:#fff">ink</text>')
P(f'<text x="1110" y="745" style="font:600 11px Atk,sans-serif;fill:#555">e-ink tablet</text>')
# IN badges: weather, air, ER-API(nok), MLB on feeds; OpenAlex; LEDGER TOKENS NIGHTWATCH on Janet
for i in (0,2,3,4):
    ink(96+i*40-10,74)
ink(950,172)
ink(870,470)
ink(90,470); ink(310,470)
# legend
P('<g transform="translate(680 772)">')
P(f'<rect x="0" y="-8" width="6" height="12" fill="{NAVY}"/><text x="14" y="3" style="font:600 12px Atk,sans-serif">station</text>')
P(f'<circle cx="90" cy="-2" r="7" fill="#fff" stroke="#000" stroke-width="2.5"/><text x="102" y="3" style="font:600 12px Atk,sans-serif">interchange</text>')
P(f'<rect x="186" y="-9" width="20" height="14" rx="3" fill="{PUR}"/><text x="196" y="2" text-anchor="middle" style="font:800 9px Atk,sans-serif;fill:#fff">GL</text><text x="212" y="3" style="font:600 12px Atk,sans-serif">also read by Glance</text>')
P(f'<circle cx="348" cy="-2" r="7" fill="url(#hatch)" stroke="#888" stroke-width="2.5" stroke-dasharray="3 2"/><text x="360" y="3" style="font:600 12px Atk,sans-serif">Janet (private)</text>'); ink(470,-9); P('<text x="496" y="3" style="font:600 12px Atk,sans-serif">also read by ink</text>')
P('</g></svg>')

p=pathlib.Path(__file__).parent.parent/"e-transit.html"; s=p.read_text()
a=s.index("<svg viewBox"); b=s.index("</svg>")+6
p.write_text(s[:a]+"\n".join(out)+s[b:])
