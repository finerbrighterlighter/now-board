'use strict';
// now_board copy (2026-12-12) of pixel_station/web/station.js. Changes for now.htunteza.com: the ducks come from one
// bundle (web/ducks.json, tools/sync_ducks.py), the ground surface comes from board.json, the status line under the
// header clock gets the data age, and the header lives in web/station.tmpl.html. gen/gen_map.py minifies this file to web/station.js.
// Every innerHTML write goes through safe(): the cards mix in URL previews (?city=, ?holiday=) and data from board.json
// and now.json (song titles, place names). safe() keeps only the few tags the cards use and only class and style.
// The whole file is one function scope (not indented): esbuild then shortens every top-level name, about 2.4 KB gzip.
// window.PS (near the end) is the only global.
(() => {
const SAFE_TAGS = new Set(['B', 'BR', 'SMALL', 'SPAN', 'DIV', 'I', 'EM', 'STRONG']);
function safe(html) {
  const t = document.createElement('template'); t.innerHTML = html; // template content is inert: nothing loads or runs
  const walk = n => { for (const c of [...n.childNodes]) {
    if (c.nodeType === 1) {
      if (!SAFE_TAGS.has(c.tagName)) { c.replaceWith(document.createTextNode(c.textContent)); continue; }
      for (const a of [...c.attributes]) if (a.name !== 'class' && a.name !== 'style') c.removeAttribute(a.name);
      walk(c);
    } else if (c.nodeType !== 3) c.remove();
  } };
  walk(t.content); const d = document.createElement('div'); d.append(t.content); return d.innerHTML;
}
// Pixel Station v2: the "Crossroads concourse" (docs/design/2026-12-11-restructure.md, Concept C v2).
// Canvas2D like station.js: one view-sized canvas, the static ground in a cached canvas.
// Depth: three fixed bands (design 3.2). Band 1 behind the floor (Central trains, traverser, goods train),
// band 2 the floor (ducks, grilles, sorted by i + j), band 3 in front of the floor (shuttles, near lips, plaza).
// Live data from board.json (spec 7.2); nothing is simulated.
const q = new URLSearchParams(location.search);
const PI = Math.PI, TAU = 2 * PI, U = 40, C30 = Math.cos(PI / 6), S30 = 0.5;
const PR = (i, j, z = 0) => [(i - j) * C30 * U, (i + j) * S30 * U - z * U];

const COL = { F: '#9F7102', L: '#9A2A25', H: '#1D4DA3', A: '#0397BF', D: '#8E2B6B', P: '#2E7D4F', X1: '#00205B', X2: '#BC5B02', J: '#767676' };
const NAME = { F: 'Feeds', L: 'Now playing', H: 'Watching and reading', A: 'Northern lights', D: 'Public holidays', P: 'Where I am', X1: 'Papers and citations', X2: 'Code', J: 'Private services' };
const HINT = {
  F: 'Weather, air, sport, news and space. A train every 10 min.', L: 'The music I listen to. Every 5 min.',
  H: 'Shows, films and books. Every hour.', A: 'Aurora forecast for Norway. Every 15 min.', D: 'Holidays where I live. Daily.',
  P: 'The city I am in. No fixed time.', X1: 'My papers and their citations. Every 6 h.', X2: 'My public code activity. Every 6 h.',
  J: 'Sealed: a name and a time only.',
};
// free, or with a parcel (no old poses); then the tile cargo (owner, 2026-12-19): the kit cargo-* ducks are the cargo of the
// data porters alone, at the same place and size, so a box on a tile is the box a porter carries. New data waits; old is delivered.
const DUCK = { free: 'porter', new: 'porter-new-data', snew: 'porter-sealed-new', n: 'cargo-new', ns: 'cargo-new-sealed', o: 'cargo-old', os: 'cargo-old-sealed' };
const LIVERY = { 1: { body: '#00205B', stripe: '#FFDC00' }, 2: { body: '#BA0C2F', stripe: '#ffffff' }, 3: { body: '#e9e9e4', stripe: '#111111' } };
const PLAT_NAME = { p1: 'htunteza.com', p2: 'Glance', p3: 'ink' };
const PLAT_CODE = { p1: '1', p2: '2A', p3: '2B' }; // Glance and ink share platform 2; the hall uses the same codes
const ORIGIN = { L: 'Koito', F: 'the Feeds Yard (8 stops)', A: 'the Feeds Yard (NOAA SWPC)', H: 'Koito (7 stops)', D: 'Nager.Date', P: 'Based-in city', X1: 'OpenAlex', X2: 'GitHub', J: 'work.json' };

const shade = (hex, k) => '#' + [1, 3, 5].map(i => Math.max(0, Math.min(255, Math.round(parseInt(hex.slice(i, i + 2), 16) * k)))
  .toString(16).padStart(2, '0')).join('');
const hex2 = s_ => [1, 3, 5].map(i => parseInt(s_.slice(i, i + 2), 16));
const mixc = (a, b, t) => { const A = hex2(a), B = hex2(b); return '#' + A.map((v, i) => Math.round(v + (B[i] - v) * t).toString(16).padStart(2, '0')).join(''); };
const rgba = (hex, a) => { const [r, g_, b] = hex2(hex); return `rgba(${r},${g_},${b},${a.toFixed(3)})`; };
const clamp = (x, a, b) => Math.max(a, Math.min(b, x));

let SINK = []; // the op list that shape helpers write into
let dirty = true, staticDirty = true, duckRaster = null;
const poly = (P, pts, fill) => { SINK.push({ t: 'p', pts: pts.map(p => P(...p)), f: fill }); };
function boxW(P, i0, i1, j0, j1, z0, z1, c) { // the three faces the camera sees: +j side, +i side, top
  poly(P, [[i0, j1, z0], [i1, j1, z0], [i1, j1, z1], [i0, j1, z1]], shade(c, 0.78));
  poly(P, [[i1, j0, z0], [i1, j1, z0], [i1, j1, z1], [i1, j0, z1]], shade(c, 0.9));
  poly(P, [[i0, j0, z1], [i1, j0, z1], [i1, j1, z1], [i0, j1, z1]], c);
}
const PLANE = { top: [C30, S30, -C30, S30], j: [C30, S30, 0, 1], i: [C30, -S30, 0, 1] }; // text on the floor, on a +j face, on a +i face
function textW(P, t, i, j, z, plane, size, fill, align, weight, baseline) {
  const [x, y] = P(i, j, z);
  SINK.push({ t: 't', text: t, m: [...PLANE[plane], x, y], size, f: fill, a: align || 'left', w: weight || 800, b: baseline || 'alphabetic' });
}
function ellipseW(P, i, j, z, r, fill) { const pts = []; for (let k = 0; k < 20; k++) { const a = k / 20 * TAU; pts.push([i + Math.cos(a) * r, j + Math.sin(a) * r, z]); } poly(P, pts, fill); }
function compile(ops) { // polygons become Path2D objects
  return ops.map(o => {
    if (o.t !== 'p') return o;
    const path = new Path2D(); o.pts.forEach(([x, y], k) => (k ? path.lineTo(x, y) : path.moveTo(x, y)));
    path.closePath(); return { t: 'p', path, f: o.f };
  });
}
function opsOf(draw) { SINK = []; draw(); const o = compile(SINK); SINK = []; return o; } // the compiled ops of the shapes that draw() makes

// ================= geometry (design 3.1, iso units) =================
const FI = 13.6, FJ = 14.2;                  // granite floor: i 0..FI, j 0..FJ
const HA = -4.3, HB = -0.3, HH = 3.5;        // the hall: i, j from HA to HB
const CM = -0.9, YM = -0.9;                  // Central main (at i = CM, along j); Yard track (at j = YM, along i)
const BOX0 = 1.9, BOX1 = 3.3;                // the crossroads box
const CC = 2.25, CR = 2.95, YC = 2.25, YR = 2.95; // aisle sub-lanes: carriers up-screen, returners down-screen
const JOIN = 1.4;                            // the walkway from the box to each pool tail
const DOOR_C = [0.3, CC], DOOR_Y = [YC, 0.3];
const SIDING_I = [-2.3, -3.7, -5.1, -6.5], PIT = { i0: -7.2, i1: -0.2, j0: 6.4, j1: 10.6 };
const C_FADE = [13, 16.8], Y_FADE = [14, 17.6]; // the lines run on and fade out with the meadow at the diorama edge
const SITE_I = 14.8, GI_J = 15.4, CUT_Z = -1, RAIL_Z = -0.3, GRASS_Z = -0.35;
const PLAZA = { i0: 13.6, i1: 16.6, j0: 14.2, j1: 17.2 };
const ROW_LANE = { B: [8.5, 9.1], A: [10.9, 11.5] }; // site lanes along j: carriers, returners
// slots (design 3.1 and spec 3.5): platform, line, label and cache come from the header (NB.TILES, the rule that both pages
// use); here: the cargo text and the tile centre i, j and row, in the same order. Platform 2 front row: sector 2B (ink) at
// the buffer end, sector 2A (Glance) at the portal end, so both shuttles stand clear of the hood.
const SLOT_XY = [
  ['Koito · now playing', 10.0, 4.2, 'B'], ['Weather, air, sport, news, space', 10.0, 5.8, 'B'], ['NOAA SWPC · aurora forecast', 10.0, 7.4, 'B'],
  ['work.json', 10.0, 9.0, 'B'], ['Koito · shows, films and books', 12.4, 4.2, 'A'], ['OpenAlex · papers', 12.4, 5.8, 'A'],
  ['GitHub · public activity', 12.4, 7.4, 'A'], ['Nager.Date · holidays', 12.4, 9.0, 'A'], ['Based-in city', 12.4, 10.6, 'A'],
  ['Weather, air, MLB, NOK, F1', 4.2, 13.4, 'front'], ['OpenAlex · citations', 5.8, 13.4, 'front'],
  ['Cloudflare · edge traffic', 7.4, 13.4, 'front'], ['NOAA SWPC · aurora forecast', 9.0, 13.4, 'front'],
  ['OpenAlex · citations', 10.6, 13.4, 'front'], ['Jolpica F1 · next race', 12.2, 13.4, 'front'], ['cron_watch', 4.2, 6.6, 'store'],
  ['Tailscale', 5.8, 6.6, 'store'], ['Usage dashboard', 7.4, 6.6, 'store'], ['GoatCounter', 4.2, 8.6, 'store'], ['HostHatch', 5.8, 8.6, 'store'],
  ['Pocket ID', 7.4, 8.6, 'store'], ['YouTube', 4.2, 10.6, 'store'], ['Budget, usage, cron status', 5.8, 10.6, 'store'],
];
const EMPTY_TILE = [7.4, 10.6];
const SLOTS = {};
NB.TILES.forEach(({ key, pid, line, label, cache }, k) => {
  const [carry, ti, tj, row] = SLOT_XY[k];
  SLOTS[key] = { key, pid, line, label, carry, cache, sealed: line === 'J', ti, tj, row, i: ti - 0.2, j: tj - 0.2, flow: pid === 'p1' ? 'C' : 'Y', refreshed: null, taken: null };
});
const SL = Object.values(SLOTS); // every slot, in SLOT_DEF order
const STORE = { i0: 3.4, i1: 8.2, j0: 4.85, j1: 11.45 }; // the bonded store, open on the aisle side (i0)

// the scene box: projection of the outermost points
const EXTREME = [[HA, HA, HH + 0.3], [-5.3, -2.4, 5.6], [-2.4, -5.3, 5.6], [-1.9, -1.9, 4.9], [PIT.i0, PIT.j1, -0.75], [-1.5, 15.5, 0], [17.0, -1.5, 0],
  [17.0, 1.4, GRASS_Z], [PLAZA.i1, PLAZA.j1, -1.2], [1.4, 17.6, GRASS_Z], [17.0, 17.2, GRASS_Z]];
const ex = EXTREME.map(p => PR(...p));
const minX = Math.min(...ex.map(p => p[0])) - 70, maxX = Math.max(...ex.map(p => p[0])) + 70;
const minY = Math.min(...ex.map(p => p[1])) - 40, maxY = Math.max(...ex.map(p => p[1])) + 30;
const OX = -minX, OY = -minY, WW = Math.ceil(maxX - minX), WH = Math.ceil(maxY - minY);
const P = (i, j, z = 0) => { const [x, y] = PR(i, j, z); return [x + OX, y + OY]; };

// ================= static ground (cached canvas) =================
const GRASS = '#9fbf7a', GRANITE = '#E6E1D6', GRANITE_SIDE = '#C9C2B3', NAVY = '#00205B', YELLOW = '#FFDC00', CONC = '#a59f92';
const CASTERS = []; // tall static boxes that cast sun shadows: [i0, i1, j0, j1, zBase, zTop]
function trackAlong(axis, c, a0, a1, z, fade) { // ballast, sleepers and rails; fade = [start, end] of a fade-out
  const al = u => (!fade || u < fade[0] ? 1 : clamp((fade[1] - u) / (fade[1] - fade[0]), 0, 1));
  const W = axis === 'i' ? (u, v, zz) => [u, c + v, zz] : (u, v, zz) => [c + v, u, zz];
  const seg = (u0, u1, v0, v1, zz, colr) => { const a = al((u0 + u1) / 2); if (a <= 0) return; poly(P, [W(u0, v0, zz), W(u1, v0, zz), W(u1, v1, zz), W(u0, v1, zz)], a >= 1 ? colr : rgba(colr, a)); };
  for (let u = a0; u < a1; u += 1) seg(u, Math.min(a1, u + 1), -0.6, 0.6, z, '#8d877a');
  for (let u = a0 + 0.1; u < a1; u += 0.55) seg(u, u + 0.25, -0.5, 0.5, z + 0.04, '#5a4632');
  for (const v of [-0.32, 0.32]) for (let u = a0; u < a1; u += 1) seg(u, Math.min(a1, u + 1), v - 0.05, v + 0.05, z + 0.1, '#a7adb5');
}
function bufferStop(axis, c, u, z, dirSign) { // a small red and yellow stop at the end of a track
  const [i0, i1, j0, j1] = axis === 'i' ? [u - (dirSign < 0 ? 0.3 : 0), u + (dirSign < 0 ? 0 : 0.3), c - 0.5, c + 0.5] : [c - 0.5, c + 0.5, u - (dirSign < 0 ? 0.3 : 0), u + (dirSign < 0 ? 0 : 0.3)];
  boxW(P, i0, i1, j0, j1, z, z + 0.5, '#BA0C2F');
  if (axis === 'i') boxW(P, i0, i1, j0 + 0.15, j0 + 0.3, z + 0.5, z + 0.56, YELLOW); else boxW(P, i0 + 0.15, i0 + 0.3, j0, j1, z + 0.5, z + 0.56, YELLOW);
}
function archOnFace(axis, f, c0, c1, z0, zs, fill) { // an arch on a +i face (axis 'i': at i = f, from j c0..c1) or a +j face
  const pts = [], rr = (c1 - c0) / 2, cc = (c0 + c1) / 2;
  const W = axis === 'i' ? (c, z) => [f + 0.01, c, z] : (c, z) => [c, f + 0.01, z];
  pts.push(W(c1, z0), W(c0, z0));
  for (let k = 0; k <= 12; k++) { const a = PI - k / 12 * PI; pts.push(W(cc + Math.cos(a) * rr, zs + Math.sin(a) * rr)); }
  poly(P, pts, fill);
}
const TILE_FONT = U * 0.5;
function buildGround() {
  poly(P, [[-16, -16, GRASS_Z], [26, -16, GRASS_Z], [26, 28, GRASS_Z], [-16, 28, GRASS_Z]], 'MEADOW');
  // masts behind the hall only (M10)
  for (const [mi, mj] of [[-5.3, -2.4], [-2.4, -5.3]]) {
    boxW(P, mi, mi + 0.14, mj, mj + 0.14, GRASS_Z, 5.3, '#2b3245'); boxW(P, mi - 0.3, mi + 0.44, mj - 0.3, mj + 0.44, 5.3, 5.55, NAVY);
    CASTERS.push([mi, mi + 0.14, mj, mj + 0.14, GRASS_Z, 5.55]);
  }
  // arrival side: Yard track, Central main with the traverser pit gap, 4 stabling sidings
  trackAlong('i', YM, HB, Y_FADE[1], RAIL_Z - 0.05, Y_FADE);
  trackAlong('j', CM, HB, PIT.j0, RAIL_Z - 0.05);
  trackAlong('j', CM, PIT.j1, C_FADE[1], RAIL_Z - 0.05, C_FADE);
  for (const si of SIDING_I) { trackAlong('j', si, 1.7, PIT.j0, RAIL_Z - 0.05); bufferStop('j', si, 1.7, RAIL_Z, -1); }
  poly(P, [[PIT.i0, PIT.j0, -0.75], [PIT.i1, PIT.j0, -0.75], [PIT.i1, PIT.j1, -0.75], [PIT.i0, PIT.j1, -0.75]], '#6d6a64');
  poly(P, [[PIT.i0, PIT.j1, -0.75], [PIT.i0, PIT.j0, -0.75], [PIT.i0, PIT.j0, GRASS_Z], [PIT.i0, PIT.j1, GRASS_Z]], shade(CONC, 0.9));
  poly(P, [[PIT.i0, PIT.j0, -0.75], [PIT.i1, PIT.j0, -0.75], [PIT.i1, PIT.j0, GRASS_Z], [PIT.i0, PIT.j0, GRASS_Z]], shade(CONC, 0.78));
  for (const rj of [7.2, 9.8]) boxW(P, PIT.i0, PIT.i1, rj - 0.06, rj + 0.06, -0.75, -0.68, '#a7adb5');
  // the two cuttings at the front edges (floor z = -1), with tracks and buffer stops
  poly(P, [[FI, 1.4, CUT_Z], [16.0, 1.4, CUT_Z], [16.0, PLAZA.j1, CUT_Z], [FI, PLAZA.j1, CUT_Z]], '#7c776d');
  poly(P, [[1.4, FJ, CUT_Z], [PLAZA.i1, FJ, CUT_Z], [PLAZA.i1, 16.6, CUT_Z], [1.4, 16.6, CUT_Z]], '#7c776d');
  trackAlong('j', SITE_I, 1.7, PLAZA.j1, CUT_Z + 0.02); trackAlong('i', GI_J, 1.7, PLAZA.i1, CUT_Z + 0.02);
  // the granite floor: top and its two front faces
  poly(P, [[FI, 0, CUT_Z], [FI, FJ, CUT_Z], [FI, FJ, 0], [FI, 0, 0]], GRANITE_SIDE);
  poly(P, [[0, FJ, CUT_Z], [FI, FJ, CUT_Z], [FI, FJ, 0], [0, FJ, 0]], shade(GRANITE_SIDE, 0.9));
  poly(P, [[0, 0, 0], [FI, 0, 0], [FI, FJ, 0], [0, FJ, 0]], GRANITE);
  // grass at the closed ends of the cuttings, and the end walls
  poly(P, [[FI, -16, GRASS_Z], [16.0, -16, GRASS_Z], [16.0, 1.4, GRASS_Z], [FI, 1.4, GRASS_Z]], 'MEADOW');
  poly(P, [[-16, FJ, GRASS_Z], [1.4, FJ, GRASS_Z], [1.4, 16.6, GRASS_Z], [-16, 16.6, GRASS_Z]], 'MEADOW');
  poly(P, [[FI, 1.4, CUT_Z], [16.0, 1.4, CUT_Z], [16.0, 1.4, GRASS_Z], [FI, 1.4, GRASS_Z]], shade(CONC, 0.78));
  poly(P, [[1.4, 16.6, CUT_Z], [1.4, FJ, CUT_Z], [1.4, FJ, GRASS_Z], [1.4, 16.6, GRASS_Z]], shade(CONC, 0.9));
  bufferStop('j', SITE_I, 1.7, CUT_Z, -1); bufferStop('i', GI_J, 1.7, CUT_Z, -1);
  for (let k = 0; k < 5; k++) { const a = 0.08 + k * 0.1, d = 1.0 - k * 0.2;
    poly(P, [[PLAZA.i0 - d, FJ, CUT_Z + 0.03], [PLAZA.i0, FJ, CUT_Z + 0.03], [PLAZA.i0, 16.6, CUT_Z + 0.03], [PLAZA.i0 - d, 16.6, CUT_Z + 0.03]], `rgba(8,10,22,${a})`);
    poly(P, [[FI, PLAZA.j0 - d, CUT_Z + 0.03], [16.0, PLAZA.j0 - d, CUT_Z + 0.03], [16.0, PLAZA.j0, CUT_Z + 0.03], [FI, PLAZA.j0, CUT_Z + 0.03]], `rgba(8,10,22,${a})`); }
  // grass beyond the near lips covers the hidden part of the cutting floors
  poly(P, [[16.0, 1.4, GRASS_Z], [19.4, 1.4, GRASS_Z], [19.4, 15.6, GRASS_Z], [16.0, 19.0, GRASS_Z]], 'LAND'); // only the overspill, inside the box
  poly(P, [[1.4, 16.6, GRASS_Z], [19.0, 16.0, GRASS_Z], [15.6, 19.4, GRASS_Z], [1.4, 19.4, GRASS_Z]], 'LAND');
  // granite slab joints
  for (let a = 1.6; a < FI; a += 1.6) poly(P, [[a - 0.01, 0, 0.001], [a + 0.01, 0, 0.001], [a + 0.01, FJ, 0.001], [a - 0.01, FJ, 0.001]], '#d6d0c3');
  for (let a = 1.6; a < FJ; a += 1.6) poly(P, [[0, a - 0.01, 0.001], [FI, a - 0.01, 0.001], [FI, a + 0.01, 0.001], [0, a + 0.01, 0.001]], '#d6d0c3');
  // safety lines along the four floor edges
  const edge = (i0, i1, j0, j1) => poly(P, [[i0, j0, 0.003], [i1, j0, 0.003], [i1, j1, 0.003], [i0, j1, 0.003]], YELLOW);
  edge(0.06, 0.18, 0, FJ); edge(0, FI, 0.06, 0.18); edge(FI - 0.18, FI - 0.06, 1.4, FJ); edge(1.4, FI, FJ - 0.18, FJ - 0.06);
  // the aisles as railway walkways (owner, 2026-12-11: a navy cross read as the Finnish flag): darker concrete,
  // yellow guide lines on both edges, faint chevrons in the flow direction, and a hatched box junction
  const rect = (i0, i1, j0, j1, z, c) => poly(P, [[i0, j0, z], [i1, j0, z], [i1, j1, z], [i0, j1, z]], c);
  const line = (i0, j0, i1, j1, w, z, c) => { const di = i1 - i0, dj = j1 - j0, l = Math.hypot(di, dj), ni = -dj / l * w / 2, nj = di / l * w / 2;
    poly(P, [[i0 + ni, j0 + nj, z], [i1 + ni, j1 + nj, z], [i1 - ni, j1 - nj, z], [i0 - ni, j0 - nj, z]], c); };
  const WALK = '#c9c2b4', CHEV = '#b3ab9b';
  rect(0, 11.2, BOX0, BOX1, 0.004, WALK); rect(BOX0, BOX1, 0, 12.2, 0.004, WALK);
  for (const [a, b] of [[0, BOX0], [BOX1, 11.2]]) { rect(a, b, BOX0, BOX0 + 0.07, 0.005, YELLOW); rect(a, b, BOX1 - 0.07, BOX1, 0.005, YELLOW); }
  for (const [a, b] of [[0, BOX0], [BOX1, 12.2]]) { rect(BOX0, BOX0 + 0.07, a, b, 0.005, YELLOW); rect(BOX1 - 0.07, BOX1, a, b, 0.005, YELLOW); }
  const mid = (BOX0 + BOX1) / 2;
  for (let a = 0.9; a < 10.6; a += 1.6) if (a < BOX0 - 0.6 || a > BOX1 + 0.3) { line(a, mid - 0.38, a + 0.32, mid, 0.08, 0.005, CHEV); line(a, mid + 0.38, a + 0.32, mid, 0.08, 0.005, CHEV); } // Central: toward +i
  for (let a = 0.9; a < 11.6; a += 1.6) if (a < BOX0 - 0.6 || a > BOX1 + 0.3) { line(mid - 0.38, a, mid, a + 0.32, 0.08, 0.005, CHEV); line(mid + 0.38, a, mid, a + 0.32, 0.08, 0.005, CHEV); } // Yard: toward +j
  // floor-light sockets along the walkway edges (they glow at night)
  for (const p of FLOOR_LIGHTS) ellipseW(P, p[0], p[1], 0.006, 0.07, '#cfc9bb');
  // the box junction: yellow frame and diagonal hatching ("take turns")
  for (const [i0, i1, j0, j1] of [[BOX0, BOX1, BOX0, BOX0 + 0.08], [BOX0, BOX1, BOX1 - 0.08, BOX1], [BOX0, BOX0 + 0.08, BOX0, BOX1], [BOX1 - 0.08, BOX1, BOX0, BOX1]]) rect(i0, i1, j0, j1, 0.006, YELLOW);
  const S_ = BOX1 - BOX0;
  for (let t = 0.35; t < 2 * S_; t += 0.35) line(BOX0 + Math.min(t, S_), BOX0 + Math.max(0, t - S_), BOX0 + Math.max(0, t - S_), BOX0 + Math.min(t, S_), 0.05, 0.006, YELLOW);
  // pool boxes with their roundels (M4)
  const outline = (i0, i1, j0, j1) => { const w = 0.07; rect(i0, i1, j0, j0 + w, 0.006, NAVY); rect(i0, i1, j1 - w, j1, 0.006, NAVY); rect(i0, i0 + w, j0, j1, 0.006, NAVY); rect(i1 - w, i1, j0, j1, 0.006, NAVY); };
  outline(0.35, 1.25, 3.7, 8.75); outline(3.7, 12.75, 0.35, 1.25);
  for (const [ri, rj, t] of [[0.8, 4.2, 'C'], [4.2, 0.8, 'Y']]) { // at the queue heads, mirrored around the hall (owner, 2026-12-11)
    ellipseW(P, ri, rj, 0.007, 0.36, NAVY); ellipseW(P, ri, rj, 0.008, 0.27, YELLOW);
    textW(P, t, ri, rj, 0.009, 'top', U * 0.36, NAVY, 'center', 800, 'middle'); // centred in the circle
  }
  // tiles: full line colour, white inner edge, the line letter on the visible front part (M9)
  for (const sl of SL) tileOps(sl.ti, sl.tj, COL[sl.line], sl.line);
  tileOps(EMPTY_TILE[0], EMPTY_TILE[1], null, '');
  // the hall (in the cache; trains are clipped at its two front faces)
  hall();
  CASTERS.push([HA, HB, HA, HB, GRASS_Z, HH + 0.28], [-1.9, HB, -1.9, HB, HH, 4.85]);
  // portal signal posts (lamps are drawn live)
  boxW(P, HB + 0.1, HB + 0.18, YM + 0.75, YM + 0.83, GRASS_Z, 1.6, '#2b3245'); boxW(P, HB + 0.05, HB + 0.25, YM + 0.7, YM + 0.88, 1.6, 2.1, '#111');
  boxW(P, CM + 0.75, CM + 0.83, HB + 0.1, HB + 0.18, GRASS_Z, 1.6, '#2b3245'); boxW(P, CM + 0.7, CM + 0.88, HB + 0.05, HB + 0.25, 1.6, 2.1, '#111');
}
// The hall: the body, the roof, on both front faces the line arch and two windows, then the clock tower. The ground cache
// draws it; HALL_FRONT draws it again over the sun shadow, TOWER_OPS the tower again over the hall's snow cap.
function hall() {
  boxW(P, HA, HB, HA, HB, GRASS_Z, HH, '#D9D3C7'); boxW(P, HA - 0.1, HB + 0.12, HA - 0.1, HB + 0.12, HH, HH + 0.28, NAVY);
  for (const [ax, m] of [['i', YM], ['j', CM]]) {
    archOnFace(ax, HB, m - 0.62, m + 0.62, GRASS_Z, 1.15, '#1d2230'); archOnFace(ax, HB, m - 0.5, m + 0.5, GRASS_Z, 1.15, '#2a3040');
    for (const c0 of [-3.9, -2.9]) { archOnFace(ax, HB, c0, c0 + 0.7, 0.4, 1.35, NAVY); archOnFace(ax, HB, c0 + 0.08, c0 + 0.62, 0.48, 1.35, 'WIN'); }
  }
  tower();
}
function tower() {
  boxW(P, -1.9, HB, -1.9, HB, HH + 0.28, 4.6, '#e4dccb'); boxW(P, -2.0, HB + 0.1, -2.0, HB + 0.1, 4.6, 4.85, NAVY);
  for (const ax of 'ij') { const [x, y] = ax === 'i' ? P(HB + 0.01, -1.1, 4.1) : P(-1.1, HB + 0.01, 4.1); SINK.push({ t: 'clock', m: [...PLANE[ax], x, y] }); }
}
function tileOps(ti, tj, colr, letter) {
  const h = 0.7, z = 0.03;
  if (!colr) { // the empty store place: a dashed outline only
    for (let k = 0; k < 4; k++) { const a = ti - h + k * 0.38; poly(P, [[a, tj - h, 0.006], [a + 0.2, tj - h, 0.006], [a + 0.2, tj - h + 0.06, 0.006], [a, tj - h + 0.06, 0.006]], '#b9b2a3'); }
    return;
  }
  boxW(P, ti - h, ti + h, tj - h, tj + h, 0, z, colr);
  const e = 0.12, w = 0.05; // the white inner edge
  for (const [i0, i1, j0, j1] of [[ti - h + e, ti + h - e, tj - h + e, tj - h + e + w], [ti - h + e, ti + h - e, tj + h - e - w, tj + h - e], [ti - h + e, ti - h + e + w, tj - h + e, tj + h - e], [ti + h - e - w, ti + h - e, tj - h + e, tj + h - e]])
    poly(P, [[i0, j0, z + 0.001], [i1, j0, z + 0.001], [i1, j1, z + 0.001], [i0, j1, z + 0.001]], '#ffffff');
  textW(P, letter, ti + 0.32, tj + 0.38, z + 0.002, 'top', letter.length > 1 ? TILE_FONT * 0.8 : TILE_FONT, '#ffffff', 'center');
}
const FLOOR_LIGHTS = [];
for (let a = 0.7; a < 11.2; a += 1.4) if (a < BOX0 - 0.2 || a > BOX1 + 0.2) FLOOR_LIGHTS.push([a, BOX0 - 0.2], [a, BOX1 + 0.2]);
for (let a = 0.7; a < 12.2; a += 1.4) if (a < BOX0 - 0.2 || a > BOX1 + 0.2) FLOOR_LIGHTS.push([BOX0 - 0.2, a], [BOX1 + 0.2, a]);
const STATIC = opsOf(buildGround);

// ---- band 2 statics: grilles (navy mesh 0.4 u), cut into short pieces so ducks sort against them ----
const GRILLES = [];
function grille(i0, i1, j0, j1) { // a thin fence along i (j0 = j1) or j (i0 = i1)
  const len = Math.max(i1 - i0, j1 - j0), n = Math.max(1, Math.round(len / 0.8));
  for (let k = 0; k < n; k++) {
    const a = k / n, b = (k + 1) / n, si0 = i0 + (i1 - i0) * a, si1 = i0 + (i1 - i0) * b, sj0 = j0 + (j1 - j0) * a, sj1 = j0 + (j1 - j0) * b;
    const ops = opsOf(() => {
      const W = 0.04, ii0 = si0 - (i0 === i1 ? W : 0), ii1 = si1 + (i0 === i1 ? W : 0), jj0 = sj0 - (j0 === j1 ? W : 0), jj1 = sj1 + (j0 === j1 ? W : 0);
      boxW(P, ii0, ii1, jj0, jj1, 0.36, 0.42, NAVY);
      const posts = 4; for (let p = 0; p <= posts; p++) { const pi = si0 + (si1 - si0) * p / posts, pj = sj0 + (sj1 - sj0) * p / posts; boxW(P, pi - 0.02, pi + 0.02, pj - 0.02, pj + 0.02, 0, 0.36, shade(NAVY, 1.4)); }
    });
    const top = new Path2D(); { const [x0, y0] = P(si0, sj0, 0.43), [x1, y1] = P(si1, sj1, 0.43); top.moveTo(x0, y0); top.lineTo(x1, y1); }
    GRILLES.push({ key: ((si0 + si1) / 2 + (sj0 + sj1) / 2) * 1000 + (si0 + si1) / 2, ops, top });
  }
}
grille(STORE.i0, STORE.i1, STORE.j0, STORE.j0); grille(STORE.i1, STORE.i1, STORE.j0, STORE.j1); grille(STORE.i0, STORE.i1, STORE.j1, STORE.j1);
grille(9.3, 10.75, 9.75, 9.75); grille(10.75, 10.75, 8.25, 9.75); grille(9.3, 10.75, 8.25, 8.25); // J behind a grille in row B

// ================= vehicles: one builder for both axes, light stays world-true (M7) =================
function litK(n) { const t = Math.max(n[2], 0), a = Math.max(n[0], 0), b = Math.max(n[1], 0), s = t + a + b; return s ? (t + a * 0.9 + b * 0.78) / s : 0.78; }
// A vehicle crossing the hall face or the plaza edge is rebuilt as truncated boxes (lo..hi along u), as the design asks:
// a screen clip cannot tell the part inside the hall from the part in front of it.
function vehicle(axis, len, draw, lo = -1e9, hi = 1e9) { // local coords: u along the axis (0..len), v across (0..1, v = 1 is the side the camera sees), z up from the rail
  const inU = u => u >= lo - 1e-6 && u <= hi + 1e-6;
  const W = axis === 'i' ? (u, v) => [u, v - 0.5] : (u, v) => [v - 0.5, u];
  const T = (u, v, z) => { const [i, j] = W(u, v); return PR(i, j, z); };
  const V = {
    box(u0, u1, v0, v1, z0, z1, c) { u0 = Math.max(u0, lo); u1 = Math.min(u1, hi); if (u1 <= u0) return; const [a0, b0] = W(u0, v0), [a1, b1] = W(u1, v1); boxW(PR, Math.min(a0, a1), Math.max(a0, a1), Math.min(b0, b1), Math.max(b0, b1), z0, z1, c); },
    face(pts, n, c) { if (!pts.every(p => inU(p[0]))) return; const nw = axis === 'i' ? n : [n[1], n[0], n[2]]; if (nw[0] + nw[1] + nw[2] <= 1e-6) return; SINK.push({ t: 'p', pts: pts.map(p => T(...p)), f: c[0] === '#' ? shade(c, litK(nw)) : c }); },
    raw(pts, c) { pts = pts.map(p => [clamp(p[0], lo, hi), p[1], p[2]]); SINK.push({ t: 'p', pts: pts.map(p => T(...p)), f: c }); },
    text(t, u, z, size, fill) { if (!inU(u - 0.4) || !inU(u + 0.4)) return; const [x, y] = T(u, 1.0, z); SINK.push({ t: 't', text: t, m: [...(axis === 'i' ? PLANE.j : PLANE.i), x, y], size, f: fill, a: 'center', w: 700 }); },
  };
  return { ops: opsOf(() => draw(V)), len, axis, draw };
}
function locoParts(V, len, c, stripe, label, cabLo, cabHi) {
  V.raw([[-0.05, -0.1, 0], [len + 0.05, -0.1, 0], [len + 0.05, 1.1, 0], [-0.05, 1.1, 0]], 'rgba(10,15,30,.22)');
  V.box(0.3, 1.0, 0.15, 0.85, 0.05, 0.32, '#2b2b2b'); V.box(len - 1.0, len - 0.3, 0.15, 0.85, 0.05, 0.32, '#2b2b2b');
  for (const w of [0.42, len - 0.68]) V.box(w, w + 0.26, 0.85, 0.9, 0.04, 0.3, '#111');
  V.box(0, len, 0, 1, 0.32, 0.45, '#222');
  const b0 = cabLo ? 0.62 : 0.05, b1 = cabHi ? len - 0.62 : len - 0.05;
  if (cabLo) {
    const n0 = 0.05, n1 = b0;
    V.face([[n0, 0.95, 0.45], [n1, 0.95, 0.45], [n1, 0.95, 1.3], [n0, 0.95, 0.85]], [0, 1, 0], c);
    V.face([[n0, 0.05, 0.85], [n1, 0.05, 1.3], [n1, 0.95, 1.3], [n0, 0.95, 0.85]], [-0.45, 0, 0.6], c);
    V.face([[n0 + 0.12, 0.12, 0.92], [n1 - 0.1, 0.12, 1.24], [n1 - 0.1, 0.88, 1.24], [n0 + 0.12, 0.88, 0.92]], [-0.45, 0, 0.6], '#1d2a44');
  }
  V.box(b0, b1, 0.05, 0.95, 0.45, 1.3, c);
  if (cabHi) {
    const n0 = b1, n1 = len - 0.05;
    V.face([[n0, 0.95, 0.45], [n1, 0.95, 0.45], [n1, 0.95, 0.85], [n0, 0.95, 1.3]], [0, 1, 0], c);
    V.face([[n1, 0.05, 0.45], [n1, 0.95, 0.45], [n1, 0.95, 0.85], [n1, 0.05, 0.85]], [1, 0, 0], YELLOW);
    V.face([[n0, 0.05, 1.3], [n1, 0.05, 0.85], [n1, 0.95, 0.85], [n0, 0.95, 1.3]], [0.45, 0, 0.6], c);
    V.face([[n0 + 0.1, 0.12, 1.24], [n1 - 0.12, 0.12, 0.92], [n1 - 0.12, 0.88, 0.92], [n0 + 0.1, 0.88, 1.24]], [0.45, 0, 0.6], '#1d2a44');
    V.box(n1, n1 + 0.02, 0.18, 0.3, 0.55, 0.64, '#ffffff'); V.box(n1, n1 + 0.02, 0.7, 0.82, 0.55, 0.64, '#ffffff');
  }
  V.box(b0, b1, 0.95, 0.97, 0.62, 0.72, stripe);
  V.box(b0 + 0.2, b1 - 0.2, 0.95, 0.96, 0.92, 1.12, '#1d2a44');
  V.box(b0 + 0.1, b1 - 0.1, 0.12, 0.88, 1.3, 1.37, shade(c, 1.18));
  if (label) V.text(label, (b0 + b1) / 2, 0.5, U * 0.24, stripe === '#ffffff' || stripe === YELLOW ? '#ffffff' : '#111');
}
const VCACHE = new Map(), CUTS = new Map();
function cutOps(vd, lo, hi) { // truncated copy of a built vehicle, cut to 0.05 u steps
  lo = Math.max(0, Math.ceil(lo * 20) / 20); hi = Math.min(vd.len, Math.floor(hi * 20) / 20);
  if (lo <= 0 && hi >= vd.len) return vd.ops;
  if (hi <= lo) return null;
  let m = CUTS.get(vd); if (!m) { m = new Map(); CUTS.set(vd, m); }
  const k = lo + ':' + hi; let o = m.get(k);
  if (!o) {
    // the limit counts stored cuts, not vehicles: one long train crossing the hall face makes hundreds of cuts
    if (CUTS.total >= 300) { CUTS.clear(); CUTS.total = 0; m = new Map(); CUTS.set(vd, m); }
    o = vehicle(vd.axis, vd.len, vd.draw, lo, hi).ops; m.set(k, o); CUTS.total = (CUTS.total || 0) + 1;
  }
  return o;
}
const vcache = (key, fn) => { let v = VCACHE.get(key); if (!v) { v = fn(); VCACHE.set(key, v); } return v; };
const centralLoco = line => vcache('cl' + line, () => vehicle('j', 2.6, V => locoParts(V, 2.6, COL[line], YELLOW, line, true, false))); // cab at the low end: it leads into the station
// the van is a driving van: when the empty train leaves for the line it leads (white lamps); on the way in it trails (red lamps)
const centralVan = (line, lead) => vcache('cv' + line + !!lead, () => vehicle('j', 1.4, V => {
  V.raw([[-0.05, -0.1, 0], [1.45, -0.1, 0], [1.45, 1.1, 0], [-0.05, 1.1, 0]], 'rgba(10,15,30,.22)');
  V.box(0.2, 1.2, 0.15, 0.85, 0.05, 0.32, '#2b2b2b'); V.box(0, 1.4, 0, 1, 0.32, 0.45, '#222');
  V.box(0.05, 1.35, 0.05, 0.95, 0.45, 1.25, shade(COL[line], 0.8));
  V.box(0.35, 1.05, 0.95, 0.96, 0.5, 1.15, '#1d2230'); // the open door on the floor side
  V.box(0.1, 1.3, 0.1, 0.9, 1.25, 1.3, shade(COL[line], 0.95));
  V.box(1.35, 1.37, 0.2, 0.8, 0.85, 1.12, '#1d2a44'); // the cab window at the line end
  const lamp = lead ? '#ffffff' : '#c8102e'; V.box(1.35, 1.37, 0.18, 0.3, 0.55, 0.64, lamp); V.box(1.35, 1.37, 0.7, 0.82, 0.55, 0.64, lamp);
}));
const shunter = () => vcache('sh', () => vehicle('i', 2.2, V => {
  V.raw([[-0.05, -0.1, 0], [2.25, -0.1, 0], [2.25, 1.1, 0], [-0.05, 1.1, 0]], 'rgba(10,15,30,.22)');
  V.box(0.2, 0.9, 0.15, 0.85, 0.05, 0.32, '#2b2b2b'); V.box(1.3, 2.0, 0.15, 0.85, 0.05, 0.32, '#2b2b2b');
  V.box(0, 2.2, 0, 1, 0.32, 0.45, '#222');
  V.box(0.1, 1.35, 0.2, 0.8, 0.45, 0.95, YELLOW);
  for (let k = 0; k < 4; k++) V.box(0.15 + k * 0.3, 0.28 + k * 0.3, 0.8, 0.81, 0.48, 0.9, '#111');
  V.box(0.45, 0.65, 0.4, 0.6, 0.95, 1.35, '#333');
  V.box(1.35, 2.15, 0.08, 0.92, 0.45, 1.35, YELLOW); V.box(1.45, 2.05, 0.92, 0.93, 0.95, 1.25, '#a9d8f5');
  V.box(2.15, 2.17, 0.2, 0.8, 0.5, 0.62, '#ffffff');
}));
// the last wagon carries the lamps at the line end: red on the way in ('tail'), white when it leads the empty train out ('lead')
const goodsWagon = (lamp = '') => vcache('gw' + lamp, () => vehicle('i', 1.1, V => {
  V.raw([[-0.03, -0.1, 0], [1.13, -0.1, 0], [1.13, 1.1, 0], [-0.03, 1.1, 0]], 'rgba(10,15,30,.2)');
  V.box(0.15, 0.95, 0.15, 0.85, 0.05, 0.3, '#2b2b2b'); V.box(0.02, 1.08, 0.05, 0.95, 0.3, 0.42, '#4a505c');
  if (lamp) { const c = lamp === 'lead' ? '#ffffff' : '#c8102e'; V.box(1.08, 1.1, 0.12, 0.26, 0.31, 0.41, c); V.box(1.08, 1.1, 0.74, 0.88, 0.31, 0.41, c); }
}));
const cabCar = (axis, n, hi) => vcache(`cc${axis}${n}${hi}`, () => vehicle(axis, 2.2, V => locoParts(V, 2.2, LIVERY[n].body, LIVERY[n].stripe, PLAT_CODE['p' + n], !hi, hi)));
const deckOps = vehicle('j', 4.2, V => {
  V.box(0, 4.2, -0.15, 1.15, -0.45, 0, '#4b5260');
  V.box(0, 4.2, 0.18, 0.26, 0, 0.06, '#a7adb5'); V.box(0, 4.2, 0.74, 0.82, 0, 0.06, '#a7adb5');
  for (let u = 0.2; u < 4.2; u += 0.8) V.box(u, u + 0.4, 1.1, 1.15, -0.2, -0.05, YELLOW);
  V.box(3.5, 4.1, -0.12, 0.12, 0, 0.7, '#e4dccb'); V.box(3.45, 4.15, -0.15, 0.15, 0.7, 0.78, NAVY);
});

// ================= clock and stats =================
let NOW = Date.now();
const ago = t => (t == null ? 'not yet' : NOW - t < 30000 ? 'just now' : `${mins(NOW - t)} ago`);
// the weather and place state (filled from now.json; see the light section). Times use the data's zone.
const WX = { zone: 'UTC', city: '', lat: null, lon: null, cond: 'unknown', t: null, wind: 0, band: null, aqi: null, pol: null, wet: 0, snow: 0, frost: 0,
  aurora: null, srW: null, ssW: null, sr: null, ss: null, light: null, lightDate: null, L: null, lightEst: false, holiday: null, wAge: Infinity, preview: false, flashT: 0 };
const { mins, relIn } = NB; // the time words of both pages (header script)
const STATS = { maxLoadedSkew: 0, carries: 0, lockGrants: 0, lockMaxWait: 0, maxBlocked: 0, bandViolations: 0, earlyLeaves: 0, stabled: 0, sentAway: 0, pickups: 0, frames: 0 };

// ================= porters =================
const ducks = [];
const inBox = (i, j) => i > BOX0 && i < BOX1 && j > BOX0 && j < BOX1;
function edgeDist(i, j, ui, uj) { // distance along a unit axis move to the box edge
  if (ui > 0.5) return BOX0 - i; if (ui < -0.5) return i - BOX1; if (uj > 0.5) return BOX0 - j; return j - BOX1;
}
class Duck {
  constructor(state, i, j, pool) {
    Object.assign(this, { state, i, j, pool, path: [], done: null, slot: null, cargo: null, task: null, lane: null, home: false,
      flip: Math.random() < 0.5, walk: false, granted: false, inside: false, ui: 0, uj: 0, blockT: 0, skewNow: 0, pickT: 0 });
    ducks.push(this); this.place();
  }
  setState(s) { if (s !== this.state) dirty = true; this.state = s; }
  place() { [this.x, this.y] = P(this.i, this.j, 0); this.key = (this.i + this.j) * 1000 + this.i; }
  go(points, done) { this.path = points.map(p => ({ i: p[0], j: p[1], lane: p[2] || null })); this.done = done; this.walk = true; dirty = true; }
  ahead(ui, uj) { // a duck on my sub-lane, close ahead of me: wait (no overlaps, no head-on passes)
    for (const o of ducks) {
      if (o === this || o.lane !== this.lane) continue;
      if (o.path.length && (Math.abs(o.ui - ui) > 0.1 || Math.abs(o.uj - uj) > 0.1)) continue;
      const ri = o.i - this.i, rj = o.j - this.j, along = ri * ui + rj * uj, perp = Math.abs(ri * uj - rj * ui);
      if (along > 0.01 && along < 0.75 && perp < 0.3) return true;
    }
    return false;
  }
  step(dt) {
    if (!this.path.length) return;
    let d = (this.cargo ? 1.1 : 1.6) * dt, blocked = false;
    while (d > 1e-9 && this.path.length) {
      const p = this.path[0], di = p.i - this.i, dj = p.j - this.j, len = Math.hypot(di, dj);
      this.lane = p.lane;
      if (len < 1e-6) { this.path.shift(); continue; }
      if (this.segTo !== p) { this.segTo = p; tread(this.i, this.j, p.i, p.j); }
      const ui = di / len, uj = dj / len; this.ui = ui; this.uj = uj;
      if (Math.abs(di - dj) > 1e-6) this.flip = (di - dj) < 0; // face the walking direction on screen
      if (this.lane && this.ahead(ui, uj)) { blocked = true; break; }
      const s = Math.min(d, len), ni = this.i + ui * s, nj = this.j + uj * s;
      if (!this.granted && !inBox(this.i, this.j) && inBox(ni, nj)) { // the crossroads lock (design 3.3)
        const e = edgeDist(this.i, this.j, ui, uj) - 0.02;
        if (e > 1e-4) { this.i += ui * e; this.j += uj * e; }
        lockRequest(this, Math.abs(ui) > Math.abs(uj) ? 'C' : 'Y'); blocked = true; break;
      }
      if (this.cargo) this.skewNow += Math.max(0, -ui) * s + Math.max(0, -uj) * s; // loaded skew (-i or -j), instrumented
      if (WX.wet > 0.4 || WX.snow > 0.2) { this.fp = (this.fp || 0) + s; if (this.fp >= 0.5) { this.fp = 0; footMark(ni, nj); } }
      this.i = ni; this.j = nj; d -= s;
      if (s >= len - 1e-9) { this.i = p.i; this.j = p.j; this.path.shift(); }
      if (inBox(this.i, this.j)) this.inside = true; else if (this.inside) { this.inside = false; lockRelease(this); }
    }
    this.blockT = blocked ? this.blockT + dt : 0;
    if (this.task !== 'toDoor' && this.blockT > STATS.maxBlocked) STATS.maxBlocked = this.blockT;
    this.place();
    if (!this.path.length) {
      this.walk = false; if (this.task !== 'toDoor') this.lane = null;
      this.flip = Math.random() < 0.5; const f = this.done; this.done = null; if (f) f();
    }
  }
  hint() {
    if (this.cargo) return slotHint(SLOTS[this.cargo.slotKey], this);
    return this.crew ? `<b>Platform crew</b> · platform ${this.crew.code}<br>${this.task ? 'Loads a shuttle.' : 'Waits for the next shuttle.'}`
      : `<b>Free porter</b> · ${this.pool === 'C' ? 'Central pool' : 'Yard pool'}<br>Carries nothing. ${this.task === 'return' ? 'Walks back to the pool.' : this.task ? 'Walks to the train door.' : 'Waits in the pool for the next arrival.'}`;
  }
}
// Parcels on tiles (owner, 2026-12-19): a porter sets its parcel down on the tile and walks back to its pool. sl.box: 0 no
// parcel (delivered), 1 a parcel waits for its shuttle, 2 the platform crew will load it.
const waitsOn = sl => sl.box === 1;
// The card of a tile (a tap on the tile, or on a duck that carries its cargo).
function slotHint(sl, d = ducks.find(o => has(o, sl.key))) {
  const plat = PLAT_NAME[sl.pid];
  let t = `<b>${sl.label === NAME[sl.line] ? sl.label : NAME[sl.line] + ' · ' + sl.label}</b><br>Carries: ${sl.carry}${sl.sealed ? ' (sealed)' : ''}<br>Refreshed ${ago(d ? d.cargo.at : sl.refreshed)}<br>`;
  if (d) t += d.crew ? `<b>Loading</b>: the crew carries it to the ${plat} shuttle.` : `Walks to platform ${PLAT_CODE[sl.pid]} (${plat}).`;
  else if (sl.box) t += sl.box > 1 ? `<b>Loading</b>: the crew comes for it.` : `<b>New</b>: the ${plat} shuttle takes it ${relIn(dueAt(sl) - NOW)}.`;
  else t += sl.refreshed == null ? 'No cargo yet.' : `<b>Delivered</b>${sl.taken ? ' ' + ago(sl.taken) : ''}: ${plat} has it.`;
  return t + `<br><small>${HINT[sl.line]}</small>`;
}
// ---- the crossroads box: a FIFO lock. A carrier may follow its own flow only while no carrier of the other flow
// waits, at most 2 in a row; returners enter only when no carrier waits. Ducks of one flow share the box. ----
const LOCK = { waiters: [], inside: new Set(), axis: null, streak: { axis: null, n: 0 } };
function lockRequest(d, axis) { if (!LOCK.waiters.some(w => w.d === d)) LOCK.waiters.push({ d, axis, carrier: !!d.cargo, t: NOW }); }
function lockRelease(d) { d.granted = false; LOCK.inside.delete(d); if (!LOCK.inside.size) LOCK.axis = null; }
function lockTick() {
  for (let guard = 0; guard < 20; guard++) {
    const carrierWaits = LOCK.waiters.some(w => w.carrier);
    const k = LOCK.waiters.findIndex(w => {
      if (LOCK.axis && LOCK.axis !== w.axis) return false;
      if (!w.carrier && carrierWaits) return false;
      const otherWaits = LOCK.waiters.some(x => x.carrier && x.axis !== w.axis);
      return !(w.carrier && otherWaits && LOCK.streak.axis === w.axis && LOCK.streak.n >= 2);
    });
    if (k < 0) return;
    const w = LOCK.waiters.splice(k, 1)[0];
    w.d.granted = true; LOCK.inside.add(w.d); LOCK.axis = w.axis; STATS.lockGrants++;
    STATS.lockMaxWait = Math.max(STATS.lockMaxWait, (NOW - w.t) / 1000);
    if (w.carrier) LOCK.streak = LOCK.streak.axis === w.axis ? { axis: w.axis, n: LOCK.streak.n + 1 } : { axis: w.axis, n: 1 };
  }
}
// ---- pools: 1-D queues on their own back edges (M4) ----
// where the porters take the cargo: the van door of a line train at the berth (its middle, u0 + 2.6 + 0.7)
const PICK_C = [DOOR_C[0], HB + 0.3 + 3.3];
const POOLS = {
  C: { list: [], spot: k => [0.8, 5.2 + k * 1.0], n: 2, app: [[0.8, 4.2, 'Cq'], [0.3, 4.2], [PICK_C[0], PICK_C[1], 'Capp']] },
  Y: { list: [], spot: k => [5.1 + k * 0.8, 0.8], n: 4, app: [[4.0, 0.8, 'Yq'], [4.0, 0.3], [DOOR_Y[0], DOOR_Y[1], 'Yapp']] },
};
function reflow(pk) {
  const P_ = POOLS[pk];
  P_.list.forEach((d, k) => {
    if (!d.home || d.path.length) return;
    const [i, j] = P_.spot(k); if (Math.hypot(d.i - i, d.j - j) > 0.01) d.go([[i, j, pk + 'q']], null);
  });
}
function carryPath(sl) {
  if (sl.flow === 'C') { const [lc] = ROW_LANE[sl.row]; return [[lc, CC, 'Cc'], [lc, sl.j, 'L' + sl.row + 'c'], [sl.i, sl.j]]; }
  const wc = sl.row === 'front' ? 11.9 : sl.tj - 1.45;
  return [[YC, wc, 'Yc'], [sl.i, wc, 'W' + wc.toFixed(2)], [sl.i, sl.j]];
}
function returnPath(sl, qs) {
  if (sl.flow === 'C') { const lr = ROW_LANE[sl.row][1]; return [[lr, sl.j], [lr, CR, 'L' + sl.row + 'r'], [JOIN, CR, 'Cr'], [JOIN, qs[1], 'Cj'], [qs[0], qs[1]]]; }
  const wr = sl.row === 'front' ? 12.45 : sl.tj - 0.95;
  return [[sl.i, wr], [YR, wr, 'R' + wr.toFixed(2)], [YR, JOIN, 'Yr'], [qs[0], JOIN, 'Yj'], [qs[0], qs[1]]];
}
function joinQueue(d, pk, pathFn) {
  const P_ = POOLS[pk]; d.setState('free'); d.slot = null; d.cargo = null; d.task = 'return'; d.home = false;
  const k = P_.list.length; P_.list.push(d);
  d.go(pathFn(P_.spot(k)), () => { d.task = null; d.home = true; reflow(pk); dispatch(pk); });
}
function remaining(pk) {
  if (pk === 'C') { const t = CEN.berth; return t && (t.state === 'in' || t.state === 'dwell') ? t.parcels.length : 0; }
  const t = YRD.cur; return t && t.state !== 'out' ? t.wagons.reduce((s, w) => s + w.parcels.length, 0) : 0;
}
// Yard porters walk along the platform edge to the wagon they unload: out on lane j = Y_OUT, stand at j = Y_STAND,
// back to door dY on lane j = Y_BACK (the safety line), then up the Yard aisle.
const Y_OUT = 0.55, Y_STAND = 0.3, Y_BACK = 0.15;
const wagonI = k => BERTH + GOODS_LOCO + (k + 0.5) * WAGON; // the middle of wagon k at the stop
function dispatch(pk) {
  const P_ = POOLS[pk];
  const mine = ducks.filter(d => d.pool === pk && (d.task === 'toDoor' || d.task === 'atDoor'));
  let claimed = mine.length;
  const need = remaining(pk);
  while (claimed < need) {
    let path = P_.app, wk = null;
    if (pk === 'Y') { // the first wagon with more parcels than porters on the way to it
      const t = YRD.cur; wk = t.wagons.findIndex((w, k) => w.parcels.length > mine.filter(o => o.wk === k).length);
      if (wk < 0) break;
      const wi = wagonI(wk); path = [[4.0, 0.8, 'Yq'], [4.0, Y_OUT], [wi, Y_OUT, 'Yo'], [wi, Y_STAND, 'Yw' + wk]];
    }
    const d = P_.list.find(x => x.home); if (!d) break;
    P_.list.splice(P_.list.indexOf(d), 1); d.home = false; d.task = 'toDoor'; d.wk = wk; claimed++; mine.push(d);
    d.go(path, () => { d.task = 'atDoor'; d.lane = pk === 'Y' ? 'Yw' + wk : pk + 'app'; });
  }
  reflow(pk);
}
function doorSource(pk, d) { // what a porter at the train can take now
  if (pk === 'C') {
    const t = CEN.berth; if (!t || !(t.state === 'in' || t.state === 'dwell') || !t.parcels.length) return null;
    return { can: t.state === 'dwell', take: () => { const p = t.parcels.shift(); renderTag(t); return p; } };
  }
  const t = YRD.cur; if (!t || t.state === 'out') return null;
  const w = t.wagons[d.wk]; if (!w || !w.parcels.length) return null;
  return { can: t.state === 'dwell', take: () => { const p = w.parcels.pop(); renderTag(t); return p; } };
}
function doorTick(pk, dt) {
  for (const d of ducks) {
    if (d.pool !== pk || d.task !== 'atDoor') continue;
    const src = doorSource(pk, d);
    if (!src) { // nothing left to take: back to the queue
      joinQueue(d, pk, qs => (pk === 'C' ? [[PICK_C[0], qs[1]], [qs[0], qs[1]]] : [[d.i, Y_OUT], [qs[0], Y_OUT], [qs[0], qs[1]]])); d.wk = null; continue;
    }
    if (!src.can) { d.pickT = 0; continue; }
    d.pickT += dt; if (d.pickT < 0.6) continue;
    d.pickT = 0; pickUp(d, src.take());
  }
}
function pickUp(d, p) {
  const sl = SLOTS[p.slotKey];
  d.cargo = { slotKey: p.slotKey, at: p.at }; d.setState(sl.sealed ? 'snew' : 'new'); d.task = 'carry'; d.lane = null; d.skewNow = 0; STATS.pickups++;
  // first back to the door: Central from the van door down to the carrier lane, Yard along the platform edge
  const lead = d.pool === 'C' ? [[DOOR_C[0], DOOR_C[1], 'Cd']] : [[d.i, Y_BACK, 'Yb'], [DOOR_Y[0], Y_BACK, 'Yb']];
  d.wk = null; d.go([...lead, ...carryPath(sl)], () => deliver(d, sl));
}
function deliver(d, sl) {
  STATS.carries++; STATS.maxLoadedSkew = Math.max(STATS.maxLoadedSkew, d.skewNow);
  sl.box = 1; sl.refreshed = d.cargo.at; sl.taken = null; // the parcel goes down on the tile (new cargo replaces the old)
  joinQueue(d, sl.flow, qs => returnPath(sl, qs));
}

// ================= trains =================
// One runner moves every train (runTrain). Each train has the config of its family (LINE_CFG, GOODS_CFG, SHUTTLE_CFG[pid]):
// the track, the stop, the speeds, the dwell and the rules. Only the hooks hold family code.
// Positions are u0, the hall end of the train along its axis. A train comes in from `start`, stops with u0 at `stop`, and
// is gone when u0 passes `end` on the way out.
// States: wait (out of view: out on the line, or in the tunnel) -> in -> dwell (at the stop) -> out.
// Central adds its traverser states in its `step` hook: ready, toDeck, onDeck, back, stabled, fetch.
// Config:  kind, band (1 behind the floor, 3 in front of it), axis, c (the track across the axis), z,
//          start, stop, end, vin/ain and vout/aout (top speed u/s, acceleration u/s²), dwell (s at the stop after the work),
//          lo, hi (the part of the track drawn: cut at the hall face or the plaza; hi defaults to end), fade (the meadow fade),
//          seen (visible while u0 is below it; defaults to end), front (the tag over the far end), puff (from u0; else over
//          the leading cab), fwd (the states that move toward `end`; default 'out').
// Hooks (each optional): go(t) wait -> in; blocked(t) stays in 'in'; arrive(t) at the stop; busy(t) work left at the stop,
//          the dwell counts only when there is none; free(t) may leave now; leave(t) after the dwell; gone(t) past the end;
//          step(t, dt) the other states.
// Loading: a shuttle's arrive hook (loadShuttle) gives each parcel load to the platform crew and counts it in t.pending; the
// shuttle busy hook (t.pending > 0) keeps it at the platform until the loads are in, then it waits its dwell and leaves.
const byId = id => document.getElementById(id);
const hud = byId('hud');
const trains = []; // every vehicle set on screen: Central (band 1), goods (band 1), shuttles (band 3)
function approachV(t, key, target, vmax, acc, dt) { // move t[key] toward target with acceleration and braking
  const d = target - t[key], s = Math.sign(d);
  t.v = Math.min(vmax, (t.v || 0) + acc * dt, Math.sqrt(2 * acc * Math.abs(d)) + 0.1);
  const st = t.v * dt; if (Math.abs(d) <= st) { t[key] = target; t.v = 0; return true; }
  t[key] += s * st; return false;
}
function makeTrain(f, o, veh, meta) { // vehicles from the hall end; u0 at the config's start
  const t = { kind: f.kind, axis: f.axis, c: f.c, z: f.z, cfg: f, state: 'wait', v: 0, at: NOW, ...o, veh, meta };
  let u = 0; for (const v of veh) { v.o = u; u += v.len; } t.len = u; t.u0 = f.start;
  return t;
}
function runTrain(t, dt) {
  const f = t.cfg, s = t.state;
  if (s === 'wait') { if (f.go && f.go(t)) { t.state = 'in'; t.v = 0; } }
  else if (s === 'in') { if (!(f.blocked && f.blocked(t)) && approachV(t, 'u0', f.stop, f.vin, f.ain, dt)) { t.state = 'dwell'; t.stopT = 0; f.arrive(t); if (t.kind !== 'S') chime(t.line); } }
  else if (s === 'dwell') { if (!(f.busy && f.busy(t)) && (t.stopT += dt) > f.dwell && (!f.free || f.free(t))) { t.state = 'out'; t.v = 0; if (f.leave) f.leave(t); if (t.kind === 'S') { tone(659, 0, 0.3, 0.04); tone(523, 0.16, 0.5, 0.04); } } }
  else if (s === 'out') { t.v = Math.min(f.vout, t.v + f.aout * dt); t.u0 += t.v * dt; if (t.u0 > f.end) { dropTrain(t); if (f.gone) f.gone(t); } }
  else if (f.step) f.step(t, dt);
}
function addTrain(t) {
  t.cap = t.state === 'stabled' ? WX.snow : WX.snow * 0.5; // arriving trains bring half the snow
  t.tag = document.createElement('button'); t.tag.className = 'ttag'; t.tag._train = t; t.tag.setAttribute('aria-label', `${t.meta.code} ${t.meta.title}`); hud.appendChild(t.tag);
  trains.push(t); renderTag(t); dirty = true; return t;
}
function dropTrain(t) { t.tag.remove(); trains.splice(trains.indexOf(t), 1); dirty = true; }
function renderTag(t) {
  const m = t.meta, label = m.short ? m.short(t) : m.title, h = `<b style="background:${m.colour};color:${m.ink || '#fff'}">${m.code}</b>${label ? `<span>${label}</span>` : ''}`;
  if (t.tag._h !== h) { t.tag.innerHTML = safe(h); t.tag._h = h; t.tag._w = null; t.tag.classList.toggle('mini', !label); } // _w: measure again
}
function trainHint(t) { const m = t.meta; return `<b>${m.title}</b><br>${m.sub(t)}<br>` + m.rows(t).map(r => (r.done ? '✓ ' : '▸ ') + r.text).join('<br>'); }
const BERTH = HB + 0.3; // where a line or Yard train stops: the loco nose 0.3 clear of the hall face (owner, 2026-12-19)

// ---- Central: one berth, the traverser and 4 stabling sidings (design 3.3, spec 7.2) ----
const CEN = { queue: [], berth: null };
const SID = SIDING_I.map(i => ({ i, train: null, res: null }));
const DECK = { i: CM, v: 0, jobs: [], job: null, moving: false };
// Trains come in from the line (the C_FADE edge, high j) toward the hall: loco first, the van behind it. No part of the train
// enters the hall; the porters walk up to the van door (PICK_C).
// The sidings lie between the hall and the traverser pit, so a train reaches them over the deck and leaves over it again.
const DECK_U0 = PIT.j0 + 0.1, SIDING_U0 = 2.2;
const LINE_CFG = { kind: 'C', band: 1, axis: 'j', c: CM, z: RAIL_Z, start: C_FADE[1] + 0.2, stop: BERTH, end: C_FADE[1], vin: 5, ain: 2.5, vout: 6, aout: 2, dwell: 1.5,
  lo: HB, fade: C_FADE, puff: 0.8, fwd: ['toDeck', 'fetch', 'out'],
  blocked: t => DECK.job && DECK.job.t === t && !DECK.job.step, // the traverser lines up first
  arrive: () => dispatch('C'), busy: t => t.parcels.length,
  leave: t => { t.state = 'ready'; DECK.jobs.push({ type: 'stable', t, step: 0 }); }, // not out: the deck takes it to a siding
  step(t, dt) {
    if (t.state === 'toDeck' || t.state === 'fetch') { if (approachV(t, 'u0', DECK_U0, 2.2, 1.5, dt)) { t.state = 'onDeck'; if (CEN.berth === t) CEN.berth = null; } } // backs onto the deck
    else if (t.state === 'onDeck') t.c = DECK.i;
    else if (t.state === 'back' && approachV(t, 'u0', SIDING_U0, 2.2, 1.5, dt)) t.state = 'stabled'; // loco first onto the siding
  } };
function lineInterval(line) {
  const l = BOARD && (BOARD.lines || []).find(x => x.id === line);
  if (l && l.every_s) return l.every_s * 1000;
  if (l && l.last_run && l.next_run) return Date.parse(l.next_run) - Date.parse(l.last_run);
  return 10 * 60000;
}
function centralTrain(line, entry) {
  const key = Object.keys(SLOTS).find(k => SLOTS[k].pid === 'p1' && SLOTS[k].line === line);
  return makeTrain(LINE_CFG, { line, entry, at: entry ? Date.parse(entry.at) : NOW, slotKey: key, parcels: [] },
    [{ len: 2.6, vd: centralLoco(line) }, { len: 1.4, vd: centralVan(line), van: true }], { code: line, colour: COL[line], title: NAME[line], // from the hall end: loco, van
      short: tt => (tt.state === 'stabled' ? '' : NAME[line]),
      sub: tt => `from ${tt.entry ? tt.entry.origin : ORIGIN[line]}${tt.entry && tt.entry.stops > 1 ? ` · ${tt.entry.stops} stops` : ''} · arrived ${ago(tt.at)}`
        + (tt.state === 'stabled' ? `<br>Stands on siding ${SID.indexOf(tt.siding) + 1} for ${mins(Math.max(0, tt.leaveAt - NOW))} more` : tt.state === 'wait' ? '<br>Waits on the line for the berth' : tt.state === 'out' ? '<br>Goes back to the line, empty' : ''),
      rows: tt => [{ text: `${SLOTS[key].carry} → htunteza.com`, done: !tt.parcels.length }] });
}
function lineArrival(line, entry, parkedOn) {
  if (!SL.some(sl => sl.pid === 'p1' && sl.line === line)) return;
  if (parkedOn != null) { // page load: the latest trains stand on the sidings already
    const t = centralTrain(line, entry), s = SID[parkedOn];
    Object.assign(t, { state: 'stabled', c: s.i, siding: s }); t.u0 = SIDING_U0; s.train = t;
    t.leaveAt = Math.max(NOW, t.at + (0.25 + 0.5 * Math.random()) * lineInterval(line));
    addTrain(t); return;
  }
  const waiting = CEN.queue.find(t => t.line === line);
  if (waiting) { waiting.entry = entry; waiting.at = Date.parse(entry.at); return; } // newer data rides on the waiting train
  const t = centralTrain(line, entry);
  t.parcels = [{ slotKey: t.slotKey, at: t.at }];
  CEN.queue.push(t); addTrain(t);
}
function capTick(dt) { for (const t of trains) { if ((t.v || 0) > 0.05) t.cap = Math.max(0, t.cap - 0.05 * dt); else if (t.state === 'stabled') t.cap = Math.min(WX.snow, t.cap + WX.snow * dt / 1800); } }
function centralTick(dt) {
  // the next train comes in when the berth is free, the traverser is free, and no train runs out on the main line
  if (!CEN.berth && CEN.queue.length && !DECK.job && !trains.some(o => o.kind === 'C' && o.state === 'out')) {
    const t = CEN.queue.shift(); t.state = 'in'; t.v = 0; CEN.berth = t;
    DECK.job = { type: 'pass', t, step: 0 }; // the deck carries the main line: it stays at CM until the train is past the pit
    for (const o of trains) if (o.kind === 'C' && o !== t && o.line === t.line && !o.leaving) o.leaveAt = NOW; // a newer train sends the older away
  }
  for (const t of trains) if (t.kind === 'C') runTrain(t, dt); // the live list: a train that drops out ends the pass for the one behind it this frame
  // stays that ran out
  for (const s of SID) if (s.train && !s.train.leaving && s.train.state === 'stabled' && s.train.leaveAt <= NOW) { s.train.leaving = true; DECK.jobs.push({ type: 'send', t: s.train, s, step: 0 }); }
  deckTick(dt);
}
function trainTick(dt) { centralTick(dt); for (const t of trains.slice()) if (t.kind !== 'C') runTrain(t, dt); capTick(dt); }
function deckTo(i, dt) { const done = approachV(DECK, 'i', i, 1.6, 1.2, dt); DECK.moving = !done; return done; }
function pickDeckJob() {
  const st = DECK.jobs.find(j => j.type === 'stable'), sends = DECK.jobs.filter(j => j.type === 'send');
  const free = SID.some(s => !s.train && !s.res);
  let job = null;
  if (st && free) job = st; // a stable job goes first when a siding is free, so the berth clears fast
  else if (sends.length) job = sends[0];
  else if (st) { // all four sidings full: the stabled train with the least stay left leaves early
    const cand = SID.filter(s => s.train && s.train.state === 'stabled' && !s.train.leaving).sort((a, b) => a.train.leaveAt - b.train.leaveAt)[0];
    if (cand) { cand.train.leaving = true; STATS.earlyLeaves++; job = { type: 'send', t: cand.train, s: cand, step: 0 }; DECK.jobs.push(job); }
  }
  if (job) { DECK.jobs.splice(DECK.jobs.indexOf(job), 1); DECK.job = job; }
}
function deckTick(dt) {
  if (!DECK.job) pickDeckJob();
  const j = DECK.job; if (!j) { DECK.moving = false; return; }
  const t = j.t;
  if (j.type === 'pass') { // an arriving train crosses the pit
    if (j.step === 0 && deckTo(CM, dt)) j.step = 1;
    else if (j.step === 1 && (t.state !== 'in' || t.u0 + t.len < PIT.j0 - 0.05)) DECK.job = null;
  } else if (j.type === 'stable') {
    if (j.step === 0 && deckTo(CM, dt)) { t.state = 'toDeck'; t.v = 0; j.step = 1; }
    else if (j.step === 1 && t.state === 'onDeck') { j.s = SID.find(s => !s.train && !s.res); j.s.res = t; j.step = 2; }
    else if (j.step === 2 && deckTo(j.s.i, dt)) { t.c = j.s.i; t.state = 'back'; t.v = 0; j.step = 3; }
    else if (j.step === 3 && t.state === 'stabled') {
      j.s.train = t; j.s.res = null; t.siding = j.s; STATS.stabled++; DECK.job = null;
      if (!t.leaveAt) t.leaveAt = t.at + (0.25 + 0.5 * Math.random()) * lineInterval(t.line);
    }
  } else {
    if (j.step === 0 && deckTo(j.s.i, dt)) { t.state = 'fetch'; t.v = 0; j.step = 1; }
    else if (j.step === 1 && t.state === 'onDeck') { j.s.train = null; j.step = 2; }
    else if (j.step === 2 && deckTo(CM, dt)) { t.c = CM; t.state = 'out'; t.v = 0; t.veh[1].vd = centralVan(t.line, true); j.step = 3; }
    else if (j.step === 3 && t.u0 > PIT.j1 + 0.1) { STATS.sentAway++; DECK.job = null; }
  }
}

// ---- Yard: the goods train comes in from the line (Y_FADE, high i) toward the hall, loco first, and stops once at BERTH.
// The porters walk along the platform edge to each wagon. When it is empty, it backs out to the line the way it came
// (white lamp on the last wagon). A new goods train waits out on the line until the empty one is gone: there is one
// Yard track. ----
const YRD = { cur: null, waiting: null };
const GOODS_LOCO = 2.2, WAGON = 1.1, MAX_WAGONS = 9; // 9 wagons reach to i = 12.1, inside the floor
const GOODS_CFG = { kind: 'Y', band: 1, axis: 'i', c: YM, z: RAIL_Z, start: Y_FADE[1] + 0.1, stop: BERTH, end: Y_FADE[1], vin: 4, ain: 2, vout: 4, aout: 1.5, dwell: 1.5,
  lo: HB, fade: Y_FADE, puff: 0.55,
  arrive: () => dispatch('Y'), busy: t => t.wagons.some(w => w.parcels.length),
  leave: t => { t.veh[t.veh.length - 1].vd = goodsWagon('lead'); renderTag(t); }, // empty: backs out, last wagon first
  gone: () => { YRD.cur = null; if (YRD.waiting) { const w = YRD.waiting; YRD.waiting = null; startGoods(w); } } };
function yardArrival(drops) {
  if (YRD.cur) { // at most one train waits out on the line; newer drops ride on it
    if (!YRD.waiting) YRD.waiting = [];
    for (const d of drops) { const o = YRD.waiting.find(x => x.name === d.name); if (o) Object.assign(o, d); else YRD.waiting.push(d); }
    dirty = true; return;
  }
  startGoods(drops);
}
function startGoods(drops) {
  if (drops.length > MAX_WAGONS) { YRD.waiting = [...(YRD.waiting || []), ...drops.slice(MAX_WAGONS)]; drops = drops.slice(0, MAX_WAGONS); } // the rest takes the next train
  const at = Math.max(...drops.map(d => d.at || NOW)), n = drops.length, nd = `${n} drop${n > 1 ? 's' : ''}`;
  const wagons = drops.map(d => ({ drop: d, parcels: d.slots.map(s => ({ slotKey: s, at: d.at || at, sealed: SLOTS[s].sealed })) }));
  // vehicles from the hall end: the loco (it leads), then wagon 1 ... wagon n; wagon 1 reaches the door first
  YRD.cur = addTrain(makeTrain(GOODS_CFG, { state: 'in', wagons, at, drops },
    [{ len: GOODS_LOCO, vd: shunter() }, ...wagons.map((w, k) => ({ len: WAGON, vd: goodsWagon(k === n - 1 ? 'tail' : ''), wagon: w }))],
    { code: 'Y', colour: YELLOW, ink: NAVY, title: 'Yard goods', short: tt => `Yard goods · ${tt.state === 'out' ? 'empty' : nd}`,
      sub: tt => `from the collectors · ${nd} · arrived ${ago(at)}` + (tt.state === 'out' ? '<br>Goes back to the line, empty' : ''),
      rows: () => wagons.map(w => ({ text: `${w.drop.name} → ${[...new Set(w.drop.slots.map(x => PLAT_NAME[SLOTS[x].pid]))].join(', ')}`, done: !w.parcels.length })) }));
}

// ---- departures: push-pull shuttles in the cuttings; Glance and ink share one track ----
// Track 2 is a stub with two sectors: 2B (ink) at the buffer end, 2A (Glance) in front of it at the portal.
// Glance may come in while ink stands; ink comes in only to an empty platform and leaves only when 2A is clear.
// A held shuttle waits in the tunnel (hidden): on a stub track it cannot stand in front of a train that must still leave.
const SH = { site: null, two: [] };
const onTwo = t => t.state !== 'wait'; // past the portal: moving in, standing or leaving
function twoFree(t) { // may t move now? (in: enter; out: leave)
  const others = SH.two.filter(x => x !== t && onTwo(x));
  if (t.state === 'wait') return t.pid === 'p2' ? !others.some(x => x.pid === 'p2' || x.state === 'in' || x.state === 'out') : !others.length; // 2A holds one Glance
  return t.pid === 'p2' || !others.length; // ink leaves through 2A
}
// stops: 1 at 2.1; 2B ink 2.9..7.3, 2A Glance 7.4..11.8 (the hood rim). They come in from the tunnel and go back into it.
const SHUTTLE_CFG = {};
for (const [pid, stop] of [['p1', 2.1], ['p2', 7.4], ['p3', 2.9]]) {
  const one = pid === 'p1';
  SHUTTLE_CFG[pid] = { kind: 'S', band: 3, axis: one ? 'j' : 'i', c: one ? SITE_I : GI_J, z: CUT_Z, start: 17.6, stop, end: 17.6, vin: 5, ain: 2.2, vout: 6, aout: 2, dwell: 3,
    lo: -1e9, hi: one ? PLAZA.j1 : PLAZA.i1, seen: one ? PLAZA.j0 : PLAZA.i0, front: true,
    go: t => SH.two.find(x => x.state === 'wait') === t && twoFree(t), // the first held shuttle goes when its sector and the way to it are free
    arrive: loadShuttle, busy: t => t.pending > 0 && NOW - t.loadAt < 90000, free: t => one || twoFree(t), // loads in (90 s at most: never stuck)
    gone: t => { if (one) SH.site = null; else SH.two.splice(SH.two.indexOf(t), 1); } };
}
function shuttle(pid) {
  const n = +pid.slice(1), f = SHUTTLE_CFG[pid], lv = LIVERY[n];
  return makeTrain(f, { pid, n, state: pid === 'p1' ? 'in' : 'wait', took: [] }, [{ len: 2.2, vd: cabCar(f.axis, n, false) }, { len: 2.2, vd: cabCar(f.axis, n, true) }],
    { code: PLAT_CODE[pid], colour: lv.body, ink: n === 3 ? '#111' : '#fff', title: `To ${PLAT_NAME[pid]}`,
      sub: tt => !tt.loaded ? (pid === 'p2' ? 'Glance shuttle · takes widgets whose cache expired' : 'takes every new cargo on its platform')
        : tt.took.length ? `took ${tt.took.length} new cargo` : 'nothing new to take',
      rows: tt => (tt.loaded ? tt.took.map(x => ({ text: x, done: true })) : []) });
}
// A shuttle comes only for cargo that it will take (owner, 2026-12-19): a parcel waits on a tile of its platform, and its
// reader took it by the data (NB.takenAt, the rule of both pages): the site wrote its file after the cargo came; Glance: a
// widget cache period ended; ink: a 5 min mark passed. departure and loadShuttle share this rule. A parcel that a porter
// set down late goes with the next shuttle, at the next minute at most (wallMinute asks each platform each minute).
const due = sl => waitsOn(sl) && !!BOARD && NB.takenAt(sl, BOARD, NOW) >= sl.refreshed;
function departure(pid) {
  if (!SL.some(sl => sl.pid === pid && due(sl))) return; // nothing to take: no shuttle
  if (pid === 'p1') { if (!SH.site) SH.site = addTrain(shuttle('p1')); return; }
  if (SH.two.some(t => t.pid === pid && (t.state === 'wait' || t.state === 'in'))) return; // one is already coming
  SH.two.push(addTrain(shuttle(pid)));
}
function loadShuttle(t) {
  const pid = t.pid, c = crewOf(pid);
  t.pending = 0; t.loadAt = NOW;
  for (const sl of SL) {
    if (sl.pid !== pid || !due(sl)) continue;
    sl.box = 2; t.took.push(sl.label + (sl.sealed ? ' (sealed)' : '')); t.pending++; c.q.push({ t, sl });
  }
  t.loaded = true; renderTag(t);
}
// ---- Loading (owner, 2026-12-19): two crew ducks per platform (no lane, no tile where they stand). Platform 1: at the edge,
// past the buffer end, at the end of the cross aisle. Platform 2: behind the gap between the last two front tiles (2A),
// where a phone sees them; they reach the edge through that gap. When a shuttle stops, a free crew duck walks along the edge
// to the door, takes the walk back to the tile, picks the parcel up, carries it to the door on the out walk, puts it in and walks
// back to its spot. Two loads run at a time; the shuttle busy hook (t.pending) keeps the shuttle until all are in.
// Each walk is a one-way loop: out on one lane, back on another, so no two ducks meet head-on.
// Platform 1 (door side i = 13.45): out along the lane between rows B and A (i = 11.2) to j = 3.4 and across to the door;
// back along the platform edge, then into the tile (row A) or through the gap above the tile in row A (row B).
// Platform 2: a front-row tile is straight off the edge (along it when the tile is past the shuttle). A store tile: out by
// the return walkway on the aisle side, up the Yard carrier lane and along the front-row carrier walkway (j = 11.9) to an
// out gap between front tiles; back through the next gap, the front-row return walkway (j = 12.45), the Yard return lane
// and its store row's carrier walkway.
const EDGE_I = 13.45, EDGE_J = 14.05, P1_LANE = 11.2, P1_X = 3.4, GAPS = { p3: [5.0, 6.6], p2: [8.2, 9.8] };
function loadWalk(t, sl) { // [out, back]: the points to the door, and from the door back to the tile
  const tile = [sl.i, sl.j];
  if (t.pid === 'p1') {
    const out = [[P1_LANE, sl.j], [P1_LANE, P1_X, 'P1o'], [EDGE_I, P1_X, 'P1x']];
    if (sl.row === 'A') return [out, [[EDGE_I, sl.j, 'P1e'], tile]];
    const g = sl.tj + 0.8; // the gap in row A next to this row B tile
    return [out, [[EDGE_I, g, 'P1e'], [sl.i, g, 'P1g' + g.toFixed(1)], tile]];
  }
  if (sl.row === 'front') { // its own column: straight to the edge; along it when the tile is past the shuttle
    const di = clamp(sl.i, t.cfg.stop + 0.3, t.cfg.stop + t.len - 0.3), out = [[sl.i, EDGE_J]];
    if (Math.abs(di - sl.i) > 0.01) out.push([di, EDGE_J]);
    return [out, [...out.slice().reverse(), tile]];
  }
  const [go, gb] = GAPS[t.pid], wr = sl.tj - 0.95, wc = sl.tj - 1.45;
  return [[[sl.i, wr], [YC, wr, 'R' + wr.toFixed(2)], [YC, 11.9, 'Yc'], [go, 11.9, 'W11.90'], [go, EDGE_J, 'G' + go]],
    [[gb, EDGE_J, 'E' + t.pid], [gb, 12.45, 'G' + gb], [YR, 12.45, 'R12.45'], [YR, wc, 'Yr'], [sl.i, wc, 'W' + wc.toFixed(2)], tile]];
}
// at: the spot of crew duck k; via: where it joins the platform edge (out and back). Platform 2: each duck has its own way
// to the edge (the gap between the last two front tiles, or past the last tile), so the two never meet head-on there.
const CREW = { p1: { code: '1', q: [], at: k => [EDGE_I, 2.2 + k * 0.6], via: () => [EDGE_I, P1_X] },
  p2: { code: '2', q: [], at: k => [11.4 + k * 1.85, 12.25], via: k => [11.4 + k * 1.85, EDGE_J] } };
const crewOf = pid => CREW[pid === 'p1' ? 'p1' : 'p2'];
const hold = (d, f) => { d.pickT = 0; d.wait = f; }; // a 0.6 s stop (a pick-up or a put), then f
function crewTick(dt) {
  for (const d of ducks) {
    if (d.wait && (d.pickT += dt) >= 0.6) { const f = d.wait; d.wait = null; f(); }
    const c = d.crew; if (!c || d.task || !c.q.length) continue;
    const { t, sl } = c.q.shift();
    if (!trains.includes(t)) { sl.box = 1; continue; } // the shuttle left without it: the parcel waits for the next one
    const [out, back] = loadWalk(t, sl), door = out[out.length - 1];
    d.task = 'load';
    d.go([d.via, [door[0], door[1]], ...back], () => hold(d, () => {
      sl.box = 0; d.cargo = { slotKey: sl.key, at: sl.refreshed }; d.setState(sl.sealed ? 'snew' : 'new'); d.skewNow = 0;
      d.go(out, () => { d.lane = door[2] || null; d.put = t; hold(d, () => { t.pending--; sl.taken = NOW; d.cargo = d.put = null; d.setState('free'); d.go([d.via, d.spot], () => { d.task = null; }); }); });
    }));
  }
}

// ================= start state =================
for (const pk of ['C', 'Y']) for (let k = 0; k < POOLS[pk].n; k++) { const [i, j] = POOLS[pk].spot(k); const d = new Duck('free', i, j, pk); d.home = true; POOLS[pk].list.push(d); }
for (const c of Object.values(CREW)) for (const k of [0, 1]) { const d = new Duck('free', ...c.at(k), 'K'); d.crew = c; d.spot = c.at(k); d.via = c.via(k); }

// ================= first load: the scene shows when its data is in =================
// The canvas stays hidden (the page shows its plain ground colour) until board.json, now.json and the core ducks are in (decoded),
// or for 2.5 s at most. Before, the first frames showed a dark sky with empty tiles, then jumped to the real scene.
const GATE = { board: false, wx: false, ducks: false };
let shown = false;
function reveal(k) {
  if (k) GATE[k] = true;
  if (shown || !(GATE.board && GATE.wx && GATE.ducks)) return;
  shown = true; dirty = true; staticDirty = true; document.documentElement.classList.add('scene-on');
  renderWxBox(); // the weather box waits for now.json too (no "No recent weather" flash)
}
setTimeout(() => { GATE.board = GATE.wx = GATE.ducks = true; reveal(); }, 2500);

// ================= live data: board.json (spec 7.2) =================
const YARD_SOURCES = NB.YARD; // the Yard drops and their tiles (header script)
let BOARD = null;
const seenArr = new Set(), yardSeen = {}, outSeen = {};
const pick = (b, ids) => { const t = NB.times(b); return Object.fromEntries(ids.filter(k => t[k] != null).map(k => [k, t[k]])); };
const yardTimes = b => pick(b, Object.keys(YARD_SOURCES));
const outTimes = b => pick(b, (b.outputs || []).map(o => o.id));
function initFromBoard(b) {
  const yt = yardTimes(b);
  Object.assign(yardSeen, yt); Object.assign(outSeen, outTimes(b));
  (b.arrivals || []).forEach(a => seenArr.add(`${a.at}|${a.line}|${a.origin}`));
  const parked = new Set();
  for (const a of b.arrivals || []) { // newest first: up to 4 lines stand on the sidings
    if (parked.size >= SID.length || parked.has(a.line) || NOW - Date.parse(a.at) > 0.75 * lineInterval(a.line)) continue;
    if (!SL.some(sl => sl.pid === 'p1' && sl.line === a.line)) continue;
    lineArrival(a.line, a, parked.size); parked.add(a.line);
  }
  const at = NB.times(b);
  for (const sl of SL) { // the start state follows the rule of both pages: a parcel waits when its reader has not taken it
    const arrived = NB.cargoAt(sl, b, at), left = NB.takenAt(sl, b, NOW, at), isNew = arrived != null && (left == null || arrived > left);
    sl.refreshed = arrived; sl.taken = isNew ? null : left;
    sl.box = +isNew;
  }
}
function applyBoard(b) {
  for (const a of (b.arrivals || []).slice().reverse()) {
    const k = `${a.at}|${a.line}|${a.origin}`;
    if (seenArr.has(k)) continue;
    seenArr.add(k); lineArrival(a.line, a);
  }
  const yt = yardTimes(b), drops = [];
  for (const [key, t] of Object.entries(yt)) {
    if (yardSeen[key] == null || t > yardSeen[key] + 20000) { const [name, slots] = YARD_SOURCES[key]; drops.push({ name, slots, at: t }); }
    yardSeen[key] = t;
  }
  if (drops.length) yardArrival(drops);
  let siteLeft = false;
  for (const [id, t] of Object.entries(outTimes(b))) { if (outSeen[id] != null && t > outSeen[id] + 20000) siteLeft = true; outSeen[id] = t; }
  if (siteLeft) departure('p1');
}
let lastPoll = 0;
async function poll() {
  // A hidden tab polls once a minute (each 30 s while it shows), so the tab title can say when the board is old. Its scene
  // stands still (rAF stops there) and goes on when the tab shows.
  if (document.hidden && BOARD && Date.now() - lastPoll < 55000) return;
  lastPoll = Date.now();
  const b = await NB.load(); // the header script keeps the board age (NB.age); null: keep the last state
  if (b) {
    LIVEB = b; if (RP) return reveal('board'); // replay: the tape drives the scene; the header keeps the live board
    const prev = BOARD; BOARD = b; onPassengers(b.passengers_today);
    if (!prev) { initFromBoard(b); wxUpdate(); } else if (b.generated_at !== prev.generated_at) applyBoard(b);
    if (prev && JSON.stringify(b.surface || null) !== JSON.stringify(prev.surface || null)) wxUpdate(); // wet, snow, frost from board.py
  }
  reveal('board');
}
poll(); setInterval(poll, 30000);
document.addEventListener('visibilitychange', () => { if (!document.hidden) { poll(); if (NOW - lastNowPoll > 300000) pollNow(); } });
// each minute the rule (due) says which platforms get a shuttle: Glance when a cache period ended, ink at 5 min marks
let nextMinute = Math.ceil(NOW / 60000) * 60000;
function wallMinute() { departure('p1'); departure('p2'); departure('p3'); }
// when the shuttle takes a waiting parcel (the tile card): the time of the rule; a parcel set down late: the next minute
const dueAt = sl => (BOARD && NB.tileDue(sl, BOARD, NOW)) || nextMinute;
// [text, ms] of the next shuttle of a platform, from the data: the same answer as the platform tiles of the hall
const nextDue = pid => NB.shuttle(pid, BOARD, NOW);

// ================= Camera lost (docs/plans/cloudflare-edge.md "Offline rule") =================
// NB.age() says offline: the scene stops (no work, no motion; a pan or a zoom draws the same still picture again). The CSS
// ([data-age=offline]) turns it grey under #off: static noise, the camera text with the time of the last board, and the
// NO SIGNAL plate. A live or old board brings the scene back where it stopped.
let OFF = false, noise = false;
function camera(off) {
  if (off === OFF) return;
  OFF = off; dirty = true;
  if (!off) { wxOverlayKick(); return; }
  const at = BOARD ? NB.stamp(BOARD) : '';
  byId('offt').textContent = at || '---------- --:--:--';
  byId('offs').textContent = at ? `Last picture ${at.slice(11, 16)} · the station is offline` : 'No picture from the station';
  if (noise) return;
  noise = true; // one noise picture, a third of the screen size; the CSS moves it (not with reduced motion)
  const c = document.querySelector('#off canvas'), W = c.width = Math.ceil(innerWidth / 3), H = c.height = Math.ceil(innerHeight / 3);
  const x = c.getContext('2d'), im = x.createImageData(W, H);
  for (let k = 0; k < im.data.length; k += 4) { im.data[k] = im.data[k + 1] = im.data[k + 2] = Math.random() * 255 | 0; im.data[k + 3] = Math.random() < 0.5 ? 70 : 0; }
  x.putImageData(im, 0, 0);
}

// ================= main loop =================
let last = performance.now();
function work(dt) { // the cargo work: trains, the crossroads lock, the porters
  while (nextMinute <= NOW) { wallMinute(); nextMinute += 60000; }
  trainTick(dt);
  lockTick();
  for (const d of ducks) d.step(dt);
  doorTick('C', dt); doorTick('Y', dt); crewTick(dt);
}
function sim(dt) { work(dt); folTick(dt); visitorTick(dt); locoTick(dt); janitorTick(dt); } // the moves that run on scene time
function tick(now) {
  const dt = Math.min(0.1, (now - last) / 1000); last = now;
  camera(!RP && NB.age().state === 'offline'); // the replay has its own picture (PLAYBACK), never Camera lost
  if (OFF) { NOW = RP ? RP() : Date.now(); if (dirty) render(now); requestAnimationFrame(tick); return; } // Camera lost: the still picture
  let sd = dt; // scene seconds in this frame
  if (RP) { // replay: the scene runs at the tape speed (60x: the ducks run 60 times as fast; a tape that stands: so does the scene), in
    // steps of 0.1 s, at most 1 s of scene time a frame; past that cap the moves fall behind but the clock keeps up
    const T = RP(); sd = 0;
    for (let left = Math.min(1, (T - NOW) / 1000); left > 1e-3; left -= 0.1) { const s_ = Math.min(0.1, left); NOW += s_ * 1000; sim(s_); sd += s_; }
    NOW = T;
  } else { NOW = Date.now(); sim(dt); }
  crowTick(dt); gestureTick(now); staffTick(); truckTick(); // looks only: real time
  for (const d of ducks) if (!d.path.length && !d.task && Math.random() < sd / 12) { d.flip = !d.flip; dirty = true; } // idle ducks look around
  render(now);
  if (!duckMore && STATS.frames) moreDucks(); // after the first draw
  requestAnimationFrame(tick);
}
requestAnimationFrame(tick);

// ================= hints, taps, zoom =================
const tip = byId('tip');
// The page scrolls as a document (SC): #wrap carries the scroll range, #view (page content, moved by place()) holds the canvases.
const wrap = byId('wrap'), sizer = byId('sizer'), zl = byId('zl'), VIEWE = byId('view'), SC = document.scrollingElement;
history.scrollRestoration = 'manual'; // the first view sets the scroll position
let tipFor = null, Z = 1, padX = 0, padY = 0, DOCW = 0, DOCH = 0, PL = -1, PT = -1, jump = false; // jump: a zoom; draw the next frame without the 30 fps cap. DOCW, DOCH: the page size (applyPad); PL, PT: where #view is (place())
function toWorld(cx, cy) { return [(cx + SC.scrollLeft - padX) / Z, (cy + SC.scrollTop - padY) / Z]; }
function floorAt(wx, wy, z = 0) { const x = wx - OX, y = wy - OY + z * U, a = x / (C30 * U), b = y / (S30 * U); return [(a + b) / 2, (b - a) / 2]; }
function hitDuck(wx, wy) {
  const w = 1.9 * U; let best = null;
  for (const d of ducks) if (wx > d.x - w * 0.3 && wx < d.x + w * 0.3 && wy > d.y - w * 0.85 && wy < d.y + w * 0.08 && (!best || d.key > best.key)) best = d;
  return best;
}
function hitTile(wx, wy) { const [i, j] = floorAt(wx, wy); return SL.find(sl => Math.abs(i - sl.ti) < 0.7 && Math.abs(j - sl.tj) < 0.7) || null; }
function trainBox(t) { // world i/j box of a train
  const a = t.u0, b = t.u0 + t.len;
  return t.axis === 'i' ? [a, b, t.c - 0.5, t.c + 0.5] : [t.c - 0.5, t.c + 0.5, a, b];
}
function hitTrain(wx, wy) {
  for (const t of trains) {
    const [i0, i1, j0, j1] = trainBox(t), zm = t.z + 0.7, [i, j] = floorAt(wx, wy, zm);
    if (i > i0 - 0.2 && i < i1 + 0.2 && j > j0 - 0.2 && j < j1 + 0.2 && trainVisible(t)) return t;
  }
  return null;
}
function trainVisible(t) { const f = t.cfg; return t.u0 + t.len > f.lo + 0.3 && t.u0 < (f.seen ?? f.end); }
const BOARDS = [ // live LED plates; hit areas in floor coords at their height
  { id: 'hallY', plane: 'i', f: HB + 0.02, c0: -3.95, c1: -1.9, z0: 1.75, z1: 2.55, code: 'Y', hint: () => `<b>Yard</b> · collectors drop data here.<br>${hallLed('Y')}<br><small>A goods train brings one wagon per drop. The Yard porters carry the parcels to Glance and ink.</small>` },
  { id: 'hallC', plane: 'j', f: HB + 0.02, c0: -3.95, c1: -1.9, z0: 1.75, z1: 2.55, code: 'C', hint: () => `<b>Central</b> · line trains into the hub.<br>${hallLed('C')}<br><small>After unloading, a train rolls onto the traverser and stands on a siding for a while.</small>` },
  { id: 'plaza', plane: 'i', f: 16.25, c0: 14.6, c1: 17.0, z0: 0.6, z1: 1.8, code: '1·2', hint: () => `<b>Departures</b><br>1 htunteza.com: ${plazaLed('p1')}<br>2A Glance: ${plazaLed('p2')}<br>2B ink: ${plazaLed('p3')}` },
  // destination signs on the portal hoods (owner, 2026-12-19): where the shuttles go and the reader's state; a tap opens the card
  { id: 's1', plane: 'i', f: SITE_I, c0: 12.7, c1: 14.2, z0: 0.48, z1: 1.4, code: '1', hint: () => `<b>Platform 1 · to htunteza.com</b><br>The site was updated ${LEDS.s1}<br>Shuttle: ${plazaLed('p1')}<br><small>The shuttle takes new cargo when the site writes now.json.</small>` },
  { id: 's2', plane: 'j', f: GI_J, c0: 11.85, c1: 13.1, z0: 0.48, z1: 1.4, code: '2', hint: () => `<b>Platform 2 · to Glance and ink</b><br>2A Glance: ${plazaLed('p2')}<br>2B ink: ${plazaLed('p3')}<br><small>Glance takes widgets whose cache expired; ink takes all new cargo.</small>` },
];
function hitBoard(wx, wy) {
  for (const b of BOARDS) {
    const pts = b.plane === 'i' ? [P(b.f, b.c1, b.z0), P(b.f, b.c0, b.z0), P(b.f, b.c0, b.z1), P(b.f, b.c1, b.z1)] : [P(b.c0, b.f, b.z0), P(b.c1, b.f, b.z0), P(b.c1, b.f, b.z1), P(b.c0, b.f, b.z1)];
    let inside = false; for (let a = 0, c = 3; a < 4; c = a++) { const [xa, ya] = pts[a], [xc, yc] = pts[c]; if ((ya > wy) !== (yc > wy) && wx < (xc - xa) * (wy - ya) / (yc - ya) + xa) inside = !inside; }
    if (inside) return b;
  }
  return null;
}
function hitWeather(wx, wy) {
  if (wy < Y_H - 10) return true; // the sky
  const [i, j] = floorAt(wx, wy, GRASS_Z);
  if (Math.abs(i - 7) < 2.2 && Math.abs(j + 3.8) < 1.4) return true; // the pond
  const [sx, sy] = P(SOCK[0], SOCK[1], 1.8); return Math.abs(wx - sx) < 30 && Math.abs(wy - sy) < 60; // the windsock
}
function weatherHint() {
  const hh = x => (x == null || typeof x === 'string' ? '–' : `${String(Math.floor(((x % 24) + 24) % 24)).padStart(2, '0')}:${String(Math.round((x % 1) * 60) % 60).padStart(2, '0')}`);
  const word = (WX.cond === 'unknown' ? 'Weather not available' : COND_LABEL[WX.cond]) || WX.cond;
  const src = WX.preview ? 'preview' : WX.wAge < Infinity ? `now.json, ${mins(WX.wAge)} ago` : 'no data';
  let t = `<b>${word}${WX.city ? ' · ' + WX.city : ''}</b> (${src})<br>`;
  if (WX.t != null) t += `${Math.round(WX.t)} °C · `;
  t += `wind ${WX.wind} m/s (no direction in the data; drawn left to right)<br>`;
  t += WX.band ? `Air: ${WX.band}${WX.pol ? ' (' + WX.pol + (WX.aqi ? ' ' + WX.aqi : '') + ')' : ''}${HAZE[WX.band] ? ' · drawn as haze' : ''}<br>` : 'Air: no recent value<br>';
  t += `Sun: up ${hh(WX.sr)}, down ${hh(WX.ss)} · light ${WX.lightEst ? 'estimated' : WX.L != null ? 'measured ' + Math.round(WX.L) + ' W/m²' : 'from the sun position'}<br>`;
  if (WX.wet || WX.snow || WX.frost) t += `Ground: wet ${WX.wet}, snow ${WX.snow}, frost ${WX.frost}<br>`;
  if (WX.aurora) t += `Northern lights likely${WX.aurora.kp != null ? ' (Kp ' + WX.aurora.kp + ')' : ''}${NIGHT < 0.6 ? ', shown after dark' : ''}<br>`;
  if (WX.holiday) t += `Holiday today: ${WX.holiday.name}<br>`;
  return t + '<small>Rain streaks, flakes and flash times are drawn to illustrate; the state itself is real.</small>';
}
function ticket(x) {
  if (x.hit) x = x.hit; // the card of what the follow mode follows now
  let code = '', colour = NAVY, ink = YELLOW, html = '';
  if (x._duck || x._tile) { const d = x._duck, sl = x._tile || (d.cargo && SLOTS[d.cargo.slotKey]); html = d ? d.hint() : slotHint(sl); if (sl) { code = sl.line; colour = COL[sl.line]; ink = '#fff'; } }
  else if (x._train) { const m = x._train.meta; html = trainHint(x._train); code = m.code; colour = m.colour; ink = m.ink || '#fff'; }
  else if (x._board) { html = x._board.hint(); code = x._board.code; }
  else if (x._staff) { html = staffHint(x._staff); code = 'S'; }
  else if (x._vis) { html = visitorHint(); code = '1'; }
  else if (x._crow) { html = crowHint(); code = 'B'; colour = '#16181d'; ink = '#fff'; }
  else if (x._wx) { html = weatherHint(); code = 'W'; colour = '#2b3e6c'; ink = '#fff'; }
  return `<div class="stub" style="background:${colour};color:${ink}">${code}</div><div class="body">${html}</div>`;
}
function hitAt(e) {
  const b = e.target.closest && e.target.closest('.ttag');
  if (b) return { _train: b._train };
  const [wx, wy] = toWorld(e.clientX, e.clientY);
  const d = hitDuck(wx, wy), sl = d ? null : hitTile(wx, wy), t = d || sl ? null : hitTrain(wx, wy), bd = d || sl || t ? null : hitBoard(wx, wy);
  const vi = d ? null : hitVisitor(wx, wy), st = d || vi ? null : hitStaff(wx, wy), cr = d || vi || st ? null : hitCrows(wx, wy);
  const wh = d || sl || t || bd || vi || cr || st ? null : hitWeather(wx, wy);
  return vi ? { _vis: vi } : st ? { _staff: st } : cr ? { _crow: true } : d ? { _duck: d } : sl ? { _tile: sl } : t ? { _train: t } : bd ? { _board: bd } : wh ? { _wx: true } : null;
}
function show(e, hit = hitAt(e)) {
  tipFor = hit;
  window.PS && (PS.lastHit = hit ? Object.keys(hit)[0] : null);
  if (!hit) { tip.hidden = true; wrap.style.cursor = ''; return; }
  wrap.style.cursor = 'pointer';
  tip.innerHTML = safe(ticket(hit)); tip.hidden = false;
  tip.style.left = Math.min(innerWidth - 300, Math.max(8, e.clientX - 20)) + 'px';
  tip.style.top = Math.max(8, e.clientY - tip.offsetHeight - 14) + 'px';
}
setInterval(() => {
  for (const t of trains) renderTag(t);
  updateLeds();
  if (tipFor && !tip.hidden) tip.innerHTML = safe(ticket(tipFor));
}, 500);
addEventListener('scroll', () => { if (!FOL) tip.hidden = true; dirty = true; });
function closeTip() { tip.hidden = true; tipFor = null; wrap.style.cursor = ''; }
// ---- Follow mode (owner, 2026-12-19; as Mini Tokyo 3D): a tap on a train, its tag, a duck with cargo or a tile with a parcel
// follows it, and its card docks under the follow chip. Cargo is followed as one parcel along its chain: train, porter,
// tile (waits), crew duck, shuttle, until the shuttle is out of view. The camera eases to it (no easing with reduced
// motion) at a zoom that a phone can read, and goes back to the old zoom on Stop, Escape or a tap on empty ground. A pan
// or a zoom by the user ends the follow mode and keeps the user's view.
// Phases: tr (on a train), d (a duck carries it), tile (it waits on its tile), sh (on a shuttle, or a train without cargo).
const fol = byId('fol'), folt = byId('folt'), fols = byId('fols');
let FOL = null;
const has = (d, k) => d.cargo && d.cargo.slotKey === k;
const cargoOf = t => [...(t.parcels || []), ...(t.wagons || []).flatMap(w => w.parcels)];
function folFrom(h) { // what a tap follows, or null (then it opens the card only)
  const t = h._train, d = h._duck, sl = h._tile;
  if (t) { const p = cargoOf(t)[0]; return p ? { ph: 'tr', t, key: p.slotKey } : { ph: 'sh', t }; }
  if (d && d.cargo) return { ph: 'd', d, key: d.cargo.slotKey };
  if (sl && sl.box) return { ph: 'tile', key: sl.key };
  return null;
}
function follow(F) {
  const z0 = FOL ? FOL.z0 : Z;
  FOL = F; F.z0 = z0; fol.hidden = false; fols.textContent = 'Stop';
  setZoom(Math.max(Z, 1.1), undefined, undefined, false);
  F.cx = (SC.scrollLeft + VW / 2 - padX) / Z; F.cy = (SC.scrollTop + INSET.t + freeH() / 2 - padY) / Z;
  F.z = Z; F.sx = SC.scrollLeft; F.sy = SC.scrollTop;
  folTick(0); folCard(1);
}
function folCard(open) { // the card of the followed thing, under the chip
  if (!open) return closeTip();
  tipFor = FOL; tip.innerHTML = safe(ticket(FOL)); tip.hidden = false;
  const r = fol.getBoundingClientRect(); tip.style.left = r.left + 'px'; tip.style.top = r.bottom + 8 + 'px';
}
function folStop(back) {
  if (!FOL) return;
  const z = FOL.z0; FOL = null; fol.hidden = true; closeTip();
  if (back) setZoom(z, undefined, undefined, false);
}
const ST_WORD = { wait: 'waits', in: 'comes in', dwell: 'stands at the stop', out: 'leaves', stabled: 'stands on a siding' };
function folTick(dt) {
  const F = FOL; if (!F || F.end) return;
  if (Z !== F.z || Math.abs(SC.scrollLeft - F.sx) > 2 || Math.abs(SC.scrollTop - F.sy) > 2) return folStop(); // the user took the camera
  const k = F.key, sl = SLOTS[k], plat = sl && PLAT_NAME[sl.pid];
  let t = F.t, d = F.d, pt, msg;
  if (F.ph === 'tr') {
    d = ducks.find(o => has(o, k) && !o.crew);
    if (d) { F.ph = 'd'; F.d = d; } else if (!cargoOf(t).some(p => p.slotKey === k)) F.end = 1;
    else { pt = trainPt(t, t.u0 + t.len / 2, 1); msg = `${t.state === 'in' ? 'comes in' : 'waits'} on the ${t.kind === 'Y' ? 'Yard goods' : NAME[t.line] + ' train'}`; F.hit = { _train: t }; }
  }
  if (F.ph === 'd') {
    if (has(d, k)) { if (d.put) F.t = d.put; pt = [d.x, d.y - 20]; msg = d.crew ? `the crew carries it to the ${plat} shuttle` : `a porter carries it to platform ${PLAT_CODE[sl.pid]}`; F.hit = { _duck: d }; }
    else if (d.crew) F.ph = 'sh'; else F.ph = 'tile';
  }
  if (F.ph === 'tile') {
    d = ducks.find(o => has(o, k) && o.crew);
    if (d) { F.ph = 'd'; F.d = d; pt = [d.x, d.y - 20]; }
    else if (sl.box) { pt = P(sl.ti, sl.tj, 0.4); msg = sl.box > 1 ? 'the crew comes for it' : `waits for the ${plat} shuttle`; F.hit = { _tile: sl }; }
    else F.end = 1;
  }
  if (F.ph === 'sh') {
    t = F.t;
    if (!trains.includes(t) || (t.state === 'out' && !trainVisible(t))) F.end = 1;
    else { pt = trainPt(t, t.u0 + t.len / 2, 1); msg = k ? (t.state === 'out' ? `leaves for ${plat}` : `on the ${plat} shuttle`) : ST_WORD[t.state] || 'moves'; F.hit = { _train: t }; }
  }
  if (F.end) { msg = k ? `on its way to ${plat}. Follow ends.` : 'out of view. Follow ends.'; fols.textContent = 'Close'; }
  const m = k ? null : F.t.meta, h = `<b style="background:${k ? COL[sl.line] : m.colour};color:${k ? '#fff' : m.ink || '#fff'}">${k ? sl.line : m.code}</b><span>${k ? sl.label : m.title} · ${msg}</span>`;
  if (F.h !== h) { folt.innerHTML = safe(h); F.h = h; }
  if (!pt) return;
  const e = REDUCED_M || !dt ? 1 : 1 - Math.exp(-4 * dt);
  F.cx += (pt[0] - F.cx) * e; F.cy += (pt[1] - F.cy) * e; centerOn(F.cx, F.cy); F.sx = SC.scrollLeft; F.sy = SC.scrollTop;
}
folt.onclick = () => folCard(tip.hidden);
fols.onclick = () => folStop(1);
// a tap: follow what it hits, if it can be followed; else a tap while a ticket is open only closes it; a tap on empty
// ground ends the follow mode; else the card
wrap.addEventListener('click', e => {
  const h = hitAt(e), f = h && folFrom(h);
  if (f) return follow(f);
  if (!tip.hidden) return closeTip();
  if (FOL && !h) return folStop(1);
  show(e, h);
});
tip.addEventListener('click', closeTip);
addEventListener('keydown', e => { if (e.key === 'Escape') { closeTip(); folStop(1); } });
let lastPointer = 'mouse';
wrap.addEventListener('pointerdown', e => { lastPointer = e.pointerType; }, true);
// hover cards only for a real mouse (a phone tap sends a simulated mousemove before its click), and not in the follow mode
if (matchMedia('(hover: hover)').matches) wrap.addEventListener('mousemove', e => { if (lastPointer !== 'mouse' || FOL) return; if (e.target.closest('.ttag')) return show(e); const [wx, wy] = toWorld(e.clientX, e.clientY); if (hitDuck(wx, wy) || hitTile(wx, wy) || tipFor) show(e); });
const ZMIN = 0.25, ZMAX = 2.5, ZKEY = 'station2-zoom';
// The free area of the view: the fixed header covers the top of #view, and on a phone the weather box and the departures
// panel make a band at the bottom (on iOS above the tab bar). Fit, the first view and the zoom focus use the free area, and
// the scene gets room to pan its top out from under the header and its bottom up above the band.
// Measured at the start, on resize and when the fonts are in; never per frame (the panel text changes each second).
const INSET = { t: 0, b: 0 };
function measureInsets() {
  const r = { top: 0 }, top = byId('top'), dep = byId('dep'), wb = byId('wxbox'); // insets from the top of the window
  INSET.t = top ? Math.max(0, top.getBoundingClientRect().bottom - r.top) + 8 : 0;
  const pr = [dep, wb].filter(e => e && !e.hidden && e.offsetWidth).map(e => e.getBoundingClientRect());
  const band = matchMedia('(max-width:600px)').matches && pr.length; // a bottom bar on a phone; corner boxes on a desktop
  INSET.b = band ? Math.max(0, r.top + VH - Math.min(...pr.map(b => b.top))) + 8 : 0;
}
const freeH = () => Math.max(100, VH - INSET.t - INSET.b);
function applyPad() {
  const cw = VW, ch = VH, sw = WW * Z, sh = WH * Z, fh = freeH(), fits = sh <= fh;
  padX = Math.max(0, (cw - sw) / 2);
  padY = fits ? INSET.t + (fh - sh) / 2 : INSET.t; // fits: centred in the free area; else the top can pan clear of the header
  const sizeH = fits ? ch - padY : sh + INSET.b;  // the bottom can pan up above the panel band
  sizer.style.width = sw + 'px'; sizer.style.height = sizeH + 'px';
  sizer.style.marginLeft = padX + 'px'; sizer.style.marginTop = padY + 'px';
  DOCW = Math.max(cw, padX + sw); DOCH = Math.max(ch, padY + sizeH); PL = PT = -1; // place() moves #view again
  // a swipe scrolls the page only along an axis that can scroll; no browser pinch zoom on the scene (the header and the
  // panels never zoom). The scene's own pinch zoom is the touch handlers below.
  const ax = (sw > cw + 1 ? 'pan-x ' : '') + (padY + sizeH > ch + 1 ? 'pan-y' : '');
  wrap.style.touchAction = ax.trim() || 'none';
}
function setZoom(z, cx = VW / 2, cy = INSET.t + freeH() / 2, save = true) {
  z = clamp(z, ZMIN, ZMAX);
  const wx = (SC.scrollLeft + cx - padX) / Z, wy = (SC.scrollTop + cy - padY) / Z; // world point under the focus
  Z = z; applyPad();
  dirty = true; duckRaster = null;
  SC.scrollLeft = wx * Z - cx + padX; SC.scrollTop = wy * Z - cy + padY;
  place(); jump = true; // the picture stays on the screen until the next frame draws the new zoom (no slide with the page)
  zl.textContent = Math.round(Z * 100) + '%';
  if (save) try { localStorage.setItem(ZKEY, String(Z)); } catch (e) { /* private mode */ }
  tip.hidden = true;
}
function centerOn(wx, wy) { SC.scrollLeft = wx * Z + padX - VW / 2; SC.scrollTop = wy * Z + padY - (INSET.t + freeH() / 2); place(); dirty = true; }
const fitZ = () => Math.min(VW / WW, freeH() / WH);
byId('zin').onclick = () => setZoom(Z * 1.25);
byId('zout').onclick = () => setZoom(Z / 1.25);
byId('zfit').onclick = () => { setZoom(fitZ()); centerOn(WW / 2, WH / 2); };
// ---- Station sound (owner, 2026-12-19): off by default, remembered; Web Audio only, no files. A soft chime when a train
// stops (a pitch per line, as Listen to Wikipedia: Yard, then the lines in the COL order on a pentatonic scale), two short
// notes when a shuttle leaves. Low volume; nothing while the tab is hidden. Audio starts only after a tap (browser rule):
// the first tap on the page. The button is Mute (owner, 2026-12-20): sound is on by default; pressed = muted.
const snd = byId('zsnd'), SKEY = 'station2-mute';
let AC = null, SND = (() => { try { return localStorage.getItem(SKEY) !== '1'; } catch (e) { return true; } })();
snd.setAttribute('aria-pressed', !SND);
function unlock() { if (!SND) return; if (!AC) try { AC = new AudioContext(); } catch (e) { return; } if (AC.state === 'suspended') AC.resume(); }
snd.onclick = () => { SND = !SND; snd.setAttribute('aria-pressed', !SND); try { localStorage.setItem(SKEY, +!SND); } catch (e) { /* private mode */ } if (SND) unlock(); else if (AC) AC.suspend(); };
addEventListener('pointerup', unlock); addEventListener('keydown', unlock);
function tone(f, at, d, v) {
  if (document.hidden || !SND || !AC || AC.state !== 'running') return;
  const o = AC.createOscillator(), a = AC.createGain(), s = AC.currentTime + at;
  o.frequency.value = f; a.gain.setValueAtTime(0, s); a.gain.linearRampToValueAtTime(v, s + 0.02); a.gain.exponentialRampToValueAtTime(1e-4, s + d);
  o.connect(a).connect(AC.destination); o.start(s); o.stop(s + d);
}
function chime(line) { const k = Object.keys(COL).indexOf(line) + 1, f = 262 * 2 ** (([0, 2, 4, 7, 9][k % 5] + 12 * (k / 5 | 0)) / 12); tone(f, 0, 1.8, 0.06); tone(f * 2, 0, 0.9, 0.02); }
addEventListener('keydown', e => { if (e.key === '+' || e.key === '=') setZoom(Z * 1.25); if (e.key === '-') setZoom(Z / 1.25); });
wrap.addEventListener('wheel', e => {
  if (!e.ctrlKey && !e.metaKey) return;
  e.preventDefault(); setZoom(Z * Math.exp(-e.deltaY * 0.002), e.clientX, e.clientY);
}, { passive: false });
let pinch = null;
const mid = t => [(t[0].clientX + t[1].clientX) / 2, (t[0].clientY + t[1].clientY) / 2];
const dist = t => Math.hypot(t[0].clientX - t[1].clientX, t[0].clientY - t[1].clientY);
// A pinch anywhere zooms the scene, never the page. iOS Safari zooms the page when a pinch starts on a panel, or when the
// second finger lands during a native scroll (the touchmove can no longer be cancelled then); its WebKit gesture events
// can always be cancelled (owner, 2026-12-20: the pinch "at times" zoomed the whole page).
for (const t of ['gesturestart', 'gesturechange']) document.addEventListener(t, e => e.preventDefault(), { passive: false });
document.addEventListener('touchstart', e => { if (e.touches.length === 2) pinch = { d: dist(e.touches), z: Z }; }, { passive: true });
document.addEventListener('touchmove', e => {
  if (!pinch || e.touches.length !== 2) return;
  e.preventDefault(); const [cx, cy] = mid(e.touches); setZoom(pinch.z * dist(e.touches) / pinch.d, cx, cy);
}, { passive: false });
document.addEventListener('touchend', e => { if (e.touches.length < 2) pinch = null; });
document.addEventListener('touchcancel', () => { pinch = null; });
// first view (design 3.4): the stored zoom wins; else phone Z 0.55 on the cross; desktop: fit all, or floor plus pools
// the first view runs at the end of this file, when the panels have their phone form (folded, filled)
let touched = false;
['pointerdown', 'wheel', 'keydown'].forEach(ev => wrap.addEventListener(ev, () => { touched = true; }, { passive: true, once: true }));
function firstView() {
  measureInsets();
  const saved = parseFloat((() => { try { return localStorage.getItem(ZKEY); } catch (e) { return null; } })());
  // the middle of the station from the lamp posts on the hall roof to the foot of the plaza building, on the cross line
  const cx = P(3.9, 3.3, 0)[0], top = P(-5.3, -2.4, 5.6)[1], bot = P(PLAZA.i1, PLAZA.j1, -1.2)[1], cy = (top + bot) / 2;
  if (saved > 0) { setZoom(saved, undefined, undefined, false); centerOn(cx, cy); }
  else if (VW < 700) { setZoom(clamp(freeH() / (bot - top + 40), 0.45, 0.55), undefined, undefined, false); centerOn(cx, cy); }
  else {
    const zf = fitZ();
    if (zf >= 0.53) { setZoom(zf, undefined, undefined, false); centerOn(WW / 2, WH / 2); }
    else { // frame the floor plus the pools
      const a = P(0, FJ, 0), b = P(FI, 0, 0), c = P(0, 0, 0), d = P(FI, FJ, 0);
      const fw = b[0] - a[0] + 80, fh = d[1] - c[1] + 160;
      setZoom(Math.min(VW / fw, freeH() / fh), undefined, undefined, false); centerOn((a[0] + b[0]) / 2, (c[1] + d[1]) / 2 - 20);
    }
  }
}

// ---- LED lines ----
const LEDS = {};
function hallLed(kind) {
  if (kind === 'Y') {
    if (YRD.waiting) return `Goods waiting · ${YRD.waiting.length} drop${YRD.waiting.length > 1 ? 's' : ''}`;
    if (YRD.cur && YRD.cur.state !== 'out') return 'Unloading now';
    if (!BOARD) return 'Waiting for data';
    const t = Math.max(...Object.values(yardSeen)); return `Last drop ${mins(NOW - t)} ago`;
  }
  if (CEN.queue.length) return `${CEN.queue.length} train${CEN.queue.length > 1 ? 's' : ''} waiting`;
  if (CEN.berth) return 'Unloading now';
  if (!BOARD) return 'Waiting for data';
  const nx = NB.nextLine(BOARD, NOW);
  return nx ? `Next train in ${mins(nx.t - NOW)}` : 'No train due';
}
function plazaLed(pid) {
  const t = trains.find(x => x.pid === pid && x.state !== 'wait');
  if (t && t.state === 'dwell') return 'Boarding now';
  if (t) return t.state === 'in' ? 'Arriving' : 'Departed';
  const s_ = nextDue(pid)[0]; return s_[0].toUpperCase() + s_.slice(1);
}
function updateLeds() {
  const o = outSeen['now.json'], v = { s1: o ? `${mins(NOW - o)} ago` : '–', hallY: hallLed('Y'), hallC: hallLed('C'), p1: plazaLed('p1'), p2: plazaLed('p2'), p3: plazaLed('p3') };
  for (const k in v) if (LEDS[k] !== v[k]) { LEDS[k] = v[k]; dirty = true; }
}

// ================= light, sky and weather from now.json (design 7.1 to 7.3) =================
// Nothing here is tied to a place: the zone, the coordinates, the sun times, the light curve, the weather and the
// air all come from now.json, so the scene follows the owner when the data moves. Previews: ?cond= ?aqi= ?t= ?wind=
// ?wet= ?snow= ?frost= ?lat= ?lon= ?zone= ?city= ?hour=.
let NOWD = null;
const PV = Object.fromEntries(['cond', 'aqi', 't', 'wind', 'wet', 'snow', 'frost', 'lat', 'lon', 'zone', 'city'].map(k => [k, q.get(k)]));
const FAKE_PLACE = PV.lat != null && PV.lon != null;
const COND_WORDS = ['clear', 'partly', 'cloudy', 'fog', 'rain', 'sleet', 'snow', 'storm'];
const PRECIP = new Set(['rain', 'sleet', 'snow', 'storm']);
const BANDS = ['good', 'moderate', 'sensitive', 'unhealthy', 'very', 'hazardous'];
const HAZE = { good: 0, moderate: 0.06, sensitive: 0.14, unhealthy: 0.22, very: 0.30, hazardous: 0.38 };
const aqiBand = a => (isNaN(+a) ? (BANDS.includes(a) ? a : null) : BANDS[[50, 100, 150, 200, 300, Infinity].findIndex(x => +a <= x)]);
let lastNowPoll = 0;
async function pollNow() {
  if (document.hidden && NOWD) return;
  lastNowPoll = Date.now();
  try { const r = await fetch('now.json', { cache: 'no-store' }); if (r.ok) { NOWD = await r.json(); wxUpdate(); } } catch (e) { /* keep the last state */ }
  reveal('wx');
}
const r1 = x => Math.round(clamp(+x || 0, 0, 1) * 10) / 10; // the page rounds each amount to 0.1 (at most 10 cache rebuilds a transition)
function wxUpdate() {
  const d = NOWD || {}, pl = (d.place || {}).data || {}, w = d.weather || {}, wd = w.data || {};
  const age = b => (b && b.fetched_at ? Date.now() - Date.parse(b.fetched_at) : Infinity);
  const fresh = age(w) < 90 * 60000;
  WX.zone = PV.zone || (FAKE_PLACE ? 'UTC' : null) || pl.zone || (BOARD && BOARD.central && BOARD.central.zone) || 'UTC';
  WX.lat = FAKE_PLACE ? +PV.lat : (pl.lat ?? null); WX.lon = FAKE_PLACE ? +PV.lon : (pl.lon ?? null);
  WX.city = PV.city || (FAKE_PLACE ? 'preview place' : (pl.city || wd.city || ''));
  WX.cond = PV.cond || (fresh ? (COND_WORDS.includes(wd.cond) ? wd.cond : 'cloudy') : 'unknown');
  WX.t = PV.t != null ? +PV.t : (fresh && wd.t != null ? +wd.t : null);
  WX.wind = PV.wind != null ? +PV.wind : (fresh ? +wd.wind || 0 : 0);
  WX.wAge = age(w); WX.preview = !!(PV.cond || PV.t || PV.wind || FAKE_PLACE);
  WX.srW = !FAKE_PLACE && fresh && wd.sunrise ? Date.parse(wd.sunrise) : null; WX.ssW = !FAKE_PLACE && fresh && wd.sunset ? Date.parse(wd.sunset) : null;
  WX.light = !FAKE_PLACE && fresh && Array.isArray(wd.light) ? wd.light : null; WX.lightDate = wd.light_date || null;
  const air = ((d.air || {}).data || {})[pl.zone];
  WX.band = PV.aqi ? aqiBand(PV.aqi) : (air && age(d.air) < 3 * 3600000 && !FAKE_PLACE ? air.band : null);
  WX.aqi = PV.aqi && !isNaN(+PV.aqi) ? +PV.aqi : air && air.aqi; WX.pol = air && air.pol;
  const s = (BOARD && BOARD.surface) || d.surface || {}; // board.py keeps the 24 h weather history on now.htunteza.com
  WX.wet = r1(PV.wet ?? s.wet); WX.snow = r1(PV.snow ?? s.snow); WX.frost = r1(PV.frost ?? s.frost);
  if (PV.cond && PV.wet == null && s.wet == null) WX.wet = ['rain', 'sleet', 'storm'].includes(PV.cond) ? 0.8 : 0; // a ?cond= preview brings its ground
  if (PV.cond && PV.snow == null && !s.snow) WX.snow = PV.cond === 'snow' ? 0.8 : PV.cond === 'sleet' ? 0.3 : 0;
  const today = loc(NOW).date, hol = (((d.holidays || {}).data || {}).data || []);
  WX.holiday = FAKE_PLACE ? null : (hol.find(x => x.date === today) || null);
  if (q.get('holiday')) WX.holiday = { date: today, name: q.get('holiday') };
  const au = d.aurora || {}, ad = au.data || {}, cloud = ad.cloud == null ? 0 : +ad.cloud;
  WX.aurora = !FAKE_PLACE && au.ok && ad.likely && ad.dark && cloud <= 70 ? { kp: ad.kp == null ? null : +ad.kp, cloud } : null;
  if (q.has('aurora')) WX.aurora = { kp: +q.get('aurora') || null, cloud: 10 }; // preview: likely, dark, low cloud
  if (RWX) Object.assign(WX, RWX); // replay: the weather of the tape time (events.json w rows)
  WX.flashT = 0; wxKey = ''; sky(); wxOverlayKick(); renderWxBox();
}
// local time in the data's zone (Intl), memoised per zone
const fmtMemo = new Map();
function loc(ms) {
  let f = fmtMemo.get(WX.zone);
  if (!f) { try { f = new Intl.DateTimeFormat('en-CA', { timeZone: WX.zone, hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' }); } catch (e) { f = new Intl.DateTimeFormat('en-CA', { timeZone: 'UTC', hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' }); } fmtMemo.set(WX.zone, f); }
  const p = Object.fromEntries(f.formatToParts(new Date(ms)).map(x => [x.type, x.value]));
  return { h: +p.hour % 24, m: +p.minute, date: `${p.year}-${p.month}-${p.day}` };
}
const lhour = ms => { const t = loc(ms); return t.h + t.m / 60; };
function sceneTime() { // the instant the scene shows: now, or today at ?hour= in the data's zone
  if (FORCE_H == null) return NOW;
  return NOW + (FORCE_H - lhour(NOW)) * 3600000;
}
function centralHour() { return FORCE_H != null ? FORCE_H : lhour(NOW); }
// ---- sun and moon positions (low-precision astronomy, about 1 degree) ----
const RAD = PI / 180;
function radec(ms, body) {
  const d = ms / 86400000 + 2440587.5 - 2451545.0;
  let lonE, latE = 0;
  if (body === 'sun') { const g_ = (357.529 + 0.98560028 * d) * RAD; lonE = (280.459 + 0.98564736 * d + 1.915 * Math.sin(g_) + 0.020 * Math.sin(2 * g_)) * RAD; }
  else { const M = (134.963 + 13.064993 * d) * RAD, F = (93.272 + 13.229350 * d) * RAD; lonE = (218.316 + 13.176396 * d) * RAD + 6.289 * RAD * Math.sin(M); latE = 5.128 * RAD * Math.sin(F); }
  const e = (23.439 - 0.00000036 * d) * RAD;
  const ra = Math.atan2(Math.sin(lonE) * Math.cos(e) - Math.tan(latE) * Math.sin(e), Math.cos(lonE));
  const dec = Math.asin(Math.sin(latE) * Math.cos(e) + Math.cos(latE) * Math.sin(e) * Math.sin(lonE));
  return { ra, dec, d };
}
function altaz(ms, lat, lon, body = 'sun') {
  const { ra, dec, d } = radec(ms, body), la = lat * RAD;
  const ha = ((18.697374558 + 24.06570982441908 * d) * 15 + lon) * RAD - ra;
  const el = Math.asin(Math.sin(la) * Math.sin(dec) + Math.cos(la) * Math.cos(dec) * Math.cos(ha));
  const az = Math.atan2(-Math.sin(ha), Math.tan(dec) * Math.cos(la) - Math.sin(la) * Math.cos(ha));
  return { el, az: (az + TAU) % (TAU) };
}
function sunTimes(ms, lat, lon) { // sunrise and sunset of the local day that holds ms (null in a polar day or night)
  const t0 = ms - lhour(ms) * 3600000, out = { sr: null, ss: null };
  let prev = altaz(t0, lat, lon).el - (-0.833 * RAD);
  for (let k = 1; k <= 144; k++) {
    const t = t0 + k * 600000, v = altaz(t, lat, lon).el + 0.833 * RAD;
    if (prev < 0 && v >= 0 && out.sr == null) out.sr = t - 600000 * v / (v - prev);
    if (prev >= 0 && v < 0) out.ss = t - 600000 * v / (v - prev);
    prev = v;
  }
  out.polar = out.sr == null && out.ss == null ? (altaz(t0 + 12 * 3600000, lat, lon).el > 0 ? 'day' : 'night') : null;
  return out;
}
// ---- the sky through the day, keyed to sunrise and sunset (design 7.2) ----
const K = { night: ['#0b1330', '#18244a', '#1b2a66', 0], dawn: ['#e9a99a', '#f6d2b4', '#ff9d7a', 0.18], morning: ['#bcd3e6', '#ece4d4', '#ffe2b8', 0.08],
  noon: ['#c9e0ee', '#eceae3', '#ffffff', 0], after: ['#cddbe6', '#efe3cf', '#ffe0b0', 0.06], golden: ['#efb27c', '#f6d6a8', '#ff9f4a', 0.2],
  dusk: ['#7c6c9e', '#e7a98d', '#c08ac0', 0.22], blue: ['#2b3e6c', '#59699a', '#6f86d0', 0.28] };
function skyAt(h, sr, ss) {
  const frames = sr == null ? [[0, K[ss === 'day' ? 'noon' : 'night']], [24, K[ss === 'day' ? 'noon' : 'night']]]
    : [[sr - 0.75, K.night], [sr - 0.1, K.dawn], [sr + 0.5, K.morning], [(sr + ss) / 2, K.noon], [ss - 1.2, K.after], [ss - 0.3, K.golden], [ss + 0.15, K.dusk], [ss + 0.45, K.blue], [ss + 0.75, K.night]];
  if (h <= frames[0][0]) return mk(frames[0][1], frames[0][1], 0);
  let k = 0; while (k < frames.length - 2 && frames[k + 1][0] <= h) k++;
  const [h0, a] = frames[k], [h1, b] = frames[k + 1];
  return mk(a, b, clamp((h - h0) / (h1 - h0), 0, 1));
  function mk(a_, b_, f) { return { top: mixc(a_[0], b_[0], f), bot: mixc(a_[1], b_[1], f), tint: mixc(a_[2], b_[2], f), tintA: a_[3] + (b_[3] - a_[3]) * f }; }
}
function darkAt(h, sr, ss) {
  if (sr == null) return ss === 'day' ? 0 : 1;
  if (h <= sr - 0.75 || h >= ss + 0.75) return 1;
  if (h < sr + 0.25) return (sr + 0.25 - h);
  if (h > ss) return (h - ss) / 0.75;
  return 0;
}
let NIGHT = 0, DIM = 0, WINC = '#9fd0ee', SUN = null, SKYC = skyAt(12, 6.3, 18.2), wxKey = '';
const FORCE_H = q.has('hour') ? +q.get('hour') : null;
function sky() {
  const ms = sceneTime(), h = lhour(ms);
  let sr, ss, est = false;
  if (WX.srW && WX.ssW) { sr = lhour(WX.srW); ss = lhour(WX.ssW); }
  else if (WX.lat != null) { const st = sunTimes(ms, WX.lat, WX.lon); sr = st.sr != null ? lhour(st.sr) : null; ss = st.ss != null ? lhour(st.ss) : st.polar; }
  else { sr = 6.33; ss = 18.15; est = true; } // no place: today's fixed hours, and the card says "light: estimated"
  WX.sr = sr; WX.ss = ss; WX.lightEst = est;
  // shadows: direction and length from the sun's position, strength from the measured light curve
  let sun = null, L = null, clearL = 0;
  if (WX.lat != null) {
    const p = altaz(ms, WX.lat, WX.lon);
    if (p.el > 0.03) {
      // convention: up-screen (-i -j) is south, so east is screen left; the shadow points away from the sun
      const len = Math.min(2.4, 1 / Math.tan(p.el)), sx = (Math.cos(p.az) - Math.sin(p.az)) / Math.SQRT2, sy = (Math.cos(p.az) + Math.sin(p.az)) / Math.SQRT2;
      sun = { di: -sx * len, dj: -sy * len, el: p.el };
      clearL = 1000 * Math.pow(Math.sin(p.el), 1.2);
    }
  } else if (est && h > sr && h < ss) {
    const f = (h - sr) / (ss - sr), el = Math.sin(f * PI) * 62 * RAD + 0.04, az = PI * (0.15 + 0.7 * f), len = Math.min(3.2, 1 / Math.tan(el));
    sun = { di: Math.cos(az) * len, dj: Math.sin(az) * len * 0.55 + 0.25 * len, el };
    clearL = 1000 * Math.pow(Math.sin(el), 1.2);
  }
  if (WX.light && !PV.cond && WX.lightDate === loc(ms).date) { const a = Math.floor(h), b = Math.min(23, a + 1), f = h - a; L = (WX.light[a] || 0) * (1 - f) + (WX.light[b] || 0) * f; }
  WX.L = L;
  const c = WX.cond, deck = c === 'cloudy' || PRECIP.has(c);
  if (sun) {
    const strength = L != null ? clamp(L / 600, 0, 1) : clamp(clearL / 600, 0, 1) * (deck ? 0.35 : 1);
    sun.alpha = c === 'fog' ? 0 : 0.26 * strength * clamp((sun.el - 0.03) / 0.08, 0, 1); // low sun: diffuse light, faint shadows
    if (sun.alpha < 0.01) sun = null;
  }
  // sky colours: keyframes, then the weather
  let S2 = skyAt(h, sr, ss);
  const dull = (L != null && clearL > 50 && L < 0.5 * clearL);
  const grey = deck ? 0.5 : dull ? 0.3 : c === 'fog' ? 0.4 : 0;
  if (grey) S2 = { ...S2, top: mixc(S2.top, '#9aa3ad', grey), bot: mixc(S2.bot, '#9aa3ad', grey * 0.8), tintA: S2.tintA * (1 - grey) };
  const dim = c === 'storm' ? 0.15 : (c === 'rain' || c === 'sleet') ? 0.1 : 0;
  if (dim) S2 = { ...S2, top: shade(S2.top, 1 - dim), bot: shade(S2.bot, 1 - dim) };
  const n = Math.round(clamp(darkAt(h, sr, ss), 0, 1) * 10) / 10;
  const key = [n, dim, WX.wet, WX.snow, WX.frost, sun ? Math.round(sun.di * 20) + ',' + Math.round(sun.dj * 20) + ',' + Math.round(sun.alpha * 100) : 'x', S2.top, c, WX.band].join('|');
  SKYC = S2;
  if (key !== wxKey) {
    wxKey = key; SUN = sun;
    if (n !== NIGHT || dim !== DIM) { NIGHT = n; DIM = dim; WINC = n > 0.4 ? '#ffd76a' : '#9fd0ee'; duckRaster = null; }
    colMemo.clear(); staticDirty = true;
  }
  dirty = true;
}
// ---- colour grading: night, weather dimming, and the ground surfaces (wet, snow, frost; design 7.4) ----
const EMISSIVE = new Set(['#FFDC00', '#ffd76a', '#a9d8f5', '#ffffff', '#BA0C2F', '#f0f3f8', '#2f80d1', '#ff3b30', '#25c45a']);
const MAT = { floor: new Set(['#E6E1D6', '#c9c2b4', '#b3ab9b', '#d6d0c3', '#ece8de', '#cfc9bb', '#C9C2B3', '#b9b2a3']),
  ballast: new Set(['#8d877a', '#7c776d', '#5a4632', '#6d6a64']), grass: new Set(['#9fbf7a', '#b7bf8f', '#7fa35c', '#5f8a45', '#4f7a3a']), rail: new Set(['#a7adb5']) };
// tree foliage: the top faces take full snow, the shaded side faces a lighter dusting
const FOLIAGE_SIDES = new Set(['#5f8a45', '#7fa35c'].flatMap(c => [shade(c, 0.78), shade(c, 0.9)]));
const colMemo = new Map();
function col(f) {
  if (f === 'WIN') f = WINC;
  if (f[0] !== '#' || f.length !== 7) return f;
  let k = colMemo.get(f); if (k) return k;
  k = f;
  const W = WX.wet, S = WX.snow, F = WX.frost;
  if (MAT.floor.has(f)) { if (W) k = shade(k, 1 - 0.15 * W); if (S) k = mixc(k, '#eef2f6', 0.6 * S); }
  else if (MAT.ballast.has(f)) { if (W) k = shade(k, 1 - 0.25 * W); if (S) k = mixc(k, '#f4f7fa', 0.7 * S); }
  else if (MAT.grass.has(f)) { if (W) k = mixc(k, '#4f7f3a', 0.25 * W); if (S) k = mixc(k, '#f4f7fa', 0.7 * S); if (F) k = mixc(k, '#dfe8f0', 0.3 * F); }
  else if (MAT.rail.has(f) && F) k = mixc(k, '#dfe8f0', 0.6 * F);
  else if (FOLIAGE_SIDES.has(f)) { if (S) k = mixc(k, '#e8eef4', 0.45 * S); if (F) k = mixc(k, '#dfe8f0', 0.25 * F); }
  if (!EMISSIVE.has(f)) { if (DIM) k = shade(k, 1 - DIM); if (NIGHT) k = mixc(k, '#0d1a44', 0.5 * NIGHT); }
  colMemo.set(f, k); return k;
}
pollNow(); setInterval(pollNow, 300000);
sky(); setInterval(sky, 2000);

// ================= Canvas2D renderer =================
const cv = byId('cv'), g = cv.getContext('2d', { alpha: false });
const sc = document.createElement('canvas'), sg = sc.getContext('2d'); // transparent: the landscape shows through outside the base
let DPR = 1, VW = 0, VH = 0, cache = null, cacheTimer = 0;
// The canvas keeps the largest height seen at this width: when the browser bar grows or gets smaller, only the height
// changes, and the canvas and the static picture are not built again (no jump of the scene). A new width (a rotation, a
// window resize) builds them again and keeps the scene point at the centre of the free area at the centre.
function resize() {
  const w = VIEWE.clientWidth, h = VIEWE.clientHeight, dpr = Math.min(window.devicePixelRatio || 1, 2);
  if (w === VW && h <= VH && dpr === DPR) return;
  const keep = VW && w !== VW ? [(SC.scrollLeft + VW / 2 - padX) / Z, (SC.scrollTop + INSET.t + freeH() / 2 - padY) / Z] : null;
  VH = w === VW ? Math.max(VH, h) : h; VW = w; DPR = dpr; measureInsets();
  cv.width = Math.round(VW * DPR); cv.height = Math.round(VH * DPR); cv.style.width = VW + 'px'; cv.style.height = VH + 'px';
  applyPad(); if (keep) centerOn(keep[0], keep[1]);
  staticDirty = true; dirty = true; duckRaster = null;
  for (const t of trains) t.tag._w = null; // the tag form changes at the phone width
  if (typeof wxOverlayKick === 'function') wxOverlayKick();
}
addEventListener('resize', resize);
new ResizeObserver(() => { if (VIEWE.clientWidth !== VW || VIEWE.clientHeight !== VH) resize(); }).observe(VIEWE);
const FONT = '"Atkinson Hyperlegible Next",Verdana,sans-serif', MONO = '"Atkinson Hyperlegible Mono",ui-monospace,monospace';
function drawOps(c, ops) {
  for (const o of ops) {
    if (o.t === 'p') { if (o.f === 'POND') { c.fillStyle = mixc(col(SKYC.top), '#4d6f8a', 0.45); c.fill(o.path); } else if (o.f === 'MEADOW') meadow(c, o.path); else if (o.f === 'LAND') { c.fillStyle = fieldGradient(c); c.fill(o.path); meadow(c, o.path); } else { c.fillStyle = col(o.f); c.fill(o.path); } }
    else if (o.t === 't') { c.save(); c.transform(...o.m); c.font = `${o.w} ${o.size}px ${FONT}`; c.textAlign = o.a; c.textBaseline = o.b || 'alphabetic'; c.fillStyle = col(o.f); c.fillText(o.text, 0, 0); c.restore(); }
    else if (o.t === 'clock') {
      const h = centralHour(), R_ = U * 0.5;
      c.save(); c.transform(...o.m); c.beginPath(); c.arc(0, 0, R_, 0, TAU); c.fillStyle = NIGHT > 0.4 ? '#fff3c4' : '#fff'; c.fill();
      c.lineWidth = U * 0.08; c.strokeStyle = NAVY; c.stroke(); c.lineCap = 'round';
      for (const [deg, len, wd] of [[(h % 12) / 12 * 360, R_ * 0.5, U * 0.08], [(h % 1) * 360, R_ * 0.78, U * 0.05]]) {
        c.beginPath(); c.moveTo(0, 0); c.lineTo(Math.sin(deg * PI / 180) * len, -Math.cos(deg * PI / 180) * len); c.lineWidth = wd; c.stroke();
      }
      c.restore();
    }
  }
}
// ---- the landscape (design 7.2): a stepped grass base around the station on a full-bleed field, a horizon at the
// hall's back corner (world y = -172 at Z 1) with sky, a neutral railway silhouette, stars, the moon and clouds.
// All of it is drawn per frame in world coordinates on the view canvas: no extra canvas, no world-sized cache.
const Y_H = OY + PR(HA, HA, 0)[1];
const PATCH = (() => { // union of iso rectangles (i0, i1, j0, j1): only iso edges, all inside the Fit box
  const p = new Path2D();
  for (const [i0, i1, j0, j1] of [[-1.5, 12.5, -6.5, 1.5], [-1, 17.8, -1, 17.6], [-10.2, 0, 1.9, 8.4], [-4.6, 0, -4.0, 2], [-6.6, 0, 8.4, 12], [-3.1, 0, 12, 15.5], [-8.9, -4.6, 0.3, 1.9], [17.8, 20.2, 13.6, 17.0]]) {
    const pts = [P(i0, j0, GRASS_Z), P(i1, j0, GRASS_Z), P(i1, j1, GRASS_Z), P(i0, j1, GRASS_Z)];
    pts.forEach(([x, y], k) => (k ? p.lineTo(x, y) : p.moveTo(x, y))); p.closePath();
  }
  return p;
})();
function meadow(c, path) { c.save(); c.clip(PATCH); c.fillStyle = col(GRASS); c.fill(path); c.restore(); }
const FIELD = '#b7bf8f';
let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const STARS = Array.from({ length: 60 }, () => [OX + (rnd() - 0.5) * 3000, Y_H - 30 - rnd() * 1100, rnd() < 0.2 ? 2 : 1.3]);
const SILHOUETTE = (() => { // three depth layers: soft far hills, mid sheds, near gantries and a signal bridge; no landmarks
  const far = new Path2D(), mid = new Path2D(), near = new Path2D(), lamps = [];
  far.moveTo(OX - 1800, Y_H + 4); for (let x = OX - 1800; x <= OX + 1800; x += 40) far.lineTo(x, Y_H - 18 - 14 * Math.sin(x * 0.004) - 8 * Math.sin(x * 0.011 + 1)); far.lineTo(OX + 1800, Y_H + 4); far.closePath();
  const rect = (pth, x, y, w, h, base) => pth.rect(x, base - y - h, w, h);
  for (let x = OX - 1700; x < OX + 1700;) { // mid: low generic sheds with rounded roofs
    const w = 70 + rnd() * 120, h = 22 + rnd() * 20, base = Y_H + 2;
    mid.moveTo(x, base); mid.lineTo(x, base - h); mid.quadraticCurveTo(x + w / 2, base - h - 12, x + w, base - h); mid.lineTo(x + w, base); mid.closePath();
    x += w + 30 + rnd() * 90;
  }
  for (let x = OX - 1700; x < OX + 1700;) { // near: gantries, a signal bridge, a few poles
    const k = rnd(), base = Y_H + 6;
    if (k < 0.45) { const h = 80 + rnd() * 25, w = 70; rect(near, x, 0, 4, h, base); rect(near, x + w, 0, 4, h, base); rect(near, x - 4, h - 6, w + 12, 6, base); lamps.push([x + 2, base - h - 3]); x += w + 120 + rnd() * 160; }
    else if (k < 0.55) { const w = 220, h = 74; for (let s_ = 0; s_ <= w; s_ += 110) rect(near, x + s_, 0, 5, h, base); rect(near, x, h - 10, w + 5, 10, base); for (let s_ = 30; s_ < w; s_ += 45) { rect(near, x + s_, h - 24, 8, 14, base); lamps.push([x + s_ + 4, base - h + 14]); } x += w + 160; }
    else { rect(near, x, 0, 3, 50 + rnd() * 20, base); x += 60 + rnd() * 90; }
  }
  return { far, mid, near, lamps };
})();
const CLOUDS = Array.from({ length: 5 }, (_, k) => ({ x: (k / 5) * 3000 + rnd() * 300, y: Y_H - 330 - rnd() * 480, w: 150 + rnd() * 160, h: 34 + rnd() * 20 }));
const CLOUD_SHADOWS = [[3, 2], [9, 8], [14, 1]]; // floor positions (i, j) at t = 0; they drift with the wind
function cloudPath(c, x, y, w, h) { // a faceted flat cloud: a few hex lumps on a flat base
  c.beginPath(); c.moveTo(x, y);
  const n = 4; for (let k = 0; k <= n; k++) { const a = x + w * k / n, r = h * (0.55 + 0.45 * Math.sin(k * 1.7 + w)); c.lineTo(a - w / n * 0.2, y - r); c.lineTo(a + w / n * 0.25, y - r * 0.92); }
  c.lineTo(x + w, y); c.closePath();
}
const driftPx = () => clamp(WX.wind * 0.07, 0.03, 0.6) * U; // world px per second, screen left to right (no direction in the data)
const hazeColour = () => mixc(SKYC.bot, '#ffffff', 0.25);
function fieldGradient(c) { // the same gradient wherever the field is painted (backdrop and cache), so no seams
  const gf = c.createLinearGradient(0, Y_H, 0, Y_H + 700);
  gf.addColorStop(0, hazeColour()); gf.addColorStop(0.45, mixc(hazeColour(), col(FIELD), 0.7)); gf.addColorStop(1, col(FIELD)); return gf;
}
// The page background (html and body) takes the colour of the ground at the bottom edge of the view. iOS Safari 26 does not
// draw the fixed canvas under its tab bar: the page background shows there (docs/pages.md "On phones"). So the strip has
// the ground colour. The colour comes from the same values that paint the
// ground (field gradient or meadow, then the golden and blue hour tint); fog and haze are 0 at the bottom. No pixel read.
const hitCtx = document.createElement('canvas').getContext('2d');
let rootBg = '';
function rootGround(v) {
  const x = v.vx + v.vw / 2, y = v.vy + v.vh;
  let k;
  if (hitCtx.isPointInPath(PATCH, x, y)) k = col(GRASS);
  else { const f = clamp((y - Y_H) / 700, 0, 1), a = hazeColour(), m = mixc(a, col(FIELD), 0.7); k = f < 0.45 ? mixc(a, m, f / 0.45) : mixc(m, col(FIELD), (f - 0.45) / 0.55); }
  const ta = Math.min(1, SKYC.tintA * 1.6);
  if (ta > 0.005) { const T = hex2(SKYC.tint); k = '#' + hex2(k).map((c, i) => Math.round(c * (1 - ta + ta * T[i] / 255)).toString(16).padStart(2, '0')).join(''); }
  if (k !== rootBg) { rootBg = k; document.documentElement.style.background = k; document.body.style.background = k; }
}
function drawBackdrop(c, v) {
  const deck = WX.cond === 'cloudy' || PRECIP.has(WX.cond), x0 = v.vx - 4, x1 = v.vx + v.vw + 4;
  if (v.vy < Y_H) { // the sky
    const gr = c.createLinearGradient(0, Y_H - 1200, 0, Y_H);
    gr.addColorStop(0, SKYC.top); gr.addColorStop(0.82, SKYC.bot); gr.addColorStop(1, hazeColour());
    c.fillStyle = gr; c.fillRect(x0, v.vy - 4, x1 - x0, Y_H - v.vy + 6);
    if (NIGHT > 0 && (WX.cond === 'clear' || WX.cond === 'partly' || WX.cond === 'unknown')) { // stars
      c.fillStyle = `rgba(255,255,240,${(NIGHT * (WX.cond === 'partly' ? 0.45 : 0.9)).toFixed(2)})`;
      c.beginPath(); for (const [x, y, r] of STARS) if (x > x0 && x < x1) c.rect(x, y, r, r); c.fill();
    }
    if (WX.lat != null && !deck && WX.cond !== 'fog') drawMoon(c);
    drawAurora(c, x0, x1);
    const tm = performance.now() / 1000;
    if (deck) { // one cloud deck
      const base = mixc(SKYC.top, '#9aa3ad', 0.45), under = NIGHT > 0.4 ? '#1a2346' : mixc(base, '#6f7782', 0.35);
      c.fillStyle = base; c.fillRect(x0, v.vy - 4, x1 - x0, Math.max(0, Y_H - 360 - v.vy));
      c.fillStyle = under;
      c.beginPath(); c.moveTo(x0, Y_H - 360); for (let x = Math.floor(x0 / 90) * 90; x < x1 + 90; x += 90) { c.lineTo(x + 30, Y_H - 360 + 26 + 10 * Math.sin(x * 0.013)); c.lineTo(x + 75, Y_H - 360 + 12); } c.lineTo(x1, Y_H - 400); c.lineTo(x0, Y_H - 400); c.fill();
    } else if (WX.cond === 'partly') { // a few faceted clouds, drifting
      const top = NIGHT > 0.4 ? '#2a3458' : '#f4f1ea', under = NIGHT > 0.4 ? '#1a2346' : '#d9d4ca';
      for (const cl of CLOUDS) {
        const x = OX - 1500 + ((cl.x + tm * driftPx() * 6) % 3000);
        if (x + cl.w < x0 || x > x1) continue;
        c.fillStyle = under; cloudPath(c, x, cl.y + 8, cl.w, cl.h * 0.5); c.fill();
        c.fillStyle = top; cloudPath(c, x, cl.y, cl.w, cl.h); c.fill();
        if (NIGHT > 0.4) { c.fillStyle = 'rgba(255,159,74,.2)'; c.fillRect(x + 6, cl.y, cl.w - 12, 6); } // sodium underglow from the station
      }
    }
  }
  // the field: haze at the horizon, then the field colour, to the view edges
  c.fillStyle = fieldGradient(c); c.fillRect(x0, Y_H, x1 - x0, Math.max(0, v.vy + v.vh - Y_H + 4));
  // the railway horizon
  const sil = NIGHT > 0.5 ? '#0c1430' : shade(mixc(SKYC.top, SKYC.bot, 0.6), 0.88), hz = hazeColour();
  const fade = WX.cond === 'fog' ? 0.15 : 1 - (WX.band ? HAZE[WX.band] || 0 : 0) * 1.2; // haze and fog fade the horizon
  c.globalAlpha = fade * 0.9; c.fillStyle = mixc(sil, hz, 0.72); c.fill(SILHOUETTE.far);  // farther = lighter and hazier
  c.globalAlpha = fade; c.fillStyle = mixc(sil, hz, 0.45); c.fill(SILHOUETTE.mid);
  c.fillStyle = sil; c.fill(SILHOUETTE.near);
  if (NIGHT > 0.5) { c.fillStyle = '#ff3b30'; for (const [x, y] of SILHOUETTE.lamps) if (x > x0 && x < x1) c.fillRect(x - 1.5, y - 1.5, 3, 3); }
  c.globalAlpha = 1;
}
// the aurora (owner, 2026-12-11): only from now.json's aurora block (likely, dark, cloud low) and only at night in
// the scene. Strength from kp (null: a gentle default). Slow curtain bands behind the skyline; a violet fringe at high kp.
const auroraStrength = () => (!WX.aurora || NIGHT < 0.6 ? 0 : (WX.aurora.kp == null ? 0.45 : clamp((WX.aurora.kp - 2) / 5, 0.3, 1)) * (1 - WX.aurora.cloud / 70) * NIGHT);
const CURTAINS = [[-560, 260, 0], [-120, 200, 1], [260, 300, 2], [640, 170, 3]]; // world x offset from the scene centre, width, phase
function drawAurora(c, x0, x1) { // narrow curtains of vertical rays: bright lower edge, fading up, gaps of dark sky between
  const a = auroraStrength(); if (a <= 0.02) return;
  const t = performance.now() / 1000, kp = WX.aurora.kp == null ? 4 : WX.aurora.kp, n = kp >= 6 ? 4 : kp >= 4 ? 3 : 2;
  const A = kp >= 7 ? 0.85 : kp >= 6 ? 0.62 : kp >= 5 ? 0.5 : kp >= 4 ? 0.3 : 0.2; // Kp 3-4 subtle, 5-6 clear, 7+ strong
  const fade = a / auroraStrengthMax();
  c.save(); c.beginPath(); c.rect(x0, Y_H - 2000, x1 - x0, 2000 - 6); c.clip(); // the sky above the horizon only
  for (let k = 0; k < n; k++) {
    const [off, w, ph] = CURTAINS[k], cx = OX + off + 40 * Math.sin(t * 0.04 + ph * 1.7), base = Y_H - 40 - (30 * ph) % 50;
    if (cx + w < x0 || cx - w > x1) continue;
    const h0 = 130 + 40 * ph;
    const gr = c.createLinearGradient(0, base, 0, base - h0 - 60);
    gr.addColorStop(0, 'rgba(170,255,200,1)'); gr.addColorStop(0.1, 'rgba(90,245,160,0.75)'); gr.addColorStop(0.55, 'rgba(70,215,150,0.28)');
    gr.addColorStop(0.82, kp >= 7 ? 'rgba(180,110,255,0.35)' : 'rgba(70,205,150,0.08)'); gr.addColorStop(1, 'rgba(70,200,150,0)');
    c.fillStyle = gr;
    for (let x = -w / 2; x < w / 2; x += 5) { // rays: a bell across the curtain, a slow sway of the lower edge, shimmering brightness
      const bell = Math.cos(x / w * PI), sh = 0.5 + 0.5 * Math.sin(x * 0.21 + t * (0.9 + ph * 0.2) + ph);
      const y0 = base + 14 * Math.sin((cx + x) * 0.012 + t * 0.12 + ph), hr = h0 * (0.6 + 0.4 * Math.sin(x * 0.05 + ph * 3));
      c.globalAlpha = A * fade * bell * (0.35 + 0.65 * sh);
      c.fillRect(cx + x, y0 - hr, 3, hr);
    }
  }
  c.restore(); c.globalAlpha = 1;
}
const auroraStrengthMax = () => Math.max(0.05, (1 - WX.aurora.cloud / 70) * NIGHT); // the cloud and night factors only
function drawAuroraFloor(c) { // a faint green tint on a snowy or wet floor when the aurora is strong
  const a = auroraStrength(); if (a < 0.4 || (WX.snow < 0.3 && WX.wet < 0.3)) return;
  c.fillStyle = `rgba(90,255,170,${(0.07 * a).toFixed(3)})`; c.beginPath();
  [[0, 0], [FI, 0], [FI, FJ], [0, FJ]].forEach(([i, j], k) => { const [x, y] = P(i, j, 0.01); k ? c.lineTo(x, y) : c.moveTo(x, y); }); c.fill();
}
function drawMoon(c) {
  const ms = sceneTime(), p = altaz(ms, WX.lat, WX.lon, 'moon');
  if (p.el < 0.02) return;
  const x = OX + ((p.az - PI) / (PI / 2)) * 620, y = Y_H - 40 - Math.sin(p.el) * 760, r = 11;
  const age = ((ms / 86400000 + 2440587.5 - 2451550.26) % 29.530588 + 29.530588) % 29.530588, ph = age / 29.530588; // 0 new, 0.5 full
  const alpha = NIGHT > 0.3 ? 1 : 0.55;
  c.save(); c.globalAlpha = alpha; c.fillStyle = NIGHT > 0.3 ? '#2a3458' : mixc(SKYC.top, '#ffffff', 0.15);
  c.beginPath(); c.arc(x, y, r, 0, TAU); c.fill();
  c.fillStyle = '#f3efd9'; c.beginPath(); // the lit part: a half disc and a terminator ellipse
  const wax = ph < 0.5, k = Math.cos(ph * TAU); // 1 new, -1 full
  c.arc(x, y, r, -PI / 2, PI / 2, !wax);
  c.ellipse(x, y, Math.abs(k) * r, r, 0, PI / 2, -PI / 2, (k > 0) === wax ? wax : !wax);
  c.fill(); c.restore();
}
function drawAir(c, v) { // fog and haze: a screen-height gradient, 0 at the bottom to its alpha at the horizon (drawn last)
  const fogA = WX.cond === 'fog' ? 0.45 : 0, hazeA = WX.band ? HAZE[WX.band] || 0 : 0, a = Math.max(fogA, hazeA);
  if (a <= 0) return;
  const colr = hex2(mixc(fogA >= hazeA ? '#ffffff' : '#c9bfae', fogA >= hazeA ? '#4a546a' : '#2e3044', NIGHT)).join(','); // haze and fog darken at night
  const yb = v.vy + v.vh, yt = Math.min(Y_H, yb - 10);
  const gr = c.createLinearGradient(0, yb, 0, yt);
  gr.addColorStop(0, `rgba(${colr},0)`); gr.addColorStop(1, `rgba(${colr},${a})`);
  c.fillStyle = gr; c.fillRect(v.vx, yt, v.vw, yb - yt);
  if (yt > v.vy) { c.fillStyle = `rgba(${colr},${a})`; c.fillRect(v.vx, v.vy, v.vw, yt - v.vy); }
}
const CLOUD_SHADOW = (() => { const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d'), gr = x.createRadialGradient(32, 32, 0, 32, 32, 32);
  gr.addColorStop(0, 'rgba(30,32,55,.11)'); gr.addColorStop(0.55, 'rgba(30,32,55,.07)'); gr.addColorStop(1, 'rgba(30,32,55,0)'); x.fillStyle = gr; x.fillRect(0, 0, 64, 64); return c; })();
function drawCloudShadows(c) { // partly cloudy by day: 3 soft shadows, flat on the ground, drift with the clouds
  if (WX.cond !== 'partly' || !SUN) return;
  const sh = driftPx() / U * performance.now() / 1000 * 6;
  for (const [i0, j0] of CLOUD_SHADOWS) {
    const s_ = ((sh + i0 * 3) % 40) - 14, [x, y] = P(i0 + s_ * 0.7, j0 - s_ * 0.7 + 6, 0);
    c.save(); c.globalCompositeOperation = 'multiply'; c.translate(x, y); c.transform(C30, S30, -C30, S30, 0, 0); // the ground plane
    c.drawImage(CLOUD_SHADOW, -3.5 * U, -2 * U, 7 * U, 4 * U); c.restore();
  }
}
// ---- surfaces in the ground cache (design 7.4): wet sheen, puddles, slush on trodden paths, roof caps ----
const PUDDLES = [[5.4, 3.75], [10.3, 3.6], [1.6, 10.0], [2.6, 13.4], [12.0, 12.25], [15.1, 16.3]]; // walkway edges and the plaza, never on tiles
const TRODDEN = new Map(); // walked segments of the last 30 min, keyed by rounded ends (bounded: the route graph is finite, capped at 200)
let troddenKey = '';
function tread(a, b, c_, d_) {
  if (WX.snow < 0.05) return;
  const k = [a, b, c_, d_].map(x => Math.round(x * 2) / 2).join(',');
  if (!TRODDEN.has(k) && TRODDEN.size >= 200) TRODDEN.delete(TRODDEN.keys().next().value);
  TRODDEN.delete(k); TRODDEN.set(k, NOW);
}
setInterval(() => { // once a minute: drop old paths; rebuild the cache if the set changed
  for (const [k, t] of TRODDEN) if (NOW - t > 30 * 60000) TRODDEN.delete(k);
  const key = WX.snow >= 0.05 ? [...TRODDEN.keys()].sort().join(';') : '';
  if (key !== troddenKey) { troddenKey = key; staticDirty = true; dirty = true; }
}, 60000);
const TOWER_OPS = opsOf(tower);
const ROOFS = [[HA - 0.1, HB + 0.12, HA - 0.1, HB + 0.12, HH + 0.28], [-2.0, HB + 0.1, -2.0, HB + 0.1, 4.85]];
function drawSurfaces(c) {
  const W = WX.wet, S = WX.snow, F = WX.frost;
  const quad = (pts, fill) => { c.fillStyle = fill; c.beginPath(); pts.forEach(([i, j, z], k) => { const [x, y] = P(i, j, z); k ? c.lineTo(x, y) : c.moveTo(x, y); }); c.closePath(); c.fill(); };
  if (W > 0) { // a sky sheen on the wet floor and plaza
    quad([[0, 0, 0.002], [FI, 0, 0.002], [FI, FJ, 0.002], [0, FJ, 0.002]], rgba(SKYC.top, 0.12 * W));
    for (const sl of SL) quad([[sl.ti - 0.7, sl.tj - 0.7, 0.031], [sl.ti + 0.7, sl.tj - 0.7, 0.031], [sl.ti + 0.7, sl.tj + 0.7, 0.031], [sl.ti - 0.7, sl.tj + 0.7, 0.031]], rgba(SKYC.top, 0.05 * W));
  }
  if (W > 0.3 || F > 0.5) for (const [pi, pj] of PUDDLES) { // puddles: sky colour, frozen in frost
    const r = 0.55 * Math.sqrt(Math.max(W, F > 0.5 ? 0.6 : 0)), z = pi > PLAZA.i0 && pj > PLAZA.j0 ? 0.402 : 0.003;
    const pts = []; for (let k = 0; k < 14; k++) { const a = k / 14 * TAU; pts.push([pi + Math.cos(a) * r * 1.3, pj + Math.sin(a) * r * 0.8, z]); }
    quad(pts, F > 0.5 ? col('#dfe8ee') : mixc(col(SKYC.top), '#ffffff', 0.15));
    if (F > 0.5) { c.strokeStyle = 'rgba(120,140,160,.6)'; c.lineWidth = 1; c.beginPath(); const [x, y] = P(pi, pj, z); c.moveTo(x - 8, y - 2); c.lineTo(x + 3, y + 2); c.lineTo(x + 10, y - 3); c.stroke(); }
    else if (NIGHT > 0.4) { const [x, y] = P(pi, pj, z); c.fillStyle = 'rgba(255,214,120,.55)'; c.beginPath(); c.ellipse(x, y, 5, 2, 0, 0, TAU); c.fill(); }
  }
  if (S >= 0.05) { // slush 0.8 u wide on the paths walked in the last 30 min
    c.fillStyle = col('#bdb6a8'); c.globalAlpha = Math.min(1, S * 1.2);
    for (const k of TRODDEN.keys()) {
      const [a, b, cc, d] = k.split(',').map(Number), di = cc - a, dj = d - b, l = Math.hypot(di, dj) || 1, ni = -dj / l * 0.4, nj = di / l * 0.4;
      const pts = [[a + ni, b + nj], [cc + ni, d + nj], [cc - ni, d - nj], [a - ni, b - nj]].map(([i, j]) => P(i, j, 0.004));
      c.beginPath(); pts.forEach(([x, y], n) => (n ? c.lineTo(x, y) : c.moveTo(x, y))); c.fill();
    }
    c.globalAlpha = 1;
    ROOFS.forEach(([i0, i1, j0, j1, z], n) => { // snow caps, 0.1 u at S = 1; the tower stands again over the hall's cap
      if (n === 1) drawOps(c, TOWER_OPS);
      const t = 0.1 * S, cap = col('#f4f7fa');
      quad([[i0, j1, z], [i1, j1, z], [i1, j1, z + t], [i0, j1, z + t]], shade(cap, 0.82));
      quad([[i1, j0, z], [i1, j1, z], [i1, j1, z + t], [i1, j0, z + t]], shade(cap, 0.92));
      quad([[i0, j0, z + t], [i1, j0, z + t], [i1, j1, z + t], [i0, j1, z + t]], cap);
    });
  }
}
// ---- footprints (design 7.4): a fixed ring of 120 marks, reused; drawn in band 2 under the ducks ----
const FOOT_N = 120, FOOT = new Float32Array(FOOT_N * 4); let footHead = 0;
function footMark(i, j) { const k = footHead * 4; FOOT[k] = i; FOOT[k + 1] = j; FOOT[k + 2] = performance.now() / 1000; FOOT[k + 3] = WX.snow > 0.2 ? 1 : 0; footHead = (footHead + 1) % FOOT_N; }
function drawFootprints(c) {
  if (WX.wet <= 0.4 && WX.snow <= 0.2) return;
  const tn = performance.now() / 1000;
  for (let b = 0; b < 4; b++) { // four alpha steps: four fills
    let any = false; c.beginPath();
    for (let n = 0; n < FOOT_N; n++) {
      const k = n * 4, age = tn - FOOT[k + 2]; if (!FOOT[k + 2] || age > 40 || Math.min(3, Math.floor(age / 10)) !== b) continue;
      const [x, y] = P(FOOT[k], FOOT[k + 1], 0.005); c.moveTo(x + 5, y); c.ellipse(x, y, 5, 2.4, 0, 0, TAU); any = true;
    }
    if (any) { c.fillStyle = WX.snow > 0.2 ? `rgba(120,130,150,${(0.4 * (1 - b / 4)).toFixed(2)})` : `rgba(40,40,45,${(0.28 * (1 - b / 4)).toFixed(2)})`; c.fill(); }
  }
}
function drawTrainCap(c, t, v, l0, h0) { // a snow cap on each roof; it grows on stabled trains and melts on moving ones
  if (!(t.cap > 0.02) || v.wagon) return;
  const z = v.van ? 1.31 : 1.38, a = Math.max(0.1, l0), b = Math.min(v.len - 0.1, h0); if (b <= a) return;
  const W_ = t.axis === 'i' ? (u, vv) => PR(u, vv - 0.5, z) : (u, vv) => PR(vv - 0.5, u, z);
  c.fillStyle = rgba(col('#f4f7fa'), Math.min(1, t.cap)); c.beginPath();
  [[a, 0.1], [b, 0.1], [b, 0.9], [a, 0.9]].forEach(([u, vv], k) => { const [x, y] = W_(u, vv); k ? c.lineTo(x, y) : c.moveTo(x, y); }); c.fill();
}
// ---- decorations D1 to D7 (design 7.5): none specific to a place; the city name and the holiday come from now.json ----
const TREES = [[-9.8, 3.2, 2.2], [-9.3, 7.5, 1.8], [-8.6, 9.4, 2.0], [9.6, -4.2, 2.1], [11.0, -3.3, 1.7], [12.2, -4.8, 2.3]];
const POND = { i0: 5, i1: 9, j0: -5.0, j1: -2.6 }, SOCK = [2.5, -4.5], TOWER = [-8.4, 0.4], CABIN = [-8.6, 5.0];
for (const [ti, tj, h] of TREES) CASTERS.push([ti - 0.5, ti + 0.5, tj - 0.5, tj + 0.5, GRASS_Z, GRASS_Z + h]);
CASTERS.push([TOWER[0] - 0.7, TOWER[0] + 0.7, TOWER[1] - 0.7, TOWER[1] + 0.7, GRASS_Z, 4.6]);
let decorMemo = { key: null, ops: null };
function decorOps() {
  const frozen = WX.t != null && WX.t <= -2, windStep = Math.round(clamp(WX.wind / 8, 0, 1) * 6);
  const key = [frozen, windStep, WX.city, WX.holiday ? WX.holiday.name : ''].join('|');
  if (decorMemo.key === key) return decorMemo.ops;
  const ops = opsOf(() => {
    // D2 the duck pond: it mirrors the sky; frozen with cracks while t <= -2
    const pond = []; for (let k = 0; k < 16; k++) { const a = k / 16 * TAU; pond.push([(POND.i0 + POND.i1) / 2 + Math.cos(a) * 2.0, (POND.j0 + POND.j1) / 2 + Math.sin(a) * 1.2, GRASS_Z + 0.004]); }
    poly(P, pond.map(([i, j, z]) => [(i - 7) * 1.12 + 7, (j + 3.8) * 1.15 - 3.8, z]), '#8d877a');
    poly(P, pond, frozen ? '#dfe8ee' : 'POND');
    if (frozen) for (const [a, b, c_, d_] of [[6, -4.2, 7.3, -3.6], [7.3, -3.6, 8.2, -4.0], [6.6, -3.2, 7.3, -3.6]]) poly(P, [[a, b, GRASS_Z + 0.006], [c_, d_, GRASS_Z + 0.006], [c_ + 0.04, d_ + 0.04, GRASS_Z + 0.006], [a + 0.04, b + 0.04, GRASS_Z + 0.006]], '#9fb3c4');
    // D1 faceted round trees, two tones (snow comes from the colour grading)
    for (const [ti, tj, h] of TREES) {
      boxW(P, ti - 0.1, ti + 0.1, tj - 0.1, tj + 0.1, GRASS_Z, GRASS_Z + h * 0.45, '#6b4a2b');
      const r = 0.55, z0 = GRASS_Z + h * 0.35, z1 = GRASS_Z + h;
      boxW(P, ti - r, ti + r, tj - r, tj + r, z0, z0 + (z1 - z0) * 0.65, '#5f8a45');
      boxW(P, ti - r * 0.65, ti + r * 0.65, tj - r * 0.65, tj + r * 0.65, z0 + (z1 - z0) * 0.65, z1, '#7fa35c');
    }
    // D4 the railway water tower: CENTRAL and the city from place.data.city on the tank
    const [wi, wj] = TOWER;
    for (const [a, b] of [[-0.55, -0.55], [0.45, -0.55], [-0.55, 0.45], [0.45, 0.45]]) boxW(P, wi + a, wi + a + 0.1, wj + b, wj + b + 0.1, GRASS_Z, 3.0, '#2b3245');
    boxW(P, wi - 0.7, wi + 0.7, wj - 0.7, wj + 0.7, 3.0, 4.2, '#9a6b4a');
    poly(P, [[wi - 0.75, wj + 0.75, 4.2], [wi + 0.75, wj + 0.75, 4.2], [wi, wj, 4.75]], shade(NAVY, 0.78));
    poly(P, [[wi + 0.75, wj - 0.75, 4.2], [wi + 0.75, wj + 0.75, 4.2], [wi, wj, 4.75]], shade(NAVY, 0.9));
    textW(P, 'CENTRAL', wi, wj + 0.71, 3.55, 'j', U * 0.2, '#ffffff', 'center');
    const city = (WX.city || '').toUpperCase().slice(0, 14);
    if (city) textW(P, city, wi + 0.71, wj, 3.55, 'i', U * Math.min(0.2, 1.9 / Math.max(6, city.length)), '#ffffff', 'center');
    // D5 the traverser control cabin: a lit window at night with a navy cap inside
    const [ci, cj] = CABIN;
    boxW(P, ci - 0.6, ci + 0.6, cj - 0.5, cj + 0.5, GRASS_Z, 0.85, '#e4dccb'); boxW(P, ci - 0.7, ci + 0.7, cj - 0.6, cj + 0.6, 0.85, 0.97, NAVY);
    poly(P, [[ci + 0.61, cj - 0.3, 0.3], [ci + 0.61, cj + 0.3, 0.3], [ci + 0.61, cj + 0.3, 0.7], [ci + 0.61, cj - 0.3, 0.7]], 'WIN');
    poly(P, [[ci + 0.62, cj - 0.08, 0.3], [ci + 0.62, cj + 0.08, 0.3], [ci + 0.62, cj + 0.08, 0.5], [ci + 0.62, cj - 0.08, 0.5]], '#1d2a44');
    poly(P, [[ci + 0.62, cj - 0.13, 0.5], [ci + 0.62, cj + 0.13, 0.5], [ci + 0.62, cj + 0.1, 0.58], [ci + 0.62, cj - 0.1, 0.58]], NAVY);
    CASTERS_DECOR = [[ci - 0.6, ci + 0.6, cj - 0.5, cj + 0.5, GRASS_Z, 0.97]];
    // D3 the windsock on a 2.5 u mast: lift from the wind speed, pointing down the fixed drift (screen left to right)
    const [si, sj] = SOCK, top = 2.5;
    boxW(P, si - 0.04, si + 0.04, sj - 0.04, sj + 0.04, GRASS_Z, top, '#2b3245');
    const [tx, ty] = P(si, sj, top), ang = (0.42 + 0.58 * windStep / 6) * PI / 2; // 0.42 of a right angle up at calm air
    const dx = Math.sin(ang), dy = Math.cos(ang), Ls = 0.95 * U; // from hanging down toward pointing right (the fixed drift)
    for (let k = 0; k < 4; k++) { // four stripes, red and white, narrowing; a cone in screen space
      const a0 = k / 4 * Ls, a1 = (k + 1) / 4 * Ls, r0 = 0.17 * U * (1 - k * 0.14), r1 = 0.17 * U * (1 - (k + 1) * 0.14);
      const p0 = [tx + dx * a0, ty + dy * a0], p1 = [tx + dx * a1, ty + dy * a1], nx = -dy, ny = dx;
      SINK.push({ t: 'p', pts: [[p0[0] + nx * r0, p0[1] + ny * r0], [p1[0] + nx * r1, p1[1] + ny * r1], [p1[0] - nx * r1, p1[1] - ny * r1], [p0[0] - nx * r0, p0[1] - ny * r0]], f: k % 2 ? '#ffffff' : '#BA0C2F' });
    }
    SINK.push({ t: 'p', pts: [[tx - 2, ty - 2], [tx + 2, ty - 2], [tx + 2, ty + 2], [tx - 2, ty + 2]], f: '#2b3245' });
    // D6 bunting in house colours between the two hall masts, only on a holiday in the data's zone
    if (WX.holiday) {
      const a = [-5.23, -2.33, 5.3], b = [-2.33, -5.23, 5.3], cols = [NAVY, YELLOW, COL.L, COL.A, COL.P, COL.H, COL.F];
      for (let k = 0; k < 9; k++) {
        const f0 = (k + 0.15) / 9, f1 = (k + 0.85) / 9, sag = f => 0.7 * 4 * f * (1 - f);
        const p0 = [a[0] + (b[0] - a[0]) * f0, a[1] + (b[1] - a[1]) * f0, 5.25 - sag(f0)], p1 = [a[0] + (b[0] - a[0]) * f1, a[1] + (b[1] - a[1]) * f1, 5.25 - sag(f1)];
        const fm = (f0 + f1) / 2, pm = [a[0] + (b[0] - a[0]) * fm, a[1] + (b[1] - a[1]) * fm, 5.25 - sag(fm) - 0.35];
        poly(P, [p0, p1, pm], cols[k % cols.length]);
      }
      const cord = []; for (let k = 0; k <= 12; k++) { const f = k / 12; cord.push([a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, 5.27 - 0.7 * 4 * f * (1 - f)]); }
      for (let k = 0; k < 12; k++) poly(P, [cord[k], cord[k + 1], [cord[k + 1][0], cord[k + 1][1], cord[k + 1][2] - 0.03], [cord[k][0], cord[k][1], cord[k][2] - 0.03]], '#2b3245');
    }
  });
  decorMemo = { key, ops };
  return ops;
}
let CASTERS_DECOR = [];
function convexHull(pts) {
  const p_ = pts.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]), cr = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const lo = [], up = [];
  for (const q_ of p_) { while (lo.length >= 2 && cr(lo[lo.length - 2], lo[lo.length - 1], q_) <= 0) lo.pop(); lo.push(q_); }
  for (const q_ of p_.reverse()) { while (up.length >= 2 && cr(up[up.length - 2], up[up.length - 1], q_) <= 0) up.pop(); up.push(q_); }
  return lo.slice(0, -1).concat(up.slice(0, -1));
}
// #view is page content. place() moves it to the scroll position, cut to the end of the page, once a frame just before
// the draw; between two frames the page scroll carries the picture with the scene, so it stays in register.
// The picture's origin in the document is where #view is now (view()).
let OX0 = 0, OY0 = 0;
function place() {
  const L = Math.round(Math.max(0, Math.min(SC.scrollLeft, DOCW - VW))), T = Math.round(Math.max(0, Math.min(SC.scrollTop, DOCH - VH)));
  if (L !== PL || T !== PT) { PL = L; PT = T; VIEWE.style.transform = `translate(${L}px,${T}px)`; }
}
const view = () => { const r = VIEWE.getBoundingClientRect(); OX0 = scrollX + r.left; OY0 = scrollY + r.top; return { vx: (OX0 - padX) / Z, vy: (OY0 - padY) / Z, vw: VW / Z, vh: VH / Z }; };
function cacheRect(v) { // the view plus a quarter view of margin, cut to the scene box
  const mx = v.vw * 0.25, my = v.vh * 0.25;
  const x0 = Math.max(0, v.vx - mx), y0 = Math.max(0, v.vy - my), x1 = Math.min(WW, v.vx + v.vw + mx), y1 = Math.min(WH, v.vy + v.vh + my);
  return [x0, y0, Math.max(1, x1 - x0), Math.max(1, y1 - y0)];
}
function buildCache(v) {
  const [x0, y0, w, h] = cacheRect(v);
  sc.width = Math.round(w * Z * DPR); sc.height = Math.round(h * Z * DPR);
  sg.setTransform(1, 0, 0, 1, 0, 0); sg.clearRect(0, 0, sc.width, sc.height);
  sg.setTransform(DPR * Z, 0, 0, DPR * Z, -x0 * DPR * Z, -y0 * DPR * Z);
  sg.save(); sg.lineJoin = 'round'; for (const [w, a] of [[34, 0.18], [20, 0.25], [9, 0.35]]) { sg.strokeStyle = rgba(col(GRASS), a); sg.lineWidth = w; sg.stroke(PATCH); } sg.restore(); // a soft grass edge
  drawOps(sg, STATIC); drawOps(sg, decorOps());
  if (SUN) { // sun shadows of the hall and the masts
    sg.fillStyle = `rgba(28,30,58,${SUN.alpha.toFixed(3)})`;
    for (const [i0, i1, j0, j1, zb, zt] of CASTERS.concat(CASTERS_DECOR)) {
      const hgt = zt - zb, pts = [];
      for (const [i, j] of [[i0, j0], [i1, j0], [i1, j1], [i0, j1]]) { pts.push(P(i, j, zb)); pts.push(P(i + SUN.di * hgt, j + SUN.dj * hgt, zb)); }
      sg.beginPath(); convexHull(pts).forEach(([x, y], k) => (k ? sg.lineTo(x, y) : sg.moveTo(x, y))); sg.fill();
    }
    drawOps(sg, HALL_FRONT); // the hall faces again over its own shadow
  }
  if (NIGHT > 0) { // tile rims glow softly at night
    sg.save(); sg.globalAlpha = 0.15 * NIGHT; sg.strokeStyle = '#fff3c4'; sg.lineWidth = 0.06 * U;
    for (const sl of SL) { sg.beginPath(); [[-0.7, -0.7], [0.7, -0.7], [0.7, 0.7], [-0.7, 0.7]].forEach(([a, b], k) => { const [x, y] = P(sl.ti + a, sl.tj + b, 0.03); k ? sg.lineTo(x, y) : sg.moveTo(x, y); }); sg.closePath(); sg.stroke(); }
    sg.restore();
  }
  drawSurfaces(sg);
  // the cache stops at the scene box: fade its content out over the last 60 px there, so no edge shows a straight cut
  sg.save(); sg.globalCompositeOperation = 'destination-out';
  for (const [ax, ay, bx, by, rx, ry, rw, rh] of [[0, 0, 60, 0, 0, 0, 60, WH], [WW, 0, WW - 60, 0, WW - 60, 0, 60, WH], [0, 0, 0, 40, 0, 0, WW, 40], [0, WH, 0, WH - 40, 0, WH - 40, WW, 40]]) {
    if (rx + rw < x0 || rx > x0 + w || ry + rh < y0 || ry > y0 + h) continue;
    const gr = sg.createLinearGradient(ax, ay, bx, by); gr.addColorStop(0, 'rgba(0,0,0,1)'); gr.addColorStop(1, 'rgba(0,0,0,0)'); sg.fillStyle = gr; sg.fillRect(rx, ry, rw, rh);
  }
  sg.restore();
  cache = { x0, y0, w, h, Z };
  staticDirty = false;
}
const HALL_FRONT = opsOf(hall); // the hall again, drawn over the sun shadow
// ---- band 3 statics: near lips and the plaza ----
const LIPS = opsOf(() => {
  poly(P, [[16.0, 1.4, GRASS_Z], [17.0, 1.4, GRASS_Z], [17.0, PLAZA.j1, GRASS_Z], [16.0, PLAZA.j1, GRASS_Z]], 'MEADOW');
  poly(P, [[1.4, 16.6, GRASS_Z], [PLAZA.i1, 16.6, GRASS_Z], [PLAZA.i1, 17.6, GRASS_Z], [1.4, 17.6, GRASS_Z]], 'MEADOW');
});
const BOLLARDS = [];
const BOARD_OPS = opsOf(() => { const b = BOARDS[2], ZP = 0.4; boxW(P, b.f - 0.1, b.f, b.c0, b.c1, ZP, b.z0, '#2b3245'); boxW(P, b.f - 0.08, b.f, b.c0, b.c1, b.z0, b.z1, NAVY); });
const PLAZA_OPS = opsOf(() => {
  const { i0, i1, j0, j1 } = PLAZA;
  const ZP = 0.4; // a raised slab: the shuttle roof (z 0.37) stays under it
  poly(P, [[i0, j0, ZP], [i1, j0, ZP], [i1, j0, -1.2], [i0, j0, -1.2]], shade(GRANITE_SIDE, 0.7));
  poly(P, [[i1, j0, -1.2], [i1, j1, -1.2], [i1, j1, ZP], [i1, j0, ZP]], GRANITE_SIDE);
  poly(P, [[i0, j1, -1.2], [i1, j1, -1.2], [i1, j1, ZP], [i0, j1, ZP]], shade(GRANITE_SIDE, 0.9));
  poly(P, [[i0, j0, ZP], [i1, j0, ZP], [i1, j1, ZP], [i0, j1, ZP]], '#ece8de');
  for (let a = i0 + 0.75; a < i1; a += 0.75) poly(P, [[a - 0.01, j0, ZP + 0.001], [a + 0.01, j0, ZP + 0.001], [a + 0.01, j1, ZP + 0.001], [a - 0.01, j1, ZP + 0.001]], '#d6d0c3');
  // the roundel "CENTRAL"
  ellipseW(P, 14.85, 15.5, ZP + 0.004, 0.72, '#BA0C2F'); ellipseW(P, 14.85, 15.5, ZP + 0.005, 0.5, '#ece8de');
  poly(P, [[14.0, 15.33, ZP + 0.006], [15.7, 15.33, ZP + 0.006], [15.7, 15.67, ZP + 0.006], [14.0, 15.67, ZP + 0.006]], NAVY);
  textW(P, 'CENTRAL', 14.85, 15.6, ZP + 0.007, 'top', U * 0.22, '#ffffff', 'center');
  // bollards along the front edges
  for (let a = i0 + 0.4; a < i1; a += 0.9) BOLLARDS.push([a, j1 - 0.2]);
  for (let a = j0 + 0.4; a < j1 - 0.3; a += 0.9) BOLLARDS.push([i1 - 0.2, a]);
  for (const [bi, bj] of BOLLARDS) boxW(P, bi - 0.06, bi + 0.06, bj - 0.06, bj + 0.06, ZP, ZP + 0.3, '#2b3245');
  boxW(P, 13.9, 14.1, 14.5, 14.7, ZP, ZP + 0.35, '#ffffff'); textW(P, '0', 14.1, 14.6, ZP + 0.12, 'i', U * 0.16, NAVY, 'center'); // D7 kilometre post 0
  // the departures board: navy panel facing +i, three LED lines (drawn live)
});
function drawLedPanel(c, b, lines) { // a live board on a +i or +j face: rows of roundel + amber LED text
  const [x, y] = b.plane === 'i' ? P(b.f + 0.01, b.c1, b.z1) : P(b.c0, b.f + 0.01, b.z1);
  const w = (b.c1 - b.c0) * U, h = (b.z1 - b.z0) * U, pad = U * 0.06, rh = (h - pad) / lines.length;
  c.save(); c.transform(...(b.plane === 'i' ? PLANE.i : PLANE.j), x, y);
  lines.forEach(([code, text], k) => {
    const ry = pad + k * rh, rr = rh * 0.36;
    if (code) { c.fillStyle = YELLOW; c.beginPath(); c.arc(pad + rr, ry + rh / 2 - pad / 2, rr, 0, TAU); c.fill();
      c.fillStyle = NAVY; c.font = `700 ${rr * 1.3}px ${FONT}`; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(code, pad + rr, ry + rh / 2 - pad / 2 + rr * 0.08); }
    const lx = code ? pad * 2 + rr * 2 : pad;
    c.fillStyle = '#05070d'; c.fillRect(lx, ry + rh * 0.12, w - lx - pad, rh * 0.62);
    c.fillStyle = '#ffb000'; let fs = rh * 0.42; c.font = `700 ${fs}px ${MONO}`; c.textAlign = 'left'; c.textBaseline = 'middle';
    while (fs > 4 && c.measureText(text).width > w - lx - 3 * pad) { fs *= 0.9; c.font = `700 ${fs}px ${MONO}`; }
    c.fillText(text, lx + pad, ry + rh * 0.44);
  });
  c.restore();
}
// glow sprite for night lights
const glow = document.createElement('canvas'); glow.width = glow.height = 64;
{ const x = glow.getContext('2d'), gr = x.createRadialGradient(32, 32, 0, 32, 32, 32); gr.addColorStop(0, 'rgba(255,226,140,.9)'); gr.addColorStop(0.4, 'rgba(255,210,100,.35)'); gr.addColorStop(1, 'rgba(255,210,100,0)'); x.fillStyle = gr; x.fillRect(0, 0, 64, 64); }
const glowAt = (i, j, z, r, a) => { const [x, y] = P(i, j, z); g.globalAlpha = a; g.drawImage(glow, x - r * U, y - r * U * 0.6, 2 * r * U, 1.2 * r * U); };
// duck images, rasterised once per zoom with a mirrored copy; at night they get half the scene tint
const duckImg = {};
// The ducks come in three parts (name -> SVG text); each one becomes a blob URL once. The core ducks (porters and tile
// cargo) are inline here (gen/gen_map.py fills __DUCKS_CORE__ from web/ducks-core.json), so the first draw needs no
// fetch. The status ducks (on-time, maintenance, delayed) come from the page header, where they are inline (the tight
// box): here they get the full kit box back (256 at k = 2), the same box as a bundle duck. The rest (staff, signals,
// visitors, weather) is web/ducks.json, fetched after the first draw (moreDucks); a duck from it is not drawn until
// it is in (a visitor shows the mini duck).
const duckSrc = {}, duckWait = []; let duckMore = 0; // 0 not asked, 1 on the way, 2 in
const duckBlob = svg => URL.createObjectURL(new Blob([svg], { type: 'image/svg+xml' }));
const duckAdd = m => { for (const [n, svg] of Object.entries(m)) duckSrc[n] = duckBlob(svg); };
duckAdd(__DUCKS_CORE__);
for (const el of document.querySelectorAll('#duck-status svg')) duckSrc[el.dataset.duck] = duckBlob('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">' + el.innerHTML + '</svg>');
function moreDucks() {
  duckMore = 1;
  fetch('ducks.json?v=__DUCKS_V__', { priority: 'low' }).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then(m => { duckAdd(m); duckMore = 2; duckWait.splice(0).forEach(f => f()); }).catch(() => {}); // no bundle: those ducks stay away
}
function duckSet(im, name) { const go = () => { const u = duckSrc[name] || duckSrc.porter; if (u) im.src = u; }; if (duckSrc[name] || duckMore === 2) go(); else duckWait.push(go); } // a missing duck: the plain porter
for (const [k, name] of Object.entries(DUCK)) { const im = new Image(); im.onload = () => { duckRaster = null; dirty = true; }; duckSet(im, name); duckImg[k] = im; }
Promise.all(Object.values(duckImg).map(im => (im.decode ? im.decode().catch(() => {}) : 0))).then(() => reveal('ducks'));
function rasterDucks() {
  const px = Math.max(8, Math.round(1.9 * U * Z * DPR)); duckRaster = {};
  for (const [k, im] of Object.entries(duckImg)) {
    if (!im.complete || !im.naturalWidth) { duckRaster = null; return; }
    const h = Math.round(px * im.naturalHeight / im.naturalWidth), pair = [];
    for (const flip of [false, true]) {
      const c = document.createElement('canvas'); c.width = px; c.height = h; const x = c.getContext('2d');
      if (flip) { x.translate(px, 0); x.scale(-1, 1); }
      x.drawImage(im, 0, 0, px, h);
      if (NIGHT) { x.setTransform(1, 0, 0, 1, 0, 0); x.globalCompositeOperation = 'source-atop'; x.fillStyle = `rgba(13,26,68,${(0.25 * NIGHT).toFixed(2)})`; x.fillRect(0, 0, px, h); }
      pair.push(c);
    }
    duckRaster[k] = pair;
  }
}
// a parcel on a wagon or in the van: the kit cargo of the tiles (new data, one box), the same size; the stack step is
// the kit box height (0.32 u). The hall face cuts it as a box 0.6 u deep and 0.32 u high: the front face (v + 0.3) on a
// vertical line, the top face on the slant of the cut plane. The far end needs no cut: the fade is at 0 there.
const PARCEL_H = 0.32;
function parcelAt(c, axis, sealed, u, w, z, l0, h0) {
  const im = duckRaster && duckRaster[sealed ? 'ns' : 'n']; if (!im || u + 0.5 <= l0 || u - 0.5 >= h0) return;
  const at = (uu, ww, zz) => (axis === 'i' ? PR(uu, ww - 0.5, zz) : PR(ww - 0.5, uu, zz)), [x, y] = at(u, w, z), dw = 1.9 * U;
  c.save();
  if (u - 0.5 < l0) {
    const zt = z + PARCEL_H, [dx, dy] = at(l0 + 20, w, 0).map((q, k) => q - at(l0, w, 0)[k]);
    const pts = [at(l0, w + 0.3, z - 1), at(l0, w + 0.3, zt), at(l0, w - 0.3, zt), at(l0, w - 0.3, zt + 3)];
    c.beginPath(); [...pts, ...pts.reverse().map(([px, py]) => [px + dx, py + dy])].forEach(([px, py], k) => (k ? c.lineTo(px, py) : c.moveTo(px, py))); c.clip();
  }
  c.drawImage(im[0], x - 0.7 * dw, y - 0.857 * dw, dw, dw); c.restore();
}
// ---- drawing a train: per vehicle, with a clip at the hall face, a fade, and parcels ----
function drawTrain(c, t) {
  const { lo, fade } = t.cfg, hi = t.cfg.hi ?? t.cfg.end;
  for (const v of t.veh) {
    const along = t.u0 + v.o, centre = along + v.len / 2;
    const a = fade ? clamp((fade[1] - centre) / (fade[1] - fade[0]), 0, 1) : 1; if (a <= 0) continue;
    const l0 = lo - along, h0 = hi - along, ops = cutOps(v.vd, l0, h0); if (!ops) continue;
    const [ox, oy] = trainPt(t, along, 0);
    c.globalAlpha = a; c.save(); c.translate(ox, oy); drawOps(c, ops);
    if (v.wagon) v.wagon.parcels.forEach((p, k) => parcelAt(c, v.vd.axis, p.sealed, 0.55, 0.5, 0.42 + k * PARCEL_H, l0, h0));
    if (v.van && t.parcels.length) parcelAt(c, 'j', SLOTS[t.slotKey].sealed, 0.7, 0.76, 0.5, l0, h0);
    drawTrainCap(c, t, v, l0, h0);
    c.restore();
  }
  c.globalAlpha = 1;
}
function trainKey(t) { const [, i1, , j1] = trainBox(t); return i1 + j1; }
// Train tags: each rides over its train. Where two tags would overlap, the lower one keeps its place and the upper one
// moves up above it (the Yard goods and a line train both end at the hall corner; the shuttles meet at the portals).
// On a phone a tag is the code chip only (CSS); a tap opens the ticket with the full text.
const TAG_GAP = 4;
function tagAnchor(t) { // over the shuttle's front, or over the loco of a line or Yard train (its hall end); sizer px
  const [x, y] = trainPt(t, t.cfg.front ? t.u0 + t.len - 1.2 : Math.max(t.cfg.lo + 1, t.u0 + 1.2), 1.9);
  return [x * Z, y * Z];
}
function placeTags() {
  const on = [];
  for (const t of trains) {
    const vis = trainVisible(t) && !['stabled', 'wait'].includes(t.state);
    const op = vis ? '1' : '0'; if (t.tag.style.opacity !== op) { t.tag.style.opacity = op; t.tag.style.pointerEvents = vis ? '' : 'none'; }
    if (!vis) continue;
    if (t.tag._w == null) { t.tag._w = t.tag.offsetWidth; t.tag._hh = t.tag.offsetHeight; }
    const [x, y] = tagAnchor(t); on.push({ t, x, y, w: t.tag._w, h: t.tag._hh });
  }
  // a tag that would show in part comes fully inside the view (a chip at the left edge was cut in half); a tag fully
  // outside stays there
  const vx0 = SC.scrollLeft - padX, vx1 = vx0 + VW;
  for (const it of on) if (it.x + it.w / 2 > vx0 && it.x - it.w / 2 < vx1) it.x = clamp(it.x, vx0 + it.w / 2 + 6, Math.max(vx0 + it.w / 2 + 6, vx1 - it.w / 2 - 6));
  on.sort((a, b) => b.y - a.y || trains.indexOf(a.t) - trains.indexOf(b.t)); // y is the tag's bottom edge
  const done = [], dk = byId('deck'); // the replay deck: a tag under it moves up above it, as above a lower tag
  if (dk) { const r = dk.getBoundingClientRect(); done.push({ x: vx0 + (r.left + r.right) / 2, y: SC.scrollTop - padY + r.bottom, w: r.width, h: r.height }); }
  for (const it of on) {
    for (let k = 0; k < 8; k++) {
      const o = done.find(o => Math.abs(o.x - it.x) < (o.w + it.w) / 2 + TAG_GAP && it.y - it.h < o.y + TAG_GAP && it.y + TAG_GAP > o.y - o.h);
      if (!o) break; it.y = o.y - o.h - TAG_GAP;
    }
    done.push(it);
    const tr = `translate(${it.x.toFixed(1)}px,${it.y.toFixed(1)}px) translate(-50%,-100%)`;
    if (it.t.tag._tr !== tr) { it.t.tag.style.transform = tr; it.t.tag._tr = tr; }
  }
}
function lampAt(c, i, j, z, colr) { const [x, y] = P(i, j, z); c.fillStyle = colr; c.beginPath(); c.arc(x, y, U * 0.07, 0, TAU); c.fill(); }
let lastFrame = 0;
const anyMoving = () => ducks.some(d => d.walk) || steamActive() || VISITORS.some(v => v.on && v.state !== 'wait') || crowsActive() || gesturesActive() || particlesActive() || DECK.moving || trains.some(t => (t.v || 0) > 0 || ['in', 'out', 'toDeck', 'back', 'fetch'].includes(t.state));
function render(now) {
  if (!shown) return; // first load: nothing to draw before the data is in
  const moving = anyMoving();
  const drift = (janitorMoving() && now - lastFrame > 125) || (WX.cond === 'partly' && now - lastFrame > 500) || (auroraStrength() > 0.02 && now - lastFrame > 250); // clouds at 2 fps, the aurora at 4 fps
  if (!dirty && !moving && !drift) return;  // nothing moves: skip the frame
  if (now - lastFrame < 33 && !jump) return; // at most 30 frames a second, except just after a zoom
  jump = false;
  lastFrame = now; dirty = false; STATS.frames++;
  if (!VW) resize();
  if (!duckRaster) rasterDucks();
  place();
  const v = view();
  const [cx0, cy0, cw, ch] = cacheRect(v);
  const out = !cache || cx0 < cache.x0 - 0.5 || cy0 < cache.y0 - 0.5 || cx0 + cw > cache.x0 + cache.w + 0.5 || cy0 + ch > cache.y0 + cache.h + 0.5;
  if (staticDirty || out) buildCache(v);
  else if (cache.Z !== Z) { clearTimeout(cacheTimer); cacheTimer = setTimeout(() => { staticDirty = true; dirty = true; }, 150); }
  g.setTransform(DPR * Z, 0, 0, DPR * Z, -v.vx * DPR * Z, -v.vy * DPR * Z); drawBackdrop(g, v);
  g.setTransform(1, 0, 0, 1, 0, 0);
  const k = Z / cache.Z;
  g.drawImage(sc, (cache.x0 - v.vx) * Z * DPR, (cache.y0 - v.vy) * Z * DPR, sc.width * k, sc.height * k);
  g.setTransform(DPR * Z, 0, 0, DPR * Z, -v.vx * DPR * Z, -v.vy * DPR * Z);
  // ---- band 1: behind the floor ----
  { const [x, y] = P(DECK.i, PIT.j0, RAIL_Z); g.save(); g.translate(x, y); drawOps(g, deckOps.ops); g.restore(); }
  drawOps(g, GANTRY_BACK); drawTruck(g);
  for (const vv of VISITORS.filter(x => x.on && x.j <= 0).sort((a, b) => a.i + a.j - b.i - b.j)) drawVisitor(g, vv);
  const b1 = trains.filter(t => t.cfg.band < 3).sort((a, b) => trainKey(a) - trainKey(b));
  for (const t of b1) {
    const [i0, i1, j0, j1] = trainBox(t);
    if (!(i1 < -0.2 || j1 < -0.2)) STATS.bandViolations++; // band 1 must stay behind the floor (design 3.2)
    drawTrain(g, t); drawHeadlight(g, t);
  }
  drawParticles(g, 1); drawOps(g, GANTRY_FRONT); drawCrows(g);
  drawLedPanel(g, BOARDS[0], [['Y', LEDS.hallY || '']]); drawLedPanel(g, BOARDS[1], [['C', LEDS.hallC || '']]);
  lampAt(g, HB + 0.26, YM + 0.79, 1.95, YRD.waiting ? '#ff3b30' : '#3a1010'); lampAt(g, HB + 0.26, YM + 0.79, 1.75, YRD.waiting ? '#0f2a16' : '#25c45a');
  lampAt(g, CM + 0.79, HB + 0.26, 1.95, CEN.queue.length ? '#ff3b30' : '#3a1010'); lampAt(g, CM + 0.79, HB + 0.26, 1.75, CEN.queue.length ? '#0f2a16' : '#25c45a');
  // ---- floor decals: new-data tiles get lit yellow front edges (design 3.5) ----
  g.fillStyle = YELLOW;
  for (const sl of SL) {
    if (!waitsOn(sl)) continue;
    const { ti, tj } = sl, h = 0.7, e = 0.12;
    for (const pts of [[[ti + h - e, tj - h], [ti + h, tj - h], [ti + h, tj + h], [ti + h - e, tj + h]], [[ti - h, tj + h - e], [ti + h, tj + h - e], [ti + h, tj + h], [ti - h, tj + h]]]) {
      g.beginPath(); pts.forEach(([i, j], n) => { const [x, y] = P(i, j, 0.035); n ? g.lineTo(x, y) : g.moveTo(x, y); }); g.fill();
    }
    for (const pts of [[[ti + h, tj - h, 0], [ti + h, tj + h, 0], [ti + h, tj + h, 0.035], [ti + h, tj - h, 0.035]], [[ti - h, tj + h, 0], [ti + h, tj + h, 0], [ti + h, tj + h, 0.035], [ti - h, tj + h, 0.035]]]) {
      g.beginPath(); pts.forEach(([i, j, z], n) => { const [x, y] = P(i, j, z); n ? g.lineTo(x, y) : g.moveTo(x, y); }); g.fill();
    }
  }
  // ---- band 2: the floor (ducks and grilles by i + j at the feet, ties by i) ----
  const pad = 2 * U, items = [];
  for (const gr of GRILLES) items.push(gr);
  const dw = 1.9 * U;
  for (const d of ducks) if (d.x > v.vx - dw && d.x < v.vx + v.vw + dw && d.y > v.vy - dw && d.y < v.vy + v.vh + dw * 1.2) items.push({ key: d.key, duck: d });
  for (const sl of SL) if (sl.box || sl.taken) items.push({ key: (sl.ti + sl.tj) * 1000 + sl.ti, sl });
  items.push({ key: (JANITOR.i + JANITOR.j) * 1000 + JANITOR.i, jan: true });
  items.sort((a, b) => a.key - b.key);
  drawFootprints(g);
  const step = Math.floor(now / 90) % 4;
  for (const it of items) {
    if (it.jan) { const [x, y] = P(JANITOR.i, JANITOR.j, 0); drawKit(g, 'janitor', x, y, 0.85, JANITOR.flip, 1, JANITOR.mode === 'sweep' && !REDUCED_M ? c_ => c_.rotate(Math.sin(now / 160) * 4 * RAD) : null); continue; }
    if (it.sl) { // the kit cargo, its ground centre (0.7, 0.857 of the kit box) a little back from the tile centre, so the line letter shows; no flip
      const sl = it.sl, im = duckRaster && duckRaster[(sl.box ? 'n' : 'o') + (sl.sealed ? 's' : '')]; if (!im) continue;
      const [x, y] = P(sl.ti - 0.12, sl.tj - 0.12, 0.03); g.drawImage(im[0], x - 0.7 * dw, y - 0.857 * dw, dw, dw); continue;
    }
    if (!it.duck) { drawOps(g, it.ops); if (WX.snow > 0.05 && it.top) { g.strokeStyle = rgba(col('#f4f7fa'), Math.min(1, WX.snow)); g.lineWidth = 0.05 * U; g.stroke(it.top); } continue; }
    const d = it.duck, ras = duckRaster && duckRaster[d.state]; if (!ras) continue;
    g.fillStyle = 'rgba(0,32,91,.3)'; g.beginPath(); g.ellipse(d.x, d.y + U * 0.02, U * 0.42, U * 0.21, 0, 0, TAU); g.fill();
    if (SUN) {
      const sl = Math.min(1.2, 1.4 / Math.max(0.01, Math.hypot(SUN.di, SUN.dj))), [sx, sy] = PR(SUN.di * sl, SUN.dj * sl, 0), ang = Math.atan2(sy, sx), ln = Math.hypot(sx, sy);
      g.save(); g.translate(d.x + sx / 2, d.y + sy / 2); g.rotate(ang); g.fillStyle = `rgba(28,30,58,${SUN.alpha.toFixed(3)})`;
      g.beginPath(); g.ellipse(0, 0, ln / 2 + U * 0.25, U * 0.26, 0, 0, TAU); g.fill(); g.restore();
    }
    const im = ras[d.flip ? 1 : 0], w = dw, h = dw * im.height / im.width;
    g.save(); g.translate(d.x, d.y);
    if (d.walk && !d.blockT) { g.rotate([-6, 0, 6, 0][step] * PI / 180); if (step % 2) g.translate(0, -2 / Z); }
    else gestureTransform(g, d, now);
    g.drawImage(im, -w / 2, -h * 0.89, w, h); g.restore();
  }
  // ---- band 3: in front of the floor ----
  const b3 = trains.filter(t => t.cfg.band > 2).sort((a, b) => trainKey(a) - trainKey(b));
  for (const t of b3) {
    const [i0, , j0] = trainBox(t);
    if (!(i0 > FI || j0 > FJ)) STATS.bandViolations++;
    drawTrain(g, t); drawHeadlight(g, t);
  }
  drawParticles(g, 3); drawOps(g, PORTALS);
  drawOps(g, LIPS); drawOps(g, PLAZA_OPS);
  { const pl = VISITORS.filter(x => x.on && x.j > 0 && x.i <= 16.9).map(v => ({ k: v.i + v.j, f: () => drawVisitor(g, v) }));
    for (const s_ of Object.values(STAFF)) pl.push({ k: s_.i + s_.j, f: () => { const [x, y] = P(s_.i, s_.j, 0.4); drawKit(g, s_.name, x, y, 0.7, s_.flip); } });
    pl.sort((a, b) => a.k - b.k).forEach(o => o.f()); }
  drawOps(g, BOARD_OPS);
  for (const vv of VISITORS.filter(x => x.on && x.j > 0 && x.i > 16.9).sort((a, b) => a.i + a.j - b.i - b.j)) drawVisitor(g, vv);
  drawLedPanel(g, BOARDS[3], [['', 'htunteza.com'], ['', LEDS.s1 || '']]); drawLedPanel(g, BOARDS[4], [['', 'Glance'], ['', 'ink']]);
  drawLedPanel(g, BOARDS[2], [['1', LEDS.p1 || ''], ['2', LEDS.p2 || ''], ['3', LEDS.p3 || '']]);
  drawCloudShadows(g); drawAuroraFloor(g);
  // golden hour and blue hour colour
  if (SKYC.tintA > 0.005) { g.save(); g.globalCompositeOperation = 'multiply'; g.fillStyle = SKYC.tint; g.globalAlpha = SKYC.tintA * 1.6; g.fillRect(v.vx, v.vy, v.vw, v.vh); g.restore(); }
  // night: inset floor lights along the cross, bollards, lit new tiles, hall windows
  if (NIGHT > 0) {
    for (const [i, j] of FLOOR_LIGHTS) glowAt(i, j, 0, 0.55, 0.8 * NIGHT);
    for (const [i, j] of BOLLARDS) glowAt(i, j, 0.7, 0.7, 0.8 * NIGHT);
    for (const sl of SL) if (waitsOn(sl)) glowAt(sl.ti + 0.4, sl.tj + 0.4, 0, 0.9, 0.7 * NIGHT);
    for (const [i, j] of [[HB, -3.55], [HB, -2.55], [-3.55, HB], [-2.55, HB]]) glowAt(i, j, 0.9, 1.0, 0.5 * NIGHT);
    g.globalAlpha = 1;
  }
  drawAir(g, v);
  rootGround(v);
  placeTags();
}
// ================= weather overlay (design 7.3, performance 1 to 5) =================
// A second canvas above the scene at DPR 1, the size of the view: rain, sleet and snow as pattern fills, 24 splash
// rings, eave drips, storm flashes and heat shimmer. The scene canvas does not redraw for weather. The textures are
// made once; the ring pool is fixed. It runs only while it has something to show and the tab is visible.
const wxc = byId('wx'), wg = wxc.getContext('2d');
const REDUCED = matchMedia('(prefers-reduced-motion: reduce)').matches || q.has('reduced');
const COARSE = matchMedia('(pointer: coarse)').matches;
const WX_FPS = COARSE ? 12 : 20;
function texture(draw) { const c = document.createElement('canvas'); c.width = c.height = 256; draw(c.getContext('2d')); return c; }
let seed2 = 3; const rnd2 = () => (seed2 = (seed2 * 16807) % 2147483647) / 2147483647;
const RAIN_TEX = [0, 1].map(layer => texture(x => { x.strokeStyle = '#fff'; x.lineCap = 'round';
  for (let k = 0; k < (layer ? 26 : 44); k++) { const px = rnd2() * 256, py = rnd2() * 256, l = layer ? 18 + rnd2() * 8 : 10 + rnd2() * 6; x.lineWidth = layer ? 1.4 : 0.9; x.beginPath(); x.moveTo(px, py); x.lineTo(px, py + l); x.stroke(); } }));
