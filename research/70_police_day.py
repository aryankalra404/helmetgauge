"""The daylight photos of the same Kerala police set (69), for training. Every photo that may show one of the test roads is kept out: its road is compared with the empty road of each test camera.
usage: 70_police_day.py   -> data/police_day.json {photo: "train" or "kept out: ..."} and sheets local/pass/pd_*.jpg (needs local/police, the unpacked set)"""
import collections, json, os
import cv2, numpy as np
from PIL import Image, ImageDraw
D = "local/police/Motorcycle_Safety_Violation_Dataset/images/"; S = {os.path.basename(f): c for f, c in json.load(open("data/police_cameras.json")).items()}; NIGHT = set(json.load(open("local/pass/koz_names.json")))
def where(f): return f"{D}{f.split('_')[0]}/{f.split('_')[1]}"
def feat(f):
    g = cv2.imread(where(f), 0); full = g.shape == (1080, 1920); size = (240, 135) if full else (200, 88)
    if not full and g.shape[1] < 1100: return "small", None
    g = cv2.resize(g, size, interpolation=cv2.INTER_AREA).astype(np.float32); g -= cv2.GaussianBlur(g, (0, 0), 7); return "full" if full else "cut", np.clip(g / (np.median(np.abs(g)) * 4 + .5), -1, 1)
def corr(q, m): w = np.abs(m) > .15; return float((q * m * w).sum() / np.sqrt(((q * w) ** 2).sum() * ((m * w) ** 2).sum() + 1e-6))
if __name__ == "__main__":
    from multiprocessing import Pool
    A = sorted(f"{p}_{f}" for p in ("train", "val", "test") for f in os.listdir(D + p)); print(len(A), len(NIGHT & set(A)))
    with Pool(8) as P: X = dict(zip(A, P.map(feat, A)))
    M = {}
    for c in sorted(set(S.values())):
        F = [X[f][1] for f in S if S[f] == c]; k = X[next(f for f in S if S[f] == c)][0]
        if c == "test other": M |= {f"{c} {i}": (k, q) for i, q in enumerate(F)}
        else: M[c] = (k, np.median(F, 0))
    out, near = {}, {}
    for f in A:
        if f in NIGHT: continue
        k, q = X[f]
        if k == "small": out[f] = "kept out: too small"; continue
        z = sorted(((corr(q, m), c) for c, (kind, m) in M.items() if kind == k), reverse=True); t = next(z_ for z_ in z if z_[1].startswith("test")); near[f] = (round(z[0][0], 2), z[0][1], round(t[0], 2), t[1])
        a = corr(q, M["train A"][1]) if k == "full" else 1  # a whole picture must clearly show the training road
        out[f] = f"kept out: like {t[1]}" if t[0] > (.13 if "other" in t[1] else .12) else "kept out: road not clear" if a < .4 else "train"
    json.dump(out, open("data/police_day.json", "w"), indent=0); n = collections.Counter(out.values()); print(n)
    lab = lambda f: collections.Counter("HN"[int(l.split()[0])] for l in open(where(f).replace("/images/", "/labels/")[:-4] + ".txt")); print("train heads", sum((lab(f) for f in out if out[f] == "train"), collections.Counter()))
    r = np.random.default_rng(1)
    for name, L in (("train", [f for f in out if out[f] == "train"]), ("out", [f for f in out if "like" in out[f]])):
        G = Image.new("RGB", (9 * 210, 8 * 134), "white"); d = ImageDraw.Draw(G)
        for j, f in enumerate(r.choice(L, min(72, len(L)), replace=False)):
            im = Image.open(where(f)).convert("RGB"); im.thumbnail((207, 118)); G.paste(im, (j % 9 * 210, j // 9 * 134 + 14)); d.text((j % 9 * 210, j // 9 * 134), f"{near[f][3][5:]} {near[f][2]}  best {near[f][1][:9]} {near[f][0]}", fill="black", font_size=10)
        G.save(f"local/pass/pd_{name}.jpg", quality=88)
