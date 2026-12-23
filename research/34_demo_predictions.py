"""What the tool says on the round 2 pictures, for the example project. It uses the practice model ("first"), which never trained on these
pictures: the final model did, and would make the example look better than the tool really is. usage: 34_demo_predictions.py -> local/demo_predictions.json"""
import json
from pathlib import Path
from PIL import Image
from helmetgauge.riders import RiderModel
from helmetgauge.vision import Analyser, to_json

A = Analyser(); A.riders = RiderModel(Path("local/rider/first_packed.safetensors")); names = sorted({r["frame"] for r in json.load(open("data/test3_labels.json"))})
json.dump({n: [to_json(v) for v in A(Image.open("local/img/" + n).convert("RGB"))] for n in names}, open("local/demo_predictions.json", "w")); print(len(names))
