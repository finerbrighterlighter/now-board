<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="media/station-master-dark.svg">
    <img src="media/station-master.svg" width="160" alt="The station master duck with a flip departure board">
  </picture>
</p>

<h1 align="center">now-board</h1>

<p align="center">A live departure hall for a personal data pipeline. Each feed is a train line.</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.11%2B%20stdlib%20only-3776AB?logo=python&logoColor=white" alt="Python 3.11+, standard library only">
  <img src="https://img.shields.io/badge/javascript-no%20libraries-F7DF1E?logo=javascript&logoColor=black" alt="JavaScript, no libraries">
  <a href="LICENSE"><img src="https://img.shields.io/badge/code-MIT-00205b" alt="Code licence: MIT"></a>
  <a href="LICENSE-ART"><img src="https://img.shields.io/badge/art-CC%20BY%204.0-00205b" alt="Artwork licence: CC BY 4.0"></a>
  <a href="https://now.htunteza.com/"><img src="https://img.shields.io/badge/live-now.htunteza.com-ffdc00" alt="Live: now.htunteza.com"></a>
  <a href="https://github.com/finerbrighterlighter/now-board/commits"><img src="https://img.shields.io/github/last-commit/finerbrighterlighter/now-board" alt="Last commit"></a>
  <img src="https://img.shields.io/github/repo-size/finerbrighterlighter/now-board" alt="Repository size">
</p>

