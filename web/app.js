/* now_board page: polls board.json and paints the hall (board, platforms, stats), the wall map and the line list. */
(() => {
  "use strict";
  const POLL_MS = 30000;
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const still = matchMedia("(prefers-reduced-motion: reduce)");

  // Departure rules (pure; tests/logic.test.mjs runs this block with node). The Caddy allowlist serves only app.js, so no second file.
  // The facts that the station shows too (next shuttle, next line train, status duck, period, nextAt) come from the header
  // script (window.NB), one rule for both pages.
  const { period, nextAt } = NB;
  /* logic:begin */
  const DEPART_MS = 60000;  // a departed train shows DEPARTED for 1 minute
  // Per line: {last, mark}. mark = when the train left: next_run when the page saw it pass with no new board, else when the
  // page saw a new last_run that is under a minute old. A board that shows a recent run at first load marks that run.
  // A new last_run (an arrival) while a mark is set ends the window at once: the row flips to the next train.
  function track(prev, last, next, now) {
    const lt = Date.parse(last || ""), t = Date.parse(next || "");
    if (!prev) {
      if (now - lt >= 0 && now - lt < DEPART_MS) return { last, mark: lt };
      return { last, mark: t <= now && now - t < DEPART_MS && !(lt >= t) ? t : 0 };
    }
    if (last !== prev.last) return { last, mark: !prev.mark && now - lt >= 0 && now - lt < DEPART_MS ? lt : 0 };
    if (t < now && prev.mark < t) return { last, mark: t };
    return prev;
  }
  const departedNow = (mark, now) => !!mark && now - mark >= 0 && now - mark < DEPART_MS;
  // Cargo text of a yard train. names: the wagon stop names, hub-nearest first; loaded: the names with new cargo.
  // The furthest loaded wagon names the stop where the train starts.
  function cargoText(names, loaded) {
    const n = names.filter(x => loaded.includes(x));
    if (!n.length) return "no new cargo yet";
    return `${n.length}/${names.length} new · from ${n[n.length - 1]}`;
  }
  /* logic:end */

  let board = null;    // last good board
  let fmt = {};        // Intl formatters for the Based in zone
  let oldest = {};     // line id -> age of its oldest station, s
  let newest = {};     // line id -> age of its newest station, s
  const marks = {};    // line id -> track() result
  let onTime = "";     // "100% on time for 7 days · " for the phone status line
  let beat = 0;        // seconds counted by the 1 s tick; the information line turns every 8

  // Static facts come from the generated markup: line names, sealed station ids, trains.
  const lineName = {}, sealedId = {}, train = {}, shown = {};
  $$(".line").forEach(s => { lineName[s.dataset.line] = $(".line-name", s).textContent; });
  $$(".line li.sealed").forEach(li => { sealedId[$(".name", li).textContent] = li.dataset.station; });
  // Board rows come from the generator, one per line: the lamps and the names are fixed.
  const timed = $$("#board-rows .row");
  const onBoard = {};  // lines with a timetable; only these can show a departure
  timed.forEach(li => { onBoard[li.dataset.line] = true; });
  const lit = li => $$(".lamps b", li).map(b => b.classList.contains("on"));
  $$("#map .train").forEach(g => {
    const path = document.getElementById("line-" + g.dataset.line);
    if (path) g.style.offsetPath = `path('${path.getAttribute("d")}')`;
    g.style.display = "none";
    train[g.dataset.line] = g;
  });

  // Replay (docs/pages.md "Replay"): hall.html?at=T shows the board at the tape time T. replay.js (loaded only then) makes it
  // from events.json and gives it to the same rules; RPT is T (0: live).
  const AT = Date.parse(new URLSearchParams(location.search).get("at") || "");
  let RPT = 0;
  const elapsed = () => RPT ? 0 : NB.age().ms;  // the board age (header script: the server clock, the one age rule)
  const serverNow = () => Date.parse(board.generated_at) + elapsed();
  const num = n => (typeof n === "number" ? n.toLocaleString("en-GB") : "–");
  const text = (sel, v) => $$(sel).forEach(el => { if (el.textContent !== v) el.textContent = v; });

  function age(s) {
    if (typeof s !== "number") return "";
    if (s < 3600) return Math.max(1, Math.floor(s / 60)) + "m";
    if (s < 172800) return Math.floor(s / 3600) + "h";
    return Math.floor(s / 86400) + "d";
  }

  // Running text spells the unit: "5 min", "6 h". Tight age columns keep age().
  function ageLong(s) {
    if (typeof s !== "number") return "";
    if (s < 3600) return Math.max(1, Math.floor(s / 60)) + " min";
    if (s < 172800) return Math.floor(s / 3600) + " h";
    return Math.floor(s / 86400) + " d";
  }

  function station(id, state, ageS, note) {
    const a = state === "unknown" ? "–" : age(ageS == null ? null : ageS + elapsed() / 1000);
    const g = document.getElementById("st-" + id), li = $(`[data-station="${id}"]`);
    // Stations 26 px apart have no room for a tag: a station under maintenance shows a navy ring and no age.
    // The fib hub names the state once (see the hub rows below). The phone strip keeps its tag.
    if (g) { g.dataset.state = state; $(".age", g).textContent = state === "maintenance" ? "" : a; }
    if (!li) return;
    // The line summary on the phone shows the age of the oldest station of the line.
    const line = li.closest(".line").dataset.line;
    if (typeof ageS === "number" && !(ageS <= oldest[line])) oldest[line] = ageS;
    if (typeof ageS === "number" && !(ageS >= newest[line])) newest[line] = ageS;
    li.dataset.state = state;
    $(".age", li).textContent = a;
    const name = $(".nm", li);
    if (note) name.dataset.note = note.length > 40 ? note.slice(0, 39) + "…" : note;
    else delete name.dataset.note;
  }

  function zone(z) {
    const mk = o => new Intl.DateTimeFormat("en-GB", { timeZone: z, hourCycle: "h23", ...o });
    try {
      fmt = { z, hm: mk({ hour: "2-digit", minute: "2-digit" }), day: mk({ dateStyle: "short" }) };
    } catch { if (!fmt.z) zone("UTC"); }
  }

  function flap(el, str) {
    while (el.children.length < str.length) el.append(document.createElement("b"));
    [...str].forEach((ch, i) => {
      const b = el.children[i], c = ch === " " ? " " : ch;
      if (b.textContent === c) return;
      b.textContent = c;
      if (still.matches) return;  // reduced motion: the cell changes with no flip
      b.classList.remove("f");
      void b.offsetWidth;  // restart the flip on this cell only
      b.classList.add("f");
    });
  }

  // "m:ss" or "h:mm:ss" until a time; a train that is due shows 0:00.
  function left(ms) {
    if (isNaN(ms)) return "–:––";
    const s = Math.max(0, Math.ceil(ms / 1000)), h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60);
    const ss = String(s % 60).padStart(2, "0");
    return h ? `${h}:${String(m).padStart(2, "0")}:${ss}` : `${m}:${ss}`;
  }

  const put = (root, sel, v) => $$(sel, root).forEach(el => { if (el.textContent !== v) el.textContent = v; });
  // The phone card of the next train (#next-dep): bullet, name, time, countdown.
  function nextTrain(root, e, now) {
    const id = e ? e.li.dataset.line : "";
    $$(".r1 .bul", root).forEach(b => { if (b.dataset.line !== id) { b.dataset.line = id; b.textContent = id; } });
    put(root, ".next-name", e ? lineName[id] || id : "–");
    put(root, ".next-time", e ? e.time : "--:--");
    put(root, ".countdown", left(e ? e.t - now : NaN));
  }

  // Platform tiles: the next shuttle of each platform by the rule of the station (NB.shuttle), in the words of its
  // departures panel. The time and the countdown show only when there is a time.
  function platforms(now) {
    ["p1", "p2", "p3"].forEach((pid, k) => {
      const root = $("#plat-" + (k + 1)), [say, ms] = NB.shuttle(pid, board, now), timed = ms < 1e12, cd = $(".countdown", root);
      put(root, ".due", say);
      put(root, ".next-time", timed ? " · " + fmt.hm.format(now + ms) : "");
      cd.hidden = !timed;
      if (timed) put(root, ".countdown", left(ms));
    });
  }

  // A train of the Departures board left in the last minute (see track). Other services (P, J, W, Y) never depart.
  function departed(l, now) {
    return !!onBoard[l.id] && departedNow((marks[l.id] || {}).mark, now);
  }

  // nx: the next train of this line (the phone card), never the one that left
  function remark(l, t, now, nx) {
    return l.state === "late" ? "DELAYED" : l.state === "closed" ? "CLOSED" : l.state === "maintenance" ? "MAINTENANCE"
      : isNaN(t) ? "NO DATA" : !nx && departed(l, now) ? "DEPARTED" : t - now >= 0 && t - now <= 60000 ? "BOARDING"
      : fmt.day.format(t) !== fmt.day.format(now) ? "TOMORROW" : "ON TIME";
  }

  // H5: the worst thing on the board picks the status duck and the phone status line.
  function status(now) {
    const b = board, late = b.lines.filter(l => l.state === "late");
    const maint = [...(b.stations || []), ...(b.sealed || [])].find(s => s.state === "maintenance");
    const duck = NB.duck(b, now);  // the rule of both pages (header script)
    const el = $("#duck-status");
    if (el.dataset.state !== duck) {
      el.dataset.state = duck;
      el.setAttribute("aria-label", "Status duck: " + duck.replace("-", " "));
    }
    const name = l => lineName[l.id] || l.id, run = String(b.lines_running || "").split("/");
    // The line that owns the station in maintenance, from the phone list.
    const li = maint && $(`[data-station="${maint.id || sealedId[maint.station]}"]`);
    const owner = li && lineName[li.closest(".line").dataset.line];
    text("#status-main", late.length === 1 ? "1 line delayed: " + name(late[0])
      : late.length ? late.length + " lines delayed"
      : maint ? (owner ? owner + ": maintenance" : "MAINTENANCE")
      : b.fib === "closed" ? "Laptop jobs closed: the laptop is off."
      : run.length === 2 ? `All ${run[0]} lines running` : "Board live");
  }

  // Information line: one message of board.ticker at a time, a new one every 8 s.
  function info() {
    const msgs = Array.isArray(board.ticker) ? board.ticker : [], n = msgs.length;
    const i = n ? Math.floor(beat / 8) % n : 0, el = $("#info"), v = n ? msgs[i] : "No announcements.";
    if (el.textContent !== v) {
      const fade = el.textContent && !still.matches;
      el.textContent = v;
      el.classList.remove("sw");
      if (fade) { void el.offsetWidth; el.classList.add("sw"); }
    }
    text("#info-n", n ? `message ${i + 1} of ${n}` : "");
  }

  // Other services have no timetable: the remark is the age of the newest stop of the line.
  function others() {
    const by = {};
    board.lines.forEach(l => { by[l.id] = l; });
    $$("#other-rows .row").forEach(li => {
      const id = li.dataset.line, st = (by[id] || {}).state, n = newest[id];
      const ns = n == null ? null : n + elapsed() / 1000, rem = $(".rem", li);
      // "sealed · loaded 1m ago" and the maintenance remark overflow the remark column: they keep the short age.
      // The verb comes from the model: only data that reaches Central "arrived"; yard cargo is "loaded", fib "pushed".
      const sealed = li.classList.contains("sl"), a = sealed || st === "maintenance" ? age(ns) : ageLong(ns);
      const verb = (li.dataset.verb || "arrived") + " ";
      const kind = sealed ? "sealed · " + verb : verb;
      const v = st === "closed" ? "closed · laptop off" : st === "maintenance" ? "maintenance" + (a ? ` · ${a} ago` : "")
        : a ? kind + a + " ago" : "";
      if (rem.textContent !== v) rem.textContent = v;
    });
  }

  function departures(now) {
    const ol = $("#board-rows"), by = {};
    board.lines.forEach(l => { by[l.id] = l; });
    const rows = timed.map(li => ({ li, l: by[li.dataset.line] || {} }))
      .map(r => {
        // A departed train keeps its departure time for a minute; later, or with no new board, the next expected time shows.
        const mk = (marks[r.l.id] || {}).mark, gone = departed(r.l, now) && !!mk;
        return { ...r, t: gone ? mk : nextAt(Date.parse(r.l.next_run || ""), period(r.l) * 1000, false, now) };
      })
      .sort((a, b) => (isNaN(a.t) ? Infinity : a.t) - (isNaN(b.t) ? Infinity : b.t));
    rows.forEach((r, i) => {
      const { li, l, t } = r;
      r.status = remark(l, t, now);
      r.gone = r.status === "DEPARTED";
      r.time = isNaN(r.t) ? "--:--" : fmt.hm.format(r.t);
      flap($(".t .flap", li), r.time);
      const pt = $(".pt", li), rem = $(".rem", li);
      if (pt.textContent !== r.time) pt.textContent = r.time;
      if (rem.dataset.s !== r.status) { rem.dataset.s = r.status; rem.textContent = r.status; }
      li.classList.toggle("now", !i && !isNaN(t));
      if (ol.children[i] !== li) ol.insertBefore(li, ol.children[i]);
    });
    // Yard trains: light the wagons whose stop has new cargo.
    rows.forEach(({ li, l }) => {
      const w = $(".wagons", li);
      if (!w) return;
      const cars = $$(".cars i", w), got = Array.isArray(l.loaded) ? l.loaded : [];
      cars.forEach(i => i.classList.toggle("on", got.includes(i.dataset.st)));
      const msg = cargoText(cars.map(i => i.title), cars.filter(i => got.includes(i.dataset.st)).map(i => i.title));
      const c = $(".cargo", w);
      if (c.textContent !== msg) c.textContent = msg;
    });
    // Phone card: the next line train (NB.nextLine, as the station's "Next arrival" and the map), its status, lamps and wagons.
    // A train that left stays on the board for a minute, but not on the card.
    const nx = NB.nextLine(board, now), row = nx && rows.find(r => r.l.id === nx.l.id);
    const first = row ? { ...row, t: nx.t, time: fmt.hm.format(nx.t), status: remark(nx.l, nx.t, now, true) } : null;
    const card = $("#next-dep"), chip = $(".chip", card);
    nextTrain(card, first, now);
    chip.hidden = !first;
    if (first && chip.textContent !== first.status) chip.textContent = first.status;
    const on = first ? lit(first.li) : [];
    $$(".lamps b", card).forEach((b, n) => b.classList.toggle("on", !!on[n]));
    const fw = first && $(".wagons", first.li), cw = $(".wagons", card);
    const key = fw ? first.l.id + ":" + $$(".cars i.on", fw).map(i => i.dataset.st).join() : "";
    if (!fw) { if (cw) cw.replaceWith(); }
    else if (!cw || cw.dataset.k !== key) {
      const copy = fw.cloneNode(true);
      copy.dataset.k = key;
      if (cw) cw.replaceWith(copy); else card.append(copy);
    }
    platforms(now);
  }

  function trains() {
    for (const l of board.lines) {
      const g = train[l.id];
      if (!g) continue;
      // Freight (line J) has no timetable: the train stays parked where the map put it.
      if (typeof l.train !== "number") { g.style.display = l.wagon && $(".wg", g) ? "" : "none"; continue; }
      // Reduced motion: the train stays parked where the board put it.
      const p = period(l), f = still.matches || !p ? l.train : Math.min(1, l.train + elapsed() / 1000 / p);
      g.style.transition = f >= shown[l.id] ? "" : "none";  // first placement and a new train: no slide
      shown[l.id] = f;
      g.style.offsetDistance = (f * 100).toFixed(2) + "%";
      g.style.display = "";
      g.dataset.state = l.state;
    }
  }

  // The map: countdown and name of the next train on the Central box.
  function countdown(now) {
    const best = NB.nextLine(board, now);  // the rule of both pages
    text("#countdown", left(best ? best.t - now : NaN));
    text("#next-train", best ? "next train: " + (lineName[best.l.id] || best.l.id) : "");
  }

  // Everything that changes only when a board arrives (and ages, which grow while a board gets old).
  function apply() {
    const b = board, c = b.central || {};
    if ((c.zone || "UTC") !== fmt.z) zone(c.zone || "UTC");
    if (c.name) {
      $("#title").textContent = c.name;
      $("#title").classList.remove("wait");
    }
    oldest = {};
    newest = {};
    (b.stations || []).forEach(s => station(s.id, s.state, s.age_s, s.note));
    (b.sealed || []).forEach(s => { if (sealedId[s.station]) station(sealedId[s.station], s.state, s.age_s); });
    for (const l of b.lines) {
      // Line state goes on the phone list entry and on the map track and arrowhead.
      $$(`.line[data-line="${l.id}"],#ln-${l.id},#head-${l.id}`).forEach(el => { el.dataset.state = l.state; });
      text(`.line[data-line="${l.id}"] .sum-age`,
        age(oldest[l.id] == null ? null : oldest[l.id] + elapsed() / 1000) || "–");
      if (!train[l.id] || !$(".wg", train[l.id])) continue;
      // Freight: one sealed wagon code name rides with the train and shows under the line name on the phone.
      $(".wg", train[l.id]).textContent = l.wagon || "";
      $$(`.line[data-line="${l.id}"] .lcap`).forEach(h => {
        if (l.wagon) h.dataset.wagon = l.wagon; else delete h.dataset.wagon;
      });
    }

    others();
    const pax = b.passengers_today;
    text("#stat-pax", num(pax));
    text("#term-site .pax", typeof pax === "number" ? num(pax) + " passengers today" : "");
    const out = (b.outputs || [])[0];  // the trunk note: size and age of now.json
    text("#trunk-note", out && typeof out.bytes === "number"
      ? `${out.id} · ${(out.bytes / 1000).toFixed(1)} KB · ${ageLong(out.age_s) || "–"} old` : "");
    text("#stat-bots", num(b.bots_week));
    const pct = typeof b.on_time_7d === "number" ? (b.on_time_7d * 100).toFixed(b.on_time_7d === 1 ? 0 : 1) + "%" : "";
    text("#stat-ontime", pct || "–");
    text("#stat-lines", b.lines_running || "–");
    onTime = pct ? pct + " on time for 7 days · " : "";
    // The fib hub: two text rows. A closed fib hangs out the "LINE CLOSED" board.
    const fib = { open: ["open"], closed: ["LINE CLOSED"] }[b.fib] || [];
    if (b.fib === "open" && $$('[id^="st-W"][data-state=maintenance]').length) fib[1] = "MAINTENANCE";
    $$("#depot-fib .state").forEach((el, i) => { el.textContent = fib[i] || ""; });
    $$("#depot-fib").forEach(el => { el.dataset.state = b.fib === "closed" ? "closed" : ""; });
    // Arrivals: the newest trains, newest first (board.arrivals, at most 10). One run of a line is one train.
    const arr = (Array.isArray(b.arrivals) ? b.arrivals : []).slice(0, 10);
    const hm = e => { const t = Date.parse(e.at); return isNaN(t) ? "--:--" : fmt.hm.format(t); };
    $("#arrivals").hidden = !arr.length;
    text("#arr-sum", arr.length ? `last ${hm(arr[0])} · ${arr[0].origin}` : "");
    $("#arr-rows").replaceChildren(...arr.map(e => {
      const li = document.createElement("li");
      const add = (tag, v) => { const el = document.createElement(tag); el.textContent = v; li.append(el); return el; };
      li.className = "ar";
      add("b", hm(e));
      const bul = add("span", e.line);
      bul.className = "bul";
      bul.dataset.line = e.line;
      const who = add("span", e.origin);  // origin, then the line display name under it
      who.className = "or";
      const sm = document.createElement("small");
      // one train per run: the furthest stop names it; the count shows how many stops it called at
      sm.textContent = (lineName[e.line] || e.line) + (e.stops > 1 ? ` · ${e.stops} stops` : "");
      who.append(sm);
      add("em", "arrived");
      return li;
    }));
    const at = RPT && $("#arr-rows li");  // replay: the last train at the tape time
    if (at) { at.classList.add("at"); at.setAttribute("aria-current", "true"); }
  }

  // Offline (NB.age; the station shows Camera lost): every train reads OFFLINE, every remark NO SIGNAL, the platform tiles
  // have no shuttle. The CSS ([data-age=offline] in app.css) turns the lamps off and hides the wagons. The train names
  // come back with the next live or old board.
  const names = $$(".board .tr .flap, .board .pn").map(el => [el, el.textContent]);
  let dark = false;
  function offline() {
    dark = true;
    names.forEach(([el, t]) => { if (el.classList.contains("flap")) flap(el, "OFFLINE".padEnd(t.length)); else if (el.textContent !== "Offline") el.textContent = "Offline"; });
    $$(".board .t .flap").forEach(el => flap(el, "--:--"));
    $$(".board .rem").forEach(el => { if (el.dataset.s !== "NO SIGNAL") { el.dataset.s = "NO SIGNAL"; el.textContent = "NO SIGNAL"; } });
    text(".board .pt, #next-dep .next-time, #next-dep .countdown", "--:--");
    text("#next-dep .next-name", "OFFLINE");
    $("#next-dep .chip").hidden = false;
    text("#next-dep .chip", "NO SIGNAL");
    text(".plat .due", "No signal from the station");
    text(".plat .next-time", "");
    $$(".plat .countdown").forEach(el => { el.hidden = true; });
    text("#status-main", "No signal from the station");
    text("#status-sub", board ? "Last board " + NB.stamp(board).slice(11, 16) : "");
    text("#info", "The station sends no data. We wait for it.");
    text("#info-n", "");
    text("#countdown", "–:––");
    text("#next-train", "");
  }

  function tick() {
    if (fmt.hm) flap($("#clock"), fmt.hm.format(RPT || Date.now()));
    const top = RPT ? { state: "live", say: $("#status").textContent } : nowTop(board);  // replay: replay.js writes the status  // the status line, the red bar, the tab title (header script): the same rule as the station
    if (top.state === "offline") return offline();
    if (dark) { dark = false; names.forEach(([el, t]) => { if (el.classList.contains("flap")) flap(el, t); else el.textContent = t; }); }
    text("#status-sub", board ? onTime + top.say : "");
    if (!board) {  // no board yet: no status duck, one neutral headline (phone), one information line (desktop)
      $("#duck-status").dataset.state = "none";
      text("#status-main", "Waiting for the board");
      text("#info", "Waiting for the board");
      return;
    }
    try {
      const now = serverNow();
      board.lines.forEach(l => { marks[l.id] = track(marks[l.id], l.last_run, l.next_run, now); });
      status(now);
      info();
      countdown(now);
      departures(now);
      trains();
    } catch (e) { console.error(e); }
  }

  async function poll() {
    if (!isNaN(AT)) return;  // replay: no live poll
    board = await NB.load() || board;  // the header script fetches and keeps the board age; keep the last good board
    if (board) { try { apply(); } catch (e) { console.error(e); } }
    tick();
  }

  // The way back to the station (header link #tostation, and Escape): go back in history to the station entry, so the
  // station comes back as it was (back-forward cache) and the view transition shrinks the hall into its departures panel.
  // With no station entry (a direct visit, or no Navigation API), the link loads the station.
  const isStation = u => { try { u = new URL(u, location.href); return u.origin === location.origin && /\/(index\.html)?$/.test(u.pathname); } catch { return false; } };
  function toStation(e) {
    const n = window.navigation, cur = n && n.currentEntry;
    const st = cur && n.entries().slice(0, cur.index).reverse().find(x => isStation(x.url));
    if (st) { if (e) e.preventDefault(); n.traverseTo(st.key); }
    else if (!e) location.href = $("#tostation").getAttribute("href");  // "./", or "./?at=T" in a replay
  }
  $("#tostation").addEventListener("click", e => { if (!(e.metaKey || e.ctrlKey || e.shiftKey || e.altKey)) toStation(e); });
  addEventListener("keydown", e => { if (e.key === "Escape" && !e.defaultPrevented) toStation(null); });
  // Input mode: the focus ring of the Station link shows for keyboard use only.
  addEventListener("keydown", e => { if (e.key === "Tab" || e.key === "Escape" || e.key === "Enter") document.documentElement.dataset.kbd = ""; }, true);
  addEventListener("pointerdown", () => { delete document.documentElement.dataset.kbd; }, true);

  // Phone: "Full map" opens the wide map in a frame that scrolls sideways.
  function fullMap(open) {
    const a = $("#fullmap");
    $("#mapframe").classList.toggle("open", open);
    $("span", a).textContent = open ? "Hide full map" : "Full map";
    a.setAttribute("aria-expanded", open);
  }
  $("#fullmap").addEventListener("click", e => {
    e.preventDefault();
    fullMap(!$("#mapframe").classList.contains("open"));
  });
  if (location.hash === "#map") fullMap(true);

  // "Other services" and "Arrivals" ship open, so the desktop shows them without this script. Phone: folded.
  const wide = matchMedia("(min-width:761px)");
  const unfold = () => $$(".fold").forEach(d => { d.open = wide.matches; });
  wide.addEventListener("change", unfold);
  unfold();

  if (isNaN(AT)) poll();
  else NB.load().then(b => import("./" + $("#top").dataset.replay).then(m => m.hall({ at: AT, base: b,
    show: (bb, t) => { board = bb; RPT = t; apply(); tick(); } }))).catch(location.replace.bind(location, "hall.html"));  // no tape or no board: the live hall
  setInterval(poll, POLL_MS);
  setInterval(() => { beat++; tick(); }, 1000);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) poll(); });
})();
