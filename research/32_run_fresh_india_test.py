"""Run the frozen tool on the 120 new Indian frames (round 3), full frames only. usage: 32_run_fresh_india_test.py part parts"""
import json, sys, time
from PIL import Image
from helmetgauge.vision import Analyser, to_json

part, parts = int(sys.argv[1]), int(sys.argv[2])
names = list(sorted({r["frame"] for r in json.load(open("data/test4_labels.json"))}))[part::parts]
A, out, t = Analyser(), {}, time.time()
for n in names: out[n] = [to_json(v) for v in A(Image.open("local/img/" + n).convert("RGB"))]
json.dump(out, open(f"local/test4_out_{part}.json", "w"))
print(part, len(out), "frames", round(time.time() - t), "s")
