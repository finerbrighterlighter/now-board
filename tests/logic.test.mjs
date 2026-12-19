// Run: node --test tests/logic.test.mjs
// Loads the pure departure rules from web/app.js (the block between the logic markers) and checks the boundaries.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const src = readFileSync(new URL("../web/app.js", import.meta.url), "utf8");
const block = src.split("/* logic:begin */")[1].split("/* logic:end */")[0];
// The facts that both pages show (next shuttle, next line train, status duck, nextAt): the header script, between the due
// markers (web/header.tmpl.html).
const hdr = readFileSync(new URL("../web/header.tmpl.html", import.meta.url), "utf8");
const NB = new Function(hdr.split("/* due:begin */")[1].split("/* due:end */")[0] +
  "; return { TILES, cargoAt, takenAt, tileDue, shuttle, nextAt, nextLine, duck, relIn };")();
const { nextAt } = NB;
const { track, departedNow, cargoText, DEPART_MS } =
  new Function(block + "; return { track, departedNow, cargoText, DEPART_MS };")();

const T = s => Date.parse("2026-12-08T10:" + s + "Z");  // "00:00" -> 10:00:00
const LAST = "2026-12-08T09:55:00Z", NEXT = "2026-12-08T10:00:00Z", NEXT2 = "2026-12-08T10:05:00Z", LAST2 = NEXT;

test("window is one minute", () => assert.equal(DEPART_MS, 60000));

test("overdue with no new board marks next_run, shows DEPARTED for 59 s, not at 60 s", () => {
  let m = track(undefined, LAST, NEXT, T("00:00") - 3600000);
  m = track(m, LAST, NEXT, T("00:10"));
  assert.equal(m.mark, T("00:00"));
  assert.equal(track(m, LAST, NEXT, T("00:50")), m);
  assert.equal(departedNow(m.mark, T("00:59")), true);
  assert.equal(departedNow(m.mark, T("01:00")), false);
});

test("a new last_run inside the minute ends the window at once", () => {
  let m = track(undefined, LAST, NEXT, T("00:00") - 60000);
  m = track(m, LAST, NEXT, T("00:10"));
  assert.equal(departedNow(m.mark, T("00:44")), true);
  m = track(m, LAST2, NEXT2, T("00:45"));  // the board arrives
  assert.equal(m.mark, 0);
  assert.equal(departedNow(m.mark, T("00:45")), false);
});

test("a new last_run after the window does not bring DEPARTED back", () => {
  let m = track(undefined, LAST, NEXT, T("00:00") - 60000);
  m = track(m, LAST, NEXT, T("00:10"));
  m = track(m, LAST2, NEXT2, T("02:00"));
  assert.equal(m.mark, 0);
});

test("a new last_run first seen under a minute after the run counts from the run", () => {
  let m = track(undefined, LAST, NEXT, T("00:00") - 600000);
  m = track(m, LAST2, NEXT2, T("00:30"));
  assert.equal(m.mark, T("00:00"));
  assert.equal(departedNow(m.mark, T("00:59")), true);
  assert.equal(departedNow(m.mark, T("01:00")), false);
  m = track(undefined, LAST, NEXT, T("00:00") - 600000);
  assert.equal(track(m, LAST2, NEXT2, T("01:00")).mark, 0);  // run already a minute old: no departure
});

test("first load: a recent run or a next_run that just passed shows departed, an older one does not", () => {
  assert.equal(track(undefined, LAST2, NEXT2, T("00:30")).mark, T("00:00"));
  assert.equal(track(undefined, LAST, NEXT, T("00:30")).mark, T("00:00"));  // passed 30 s ago, no new board
  assert.equal(track(undefined, LAST, NEXT, T("01:00")).mark, 0);
  assert.equal(track(undefined, LAST2, NEXT2, T("01:00")).mark, 0);
  assert.equal(departedNow(0, T("00:30")), false);
});

test("next expected time: the board next_run while ahead, then whole periods", () => {
  const P = 300000, t = T("05:00");
  assert.equal(nextAt(t, P, false, T("04:59")), t);
  assert.equal(nextAt(t, P, false, T("05:00")), t);                 // due now: still this train (BOARDING)
  assert.equal(nextAt(t, P, false, T("05:01")), t + P);             // passed, no new board: next expected
  assert.equal(nextAt(t, P, false, T("10:00")), t + 2 * P);
  assert.equal(nextAt(t, P, true, T("05:01")), t);                  // departed: keeps its time
  assert.equal(nextAt(t, 0, false, T("06:00")), t);                 // no period: unchanged
  assert.ok(isNaN(nextAt(NaN, P, false, T("06:00"))));
});

test("missing times never count as departed", () => {
  assert.equal(track(undefined, undefined, undefined, T("00:00")).mark, 0);
});