now-board shows the data plumbing behind [htunteza.com](https://htunteza.com) as a railway station.
Each line is a data feed. Each station is a source. Each train is a timer run or a cron run.
The departures board, the platform lamps and the network map all update every 30 seconds.

**See it live: [now.htunteza.com](https://now.htunteza.com/)**. The raw data is at [now.htunteza.com/board.json](https://now.htunteza.com/board.json).

<p align="center">
  <img src="media/hero-desktop.jpg" width="72%" alt="The departure hall on a desktop: flip clock, departures board and platforms">
  <img src="media/hero-phone.jpg" width="22%" alt="The departure hall on a phone: status first, next trains below">
</p>

The page is public, but the cargo is not. A station that carries the owner's own data is sealed.
The map shows its name and age, never a value. See [The sealed rule](#the-sealed-rule).

## How it works

```mermaid
flowchart LR
  F["feeds folder<br/>cron collectors"] --> B["board.py<br/>every minute"]
  T["systemd timers<br/>cron_watch status"] --> B
  N["network.json<br/>lines and stations"] --> B
  B --> J["www/board.json"]
  J --> P["web page<br/>app.js polls every 30 s"]
  G["gen/gen_map.py"] --> P
  N --> G
```

| Part | What it does |
|---|---|
| `network.json` | The map model: lines, stations, hubs, termini and links |
| `board.py` | Reads the feed ages, timers, cron status and visitor count, then writes `board.json` |
| `gen/gen_map.py` | Draws the network map (SVG) and writes `web/index.html` from the template |
| `web/` | The page: plain HTML, CSS and JavaScript, with subset fonts and inlined ducks |
| `ops/` | `deploy.sh`, the systemd service template and the timer |

## Quick start

```bash
conda create -y -n now_board python=3.13 pytest   # once
conda activate now_board
python -m pytest -q                               # runs the tests
cp .env.example .env                              # then fill in .env
python3 board.py --out web/board.json             # builds a board from your inputs
python3 gen/gen_map.py                            # rebuilds the map and the page
```

The runtime uses only the Python standard library. Open `web/index.html` through a local web server to see the page with your `board.json`.

## Layout

```text
network.json          map model: lines, stations, hubs, termini, links
board.py              CLI: reads the remote state, writes www/board.json (timer, every minute)
board/
├── model.py          loads and checks network.json
├── sources.py        readers: feed ages, timers, cron, place, passengers
└── build.py          builds board.json (build_board is pure; read_inputs does the I/O)
gen/gen_map.py        writes web/map-wide.svg, web/strip.html, web/index.html
web/                  the page: index.tmpl.html, app.js, app.css, duck.svg, ducks/, fonts/
ops/                  deploy.sh, now-board.service.in, now-board.timer
tools/                weight.py (page budget), subset_fonts.sh, make_duck.py
tests/                pytest tests and node tests (logic.test.mjs)
docs/                 design spec and design evaluation
mockups/              visual mockups (v2/A4 is the live design)
media/                README images
.env.example          settings template (copy to .env, which git ignores)
```

## The page

The live design is mockup `mockups/v2/A4` (the departure hall). One DOM serves the desktop and the phone (switch at 760 px).

| Part | Content |
|---|---|
| Header | Station name, status duck, flip clock |
| Departures board | One row per timer or cron line: time, line, train name, platform lamps, remark |
| Other services | Lines with no fixed time (P, J, W, Y) |
| Platforms 1 to 3 | Site, Glance, ink. Each shows its next train |
| Stat cards | Passengers, bots, on-time share, lines running |
| Network map | Framed wall map with the train-spotter duck |

- Each line has the label fields `display` (plain name), `caption` (short text) and `board` (board name, 16 characters or fewer). A public station can have a `subtitle`.
- `Network.readers(line_id)` returns the platforms (1 site, 2 Glance, 3 ink) that read a line. The page lights the lamps from it.
- Four status ducks (`on-time`, `delayed`, `maintenance`, `departed`) show one at a time. The train-spotter duck stands on the map frame. Each duck file is 6000 bytes or less.
- The Caddy allowlist has no `/ducks/*` path. `gen/gen_map.py` therefore inlines each duck into `index.html` as a data URI.
- The page polls `board.json` every 30 s. The remark, the status duck and the information line follow the data and the clock.

## Test

1. Run `python -m pytest -q` from the repository root.
2. Run `node --test tests/logic.test.mjs` for the page logic.
3. After a change to `network.json` or `web/index.tmpl.html`, run `python3 gen/gen_map.py` and commit the outputs.
4. Run `python3 tools/weight.py` to check the page weight budget.

## Settings

All host names, paths and the time zone live in `.env`. Git ignores `.env`.

1. Copy `.env.example` to `.env`.
2. Fill in each value. The comments in `.env.example` explain each key.

| Key | Used by |
|---|---|
| `NOW_BOARD_REMOTE`, `NOW_BOARD_DIR` | `ops/deploy.sh`, the systemd service |
| `NOW_BOARD_FEEDS`, `NOW_BOARD_NOW_JSON`, `NOW_BOARD_PLACE`, `NOW_BOARD_REGISTRY` | `board.py` input paths |
| `NOW_BOARD_LAPTOP_HOST` | `board.py`: the tailnet node that opens the laptop depot |
| `TZ` | the systemd service and `board.py`: the zone of the remote's cron daemon |
| `NOW_BOARD_FONTS_SRC` | `tools/subset_fonts.sh` |

A command-line flag wins over `.env`. A value already in the environment also wins over `.env`.

## Deploy

Run `ops/deploy.sh` on the deploy machine. It is safe to run again.

| Step | What deploy.sh does |
|---|---|
| 1 | Reads `.env`. It stops when `.env` is missing. |
| 2 | Copies `board.py`, `network.json`, `board/` and `.env` to `$NOW_BOARD_DIR` on the remote. |
| 3 | Copies `web/` (without `*.tmpl.html` and `board.json`) to `$NOW_BOARD_DIR/www/`. |
| 4 | Fills `@DIR@` in `ops/now-board.service.in`, installs the service and `now-board.timer` as systemd user units, then runs the service once. |

On the remote, a Caddy container serves `www/` read-only. The Caddy config lives in the duck_station repo.

## Jobs, lines W and Y, and the laptop push

A station can bind to a cron_watch job. Its keys are `"job"` (the cron_watch name) and `"host"` (`"fib"` or `"oslo"`).
Example: `{"job": "...", "host": "fib"}`.

| Line | Meaning |
|---|---|
| W | The fib line. Sealed fib jobs flow to the fib hub. W01 and W07 also leave fib. |
| Y | Yard sidings. Oslo jobs end at buffer stops. The data stays home. |

| State | When it applies |
|---|---|
| `closed` | fib is offline. |
| `maintenance` | fib is online and the job is not ok. The map shows a navy ring and the fib hub says `MAINTENANCE`. |
| stale | The oslo or fib status file is older than 2 h. |

A script on the laptop pushes its cron_watch status every 30 minutes.
It writes `cronwatch/fib.json` in the remote feeds folder, which the registry lists under cronwatch `state`.
The map marks a line that enters a hub or a terminus with an arrowhead (hook `head-{ID}`).

Set `TZ` in `.env` to the zone of the remote's cron daemon. Change it if that zone changes.

## The sealed rule

A station is sealed when its data is the owner's own data. The map shows its name and age only.
It never shows a value. A sealed station in `network.json` must have a `wagon` code name.

## Credits

| Part | Source |
|---|---|
| Ducks | [duck-mascot](https://github.com/finerbrighterlighter/duck-mascot) kit by Htun Teza, CC BY 4.0. The status ducks and the favicon come from `tools/make_duck.py`. |
| Colours | The chart palette of [house-style](https://github.com/finerbrighterlighter/house-style) |
| Fonts | [Atkinson Hyperlegible Next](https://github.com/googlefonts/atkinson-hyperlegible-next) and [Atkinson Hyperlegible Mono](https://github.com/googlefonts/atkinson-hyperlegible-next-mono) by the [Braille Institute](https://www.brailleinstitute.org/freefont/), SIL OFL 1.1 |

## Licence

| Part | Licence |
|---|---|
| Code: `board.py`, `board/`, `gen/`, `web/` (code), `tools/`, `ops/`, `tests/` | MIT, see `LICENSE` |
| Artwork: the ducks in `web/` and `media/`, the mockups and the screenshots | CC BY 4.0, see `LICENSE-ART` |
| Fonts in `web/fonts/` and `mockups/` | SIL OFL 1.1, see the `*-OFL.txt` files next to them |

For the ducks, give credit: "Duck mascot by Htun Teza, CC BY 4.0", with a link to the kit repository.
