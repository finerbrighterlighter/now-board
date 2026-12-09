# now_board: the data railway at now.htunteza.com

Status: draft for owner approval. Date: 2026-12-08.

## 1. Intent

The owner wants a fun, not-serious public page at `now.htunteza.com/`.
The page shows the live data plumbing behind htunteza.com as a metro map.
A visitor sees what came in, how long ago, what went out, and when the next run leaves.
The page is for observation and delight. It is not an ops tool.

Today `now.htunteza.com` serves only `/now.json`, `/openalex.json` and `/github.json`. The root returns 404.

## 2. Goals, non-goals, anti-goals

| Kind | Item |
|---|---|
| Goal | One public page that is a live board and a wiring diagram at the same time. |
| Goal | Every station shows its age and a state colour. Every line shows its schedule. |
| Goal | The map is true to the real wiring on oslo (section 5). |
| Goal | The page works with fib powered off. |
| Goal | Phone (iPhone) gets its own portrait layout. |
| Goal | House style colours only (section 8). |
| Non-goal | Alerts, notifications, or a replacement for cron_watch. |
| Non-goal | Controls (no buttons that start runs). |
| Non-goal | History charts beyond the 7-day on-time figure. |
| Anti-goal | Any private value on the public page. Private feeds show a code name and an age only. |
| Anti-goal | A page that is busy instead of fun. When in doubt, remove. |
| Anti-goal | A second always-on public process on oslo. |

## 3. Constraints

- Runtime lives on oslo only. fib holds the source and deploys.
- No new always-on service. One systemd user timer runs a short job.
- The page is static files served by the existing Caddy container `duck-now`.
- Page weight: about 60 KB without fonts. Fonts: about 30 KB on a first visit (Latin subset, the weights in use). The fonts are self-hosted on `now.htunteza.com`, because a visitor may never have loaded htunteza.com.
- Thread pools and memory: the job is tiny; no special caps.
- Doc style: ASD-STE100 for all docs in the project.

## 4. Approaches

### 4.1 Data path

| Option | What it is | Trade-off | Decision |
|---|---|---|---|
| A. Job writes `board.json`, static page polls it | A timer job reads feeds, timers, now.json and logs, then writes one small public file | Full in → out story; no new process; 30 s poll feels live | **Chosen** |
| B. Page reads only now.json | No backend work | Shows only the out side; no schedule, no inputs | Rejected |
| C. Live push server | Rows change the moment a feed lands | New public always-on process; data changes every 5 min at best | Rejected |

### 4.2 Look

Five mockups were made (in `mockups/`): A Solari board, B Metro tiles, C flow map, D flow plus split-flap, E data railway.
The owner chose **E, the data railway**, with the split-flap departures board from A below the map.
An independent reviewer judged E. Section 7 includes its accepted fixes.

## 5. The real wiring (verified on oslo, 2026-12-08)

```mermaid
flowchart LR
  subgraph Sources
    S1[public APIs]
    S2[private sources]
  end
  S1 & S2 -->|cron collectors| FY[(Feeds Yard<br/>~/feeds)]
  FY --> NC[Central<br/>now.py, 5 timers]
  L[Koito / Simkl / AniList / CWA / ABS / Unsplash / NOAA / Google Calendar] --> NC
  P[htunteza.com/data/place.json] -->|loop| NC
  W[private work.json] --> NC
  NC -->|now.json| SITE[htunteza.com]
  FY --> GL[Glance]
  FY --> INK[ink]
  OA[OpenAlex] -->|express| SITE
  OA --> FY
  GH[GitHub] -->|express| SITE
  SITE -.->|mirror, when on| FIB[fib depot]
```

