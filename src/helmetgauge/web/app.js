"use strict";
const $ = (q, el = document) => el.querySelector(q), $$ = (q, el = document) => [...el.querySelectorAll(q)];
const esc = t => String(t).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const pc = x => Math.round(x * 100) + "%", pts = x => { const v = Math.abs(Math.round(x * 100)); return v + (v === 1 ? " point" : " points"); };
const day = d => new Date(d + "T00:00").toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" });
const num = x => Math.round(x).toLocaleString("en-IN");
const view = { look: "dots", role: "all", from: null, to: null, open: null, drive: 0, drives: 2, survey: null, start: {}, last: null, passenger: "", need: { rate: 60, change: 10 } };
let S = null, STREETS = null;

async function api(path, body) {
  const opt = body === undefined ? {} : body instanceof FormData ? { method: "POST", body } : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
  const r = await fetch("/api/" + path, opt), j = await r.json().catch(() => ({}));
  if (!r.ok) throw Error(typeof j.detail === "string" ? j.detail : "That did not work. Check the boxes and try again.");
  return j;
}
const remove = async path => { const r = await fetch("/api/" + path, { method: "DELETE" }); if (!r.ok) throw Error("That could not be removed."); };
const load = async () => { S = await api("state?drives=" + view.drives); if (S.on_map) { STREETS = STREETS || drawStreets(await api("streets")); } else STREETS = null; };

const METHOD = { "checked": "computer, checked by a person", "computer only": "computer only, not checked yet", "hand count": "counted by hand" };
const about = r => `${pc(r.rate)} wear a helmet\nLikely between ${pc(r.low)} and ${pc(r.high)}\n${num(r.people)} people, ${METHOD[r.method]}`;
/* bars with an axis. The black line on a bar is the likely range. rows: { name, value, low, high, cls, id, tip } */
function chart(rows, { max = 1, fmt = pc } = {}) {
  const w = v => Math.max(0, Math.min(100, v / max * 100)).toFixed(2) + "%";
  return `<div class="chart">${rows.map(r => { const T = r.id ? "button" : "div"; return `<${T} class="row ${r.cls || ""}" ${r.id ? `data-${r.key || "open"}="${esc(r.id)}" aria-pressed="${!!r.on}"` : ""} ${r.tip ? `data-tip="${esc(r.tip)}"` : ""}><span class="name">${esc(r.name)}</span><span class="plot"><i class="fill" style="width:${w(r.value)}"></i>${r.high > r.low ? `<i class="err" style="left:${w(r.low)};width:calc(${w(r.high)} - ${w(r.low)})"></i>` : ""}</span><b>${r.none ? "–" : fmt(r.value)}</b></${T}>`; }).join("")}
    <div class="row axis" aria-hidden="true"><span></span><span class="plot">${[0, 1, 2, 3, 4].map(i => `<span style="left:${i * 25}%">${fmt(max * i / 4)}</span>`).join("")}</span><b></b></div></div>`;
}
/* four colours, darker = fewer helmets. The same in the bars and on the map. */
const LEVELS = [[.5, "l1", "Under 50%"], [.65, "l2", "50 to 64%"], [.8, "l3", "65 to 79%"], [2, "l4", "80% or more"]];
const level = r => LEVELS.find(l => Math.round(r * 100) < l[0] * 100)[1];
const rateRow = (name, r, more = {}) => ({ name, value: r.rate, low: r.low, high: r.high, none: !r.people, tip: r.people ? about(r) : "Nobody counted", cls: r.method === "computer only" ? "raw" : "", ...more });
const newest = L => L.filter(x => !x.small).pop() ?? L[L.length - 1]; /* a tiny count never replaces a good one */
const latest = p => newest(p.surveys);
const months = () => [...new Set(S.places.flatMap(p => p.surveys.map(x => x.date.slice(0, 7))))].sort();
const shown = p => newest(view.from ? p.surveys.filter(x => x.date >= view.from && x.date <= view.to) : p.surveys); /* the count to show for the chosen dates */
const raw = x => x.rates.all.method === "computer only", bare = (p, x) => p.flow * (1 - x.rates.all.rate); /* riders without a helmet in an hour */
const named = id => S.places.find(p => p.id === id)?.name ?? id;