test("cargo text names the furthest loaded wagon", () => {
  const names = ["MLB", "WAQI", "ER-API"];
  assert.equal(cargoText(names, []), "no new cargo yet");
  assert.equal(cargoText(names, ["MLB"]), "1/3 new · from MLB");
  assert.equal(cargoText(names, ["WAQI", "MLB"]), "2/3 new · from WAQI");
  assert.equal(cargoText(names, names), "3/3 new · from ER-API");
});

// The live tab title rule (web/header.tmpl.html, the block between the tab markers): worst state first.
const { tabState } = new Function(hdr.split("/* tab:begin */")[1].split("/* tab:end */")[0] + "; return { tabState };")();
const N = "Krung Thep Aphiwat";

const A = (state, mins = null) => ({ state, mins });

test("tab title: calm shows the name and the railway, no badge", () => {
  assert.deepEqual(tabState(N, A("live", 0), 0, false), { title: `${N} · data railway`, badge: null });
  assert.deepEqual(tabState(N, A("live", 2), 0, false), { title: `${N} · data railway`, badge: null });
});

test("tab title: a late line shows a red badge; the old board and offline beat it", () => {
  assert.deepEqual(tabState(N, A("live", 2), 1, false), { title: `1 line late · ${N}`, badge: "!" });
  assert.equal(tabState(N, A("live", 2), 2, false).title, `2 lines late · ${N}`);
  assert.deepEqual(tabState(N, A("old", 4), 2, false), { title: `Board 4 min old · ${N}`, badge: "old" });
  assert.deepEqual(tabState(N, A("offline", 12), 2, false), { title: `No signal · ${N}`, badge: "old" });
});

test("tab title: the hall puts its name in front", () => {
  assert.deepEqual(tabState(N, A("live", 0), 0, true), { title: `Departure hall · ${N} · data railway`, badge: null });
  assert.equal(tabState(N, A("old", 9), 0, true).title, `Departure hall · Board 9 min old · ${N}`);
});

// The offline rule (header NB.age, the block between the age markers): live under 3 min, old 3 to 10 min, offline after.
const { ageOf } = new Function("const M = 60000;" + hdr.split("/* age:begin */")[1].split("/* age:end */")[0] + "; return { ageOf };")();
const G = Date.parse("2026-12-19T09:00:00Z"), at = (m, s) => G + m * M + s * 1000;
const rec = (o = {}) => ({ gen: G, skew: 0, off: false, fail: 0, ...o });

test("board age: live, old and offline at the boundaries", () => {
  assert.deepEqual(ageOf(rec(), at(2, 59)), { state: "live", ms: 179000, mins: 2 });
  assert.equal(ageOf(rec(), at(3, 0)).state, "old");
  assert.deepEqual(ageOf(rec(), at(3, 1)), { state: "old", ms: 181000, mins: 3 });
  assert.equal(ageOf(rec(), at(9, 59)).state, "old");
  assert.equal(ageOf(rec(), at(10, 0)).state, "old");
  assert.equal(ageOf(rec(), at(10, 1)).state, "offline");
  assert.equal(ageOf(rec(), G - 5000).ms, 0); // a board from a clock a little ahead is not negative
});

test("board age: the server clock counts, not the clock of the browser", () => {
  assert.equal(ageOf(rec({ skew: 8 * M }), at(2, 30)).state, "offline"); // this clock is 8 min slow
  assert.equal(ageOf(rec({ skew: -8 * M }), at(10, 30)).state, "live");
});

test("board age: the 503 from the edge is offline at once, also with a new board", () => {
  assert.equal(ageOf(rec({ off: true }), at(0, 10)).state, "offline");
  assert.deepEqual(ageOf(rec({ gen: NaN, off: true }), G), { state: "offline", ms: null, mins: null });
});

test("board age: no board waits, and is offline 10 min after the first failed fetch", () => {
  const none = rec({ gen: NaN });
  assert.equal(ageOf(none, G).state, "wait"); // no fetch has failed yet
  assert.equal(ageOf({ ...none, fail: G }, at(9, 59)).state, "wait");
  assert.equal(ageOf({ ...none, fail: G }, at(10, 1)).state, "offline");
});

// The shuttle rule of both pages (header NB): a shuttle comes only for a parcel that its reader takes. The station's
// departures panel, pill, plates, tile cards and scene (due) and the hall's platform tiles all read it.
const M = 60000, T0 = Date.parse("2026-12-19T01:40:00Z");
const tile = key => NB.TILES.find(s => s.key === key);
// a board at time g: station ages so that their data came in at the given times
const board = (g, at, out = {}) => ({ generated_at: new Date(g).toISOString(),
  stations: Object.entries(at).filter(([k]) => /^[A-Z]\d/.test(k)).map(([id, t]) => ({ id, age_s: (g - t) / 1000 })),
  sealed: Object.entries(at).filter(([k]) => !/^[A-Z]\d/.test(k)).map(([station, t]) => ({ station, age_s: (g - t) / 1000 })),
  outputs: Object.entries(out).map(([id, t]) => ({ id, age_s: (g - t) / 1000 })), lines: [] });

