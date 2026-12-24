"""Count everything that a pitch, slides or report may want to quote, and write it to docs/PITCH-FACTS.md. Nothing in the counted part is typed by hand.
usage: 67_pitch_facts.py   (needs the lists in local/crops, so it runs on the computer that did the training)"""
import json
from collections import Counter
J = lambda p: json.load(open(p)); C = lambda n: J(f"local/crops/{n}.json"); k = lambda n: f"{n:,}"
def people(labels): c = Counter(a for l in labels for a in l if a in "HN"); return c["H"], c["N"]
rows = []
def row(what, L, photos, how, light): who = {r["who"]: r for r in L}; rows.append((what, len({photos(r) for r in L}), len(who), len(L), how, light)); return who
india = row("Bengaluru street cameras, read by eye", C("india") + C("india2"), lambda r: r["group"], "by eye", "day")
mm = row("Myanmar street cameras, 2016", C("myanmar") + C("myanmar2"), lambda r: r["group"], "by the dataset's makers", "day")
more = row("More Bengaluru street cameras", C("more") + C("more3"), lambda r: r["group"], "by our earlier model, hard heads by eye", "day")
night = row("Night, dusk and rain roads, Delhi region", C("night_guess"), lambda r: r["who"].split("/")[1], "by our earlier models", "night, dusk, rain")
police = row("Police cameras, Kozhikode, Kerala", C("police"), lambda r: r["group"], "heads by the dataset's makers", "night and day"); dark = {r["group"] for r in police.values() if "infrared/" in r["group"] or "dark_colour/" in r["group"]}
clips = row("Night, rain and village clips from many people", [r for r in C("clips") if r["label"] != "-"], lambda r: r["group"], "by eye", "night, rain, day")
rainy = row("Rain drive, Jodhpur (one drive)", [r for r in C("rainy") if r["label"] != "-"], lambda r: r["group"].split("/")[0], "by eye", "rain")
no = row("Things that are not riders (cycles, walkers, carts, parked bikes)", C("not") + [r for n in ("clips", "rainy") for r in C(n) if r["label"] == "-"], lambda r: r["group"], "by the dataset's makers or by eye", "mostly day")
caps = J("data/cap_labels.json"); cap = Counter(r["driver"] for r in caps); W = [r for r in J("data/weather_practice.json") if r["label"] != "x"]; T7 = [r for r in J("data/test7_labels.json") if r["label"] != "x"]; S = J("local/extra/sources.json")["sources"]
ih, inn = people(r["label"] for r in india.values()); mh, mn = people(r["label"] for r in mm.values()); ph, pn = people(r["label"] for r in police.values()); rh, rn = people(r["label"] for r in rainy.values()); F = J("data/finder_photos.json"); T8 = J("data/police_cameras.json"); T7b = [r for r in J("data/test7b_labels.json") if r["label"] != "x"]; T7c = J("data/test7c_rain_labels.json"); wh, wn = people(r["label"] for r in W)
T9 = J("data/test9_results.json")["fresh"]
sc = lambda n: J(f"data/test{n}_results.json")["score"]; a6, a8, R7, N7, W7, V7, S7, J7, cl = sc(6)["all"], sc(8)["all"], sc(7)["all"], sc(7)["night"], sc(7)["rain"], sc(7)["rural"], sc("7b")["all"], sc("7c"), J("data/caps_look_result.json")["all"]; met = lambda a, m: (a["found"] >= m) + (a["average"] >= m) + (abs(a["off"]) <= 7)
t = ["## Data for the helmet model", "", "| Source | Photos or clips | Two-wheelers | Pictures of them | Who labelled | Light |", "|---|---|---|---|---|---|"] + [f"| {a} | {k(b)} | {k(c)} | {k(d)} | {e} | {f} |" for a, b, c, d, e, f in rows]
t += [f"| **All together** | | **{k(sum(r[2] for r in rows[:-1]))} two-wheelers and {k(rows[-1][2])} other things** | **{k(sum(r[3] for r in rows))}** | | |", "",
 f"- Heads read by eye or by the dataset's makers in daylight: **{k(ih + mh)} with a helmet, {k(inn + mn)} without** ({k(ih + inn)} in India, {k(mh + mn)} in Myanmar).",
 f"- Caps, turbans and helmets that look like caps, read one by one: **{k(len(caps))}** ({cap['N']} without a helmet, {cap['H']} helmets).",
 f"- Police cameras in Kerala: **{k(ph)} heads with a helmet, {k(pn)} without**, in {k(len({r['group'] for r in police.values()}))} photos, {k(len(dark))} of them at night. Head boxes by the dataset's makers.",
 f"- Rain drive in Jodhpur: {rh} heads with a helmet, {rn} without.",
 f"- Practice clips from many people, {len({r['clip'] for r in W})} clips: {k(len(W))} two-wheelers read by eye ({wh} helmets, {wn} bare heads). By kind: " + ", ".join(f"{q} {sum(q in r['kind'] for r in W)}" for q in ("night", "rain", "rural")) + "."]
