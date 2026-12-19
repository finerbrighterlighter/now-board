// JS coverage of the two pages: which functions never run in the fixed-time scenarios.
// node tools/coverage.mjs [--json out.json] [--only a,b] [--top N]
//
// It copies web/ to a temp folder, puts in the station source (station/station.js, not minified, so the report has
// names), a board.json (tests/fixtures/browser_board.json, moved to the scenario clock) and a now.json (made here),
// serves it on a free port, and runs each scenario in headless Chrome with a virtual clock (seeded Math.random, manual
// requestAnimationFrame and timers: the harness of the canvas-hash runs). Chrome reports a call count per function.
// A function is "never run" when no scenario calls it. Only the outermost never-run function counts (its inner
// functions are inside its bytes). tests/coverage_allow.json lists rare-but-real paths with a reason;
// tests/test_coverage.py fails when the never-run bytes outside that list grow past tests/coverage_baseline.json.
import { createRequire } from 'node:module';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import http from 'node:http';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const require = createRequire('/home/finer/Sandbox/duck_station/web/');
const puppeteer = require('puppeteer');
const arg = (k, d) => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : d; };
const ONLY = arg('--only', '') ? new Set(arg('--only').split(',')) : null;
const TOP = +arg('--top', '25');
const FPS = +arg('--fps', '20'); // virtual frames per second: fewer frames, same paths, a faster run
const JOBS = +arg('--jobs', '6'); // pages at the same time
const BASE = Date.parse('2026-12-19T05:39:35Z'); // 12:39 in Bangkok: day

// ---- the site: web/ with the source station.js and data on the scenario clock ----
const site = fs.mkdtempSync(path.join(os.tmpdir(), 'nb-cov-'));
fs.cpSync(path.join(ROOT, 'web'), site, { recursive: true, filter: s => !s.endsWith('.tmpl.html') });
const core = fs.readFileSync(path.join(ROOT, 'web', 'ducks-core.json'), 'utf8').trim();
fs.writeFileSync(path.join(site, 'station.js'),
  fs.readFileSync(path.join(ROOT, 'station', 'station.js'), 'utf8').replaceAll('__DUCKS_V__', 'cov').replace('duckAdd(__DUCKS_CORE__)', `duckAdd(${core})`));
// the replay module: the source too (names in the report), with the network facts that gen/gen_map.py (replay_net) puts in
const nw = JSON.parse(fs.readFileSync(path.join(ROOT, 'network.json'), 'utf8'));
const net = JSON.stringify({ j: Object.fromEntries(nw.stations.filter(s => s.sealed).map(s => [s.id, s.name])),
  l: Object.fromEntries(nw.stations.map(s => [s.sealed ? s.name : s.id, s.line])) });
fs.writeFileSync(path.join(site, 'replay.js'), fs.readFileSync(path.join(ROOT, 'station', 'replay.js'), 'utf8').replace('__NET__', net));
const iso = ms => new Date(ms).toISOString().replace(/\.\d{3}Z$/, 'Z');
const board = JSON.parse(fs.readFileSync(path.join(ROOT, 'tests', 'fixtures', 'browser_board.json'), 'utf8'));
const shift = BASE - 20000 - Date.parse(board.generated_at);
const move = o => { for (const [k, v] of Object.entries(o)) {
  if (typeof v === 'string' && /^\d{4}-\d\d-\d\dT[\d:.]+Z$/.test(v)) o[k] = iso(Date.parse(v) + shift);
  else if (v && typeof v === 'object') move(v); } };