const SNOW_TEX = [0, 1].map(layer => texture(x => { x.fillStyle = '#fff';
  for (let k = 0; k < (layer ? 22 : 40); k++) { x.beginPath(); x.arc(rnd2() * 256, rnd2() * 256, layer ? 1.8 + rnd2() * 1.2 : 0.9 + rnd2() * 0.8, 0, TAU); x.fill(); } }));
const RAIN_PAT = RAIN_TEX.map(t => wg.createPattern(t, 'repeat')), SNOW_PAT = SNOW_TEX.map(t => wg.createPattern(t, 'repeat'));
const RINGS = Array.from({ length: 24 }, () => ({ i: 0, j: 0, z: 0, t0: -9 })); // a fixed pool, reused
const DRIPS = [[HB + 0.12, -3.6], [HB + 0.12, -2.4], [HB + 0.12, -1.3], [-3.6, HB + 0.12], [-2.4, HB + 0.12], [-1.3, HB + 0.12]].map(([i, j]) => ({ i, j, t0: -9, next: 0 }));
let wxRun = false, wxLast = 0, rainEndAt = 0, flashAt = 0, flashT0 = -9, bolt = null;
const W2S = (i, j, z) => { const [x, y] = P(i, j, z); return [x * Z + padX - OX0, y * Z + padY - OY0]; };
function wxSize() { if (wxc.width !== VW || wxc.height !== VH) { wxc.width = VW; wxc.height = VH; wxc.style.width = VW + 'px'; wxc.style.height = VH + 'px'; } }
function shimmerOn() { return !REDUCED && WX.t != null && WX.t >= 32 && (WX.cond === 'clear' || WX.cond === 'partly') && !!SUN && (WX.L == null || WX.L > 600); }
function wxNeeded() {
  const c = WX.cond;
  if (c === 'rain' || c === 'storm' || c === 'sleet') rainEndAt = NOW + 10 * 60000; // drips run 10 min after the rain
  return PRECIP.has(c) || NOW < rainEndAt || shimmerOn();
}
function wxOverlayKick() {
  if (!VW) return;
  wxSize();
  if (REDUCED) { wxFrame(performance.now(), true); return; } // one still frame, no flashes, no drift
  if (!wxRun && wxNeeded() && !document.hidden) { wxRun = true; requestAnimationFrame(wxLoop); }
  if (!wxNeeded()) wg.clearRect(0, 0, wxc.width, wxc.height);
}
document.addEventListener('visibilitychange', () => { if (!document.hidden) wxOverlayKick(); });
function wxLoop(now) {
  if (document.hidden || OFF || !wxNeeded()) { wxRun = false; wg.clearRect(0, 0, wxc.width, wxc.height); return; }
  requestAnimationFrame(wxLoop);
  const fps = PRECIP.has(WX.cond) || NOW < rainEndAt ? WX_FPS : 10;
  if (now - wxLast < 1000 / fps - 1) return;
  wxLast = now; wxFrame(now, false);
}
function wxFrame(now, still) {
  wxSize(); STATS.wxFrames = (STATS.wxFrames || 0) + 1;
  const c = WX.cond, t = now / 1000, W_ = wxc.width, H_ = wxc.height;
  wg.setTransform(1, 0, 0, 1, 0, 0); wg.clearRect(0, 0, W_, H_);
  const night = NIGHT > 0.4, slant = Math.min(25, WX.wind * 2.5) * RAD;
  const rainy = c === 'rain' || c === 'storm' || c === 'sleet', snowy = c === 'snow' || c === 'sleet';
  if (rainy) { // two streak layers; storm at full density
    const dens = c === 'storm' ? 1 : c === 'sleet' ? 0.6 : 0.8, a = (night ? 0.18 : 0.28) * dens;
    wg.save(); if (night) wg.filter = 'none';
    for (const [k, sp] of [[0, 420], [1, 700]]) {
      const oy = still ? 0 : (t * sp) % 256, ox = still ? 0 : (t * sp * Math.tan(slant)) % 256;
      wg.setTransform(1, 0, -Math.tan(slant), 1, ox, oy); wg.globalAlpha = a * (k ? 1 : 0.8);
      wg.fillStyle = RAIN_PAT[k]; wg.fillRect(-ox - 300, -oy - 256, W_ + 600, H_ + 512);
    }
    wg.restore();
  }
  if (snowy) { // flakes: slow, with sideways drift
    const a = c === 'sleet' ? 0.4 : 0.85, drift = clamp(WX.wind * 0.07, 0.03, 0.6) * 40;
    for (const [k, sp] of [[0, 28], [1, 46]]) {
      const oy = still ? 0 : (t * sp) % 256, ox = still ? 0 : (t * drift + Math.sin(t * 0.7 + k) * 8) % 256;
      wg.setTransform(1, 0, 0, 1, ox, oy); wg.globalAlpha = a * (k ? 1 : 0.7);
      wg.fillStyle = SNOW_PAT[k]; wg.fillRect(-ox - 256, -oy - 256, W_ + 512, H_ + 512);
    }
    wg.setTransform(1, 0, 0, 1, 0, 0);
  }
  wg.globalAlpha = 1;
  if (rainy && !still) { // splash rings on the floor and the puddles (capped at 24 in a storm, 12 in rain)
    const cap = c === 'storm' ? 24 : 12;
    wg.strokeStyle = night ? 'rgba(207,216,255,.35)' : 'rgba(255,255,255,.5)'; wg.lineWidth = 1;
    for (let k = 0; k < cap; k++) {
      const r = RINGS[k], age = t - r.t0;
      if (age > 0.5) { // respawn: on the floor, or in a puddle when wet
        if (k % 5 === 1 && !(WX.t != null && WX.t <= -2)) { r.i = 7 + (rnd2() - 0.5) * 3; r.j = -3.8 + (rnd2() - 0.5) * 1.8; r.z = GRASS_Z; }
        else if (WX.wet > 0.3 && k % 3 === 0) { const [pi, pj] = PUDDLES[k % PUDDLES.length]; r.i = pi + (rnd2() - 0.5) * 0.6; r.j = pj + (rnd2() - 0.5) * 0.4; r.z = pi > PLAZA.i0 && pj > PLAZA.j0 ? 0.4 : 0; }
        else { r.i = rnd2() * FI; r.j = rnd2() * FJ; r.z = 0; }
        r.t0 = t + rnd2() * 0.3; continue;
      }
      if (age < 0) continue;
      const [x, y] = W2S(r.i, r.j, r.z); if (x < -10 || y < -10 || x > W_ + 10 || y > H_ + 10) continue;
      const rr = (2 + age * 14) * Math.max(0.6, Z);
      wg.globalAlpha = 1 - age / 0.5; wg.beginPath(); wg.ellipse(x, y, rr, rr * 0.45, 0, 0, TAU); wg.stroke();
    }
    wg.globalAlpha = 1;
  }
  if (!still && (rainy || NOW < rainEndAt)) { // drips from the hall eaves
    wg.fillStyle = night ? 'rgba(207,216,255,.7)' : 'rgba(255,255,255,.85)';
    for (const d of DRIPS) {
      if (t > d.next) { d.t0 = t; d.next = t + 1 + rnd2(); }
      const age = t - d.t0; if (age > 0.6) continue;
      const [x, y] = W2S(d.i, d.j, HH + 0.2); wg.fillRect(x - 1, y + age * age * 160 * Z, 2, 2);
    }
  }
  if (c === 'storm' && !still) { // flashes every 8 to 25 s: white 35 % for 80 ms, then 20 % for 60 ms (1.5 x at night), and a bolt
    if (!flashAt) flashAt = t + 8 + rnd2() * 17;
    if (t > flashAt) { flashT0 = t; flashAt = t + 8 + rnd2() * 17; bolt = null; }
    const age = (t - flashT0) * 1000, k = night ? 1.5 : 1;
    if (age < 140) {
      wg.fillStyle = `rgba(255,255,255,${(age < 80 ? 0.35 : 0.2) * k})`; wg.fillRect(0, 0, W_, H_);
      const [, hy] = W2S(HA, HA, 0);
      if (hy > 30) {
        if (!bolt) { bolt = []; let x = W_ * (0.2 + rnd2() * 0.6), y = 0; while (y < hy - 20) { bolt.push([x, y]); x += (rnd2() - 0.5) * 30; y += 14 + rnd2() * 16; } }
        wg.strokeStyle = 'rgba(255,255,240,.9)'; wg.lineWidth = 2; wg.beginPath(); bolt.forEach(([x, y], n) => (n ? wg.lineTo(x, y) : wg.moveTo(x, y))); wg.stroke();
      }
    }
  }
  if (shimmerOn() && !still) { // heat shimmer: a faint 20 px strip at the horizon, rows shifted by a sine
    const [, hy] = W2S(0, 0, 0), yh = (Y_H * Z + padY - OY0);
    if (yh > 10 && yh < H_ - 10) {
      wg.globalAlpha = 0.5;
      for (let r = 0; r < 20; r += 2) { const y = Math.round(yh - 14 + r), dx = Math.sin(t * 6 + r * 0.9) * 1.2; wg.drawImage(cv, 0, y * DPR, cv.width, 2 * DPR, dx, y, W_, 2); }
      wg.globalAlpha = 1;
    }
  }
}
resize();
document.fonts && document.fonts.ready.then(() => { staticDirty = true; dirty = true; });

