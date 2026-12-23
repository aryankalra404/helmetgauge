"""Pick the riders for the Indian video test from the size labels that came with TrafficCAM, before anybody looks at a picture.
Rule: every "MotorBike" at least 140 pixels high in the first picture of a clip. Clips of one camera start 8 seconds apart or more, so that a passing
rider is not taken twice. The two clips seen while searching for data are left out. usage: 50_india_video_riders.py [sheets]"""
import json, os, re, sys
from collections import Counter
from PIL import Image, ImageDraw
D = "local/india_video/TrafficCAM_full/"; SEEN = {"Noida_1650520218.8214695", "ND_O3_1657255031.5557027"}; APART, HIGH = 8, 140

clips = {c: f"{D}{p}/{c}" for p in ("FirstFrame_annotate-1", "Fully_annotate") for c in os.listdir(D + p) if os.path.exists(f"{D}{p}/{c}/frame0.json")}
R, last, used = [], {}, Counter()
split = lambda c: re.match(r"(.*?)_?(\d{9,}(?:\.\d+)?)_*$", c).groups()
for c in sorted(clips, key=lambda c: (split(c)[0], float(split(c)[1]))):
    cam, t = split(c); t = float(t)
    if c in SEEN or t - last.get(cam, -99) < APART: continue
    last[cam] = t; used[cam] += 1
    for k, s in enumerate(json.load(open(clips[c] + "/frame0.json"))["shapes"]):
        x, y = [p[0] for p in s["points"]], [p[1] for p in s["points"]]
        if s["label"] == "MotorBike" and max(y) - min(y) >= HIGH: R.append(dict(i=len(R), clip=c, dir=clips[c], camera=cam, box=[round(v) for v in (min(x), min(y), max(x) - min(x), max(y) - min(y))]))
json.dump(R, open("local/india_video/riders.json", "w")); print(len(R), "riders to label from", sum(used.values()), "clips;", dict(Counter(r["camera"] for r in R)))

if "sheets" in sys.argv:
    os.makedirs("local/india_video/sheets", exist_ok=True); W, H, N = 300, 380, 15
    for s in range(0, len(R), N):
        S = Image.new("RGB", (5 * W, 3 * H), "white"); d = ImageDraw.Draw(S)
        for n, r in enumerate(R[s:s + N]):
            x, y, w, h = r["box"]; im = Image.open(r["dir"] + "/frame0.jpg").convert("RGB"); m = .12 * h
            c = im.crop((max(0, x - m), max(0, y - 1.6 * m), min(im.width, x + w + m), min(im.height, y + .75 * h))); k = min((W - 6) / c.width, (H - 26) / c.height)
            c = c.resize((int(c.width * k), int(c.height * k)), Image.LANCZOS); X, Y = n % 5 * W, n // 5 * H; S.paste(c, (X + 3, Y + 22)); d.text((X + 5, Y + 2), f"{r['i']}  {r['camera']}", fill="black", font_size=17)
        S.save(f"local/india_video/sheets/{s // N:02d}.jpg", quality=92)
    print(len(range(0, len(R), N)), "sheets")
