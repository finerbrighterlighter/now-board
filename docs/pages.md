# The two pages

The station (the front page) and the departure hall (`hall.html`): what they show, how they connect, and how they stay small.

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

Both pages have the same header: station name, status duck and flip clock. Its one source is `web/header.tmpl.html`; `gen/gen_map.py` puts it into both pages.
The zoom buttons (+, −, Fit) stand in a small column at the top right of the scene. A tap on a duck, a tile, a train or the sky opens a ticket card.
Every card and label goes through `safe()` in `station.js`. It keeps only a few text tags, and only `class` and `style`. So a preview parameter or a song title cannot inject markup.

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
The link opens `hall.html`, a separate page with its own scroll. On a phone, Safari shows the hall under its bars and scrolls the end of the hall above the tab bar.
In the hall, the header says "departure hall" and shows a "Station" button.

| Action | Result |
|---|---|
| Tap "Departure hall" | The hall page loads. It grows out of the departures panel; the header stays |
| Tap "Station", press Escape, or go back | The browser goes back to the station entry. The hall shrinks back into the panel |
| Open the hall with no station before it (a direct link) | "Station" and Escape load the station |
| Open `now.htunteza.com/#board` (or the old `#map`, `#departures`, `#platforms`) | The station replaces the address with `hall.html` (with the same hash, except `#board`) |
| Reduced motion, or a browser without view transitions | The page changes with no animation |

The motion is a cross-document view transition (`@view-transition`, in `header.tmpl.html`):

1. When the station leaves (`pageswap`), it keeps the rectangle of the departures panel in `sessionStorage`.
2. The hall (`pagereveal`) clips its new view to that rectangle and opens the clip to the full screen in 0.38 s.
3. Back on the station, the old view (the hall) closes its clip into the panel.
4. The header, the logo, the clock and the duck have their own `view-transition-name`, so they stay still.

The hall was a frame on the station page before 2026-12-18. iOS Safari cannot use the scroll of a fixed frame as the page scroll, so the end of the hall stayed under the tab bar.

After the scene is up and the browser is idle, the station prefetches `hall.html`, `app.js` and `app.css`, so the hall opens at once.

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
| Station (first visit) | `index.html`, `station.js`, `ducks.json`, `duck.svg` | about 70 KB | 75 KB |
| Hall (fetched when idle) | `hall.html`, `app.js`, `app.css`, `map-wide.svg` | about 35 KB | 60 KB |
| Fonts (shared) | `fonts/*.woff2` | 34 KB | 35 KB |

Two steps keep the station small. esbuild minifies `station.js` from 58 KB to 44 KB gzip. `tools/sync_ducks.py` trims the 31 kit ducks into one bundle, from 28 KB to 17 KB.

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
- The Caddy allowlist has no `/ducks/*` path. `gen/gen_map.py` therefore inlines the ducks: the status ducks as plain SVG in the header of both pages, the train-spotter duck as a data URI.
- The page polls `board.json` every 30 s. The remark, the status duck and the information line follow the data and the clock.
