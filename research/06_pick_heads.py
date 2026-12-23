"""Choose heads to label: 420 at random, plus 420 the first-study model thinks may be bare. Shuffled together."""
import json, pickle, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

# a throwaway model from the first study's TRAIN labels, used only to find likely bare heads
out, _, _ = pickle.load(open("local/old/w/heads_train.pkl", "rb"))
Z = np.load("local/old/w/f2_train_dinob.npz")["w"]
X, y = [], []
for r in out:
    L = r["lab"]
    if "U" in L or len(set(L)) > 1 or (r["fb"] and len(L) > 1): continue
    for p in r["p"][:len(L)]: X.append(p[2]); y.append(L[0] == "N")
m = make_pipeline(StandardScaler(), LogisticRegression(C=1e-4, class_weight="balanced", max_iter=500)).fit(Z[X], y)

D, K, F = {}, [], []
for q in (0, 1):
    D.update(pickle.load(open(f"local/found/train2_{q}.pkl", "rb")))
    z = np.load(f"local/found/train2_{q}_f.npz"); K += z["keys"].tolist(); F.append(z["dino"])
s = m.decision_function(np.concatenate(F))
rng = random.Random(7)
rand = set(rng.sample(range(len(K)), 420))
rich = [i for i in np.argsort(-s).tolist() if i not in rand][:420]
pick = sorted(rand) + rich; rng.shuffle(pick)
json.dump([dict(n=a, key=K[i], random=i in rand) for a, i in enumerate(pick)], open("local/head_pick.json", "w"))
print(len(K), "heads;", len(pick), "picked; lowest score among the likely-bare half %.2f" % s[rich[-1]])

font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 20)
T, cols, rows = 200, 10, 7
for b in range(0, len(pick), cols * rows):
    W = Image.new("RGB", (cols * T, rows * T), "black"); d = ImageDraw.Draw(W)
    for j, i in enumerate(pick[b:b + cols * rows]):
        n, v, p = K[i].split("|"); P = D[n][0][int(v)].people[int(p)]
        im = Image.open("local/img/" + n).convert("RGB"); cx, cy, hs = P.head; r = 1.35 * hs
        c = im.crop((int(cx - r), int(cy - .8 * r), int(cx + r), int(cy + 1.2 * r))).resize((T - 4, T - 4), Image.LANCZOS)
        x, y = j % cols * T, j // cols * T; W.paste(c, (x, y))
        d.rectangle((x, y + T - 26, x + 38, y + T - 4), fill="yellow"); d.text((x + 2, y + T - 25), str(b + j), fill="black", font=font)
    W.save(f"local/sheets2/h{b // (cols * rows):02d}.jpg", quality=88)
