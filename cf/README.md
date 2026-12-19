# cf: now.htunteza.com on the Cloudflare edge

This folder holds the Cloudflare Worker for now.htunteza.com (plan `docs/plans/cloudflare-edge.md`, step 2).
Since 2026-12-20 the Worker serves now.htunteza.com (route `now.htunteza.com/*`) and the preview host `now-edge.htunteza.com`. The oslo Caddy serves only the 5 data files, to the Worker. `ops/deploy.sh` deploys the Worker.

```
browser ──► Worker now-edge
              ├─ pages: static assets (dist/, copied from ../web by build.mjs); the script does not run
              ├─ /  : the script serves index.html from the assets (htmlHandling "none")
              └─ /board.json /status.json /now.json /openalex.json /github.json  (runWorkerFirst)
                    fetch ORIGIN + path, timeout 4 s
                    2xx      → return it, keep a last good copy in the Cache API
                    4xx      → return it, no copy
                    5xx, error, timeout → last good copy + "X-Origin: offline" (no-store); no copy → 503 {"offline":true}
```

## Files

| File | What it does |
|---|---|
| `worker.js` | The script: data files, `/`, CORS, 405, 404 |
| `cloudflare.config.ts` | Worker name, preview domain, assets routing, `ORIGIN` |
| `wrangler.config.ts` | Build settings for the Wrangler bundler that `cf` runs: the assets folder `./dist` |
| `build.mjs` | Copies the public files from `../web` to `dist/` and writes `dist/_headers` (the Cache-Control values of the Caddyfile) |
| `../tests/worker.test.mjs` | Node test of `worker.js` with a fake origin and a fake Cache API |

`dist/`, `node_modules/` and `.cloudflare/` are build output. Git ignores them.

## Rules

| Rule | Value |
|---|---|
| Pages | `index.html`, `hall.html`, `station.js`, `ducks.json`, `app.js`, `app.css`, `map-wide.svg`, `duck.svg`, `fonts/*`. No other file of `web/` |
| Data files | Only the five paths in `runWorkerFirst` |
| CORS | `Access-Control-Allow-Origin` only for `https://htunteza.com`, `https://www.htunteza.com`, `https://beta.htunteza.com`. Every data response has `Vary: Origin` |
| Methods | GET and HEAD. Other methods get 405 |
| Last good copy | Cache API key `https://now.htunteza.com/__last_good/<file>`, kept up to 7 days. The Cache API keeps one copy for each Cloudflare data centre |

## Commands

Run all commands on fib, in this folder. `cf` uses the existing fib login (`cf auth whoami`).

1. Install the tools once: `npm ci`.
2. Run the test: `node --test ../tests/worker.test.mjs`.
3. Deploy the preview: `npm run deploy`. This runs `build.mjs`, then `cf deploy`.
4. Check: `curl -sI https://now-edge.htunteza.com/board.json`.

### Offline test

The production Worker has no test switch. The offline test uses a second Worker with the same code and an origin that does not resolve (`https://offline.invalid`).

1. Open the preview once, so that each data file has a last good copy: `curl -s https://now-edge.htunteza.com/board.json`.
2. Deploy the test Worker: `npm run deploy:offline`. This makes `now-edge-offline.htunteza.com`.
3. Check: `curl -sI https://now-edge-offline.htunteza.com/board.json` shows `x-origin: offline`.
4. Delete the test Worker when the test is done: `cf workers delete now-edge-offline --force`. This also removes its domain.

## Step 5: move now.htunteza.com to the Worker

The owner gives the go for this step. now.htunteza.com must be a **route**, not a custom domain:

| | Route `now.htunteza.com/*` | Custom domain now.htunteza.com |
|---|---|---|
| DNS | The tunnel CNAME stays | Cloudflare replaces it with a record that points to the Worker |
| `fetch("https://now.htunteza.com/board.json")` in the Worker | Goes to the origin (the tunnel to the oslo Caddy) | Goes to the Worker itself; there is no origin |

Source: [Routes](https://developers.cloudflare.com/workers/configuration/routing/routes/) ("Routes cannot be the target of a same-zone `fetch()` call") and [Custom Domains](https://developers.cloudflare.com/workers/configuration/routing/custom-domains/).

1. In `cloudflare.config.ts`, add to `worker`: `triggers: [triggers.fetch({ pattern: "now.htunteza.com/*", zone: "htunteza.com" })]`. Import `triggers` from `cf/config`. Keep `ORIGIN` as it is.
2. Run `npm run deploy`.
3. Check that `curl -s -o /dev/null -w '%{http_code}' https://now.htunteza.com/index.html` gives 200. The Caddy gives 404 for this path, the Worker assets give 200.
4. Check that `board.json` is live and has the CORS header for `Origin: https://htunteza.com`.
5. Remove the transform rules "now: CORS allow" and "now: CORS strip" (duck_station `ops/oslo-now/expose_now.py`). The Worker sets the CORS header now.

Done 2026-12-20.

## Rollback (after step 6)

The oslo Caddy no longer has the pages, the page handlers or CORS. To go back to the Caddy:

1. On oslo, restore the pages: `tar xzf ~/Sandbox/logs/now_board-www-before-edge-2026-12-20.tar.gz -C ~/Sandbox/now_board` (or put the `web/` rsync line back in `ops/deploy.sh` and deploy).
2. In duck_station, revert commit "now.htunteza.com: the origin serves only the data files" and run `ops/oslo-now/deploy.sh` and `ops/oslo-now/expose_now.py` with the old CORS rules (backup: `~/Sandbox/cloudflare/backup/manual/headers-before-now-cors-removal-2026-12-20.json`).
3. Remove the `triggers` line in `cloudflare.config.ts` and run `npm run deploy`.