| Part | Fact |
|---|---|
| Feeds Yard | `~/feeds/<source>/`, written by cron collectors in `~/feeds/collectors/`. `~/feeds/registry.json` lists every source with `max_age_h` and a `glance` flag. |
| Central | `~/duck_now/now.py`, run by 5 systemd user timers: `htb-now-listening` (5 min), `htb-now-feeds` (10 min), `htb-now-aurora` (15 min), `htb-now-hourly` (1 h), `htb-now-holidays` (daily). It writes `public/now.json`. Each section has `ok`, `fetched_at`, `tried_at`. |
| now.py live sources | listening: Koito, ListenBrainz backup. watching: Simkl. reading: AniList + Calibre-Web + Audiobookshelf merged into one list. photos and photo reach: Unsplash. top artists: Koito. aurora: NOAA SWPC + Open-Meteo. holidays: Google Calendar. place: `htunteza.com/data/place.json`. work: private `work.json`. |
| now.py feed sections | climate, air, fx, f1, mlb, research, bots, place, weather, work (from the Feeds Yard). |
| Express | `openalex_cache.py` writes `~/feeds/openalex/impact.json` and `public/openalex.json`. `github_cache.py` writes `public/github.json` (and `~/feeds/github/`). Both skip now.py. |
| Glance | Reads `~/feeds` directly (bind mounts). Registry `glance: true`: aurora, cloudflare, f1, goatcounter, hosthatch, openalex, research, pocketid, tailscale, usage, youtube, cronwatch. |
| ink | Reads `~/feeds` directly (`~/ink/ink/sources.py`): weather, air, budget, usage, openalex, mlb, nok, cronwatch. |
| Site | htunteza.com reads now.json, openalex.json and github.json from now.htunteza.com. |
| fib depot | fib's `htb-now-mirror` copies now.json when fib is on. |
| Serving | Caddy container `duck-now` (localhost only) → Cloudflare tunnel → Cloudflare. Source of truth: `~/duck_station/ops/oslo-now/`. |

## 6. Architecture of now_board

```text
fib ~/now_board/            source of truth (git), docs, mockups, tests
   │  deploy.sh (rsync)
   ▼
oslo ~/now_board/           board.py + network.yaml + web/ (page source)
oslo ~/.config/now_board/           janet.json (private code names, mode 600)
oslo ~/now_board/state/     history.json (7-day on-time), last board for diff
   │  now-board.timer (every 60 s) runs board.py
   ▼
oslo ~/duck_now/public/     index.html, board.json, app.js, app.css, fonts/
   │  Caddy duck-now
   ▼
now.htunteza.com/  (page polls /board.json every 30 s)
```

| Piece | Role |
|---|---|
| `network.yaml` | The map model: lines, stations, hubs, termini, station positions, who reads what. Public names only. Private stations use their code name as the id. |
| `janet.json` | Private map from the real source key (for example `budget`) to the code name (`LEDGER`). Never served, never committed to a public repo. Copy kept on fib in `~/.config/now_board/`. |
| `board.py` | Reads oslo state, applies `janet.json`, writes `board.json` atomically (mode 644). Python 3, standard library only (same as the collectors). |
| `web/` | `index.html`, `app.js`, `app.css`, the two map SVGs (wide and portrait), subset fonts. `deploy.sh` copies them into `duck_now/public/`. |
| Caddyfile change | In `duck_station/ops/oslo-now/Caddyfile`: serve `/`, `/board.json`, `/app.js`, `/app.css`, `/fonts/*`, `/map-*.svg`. No access log is needed. Deploy with that folder's `deploy.sh`. |

## 7. The map

### 7.1 Network