// ---- test hook (read-only use by the invariant check) ----
// ================= life (owner, 2026-12-12): visitors, crows, idle porters, loco effects =================
// Everything here follows data or the scene's own events; every pool has a fixed size and is reused.
const REDUCED_M = matchMedia('(prefers-reduced-motion: reduce)').matches || q.has('reduced');
// ---- 1. visitors: board.json passengers_today (requests to now.json). It grows in batches (Cloudflare analytics,
// about every 15 min) and resets at Central midnight. Each increase is spread evenly over the batch interval. ----
const VIS = { base: null, left: 0, step: 0, next: 0, lastBatchAt: 0, interval: 15 * 60000, dropped: 0, spawned: 0, boarded: 0, resets: 0 };
const VISITORS = Array.from({ length: 6 }, (_, k) => ({ k, on: false, i: 0, j: 0, ti: 0, tj: 0, state: 'free', a: 0, flip: false, colour: [COL.L, COL.A, COL.P, COL.H, COL.D, COL.X2][k] }));
const VIS_SPOT = k => [14.45 + k * 0.3, 15.0]; // every plaza figure stands at i + j >= 29.2: its head stays below the front-row porters' feet
function onPassengers(n) {
  if (n == null || isNaN(+n)) return; n = +n;
  if (VIS.base == null) { VIS.base = n; return; }               // page load: no past animation
  if (n < VIS.base) { VIS.base = n; VIS.resets++; return; }     // midnight reset: never negative visitors
  if (n === VIS.base) return;
  const d = n - VIS.base; VIS.base = n;
  if (VIS.lastBatchAt) VIS.interval = clamp(NOW - VIS.lastBatchAt, 5 * 60000, 20 * 60000);
  VIS.lastBatchAt = NOW;
  VIS.left += d; VIS.step = VIS.interval / VIS.left; VIS.next = NOW + VIS.step / 2;
}
function visitorTick(dt) {
  let due = 0;
  while (VIS.left > 0 && NOW >= VIS.next) { VIS.left--; VIS.next += VIS.step; due++; }
  for (let n = 0; n < due; n++) {
    const v = VISITORS.find(x => !x.on);
    if (!v) { VIS.dropped++; continue; } // cap: 6 drawn; extras are counted, not drawn
    const qk = VISITORS.filter(x => x.on && x.cafe).length, cafe = qk < 3 && Math.random() < 0.3; // sometimes a coffee first (at most 3 queue)
    const slot = VISITORS.filter(x => x.on && !x.cafe).length, [si, sj] = VIS_SPOT(Math.min(5, slot));
    const start = cafe ? YARD_EDGE : PLAZA_GATE;
    Object.assign(v, { on: true, i: start[0], j: start[1], si, sj, cafe, a: 0, state: 'walk', name: pickVisitorVariant(),
      path: cafe ? [YARD_GATE, COFFEE_Q(qk)] : [PLAZA_STEP, [si, sj]], then: cafe ? 'cafe' : 'wait' });
    VIS.spawned++;
  }
  const site = SH.site, boarding = site && site.state === 'out' && site.u0 > 9; // the site shuttle leaves under the plaza
  for (const v of VISITORS) {
    if (!v.on) continue;
    if (v.state === 'walk') { // along the waypoints; fade in at the start, out on a leg that leaves the scene
      const [ti, tj] = v.path[0], di = ti - v.i, dj = tj - v.j, l = Math.hypot(di, dj), s = 1.2 * dt;
      if (Math.abs(di - dj) > 1e-3) v.flip = (di - dj) < 0;
      if (l <= s) { v.i = ti; v.j = tj; v.path.shift(); } else { v.i += di / l * s; v.j += dj / l * s; }
      v.a = v.then === 'transit' && v.path.length === 1 ? Math.max(0, v.a - dt * 1.5) : Math.min(1, v.a + dt * 2);
      if (!v.path.length) {
        if (v.then === 'cafe') { v.state = 'cafe'; v.cafeT = 4 + Math.random() * 3; v.flip = false; }
        else if (v.then === 'transit') { v.state = 'transit'; v.tt = 3; v.a = 0; } // walks round to the station, out of view
        else v.state = 'wait';
      }
    } else if (v.state === 'cafe') {
      v.cafeT -= dt; if (v.cafeT <= 0) { v.cafe = false; v.state = 'walk'; v.path = [YARD_GATE, YARD_EDGE]; v.then = 'transit'; }
    } else if (v.state === 'transit') {
      v.tt -= dt; if (v.tt <= 0) { const slot = VISITORS.filter(x => x.on && x !== v && (x.state === 'wait' || x.then === 'wait')).length, [si, sj] = VIS_SPOT(Math.min(5, slot));
        Object.assign(v, { i: PLAZA_GATE[0], j: PLAZA_GATE[1], state: 'walk', path: [PLAZA_STEP, [si, sj]], then: 'wait' }); }
    } else if (v.state === 'board') {
      const l = v.j - 14.75; if (l > 0) v.j -= Math.min(l, 1.2 * dt);
      v.a -= dt * 0.8; if (v.a <= 0) { v.on = false; v.state = 'free'; VIS.boarded++; }
    }
    if (v.state === 'wait' && boarding) { v.state = 'board'; v.flip = false; }
  }
}
function drawVisitor(c, v) { // a kit variant at 0.75 scale (a mini duck with a scarf while the SVG loads)
  { const [x, y] = P(v.i, v.j, visZ(v)), hop = v.state === 'walk' || v.state === 'board' ? Math.abs(Math.sin(performance.now() / 110)) * 2 : 0;
    if (drawKit(c, v.name, x, y - hop, 0.6, v.flip, clamp(v.a, 0, 1))) return; }
  const [x, y] = P(v.i, v.j, 0.4), s = U * 0.75, f = v.flip ? -1 : 1, hop = v.state === 'walk' || v.state === 'board' ? Math.abs(Math.sin(performance.now() / 110)) * 2 : 0;
  c.save(); c.globalAlpha = clamp(v.a, 0, 1); c.translate(x, y - hop); c.scale(f, 1);
  c.fillStyle = 'rgba(0,32,91,.25)'; c.beginPath(); c.ellipse(0, hop, s * 0.32, s * 0.14, 0, 0, TAU); c.fill();
  c.fillStyle = col('#ff8a1e'); c.fillRect(-s * 0.1, -s * 0.12, s * 0.06, s * 0.12); c.fillRect(s * 0.04, -s * 0.12, s * 0.06, s * 0.12);
  c.fillStyle = col('#f7f3e8'); c.beginPath(); c.ellipse(0, -s * 0.32, s * 0.33, s * 0.24, 0, 0, TAU); c.fill();
  c.beginPath(); c.arc(s * 0.16, -s * 0.66, s * 0.17, 0, TAU); c.fill();
  c.fillStyle = col(v.colour); c.fillRect(s * 0.02, -s * 0.52, s * 0.3, s * 0.08); // the scarf
  c.fillStyle = col('#ff8a1e'); c.beginPath(); c.moveTo(s * 0.3, -s * 0.68); c.lineTo(s * 0.46, -s * 0.63); c.lineTo(s * 0.3, -s * 0.59); c.fill();
  c.fillStyle = '#111'; c.fillRect(s * 0.19, -s * 0.72, s * 0.05, s * 0.05);
  c.restore();
}
function hitVisitor(wx, wy) { for (const v of VISITORS) { if (!v.on) continue; const [x, y] = P(v.i, v.j, visZ(v)); if (Math.abs(wx - x) < U * 0.35 && wy < y + 4 && wy > y - U * 0.65) return v; } return null; }
const visitorHint = () => `<b>A visitor</b><br>Requests to now.json today: ${VIS.base ?? '–'} (board.json, from the site's analytics).<br>Each new batch is spread over about ${Math.round(VIS.interval / 60000)} min; the exact times are not in the data.<br>Visitors board the next htunteza.com shuttle.${VIS.dropped ? `<br><small>${VIS.dropped} more today were counted but not drawn (at most 6 on the plaza).</small>` : ''}`;
// ---- 2. crows on a gantry over the Yard track: board.json bots_week (log scale, 2 to 8) ----
const GANTRY_I = 8.0, GJ0 = -1.75, GJ1 = -0.3, GZ = 2.6;
const GANTRY_BACK = opsOf(() => boxW(P, GANTRY_I - 0.06, GANTRY_I + 0.06, GJ0 - 0.06, GJ0 + 0.06, GRASS_Z, GZ, '#2b3245'));
const GANTRY_FRONT = opsOf(() => { boxW(P, GANTRY_I - 0.06, GANTRY_I + 0.06, GJ1 - 0.06, GJ1 + 0.06, GRASS_Z, GZ, '#2b3245'); boxW(P, GANTRY_I - 0.08, GANTRY_I + 0.08, GJ0 - 0.15, GJ1 + 0.15, GZ, GZ + 0.12, '#2b3245');
  boxW(P, GANTRY_I + 0.08, GANTRY_I + 0.1, YM - 0.25, YM + 0.25, GZ - 0.35, GZ, '#111'); });