/* ---------------- the map: a dot for each place, bigger = more riders without a helmet each hour. Streets come from the project folder. */
const MAP_W = 1000;
let mapBox = null, cam = null; /* cam: middle of the view and how many map units one pixel is */
function drawStreets(m) {
  const [s, w, n, e] = m.box, k = MAP_W / ((e - w) * 1e5), up = 1 / Math.cos((s + n) / 2 * Math.PI / 180), h = Math.round((n - s) * 1e5 * k * up);
  const line = (a, close) => { let d = ""; for (let i = 0; i < a.length; i += 2) d += (i ? "L" : "M") + (a[i] * k).toFixed(1) + " " + (h - a[i + 1] * k * up).toFixed(1); return d + (close ? "Z" : ""); };
  const path = (c, L, close) => `<path class="${c}" d="${L.map(a => line(a, close)).join("")}"/>`, r = m.roads;
  mapBox = document.createElement("div"); mapBox.className = "map"; cam = null;
  mapBox.innerHTML = `<svg role="group" aria-label="Map of the places">
    <g>${path("park", m.parks, 1) + path("water", m.water, 1) + path("r1", r[1]) + path("r2", r[2]) + path("c3", r[3]) + path("r3", r[3])}</g><g id="words"></g><g id="spots"></g></svg>
    <div class="float zoom noprint"><button data-zoom="0.7" aria-label="Zoom in">+</button><button data-zoom="1.43" aria-label="Zoom out">−</button><button data-zoom="0" aria-label="Show all places" data-tip="Show all places"><svg viewBox="0 0 16 16"><path d="M2 6V2h4M10 2h4v4M14 10v4h-4M6 14H2v-4" style="stroke:currentColor;stroke-width:1.7"/></svg></button></div>
    <span class="osm">© ${esc(m.credit.replace("Streets: ", ""))}</span>`;
  const g = $("svg", mapBox); let from = null;
  g.addEventListener("click", async e => {
    if (!view.placing || mapBox.dataset.dragged) return; e.stopPropagation();
    const r = g.getBoundingClientRect(), id = view.placing, at = STREETS.back(cam.x + (e.clientX - r.left - r.width / 2) * cam.u, cam.y + (e.clientY - r.top - r.height / 2) * cam.u);
    view.placing = null; mapBox.classList.remove("placing");
    try { await api("map", { spots: { [id]: at.map(v => v.toFixed(5)).join(", ") } }); await load(); } catch (x) { alert(x.message); } draw();
  });
  g.addEventListener("wheel", e => { e.preventDefault(); const r = g.getBoundingClientRect(); zoom(Math.exp(Math.max(-60, Math.min(60, e.deltaY)) * .006), e.clientX - r.left - r.width / 2, e.clientY - r.top - r.height / 2); }, { passive: false });
  g.addEventListener("pointerdown", e => { from = { x: e.clientX, y: e.clientY, cx: cam.x, cy: cam.y, moved: false }; });
  g.addEventListener("pointermove", e => { if (!from) return; const dx = e.clientX - from.x, dy = e.clientY - from.y; if (!from.moved && Math.hypot(dx, dy) < 4) return; if (!from.moved) { from.moved = true; g.setPointerCapture(e.pointerId); g.classList.add("drag"); } cam.x = from.cx - dx * cam.u; cam.y = from.cy - dy * cam.u; look(); });
  for (const t of ["pointerup", "pointercancel"]) g.addEventListener(t, () => { if (from?.moved) { mapBox.dataset.dragged = 1; setTimeout(() => delete mapBox.dataset.dragged); } from = null; g.classList.remove("drag"); });
  new ResizeObserver(() => { if (mapBox?.isConnected && mapBox.clientWidth) look(); }).observe(mapBox);
  const flat = a => { const o = []; for (let i = 0; i < a.length; i += 2) o.push([a[i] * k, h - a[i + 1] * k * up]); return o; };
  const long = p => p.reduce((t, q, i) => i ? t + Math.hypot(q[0] - p[i - 1][0], q[1] - p[i - 1][1]) : 0, 0);
  const names = (m.names || []).map(([name, k, a]) => { const p = flat(a); return { name, k, p, long: long(p) }; }).sort((a, b) => b.k - a.k || b.long - a.long);
  const areas = (m.areas || []).map(([name, x, y]) => ({ name, x: x * k, y: h - y * k * up }));
  return { h, names, areas, back: (x, y) => [s + (h - y) / (1e5 * k * up), w + x / (1e5 * k)], at: ([a, b]) => [(b - w) * 1e5 * k, h - (a - s) * 1e5 * k * up] };
}
let paper = null; /* the size of the map on an A4 page, while printing */
/* Street names, written along the street where it is straight enough. Worked out again when the zoom changes. */
let wordsAt = 0;
function words(force) {
  const u = cam.u; if (!force && Math.abs(u / wordsAt - 1) < .02) return; wordsAt = u;
  const used = [], out = [], clear = (P, d) => P.every(p => used.every(q => Math.abs(p[0] - q[0]) > d * u * 1.3 || Math.abs(p[1] - q[1]) > d * u));
  const strip = (x, y, a, w) => { const n = Math.ceil(w / 10), P = []; for (let i = 0; i <= n; i++) { const t = (i / n - .5) * w * u; P.push([x + t * Math.cos(a), y + t * Math.sin(a)]); } return P; };
  $$(".spot", mapBox).forEach(s => used.push(...strip(+s.dataset.x + 45 * u, +s.dataset.y, 0, 130)));
  const put = (name, x, y, a, w, c) => { const P = strip(x, y, a, w); if (!clear(P, 13)) return false; used.push(...P); out.push(`<text class="${c}" transform="translate(${x.toFixed(1)} ${y.toFixed(1)}) rotate(${(a * 180 / Math.PI).toFixed(1)}) scale(${u.toFixed(4)})" dy=".33em">${esc(name)}</text>`); return true; };
  for (const a of STREETS.areas) if (a.name.length < 24) put(a.name, a.x, a.y, 0, a.name.length * 7.6, "area");
  const seen = {};
  for (const { name, k, p, long } of STREETS.names) {
    const w = name.length * (k > 2 ? 6 : 5.6) + 8, need = w * u; if (long < need || name.length > 34) continue;
    let tries = [];
    for (let i = 0, run = 0; i < p.length - 1; run += Math.hypot(p[i + 1][0] - p[i][0], p[i + 1][1] - p[i][1]), i++) {
      let j = i + 1; while (j < p.length - 1 && Math.hypot(p[j][0] - p[i][0], p[j][1] - p[i][1]) < need) j++;
      const dx = p[j][0] - p[i][0], dy = p[j][1] - p[i][1], c = Math.hypot(dx, dy); if (c < need) break;
      const off = Math.max(...p.slice(i, j + 1).map(q => Math.abs((q[0] - p[i][0]) * dy - (q[1] - p[i][1]) * dx) / c)); if (off > 2.5 * u) continue;
      let a = Math.atan2(dy, dx); if (a > Math.PI / 2) a -= Math.PI; if (a <= -Math.PI / 2) a += Math.PI;
      for (let t = need / 2; t <= c - need / 2 + .01; t += 40 * u) tries.push([p[i][0] + dx * t / c, p[i][1] + dy * t / c, a, Math.abs(run + t - long / 2)]);
    }
    tries = tries.sort((a, b) => a[3] - b[3]).slice(0, 60);
    for (const [x, y, a] of tries) if ((seen[name] ??= []).every(q => Math.hypot(q[0] - x, q[1] - y) > 420 * u) && put(name, x, y, a, w, k > 2 ? "st3" : "st2")) seen[name].push([x, y]);
  }
  $("#words", mapBox).innerHTML = out.join("");
}
const mapSize = () => paper || [mapBox.clientWidth, mapBox.clientHeight];
addEventListener("beforeprint", () => { if (!mapBox?.isConnected) return; paper = [718, 400]; view.cam = cam; cam = null; look(); });
addEventListener("afterprint", () => { if (!paper) return; paper = null; cam = view.cam; look(); });
function fit() {
  const P = S.places.filter(p => p.spot).map(p => STREETS.at(p.spot)), X = P.map(p => p[0]), Y = P.map(p => p[1]), [W, H] = mapSize();
  const u = Math.max((Math.max(...X) - Math.min(...X)) / Math.max(W - (W < 600 ? 110 : 190), 80), (Math.max(...Y) - Math.min(...Y)) / Math.max(H - (H < 500 ? 90 : 250), 80), .35);
  cam = { x: (Math.max(...X) + Math.min(...X)) / 2, y: (Math.max(...Y) + Math.min(...Y)) / 2 + (W < 600 && !paper ? (S.places.some(latest) ? -45 : -20) : 12) * u, u, home: u }; /* on a phone, leave room for the box at the top */
}
function look() {
  const [W, H] = mapSize(), g = $("svg", mapBox); if (!W || !H) return;
  if (!cam || (cam.auto !== false && cam.size !== W + "x" + H)) { fit(); cam.size = W + "x" + H; }
  cam.u = Math.max(.12, Math.min(cam.u, MAP_W / W, STREETS.h / H)); /* never past the edge of the streets we have */
  cam.x = Math.max(W * cam.u / 2, Math.min(cam.x, MAP_W - W * cam.u / 2)); cam.y = Math.max(H * cam.u / 2, Math.min(cam.y, STREETS.h - H * cam.u / 2));
  g.setAttribute("viewBox", [cam.x - W * cam.u / 2, cam.y - H * cam.u / 2, W * cam.u, H * cam.u].map(v => v.toFixed(2)).join(" "));
  g.style.setProperty("--z", Math.max(.7, Math.min(2.2, Math.sqrt(1 / cam.u))));
  $$(".spot", g).forEach(s => s.setAttribute("transform", `translate(${s.dataset.x} ${s.dataset.y}) scale(${cam.u})`));
  $$(".spot", g).forEach(s => s.classList.toggle("left", (+s.dataset.x - cam.x) / cam.u > W / 2 - 60 - s.dataset.w * 6.6));
  words();
}
function zoom(k, dx = 0, dy = 0) { if (k > 1 && page() === "find" && cam.u >= Math.min(MAP_W / mapBox.clientWidth, STREETS.h / mapBox.clientHeight) * .999) return (zoom.far = (zoom.far ?? 0) + Math.log(k)) > .34 ? (zoom.far = 0, go("india")) : 0; zoom.far = 0; cam.auto = false; if (!k) { cam = null; return look(); } const u = cam.u; cam.u = Math.max(.12, Math.min(u * k, MAP_W / mapBox.clientWidth, STREETS.h / mapBox.clientHeight)); cam.x += dx * (u - cam.u); cam.y += dy * (u - cam.u); look(); }
const roundUp = n => { const k = 10 ** Math.floor(Math.log10(Math.max(n, 1))); return [1, 2, 4, 6, 8, 10].map(x => x * k).find(x => x >= n * .999); };
const size = (n, top) => 4 + 10 * Math.sqrt(Math.max(n, 0) / top);
const topBare = () => roundUp(Math.max(...S.places.flatMap(p => p.surveys.map(x => bare(p, x))), 1)); /* the same for every month, so dots can be compared */
/* the same circle, drawn as people: one small dot for every few riders without a helmet each hour, spread around the place. Not where each rider was. */
const each = top => [1, 2, 5, 10, 20, 50, 100].find(k => top / k <= 160) ?? 200, dotty = ranks => !ranks && view.look === "dots";
function crowd(n, top) {
  const k = Math.round(n / each(top)), m = innerWidth < 600 ? .62 : 1, r = m * (4.6 * Math.sqrt(k) + 3); let d = "";
  for (let i = 0; i < k; i++) { const a = i * 2.39996 + Math.sin(i * 12.9898) * .5, q = m * (4.6 * Math.sqrt(i + .5) + Math.sin(i * 78.233) * 1.3); d += `<circle class="dot" cx="${(q * Math.cos(a)).toFixed(1)}" cy="${(q * Math.sin(a)).toFixed(1)}" r="${m < 1 ? 1.8 : 2.6}"/>`; }
  return { r: Math.max(r, 5), d };
}
const waiting = () => S.places.filter(p => !p.surveys.length).sort((a, b) => (b.deaths ?? -1) - (a.deaths ?? -1)); /* places nobody has counted yet */
/* the stage of Find and Act. The map itself is kept between pages, so it stays where you left it. */
function mapStage(ranks) {
  if (!STREETS) return `<section class="stage"><div class="empty"><h2>See these places on a map</h2><p class="soft">Say once where each place is. The streets are saved with your project, so the map works without internet.</p><button class="main" data-do="spots">Put them on a map</button></div></section>`;
  const at = ranks ? latest : shown, Q = S.places.filter(at), X = Q.map(at), all = Q.reduce((n, p) => n + p.flow, 0), without = Q.reduce((n, p) => n + bare(p, at(p)), 0);
  return `<section class="stage" id="stage" data-ranks="${ranks ? 1 : ""}"><div class="float info"><b>${esc(S.name)}, ${X.length || waiting().length} places</b><br>${X.length ? "" : "No helmet counts added yet."}<span ${X.length ? "" : "hidden"}>Wearing a helmet: ${all ? pc(1 - without / all) : "–"}<br>Without one, each hour: ${num(without)}<span class="extra"><br>Two-wheelers counted: ${num(X.reduce((n, x) => n + x.vehicles, 0))}<br>Checked by a person: ${num(X.reduce((n, x) => n + x.checked, 0))}</span><br>${ranks || !view.from ? "Latest counts" : `Counted ${day(view.from)} to ${day(view.to)}`}</span>${X.length && waiting().length ? `<br>Not counted yet: ${waiting().length}` : ""}${S.example ? `<br><span class="soft">Example data</span>` : ""}</div>
    <div class="float legend">${mapKey(ranks)}</div></section>`;
}
const needs = n => n < 10 ? (Math.round(n * 10) / 10).toFixed(1) : num(n), needText = o => S.by_deaths ? `${needs(o.need)} in 10 years` : `${num(o.need)} an hour`;
const topNeed = ranks => ranks && S.by_deaths ? roundUp(Math.max(...S.plan.map(o => o.need), .1) * 10) / 10 : topBare();
const mapKey = ranks => { const wait = !ranks && waiting().length ? `<span><i class="wait"></i>Not counted yet</span>` : ""; if (wait && !S.places.some(latest)) return `<div class="key">${wait}</div>`; const top = topNeed(ranks), dead = ranks && S.by_deaths; return `${ranks ? `<h3>Colour</h3><div class="key"><span><i style="background:var(--no)"></i>Top ${view.drives} so far</span><span><i class="rest"></i>Can wait</span></div>` : `<h3>Wearing a helmet</h3><div class="key">${LEVELS.map(l => `<span><i class="${l[1]}"></i>${l[2]}</span>`).join("")}</div>`}${dotty(ranks) ? `<h3>One dot: ${each(top)} riders without a helmet, each hour</h3><div class="key"><span><i class="open"></i>Not checked yet</span>${wait}</div><p class="note">Dots are spread around the place where they were counted.</p>` : `<h3>${dead ? "Size: deaths helmets could prevent in 10 years" : "Size: riders without a helmet, each hour"}</h3><div class="key sizes">${[.25, .5, 1].map(k => `<span><i style="width:${2 * size(top * k, top)}px;height:${2 * size(top * k, top)}px"></i>${dead ? needs(top * k) : num(top * k)}</span>`).join("")}<span><i class="open"></i>Not checked yet</span>${wait}</div>`}`; };
/* a camera that is counting now: its picture in a corner, and a dot at its place for every rider without a helmet, as they are counted */
let LIVE = null, liveBox = null;
const here = p => LIVE && LIVE.place === p.id;
let soon = 0;
async function follow() {
  clearTimeout(soon); if (!S.live) { LIVE = liveBox = null; return; }
  let s; try { const r = await fetch("/live/api/live"); if (r.status === 404) { S.live = false; LIVE = null; liveBox?.remove(); liveBox = null; return draw(); } s = await r.json(); } catch { soon = setTimeout(follow, 2000); return; }
  const was = LIVE; LIVE = s;
  if (!liveBox) {
    const p = S.places.find(here); if (p?.spot && STREETS && mapBox) { const [X, Y] = STREETS.at(p.spot), wide = innerWidth > 820; if (!cam && mapBox.clientWidth) look(); if (cam) { cam.auto = false; cam.u = Math.min(cam.u, cam.home * .45); cam.x = X + (wide ? 190 : 0) * cam.u; cam.y = Y + (wide ? 0 : 150) * cam.u; if (mapBox.isConnected) look(); } }
    liveBox = document.createElement("div"); liveBox.className = "float livebox noprint";
    liveBox.innerHTML = `<div class="line"><b><i class="pulse"></i>${esc(named(s.place))}</b><span class="soft" data-l="status"></span></div><div class="cam"><p class="soft">Loading the helmet model. This takes a few seconds.</p></div><dl class="facts"><dt>Two-wheelers counted</dt><dd data-l="n"></dd><dt>Without a helmet</dt><dd data-l="without"></dd></dl><p class="note">On the map, <span data-l="each"></span> without a helmet so far. This is the computer's own count, so check some riders to correct it.</p><div class="acts"><a class="button main" href="/live/?save=1">Save and check</a><a class="button" href="/live/">Bigger picture</a></div>`;
  }
  const at = k => $(`[data-l=${k}]`, liveBox), t = Math.floor(s.seconds), over = s.status === "Finished" || s.status === "Stopped";
  at("status").textContent = s.error || (s.status === "Watching" ? `Live, ${Math.floor(t / 60)}:${String(t % 60).padStart(2, "0")}` : s.status); at("each").textContent = (k => k === 1 ? "one dot is one rider" : `one dot is ${k} riders`)(each(Math.max(160, s.without))); at("n").textContent = num(s.two_wheelers); at("without").textContent = num(s.without); liveBox.classList.toggle("over", over);
  const src = s.seconds > 0 ? over ? "/live/last.jpg" : "/live/view" : "", shot = $(".cam", liveBox); if (src && shot.dataset.src !== src) { shot.dataset.src = src; const i = new Image(); i.alt = "The road, with a box on each two-wheeler"; i.src = src; shot.replaceChildren(i); }
  if ($("#stage") && page() === "find") { if (!liveBox.isConnected) $("#stage").append(liveBox); if (!was || was.without !== s.without || was.status !== s.status) { liveSpot.from = (was ?? s).without; placeMap(); } }
  if (!over) soon = setTimeout(follow, 700);
}
function liveSpot(p) {
  const [X, Y] = STREETS.at(p.spot), { r, d } = crowd(LIVE.without, Math.max(160, LIVE.without)), e = LIVE.everyone, c = e.rate == null ? "l2" : level(e.rate), from = liveSpot.from ?? 0; let i = 0;
  return `<g class="spot raw live ${c} ${LIVE.status === "Watching" ? "" : "over"} ${view.open === p.id ? "on" : ""}" data-x="${X.toFixed(1)}" data-y="${Y.toFixed(1)}" data-w="${p.name.length + 8}" tabindex="0" role="button" data-open="${esc(p.id)}" aria-label="${esc(p.name)}. Counting now"><circle class="hit" r="${Math.max(r + 6, 18)}"/><circle class="ring" r="${r + 7}"/><circle class="halo" r="${r + 4}"/>${d.replace(/class="dot"/g, m => i++ >= from ? 'class="dot fresh"' : m)}<g class="to-right"><text x="${r + 12}" y="-1">${esc(p.name)}</text><text class="val" x="${r + 12}" y="12">${LIVE.status === "Watching" ? "Live: " : ""}${num(LIVE.without)} without a helmet</text></g><g class="to-left"><text x="${-r - 12}" y="-1">${esc(p.name)}</text><text class="val" x="${-r - 12}" y="12">${LIVE.status === "Watching" ? "Live: " : ""}${num(LIVE.without)} without a helmet</text></g></g>`;
}
function placeMap() {
  const stage = $("#stage"); if (!stage || !STREETS) return;
  const ranks = !!stage.dataset.ranks, at = ranks ? latest : shown, top = topNeed(ranks);
  $("#spots", mapBox).innerHTML = S.places.filter(p => p.spot && at(p) && (ranks || !here(p))).map(p => { const x = at(p), [X, Y] = STREETS.at(p.spot), n = bare(p, x), q = x.rates[ranks ? "all" : view.role], o = S.plan.find(o => o.name === p.id), C = dotty(ranks) && crowd(n, top), r = C ? C.r : size(ranks && S.by_deaths ? o?.need ?? 0 : n, top);
    const value = ranks && o ? needText(o) : q.people ? pc(q.rate) : "–", name = (ranks && o ? o.rank + ". " : "") + p.name;
    return { r, html: `<g class="spot ${ranks ? "" : level(q.rate)} ${raw(x) ? "raw" : ""} ${ranks && o?.advice === "wait" ? "rest" : ""} ${view.open === p.id ? "on" : ""}" data-x="${X.toFixed(1)}" data-y="${Y.toFixed(1)}" data-w="${name.length}" tabindex="0" role="button" data-open="${esc(p.id)}" aria-label="${esc(name + ". " + about(q))}" data-tip="${esc(`${p.name}\n${about(q)}\nAbout ${num(n)} riders without a helmet each hour`)}">
      <circle class="hit" r="${Math.max(r + 6, 16)}"/><circle class="halo" r="${r + 4}"/>${C ? C.d : `<circle class="dot" r="${r}"/>`}<g class="to-right"><text x="${r + 8}" y="-1">${esc(name)}</text><text class="val" x="${r + 8}" y="12">${value}</text></g><g class="to-left"><text x="${-r - 8}" y="-1">${esc(name)}</text><text class="val" x="${-r - 8}" y="12">${value}</text></g></g>` }; }).sort((a, b) => b.r - a.r).map(d => d.html).join("") + (ranks ? "" : waiting().filter(p => p.spot && !here(p)).map(p => { const [X, Y] = STREETS.at(p.spot);
    return `<g class="spot wait ${view.open === p.id ? "on" : ""}" data-x="${X.toFixed(1)}" data-y="${Y.toFixed(1)}" data-w="${p.name.length}" tabindex="0" role="button" data-open="${esc(p.id)}" aria-label="${esc(p.name)}. Not counted yet" data-tip="${esc(`${p.name}\nNot counted yet${p.why ? "\n" + p.why : ""}`)}"><circle class="hit" r="16"/><circle class="halo" r="11"/><circle class="dot" r="7"/><g class="to-right"><text x="12" y="4">${esc(p.name)}</text></g><g class="to-left"><text x="-12" y="4">${esc(p.name)}</text></g></g>`; }).join("") + S.places.filter(p => p.spot && here(p)).map(liveSpot).join(""));
  if (liveBox && !ranks && !liveBox.isConnected) stage.append(liveBox);
  stage.prepend(mapBox); look(); words(true);
}
function askSpots() {
  say(`<h2>Where are these places?</h2><p style="margin-top:10px">In Google Maps, right-click the spot and click the two numbers to copy them. Paste them here.</p>
  <form id="spots">${S.places.map(p => `<label>${esc(p.name)}<input name="${esc(p.id)}" value="${p.spot ? p.spot.join(", ") : ""}" placeholder="12.9716, 77.5946" autocomplete="off"></label>`).join("")}
  <p class="soft small">The streets are fetched once from OpenStreetMap. Only the edges of the area are sent. Your counts and pictures stay on this computer.</p>
  <p class="error" hidden></p><div class="actions"><button type="button" data-do="close">Cancel</button><button class="main">Show the map</button></div></form>`);
}

