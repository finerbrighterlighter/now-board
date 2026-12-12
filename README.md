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
The front page is the station itself: an animated isometric scene where trains bring data in and duck porters carry each parcel to the platform of the reader that uses it.
For the details, the departures panel opens the departure hall: the board, the platform lamps and the network map. Everything updates from the same `board.json`.

**See it live: [now.htunteza.com](https://now.htunteza.com/)**. The raw data is at [now.htunteza.com/board.json](https://now.htunteza.com/board.json).

<p align="center">
  <img src="media/station-desktop.jpg" width="72%" alt="The pixel station on a desktop at night: the station building, the platforms with duck porters, the Yard trains, the weather box and the departures panel">
  <img src="media/station-phone.jpg" width="22%" alt="The pixel station on a phone: the scene, the weather box and the departures pill with the way into the departure hall">
</p>

<p align="center">
  <img src="media/hero-desktop.jpg" width="72%" alt="The departure hall on a desktop: flip clock, departures board and platforms">
  <img src="media/hero-phone.jpg" width="22%" alt="The departure hall on a phone: status first, next trains below">
</p>

The page is public, but some cargo is not. A stop that carries the owner's own data is sealed.
The map shows its name and age, never a value. See [The sealed rule](#the-sealed-rule).

## How to read the board

The board hangs at Central, a through station. A train collects cargo at the stops, arrives at Central, and leaves Central for the platforms in the same run.

```mermaid
flowchart LR
  S["stops<br/>data sources"] -- "collectors drop wagons" --> Y["Feeds Yard<br/>hub"]
  Y -- "Feeds train<br/>every 10 min" --> C["Central<br/>now.json"]
  C -. "site reads Central" .-> P1["platform 1<br/>site"]
  Y -. "read the yard directly" .-> P2["platform 2A<br/>Glance"]
  Y -.-> P3["platform 3<br/>ink"]
```

### The model: five levels

Each part of the board belongs to one level. A "line" is not a level: it is the path that one stop's data takes up the levels.

```
L5  PLATFORM  a reader polls a hub              site reads Central · Glance and ink read the Yard
L4  TRAIN     a scheduled move into Central     a timer or a cron; one run is one train
L3  HUB       a place where data rests          Yard · Central · fib · Home
L2  LOADING   how a stop's data enters a hub    collector · direct · job
L1  STOP      a data source                     refresh clock, sealed or public
```

| Loading (L2) | What it is | Lines |
|---|---|---|
| Collector | A cron writes the data into a hub on its own clock. The data waits there for a train or a reader. | Feeds, Private services |
| Direct | The train fetches the data itself when it leaves. Loading and the train are one event. | Watching and reading, Now playing, Papers, Code, Public holidays, Where I am |
| Job | A cron job does work and reports its status to a hub. The data goes elsewhere or stays home. | Laptop jobs, Home-only jobs |

| Line | L2 loading | L3 hub | L4 train | L5 readers |
|---|---|---|---|---|
| Feeds | collector, 8 stops | Yard | Yard to Central, every 10 min | site via Central; Glance and ink via the Yard |
| Watching and reading | direct, 7 stops | Central | stops to Central, every hour | site |
| Now playing, Public holidays | direct, 1 stop | Central | stop to Central, every 5 min and daily | site |
| Where I am | direct, 1 stop | Central | none of its own: now.py updates it on its other runs | site |
| Papers, Code | direct, 1 stop | Central (same folder as now.json) | stop to Central, cron every 6 h | site, Glance; Papers also ink |
| Northern lights | collector, 1 stop (NOAA SWPC) | Yard | Yard to Central, every 15 min | site via Central; Glance via the Yard |
| Private services | collector, 10 stops | Yard | none | Glance and ink via the Yard; work.json via Central |
| Laptop jobs | job, 7 stops | fib | none (fib pushes its status) | none |
| Home-only jobs | job, 3 stops | Home | none | none |

Rules that follow from the levels:

1. A departure exists only where an L4 train exists. Where I am, Private services, Laptop jobs and Home-only jobs have none, so they sit under "Other services".
2. Wagon lights show L2 cargo that waits between trains. Only a collector line with an L4 train has them: Feeds.
3. A platform lamp is an L5 fact: the platform reads the hub where the line's cargo rests.
4. Stop order is an L1 fact: the refresh clock decides the order on every line.

On the map, a solid line is a loading route or a train (L2 to L4). A thin grey dashed line is a reader that polls a hub (L5): "site reads Central". Glance and ink read the Yard; their platform boxes and the Yard note say so. `network.json` holds the model: `loading` on each stop, `train` on each line that moves data into Central, and `reads` for the read links. The code derives the departure rows, the wagons, the arrivals and the row remarks from these fields.

### Terms

| Term | Level | What it means here | Where it shows |
|---|---|---|---|
| Line | L2–L4 | The path that the data of its stops takes: loading, hub and train. Each line has one colour | Coloured line on the map, one row on the board |
| Stop | L1 | One data source on a line, such as Open-Meteo or YNAB | Mark and row on the map, row in the line list |
| Transfer | L1 | A stop where a branch joins, such as Reading Junction | Ring mark on the map |
| Station | L3 | Central only: the place where the board hangs | Page header |
| Hub | L3 | A place where lines meet and cargo rests: Feeds Yard, Central, fib | Boxes on the map |
| Terminus | L5 | A reader at the end of the network: site, Glance or ink. Each one has a departure platform | Platform tiles 1, 2A, 2B |
| Departure platform | L5 | Where a reader's shuttle leaves: 1 htunteza.com; 2 for Glance (2A) and ink (2B), which share one platform in the station | Lamps, platform tiles, the station's departures panel and shuttles |
| Arrival platform | L3 | Where cargo comes into the station: C (Central) for line trains, Y (Yard) for collector drops | Station hall signs C and Y; "Arrivals · platform C"; the Y badge before the wagon lights |
| Train | L4 | One run of a line. On a timer or cron line, one firing. On another line, one interval of its most frequent stop. fib jobs are one train per push from fib | Board row, map train |
| Cargo | L2 | Data that a stop hands to a train. Only data newer than the last train is cargo | Wagon lights, arrivals |
| Wagon | L2 | The part of a train that holds the cargo of one stop. A sealed wagon has a code name, such as LEDGER | Wagon lights on the Feeds row, freight train on the map |
| Calling at | L2 | A train calls at a stop only when it loads new cargo there. It passes a stop with old data | Arrivals: "4 stops" |
| From | L2 | The furthest stop with new cargo: the place where the train starts | Feeds row: "4/8 new · from WAQI"; arrivals: the name of the row |
| Departure | L4 | A train about to leave Central for its platforms | Departures board |
| Arrival | L4 | A train that reached Central with cargo. Cargo that stays in the Yard, at fib or at home never arrives | Arrivals list |
| Platform lamp | L5 | Lit when that terminus reads the cargo of the line | Lamps 1, 2A and 2B on each row |
| Read link | L5 | A reader that polls a hub. Nothing runs on it | Grey dashed line: "site reads Central" |
| Buffer stop | L3 | The end of line Y, where the data stays home | Bar at the end of line Y |
| Sealed | L1 | Cargo of the owner's own data: the board shows the name and the time only | Hatched mark, hatched row |
| Freight train | L2 | The sealed cargo of line J, parked in the yard. It has no L4 run | Parked train with a code name on the map |
| Passengers | L5 | Requests for the public files today | "Passengers today" card |
| Bots blocked | L5 | Requests that Cloudflare stopped this week | "Bots blocked" card |

Three rules follow for the stops and the wagons:

1. On each line, the most frequent stop sits next to the hub, and the least frequent stop is the furthest. A test checks this order.
2. Only the Feeds and Northern lights trains have wagon lights. Their collectors drop cargo in the yard on their own schedules, so a train often leaves with some old data. Every other train fetches its own data when it leaves, so it is always full.
3. The left wagons light most often, because the frequent stops sit nearest the hub. Each collector runs on its own clock, so the lights do not always fill in order. The furthest lit wagon names the stop the train starts from.

Remarks on the board: `BOARDING` (leaves in under a minute), `DEPARTED` (left in the last minute), `ON TIME`, `DELAYED` (the line is late), `TOMORROW`, `CLOSED`, `MAINTENANCE`, `NO DATA`. Other services say how their cargo moved: "arrived" (Where I am reaches Central), "loaded" (Private services and Home-only jobs stay in a hub) and "pushed" (Laptop jobs report from fib).

## How it works

```mermaid
flowchart LR
  F["feeds folder<br/>cron collectors"] --> B["board.py<br/>every minute"]
  T["systemd timers<br/>cron_watch status"] --> B
  N["network.json<br/>lines and stations"] --> B
  B --> J["www/board.json"]
  J --> ST["station (front page)<br/>station.js polls every 20 s"]
  J --> P["departure hall<br/>app.js polls every 30 s"]
  ST -. "Departure hall" .-> P
  G["gen/gen_map.py"] --> P
  G --> ST
  N --> G
```

| Part | What it does |
|---|---|
| `network.json` | The map model: lines, stations, hubs, termini and links |
| `board.py` | Reads the feed ages, timers, cron status and visitor count, then writes `board.json` |
| `gen/gen_map.py` | Draws the network map (SVG), writes the hall `web/hall.html` and the station page `web/index.html` from their templates, and minifies `station/station.js` into `web/station.js` |
| `station/` | The station source: `station.js` (Canvas2D, no libraries) and `ducks.json` (the kit ducks it uses) |
| `web/` | The two pages: plain HTML, CSS and JavaScript, with subset fonts, inlined status ducks and the station duck bundle |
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

The runtime uses only the Python standard library. The generator minifies the station script with esbuild through `npx` (Node from nvm). Use `--no-js` to skip that step when `station/station.js` did not change.
Open `web/` through a local web server (for example `python3 -m http.server -d web`) with a `board.json` and a `now.json` beside the pages.

## Layout

```text
network.json          map model: lines, stations, hubs, termini, links
board.py              CLI: reads the remote state, writes www/board.json (timer, every minute)
board/
├── model.py          loads and checks network.json
├── sources.py        readers: feed ages, timers, cron, place, passengers
├── build.py          builds board.json (build_board is pure; read_inputs does the I/O)
└── surface.py        wet, snow and frost on the station ground, from 24 h of weather (state/wx_history.json)
gen/gen_map.py        writes web/map-wide.svg, web/strip.html, web/hall.html, web/station.js, web/index.html
station/              station.js (the source; web/station.js is its minified build), ducks.json (the ducks it uses)
stamps/               duck-mascot.json: the stamp/1 lock of the duck kit
web/                  station.tmpl.html -> index.html, hall.tmpl.html -> hall.html, station.js, ducks.json,
                      app.js, app.css, duck.svg, ducks/ (status ducks), fonts/
ops/                  deploy.sh, now-board.service.in, now-board.timer
tools/                weight.py (page budgets), subset_fonts.sh, make_duck.py, sync_ducks.py, stamp.py, STAMP.md
tests/                pytest tests and node tests (logic.test.mjs)
docs/                 design spec and design evaluation
mockups/              visual mockups (v2/A4 is the live design)
media/                README images
.env.example          settings template (copy to .env, which git ignores)
```

## The station (front page)

The station is a living isometric scene of Central. It reads live data and simulates nothing.
It began as the separate project `pixel_station` (LAN only); its files were copied here on 2026-12-12.

| Data | In the scene |
|---|---|
| `board.json` arrivals | A train of the line arrives at Central, unloads, then stays on a siding for part of its line's interval |
| `board.json` collector drops | The Yard goods train, one wagon per drop |
| `board.json` output writes | The reader shuttles leave: 1 htunteza.com, 2 Glance, 3 ink |
| A slot's newest cargo | The porter on the slot tile: new or old cargo. Sealed cargo waits behind the grille |
| `now.json` weather, air, place | Sky, sun, light, clouds, rain, snow, fog and haze, the city on the water tower, the weather box |
| `board.json` surface | Wet, snowy and frosty ground. `board/surface.py` keeps 24 h of weather on the server |
| `now.json` aurora, holidays | Aurora curtains (far north only), bunting on a holiday |
| `board.json` passengers_today, bots_week | Visitors on the plaza and at the coffee truck; crows on the Yard gantry |
| `board.json` line states, `fib` | The station master: on time, delayed or maintenance |

The header is the hall's header in a compact size: station name, status duck and flip clock.
The zoom buttons (+, −, Fit) stand in a small column at the top right of the scene. A tap on a duck, a tile, a train or the sky opens a ticket card.
Every card and label goes through `safe()` in `station.js` before it reaches the page: it keeps only a few text tags and only `class` and `style`, so a preview parameter or a song title cannot inject markup.

### On phones

iOS Safari 26 draws its status bar and a floating tab bar over the page, and clips page content above the tab bar.

| Part | How the page handles it |
|---|---|
| Status bar | The header is fixed at the top edge and pads for the status bar, so Safari tints the status bar navy |
| Scene | The canvas covers the whole screen from the top edge (`100lvh`); the header lies on top |
| Under the tab bar | The page background takes the scene's bottom colour (`PS.edge()` in `station.js`, every 2 s), so the tabs show the ground colour |
| Rain | On touch screens the rain fades out over its last 90 px, so it does not stop at a hard line |
| Panels | They keep clear of the safe areas; on touch screens they have no drop shadow |

Safari samples its bar colours once, so each colour change replaces the `theme-color` node to make it sample again. `html` and `body` never get `overflow:hidden`, which stops the sampling.

### The way into the departure hall

The departures panel (bottom right; a pill on a phone) ends with the link "Departure hall".
The hall opens out of the panel and fills the screen under the header. It is `hall.html?embed` in a frame, which hides its own header.
While the hall is open, the header shows a "Station" button, the scene stops drawing, and the parts behind the hall are inert.

| Action | Result |
|---|---|
| Tap "Departure hall" | The hall grows out of the panel. The address gets `#board` |
| Tap "Station" in the header, press Escape, or go back | The hall shrinks back into the panel. The frame unloads, so its poll stops |
| Open `now.htunteza.com/#board` (or the old `#map`, `#departures`, `#platforms`) | The page opens with the hall |
| Reduced motion | The hall opens and closes without the animation |

After the scene is up and the browser is idle, the page prefetches `hall.html`, `app.js` and `app.css`, so the hall opens at once.

### Preview options

| Option | Effect |
|---|---|
| `?hour=21` | The sky and light for that local hour |
| `?cond=snow` | A weather state: clear, partly, cloudy, fog, rain, sleet, snow, storm |
| `?t=-5`, `?wind=8`, `?aqi=180` | Temperature, wind speed, air quality |
| `?wet=1`, `?snow=1`, `?frost=1` | Ground amounts, 0 to 1 |
| `?lat=63.4&lon=10.4&zone=Europe/Oslo&city=…` | A different place |
| `?aurora=6`, `?holiday=Name`, `?visitors=6`, `?reduced` | Aurora, bunting, visitors, reduced motion |

### Weight

| View | Files | gzip | Budget |
|---|---|---|---|
| Station (first visit) | `index.html`, `station.js`, `ducks.json`, `duck.svg` | about 71 KB | 75 KB |
| Hall (fetched when idle) | `hall.html`, `app.js`, `app.css`, `map-wide.svg` | about 34 KB | 60 KB |
| Fonts (shared) | `fonts/*.woff2` | 34 KB | 35 KB |

Two steps keep the station small. esbuild minifies `station.js` (58 KB to 44 KB gzip). `tools/sync_ducks.py` trims the 31 kit ducks (no shadow, half size, full square box) into one bundle (28 KB in 31 files to 17 KB in one file).

### Ducks and the stamp

The station ducks come from the duck mascot kit (`~/Sandbox/duck_mascot/out/svg/`). The project follows the `stamp/1` format (`tools/STAMP.md`), so a resync is easy when the kit replaces a duck.

| File | Purpose |
|---|---|
| `station/ducks.json` | The kit variants the station uses, the trim size `k`, and where the kit stamp and SVGs are |
| `web/ducks.json` | The bundle: name to trimmed SVG text |
| `stamps/duck-mascot.json` | The lock: the kit stamp at the last sync, plus `synced: {from, at}` |
| `tools/stamp.py`, `tools/STAMP.md` | The stamp/1 tool. Keep the copies identical to the other repos |
| `tools/sync_ducks.py` | `check` and `sync` for the used ducks only |

1. Check: `python3 tools/sync_ducks.py check`. It says "behind" only when a used duck changed in the kit, or the bundle differs from the trimmed kit file.
2. Resync: `python3 tools/sync_ducks.py sync`. It writes the bundle and the lock.
3. Run `python3 gen/gen_map.py`. `web/station.js` holds the hash of the bundle, so the browser fetches the new ducks.
4. To use another kit variant, add its name to `station/ducks.json`, then run steps 2 and 3.

## The departure hall (hall.html)

The live design is mockup `mockups/v2/A4` (the departure hall). One DOM serves the desktop and the phone (switch at 760 px).

| Part | Content |
|---|---|
| Header | Station name, status duck, flip clock |
| Departures board | One row per timer or cron line: time, line, train name, platform lamps, remark |
| Other services | Lines with no fixed time (P, J, W, Y) |
| Platforms 1, 2A, 2B | Site, Glance, ink. Each shows its next train |
| Stat cards | Passengers, bots, on-time share, lines running |
| Network map | Framed wall map with the train-spotter duck |

- Each line has the label fields `display` (plain name), `caption` (short text) and `board` (board name, 16 characters or fewer). A public stop can have a `subtitle`.
- `Network.readers(line_id)` returns the platforms (1 site, 2 Glance, 3 ink) that read a line. The pages show them as 1, 2A and 2B (`PLATFORM_CODE`) and light the lamps from them.
- Four status ducks (`on-time`, `delayed`, `maintenance`, `departed`) show one at a time. The train-spotter duck stands on the map frame. Each duck file is 6000 bytes or less.
- The Caddy allowlist has no `/ducks/*` path. `gen/gen_map.py` therefore inlines each status duck: a data URI in `hall.html`, plain inline SVG in `index.html`.
- The page polls `board.json` every 30 s. The remark, the status duck and the information line follow the data and the clock.

## Test

1. Run `python -m pytest -q` from the repository root.
2. Run `node --test tests/logic.test.mjs` for the page logic.
3. After a change to `network.json`, a template, `app.*` or `station/station.js`, run `python3 gen/gen_map.py` and commit the outputs.
4. Run `python3 tools/weight.py web/` to check the budgets of both views.
5. Run `python3 tools/sync_ducks.py check` to see whether the duck kit moved.
6. `tests/test_browser.py` serves `web/` and runs `tests/browser_smoke.mjs` in headless Chromium: it opens and closes the hall in every way, checks history, focus and inert, and tries markup injection through `?city=` and `?holiday=`. It skips where Node or Chromium is missing.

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

On the remote, a Caddy container serves `www/` read-only. The Caddy config lives in the duck_station repo. Its allowlist serves `/` (the station), `/hall.html`, `/board.json`, `/station.js`, `/ducks.json`, `/app.js`, `/app.css`, `/map-wide.svg`, `/duck.svg` and `/fonts/*`. A new file in `web/` needs a line there.

## Jobs, lines W and Y, and the laptop push

A stop can bind to a cron_watch job. Its keys are `"job"` (the cron_watch name) and `"host"` (`"fib"` or `"oslo"`).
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

A stop is sealed when its data is the owner's own data. The map shows its name and age only.
It never shows a value. A sealed station in `network.json` must have a `wagon` code name.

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