const CROWS = Array.from({ length: 8 }, (_, k) => ({ k, j: GJ0 + 0.1 + k * 0.17, fly: -1, ret: 0, ox: 0, oy: 0, delay: 0, flip: k % 2 === 0 }));
const crowCount = () => { const b = BOARD && +BOARD.bots_week; return b > 0 ? clamp(Math.round(2 + 2 * Math.log10(Math.max(1, b / 100))), 2, 8) : 2; };
function crowTick(dt) {
  const t = YRD.cur, under = t && (t.v || 0) > 0.1 && t.u0 < GANTRY_I + 0.5 && t.u0 + t.len > GANTRY_I - 0.5; // a moving goods train beneath
  const n = crowCount();
  for (const c of CROWS) {
    if (c.k >= n) continue;
    if (c.fly < 0 && under) { c.fly = 0; c.delay = Math.random() * 0.4; c.dir = Math.random() < 0.5 ? -1 : 1; }
    if (c.fly >= 0) {
      if (c.delay > 0) { c.delay -= dt; continue; }
      c.fly += dt;
      const up = Math.min(1, c.fly / 1.2);
      c.ox = c.dir * (Math.sin(c.fly * 1.1 + c.k) * 30 + c.fly * 6); c.oy = -up * 70 - Math.sin(c.fly * 2 + c.k) * 8;
      if (c.fly > 4 + c.k * 0.3 && !under) { c.fly = -2; c.ret = 1; c.rx = c.ox; c.ry = c.oy; } // settle back after a few seconds
    } else if (c.ret > 0) { c.ret = Math.max(0, c.ret - dt / 1.5); c.ox = c.rx * c.ret; c.oy = c.ry * c.ret; if (!c.ret) c.fly = -1; }
  }
}
const crowsActive = () => CROWS.some(c => c.fly >= 0 || c.ret > 0);
function drawCrows(c) {
  const n = crowCount(), tm = performance.now() / 1000;
  c.fillStyle = NIGHT > 0.5 ? '#05070d' : '#16181d';
  for (const cr of CROWS) {
    if (cr.k >= n) continue;
    const [x0, y0] = P(GANTRY_I, cr.j, GZ + 0.12), x = x0 + cr.ox, y = y0 + cr.oy, f = cr.flip ? -1 : 1, flying = cr.fly >= 0 && cr.delay <= 0 || cr.ret > 0;
    c.beginPath(); c.ellipse(x, y - 4, 5, 3, 0, 0, TAU); c.fill();
    c.beginPath(); c.arc(x + 4 * f, y - 7, 2.2, 0, TAU); c.fill();
    c.beginPath(); c.moveTo(x - 4 * f, y - 4); c.lineTo(x - 9 * f, y - 2); c.lineTo(x - 4 * f, y - 2); c.fill();
    if (flying) { const w = Math.sin(tm * 14 + cr.k) * 6; c.beginPath(); c.moveTo(x - 2, y - 5); c.lineTo(x - 7, y - 5 - w); c.lineTo(x + 1, y - 4); c.moveTo(x + 2, y - 5); c.lineTo(x + 7, y - 5 - w); c.lineTo(x - 1, y - 4); c.fill(); }
  }
}
function hitCrows(wx, wy) { const [x0, y0] = P(GANTRY_I, GJ0, GZ), [x1, y1] = P(GANTRY_I, GJ1, GZ); return wx > Math.min(x0, x1) - 14 && wx < Math.max(x0, x1) + 14 && wy > Math.min(y0, y1) - 30 && wy < Math.max(y0, y1) + 10; }
const crowHint = () => `<b>Crows</b> · bots this week: ${BOARD && BOARD.bots_week != null ? Number(BOARD.bots_week).toLocaleString('en') : '–'}<br>${crowCount()} crows on a log scale (100 a week: 2 crows, 10,000: 6, 100,000: 8). They fly off when a goods train passes under the gantry.`;
// ---- 3. the idle platform crew: a small gesture every 30 to 60 s each (hop, turn, look at the departure board) ----
const GESTURES = ['hop', 'turn', 'look'];
function gestureTick(now) {
  if (REDUCED_M) return;
  for (const d of ducks) {
    if (!d.crew || d.task || d.path.length) { d.g = null; continue; }
    if (!d.gNext) d.gNext = now + 5000 + Math.random() * 55000;
    if (d.g && now - d.g0 > d.gLen) { d.g = null; dirty = true; }
    if (!d.g && now >= d.gNext) {
      d.g = GESTURES[(Math.random() * 3) | 0]; d.g0 = now; d.gLen = d.g === 'hop' ? 700 : 400; d.gNext = now + 30000 + Math.random() * 30000;
      if (d.g === 'turn') d.flip = !d.flip;
      if (d.g === 'look') { const b = BOARDS[2], di = b.f - d.i, dj = (b.c0 + b.c1) / 2 - d.j; d.flip = (di - dj) < 0; }
    }
  }
}
const gesturesActive = () => ducks.some(d => d.g === 'hop');
function gestureTransform(c, d, now) {
  if (!d.g || d.walk) return;
  const p = (now - d.g0) / d.gLen;
  if (d.g === 'hop') c.translate(0, -Math.abs(Math.sin(p * TAU)) * 4 / Math.max(0.5, Z));
}
// ---- 4. locos: an exhaust puff when a train starts, headlights at night, brake sparks at stops in rain ----
const PUFFS = Array.from({ length: 24 }, () => ({ t0: -9, x: 0, y: 0, band: 1 })), SPARKS = Array.from({ length: 40 }, () => ({ t0: -9, x: 0, y: 0, vx: 0, vy: 0, band: 1 }));
let puffHead = 0, sparkHead = 0;
function leadEnd(t) { // the leading end along the axis and the travel direction
  const fwd = (t.cfg.fwd || ['out']).includes(t.state); // an empty Yard train backs out
  return fwd ? [t.u0 + t.len, 1] : [t.u0, -1];
}
const trainPt = (t, along, dz, side = 0) => (t.axis === 'i' ? P(along, t.c + side, t.z + dz) : P(t.c + side, along, t.z + dz));
function locoTick(dt) {
  const tn = performance.now() / 1000, wet = WX.cond === 'rain' || WX.cond === 'storm' || WX.cond === 'sleet';
  for (const t of trains) {
    const v = t.v || 0, pv = t._pv || 0, band = t.cfg.band;
    const startsNow = !t._moving && v > 0.01; t._moving = v > 0.01;
    if (startsNow && trainVisible(t)) { // starts moving: a puff of 3 particles over the cab
      const [lead, dir] = leadEnd(t), along = t.cfg.puff != null ? t.u0 + t.cfg.puff : lead - dir * 0.8; // over the loco
      for (let k = 0; k < 3; k++) { const p = PUFFS[puffHead]; puffHead = (puffHead + 1) % PUFFS.length; const [x, y] = trainPt(t, along, 1.45); Object.assign(p, { t0: tn + k * 0.18, x: x + (k - 1) * 4, y, band }); } STATS.puffs = (STATS.puffs || 0) + 1;
    }
    if (wet && v > 0.15 && v < pv - 1e-4 && ['in', 'back', 'toDeck', 'fetch'].includes(t.state) && trainVisible(t)) { // braking to a stop
      t._sp = (t._sp || 0) + dt;
      if (t._sp > 0.07) { t._sp = 0; const [lead, dir] = leadEnd(t);
        for (const along of [lead - dir * 0.6, t.u0 + (dir > 0 ? 0.6 : t.len - 0.6)]) { const s = SPARKS[sparkHead]; sparkHead = (sparkHead + 1) % SPARKS.length; const [x, y] = trainPt(t, along, 0.08, 0.48); Object.assign(s, { t0: tn, x, y, vx: (Math.random() - 0.5) * 40, vy: -20 - Math.random() * 30, band }); STATS.sparks = (STATS.sparks || 0) + 1; } }
    }
    t._pv = v;
  }
}
const particlesActive = () => { const tn = performance.now() / 1000; return PUFFS.some(p => tn - p.t0 < 1.8 && tn >= p.t0) || SPARKS.some(s => tn - s.t0 < 0.4); };
function drawParticles(c, band) {
  const tn = performance.now() / 1000;
  for (const p of PUFFS) { const a = tn - p.t0; if (p.band !== band || a < 0 || a > 1.8) continue;
    c.fillStyle = NIGHT > 0.5 ? `rgba(90,96,112,${(0.45 * (1 - a / 1.8)).toFixed(3)})` : `rgba(210,210,214,${(0.55 * (1 - a / 1.8)).toFixed(3)})`;
    c.beginPath(); c.arc(p.x + a * 8, p.y - a * 22, 4 + a * 9, 0, TAU); c.fill(); }
  for (const s of SPARKS) { const a = tn - s.t0; if (s.band !== band || a < 0 || a > 0.4) continue;
    c.fillStyle = `rgba(255,${180 + ((a * 200) | 0)},80,${(1 - a / 0.4).toFixed(3)})`; c.fillRect(s.x + s.vx * a - 1, s.y + s.vy * a + 160 * a * a - 1, 3, 3); }
}
function drawHeadlight(c, t) { // at night: a soft beam on the track ahead of the leading cab, and a lamp glow
  if (NIGHT < 0.3 || ['stabled', 'wait'].includes(t.state) || !trainVisible(t)) return;
  const [lead, dir] = leadEnd(t);
  if (lead < t.cfg.lo + 0.3) return; // still inside the hall
  const a = 0.3 * NIGHT, q4 = [[lead, -0.3], [lead + dir * 3.2, -0.8], [lead + dir * 3.2, 0.8], [lead, 0.3]].map(([u, s]) => trainPt(t, u, 0.02, s));
  const [bx0, by0] = trainPt(t, lead, 0.02), [bx1, by1] = trainPt(t, lead + dir * 3.2, 0.02), bg = c.createLinearGradient(bx0, by0, bx1, by1);
  bg.addColorStop(0, `rgba(255,236,170,${a.toFixed(3)})`); bg.addColorStop(1, 'rgba(255,236,170,0)'); c.fillStyle = bg; c.beginPath(); q4.forEach(([x, y], k) => (k ? c.lineTo(x, y) : c.moveTo(x, y))); c.fill();
  const [x, y] = trainPt(t, lead, 0.6); c.globalAlpha = NIGHT; c.drawImage(glow, x - U * 0.5, y - U * 0.3, U, U * 0.6); c.globalAlpha = 1;
}
// ---- kit variants for visitors and staff (owner, 2026-12-12): loaded and rasterised lazily, one raster per
// variant at the current zoom (at most 200 px; the mirror is drawn with a flip), evicted after 60 s unused ----
const VARIANTS = new Map(); // name -> { img, ras, rz, used }
function variant(name) {
  let v = VARIANTS.get(name);
  if (!v) { v = { img: new Image(), ras: null, rz: 0, used: 0 }; v.img.onload = () => { dirty = true; }; duckSet(v.img, name); VARIANTS.set(name, v); }
  v.used = performance.now();
  if (!v.img.complete || !v.img.naturalWidth) return null;
  const key = Z * DPR;
  if (!v.ras || v.rz !== key) {
    const px = Math.min(200, Math.max(8, Math.round(1.9 * U * Z * DPR))), h = Math.round(px * v.img.naturalHeight / v.img.naturalWidth);
    const c = v.ras && v.ras.width === px ? v.ras : document.createElement('canvas'); c.width = px; c.height = h;
    const x = c.getContext('2d'); x.clearRect(0, 0, px, h); x.drawImage(v.img, 0, 0, px, h);
    if (NIGHT) { x.globalCompositeOperation = 'source-atop'; x.fillStyle = `rgba(13,26,68,${(0.25 * NIGHT).toFixed(2)})`; x.fillRect(0, 0, px, h); x.globalCompositeOperation = 'source-over'; }
    v.ras = c; v.rz = key;
  }
  return v.ras;
}
setInterval(() => { const tn = performance.now(); for (const [k, v] of VARIANTS) if (tn - v.used > 60000) { v.img.src = ''; VARIANTS.delete(k); } }, 20000);
function drawKit(c, name, x, y, scale, flip, alpha = 1, tf) { // a kit duck at world (x, y) feet; returns false while loading
  const r = variant(name); if (!r) return false;
  const w = 1.9 * U * scale, h = w * r.height / r.width;
  c.save(); c.globalAlpha = alpha; c.translate(x, y); if (tf) tf(c); if (flip) c.scale(-1, 1);
  c.fillStyle = 'rgba(0,32,91,.25)'; c.beginPath(); c.ellipse(0, U * 0.02, U * 0.42 * scale, U * 0.2 * scale, 0, 0, TAU); c.fill();
  c.drawImage(r, -w / 2, -h * 0.89, w, h); c.restore(); return true;
}
// visitors: neutral variants, plus some matched to the real weather (no national or local variants)
const NEUTRAL = ['suitcase', 'headphones', 'laptop', 'book', 'photographer', 'train-spotter', 'researcher', 'writer', 'vinyl'];
function weatherVariants() {
  const c = WX.cond, t = WX.t, out = [];
  if (c === 'rain' || c === 'storm' || c === 'sleet') out.push('rain');
  if (c === 'snow') out.push('snow', 'beanie', 'scarf');
  if (t != null && t <= 5) out.push('cold', 'scarf', 'beanie');
  if (t != null && t >= 32 && (c === 'clear' || c === 'partly') && SUN) out.push('heat', 'sunglasses');
  if (WX.wind >= 8) out.push('windy');
  return out;
}
function pickVisitorVariant() { const w = weatherVariants(); return w.length && Math.random() < 0.5 ? w[(Math.random() * w.length) | 0] : NEUTRAL[(Math.random() * NEUTRAL.length) | 0]; }
// staff on the plaza and the floor (fixed set)
// ---- the coffee truck (owner, 2026-12-12): on the Yard side, between the windsock and the pond; hatch toward the
// Yard track. Drawn in band 1 before the trains, so the Yard train, the gantry and the pool queue stay in front ----
const TRUCK = { i0: 2.7, i1: 4.5, j0: -3.4, j1: -2.6, z: GRASS_Z };
const T_POST = [5.55, -2.25], T_BOARD = [2.3, -2.35];
const TRUCK_BODY = opsOf(() => { const { i0, i1, j0, j1, z } = TRUCK, CREAM = '#efe6cf';
  for (const wi of [i0 + 0.35, i1 - 0.15]) boxW(P, wi - 0.18, wi + 0.18, j1 - 0.02, j1 + 0.04, z + 0.02, z + 0.36, '#1b1d22');
  boxW(P, i0, i1 + 0.55, j0, j1, z + 0.3, z + 0.42, '#2b2b2b');
  boxW(P, i0, i1, j0, j1, z + 0.42, z + 2.0, CREAM); boxW(P, i0 + 0.05, i1 - 0.05, j0 + 0.05, j1 - 0.05, z + 2.0, z + 2.1, shade(CREAM, 1.04));
  boxW(P, i0, i1, j1, j1 + 0.01, z + 0.6, z + 0.72, NAVY); boxW(P, i1, i1 + 0.01, j0, j1, z + 0.6, z + 0.72, NAVY);
  boxW(P, i1, i1 + 0.5, j0 + 0.05, j1 - 0.05, z + 0.42, z + 1.45, CREAM); boxW(P, i1 + 0.05, i1 + 0.45, j0 + 0.1, j1 - 0.1, z + 1.45, z + 1.5, shade(CREAM, 1.04));
  poly(P, [[i1 + 0.51, j0 + 0.12, z + 1.0], [i1 + 0.51, j1 - 0.12, z + 1.0], [i1 + 0.51, j1 - 0.12, z + 1.35], [i1 + 0.51, j0 + 0.12, z + 1.35]], '#1d2a44');
  boxW(P, i1 + 0.5, i1 + 0.52, j0 + 0.12, j0 + 0.25, z + 0.55, z + 0.65, '#ffffff'); boxW(P, i1 + 0.5, i1 + 0.52, j1 - 0.25, j1 - 0.12, z + 0.55, z + 0.65, '#ffffff');
  poly(P, [[i0 + 0.3, j1 + 0.011, z + 0.95], [i1 - 0.4, j1 + 0.011, z + 0.95], [i1 - 0.4, j1 + 0.011, z + 1.6], [i0 + 0.3, j1 + 0.011, z + 1.6]], '#3a2a1a');
  boxW(P, i0 + 0.2, i1 - 0.2, j0 + 0.35, j0 + 0.45, z + 2.1, z + 2.4, NAVY); textW(P, 'COFFEE', (i0 + i1) / 2, j0 + 0.46, z + 2.17, 'j', U * 0.17, '#ffffff', 'center');
  const cu = i0 + 0.95; boxW(P, cu, cu + 0.4, j0 + 0.15, j0 + 0.45, z + 2.4, z + 2.85, '#ffffff'); boxW(P, cu, cu + 0.4, j0 + 0.15, j0 + 0.45, z + 2.55, z + 2.65, '#BA0C2F'); boxW(P, cu + 0.4, cu + 0.5, j0 + 0.25, j0 + 0.35, z + 2.5, z + 2.75, '#ffffff');
  const [bi, bj] = T_BOARD; boxW(P, bi - 0.03, bi + 0.03, bj - 0.25, bj + 0.25, z, z + 0.75, '#6b4a2b'); poly(P, [[bi + 0.04, bj - 0.22, z + 0.15], [bi + 0.04, bj + 0.22, z + 0.15], [bi + 0.04, bj + 0.22, z + 0.7], [bi + 0.04, bj - 0.22, z + 0.7]], '#22302a');
  for (let k = 0; k < 3; k++) poly(P, [[bi + 0.05, bj - 0.15, z + 0.55 - k * 0.12], [bi + 0.05, bj + 0.15 - k * 0.05, z + 0.55 - k * 0.12], [bi + 0.05, bj + 0.15 - k * 0.05, z + 0.57 - k * 0.12], [bi + 0.05, bj - 0.15, z + 0.57 - k * 0.12]], '#e8e4d8');
  boxW(P, T_POST[0] - 0.035, T_POST[0] + 0.035, T_POST[1] - 0.035, T_POST[1] + 0.035, z, z + 1.7, '#2b3245');
});
const TRUCK_FRONT = opsOf(() => { const { i0, i1, j1, z } = TRUCK;
  boxW(P, i0 + 0.3, i1 - 0.4, j1, j1 + 0.18, z + 0.9, z + 0.96, '#8a5a2b');
  const n = 6, a0 = i0 + 0.25, a1 = i1 - 0.35;
  for (let k = 0; k < n; k++) { const u0 = a0 + (a1 - a0) * k / n, u1 = a0 + (a1 - a0) * (k + 1) / n; poly(P, [[u0, j1, z + 1.68], [u1, j1, z + 1.68], [u1, j1 + 0.5, z + 1.5], [u0, j1 + 0.5, z + 1.5]], k % 2 ? '#ffffff' : '#BA0C2F'); }
  boxW(P, a0, a0 + 0.03, j1 + 0.47, j1 + 0.5, z + 0.95, z + 1.5, '#2b3245'); boxW(P, a1 - 0.03, a1, j1 + 0.47, j1 + 0.5, z + 0.95, z + 1.5, '#2b3245');
});
const BULBS = Array.from({ length: 6 }, (_, k) => { const f = (k + 0.5) / 6, a = [TRUCK.i1, TRUCK.j1, TRUCK.z + 2.0], b = [T_POST[0], T_POST[1], TRUCK.z + 1.7];
  return [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f - 0.25 * Math.sin(f * PI)]; });
