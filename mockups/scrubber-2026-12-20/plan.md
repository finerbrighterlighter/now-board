# Station scrubber: three options and the build plan (2026-12-20)

Mockups only. No scrubber code is in `web/` or `station/` yet. The pictures use real data: `events.json` made from the live server log (2026-12-19; the log started at 11:18 Bangkok time, so the first part of the day shows "No record"). The data file is not in git.

| File | Content |
|---|---|
| `compare.jpg` | The three options side by side |
| `sheet-A.jpg`, `sheet-B.jpg`, `sheet-C.jpg` | Per option: station 1440 px and 393 px, day (14:30) and night (23:43); the hall at 1440 px and 393 px |
| `shots/` | The single pictures |
| `mock.mjs.txt`, `sheet.mjs.txt` | The puppeteer scripts (not product code) |

## How the mockups were made (and how the replay works)

The mock sets the page clock to the replay time T and answers `board.json` with `boardAt(events, T)`: a board made from the events. The station then draws T as if it were live. This is the replay design:

| Step | Rule |
|---|---|
| Open | The visitor opens the replay. Only then does the page fetch `/events.json` (about 12 KB gzip a day). Never on the first paint. |
| Jump (scrub) | Reset the scene (trains, seen sets), then `initFromBoard(boardAt(ev, T))`. The same path as a fresh page load at T. |
| Play | A replay clock gives `NOW` (`NOW = clock()` in the frame loop, in place of `Date.now()`). Each 30 s of replay time, `applyBoard(boardAt(ev, T))`: the same path as the live poll. At 60x that is twice a second. |
| Weather | `w` rows give `WX` (cond, temp, wind, air band, wet, snow, frost) through the preview path (`PV`), not `now.json`. The air box shows the band without a number. |
| LIVE | Reset the scene, `NOW = Date.now()`, poll as before. |
| Offline | Camera lost wins: when the board is offline, the replay closes. |

A fixed-clock harness (`det.mjs`, scratch only, not in git: it sets `Date`, `performance.now`, `requestAnimationFrame` and `Math.random`) showed that the scene is a pure function of the clock, the random seed and the board. The product does not override `Date`; it routes `NOW` through one `clock()`.

Known gaps for the build:

1. Sealed cargo rows carry the stop id and the wagon name; `NB.YARD` keys sealed stops by station name. Add a 9-entry map (J01 to J09) to the header script, or publish the station key in the `c` row (format v2).
2. At 60x many trains come in at once. Keep the train runner at real speed and let `applyBoard` drop a drop or arrival that is older than 2 replay minutes when its queue is full (the scene shows the latest).
3. `boardAt` cannot rebuild a station age that has no event (stops of lines that write no cargo row). It uses the last arrival of the line. Good enough for the scene; the hall rows show "NO DATA" where the log has nothing.

## The options

| | A · Timeline rail | B · Time dial | C · Tape deck |
|---|---|---|---|
| Where | A Raised "Replay" button in the zoom column opens a wide rail at the bottom of the scene (phone: in place of the departures panel and the weather box) | The same button opens a vertical 24 h dial left of the zoom column | A "Replay" button in the departures panel opens a deck in its place |
| Past look | Light CCTV: scan lines, vignette, caption "CAM 01 · CENTRAL / date time / PLAYBACK" | Same as A | Strong CCTV: less colour, a tracking band, "PLAYBACK · 60x" |
| Header | Live clock; status "Bangkok time · replay of 14:30" | The split-flap clock shows T; status "Replay · 10 h 44 min ago" | Live clock; the deck has its own split-flap counter |
| Ticks | Tall: train at C (line colour). Short: drop at Y. Hatch: no record | Same, vertical | Same, small |
| Controls | LIVE, play or pause, 1x / 60x | 60x, play or pause, LIVE | Back 1 h, last event, play or pause, next event, 1x / 60x / 600x, LIVE; the last 3 events |
| Keys | Left and Right 1 min, Shift 1 h, Space, L | Up and Down 1 min, Page keys 1 h, Space, L | As A, plus `[` and `]` for the last and next event |
| Touch | Drag the rail (`touch-action: pan-y` on the rail, horizontal drag only) | Vertical drag in the dial (`touch-action: none`); conflicts least with page scroll on the right edge | Drag the strip; big transport buttons |
| Hall | Stays live, with a notice "The station shows a replay of 14:30" | Follows: `hall.html?at=T` shows `boardAt(T)` and the flap clock at T | Follows as B, and the arrivals log marks the row at the tape time |
| Reduced motion | No playing: the scene jumps one minute a step. Scan lines stay, the tracking band does not move | Same | Same |

## Build plan and weight

Budgets (`tools/weight.py`): station 71,680 B gzip (now 65,277, headroom 6,403); hall 61,440 (now 42,093).

Shared part (all options): `web/replay.js`, a lazy module that the button loads with `import()` together with `/events.json`: `boardAt`, the replay clock, the event ticks on a canvas (not 2,000 DOM nodes), the CCTV overlay (reuses the `camera()` CSS), keys. `station.js` gets only the hooks: `clock()`, `PS.reset()`, `PS.apply(b)`, the `WX` override, and the button. The first paint pays the hooks only.

