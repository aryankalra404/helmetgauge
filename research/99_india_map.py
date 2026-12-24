"""The India page of the app: riders killed without a helmet in 2025, state by state, as dots. Their colour is the share of all riders killed there (Annexure 29(c)).
Numbers: Annexure 37 of "Road Accidents in India 2025" (Ministry of Road Transport and Highways), read from the PDF and checked against its own totals.
Shapes: Natural Earth 1:10m (public domain), with the outline of India as India draws it. Only borders between two Indian states are drawn.
Dots are spread at random inside each state. They are not the places of crashes.
Needs in local/india/: morth2025.pdf, ne_10m_admin_0_countries_ind.zip, ne_10m_admin_1_states_provinces.zip (links in docs/DATA.md)
usage: uv run --no-project --with pypdf --with pyshp --with shapely python research/99_india_map.py -> src/helmetgauge/web/india.json"""
import json, math, random, re
import pypdf, shapefile
from shapely.geometry import LineString, MultiLineString, Point, shape
from shapely.ops import linemerge, unary_union
from shapely.prepared import prep
D, EACH, W = "local/india/", 20, 1000
pages = [p.extract_text() or "" for p in pypdf.PdfReader(D + "morth2025.pdf").pages[210:240]]; text = next(t for t in pages if t.startswith("Annexure 37")); text = text[:text.index("43,236")]
n = lambda t: int(t.replace(",", "")); rows = {}
for line in text.splitlines():
    m = re.match(r"(\d+) ([A-Z][A-Za-z&. ]+?) ((?:[\d,]+ ?){14})$", line.strip())
    if m: v = [n(t) for t in m[3].split()]; assert v[0] + v[5] == v[10], line; rows[m[2]] = (v[0], v[5])
assert len(rows) == 36 and sum(d for d, _ in rows.values()) == 43236 and sum(p for _, p in rows.values()) == 15925, (len(rows), rows)
riders = next(t for t in pages if "Annexure 29 (c)" in t); riders = riders[riders.rindex("S.No States/UTs"):]; killed = {m[2]: n(m[3].split()[-1]) for m in (re.match(r"(\d+) ([A-Z][A-Za-z&. ]+?) ((?:[\d,]+ ?){9})$", l.strip()) for l in riders.splitlines()) if m}
assert killed.keys() == rows.keys() and sum(killed.values()) == 88070 and all(sum(rows[k]) <= killed[k] for k in rows)
ALIAS = {"Orissa": "Odisha", "Uttaranchal": "Uttarakhand", "Jammu and Kashmir": "Jammu & Kashmir", "Andaman and Nicobar": "Andaman & Nicobar Islands", "Dadra and Nagar Haveli and Daman and Diu": "D & N Haveli and Daman & Diu", "Dadra and Nagar Haveli": "D & N Haveli and Daman & Diu", "Daman and Diu": "D & N Haveli and Daman & Diu"}
R = shapefile.Reader(D + "ne_10m_admin_0_countries_ind.zip", encoding="utf-8"); india = next(shape(r.shape.__geo_interface__) for r in R.iterShapeRecords() if r.record["ADM0_A3"] == "IND").buffer(0)
P, extra = {}, {}
for r in shapefile.Reader(D + "ne_10m_admin_1_states_provinces.zip", encoding="utf-8").iterShapeRecords():
    a, name = r.record["adm0_a3"], r.record["name"]; g = lambda: shape(r.shape.__geo_interface__).buffer(0)
    if a == "IND": k = ALIAS.get(name, name); P.setdefault(k, []).append(g())
    elif a in ("PAK", "KAS", "CHN") and 72 < r.shape.bbox[2] and r.shape.bbox[3] > 32:
        q = g().intersection(india)
        if q.area > .05: extra[name] = q; print("inside India's outline too:", a, name, round(q.area, 2))
