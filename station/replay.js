/* now_board replay (docs/pages.md "Replay"): the tape deck of the station and the replay of the departure hall.
   The pages load this module only when the visitor opens the replay (the Replay button, or a link with ?at=); it fetches
   events.json then. Never on the first paint. gen/gen_map.py minifies it into web/replay.js and fills in NET.
   The pure part (load, boardAt, wxAt, lastEvent) has no DOM: tests/replay.test.mjs runs it. */
const NET = __NET__; // from network.json: j (sealed collector stop id -> station name), l (station key -> line)
const M = 60000, H = 60 * M;
// Speed: the varispeed fader (owner, 2026-12-20: "cassette inspired"). Fader value 0..100 on a log scale from 1x to 600x;
// the speed is rounded to a counter value (whole numbers below 100, then 10s), so 10x, 60x and 600x sit on the marks.
export const SMAX = 600, MARKS = [1, 10, 60, 600];
export const toSpeed = v => { const s = SMAX ** (Math.min(100, Math.max(0, v)) / 100); return s < 99.5 ? Math.round(s) : Math.round(s / 10) * 10; };
export const fromSpeed = s => Math.round(Math.log(s) / Math.log(SMAX) * 100);
const OWN = { 'openalex.json': 'X1', 'github.json': 'X2' }; // these lines write their own file; the others now.json

// ================= pure: the board at a tape time =================
const iso = t => new Date(t).toISOString().replace(/\.\d+Z$/, 'Z');
const sec = (T, t) => (t == null ? null : Math.round((T - t) / 1000));
// the last row at or before T (rows sorted by time) that passes f
function last(rows, T, f) { let o = null; for (const r of rows) { if (r[0] > T) break; if (!f || f(r)) o = r; } return o; }

// events.json -> rows with times in ms, sorted. first: the first run of the log (no record before it).
export function load(ev) {
  const t0 = Date.parse(ev.from), by = k => (ev[k] || []).map(r => [t0 + r[0] * 1000, ...r.slice(1)]).sort((a, b) => a[0] - b[0]);
  const E = { from: t0, to: Date.parse(ev.to), a: by('a'), c: by('c'), s: by('s'), p: by('p'), w: by('w') };
  const runs = [...E.s, ...E.p, ...E.w].map(r => r[0]).filter(t => t >= t0);
  E.first = runs.length ? Math.min(...runs) : t0;
  return E;
}

