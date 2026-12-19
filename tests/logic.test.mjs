// Run: node --test tests/logic.test.mjs
// Loads the pure departure rules from web/app.js (the block between the logic markers) and checks the boundaries.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const src = readFileSync(new URL("../web/app.js", import.meta.url), "utf8");
const block = src.split("/* logic:begin */")[1].split("/* logic:end */")[0];
const { track, overdue, departedNow, nextAt, cargoText, DEPART_MS } =
  new Function(block + "; return { track, overdue, departedNow, nextAt, cargoText, DEPART_MS };")();

const T = s => Date.parse("2026-12-08T10:" + s + "Z");  // "00:00" -> 10:00:00
const LAST = "2026-12-08T09:55:00Z", NEXT = "2026-12-08T10:00:00Z", NEXT2 = "2026-12-08T10:05:00Z", LAST2 = NEXT;

test("window is one minute", () => assert.equal(DEPART_MS, 60000));

test("a train before next_run is not overdue; at next_run it is not yet; after it is", () => {
  assert.equal(overdue(LAST, NEXT, T("59:59") - 3600000), false);
  assert.equal(overdue(LAST, NEXT, T("00:00")), false);
  assert.equal(overdue(LAST, NEXT, T("00:01")), true);
});

test("a new board (last_run moved to next_run) is no longer overdue", () => {
  assert.equal(overdue(LAST2, NEXT2, T("00:40")), false);
});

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
  assert.equal(overdue("", "", T("00:00")), false);
  assert.equal(overdue(undefined, undefined, T("00:00")), false);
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
const hdr = readFileSync(new URL("../web/header.tmpl.html", import.meta.url), "utf8");
const { tabState } = new Function(hdr.split("/* tab:begin */")[1].split("/* tab:end */")[0] + "; return { tabState };")();
const N = "Krung Thep Aphiwat";

test("tab title: calm shows the name and the railway, no badge", () => {
  assert.deepEqual(tabState(N, 0, 0, false), { title: `${N} · data railway`, badge: null });
  assert.deepEqual(tabState(N, 3, 0, false), { title: `${N} · data railway`, badge: null }); // 3 min is not old yet
});

test("tab title: a late line shows a red badge; the old board beats it", () => {
  assert.deepEqual(tabState(N, 2, 1, false), { title: `1 line late · ${N}`, badge: "!" });
  assert.equal(tabState(N, 2, 2, false).title, `2 lines late · ${N}`);
  assert.deepEqual(tabState(N, 4, 2, false), { title: `Board 4 min old · ${N}`, badge: "old" }); // the header turns red at more than 3
});

test("tab title: the hall puts its name in front", () => {
  assert.deepEqual(tabState(N, 0, 0, true), { title: `Departure hall · ${N} · data railway`, badge: null });
  assert.equal(tabState(N, 12, 0, true).title, `Departure hall · Board 12 min old · ${N}`);
});

// The shuttle rule of the station (station/station.js): a shuttle comes only for a parcel that it will take. departure
// and loadShuttle share `due`; `dueAt` gives the time the cards and the departures panel show.
const st = readFileSync(new URL("../station/station.js", import.meta.url), "utf8");
const line = name => st.split("\n").find(l => l.startsWith(`const ${name} = `));
const rules = (NOW, siteAt, nextMinute = Math.ceil(NOW / 60000) * 60000) => new Function("NOW", "nextMinute", "siteTaken", "waitsOn",
  line("due") + "\n" + line("dueAt") + "\nreturn { due, dueAt };")(NOW, nextMinute, () => siteAt, sl => sl.box === 1);
const M = 60000, T0 = Date.parse("2026-12-19T01:40:00Z");

test("shuttle rule: no waiting parcel, no shuttle", () => {
  const { due } = rules(T0, T0);
  for (const pid of ["p1", "p2", "p3"]) assert.equal(due({ pid, box: 0, cache: 0, checked: 0, refreshed: T0 - M }), false);
  assert.equal(due({ pid: "p2", box: 2, cache: 5, checked: 0 }), false); // the crew loads it already
});

test("shuttle rule: Glance takes a widget only when its cache expired", () => {
  const { due, dueAt } = rules(T0, null);
  assert.equal(due({ pid: "p2", box: 1, cache: 5, checked: T0 - 4 * M }), false);
  assert.equal(due({ pid: "p2", box: 1, cache: 5, checked: T0 - 5 * M + 1000 }), true); // 1 s early is in time
  assert.equal(dueAt({ pid: "p2", box: 1, cache: 5, checked: T0 - 4 * M }), T0 + M);
  assert.equal(dueAt({ pid: "p2", box: 1, cache: 15, checked: T0 - 30 * M }), T0); // expired: the next minute
});

test("shuttle rule: the site takes cargo only when its file is not older; ink takes all", () => {
  const sl = { pid: "p1", box: 1, refreshed: T0 - M };
  assert.equal(rules(T0, T0 - 2 * M).due(sl), false);
  assert.equal(rules(T0, null).due(sl), false);
  assert.equal(rules(T0, T0 - M).due(sl), true);
  assert.ok(rules(T0, null).dueAt(sl) > T0 + 1e12); // no time: when the site updates
  assert.equal(rules(T0, null).due({ pid: "p3", box: 1 }), true);
  assert.equal(rules(T0 + 1000, null).dueAt({ pid: "p3", box: 1 }), T0 + 5 * M);
});
