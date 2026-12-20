---
name: verify
description: Use after any change in now_board and before a commit. It runs the tests and the weight check, serves a copy of web/ with the test fixtures, screenshots the station and the hall, and checks the FEATURES.md rows that the change touches.
---

# Verify a change in now_board

`CLAUDE.md` wins over this file. Run every command from the repo root.

## 1. Fast checks

| Check | Command | Pass |
|---|---|---|
| Rebuild the pages, after a change to a template, `app.*`, `station/station.js`, a duck or `network.json` | `~/miniconda3/bin/conda run -n now_board python gen/gen_map.py` | No error; commit the outputs |
| Quick tests while you work (about 2 s) | `~/miniconda3/bin/conda run -n now_board python -m pytest -q --ignore=tests/test_coverage.py --ignore=tests/test_browser.py` | 0 failed |
| All tests, once before the commit (about 2 min: the coverage scenarios take 100 s, the browser smoke 20 s) | `XDG_RUNTIME_DIR=/run/user/$(id -u) systemd-run --user --scope -q -p MemoryMax=4G -p MemorySwapMax=0 -- ~/miniconda3/bin/conda run -n now_board python -m pytest -q` | 0 failed |
| Page weight | `~/miniconda3/bin/conda run -n now_board python tools/weight.py web/` | Exit 0; each total under its budget |

## 2. Serve the pages and look at them

`web/board.json` is a local sample only. Serve a copy of `web/` with the test fixtures, so that nothing in `web/` changes.

1. Copy the pages and the fixtures:
   `D=$(mktemp -d /tmp/nb-verify.XXXX); cp -r web "$D/web"; cp tests/fixtures/{browser_board,now,events}.json "$D/web/"; mv "$D/web/browser_board.json" "$D/web/board.json"`.
2. The fixture board is from 2026-12-11, so the pages show the offline state (F30). For the live state, set `generated_at` to now:
   `~/miniconda3/bin/conda run -n now_board python -c "import json,sys,datetime as d;p=sys.argv[1];b=json.load(open(p));b['generated_at']=d.datetime.now(d.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ');json.dump(b,open(p,'w'))" "$D/web/board.json"`.
3. Serve it: `~/miniconda3/bin/conda run --no-capture-output -n now_board python -m http.server 8792 -b 127.0.0.1 -d "$D/web" >/dev/null 2>&1 &`.
4. Check the files: `for u in / /hall.html /board.json /station.js /app.js /app.css /map-wide.svg; do curl -s -o /dev/null -w "$u %{http_code}\n" http://127.0.0.1:8792$u; done`. Expect `200` for each.
5. Take screenshots with deviceScaleFactor 1: the station at 1280 x 800 and 390 x 844, and the hall at 1280 x 1400.

```bash
node -e 'const pp=require(process.env.HOME+"/Sandbox/duck_station/web/node_modules/puppeteer");(async()=>{const[u,o,w,h]=process.argv.slice(1);
const b=await pp.launch({args:["--no-sandbox"]}),p=await b.newPage(),e=[];p.on("pageerror",x=>e.push(String(x)));
await p.setViewport({width:+w,height:+h,deviceScaleFactor:1});const r=await p.goto(u,{waitUntil:"load"});
await new Promise(s=>setTimeout(s,2500));await p.screenshot({path:o});console.log(r.status(),await p.title(),e);await b.close()})()' \
  http://127.0.0.1:8792/ "$D/station-1280.png" 1280 800
```

6. Read each PNG yourself. Look for the header state ("board live"), overlap, cut text and contrast.
7. Stop the server: `fuser -k 8792/tcp`. Do not use `pkill -f` with the port in the pattern: it also kills your own shell.

The URL options of F14 (`/?hour=21`, `?cond=snow`, `?reduced`) give more scenes to check. A desktop browser at 390 px does not prove F15: only an iPhone screenshot does (CLAUDE.md, "Phones").

## 3. Check the affected features

1. Map the change to FEATURES.md rows. Use the "Code" column to find each row that the changed files touch.
2. For each row, check the "Works when" result on the local copy. Show the output or the screenshot.
3. Try one input that should fail. Examples: the old fixture `generated_at` must give "no signal" (F30); a sealed station must show no value (F27); a bad preview parameter must not inject markup (`tests/browser_smoke.mjs`).
4. Rows marked `unverified (tap)` need a person on the live page. Say so in the report.
5. If the change adds, changes or removes a feature, update FEATURES.md in the same commit.

## Never

| Do not | Rule |
|---|---|
| Push | "Never push without the owner's permission"; ask before each push |
| Run `ops/deploy.sh`, `docker compose up -d` on oslo, or restart `now-board.timer` | "Deploy and rollback": it takes `now.json` down for htunteza.com |
| Edit duck_station, pixel_station or the live Caddyfile from here | "Caddy" and "Two pages" |
| Commit a `--demo` output, `web/board.json`, `.env`, `docs/local/` or `local-history/` | "Map generator", "Remote" |
| Put a value or a note for a sealed station in `board.json` | "Rules" |

This repo is public. Do not write host names, home paths or secrets here.

## Report

Give, in this order:

1. The commands that you ran, with the test counts and the weight totals.
2. The F-IDs that you checked, each with its "Works when" result and the evidence (output line or screenshot path).
3. The input that should fail, and what happened.
4. The rows that stay unverified, and why.
