# Plan: now.htunteza.com on the Cloudflare edge (draft, 2026-12-19)

Status: plan only. Nothing is built. The owner gives the go for each step.

## What exists today

```
weather API → feeds collector (oslo) ──► feeds files on oslo ◄── Glance reads them on oslo (private)
                                              │
                                        now.py writes now.json (the public subset)
                                              │
            Caddy on oslo (duck_station ops/oslo-now) serves now.htunteza.com:
              /now.json /openalex.json /github.json   (htunteza.com tiles; CORS for htunteza.com)
              /board.json                             (board.py, every 60 s at :30)
              / hall.html station.js ducks.json app.* fonts/*   (this project's pages)
                                              │
            Cloudflare proxy in front (cache: board.json max-age 15, "cf-cache HIT";
            transform rule "now: CORS" fixes the CORS header after the cache)
                                              │
                    htunteza.com browsers ─┘   └─ station and hall browsers (poll every 30 s)
```

The feeds on oslo are the one source. now.htunteza.com is only the public door. Glance does not use it.

## Goal

1. When oslo is down, the station and the hall still load and show the offline easter egg ("Camera lost") instead of an error page.
2. The pages leave oslo. Each change removes what it replaces, so no dead code stays.

## Two designs

| | Edge cache (pull), PICK | Push to R2 |
|---|---|---|
| Who moves data | the Worker asks oslo, as the proxy does today | oslo sends files to the Worker |
| Copies | one, on oslo; Cloudflare keeps a cache | one on oslo + one in R2 |
| New secret | none | `PUSH_SECRET` |
| New code | Worker, about 40 lines | Worker about 60 lines + push.py about 30 lines |
| Caddy on oslo | stays, only for the 5 JSON files | removed |
| oslo down | the Worker serves the last good copy, marked offline | R2 keeps the last copy |
| oslo open to the web | yes, as today | no |

Why Edge cache: no second store and no second write path (the feeds stay the one source), no secret, the least new code. The owner's "no Caddy fallback" means no second path for the pages; Caddy stays as the origin of the data files only.

## Step 0: feeds status.json (decided 2026-12-19, owner: "Go opinionated")

The owner's idea: the feeds folder keeps one live status file. Every project reads it; now.htunteza.com publishes it.

Today feed freshness is computed twice: `feeds/checks/live_check.py` (manual) and `now_board/board/sources.py` (`feed_age`, `registry_limits`, `job_status`). Step 0 makes feeds the one owner.

```
feeds/registry.json   static: files, owner, max_age_h, state, readers   (readers replaces the glance flag)
feeds/status.py       one function: file status per source (live_check.py imports it)
feeds/status.json     written by status.py every minute at :20 (board.py runs at :30)
        ├─ live_check.py, Glance: read it
        ├─ now_board board.py: reads it for feed ages and job counts → board.json
        └─ now.htunteza.com/status.json: public (Caddy @now list, then the Worker)
```

### Format (version 1)

```json
{
  "v": 1,
  "built_at": "2026-12-19T09:20:00Z",
  "sources": {
    "aurora": { "state": "fresh", "age_s": 412, "max_age_s": 3600,
                "updated_at": "2026-12-19T09:13:08Z", "readers": ["glance", "now_board"] }
  },
  "jobs": { "oslo": { "ok": 41, "fail": 0, "at": "..." }, "fib": { "ok": 12, "fail": 0, "at": "..." } }
}
```

- `state`: fresh (age ≤ max), old (age > max), missing (no file), bad (file does not parse). A source with several files takes its worst file.
- Public by design: names, times and states only. No file paths, no URLs, no values, no hostnames. The writer has a field allow-list; a feeds test fails on any other key.
- `readers` comes from registry.json (glance, ink, site, now_board). It is the "advertised" list of who uses each feed.

### Decisions

| Question | Decision | Why |
|---|---|---|
| Replace board.json? | No. board.json keeps the station facts (line map, timetable, passengers, weather, ticker). | Moving the board logic into the browser grows the page. |
| Who owns the format? | feeds. now_board has a contract test on a fixture copy. | A feeds change cannot break the board without a failing test. |
| `glance` flag | Replaced by `readers` in the same change. | Remove what it replaces. |
| Timer | oslo cron, every minute at :20. Failure: the file keeps its old `built_at`; the board shows its age. | Ten seconds before board.py reads it. |
| Glance and ink network checks | Stay manual in live_check.py. | They are slow and need local services. |

### Removes

| Where | What | Size |
|---|---|---|
| now_board `board/sources.py` | `feed_age`, `registry_limits`, `job_status` (and their tests move to feeds) | about 60 lines |
| feeds `checks/live_check.py` | its own file-age code (imports status.py) | about 30 lines |
| feeds `registry.json` | the `glance` flag | 19 entries |

Adds: feeds `status.py` about 80 lines plus tests; a cron line; a Caddy path; a health check on `built_at`. Honest net: about +20 lines in total, but one freshness rule instead of two, and a public status that other projects can use.

## Edge cache design

```
browser ──► Worker (now.htunteza.com/*)
              ├─ pages: static assets in the Worker (deployed from fib with `cf`, the existing login)
              └─ /board.json /status.json /now.json /openalex.json /github.json
                    fetch from oslo Caddy (timeout 4 s)
                    ok  → store a copy in the Cache API (last good), return it
                    err → return the last good copy, header X-Origin: offline
```

Keys: none new. `cf` on fib deploys the Worker. oslo gets no Cloudflare credential.