| Element | Kind | Contents |
|---|---|---|
| Feeds Yard | Hub 1 | `~/feeds`. Feeds line stations arrive here. Lines leave to Central, Glance and ink. |
| Central | Hub 2 | now.py. Name follows Based in (section 7.4). Shows the countdown to the next run. |
| F Feeds | Line, 10 min | Open-Meteo, MET Norway, WAQI, ER-API, MLB, Jolpica F1, arXiv · medRxiv · PubMed, Cloudflare. |
| L Listening | Line, 5 min | Koito (ListenBrainz backup). |
| H Hourly | Line, 1 h | Simkl, Reading Jct (branches AniList, Calibre, ABS), Unsplash (photos, photo reach), Koito (top artists). |
| A Aurora | Line, 15 min | NOAA SWPC (+ Open-Meteo cloud). |
| D Holiday | Line, daily | Google Calendar. A short stub on Central. |
| P Loop | Line | htunteza.com → place.json → Central. |
| X1 OpenAlex | Express | OpenAlex → htunteza.com and → Feeds Yard (then Glance, ink). |
| X2 GitHub | Express | GitHub → htunteza.com. |
| J Janet | Sealed freight line | Real provider stations whose cargo is the owner's own data: YNAB → Actual Jct, Usage dashboard, Pocket ID, Tailscale, HostHatch, cron_watch, GoatCounter, YouTube. All run into the Feeds Yard. work.json runs to Central. Stations show name and age; values never. The wagons carry the code names. |
| Termini | 3 | htunteza.com, Glance, ink. One tile each; lines converge there. |
| fib depot | Depot | Spur from the htunteza.com side. "Open" or "closed for the night". |

Privacy rule (owner, 2026-12-08): a station is private only when its data is the owner's own data. The provider name is public; the cargo is sealed.

| Station (public) | Wagon code name | Feed |
|---|---|---|
| YNAB → Actual Jct | LEDGER | budget (YNAB pull, Actual Budget, feed; `~/actual_budget/run.sh` stages 1 to 3) |
| Usage dashboard | TOKENS | usage |
| Pocket ID | KEYRING | pocketid |
| Tailscale | BURROW | tailscale |
| HostHatch | BOILER | hosthatch |
| cron_watch | NIGHTWATCH | cronwatch |
| GoatCounter | HEADCOUNT | goatcounter |
| YouTube | TELLY | youtube (sealed: it shows which channels the owner follows) |
| work.json | TIMESHEET | private work hours |

A sealed station never gets a `note` in `board.json`. A new registry source that is not in `network.yaml` is sealed by default, gets an automatic wagon name, and `board.py` logs a warning. `janet.json` maps feed keys to wagon names only; it is not a secret.

### 7.2 Map rules

1. Lines are horizontal, vertical or 45° only, with rounded corners.
2. Inputs enter from the left and the top. Outputs leave to the right. Express lines run along the bottom.
3. Track length follows the number of stops. A one-stop line is a stub next to its hub.
4. A tick marks a stop. A circle marks a true transfer only (Reading Jct, the hubs).
5. Each line has a letter bullet (Tokyo style) and each station a code (F01, H02).
6. No label crosses a line. No line crosses another unless the wiring forces it.
7. The legend explains lines and symbols.

### 7.3 Live state on the map

| State | Rule | Look |
|---|---|---|
| fresh | age ≤ the source's `max_age_h` (registry) or ≤ 2 × the timer interval for now.py sections | solid station, age text |
| stale | age > limit, less than 2 × limit | hollow station, age text |
| late | age ≥ 2 × limit, or `ok: false` in now.json | red station, "DELAYED" tag, ticker announcement |
| sealed | Janet station | hatched station with a lock, real name, age; no value |

Trains: one per timer line. The train position is the fraction of the interval since the last run. It moves with CSS `offset-path` along its line. At the next run it arrives at Central and a new train starts.
Split-flap cells flip when a value changes between two polls.

### 7.4 Central name and clock

The Central hub takes the name of the main station of the Based in city. The clock uses the Based in time zone. There is no second clock.

| Based in | Central name | Zone |
|---|---|---|
| Bangkok | Krung Thep Aphiwat | Asia/Bangkok |
| Trondheim (from 2027-01-19) | Trondheim S | Europe/Oslo |
| Any other city | `<City> Central` | from place.json |

`board.py` reads the current place from `duck_now/cache/place.json` (the now.py cache). The page title and header follow the same name.

### 7.5 Below the map

