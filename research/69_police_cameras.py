"""Real police cameras at night in Kozhikode, Kerala (NIT Calicut, figshare 32310867, CC BY 4.0), most of them in grey night mode. The authors' own head labels say who wears a helmet.
Whole pictures: camera A is for practice and training, all other cameras are only for the final test. The set also has cut-outs of riders the police caught without a helmet:
three roads that are plainly different places go to the test, other roads to training, and what cannot be told apart is left out. A few training cut-outs may come from camera D.
usage: 69_police_cameras.py split                -> data/police_cameras.json (needs local/pass/koz_cam.json and koz_crop.json, the match of every photo with each camera's empty road)
       69_police_cameras.py practice [NAME...]   -> camera A; NAME = a model in local/rider, else the app's own
       69_police_cameras.py cut                  -> riders on training roads, night and (with 70) day, local/crops/police.json
       69_police_cameras.py final                (the other cameras; refuses to run twice)"""
import functools, json, os, sys, zlib
import numpy as np
from PIL import Image
D = "local/extra/night/kozhikode_cameras/"; OUT = "local/extra/police_result.json"; TEST = ("B", "C", "D", "other", "cut-out 0", "cut-out 3", "cut-out 4")
ALL = "local/police/Motorcycle_Safety_Violation_Dataset/"  # the whole set, if it was unpacked here
def photo(f): return D + f if os.path.exists(D + f) else ALL + "images/" + os.path.basename(f).replace("_", "/", 1)
def heads(f):
    W, T = Image.open(photo(f)).size; p = D + "authors_labels/" + os.path.basename(f)[:-4] + ".txt"; p = p if os.path.exists(p) else photo(f).replace("/images/", "/labels/")[:-4] + ".txt"; out = []
    for q in open(p) if os.path.exists(p) else []: c, x, y, w, h = map(float, q.split()[:5]); out.append(("HN"[int(c)], x * W, y * T, h * T))
    return out
def for_practice(f): S = SPLIT(); return S.get(f) in ("train cut-out 1", "train cut-out 6") or (S.get(f) == "train A" and zlib.crc32(f.encode()) % 4 == 0)
@functools.cache
def SPLIT(): return json.load(open("data/police_cameras.json"))
def give(V, H):
    """Heads to the two-wheeler they sit on: the head's middle is in the top half of the box, or just above it."""
    out = [[] for _ in V]; left = []
    for h in H:
        c = [(abs(h[1] - (x + w / 2)) / w + max(0, (h[2] - y) / b - .25), i) for i, (x, y, w, b) in enumerate(V) if x - .05 * w <= h[1] <= x + 1.05 * w and y - .08 * b <= h[2] <= y + .5 * b]
        out[min(c)[1]].append(h) if c else left.append(h)
    return out, left
def run(F, eye):
    rows = []
    for f in F:
        im = Image.open(photo(f)).convert("RGB"); V = eye.find.vehicles(im); from helmetgauge.riders import together; P = [together([z], eye.riders.fit) for z in eye.riders([(im, v.box) for v in V])] if V else []; keep = [i for i, p in enumerate(P) if p["ridden"] >= .5]
        G, left = give([V[i].box for i in keep], heads(f)); rows += [dict(file=f, box=[round(float(q)) for q in V[i].box], labels=[h[0] for h in sorted(g, key=lambda h: h[2])], p={a: round(float(b), 4) for a, b in P[i].items()}) for i, g in zip(keep, G)] + [dict(file=f, labels=[h[0]], size=h[3], p=None) for h in left]
    return rows
def numbers(R):
    n = found = 0; hit = {"H": [0, 0], "N": [0, 0]}; t, s = [], []
    for r in R:
        n += len(r["labels"]); p = r["p"]
        if p is None or not r["labels"]: continue
        L = r["labels"][:2]; found += len(L); q = [p["no_driver"], p["no_behind"]][:len(L)]
        if len(L) == 2 and L[0] != L[1]: q = sorted(q, reverse=L[0] == "N")  # one of a pair is bare: which of the two is not checked
        for l, v in zip(L, q): hit[l][1] += 1; hit[l][0] += (v > .5) == (l == "N"); t.append(l == "N"); s.append(v)
    b, h = (100 * hit[l][0] / hit[l][1] if hit[l][1] else np.nan for l in "NH"); return dict(heads=n, found=100 * found / max(n, 1), bare_heads=hit["N"][1], bare=b, helmets=h, average=(b + h) / 2, labelled=100 - 100 * np.mean(t), computer=100 - 100 * np.mean(s), off=100 * (np.mean(t) - np.mean(s)))
