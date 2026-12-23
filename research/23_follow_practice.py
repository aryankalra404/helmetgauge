"""How well are two-wheelers followed? Compares our tracks with the ones people drew on the Myanmar practice clips (or on the test clips, once).
Finds are saved, so that following can be tried again in seconds. usage: 23_follow_practice.py [CLIP ...]"""
import csv, glob, json, os, pickle, sys, time
from collections import Counter, defaultdict
import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment
from helmetgauge.track import Camera, Tracker, MIN_HEIGHT, colours_of
from helmetgauge.vision import _iou

D = "local/myanmar/"; FPS = 10
def pictures(clip):
    for k, f in enumerate(sorted(glob.glob(f"{D}clips/{clip}/*.jpg"))): yield k / FPS, Image.open(f).convert("RGB")

def labels(clip):
    T = defaultdict(dict)
    for r in csv.DictReader(open(f"{D}labels/annotation/{clip}.csv")): T[r["track_id"]][int(r["frame_id"]) - 1] = (tuple(float(r[k]) for k in "xywh"), r["label"])
    return dict(T)

def pair(tracks, truth):
    """Moments in which each of our tracks agrees best with each labelled one. At every moment boxes are paired one to one."""
    ids = list(truth); at = {g: n for n, g in enumerate(ids)}; M = np.zeros((len(tracks), len(ids))); now = defaultdict(list)
    for i, k in enumerate(tracks):
        for t, b in zip(k.times, k.boxes): now[round(t * FPS)].append((i, b))
    for f, ours in now.items():
        G = [(at[g], d[f][0]) for g, d in truth.items() if f in d]
        if not G: continue
        S = np.array([[_iou(b, c) for _, c in G] for _, b in ours])
        for x, y in zip(*linear_sum_assignment(-S)):
            if S[x, y] > .3: M[ours[x][0], G[y][0]] += 1
    return M, ids

def finds(clip, finder=[None]):
    """Boxes, colours and camera movement for a clip, saved after the first time."""
    p = f"{D}finds/{clip}.pkl"
    if not os.path.exists(p):
        from helmetgauge.vision import Finder
        finder[0] = finder[0] or Finder(); C, S = Camera(), []
        for t, im in pictures(clip):
            a = np.asarray(im); S.append((t, [(v.box, v.conf, colours_of(a, v.box)) for v in finder[0].vehicles(im, min_height=60)], C(im)))
        os.makedirs(D + "finds", exist_ok=True); pickle.dump(S, open(p, "wb"))
    return pickle.load(open(p, "rb"))

def score(clip, **kw):
    T, K = Tracker(**kw), []
    for t, found, cam in finds(clip): K += T.step(t, found, camera=cam)
    K += T.end(); K = [k for k in K if len(k.times) >= 3 and k.height >= MIN_HEIGHT]
    L = labels(clip); M, ids = pair(K, L); big = [j for j, g in enumerate(ids) if len(L[g]) >= 5 and max(b[3] for b, _ in L[g].values()) >= MIN_HEIGHT]
    a, b = linear_sum_assignment(-M); one = {j for i, j in zip(a, b) if M[i, j] >= 3}; ours = Counter(int(np.argmax(m)) for m in M if m.max() >= 3)
    return Counter(truth=len(big), found=sum(j in one for j in big), split=sum(max(0, ours[j] - 1) for j in big), nothing=int(sum(m.max() < 3 for m in M)),
                   mixed=int(sum(np.sort(m)[-2] >= max(3, .15 * m.sum()) for m in M)) if len(ids) > 1 else 0, ours=len(K), small=sum(j not in big for j in ours))

if __name__ == "__main__":
    tot = Counter()
    for c in sys.argv[1:] or sorted(os.listdir(D + "clips")): r = score(c); tot.update(r); print(c, dict(r))
    print("ALL", dict(tot))