move(board);
const at = s => iso(BASE - s * 1000);
const nowJson = {
  updated_at: at(70),
  place: { ok: true, fetched_at: at(600), data: { city: 'Bangkok', zone: 'Asia/Bangkok', lat: 13.75, lon: 100.5 } },
  weather: { ok: true, fetched_at: at(300), data: { city: 'Bangkok', t: 31, cond: 'partly', wind: 4,
    sunrise: '2026-12-18T23:31:00Z', sunset: '2026-12-19T10:54:00Z' } },
  air: { ok: true, fetched_at: at(300), data: { 'Asia/Bangkok': { aqi: 88, band: 'moderate', pol: 'pm25' } } },
  holidays: { ok: true, fetched_at: at(3600), data: { country: 'TH', data: [{ date: '2026-12-31', name: "New Year's Eve" }] } },
  aurora: { ok: true, fetched_at: at(600), data: { kp: 2, likely: false, dark: false, cloud: 40 } },
};
fs.writeFileSync(path.join(site, 'board.json'), JSON.stringify(board));
// the tape (tests/fixtures/events.json, two hours of the live log) moved so that it ends with the scenario board
const events = JSON.parse(fs.readFileSync(path.join(ROOT, 'tests', 'fixtures', 'events.json'), 'utf8'));
const evShift = BASE - 20000 - Date.parse(events.to);
events.from = iso(Date.parse(events.from) + evShift); events.to = iso(Date.parse(events.to) + evShift);
fs.writeFileSync(path.join(site, 'events.json'), JSON.stringify(events));
const TAPE = iso(BASE - 20000 - 3600000); // one hour into the tape
fs.writeFileSync(path.join(site, 'now.json'), JSON.stringify(nowJson));
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json',
  '.svg': 'image/svg+xml', '.woff2': 'font/woff2' };
const srv = http.createServer((q, r) => {
  let f = path.join(site, decodeURIComponent(new URL(q.url, 'http://x').pathname));
  if (!f.startsWith(site)) { r.writeHead(403); return r.end(); }
  if (f.endsWith('/')) f += 'index.html';
  fs.readFile(f, (e, b) => { if (e) { r.writeHead(404); return r.end(); }
    r.writeHead(200, { 'content-type': TYPES[path.extname(f)] || 'application/octet-stream', 'cache-control': 'no-store' }); r.end(b); });
});
await new Promise(ok => srv.listen(0, '127.0.0.1', ok));
const URL0 = `http://127.0.0.1:${srv.address().port}/`;

// ---- the virtual clock (as the canvas-hash harness): runs in the page before any script ----
// mode (offline scenarios): 'old15' serves the board 15 min old (Camera lost; __mut brings a live board back);
// '503' answers board.json as the edge does with no last good copy (503 {"offline":true}): the page never has a board.
// 'noev': events.json answers 503 (the replay cannot open; the Replay button stays).
function clock(BASE, mode) {
  let vt = 0; const RD = Date;
  let seed = 12345; const rnd = () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  Math.random = rnd;
  class VD extends RD { constructor(...a) { if (a.length) super(...a); else super(BASE + vt); } static now() { return BASE + vt; } }
  window.Date = VD; performance.now = () => vt;
  let raf = [], rid = 0; window.requestAnimationFrame = f => { raf.push([++rid, f]); return rid; }; window.cancelAnimationFrame = id => { raf = raf.filter(x => x[0] !== id); };
  let timers = [], tid = 0;
  window.setTimeout = (f, ms = 0, ...a) => { timers.push({ id: ++tid, at: vt + (+ms || 0), f, a }); return tid; };
  window.setInterval = (f, ms = 0, ...a) => { timers.push({ id: ++tid, at: vt + (+ms || 0), f, a, every: Math.max(1, +ms || 0) }); return tid; };
  window.clearTimeout = window.clearInterval = id => { timers = timers.filter(x => x.id !== id); };
  const RF = window.fetch.bind(window), keep = {};
  window.fetch = (u, o) => { const k = String(u).split('?')[0];
    if (mode === 'noev' && /events\.json$/.test(k)) return Promise.resolve({ ok: false, status: 503, json: () => Promise.resolve({ offline: true }) });
    if (!/(board|now)\.json$/.test(k)) return RF(u, o);
    const res = (t, status = 200) => ({ ok: status < 300, status, headers: new Headers(), json: () => Promise.resolve(JSON.parse(t)) });
    if (mode === '503' && /board\.json$/.test(k)) return Promise.resolve(res('{"offline":true}', 503));
    if (keep[k] != null) return Promise.resolve(res(keep[k]));
    return RF(u, o).then(r => r.text().then(t => {
      if (mode === 'old15' && /board\.json$/.test(k)) { const bb = JSON.parse(t); bb.generated_at = new Date(Date.parse(bb.generated_at) - 900000).toISOString(); t = JSON.stringify(bb); }
      keep[k] = t; return res(t); })); };
  window.__mut = f => { const k = Object.keys(keep).find(x => /board\.json$/.test(x)); const bb = JSON.parse(keep[k]); const dt = (Date.now() - Date.parse(bb.generated_at)) / 1000;
    for (const x of [...bb.stations, ...bb.sealed, ...bb.outputs]) if (x.age_s != null) x.age_s += dt;
    f(bb); bb.generated_at = new Date().toISOString(); keep[k] = JSON.stringify(bb); };
  window.__step = (n, ms) => {
    for (let k = 0; k < n; k++) {
      vt += ms;
      for (;;) {
        const due = timers.filter(x => x.at <= vt).sort((a, c) => a.at - c.at || a.id - c.id)[0]; if (!due) break;
        if (due.every) due.at += due.every; else timers = timers.filter(x => x !== due);
        try { typeof due.f === 'function' ? due.f(...due.a) : 0; } catch (e) { console.error('timer ' + e.message); }
      }
      const q = raf; raf = []; for (const [, f] of q) f(vt);
    }
  };
}

