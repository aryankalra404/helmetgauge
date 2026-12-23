"use strict";
const $ = (q, el = document) => el.querySelector(q), $$ = (q, el = document) => [...el.querySelectorAll(q)];
const esc = t => String(t).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
const pc = x => Math.round(x * 100) + "%", pts = x => { const v = Math.abs(Math.round(x * 100)); return v + (v === 1 ? " point" : " points"); };
const day = d => new Date(d + "T00:00").toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" });
const num = x => Math.round(x).toLocaleString("en-IN");
const view = { split: false, drives: 2, survey: null, start: {}, last: null, passenger: "", need: { rate: 60, change: 10 } };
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
function gauge(r, { thin, ghost } = {}) {
  if (!r || !r.people) return `<div class="gauge none ${thin ? "thin" : ""}" data-tip="Nobody counted"></div>`;
  return `<div class="gauge ${thin ? "thin" : ""} ${r.method === "computer only" ? "none" : ""}" tabindex="0" role="img" aria-label="${esc(about(r))}" data-tip="${esc(about(r))}">` +
    `<i class="band" style="left:${r.low * 100}%;width:${(r.high - r.low) * 100}%"></i>` +
    (ghost ? `<i class="ghost" style="left:${ghost.low * 100}%;width:${(ghost.high - ghost.low) * 100}%"></i>` : "") +
    `<i class="needle" style="left:${r.rate * 100}%"></i></div>`;
}
const scale = `<div class="scale" aria-hidden="true">${[0, 25, 50, 75, 100].map(x => `<span style="left:${x}%">${x}%</span>`).join("")}</div>`;
const latest = p => p.surveys[p.surveys.length - 1];
const named = id => S.places.find(p => p.id === id)?.name ?? id;

/* ---------------- the map: a circle for each place, its area = riders without a helmet each hour. Streets come from the project folder. */
const MAP_W = 1000;
function drawStreets(m) {
  const [s, w, n, e] = m.box, k = MAP_W / ((e - w) * 1e5), up = 1 / Math.cos((s + n) / 2 * Math.PI / 180), h = Math.round((n - s) * 1e5 * k * up);
  const line = (a, close) => { let d = ""; for (let i = 0; i < a.length; i += 2) d += (i ? "L" : "M") + (a[i] * k).toFixed(1) + " " + (h - a[i + 1] * k * up).toFixed(1); return d + (close ? "Z" : ""); };
  const path = (c, L, close) => `<path class="${c}" d="${L.map(a => line(a, close)).join("")}"/>`, r = m.roads;
  return { h, credit: m.credit, at: ([a, b]) => [(b - w) * 1e5 * k, h - (a - s) * 1e5 * k * up],
    svg: path("park", m.parks, 1) + path("water", m.water, 1) + path("r1", r[1]) + path("c2", r[2]) + path("c3", r[3]) + path("r2", r[2]) + path("r3", r[3]) };
}
function map(ranks) {
  const L = S.places.filter(p => p.spot && latest(p)), away = S.places.filter(p => !p.spot).length;
  if (!STREETS || !L.length) return `<div class="nomap"><p><b>See these places on a map.</b> <span class="soft">Say where each one is, once. The streets are saved with your project.</span></p><button data-do="spots">Put them on a map</button></div>`;
  const need = p => { const o = S.plan.find(o => o.name === p.id); return o ? o.need / (p.weight || 1) : 0; }, top = Math.max(...L.map(need), 1);
  const dots = L.map(p => { const [x, y] = STREETS.at(p.spot), r = Math.max(15, Math.sqrt(need(p) / top) * 46), q = latest(p).rates.all, o = S.plan.find(o => o.name === p.id), s = latest(p);
    const next = ranks && o && o.rank <= view.drives && o.advice !== "wait", raw = q.method === "computer only";
    return { r, y: y + r, html: `<g class="spot ${raw ? "raw" : ""} ${next ? "next" : ""}" transform="translate(${x.toFixed(1)} ${y.toFixed(1)})" tabindex="0" role="button" aria-label="${esc(p.name + ". " + about(q))}" ${s.kind === "camera" ? `data-check="${esc(s.id)}"` : ""} data-tip="${esc(`${p.name}\nAbout ${num(need(p))} riders without a helmet each hour\n${about(q)}`)}">
      ${next ? `<circle class="ring" r="${r + 7}"/>` : ""}<circle class="dot" r="${r}"/><text class="in" dy=".36em">${ranks ? o?.rank ?? "" : pc(q.rate)}</text><text class="name" y="${r + (next ? 25 : 18)}">${esc(p.name)}</text></g>` }; });
  return `<figure class="map"><div class="scroll"><svg viewBox="0 0 ${MAP_W} ${STREETS.h}" role="group" aria-label="Map of the places"><defs><pattern id="raw" width="9" height="9" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="9" height="9" fill="#d9672f"/><rect width="4" height="9" fill="#c2410c"/></pattern></defs>
    ${STREETS.svg}${dots.sort((a, b) => b.r - a.r).map(d => d.html).join("")}</svg></div>
    <figcaption><span><i class="k5"></i>Bigger circle: more riders without a helmet each hour</span>${ranks ? `<span><i class="k6"></i>Top ${view.drives} so far</span>` : `<span>Number: share wearing a helmet</span>`}${L.some(p => latest(p).rates.all.method === "computer only") ? `<span><i class="k7"></i>Not checked yet</span>` : ""}<span class="grow"></span><button class="link" data-do="spots">${away ? `Place ${away} more` : "Move a place"}</button><span class="soft">© ${esc(STREETS.credit.replace("Streets: ", ""))}</span></figcaption></figure>`;
}
function askSpots() {
  say(`<h2>Where are these places?</h2><p style="margin-top:10px">In Google Maps, right-click the spot and click the two numbers to copy them. Paste them here.</p>
  <form id="spots">${S.places.map(p => `<label>${esc(p.name)}<input name="${esc(p.id)}" value="${p.spot ? p.spot.join(", ") : ""}" placeholder="12.9716, 77.5946" autocomplete="off"></label>`).join("")}
  <p class="soft small">The streets are fetched once from OpenStreetMap. Only the edges of the area are sent. Your counts and pictures stay on this computer.</p>
  <p class="error" hidden></p><div class="actions"><button type="button" data-do="close">Cancel</button><button class="main">Show the map</button></div></form>`);
}