const STEAM = Array.from({ length: 6 }, () => ({ t0: -9, x: 0, y: 0 })); let steamHead = 0, steamNext = 0;
function truckTick() {
  const tn = performance.now() / 1000;
  if (!REDUCED_M && tn > steamNext) { steamNext = tn + 3 + Math.random() * 3; for (let k = 0; k < 2; k++) { const s_ = STEAM[steamHead]; steamHead = (steamHead + 1) % STEAM.length; const [x, y] = P(TRUCK.i0 + 0.6 + k * 0.25, TRUCK.j1 + 0.05, TRUCK.z + 1.55); Object.assign(s_, { t0: tn + k * 0.4, x, y }); } }
}
const steamActive = () => { const tn = performance.now() / 1000; return STEAM.some(s_ => tn >= s_.t0 && tn - s_.t0 < 2.2); };
function drawTruck(c) {
  drawOps(c, TRUCK_BODY);
  const { i0, i1, j1, z } = TRUCK, hp = [[i0 + 0.3, j1, z + 0.95], [i1 - 0.4, j1, z + 0.95], [i1 - 0.4, j1, z + 1.6], [i0 + 0.3, j1, z + 1.6]].map(p => P(...p));
  c.save(); c.beginPath(); hp.forEach(([x, y], k) => (k ? c.lineTo(x, y) : c.moveTo(x, y))); c.clip();
  const [dx, dy] = P(i0 + 0.85, j1 - 0.15, z + 0.75); drawKit(c, 'coffee', dx, dy, 0.6, true); c.restore();
  drawOps(c, TRUCK_FRONT);
  const [px, py] = P(T_POST[0], T_POST[1], TRUCK.z + 1.7), [tx, ty] = P(TRUCK.i1, TRUCK.j1, TRUCK.z + 2.0);
  c.strokeStyle = '#2b3245'; c.lineWidth = 1; c.beginPath(); c.moveTo(tx, ty); BULBS.forEach(b => { const [x, y] = P(...b); c.lineTo(x, y); }); c.lineTo(px, py); c.stroke();
  for (const b of BULBS) { const [x, y] = P(...b); c.fillStyle = NIGHT > 0.3 ? '#ffe08a' : '#f4f1e8'; c.beginPath(); c.arc(x, y + 2, 2.2, 0, TAU); c.fill(); if (NIGHT > 0.3) { c.globalAlpha = 0.7 * NIGHT; c.drawImage(glow, x - 9, y - 5, 18, 14); c.globalAlpha = 1; } }
  const tn = performance.now() / 1000;
  for (const s_ of STEAM) { const a = tn - s_.t0; if (a < 0 || a > 2.2) continue; c.fillStyle = `rgba(245,245,245,${(0.45 * (1 - a / 2.2)).toFixed(3)})`; c.beginPath(); c.arc(s_.x + Math.sin(a * 2) * 4, s_.y - a * 18, 3 + a * 5, 0, TAU); c.fill(); }
}
function hitTruck(wx, wy) { const [x0, y0] = P(TRUCK.i0, TRUCK.j1, TRUCK.z), [x1, y1] = P(TRUCK.i1 + 0.5, TRUCK.j0, TRUCK.z + 2.9); return wx > Math.min(x0, x1) - 6 && wx < Math.max(x0, x1) + 6 && wy > y1 - 10 && wy < y0 + 10; }
const COFFEE_Q = k => [3.1 + k * 0.45, -1.95];
const YARD_GATE = [9.8, -2.0], YARD_EDGE = [11.6, -6.0], PLAZA_GATE = [19.8, 16.9], PLAZA_STEP = [16.75, 16.4];
const visZ = v => GRASS_Z + (0.4 - GRASS_Z) * clamp((16.9 - v.i) / 0.3, 0, 1) * (v.j > 14.2 && v.j < 17.3 ? 1 : 0); // the step up onto the plaza
// ---- domed portals where the reader lines go underground (owner, 2026-12-12): half-barrel hoods of stone with a
// navy rim over the cutting, drawn over the shuttles so a shuttle disappears under them ----
const PORTALS = opsOf(() => { const STONE = '#b3aa98', COURSE = '#968d7c', RIM = NAVY;
  const barrel = (axis, cAcross, u0, u1, zc, R) => {
    const W = axis === 'i' ? (u, a, z) => [u, cAcross + a, z] : (u, a, z) => [cAcross + a, u, z], N = 14;
    const bands = [[u0, u0 + 0.28, RIM]]; // the navy rim at the open end, then stone with darker courses
    for (let u = u0 + 0.28; u < u1; u += 0.32) { bands.push([u, Math.min(u1, u + 0.28), STONE]); if (u + 0.32 < u1) bands.push([u + 0.28, u + 0.32, COURSE]); }
    for (const [a0, a1, colr] of bands) for (let k = 0; k < N; k++) {
      const t0 = k / N * PI, t1 = (k + 1) / N * PI, tm = (t0 + t1) / 2, n = axis === 'i' ? [0, Math.cos(tm), Math.sin(tm)] : [Math.cos(tm), 0, Math.sin(tm)];
      if (n[0] + n[1] + n[2] <= 0) continue;
      poly(P, [W(a0, R * Math.cos(t0), zc + R * Math.sin(t0)), W(a1, R * Math.cos(t0), zc + R * Math.sin(t0)), W(a1, R * Math.cos(t1), zc + R * Math.sin(t1)), W(a0, R * Math.cos(t1), zc + R * Math.sin(t1))], shade(colr, litK(n)));
    }
  };
  barrel('i', GI_J, 11.8, PLAZA.i0 + 0.05, CUT_Z + 0.02, 1.45);
  barrel('j', SITE_I, 12.6, PLAZA.j0 + 0.05, CUT_Z + 0.02, 1.45);
  for (const b of BOARDS.slice(3)) b.plane === 'i' ? boxW(P, b.f - 0.08, b.f, b.c0, b.c1, b.z0, b.z1, NAVY) : boxW(P, b.c0, b.c1, b.f - 0.08, b.f, b.z0, b.z1, NAVY); // the sign plates
});
const STAFF = {
  master: { i: 13.95, j: 16.0, name: 'on-time', flip: false },
  inspector: { i: 14.2, j: 15.05, name: 'ticket-inspector', flip: true },
  dispatcher: { i: 13.8, j: 15.5, name: 'signal-stop', flip: false },
};
let goUntil = 0;
function masterState() { // from the real board: late lines, maintenance or a closed line, the fib shed
  const L = (BOARD && BOARD.lines) || [], late = L.filter(l => l.state === 'late').map(l => l.id), maint = L.filter(l => l.state === 'maintenance' || l.state === 'closed').map(l => l.id);
  const fibClosed = BOARD && BOARD.fib && BOARD.fib !== 'open';
  if (late.length) return { name: 'delayed', why: `Late: ${late.map(x => NAME[x] || x).join(', ')}` };
  if (maint.length || fibClosed) return { name: 'maintenance', why: [maint.length ? `Maintenance: ${maint.map(x => NAME[x] || x).join(', ')}` : '', fibClosed ? 'The fib shed is closed' : ''].filter(Boolean).join('. ') };
  return { name: BOARD ? 'on-time' : 'station-master', why: BOARD ? 'Every line is on time.' : 'Waiting for board.json.' };
}
function staffTick() {
  STAFF.master.name = masterState().name;
  for (const gi of SH.two) { // the dispatcher: stop while a reader shuttle boards, go for a few seconds as one leaves
    if (gi.state === 'out' && gi._wasDwell) { goUntil = NOW + 4000; gi._wasDwell = false; }
    if (gi.state === 'dwell') gi._wasDwell = true;
  }
  STAFF.dispatcher.name = NOW < goUntil ? 'signal-go' : 'signal-stop';
}
const staffHint = k => k === 'master' ? `<b>Station master</b><br>${masterState().why}<br><small>From the line states in board.json.</small>`
  : k === 'inspector' ? '<b>Ticket inspector</b><br>Stands at the gate to the htunteza.com shuttle. Visitors board there.'
  : k === 'dispatcher' ? `<b>Dispatcher</b><br>${STAFF.dispatcher.name === 'signal-go' ? 'Signals go: a reader shuttle departs.' : 'Signals stop while a Glance or ink shuttle boards.'}`
  : k === 'truck' ? '<b>Coffee truck</b><br>Some visitors get a coffee before they board.' : '<b>Janitor</b><br>Sweeps the walkways when no porter uses them, and steps aside when one comes.';