// ---- scenarios: {page, w, h, qs, secs, at: {second: async page => ...}} ----
const ev = s => async p => p.evaluate(s);
const drops = list => ev(`PS.yardArrival(${JSON.stringify(list)}.map(([name, slots]) => ({ name, slots, at: Date.now() })))`);
const YARD5 = [['F01', ['p3:Feeds']], ['F08', ['p2:Cloudflare']], ['A01', ['p2:Aurora']], ['X01', ['p2:OpenAlex', 'p3:OpenAlex']], ['Tailscale', ['p2:Tailscale']]];
const arrive = (line, origin) => ev(`PS.lineArrival(${JSON.stringify(line)}, { at: new Date().toISOString(), origin: ${JSON.stringify(origin)}, stops: 2 })`);
const click = sel => ev(`(() => { const e = document.querySelector(${JSON.stringify(sel)}); e && e.click(); })()`);
const key = k => ev(`(document.activeElement || document.body).dispatchEvent(new KeyboardEvent('keydown', { key: ${JSON.stringify(k)}, bubbles: true }))`); // no focus needed (pages run side by side)
const sweep = async p => { // the mouse over a grid of the view (hover cards on ducks, tiles, trains, boards, crows), then taps
  const { w, h } = await p.evaluate(() => ({ w: innerWidth, h: innerHeight }));
  for (let y = 0.15; y < 0.95; y += 0.07) for (let x = 0.04; x < 1; x += 0.04) await p.mouse.move(x * w, y * h);
  for (const [x, y] of [[0.5, 0.5], [0.3, 0.6], [0.7, 0.4], [0.5, 0.3]]) await p.mouse.click(x * w, y * h);
};
const wait = sel => async p => p.waitForSelector(sel, { timeout: 5000 }); // real time: the module and events.json load
const skey = k => ev(`dispatchEvent(new KeyboardEvent('keydown', { key: ${JSON.stringify(k)}, shiftKey: true, bubbles: true }))`);
const drag = async p => { const r = await p.evaluate(() => { const b = document.getElementById('rptk').getBoundingClientRect(); return [b.left, b.top, b.width, b.height]; });
  await p.mouse.move(r[0] + r[2] * 0.3, r[1] + r[3] / 2); await p.mouse.down(); await p.mouse.move(r[0] + r[2] * 0.6, r[1] + r[3] / 2, { steps: 4 }); await p.mouse.up(); };