// board.json as it was at T: the live board (base) gives the fixed parts (lines, stations, names); the events give
// the line states, the arrivals, the Yard cargo, the passengers and the ground. The same input as a live poll, so the
// station and the hall run their own rules on it (NB in the header script).
export function boardAt(E, T, base) {
  const b = JSON.parse(JSON.stringify(base));
  b.generated_at = iso(T); b.ticker = [];
  const arr = E.a.filter(r => r[0] <= T).reverse(); // newest first
  b.arrivals = arr.slice(0, 10).map(r => ({ at: iso(r[0]), line: r[1], origin: r[2], stops: r[3], ...(r[4] ? { sealed: true } : {}) }));
  const lastA = id => { const r = arr.find(x => x[1] === id); return r ? r[0] : null; }, state = {};
  for (const l of b.lines || []) {
    const s = last(E.s, T, r => r[1] === l.id); if (s) l.state = s[2];
    state[l.id] = l.state;
    const p = 1000 * (l.every_s || Math.max(0, (Date.parse(l.next_run) - Date.parse(l.last_run)) / 1000) || 0), la = lastA(l.id);
    let nx = null;
    if (la != null) nx = p ? la + p : null;
    else if (p && l.next_run) { nx = Date.parse(l.next_run); nx -= Math.floor((nx - T) / p) * p; } // the timetable run after T
    l.last_run = la == null ? null : iso(la); l.next_run = nx == null || isNaN(nx) ? null : iso(nx);
    l.train = la != null && p ? Math.min(1, (T - la) / p) : null;
    if (Array.isArray(l.loaded)) { // the stops whose data reached the Yard after the last train
      l.loaded = [];
      for (const r of E.c) if (r[2] === l.id && r[0] <= T && (la == null || r[0] > la) && !l.loaded.includes(r[1])) l.loaded.push(r[1]);
    }
  }
  const fib = last(E.s, T, r => r[1] === 'fib'); if (fib) b.fib = fib[2];
  for (const s of b.stations || []) { // a collector stop: its last drop; any other stop: the last train of its line
    const c = last(E.c, T, r => r[1] === s.id), line = NET.l[s.id];
    s.age_s = sec(T, c ? c[0] : lastA(line));
    if (state[line] === 'fresh') s.state = 'fresh';
  }
  for (const s of b.sealed || []) {
    const c = last(E.c, T, r => NET.j[r[1]] === s.station);
    s.age_s = sec(T, c ? c[0] : lastA(NET.l[s.station]));
  }
  const site = arr.find(r => !Object.values(OWN).includes(r[1])); // now.py writes now.json when a train comes in
  for (const o of b.outputs || []) {
    o.age_s = sec(T, OWN[o.id] ? lastA(OWN[o.id]) : site ? site[0] : null);
    const p = last(E.p, T, r => r[1] === o.id); if (p) o.passengers = p[2];
  }
  const pax = (b.outputs || []).map(o => o.passengers).filter(n => typeof n === 'number');
  b.passengers_today = pax.length ? pax.reduce((x, y) => x + y, 0) : null;
  const w = last(E.w, T); if (w) b.surface = { wet: w[5], snow: w[6], frost: w[7] };
  return b;
}
// the weather that the station showed at T (the WX fields), or null before the first record. No air number: the log
// keeps the band only.
export function wxAt(E, T) {
  const w = last(E.w, T);
  return w && { cond: w[1], t: w[2], wind: w[3], band: w[4], aqi: null, wet: w[5], snow: w[6], frost: w[7], wAge: 0 };
}
// the newest train or drop at or before T: { t, line, text }
export function lastEvent(E, T) {
  const a = last(E.a, T), c = last(E.c, T), r = a && (!c || a[0] >= c[0]) ? a : c;
  return r && (r === a ? { t: r[0], line: r[1], text: `${r[2]} arrived at C` } : { t: r[0], line: r[2], text: `${r[3]} dropped at Y` });
}

