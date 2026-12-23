"use strict";
const $ = (q, el = document) => el.querySelector(q), $$ = (q, el = document) => [...el.querySelectorAll(q)];
const esc = t => String(t).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const pc = x => Math.round(x * 100) + "%", pts = x => { const v = Math.abs(Math.round(x * 100)); return v + (v === 1 ? " point" : " points"); };
const day = d => new Date(d + "T00:00").toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" });
const num = x => Math.round(x).toLocaleString("en-IN");
const view = { role: "all", open: null, drive: 0, drives: 2, survey: null, start: {}, last: null, passenger: "", need: { rate: 60, change: 10 } };
let S = null, STREETS = null;

async function api(path, body) {
  const opt = body === undefined ? {} : body instanceof FormData ? { method: "POST", body } : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
  const r = await fetch("/api/" + path, opt), j = await r.json().catch(() => ({}));
  if (!r.ok) throw Error(typeof j.detail === "string" ? j.detail : "That did not work. Check the boxes and try again.");
  return j;
}
const load = async () => { S = await api("state?drives=" + view.drives); if (S.on_map) { STREETS = STREETS || drawStreets(await api("streets")); } else STREETS = null; };

const METHOD = { "checked": "computer, checked by a person", "computer only": "computer only, not checked yet", "hand count": "counted by hand" };
const about = r => `${pc(r.rate)} wear a helmet\nLikely between ${pc(r.low)} and ${pc(r.high)}\n${num(r.people)} people, ${METHOD[r.method]}`;
function gauge(r, { ghost } = {}) {
  if (!r || !r.people) return `<div class="gauge raw" data-tip="Nobody counted"></div>`;
  return `<div class="gauge ${r.method === "computer only" ? "raw" : ""}" role="img" aria-label="${esc(about(r))}" data-tip="${esc(about(r))}">` +
    `<i class="band" style="left:${r.low * 100}%;width:${(r.high - r.low) * 100}%"></i>` +
    (ghost ? `<i class="ghost" style="left:${ghost.low * 100}%;width:${(ghost.high - ghost.low) * 100}%"></i>` : "") +
    `<i class="needle" style="left:${r.rate * 100}%"></i></div>`;
}
const scale = `<div class="scale" aria-hidden="true">${[0, 25, 50, 75, 100].map(x => `<span style="left:${x}%">${x}%</span>`).join("")}</div>`;
const latest = p => p.surveys[p.surveys.length - 1];
const named = id => S.places.find(p => p.id === id)?.name ?? id;

