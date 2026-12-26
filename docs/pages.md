# The two pages

The station (the front page) and the departure hall (`hall.html`): what they show, how they connect, and how they stay small.

## The station (front page)

The station is a living isometric scene of Central. It reads live data and simulates nothing.
It began as the separate project `pixel_station` (LAN only); its files were copied here on 2026-12-12.

| Data | In the scene |
|---|---|
| `board.json` arrivals | A train of the line arrives at Central, unloads, then stays on a siding for part of its line's interval |
| `board.json` collector drops | The Yard goods train, one wagon per drop |
| `board.json` output writes | The htunteza.com shuttle (1) comes when the site writes its file. Glance (2A) and ink (2B) run on the wall clock. A shuttle comes only when it will take at least one parcel |
| A slot's newest cargo | New: the kit `cargo-new` box on the slot tile while the cargo waits for its shuttle (`cargo-new-sealed` when sealed; sealed cargo waits behind the grille). Delivered: the kit `cargo-old` crate (`cargo-old-sealed` when sealed; the reader has this data). No data yet: an empty tile |
| `now.json` weather, air, place | Sky, sun, light, clouds, rain, snow, fog and haze, the city on the water tower, the weather box |
| `board.json` surface | Wet, snowy and frosty ground. `board/surface.py` keeps 24 h of weather on the server |
| `now.json` aurora, holidays | Aurora curtains (far north only), bunting on a holiday |
| `board.json` passengers_today, bots_week | Visitors on the plaza and at the coffee truck; crows on the Yard gantry |
| `board.json` line states, `fib` | The station master: on time, delayed or maintenance |

Both pages have the same header: the owner's house-style mark (it links to htunteza.com), the status duck and the flip clock. The station name is hidden text for screen readers and is in the tab title. Its one source is `web/header.tmpl.html`; `gen/gen_map.py` puts it into both pages.

#### The tab title

The tab title and the tab icon show a problem at a glance, also while the tab is not in view. They are quiet otherwise (calm technology). One rule in the header script (`tabState` in `header.tmpl.html`) serves both pages. The worst state wins:

| State | Title | Icon badge |
|---|---|---|
| Offline (see "Offline: Camera lost") | No signal · name | Grey dot |
| The board is 3 to 10 min old (the header is red) | Board 4 min old · name | Grey dot |
| A line is late | 1 line late · name (2 lines late · name) | Red "!" |
| Calm | name · data railway | None (the plain `duck.svg`) |

The hall puts "Departure hall · " in front of the title. The name is the station name from `board.json`.
The title does not count waiting cargo. Glance cargo waits up to 60 min by design, so the count is almost never 0, and a signal that is always on teaches the reader to ignore it. The scene shows waiting cargo as parcels on tiles.
The badge icon is the duck on a 64 px canvas with the badge at the bottom right. The cap and the eye stay clear at 16 px. The title changes at most once in 4 s.
The header is 56 px tall on a phone on both pages, so it stays still in the move between them. Both pages use the same status words ("board live", "board N min old", "no signal since 16:24"), and the header turns red on both when the board is old or offline.

#### The board age: one rule (`NB.age`)

`NB.age()` in the header script (`header.tmpl.html`) is the only age rule. The status line, the red header, the tab title, `data-age` on `<html>` and the offline screens of both pages read it (`nowTop` in the header script, each second from the page tick). The board poll of each page calls `NB.load()`: it fetches `board.json`, keeps the age record and returns the board. There is no second poll and no second timer.

| State | When | Header | Station | Hall |
|---|---|---|---|---|
| wait | No board yet, and no failed fetch for 10 min | Navy, "Waiting for the board" | The scene waits (2.5 s at most) | "Waiting for the board" |
| live | The board is less than 3 min old | Navy, "board live" or "board 2 min old" | The scene runs | The board runs |
| old | The board is 3 to 10 min old | Red, "board N min old" | The scene runs | The board runs |
| offline | The board is more than 10 min old; or the last fetch got HTTP 503 `{"offline":true}` (the edge Worker has no copy); or no board came in 10 min after the first failed fetch | Red, "Bangkok time · no signal since 16:24" ("No signal from the station" with no board) | Camera lost | Board OFFLINE |

- The age is the server time (the `Date` header of the answer) minus `generated_at`. A browser clock that is wrong does not change the state.
- 10 min lets an oslo restart (2 to 5 min) pass without the offline screen.
- `X-Origin: offline` (the Worker serves its last good copy) does not set the state. The age of that copy does.
- tests/logic.test.mjs checks the limits (2:59, 3:01, 9:59, 10:01, the 503, no board).

#### Offline: Camera lost (station)

The station shows a lost security camera (mockup `camera-lost-*` of 2026-12-19, in the git history: the mockups left the repo on 2026-12-20).

| Part | Offline |
|---|---|
| Scene | Stops: no work, no motion, no weather overlay. A pan or a zoom draws the same still picture again |
| Picture | Grey, with scan lines, a dark edge and static noise (`#off`, CSS on `[data-age=offline]`). The noise is one picture that the CSS moves; it does not move with reduced motion |
| Camera text (top left) | "CAM 01 · CENTRAL", the time of the last board in the Central zone, a stopped REC dot |
| Plate (centre) | "NO SIGNAL" and "Last picture 16:24 · the station is offline". With no board: "No picture from the station" on the empty scene |
| Departures panel | Each row "offline"; the pill "offline" |
| Header, zoom, Mute, weather box, the hall link | Stay and work. Train tags and cards do not show |

A live or old board brings the scene back where it stopped, and the overlay goes.

#### Offline: board OFFLINE (hall)

