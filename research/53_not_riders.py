"""Pictures of what is not a motorbike rider: cycles, and what the finder boxes by mistake (walkers, carts, autos). From the UVH-26 training photos.
usage: 53_not_riders.py find [PHOTOS.json] -> local/not_riders.json, the finder's boxes where the dataset has no two-wheeler
       53_not_riders.py cut      -> local/crops/not/*.jpg and not.json: the ones in data/not_riders.json, all checked by eye (some of the dataset's cycles are motorbikes)"""
import importlib, json, os, sys, time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from PIL import Image
D = "local/img_more/"; cut = importlib.import_module("26_make_crops").cut
def inside(a, b):
    """How much of a lies in b."""
    x, y = max(a[0], b[0]), max(a[1], b[1]); X, Y = min(a[0] + a[2], b[0] + b[2]), min(a[1] + a[3], b[1] + b[3]); return max(0, X - x) * max(0, Y - y) / (a[2] * a[3])
def known():
    d = json.load(open("local/old/st.json")); n = {i["id"]: i["file_name"].split("/")[-1] for i in d["images"]}; have, A = set(os.listdir(D)), {}
    for a in d["annotations"]:
        if n[a["image_id"]] in have: A.setdefault(n[a["image_id"]], []).append((a["category_id"], a["bbox"]))
    return A
def one(a):
    f, B = a; im = Image.open(D + f).convert("RGB"); out = []
    for i, (b, why) in enumerate(B): c, box = cut(im, b); q = f"{f[:-4]}_{why}{i}.jpg"; c.save("local/crops/not/" + q, quality=90); out.append(dict(file=q, src="not", group=f, who=f"not/{f}/{i}", box=box, label="-", h=round(b[3])))
    return out
if __name__ == "__main__":
    A = known()
    if sys.argv[1] == "find":
        from helmetgauge.vision import Finder
        F = Finder(); t = time.time(); out = []; only = json.load(open(sys.argv[2])) if len(sys.argv) > 2 else A; to = "local/not_riders2.json" if len(sys.argv) > 2 else "local/not_riders.json"; files = sorted(f for f in A if f in only); pool = ThreadPoolExecutor(4)
        for k, (f, im) in enumerate(zip(files, pool.map(lambda f: Image.open(D + f).convert("RGB"), files))):
            for v in F.vehicles(im, conf=.35, min_height=90):
                near = {c: max((max(inside(v.box, b), inside(b, v.box)) for e, b in A[f] if e == c), default=0) for c in {e for e, _ in A[f]}}
                if near.get(8, 0) < .25: out.append(dict(file=f, box=[round(float(x), 1) for x in v.box], conf=round(float(v.conf), 2), on=max(near, key=near.get) if near and max(near.values()) > .5 else 0))
            if k % 250 == 249: json.dump(out, open(to, "w")); print(k + 1, len(out), round(time.time() - t), "s", flush=True)
        json.dump(out, open(to, "w")); print("done", len(out))
    else:
        W = {}
        for r in json.load(open("data/not_riders.json")): W.setdefault(r["file"], []).append((r["box"], r["why"]))
        os.makedirs("local/crops/not", exist_ok=True)
        with ProcessPoolExecutor(4) as p: R = [r for x in p.map(one, [(f, B) for f, B in W.items() if B], chunksize=16) for r in x]
        json.dump(R, open("local/crops/not.json", "w")); print(len(R), "pictures")
