# now.htunteza.com design evaluation (2026-12-08)

## Verdict

The page is truthful and well built, but it reads as a wiring diagram with railway decoration, not as a place. The map tries to show every wire, so it needs six stroke patterns, about 90 chevrons, three clusters of 45° labels and a 14-entry legend, and it still has no clear focal gesture. The owner's instinct is right: the departures board, the clock and the signage are the "station", and the page gives them the bottom third and the smallest type.

## Principles from references

| # | Principle | Source |
|---|---|---|
| 1 | Use only 0°, 45° and 90° segments, and space the stations evenly. The diagonals give the diagram its direction and energy. | [Smashing: transport map design](https://www.smashingmagazine.com/2017/07/transportation-map-design/), [Birman](https://ilyabirman.net/meanwhile/all/transport-map-design-part-1/) |
| 2 | A station name never touches a line. The map keeps clear space around every line (London). | Smashing, same article |
| 3 | Keep one station vocabulary: a tick two-thirds of the line width, and an interchange ring thinner than the line. | Smashing, same article |
| 4 | Keep at most about five bends per line, and enlarge the dense centre (INAT). | [Slate on Cerović](https://www.slate.com/blogs/the_eye/2014/04/09/designer_jug_cerovic_s_ambitious_quest_to_standardize_the_world_s_subway.html) |
| 5 | Colour identifies the line. A symbol that breaks the line identifies the stop. Pattern is not a third code. | [Wikipedia: Transit map](https://en.wikipedia.org/wiki/Transit_map) |
| 6 | A metaphor map works when the familiar form introduces the unfamiliar subject. It needs few lines and a strong theme for each line. | [Marginalian: tube-style maps](https://www.themarginalian.org/2010/02/08/london-tube-style-maps/) |
| 7 | Schiphol reserves yellow for flow information, uses dark grey for services, and adds pictograms and one clear typeface. One colour has one job. | Search summary of Mijksenaar's system ([Pixartprinting](https://www.pixartprinting.co.uk/blog/wayfinding-design)); the primary article did not load |
| 8 | A split-flap board is a strict grid of character cells. It stays still until a row changes, and the change draws the eye. | [Wikipedia: Split-flap display](https://en.wikipedia.org/wiki/Split-flap_display) |
| 9 | A Japanese platform sign puts the current station in the centre, the previous and next stations at the ends, and a line-colour band with a station number. | [Wikipedia: Running in board](https://en.wikipedia.org/wiki/Running_in_board) |
| 10 | The station clock is an object: one face, and a red second hand that pauses at the full minute. | [Wikipedia: Swiss railway clock](https://en.wikipedia.org/wiki/Swiss_railway_clock) |

I found no good published example of a data pipeline drawn as a metro map. The Marginalian set of metaphor maps is the closest reference.

## Problems, ranked

1. **The hierarchy is upside down.** The map takes about 920 px of the first screen. The board, which carries the "station" feeling, sits below the fold at half width, and its right half is empty navy.
2. **The map has six stroke patterns.** Solid, dashed, dotted, double, cased yellow and thin dotted spurs appear together, because four lines (G, I, X1, X2) are all navy. This breaks principle 5. `network.json` has 3 dashed, 3 dotted, 2 double and 6 solid lines.
3. **Chevrons add noise.** Every line has an arrow every 60 to 90 px and an arrowhead at the end. On dashed lines each chevron sits on a white patch, so the line looks broken (top loop P, right edge).
4. **Three label fans at 45°.** F, J and W use rotated 12.5 px names with 10 px grey codes and 10 px ages. The fans are the loudest shapes on the map and the hardest to read.
5. **Lines wrap around the perimeter.** X1 leaves its bullet in both directions and travels about 800 px around the bottom and up the right edge beside X2. The bottom 250 px band exists only for this detour.
6. **The map has no diagonals and no hero.** Mockup E had lines that converged on Central at 45°, a yellow Feeds line, and coloured captions on the lines ("FEEDS · every 10 min"). The live map is all right angles, ochre and navy, with names moved to the legend. Feeds Yard is an empty 120 × 200 px box with two words.
7. **The legend is a second diagram.** A black-bordered box with 14 lines and 7 symbols is needed because the map lost its direct labels. Sealed stations use three codes at once (hatch, dashed ring, padlock).
8. **Small failures of polish.** The ticker repeats one sentence three times. Two white cards sit on grey with a 250 px hole below them. "LINE STATUS" spans two columns. Seven chips all say ON TIME in the same white. The duck and the map flags (DELAYED, BOARDING) from the mockups are gone.

The phone layout is the strongest part. Horizontal labels, one line per card and reader badges already follow the principles. Its weak point is that the countdown and the board come after about 2,400 px of strips.

## Directions

### A. Departure hall (hall-first), medium effort

The board is the hero. Yellow sign bands with arrows and pictograms give wayfinding. The three termini become platforms 1 to 3. The map becomes "the network map on the wall", lower on the page and simplified.

```
[now] Krung Thep Aphiwat                         (clock) 18:11
== yellow sign: Departures ↓   Platforms 1-3 →   Network map ↓ ==
+--------------------------------------+-----------------------+
| DEPARTURES (full split-flap grid)    | PLATFORM 1            |
| TIME  LINE TRAIN     PLAT REMARKS    | htunteza.com          |
| 18:12 (F) FEEDS      1·2·3 BOARDING  | next: Feeds   0:47    |
| 18:15 (L) LISTENING  1    ON TIME    | calling at: 8 stops   |
| --:-- (J) //SEALED// 2·3  9m ago     +-----------------------+
| ARRIVALS (last runs, same grid)      | PLAT 2 Glance | 3 ink |
+--------------------------------------+-----------------------+
| 1,374 pax | 4,854 bots | 100% on time | 14/14 lines          |
+---------------------------------------------------------------+
| NETWORK MAP (wall poster, simplified, framed)                 |
```

- Keeps: all data, the truth of the wiring (the PLAT column states who reads), sealed rows as hatched cells (mockup D did this well), the phone strips.
- Cuts: the map as first screen, the legend box, most chevrons.
- Solves problems 1, 6, 7 and 8, and reduces 2 to 5 because the map can be simpler.

### B. Platform view, small to medium effort

One large running-in sign is the hero: previous run, current train, next train, with a line-colour band. Below it, the phone strips run as columns on desktop, like "calling at" panels. The map moves behind a "Network map" link.

```
|  ← Listening 18:10 |   F  FEEDS  boarding 0:47   | Aurora 18:15 → |
[F strip] [L strip] [H strip] [A] [D] [P] [X1] [X2] [J sealed] [W]
```

- Keeps: strips, badges, countdown. Cuts: the SVG map from the main page.
- Solves problems 1 to 7 by removal, but loses the "railway network" picture.

### C. Repair the map (Vignelli and INAT discipline), medium to large effort

The map stays the hero. All lines become solid and 10 px wide. Each line gets one colour. Lines enter Central on 45° diagonals. Collector lines run vertically so that every label is horizontal. Each line carries its own caption. The legend shrinks to four symbols. Reader lines G and I become badges at the stations (as in mockup E), not drawn lines.

- Solves problems 2 to 7. It does not solve problem 1.

### Recommendation

Build A, and apply a light version of C to the wall map (solid lines, direct captions, no perimeter loops). A matches the owner's own words, and the navy and yellow house palette already matches airport signage. A also reuses `web/app.css` board code and the strip renderer, so most work is layout.

## Quick wins

| Change | File |
|---|---|
| Set `CHEV_STEP` to about 240 and keep the arrowheads. | `gen/gen_map.py` line 28 |
| Change dashed, dotted and double lines to solid where a free colour exists. | `network.json` |
| Print the line name and schedule beside each bullet, then cut the LINES half of the legend. | `gen/gen_map.py` (`_bullet`, `_legend`) |
| Remove the padlock. The hatch already means sealed. | `gen/gen_map.py` (`_station`) |
| Remove the legend border. | `gen/gen_map.py` line 414 |
| Route X1 through the interior and remove the bottom band. | `network.json` |
| Fill Feeds Yard with content (file count, last write) or shrink it. | `gen/gen_map.py` lines 516 to 519 |
| Rotate several ticker messages, or show one static message. | `web/app.js` |
| Make the board full width and move the cards into one row of four. | `web/app.css` lines 71 and 92 |
| Dim ON TIME chips to an outline so that only BOARDING and DELAYED are filled. | `web/app.css` line 83 |
| Restore the duck and the BOARDING and DELAYED flags from mockup E. | `gen/gen_map.py`, `web/duck.svg` |
| On the phone, move the Central tile and the board above the strips. | `web/index.tmpl.html` |
