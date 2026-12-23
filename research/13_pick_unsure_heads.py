"""Choose training heads the current model is least sure about and draw them for labelling. Training frames only.
Writes local/unsure_pick.json and local/sheets5/*.jpg. Labels go to local/unsure_labels.txt: one letter per head, H N or U."""
import glob, json, os, pickle, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from helmetgauge.vision import HeadModel, _iou

V, head = [], {}
for g in sorted(glob.glob("local/found2/*.pkl")):
    d = pickle.load(open(g, "rb")); V += d["v"]
    for t, z in d["head"].items(): head.setdefault(t, []).append(z)
head = {t: np.concatenate([a for a in z if len(a)]) for t, z in head.items()}; P = [(i, k) for i, (_, _, v) in enumerate(V) for k in range(len(v.people))]
M = HeadModel("src/helmetgauge/weights.npz"); no, read = M.score(head, "no"), M.score(head, "read")
known = {}
for r in json.load(open("data/train_two_labels.json")): known.setdefault(r["frame"], []).append(r["box"])
sel = {}
for q in (0, 1): sel.update(pickle.load(open(f"local/found/train2_{q}.pkl", "rb")))
old = {}
for r in json.load(open("data/train_head_labels.json")):
    f, a, b = r["key"].split("|"); old.setdefault(f, []).append(sel[f][0][int(a)].people[int(b)].head)
c = []
for n, (i, k) in enumerate(P):
    part, f, v = V[i]; p = v.people[k]
    if part != "train" or not p.main or any(_iou(b, v.box) > .5 for b in known.get(f, [])): continue
    if any(np.hypot(h[0] - p.head[0], h[1] - p.head[1]) < .5 * h[2] for h in old.get(f, [])): continue
    if read[n] > .45: c.append((abs(np.log(no[n] / (1 - no[n])) + .85), n))  # nearest to the yes/no line
c.sort(); pick = [n for _, n in c[:490]]; random.Random(9).shuffle(pick); print(len(c), "heads to choose from; furthest picked %.2f from the line" % c[min(489, len(c) - 1)][0])
json.dump([dict(n=j, frame=V[P[n][0]][1], head=V[P[n][0]][2].people[P[n][1]].head) for j, n in enumerate(pick)], open("local/unsure_pick.json", "w"))
os.makedirs("local/sheets5", exist_ok=True); font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 20); T = 200
for b in range(0, len(pick), 70):
    W = Image.new("RGB", (10 * T, 7 * T)); d = ImageDraw.Draw(W)
    for j, n in enumerate(pick[b:b + 70]):
        im = Image.open("local/img/" + V[P[n][0]][1]).convert("RGB"); cx, cy, s = V[P[n][0]][2].people[P[n][1]].head; r = 1.3 * s
        x, y = j % 10 * T, j // 10 * T; W.paste(im.crop((int(cx - r), int(cy - .8 * r), int(cx + r), int(cy + 1.2 * r))).resize((T - 4, T - 4), Image.LANCZOS), (x, y))
        d.rectangle((x, y + T - 26, x + 38, y + T - 4), fill="yellow"); d.text((x + 2, y + T - 25), str(b + j), fill="black", font=font)
    W.save(f"local/sheets5/u{b // 70}.jpg", quality=88)
