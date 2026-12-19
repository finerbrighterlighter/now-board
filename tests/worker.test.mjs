// Run: node --test tests/worker.test.mjs
// The edge Worker (cf/worker.js) with a fake origin (fetch) and a fake Cache API (caches.default).
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import worker, { DATA, LAST_GOOD } from "../cf/worker.js";

const env = { ORIGIN: "https://origin.test", ASSETS: { fetch: async r => new Response("asset " + new URL(r.url).pathname) } };
let store, origin, pending;
beforeEach(() => {
  store = new Map();
  pending = [];
  globalThis.caches = { default: {
    put: async (k, r) => { store.set(k, { body: await r.arrayBuffer(), headers: r.headers }); },
    match: async k => store.has(k) ? new Response(store.get(k).body, { headers: store.get(k).headers }) : undefined,
  } };
  origin = () => new Response('{"v":1}', { headers: { "Content-Type": "application/json", "Cache-Control": "public, max-age=15",
    "Access-Control-Allow-Origin": "https://evil.test" } });
  globalThis.fetch = async (url, init) => origin(url, init);
});
const ctx = { waitUntil: p => pending.push(p) };
async function get(path, { method = "GET", from } = {}) {
  const headers = from ? { Origin: from } : {};
  const res = await worker.fetch(new Request("https://now-edge.test" + path, { method, headers }), env, ctx);
  await Promise.all(pending);
  return res;
}

test("a data file comes from the origin with its headers and leaves a last good copy", async () => {
  const res = await get("/board.json");
  assert.equal(res.status, 200);
  assert.equal(await res.text(), '{"v":1}');
  assert.equal(res.headers.get("Cache-Control"), "public, max-age=15");
  assert.equal(res.headers.get("Content-Type"), "application/json");
  assert.equal(res.headers.get("X-Origin"), null);
  assert.ok(store.has(LAST_GOOD + "/board.json"));
});

test("CORS: the three site origins get their origin back; others and no origin get none", async () => {
  for (const o of ["https://htunteza.com", "https://www.htunteza.com", "https://beta.htunteza.com"]) {
    const res = await get("/now.json", { from: o });
    assert.equal(res.headers.get("Access-Control-Allow-Origin"), o);
    assert.equal(res.headers.get("Vary"), "Origin");
  }
  for (const o of ["https://evil.test", "https://htunteza.com.evil.test", undefined]) {
    const res = await get("/now.json", { from: o });
    assert.equal(res.headers.get("Access-Control-Allow-Origin"), null);  // also the origin's own header is gone
    assert.equal(res.headers.get("Vary"), "Origin");
  }
});

test("origin 5xx, error or timeout: the last good copy, marked offline and not stored by the browser", async () => {
  await get("/board.json");
  for (const fail of [() => new Response("bad gateway", { status: 502 }), () => { throw new TypeError("network"); },
    () => { throw new DOMException("timeout", "TimeoutError"); }]) {
    origin = fail;
    const res = await get("/board.json", { from: "https://htunteza.com" });
    assert.equal(res.status, 200);
    assert.equal(await res.text(), '{"v":1}');
    assert.equal(res.headers.get("X-Origin"), "offline");
    assert.equal(res.headers.get("Cache-Control"), "no-store");
    assert.equal(res.headers.get("Access-Control-Allow-Origin"), "https://htunteza.com");
  }
});

test("origin down and no last good copy: 503 {offline:true}", async () => {
  origin = () => new Response("", { status: 530 });
  const res = await get("/status.json");
  assert.equal(res.status, 503);
  assert.deepEqual(await res.json(), { offline: true });
  assert.equal(res.headers.get("X-Origin"), "offline");
});

test("origin 404 passes through and leaves no copy", async () => {
  origin = () => new Response("", { status: 404 });
  const res = await get("/status.json");
  assert.equal(res.status, 404);
  assert.equal(store.size, 0);
});

test("the origin fetch has a 4 s timeout and no client headers", async () => {
  let seen;
  origin = (url, init) => { seen = { url, init }; return new Response("{}"); };
  await get("/github.json", { from: "https://htunteza.com" });
  assert.equal(seen.url, "https://origin.test/github.json");
  assert.ok(seen.init.signal instanceof AbortSignal);
  assert.equal(seen.init.headers, undefined);
});

test("HEAD has no body; other methods get 405; other paths 404", async () => {
  const head = await get("/board.json", { method: "HEAD" });
  assert.equal(head.status, 200);
  assert.equal(head.body, null);
  for (const m of ["POST", "PUT", "DELETE", "OPTIONS"]) assert.equal((await get("/board.json", { method: m })).status, 405);
  assert.equal((await get("/ducks-core.json")).status, 404);
  assert.equal((await get("/board.json.bak")).status, 404);
});

test("/ is index.html from the assets (htmlHandling none)", async () => {
  assert.equal(await (await get("/")).text(), "asset /index.html");
});

test("events.json is a data file: from the origin, last good copy when the origin is down", async () => {
  origin = () => new Response('{"v":1,"c":[]}', { headers: { "Content-Type": "application/json" } });
  assert.equal(await (await get("/events.json")).text(), '{"v":1,"c":[]}');
  assert.ok(store.has(LAST_GOOD + "/events.json"));
  origin = () => new Response("", { status: 502 });
  const res = await get("/events.json");
  assert.equal(res.status, 200);
  assert.equal(res.headers.get("X-Origin"), "offline");
  assert.equal(await res.text(), '{"v":1,"c":[]}');
});

test("runWorkerFirst in cloudflare.config.ts lists the same files as DATA", () => {
  const cfg = readFileSync(new URL("../cf/cloudflare.config.ts", import.meta.url), "utf8");
  const list = JSON.parse(cfg.match(/runWorkerFirst: (\[[^\]]*\])/)[1]);
  assert.deepEqual(new Set(list), DATA);
});

test("the dist build ships no data file", () => {
  const src = readFileSync(new URL("../cf/build.mjs", import.meta.url), "utf8");
  assert.match(src, /rmSync\(DIST/);
  assert.match(src, /data files in dist/);
  for (const p of DATA) assert.ok(!src.includes('"' + p.slice(1) + '"'), p + " is in the asset list");
});
