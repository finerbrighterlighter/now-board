# Feature map: now-board

As of 2026-12-20. Live at: https://now.htunteza.com/ (station) and https://now.htunteza.com/hall.html (departure hall). Runs on: oslo (Caddy in the `duck-now` container; `now-board.timer` writes `board.json` every 60 s).

## How to check

No login: both pages and `board.json` are public.

```
for u in / /hall.html /board.json /events.json /station.js /ducks.json /app.js /app.css /map-wide.svg /duck.svg; do
  curl -s -o /dev/null -w "$u %{http_code}\n" https://now.htunteza.com$u; done          # 200 each
curl -s https://now.htunteza.com/board.json | python3 -c "import json,sys; d=json.load(sys.stdin); print(d['generated_at'], d['lines_running'])"   # time less than 2 min old
chromium --headless=new --window-size=1280,800 --virtual-time-budget=8000 --screenshot=/tmp/station.png https://now.htunteza.com/
chromium --headless=new --window-size=1280,1400 --virtual-time-budget=8000 --screenshot=/tmp/hall.png https://now.htunteza.com/hall.html
```

Rows marked `unverified (tap)` need a person to tap or click on the live page. A headless screenshot does not show them.

## Features

### Station (front page, `/`)

| ID | Feature (user words) | Where | Works when | Code |
|---|---|---|---|---|
| F01 | A living pixel station that shows the data pipeline as a railway | `/` | HTTP 200, tab title "Central · data railway"; the screenshot shows the station, tracks, trains and duck porters | `web/station.tmpl.html`, `station/station.js` → `web/index.html`, `web/station.js` |
| F02 | A header with the logo, the status duck, the flip clock in Bangkok time and "board live" or "board N min old" (red from 3 min; "no signal since HH:MM" after 10 min) | both pages | The screenshot shows the clock and "Bangkok time · board live" | `web/header.tmpl.html`, `station/station.js`, `web/app.js` |
| F03 | The browser tab title and icon show a problem (offline, old board, late line) also when the tab is not in view | browser tab | Calm: title "Central · data railway", plain duck icon | `web/header.tmpl.html` (`tabState`) |
| F04 | Trains come in when data comes in: line trains, the Yard goods train (one wagon per drop) and the shuttles to htunteza.com, Glance and ink | scene | Trains and wagons move in the scene; their count follows `board.json` | `station/station.js` |
| F05 | Parcels wait on the slot tiles: new (brown carton), delivered (flat grey carton), sealed (navy tape, behind the grille) | scene | The screenshot shows cartons on the tiles | `station/station.js` |
| F06 | Sky, light, weather, wet, snowy or frosty ground, aurora and holiday bunting follow the real weather and place | scene, weather box (bottom left) | The weather box shows the city, temperature, condition and air quality | `station/station.js`, `board/surface.py` |
| F07 | Visitors on the plaza and crows on the Yard gantry show today's visitors and this week's bots | scene | Ducks on the plaza; count follows `passengers_today` | `station/station.js` |
| F08 | Zoom in, zoom out, fit and pan the scene (the page scrolls natively) | zoom column (top right), page scroll (drag, wheel, arrow keys), pinch or Ctrl/⌘ + wheel | The screenshot shows +, −, Fit and the zoom percent | `station/station.js` |
| F09 | Tap a duck, tile, train, sign or the sky to get a ticket card | scene | A card opens. `unverified (tap)` | `station/station.js` |
| F10 | Follow mode: tap a train or a parcel and the camera follows it to its shuttle | scene, chip under the header with Stop | The chip says, for example, "Feeds · waits for the ink shuttle". `unverified (tap)` | `station/station.js` |
| F11 | Station sound: soft chimes when trains stop and shuttles leave (on by default, after the first tap) | Mute button in the zoom column | Button raised: chime on the next train; pressed: muted. `unverified (tap)` | `station/station.js` |
| F12 | Destination signs on the platform hoods ("htunteza.com" with its age; "Glance" and "ink") | scene | Tap opens the shuttle card. `unverified (tap)` | `station/station.js` |
| F13 | A departures panel with the next shuttle for platforms 1, 2A, 2B and the next arrival, and the button "Departure hall" | bottom right (a pill on a phone) | The screenshot shows the panel and the yellow "Departure hall" button | `web/station.tmpl.html`, `station/station.js` |
| F14 | Preview another hour, weather or place with URL options | `/?hour=21`, `?cond=snow`, `?lat=…&lon=…&zone=…&city=…`, `?aurora=6`, `?reduced` | The scene shows that hour, weather or place | `station/station.js` |
| F15 | A phone layout that shows the scene under the Safari bars, with the panels above the tab bar | `/` at 760 px or less | `unverified`: passed in desktop Chromium at 390 x 844 only; needs an iPhone screenshot (see `docs/pages.md` "On phones") | `station/station.js`, `web/station.tmpl.html` |

### Departure hall (`/hall.html`)

