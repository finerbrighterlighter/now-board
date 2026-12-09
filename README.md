# now_board

now_board draws a live metro map of the owner's data plumbing. It runs at https://now.htunteza.com/.
Each line is a data feed. Each station is a source. Each train is a timer run or a cron run.

## Layout

```text
network.json          map model: lines, stations, hubs, termini, links
board.py              CLI: reads oslo state, writes www/board.json (timer, every minute)
board/
├── model.py          loads and checks network.json
├── sources.py        readers: feeds ages, timers, cron, place, passengers
└── build.py          builds board.json (build_board is pure; read_inputs does the I/O)
gen/gen_map.py        writes web/map-wide.svg, web/strip.html, web/index.html
web/                  the page: index.tmpl.html, app.js, app.css, duck.svg, ducks/, fonts/
ops/                  deploy.sh, now-board.service.in, now-board.timer
.env.example          settings template (copy to .env, which git ignores)
tools/                weight.py (page budget), subset_fonts.sh, make_duck.py
tests/                pytest tests
docs/specs/           design spec
mockups/              visual mockups (v2/A4, the departure hall, is the live design)
```

All runtime code uses the Python standard library only.

## Page (revision 2, the departure hall)

The page follows mockup A4. One DOM serves the desktop and the phone (switch at 760 px).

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

1. Create the environment once: `~/miniconda3/bin/conda create -y -n now_board python=3.13 pytest`.
2. Run `~/miniconda3/bin/conda run -n now_board python -m pytest -q` from the repo root.
3. After a change to `network.json` or `web/index.tmpl.html`, run `python3 gen/gen_map.py` and commit the outputs.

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

## Jobs, lines W and Y, and the fib push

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
