"""Build a small duck SVG from a duck_mascot kit file: no shadow, quarter-size whole coordinates, one path per colour run.
Usage: python3 tools/make_duck.py SRC DST [DROP]
DROP is a regex of group ids to remove. The default removes the shadow only.
web/duck.svg (favicon): station-master.svg with DROP "shadow|flap_board".
web/ducks/*.svg: on-time, departed, maintenance, delayed and train-spotter with the default DROP."""
import re, sys

K = 4
src = open(sys.argv[1]).read()
drop = sys.argv[3] if len(sys.argv) > 3 else "shadow"
src = re.sub(rf'<g id="({drop})">.*?</g>', "", src, flags=re.S)
pts = [float(v) for m in re.finditer(r'points="([^"]+)"', src) for v in re.split(r"[ ,]", m.group(1))]
xs, ys = pts[0::2], pts[1::2]
x0, y0, x1, y1 = int(min(xs) / K) - 1, int(min(ys) / K) - 1, int(max(xs) / K) + 2, int(max(ys) / K) + 2

def rnd(m):
    return 'points="' + " ".join(",".join(str(round(float(n) / K)) for n in p.split(",")) for p in m.group(1).split()) + '"'

src = re.sub(r'points="([^"]+)"', rnd, src)
src = re.sub(r'<g id="[^"]+">|</g>', "", src)
polys = re.findall(r'<polygon points="([^"]+)" fill="(#\w+)"[^>]*/>', src)
out, last = [], None
for pts_, fill in polys:                                 # merge neighbours of one colour into one path
    n = [int(v) for v in pts_.replace(",", " ").split()]
    if len(set(zip(n[0::2], n[1::2]))) < 3:              # rounding left no area
        continue
    d = f"M{n[0]} {n[1]}l" + " ".join(str(b - a) for a, b in zip(n, n[2:])).replace(" -", "-") + "z"
    if fill == last:
        out[-1][1].append(d)
    else:
        out.append([fill, [d]]); last = fill
body = "".join(f'<path fill="{f}" d="{"".join(d)}"/>' for f, d in out)
src = "<svg>" + body + "</svg>"
src = re.sub(r'<svg[^>]*>', f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0} {y0} {x1-x0} {y1-y0}">', src, count=1)
open(sys.argv[2], "w").write(src)
print(len(src.encode()), (x0, y0, x1 - x0, y1 - y0))