/* ---------------- Find */
/* one map at two sizes: all of India, and your own places. Zooming out past the city opens India; the pin on India opens the city. */
const levels = now => pick("level", now, [["india", "All India"], ["city", S.name]]);
const pick = (name, now, L) => `<div class="seg" role="group">${L.map(([v, t]) => `<button data-${name}="${esc(v)}" aria-pressed="${now === v}">${t}</button>`).join("")}</div>`;
const foot = () => `<p class="foot">${S.note ? esc(S.note) + "<br>" : ""}It counts. It reads no number plates, names nobody and fines nobody. Everything stays on this computer.</p>`;
const blank = (h, t, b) => `<section class="stage"><div class="empty"><h2>${h}</h2><p class="soft">${t}</p>${b}</div></section><section class="panel"></section>`;
function find() {
  const M = months(), k = view.role, all = S.places.flatMap(p => p.surveys.map(x => x.date)).sort(), none = S.places.filter(p => p.surveys.length && !shown(p));
  const P = S.places.filter(shown).sort((a, b) => shown(a).rates[k].rate - shown(b).rates[k].rate);
  const W = waiting();
  if (!all.length && !W.length) return blank("Start with one count", "Add pictures or video from a street camera, or a count made by hand.", `<ol class="steps"><li><b>Find</b>See where riders go without helmets</li><li><b>Check</b>Correct the computer on a few riders</li><li><b>Act</b>Choose where the next drive goes</li><li><b>Prove</b>Count again and see if it worked</li></ol><button class="main" data-do="add">Add a count</button> <button data-do="list">Add a list of places</button><p class="soft small">To look around first, run <code>helmetgauge demo</code>. It opens an example city.</p>`);
  if (![...P, ...W].some(p => p.id === view.open)) view.open = (P[0] ?? W[0])?.id ?? null;
  const now = P.find(p => p.id === view.open), soon = W.length ? `<div class="box"><h3>Not counted yet</h3><div class="todo">${W.map(p => `<button data-open="${esc(p.id)}" aria-pressed="${p.id === view.open}"><span>${esc(p.name)}</span>${p.deaths ? `<span class="soft">${p.deaths} killed</span>` : ""}</button>`).join("")}</div></div>` : "";
  if (!all.length) return mapStage(false) + `<section class="panel"><h1>Places to count</h1>${levels("city")}${soon}${uncounted(W.find(p => p.id === view.open))}${foot()}</section>`;
  return mapStage(false) + `<section class="panel"><h1>Helmet use by place</h1>${levels("city")}
    <div class="box grey"><h3>Filters</h3>${pick("role", k, [["all", "Everyone"], ["driver", "Drivers"], ["passenger", "Passengers"]])}${STREETS ? pick("look", view.look, [["dots", "Dots on the map"], ["circles", "Circles"]]) : ""}${all.length ? `<div class="dates"><label>From<input type="date" id="from" value="${view.from ?? all[0]}"></label><label>To<input type="date" id="to" value="${view.to ?? all[all.length - 1]}"></label></div>${M.length > 1 && M.length < 5 ? pick("month", view.from ? view.from.slice(0, 7) + view.to.slice(0, 7) : "", [["", "All dates"], ...M.map(m => [m + m, new Date(m + "-01T00:00").toLocaleDateString("en-IN", { month: "short", year: "numeric" })])]) : view.from ? `<button class="link" data-month="">All dates</button>` : ""}` : ""}</div>
    <div class="box"><h3>Wearing a helmet</h3>${P.length ? "" : `<p>No counts on these dates.</p>`}${none.length && P.length ? `<p class="note">No count on these dates: ${esc(none.map(p => p.name).join(", "))}.</p>` : ""}${!P.length ? "" : chart(P.map(p => rateRow(p.name, shown(p).rates[k], { id: p.id, on: p.id === view.open, cls: level(shown(p).rates[k].rate) + (raw(shown(p)) ? " raw" : "") })))}<p class="note">Black line: likely range (95%). Striped bar: not checked by a person yet.</p></div>
    ${now ? detail(now, P[0].id === view.open) + soon : soon + (W.length && view.open ? uncounted(W.find(p => p.id === view.open)) : "")}${STREETS ? `<div class="box phoneonly">${mapKey()}</div>` : ""}${foot()}</section>`;
}
const uncounted = p => `<div class="box" id="place"><h2>${esc(p.name)}</h2>${p.why ? `<p class="soft">${esc(p.why)}</p>` : ""}
    <p>No helmet count here yet. A 30 minute hand count, or a video, gives the first answer.</p>${p.deaths != null ? `<dl class="facts"><dt>Riders killed here in 3 years</dt><dd>${p.deaths}</dd></dl>` : ""}
    <div class="acts"><button class="main" data-count="${esc(p.id)}">Add a count</button>${STREETS && !p.spot ? `<button data-place="${esc(p.id)}">Put it on the map</button>` : ""}<button class="link" data-edit="${esc(p.id)}">Edit</button></div></div>`;
