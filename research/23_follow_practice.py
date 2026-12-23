"""How well are two-wheelers followed? Compares our tracks with the ones people drew on the Myanmar practice clips (or on the test clips, once).
Finds are saved, so that following can be tried again in seconds. usage: 23_follow_practice.py [CLIP ...]"""
import csv, glob, json, os, pickle, sys, time
from collections import Counter, defaultdict
import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment
from helmetgauge.track import Camera, Tracker, real, MIN_HEIGHT, colours_of
from helmetgauge.vision import _iou

D = "local/myanmar/"; FPS = 10
def pictures(clip):
    for k, f in enumerate(sorted(glob.glob(f"{D}clips/{clip}/*.jpg"))): yield k / FPS, Image.open(f).convert("RGB")

def labels(clip):
    T = defaultdict(dict)
    for r in csv.DictReader(open(f"{D}labels/annotation/{clip}.csv")): T[r["track_id"]][int(r["frame_id"]) - 1] = (tuple(float(r[k]) for k in "xywh"), r["label"])
    return dict(T)

def pair(tracks, truth):
    """{our track: labelled track}. One to one, by the number of moments in which the boxes agree."""
    ids = list(truth); M = np.zeros((len(tracks), len(ids)))
    for i, k in enumerate(tracks):
        for t, b in zip(k.times, k.boxes):
            f = round(t * FPS)
            for j, g in enumerate(ids):
                if f in truth[g] and _iou(b, truth[g][f][0]) > .3: M[i, j] += 1
    return M, ids

if __name__ == "__main__":
    from helmetgauge.vision import Finder
    clips = sys.argv[1:] or sorted(os.listdir(D + "clips")); F = None; tot = Counter()
    for c in clips:
        p = f"{D}finds/{c}.pkl"
        if not os.path.exists(p):
            F = F or Finder(); C, S = Camera(), []
            for t, im in pictures(c):
                a = np.asarray(im); S.append((t, [(v.box, v.conf, colours_of(a, v.box)) for v in F.vehicles(im, min_height=60)], C(im)))
            os.makedirs(D + "finds", exist_ok=True); pickle.dump(S, open(p, "wb"))
        S = pickle.load(open(p, "rb")); T, K = Tracker(), []
        for t, found, cam in S: K += T.step(t, found, camera=cam)
        K += T.end(); K = [k for k in K if len(k.times) >= 3 and k.height >= MIN_HEIGHT]
        G = {g: d for g, d in labels(c).items() if max(b[3] for b, _ in d.values()) >= MIN_HEIGHT and len(d) >= 5}; L = labels(c)
        M, ids = pair(K, L); big = [j for j, g in enumerate(ids) if g in G]
        a, b = linear_sum_assignment(-M); one = {j for i, j in zip(a, b) if M[i, j] >= 3}
        ours = Counter(int(np.argmax(m)) for m in M if m.max() >= 3)
        mixed = sum(np.sort(m)[-2] >= max(3, .2 * m.sum()) for m in M) if len(ids) > 1 else 0
        r = dict(truth=len(big), found=sum(j in one for j in big), split=sum(max(0, ours[j] - 1) for j in big), nothing=sum(m.max() < 3 for m in M), mixed=int(mixed), ours=len(K), small=sum(j not in big for j in ours))
        print(c, r); tot.update(r)
    print("ALL", dict(tot))
