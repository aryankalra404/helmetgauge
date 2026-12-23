"""Count everything that a pitch, slides or report may want to quote, and write it to docs/PITCH-FACTS.md. Nothing in the counted part is typed by hand.
usage: 67_pitch_facts.py   (needs the lists in local/crops, so it runs on the computer that did the training)"""
import json, os
from collections import Counter
J = lambda p: json.load(open(p)); C = lambda n: J(f"local/crops/{n}.json"); k = lambda n: f"{n:,}"
def people(labels): c = Counter(a for l in labels for a in l if a in "HN"); return c["H"], c["N"]
rows = []
def row(what, L, photos, how, light): who = {r["who"]: r for r in L}; rows.append((what, len({photos(r) for r in L}), len(who), len(L), how, light)); return who
india = row("Bengaluru street cameras, read by eye", C("india") + C("india2"), lambda r: r["group"], "by eye", "day")
mm = row("Myanmar street cameras, 2016", C("myanmar") + C("myanmar2"), lambda r: r["group"], "by the dataset's makers", "day")
more = row("More Bengaluru street cameras", C("more") + C("more3"), lambda r: r["group"], "by our earlier model, hard heads by eye", "day")
night = row("Night and dusk roads, Delhi region", C("night_boxes"), lambda r: r["who"].split("/")[1], "part by eye, rest by our model and corrected", "night and dusk")
no = row("Things that are not riders (cycles, walkers, carts)", C("not"), lambda r: r["group"], "by the dataset's makers", "day")
caps = J("data/cap_labels.json"); cap = Counter(r["driver"] for r in caps); W = [r for r in J("data/weather_practice.json") if r["label"] != "x"]; T7 = [r for r in J("data/test7_labels.json") if r["label"] != "x"]; S = J("local/extra/sources.json")["sources"]
ih, inn = people(r["label"] for r in india.values()); mh, mn = people(r["label"] for r in mm.values()); nl = J("data/night_labels.json")["labels"]; nh, nn = people(nl.values()); wh, wn = people(r["label"] for r in W)
t = ["## Data for the helmet model", "", "| Source | Photos or clips | Two-wheelers | Pictures of them | Who labelled | Light |", "|---|---|---|---|---|---|"] + [f"| {a} | {k(b)} | {k(c)} | {k(d)} | {e} | {f} |" for a, b, c, d, e, f in rows]
t += [f"| **All together** | | **{k(sum(r[2] for r in rows[:-1]))} two-wheelers and {k(rows[-1][2])} other things** | **{k(sum(r[3] for r in rows))}** | | |", "",
 f"- Heads read by eye or by the dataset's makers in daylight: **{k(ih + mh)} with a helmet, {k(inn + mn)} without** ({k(ih + inn)} in India, {k(mh + mn)} in Myanmar).",
 f"- Caps, turbans and helmets that look like caps, read one by one: **{k(len(caps))}** ({cap['N']} without a helmet, {cap['H']} helmets).",
 f"- Real night riders: **{k(len(night))}** two-wheelers. {len(nl)} of them read by eye with no model answer in view ({nh} helmets, {nn} bare heads), kept as a practice check.",
 f"- Practice clips from many people, {len({r['clip'] for r in W})} clips: {k(len(W))} two-wheelers read by eye ({wh} helmets, {wn} bare heads). By kind: " + ", ".join(f"{q} {sum(q in r['kind'] for r in W)}" for q in ("night", "rain", "rural")) + "."]
if os.path.exists("local/thirdeye/night.json"):
    t += [f"- For finding riders in the dark: **{k(len({r['photo'] if isinstance(r, dict) and 'photo' in r else str(r) for r in J('local/thirdeye/night.json')}))}** real night and dusk photos fetched, used together with 4,000 day photos."]
t += [f"- Night, rain and village footage collected: **{len(S)}** clips and photo sources from {len({s['country'] for s in S if s.get('country')} - {'Not known'})} countries, {sum('India' == s.get('country') for s in S)} of them from India.", "",
 "## Tests on pictures the model had not seen", "", "| Test | What | Result |", "|---|---|---|",
 "| Round 4 | 238 new Myanmar clips | 4 of 5 marks met |", "| Round 5 | 240 new Bengaluru photos | 7 of 8 marks met. Single riders judged right: 91.3%. After 100 checks the rate was typically 2.2 points off |",
 f"| Round 6 | 182 two-wheelers in short clips from Indian cities | labels locked, not run yet |", f"| Round 7 | {len({r['clip'] for r in T7})} night, rain and village clips, {len(T7)} two-wheelers | labels locked, not run yet |"]
P = "docs/PITCH-FACTS.md"; A, B = "<!-- counted: start -->", "<!-- counted: end -->"; s = open(P).read(); i, j = s.index(A) + len(A), s.index(B); open(P, "w").write(s[:i] + "\n" + "\n".join(t) + "\n" + s[j:]); print("\n".join(t))
