"""Network model for now_board: loads and validates network.json. Stdlib only."""
from __future__ import annotations

import json
from dataclasses import dataclass, field

KINDS = {"stop", "transfer"}
LABELS = {"left", "right", "above", "below", "rot45"}
HOSTS = {"fib", "oslo"}
PATTERNS = {"solid", "dashed", "dotted", "double"}
BOARD_MAX = 16
# Platform number -> terminus id. The page lights lamps 1, 2, 3 from this.
PLATFORMS = {1: "site", 2: "glance", 3: "ink"}
# Feeds that Glance and ink read. Must mirror the Glance registry flags (`glance: true`) and ink's sources.py.
GLANCE_FEEDS = {"aurora", "cloudflare", "f1", "goatcounter", "hosthatch", "openalex",
                "research", "pocketid", "tailscale", "usage", "youtube", "cronwatch"}
INK_FEEDS = {"weather", "air", "budget", "usage", "openalex", "mlb", "nok", "cronwatch"}


@dataclass
class Branch:
    to: str | None  # hub/terminus id, or None for a dead-end spur
    path: list[list[int]]


@dataclass
class Line:
    id: str
    name: str
    colour: str
    pattern: str
    path: list[list[int]]
    to: str | None  # hub/terminus id, or None when the line ends at a buffer stop
    every_s: int | None = None
    timer: str | None = None
    cron: str | None = None
    display: str = ""  # plain name on the page ("Now playing")
    caption: str = ""  # short text under the name on the map
    board: str = ""  # split-flap name, 16 characters or fewer
    branches: list[Branch] = field(default_factory=list)


@dataclass
class Station:
    id: str
    name: str
    line: str
    x: int
    y: int
    kind: str = "stop"
    label: str = "below"
    feed: str | None = None
    file: str | None = None
    section: str | None = None
    source: str | None = None
    job: str | None = None  # cron_watch job name (host says which status file)
    host: str | None = None  # "fib" or "oslo", for job stations
    sealed: bool = False
    wagon: str | None = None
    onward: str | None = None  # static map note under the station ("to Google Drive"); never in board.json
    to: str | None = None  # spur to a hub (J10 to central)
    subtitle: str | None = None  # plain words under a public station name; never on sealed stations
    indent: int = 0  # 1 = drawn indented under its line (H02a to H02c)
    refresh_s: int | None = None  # how often the source refreshes; sets the stop order on its line


@dataclass
class Box:
    id: str
    name: str
    x: int
    y: int
    w: int
    h: int
    note: str | None = None


Hub = Terminus = Depot = Box


@dataclass
class Link:
    id: str
    line: str
    frm: str
    to: str
    path: list[list[int]]


@dataclass
class Network:
    lines: dict[str, Line]
    stations: dict[str, Station]
    hubs: dict[str, Hub]
    termini: dict[str, Terminus]
    depots: dict[str, Depot]
    links: list[Link]
    canvas: tuple[int, int] = (1328, 780)
    labels: list[dict] = field(default_factory=list)  # free map notes: x, y, text, anchor, buffer

    def station_readers(self, st: Station) -> list[str]:
        """Termini that read a station: wiring for site, feed lists for Glance and ink."""
        ln = self.lines[st.line]
        out = []
        to_site = ln.to in ("central", "site") or st.to == "central"
        # The yard to Central connector carries the public Feeds line into now.json.
        to_site = to_site or any(k.frm == "yard" and k.to == "central" and k.line == ln.id
                                 for k in self.links)
        if to_site:
            out.append("site")
        if st.feed in GLANCE_FEEDS:
            out.append("glance")
        if st.feed in INK_FEEDS:
            out.append("ink")
        return out

    def wagon_stops(self, line_id: str) -> list[Station]:
        """Stops whose cargo waits in the Feeds Yard for a timed train, hub-nearest first.

        A collector drops each stop's cargo in the yard; the line's timer train takes what waits there.
        Only a timed line whose every stop reads the yard (`feed`) has wagons. Other lines fetch their
        own data on each run, so every train of theirs is full.
        """
        ln = self.lines[line_id]
        mine = [st for st in self.stations.values() if st.line == line_id]
        return mine if ln.timer and mine and all(st.feed for st in mine) else []

    def readers(self, line_id: str) -> list[int]:
        """Platforms that read a line: 1 site, 2 Glance, 3 ink (union over its stations)."""
        seen: set[str] = set()
        mine = [st for st in self.stations.values() if st.line == line_id]
        for st in mine:
            seen.update(self.station_readers(st))
        ln = self.lines[line_id]
        if not mine and ln.to == "central":  # a carrier line with no stations (A: yard to Central)
            seen.add("site")
        return [n for n, t in PLATFORMS.items() if t in seen]


