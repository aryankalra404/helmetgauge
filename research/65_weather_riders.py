"""Night, rain and village-road test on openly licensed clips from many people (list, authors and licences in data/weather_sources.json).
Riders are proposed by three finders together with a low bar, so that riders the app misses are in the list too. Their helmets are then read by eye. The helmet model is not used here.
Moments: one every 5 seconds of a clip, at most 3. Two-wheelers at least 110 pixels high.
With "second": only what was added in the second search (photos and 12 clips), and 60 photos drawn at random from each of the two large photo sets.
usage: 65_weather_riders.py propose test|train [second]   -> local/extra/SPLIT_riders.json and pictures
       65_weather_riders.py sheets test|train    -> local/pass/ew_SPLIT_N.jpg"""
import json, os, random, sys
import cv2
from PIL import Image, ImageDraw, ImageOps
HIGH, EVERY, MOST = 110, 5.0, 3
def over(a, b): x = max(0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])); y = max(0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])); return x * y / (a[2] * a[3] + b[2] * b[3] - x * y + 1e-9)
def inside(a, b): x = max(0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])); y = max(0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])); return x * y / min(a[2] * a[3], b[2] * b[3])
def moments(s):
    p = "local/extra/" + s["file"]
    if os.path.isdir(p):
        A = sorted(f for f in os.listdir(p) if f.lower().endswith((".jpg", ".jpeg", ".png"))); yield from ((A.index(f), Image.open(os.path.join(p, f)).convert("RGB")) for f in sorted(random.Random(7).sample(A, min(60, len(A)))))
    elif s.get("photos"): yield 0, ImageOps.exif_transpose(Image.open(p)).convert("RGB")
    else:
        v = cv2.VideoCapture(p); fps = v.get(5) or 25; L = v.get(7) / fps
        for t in [L / 2] if L < 6 else [L * (k + .5) / min(MOST, int(L // EVERY)) for k in range(min(MOST, int(L // EVERY)))]:
            v.set(cv2.CAP_PROP_POS_FRAMES, int(t * fps)); ok, a = v.read()
            if ok: yield t, Image.fromarray(a[..., ::-1])
        v.release()
if __name__ == "__main__":
    split = sys.argv[2]; second = "second" in sys.argv; name = split + ("2" if second else ""); to = f"local/extra/{name}_frames/"
    if sys.argv[1] == "propose":
        import importlib; from ultralytics import YOLO; from helmetgauge.vision import _weights, device
        F = importlib.import_module("62_train_finder"); N = importlib.import_module("57_night_photos"); os.makedirs(to, exist_ok=True); U, C, R = YOLO(_weights("UVH-26-MV-YOLOv11-S.pt")), YOLO("local/models/yolo11m.pt"), []; big = "local/models/UVH-26-MV-YOLOv11-X.pt"; X = YOLO(big) if os.path.exists(big) else None; dev = device()
        for s in json.load(open("local/extra/sources.json"))["sources"]:
            if s["split"] != split or (s.get("round") == 2 or (s.get("photos") or 0) > 1) != second: continue
            for t, im in moments(s):
                f = f"{s['id']}_{t:.2f}.jpg"; im.save(to + f, quality=93)
                z = F.ask(C, im, 1280, .15, ("motorcycle", "person"), dev); B = F.ridden([(b, c) for b, c, k in z if k == "motorcycle"], [(b, c) for b, c, k in z if k == "person" and c > .3], N.inside, N.join)
                for net in [U] + ([X] if X else []): B += [(b, c) for q in (640, 1280) for b, c, _ in F.ask(net, im, q, .1, ("Two-wheeler",), dev)]
                keep = []
                for b, c in sorted(B, key=lambda q: -q[1]):
                    if b[3] >= HIGH and all(over(b, o) < .45 and inside(b, o) < .8 for o in keep): keep.append(b)
                R += [dict(i=0, clip=s["id"], file=s["file"], kind=s["kind"], country=s["country"], author=s["author"], t=round(t, 2), frame=f, box=[round(q) for q in b]) for b in keep]
            print(s["id"], len(R), flush=True)
        for i, r in enumerate(R): r["i"] = i
        json.dump(R, open(f"local/extra/{name}_riders.json", "w")); print(len(R), "to look at, from", len({r["clip"] for r in R}), "clips")
    else:
        R = json.load(open(f"local/extra/{name}_riders.json")); W, N = 236, 8
        for s in range(0, len(R), 48):
            G = Image.new("RGB", (N * W, 6 * (W + 16)), "white"); D = ImageDraw.Draw(G)
            for j, r in enumerate(R[s:s + 48]):
                x, y, w, h = r["box"]; im = Image.open(to + r["frame"]).convert("RGB"); e = max(.8 * h, 1.05 * w); cx = x + w / 2; c = im.crop((int(cx - e / 2), int(y - .08 * h), int(cx + e / 2), int(y - .08 * h + e))).resize((W - 3, W - 3), Image.LANCZOS)
                if "night" in r["kind"]: c = ImageOps.autocontrast(c, cutoff=(0, 1)).point(lambda v: int(255 * (v / 255) ** .75))
                G.paste(c, (j % N * W, j // N * (W + 16) + 15)); D.text((j % N * W + 2, j // N * (W + 16)), f"{r['i']} {'+'.join(r['kind'])[:10]} {r['clip'][-8:]} {h}", fill="black", font_size=13)
            G.save(f"local/pass/ew_{name}_{s // 48}.jpg", quality=88)
        print(len(R), "on", (len(R) - 1) // 48 + 1, "sheets")