1. Departures board (split-flap): the 5 timers, next time, status (ON TIME, BOARDING, DELAYED, TOMORROW).
2. Cards: passengers today, fare dodgers (bots) this week, trains on time (7 days), lines running (count of lines not late, out of all lines).
3. Sealed wagons card: wagon code names with ages.
4. Announcement ticker at the top: generated from templates and real state. Example: "The 15:30 Aurora service is delayed due to solar weather."

"Passengers today" = Cloudflare edge requests for `now.htunteza.com/now.json` since local midnight. Tested 2026-12-08 on the Free plan: `httpRequestsAdaptiveGroups` filtered by `clientRequestHTTPHost` returns per-path counts (about 1,250 now.json requests in 24 h). The counts are sampled, so they are approximate. `cloudflare_cache.py` (every 15 min, already holds the read-only token) adds the per-path counts for now.htunteza.com to a new file `~/feeds/cloudflare/now_host.json`; `board.py` never calls Cloudflare. Each output line can show its own passengers (now.json, openalex.json, github.json). Fallback order if this breaks: GoatCounter visits, then origin hits labelled "depot trips".
The fib depot is "open" when `tailscale status --json` on oslo reports the laptop node (`NOW_BOARD_LAPTOP_HOST` in `.env`) online, else "closed for the night".

### 7.6 Phone

At widths ≤ 760 px the page shows a portrait strip map instead of the wide map. It follows the in-carriage line diagram:

1. One vertical card per line: bullet, schedule, stations with ages on the right, reader bullets (site, Glance, ink) next to each station.
2. The Central tile with the countdown.
3. The three termini.
4. The departures board, full width.
5. The Janet terminal.

A "full map" link opens the wide SVG in a frame that scrolls sideways. No fixed bottom bar.

### 7.7 Mascot

One duck: a station-master pose from the duck mascot kit (`/duck` skill), on the Central roof. It says "toot!" when a train leaves. One duck per screen.

## 8. Colour

House style only. Yellow is a fill or rule, never text on a light ground.

| Use | Colour |
|---|---|
| Header, Central, board | Navy `#00205B` |
| htunteza.com terminus, late state | Red `#BA0C2F` |
| now.json trunk | Yellow fill `#FFDC00` with navy outline |
| F Feeds | Ochre `#9F7102` |
| H Hourly | Navy slot `#1D4DA3` |
| L Listening | Brick `#9A2A25` |
| A Aurora | Cyan `#0397BF` |
| D Holiday | Plum `#8E2B6B` |
| P Loop | Orange `#BC5B02`, dashed |
| X1, X2 | Navy `#00205B`, double line and dashed line |
| J Janet | Grey, dotted |
| Glance and ink lines | From the chart slots not used above, or navy with a pattern |

## 9. `board.json` (shape)

```json
{
  "version": 1,
  "generated_at": "2026-12-08T08:41:07Z",
  "central": {"name": "Krung Thep Aphiwat", "zone": "Asia/Bangkok"},
  "lines": [{"id": "F", "every_s": 600, "last_run": "...", "next_run": "...", "state": "fresh"}],
  "stations": [{"id": "F01", "age_s": 480, "state": "fresh", "note": "32° rain"}],
  "sealed": [{"station": "YNAB", "wagon": "LEDGER", "age_s": 240, "state": "fresh"}],
  "outputs": [{"id": "now.json", "bytes": 23371, "age_s": 540, "sections_ok": 18, "sections": 19}],
  "passengers_today": 312,
  "bots_week": 4448,
  "on_time_7d": 0.993,
  "fib": "closed",
  "log": [{"at": "...", "line": "A", "msg": "late, kept last copy"}],
  "ticker": ["..."]
}
```

Rules for `board.json`:

1. Public stations may carry a short `note` taken from now.json only (data that is already public).
2. Sealed entries carry `station`, `wagon`, `age_s` and `state` only.
3. The log holds the last 20 run lines from the `htb-now-*` journal, reduced to time, line and ok or late. Janet lines show the code name only.
4. Size target: under 8 KB.

## 10. Privacy check