function detail(p, lowest) {
  const s = shown(p), q = s.rates;
  return `<div class="box" id="place"><div class="line"><h2>${esc(p.name)}</h2>${lowest ? `<span class="soft">Lowest</span>` : ""}</div>
    <p class="soft">${raw(s) ? `Counted ${day(s.date)}. Nobody has checked it yet, so check some riders before you act on it.` : s.kind === "hand" ? `Counted by hand, ${day(s.date)}.` : `Counted ${day(s.date)}. ${s.checked} of ${s.vehicles} two-wheelers checked by a person.`}</p>
    <dl class="facts"><dt>Drivers</dt><dd>${q.driver.people ? pc(q.driver.rate) : "None seen"}</dd><dt>Passengers</dt><dd>${q.passenger.people ? pc(q.passenger.rate) : "None seen"}</dd><dt>Riders in an hour${p.measured ? "" : " (your guess)"}</dt><dd>${num(p.flow)}</dd><dt>Without a helmet in an hour</dt><dd>${num(bare(p, s))}</dd></dl>
    ${p.surveys.length > 1 ? `<h3>Each count</h3>${chart(p.surveys.map(x => rateRow(new Date(x.date + "T00:00").toLocaleDateString("en-IN", { day: "numeric", month: "short" }), x.rates[view.role], { cls: level(x.rates[view.role].rate) + (raw(x) ? " raw" : "") })))}` : ""}
    ${latest(p) !== p.surveys[p.surveys.length - 1] ? `<p class="note">The count on ${day(p.surveys[p.surveys.length - 1].date)} saw fewer than 30 people. That is too few, so the one before it is used.</p>` : s.small ? `<p class="note">Fewer than 30 people were counted. Add more pictures or video before you trust this.</p>` : ""}
    ${s.dark ? `<p class="error">Filmed in the dark. The computer misses many riders at night, so riders per hour is too low. Count by day if you can.</p>` : ""}
    ${STREETS && view.placing === p.id ? `<p><b>Now click the map where ${esc(p.name)} is.</b></p>` : ""}
    <div class="acts">${STREETS && !p.spot ? `<button class="main" data-place="${esc(p.id)}">Put it on the map</button>` : ""}${s.kind === "camera" ? `<button class="${raw(s) ? "main" : ""}" data-check="${esc(s.id)}">${s.checked ? "Check more riders" : "Check riders"}</button>` : ""}<button data-plan="${esc(p.id)}">Plan a drive</button><button class="link" data-edit="${esc(p.id)}">Edit</button></div></div>`;
}