const toHall = ev(`(() => { const a = document.getElementById('depmore'); a.addEventListener('click', e => e.preventDefault(), { once: true }); a.click(); })()`);
const LATE = `__mut(bb => { bb.lines[0].state = 'late'; bb.lines[1].state = 'maintenance'; bb.fib = 'closed'; })`; // a late line, maintenance, fib shed closed
const D = { page: 'station', w: 1440, h: 900, dpr: 1, secs: 60 };
const PH = { w: 393, h: 852, dpr: 2, mobile: true };
const SCEN = {
  idle: { ...D, secs: 90, at: { 40: ev(LATE) } },
  'idle-393': { ...D, ...PH, secs: 60 },
  yard: { ...D, secs: 150, at: { 5: drops(YARD5) } },
  'yard12-393': { ...D, ...PH, secs: 120, at: { 2: drops(Array.from({ length: 12 }, (_, k) => ['D' + k, [k % 2 ? 'p3:Feeds' : 'p2:Cloudflare']])) } },
  p1: { ...D, secs: 120, at: {
    5: ev(`__mut(bb => { const t = new Date().toISOString(); bb.arrivals.unshift({ at: t, line: 'L', origin: 'Koito', stops: 1 }, { at: t, line: 'X2', origin: 'GitHub', stops: 1 }); bb.passengers_today = (bb.passengers_today || 0) + 3; })`),
    90: ev(`__mut(bb => { for (const o of bb.outputs) o.age_s = 0; })`) } },
  'p2-glance-first': { ...D, at: { 0: ev(`PS.departure('p2')`), 4.5: ev(`PS.departure('p3')`), 6: ev(`PS.departure('p1')`), 9: ev(`PS.departure('p2')`) } },
  'p2-ink-first': { ...D, at: { 0: ev(`PS.departure('p3')`), 6: ev(`PS.departure('p2')`), 7: ev(`PS.departure('p2')`), 20: ev(`PS.departure('p1')`) } },
  lines: { ...D, qs: 'visitors=3', at: { 0: arrive('F', 'Feeds Yard'), 2: arrive('L', 'Koito'), 30: arrive('F', 'Feeds Yard') } },
  follow: { ...D, secs: 70, at: { 1: arrive('X2', 'GitHub'), 2: drops(YARD5.slice(0, 2)), 4: click('.ttag'), 6: click('#folt'), 8: click('#folt'),
    12: click('#fols'), 20: sweep, 24: click('#wxbox'), 25: click('#tip'), 26: click('#zin'), 27: click('#zout'), 28: click('#zfit'),
    29: key('+'), 30: key('-'), 31: key('Escape'), 32: click('#dephd'), 33: click('#dephd') } },
  'follow-393': { ...D, ...PH, secs: 50, at: { 1: arrive('F', 'Feeds Yard'), 3: click('.ttag'), 10: click('#fols'), 12: click('#dephd'), 14: click('#wxbox') } },
  sound: { ...D, at: { 1: click('#zsnd'), 2: arrive('L', 'Koito'), 4: ev(`PS.departure('p1')`), 30: click('#zsnd') } },
  night: { ...D, qs: 'hour=22', secs: 60, at: { 3: drops(YARD5.slice(0, 2)) } },
  'night-393': { ...D, ...PH, qs: 'hour=22', secs: 40 },
  hall: { ...D, page: 'hall', secs: 70, stay: true, at: { 3: click('a[href="#platforms"]'), 5: click('a[href="#map"]'), 10: key('Tab'),
    11: async p => p.mouse.click(5, 300), 60: key('Escape'), 62: click('#tostation') } }, // the way back; stay blocks the load
  'hall-393': { ...D, ...PH, page: 'hall', secs: 70, at: { 3: click('#fullmap'), 5: click('#fullmap'), 7: click('#other summary'), 8: click('#arrivals summary'), 30: ev(LATE) } },
  // offline (Camera lost, hall OFFLINE): a board 15 min old, a zoom on the still scene, then a live board (the poll at 60 s)
  offline: { ...D, mode: 'old15', secs: 75, at: { 5: click('#zin'), 40: ev(`__mut(() => {})`) } },
  'offline-503-393': { ...D, ...PH, mode: '503', secs: 20 },
  'hall-offline': { ...D, page: 'hall', mode: 'old15', secs: 75, at: { 40: ev(`__mut(() => {})`) } },
  'hall-offline-503': { ...D, ...PH, page: 'hall', mode: '503', secs: 10 },
  // replay (the tape deck): open, every control and key, a drag on the track, the way to the hall, Live, open again
  replay: { ...D, secs: 90, at: { 2: click('#zrp'), 2.5: wait('#deck'), 6: click('#rpg'), 7: key('ArrowLeft'), 8: skey('ArrowLeft'), 9: key('['),
    10: key(']'), 11: click('#rpp'), 12: click('#rpn'), 13: click('#rpb'), 14: click('#rpf'), 15: click('[data-s="600"]'), 15.5: ev('document.activeElement.blur()'), 16: key(' '),
    30: click('#rpf'), 31: drag, 33: toHall, 34: key('Escape'), 36: click('[data-s="1"]'), 40: key('l'), 44: click('#zrp'), 44.5: wait('#deck'), 60: click('#zrp') } },
  'replay-393': { ...D, ...PH, secs: 40, at: { 2: click('#zrp'), 2.5: wait('#deck'), 5: click('#dephd'), 20: key('L') } },
  'replay-noev': { ...D, mode: 'noev', secs: 10, at: { 2: click('#zrp') } },
  'replay-at': { ...D, qs: 'at=' + TAPE, secs: 30, at: { 4: wait('#deck') } },
  'hall-replay': { ...D, ...PH, page: 'hall', qs: 'at=' + TAPE, secs: 20, stay: true, at: { 2: wait('.rpb'), 3: key('ArrowRight'), 4: skey('ArrowLeft'),
    5: key('['), 6: key(']'), 8: key('l') } },
};

