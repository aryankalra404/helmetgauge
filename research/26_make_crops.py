"""Pictures of whole two-wheelers with their labels, to train one model that answers everything at once.
Myanmar: practice towns only, labels from the dataset. India: our own labels on UVH-26 pictures.
usage: 26_make_crops.py myanmar|india   -> local/crops/SOURCE/*.jpg and local/crops/SOURCE.json
Label: one letter per person, driver first: H helmet, N none, U cannot tell. "-" nobody is riding. A trailing "?" = the others are not labelled."""
import importlib, json, os, pickle, sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
from helmetgauge.track import Tracker
from helmetgauge.vision import _iou
C = importlib.import_module("22_myanmar_clips"); T23 = importlib.import_module("23_follow_practice"); letters = importlib.import_module("25_score_video").letters
OUT = "local/crops/"

def cut(im, b, high=448):
    """The two-wheeler with room around it, so that training can shift and zoom. Returns the picture and the box inside it."""
    x, y, w, h = b; X = (int(max(0, x - .3 * w)), int(max(0, y - .3 * h)), int(min(im.width, x + 1.3 * w)), int(min(im.height, y + 1.2 * h)))
    c = im.crop(X); s = min(1, high * 1.5 / c.height); c = c.resize((max(1, round(c.width * s)), max(1, round(c.height * s))), Image.LANCZOS) if s < 1 else c
    return c, [round((x - X[0]) * s, 1), round((y - X[1]) * s, 1), round(w * s, 1), round(h * s, 1)]

def myanmar(clip):
    L = T23.labels(clip); T, K = Tracker(), []
    for t, f, cam in T23.finds(clip): K += T.step(t, f, camera=cam)
    K = [k for k in K + T.end() if len(k.times) >= 3]; M, ids = T23.pair(K, L); want = {}
    name = {g: letters(Counter(l for _, l in d.values()).most_common(1)[0][0]) for g, d in L.items()}; used = Counter()
    for k, m in zip(K, M):
        if m.size and m.max() >= 3:  # the moments in which our box is this labelled motorbike
            g = ids[int(m.argmax())]; ok = [(round(t * 10), b) for t, b in zip(k.times, k.boxes) if b[3] >= 110 and round(t * 10) in L[g] and _iou(b, L[g][round(t * 10)][0]) > .5]
            for i in sorted({int(i) for i in np.linspace(0, len(ok) - 1, min(6, len(ok)))}) if ok else []:
                if used[g] < 6: want.setdefault(ok[i][0], []).append((ok[i][1], name[g], g)); used[g] += 1
        elif len(k.times) >= 25 and k.moved < .3 and k.height >= 110:  # stood still all the time and nobody labelled it: parked
            for i in (0, len(k.times) // 2, len(k.times) - 1): want.setdefault(round(k.times[i] * 10), []).append((k.boxes[i], "-", f"parked{k.id}"))
    out = []; F = sorted(os.listdir(f"{C.D}clips/{clip}"))
    for f, Q in want.items():
        im = Image.open(f"{C.D}clips/{clip}/{F[f]}").convert("RGB")
        for n, (b, l, g) in enumerate(Q): c, box = cut(im, b); p = f"{clip}_{f}_{n}.jpg"; c.save(OUT + "myanmar/" + p, quality=90); out.append(dict(file=p, group=clip, who=f"{clip}/{g}", box=box, label=l, h=round(b[3])))
    return out

def india():
    R, seen = [], {}
    def add(frame, box, label, part):
        if any(_iou(box, b) > .5 for b in seen.setdefault(frame, [])): return
        seen[frame].append(box); R.append((frame, box, label, part))
    for f, part in (("test2_labels", "old"), ("train_two_labels", "old"), ("test3_labels", "check")):
        for r in json.load(open(f"data/{f}.json")): add(r["frame"], r["box"], r["label"], part)
    for r in pickle.load(open("local/dev_matched.pkl", "rb"))[1]: add(r["frame"], r["box"], r["label"], "old")
    V = {}; import glob
    for g in sorted(glob.glob("local/found2/*.pkl")):
        for _, f, v in pickle.load(open(g, "rb"))["v"]: V.setdefault(f, []).append(v)
    sel = {}
    for q in (0, 1): sel.update(pickle.load(open(f"local/found/train2_{q}.pkl", "rb")))
    H = [(r["key"].split("|")[0], sel[r["key"].split("|")[0]][0][int(r["key"].split("|")[1])].people[int(r["key"].split("|")[2])].head, r["label"]) for r in json.load(open("data/train_head_labels.json"))]
    H += [(r["frame"], r["head"], r["label"]) for r in json.load(open("data/train_unsure_heads.json"))]
    for f, h, l in H:  # one labelled head: use it for the driver, when that person is the clearest and sits in front
        c = [(np.hypot(h[0] - p.head[0], h[1] - p.head[1]) / h[2], v) for v in V.get(f, []) for p in v.people[:1] if p.main]
        if c and min(c, key=lambda t: t[0])[0] < .3: add(f, min(c, key=lambda t: t[0])[1].box, l + "?", "old")
    out = []; by = {}
    for r in R: by.setdefault(r[0], []).append(r)
    for f, Q in by.items():
        p = next((d + f for d in IMG if os.path.exists(d + f)), None)
        if p is None: print("no picture", f); continue
        im = Image.open(p).convert("RGB")
        for n, (_, b, l, part) in enumerate(Q): c, box = cut(im, b); q = f"{f[:-4]}_{n}.jpg"; c.save(OUT + "india/" + q, quality=90); out.append(dict(file=q, group=f, who=f"{f}/{n}", box=box, label=l, part=part, h=round(b[3])))
    return out

IMG = [f"local/img/{d}/" for d in ([""] + os.listdir("local/img"))]
if __name__ == "__main__":
    kind = sys.argv[1]; os.makedirs(OUT + kind, exist_ok=True)
    if kind == "india": out = india()
    else:
        J = [c for c in sorted(os.listdir(C.D + "clips")) if c.rsplit("_", 1)[0] in C.PRACTICE and len(os.listdir(C.D + "clips/" + c)) == 100]
        for c in J: T23.finds(c)
        with ProcessPoolExecutor(5) as p: out = [r for R in p.map(myanmar, J) for r in R]
    json.dump(out, open(f"{OUT}{kind}.json", "w")); print(kind, len(out), "pictures of", len({r["who"] for r in out}), "two-wheelers", Counter(r["label"] for r in out).most_common(12))
