"""The model of today labels the unlabelled photos, and the next model learns from those guesses too (self-training). Guesses are kept as chances.
usage: 49_guess_labels.py cut            -> local/crops/more/*.jpg and more_boxes.json, from the dataset's own boxes
       49_guess_labels.py guess NAME     -> local/crops/more.json, labels by local/rider/NAME.pt (it must not have seen the held-out towns either)"""
import importlib, json, os, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
M26 = importlib.import_module("26_make_crops")
def one(a):
    f, B = a; p = "local/img_more/" + f; out = []
    if not os.path.exists(p): return out
    im = Image.open(p).convert("RGB")
    for n, b in enumerate(B): c, box = M26.cut(im, b); q = f"{f[:-4]}_{n}.jpg"; os.path.exists("local/crops/more/" + q) or c.save("local/crops/more/" + q, quality=90); out.append(dict(file=q, src="more", group=f, who=f"more/{f}/{n}", box=box, h=round(b[3])))
    return out
if __name__ == "__main__":
    if sys.argv[1] == "cut":
        os.makedirs("local/crops/more", exist_ok=True)
        with ProcessPoolExecutor(5) as p: R = [r for x in p.map(one, {f: b for p in ("", "2", "3") if os.path.exists(f"local/sel_more{p}.json") for f, b in json.load(open(f"local/sel_more{p}.json")).items()}.items(), chunksize=16) for r in x]
        json.dump(R, open("local/crops/more_boxes.json", "w")); print(len(R), "two-wheelers cut")
    else:
        from helmetgauge.riders import RiderModel, together
        name = sys.argv[2]; R = json.load(open("local/crops/more_boxes.json")); m = RiderModel(f"local/rider/{name}.safetensors"); Z = []
        for a in range(0, len(R), 256): Z.append(m([(Image.open("local/crops/more/" + r["file"]).convert("RGB"), r["box"]) for r in R[a:a + 256]]))
        p = 1 / (1 + np.exp(-np.concatenate(Z))); json.dump([r | dict(soft=[round(float(t), 3) for t in q]) for r, q in zip(R, p)], open("local/crops/more.json", "w"))
        print(len(R), "guessed; ridden", (p[:, 0] > .5).mean().round(2), "sure about the driver", ((p[:, 3] < .1) | (p[:, 3] > .9))[p[:, 0] > .5].mean().round(2), "bare", (p[:, 3] > .5)[p[:, 0] > .5].mean().round(2))