// the janitor: sweeps a walkway while no porter walks there; steps aside when one comes
const JANITOR = { i: 6, j: 2.6, home: [6, 2.6], dir: 1, mode: 'sweep', clearT: 0, aisle: 'C', next: 0 };
function janitorTick(dt) {
  if (REDUCED_M) return;
  const J = JANITOR, onAisle = d => (J.aisle === 'C' ? d.lane === 'Cc' || d.lane === 'Cr' : d.lane === 'Yc' || d.lane === 'Yr') && d.walk && Math.hypot(d.i - J.i, d.j - J.j) < 3.5;
  const busy = ducks.some(onAisle);
  if (busy) { J.clearT = 0; if (J.mode === 'sweep') { J.mode = 'aside'; J.tgt = J.aisle === 'C' ? [J.i, 3.55] : [3.55, J.j]; } }
  else if (J.mode !== 'sweep') { J.clearT += dt; if (J.clearT > 3) J.mode = 'back'; }
  let tgt;
  if (J.mode === 'aside') tgt = J.tgt;
  else if (J.mode === 'back') tgt = J.aisle === 'C' ? [J.i, 2.6] : [2.6, J.j];
  else { // sweep slowly back and forth along the aisle centre, outside the crossroads box
    const lo = 4.2, hi = J.aisle === 'C' ? 10.6 : 11.4, a = J.aisle === 'C' ? J.i : J.j;
    if (a >= hi) J.dir = -1; if (a <= lo) J.dir = 1;
    tgt = J.aisle === 'C' ? [J.i + J.dir, 2.6] : [2.6, J.j + J.dir];
  }
  const di = tgt[0] - J.i, dj = tgt[1] - J.j, l = Math.hypot(di, dj), s = (J.mode === 'sweep' ? 0.25 : 1.0) * dt;
  if (l > 1e-3) { if (Math.abs(di - dj) > 1e-3) J.flip = (di - dj) < 0; if (l <= s) { J.i = tgt[0]; J.j = tgt[1]; if (J.mode === 'back') J.mode = 'sweep'; } else { J.i += di / l * s; J.j += dj / l * s; } }
}
const janitorMoving = () => !REDUCED_M;
function hitStaff(wx, wy) {
  for (const [k, s_] of Object.entries(STAFF)) { const [x, y] = P(s_.i, s_.j, 0.4); if (Math.abs(wx - x) < U * 0.35 && wy < y + 4 && wy > y - U * 1.4) return k; }
  const [x, y] = P(JANITOR.i, JANITOR.j, 0); if (Math.abs(wx - x) < U * 0.35 && wy < y + 4 && wy > y - U * 1.4) return 'janitor';
  if (hitTruck(wx, wy)) return 'truck';
  return null;
}