P = {k: unary_union(v).intersection(india) for k, v in P.items()}; print("no shape:", set(rows) - set(P), "no numbers:", set(P) - set(rows))
rest = india.difference(unary_union(list(P.values())).buffer(1e-6))
for part in getattr(rest, "geoms", [rest]):  # what the state file leaves out goes to Jammu & Kashmir (west of 74.6 E, south of 35 N) or Ladakh; slivers to the state they touch most
    c = part.centroid; k = ("Jammu & Kashmir" if c.x < 74.6 and c.y < 35 else "Ladakh") if part.area > .05 and c.y > 32 else max(P, key=lambda s: P[s].buffer(.02).intersection(part).area)
    P[k] = unary_union([P[k], part.buffer(1e-6)])
x0, y0, x1, y1 = india.bounds; c = math.cos(math.radians(23)); s = W / ((x1 - x0) * c); H = round((y1 - y0) * s); xy = lambda x, y: (round((x - x0) * c * s, 1), round((y1 - y) * s, 1))
def path(g, close, tol, small=0):
    out = ""
    for q in getattr(g, "geoms", [g]):
        if close and q.area < small: continue
        q = q.simplify(tol)
        if q.is_empty: continue
        for L in ([q.exterior] if close else [q]): p = [xy(*t[:2]) for t in L.coords]; out += "M" + "L".join(f"{a:g} {b:g}" for a, b in p[:-1] if True) + ("Z" if close else f"L{p[-1][0]:g} {p[-1][1]:g}")
    return out
names = sorted(P); borders = []
for i, a in enumerate(names):
    for b in names[i + 1:]:
        if P[a].distance(P[b]) < .001:
            t = P[a].boundary.intersection(P[b].buffer(.004)); L = [q for q in getattr(t, "geoms", [t]) if isinstance(q, LineString) and q.length > .02]
            if L: m = linemerge(MultiLineString(L)); borders += list(getattr(m, "geoms", [m]))
random.seed(7); states = []
for k in sorted(rows, key=lambda k: -sum(rows[k])):
    d, p = rows[k]; o = dict(name=k, drivers=d, passengers=p, riders=killed[k], dots=[[], []])
    if k in P:
        g, (a, b, e, f), T = prep(P[k].buffer(-.06) if P[k].area > .5 else P[k]), P[k].bounds, []; want = [round(d / EACH), round(p / EACH)]
        while len(T) < sum(want):  # the best of a few tries, so dots do not sit on each other
            Q = [q for q in ((random.uniform(a, e), random.uniform(b, f)) for _ in range(40)) if g.contains(Point(q))][:6]
            if Q: T.append(max(Q, key=lambda q: min((math.hypot(q[0] - t[0], q[1] - t[1]) for t in T), default=1)) if random.random() < .8 else Q[0])
        random.shuffle(T); T = [xy(*t) for t in T]; o["dots"] = [[v for t in T[:want[0]] for v in t], [v for t in T[want[0]:] for v in t]]; big = max(getattr(P[k], "geoms", [P[k]]), key=lambda q: q.area); o["at"] = xy(*big.representative_point().coords[0]); o["path"] = path(P[k], 1, .03, .002 if P[k].area < .5 else .02)
    states.append(o)
out = dict(year=2025, each=EACH, size=[W, H], geo=[round(x0, 5), round(y1, 5), round(c * s, 5), round(s, 5)], outline=path(india, 1, .02, .004), borders=path(MultiLineString(borders), 0, .02), states=states, source="Road Accidents in India 2025, Ministry of Road Transport and Highways, Annexures 29(c) and 37", credit="Map: Natural Earth")
json.dump(out, open("src/helmetgauge/web/india.json", "w"), separators=(",", ":"), ensure_ascii=False); print(H, len(json.dumps(out)) // 1000, "KB", sum(len(d) // 2 for o in states for d in o["dots"]), "dots", [(o["name"], o["drivers"] + o["passengers"]) for o in states[:5]])