// ---- run ----
const ARGS = ['--no-sandbox', '--autoplay-policy=no-user-gesture-required'];
// headless Chrome has no mouse (hover: none); the desktop browser gets one, the phone browser keeps touch only
const desk = await puppeteer.launch({ headless: true, args: [...ARGS, '--blink-settings=primaryHoverType=2,availableHoverTypes=2,primaryPointerType=4,availablePointerTypes=4'] });
const phone = await puppeteer.launch({ headless: true, args: ARGS });
const errors = [];
async function run(name, s) {
  const p = await (s.mobile ? phone : desk).newPage();
  p.on('pageerror', e => errors.push(`${name}: ${e.message}`));
  p.on('console', m => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) errors.push(`${name}: ${m.text()}`); });
  await p.setViewport({ width: s.w, height: s.h, deviceScaleFactor: s.dpr, isMobile: !!s.mobile, hasTouch: !!s.mobile });
  await p.evaluateOnNewDocument(clock, BASE, s.mode || '');
  await p.coverage.startJSCoverage({ resetOnNavigation: false, includeRawScriptCoverage: true, useBlockCoverage: false });
  if (s.stay) { // the page must not leave: Chrome drops the coverage of a page that navigated away
    await p.setRequestInterception(true); let first = true;
    p.on('request', r => { if (r.isNavigationRequest() && r.frame() === p.mainFrame() && !first) return r.abort('aborted'); if (r.isNavigationRequest()) first = false; r.continue(); });
  }
  await p.goto(URL0 + (s.page === 'hall' ? 'hall.html' : '') + (s.qs ? '?' + s.qs : ''), { waitUntil: 'networkidle0' });
  await new Promise(ok => setTimeout(ok, 1500)); // fonts and the deferred scripts
  const step = n => p.evaluate((n, ms) => __step(n, ms), n, 1000 / FPS);
  try { await step(FPS / 2); } catch (e) { errors.push(`${name}: first frames: ${e.message.split('\n')[0]}`); }
  const keys = Object.keys(s.at || {}).map(Number).sort((a, b) => a - b);
  let ki = 0;
  const Q = Math.max(1, Math.round(FPS / 4)); // a quarter second
  for (let fr = 0; fr <= s.secs * FPS; fr += Q) {
    while (ki < keys.length && keys[ki] <= fr / FPS + 1e-9) { if (process.env.COV_DEBUG) console.error(name, keys[ki], p.url()); try { await s.at[keys[ki]](p); } catch (e) { errors.push(`${name}: step ${keys[ki]}: ${e.message}`); } ki++; }
    try { await step(Q); } catch (e) {
      if (/context was destroyed/.test(e.message)) { await new Promise(ok => setTimeout(ok, 1500)); continue; } // a step navigated
      errors.push(`${name}: frame ${fr}: ${e.message.split('\n')[0]}`); break;
    }
  }
  const cov = await p.coverage.stopJSCoverage();
  await p.close();
  return { name, page: s.page, cov };
}
const names = Object.keys(SCEN).filter(n => !ONLY || ONLY.has(n));
const runs = [];
const todo = [...names];
await Promise.all(Array.from({ length: JOBS }, async () => { while (todo.length) { const n = todo.shift(); runs.push(await run(n, SCEN[n])); } }));
runs.sort((a, b) => names.indexOf(a.name) - names.indexOf(b.name));
await desk.close(); await phone.close();
srv.close();
fs.rmSync(site, { recursive: true, force: true });