/* ---------------- Check */
let C = null;
async function openCheck(id) {
  const all = S.places.flatMap(p => p.surveys).filter(s => s.kind === "camera");
  if (!all.length) { C = null; return; }
  id = id || view.survey || (all.find(s => s.rates.all.method === "computer only") || all[0]).id;
  view.survey = id; C = await api("check/" + id); view.start[id] ??= C.survey.rates.all; view.last = null;
}
function check() {
  if (!C) return blank("Nothing to check yet", "When you add pictures or video, some of the riders come up here. Your answers correct the computer.", `<button class="main" data-do="add">Add a count</button>`);
  const s = C.survey, r = s.rates.all, st = view.start[s.id], all = S.places.flatMap(p => p.surveys).filter(x => x.kind === "camera");
  const wide = Math.round((r.high - r.low) * 50), was = Math.round((st.high - st.low) * 50), left = Math.max(0, 30 - s.checked), moved = st.low !== r.low || st.high !== r.high;
  return `<section class="stage photo">${C.unit ? `<img src="/api/picture/${encodeURIComponent(C.unit.img)}" alt="A two-wheeler to check">${s.own ? "" : `<p class="cap">${esc(S.credit)}</p>`}` : `<p>Every two-wheeler here is checked. The range cannot get smaller without more pictures.</p>`}</section>
  <section class="panel"><h1>Check the computer</h1>
    <div class="box grey"><label>Place and day<select id="pick">${all.map(x => `<option value="${esc(x.id)}" ${x.id === s.id ? "selected" : ""}>${esc(named(x.place))}, ${day(x.date)}${x.checked ? "" : " (not checked)"}</option>`).join("")}</select></label></div>
    ${C.unit ? `<div class="box"><h3>Passenger</h3>${pick("pas", view.passenger, [["", "None"], ["H", "Helmet"], ["N", "No helmet"], ["U", "Can't tell"]])}
      <h3>Driver</h3><div class="answers"><button data-label="H">Helmet <kbd>1</kbd></button><button data-label="N">No helmet <kbd>2</kbd></button><button data-label="U">Can't tell <kbd>3</kbd></button><button data-label="-">Not a rider <kbd>4</kbd></button></div>
      <p class="note">Caps, turbans and scarves are "No helmet". Parked bikes, cycles and people walking are "Not a rider".</p>
      <p class="note line"><span>Set the passenger first (P). The driver answer moves on.</span>${view.last ? `<button class="link" data-do="undo">Undo</button>` : ""}</p></div>` : ""}
    <div class="box"><h3>Wearing a helmet at ${esc(named(s.place))}</h3>${chart([...(moved ? [rateRow("At the start", st, { cls: "past" })] : []), rateRow("Now", r, { cls: level(r.rate) + (r.method === "computer only" ? " raw" : "") })])}
      <p class="note">Black line: likely range (95%), ${pc(r.low)} to ${pc(r.high)}.</p>
      <p aria-live="polite">${left ? `<b>${s.checked}</b> checked. After ${left} more, the computer's mistakes get corrected for everyone.` : `<b>${s.checked}</b> checked. ${pc(st.rate) !== pc(r.rate) ? `Your answers moved the rate from ${pc(st.rate)} to <b>${pc(r.rate)}</b>. ` : ""}The count is good to about <b>${wide}</b> points either way${was > wide ? `, down from ${was}` : ""}.${C.unit ? more(r) : ""}`}</p></div>
    <p class="foot">Riders are picked by chance, unsure ones more often. That keeps the corrected count fair.</p>${foot()}</section>`;
}
/* Which would help now: more checks, or more pictures? se_all is the doubt left if every vehicle were checked. */
function more(r) {
  if (r.se_all == null) return "";
  const best = Math.max(1, Math.round((r.high - r.low) * 50 * Math.min(1, r.se_all / r.se)));
  return r.se_all / r.se > .8 ? ` More checks will hardly help now. To be surer, add more pictures or video from here.`
    : ` Checking them all would bring it to about ${best}.`;
}
async function answer(label) {
  if (!C?.unit) return;
  const uid = C.unit.id, full = label === "-" ? "-" : label + view.passenger;
  const n = await api(`check/${C.survey.id}/${uid}`, { label: full });
  view.last = uid; view.passenger = ""; C = n; await load(); draw();
}

/* ---------------- Act */
const WORDS = { "drive here next": ["go", "Drive here next"], "check first": ["more", "Check the count first"], "count more first": ["more", "Count more first"], "wait": ["", "Can wait"] };
/* what a drive could be worth. Sums on this place's own numbers, not a forecast. */
function gain(o) {
  const p = S.places.find(p => p.id === o.name), r = latest(p).rates.all.rate, up = Math.min(.1, 1 - r); if (up < .03) return "";
  return `<div class="box"><h3>If helmet use at ${esc(p.name)} rises by ${pts(up)}</h3><dl class="facts"><dt>More riders in helmets, each hour</dt><dd>${num(p.flow * up)}</dd><dt>Rider deaths to expect on this road</dt><dd>−${pc(.42 * up / (1 - .42 * r))}</dd>${S.by_deaths ? `<dt>Which is, in 10 years, about</dt><dd>${needs(o.need * up / (1 - r))} fewer</dd>` : ""}</dl><p class="note">An example, not a promise. A helmet cuts a rider's risk of dying in a crash by about 42% (Cochrane review, 2008).</p></div>`;
}
function act() {
  const L = S.plan; if (!L.length) return blank("No places to compare yet", "Add a count for two or more places, and this page suggests where the next drive should go.", `<button class="main" data-do="add">Add a count</button>`);
  const go = L.filter(o => o.advice === "drive here next"), first = L[0].advice === "check first", top = roundUp(Math.max(...L.map(o => o.high)));
  const sure = o => o.chance > .995 ? "&gt;99%" : o.chance < .01 ? "&lt;1%" : Math.round(o.chance * 100) + "%";
  return mapStage(true) + `<section class="panel"><h1>Where to go next</h1>
    <div class="box grey"><h3>Drives I can run</h3><div class="noprint">${pick("drives", view.drives, [[1, "1"], [2, "2"], [3, "3"]])}</div><p class="printonly">${view.drives}</p></div>
    <div class="box"><h2>${go.length ? "Go to " + go.map(o => esc(named(o.name))).join(" and ") + " next" : first ? `${esc(named(L[0].name))} looks worst, but check the count first` : "Too close to call. Count more first"}</h2>
      ${go.map(o => o.focus ? `<p>${esc(named(o.name))}: speak to ${o.focus} first.</p>` : "").join("")}
      ${first || go.length ? `<div class="acts noprint">${first ? `<button class="main" data-check="${esc(L[0].survey)}">Check ${esc(named(L[0].name))}</button>` : ""}${go.map(o => `<button class="${first ? "" : "main"}" data-plan="${esc(o.name)}" data-with="${esc(o.compare_with ?? "")}">${S.drives.some(d => d.place === o.name && !d.after) ? "Drive planned: " : "Plan "}${esc(named(o.name))}</button>`).join("")}</div>` : ""}</div>
    ${gain(L.find(o => o.name === view.open) ?? L[0])}
    <div class="box"><h3>${S.by_deaths ? "Rider deaths that helmets could prevent in 10 years" : "Riders without a helmet, each hour"}</h3>${chart(L.map(o => ({ name: `${o.rank}. ${named(o.name)}`, value: o.need, low: o.low, high: o.high, id: o.name, on: view.open === o.name, cls: "bare " + (o.advice === "wait" ? "rest " : "") + (raw(latest(S.places.find(p => p.id === o.name))) ? "raw" : ""), tip: S.by_deaths ? `About ${needs(o.need)} deaths in 10 years would not happen if every rider here wore a helmet\nLikely between ${needs(o.low)} and ${needs(o.high)}` : `About ${num(o.need)} riders without a helmet each hour\nLikely between ${num(o.low)} and ${num(o.high)}` })), { max: top, fmt: S.by_deaths ? needs : num })}<p class="note">Black line: likely range. Striped bar: not checked by a person yet.${S.by_deaths ? " Uses riders killed at each place, its traffic and its helmet rate. A few deaths can be chance, so each record is balanced against what its traffic suggests." : ` Know how many riders were killed at these places? Add it under <b>Edit</b> on the Find page, and this list ranks by deaths helmets could prevent.`}</p></div>
    <div class="box"><h3>What to do</h3><table><thead><tr><th>Place</th><th class="r">In top ${view.drives}</th><th>Advice</th></tr></thead><tbody>${L.map(o => `<tr><td>${esc(named(o.name))}</td><td class="r">${sure(o)}</td><td>${{ "check first": "Check first" }[o.advice] || WORDS[o.advice][1]}</td></tr>`).join("")}</tbody></table><p class="note">“In top ${view.drives}” is the chance that the place really belongs there. Traffic is ${S.places.every(p => p.measured) ? "measured from video or hand counts" : "your own guess until a video or hand count has measured it"}.</p></div>
    ${STREETS ? `<div class="box phoneonly">${mapKey(true)}</div>` : ""}${foot()}</section>`;
}