| | First paint (station.js + index.html) | Lazy `replay.js` | Hall | Total station view after open |
|---|---|---|---|---|
| A | +0.5 KB gzip (hooks, button, rail CSS) | ~3.3 KB | +0.2 KB (notice) | 65.8 KB first paint; +3.3 KB +12 KB data on open |
| B | +0.5 KB | ~2.9 KB | +1.1 KB (`boardAt` moves to the header script; `?at=` in `app.js`) | 65.8 KB; +2.9 KB |
| C | +0.6 KB | ~4.2 KB | +1.4 KB (B plus the log mark) | 65.9 KB; +4.2 KB |

All fit the station budget even without the lazy module (A 69.1, B 68.7, C 70.1 KB of 71.68 KB). C leaves 1.6 KB for the next feature. `weight.py` needs a "replay" view line for `replay.js` (its budget is the owner's call; 6 KB is enough for any option).

Work order for the pick: (1) `clock()` and `PS.reset`/`PS.apply` hooks with a det.mjs test that a jump to T draws the same as a page load at T; (2) `boardAt` in the header script with `tests/logic.test.mjs` cases from a fixture `events.json`; (3) `replay.js` UI; (4) hall `?at=`; (5) weight line and FEATURES row.

## Pick: A (Timeline rail), with two parts of the others

A, plus the last and next event buttons of C, plus the hall of B.

1. Scrubbing is the point. The rail is the widest track (960 px on a desktop: 1.5 min a pixel; full width on a phone), so a drag finds a minute. The dial of B has 300 to 400 px; the strip in the deck of C has 400 px.
2. It covers the least of the scene. On a phone it takes the band of the departures panel, which shows times of the replay anyway. The deck of C covers the lower 40 % of a phone.
3. The header stays true. The live clock and the age rule (`NB.age`) do not change; the CCTV caption holds the past time. That is the same language as Camera lost. B makes the header clock show a past time, and the status, the tab title and `data-age` would all need a replay case.
4. Most minutes are quiet. The last and next event buttons of C jump to the next train, so a visitor sees something happen.
5. The hall of B costs 1.1 KB and makes the two pages agree on the time.

## Owner pick: C (Tape deck), 2026-12-20

The owner picked C over the A pick above, with this feedback: "Be mindful of the button logic. Be consistent. Also in the mock up, I am not seeing the box that directs to departure board". `sheet-C2.jpg` shows the revised deck. It is rendered from the first build (`web/replay.js`), with real data of 2026-12-19.

## Tape deck: final

| Rule | Detail |
|---|---|
| Departure hall box | The departures panel and its yellow DEPARTURE HALL box stay in the same place with the same look in both modes. In replay the rows and the "Next: …" line show the tape time, and the box opens `hall.html?at=T` |
| One button style | Every control is the Raised button of the zoom column (`.rb` in `web/header.tmpl.html`): 44 × 40 px (44 × 44 on touch), the same border, shadow, pressed, hover, focus and disabled styles, 22 px icons filled with the text colour |
| Two kinds of button | An action button shows the action it does and changes its label (Replay or LIVE, Play or Pause). An option button stays and shows "on" as pressed into its shadow, with `aria-pressed` (Sound, the speed) |
| One way in, one way out | The top button of the zoom column: Replay in live mode, LIVE in replay. The hall replay banner has the same LIVE button at its right end. Verbs: "Replay" to start, "Live" to stop |
| Cannot act | A control that cannot act is disabled, never hidden |
| Phone | The deck sits above the weather box and the folded departures panel (it does not cover the DEPARTURE HALL box). The CCTV caption and the zoom column stay clear. The deck hides its title line and its event line on a phone |

| Control | Icon | Label | Key | Enabled when | Does |
|---|---|---|---|---|---|
| Replay (zoom column, live) | clock with a back arrow | Replay | none | always | Loads `replay.js` and `events.json`, opens the deck 1 h before the end of the tape, plays at 60x |
| LIVE (zoom column, replay) | text LIVE | Live | L | always | Closes the deck; the scene is live again (Camera lost when the station is offline) |
| Speed 1x · 60x · 600x | text | 1x, 60x, 600x (group "Speed") | none | always | Sets the tape speed; the pressed one is on. The same three values on every width |
| Back 1 hour | two left triangles | Back 1 hour | Shift+Left | tape time after the start | Tape time − 1 h (not before the start) |
| Last event | bar and left triangle | Last event | [ | an event before the tape time | 15 s before the last train or drop |
| Play / Pause | triangle / two bars | Play or Pause | Space | Play: not at the end. Pause: always | Starts or stops the tape clock; at the end it stops |
| Next event | right triangle and bar | Next event | ] | an event after the tape time | 15 s before the next train or drop |
| Forward 1 hour | two right triangles | Forward 1 hour | Shift+Right | tape time before the end | Tape time + 1 h (not after the end) |
| Track (24 h) | none | Tape time (slider) | Left and Right: 1 min | always | A tap or a drag sets the tape time |
| LIVE (hall banner) | text LIVE | Live | L | always | Opens the live hall |