/* ---------------- the map: a circle for each place, its area = riders without a helmet each hour. Streets come from the project folder. */
const MAP_W = 1000;
let mapBox = null, cam = null; /* cam: middle of the view and how many map units one pixel is */
function drawStreets(m) {
  const [s, w, n, e] = m.box, k = MAP_W / ((e - w) * 1e5), up = 1 / Math.cos((s + n) / 2 * Math.PI / 180), h = Math.round((n - s) * 1e5 * k * up);
  const line = (a, close) => { let d = ""; for (let i = 0; i < a.length; i += 2) d += (i ? "L" : "M") + (a[i] * k).toFixed(1) + " " + (h - a[i + 1] * k * up).toFixed(1); return d + (close ? "Z" : ""); };
  const path = (c, L, close) => `<path class="${c}" d="${L.map(a => line(a, close)).join("")}"/>`, r = m.roads;
  mapBox = document.createElement("div"); mapBox.className = "map"; cam = null;
  mapBox.innerHTML = `<svg role="group" aria-label="Map of the places"><defs><pattern id="raw" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="7" height="7" fill="#dc7a48"/><rect width="3.500" height="7" fill="#c4490f"/></pattern></defs>
    <g>${path("park", m.parks, 1) + path("water", m.water, 1) + path("r1", r[1]) + path("c2", r[2]) + path("c3", r[3]) + path("r2", r[2]) + path("r3", r[3])}</g><g id="spots"></g></svg>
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
  return { h, back: (x, y) => [s + (h - y) / (1e5 * k * up), w + x / (1e5 * k)], at: ([a, b]) => [(b - w) * 1e5 * k, h - (a - s) * 1e5 * k * up] };
}
let paper = null; /* the size of the map on an A4 page, while printing */
const mapSize = () => paper || [mapBox.clientWidth, mapBox.clientHeight];
addEventListener("beforeprint", () => { if (!mapBox?.isConnected) return; paper = [718, 400]; view.cam = cam; cam = null; look(); });
addEventListener("afterprint", () => { if (!paper) return; paper = null; cam = view.cam; look(); });
function fit() {
  const P = S.places.filter(p => p.spot && latest(p)).map(p => STREETS.at(p.spot)), X = P.map(p => p[0]), Y = P.map(p => p[1]), [W, H] = mapSize();
  const u = Math.max((Math.max(...X) - Math.min(...X)) / Math.max(W - (W < 600 ? 110 : 190), 80), (Math.max(...Y) - Math.min(...Y)) / Math.max(H - (H < 500 ? 90 : 250), 80), .35);
  cam = { x: (Math.max(...X) + Math.min(...X)) / 2, y: (Math.max(...Y) + Math.min(...Y)) / 2 + 12 * u, u, home: u };
}
function look() {
  const [W, H] = mapSize(), g = $("svg", mapBox); if (!W || !H) return;
  if (!cam || (cam.auto !== false && cam.size !== W + "x" + H)) { fit(); cam.size = W + "x" + H; }
  cam.u = Math.max(.12, Math.min(cam.u, MAP_W / W, STREETS.h / H)); /* never past the edge of the streets we have */
  cam.x = Math.max(W * cam.u / 2, Math.min(cam.x, MAP_W - W * cam.u / 2)); cam.y = Math.max(H * cam.u / 2, Math.min(cam.y, STREETS.h - H * cam.u / 2));
  g.setAttribute("viewBox", [cam.x - W * cam.u / 2, cam.y - H * cam.u / 2, W * cam.u, H * cam.u].map(v => v.toFixed(2)).join(" "));
  g.style.setProperty("--z", Math.max(.7, Math.min(2.2, Math.sqrt(1 / cam.u) * .95)));
  $$(".spot", g).forEach(s => s.setAttribute("transform", `translate(${s.dataset.x} ${s.dataset.y}) scale(${cam.u})`));
}
function zoom(k, dx = 0, dy = 0) { cam.auto = false; if (!k) { cam = null; return look(); } const u = cam.u; cam.u = Math.max(.12, Math.min(u * k, MAP_W / mapBox.clientWidth, STREETS.h / mapBox.clientHeight)); cam.x += dx * (u - cam.u); cam.y += dy * (u - cam.u); look(); }
const needOf = p => { const o = S.plan.find(o => o.name === p.id); return o ? o.need / (p.weight || 1) : 0; };
/* the stage of Find and Act. The map itself is kept between pages, so it stays where you left it. */
const mapStage = ranks => `<section class="stage" id="stage" data-ranks="${ranks ? 1 : ""}">${STREETS ? `<div class="float legend"><div class="sizes"><i></i><i></i><i></i>Riders without a helmet each hour</div>${ranks ? `<div><i class="k6"></i>Top ${view.drives} so far</div>` : `<div class="soft">Number: share wearing a helmet</div>`}${S.places.some(p => latest(p)?.rates.all.method === "computer only") ? `<div><i class="k7"></i>Nobody has checked it yet</div>` : ""}</div>` : `<div class="empty"><h2>See these places on a map</h2><p class="soft">Say once where each place is. The streets are saved with your project, so the map works without internet.</p><button class="main" data-do="spots">Put them on a map</button></div>`}</section>`;
function placeMap() {
  const stage = $("#stage"); if (!stage || !STREETS) return;
  const ranks = !!stage.dataset.ranks, L = S.places.filter(p => p.spot && latest(p)), top = Math.max(...L.map(needOf), 1);
  $("#spots", mapBox).innerHTML = L.map(p => { const [x, y] = STREETS.at(p.spot), r = Math.max(17, Math.sqrt(needOf(p) / top) * (innerWidth < 821 ? 28 : 38)), q = latest(p).rates[ranks ? "all" : view.role], o = S.plan.find(o => o.name === p.id);
    const next = ranks && o && o.rank <= view.drives && o.advice !== "wait";
    return { r, html: `<g class="spot ${latest(p).rates.all.method === "computer only" ? "raw" : ""} ${view.open === p.id ? "on" : ""}" data-x="${x.toFixed(1)}" data-y="${y.toFixed(1)}" tabindex="0" role="button" data-open="${esc(p.id)}" aria-label="${esc(p.name + ". " + about(q))}" data-tip="${esc(`${p.name}\nAbout ${num(needOf(p))} riders without a helmet each hour\n${about(q)}`)}">
      ${next ? `<circle class="ring" r="${r + 4.5}"/>` : ""}<circle class="dot" r="${r}"/><text dy=".36em">${ranks ? o?.rank ?? "" : q.people ? pc(q.rate) : "–"}</text><text class="name" y="${r + (next ? 22 : 17)}">${esc(p.name)}</text></g>` }; }).sort((a, b) => b.r - a.r).map(d => d.html).join("");
  stage.prepend(mapBox); look();
}
function askSpots() {
  say(`<h2>Where are these places?</h2><p style="margin-top:10px">In Google Maps, right-click the spot and click the two numbers to copy them. Paste them here.</p>
  <form id="spots">${S.places.map(p => `<label>${esc(p.name)}<input name="${esc(p.id)}" value="${p.spot ? p.spot.join(", ") : ""}" placeholder="12.9716, 77.5946" autocomplete="off"></label>`).join("")}
  <p class="soft small">The streets are fetched once from OpenStreetMap. Only the edges of the area are sent. Your counts and pictures stay on this computer.</p>
  <p class="error" hidden></p><div class="actions"><button type="button" data-do="close">Cancel</button><button class="main">Show the map</button></div></form>`);
}

/* ---------------- Find */
const ROLE = { all: "everyone", driver: "drivers", passenger: "passengers" };
function find() {
  const k = view.role, P = S.places.filter(p => latest(p)).sort((a, b) => latest(a).rates[k].rate - latest(b).rates[k].rate);
  if (!P.length) return `<section class="stage"><div class="empty"><h2>Start with one count</h2><p class="soft">Add pictures or video from a street camera, or a count made by hand. You will see how many riders wear a helmet, and how sure that number is.</p><button class="main" data-do="add">Add a count</button></div></section><section class="panel"></section>`;
  const w = P[0], r = latest(w).rates[k], raw = latest(w).rates.all.method === "computer only", seen = S.places.flatMap(p => p.surveys);
  return mapStage(false) + `<section class="panel"><div class="sec"><p class="say">Lowest helmet use so far${k === "all" ? "" : " among " + ROLE[k]}: <span class="nowrap">${esc(w.name)}, ${pc(r.rate)}</span></p>
    <p>${raw ? "This is the computer's own count. Check some riders before you act on it." : `Likely between ${pc(r.low)} and ${pc(r.high)}.`}</p>
    ${raw ? `<p style="margin-top:10px"><button class="main" data-check="${esc(latest(w).id)}">Check ${esc(w.name)}</button></p>` : ""}</div>
    <div class="sec line" style="padding-block:10px"><div class="seg" role="group" aria-label="Who">${[["all", "Everyone"], ["driver", "Drivers"], ["passenger", "Passengers"]].map(([v, t]) => `<button data-role="${v}" aria-pressed="${k === v}">${t}</button>`).join("")}</div><button class="link small" data-do="spots">Edit map</button></div>
    ${P.map(p => { const s = latest(p), q = s.rates[k], on = view.open === p.id; return `<div class="place ${on ? "open" : ""}" id="p-${esc(p.id)}"><button data-open="${esc(p.id)}" aria-expanded="${on}"><h3>${esc(p.name)}</h3><span class="v">${q.people ? pc(q.rate) : "–"}</span>
      <span class="soft small">${s.rates.all.method === "computer only" ? "Not checked yet" : s.kind === "hand" ? "Counted by hand" : `${s.checked} checked by a person`}${STREETS && !p.spot ? ", not on the map" : ""}</span><span class="soft small num">${pc(q.low)} to ${pc(q.high)}</span>${gauge(q)}</button>${on ? detail(p) : ""}</div>`; }).join("")}
    <div class="sec soft small">The mark is the best estimate. The band is the likely range (95%): the shorter it is, the surer the count. ${num(seen.reduce((n, s) => n + s.vehicles, 0))} two-wheelers counted, ${num(seen.reduce((n, s) => n + s.checked, 0))} checked by a person.</div></section>`;
}
function detail(p) {
  const s = latest(p), q = s.rates;
  return `<div class="more"><dl class="facts"><dt>Drivers</dt><dd>${pc(q.driver.rate)}</dd><dt>Passengers</dt><dd>${q.passenger.people ? pc(q.passenger.rate) : "None seen"}</dd><dt>Riders in an hour${p.measured ? "" : " (your guess)"}</dt><dd>${num(p.flow)}</dd><dt>Without a helmet in an hour</dt><dd>${num(needOf(p))}</dd></dl>
    ${p.surveys.length > 1 ? `<div class="trend">${p.surveys.map(x => `<span class="soft">${new Date(x.date + "T00:00").toLocaleDateString("en-IN", { day: "numeric", month: "short" })}</span>${gauge(x.rates[view.role])}<b>${pc(x.rates[view.role].rate)}</b>`).join("")}</div>` : `<p class="soft small">Counted once, on ${day(s.date)}. Count again after a drive to see a change.</p>`}
    ${STREETS && view.placing === p.id ? `<p><b>Now click the map where ${esc(p.name)} is.</b></p>` : ""}<div class="acts">${STREETS && !p.spot ? `<button class="main" data-place="${esc(p.id)}">Put it on the map</button>` : ""}${s.kind === "camera" ? `<button data-check="${esc(s.id)}">${s.checked ? "Check more riders" : "Check riders"}</button>` : ""}<button data-plan="${esc(p.id)}">Plan a drive here</button></div></div>`;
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
  if (!C) return `<section class="stage"><div class="empty"><h2>Nothing to check yet</h2><p class="soft">When you add pictures or video, some of the riders come up here. Your answers correct the computer.</p><button class="main" data-do="add">Add a count</button></div></section><section class="panel"></section>`;
  const s = C.survey, r = s.rates.all, st = view.start[s.id], all = S.places.flatMap(p => p.surveys).filter(x => x.kind === "camera");
  const wide = Math.round((r.high - r.low) * 50), was = Math.round((st.high - st.low) * 50), left = Math.max(0, 30 - s.checked);
  return `<section class="stage dark">${C.unit ? `<img src="/api/picture/${encodeURIComponent(C.unit.img)}" alt="A two-wheeler to check">${s.own ? "" : `<p class="cap">${esc(S.credit)}</p>`}` : `<p>Every two-wheeler here is checked. The range cannot get smaller without more pictures.</p>`}</section>
  <section class="panel"><div class="sec"><label>Place and day<select id="pick">${all.map(x => `<option value="${esc(x.id)}" ${x.id === s.id ? "selected" : ""}>${esc(named(x.place))}, ${day(x.date)}${x.checked ? "" : " (not checked)"}</option>`).join("")}</select></label></div>
    ${C.unit ? `<div class="sec"><h3>Passenger</h3><div class="seg wide" role="group" aria-label="Passenger">${[["", "None"], ["H", "Helmet"], ["N", "No helmet"], ["U", "Can't tell"]].map(([v, t]) => `<button data-pas="${v}" aria-pressed="${view.passenger === v}">${t}</button>`).join("")}</div>
      <h3 style="margin-top:18px">Driver</h3><div class="answers"><button data-label="H">Helmet <kbd>1</kbd></button><button data-label="N">No helmet <kbd>2</kbd></button><button data-label="U">Can't tell <kbd>3</kbd></button><button data-label="-">Nobody riding <kbd>4</kbd></button></div>
      <p class="soft small line" style="margin-top:8px"><span>Set the passenger first (P). The driver answer moves on.</span>${view.last ? `<button class="link small" data-do="undo">Undo</button>` : ""}</p></div>` : ""}
    <div class="sec"><p class="soft">Wearing a helmet at ${esc(named(s.place))}</p><p style="margin:6px 0 10px"><span class="hero">${pc(r.rate)}</span> <span class="soft">likely ${pc(r.low)} to ${pc(r.high)}</span></p>
      ${gauge(r, { ghost: st.low !== r.low || st.high !== r.high ? st : null })}${scale}
      <p style="margin-top:12px" aria-live="polite">${left ? `<b>${s.checked}</b> checked. After ${left} more, the computer's mistakes get corrected for everyone.` : `<b>${s.checked}</b> checked. ${pc(st.rate) !== pc(r.rate) ? `Your answers moved the rate from ${pc(st.rate)} to <b>${pc(r.rate)}</b>. ` : ""}The count is good to about <b>${wide}</b> points either way${was > wide ? `, down from ${was}` : ""}.${C.unit ? more(r) : ""}`}</p></div>
    <div class="sec soft small">Riders are picked by chance, unsure ones more often. That keeps the corrected count fair.</div></section>`;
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
function act() {
  const L = S.plan; if (!L.length) return `<section class="stage"><div class="empty"><h2>No places to compare yet</h2><p class="soft">Add a count for two or more places, and this page suggests where the next drive should go.</p><button class="main" data-do="add">Add a count</button></div></section><section class="panel"></section>`;
  const go = L.filter(o => o.advice === "drive here next"), top = Math.max(...L.map(o => o.high)) * 1.02, W = S.places.some(p => p.weight !== 1), first = L[0].advice === "check first";
  return mapStage(true) + `<section class="panel"><div class="sec"><p class="say">${go.length ? "Go to " + go.map(o => esc(named(o.name))).join(" and ") + " next" : first ? `${esc(named(L[0].name))} looks worst, but check the count first` : "Too close to call. Count more first"}</p>
      <p>Ranked by riders without a helmet who pass in an hour${W ? ", times the crash weight you gave" : ""}.</p></div>
    <div class="sec line" style="padding-block:10px"><span class="small">Drives I can run</span><div class="seg" role="group" aria-label="Drives I can run">${[1, 2, 3].map(n => `<button data-drives="${n}" aria-pressed="${view.drives === n}">${n}</button>`).join("")}</div></div>
    ${L.map(o => { const [c, t] = WORDS[o.advice], p = S.places.find(p => p.id === o.name), done = S.drives.some(d => d.place === o.name && !d.after);
      return `<div class="step ${c || "wait"}" id="p-${esc(p.id)}"><span class="n">${o.rank}</span><div><div class="line"><h3>${esc(p.name)}</h3><span class="tag ${c === "more" ? "more1" : c}">${t}</span></div>
      <div class="track" data-tip="${esc(`About ${num(o.need)} riders without a helmet each hour\nLikely between ${num(o.low)} and ${num(o.high)}`)}"><i class="fill" style="width:${o.need / top * 100}%"></i><i class="err" style="left:${o.low / top * 100}%;width:${(o.high - o.low) / top * 100}%"></i></div>
      <p class="soft small line"><span><b style="color:var(--ink)">${num(o.need)}</b> an hour without a helmet</span><span class="num nowrap">${o.chance > .995 ? "Over 99" : o.chance < .01 ? "Under 1" : Math.round(o.chance * 100)}% sure</span></p>${o.focus ? `<p class="small">Speak to ${o.focus} first.</p>` : ""}
      ${c === "go" ? `<div class="noprint"><button data-plan="${esc(o.name)}" data-with="${esc(o.compare_with ?? "")}">${done ? "Drive planned" : "Plan this drive"}</button></div>` : o.advice === "check first" ? `<div class="noprint"><button class="main" data-check="${esc(o.survey)}">Check it now</button></div>` : ""}</div></div>`; }).join("")}
    <div class="sec soft small">The thin line is the likely range. “Sure” is the chance that a place belongs in the top ${view.drives}. Traffic is ${S.places.every(p => p.measured) ? "measured from video or hand counts" : "your own guess until a video or hand count has measured it"}.</div></section>`;
}

/* ---------------- Prove */
const VERDICT = { rose: ["yes", "Helmet use rose"], fell: ["no", "Helmet use fell"], "too small to tell": ["", "Too small to tell"] };
function proof(d) {
  const r = d.result, head = `<p class="soft">${esc(d.name)}, drive on ${day(d.date)}</p>`;
  if (!r) return head + `<p class="word">Waiting for a second count</p><p>Count ${esc(d.name)}${d.others.length ? " and " + d.others.map(o => esc(named(o))).join(", ") : ""} again after the drive. Use the same hours and the same day of the week.</p>${d.before ? `<div class="ba" style="margin-top:22px"><span class="soft">Before</span>${gauge(d.before.rates.all)}<b>${pc(d.before.rates.all.rate)}</b><span></span>${scale}</div>` : ""}`;
  const b = d.before.rates.all, a = d.after.rates.all, sign = x => (x < 0 ? "−" : "+") + Math.abs(Math.round(x * 100));
  const text = r.verdict === "too small to tell"
    ? `The change could be anything from ${r.low < 0 ? "a fall of " + pts(r.low) : "a rise of " + pts(r.low)} to a rise of ${pts(r.high)}. This count can only notice changes of about ${pts(r.smallest_seen)} or more.${
      r.needs_check || Math.round(r.smallest_if_all_checked * 100) >= Math.round(r.smallest_seen * 100) ? "" : r.smallest_if_all_checked / r.smallest_seen > .8 ? " More checks will hardly help. Next time, take more pictures or video." : ` Checking every two-wheeler you already have would bring that down to about ${pts(r.smallest_if_all_checked)}.`}`
    : `The ${r.verdict === "rose" ? "rise" : "fall"} is bigger than chance${r.others ? ", and bigger than the change at the places with no drive" : ""}.`;
  const ba = (t, x, y) => `<div class="t">${t}</div><span class="soft">Before</span>${gauge(x)}<b>${pc(x.rate)}</b><span class="soft">After</span>${gauge(y)}<b>${pc(y.rate)}</b>`;
  return head + `<p class="word">${VERDICT[r.verdict][1]}</p><p>${text}</p>
    ${r.needs_check ? `<p class="error" style="margin-top:10px">One of these counts was never checked by a person. Check it before you share this.</p>` : ""}${r.others ? "" : `<p class="soft" style="margin-top:10px">No comparison place was counted, so something else may have caused this.</p>`}
    <div class="nums"><div><span class="hero">${pc(b.rate)} → ${pc(a.rate)}</span><p>Wearing a helmet, before and after</p></div><div><span class="hero">${sign(r.net)}</span><p>points${r.others ? ", after taking off the change elsewhere" : ""}. Likely ${sign(r.low)} to ${sign(r.high)}</p></div>${r.verdict === "rose" ? `<div><span class="hero">−${pc(r.deaths_cut)}</span><p>rider deaths to expect on this road, if it lasts. Likely ${pc(r.deaths_cut_low)} to ${pc(r.deaths_cut_high)}</p></div>` : ""}</div>
    <div class="ba">${ba(esc(d.name), b, a)}${d.other_rates.map(o => ba(esc(o.name) + ", no drive", o.before, o.after)).join("")}<span></span>${scale}</div>
    ${r.verdict === "rose" ? `<p class="soft small" style="margin-top:22px">Deaths: a helmet cuts a rider's risk of dying in a crash by about 42% (Cochrane review, 2008).</p>` : ""}`;
}
function prove() {
  const D = S.drives, done = D.filter(d => d.result), rose = done.filter(d => d.result.verdict === "rose").length; view.drive = Math.min(view.drive, Math.max(D.length - 1, 0));
  return `<section class="stage report">${D.length ? proof(D[view.drive]) : `<div class="empty"><h2>No drives yet</h2><p class="soft">Add a drive, then count again after it. This page says if helmet use really rose, or if it is too early to tell.</p><button class="main" data-do="drive">Add a drive</button></div>`}</section>
  <section class="panel noprint"><div class="sec"><p class="say">${done.length ? `${rose} of ${done.length} ${done.length === 1 ? "drive" : "drives"} clearly raised helmet use` : "Did the drive work?"}</p><p>A rise only counts when it is bigger than chance, and bigger than at a similar place with no drive.</p></div>
    ${D.map((d, i) => { const [c, t] = d.result ? VERDICT[d.result.verdict] : ["", "Waiting for a second count"]; return `<button class="drive" data-drive="${i}" aria-pressed="${i === view.drive}"><span class="line"><h3>${esc(d.name)}</h3><span class="tag ${c}">${t}</span></span><span class="soft small">Drive on ${day(d.date)}</span></button>`; }).join("")}
    <div class="sec"><button data-do="drive">Add a drive</button></div>
    <div class="sec"><h2>How many riders must I count?</h2><div style="display:grid;gap:12px;margin:14px 0"><label><span>Wearing a helmet now <output id="o1"></output></span><input type="range" id="n1" min="10" max="90" step="5" value="${view.need.rate}"></label>
      <label><span>Rise I want to be able to see <output id="o2"></output></span><input type="range" id="n2" min="3" max="25" value="${view.need.change}"></label></div><div id="needed" aria-live="polite"></div></div></section>`;
}
async function needed() {
  if (!$("#n1")) return;
  const a = view.need.rate = +$("#n1").value; const b = view.need.change = Math.min(+$("#n2").value, 97 - a);
  $("#o1").textContent = a + "%"; $("#o2").textContent = b + " points";
  const r = await api(`need?rate=${a / 100}&change=${b / 100}`);
  if ($("#needed")) $("#needed").innerHTML = `<p><span class="hero">${num(r.checks)}</span> pictures checked by a person</p><p style="margin-top:6px">with about ${num(r.film)} riders on video. Without the computer, a person has to count ${num(r.by_hand)} riders at the road.</p><p class="soft small" style="margin-top:8px">Do this before, and again after, at the drive place and at one comparison place. It gives an 80% chance to notice a real rise from ${a}% to ${a + b}%. A smaller rise needs many more riders.</p>`;
}

/* ---------------- adding things */
const box = $("#dialog"), close = () => box.close();
const say = html => { box.innerHTML = html; if (!box.open) box.showModal(); };
function addCount() {
  const places = S.places.map(p => `<option value="${esc(p.id)}">${esc(p.name)}</option>`).join("");
  say(`<h2>Add a count</h2><div class="seg" style="margin-top:14px"><button data-tab="cam" aria-pressed="true">Pictures or video</button><button data-tab="hand" aria-pressed="false">Hand count</button></div>
  <form id="cam"><label>Place<select name="place">${places}<option value="+">A new place</option></select></label>
    <div class="split" data-new hidden><label>Name<input name="name" maxlength="80"></label><label>Riders in an hour<input name="flow" type="number" min="1" value="500"></label></div>
    <label>Day of the pictures<input type="date" name="day" value="${S.today}" required></label>
    <label>Pictures or video<input type="file" name="files" accept="image/*,video/*" multiple required></label>
    <p class="soft small">${S.can_see ? "They stay on this computer. Expect a few seconds for each picture." : "The camera reader is not installed. Run <b>uv sync --extra vision</b> first. Hand counts work without it."}</p>
    <p class="error" hidden></p><div class="actions"><button type="button" data-do="close">Cancel</button><button class="main" ${S.can_see ? "" : "disabled"}>Count helmets</button></div></form>
  <form id="hand" hidden><p>Use the tally page (tools/tally.html) at the roadside, then add its file here.</p>
    <label>Day of the count<input type="date" name="day" value="${S.today}" required></label><label>Tally file (CSV)<input type="file" name="file" accept=".csv,text/csv" required></label>
    <p class="error" hidden></p><div class="actions"><button type="button" data-do="close">Cancel</button><button class="main">Add hand count</button></div></form>`);
  const sel = $("select[name=place]", box), flip = () => { $("[data-new]", box).hidden = sel.value !== "+"; }; sel.onchange = flip; flip();
}
function askWatch() {
  say(`<h2>Watch a road</h2><p style="margin-top:10px">See the riders being counted, then save the count to a place.</p>
  <form id="watch"><label>A video<input type="file" name="file" accept="video/*"></label>
  <label>Or a camera<input name="source" placeholder="0, or rtsp://..." autocomplete="off"></label><p class="soft small">0 is the camera in this computer. A street camera has an address that starts with rtsp://. Everything stays on this computer.</p>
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
    if (f.id === "watch") {
      if (!d.get("file")?.size) d.delete("file");
      if (!d.get("file") && !d.get("source").trim()) throw Error("Choose a video or a camera.");
      await api("watch", d); location.href = "/live/"; return;
    }
    if (f.id === "spots") {
      const b = $(".main", f); b.disabled = true; b.textContent = "Getting the streets...";
      try { await api("map", { spots: Object.fromEntries(d) }); } finally { b.disabled = false; b.textContent = "Show the map"; }
      STREETS = null; await load(); close(); draw();
    }
    if (f.id === "drive") { await api("drives", { place: d.get("place"), date: d.get("date"), others: d.getAll("others") }); await load(); view.drive = S.drives.length - 1; close(); go("prove"); }
    if (f.id === "cam") {
      if (d.get("place") === "+") d.set("place", (await api("places", { name: d.get("name"), flow: +d.get("flow") })).id);
      d.delete("name"); d.delete("flow"); await api("count", d); watch();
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
const VIEWS = { find, check, act, prove };
const page = () => VIEWS[location.hash.slice(1)] ? location.hash.slice(1) : "find";
const go = p => location.hash.slice(1) === p ? draw() : location.hash = p;
const TITLE = { find: "Helmet use by place", check: "Check the computer", act: "Where to go next", prove: "Did the drive work?" };
function draw() {
  const p = page(), at = $(".panel")?.dataset.page === p ? $(".panel").scrollTop : 0; $$("#nav a").forEach(a => a.hash === "#" + p ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"));
  $("#main").innerHTML = VIEWS[p](); $("#title").textContent = TITLE[p]; $("#print").hidden = p !== "act" && p !== "prove"; $("#example").hidden = !S.example; $("#example").textContent = S.note; $("#project").textContent = S.name;
  $("#foot").textContent = "It counts. It reads no number plates, names nobody and fines nobody. Everything stays on this computer."; $("#tip").hidden = true;
  if ($(".panel")) { $(".panel").dataset.page = p; $(".panel").scrollTop = at; }
  placeMap(); if (p === "prove") needed();
}
addEventListener("hashchange", async () => { await load(); if (page() === "check" && (!C || C.survey.id !== view.survey)) await openCheck(); draw(); scrollTo(0, 0); });
document.addEventListener("click", async e => {
  const b = e.target.closest("button,[data-check],[data-open]"); if (!b || mapBox?.dataset.dragged) return; const d = b.dataset;
  if (d.zoom !== undefined) return zoom(+d.zoom);
  if (d.open) { const map = b.matches("g"); view.open = view.open === d.open && !map ? null : d.open; draw(); if (map) document.getElementById("p-" + d.open)?.scrollIntoView({ block: "nearest", behavior: "smooth" }); }
  if (d.place) { view.placing = d.place; draw(); mapBox.classList.add("placing"); }
  if (d.role) { view.role = d.role; draw(); }
  if (d.drive) { view.drive = +d.drive; draw(); }
  if (d.do === "print") print();
  if (d.do === "add") addCount();
  if (d.do === "close") close();
  if (d.do === "drive") addDrive();
  if (d.do === "spots") askSpots();
  if (d.do === "watch") askWatch();
  if (d.do === "undo") { C = await api(`check/${C.survey.id}/${view.last}`, { label: null }); view.last = null; await load(); draw(); }
  if (d.check) { await openCheck(d.check); go("check"); }
  if (d.pas !== undefined) { view.passenger = d.pas; draw(); }
  if (d.label) answer(d.label);
  if (d.drives) { view.drives = +d.drives; await load(); draw(); }
  if (d.plan) addDrive(d.plan, d.with);
  if (d.tab) { $("#cam").hidden = d.tab !== "cam"; $("#hand").hidden = d.tab !== "hand"; $$("[data-tab]").forEach(x => x.setAttribute("aria-pressed", x === b)); }
});
document.addEventListener("change", async e => { if (e.target.id === "pick") { await openCheck(e.target.value); draw(); } });
document.addEventListener("input", e => { if (e.target.id === "n1" || e.target.id === "n2") needed(); });
document.addEventListener("keydown", e => {
  if ((e.key === "Enter" || e.key === " ") && e.target.matches?.("g[data-open]")) { e.preventDefault(); e.target.dispatchEvent(new MouseEvent("click", { bubbles: true })); return; }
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

(async () => { try { await load(); if (page() === "check") await openCheck(new URLSearchParams(location.search).get("count")); draw(); if (S.job.busy) watch(); } catch (x) { $("#main").innerHTML = `<section class="stage"><div class="empty"><h2>Can't reach HelmetGauge</h2><p class="soft">${esc(x.message)} Is it still running in the terminal?</p></div></section>`; } })();