def _check_path(owner: str, path: list[list[int]]) -> None:
    if len(path) < 2:
        raise ValueError(f"{owner}: path needs 2 points")
    for (x0, y0), (x1, y1) in zip(path, path[1:]):
        dx, dy = x1 - x0, y1 - y0
        if not (dx == 0 or dy == 0 or abs(dx) == abs(dy)) or (dx == 0 and dy == 0):
            raise ValueError(f"{owner}: segment ({x0},{y0})->({x1},{y1}) is not octilinear")


def _boxes(rows: list[dict]) -> dict[str, Box]:
    out: dict[str, Box] = {}
    for r in rows:
        if r["id"] in out:
            raise ValueError(f"duplicate box id {r['id']}")
        out[r["id"]] = Box(**r)
    return out


def load_network(path: str) -> Network:
    with open(path, encoding="utf-8") as fh:
        raw = json.load(fh)
    hubs = _boxes(raw.get("hubs", []))
    termini = _boxes(raw.get("termini", []))
    depots = _boxes(raw.get("depots", []))
    ends = set(hubs) | set(termini) | set(depots)

    lines: dict[str, Line] = {}
    for r in raw["lines"]:
        r = dict(r)
        r["branches"] = [Branch(**b) for b in r.get("branches", [])]
        ln = Line(**r)
        if ln.id in lines:
            raise ValueError(f"duplicate line id {ln.id}")
        if ln.pattern not in PATTERNS:
            raise ValueError(f"line {ln.id}: bad pattern {ln.pattern}")
        if ln.to is not None and ln.to not in ends:
            raise ValueError(f"line {ln.id}: unknown end {ln.to}")
        if not ln.display or not ln.caption or not ln.board:
            raise ValueError(f"line {ln.id}: needs display, caption and board")
        if len(ln.board) > BOARD_MAX:
            raise ValueError(f"line {ln.id}: board name is over {BOARD_MAX} characters")
        _check_path(f"line {ln.id}", ln.path)
        if ln.to is None:  # a buffer stop stands clear of every box
            x, y = ln.path[-1]
            for b in (*hubs.values(), *termini.values(), *depots.values()):
                if b.x <= x <= b.x + b.w and b.y <= y <= b.y + b.h:
                    raise ValueError(f"line {ln.id}: has no end box but its path ends on {b.id}")
        for i, b in enumerate(ln.branches):
            if b.to is not None and b.to not in ends:
                raise ValueError(f"line {ln.id} branch {i}: unknown end {b.to}")
            _check_path(f"line {ln.id} branch {i}", b.path)
        lines[ln.id] = ln

    stations: dict[str, Station] = {}
    for r in raw["stations"]:
        st = Station(**r)
        if st.id in stations:
            raise ValueError(f"duplicate station id {st.id}")
        if st.line not in lines:
            raise ValueError(f"station {st.id}: unknown line {st.line}")
        if st.kind not in KINDS:
            raise ValueError(f"station {st.id}: bad kind {st.kind}")
        if st.label not in LABELS:
            raise ValueError(f"station {st.id}: bad label {st.label}")
        if sum(1 for v in (st.feed, st.section, st.job) if v) != 1:
            raise ValueError(f"station {st.id}: bind exactly one of feed, section, job")
        if st.job and st.host not in HOSTS:
            raise ValueError(f"station {st.id}: job station needs host fib or oslo")
        if st.host and not st.job:
            raise ValueError(f"station {st.id}: host is only for job stations")
        if st.sealed and not st.wagon:
            raise ValueError(f"station {st.id}: sealed station needs a wagon name")
        if st.sealed and st.subtitle:
            raise ValueError(f"station {st.id}: sealed station must not have a subtitle")
        if st.to is not None and st.to not in ends:
            raise ValueError(f"station {st.id}: unknown end {st.to}")
        stations[st.id] = st

    links: list[Link] = []
    for r in raw.get("links", []):
        r = dict(r)
        r["frm"] = r.pop("from")
        lk = Link(**r)
        if lk.line not in lines:
            raise ValueError(f"link {lk.id}: unknown line {lk.line}")
        if lk.frm not in ends | set(stations) or lk.to not in ends:
            raise ValueError(f"link {lk.id}: unknown end")
        _check_path(f"link {lk.id}", lk.path)
        links.append(lk)

    w, h = raw.get("canvas", [1328, 780])
    labels = raw.get("labels", [])
    for lb in labels:
        if not {"x", "y", "text"} <= set(lb):
            raise ValueError(f"label needs x, y and text: {lb}")
    return Network(lines, stations, hubs, termini, depots, links, (w, h), labels)
