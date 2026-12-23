"""Run the frozen tool on the 240 new test frames (round 2), full frames only. usage: 15_run_fresh_test.py part parts"""
import json, sys, time
from PIL import Image
from helmetgauge.vision import Analyser, to_json

part, parts = int(sys.argv[1]), int(sys.argv[2])
names = list(sorted({r["frame"] for r in json.load(open("data/test3_labels.json"))}))[part::parts]
A, out, t = Analyser(), {}, time.time()
for n in names: out[n] = to_json(A(Image.open("local/img/" + n).convert("RGB")))
json.dump(out, open(f"local/test3_out_{part}.json", "w"))
print(part, len(out), "frames", round(time.time() - t), "s")