// ================= the page part =================
const $ = id => document.getElementById(id);
const RED = typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;
async function fetchEvents() {
  const r = await fetch('events.json', { cache: 'no-store' });
  if (!r.ok) throw new Error('events.json ' + r.status);
  return load(await r.json());
}
function fmt(zone) {
  const o = { timeZone: zone || 'UTC', hourCycle: 'h23' };
  let hm, day, full;
  try {
    hm = new Intl.DateTimeFormat('en-GB', { ...o, hour: '2-digit', minute: '2-digit' });
    day = new Intl.DateTimeFormat('en-GB', { ...o, weekday: 'short', day: 'numeric', month: 'short' });
    full = new Intl.DateTimeFormat('sv-SE', { ...o, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit' });
  } catch (e) { return fmt('UTC'); }
  return { hm: t => hm.format(t).replace(/[^\d:]/g, ''), day: t => day.format(t), full: t => full.format(t) };
}
const ago = ms => { const m = Math.max(0, Math.round(ms / M)); return m < 1 ? 'now' : m < 60 ? `${m} min ago` : `${Math.floor(m / 60)} h ${m % 60} min ago`; };
const atParam = T => iso(T);
// Keys of both pages (docs/pages.md "Replay"): Space play or pause (station), Left and Right 1 min, L live. No skip
// buttons or keys (owner, 2026-12-20): the track (a tap or a drag) moves the tape; the speed fader keeps its own arrow keys. Space on a focused button is the button's own key.
function keys(act) {
  addEventListener('keydown', e => {
    if (e.ctrlKey || e.metaKey || e.altKey || !act.on()) return;
    const k = e.key, btn = /^(BUTTON|A)$/.test(e.target.tagName);
    if (k === ' ' && !btn && act.toggle) act.toggle();
    else if ((k === 'ArrowLeft' || k === 'ArrowRight') && (!act.track || e.target.id === act.track)) act.step(k === 'ArrowLeft' ? -M : M); // station: else the arrows scroll the page
    else if (k === 'l' || k === 'L') act.live();
    else return;
    e.preventDefault();
  });
}
const ICON = { // 24 px, fill currentColor: as the Sound icon of the zoom column
  play: '<path d="M6 4l14 8-14 8z"/>', pp: '<path d="M1.5 5l9.5 7-9.5 7zM14 5h3v14h-3zM19.5 5h3v14h-3z"/>', pause: '<path d="M5 4h5v16H5zM14 4h5v16h-5z"/>',
  // Live: the REC dot (red, ringed as in the Camera lost caption) with two waves; the strokes of the Replay clock (2.2)
  live: '<circle cx="12" cy="12" r="3.6" fill="#BA0C2F" stroke="currentColor" stroke-width="2"/><path d="M7.5 7.5a6.4 6.4 0 0 0 0 9M16.5 7.5a6.4 6.4 0 0 1 0 9M4.6 4.6a10.5 10.5 0 0 0 0 14.8M19.4 4.6a10.5 10.5 0 0 1 0 14.8" fill="none" stroke="currentColor" stroke-width="2.2"/>',
};
const svg = k => `<svg viewBox="0 0 24 24" aria-hidden="true" fill="currentColor">${ICON[k]}</svg>`;
function css(text) { const s = document.createElement('style'); s.textContent = text; document.head.appendChild(s); }

const DECK_CSS = `
html.rp #off{display:none}
html.rp #cv,html.rp #wx{filter:saturate(.55) contrast(1.06) sepia(.12)}
html.rp #hud{display:block}html.rp #tip:not([hidden]){display:flex}
html.rp .fol{top:calc(var(--hh) + 84px)}
#rpcam{position:absolute;inset:var(--hh) 0 0;z-index:6;pointer-events:none;overflow:hidden}
#rpcam::before,#rpcam::after{content:"";position:absolute;inset:0}
#rpcam::before{background:repeating-linear-gradient(0deg,rgba(0,0,0,.16) 0 1px,transparent 1px 3px)}
#rpcam::after{background:radial-gradient(ellipse at center,transparent 55%,rgba(0,0,0,.35) 100%)}
#rpcam i{position:absolute;left:0;right:0;top:70%;height:12px;background:linear-gradient(0deg,transparent,rgba(255,255,255,.2),transparent);animation:rptrk 7s linear infinite}
@keyframes rptrk{from{top:105%}to{top:-5%}}
#rpcam p{position:absolute;z-index:1;left:calc(14px + var(--sal));top:14px;margin:0;color:#fff;font:700 15px/1.4 var(--mono);text-shadow:0 0 2px #000,1px 1px 0 #000;letter-spacing:.04em}
#rpcam p svg{width:12px;height:12px;margin-right:6px;vertical-align:-1px}
#deck{position:fixed;z-index:8;right:calc(28px + 270px + var(--sar));bottom:max(12px,var(--sab));width:440px;padding:9px 14px 11px;border-left:4px solid var(--yellow);background:rgba(0,32,91,.9);color:#fff;font:400 14px/1.3 var(--sans);touch-action:none}
#deck .dh{display:flex;justify-content:space-between;gap:8px;margin:0;font:700 14px/1.2 var(--sans);letter-spacing:.04em;text-transform:uppercase;color:var(--dim)}
#deck .dh span{font-weight:400;letter-spacing:0;text-transform:none}
#deck #rpwh{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#deck .g{display:grid;grid-template-columns:auto repeat(4,minmax(44px,1fr));gap:8px;align-items:center;margin-top:10px}
#deck .sp{display:contents}
#deck .g .rb{width:auto;padding:0 4px}
#deck .cs{grid-column:span 3;display:flex;align-items:center;gap:10px;min-width:0}
#deck .rl{position:relative;flex:1;min-width:60px;height:44px}
#deck .rl::before{content:"";position:absolute;left:0;right:0;top:12px;height:8px;background:#050c22;box-shadow:inset 0 2px 2px #000c,0 1px 0 #fff4}
#deck .sc{position:absolute;left:11px;right:11px;top:34px}
#deck .tc{position:absolute;font:700 9px/1 var(--mono);font-style:normal;color:var(--dim);transform:translateX(-50%)}
#deck .tc::before{content:"";position:absolute;left:50%;top:-6px;width:1px;height:5px;background:var(--dim)}
#deck .rl input{position:absolute;inset:0;width:100%;height:100%;margin:0;background:none;-webkit-appearance:none;appearance:none;cursor:pointer}
#deck .rl input::-webkit-slider-runnable-track{height:44px;background:none}
#deck .rl input::-moz-range-track{height:44px;background:none}
#deck .rl input::-webkit-slider-thumb{-webkit-appearance:none;width:22px;height:28px;margin-top:2px;border:1px solid #1b2440;box-shadow:0 2px 0 #000;background:linear-gradient(90deg,#0000 9px,var(--yellow) 9px 12px,#0000 12px),repeating-linear-gradient(90deg,#c9ccd3 0 2px,#8d929c 2px 4px)}
#deck .rl input::-moz-range-thumb{box-sizing:border-box;width:22px;height:28px;border:1px solid #1b2440;border-radius:0;box-shadow:0 2px 0 #000;background:linear-gradient(90deg,#0000 9px,var(--yellow) 9px 12px,#0000 12px),repeating-linear-gradient(90deg,#c9ccd3 0 2px,#8d929c 2px 4px)}
#deck .rl input:focus-visible{outline:3px solid var(--yellow);outline-offset:2px}
#deck .ct{display:flex;gap:1px;padding:3px;background:#000;border:1px solid #39415c}
#deck .ct b{position:relative;width:17px;height:30px;background:linear-gradient(#222,#0b0b0b 30% 70%,#222);color:#fff;font:700 19px/30px var(--mono);text-align:center}
#deck .ct b::after{content:"";position:absolute;inset:50% 0 auto;height:1px;background:#000}
#deck .ct b.f{animation:flipx .08s ease-out} /* flipx: the header clock's flap; none with reduced motion, as the clock */
@media (prefers-reduced-motion:reduce){#deck .ct b.f{animation:none}}
#deck .ct i{font:700 15px/30px var(--mono);font-style:normal;color:#fff;padding:0 2px 0 3px}
#deck .fl{display:flex;gap:2px;min-width:0;margin-right:4px}
#deck .fl b{position:relative;flex:0 1 26px;min-width:0;height:38px;background:var(--cell);color:var(--yellow);font:700 25px/38px var(--mono);text-align:center}
#deck .fl b::after{content:"";position:absolute;inset:50% 0 auto;height:1px;background:#000}
#deck .tk{position:relative;height:42px;margin-top:12px;cursor:pointer;touch-action:none}
#deck .tk canvas{position:absolute;inset:0;width:100%;height:100%}
#deck .tk:focus-visible{outline:3px solid var(--yellow);outline-offset:2px}
#deck .ev{margin:6px 0 0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#deck .ev b{margin-right:8px;font:700 14px var(--mono);color:var(--dim)}
#deck .wx{display:none}
@media (min-width:601px) and (max-width:999px){#deck{right:auto;left:calc(12px + var(--sal));width:min(440px,calc(100vw - 306px - var(--sal) - var(--sar)))}
  html.rp .wxbox{display:none}#deck .rw{display:none}#deck .wx{display:inline}}
@media (min-width:601px) and (max-width:759px){#deck .g{gap:6px}#deck .fl b{min-width:20px;font-size:20px}} /* the narrow corner: the clock shrinks, the buttons keep 44 px */
@media (max-width:600px){#deck{left:calc(8px + var(--sal));right:calc(8px + var(--sar));width:auto;bottom:calc(max(8px,var(--sab)) + 8px + var(--barh,64px));padding:8px 10px 9px}
  #deck .dh,#deck .ev{display:none}#deck .g{margin-top:0}
  #deck .tk{margin-top:8px}#rpcam p{font-size:12px;top:10px;left:calc(10px + var(--sal))}}
@media (prefers-reduced-motion:reduce){#rpcam i{animation:none}}
`;

// ---- the station: the tape deck. api: station.js RPLAY (start, jump, apply, wx, stop, button, dep, base, COL) ----
let ST = null;
export async function station(api, at) {
  if (ST && ST.open) return;
  const E = await fetchEvents(); // each open: the tape up to the last run
  if (!api.base) throw new Error('no board');
  if (!ST) { css(DECK_CSS); ST = deck(api); }
  ST.show(E, at);
}
function deck(api) {
  const F = fmt((api.base.central || {}).zone), btn = api.button, root = document.documentElement, view = $('view');
  let E = null, base = null;
  const zrp = btn.innerHTML, COL = api.COL || {};
  let T = 0, T0 = 0, p0 = 0, playing = false, speed = 60, lastB = -1, wxk = '', open = false;
  const el = h => { const t = document.createElement('template'); t.innerHTML = h.trim(); return t.content.firstChild; };
  const cam = el('<div id="rpcam" aria-hidden="true"><i></i><p>CAM 01 · CENTRAL<br><span></span><br><span></span></p></div>');
  // the varispeed fader (a ribbed cap in a slot, marks 1 10 60 600) and the tape counter that shows the speed
  const sp = `<span class="cs"><span class="rl"><span class="sc">${MARKS.map(s => `<i class="tc" style="left:${fromSpeed(s)}%">${s}</i>`).join('')}</span><input type="range" id="rpsp" min="0" max="100" step="1" value="${fromSpeed(60)}" aria-label="Speed"></span><span class="ct" id="rpct" aria-hidden="true"><b>0</b><b>6</b><b>0</b><i>x</i></span></span>`;
  const tb = (id, k, label, key) => `<button class="rb" type="button" id="${id}" aria-label="${label}" title="${label} (${key})">${svg(k)}</button>`;
  const D = el(`<section id="deck" aria-label="Replay of the last 24 hours">
    <p class="dh"><span id="rpwh"><span class="rw">Replay · </span><span></span><span class="wx"></span></span><span id="rpago"></span></p>
    <div class="g"><span class="fl" id="rpfl" role="img"><b></b><b></b><b>:</b><b></b><b></b></span>${tb('rpg', 'pp', 'Play', 'Space')}${sp}
    </div>
    <div class="tk" id="rptk" role="slider" tabindex="0" aria-label="Tape time"><canvas></canvas></div>
    <p class="ev" id="rpev" aria-live="polite"></p></section>`);
  const tk = D.querySelector('.tk'), cv = tk.querySelector('canvas'), osd = cam.querySelectorAll('p span');
  const B = { g: D.querySelector('#rpg'), sp: D.querySelector('#rpsp'), ct: D.querySelectorAll('#rpct b') };
  const wh = D.querySelectorAll('#rpwh span');
  // diagnostic (2026-12-20): an iPhone leaves the caption blank; show the first error there until it is found
  const oops = e => { osd[1].textContent = 'ERR ' + String(e.message || e.reason || e).slice(0, 70) + ' :' + (e.lineno || ''); };
  addEventListener('error', oops); addEventListener('unhandledrejection', oops);
  // ---- the clock: T runs at the speed while playing; reduced motion: a jump each second (nothing moves) ----
  function clock() {
    if (playing) {
      const real = performance.now() - p0;
      T = Math.min(E.to, T0 + real * speed); // 1x is real time, also with reduced motion (the scene moves as the live one)
      if (T >= E.to) playing = false;
    }
    return T;
  }
  const anchor = () => { T0 = T; p0 = performance.now(); };
  // the scene: a jump (reset, as a fresh load at T) after a seek, else the board each 30 s of tape time (as the live poll)
  function feed(seek) {
    const t = clock();
    if (seek || t < lastB || t - lastB > 10 * M) { lastB = t; api.jump(t, boardAt(E, t, base)); }
    else if (t - lastB >= 30000) { lastB = t; api.apply(boardAt(E, t, base)); }
    else return;
    const w = wxAt(E, t), k = JSON.stringify(w);
    if (k !== wxk) { wxk = k; api.wx(w); }
  }
  function seek(t) { T = Math.max(E.from, Math.min(E.to, t)); anchor(); feed(true); ui(); }
  function play(on) { clock(); if (on && T >= E.to) on = false; playing = on; anchor(); ui(); }
  // ---- the track: 24 h, the trains at C (tall, line colour) and the drops at Y (short); hatch: no record ----
  let marks = null;
  function draw() {
    const w = tk.clientWidth, h = tk.clientHeight, r = devicePixelRatio || 1;
    if (!w) return;
    if (cv.width !== Math.round(w * r)) { cv.width = Math.round(w * r); cv.height = Math.round(h * r); marks = null; }
    const g = cv.getContext('2d'), X = t => (t - E.from) / (E.to - E.from) * w, base_ = h - 16;
    if (!marks) {
      marks = document.createElement('canvas'); marks.width = cv.width; marks.height = cv.height;
      const m = marks.getContext('2d'); m.scale(r, r);
      const xf = X(E.first);
      if (xf > 1) { // no record: hatch (and the words when there is room)
        m.save(); m.beginPath(); m.rect(0, 0, xf, base_); m.clip(); m.strokeStyle = 'rgba(207,219,242,.3)'; m.beginPath();
        for (let x = -base_; x < xf; x += 7) { m.moveTo(x, base_); m.lineTo(x + base_, 0); }
        m.stroke(); m.restore();
        if (xf > 80) { m.fillStyle = '#CFDBF2'; m.font = '400 12px "Atkinson Hyperlegible Next",sans-serif'; m.fillText('No record', 4, 12); }
      }
      for (const [rows, li, hh] of [[E.c, 2, 7], [E.a, 1, 18]]) for (const r_ of rows) { m.fillStyle = (COL[r_[li]] || '#CFDBF2').replace('#00205B', '#8FA8E0'); m.globalAlpha = hh < 10 ? 0.6 : 1; m.fillRect(Math.round(X(r_[0])), base_ - hh, 2, hh); }
      m.globalAlpha = 1; m.fillStyle = '#CFDBF2'; m.fillRect(0, base_, w, 1); m.font = '700 11px "Atkinson Hyperlegible Mono",monospace'; m.textAlign = 'center';
      const step = w < 360 ? 6 : 3;
      for (let k = Math.ceil(E.from / H) * H; k <= E.to; k += H) { const hh = +F.hm(k).slice(0, 2); if (hh % step) continue; const x = X(k); m.fillRect(Math.round(x), base_, 1, 4); m.fillText(String(hh).padStart(2, '0'), Math.min(w - 8, Math.max(8, x)), h - 2); }
    }
    g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, cv.width, cv.height); g.drawImage(marks, 0, 0); g.scale(r, r);
    const x = X(T);
    g.fillStyle = '#fff'; g.fillRect(0, base_ - 1, x, 2); g.fillRect(Math.round(x) - 1, 0, 3, base_ + 3);
    g.fillStyle = '#FFDC00'; g.strokeStyle = '#00205B'; g.lineWidth = 2; g.fillRect(x - 7, base_ - 8, 14, 14); g.strokeRect(x - 7, base_ - 8, 14, 14);
  }
  // ---- the deck text, the button states, the CCTV caption, the hall link ----
  let shown = '';
  // the tape counter: each wheel steps through the digits between (0 to 6: 1 2 3 4 5 6), one flap each 70 ms
  const cur = [0, 6, 0]; let tgt = cur.slice(), civ = 0;
  function counter(s) {
    tgt = [...String(s).padStart(3, '0')].map(Number);
    civ = civ || setInterval(() => {
      let on = false;
      B.ct.forEach((b, k) => { if (cur[k] === tgt[k]) return; on = true; cur[k] += tgt[k] > cur[k] ? 1 : -1; b.textContent = cur[k]; b.classList.remove('f'); void b.offsetWidth; b.classList.add('f'); });
      if (!on) { clearInterval(civ); civ = 0; }
    }, 70);
  }
  function ui() {
    if (!open) return;
    const t = clock(), hm = F.hm(t), e = lastEvent(E, t);
    const wt = (wxb.querySelector('.now') || {}).textContent || ''; // the weather of the tape time: in the caption where the weather box hides
    const state = [hm, F.full(t), playing, speed, e && e.t, t >= E.to, t <= E.from, wt].join('|');
    draw();
    if (state === shown) return;
    const fl = D.querySelector('#rpfl'); [...hm].forEach((ch, i) => { if (fl.children[i] && fl.children[i].textContent !== ch) fl.children[i].textContent = ch; });
    fl.setAttribute('aria-label', 'Tape time ' + hm);
    wh[1].textContent = F.day(t); wh[2].textContent = wt && ' · ' + wt;
    D.querySelector('#rpago').textContent = t < E.first ? 'no record yet' : ago(E.to - t);
    D.querySelector('#rpev').innerHTML = e ? `<b>${F.hm(e.t)}</b>` : 'No train or drop yet';
    if (e) D.querySelector('#rpev').append(e.text);
    B.g.disabled = !playing && t >= E.to;
    // Play is a held key (tape deck): it stays pressed in while the tape runs; a second press releases it (pause).
    B.g.setAttribute('aria-pressed', String(playing));
    if (toSpeed(+B.sp.value) !== speed) B.sp.value = fromSpeed(speed);
    B.sp.setAttribute('aria-valuetext', `${speed} times`);
    counter(speed);
    tk.setAttribute('aria-valuemin', 0); tk.setAttribute('aria-valuemax', 1440); tk.setAttribute('aria-valuenow', Math.round((t - E.from) / M));
    tk.setAttribute('aria-valuetext', `${F.day(t)} ${hm}`);
    osd[0].textContent = F.full(t);
    osd[1].innerHTML = playing ? `${svg('play')}PLAYBACK · ${speed}x` : `${svg('pause')}PAUSED`;
    api.dep.href = 'hall.html?at=' + atParam(t);
    shown = state; // last: a step that throws is tried again on the next tick (a blank deck on an iPhone, 2026-12-20)
  }
  // ---- the bottom panels: on a phone the deck sits above them ----
  const dep = $('dep'), wxb = $('wxbox');
  const room = () => { D.style.setProperty('--barh', Math.max(dep.offsetHeight, wxb.hidden ? 0 : wxb.offsetHeight) + 'px'); marks = null; draw(); };
  const ro = new ResizeObserver(room);
  // ---- input ----
  B.sp.oninput = () => { clock(); speed = toSpeed(+B.sp.value); anchor(); ui(); };
  B.g.onclick = () => play(!playing);
  let drag = null;
  const at = e => { const r = tk.getBoundingClientRect(); return E.from + Math.max(0, Math.min(1, (e.clientX - r.left) / r.width)) * (E.to - E.from); };
  tk.onpointerdown = e => { drag = { was: playing }; playing = false; tk.setPointerCapture(e.pointerId); seek(at(e)); };
  tk.onpointermove = e => { if (drag && !drag.raf) drag.raf = requestAnimationFrame(() => { if (drag) { drag.raf = 0; seek(at(e)); } }); };
  tk.onpointerup = tk.onpointercancel = () => { if (drag) { const w = drag.was; drag = null; play(w); } };
  keys({ on: () => open, track: 'rptk', toggle: () => play(!playing), step: d => seek(clock() + d), live: () => hide() });
  api.dep.addEventListener('click', () => { if (open) history.replaceState(null, '', '?at=' + atParam(clock())); }); // back from the hall: the same tape time
  let iv = 0;
  function show(e, t) {
    E = e; base = api.base; marks = null; open = true; root.classList.add('rp');
    view.append(cam); document.body.append(D); ro.observe(dep); ro.observe(wxb);
    btn.innerHTML = svg('live'); btn.setAttribute('aria-label', 'Live'); btn.title = 'Live: the station now (L)'; btn.onclick = hide;
    const p = Date.parse(t || '');
    T = isNaN(p) ? E.to - H : Math.max(E.from, Math.min(E.to, p)); anchor(); lastB = -1; wxk = '';
    api.start(clock); feed(true); playing = isNaN(p) && !RED; anchor();
    iv = setInterval(() => { feed(false); ui(); }, 250); ui(); room();
    B.g.focus({ preventScroll: true });
  }
  function hide() {
    if (!open) return;
    open = false; playing = false; clearInterval(iv); ro.disconnect();
    cam.remove(); D.remove(); root.classList.remove('rp');
    btn.innerHTML = zrp; btn.setAttribute('aria-label', 'Replay'); btn.title = 'Replay the last 24 h'; btn.onclick = api.open;
    api.dep.href = 'hall.html'; api.stop();
    if (location.search.includes('at=')) history.replaceState(null, '', location.pathname);
    btn.focus({ preventScroll: true });
  }
  return { show, hide, get open() { return open; } };
}

// ---- the hall: hall.html?at=T shows the board at T. app.js gives show(board, T): its own rules paint the hall ----
const HALL_CSS = `
.rpb{position:relative;display:flex;align-items:center;gap:14px;max-width:1180px;margin:12px auto 0;padding:8px 12px 8px 14px;border-left:4px solid var(--yellow);background:var(--navy);color:#fff;font:400 15px/1.35 var(--sans);box-shadow:4px 4px 0 rgba(0,0,0,.18)}
.rpb p{flex:1;margin:0}.rpb b{font-weight:700}
.rpb .rb{flex:none}
#arr-rows li.at{margin:0 -8px;padding-left:8px;padding-right:8px;outline:3px solid #fff;outline-offset:-3px;background:#1D4DA3}
@media (max-width:1203px){.rpb{margin:12px 12px 0}}
@media (max-width:600px){.rpb{font-size:14px;margin:8px 8px 0;padding:6px 8px 6px 10px}}
`;
export async function hall({ at, base, show }) {
  if (!base) throw new Error('no board');
  const E = await fetchEvents(), F = fmt((base.central || {}).zone);
  let T = Math.max(E.from, Math.min(E.to, at));
  css(HALL_CSS);
  const top = $('top'), bar = document.createElement('div');
  bar.className = 'rpb'; bar.setAttribute('role', 'status');
  bar.innerHTML = '<p></p><a class="rb" href="hall.html" aria-label="Live" title="Live: the hall now (L)">' + svg('live') + '</a>';
  top.after(bar);
  const arrv = $('arrivals'); if (arrv) arrv.open = true; // the row at the tape time shows on a phone too
  function go(t) {
    T = Math.max(E.from, Math.min(E.to, t));
    const hm = F.hm(T), a = t < E.first ? 'no record yet' : ago(E.to - T);
    history.replaceState(null, '', '?at=' + atParam(T));
    bar.firstChild.innerHTML = `<b>Replay of ${hm}</b> · ${F.day(T)} · ${a}. The hall shows the station at that time.`;
    $('status').textContent = `Replay of ${hm} · ${a}`;
    document.title = `Departure hall · Replay of ${hm} · ${(base.central || {}).name || 'Central'}`;
    const back = $('tostation'); if (back) back.href = './?at=' + atParam(T);
    show(boardAt(E, T, base), T);
  }
  keys({ on: () => true, step: d => go(T + d),
    live: () => { location.href = 'hall.html'; } });
  go(T);
}
