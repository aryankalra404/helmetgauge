"""Does a finder that learned the night stay good by day? Bengaluru photos (UVH-26-Train) kept out of our night training, boxes by IISc. IISc's own finder did learn from these photos, so this favours the old one.
usage: 73_finder_by_day.py WEIGHTS..."""
import glob, sys
import numpy as np
from ultralytics import YOLO
def over(a, b): x = max(0, min(a[2], b[2]) - max(a[0], b[0])); y = max(0, min(a[3], b[3]) - max(a[1], b[1])); return x * y / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - x * y + 1e-9)
F = sorted(glob.glob("finder/set/images/val/d_*.jpg")); tall = 140 / 1080
for w in sys.argv[1:]:
    net = YOLO(w); c = [k for k, v in net.names.items() if v == "Two-wheeler"]; hit, extra, n = [], [], 0
    for f in F:
        r = net.predict(f, imgsz=640, conf=.1, classes=c, verbose=False)[0]; H, W = r.orig_shape; B = r.boxes.xyxy.cpu().numpy(); s = r.boxes.conf.cpu().numpy(); n += 1
        T = [(float(x) - float(q) / 2, float(y) - float(h) / 2, float(x) + float(q) / 2, float(y) + float(h) / 2) for _, x, y, q, h in (l.split() for l in open(f.replace("/images/", "/labels/")[:-4] + ".txt"))]; T = [(a * W, b * H, d * W, e * H) for a, b, d, e in T]
        hit += [max((q for b, q in zip(B, s) if over(b, t) > .5), default=0) for t in T if t[3] - t[1] >= tall * H]; extra += [q for b, q in zip(B, s) if b[3] - b[1] >= tall * H and max((over(b, t) for t in T), default=0) < .3]
    print(w, n, "photos,", len(hit), "big two-wheelers:", " | ".join(f"at {c}: found {100 * np.mean(np.array(hit) >= c):.1f}, wrong per 100 photos {100 * np.sum(np.array(extra) >= c) / n:.1f}" for c in (.1, .25)), flush=True)