## Offline rule (one rule: `NB.age()` in the shared header script)

board.json is built every 60 s; browsers poll every 30 s. Only board.json shows that oslo is alive (the other files have slower timers).

| Board age | Missed builds | State | Station | Hall |
|---|---|---|---|---|
| < 3 min | 0 to 2 | live | live | live |
| 3 to 10 min | 3 to 9 | old | red header "Board N min old" (today) | same |
| > 10 min, or 503 `{"offline":true}`, or no board 10 min after the first failed fetch | 10+ | offline | Camera lost (mockup `mockups/offline-2026-12-19/camera-lost-*`) | flaps OFFLINE, tiles "No signal from the station" |

10 min lets an oslo reboot (2 to 5 min) pass without the easter egg. The red header, the tab title and the offline screen read the same state; there is no second timer.

## Dead code guard

1. Each step removes what it replaces (list below), in the same commit set.
2. Coverage report: run the fixed-time scenarios in Chrome with JS coverage; list the functions that never run; the test fails when the unused bytes grow. Rare paths (offline, night, aurora, snow) are on an allow list. Built first, as a baseline. About 2 h.
3. One age rule (above).

## Steps

| # | Step | Removes | Needs |
|---|---|---|---|
| 0 | feeds status.json (above); board.py reads it | `sources.py` freshness readers, live_check file-age code, registry `glance` flag | go |
| 1 | Coverage report and baseline | (finds dead code today) | go |
| 2 | Worker on a preview host (now-edge.htunteza.com): pages + the 5 JSON files from oslo, CORS for htunteza.com origins | — | done 2026-12-19 (`cf/README.md`) |
| 3 | Offline layer (Camera lost, hall OFFLINE) on `NB.age()` | the separate "board old" code paths | done 2026-12-19 (`docs/pages.md` "The board age: one rule") |
| 4 | Check: htunteza.com tiles read now.json through the preview (CORS), station and hall, stop oslo Caddy for 12 min on the preview to see Camera lost | — | — |
| 5 | Move the route now.htunteza.com/* to the Worker (a route, not a custom domain: `cf/README.md`) | the transform rule "now: CORS" | owner's go (duck_station: owner merges) |
| 6 | Caddy serves the 5 JSON files only | the page handlers in the Caddyfile, `ops/deploy.sh` rsync, oslo `~/Sandbox/now_board/www` (with the unused `house-style/`) | owner's word for the oslo file removal |

Rollback for 5: remove the Worker route; the proxy goes back to Caddy (step 6 not done yet).

## Same-session tasks (new or changed service)

- Backup: nothing new (no new store).
- Health check: oslo cron checks board age through the Worker.
- Glance tile: board age.
- Wiki: `Oslo/Now_Board.md`, `Oslo/Scripts.md`, the duck_station page for now.htunteza.com.

## Costs

Workers free plan: 100,000 requests a day. One open tab polls 2 files every 30 s: about 5,800 requests a day. The 15 s edge cache does not count Worker requests, so many open tabs need the paid plan (USD 5 a month). Check the real visitor count first.

## Answered (2026-12-19)

1. Offline look: Camera lost.
2. Offline after 10 min: yes (see the table).
3. Caddy as a fallback for the pages: no.

## Step 4 result (2026-12-19)

The preview Worker serves the same bytes as now.htunteza.com for the pages and board.json. CORS answers only the three site origins; POST gives 405; templates give 404. The offline test Worker (origin `offline.invalid`): the hall got a 503 and showed OFFLINE at once; the station got the last good board (`x-origin: offline`) and switched to Camera lost when that copy passed 10 min. 0 page errors. The test Worker is deleted.

Next: step 5 (route now.htunteza.com/* to the Worker) and the duck_station branch `now-status-json` wait for the owner.

## Step 5 result (2026-12-19)

Done. The route now.htunteza.com/* runs the Worker. `/index.html` gives 200 (only the Worker serves it). Pages are the same bytes as the build; board.json, now.json, openalex.json and github.json give 200; CORS answers only the three site origins. htunteza.com, the station and the hall load with 0 errors. `ops/deploy.sh` deploys the Worker after the oslo rsync.

Not done yet: the transform rules "now: CORS allow" and "now: CORS strip" stay. With them the headers are correct today. They are created by duck_station `ops/oslo-now/expose_now.py`, so the removal goes with step 6 on a duck_station branch (the owner merges). `/status.json` gives 404 until the owner merges branch `now-status-json`.

## Step 6 result (2026-12-20)

Done on the owner's word ("Go with the rest").

| Part | Result |
|---|---|
| Edge CORS rules | "now: CORS allow" and "now: CORS strip" are removed from the zone. Backup: `~/Sandbox/cloudflare/backup/manual/headers-before-now-cors-removal-2026-12-20.json`. The headers are the same after the removal: the 3 site origins get their origin back, other origins get none, `Vary: Origin`. |
| oslo www | Only `board.json` stays. Backup: oslo `~/Sandbox/logs/now_board-www-before-edge-2026-12-20.tar.gz` (580 KB of pages, fonts, ducks and the unused `house-style/`). |
| `ops/deploy.sh` | No page rsync. It ships board.py and the timer, then deploys the Worker. |
| Caddyfile | duck_station branch `now-status-json`, commit `3e7147f`: no page handlers, no CORS lines; `expose_now.py` removes the CORS rules if they come back. Waits for the owner's merge. Until then the old handlers on oslo answer nothing that the Worker does not already serve. |

Rollback: `cf/README.md`, "Rollback (after step 6)".
