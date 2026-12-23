"""Teach the two-wheeler finder to see at night. It starts from IISc's finder (UVH-26 YOLOv11-S) and learns from real night, dusk and rain photos
(ThirdEye Labs, CC BY 4.0) mixed with Bengaluru day photos (UVH-26-Train, CC BY 4.0), some of these turned dark, so that it stays good by day.
Night labels: the makers' machine boxes where rider and bike fit together, and boxes on which two big finders agree. What only one of them sees is painted grey: not taught as anything.
usage: 62_train_finder.py label            -> finder/set/
       62_train_finder.py label_more N OF  -> adds the second batch: night_more.json (61) and the training roads of the Kerala police cameras (69, 70). N OF: do one share, to run side by side
       62_train_finder.py train NAME [EPOCHS] -> finder/runs/NAME/weights/best.pt
       62_train_finder.py score WEIGHTS...    -> riders found on the practice half of the ThirdEye benchmark (boxes checked by people, never trained on)"""
import collections, importlib, json, os, random, sys
import numpy as np
from PIL import Image, ImageDraw
F = os.environ.get("FINDER", "finder/")
def xywh(b): return [b[0], b[1], b[2] - b[0], b[3] - b[1]]
def over(a, b): x = max(0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])); y = max(0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])); return x * y / (a[2] * a[3] + b[2] * b[3] - x * y + 1e-9)
def ask(net, im, size, conf, want, dev=0):
    r = net.predict(im, imgsz=size, conf=conf, classes=[k for k, v in net.names.items() if v in want], device=dev, verbose=False)[0].boxes; return [(xywh([float(t) for t in b]), float(c), net.names[int(k)]) for b, c, k in zip(r.xyxy.cpu().numpy(), r.conf.cpu().numpy(), r.cls.cpu().numpy())]
def ridden(bikes, people, inside, join):
    """A bike with the person on it as one box, as UVH-26 draws them."""
    out = []
    for b, c in bikes:
        for p, q in people:
            if inside(p, b) > .5: b = join(b, p)
        out.append((b, c))
    return out

def label(more=False, n0=0, of=1):
    from ultralytics import YOLO
    N = importlib.import_module("57_night_photos"); X, C = YOLO(F + "UVH-26-MV-YOLOv11-X.pt"), YOLO(F + "yolo11x.pt"); W = importlib.import_module("55_night_and_rain")
    for a in ("images", "labels"): os.makedirs(f"{F}set/{a}/train", exist_ok=True); os.makedirs(f"{F}set/{a}/val", exist_ok=True)
    R, st, r = [q | dict(at="local/thirdeye/night/" + q["file"], heads=[]) for q in json.load(open("local/thirdeye/night_more.json" if more else "local/thirdeye/night.json"))], collections.Counter(), random.Random(3)
    def save(im, B, name, part, grey=()):
        k = 1280 / max(im.size); d = ImageDraw.Draw(im); [d.rectangle((x, y, x + w, y + h), fill=(114, 114, 114)) for x, y, w, h in grey]; L = []
        for x, y, w, h in B: x1, y1, x2, y2 = max(0, x), max(0, y), min(im.width, x + w), min(im.height, y + h); L.append(f"0 {(x1 + x2) / 2 / im.width:.5f} {(y1 + y2) / 2 / im.height:.5f} {(x2 - x1) / im.width:.5f} {(y2 - y1) / im.height:.5f}")
        if k < 1: im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
        im.save(f"{F}set/images/{part}/{name}.jpg", quality=90); open(f"{F}set/labels/{part}/{name}.txt", "w").write("\n".join(L))
    if more:
        P = importlib.import_module("69_police_cameras"); K = [f for f, c in P.SPLIT().items() if c.startswith("train")] + [f for f, c in json.load(open("data/police_day.json")).items() if c == "train"]
        R += [dict(file="kerala_" + os.path.basename(f), at=P.photo(f), boxes=[], heads=P.heads(f)) for f in K]; R = R[n0::of]
    for n, q in enumerate(R):
        im = Image.open(q["at"]).convert("RGB")
        A = [(xywh(b), c) for k, c, b in q["boxes"] if k == "motorcycle"], [(xywh(b), c) for k, c, b in q["boxes"] if k == "rider"]
        T = [(b, "theirs") for b, c in ridden([m for m in A[0] if m[1] >= .5 and any(N.inside(p, m[0]) > .5 and s >= .5 for p, s in A[1])], [p for p in A[1] if p[1] >= .5], N.inside, N.join)]
        x = [b for s in (640, 960) for b, c, _ in ask(X, im, s, .15, ("Two-wheeler",))]; z = ask(C, im, 1280, .15, ("motorcycle", "person")); c = [b for b, _ in ridden([(b, s) for b, s, k in z if k == "motorcycle"], [(b, s) for b, s, k in z if k == "person" and s > .3], N.inside, N.join)]
        T += [(b, "IISc big") for b in x] + [(b, "public big") for b in c]; G = []
        for b, s in T:
            g = next((g for g in G if max(over(b, o) for o, _ in g) > .5), None); G.append([(b, s)]) if g is None else g.append((b, s))
        good = [g for g in G if len({s for _, s in g}) >= 2 or g[0][1] == "theirs" or any(b[0] <= h[1] <= b[0] + b[2] and b[1] - .05 * b[3] <= h[2] <= b[1] + .4 * b[3] and .08 < h[3] / b[3] < .4 for h in q["heads"] for b in [np.median([o for o, _ in g], 0)])]; bad = [g[0][0] for g in G if g not in good]; B = [np.median([o for o, _ in g], 0).tolist() for g in good]
        bad = [b for b in bad if max((over(b, o) for o in B), default=0) < .1]; st["taught"] += len(B); st["painted grey"] += len(bad); st["photos"] += 1; save(im, B, "n_" + q["file"][:-4], "train", bad)
        if n % 200 == 199: print(n + 1, dict(st), flush=True)
    if more: return print("done", dict(st))
    D = json.load(open(F + "day.json")); dark = 0
    for n, (f, q) in enumerate(sorted(D.items())):
        p = f"{F}day/{f.rsplit('.', 1)[0]}.jpg"
        if not os.path.exists(p): continue
        im = Image.open(p).convert("RGB"); k = im.width / q["size"][0]; B = [[v * k for v in b] for b in q["boxes"]]; part = "val" if n % 10 == 0 else "train"
        if part == "train" and r.random() < .4: im = W.night(im, r.random() * .8, r) if r.random() < .75 else W.rain(im, r.random() * .8, r); dark += 1
        save(im, B, "d_" + f.rsplit(".", 1)[0], part)
    open(F + "set/data.yaml", "w").write(f"path: {os.path.abspath(F)}/set\ntrain: images/train\nval: images/val\nnames:\n  0: Two-wheeler\n"); print(dict(st), "day photos turned dark:", dark)

