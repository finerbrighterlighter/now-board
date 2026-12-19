# How to read the board

The railway terms of now-board and the model behind them. The wiki page `Oslo/Now_Board.md` mirrors this file; change both together.

The board hangs at Central, a through station. A train collects cargo at the stops, arrives at Central, and leaves Central for the platforms in the same run.

```mermaid
flowchart LR
  S["stops<br/>data sources"] -- "collectors drop wagons" --> Y["Feeds Yard<br/>hub"]
  Y -- "Feeds train<br/>every 10 min" --> C["Central<br/>now.json"]
  C -. "site reads Central" .-> P1["platform 1<br/>site"]
  Y -. "read the yard directly" .-> P2["platform 2A<br/>Glance"]
  Y -.-> P3["platform 3<br/>ink"]
```

## The model: five levels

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

## Terms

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

| Remark | Meaning |
|---|---|
| `BOARDING` | Leaves in under a minute |
| `DEPARTED` | Left in the last minute |
| `ON TIME`, `DELAYED` | The line runs on time, or it is late |
| `TOMORROW`, `CLOSED`, `MAINTENANCE`, `NO DATA` | No train today, the laptop is off, a job failed, no data |
| "arrived", "loaded", "pushed" | Other services: the data reached Central, stays in a hub, or came from fib |

## Feed ages (2026-12-19)

The feeds project owns the freshness rule. `board.py` does not read file times.

| Item | Rule |
|---|---|
| Source | `<feeds>/status.json`, format version 1 (`board/sources.py` `feed_status`). The feeds cron writes it every minute at :20. `board.py` runs at :30. |
| Age of a feed stop | Now minus `updated_at` of its source. A source with more files takes its worst file (feeds rule). All stops of one source show the same age. |
| Limit | `max_age_s` of the source. The board keeps its own states: fresh (age ≤ limit), stale (age < 2 × limit), late. |
| `state: bad` | The stop is late. |
| `state: missing` | No age. The stop is unknown. |
| Old status | `built_at` more than 180 s ago: every feed stop is unknown. There is no second freshness rule. |
| Missing status | No feed sources. Every feed stop is unknown. |
| Job stops (W, Y) | Not from `status.json`: it is public and has job counts only. `board.py` reads the cron_watch files for the job names (`job_status`). |
| Contract | `tests/fixtures/status.json` is a copy of the format. `tests/test_sources.py` checks its keys, types and version. |