/* ---------------- Prove */
const VERDICT = { rose: ["yes", "Helmet use rose"], fell: ["no", "Helmet use fell"], "too small to tell": ["", "Too small to tell"] };
/* the rise that the drive itself made, against a line at no change */
function effect(r) {
  const top = Math.max(20, Math.ceil(Math.max(Math.abs(r.low), Math.abs(r.high)) * 10) * 10), x = v => ((v * 100 / top + 1) * 50).toFixed(2) + "%", s = v => (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v);
  const say = r.verdict === "too small to tell" ? "The line crosses “no change”, so the drive may have done nothing. It is too early to say." : `The whole line is ${r.verdict === "rose" ? "above" : "below"} “no change”, so this is very unlikely to be luck.`;
  return `<div class="box"><h3>Change in helmet use, in points${r.others ? ", after taking off the change elsewhere" : ""}</h3><div class="effect"><i class="zero"></i><i class="err" style="left:${x(r.low)};width:calc(${x(r.high)} - ${x(r.low)})"></i><i class="mark" style="left:${x(r.net)}"></i>${[-1, -.5, 0, .5, 1].map(k => `<span style="left:${(k + 1) * 50}%">${k ? s(top * k) : "No change"}</span>`).join("")}</div><p>${say}</p></div>`;
}
function behind(d) {
  const L = d.counts.map((c, i) => [c.name, i % 2 ? "After" : "Before", c.survey]);
  return `<div class="box"><h3>The counts behind this</h3><div class="wide"><table class="full"><thead><tr><th>Place</th><th>Count</th><th>Day</th><th class="r">Two-wheelers</th><th class="r">Checked by a person</th><th class="r">Wearing a helmet</th><th class="r">Likely range</th></tr></thead><tbody>${L.map(([name, w, x]) => { const q = x.rates.all; return `<tr><td>${esc(name)}</td><td>${w}</td><td class="nowrap">${day(x.date)}</td><td class="r">${num(x.vehicles)}</td><td class="r">${x.kind === "hand" ? "By hand" : num(x.checked)}</td><td class="r">${pc(q.rate)}</td><td class="r">${pc(q.low)} to ${pc(q.high)}</td></tr>`; }).join("")}</tbody></table></div></div>`;
}
function proof(d) {
  const r = d.result, head = `<p class="soft">${S.example ? "Example data. " : ""}Drive on ${day(d.date)}</p>`;
  if (!r) return `<h1>${esc(d.name)}: waiting for a second count</h1>${head}<p class="lead">Count ${esc(d.name)}${d.others.length ? " and " + d.others.map(o => esc(named(o))).join(", ") : ""} again after the drive. Use the same hours and the same day of the week.</p>${d.before ? `<div class="box"><h3>Wearing a helmet at ${esc(d.name)}</h3>${chart([rateRow("Before", d.before.rates.all, { cls: "past" })])}</div>` : ""}`;
  const b = d.before.rates.all, a = d.after.rates.all, sign = x => (x < 0 ? "−" : "+") + Math.abs(Math.round(x * 100));
  const text = r.verdict === "too small to tell"
    ? `The change could be anything from ${r.low < 0 ? "a fall of " + pts(r.low) : "a rise of " + pts(r.low)} to a rise of ${pts(r.high)}. This count can only notice changes of about ${pts(r.smallest_seen)} or more.${
      r.needs_check || Math.round(r.smallest_if_all_checked * 100) >= Math.round(r.smallest_seen * 100) ? "" : r.smallest_if_all_checked / r.smallest_seen > .8 ? " More checks will hardly help. Next time, take more pictures or video." : ` Checking every two-wheeler you already have would bring that down to about ${pts(r.smallest_if_all_checked)}.`}`
    : `The ${r.verdict === "rose" ? "rise" : "fall"} is bigger than chance${r.others ? ", and bigger than the change at the places with no drive" : ""}.`;
  const ba = (t, x, y) => `<div class="box"><h3>${t}</h3>${chart([rateRow("Before", x, { cls: "past" }), rateRow("After", y)])}</div>`;
  return `<h1>${esc(d.name)}: ${VERDICT[r.verdict][1].toLowerCase()}</h1>${head}<p class="lead">${text}</p>
    ${r.needs_check ? `<p class="error">One of these counts was never checked by a person. Check it before you share this.</p>` : ""}${d.before.dark !== d.after.dark ? `<p class="error">One count was filmed in the dark and the other by day. Other people ride at night, so this may not be the drive. Count both at the same time of day.</p>` : ""}${r.others ? "" : `<p class="soft">No comparison place was counted, so something else may have caused this.</p>`}
    <div class="nums"><div><b>${pc(b.rate)} to ${pc(a.rate)}</b><p>Wearing a helmet, before and after</p></div><div><b>${sign(r.net)} points</b><p>${r.others ? "After taking off the change elsewhere. " : ""}Likely ${sign(r.low)} to ${sign(r.high)}</p></div>${r.verdict === "rose" ? `<div><b>−${pc(r.deaths_cut)}</b><p>Rider deaths to expect on this road, if it lasts. Likely ${pc(r.deaths_cut_low)} to ${pc(r.deaths_cut_high)}</p></div>` : ""}</div>
    <div class="pair">${ba(esc(d.name) + ", with a drive", b, a)}${d.other_rates.map(o => ba(esc(o.name) + ", no drive", o.before, o.after)).join("")}</div>
    ${effect(r)}${behind(d)}
    <p class="note">Black line: likely range (95%).${r.verdict === "rose" ? " Deaths: a helmet cuts a rider's risk of dying in a crash by about 42% (Cochrane review, 2008)." : ""}</p>`;
}
function prove() {
  const D = S.drives, done = D.filter(d => d.result), rose = done.filter(d => d.result.verdict === "rose").length; view.drive = Math.min(view.drive, Math.max(D.length - 1, 0));
  return `<section class="stage report">${D.length ? proof(D[view.drive]) : `<div class="empty"><h2>No drives yet</h2><p class="soft">Add a drive, then count again after it. This page says if helmet use really rose, or if it is too early to tell.</p><button class="main" data-do="drive">Add a drive</button></div>`}</section>
  <section class="panel noprint"><h1>Did the drive work?</h1>
    ${D.length ? `<div class="box"><h3>${done.length ? `${rose} of ${done.length} ${done.length === 1 ? "drive" : "drives"} clearly raised helmet use` : "Drives"}</h3>
      ${D.length ? `<div class="list">${D.map((d, i) => `<button data-drive="${i}" aria-pressed="${i === view.drive}"><b>${esc(d.name)}</b><span>${d.result ? VERDICT[d.result.verdict][1] : "Waiting for a second count"}</span><span class="soft">${day(d.date)}</span></button>`).join("")}</div>` : ""}
      <p class="note">A rise only counts when it is bigger than chance, and bigger than at a similar place with no drive.</p><div class="acts"><button data-do="drive">Add a drive</button>${D.length ? `<button class="link" data-drop="${view.drive}">Remove this drive</button>` : ""}</div></div>` : ""}
    <div class="box grey"><h3>How many riders must I count?</h3><label><span>Wearing a helmet now <output id="o1"></output></span><input type="range" id="n1" min="10" max="90" step="5" value="${view.need.rate}"></label>
      <label><span>Rise I want to be able to see <output id="o2"></output></span><input type="range" id="n2" min="3" max="25" value="${view.need.change}"></label><div id="needed" aria-live="polite"></div></div>${foot()}</section>`;
}
async function needed() {
  if (!$("#n1")) return;
  const a = view.need.rate = +$("#n1").value; const b = view.need.change = Math.min(+$("#n2").value, 97 - a);
  $("#o1").textContent = a + "%"; $("#o2").textContent = b + " points";
  const r = await api(`need?rate=${a / 100}&change=${b / 100}`);
  if ($("#needed")) $("#needed").innerHTML = `<dl class="facts"><dt>Pictures checked by a person</dt><dd>${num(r.checks)}</dd><dt>Riders on video, about</dt><dd>${num(r.film)}</dd><dt>Or counted by hand at the road</dt><dd>${num(r.by_hand)}</dd></dl><p class="note">Do this before, and again after, at the drive place and at one comparison place. It gives an 80% chance to notice a real rise from ${a}% to ${a + b}%. A smaller rise needs many more riders.</p>`;
}

