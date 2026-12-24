"use strict";
/* One map, from all of India down to a street. Drawn by MapLibre.
   With internet: streets of the whole country from OpenFreeMap. Without: India's shape, and the streets saved in the project folder.
   Far out it shows people killed without a helmet, state by state (government numbers). Close in it shows the counts at your own places. */
const PLANET = "https://tiles.openfreemap.org/planet", FAR = 8; /* zoomed out further than this, the map is about all of India */
const HOME_INDIA = [[68.1, 6.7], [97.4, 37.1]], EDGE = [[52, -4], [113, 45]];
let MAP = null, mapBox = null, making = false, online = null, moved = false, paper = false;
let INDIA = null, STREETS = null; /* the government numbers; the streets saved for use without internet */
const HEAT = [[.8, "l1", "80% or more"], [.6, "l2", "60 to 79%"], [.4, "l3", "40 to 59%"], [0, "l4", "Under 40%"]];
const shareOf = o => o.riders ? (o.drivers + o.passengers) / o.riders : 0, heat = o => HEAT.find(l => Math.round(shareOf(o) * 100) >= l[0] * 100)[1];
const spots = () => S.places.filter(p => p.spot), ll = p => [p.spot[1], p.spot[0]];
const FC = features => ({ type: "FeatureCollection", features }), F = (type, coordinates, properties = {}) => ({ type: "Feature", properties, geometry: { type, coordinates } });

