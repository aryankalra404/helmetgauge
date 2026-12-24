"""Clear daytime pictures from India (list, authors and licences in local/clear/sources.json): are riders with sharp faces judged right too?
Sides, fixed before any rider was looked at: practice = EdgeVision (Gujarat) and IMVTD (Chennai campus); test = DATS_2022 (another author and state) and the Wikimedia Commons files. No author is on both sides.
Riders are proposed by the public finders with a low bar, never by the helmet model. Helmets are read by eye. No helmet rate may be quoted from these pictures: many were found by searching for helmets.
usage: 93_clear_riders.py propose test|practice [PART PARTS]   -> local/clear/SIDE_PART.json
       93_clear_riders.py sheets test|practice [MOST]          -> local/clear/SIDE_riders.json and SIDE_N.jpg"""
import glob, importlib, json, os, random, sys
import cv2
from PIL import Image, ImageDraw, ImageOps
P = importlib.import_module("65_weather_riders"); W, N = 236, 8
def side(s): return "test" if s["side"] == "test" or s["author"].startswith("Bhakti") else "practice"
def moments(s):
    p = "local/clear/" + s["file"]
    if s["kind"] == "photo": yield 0, ImageOps.exif_transpose(Image.open(p)).convert("RGB"); return
    v = cv2.VideoCapture(p); fps = v.get(5) or 25
    for t in range(3, int(v.get(7) / fps), 8):
        v.set(cv2.CAP_PROP_POS_FRAMES, int(t * fps)); ok, a = v.read()
        if ok: yield t, Image.fromarray(a[..., ::-1])
if __name__ == "__main__":
    what, name = sys.argv[1:3]
    if what == "propose":
        from ultralytics import YOLO; from helmetgauge.vision import _weights, device
        F, J = importlib.import_module("62_train_finder"), importlib.import_module("57_night_photos"); part, parts = (int(v) for v in sys.argv[3:5]) if len(sys.argv) > 3 else (0, 1); R, dev = [], device(); U, C = YOLO(_weights("UVH-26-MV-YOLOv11-S.pt")), YOLO("local/models/yolo11m.pt"); os.makedirs("local/clear/frames", exist_ok=True)
        for s in [s for s in json.load(open("local/clear/sources.json")) if side(s) == name][part::parts]:
            for t, im in moments(s):
                f = os.path.basename(s["file"]).rsplit(".", 1)[0] + f"_{t}.jpg"
                if max(im.size) > 2600: im.thumbnail((2600, 2600), Image.LANCZOS)
                z = F.ask(C, im, 1280, .15, ("motorcycle", "person"), dev); B = F.ridden([(b, c) for b, c, k in z if k == "motorcycle"], [(b, c) for b, c, k in z if k == "person" and c > .3], P.inside, J.join) + [(b, c) for q in (640, 1280) for b, c, _ in F.ask(U, im, q, .1, ("Two-wheeler",), dev)]; keep = []
                for b, c in sorted(B, key=lambda q: -q[1]):
                    if b[3] >= 150 and all(P.over(b, o) < .45 and P.inside(b, o) < .8 for o in keep): keep.append(b)
                if keep: im.save("local/clear/frames/" + f, quality=93)
                R += [dict(clip=s["file"], author=s["author"], frame=f, box=[round(q) for q in b]) for b in keep]
            json.dump(R, open(f"local/clear/{name}_{part}.json", "w"))
        print("DONE", len(R), "riders to look at")
    else:
        R = [r for f in sorted(glob.glob(f"local/clear/{name}_[0-9].json")) for r in json.load(open(f))]; most = int(sys.argv[3]) if len(sys.argv) > 3 else 9999; r_ = random.Random(10); r_.shuffle(R); n, K = {}, []
        for r in R:  # at most 3 from one picture
            if n.get(r["frame"], 0) < 3 and len(K) < most: n[r["frame"]] = n.get(r["frame"], 0) + 1; K.append(r | dict(i=len(K)))
        json.dump(K, open(f"local/clear/{name}_riders.json", "w"))
        for s in range(0, len(K), 48):
            G = Image.new("RGB", (N * W, 6 * (W + 16)), "white"); D = ImageDraw.Draw(G)
            for j, r in enumerate(K[s:s + 48]):
                x, y, w, h = r["box"]; im = Image.open("local/clear/frames/" + r["frame"]); e = max(.62 * h, .95 * w); cx = x + w / 2; c = im.crop((int(cx - e / 2), int(y - .08 * h), int(cx + e / 2), int(y - .08 * h + e))).resize((W - 3, W - 3), Image.LANCZOS); G.paste(c, (j % N * W, j // N * (W + 16) + 15)); D.text((j % N * W + 2, j // N * (W + 16)), f"{r['i']}", fill="black", font_size=14)
            G.save(f"local/clear/{name}_{s // 48}.jpg", quality=90)
        print(len(R), "found,", len(K), "kept,", (len(K) - 1) // 48 + 1, "sheets")
