# now_board mockups v2

These three pages are throwaway mockups. They use the real data from `board.json` (2026-12-08, 18:14 Bangkok time).
`gen.py` writes the three HTML files. `shot.sh` makes the screenshots.

| Mock | Screenshots | What it feels like | What it drops |
|---|---|---|---|
| A | `A-desktop.png`, `A-phone.png` | You stand in a station hall. A big departures board is first, with yellow signs, a station clock and three platforms. | The big map. A small map hangs lower on the page as a poster. |
| B | `B-desktop.png`, `B-phone.png` | You stand on the platform. One giant sign shows the train that leaves now. Below it, each line lists its stops. | The map. It moves to its own page behind a yellow link. |
| C | `C-desktop.png`, `C-phone.png` | You look at a clean metro map. Each line has one colour and all names are level. The board is below the map. | The hall feeling. No signs, no platforms, no clock face. |

Each mockup says who reads the data: platform numbers in A, and S / G / I badges in B and C.
Sealed stations show the name and the age only, with a hatch pattern.

The pick is A. It matches the "airport or station" idea best, and it keeps a small map.

## A2 (after the owner picked A)

`A2-desktop.png` and `A2-phone.png` improve mock A. Mock A stays unchanged for comparison.

| Change | Detail |
|---|---|
| Wall map | The clean map from mock C replaces the small poster. It shows each station with its age. The sealed freight list is gone. |
| Board | The PLATFORM column shows only the lit platforms. An information line under the yellow sign shows one message. |
| Header | The clock is larger. The digital time is small, and a station-master duck stands beside the clock. |
| Phone | Each departure is one line. The platforms are three tiles in a row. Line strips and a "Full map" link replace the map. |

## A3 (plain labels and status ducks)

`A3-desktop.png` and `A3-phone.png` keep the A2 layout. Mock A2 stays unchanged for comparison.

| Change | Detail |
|---|---|
| Reader tags | The letters S, G and I become the word tags `web`, `dash` and `ink`. The legend and the platform cards explain them. |
| Line names | Each line has a plain name, for example "Now playing", "Northern lights" and "Private services". The line letters stay. |
| Station subtitles | A short grey word follows a provider name, for example "Open-Meteo weather". Sealed stations get no subtitle. |
| Hubs | The centre tile says "CENTRAL STATION" with "now.py" below. The yard says "Feeds Yard · shared data folder". |
| Board words | "not shown anywhere" replaces "stays put". "OTHER SERVICES · NO FIXED TIME" replaces "FREIGHT · NO TIMETABLE". |
| Map text | Station names are 14 px, ages and subtitles are 12 px or more, and line captions are 13 px. The map is taller. |

### Ducks

The header shows one status duck beside the clock. The page picks the first rule that matches.

| Order | Board state | Duck | Flip board |
|---|---|---|---|
| 1 | A line is late | `ducks/delayed.svg` | DLY |
| 2 | A fib job is in maintenance | `ducks/maintenance.svg` | MNT |
| 3 | A train left in the last 60 seconds | `ducks/departed.svg` | DEP |
| 4 | None of the above | `ducks/on-time.svg` | OK |

The sample data has no late line and no maintenance job, and the last train left 121 seconds ago. Thus the mockup shows the on-time duck.

The one decorative duck is the train-spotter. It stands on the map frame on desktop and on the "Full map" button on the phone.
The platform tiles have no duck. The mockup uses no signal duck.
The duck files in `ducks/` are copies from the mascot kit with the shadow removed and the canvas cropped.

## A4 (one grid, calmer spacing, skimmable phone)

`A4-desktop.png`, `A4-phone.png` and `A4-phone-open.png` improve mock A3. Mock A3 stays unchanged for comparison.
`A4-open.html` is a copy of `A4.html` with the "Arrivals" section and the "Feeds" line opened.

| Change | Detail |
|---|---|
| Platform lamps | Each board row shows the cells 1, 2 and 3 in fixed columns. A lit cell is yellow. An unused cell is dark. |
| Grid | The board, the arrivals table, the platform cards and the stat cards use fixed columns and 24 px gutters. |
| Map labels | Each line block is a table: name and subtitle, then the age, then the tags. The rows are 30 px apart. |
| Spacing | The text has more line height and tracking. The fonts stay Atkinson Hyperlegible Next and Mono. |
| Header | A flip-style digital time replaces the clock face. The status duck stands beside the time. |
| Phone | The first screen shows one status line, the next departure and the next trains. The other sections are collapsed. |

The status duck and the train-spotter duck follow the same rules as in A3.

## A5 (airport model: OSL hub, stations, arrivals and departures)

`A5-desktop.png` and `A5-phone.png` come from `gen5.py` (it imports `gen.py`). Mock A4 stays unchanged.
The data is `board.json` at 20:09 Bangkok time. The mock clock is 20:10:20 so that one train is in the DEPARTED state.

| Item | A5 |
|---|---|
| Stations | OSL (hub), HTZ (htunteza.com), GLC (Glance), INK (e-ink tablet), FIB (laptop). Platforms 1, 2 and 3 are gone. |
| Departure | OSL writes an output and a station takes it. The TO column shows HTZ, GLC and INK as lit or dark flap cells. |
| Arrival | Data lands on OSL. The Arrivals board shows the time, the origin, the line and "N MIN AGO" or EXPECTED. |
| Flap cells | The header code and clock, both boards (times, names, codes, remarks), the tile codes and times, and the phone status line. |
| Tiles | Station tiles HTZ, GLC and INK show the next train. An origin tile shows FIB. |
| Map | The tags are HTZ, GLC and INK. The hub is OSL. The depot is FIB. Line P (Where I am) is on the map. |

### Timing rule for DEPARTED

1. When a train departs, its board row shows DEPARTED and the departure time.
2. The row keeps this state for a maximum of 1 minute.
3. After 1 minute, the row shows the next expected time of that line.
4. If a new arrival for that line occurs before the minute ends, the row shows the next time immediately.
5. The station tiles (HTZ, GLC, INK "Next train") and the phone departure card obey the same rule.

In the mockup, "Now playing" left at 20:10. Its board row, the HTZ tile and the phone card show DEPARTED. All other rows show next times.
Lines with no fixed time have no next time. Their rows show "LAST" and the time of the last departure.

### Changes beyond the brief

| Change | Reason |
|---|---|
| Laptop jobs and Home-only jobs are on the Arrivals board only. | They never depart. A departure row with three dark codes says nothing. |
| An origin tile for FIB is in the station column. | FIB is a station in the model, but it is not a destination. |
| The flap split line is behind the letters. | A line through small letters made the cells hard to read. |
| The phone rows keep plain text for times and names. | Flap cells at that size wrap. The codes and the main card use cells. |
| The arrival remark is "N MIN AGO" below the column head ARRIVED. | One verb for each board, and the text fits 10 cells. |
