# Operations

Settings, deploy, state files and the event log, the job lines and the sealed rule.

## Settings

All host names, paths and the time zone live in `.env`. Git ignores `.env`.

1. Copy `.env.example` to `.env`.
2. Fill in each value. The comments in `.env.example` explain each key.

| Key | Used by |
|---|---|
| `NOW_BOARD_REMOTE`, `NOW_BOARD_DIR` | `ops/deploy.sh`, the systemd service |
| `NOW_BOARD_FEEDS`, `NOW_BOARD_NOW_JSON`, `NOW_BOARD_PLACE` | `board.py` input paths. `board.py` reads feed ages from `<NOW_BOARD_FEEDS>/status.json` (written by feeds) |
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

## State files and the event log

`board.py` keeps its memory in `$NOW_BOARD_DIR/state/` and its event log in `$NOW_BOARD_DIR/logs/`. Caddy does not serve these folders. When a file is lost, the next run starts it again.

| Path | Content | Retention | Size bound | Backup |
|---|---|---|---|---|
| `state/history.json` | One entry per run: late lines and all lines. It gives `on_time_7d`. | 7 days | about 10 000 entries | yes |
| `state/wx_history.json` | One weather sample per minute and the wet, snow and frost amounts. It gives `surface`. | 24 hours | about 1 440 samples | yes |
| `logs/events.jsonl` | One JSON line per new fact, for the day replay. See the table below. | 25 hours | 10 000 lines (about 1 MB); a normal day has about 3 000 | no: the backup skips every `logs/` folder |

`--events` sets another path for the log. The log is replay data only, so a loss is safe.

Each line has `t` (UTC ISO time of the fact), `kind` and `id`. The lines are in write order. Sort them by `t` before use.

| `kind` | Fact | `id` | Other keys |
|---|---|---|---|
| `cargo` | A collector stop dropped new data in the Yard (platform Y). | stop id | `line`, `name`, `platform`, `sealed` |
| `arrival` | A train reached Central (platform C). This is the same entry as in board.json `arrivals`. | line id | `name` (the furthest stop), `platform`, `stops`, `sealed` |
| `state` | A line or fib changed state. | line id or `fib` | `state` |
| `pax` | The passenger count of a public file changed (platform 1, the site). | file name | `platform`, `n` |
| `wx` | The weather that the station shows changed. The rules are the same as `wxUpdate()` in `station/station.js`. | `central` | `cond`, `temp` (°C, whole), `wind` (m/s, whole), `band` (air), `wet`, `snow`, `frost` (0 to 1, step 0.1) |

Examples:

```
{"t":"2026-12-19T08:40:12Z","kind":"arrival","id":"F","name":"WAQI","platform":"C","stops":3}
{"t":"2026-12-19T08:41:00Z","kind":"wx","id":"central","cond":"rain","temp":29,"wind":3,"band":"moderate","wet":0.6,"snow":0.0,"frost":0.0}
```

Rules for `logs/events.jsonl`:

1. A run adds a `cargo` or `arrival` line only when its time is newer than the last line with the same `kind` and `id`.
2. A run adds a `state`, `pax` or `wx` line only when the value is different from the last line with the same `kind` and `id`.
3. A sealed stop shows its wagon code name only, as on the board.
4. The log keeps 25 hours. For each `state`, `pax` and `wx` fact, it also keeps the last line before the window. Thus a replay at any minute knows the weather and the line states.
5. A run appends its new lines. In three cases it writes the full file again with a temp file and a rename: a line is more than 1 hour past the cut, the file has more than 10 000 lines, or a line is corrupt.
6. A run skips a corrupt line. The full write in the same run drops it.
7. A failure gives the warning `events failed` and the run continues. board.json is still written.

`state/wx_history.json` and the `wx` lines do not hold the same facts. `wx_history.json` holds the raw samples that `board/surface.py` adds up into the ground amounts. The `wx` lines hold the weather that the station shows, which includes the result of that sum.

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