| Part | Offline |
|---|---|
| Train flaps | OFFLINE (the names come back with the next board) |
| Time flaps, times | --:-- |
| Remarks, the next departure chip | NO SIGNAL in a red frame |
| Lamps, wagons | Lamps off; wagons hidden |
| Platform tiles | "No signal from the station" |
| Status line (phone) | Red: "No signal from the station", "Last board 16:25" |
| Information line | "The station sends no data. We wait for it." |
The zoom buttons (+, −, Fit) and the Mute button stand in a small column at the top right of the scene. A tap on a duck, a tile, a train, a sign or the sky opens a ticket card. A tap on something that moves cargo also starts the follow mode (see below).
Fit and the first view use the free area of the scene: below the header, and on a phone above the weather box and the departures panel. The station measures these parts at the start, on resize and when the fonts are in. The scene can pan its top clear of the header and its bottom above the panels.
Every card and label goes through `safe()` in `station.js`. It keeps only a few text tags, and only `class` and `style`. So a preview parameter or a song title cannot inject markup.

### On phones

Since 2026-12-20 the station is a normal scrolling page (owner: "I rather go native compliant since this will continue to bug me").
A pan is the browser's own scroll of the document, in both directions. So iOS Safari 26 does its own work: momentum, the rubber band, the tab bar that gets smaller during a scroll, and the place of fixed elements above the tab bar.

> **iPhone check (iOS Safari 26).** The owner's iPhone screenshots of 2026-12-20 confirm: (1) the weather box and the departures panel sit just above the tab bar; (2) the strip under the tab bar has the ground colour (no band, since `#view` is page content); (3) the status bar is navy. **Not confirmed:** (4) a pinch zooms only the scene and never the page (the fix of 2026-12-20 cancels the Safari gesture events).

| Part | How the page handles it |
|---|---|
| Scroll range | `#wrap` is in the page flow. Its `#sizer` has the size of the scene at the current zoom, plus the room to pan the scene top out from under the header and its bottom up above the panels. The document scrolls; nothing pans in script |
| Picture | `#view` holds the canvases. It is page content: sticky at the top left of `#wrap`, one large viewport tall (`100lvh`), with a negative bottom margin so that `#sizer` starts at the same place. Safari draws page content under its glass tab bar, so the scene runs under the bar. Each frame draws the part of the scene at the document place of `#view` (the scroll position, or a little off in the rubber band), so the picture and the tags in `#hud` move together |
| Panels | The weather box, the departures panel and the replay deck are fixed: `bottom: max(12px, env(safe-area-inset-bottom))` (8 px on a phone). There is no measured padding. Safari puts `bottom:0` above its tab bar (see Research below); `max()` does not add the safe area to that lift. One value to change: the 12 px (8 px) |
| Rubber band | At a scroll edge the page background shows: `rootGround` in `station.js` sets the `html` and `body` background to the ground colour at the bottom of the view. It calculates the colour from the scene state; it does not read pixels |
| Browser bar changes | The canvas keeps the largest height seen at the current width. When the bar grows or gets smaller, the canvas and the static picture are not built again, and the scene does not move (Chromium test: 932 to 850 px in 5 steps, 0 rebuilds, 0 px). A new width (a rotation) builds them again and keeps the scene point at the centre of the free area |
| Scrollbars | Hidden on the station (`scrollbar-width:none`, `::-webkit-scrollbar`): they covered the edge of the scene and the zoom column. The wheel, a trackpad and the keys still scroll |
| Status bar | The header is fixed at the top edge and pads for the status bar, so Safari tints the status bar navy |
| Zoom | The `+`, `−` and Fit buttons, a pinch anywhere on the page (iOS Safari: its page zoom gesture is cancelled, so a pinch never zooms the page), `+` and `−` keys, and Ctrl or ⌘ with the wheel (or a trackpad pinch) zoom the scene. `#wrap` has `touch-action: pan-x pan-y` (only along an axis that can scroll), so Safari does not zoom the page; the pinch keeps the point under the fingers by a change of the scroll position. The viewport has `minimum-scale=1`, so the browser does not zoom the page out to the scene width. The header and the panels never zoom |
| Wheel and keys | The wheel and the arrow keys scroll the page. During a replay, Left and Right move the tape only when the track has the focus |
| Overscroll | `overscroll-behavior: contain` on `html` and `body`: no pull-to-refresh in Chrome on Android; the rubber band stays |
| First view | `history.scrollRestoration = 'manual'`: the first view sets the zoom and the scroll position |

`html` and `body` never get `overflow:hidden`, which stops Safari's colour sampler.

Risks that only an iPhone can show:

| Risk | What to look for | Change |
|---|---|---|
| Safari tints the tab bar from a fixed element near the bottom edge (WebKit bug 301756) | A navy band under the tab bar | Give the panels a larger bottom gap |
| Safari lifts `bottom:0` and also reports the safe area | Panels about 34 px over the tab bar | Set the panel bottom to 12 px |
| The tags in `#hud` (moved by the compositor) and the canvas picture (drawn each frame) can be one frame apart during a fast scroll | The tags shake a little against the scene | None needed if it is small |

Before 2026-12-20 the page did not scroll. `#wrap` was an inner scroll box over a scene one large viewport tall (`100lvh`), and the panels had a measured bottom gap (`--tabgap`, an 80 px iPhone floor). On the owner's iPhone the panels sat about 70 px over the tab bar (see Research).

#### Research: iOS Safari 26 and the bottom bar (2026-12-20)

Question from the owner: "Doesn't iOS do the bottom padding for us?" Answer: yes, for a page that scrolls as a normal document.
Safari 26 lets the document scroll under its glass tab bar, and it places `bottom:0` of a fixed element above the tab bar.
The station did not scroll, so the page had to copy this behaviour with measured padding.

