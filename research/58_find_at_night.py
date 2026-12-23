"""Does the two-wheeler finder still find riders at dusk, at night and in rain? Real road photos from cars in Delhi NCR (ThirdEye Labs, CC BY 4.0), boxes drawn by the makers.
The finder was never trained or tuned on them. Their heads are blurred for privacy, so helmets cannot be judged here: this is only about finding riders.
usage: 58_find_at_night.py   -> data/find_at_night.json"""
import collections, importlib, json, sys
import numpy as np
from PIL import Image
N = importlib.import_module("57_night_photos")
from helmetgauge.vision import Analyser
def over(a, b):
    x = max(0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])); y = max(0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])); return x * y / (a[2] * a[3] + b[2] * b[3] - x * y)
D = json.load(open(N.B + "annotations/dev.json")); P, name = {}, {c["id"]: c["name"] for c in D["categories"]}
for i, b in N.two_wheelers(D): P.setdefault(i["id"], []).append(b)
M = {}  # every two-wheeler box, also unsure ones, so that a parked bike is not called a mistake
for a in D["annotations"]:
    if name[a["category_id"]] in ("motorcycle", "rider", "bicycle"): M.setdefault(a["image_id"], []).append(a["bbox"])
find, R, wrong = Analyser().find, [], collections.Counter(); I = [i for i in D["images"]]
for n, i in enumerate(I):
    im = Image.open(f"{N.B}images/dev/{i['file_name']}").convert("RGB"); V = [v for v in find.vehicles(im, min_height=60)]; g = np.asarray(im.convert("L"), np.float32)
    for b in P.get(i["id"], []):
        if b[3] >= 90: x, y, w, h = (int(max(t, 0)) for t in b); R.append(dict(photo=i["file_name"], drive=i["clip_id"], when=i["time_of_day"], rain=i["rain"], high=round(b[3]), light=round(float(g[y:y + h, x:x + w].mean())), found=max((over(v.box, b) for v in V), default=0) >= .4))
    for v in V:
        if v.box[3] >= 90: wrong[(i["time_of_day"], "boxes")] += 1; wrong[(i["time_of_day"], "nothing there")] += max((over(v.box, b) for b in M.get(i["id"], [])), default=0) < .15
    if n % 100 == 99: print(n + 1, flush=True)
def share(L):
    if not L: return None
    G = {}; [G.setdefault(r["drive"], []).append(r["found"]) for r in L]; G = list(G.values()); rng = np.random.default_rng(0); B = [np.concatenate([G[k] for k in rng.integers(0, len(G), len(G))]).mean() for _ in range(2000)]
    return dict(riders=len(L), drives=len(G), found=round(np.mean([r["found"] for r in L]) * 100, 1), low=round(np.percentile(B, 2.5) * 100), high=round(np.percentile(B, 97.5) * 100))
out = {}
for h in (90, 140):
    Q = [r for r in R if r["high"] >= h]; out[f"{h} pixels or higher"] = q = {w: share([r for r in Q if r["when"] == w]) for w in ("day", "dusk", "night")} | dict(rain=share([r for r in Q if r["rain"]]), dark_riders=share([r for r in Q if r["light"] < 50])); print(h, q)
out["false finds"] = {w: dict(boxes=wrong[(w, "boxes")], nothing_there=wrong[(w, "nothing there")]) for w in ("day", "dusk", "night")}; print(out["false finds"])
json.dump(out | dict(note="filmed from moving cars, not from a pole; boxes by the makers of the photos"), open("data/find_at_night.json", "w"), indent=1); json.dump(R, open("local/pass/find_night_rows.json", "w"))