// ---- merge: one entry per script text; a function ran when any scenario ran it ----
const scripts = new Map(); // text hash -> {label, text, fns: Map("s:e" -> {name, s, e, ran})}
for (const r of runs) for (const c of r.cov) {
  const raw = c.rawScriptCoverage; if (!raw) continue;
  const u = new URL(raw.url || c.url, URL0).pathname;
  if (!/\.js$/.test(u) && !/(^\/$|\.html$)/.test(u)) continue;
  const h = crypto.createHash('sha1').update(c.text).digest('hex');
  let S = scripts.get(h);
  if (!S) {
    const inline = !/\.js$/.test(u), m = c.text.match(/\/\*\s*([^*]{0,60})/);
    const named = [['window.NB =', 'header.tmpl.html (inline)'], ['It reads the board that station.js', 'station.tmpl.html header (inline)']].find(([k]) => c.text.includes(k));
    S = { file: !inline ? path.basename(u) : named ? named[1] : `inline: ${(m ? m[1] : c.text.slice(0, 40)).replace(/\s+/g, ' ').trim().slice(0, 48)}`,
      pages: new Set(), text: c.text, fns: new Map() };
    scripts.set(h, S);
  }
  S.pages.add(r.page);
  for (const f of raw.functions) {
    const g = f.ranges[0], k = g.startOffset + ':' + g.endOffset;
    const e = S.fns.get(k) || { name: f.functionName, s: g.startOffset, e: g.endOffset, ran: false };
    e.ran = e.ran || g.count > 0; S.fns.set(k, e);
  }
}
const allow = JSON.parse(fs.readFileSync(path.join(ROOT, 'tests', 'coverage_allow.json'), 'utf8'));
const lineOf = (t, o) => t.slice(0, o).split('\n').length;
const files = {}, seen = new Set();
for (const S of scripts.values()) {
  const fns = [...S.fns.values()].sort((a, b) => a.s - b.s || b.e - a.e);
  const parent = f => { let best = null; for (const g of fns) if (g !== f && g.s <= f.s && g.e >= f.e && (g.s < f.s || g.e > f.e) && (!best || g.e - g.s < best.e - best.s)) best = g; return best; };
  const label = f => { if (f.name) return f.name; const pa = parent(f);
    return `${pa && pa.name ? pa.name : '(top)'}/${S.text.slice(f.s, f.s + 28).replace(/\s+/g, ' ')}`; };
  const out = [];
  for (const f of fns) {
    if (f.ran) continue;
    const pa = parent(f); if (pa && !pa.ran) continue; // inside a never-run function: counted there
    const lb = label(f), a = allow.find(x => x.file === S.file && x.fn === lb);
    if (a) seen.add(a);
    out.push({ fn: lb, line: lineOf(S.text, f.s), bytes: f.e - f.s, allowed: !!a });
  }
  out.sort((a, b) => b.bytes - a.bytes);
  const sum = xs => xs.reduce((n, x) => n + x.bytes, 0);
  files[S.file] = { pages: [...S.pages].sort(), bytes: S.text.length, never: sum(out), allowed: sum(out.filter(x => x.allowed)),
    unallowed: sum(out.filter(x => !x.allowed)), functions: out };
}
const stale = allow.filter(a => !seen.has(a)).map(a => `${a.file} :: ${a.fn}`);
const report = { scenarios: runs.map(r => r.name), errors, stale_allow: stale, files };
const jp = arg('--json', ''); if (jp) fs.writeFileSync(jp, JSON.stringify(report, null, 1));
for (const [f, r] of Object.entries(files)) {
  console.log(`\n${f} [${r.pages.join(',')}] ${r.bytes} B: never run ${r.never} B (allowed ${r.allowed}, not allowed ${r.unallowed})`);
  for (const x of r.functions.slice(0, TOP)) console.log(`  ${String(x.bytes).padStart(6)}  ${x.allowed ? 'allow' : '     '}  L${x.line}  ${x.fn}`);
}
console.log(`\nscenarios ${runs.length}; page errors ${errors.length}${errors.length ? ': ' + errors.slice(0, 5).join(' | ') : ''}; stale allow entries ${stale.length}${stale.length ? ': ' + stale.join(' | ') : ''}`);