def score(R):
    G = {}; [G.setdefault(r["file"], []).append(r) for r in R]; K = list(G); g = np.random.default_rng(1); B = [numbers([r for i in g.integers(0, len(K), len(K)) for r in G[K[i]]]) for _ in range(500)]
    return {k: round(float(v), 1) for k, v in numbers(R).items()} | dict(photos=len(K), range={k: [round(float(q), 1) for q in np.nanpercentile([b[k] for b in B], (2.5, 97.5))] for k in ("found", "bare", "helmets", "average", "off")})
if __name__ == "__main__":
    do = sys.argv[1]
    if do == "split":
        P = json.load(open("local/pass/koz_cam.json")); S = {}
        for f, (c, near, gap) in P.items(): S[f] = c if near >= .3 and gap >= .15 else "B" if c == "B" else "other"
        for f, road in json.load(open("local/pass/koz_crop.json")).items():
            if road >= 0: S[f] = f"cut-out {road}"
        S = {f: ("test " if c in TEST else "train ") + c for f, c in S.items()}
        json.dump(S, open("data/police_cameras.json", "w"), indent=0); import collections; print(collections.Counter(S.values())); [print(c, len([1 for f in S if S[f].startswith(c)]), "photos", collections.Counter(h[0] for f in S if S[f].startswith(c) for h in heads(f))) for c in ("train", "test")]; sys.exit()
    S = json.load(open("data/police_cameras.json"))
    if do == "cut":
        from helmetgauge.vision import Finder; os.makedirs("local/crops/police", exist_ok=True); find = Finder(); out = []; skipped = 0
        for f in [f for f in S if S[f].startswith("train")] + [f for f, c in (json.load(open("data/police_day.json")) if os.path.exists(ALL) else {}).items() if c == "train"]:
            im = Image.open(photo(f)).convert("RGB"); V = find.vehicles(im); G, _ = give([v.box for v in V], heads(f))
            for i, (v, g) in enumerate(zip(V, G)):
                if not 1 <= len(g) <= 2: skipped += 1; continue
                x, y, w, h = v.box; a, b, c, d = int(max(0, x - .3 * w)), int(max(0, y - .3 * h)), int(min(im.width, x + 1.3 * w)), int(min(im.height, y + 1.1 * h)); k = min(1, 448 / h); m = im.crop((a, b, c, d)); m = m.resize((round(m.width * k), round(m.height * k)), Image.LANCZOS); n = f"{os.path.basename(f)[:-4]}_{i}.jpg"; m.save("local/crops/police/" + n, quality=92)
                out.append(dict(file=n, src="police", group="police/" + f, who=f"police/{f}/{i}", box=[round((x - a) * k, 1), round((y - b) * k, 1), round(w * k, 1), round(h * k, 1)], h=round(h), label="".join(q[0] for q in sorted(g, key=lambda q: q[2]))))  # seen from behind, the driver's head is the higher one
        json.dump(out, open("local/crops/police.json", "w")); print(len(out), "riders cut,", skipped, "left out"); sys.exit()
    from helmetgauge.vision import Analyser
    if do == "final":
        if os.path.exists(OUT): sys.exit("This test has been run already.")
        R = run([f for f in S if S[f].startswith("test")], Analyser()); q = dict(all=score(R), **{c: score([r for r in R if ("cut-out" in S[r["file"]]) == (c == "cut-outs")]) for c in ("whole pictures", "cut-outs")}); json.dump(dict(score=q, rows=R), open(OUT, "w")); [print(k, json.dumps(v)) for k, v in q.items()]
    else:
        F = [f for f in S if for_practice(f)][::int(os.environ.get("EVERY", 1))]
        for name in sys.argv[2:] or ["app"]:
            eye = Analyser(); rider, _, finder = name.partition("@")  # small_p@night_a = that rider model with that finder (local/finder/night_a.pt)
            if rider != "app": from helmetgauge.riders import RiderModel; eye.riders = RiderModel(f"local/rider/{rider}.safetensors")
            if finder: from ultralytics import YOLO; eye.find.bikes = YOLO(f"local/finder/{finder}.pt"); eye.find.bike_class = [k for k, v in eye.find.bikes.names.items() if v == "Two-wheeler"]
            print(name, json.dumps(score(R := run(F, eye))), flush=True); json.dump(R, open(f"local/pass/police_{name}.json", "w"))
