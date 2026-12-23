"""Contact sheets of the fresh test vehicles for blind labelling. Uses the dataset's own boxes; no model is run."""
import json, os
from PIL import Image, ImageDraw, ImageFont

sel = json.load(open("local/sel2.json"))["test2"]
os.makedirs("local/sheets2", exist_ok=True)
F = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 22)

def iou(a, b):
    x = max(0, min(a[0]+a[2], b[0]+b[2]) - max(a[0], b[0])); y = max(0, min(a[1]+a[3], b[1]+b[3]) - max(a[1], b[1]))
    return x*y / (a[2]*a[3] + b[2]*b[3] - x*y)

L, C = [], []
for k, boxes in sel.items():
    if not os.path.exists("local/img/" + k): raise SystemExit("missing " + k)
    im, keep = Image.open("local/img/" + k).convert("RGB"), []
    for b in boxes:
        if all(iou(b, q) < .6 for q in keep): keep.append(b)
    for b in keep:
        x, y, w, h = b
        X = (max(0, x-.08*w), max(0, y-.1*h), min(im.width, x+1.08*w), min(im.height, y+1.04*h))
        L.append(dict(i=len(L), img=k, box=b)); C.append(im.crop(tuple(map(int, X))))
json.dump(L, open("local/test2_vehicles.json", "w"))
for p in range(0, len(L), 35):
    W = Image.new("RGB", (7*285, 5*300), "black"); d = ImageDraw.Draw(W)
    for j, c in enumerate(C[p:p+35]):
        r = min(281/c.width, 296/c.height); c = c.resize((int(c.width*r), int(c.height*r)), Image.LANCZOS)
        x, y = (j % 7)*285, (j//7)*300; W.paste(c, (x, y))
        d.rectangle((x, y+272, x+46, y+298), fill="yellow"); d.text((x+3, y+273), str(p+j), fill="black", font=F)
    W.save(f"local/sheets2/t{p//35:02d}.jpg", quality=90)
print(len(sel), "frames", len(L), "vehicles", (len(L)+34)//35, "sheets")
