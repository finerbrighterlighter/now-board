// now.htunteza.com on the Cloudflare edge (plan docs/plans/cloudflare-edge.md, "Edge cache design").
// Static assets serve the pages without this script. The script runs only for the data files
// (runWorkerFirst in cloudflare.config.ts) and for paths that match no asset: "/" (index.html, as htmlHandling is
// "none") and 404 for the rest.
//
// Data file: fetch it from the origin (env.ORIGIN, the oslo Caddy behind Cloudflare), 4 s timeout.
//   ok (2xx)          -> return it and keep a "last good" copy in the Cache API
//   4xx               -> return it as it is (no copy)
//   5xx, error, time  -> return the last good copy with "X-Origin: offline"; no copy -> 503 {"offline":true}

export const DATA = new Set(["/board.json", "/events.json", "/status.json", "/now.json", "/openalex.json", "/github.json"]);
export const SITE_ORIGINS = new Set(["https://htunteza.com", "https://www.htunteza.com", "https://beta.htunteza.com"]);
export const TIMEOUT_MS = 4000;
// One fixed cache key per file, the same in every Worker of the zone (the offline test Worker reads the copies of the
// preview Worker). The Cache API never serves this key to a browser.
export const LAST_GOOD = "https://now.htunteza.com/__last_good";
const KEEP_S = 7 * 86400;  // how long the last good copy stays (the Cache API can drop it earlier)

// CORS for the three site origins only; every response varies by Origin.
function cors(headers, origin) {
  headers.delete("Access-Control-Allow-Origin");
  headers.set("Vary", "Origin");
  if (SITE_ORIGINS.has(origin)) {
    headers.set("Access-Control-Allow-Origin", origin);
    headers.set("Access-Control-Expose-Headers", "X-Origin");
  }
  return headers;
}

function reply(body, status, headers, req) {
  return new Response(req.method === "HEAD" ? null : body, { status, headers: cors(headers, req.headers.get("Origin")) });
}

async function data(req, path, env, ctx) {
  const cache = caches.default;
  const key = LAST_GOOD + path;
  let res;
  try {
    // A plain GET without the client's headers: the origin answer is the same for every reader.
    res = await fetch(env.ORIGIN + path, { signal: AbortSignal.timeout(TIMEOUT_MS) });
  } catch {
    res = null;
  }
  if (res && res.status < 500) {
    const body = await res.arrayBuffer();
    const h = new Headers(res.headers);
    if (res.ok) {
      const keep = new Headers({ "Content-Type": h.get("Content-Type") || "application/json", "Cache-Control": `public, max-age=${KEEP_S}` });
      ctx.waitUntil(cache.put(key, new Response(body, { headers: keep })));
    }
    return reply(body, res.status, h, req);
  }
  const last = await cache.match(key);
  if (last) {
    // no-store: the browser asks again at the next poll and sees the origin as soon as it is back.
    const h = new Headers({ "Content-Type": last.headers.get("Content-Type"), "Cache-Control": "no-store", "X-Origin": "offline" });
    return reply(await last.arrayBuffer(), 200, h, req);
  }
  const h = new Headers({ "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store", "X-Origin": "offline" });
  return reply('{"offline":true}', 503, h, req);
}

export default {
  async fetch(req, env, ctx) {
    const path = new URL(req.url).pathname;
    if (req.method !== "GET" && req.method !== "HEAD") {
      return new Response(null, { status: 405, headers: { Allow: "GET, HEAD" } });
    }
    if (DATA.has(path)) return data(req, path, env, ctx);
    if (path === "/") return env.ASSETS.fetch(new Request(new URL("/index.html", req.url), req));
    return new Response(null, { status: 404 });  // the assets did not match: not a page of the site
  },
};