| ID | Feature (user words) | Where | Works when | Code |
|---|---|---|---|---|
| F16 | A departures board with flip cells: time, line, train, platform lamps and a remark (BOARDING, ON TIME, DELAYED, TOMORROW, ...) | "Departures" | The screenshot shows one row per timed line, sorted by time | `web/hall.tmpl.html`, `web/app.js`, `gen/gen_map.py` |
| F17 | Other services with no fixed time: "arrived N min ago", or "sealed · loaded Nm ago" with hatched cells | "Other services · no fixed time" | The screenshot shows lines P, J, W and Y | `web/app.js` |
| F18 | Wagon lights: how many collector drops reached the yard since the last run | under the Feeds and Northern lights rows | The screenshot shows "1/8 new · from …" | `web/app.js`, `board/build.py` |
| F19 | Platform tiles 1, 2A and 2B: the reader, its next train with a countdown, and the lines that call there | right column | The screenshot shows htunteza.com, Glance and ink with "Next train" | `web/hall.tmpl.html`, `web/app.js` |
| F20 | An arrivals log of the latest trains at Central | "Arrivals · platform C · latest" | The screenshot shows time, line, source and "arrived" | `web/app.js`, `board/build.py` |
| F21 | Four stat cards: visitors today, bots this week, on-time share, lines running | under the board ("Today" on a phone) | Four cards with numbers | `web/app.js` |
| F22 | An information line with one message at a time | black band under the sign | The screenshot shows "INFORMATION …" and "message 1 of N" | `web/app.js` |
| F23 | The network map: every line, stop, age and reader on a wall poster with the train-spotter duck; on a phone, a line list and a "Full map" button | "Network map" | `/map-wide.svg` HTTP 200; the map is inline in the hall | `gen/gen_map.py`, `network.json`, `web/hall.tmpl.html` |
| F24 | The hall grows out of the departures panel; "Station", Escape or Back shrink it back | header "Station" button | Station button in the hall header. Motion `unverified (tap)` | `web/header.tmpl.html` |
| F25 | Old hall links (`/#board`, `/#map`, `/#departures`, `/#platforms`) open the hall | `/` with a hash | The address changes to `hall.html` | `web/station.tmpl.html` |

### Data and states

| ID | Feature (user words) | Where | Works when | Code |
|---|---|---|---|---|
| F26 | The raw board data is public | `/board.json` | HTTP 200; `generated_at` is less than 2 min old | `board.py`, `board/build.py`, `board/sources.py`, `ops/now-board.timer` |
| F27 | Sealed stops show a name and an age, never a value | both pages, `board.json` | No value or note for sealed stations in `board.json`; rows show "sealed" | `board/build.py`, `board/model.py` |
| F28 | Laptop jobs show "closed" when the laptop is off ("suspended for the night" from 19:00 to 07:00) and "maintenance" when a job fails | line W, fib box, information line | `board.json` `fib` has the state; the W row shows "sealed · pushed …" when open | `board/build.py`, `board/events.py` |
| F29 | The status duck and the status line show the worst state: delayed, maintenance, departed or on time | header duck; phone status line | One duck shows; phone line says "All N lines running" when calm | `web/app.js`, `web/header.tmpl.html` |
| F30 | Offline easter egg: when the board is more than 10 min old (or the edge says offline), the station shows "Camera lost" (a still grey picture, NO SIGNAL plate) and the hall board reads OFFLINE / NO SIGNAL | both pages | Board older than 10 min: the screenshot shows the NO SIGNAL plate and the OFFLINE flaps; a new board brings the scene back | `web/header.tmpl.html` (`NB.age`, `NB.load`, `nowTop`), `station/station.js` (`camera`), `web/app.js` (`offline`), `web/app.css` |
| F31 | The last 24 h of station events are public, for a later replay | `/events.json` | HTTP 200; `to` is less than 2 min old; only the keys in `docs/pages.md` "events.json" | `board/events.py` (`publish`), `board.py`, `cf/worker.js` |
| F32 | Replay (tape deck): the Replay button (top of the zoom column) plays back the last 24 h on the station at 1x to 600x (a cassette varispeed fader with a tape counter; the scene runs at the tape speed), with a CCTV PLAYBACK caption; a tap or a drag on the 24 h track; Live (the same button, a red dot icon) goes back. The departures panel and its DEPARTURE HALL box stay and show the tape time; the hall follows at `hall.html?at=T` (banner with the Live icon, clock at T, the arrival at T marked). Keys: Space, Left/Right (1 min), L. No skip buttons. 601 to 999 px: the deck takes the bottom-left corner (weather in its caption) | both pages | Tap Replay: the deck opens and `replay.js` and `events.json` load only then; `/?at=<UTC ISO>` opens it paused at that time; `hall.html?at=<UTC ISO>` shows the banner. unverified (tap) | `station/replay.js` (`web/replay.js`), `station/station.js` (`RP`, `reset`, `RPLAY`), `web/app.js` (`AT`, `RPT`), `web/header.tmpl.html` (`.rb`) |

## Not in scope

| Item | Note |
|---|---|
| `/strip.html`, `/ducks/*` | Build parts only. They are inlined into the pages; Caddy does not serve them (404). |
| `now.json` | Owned by duck_station (`now.py`). now-board reads it. |
| Values of sealed stops | Never shown, by design. |
| The pixel_station repo | Source of the scene copy. This project does not edit it. |
| History older than the arrivals log | The board keeps no archive of past runs. |