test("shuttle rule: no cargo, no shuttle", () => {
  for (const pid of ["p1", "p2", "p3"]) assert.deepEqual(NB.shuttle(pid, board(T0, {}), T0), ["no cargo waits", Infinity]);
  assert.deepEqual(NB.shuttle("p2", null, T0), ["no cargo waits", Infinity]); // no board yet
});

test("shuttle rule: Glance takes a widget when its cache period ends", () => {
  const b = board(T0 + 30000, { F08: T0 + 10000 }); // Cloudflare (5 min cache) came in at 01:40:10
  assert.equal(NB.tileDue(tile("p2:Cloudflare"), b, T0 + 30000), T0 + 5 * M);
  assert.deepEqual(NB.shuttle("p2", b, T0 + 30000), ["in 5 min", 5 * M - 30000]);
  assert.equal(NB.tileDue(tile("p2:Cloudflare"), b, T0 + 5 * M), null); // taken at 01:45
  assert.deepEqual(NB.shuttle("p2", b, T0 + 4 * M + 30000), ["in under 1 min", 30000]);
  // the first tile to go wins: cron_watch (1 min) before Cloudflare
  const c = board(T0 + 30000, { F08: T0 + 10000, cron_watch: T0 + 20000 });
  assert.deepEqual(NB.shuttle("p2", c, T0 + 30000), ["in under 1 min", 30000]);
});

test("shuttle rule: ink at the next 5 min mark; the site when it writes its file", () => {
  const b = board(T0 + M, { F01: T0 + 30000 }, { "now.json": T0 });
  assert.deepEqual(NB.shuttle("p3", b, T0 + M), ["in 4 min", 4 * M]);
  assert.deepEqual(NB.shuttle("p1", b, T0 + M), ["when the site updates", 1e15 - T0 - M]);
  const w = board(T0 + M, { F01: T0 + 30000 }, { "now.json": T0 + 40000 }); // now.json written after the cargo: taken
  assert.deepEqual(NB.shuttle("p1", w, T0 + M)[0], "no cargo waits");
  // X2 goes into its own file (github.json), not now.json
  const g = board(T0 + M, { X02: T0 + 30000 }, { "now.json": T0 + 50000, "github.json": T0 });
  assert.equal(NB.shuttle("p1", g, T0 + M)[0], "when the site updates");
  assert.equal(NB.tileDue(tile("p1:Code"), g, T0 + M), 1e15);
});

test("station and hall: the same text per platform for the board fixture at fixed clocks", () => {
  const fx = JSON.parse(readFileSync(new URL("./fixtures/browser_board.json", import.meta.url), "utf8"));
  const g = Date.parse(fx.generated_at);
  // the hall tile text (app.js platforms) and the station panel row (station.js nextDue) both are NB.shuttle(pid, board, now)
  const app = readFileSync(new URL("../web/app.js", import.meta.url), "utf8");
  const st = readFileSync(new URL("../station/station.js", import.meta.url), "utf8");
  assert.ok(app.includes("NB.shuttle(pid, board, now)") && st.includes("const nextDue = pid => NB.shuttle(pid, BOARD, NOW);"));
  const seen = new Set();
  for (const dt of [0, 20000, 61000, 299000, 3600000]) {
    const row = ["p1", "p2", "p3"].map(pid => NB.shuttle(pid, fx, g + dt)[0]);
    for (const t of row) assert.match(t, /^(in under 1 min|in \d+( h \d+)? min|in \d+ h \d+ min|when the site updates|no cargo waits)$/);
    seen.add(row.join("|"));
  }
  assert.ok(seen.size > 1); // the clock moves the answer
});

test("next line train: the first expected run, overdue runs rolled on by their period", () => {
  const L = { id: "L", every_s: 300, last_run: "2026-12-19T01:35:05Z", next_run: "2026-12-19T01:40:05Z" };
  const F = { id: "F", every_s: 600, last_run: "2026-12-19T01:32:00Z", next_run: "2026-12-19T01:42:00Z" };
  const b = { lines: [F, L, { id: "P", next_run: null }] };
  assert.equal(NB.nextLine(b, T0).l.id, "L");
  const n = NB.nextLine(b, T0 + 10000); // L passed with no new board: its next run is 01:45:05; F at 01:42 is first
  assert.equal(n.l.id, "F");
  assert.equal(n.t, Date.parse(F.next_run));
  assert.equal(NB.nextLine({ lines: [] }, T0), null);
});

test("status duck: late, then maintenance, then a run in the last minute", () => {
  const run = { id: "L", every_s: 300, last_run: new Date(T0 - 30000).toISOString(), state: "fresh" };
  assert.equal(NB.duck({ lines: [run] }, T0), "departed");
  assert.equal(NB.duck({ lines: [run] }, T0 + 31000), "on-time");
  assert.equal(NB.duck({ lines: [run], stations: [{ state: "maintenance" }] }, T0), "maintenance");
  assert.equal(NB.duck({ lines: [run, { id: "F", state: "late" }] }, T0), "delayed");
});