| Item | Public? | Why it is acceptable |
|---|---|---|
| Public source names and ages | Yes | Owner decision. |
| Sealed station names, wagon names, ages | Yes | Owner decision. No values. |
| fib open or closed | Yes | Owner accepted (2026-12-08). |
| Based in city | Yes | Already public on htunteza.com. |
| Passengers today | Yes | A Cloudflare request count. No IPs, no agents. |

## 11. Operations

- Deploy: `deploy.sh` on fib rsyncs to oslo, installs the timer, and copies `web/` into `duck_now/public/`.
- Backup (owner rule, same session as the service change): add `~/now_board/state/` and `~/.config/now_board/` to `~/Scripts/oslo_backup.sh` on oslo (source copy in `~/vps/`). Run the step once and confirm `rc=0`. Update wiki `Oslo/Scripts.md`.
- Wiki: add a page for now_board and update the Oslo services page.
- cron_watch: add a check that `board.json` is less than 5 min old.

## 12. Decisions so far (owner, 2026-12-08)

| # | Decision |
|---|---|
| 1 | Public page at `now.htunteza.com/`. |
| 2 | Data path A: `board.json` + static page. |
| 3 | Look E: data railway with split-flap board below. |
| 4 | Private feeds as code names on the Janet line. |
| 5 | Real names for public stations. |
| 6 | Three termini: htunteza.com, Glance, ink. |
| 7 | OpenAlex goes to both the site and Glance. |
| 8 | Live board and wiring diagram together. |
| 9 | More than one hub is fine (Feeds Yard + Central). |
| 10 | Portrait layout on phone. |
| 11 | House style palette; typical metro colours only if needed. |
| 12 | fib state and Based in stay public. |
| 13 | Map generated from `network.yaml` with hand-set positions. |
| 14 | "Late" uses `max_age_h`. |
| 15 | Clock and Central name follow Based in. No second clock. |
| 16 | Poll every 30 s; animated trains. |
| 17 | Page about 60 KB; fonts counted on first visit. |

## 13. Calls made after the builder check (owner can change)

| Question | Call | Reason |
|---|---|---|
| Spec or mockup, where they differ? | The spec wins. The mockup predates the review (Feeds Yard, colours, Central name). | The review changes are owner-approved. |
| Shared files with duck_station | now_board files live in their own folder, `~/now_board/www/` on oslo. The `duck-now` compose file mounts it read-only. The duck_station Caddyfile and compose file get the new routes and the mount; both are changed in `duck_station/ops/oslo-now/` and deployed with its `deploy.sh`. now_board never writes into `duck_now/public/`. | Two deploy scripts never write the same folder. The Caddyfile is already in the public export; routes and a log path hold no secrets. |
| `board.json` caching | Caddy sends `Cache-Control: public, max-age=15` for `/board.json` and `no-cache` for `/` . No zone cache-rule change. | A 30 s poll then sees data at most about 75 s old (60 s job + 15 s cache). |
| Trains on time, 7 days | `board.py` stores one snapshot per run (every 60 s) in `history.json`. On time = the share of snapshots in 7 days where the line state was not late, averaged over all lines. | Simple, and it uses the same rule as the map. |
| Station age | A Feeds Yard station shows the age of its collector file (mtime). A now.json output shows its section `fetched_at`. | The station is the input side; the output side is the departure. |
| Express trains | X1 and X2 get trains and rows on the departures board. Their schedule comes from the collector cron lines (`crontab -l` parsed for the two scripts). | They are real services, only slower. |
| Lines running | Counts every line on the map (timers, express, loop, Janet) that is not late. | One rule everywhere. |
| `bots_week` | From now.json section `bots`. | Already public. |

## 14. Left to the builder

- Exact station positions in `network.yaml`, within the rules of section 7.2.
- Which collector feeds MET Norway versus Open-Meteo (check `api_cache.py`), so each station maps to the right file.
- Ticker templates and their wording.
- Font subsetting tool and the exact weights.
- Test approach for `board.py` (fixtures with invented values).
