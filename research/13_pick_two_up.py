"""Choose training vehicles that may carry two people (plus some at random) and draw them for labelling.
Usage: 13_pick_two_up.py BATCH LIKELY RANDOM. Adds to local/two_pick.json and draws local/sheets4/BATCH_*.jpg.
Labels go to local/two_labels.txt as "number LABEL", driver first."""
import glob, json, os, pickle, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BATCH, NL, NR = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); old = json.load(open("local/two_pick.json")) if os.path.exists("local/two_pick.json") else []; n0 = len(old)
V = [t for g in sorted(glob.glob("local/found2/*.pkl")) for t in pickle.load(open(g, "rb"))["v"] if t[0] == "train"]
files = sorted(glob.glob("local/found2/*.pkl")); before = set(json.load(open("local/two_files.json"))) if n0 else set(); V = [t for g in files if g not in before for t in pickle.load(open(g, "rb"))["v"] if t[0] == "train"]; json.dump(files, open("local/two_files.json", "w"))
os.makedirs("local/sheets4", exist_ok=True); rng = random.Random(BATCH)
def likely(v):  # a rough guess from how the two bodies sit: second person clear, similar size, close, overlapping
    if len(v.people) < 2: return -9
    c = v.clues; return np.log(c[7] + 1e-3) + 1.5 * min(c[8], 1) - 2 * abs(c[12] - 1) - abs(c[9] - .15) * 2 - abs(c[13])
s = np.array([likely(v) for _, _, v in V]); o = np.argsort(-s)
top = o[:NL].tolist(); rest = [i for i in o[NL:].tolist() if s[i] > -9]; pick = top + rng.sample(rest, min(NR, len(rest))); rng.shuffle(pick)
json.dump(old + [dict(n=n0 + k, frame=V[i][1], box=V[i][2].box, likely=i in top) for k, i in enumerate(pick)], open("local/two_pick.json", "w"))
print(len(V), "training vehicles,", len(pick), "picked")
font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 20); T, cols, rows = 285, 7, 5
for b in range(0, len(pick), cols * rows):
    W = Image.new("RGB", (cols * T, rows * 300), "black"); d = ImageDraw.Draw(W)
    for j, i in enumerate(pick[b:b + cols * rows]):
        im = Image.open("local/img/" + V[i][1]).convert("RGB"); x, y, w, h = V[i][2].box
        c = im.crop(tuple(map(int, (max(0, x-.08*w), max(0, y-.1*h), min(im.width, x+1.08*w), min(im.height, y+1.04*h))))); k = min(281 / c.width, 296 / c.height)
        W.paste(c.resize((int(c.width * k), int(c.height * k)), Image.LANCZOS), (j % cols * T, j // cols * 300))
        X, Y = j % cols * T, j // cols * 300; d.rectangle((X, Y + 272, X + 52, Y + 296), fill="yellow"); d.text((X + 3, Y + 273), str(n0 + b + j), fill="black", font=font)
    W.save(f"local/sheets4/{BATCH}_{b // 35:02d}.jpg", quality=88)
