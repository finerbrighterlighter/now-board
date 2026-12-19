// Browser smoke test of the station page: node tests/browser_smoke.mjs <base url>
// Needs a headless Chromium on PATH and a server for web/ with a board.json and a now.json (tests/test_browser.py starts both).
// It drives the pages through the DevTools protocol: go to the departure hall page and back in every way, check history
// and the old hall links; and check that preview parameters cannot inject markup.
import { spawn } from 'node:child_process';
const BASE = process.argv[2] || 'http://localhost:8768';
const port = 9300 + Math.floor(Math.random() * 600);
const ch = spawn('chromium', ['--headless', '--no-sandbox', `--remote-debugging-port=${port}`, '--window-size=1200,800', 'about:blank'], { stdio: 'ignore' });
const sleep = ms => new Promise(r => setTimeout(r, ms));
const fail = [];
const check = (ok, what) => { if (!ok) fail.push(what); };
let ws;
try {
  for (let i = 0; i < 60 && !ws; i++) {
    try { const t = await (await fetch(`http://127.0.0.1:${port}/json`)).json(); const p = t.find(x => x.type === 'page'); if (p) ws = new WebSocket(p.webSocketDebuggerUrl); } catch {}
    if (!ws) await sleep(250);
  }
  await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });
  let id = 0; const pend = new Map(); const errs = [];
  ws.onmessage = e => { const m = JSON.parse(e.data);
    if (m.id && pend.has(m.id)) { pend.get(m.id)(m); pend.delete(m.id); }
    if (m.method === 'Runtime.exceptionThrown') errs.push(m.params.exceptionDetails.text); };
  const send = (method, params = {}) => new Promise(r => { const i = ++id; pend.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
  const ev = async expr => (await send('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true })).result.result.value;
  await send('Runtime.enable');
  const go = async (url, ms = 3500) => { await send('Page.navigate', { url }); await sleep(ms); };
  const where = () => ev('location.pathname + location.hash');

  await go(BASE + '/');
  check(await ev(`document.getElementById('title').textContent !== 'Central'`), 'header title from the board');
  check(await ev(`!document.getElementById('hallframe') && !document.getElementById('tostation')`), 'the station has no hall frame and no Station link');
  const len0 = await ev('history.length');
  await ev(`document.getElementById('depmore').click()`); await sleep(1500);
  check(await where() === '/hall.html', 'the panel link opens the hall page');
  check(await ev(`document.documentElement.scrollHeight > innerHeight + 200 && document.scrollingElement.scrollHeight > innerHeight`), 'the hall scrolls as a document');
  check(await ev(`document.querySelector('.sign .here').textContent === 'Departure hall'`), 'the hall sign names the departure hall');
  // a hash link inside the hall, then the Station link: back to the station entry, not to the hash entry
  await ev(`document.querySelector('a[href="#platforms"]').click()`); await sleep(300);
  await ev(`document.getElementById('tostation').click()`); await sleep(1500);
  check(await where() === '/', 'the Station link goes back to the station');
  check(await ev('history.length') <= len0 + 2, 'the Station link goes back in history, it adds no entry');
  await ev(`document.getElementById('depmore').click()`); await sleep(1500);
  await ev(`dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))`); await sleep(1500);
  check(await where() === '/', 'Escape in the hall goes back to the station');
  await go(BASE + '/hall.html', 1500);
  await ev(`document.getElementById('tostation').click()`); await sleep(1500);
  check(await where() === '/', 'a direct visit: the Station link loads the station');

  // old links to the hall (from the time the hall was a frame on the station)
  await go('about:blank', 200); await go(BASE + '/#board', 1500);
  check(await where() === '/hall.html', 'an old #board link goes to the hall page');
  await go('about:blank', 200); await go(BASE + '/#map', 1500);
  check(await where() === '/hall.html#map', 'an old #map link goes to the hall page at the map');

  // preview parameters cannot inject markup
  await go(BASE + '/?city=%3Cimg%20src%3Dx%20onerror%3D%22window.__x%3D1%22%3E&holiday=%3Cimg%20src%3Dx%20onerror%3D%22window.__x%3D2%22%3E', 4500);
  await ev(`document.getElementById('wxbox').click()`); await sleep(500);
  check(await ev(`window.__x === undefined && !document.querySelector('#wxbox img, #tip img')`), 'no markup injection through ?city= or ?holiday=');
  check(errs.length === 0, 'no page errors: ' + errs.join(' | '));
} catch (e) {
  fail.push('harness: ' + e.message);
} finally {
  try { ws && ws.close(); } catch {}
  ch.kill();
}
if (fail.length) { console.log('FAIL\n' + fail.map(f => '  ' + f).join('\n')); process.exit(1); }
console.log('ok');
