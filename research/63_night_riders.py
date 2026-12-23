"""Cut the riders out of the night, dusk and rain photos of 61, for reading their helmets by eye and then teaching the helmet model.
usage: 63_night_riders.py cut     -> local/crops/night/*.jpg, local/crops/night_boxes.json
       63_night_riders.py sheets  -> local/pass/nr_N.jpg, no model answers shown"""
import importlib, json, os, sys
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageDraw, ImageOps
def job(q):
    N, M26, P = importlib.import_module("57_night_photos"), importlib.import_module("26_make_crops"), importlib.import_module("61_night_finder_photos")
    im, out = Image.open("local/thirdeye/night/" + q["file"]).convert("RGB"), []; R = [b for k, c, b in q["boxes"] if k == "rider" and c >= .5]; w = lambda b: [b[0], b[1], b[2] - b[0], b[3] - b[1]]
    for n, m in enumerate(b for k, c, b in q["boxes"] if k == "motorcycle" and c >= .5):
        on = [r for r in R if P.together(r, m) >= 120]
        if not on: continue
        b = w(m)
        for r in on: b = N.join(b, w(r))
        c, box = M26.cut(im, b); f = f"{q['file'][:-4]}_{n}.jpg"; c.save("local/crops/night/" + f, quality=92); out.append(dict(file=f, src="night", group=q["group"], who=f"night/{q['file'][:-4]}/{n}", box=box, h=round(b[3]), when=q["when"], sky=q["sky"]))
    return out
if __name__ == "__main__":
    if sys.argv[1] == "cut":
        os.makedirs("local/crops/night", exist_ok=True)
        with ProcessPoolExecutor(8) as p: R = [r for x in p.map(job, json.load(open("local/thirdeye/night.json")), chunksize=8) for r in x]
        json.dump(R, open("local/crops/night_boxes.json", "w")); print(len(R), "riders cut")
    else:
        R = sorted(json.load(open("local/crops/night_boxes.json")), key=lambda r: -r["h"])
        for s in range(0, len(R), 60):
            G = Image.new("RGB", (10 * 192, 6 * 206), "white"); D = ImageDraw.Draw(G)
            for j, r in enumerate(R[s:s + 60]):
                x, y, w, h = r["box"]; im = Image.open("local/crops/night/" + r["file"]).convert("RGB"); e = max(.6 * h, .75 * w); cx = x + w / 2; c = im.crop((int(cx - e / 2), int(y - .06 * h), int(cx + e / 2), int(y - .06 * h + e))).resize((190, 190), Image.LANCZOS)
                c = ImageOps.autocontrast(c, cutoff=(0, 2)).point(lambda v: int(255 * (v / 255) ** .7)); G.paste(c, (j % 10 * 192, j // 10 * 206 + 14)); D.text((j % 10 * 192 + 2, j // 10 * 206), f"{s + j}  {r['h']}", fill="black", font_size=12)
            G.save(f"local/pass/nr_{s // 60}.jpg", quality=88)
        json.dump([r["who"] for r in R], open("local/pass/nr_order.json", "w")); print(len(R), "on", (len(R) - 1) // 60 + 1, "sheets")