/* india.json keeps its shapes as drawing paths. Back to longitude and latitude. */
function indiaShapes() {
  const [x0, y1, kx, ky] = INDIA.geo, at = (x, y) => [+(x / kx + x0).toFixed(4), +(y1 - y / ky).toFixed(4)];
  const rings = d => d.split("M").filter(Boolean).map(r => { const L = r.replace("Z", "").split("L").map(p => at(...p.trim().split(/[ ,]+/).map(Number))); return r.includes("Z") ? [...L, L[0]] : L; });
  const states = INDIA.states.filter(o => o.path), dots = [];
  for (const o of INDIA.states) o.dots.forEach((a, j) => { for (let i = 0; i < a.length; i += 2) dots.push(F("Point", at(a[i], a[i + 1]), { c: heat(o), j })); });
  return {
    land: F("MultiPolygon", rings(INDIA.outline).map(r => [r])), edge: F("MultiLineString", rings(INDIA.outline)), inside: F("MultiLineString", rings(INDIA.borders)),
    states: FC(states.map(o => F("MultiPolygon", rings(o.path).map(r => [r]), { name: o.name }))), dots: FC(dots),
    names: FC(states.map(o => F("Point", at(...o.at), { name: o.name, drivers: o.drivers, passengers: o.passengers, all: o.drivers + o.passengers }))),
  };
}
/* the streets saved with the project, for when there is no internet */
function savedStreets() {
  if (!STREETS) return null;
  const m = STREETS, [s, w] = m.box, line = a => { const o = []; for (let i = 0; i < a.length; i += 2) o.push([w + a[i] / 1e5, s + a[i + 1] / 1e5]); return o; }, shut = a => { const o = line(a); o.push(o[0]); return [o]; };
  const plain = t => t.normalize("NFD").replace(/[^\x20-\xff]/g, "").trim(); /* the letters in the saved font */
  return {
    ground: FC([...m.parks.map(a => F("Polygon", shut(a), { k: "park" })), ...m.water.map(a => F("Polygon", shut(a), { k: "water" }))]),
    roads: FC([1, 2, 3].flatMap(k => m.roads[k].map(a => F("LineString", line(a), { k })))),
    names: FC((m.names || []).map(([n, k, a]) => F("LineString", line(a), { n: plain(n), k }))),
    areas: FC((m.areas || []).map(([n, x, y]) => F("Point", [w + x / 1e5, s + y / 1e5], { n: plain(n) }))),
  };
}
let STYLE = null;
async function mapStyle() {
  STYLE ??= await (await fetch("map-style.json")).json(); INDIA ??= await (await fetch("india.json")).json();
  const css = getComputedStyle(document.documentElement), color = Object.fromEntries(["l1", "l2", "l3", "l4"].map(l => [l, css.getPropertyValue("--" + l).trim()]));
  const g = indiaShapes(), o = JSON.parse(JSON.stringify(STYLE)), src = d => ({ type: "geojson", data: d }), fade = v => ["interpolate", ["linear"], ["zoom"], 6.8, v, FAR + .2, 0];
  /* the saved map comes first, so there is something to see at once. The online map goes over it when it answers. */
  const cut = o.layers.findIndex(l => l.type === "symbol"), over = online ? o.layers.slice(0, cut).filter(l => l.type !== "background") : [], names1 = online ? o.layers.slice(cut) : [];
  if (!online) { o.sources = {}; o.glyphs = location.origin + "/{fontstack}-{range}.pbf"; delete o.sprite; }
  STREETS = S.on_map ? await api("streets") : null; const m = savedStreets(), words = [];
  const base = [{ id: "sea", type: "background", paint: { "background-color": ["interpolate", ["linear"], ["zoom"], 8, "#c6cbd4", 9, "#f2f3f0"] } }, { id: "land", type: "fill", source: "land", paint: { "fill-color": "#f2f3f0" } }]; o.sources.land = src(g.land);
  if (m) {
    o.sources.ground = src(m.ground); o.sources.roads = src(m.roads); o.sources.rnames = src(m.names); o.sources.areas = src(m.areas);
    const wide = (a, b, c) => ["interpolate", ["exponential", 1.4], ["zoom"], 10, a, 13.5, b, 18, c], road = (id, k, col, w, z) => ({ id, type: "line", source: "roads", minzoom: z, filter: ["==", "k", k], layout: { "line-cap": "round", "line-join": "round" }, paint: { "line-color": col, "line-width": w } });
    base.push({ id: "ground", type: "fill", source: "ground", minzoom: 9, paint: { "fill-color": ["match", ["get", "k"], "park", "#e3e8e0", "#c6cbd4"] } }, road("r1", 1, "#e1e2e4", wide(.3, 1.2, 9), 11), road("r2", 2, "#d6d8db", wide(.8, 3, 14), 9), road("c3", 3, "#c9ccd0", wide(1.8, 6, 21), 8), road("r3", 3, "#ffffff", wide(1, 4.4, 18), 8));
    const text = { "text-color": "#676d74", "text-halo-color": "#f4f4f3", "text-halo-width": 1.4 };
    words.push({ id: "areas", type: "symbol", source: "areas", minzoom: 12, layout: { "text-field": ["get", "n"], "text-font": ["Noto Sans Regular"], "text-size": 12.5, "text-letter-spacing": .04 }, paint: { ...text, "text-color": "#8a9097" } }, { id: "rnames", type: "symbol", source: "rnames", minzoom: 12.5, layout: { "symbol-placement": "line", "text-field": ["get", "n"], "text-font": ["Noto Sans Regular"], "text-size": 11.5, "symbol-spacing": 420 }, paint: text });
  }
  Object.assign(o.sources, { edge: src(g.edge), inside: src(g.inside), states: src(g.states), dead: src(g.dots), snames: src(g.names) });
  const india = [
    { id: "states", type: "fill", source: "states", maxzoom: FAR + .2, paint: { "fill-color": "#2f62a8", "fill-opacity": 0 } },
    { id: "inside", type: "line", source: "inside", maxzoom: FAR + 1, paint: { "line-color": "#aeb4bb", "line-width": 1, "line-opacity": ["interpolate", ["linear"], ["zoom"], FAR, 1, FAR + 1, 0] } },
    { id: "edge", type: "line", source: "edge", maxzoom: FAR + 1, paint: { "line-color": "#727a83", "line-width": 1.4, "line-opacity": ["interpolate", ["linear"], ["zoom"], FAR, 1, FAR + 1, 0] } },
    { id: "dead", type: "circle", source: "dead", maxzoom: FAR + .2, paint: { "circle-color": ["match", ["get", "c"], ...["l1", "l2", "l3"].flatMap(l => [l, color[l]]), "#d39f1f"], "circle-radius": ["interpolate", ["linear"], ["zoom"], 2.5, .8, 4.6, 1.8, 6, 3, 8, 5], "circle-opacity": fade(.95) } },
  ];
  const names = { id: "snames", type: "symbol", source: "snames", minzoom: 4, maxzoom: 7.6, layout: { "text-field": "", "text-font": ["Noto Sans Bold"], "text-size": ["interpolate", ["linear"], ["zoom"], 4, 11.5, 7, 15], "text-max-width": 9, "symbol-sort-key": ["-", 0, ["get", "all"]] }, paint: { "text-color": "#1c1f22", "text-halo-color": "#fff", "text-halo-width": 1.8 } };
  o.layers = [...base, ...over, ...india, ...words, ...names1, names]; return o;
}
/* the online map is in: put the saved one away, so streets are not drawn twice */
function settle() {
  if (!online || !MAP.getSource("openmaptiles")) return;
  if (!MAP.isSourceLoaded("openmaptiles") || !MAP.areTilesLoaded() || !MAP.queryRenderedFeatures({ layers: ["water", "highway_minor", "highway_motorway_inner", "landuse_residential"] }).length) return void MAP.once("idle", settle);
  for (const l of ["land", "ground", "r1", "r2", "c3", "r3", "areas", "rnames"]) if (MAP.getLayer(l)) MAP.setLayoutProperty(l, "visibility", "none");
  MAP.setPaintProperty("sea", "background-color", STYLE.layers.find(l => l.type === "background").paint["background-color"]);
}
/* which layers show, and which state is picked. Runs after every change of the page. */
function paintIndia() {
  if (!MAP?.getLayer("dead")) return;
  const on = page() === "find", k = view.role, n = k === "driver" ? "drivers" : k === "passenger" ? "passengers" : "all";
  for (const l of ["states", "dead", "snames"]) MAP.setLayoutProperty(l, "visibility", on ? "visible" : "none");
  MAP.setFilter("dead", k === "all" ? null : ["==", "j", k === "driver" ? 0 : 1]);
  MAP.setPaintProperty("states", "fill-opacity", ["case", ["==", ["get", "name"], view.state ?? ""], .13, 0]);
  MAP.setLayoutProperty("snames", "text-field", ["format", ["get", "name"], {}, "\n", {}, ["number-format", ["get", n], { locale: "en-IN" }], { "text-font": ["literal", ["Noto Sans Regular"]] }]);
}
const isFar = () => MAP ? MAP.getZoom() < FAR : view.far;
const small = () => mapBox.clientWidth < 600;
/* all your places */
function home(slow) {
  if (!MAP) return; const P = spots(); moved = false; if (!P.length) return homeIndia(slow);
  const X = P.map(p => p.spot[1]), Y = P.map(p => p.spot[0]);
  MAP.fitBounds([[Math.min(...X), Math.min(...Y)], [Math.max(...X), Math.max(...Y)]], { padding: paper ? 60 : small() ? { top: 130, bottom: 46, left: 52, right: 70 } : { top: 70, bottom: 110, left: 90, right: 130 }, maxZoom: 15, animate: !!slow, duration: 2200 });
}
function homeIndia(slow) { if (!MAP) return; moved = false; homeIndia.on = true; MAP.fitBounds(HOME_INDIA, { padding: small() ? { top: 96, bottom: 8, left: 8, right: 8 } : { top: 18, bottom: 18, right: 18, left: Math.max(18, Math.min(230, mapBox.clientWidth - 640)) }, animate: !!slow, duration: 2200 }); }
/* one place, a little left of the camera's picture when there is one */
function goTo(p, z = 14.6, beside) { if (!MAP || !p?.spot) return; moved = true; goTo.last = [Date.now(), p, z, beside]; MAP.flyTo({ center: ll(p), zoom: z, offset: beside ? small() ? [0, -150] : [-190, 0] : [0, 0], duration: 1600 }); }
const inView = p => { const q = MAP.project(ll(p)); return q.x > 10 && q.y > 10 && q.x < mapBox.clientWidth - 10 && q.y < mapBox.clientHeight - 10; };
/* keep the places' dots on their spots while the map moves. Far out they would lie on top of each other, so one pin stands for all. */
function look() {
  if (!MAP) return; const g = $("#spots", mapBox), P = spots(), Q = P.map(p => MAP.project(ll(p))), W = mapBox.clientWidth;
  const X = Q.map(q => q.x), Y = Q.map(q => q.y), one = P.length > 1 ? MAP.getZoom() < 12 && Math.hypot(Math.max(...X) - Math.min(...X), Math.max(...Y) - Math.min(...Y)) < 210 : MAP.getZoom() < 10.5;
  g.classList.toggle("one", one);
  if (one && P.length) { const c = MAP.project([P.reduce((n, p) => n + p.spot[1], 0) / P.length, P.reduce((n, p) => n + p.spot[0], 0) / P.length]); $(".pin", g)?.setAttribute("transform", `translate(${c.x.toFixed(1)} ${c.y.toFixed(1)})`); }
  else $$(".spot", g).forEach(s => { const q = MAP.project([+s.dataset.lng, +s.dataset.lat]); s.setAttribute("transform", `translate(${q.x.toFixed(1)} ${q.y.toFixed(1)})`); s.classList.toggle("left", q.x > W - 60 - s.dataset.w * 6.6); });
  const n = $("#nothing"); if (n) n.hidden = one || isFar() || !P.length || !!view.placing || P.some(inView);
}
function mapHtml() {
  mapBox = document.createElement("div"); mapBox.className = "map";
  mapBox.innerHTML = `<div class="canvas"></div><div class="float zoom noprint"><button data-zoom="1" aria-label="Zoom in">+</button><button data-zoom="-1" aria-label="Zoom out">−</button><button data-zoom="0" aria-label="Show all places" data-tip="Show all places"><svg viewBox="0 0 16 16"><path d="M2 6V2h4M10 2h4v4M14 10v4h-4M6 14H2v-4" style="stroke:currentColor;stroke-width:1.7"/></svg></button></div><span class="osm"></span>`;
}
const credit = () => { $(".osm", mapBox).innerHTML = online !== false ? `<a href="https://openfreemap.org" target="_blank" rel="noreferrer">OpenFreeMap</a> © <a href="https://www.openmaptiles.org" target="_blank" rel="noreferrer">OpenMapTiles</a> © <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">OpenStreetMap</a>. States: Natural Earth` : `No internet: ${S.on_map ? "showing the saved streets" : "streets are not saved for these places"}. © OpenStreetMap, Natural Earth`; };
const reachable = async () => { try { return (await fetch(PLANET, { cache: "no-store", signal: AbortSignal.timeout(5000) })).ok; } catch { return false; } };
async function restyle(now) { if (!MAP || online === now) return; online = now; credit(); MAP.setStyle(await mapStyle()); paintIndia(); MAP.off("idle", settle); if (now) MAP.once("idle", settle); }
async function makeMap() {
  if (MAP || making) return; making = true;
  credit(); const style = await mapStyle(); if (!mapBox.isConnected) { making = false; return; }
  try { MAP = new maplibregl.Map({ container: $(".canvas", mapBox), style, bounds: HOME_INDIA, minZoom: 2.3, maxZoom: 18, maxBounds: EDGE, attributionControl: false, dragRotate: false, pitchWithRotate: false, touchPitch: false, renderWorldCopies: false, fadeDuration: 150, canvasContextAttributes: { preserveDrawingBuffer: true } }); }
  catch { $(".canvas", mapBox).innerHTML = `<div class="empty"><h2>The map can't be drawn here</h2><p class="soft">This browser has 3D graphics (WebGL) turned off. The numbers on the left still work.</p></div>`; return; }
  MAP.touchZoomRotate.disableRotation(); MAP.keyboard.disableRotation();
  const over = document.createElementNS("http://www.w3.org/2000/svg", "svg"); over.id = "spots"; over.setAttribute("role", "group"); over.setAttribute("aria-label", "Your places"); MAP.getCanvasContainer().append(over);
  MAP.on("style.load", paintIndia); MAP.on("move", look);
  MAP.on("movestart", e => { if (e.originalEvent) moved = true; });
  MAP.on("zoom", () => { if (page() !== "find" || paper || !mapBox.isConnected) return; const f = view.far ? MAP.getZoom() < FAR + .1 : MAP.getZoom() < FAR - .1; if (f !== view.far) { view.far = f; draw(); } });
  MAP.on("resize", () => { if (!mapBox.isConnected) return; if (goTo.last && Date.now() - goTo.last[0] < 1600 && !paper) return goTo(...goTo.last.slice(1)); /* a resize stops the flight, so set off again */ if (!moved && !paper) (view.far && page() === "find" ? homeIndia : home)(); look(); });
  let bad = 0; MAP.on("error", async e => { if (e.sourceId === "openmaptiles" && online && ++bad >= 3) { bad = -99; if (!(await reachable())) await restyle(false); bad = 0; } });
  addEventListener("offline", () => restyle(false)); addEventListener("online", async () => { if (await reachable()) restyle(true); });
  MAP.on("click", async e => {
    if (view.placing) {
      if (MAP.getZoom() < 12) return MAP.flyTo({ center: e.lngLat, zoom: Math.max(MAP.getZoom() + 3, 9.5), duration: 900 });
      const id = view.placing; view.placing = null; mapBox.classList.remove("placing");
      try { await api("map", { spots: { [id]: `${e.lngLat.lat.toFixed(5)}, ${e.lngLat.lng.toFixed(5)}` } }); await load(); } catch (x) { alert(x.message); } view.open = id; draw(); if (LIVE?.place === id) goTo(S.places.find(here), 14.6, true); return;
    }
    if (page() !== "find" || !view.far) return; const f = MAP.queryRenderedFeatures(e.point, { layers: ["states"] })[0]; if (f) { view.state = f.properties.name; draw(); }
  });
  MAP.on("mousemove", e => {
    if (page() !== "find" || !view.far || !MAP.getLayer("states") || e.originalEvent.target.closest?.("[data-tip]")) return;
    const f = MAP.queryRenderedFeatures(e.point, { layers: ["states"] })[0], o = f && INDIA.states.find(o => o.name === f.properties.name); MAP.getCanvas().style.cursor = o ? "pointer" : ""; if (!o) return;
    tip.textContent = `${o.name}\n${num(o.drivers + o.passengers)} killed without a helmet\n${o.riders ? `${pc(shareOf(o))} of the ${num(o.riders)} riders killed` : "No riders killed"}`; tip.hidden = false;
    tip.style.left = Math.max(8, Math.min(e.originalEvent.clientX - tip.offsetWidth / 2, innerWidth - tip.offsetWidth - 8)) + "px"; tip.style.top = Math.max(8, e.originalEvent.clientY - tip.offsetHeight - 14) + "px";
  });
  const answer = reachable(); MAP.once("style.load", async () => restyle(await answer));
  if (view.far) homeIndia(); else home(); placeMap(); if (LIVE && !view.far) goTo(S.places.find(here), 14.6, true);
}
addEventListener("beforeprint", () => { if (!MAP || !mapBox.isConnected) return; paper = { center: MAP.getCenter(), zoom: MAP.getZoom(), moved }; mapBox.style.cssText = "width:718px;height:380px;right:auto;bottom:auto"; MAP.resize(); home(); look(); MAP.redraw(); });
addEventListener("afterprint", () => { if (!paper) return; const p = paper; mapBox.style.cssText = ""; MAP.resize(); paper = false; MAP.jumpTo(p); moved = p.moved; look(); });
