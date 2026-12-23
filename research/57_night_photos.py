"""Real Indian road photos by day, at dusk, at night and in rain, filmed from cars in Delhi NCR (ThirdEye Labs, Indian Road Detection Benchmark, CC BY 4.0).
Its two halves share no drive. "dev" is for practice. "test" is kept for one final test and is not opened here.
usage: 57_night_photos.py cut     -> local/crops/dusk/, dusk.json: every two-wheeler with a rider at least 90 pixels high in dev, box = the makers' motorcycle and rider boxes together
       57_night_photos.py sheets  -> local/pass/te_N.jpg, for reading the heads by eye (no model answers shown)"""
import importlib, json, os, sys
from PIL import Image, ImageDraw, ImageOps
M26 = importlib.import_module("26_make_crops"); B = "local/thirdeye/bench/"
def join(a, b): x, y = min(a[0], b[0]), min(a[1], b[1]); return [x, y, max(a[0] + a[2], b[0] + b[2]) - x, max(a[1] + a[3], b[1] + b[3]) - y]
def inside(r, m):
    """How much of the rider stands above or on this motorcycle, sideways and downwards."""
    x = min(r[0] + r[2], m[0] + m[2]) - max(r[0], m[0]); y = min(r[1] + r[3], m[1] + m[3]) - max(r[1], m[1]); return max(0, x) / min(r[2], m[2]) * (y > -.1 * r[3] and r[1] < m[1] + .4 * m[3])
def two_wheelers(D):
    name = {c["id"]: c["name"] for c in D["categories"]}; P = {}
    for a in D["annotations"]: P.setdefault(a["image_id"], {}).setdefault(name[a["category_id"]], []).append(a["bbox"])
    for i in D["images"]:
        q = P.get(i["id"], {}); M = {k: list(b) for k, b in enumerate(q.get("motorcycle", []))}; used = set()
        for r in sorted(q.get("rider", []), key=lambda b: -b[3]):
            if q.get("bicycle") and max((inside(r, b) for b in q["bicycle"]), default=0) > max((inside(r, b) for b in q.get("motorcycle", [])), default=0): continue
            k = max(M, key=lambda k: inside(r, M[k]), default=None)
            if k is not None and inside(r, M[k]) > .5: M[k] = join(M[k], r); used.add(k)
        for k in used: yield i, [round(t, 1) for t in M[k]]
if __name__ == "__main__":
    if sys.argv[1] == "cut":
        os.makedirs("local/crops/dusk", exist_ok=True); out, D = [], json.load(open(B + "annotations/dev.json"))
        for n, (i, b) in enumerate(two_wheelers(D)):
            if b[3] < 90: continue
            c, box = M26.cut(Image.open(f"{B}images/dev/{i['file_name']}").convert("RGB"), b); f = f"{i['id']}_{n}.jpg"; c.save("local/crops/dusk/" + f, quality=92)
            out.append(dict(file=f, src="dusk", group=i["clip_id"], who=f"te/{i['id']}/{n}", box=box, h=round(b[3]), when=i["time_of_day"], rain=i["rain"], photo=i["file_name"], full=b))
        json.dump(out, open("local/crops/dusk.json", "w")); import collections; print(len(out), "two-wheelers", collections.Counter((r["when"], r["rain"]) for r in out), "drives", len({r["group"] for r in out}))
    else:
        R = json.load(open("local/crops/dusk.json")); R.sort(key=lambda r: (r["when"], r["who"]))
        for s in range(0, len(R), 40):
            G = Image.new("RGB", (8 * 235, 5 * 250), "white"); D = ImageDraw.Draw(G)
            for j, r in enumerate(R[s:s + 40]):
                x, y, w, h = r["box"]; im = Image.open("local/crops/dusk/" + r["file"]).convert("RGB"); e = max(.62 * h, .8 * w); cx = x + w / 2; c = im.crop((int(cx - e / 2), int(y - .06 * h), int(cx + e / 2), int(y - .06 * h + e))).resize((230, 230), Image.LANCZOS)
                if r["when"] == "night": c = ImageOps.autocontrast(c, cutoff=(0, 2)).point(lambda v: int(255 * (v / 255) ** .7))  # brighter for the reader only
                G.paste(c, (j % 8 * 235, j // 8 * 250 + 16)); D.text((j % 8 * 235 + 2, j // 8 * 250), f"{s + j} {r['when']}{' rain' if r['rain'] else ''} {r['h']}", fill="black", font_size=13)
            G.save(f"local/pass/te_{s // 40}.jpg", quality=90)
        json.dump([r["who"] for r in R], open("local/pass/te_order.json", "w")); print(len(R))
