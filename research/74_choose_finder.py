"""Which finder, and how strict? Counts what the app would count after the rider model has thrown out what nobody rides. Delhi photos, practice half of the ThirdEye benchmark (never trained on). Practice, for choosing.
usage: 74_choose_finder.py RIDER_MODEL FINDER...   (old = the one by IISc, else local/finder/NAME.pt)"""
import importlib, json, os, sys
from collections import defaultdict
import numpy as np
from PIL import Image
from ultralytics import YOLO
from helmetgauge.riders import RiderModel, together
from helmetgauge.vision import Analyser
N = importlib.import_module("57_night_photos"); over = importlib.import_module("62_train_finder").over; D = json.load(open(N.B + "annotations/dev.json")); name = {c["id"]: c["name"] for c in D["categories"]}; P, M = defaultdict(list), defaultdict(list)
for i, b in N.two_wheelers(D): P[i["id"]].append(b)
for a in D["annotations"]:
    if name[a["category_id"]] in ("motorcycle", "rider", "bicycle"): M[a["image_id"]].append(a["bbox"])
eye = Analyser(); eye.riders = RiderModel(f"local/rider/{sys.argv[1]}.safetensors")
for f in sys.argv[2:]:
    eye.find.bikes = YOLO("local/models/UVH-26-MV-YOLOv11-S.pt" if f == "old" else f"local/finder/{f}.pt"); eye.find.bike_class = [k for k, v in eye.find.bikes.names.items() if v == "Two-wheeler"]; rows, false, n = [], [], defaultdict(int)
    for i in D["images"]:
        im = Image.open(f"{N.B}images/dev/{i['file_name']}").convert("RGB"); V = eye.find.vehicles(im, conf=.05, min_height=90); t = i["time_of_day"]; n[t] += 1
        R = [together([z], eye.riders.fit)["ridden"] for z in eye.riders([(im, v.box) for v in V])] if V else []
        for b in P[i["id"]]:
            if b[3] >= 90: rows.append((t, i["rain"], b[3], [(float(v.conf), float(r)) for v, r in zip(V, R) if over(v.box, b) >= .4]))
        false += [(t, float(v.conf), float(r)) for v, r in zip(V, R) if max((over(v.box, b) for b in M[i["id"]]), default=0) < .15]
    json.dump(dict(rows=rows, false=false, n=n), open(f"local/pass/choose_{sys.argv[1]}_{f}.json", "w"))
    for c, least in ((.05, .5), (.1, .5), (.1, .4), (.1, .3), (.1, .2), (.2, .3)):
        ok = lambda L: 100 * np.mean([any(q >= c and r >= least for q, r in w[3]) for w in L]); fa = lambda t: 100 * sum(q >= c and r >= least and w == t for w, q, r in false) / n[t]
        print(f, c, least, " ".join(f"{t}: found {ok([w for w in rows if w[0] == t]):.1f} (140 px and up {ok([w for w in rows if w[0] == t and w[2] >= 140]):.1f}), wrong {fa(t):.1f};" for t in ("day", "dusk", "night")), f"rain {ok([w for w in rows if w[1]]):.1f}", flush=True)
