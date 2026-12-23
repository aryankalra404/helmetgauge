"""Round 2. Run the improved finder on training frames and on the frames of the used-up first test, and describe what it finds.
Usage: 10_find_again.py PART PARTS. Writes local/found2/PART.pkl"""
import glob, json, os, pickle, sys, time
from PIL import Image
from helmetgauge.vision import Describer, Finder, head_crops, vehicle_crop

q, n = int(sys.argv[1]), int(sys.argv[2]); os.makedirs("local/found2", exist_ok=True)
sel, old = json.load(open("local/sel2.json")), json.load(open("local/old/sel.json"))
fr = [("test1", "local/img/", f) for f in sel["test2"]] + [("old", "local/old/sel/", f) for f in old["train"]] + [("train", "local/img/", f) for f in sel["train2"]]
F, D, t = Finder(), Describer(), time.time(); mine = fr[q::n]
for j in range(0, len(mine), 25):  # saved in small parts, so a stop loses little
    out = f"local/found2/{q}_{j:04d}.pkl"
    if os.path.exists(out): continue
    V, H, C = [], [], []
    for part, d, f in mine[j:j + 25]:
        im = Image.open(d + f).convert("RGB"); vs = F.vehicles(im); F.people(im, vs)
        for v in vs:
            V.append((part, f, v)); C.append(vehicle_crop(im, v)); H += [head_crops(im, p) for p in v.people]
    pickle.dump(dict(v=V, veh=D.vehicles(C), head=D(H)), open(out, "wb")); print(j, len(V), len(H), round(time.time() - t), "s", flush=True)