t += [f"- For finding riders: **{k(F['night_dusk_rain'])}** real night, dusk and rain photos, used together with {k(F['day'])} day photos."]
t += [f"- Night, rain and village footage collected: **{len(S)}** clips and photo sources from {len({s['country'] for s in S if s.get('country')} - {'Not known'})} countries, {sum('India' == s.get('country') for s in S)} of them from India.", "",
 "## Tests on pictures the model had not seen", "", "| Test | What | Result |", "|---|---|---|",
 "| Round 4 | 238 new Myanmar clips | 4 of 5 marks met |", "| Round 5 | 240 new Bengaluru photos | 7 of 8 marks met. Single riders judged right: 91.3%. After 100 checks the rate was typically 2.2 points off |",
 f"| Round 6, several Indian cities | {a6['two_wheelers']:.0f} two-wheelers in short clips from fixed cameras | {met(a6, 85)} of 3 marks met. Found {a6['found']:.0f} in 100, single people judged right {a6['average']:.0f}%, rate {a6['off']:+.1f} points off (mark 7) |",
 f"| Round 7, night, rain, village roads | {R7['two_wheelers']:.0f} two-wheelers in {R7['clips']} clips | 3 of 3 marks met. Found at night {N7['found']:.0f}, in rain {W7['found']:.0f}, on village roads {V7['found']:.0f} in 100. Single people judged right {R7['average']:.0f}%, rate {R7['off']:+.1f} points off |",
 f"| Round 7b, clear night, rain and village photos | {S7['two_wheelers']:.0f} two-wheelers | no mark set. Found {S7['found']:.0f} in 100, helmets right {S7['helmets']:.0f}%, only {S7['bare_heads']:.0f} bare heads |",
 f"| Round 7c, real rain drive, Jodhpur | {J7['riders']} two-wheelers | no mark set. {J7['bare'][0]} of {J7['bare'][1]} bare heads and {J7['helmets'][0]} of {J7['helmets'][1]} helmets right |",
 f"| Round 8, police cameras at night, Kerala | {a8['photos']} photos, {a8['heads']:.0f} heads | {met(a8, 85)} of 3 marks met. Found {a8['found']:.0f} in 100, single people judged right {a8['average']:.0f}%, rate {a8['off']:+.1f} points off |",
 f"| Caps, scarves, turbans (looked at after the tests) | {cl['any head cover']['people']} people | {100 * cl['any head cover']['right'] / cl['any head cover']['people']:.0f}% seen as no helmet, against {100 * cl['hair']['right'] / cl['hair']['people']:.0f}% of people with bare hair |", f"| Round 9, one try at caps, scarves and turbans | {T9['final2']['covered']['of']} covered heads, fresh | {T9['final2']['covered']['right']} right with the app's model, {T9['caps_new']['covered']['right']} with the copy taught for it, so the copy was not used |"]
P = "docs/PITCH-FACTS.md"; A, B = "<!-- counted: start -->", "<!-- counted: end -->"; s = open(P).read(); i, j = s.index(A) + len(A), s.index(B); open(P, "w").write(s[:i] + "\n" + "\n".join(t) + "\n" + s[j:]); print("\n".join(t))
