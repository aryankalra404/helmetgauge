"""Make a small phone page so a second person can label 50 test vehicles without seeing the first labels.
40 are drawn at random from vehicles where the first reader could tell, 10 from those where they could not.
Writes local/second_reader.html and local/second_reader_ids.json"""
import base64, io, json, random
from PIL import Image

L = json.load(open("data/test3_labels.json")); rng = random.Random(50)
clear = [r for r in L if set(r["label"]) & set("HN")]; unclear = [r for r in L if set(r["label"]) == {"U"}]
S = rng.sample(clear, 40) + rng.sample(unclear, 10); rng.shuffle(S)
P = []
for r in S:
    im = Image.open("local/img/" + r["frame"]).convert("RGB"); x, y, w, h = r["box"]
    c = im.crop(tuple(map(int, (max(0, x-.08*w), max(0, y-.1*h), min(im.width, x+1.08*w), min(im.height, y+1.04*h)))))
    k = 560 / max(c.size); c = c.resize((int(c.width*k), int(c.height*k)), Image.LANCZOS); b = io.BytesIO(); c.save(b, "JPEG", quality=84)
    P.append(dict(i=r["i"], s="data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()))
json.dump([r["i"] for r in S], open("local/second_reader_ids.json", "w"))
html = open("tools/second-reader.template.html").read().replace("/*PICTURES*/[]", json.dumps(P))
open("local/second_reader.html", "w").write(html); print(len(P), "pictures", round(len(html) / 1e6, 1), "MB")
