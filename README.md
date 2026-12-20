<p align="center">
  <img src="media/train-spotter.svg" width="180" alt="The train spotter duck: green beanie, binoculars and a passing locomotive">
</p>

<h1 align="center">now-board</h1>

<p align="center">A living pixel station and its departure hall for a personal data pipeline. Each feed is a train line.</p>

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
Each line is a route, each stop is a data source, and each train is one run of a line.
The front page is an animated pixel station. Its departures panel opens the departure hall: the board, the platforms and the network map.
The Replay button plays the last 24 hours of the station from a tape deck: a play key, a speed fader from 1x to 600x and a track to move the tape. The station replays the trains and drops of that time (`events.json`).

**See it live: [now.htunteza.com](https://now.htunteza.com/)**. The raw data is at [now.htunteza.com/board.json](https://now.htunteza.com/board.json).

<p align="center">
  <img src="media/station-desktop.jpg" width="72%" alt="The pixel station on a desktop in the morning: the station building, the platforms with duck porters, the Yard trains, the weather box and the departures panel">
  <img src="media/station-phone.jpg" width="22%" alt="The pixel station on a phone: the scene, the weather box and the departures pill with the way into the departure hall">
</p>

<p align="center">
  <img src="media/hero-desktop.jpg" width="72%" alt="The departure hall on a desktop: flip clock, departures board and platforms">
  <img src="media/hero-phone.jpg" width="22%" alt="The departure hall on a phone: status first, next trains below">
</p>

The page is public, but some cargo is not. A stop that carries the owner's own data is sealed: the pages show its name and age, never a value.

## Docs

| File | Content |
|---|---|
| [docs/model.md](docs/model.md) | How to read the board: the five-level model, the terms, the platforms |
| [docs/pages.md](docs/pages.md) | The station and the departure hall: data in the scene, phones, previews, weight, ducks |
| [docs/operations.md](docs/operations.md) | Settings, deploy, the job lines, the sealed rule |
| [docs/decisions.md](docs/decisions.md) | Decisions with the date and the reason |

## How it works

```mermaid
flowchart LR
  F["feeds folder<br/>cron collectors"] --> B["board.py<br/>every minute"]
  T["systemd timers<br/>cron_watch status"] --> B
  N["network.json<br/>lines and stations"] --> B
  B --> J["www/board.json"]
  J --> ST["station (front page)<br/>station.js polls every 30 s"]
  J --> P["departure hall<br/>app.js polls every 30 s"]
  ST -. "Departure hall" .-> P
  G["gen/gen_map.py"] --> P
  G --> ST
  N --> G
```

| Part | What it does |
|---|---|
| `network.json` | The map model: lines, stations, hubs, termini and links |
| `board.py` | Reads the feed ages (feeds `status.json`), timers, cron status and visitor count, then writes `board.json` |
| `gen/gen_map.py` | Draws the map, writes `web/hall.html` and `web/index.html` from their templates, and minifies `station/station.js` and `station/replay.js` |
| `station/` | The station source (Canvas2D, no libraries) and the list of kit ducks it uses |
| `web/` | The two pages: plain HTML, CSS and JavaScript, subset fonts, the duck bundle |
| `ops/` | `deploy.sh`, the systemd service template and the timer |
## Quick start

```bash
conda create -y -n now_board python=3.13 pytest   # once
conda activate now_board
python -m pytest -q                               # runs the tests
cp .env.example .env                              # then fill in .env
python3 board.py --out web/board.json             # builds a board from your inputs
python3 gen/gen_map.py                            # rebuilds the map, the hall, the station page and web/station.js
```

The runtime uses only the Python standard library. The generator minifies the station script with esbuild through `npx`; `--no-js` skips that step.
To see the pages, serve `web/` (for example `python3 -m http.server -d web`) with a `board.json` and a `now.json` in it.
## Layout

```text
network.json          map model: lines, stations, hubs, termini, links
board.py              CLI: reads the remote state, writes www/board.json (timer, every minute)
board/
├── model.py          loads and checks network.json
├── sources.py        readers: feeds status.json, timers, cron, place, passengers
├── build.py          builds board.json (build_board is pure; read_inputs does the I/O)
└── surface.py        wet, snow and frost on the station ground, from 24 h of weather (state/wx_history.json)
gen/gen_map.py        writes web/map-wide.svg, web/strip.html, web/hall.html, web/station.js, web/index.html
station/              station.js and replay.js (the sources; web/ has their minified builds), ducks.json (the ducks it uses)
stamps/               duck-mascot.json: the stamp/1 lock of the duck kit
web/                  station.tmpl.html -> index.html, hall.tmpl.html -> hall.html, station.js, replay.js, ducks.json,
                      ducks-core.json (built into station.js), app.js, app.css, duck.svg, ducks/ (status ducks), fonts/
ops/                  deploy.sh, now-board.service.in, now-board.timer
cf/                   the Cloudflare Worker for the edge (preview now-edge.htunteza.com; cf/README.md)
tools/                weight.py (page budgets), coverage.mjs (never-run JS functions), subset_fonts.sh, make_duck.py, sync_ducks.py, stamp.py, STAMP.md
tests/                pytest tests and node tests (logic.test.mjs, worker.test.mjs)
docs/                 model.md, pages.md, operations.md, decisions.md, the design spec and evaluation
mockups/              visual mockups (v2/A4 is the live design)
media/                README images
.env.example          settings template (copy to .env, which git ignores)
```
## Test

1. Run `python -m pytest -q`. `tests/test_browser.py` also drives the station in headless Chromium; it skips where Node or Chromium is missing.
2. Run `node --test tests/logic.test.mjs tests/worker.test.mjs` for the hall logic and the edge Worker.
3. After a change to `network.json`, a template, `app.*` or `station/station.js`, run `python3 gen/gen_map.py` and commit the outputs.
4. Run `python3 tools/weight.py web/` to check the budgets. `tests/test_coverage.py` fails when never-run JavaScript grows (`node tools/coverage.mjs` lists it).
5. Run `python3 tools/sync_ducks.py check` to see whether the duck kit moved.

## Credits

| Part | Source |
|---|---|
| Ducks | [duck-mascot](https://github.com/finerbrighterlighter/duck-mascot) kit by Htun Teza, CC BY 4.0. The status ducks, the favicon and the station duck bundle come from `tools/make_duck.py`. |
| Station | The pixel station scene, first built as a separate local project and copied in on 2026-12-12 |
| Minifier | [esbuild](https://esbuild.github.io/) at build time only; the page ships no library |
| Colours | The chart palette of [house-style](https://github.com/finerbrighterlighter/house-style) |
| Fonts | [Atkinson Hyperlegible Next](https://github.com/googlefonts/atkinson-hyperlegible-next) and [Atkinson Hyperlegible Mono](https://github.com/googlefonts/atkinson-hyperlegible-next-mono) by the [Braille Institute](https://www.brailleinstitute.org/freefont/), SIL OFL 1.1 |

## Licence

| Part | Licence |
|---|---|
| Code: `board.py`, `board/`, `gen/`, `station/station.js`, `web/` (code), `tools/`, `ops/`, `tests/` | MIT, see `LICENSE` (scope in `NOTICE`) |
| Artwork: the ducks in `web/` (also in `web/ducks.json`) and `media/`, the mockups and the screenshots | CC BY 4.0, see `LICENSE-ART` |
| Fonts in `web/fonts/` and `mockups/` | SIL OFL 1.1, see the `*-OFL.txt` files next to them |

For the ducks, give credit: "Duck mascot by Htun Teza, CC BY 4.0", with a link to the kit repository.