def train(name, epochs):
    from ultralytics import YOLO
    YOLO(F + "UVH-26-MV-YOLOv11-S.pt").train(data=F + "set/data.yaml", epochs=epochs, imgsz=640, batch=32, optimizer="AdamW", lr0=4e-4, lrf=.05, warmup_epochs=1, freeze=0, mosaic=.6, close_mosaic=3, hsv_v=.5, scale=.5, workers=10, project=os.path.abspath(F + "runs"), name=name, exist_ok=True, seed=1, plots=False, val=True, amp=False)

def score(weights):
    from ultralytics import YOLO
    N = importlib.import_module("57_night_photos"); D = json.load(open(N.B + "annotations/dev.json")); name = {c["id"]: c["name"] for c in D["categories"]}; P, M, out = {}, {}, {}
    for i, b in N.two_wheelers(D): P.setdefault(i["id"], []).append(b)
    for a in D["annotations"]: M.setdefault(a["image_id"], []).append(a["bbox"]) if name[a["category_id"]] in ("motorcycle", "rider", "bicycle") else None
    for w in weights:
        net, H, E, n = YOLO(w), collections.defaultdict(list), collections.Counter(), collections.Counter()
        for i in D["images"]:
            im = Image.open(F + "dev/" + i["file_name"]).convert("RGB"); k = i["width"] / im.width; B = [([v * k for v in b], c) for b, c, _ in ask(net, im, 640, .05, ("Two-wheeler",), 0 if __import__("torch").cuda.is_available() else "mps")]; t = i["time_of_day"]; n[t] += 1
            for b in P.get(i["id"], []):
                if b[3] >= 90:
                    s = max((c for v, c in B if over(v, b) >= .4), default=0); H[t].append(s); H["rain"].append(s) if i["rain"] else None
            for v, c in B:
                if v[3] >= 90 and max((over(v, b) for b in M.get(i["id"], [])), default=0) < .15: E[t, "sure"] += c >= .1; E[t, "sure3"] += c >= .3
        out[w] = {t: dict(riders=len(H[t]), found=round(100 * np.mean([s >= .1 for s in H[t]]), 1), found_at_3=round(100 * np.mean([s >= .3 for s in H[t]]), 1)) | (dict(wrong_per_100=round(100 * E[t, "sure"] / n[t], 1), wrong_at_3=round(100 * E[t, "sure3"] / n[t], 1)) if n[t] else {}) for t in ("day", "dusk", "night", "rain")}
        print(w); [print("  ", t, v) for t, v in out[w].items()]
    json.dump(out, open(F + "scores.json", "w"), indent=1)

if __name__ == "__main__":
    dict(label=label, label_more=lambda: label(True, *map(int, sys.argv[2:4])), train=lambda: train(sys.argv[2], int((sys.argv + ["12"])[3])), score=lambda: score(sys.argv[2:]))[sys.argv[1]]()
