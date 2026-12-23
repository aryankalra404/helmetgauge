"""Daytime pictures made to look like night or rain, to see where the model breaks and to teach it. This is a stand-in: real night pictures are the real test.
Night: far less light, the grain a camera adds when it brightens, one warm or white lamp, sometimes a headlight that dazzles, and smear.
Rain: grey haze, less light, streaks and a wet lens.
usage: 55_night_and_rain.py look            -> local/pass/weather.jpg
       55_night_and_rain.py score NAME...   -> helmet answers on labelled round 5 photos, by day and at each strength"""
import importlib, json, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

def smear(a, r, most):
    k = r.randint(1, most)
    if k < 2: return a
    ax = 1 if r.random() < .7 else 0; return sum(np.roll(a, j - k // 2, ax) for j in range(k)) / k

def night(im: Image.Image, much: float, r=random) -> Image.Image:
    """much: 0 (dusk) to 1 (hardly any light)"""
    a = (np.asarray(im, np.float32) / 255) ** 2.2; h, w = a.shape[:2]; g = np.random.default_rng(r.randrange(2**32)); Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
    a = a.mean(2, keepdims=True) * (.25 + .35 * much) + a * (.75 - .35 * much)
    lamp = np.array([1, r.uniform(.72, 1), r.uniform(.4, 1)], np.float32); cx, cy, s = r.uniform(-.2, 1.2) * w, r.uniform(-.3, .8) * h, r.uniform(.35, .9) * max(h, w)
    a = a * (.35 + 1.1 * np.exp(-((X - cx) ** 2 + (Y - cy) ** 2) / (2 * s * s)))[..., None] * lamp * 2 ** -(1.5 + 4.5 * much)
    gain = min(.16 / max(float(a.mean()), 1e-5), 2 ** (1 + 3 * much)) * r.uniform(.6, 1.1)  # the camera brightens the picture, and the grain with it
    a = smear(a, r, 1 + round(5 * much)); a = (a + g.normal(0, 1, a.shape).astype(np.float32) * np.sqrt(a.clip(0) * .0006 + (.0006 + .0012 * much) ** 2)) * gain
    if r.random() < .5:
        x, y, z = r.uniform(.2, .8) * w, r.uniform(.55, 1) * h, r.uniform(.04, .14) * w; d = np.hypot(X - x, Y - y); a = a + (np.exp(-(d / z) ** 2) * 1.5 + .12 * much * np.exp(-d / (3 * z)))[..., None] * lamp
    q = Image.fromarray((a.clip(0, 1) ** (1 / 2.2) * 255).astype(np.uint8)); return q.filter(ImageFilter.GaussianBlur(.4 + .8 * much * r.random()))  # cameras smooth the grain away, and some detail with it

def rain(im: Image.Image, much: float, r=random) -> Image.Image:
    a = np.asarray(im, np.float32) / 255; h, w = a.shape[:2]; g = np.random.default_rng(r.randrange(2**32)); haze = .12 + .4 * much
    a = (a * (1 - haze) + haze * np.array([.62, .65, .68], np.float32)) * r.uniform(.55, .95); m = a.mean(2, keepdims=True); a = m + (a - m) * (1 - .5 * much)
    t = (g.random((h, w)) < .004 + .02 * much).astype(np.float32); n, lean = r.randint(8, 22), r.uniform(-.3, .3)
    a = a + (sum(np.roll(np.roll(t, j, 0), round(j * lean), 1) for j in range(n)) * r.uniform(.08, .22))[..., None]
    q = Image.fromarray((a.clip(0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.3 + 1.1 * much * r.random()))
    if r.random() < .5 * much + .1:  # drops on the lens
        z = Image.new("L", (w, h), 0); d = ImageDraw.Draw(z)
        for _ in range(r.randint(1, 5)): x, y, s = r.random() * w, r.random() * h, r.uniform(.03, .1) * w; d.ellipse((x - s, y - s, x + s, y + s), fill=255)
        q = Image.composite(q.filter(ImageFilter.GaussianBlur(w / 40)), q, z.filter(ImageFilter.GaussianBlur(3)))
    return q

def light(im: Image.Image) -> float: return float(np.asarray(im.convert("L"), np.float32).mean())
CASES = [("day", 0)] + [("night", m) for m in (0, .33, .67, 1)] + [("rain", m) for m in (.2, .6, 1)]
def make(im, kind, much, seed): return im if kind == "day" else dict(night=night, rain=rain)[kind](im, much, random.Random(seed))

if __name__ == "__main__":
    R = [r for r in json.load(open("local/crops/india2.json")) if r["part"] == "round5"]; hn = [r for r in R if r["label"][:1] in "HN" and r["label"][:1] and "?" not in r["label"]]; pic = lambda r: Image.open("local/crops/india2/" + r["file"]).convert("RGB")
    if sys.argv[1] == "look":
        G = Image.new("RGB", (len(CASES) * 170, 6 * 190), "white"); D = ImageDraw.Draw(G)
        for y, r in enumerate(random.Random(3).sample(hn, 6)):
            for x, (k, m) in enumerate(CASES): q = make(pic(r), k, m, y); l = light(q); q.thumbnail((166, 172)); G.paste(q, (x * 170, y * 190 + 15)); D.text((x * 170 + 2, y * 190), f"{k} {m} light {l:.0f}", fill="black")
        G.save("local/pass/weather.jpg", quality=88)
    else:
        from helmetgauge.riders import RiderModel
        names = sys.argv[2:]; seen = {}; one = [r for r in hn if not (r["who"] in seen or seen.setdefault(r["who"], 1) is None)]; T = json.load(open("local/pass/weather_scores.json")) if __import__("os").path.exists("local/pass/weather_scores.json") else {}
        for n in names:
            M = RiderModel(f"local/rider/{n}.safetensors"); y = np.array([r["label"][0] == "N" for r in one])
            for k, m in CASES:
                q = [make(pic(r), k, m, j) for j, r in enumerate(one)]; p = 1 / (1 + np.exp(-M([(a, r["box"]) for a, r in zip(q, one)]))); s = p[:, 3] > .5; T.setdefault(n, {})[f"{k} {m}"] = v = dict(riders=len(one), light=round(float(np.mean([light(a) for a in q]))), called_rider=round(float((p[:, 0] > .5).mean()) * 100, 1), bare_found=round(float(s[y].mean()) * 100, 1), helmets_right=round(float((~s[~y]).mean()) * 100, 1), wearing_by_eye=round(float((~y).mean()) * 100, 1), says=round(float(1 - p[:, 3].mean()) * 100, 1), read=round(float(p[:, 5].mean()) * 100))
                print(n, k, m, v, flush=True)
        json.dump(T, open("local/pass/weather_scores.json", "w"), indent=1)
