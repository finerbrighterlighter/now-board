"""Network model for now_board: loads and validates network.json. Stdlib only."""
from __future__ import annotations

import json
from dataclasses import dataclass, field

KINDS = {"stop", "transfer"}
LABELS = {"left", "right", "above", "below", "rot45"}
HOSTS = {"fib", "oslo"}
PATTERNS = {"solid", "dashed", "dotted", "double"}
# L2 loading: how a stop's data enters a hub (README "The model: five levels").
LOADINGS = {"collector", "direct", "job"}
BOARD_MAX = 16
# Platform number -> terminus id. The page lights lamps 1, 2, 3 from this.
PLATFORMS = {1: "site", 2: "glance", 3: "ink"}
# The codes the pages show. Glance and ink share platform 2 (the station has one platform for both shuttles), so they
# are 2A and 2B. Arrivals use C (Central: line trains) and Y (Yard: collector drops). README "How to read the board".
PLATFORM_CODE = {1: "1", 2: "2A", 3: "2B"}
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
    train: dict | None = None  # L4: {"from": hub, "to": "central"}; None = no scheduled move into Central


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
    loading: str | None = None  # L2: collector, direct or job (default: job for a job station, else direct)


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
class Read:
    """L5: a reader polls a hub. Drawn as a thin dashed line; it carries no train."""
    frm: str
    to: str
    path: list[list[int]]
    text: str = ""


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
    reads: list[Read] = field(default_factory=list)

    def reaches_central(self, st: Station) -> bool:
        """True when the stop's data ends up at Central: by a train, by its line, or by a spur."""
        ln = self.lines[st.line]
        return st.to == "central" or ln.train is not None or ln.to == "central"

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
        """Stops whose cargo waits in a hub for the line's train, hub-nearest first.

        Only a line with an L4 train out of a hub, whose every stop is a collector, has wagons.
        A direct stop loads when the train leaves, so its wagon would never show anything.
        """
        ln = self.lines[line_id]
        mine = [st for st in self.stations.values() if st.line == line_id]
        ok = ln.train is not None and ln.train.get("from") != "stops" and mine
        return mine if ok and all(st.loading == "collector" for st in mine) else []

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
        if ln.train is not None and (ln.train.get("from") not in ends and ln.train.get("from") != "stops"
                                     or ln.train.get("to") != "central"):
            raise ValueError(f"line {ln.id}: a train runs from a hub or from the stops to central")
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
        if st.loading is None:
            st.loading = "job" if st.job else "direct"
        if st.loading not in LOADINGS:
            raise ValueError(f"station {st.id}: loading is collector, direct or job")
        if (st.loading == "job") != bool(st.job):
            raise ValueError(f"station {st.id}: a job station has loading job, and only a job station")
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

    reads: list[Read] = []
    for r in raw.get("reads", []):
        rd = Read(frm=r["from"], to=r["to"], path=r["path"], text=r.get("text", ""))
        if rd.frm not in ends or rd.to not in ends:
            raise ValueError(f"read {rd.frm}->{rd.to}: unknown end")
        _check_path(f"read {rd.frm}->{rd.to}", rd.path)
        reads.append(rd)

    w, h = raw.get("canvas", [1328, 780])
    labels = raw.get("labels", [])
    for lb in labels:
        if not {"x", "y", "text"} <= set(lb):
            raise ValueError(f"label needs x, y and text: {lb}")
    return Network(lines, stations, hubs, termini, depots, links, (w, h), labels, reads)
