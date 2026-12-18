# Decisions

One row per decision, newest first. Search this file for the topic you change. The owner can undo a row with one word.

| Date | Decision | Why |
|---|---|---|
| 2026-12-19 | The station fetches the hall files with a plain `fetch` (low priority), not `<link rel=prefetch>`. | Cloudflare Speed Brain sends HTTP 503 to a prefetch request when the file is not in its cache. `hall.html` has `no-cache`, so the prefetch always failed. A plain fetch goes to the server and fills the browser cache. |
| 2026-12-19 | Speed Brain stays on for the zone. The repo does not change Cloudflare. | Speed Brain is a zone setting for all of htunteza.com. It cannot be turned off for one path. Its 503 answers are not visible to visitors. The owner decides (question in the 2026-12-19 pass report). |
| 2026-12-19 | The header is 56 px tall on a phone on both pages. The bar pads 6 px, not 8 px. | The hall header was 60 px: 8 px padding, the 44 px Station button, 8 px padding. A different height makes the shared header twitch in the view transition. |
| 2026-12-19 | The station header uses the hall's status words and turns red when the board is more than 3 min old. The station status line moved from `station.js` into the header script. | The two pages showed one header with two rules: "data N min old" on the station and "board N min old" on the hall; only the hall turned red. One rule in the header script, next to the clock and the duck. |
| 2026-12-19 | Three functions without a caller left `station.js`: `frontOf`, `bgColour`, `clipAlong_unused`. | Leftovers from earlier versions. No behaviour changes. |
| 2026-12-19 | The iOS Safari 26 claims in `docs/pages.md` carry a "Not confirmed on an iPhone" note. | Headless Chromium has no glass tab bar. Only an iPhone screenshot can confirm them. |
| 2026-12-19 | Trains bring the cargo in: yard goods and line trains come in from the diorama edge and run toward the hall. | The owner: "Shouldn't they be bring them to the station?" (2026-12-18). Commit 4ea765c. |
| 2026-12-19 | The station scene is an in-flow block (`100lvh`) that runs under the iOS tab bar. Nothing at the bottom edge is fixed. The `--edge` colour copy is gone. | The owner asked nine times (2026-12-11 to 2026-12-18) for the grass under the tab bar. Commit da76f52. |
| 2026-12-18 | The departure hall is a real page (`hall.html`) with its own scroll and a cross-document view transition. | iOS Safari cannot use the scroll of a fixed frame as the page scroll. Commit b11b419. |
