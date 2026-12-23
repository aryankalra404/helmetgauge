"""One quick practice score for rider models on everything hard at once: police cameras at night (69), Delhi at night (64), and night, rain and village clips (65). For choosing between models, never quoted as a test.
With FOLD=0 or 1 only that half of the clips is scored.
usage: 72_weather_practice.py cut         -> local/crops/clips/, clips.json from data/weather_practice.json
       72_weather_practice.py score NAME... (local/rider/NAME.pt)"""
import importlib, json, os, sys, zlib
import numpy as np
from PIL import Image
def cut():
    M26 = importlib.import_module("26_make_crops"); os.makedirs("local/crops/clips", exist_ok=True); F = {r["i"]: r for r in json.load(open("local/extra/train_riders.json"))}; out = []
    for r in json.load(open("data/weather_practice.json")):
        f = f"{r['i']:04d}.jpg"; c, box = M26.cut(Image.open("local/extra/train_frames/" + F[r["i"]]["frame"]).convert("RGB"), F[r["i"]]["box"]); c.save("local/crops/clips/" + f, quality=92); l = r["label"]
        out.append(dict(file=f, src="clips", group="clips/" + r["clip"], who=f"clips/{r['i']}", box=box, h=r["box"][3], kind=r["kind"], label="-" if l == "x" else l.replace("?", "U")))
    json.dump(out, open("local/crops/clips.json", "w")); print(len(out), "cut")
def sets():
    P = importlib.import_module("69_police_cameras"); Y = json.load(open("data/night_labels.json"))["labels"]; C = [r for r in json.load(open("local/crops/clips.json")) if "FOLD" not in os.environ or zlib.crc32(r["group"].encode()) % 2 == int(os.environ["FOLD"])]
    A = {"police, night": [r for r in json.load(open("local/crops/police.json")) if P.for_practice(r["group"][7:])], "Delhi, night": [r | dict(label=Y[r["who"]].replace("?", "U")) for r in json.load(open("local/crops/night_boxes.json")) if Y.get(r["who"], "-") != "-"]}
    return A | {f"clips, {k}": [r for r in C if k in r["kind"] and r["label"] != "-" and r["h"] >= 140] for k in ("night", "rain", "rural")} | {"clips, nobody on it": [r for r in C if r["label"] == "-"]}
if __name__ == "__main__":
    if sys.argv[1] == "cut": cut(); sys.exit()
    N = importlib.import_module("64_score_night"); A = sets()
    for name in sys.argv[2:]:
        print("==", name)
        for k, Q in A.items():
            p = N.ask(name, Q)
            if "nobody" in k: print(f"  {k:22} {len(Q)} pictures, {100 * np.mean(p[:, 0] < .5):.1f}% seen as empty"); continue
            H = np.array([(c == "N", q[3 + a]) for r, q in zip(Q, p) for a, c in zip((0, 1), r["label"]) if c in "HN"], float); t, s = H[:, 0] > 0, H[:, 1] > .5
            print(f"  {k:22} {len(t)} heads, {t.sum()} bare: bare found {100 * s[t].mean():.1f}, helmets right {100 * (~s[~t]).mean():.1f}, average {50 * (s[t].mean() + (~s[~t]).mean()):.1f}, wearing off {100 * (t.mean() - H[:, 1].mean()):+.1f}, ridden {100 * np.mean(p[:, 0] > .5):.1f}", flush=True)
