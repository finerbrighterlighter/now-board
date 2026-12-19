// Run: node --test tests/replay.test.mjs
// The pure part of the replay (web/replay.js, built from station/replay.js): the board at a tape time, the weather, the
// event jumps. Fixture: tests/fixtures/events.json, two hours (07:00 to 09:00 UTC, 2026-12-19) of the live log, with the
// value lines before the window; base: tests/fixtures/browser_board.json. The expected values were read off the rows.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { load, boardAt, wxAt, prevEvent, nextEvent, lastEvent, SPEEDS } from "../web/replay.js";

const ev = JSON.parse(readFileSync(new URL("fixtures/events.json", import.meta.url), "utf8"));
const base = JSON.parse(readFileSync(new URL("fixtures/browser_board.json", import.meta.url), "utf8"));
const E = load(ev), T = Date.parse("2026-12-19T08:00:00Z"), at = s => Date.parse("2026-12-19T" + s + "Z");
const line = (b, id) => b.lines.find(l => l.id === id);
const stn = (b, id) => b.stations.find(s => s.id === id);

test("load: times in ms, sorted; the record starts at the first run in the window", () => {
  assert.equal(E.from, Date.parse(ev.from));
  assert.equal(E.to, at("09:00:00"));
  assert.ok(E.a.every((r, i) => !i || E.a[i - 1][0] <= r[0]));
  assert.equal(E.first, E.from + ev.s[0][0] * 1000); // the first run of the log (its value lines); before it: no record
  assert.equal(E.times[0], at("07:00:01"));
});

test("boardAt: the arrivals up to T, newest first, ten at most", () => {
  const b = boardAt(E, T, base);
  assert.equal(b.generated_at, "2026-12-19T08:00:00Z");
  assert.equal(b.arrivals.length, 10);
  assert.deepEqual(b.arrivals[0], { at: "2026-12-19T07:58:02Z", line: "A", origin: "NOAA SWPC", stops: 1 });
  assert.deepEqual(b.arrivals.slice(1, 3).map(a => a.origin), ["Koito", "MLB"]);
  assert.ok(b.arrivals.every(a => Date.parse(a.at) <= T));
  assert.deepEqual(b.ticker, []);
});

test("boardAt: line runs from the last train; a timer line runs again every_s later", () => {
  const b = boardAt(E, T, base);
  assert.equal(line(b, "F").last_run, "2026-12-19T07:55:02Z");
  assert.equal(line(b, "F").next_run, "2026-12-19T08:05:02Z"); // every_s 600
  assert.equal(line(b, "L").last_run, "2026-12-19T07:55:29Z");
  assert.deepEqual(line(b, "F").loaded, []); // no Feeds drop after the 07:55 train
  assert.equal(line(b, "A").state, "fresh");
});

test("boardAt: a cron line with no train in the tape keeps its timetable, rolled back to the run after T", () => {
  const b = boardAt(E, T, base), x1 = line(b, "X1"); // base: 17:17 and 23:17 (6 h apart)
  assert.equal(x1.last_run, null);
  assert.equal(x1.next_run, "2026-12-19T11:17:00Z");
});

test("boardAt: station ages from the last drop, sealed stops by their stop id, outputs from the trains", () => {
  const b = boardAt(E, T, base);
  assert.equal(stn(b, "F01").age_s, 1199); // Open-Meteo dropped at 07:40:01
  assert.equal(stn(b, "F05").age_s, 298);
  assert.equal(stn(b, "A01").age_s, 118);
  assert.equal(stn(b, "L01").age_s, Math.round((T - at("07:55:29")) / 1000)); // no drop: the last train of line L
  assert.equal(b.sealed.find(s => s.station === "Usage dashboard").age_s, 298); // J03 TOKENS at 07:55:02
  assert.equal(b.sealed.find(s => s.station === "cron_watch").age_s, 1796); // J07 NIGHTWATCH at 07:30:04
  const out = Object.fromEntries(b.outputs.map(o => [o.id, o]));
  assert.equal(out["now.json"].age_s, 118); // now.json: the last train into Central (A at 07:58:02)
  assert.equal(out["openalex.json"].age_s, null); // no X1 train in the tape
  assert.equal(out["now.json"].passengers, 799);
  assert.equal(b.passengers_today, 799 + 178 + 178);
});

test("boardAt: line states and the fib shed follow the state rows; the base board does not change", () => {
  const copy = JSON.stringify(base);
  const e2 = load({ ...ev, s: [...ev.s, [ev.s[0][0] + 9000, "F", "late"], [ev.s[0][0] + 9000, "fib", "closed"]] });
  const t = e2.s.find(r => r[2] === "late")[0];
  assert.equal(line(boardAt(e2, t - 1000, base), "F").state, "fresh");
  const b = boardAt(e2, t, base);
  assert.equal(line(b, "F").state, "late");
  assert.equal(b.fib, "closed");
  assert.equal(JSON.stringify(base), copy);
});

test("wxAt: the weather row at T; none before the first; no air number", () => {
  assert.deepEqual(wxAt(E, T), { cond: "partly", t: 32, wind: 2, band: "moderate", aqi: null, wet: 0, snow: 0, frost: 0, wAge: 0 });
  assert.equal(wxAt(E, at("08:30:00")).cond, "partly");
  assert.equal(wxAt(E, at("08:32:30")).cond, "clear");
  assert.equal(wxAt(load({ ...ev, w: ev.w.slice(1) }), at("07:00:00")), null);
  assert.deepEqual(boardAt(E, T, base).surface, { wet: 0, snow: 0, frost: 0 });
});

test("event jumps: 15 s before the event; symmetric; none past the ends", () => {
  const n = nextEvent(E, T), p = prevEvent(E, T);
  assert.equal(new Date(n).toISOString(), "2026-12-19T08:00:14.000Z");
  assert.equal(new Date(p).toISOString(), "2026-12-19T07:59:54.000Z");
  assert.equal(prevEvent(E, n), p); // back from the next target lands on the last target
  assert.equal(nextEvent(E, p), n);
  assert.equal(prevEvent(E, E.from), null);
  assert.equal(nextEvent(E, E.to), null);
});

test("lastEvent: the newest train or drop at T, in words", () => {
  assert.deepEqual(lastEvent(E, T), { t: at("07:58:02"), line: "A", text: "NOAA SWPC arrived at C" });
  const d = lastEvent(E, at("07:40:01"));
  assert.match(d.text, / dropped at Y$/);
  assert.equal(lastEvent(E, at("06:00:00")), null);
});

test("speeds: one set on every width", () => assert.deepEqual(SPEEDS, [1, 60, 600]));
