"""Round 5, India: draw 240 more NEW frames from UVH-26-Val, never used before, and make contact sheets for blind labelling.
Same rule as round 1 (3+ two-wheelers at least 150 px high). Uses the dataset's own boxes; no model is run."""
import json, os, random, runpy, sys, types, urllib.request
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont

B = "https://huggingface.co/datasets/iisc-aim/UVH-26/resolve/main/"; OLD, OUT = "local/old/", "local/img/"
paths = {p.split("/")[-1]: p for p in json.load(open(OLD + "uvh_files.json"))}
a, b = json.load(open(OLD + "sel.json")), json.load(open("local/sel2.json"))
used = set(json.load(open("local/sel4.json"))) | set(json.load(open("local/sel3.json"))) | set(a["test"]) | set(a["train"]) | set(b["test2"]) | set(b["train2"]) | set(os.listdir(OLD + "uvh"))
d = json.load(open(OLD + "st_val.json")); name = {i["id"]: i["file_name"].split("/")[-1] for i in d["images"]}; boxes = {}
for x in d["annotations"]:
    if x["category_id"] == 8 and x["bbox"][3] >= 150: boxes.setdefault(name[x["image_id"]], []).append(x["bbox"])
ok = sorted(k for k, v in boxes.items() if len(v) >= 3 and k in paths and k not in used)
pick = random.Random(20261226).sample(ok, 240); assert not set(pick) & used
json.dump({k: boxes[k] for k in pick}, open("local/sel5.json", "w")); print(len(ok), "eligible")
def get(k):
    p = OUT + k
    if os.path.exists(p): return 0
    for _ in range(4):
        try:
            z = urllib.request.urlopen(B + paths[k], timeout=60).read(); open(p + ".tmp", "wb").write(z); os.rename(p + ".tmp", p); return len(z)
        except Exception: pass
    return -1
with ThreadPoolExecutor(16) as e: r = list(e.map(get, pick))
print(sum(x for x in r if x > 0) / 1e6, "MB; failed", r.count(-1))
def iou(a, b):
    x = max(0, min(a[0]+a[2], b[0]+b[2]) - max(a[0], b[0])); y = max(0, min(a[1]+a[3], b[1]+b[3]) - max(a[1], b[1])); return x*y / (a[2]*a[3] + b[2]*b[3] - x*y)
L, C = [], []; F = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 22); os.makedirs("local/sheets5", exist_ok=True)
for k in pick:
    im, keep = Image.open(OUT + k).convert("RGB"), []
    for q in boxes[k]:
        if all(iou(q, o) < .6 for o in keep): keep.append(q)
    for q in keep:
        x, y, w, h = q; L.append(dict(i=len(L), img=k, box=q)); C.append(im.crop(tuple(map(int, (max(0, x-.08*w), max(0, y-.1*h), min(im.width, x+1.08*w), min(im.height, y+1.04*h))))))
json.dump(L, open("local/test5_vehicles.json", "w"))
for p in range(0, len(L), 35):
    W = Image.new("RGB", (7*285, 5*300), "black"); g = ImageDraw.Draw(W)
    for j, c in enumerate(C[p:p+35]):
        r = min(281/c.width, 296/c.height); c = c.resize((int(c.width*r), int(c.height*r)), Image.LANCZOS); x, y = (j % 7)*285, (j//7)*300; W.paste(c, (x, y))
        g.rectangle((x, y+272, x+52, y+298), fill="yellow"); g.text((x+3, y+273), str(p+j), fill="black", font=F)
    W.save(f"local/sheets5/t{p//35:02d}.jpg", quality=90)
print(len(pick), "frames", len(L), "vehicles", (len(L)+34)//35, "sheets")
