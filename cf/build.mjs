// Copy the public pages from ../web into ./dist: the static assets of the Worker.
// Only the files that the oslo Caddyfile serves today. Not: *.tmpl.html, strip.html, ducks-core.json, ducks/, board.json.
import { cpSync, existsSync, mkdirSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { DATA } from "./worker.js";

const WEB = new URL("../web/", import.meta.url), DIST = new URL("./dist/", import.meta.url);
const PAGES = ["index.html", "hall.html"];
const ASSETS = ["station.js", "ducks.json", "replay.js", "app.js", "app.css", "map-wide.svg", "duck.svg",
  ...readdirSync(new URL("fonts/", WEB)).map(f => "fonts/" + f)];

rmSync(DIST, { recursive: true, force: true });
mkdirSync(new URL("fonts/", DIST), { recursive: true });
for (const f of [...PAGES, ...ASSETS]) cpSync(new URL(f, WEB), new URL(f, DIST));
// A data file (board.json, events.json, ...) comes from the origin through the Worker. A copy in dist would be a
// stale static asset; the build stops if one is there.
const stale = [...DATA].filter(p => existsSync(new URL("." + p, DIST)));
if (stale.length) throw new Error("data files in dist: " + stale.join(", "));

// Headers as the Caddyfile sets them: the pages revalidate, the other files keep 5 min.
writeFileSync(new URL("_headers", DIST), [
  "/*", "  X-Content-Type-Options: nosniff",
  ...["/", "/index.html", "/hall.html"].flatMap(p => [p, "  Cache-Control: no-cache"]),
  ...ASSETS.map(f => "/" + f).flatMap(p => [p, "  Cache-Control: public, max-age=300"]),
].join("\n") + "\n");
console.log(`dist: ${PAGES.length + ASSETS.length} files`);