/* ---------------- adding things */
const killed = d => d.get("deaths") === "" ? null : +d.get("deaths");
const box = $("#dialog"), close = () => box.close();
const say = html => { box.innerHTML = html; if (!box.open) box.showModal(); };
function addList() {
  say(`<h2>Add a list of places</h2><p style="margin-top:10px">Start from the danger spots you already know, such as the police list of accident spots. They show on the map as not counted yet.</p>
  <form id="list"><label>List (CSV)<input type="file" name="file" accept=".csv,text/csv" required></label>
  <p class="soft small">First line: <code>place,spot,riders_killed,why</code>. Only the place name is needed. Spot is a Google Maps link, or two numbers in quotes: "12.9716, 77.5946". Riders killed means on two-wheelers, in the last 3 years.</p>
  <p class="error" hidden></p><div class="actions"><button type="button" data-do="close">Cancel</button><button class="main">Add places</button></div></form>`);
}
function addCount(at) {
  const places = S.places.map(p => `<option value="${esc(p.id)}" ${p.id === at ? "selected" : ""}>${esc(p.name)}</option>`).join("");
  say(`<h2>Add a count</h2><div class="seg" style="margin-top:14px"><button data-tab="cam" aria-pressed="true">Pictures or video</button><button data-tab="hand" aria-pressed="false">Hand count</button></div>
  <form id="cam"><label>Place<select name="place">${places}<option value="+">A new place</option></select></label>
    <div class="split"><label data-new hidden>Name<input name="name" maxlength="80"></label><label data-flow hidden>Riders in an hour<input name="flow" type="number" min="1" placeholder="Your best guess"></label></div>
    <label data-new hidden>Riders killed here in the last 3 years, if you know<input name="deaths" type="number" min="0" max="1000" data-free placeholder="From police records"></label>
    <p class="soft small" data-flow hidden>A guess is fine. A video of 5 minutes or more, or a hand count, replaces it with a real number.</p>
    <label>Day of the pictures<input type="date" name="day" value="${S.today}" required></label>
    <label>Pictures or video<input type="file" name="files" accept="image/*,video/*" multiple required></label>
    <p class="soft small">${S.can_see ? "They stay on this computer. Expect a few seconds for each picture." : "The camera reader is not installed. Run <b>uv sync --extra vision</b> first. Hand counts work without it."}</p>
    <p class="error" hidden></p><div class="actions"><button type="button" data-do="close">Cancel</button><button class="main" ${S.can_see ? "" : "disabled"}>Count helmets</button></div></form>
  <form id="hand" hidden><p>Count at the roadside with the <a href="/tally.html" target="_blank">tally page</a>, then add its file here. <button type="button" class="link" data-do="list">Add a list of places instead</button></p>
    <label>Day of the count<input type="date" name="day" value="${S.today}" required></label><label>Tally file (CSV)<input type="file" name="file" accept=".csv,text/csv" required></label>
    <p class="error" hidden></p><div class="actions"><button type="button" data-do="close">Cancel</button><button class="main">Add hand count</button></div></form>`);
  const sel = $("select[name=place]", box), flip = () => { const on = sel.value === "+"; $$("[data-new]", box).forEach(e => e.hidden = !on); $$("[data-new] input", box).forEach(e => e.required = on && !("free" in e.dataset)); const ask = on || !!S.places.find(p => p.id === sel.value)?.unknown; $$("[data-flow]", box).forEach(e => e.hidden = !ask); $("[name=flow]", box).required = ask; }; sel.onchange = flip; flip();
}
function editPlace(id) {
  const p = S.places.find(p => p.id === id);
  say(`<h2>Edit ${esc(p.name)}</h2><form id="edit" data-id="${esc(id)}"><label>Name<input name="name" maxlength="80" value="${esc(p.name)}" required></label>
  <label>Riders in an hour<input name="flow" type="number" min="1" value="${Math.round(p.flow)}" ${p.measured ? "readonly" : ""} required></label>${p.measured ? `<p class="soft small">Measured from your longest recent count, so it cannot be typed.</p>` : ""}
  <label>Riders killed here in the last 3 years, if you know<input name="deaths" type="number" min="0" max="1000" value="${p.deaths ?? ""}" placeholder="From police records"></label><p class="soft small">Drivers and passengers of two-wheelers. Leave it empty if nobody has looked it up. 0 means none.</p>
  ${p.surveys.length ? `<fieldset class="counts"><legend>Counts</legend>${p.surveys.map(x => `<div><span>${day(x.date)}, ${num(x.vehicles)} two-wheelers${x.kind === "hand" ? ", by hand" : ""}</span><button type="button" class="link" data-gone="${esc(x.id)}" data-checked="${x.checked}">Remove</button></div>`).join("")}</fieldset>` : ""}
  <p class="error" hidden></p><div class="actions"><button type="button" class="link danger" data-goneplace="${esc(id)}">Remove place</button><button type="button" data-do="spots">Change map</button><button type="button" data-do="close">Cancel</button><button class="main">Save</button></div></form>`);
}
function askWatch() {
  say(`<h2>Watch a road</h2><p style="margin-top:10px">See the riders being counted, then save the count to a place.</p>
  <form id="watch"><label>A video<input type="file" name="file" accept="video/*"></label>
  <label>Or a camera<input name="source" placeholder="0, or paste a camera link" autocomplete="off"></label>
  <label>Where is it?<select name="place">${S.places.map(p => `<option value="${esc(p.id)}" ${p.id === view.open ? "selected" : ""}>${esc(p.name)}</option>`).join("")}<option value="" ${S.places.length ? "" : "selected"}>I will say later</option></select></label><p class="soft small">0 is the camera in this computer. A street camera or a phone camera app has its own link, often starting with rtsp:// or ending in /video. YouTube links do not work. Everything stays on this computer.</p>
  ${S.can_see ? "" : `<p class="error">The camera reader is not installed. Run uv sync --extra vision first.</p>`}
  <p class="error" data-err hidden></p><div class="actions"><button type="button" data-do="close">Cancel</button><button class="main" ${S.can_see ? "" : "disabled"}>Start watching</button></div></form>`);
}
function addDrive(place, other) {
  say(`<h2>Plan a drive</h2><form id="drive"><label>Place<select name="place">${S.places.map(p => `<option value="${esc(p.id)}" ${p.id === place ? "selected" : ""}>${esc(p.name)}</option>`).join("")}</select></label>
  <label>Day of the drive<input type="date" name="date" value="${S.today}" required></label>
  <fieldset style="border:0;padding:0;margin:0;display:grid;gap:8px"><legend style="font-weight:650;margin-bottom:6px">Places with no drive, to compare with</legend>${S.places.map(p => `<label class="tick"><input type="checkbox" name="others" value="${esc(p.id)}" ${p.id === other ? "checked" : ""}>${esc(p.name)}</label>`).join("")}</fieldset>
  <p class="soft small">Comparing with a similar place shows whether the drive did it, or something else such as weather or a festival.</p>
  <p class="error" hidden></p><div class="actions"><button type="button" data-do="close">Cancel</button><button class="main">Save drive</button></div></form>`);
}
box.addEventListener("submit", async e => {
  e.preventDefault(); const f = e.target, d = new FormData(f), err = $("[data-err]", f) || $(".error", f); err.hidden = true;
  try {
    if (f.id === "hand") { await api("tally", d); await load(); close(); go("find"); }
    if (f.id === "list") {
      const b = $(".main", f); b.disabled = true; b.textContent = "Adding...";
      try { const r = await api("list", d); STREETS = null; cam = null; await load(); go("find"); if (r.no_map) throw Error(r.no_map); close(); } finally { b.disabled = false; b.textContent = "Add places"; }
    }
    if (f.id === "watch") {
      if (!d.get("file")?.size) d.delete("file");
      if (!d.get("file") && !d.get("source").trim()) throw Error("Choose a video or a camera.");
      await api("watch", d); const p = S.places.find(p => p.id === d.get("place")); if (!STREETS || !p?.spot) { location.href = "/live/"; return; }
      await load(); LIVE = null; liveBox?.remove(); liveBox = null; liveSpot.from = 0; view.open = p.id; close(); if (page() === "find") draw(); go("find"); follow();
    }
    if (f.id === "spots") {
      const b = $(".main", f); b.disabled = true; b.textContent = "Getting the streets...";
      try { await api("map", { spots: Object.fromEntries(d) }); } finally { b.disabled = false; b.textContent = "Show the map"; }
      STREETS = null; await load(); close(); draw();
    }
    if (f.id === "edit") { const p = S.places.find(p => p.id === f.dataset.id); await api("places/" + p.id, { name: d.get("name"), flow: +d.get("flow"), deaths: killed(d) }); await load(); close(); draw(); }
    if (f.id === "drive") { await api("drives", { place: d.get("place"), date: d.get("date"), others: d.getAll("others") }); await load(); view.drive = S.drives.length - 1; close(); go("prove"); }
    if (f.id === "cam") {
      if (d.get("place") === "+") d.set("place", (await api("places", { name: d.get("name"), flow: +d.get("flow"), deaths: killed(d) })).id);
      else { const p = S.places.find(p => p.id === d.get("place")); if (p.unknown) await api("places/" + p.id, { name: p.name, flow: +d.get("flow"), deaths: p.deaths ?? null }); }
      d.delete("name"); d.delete("flow"); d.delete("deaths"); await api("count", d); watch();
    }
  } catch (x) { err.textContent = x.message; err.hidden = false; }
});
async function watch() {
  const j = await api("job");
  if (j.busy) { say(`<h2>Counting helmets</h2><p style="margin-top:12px" aria-live="polite">${esc(j.text)}</p><p class="soft small" style="margin-top:12px">You can leave this open. The first time also downloads the models.</p>`); return setTimeout(watch, 1500); }
  if (j.error) return say(`<h2>That count did not finish</h2><p class="error" style="margin:12px 0">${esc(j.error)}</p><div class="actions"><button data-do="close">Close</button></div>`);
  close(); await load(); await openCheck(j.done); go("check");
}

