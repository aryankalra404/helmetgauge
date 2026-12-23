"""How the app knows that it is dark: the brightness where the brighter quarter of the picture starts. Checked on pictures whose time of day people wrote down
(ThirdEye Labs, practice half) and on daytime video from Jodhpur (also in rain) and Myanmar.
usage: 60_tell_night.py   -> data/tell_night.json"""
import glob, json, random
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
from helmetgauge.count import DARK, is_dark
if __name__ == "__main__":
    r = random.Random(1); D = json.load(open("local/thirdeye/bench/annotations/dev.json"))["images"]
    S = {f"Delhi, {k}": ["local/thirdeye/bench/images/dev/" + i["file_name"] for i in D if i["time_of_day"] == k] for k in ("night", "dusk", "day")}
    S |= {f"Jodhpur by day, {k}": r.sample(sorted(glob.glob(f"local/jodhpur/{k}_*/*.jpg")), 80) for k in ("clear", "rain")} | {"Myanmar by day": r.sample(sorted(glob.glob("local/myanmar/*/*/*.jpg")), 200)}
    with ThreadPoolExecutor(6) as p: out = {k: dict(pictures=len(v), called_dark=round(100 * sum(p.map(lambda f: is_dark(Image.open(f).convert("RGB")), v)) / len(v))) for k, v in S.items()}
    print(out); json.dump(dict(limit=DARK, share_called_dark_percent=out), open("data/tell_night.json", "w"), indent=1)
