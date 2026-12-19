"""Build a small duck SVG from a duck_mascot kit file: no shadow, quarter-size whole coordinates, one path per colour run
(relative "m" plus implicit line pairs, no "z").
Usage: python3 tools/make_duck.py SRC DST [DROP]
DROP is a regex of group ids to remove. The default removes the shadow only.
web/duck.svg (favicon): train-spotter.svg with DROP "shadow|locomotive".
web/ducks/train-spotter.svg (the hall) with the default DROP. tools/sync_ducks.py writes the header ducks
web/ducks/{on-time,departed,maintenance,delayed}.svg with trim(src, "shadow", 2) (k=2, the tight box)."""
import re, sys

K = 4


def trim(src: str, drop: str = "shadow", k: int = K, box: tuple | None = None) -> str:
    """Return the small SVG text. `box` keeps a fixed viewBox (x, y, w, h in output units) instead of the tight crop."""
    src = re.sub(rf'<g id="({drop})">.*?</g>', "", src, flags=re.S)
    pts = [float(v) for m in re.finditer(r'points="([^"]+)"', src) for v in re.split(r"[ ,]", m.group(1))]
    xs, ys = pts[0::2], pts[1::2]
    x0, y0, x1, y1 = int(min(xs) / k) - 1, int(min(ys) / k) - 1, int(max(xs) / k) + 2, int(max(ys) / k) + 2

    def rnd(m):
        return 'points="' + " ".join(",".join(str(round(float(n) / k)) for n in p.split(",")) for p in m.group(1).split()) + '"'

    src = re.sub(r'points="([^"]+)"', rnd, src)
    src = re.sub(r'<g id="[^"]+">|</g>', "", src)
    polys = re.findall(r'<polygon points="([^"]+)" fill="(#\w+)"[^>]*/>', src)
    out, last, cur = [], None, (0, 0)
    for pts_, fill in polys:                                 # merge neighbours of one colour into one path
        n = [int(v) for v in pts_.replace(",", " ").split()]
        if len(set(zip(n[0::2], n[1::2]))) < 3:              # rounding left no area
            continue
        # relative moveto, then implicit relative lineto pairs; no "z": a fill closes each subpath itself.
        # The first "m" of a path is absolute; a later one is relative to the last point of the subpath before it.
        start = (0, 0) if fill != last else cur
        d = "m" + " ".join(str(v) for v in [n[0] - start[0], n[1] - start[1]] + [b - a for a, b in zip(n, n[2:])]).replace(" -", "-")
        cur = (n[-2], n[-1])
        if fill == last:
            out[-1][1].append(d)
        else:
            out.append([fill, [d]]); last = fill
    body = "".join(f'<path fill="{f}" d="{"".join(d)}"/>' for f, d in out)
    vb = box if box else (x0, y0, x1 - x0, y1 - y0)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{" ".join(str(v) for v in vb)}">{body}</svg>'


if __name__ == "__main__":
    drop = sys.argv[3] if len(sys.argv) > 3 else "shadow"
    out = trim(open(sys.argv[1]).read(), drop)
    open(sys.argv[2], "w").write(out)
    vb = re.search(r'viewBox="([^"]+)"', out).group(1).split()
    print(len(out.encode()), tuple(int(v) for v in vb))
