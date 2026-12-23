"""Run the frozen tool on the fresh test frames, full frames only. usage: 08_run_test.py part parts"""
import json, sys, time
from PIL import Image
from helmetgauge.vision import Analyser, to_json

part, parts = int(sys.argv[1]), int(sys.argv[2])
names = list(json.load(open("local/sel2.json"))["test2"])[part::parts]
A, out, t = Analyser(), {}, time.time()
for n in names: out[n] = to_json(A(Image.open("local/img/" + n).convert("RGB")))
json.dump(out, open(f"local/test2_out_{part}.json", "w"))
print(part, len(out), "frames", round(time.time() - t), "s")