// ---- departure board (owner, 2026-12-12): an HTML panel bottom-right, partner of the weather box. Minute
// granularity, so a row changes (and flips for 150 ms) only when its value changes ----
const depEl = byId('dep');
function depRows() {
  // the platform rows and the next line train come from the rules of both pages (NB), so the hall shows the same answers;
  // the plates in the scene show the shuttle that stands there (Boarding now)
  if (OFF) { const o = ['offline', Infinity]; return { dep1: o, dep2: o, dep3: o, depA: o }; } // Camera lost: no departures
  const [r1, r2, r3] = ['p1', 'p2', 'p3'].map(nextDue);
  let rA = ['no train due', Infinity], nameA = 'Next arrival';
  if (BOARD) {
    const nx = NB.nextLine(BOARD, NOW);
    if (nx) rA = [`${NAME[nx.l.id] || nx.l.id} ${relIn(nx.t - NOW)}`, nx.t - NOW];
    const y = (BOARD.lines || []).find(l => l.id === 'Y'), yt = y && Date.parse(y.next_run);
    if (yt > NOW) rA[0] += ` · Yard drop ${relIn(yt - NOW)}`;
  }
  return { dep1: r1, dep2: r2, dep3: r3, depA: rA, nameA };
}
const depPrev = {};
function renderDep() {
  if (!depEl) return;
  const r = depRows();
  for (const k of ['dep1', 'dep2', 'dep3', 'depA']) {
    const el = byId(k), txt = r[k][0];
    if (depPrev[k] !== txt) { el.textContent = txt; if (depPrev[k] != null) { el.classList.remove('flip'); void el.offsetWidth; el.classList.add('flip'); } depPrev[k] = txt; }
  }
  const soon = [['1', r.dep1], ['2A', r.dep2], ['2B', r.dep3]].sort((a, b) => a[1][1] - b[1][1])[0];
  const pill = OFF ? 'offline' : soon[1][1] < Infinity ? `Next: ${soon[0]} · ${soon[1][0].replace(/^in /, '').replace('under 1 min', '<1 min')}` : 'No cargo waits';
  const pe = byId('deppill'); if (pe.textContent !== pill) pe.textContent = pill;
}
if (depEl) {
  const hd = byId('dephd'), fold = f => { depEl.classList.toggle('folded', f); hd.setAttribute('aria-expanded', String(!f)); byId('depfold').textContent = f ? 'open' : 'fold'; };
  fold(matchMedia('(max-width:600px)').matches); // a pill on a phone, open on a desktop
  hd.addEventListener('click', e => { e.stopPropagation(); fold(!depEl.classList.contains('folded')); });
  depEl.addEventListener('click', e => e.stopPropagation());
  document.addEventListener('click', () => { if (matchMedia('(max-width:600px)').matches && !depEl.classList.contains('folded')) fold(true); }); // a tap elsewhere folds it on a phone
  renderDep(); setInterval(renderDep, 1000);
}
firstView();
if (document.fonts) document.fonts.ready.then(() => { if (!touched) firstView(); else { measureInsets(); applyPad(); } });
if (q.has('visitors')) setTimeout(() => { VIS.left += +q.get('visitors') || 4; VIS.step = 2000; VIS.next = NOW; }, 2500); // preview only: N visitors 2 s apart
// ================= replay (docs/pages.md "Replay") =================
// replay.js (fetched when the visitor opens the replay, with events.json) drives the scene from its own clock RP: the same
// runner and the same NB rule, with boards that it makes from the events. The live poll goes on (LIVEB: the header and the
// age rule stay live) but does not touch the scene. reset() empties the scene: a jump is a fresh page load at T.
let RP = null, RWX = null, LIVEB = null, RM = null;
function reset() {
  for (const t of trains.slice()) dropTrain(t);
  CEN.queue.length = 0; CEN.berth = null; YRD.cur = YRD.waiting = SH.site = null; SH.two.length = 0;
  for (const s of SID) s.train = s.res = null;
  Object.assign(DECK, { i: CM, v: 0, jobs: [], job: null, moving: false });
  Object.assign(LOCK, { waiters: [], axis: null, streak: { axis: null, n: 0 } }); LOCK.inside.clear();
  for (const c of Object.values(CREW)) c.q.length = 0;
  for (const pk in POOLS) POOLS[pk].list.length = 0;
  for (const d of ducks) {
    Object.assign(d, { path: [], done: null, cargo: null, task: null, lane: null, walk: false, granted: false, inside: false, wait: null, put: null, wk: null });
    d.setState('free');
    if (d.crew) [d.i, d.j] = d.spot; else { const P_ = POOLS[d.pool]; [d.i, d.j] = P_.spot(P_.list.length); P_.list.push(d); d.home = true; }
    d.place();
  }
  seenArr.clear(); for (const o of [yardSeen, outSeen]) for (const k in o) delete o[k];
  Object.assign(VIS, { base: null, left: 0 }); goUntil = 0;
  nextMinute = Math.ceil(NOW / 60000) * 60000; folStop(); closeTip(); dirty = staticDirty = true;
}
const RPLAY = {
  button: byId('zrp'), dep: byId('depmore'), COL, get base() { return LIVEB; },
  start(clock) { RP = clock; },
  jump(T, b) { NOW = T; reset(); BOARD = b; initFromBoard(b); onPassengers(b.passengers_today); renderDep(); },
  apply(b) { BOARD = b; applyBoard(b); onPassengers(b.passengers_today); },
  wx(o) { RWX = o; wxUpdate(); },
  stop() { RP = RWX = null; NOW = Date.now(); reset(); BOARD = LIVEB; if (LIVEB) { initFromBoard(LIVEB); onPassengers(LIVEB.passengers_today); } wxUpdate(); renderDep(); },
};
// the Replay button loads replay.js once; from then on replay.js owns the button (Replay / Live)
const openReplay = at => (RM = RM || import('./' + byId('top').dataset.replay)).then(m => m.station(RPLAY, at)).catch(e => { RM = null; console.warn('replay', e); });
RPLAY.button.onclick = RPLAY.open = () => openReplay();
if (q.get('at')) setTimeout(() => openReplay(q.get('at')), 2600); // a link to a tape time (hall.html?at= and back): after the first draw
window.PS = {
  VIS, VISITORS, CROWS, PUFFS, SPARKS, crowCount, ducks, SLOTS, POOLS, trains, LOCK, DECK, SID, CEN, YRD, SH, STATS, P, get Z() { return Z; }, get padX() { return padX; }, get padY() { return padY; },
  remaining, departure, yardArrival, lineArrival, setZoom, centerOn, wrap, get BOARD() { return LIVEB; } };