/* ---------------- Find */
function find() {
  const P = S.places.filter(p => latest(p)).sort((a, b) => latest(a).rates.all.rate - latest(b).rates.all.rate);
  if (!P.length) return `<h1>Start with one count</h1><p class="lead">Add pictures from a street camera, or a count made by hand. You will see how many riders wear a helmet, and how sure that number is.</p><p style="margin-top:24px"><button class="main" data-do="add">Add a count</button></p>`;
  const w = P[0], r = latest(w).rates.all, open = P.filter(p => latest(p).rates.all.method === "computer only");
  return `<h1>${esc(w.name)} ${r.method === "computer only" ? "looks lowest at " + pc(r.rate) + ", but nobody has checked it" : "has the fewest helmets: " + pc(r.rate)}</h1>
  <p class="lead">Every count comes with its likely range: the shorter the band, the surer the count.</p>
  ${map(false)}
  <div class="bar"><div class="key"><span><i class="k1"></i>Share wearing a helmet</span><span><i class="k2"></i>Likely range (95%)</span></div>
    <div class="seg" role="group" aria-label="Show"><button data-do="all" aria-pressed="${!view.split}">Everyone</button><button data-do="split" aria-pressed="${view.split}">Drivers and passengers</button></div></div>
  <div class="rows"><div class="row head"><span></span><div class="g">${view.split ? `<div class="pair"><span></span>${scale}<span></span></div>` : scale}</div><span></span><span></span></div>
  ${P.map(p => { const s = latest(p), q = s.rates; return `<div class="row"><div><h3>${esc(p.name)}</h3><span class="soft small">${day(s.date)}, ${s.kind === "hand" ? "hand count" : num(s.vehicles) + " two-wheelers"}</span></div>
    <div class="g">${view.split ? ["driver", "passenger"].map(k => `<div class="pair"><span class="soft">${k === "driver" ? "Drivers" : "Passengers"}</span>${gauge(q[k], { thin: 1 })}<b>${q[k].people ? pc(q[k].rate) : "–"}</b></div>`).join("") : gauge(q.all)}</div>
    <div class="v">${pc(q.all.rate)}<small>${pc(q.all.low)} to ${pc(q.all.high)}</small></div>
    <div class="end">${s.kind === "camera" ? `<button data-check="${esc(s.id)}" class="${q.all.method === "computer only" ? "main" : ""}">${s.checked ? "Check more" : "Check it"}</button>` : ""}</div></div>`; }).join("")}</div>
  ${open.length ? `<p class="soft" style="margin-top:20px">Grey stripes: nobody has checked the computer there yet, so its range is a rough guess.</p>` : ""}`;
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
  if (!C) return `<h1>Nothing to check yet</h1><p class="lead">When you add pictures, some of the riders show up here, picked by chance, riders and unsure ones more often. Your answers correct the computer.</p><p style="margin-top:24px"><button class="main" data-do="add">Add a count</button></p>`;
  const s = C.survey, r = s.rates.all, st = view.start[s.id], all = S.places.flatMap(p => p.surveys).filter(x => x.kind === "camera");
  const wide = Math.round((r.high - r.low) * 50), was = Math.round((st.high - st.low) * 50);
  const left = Math.max(0, 30 - s.checked);
  return `<h1>Who wears a helmet here?</h1>
  <p class="lead">The computer makes mistakes. You check a few, picked by chance, and the count is corrected for everyone.</p>
  <div class="checker"><div>
    <div class="shot">${C.unit ? `<img src="/api/picture/${encodeURIComponent(C.unit.img)}" alt="A two-wheeler to check">` : `<p>Every two-wheeler here is checked. The range cannot get smaller without more pictures.</p>`}</div>
    <p style="margin-top:14px"><label class="small">Place and day<select id="pick">${all.map(x => `<option value="${esc(x.id)}" ${x.id === s.id ? "selected" : ""}>${esc(named(x.place))}, ${day(x.date)}</option>`).join("")}</select></label></p>
  </div><div>
    ${C.unit ? `<div class="ask"><h2>Is there a passenger?</h2><div><div class="seg" role="group" aria-label="Passenger">${[["", "No"], ["H", "Helmet"], ["N", "No helmet"], ["U", "Can't tell"]].map(([v, t]) => `<button data-pas="${v}" aria-pressed="${view.passenger === v}">${v === "" ? "None" : t}</button>`).join("")}</div></div></div>
    <div class="ask"><h2>And the driver?</h2><div class="big">
      <button data-label="H">Helmet <kbd>1</kbd></button><button data-label="N">No helmet <kbd>2</kbd></button>
      <button data-label="U">Can't tell <kbd>3</kbd></button><button data-label="-">Nobody riding <kbd>4</kbd></button></div>
      <p class="soft small">Your answer to the driver moves to the next picture. <span class="nowrap">Press P to change the passenger.</span></p></div>` : ""}
    <div class="tell"><div class="soft">Helmet wearing at ${esc(named(s.place))}</div>
      <p style="margin:8px 0 10px"><span class="hero">${pc(r.rate)}</span> <span class="soft">likely ${pc(r.low)} to ${pc(r.high)}</span></p>
      ${gauge(r, { ghost: st.low !== r.low || st.high !== r.high ? st : null })}${scale}
      <p style="margin-top:12px" aria-live="polite">${left ? `<b>${s.checked}</b> checked. ${left} more and the computer's mistakes get corrected.` : `<b>${s.checked}</b> checked by a person. ${pc(st.rate) !== pc(r.rate) ? `That moved the rate from ${pc(st.rate)} to <b>${pc(r.rate)}</b>. ` : ""}It is good to about <b>${wide}</b> points either way${was > wide ? `, down from ${was}` : ""}.${C.unit ? more(r) : ""}`}</p>
      ${view.last ? `<button class="link" data-do="undo">Undo last answer</button>` : ""}</div>
  </div></div>`;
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
  const L = S.plan; if (!L.length) return `<h1>No places to compare yet</h1><p class="lead">Add a count for two or more places, and this page suggests where to go next.</p>`;
  const go = L.filter(o => o.advice === "drive here next"), top = Math.max(...L.map(o => o.high)) * 1.04, W = S.places.some(p => p.weight !== 1);
  return `<h1>${go.length ? "Next: " + go.map(o => esc(named(o.name))).join(" and ") : L[0].advice === "check first" ? `${esc(named(L[0].name))} looks worst. Check the count first` : "Too close to call. Count more first"}</h1>
  <p class="lead">Places are ranked by how many riders without a helmet pass in an hour${W ? ", times the crash weight you gave" : ""}. The thin line shows the likely range.</p>
  ${map(true)}
  <div class="bar"><div class="key"><span><i class="k3"></i>Riders without a helmet each hour</span></div>
    <div><span class="soft small" style="margin-right:10px">Drives I can run</span><div class="seg" role="group" aria-label="Drives I can run">${[1, 2, 3].map(n => `<button data-drives="${n}" aria-pressed="${view.drives === n}">${n}</button>`).join("")}</div></div></div>
  <div class="rows">${L.map(o => { const [c, t] = WORDS[o.advice], p = S.places.find(p => p.id === o.name), done = S.drives.some(d => d.place === o.name && !d.after);
    return `<div class="need ${c}"><span class="n">${o.rank}</span><div><h3>${esc(p.name)}</h3><span class="soft small">${num(p.flow)} riders an hour${p.measured ? ` (counted over ${Math.round(p.measured)} min)` : " (your guess)"}, ${pc(latest(p).rates.all.rate)} wear one</span></div>
    <div class="track" tabindex="0" data-tip="${esc(`About ${num(o.need)} riders without a helmet each hour\nLikely between ${num(o.low)} and ${num(o.high)}\n${pc(o.chance)} sure it belongs in your top ${view.drives}`)}"><i class="fill" style="width:${o.need / top * 100}%"></i><i class="err" style="left:${o.low / top * 100}%;width:${(o.high - o.low) / top * 100}%"></i></div>
    <div class="do"><div class="advice"><i></i>${t}</div><span class="soft small">${num(o.need)} an hour. ${o.chance > .995 ? "Over 99" : o.chance < .01 ? "Under 1" : Math.round(o.chance * 100)}% sure it is in the top ${view.drives}${o.focus ? `. Speak to ${o.focus} first` : ""}</span>
      ${c === "go" ? `<div><button class="link" data-plan="${esc(o.name)}" data-with="${esc(o.compare_with ?? "")}">${done ? "Drive planned" : "Plan this drive"}</button></div>` : o.advice === "check first" ? `<div><button class="link" data-check="${esc(o.survey)}">Check it now</button></div>` : ""}</div></div>`; }).join("")}</div>`;
}

/* ---------------- Prove */
const VERDICT = { rose: "Helmet use rose", fell: "Helmet use fell", "too small to tell": "Too small to tell" };
function proof(d) {
  const r = d.result;
  if (!r) return `<section class="verdict"><div><div class="soft">${esc(d.name)}, drive on ${day(d.date)}</div><div class="word">Waiting for a second count</div><p>Count ${esc(d.name)}${d.others.length ? " and " + d.others.map(o => esc(named(o))).join(", ") : ""} again after the drive. Use the same hours and the same day of the week.</p></div>
    <div>${d.before ? `<div class="ba"><span class="soft">Before</span>${gauge(d.before.rates.all)}<b>${pc(d.before.rates.all.rate)}</b></div>` : ""}</div></section>`;
  const b = d.before.rates.all, a = d.after.rates.all;
  const text = r.verdict === "too small to tell"
    ? `The change could be anything from ${r.low < 0 ? "a fall of " + pts(r.low) : "a rise of " + pts(r.low)} to a rise of ${pts(r.high)}. This count can only notice changes of about ${pts(r.smallest_seen)} or more.${
      r.needs_check || Math.round(r.smallest_if_all_checked * 100) >= Math.round(r.smallest_seen * 100) ? "" : r.smallest_if_all_checked / r.smallest_seen > .8 ? " More checks will hardly help. Next time, take more pictures or video." : ` Checking every two-wheeler you already have would bring that down to about ${pts(r.smallest_if_all_checked)}.`}`
    : `Wearing ${r.verdict} by about <b>${pts(r.net)}</b>${r.others ? " more than at the places with no drive" : ""}. The likely range is ${pts(r.verdict === "fell" ? r.high : r.low)} to ${pts(r.verdict === "fell" ? r.low : r.high)}.`;
  const good = r.verdict === "rose" ? `<p style="margin-top:12px">If it lasts, expect about <b>${pc(r.deaths_cut)}</b> fewer rider deaths on this road (${pc(r.deaths_cut_low)} to ${pc(r.deaths_cut_high)}). <span class="soft">Helmets cut a rider's risk of death by about 42% (Cochrane review).</span></p>` : "";
  const ba = (t, x, y) => `<div class="t">${t}</div><span class="soft">Before</span>${gauge(x)}<b>${pc(x.rate)}</b><span class="soft">After</span>${gauge(y)}<b>${pc(y.rate)}</b>`;
  return `<section class="verdict"><div><div class="soft">${esc(d.name)}, drive on ${day(d.date)}</div><div class="word">${VERDICT[r.verdict]}</div><p>${text}</p>${good}
    ${r.needs_check ? `<p class="error" style="margin-top:12px">One of these counts was never checked by a person. Check it before you share this.</p>` : ""}
    ${r.others ? "" : `<p class="soft" style="margin-top:12px">No comparison place was counted, so something else may have caused this.</p>`}</div>
    <div class="ba">${ba(esc(d.name), b, a)}${d.other_rates.map(o => ba(esc(o.name) + ", no drive", o.before, o.after)).join("")}<span></span>${scale}<span></span></div></section>`;
}
function prove() {
  const done = S.drives.filter(d => d.result), rose = done.filter(d => d.result.verdict === "rose").length;
  return `<h1>${done.length ? `${rose} of ${done.length} ${done.length === 1 ? "drive" : "drives"} clearly raised helmet use` : "Did the drive work?"}</h1>
  <p class="lead">A drive only counts as a success when the rise is bigger than chance, and bigger than the change at a similar place with no drive.</p>
  <div class="bar"><span></span><button data-do="drive">Add a drive</button></div>
  ${S.drives.map(proof).join("")}
  <section class="helper"><div style="display:grid;gap:20px;align-content:start"><h2>How many riders must I count?</h2>
    <label><span>Wearing a helmet now <output id="o1"></output></span><input type="range" id="n1" min="10" max="90" step="5" value="${view.need.rate}"></label>
    <label><span>Rise I want to be able to see <output id="o2"></output></span><input type="range" id="n2" min="3" max="25" value="${view.need.change}"></label></div>
    <div class="out" id="needed" aria-live="polite"></div></section>`;
}
async function needed() {
  if (!$("#n1")) return;
  const a = view.need.rate = +$("#n1").value; const b = view.need.change = Math.min(+$("#n2").value, 97 - a);
  $("#o1").textContent = a + "%"; $("#o2").textContent = b + " points";
  const r = await api(`need?rate=${a / 100}&change=${b / 100}`);
  if ($("#needed")) $("#needed").innerHTML = `<b>${num(r.checks)} pictures</b>checked by a person, with about ${num(r.film)} riders on video. Without the computer, a person has to count ${num(r.by_hand)} riders at the road.<p class="soft small" style="margin-top:10px">Do this before, and again after, at the drive place and at one comparison place. It gives an 80% chance to notice a real rise from ${a}% to ${a + b}%. A smaller rise needs many more riders.</p>`;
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
    if (f.id === "drive") { await api("drives", { place: d.get("place"), date: d.get("date"), others: d.getAll("others") }); await load(); close(); go("prove"); }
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
function draw() {
  const p = page(); $$("#nav a").forEach(a => a.hash === "#" + p ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"));
  $("#main").innerHTML = VIEWS[p](); $("#example").hidden = !S.example; $("#example").textContent = S.note;
  $("#foot").textContent = [S.credit, "HelmetGauge counts. It reads no number plates, names nobody and fines nobody."].filter(Boolean).join(" "); $("#tip").hidden = true;
  if (p === "prove") needed();
}
addEventListener("hashchange", async () => { await load(); if (page() === "check" && (!C || C.survey.id !== view.survey)) await openCheck(); draw(); scrollTo(0, 0); });
document.addEventListener("click", async e => {
  const b = e.target.closest("button,[data-check]"); if (!b) return; const d = b.dataset;
  if (d.do === "add" || b.id === "add") addCount();
  if (d.do === "close") close();
  if (d.do === "all" || d.do === "split") { view.split = d.do === "split"; draw(); }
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
  if ((e.key === "Enter" || e.key === " ") && e.target.matches?.("g[data-check]")) { e.preventDefault(); e.target.dispatchEvent(new MouseEvent("click", { bubbles: true })); return; }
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

(async () => { try { await load(); if (page() === "check") await openCheck(new URLSearchParams(location.search).get("count")); draw(); if (S.job.busy) watch(); } catch (x) { $("#main").innerHTML = `<h1>Can't reach HelmetGauge</h1><p class="lead">${esc(x.message)} Is it still running in the terminal?</p>`; } })();
