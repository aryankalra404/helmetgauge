"""Run the finder on downloaded training frames and save every head it finds (no labels used).
usage: 02_find_heads.py part parts   (frames are split between parts so they can run side by side)"""
import json, os, pickle, sys, time
from PIL import Image
from helmetgauge.vision import Finder, head_crops, to_json

part, parts = int(sys.argv[1]), int(sys.argv[2])
names = list(json.load(open("local/sel2.json"))["train2"])[part::parts]
F, out, t0 = Finder(), {}, time.time()
os.makedirs("local/found", exist_ok=True)
for n in names:
    p = "local/img/" + n
    while not os.path.exists(p):  # still downloading
        if time.time() - t0 > 3000: raise SystemExit("gave up waiting for " + n)
        time.sleep(2)
    im = Image.open(p).convert("RGB")
    v = F.vehicles(im); F.people(im, v)
    out[n] = (v, [[head_crops(im, q) for q in w.people] for w in v])
pickle.dump(out, open(f"local/found/train2_{part}.pkl", "wb"))
print(part, len(out), "frames", sum(len(w.people) for v, _ in out.values() for w in v), "people", round(time.time() - t0), "s")