| Topic | What the sources say | Source |
|---|---|---|
| Fixed elements at the bottom | Simon Fraser (WebKit): "we chose to have bottom:0 be above the controls. I don't think there's a viable alternative." | [WebKit bug 297779](https://bugs.webkit.org/show_bug.cgi?id=297779), comment 23 |
| The strip under the tab bar | Simon Fraser: "The bottom color fill is a heuristic, and could be improved." Safari fills the strip below a fixed element with a sampled colour. Fixed in iOS 26.1 (comments 19, 33); some reports say it came back (comments 34-40) | [WebKit bug 297779](https://bugs.webkit.org/show_bug.cgi?id=297779) |
| Colour extension | Wenson Hsieh (WebKit): Safari extends a solid tint only when a fixed or sticky element is near an edge that borders browser UI (the iOS compact tab bar). A header that is not fixed or sticky gets no tint | [WebKit bug 301756](https://bugs.webkit.org/show_bug.cgi?id=301756) |
| Fixed content below the controls | Safari does not draw `position:fixed` content that goes below the tab bar: it clips it at the controls. No Apple reply | [Apple forum thread 800798](https://developer.apple.com/forums/thread/800798) |
| `innerHeight`, viewport units, safe area | A test page reports: `innerHeight` is the area between the toolbars; `100vh`, `100lvh`, `100dvh` do not reach under the toolbar for fixed overlays; `env(safe-area-inset-bottom)` does not include the tab bar. Community tests, not Apple documentation | [Liquid Glass spike](https://stevenocchipinti.github.io/liquid-glass-spike) |
| Viewport units | `svh`: the viewport with the browser UI expanded. `lvh`: the viewport with the UI retracted. `dvh`: changes with the UI, and can cause layout work during a scroll. `vh` = `lvh` | [MDN: length](https://developer.mozilla.org/en-US/docs/Web/CSS/length) |
| Safe area | `env(safe-area-inset-bottom)` is the distance from the bottom edge where content is safe. MDN pads a sticky footer with it | [MDN: env()](https://developer.mozilla.org/en-US/docs/Web/CSS/env) |
| Safari 26 release notes | The WebKit post for Safari 26.0 has no item about the tab bar, the safe area or colour tinting. `obscuredContentInsets` is for apps with a WKWebView, not for web pages | [WebKit Features in Safari 26.0](https://webkit.org/blog/17333/webkit-features-in-safari-26-0/) |

Apple and WebKit give no written guide for a full-screen page that does not scroll. The sources above are bug threads and tests. So the station now scrolls as a normal page (above).

Why the panels were about 70 px too high (owner screenshot, 2026-12-20, about 430 x 932 CSS px):

| Measure | CSS px |
|---|---|
| Panel bottoms | about 771 |
| Tab bar top | about 842 |
| Screen bottom | about 932 |

The old rule was `bottom = 8px + max(safe area, --tabgap, 80px)`, with `--tabgap` = the `#view` bottom minus `innerHeight`.
A maximum does not add, so the cause was not a double count. The panel bottom was `innerHeight - 8`, so `innerHeight` was about 779.
That is about 63 px less than the tab bar top: about the status bar height. On iOS 26 with `viewport-fit=cover`, `innerHeight` seems to leave out the status bar, but the scene starts at the top edge of the screen. This is an inference from one screenshot.

### Trains in the scene

Cargo comes into the station. The trains come in from the line at the edge of the diorama and run toward the hall.

| Train | What it does |
|---|---|
| Yard goods (Y) | Comes in from the line, loco first, and stops once with the loco 0.3 tiles clear of the hall. The porters walk along the platform edge to each wagon and carry the cargo to the Yard door. When it is empty, it backs out to the line, empty, with a white lamp on the last wagon (red on the way in). It never enters the hall. At most 9 wagons; more drops take the next train |
| Line train (C) | Comes in from the line, loco first, over the traverser deck. It stops at the berth with the loco 0.3 tiles clear of the hall; the porters walk up to the van door. Then it backs onto the deck, and the deck takes it to a siding. When its stay ends, it goes back to the line, empty, van first |
| Shuttles (1, 2A, 2B) | Take the cargo out of the station to the readers |
| Shuttles 2A and 2B | Share one track in two sectors: 2B (ink) stops at the buffer end, 2A (Glance) in front of it at the portal. Glance may come in while ink stands; ink comes in only to an empty platform and leaves only when 2A is clear. A held shuttle waits in the tunnel |

Each moving train has a tag. When two tags overlap, the lower tag keeps its place and the upper tag moves up above it. On a phone a tag shows only the code chip (Y, 1, 2A, F, ...); a tap on it opens the ticket. A tag that would show only in part at the edge of the view moves fully inside it.

No train enters the hall (owner, 2026-12-19). A new Yard goods train waits out on the line until the empty one has left: there is one Yard track.
Only one train at a time crosses the traverser pit. A line train waits out on the line until the berth and the deck are free and no train runs out.

#### The train code

One runner, `runTrain` in `station.js`, moves all trains. Each train has the config of its family: `LINE_CFG` (C), `GOODS_CFG` (Y) or `SHUTTLE_CFG[pid]` (1, 2A, 2B). The config holds the data; the hooks hold the family rules.

| State | Where the train is | Next state when |
|---|---|---|
| `wait` | Out of view: on the line or in the tunnel | `go(t)` is true (Central: the berth queue lets it in) |
| `in` | Moves to `stop`, unless `blocked(t)` | It stands at `stop`; `arrive(t)` runs |
| `dwell` | At the stop | `busy(t)` is false, `dwell` seconds pass, and `free(t)` is true; `leave(t)` runs |
| `out` | Moves to `end` | It passes `end`; `gone(t)` runs |

| Config key | Meaning |
|---|---|
| `kind`, `band` | C, Y or S; band 1 behind the floor, band 3 in front of it |
| `axis`, `c`, `z` | The track: the axis it runs along, its place across, its height |
| `start`, `stop`, `end` | Positions of the hall end of the train (`u0`): where it comes in, where it stops, where it is gone |
| `vin`, `ain`, `vout`, `aout` | Top speed and acceleration, in and out |
| `dwell` | Seconds at the stop after the work is done |
| `lo`, `hi`, `fade`, `seen` | The drawn part of the track (cut at the hall face or the plaza), the fade into the meadow, the visible end |
| `front`, `puff`, `fwd` | The tag over the far end, the puff point, the states that move toward `end` |

Central adds its traverser states (`ready`, `toDeck`, `onDeck`, `back`, `stabled`, `fetch`) in its `step` hook. The shuttle `busy` hook is `t.pending > 0`: the shuttle stays until the crew loads are in (90 s at most).

#### Parcels on tiles and the platform crew

Motion shows real work (calm technology). A porter brings the cargo from its train, sets the parcel down on its tile and walks back to its pool. New cargo replaces the parcel on its tile: a tile holds one parcel. No duck stands on a tile.

| Tile state | `sl.box` | `sl.taken` | On the tile | Card |
|---|---|---|---|---|
| No data yet | 0 | none | Empty tile | "No cargo yet." |
| New | 1 | none | `cargo-new`: white parcels, blue tape (`cargo-new-sealed`: cross tape and an e-lock) | "New: the Glance shuttle takes it in 3 min." |
| Loading | 2, then 0 while a crew duck carries it | none | The new box until the pick-up, then empty | "Loading: the crew comes for it." or "Loading: the crew carries it to the Glance shuttle." |
| Delivered | 0 | the time | `cargo-old`: the wooden crate (`cargo-old-sealed`: red strap and a padlock) | "Delivered 5 min ago: Glance has it." |

The delivered crate shows only after the crew puts the parcel into the shuttle (`sl.taken`). At page load, a tile shows "delivered" when the reader is newer than the cargo.

One look for each kind of data (owner, 2026-12-19). The box on a train, the box that a porter carries and the box on a tile are the same kit box:

| Data | On a train (wagon or van) | Porter that carries it | On the tile |
|---|---|---|---|
| New | `cargo-new` | `porter-new-data` | `cargo-new` |
| New, sealed | `cargo-new-sealed` | `porter-sealed-new` | `cargo-new-sealed` |
| Delivered (old) | none: trains bring new data only | none: nobody carries delivered data | `cargo-old` |
| Delivered, sealed | none | none | `cargo-old-sealed` |

Parcels on trains (`parcelAt` in station.js, since 2026-12-19):

- The box has the tile size (the same raster, so the same night tint). A Yard wagon stacks its parcels 0.32 tiles apart (`PARCEL_H`, the height of the one kit box: one box is one parcel). A Central van shows one box in its open door.
- At the hall face the box is cut like the wagon: a clip path with the front face on a vertical line and the top face on the slant of the cut plane. The fade at the line end uses the alpha of the train.
- There is no canvas-drawn parcel any more.

The kit makes each `cargo-*` duck from the porter spec with the `show` operation: the cargo only, at its place and size in the porter box. `station.js` draws the cargo at the porter size (`1.9 * U`), with the cargo ground centre (0.7, 0.857 of the kit box) 0.12 back from the tile centre, so the line letter shows. The cargo is not mirrored. At night it gets the same tint as the ducks.

A shuttle comes only when it will take at least one parcel.

#### One rule for both pages

The station and the hall show the same facts. One pure rule in the header script (`window.NB` in `web/header.tmpl.html`, between the `due` markers) gives them from `board.json` and the clock. Both pages carry the header script, so the two answers cannot be different. `tests/logic.test.mjs` checks the rule.

| Fact | Rule | Station | Hall |
|---|---|---|---|
| Next shuttle of a platform | `NB.shuttle` | Departures panel row, pill, plaza plate (when no shuttle stands there), tile card (`NB.tileDue`) | Platform tile: text, time and countdown |
| Next line train | `NB.nextLine` | Row C "Next arrival", hall plate (scene) | Phone card "Next departure", map countdown |
| Status duck | `NB.duck` | Header | Header |
| Tab title | `tabState` | Tab | Tab |

The cargo of a tile waits when its data came in after its reader last took it (`NB.takenAt`):

| Shuttle | The reader takes the cargo | Panel row while a parcel waits |
|---|---|---|
| 1 htunteza.com | When the site writes its file (`board.json` outputs: now.json; X1 and X2 their own file) | "when the site updates" (no time) |
| 2A Glance | At the end of each widget cache period (whole periods of the cache) | "in 3 min" |
| 2B ink | At each 5 min mark | "in 3 min" |

- No parcel waits: "no cargo waits". The pill shows the soonest row ("Next: 2A · 3 min"), or "No cargo waits".
- The hall tile shows the time and a countdown only when the answer has a time.
- The next line train is the first expected run that is not past: `next_run`, or for a run that is past with no new board, `next_run` plus whole periods (`NB.nextAt`). A train that left stays on the hall board for 1 min ("DEPARTED"), but not on the phone card.
- The status duck: "delayed" when a line is late, then "maintenance" when a stop is under maintenance, then "departed" when a timed line ran in the last minute, else "on-time".

The scene follows the same rule. `due(sl)` serves `departure` (does a shuttle come?) and `loadShuttle` (which parcels go?): a parcel is due when it is on its tile and `NB.takenAt` is not older than its data. Each minute (`wallMinute`) each platform asks for a shuttle. A porter can set a parcel down after its reader took it by the data. That parcel goes with the next shuttle, at the next minute at most. The departures panel shows the data answer and not the scene state: the plaza plates show the shuttle that stands there ("Boarding now", "Arriving", "Departed").

#### The platform crew

Two crew ducks per platform load the shuttles. No lane and no tile is where they stand. The platform 2 crew loads Glance (2A) and ink (2B).

| Crew | Spots (i, j) | Way to the edge |
|---|---|---|
| Platform 1 | (13.45, 2.2), (13.45, 2.8): at the edge, past the buffer end, at the end of the cross aisle | Along the edge |
| Platform 2 | (11.4, 12.25), (13.25, 12.25): behind the last two 2A front tiles, near the P tile | Duck 1 through the gap between the last two front tiles (i = 11.4); duck 2 past the last front tile (i = 13.25). Each duck has its own way, so the two never meet there |

The platform 2 spots are in view at the first phone zoom (393 px). The old spots (past the buffer end, i = 2.2 and 2.8) were off screen on a phone.

| Step | What the crew does |
|---|---|
| The shuttle stops | `loadShuttle` (the `arrive` hook) puts one job per waiting parcel in the platform queue (`CREW[..].q`). `t.pending` counts the jobs. Glance takes only widgets whose cache expired |
| To the tile | A free crew duck walks to the edge on its own way (`via`), along the edge to the door, then the back walk to the tile |
| At the tile | It picks the parcel up (0.6 s). The tile is now empty |
| Out | It carries the parcel to the shuttle door on the out walk |
| At the door | It puts the parcel in (0.6 s); `t.pending` goes down by 1. The tile now shows the delivered carton |
| Back | It walks back along the edge and its own way to its spot |

Two loads run at a time per platform. The shuttle stays until all loads are in (90 s at most). A job for a shuttle that has left puts its parcel back to "waits".

Each porter walk is a one-way loop: out on one lane, back on another, so two porters never meet head-on. The lane tags let a duck wait behind a duck that walks the same way (`Duck.ahead`). The crew walks along the platform edge in both directions; two crew ducks of one platform can pass each other there for a moment.

| Platform | Out (tile to door) | Back (door to tile) |
|---|---|---|
| 1 | Along the lane between rows B and A (i = 11.2) to j = 3.4, then to the door at the platform edge | Along the platform edge, then into the tile (row A) or through the gap in row A next to the tile (row B) |
| 2, front row | Straight to the edge at the tile; along the edge to the end of the shuttle when the tile is past it | The same way back |
| 2, store | Out of the store on the aisle side, up the Yard carrier lane, along the front-row walkway (j = 11.9), through the out gap (ink 5.0, Glance 8.2) | Along the edge to the back gap (ink 6.6, Glance 9.8), the front-row return walkway (j = 12.45), the Yard return lane, the store row's carrier walkway |

A tap on a tile opens its card, also when the tile is empty. The card shows the line and the label, the cargo and its refresh time. It also shows the state: new (with the time of its shuttle), loading, or delivered (with the time). A tap on a delivered tile opens the card only; the follow mode follows waiting parcels only. Idle crew ducks make a small gesture every 30 to 60 s (hop, turn, look at the departure board).

#### Follow mode

A tap follows one thing, as in Mini Tokyo 3D. The camera eases to it (no easing with reduced motion) and zooms in to 110 % (or keeps a larger zoom).

| Tap on | Follows |
|---|---|
| A train or its tag, with cargo | One parcel of the train: train, porter, tile (it waits), crew duck, shuttle, until the shuttle is out of view |
| A train or its tag, without cargo (a shuttle, an empty train) | The train, until it is out of view |
| A duck that carries cargo | That parcel, from the duck on |
| A tile with a new parcel (not a delivered one) | That parcel, from the tile on |

The tap also opens the card of the followed thing under the chip. The card changes with the parcel (the train card, the duck card, the tile card). A tap on the card closes it; a tap on the chip text opens it again. Desktop hover cards stop while the follow mode is on.

The chip sits under the header, left of the zoom column. It shows the line code in the line colour, one status sentence ("Feeds · waits for the ink shuttle") and a Stop button. At the end it says "on its way to ink. Follow ends." and the button says Close.

| The user | Result |
|---|---|
| Taps Stop or Close, presses Escape, or taps empty ground | The follow mode ends; the zoom goes back to the zoom before |
| Pans or zooms (drag, pinch, wheel, +, −, Fit) | The follow mode ends; the user's view stays |

The station finds a pan by the user when the scroll position is not the one that the camera set in the last frame. The train tags are buttons, so a keyboard user can start the follow mode with Tab and Enter.

#### Station sound

The Mute button (a speaker) is raised while the sound is on, the default; pressed (`aria-pressed`, a cross on the speaker) means muted. The page keeps the choice in `localStorage` (`station2-mute`). It makes sound with Web Audio only; there are no audio files.

| Event | Sound |
|---|---|
| A Yard or line train stops | A soft chime (1.8 s); a pitch per line on a pentatonic scale from C4 (Yard, then the lines in the `COL` order) |
| A shuttle leaves | Two short notes (E5, C5) |

The volume is low. The page makes no sound while the tab is hidden. A browser starts audio only after a tap: the first tap on the page. Like the exhibition's Sound control, the pressed button sits in its shadow; on, it has a yellow fill and shows the cross.

#### Destination signs

Each portal hood has a navy LED plate (`BOARDS` entries `s1` and `s2`). They do not change the scene size.

| Sign | Text | Card (tap) |
|---|---|---|
| Platform 1 hood | "htunteza.com" and the age of `now.json` ("3 min ago") | The site update age and the shuttle state |
| Platform 2 hood | "Glance" and "ink" | The next 2A and 2B shuttles ("No cargo waits" when no parcel waits) |

At the first phone zoom the sign text is too small to read; the tap target and the card carry the data. At 110 % the platform 1 text is legible.

### The way into the departure hall

The departures panel (bottom right; a pill on a phone) ends with the link "Departure hall".
The link opens `hall.html`, a separate page with its own scroll. On a phone, Safari shows the hall under its bars and scrolls the end of the hall above the tab bar.
In the hall, the header also shows a "Station" button. On a phone the hall header shows the logo duck alone, the Station button and the clock on one line. The yellow sign under the header starts with "Departure hall" (1280 px and wider).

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

On the first load the page shows the field colour until `board.json`, `now.json` and the core ducks are in (2.5 s at most). Then the scene fades in. After the first draw, `station.js` fetches the other ducks (`ducks.json`). A duck from that bundle does not show until it is in; a visitor shows the mini duck until then.
A hidden tab draws nothing, but the tab title must stay true. So a hidden tab polls `board.json` once a minute (not `now.json`), and "Board N min old" stays true.
The scene stands still in a hidden tab (the browser gives it no frames). It goes on when the tab shows again.

After the scene is up and the browser is idle, the station fetches `hall.html`, `app.js` and `app.css` into the browser cache, so the hall opens at once.
It uses a plain `fetch`, not `<link rel=prefetch>`. Cloudflare Speed Brain answers a request with `Sec-Purpose: prefetch` from its cache only, and gives HTTP 503 when the file is not in its cache. `hall.html` has `no-cache`, so it is never in that cache.

### Preview options

| Option | Effect |
|---|---|
| `?hour=21` | The sky and light for that local hour |
| `?cond=snow` | A weather state: clear, partly, cloudy, fog, rain, sleet, snow, storm |
| `?t=-5`, `?wind=8`, `?aqi=180` | Temperature, wind speed, air quality |
| `?wet=1`, `?snow=1`, `?frost=1` | Ground amounts, 0 to 1 |
| `?lat=63.4&lon=10.4&zone=Europe/Oslo&city=…` | A different place |
| `?aurora=6`, `?holiday=Name`, `?visitors=6`, `?reduced` | Aurora, bunting, visitors, reduced motion |

### events.json (the replay data)

`board.py` writes `www/events.json` each run (temp file and rename), beside `board.json`. It is the public copy of `logs/events.jsonl` (`board/events.py` `publish`) for the replay (see "Replay"). The Worker serves `/events.json` as a data file (the same last-good and offline rule as `board.json`). The pages fetch it only when the visitor opens the replay, never for the first paint.

| Key | Content |
|---|---|
| `v` | Format version (1) |
| `from`, `to` | UTC ISO times of the window: `to` is the run time, `from` is 24 h before it |
| `s` (first column of each row) | Whole seconds from `from`. A negative value is a value line from before the window: the value at the window start |
| `c` cargo | `[s, stop id, line, name, sealed]`: a collector stop dropped data in the Yard. A sealed stop (`sealed` 1) has its wagon name |
| `a` arrival | `[s, line, name, stops, sealed]`: a train reached Central (as `board.json` `arrivals`) |
| `s` state | `[s, line id or "fib", state]`: the state from this time |
| `p` pax | `[s, file id, count]`: the passenger count of a site file (platform 1) |
| `w` wx | `[s, cond, temp, wind, band, wet, snow, frost]`: the weather that the station shows (the fields of `WX` in `station/station.js`) |

Only these fields leave the server (an allow list in `_row`). Names are cut at 40 characters. There are no paths, hosts, URLs or error texts. Size: the live log of 14 h (2026-12-19) gives 51,136 B, 7,045 B gzip; a full day is about 90 KB, 12 KB gzip.

### Replay (the tape deck)

The station can play back the last 24 h (owner pick C "Tape deck", 2026-12-20; mockup `scrubber-2026-12-20`, in the git history; the rules in this section are the current ones). The page fetches `replay.js` and `events.json` only when the visitor opens the replay.

| Part | Rule |
|---|---|
| Source | `station/replay.js`; `gen/gen_map.py` minifies it into `web/replay.js` (an ES module, loaded with `import()`) and fills in the network facts (`replay_net`). The URL with its hash is in `data-replay` on the header of both pages |
| Board at T | `boardAt(events, T, live board)`: the arrivals up to T, the line runs and states, the Yard cargo (station ages), the sealed stops by stop id, `now.json` written at the last train into Central, the passengers, the ground. The station and the hall run their own rules (`NB`) on it, as on a live poll |
| Scene | `station.js` takes the tape clock (`RP`) for `NOW`. A seek resets the scene and loads the board at T (as a fresh page load). Playing gives a new board each 30 s of tape time (as the live poll). The weather of the tape time comes from the `w` rows (`RWX`); the air box shows the band without a number |
| Header | Stays live: the live poll goes on (the age rule, the status, the tab title). The deck has its own split-flap counter |
| Look | The CCTV caption "CAM 01 · CENTRAL", the tape date and time, "PLAYBACK · 60x" or "PAUSED"; scan lines, less colour, a tracking band (still with reduced motion). Camera lost never shows during a replay |
| Offline | The tape plays on from the loaded data. LIVE then shows Camera lost as before |
| Reduced motion | The deck opens paused. Play runs as without reduced motion (1x is real time), because the live scene also moves with reduced motion |
| Hall | `hall.html?at=T`: a replay banner with LIVE under the header (in the page flow: it scrolls away and hides no content), the flap clock at T, the status "Replay of HH:MM · N ago", the board at T, and the last arrival at T marked in the arrivals log. "Station" and Escape go back to `./?at=T` |
| Link | `?at=` (UTC ISO time) on both pages opens the replay at that time, paused. The station writes it into its address when the visitor opens the hall from the replay |

Buttons (one style: Raised, `.rb` in `web/header.tmpl.html`). Two kinds. A one-shot button (zoom, Fit, Replay/Live) acts once and never stays pressed; Replay/Live shows the action that it does. A held button (Play, Mute) shows "on" as pressed (`aria-pressed`): the button sits in its shadow and has a yellow fill with navy text (the chosen speed, Sound on). A control that cannot act is disabled, not hidden.

| Control | Icon | Label | Key | Enabled when | Does |
|---|---|---|---|---|---|
| Replay (top of the zoom column, live) | clock with a back arrow | Replay | none | always | Opens the deck 1 h before the end of the tape and plays at 60x |
| Live (the same place, replay) | red dot with two waves (the strokes of the Replay clock) | Live | L | always | Closes the deck; the scene is live again |
| Speed | the varispeed fader: a ribbed cap in a dark slot, marks 1, 10, 60, 600; a 3-digit tape counter shows the speed (`060 x`); each wheel steps through the digits between, with the header clock's flap (no flap with reduced motion, as the clock) | Speed (a range control, value text "60 times") | the fader's own arrow keys | always | Sets the tape speed, 1x to 600x on a log scale, rounded to counter values (whole numbers below 100, then steps of 10). The scene runs at the tape speed: at 60x the ducks and trains move 60 times as fast; paused, they stand still. At most 1 s of scene time a frame (in steps of 0.1 s), so at 600x the moves fall behind the clock; smoke, crows and weather stay at real time |
| Play | triangle and two bars (a cassette player's play/pause key) | Play | Space | not at the end | A held key: pressed in (yellow fill) while the tape runs; a second press releases it and pauses |
| Track | none | Tape time (slider) | Left and Right: 1 min | always | A tap or a drag sets the tape time |
| Live (hall banner) | the same Live icon, no text | Live | L | always | Opens the live hall |

Icon rule: one slot has one form. The toggle slot and the hall banner show icons only (the Replay clock and the Live dot), with `aria-label` and `title`. Text is only for the speeds and Fit.

No skip buttons and no skip keys (owner, 2026-12-20: "The >> and >| buttons, I don't know the need for them", and the same for << and |<): a tap or a drag on the track and the speeds move the tape; Left and Right step 1 min.

Keys: the same on both pages where they apply (the hall has no Space). Space, Left and Right (1 min), L. They work only during a replay. On the station, Left and Right move the tape only when the track has the focus; else the arrow keys scroll the page. On the hall, Left and Right always move the tape. Space on a focused button is the key of that button. The old keys (+, −, Escape) do not change.

Deck rows, the same order on every width: the caption line (not on a phone), one control row, the 24 h track, the event line (not on a phone). The control row is the flap clock, then one grid of 4 equal columns: Play (one column, at least 44 px), then the speed fader and its tape counter (three columns). From 601 to 759 px the clock cells shrink to 20 px.

Place of the deck: 1000 px and wider, in the bottom band left of the departures panel; 601 to 999 px, in the bottom-left corner in place of the weather box (hidden in replay there; the caption line shows the tape weather, "Sun 20 Dec · 27° Partly cloudy", instead of "Replay"); 600 px or less, full width above the weather box and the folded departures panel. The scene centre stays clear. The DEPARTURE HALL box stays visible in each layout.

Text into the deck goes in as text nodes (`textContent`, `createTextNode`), never as a plain string to `append`. A Safari web extension on the owner's iPhone wraps the DOM insert methods and throws on a string ("element.nodeName.toLowerCase"); the deck update then stopped at that step: the counter kept 060, the fader did not set the speed and the caption stayed blank (2026-12-20). The event line is the last step of the update, so a failure there cannot stop the other steps.

No element covers or shows through the deck: a train tag that would sit under the deck moves up above it (`placeTags` in `station/station.js`, the same rule as two tags that meet).

### Weight

| View | Files | gzip | Budget |
|---|---|---|---|
| Station (first visit) | `index.html`, `station.js` (with the core ducks), `duck.svg` | 66,988 B (2026-12-26) | 70 KB (71,680 B) |
| Station ducks (after the first draw) | `ducks.json` | 12,449 B (2026-12-19) | 12.5 KB (12,800 B) |
| Hall (fetched when idle) | `hall.html`, `app.js`, `app.css`, `map-wide.svg` | 43,657 B (2026-12-26) | 60 KB (61,440 B) |
| Replay (when the visitor opens it) | `replay.js` (and `events.json`, a data file, about 7 to 12 KB gzip) | 8,059 B (2026-12-26) | 8 KB (8,192 B) |
| Fonts (shared) | `fonts/*.woff2` | 34 KB | 35 KB |

Two steps keep the station small. esbuild minifies `station.js` from 63 KB to 42 KB gzip. The source is one function scope, so esbuild also shortens its top-level names (2.4 KB gzip less than without the scope). `tools/sync_ducks.py` trims the kit ducks (26 KB gzip before the trim). Each path uses a relative `m` and implicit line pairs, with no `z` (a fill closes each subpath). The renders are the same to the pixel.

### Dead code guard

`tools/coverage.mjs` finds the JavaScript functions that never run. It serves a copy of `web/` with the station source
and the replay source (not minified, so the report has names), a board fixture, a now.json and the tape fixture
(`tests/fixtures/events.json`), and runs 24 fixed-time scenarios in headless
Chrome with a virtual clock and Chrome JS coverage.

| Item | Rule |
|---|---|
| Scenarios | idle, yard drop and loads, 12 drops, platform 1, both platform-2 orders, line trains with visitors, follow mode, sound on, night, late line and closed shed; offline; the replay (every deck control and key, a track drag, Live, open again, a `?at=` link, no events.json); phone 393 px and desktop 1440 px; hall on both, hall replay |
| Count | Only the outermost never-run function counts. Its inner functions are inside its bytes. |
| Allow list | `tests/coverage_allow.json`: rare paths (snow, aurora, pinch zoom, tap cards, view transition). Each entry has a reason. |
| Gate | `tests/test_coverage.py` fails when never-run bytes outside the allow list are more than `tests/coverage_baseline.json` × 1.02 + 128 B, on a page error, or on an allow entry whose function is gone. About 75 s. |
| New dead code | Remove it. Do not raise the baseline. A new rare path goes on the allow list with a reason. |

Run `node tools/coverage.mjs --top 40` to see the list.

### Ducks and the stamp

The station ducks come from the duck mascot kit (`~/Sandbox/duck_mascot/out/svg/`). The project follows the `stamp/1` format (`tools/STAMP.md`), so a resync is easy when the kit replaces a duck.

| File | Purpose |
|---|---|
| `station/ducks.json` | The kit variants the station uses in three lists (`core`, `used`, `header`), the trim size `k`, and where the kit stamp and SVGs are |
| `web/ducks-core.json` | The core bundle: the porters and the tile cargo (7 ducks). Not served: `gen/gen_map.py` puts it inside `web/station.js`, so the first draw needs no fetch |
| `web/ducks.json` | The other bundle: staff, signals, visitors and weather ducks (23). `station.js` fetches it after the first draw |
| `web/ducks/<name>.svg` | The header ducks (`on-time`, `departed`, `maintenance`, `delayed`), with the tight box. The page header has them inline |
| `stamps/duck-mascot.json` | The lock: the kit stamp at the last sync, plus `synced: {from, at}` |
| `tools/stamp.py`, `tools/STAMP.md` | The stamp/1 tool. Keep the copies identical to the other repos |
| `tools/sync_ducks.py` | `check` and `sync` for the listed ducks only |

Each duck comes once. The scene draws `on-time`, `maintenance` and `delayed` from the inline header SVG: `station.js` gives it the full kit box again (`0 0 256 256`), so the scene render is the same as the render of a bundle duck. The site serves `/ducks.json` as one file (the Worker assets since 2026-12-20; before, the Caddy allowlist), so the core ducks go inside `station.js`, not in a second served file.

1. Check: `python3 tools/sync_ducks.py check`. It says "behind" only when a listed duck changed in the kit, or a written file differs from the trimmed kit file.
2. Resync: `python3 tools/sync_ducks.py sync`. It writes the two bundles, the header ducks and the lock.
3. Run `python3 gen/gen_map.py`. `web/station.js` holds the core bundle and the hash of `web/ducks.json`, so the browser fetches the new ducks.
4. To use another kit variant, add its name to `station/ducks.json` (`used`, or `core` only when the first draw needs it), then run steps 2 and 3.

## The departure hall (hall.html)

The live design came from mockup `v2/A4` (the departure hall; in the git history). One DOM serves the desktop and the phone (switch at 760 px).

| Part | Content |
|---|---|
| Header | House-style mark, Station button, status duck, flip clock |
| Departures board | One row per timer or cron line: time, line, train name, platform lamps, remark |
| Other services | Lines with no fixed time (P, J, W, Y) |
| Platforms 1, 2A, 2B | Site, Glance, ink. Each shows its next shuttle (the station's words) and the lines that call there |
| Stat cards | Passengers, bots, on-time share, lines running |
| Network map | Framed wall map with the train-spotter duck |

- Each line has the label fields `display` (plain name), `caption` (short text) and `board` (board name, 16 characters or fewer). A public stop can have a `subtitle`.
- `Network.readers(line_id)` returns the platforms (1 site, 2 Glance, 3 ink) that read a line. The pages show them as 1, 2A and 2B (`PLATFORM_CODE`) and light the lamps from them.
- Four status ducks (`on-time`, `delayed`, `maintenance`, `departed`) show one at a time. The train-spotter duck stands on the map frame. Each duck file is 6000 bytes or less.
- The site has no `/ducks/*` path (`cf/build.mjs` copies only the public files). `gen/gen_map.py` therefore inlines the ducks: the status ducks as plain SVG in the header of both pages, the train-spotter duck as a data URI.
- The page polls `board.json` every 30 s. The remark, the status duck and the information line follow the data and the clock.
- The platform tiles, the phone card, the map countdown and the status duck use the rules of both pages (station section "One rule for both pages").

### Spacing and type

| Item | Rule |
|---|---|
| Spacing | Steps of 4 px only: 4, 8, 12, 16, 24, 32, 48, 64 |
| Colour | The shared colours are in `web/header.tmpl.html` (light and dark follow the OS). `--navy` and `--red` are blocks; `--title` and `--alert` are text colours |
| Text size | 14 px or more. Exceptions: the wall map (a poster) and the scales of the replay deck (12 px) |
| Line height | 1 for cells, chips and one-line labels. 1.2 for headings and data rows. 1.45 for text |
| Gaps | 24 px between blocks on a desktop. 8 px between cards on a phone |
| Left edge on a phone | 16 px. The text of a band and the outer edge of a card use the same edge |
| Board | When the content of the board is less than 776 px wide, the flap cells are 16 x 30 px (not 20 x 36 px). This occurs from 761 to 871 px and from 1181 to 1295 px wide. No width scrolls sideways |
| Platform tiles | The number is at the top, level with the name. Below 1024 px the number is in a yellow band above the tile, as on a phone. The code is one word: 2A, not A 2 |
| Lines and stops (phone) | The count and the age are below the line name, so a long name stays on one line |
