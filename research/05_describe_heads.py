"""Describe every head found in the new training frames with both image models. usage: 05_describe_heads.py part"""
import pickle, sys, time
import numpy as np
from helmetgauge.vision import Describer

part = sys.argv[1]
d = pickle.load(open(f"local/found/train2_{part}.pkl", "rb"))
keys, heads = [], []
for n, (vs, crops) in d.items():
    for i, (v, c) in enumerate(zip(vs, crops)):
        for j, (p, h) in enumerate(zip(v.people, c)):
            keys.append(f"{n}|{i}|{j}"); heads.append(h)
t = time.time(); f = Describer()(heads)
np.savez(f"local/found/train2_{part}_f.npz", keys=np.array(keys), **f)
print(part, len(keys), "heads", round(time.time() - t), "s")