// ---- the weather box (owner, 2026-12-12): place, temperature and condition, air; the aurora only when the data has it ----
const COND_LABEL = { clear: 'Clear', partly: 'Partly cloudy', cloudy: 'Cloudy', fog: 'Fog', rain: 'Rain', sleet: 'Sleet', snow: 'Snow', storm: 'Thunderstorm' };
const BAND_LABEL = { good: 'Good', moderate: 'Moderate', sensitive: 'Unhealthy for sensitive groups', unhealthy: 'Unhealthy', very: 'Very unhealthy', hazardous: 'Hazardous' };
const wxBox = byId('wxbox');
function renderWxBox() {
  if (!wxBox || !shown) return;
  const known = WX.cond && WX.cond !== 'unknown';
  const temp = WX.t == null ? '' : `${Math.round(WX.t) < 0 ? '\u2212' + Math.abs(Math.round(WX.t)) : Math.round(WX.t)}°`; // a real minus sign
  let h = `<b class="city">${WX.city || 'Central'}</b>`;
  h += known ? `<span class="now"><span class="t">${temp}</span> ${COND_LABEL[WX.cond] || WX.cond}</span>` : '<span class="now">No recent weather</span>';
  if (WX.band) h += `<small>Air: ${BAND_LABEL[WX.band] || WX.band}${WX.aqi ? ` (${WX.aqi})` : ''}</small>`;
  if (WX.aurora) h += `<small class="aur">Aurora likely${WX.aurora.kp != null ? ` · Kp ${WX.aurora.kp}` : ''}</small>`;
  wxBox.innerHTML = safe(h); wxBox.hidden = false;
}
if (wxBox) wxBox.addEventListener('click', e => {
  e.stopPropagation();
  if (!tip.hidden && tipFor && tipFor._wx) return closeTip();
  tipFor = { _wx: true }; tip.innerHTML = safe(ticket(tipFor)); tip.hidden = false;
  const r = wxBox.getBoundingClientRect();
  tip.style.left = Math.max(8, r.left) + 'px'; tip.style.top = Math.max(8, r.top - tip.offsetHeight - 8) + 'px';
});
renderWxBox();
})();
