// Browser smoke test of the station page: node tests/browser_smoke.mjs <base url>
// Needs a headless Chromium on PATH and a server for web/ with a board.json and a now.json (tests/test_browser.py starts both).
// It drives the page through the DevTools protocol: open and close the departure hall in every way, check history,
// focus, inert, the paused scene and the frame; and check that preview parameters cannot inject markup.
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
  const st = async () => JSON.parse(await ev(`JSON.stringify({ open: !document.getElementById('hall').hidden, hash: location.hash,
    frame: document.getElementById('hallframe').dataset.src || '', focus: (document.activeElement || {}).id || '',
    inert: document.getElementById('view').inert, len: history.length, back: !document.getElementById('hallx').hidden })`));

  await go(BASE + '/');
  let s = await st();
  check(!s.open && !s.back && !s.inert, 'starts closed');
  check(await ev(`document.getElementById('title').textContent !== 'Central'`), 'header title from the board');
  const len0 = s.len;
  await ev(`document.getElementById('depmore').click()`); await sleep(900);
  s = await st();
  check(s.open && s.hash === '#board' && s.frame === 'hall.html?embed' && s.focus === 'hallx' && s.inert && s.back, 'opens from the panel');
  check(await ev(`new Promise(r => { const f = document.getElementById('hallframe'); const go = () => r(f.contentDocument.documentElement.classList.contains('embed') && getComputedStyle(f.contentDocument.getElementById('top')).display === 'none'); f.contentDocument && f.contentDocument.readyState === 'complete' && f.contentDocument.getElementById('top') ? go() : f.addEventListener('load', go, { once: true }); })`), 'hall is embedded without its header');
  // a hash link inside the hall scrolls without a history entry
  const lenIn = s.len;
  await ev(`document.getElementById('hallframe').contentDocument.querySelector('a[href="#platforms"]').click()`); await sleep(400);
  check((await st()).len === lenIn, 'hash link in the hall adds no history entry');
  await ev(`history.back()`); await sleep(1000);
  s = await st();
  check(!s.open && s.hash === '' && s.focus === 'depmore' && !s.inert && s.frame === 'about:blank', 'back closes and stops the frame');
  await ev(`document.getElementById('depmore').click()`); await sleep(900);
  await ev(`document.getElementById('hallframe').contentWindow.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))`); await sleep(1000);
  s = await st();
  check(!s.open && s.hash === '', 'Escape inside the hall closes it');
  await ev(`document.getElementById('depmore').click()`); await sleep(900);
  await ev(`document.getElementById('hallx').click()`); await sleep(1000);
  s = await st();
  check(!s.open && s.hash === '', 'Station button closes it');
  // close and reopen fast: the stale close timer must not hide the hall again
  await ev(`document.getElementById('depmore').click()`); await sleep(900);
  await ev(`document.getElementById('hallx').click()`); await sleep(100);
  await ev(`document.getElementById('depmore').click()`); await sleep(900);
  s = await st();
  check(s.open && s.back, 'a reopen during the close keeps the hall open');
  await ev(`document.getElementById('hallx').click()`); await sleep(1000);
  check((await st()).len <= len0 + 4, 'history does not grow without bound');

  await go(BASE + '/#map');
  s = await st();
  check(s.open && s.frame === 'hall.html?embed#map', 'an old #map link opens the hall at the map');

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