/* ---------------- wiring */
/* ---------------- India: people killed without a helmet, state by state. Real numbers from the ministry's report (research/99). */
let INDIA = null;
const HEAT = [[.8, "l1", "80% or more"], [.6, "l2", "60 to 79%"], [.4, "l3", "40 to 59%"], [0, "l4", "Under 40%"]], shareOf = o => o.riders ? (o.drivers + o.passengers) / o.riders : 0, heat = o => HEAT.find(l => Math.round(shareOf(o) * 100) >= l[0] * 100)[1];
/* where your own places are, on the map of India */
function pin() {
  const Q = S.places.filter(p => p.spot); if (!Q.length) return ""; const [x0, y1, kx, ky] = INDIA.geo, mid = i => Q.reduce((n, p) => n + p.spot[i], 0) / Q.length, x = (mid(1) - x0) * kx, y = (y1 - mid(0)) * ky;
  return `<g class="pin" transform="translate(${x.toFixed(1)} ${y.toFixed(1)})" data-level="city" tabindex="0" role="button" aria-label="Open ${esc(S.name)}" data-tip="${esc(`${S.name}, ${Q.length} places\nClick to open its streets`)}"><path d="M0 0c-4-9-13-16-13-27a13 13 0 0 1 26 0c0 11-9 18-13 27z"/><circle cy="-27" r="5"/><text x="18" y="-22">${esc(S.name)}</text></g>`;
}
function india() {
  if (!INDIA) { fetch("india.json").then(r => r.json()).then(j => { INDIA = j; if (page() === "india") draw(); }); return `<section class="stage"></section><section class="panel"><h1>Killed without a helmet</h1></section>`; }
  const k = view.role, of = o => k === "driver" ? o.drivers : k === "passenger" ? o.passengers : o.drivers + o.passengers, sum = f => INDIA.states.reduce((n, o) => n + f(o), 0);
  const L = [...INDIA.states].sort((a, b) => of(b) - of(a)), now = L.find(o => o.name === view.state) ?? L[0], [W, H] = INDIA.size, all = now.drivers + now.passengers, less = Math.round(all * .1 * .42);
  const dots = o => { let d = ""; for (const [j, a] of o.dots.entries()) if (k === "all" || (k === "driver") === !j) for (let i = 0; i < a.length; i += 2) d += `M${a[i]} ${a[i + 1]}h0`; return d; };
  const on = o => o.name === now.name ? "on" : "", big = L.filter(o => of(o) >= of(L[0]) / 7 || on(o));
  return `<section class="stage india"><svg viewBox="-20 -14 ${W + 40} ${H + 28}" role="group" aria-label="Map of India"><path class="land" d="${INDIA.outline}"/>
      ${INDIA.states.map(o => `<path class="state ${on(o)}" d="${o.path}" data-state="${esc(o.name)}" data-tip="${esc(`${o.name}\n${num(o.drivers + o.passengers)} killed without a helmet\n${o.riders ? `${pc(shareOf(o))} of the ${num(o.riders)} riders killed` : "No riders killed"}`)}"/>`).join("")}
      <path class="border" d="${INDIA.borders}"/><path class="edge" d="${INDIA.outline}"/>${HEAT.map(l => `<path class="dead ${l[1]}" d="${INDIA.states.filter(o => heat(o) === l[1]).map(dots).join("")}"/>`).join("")}
      ${big.map(o => `<text class="${on(o)}" x="${o.at[0]}" y="${o.at[1]}">${esc(o.name)}<tspan x="${o.at[0]}" dy="1.15em">${num(of(o))}</tspan></text>`).join("")}${pin()}</svg>
    <div class="float zoom noprint"><button data-level="city" aria-label="Zoom in to ${esc(S.name)}" data-tip="Go to ${esc(S.name)}">+</button></div>
    <div class="float info"><b>India, ${INDIA.year}</b><br>Killed without a helmet: ${num(sum(o => o.drivers + o.passengers))}<br>Drivers: ${num(sum(o => o.drivers))}<br>Passengers: ${num(sum(o => o.passengers))}<br><span class="soft">Government data</span></div>
    <div class="float legend"><h3>One dot: ${INDIA.each} people killed without a helmet</h3><h3>Colour: how many of the riders killed had no helmet</h3><div class="key">${HEAT.map(l => `<span><i class="${l[1]}"></i>${l[2]}</span>`).join("")}</div><p class="note">Dots are spread inside each state. They are not crash spots.</p></div><span class="osm">${esc(INDIA.credit)}</span></section>
  <section class="panel"><h1>Killed without a helmet</h1>${levels("india")}<div class="box grey"><h3>Filters</h3>${pick("role", k, [["all", "Everyone"], ["driver", "Drivers"], ["passenger", "Passengers"]])}</div>
    <div class="box"><h3>People killed in ${INDIA.year}</h3>${chart((view.states ? L : L.slice(0, 10)).map(o => ({ name: o.name, value: of(o), key: "state", id: o.name, on: o === now, cls: heat(o) })), { max: roundUp(of(L[0])), fmt: num })}<button class="link" data-do="states">${view.states ? "Show the top 10" : `Show all ${L.length} states and territories`}</button><p class="note phoneonly">On the map, one dot is ${INDIA.each} people killed without a helmet. Darker red: more of the riders killed there had no helmet. Dots are spread inside each state. They are not crash spots.</p></div>
    <div class="box" id="place"><h2>${esc(now.name)}</h2><dl class="facts"><dt>Drivers</dt><dd>${num(now.drivers)}</dd><dt>Passengers</dt><dd>${num(now.passengers)}</dd><dt>Out of all riders killed</dt><dd>${now.riders ? `${pc(shareOf(now))} of ${num(now.riders)}` : "None"}</dd>${less ? `<dt>Fewer deaths if 1 in 10 of them had worn one</dt><dd>about ${num(less)}</dd>` : ""}</dl>${less ? `<p class="note">A sum, not a forecast: a helmet cuts a rider's risk of dying in a crash by about 42% (Cochrane review, 2008).</p>` : ""}
      <p>These numbers say how big the problem is, not which roads to act on. For that, count at your own places.</p><div class="acts"><button class="main" data-do="find">Find the places</button></div></div>
    <p class="foot">Source: ${esc(INDIA.source)}. Police records, and states may not all record helmets the same way. This is about riders who were killed, not all riders on the road.</p></section>`;
}
const VIEWS = { india, find, check, act, prove };
const page = () => VIEWS[location.hash.slice(1)] ? location.hash.slice(1) : "find";
const go = p => location.hash.slice(1) === p ? draw() : location.hash = p;
function draw() {
  const p = page(), at = $(".panel")?.dataset.page === p ? $(".panel").scrollTop : 0; $$("#nav a").forEach(a => a.hash === "#" + (p === "india" ? "find" : p) ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"));
  $("#main").innerHTML = VIEWS[p](); $("#print").hidden = p !== "act" && p !== "prove"; $("#tip").hidden = true;
  if ($(".panel")) { $(".panel").dataset.page = p; $(".panel").scrollTop = at; }
  placeMap(); if (p === "prove") needed();
}
addEventListener("hashchange", async () => { await load(); if (page() === "check" && (!C || C.survey.id !== view.survey)) await openCheck(); draw(); scrollTo(0, 0); });
document.addEventListener("click", async e => {
  const b = e.target.closest("button,[data-check],[data-open],[data-state],[data-level]"); if (!b || mapBox?.dataset.dragged) return; const d = b.dataset;
  if (d.zoom !== undefined) return zoom(+d.zoom);
  if (d.open) { const map = b.matches("g"); view.open = d.open; draw(); if (map && innerWidth > 820) $("#place")?.scrollIntoView({ block: "nearest" }); }
  if (d.place) { view.placing = d.place; draw(); mapBox.classList.add("placing"); }
  if (d.month !== undefined) { const [a, b] = [d.month.slice(0, 7), d.month.slice(7)]; view.from = a ? a + "-01" : null; view.to = b ? b + "-31" : null; if (b) { const [y, m] = b.split("-"); view.to = `${b}-${new Date(+y, +m, 0).getDate()}`; } draw(); }
  if (d.state) { view.state = d.state; draw(); }
  if (d.do === "states") { view.states = !view.states; draw(); }
  if (d.do === "find") go("find");
  if (d.level) return go(d.level === "india" ? "india" : "find");
  if (d.look) { view.look = d.look; draw(); }
  if (d.role) { view.role = d.role; draw(); }
  if (d.drive) { view.drive = +d.drive; draw(); }
  if (d.do === "print") print();
  if (d.do === "add") addCount();
  if (d.do === "list") addList();
  if (d.count) addCount(d.count);
  if (d.do === "close") close();
  if (d.do === "drive") addDrive();
  if (d.do === "spots") askSpots();
  if (d.do === "watch") askWatch();
  if (d.edit) editPlace(d.edit);
  if (d.gone && confirm(`Remove this count${+d.checked ? ` and its ${d.checked} checks` : ""}? This cannot be undone.`)) { await remove("counts/" + d.gone); if (view.survey === d.gone) view.survey = C = null; await load(); draw(); editPlace($("#edit").dataset.id); }
  if (d.goneplace && confirm("Remove this place, all its counts and its drives? This cannot be undone.")) { await remove("places/" + d.goneplace); view.survey = C = null; close(); await load(); draw(); }
  if (d.drop && confirm("Remove this drive? The counts stay.")) { const x = S.drives[d.drop]; await remove(`drives/${x.place}/${x.date}`); await load(); draw(); }
  if (d.do === "undo") { C = await api(`check/${C.survey.id}/${view.last}`, { label: null }); view.last = null; await load(); draw(); }
  if (d.check) { await openCheck(d.check); go("check"); }
  if (d.pas !== undefined) { view.passenger = d.pas; draw(); }
  if (d.label) answer(d.label);
  if (d.drives) { view.drives = +d.drives; await load(); draw(); }
  if (d.plan) addDrive(d.plan, d.with);
  if (d.tab) { $("#cam").hidden = d.tab !== "cam"; $("#hand").hidden = d.tab !== "hand"; $$("[data-tab]").forEach(x => x.setAttribute("aria-pressed", x === b)); }
});
document.addEventListener("change", async e => { if (e.target.id === "from" || e.target.id === "to") { const [a, b] = [$("#from").value, $("#to").value]; if (a && b) { [view.from, view.to] = a <= b ? [a, b] : [b, a]; draw(); } } if (e.target.id === "pick") { await openCheck(e.target.value); draw(); } });
document.addEventListener("input", e => { if (e.target.id === "n1" || e.target.id === "n2") needed(); });
document.addEventListener("keydown", e => {
  if ((e.key === "Enter" || e.key === " ") && e.target.matches?.("g[data-open], g[data-level]")) { e.preventDefault(); e.target.dispatchEvent(new MouseEvent("click", { bubbles: true })); return; }
  if (page() !== "check" || box.open || e.metaKey || e.ctrlKey || e.altKey || /INPUT|SELECT/.test(e.target.tagName)) return;
  const l = { 1: "H", 2: "N", 3: "U", 4: "-" }[e.key]; if (l && !e.repeat) answer(l);
  if (e.key.toLowerCase() === "p") { const o = ["", "H", "N", "U"]; view.passenger = o[(o.indexOf(view.passenger) + 1) % 4]; draw(); }
});
const tip = $("#tip");
function hint(e) {
  const t = e.target.closest?.("[data-tip]"); if (!t) { tip.hidden = true; return; }
  const r = t.getBoundingClientRect(); tip.textContent = t.dataset.tip; tip.hidden = false;
  const x = e.type === "focusin" ? r.left + r.width / 2 : e.clientX; tip.style.left = Math.max(8, Math.min(x - tip.offsetWidth / 2, innerWidth - tip.offsetWidth - 8)) + "px";
  const y = r.top - tip.offsetHeight - 8; tip.style.top = (y < 8 ? r.bottom + 8 : y) + "px";
}
document.addEventListener("pointermove", hint); document.addEventListener("focusin", hint); addEventListener("scroll", () => { tip.hidden = true; }, { passive: true });

(async () => { try { await load(); if (page() === "check") await openCheck(new URLSearchParams(location.search).get("count")); draw(); follow(); if (S.job.busy) watch(); } catch (x) { $("#main").innerHTML = `<section class="stage"><div class="empty"><h2>Can't reach HelmetGauge</h2><p class="soft">${esc(x.message)} Is it still running in the terminal?</p></div></section>`; } })();
