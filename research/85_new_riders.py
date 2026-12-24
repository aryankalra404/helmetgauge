"""Round 10: every Bengaluru photo (UVH-26, IISc, CC BY 4.0) that no round and no training has used, cut into riders. The photos themselves are not kept.
usage: 85_new_riders.py list   -> local/capr/new_boxes.json, with a fixed split: "test" = all photos of UVH-26-Val and a quarter of the others, "train" = the rest (needs local/old)
       85_new_riders.py fetch  -> local/crops/new/*.jpg, local/crops/new.json"""
import importlib, io, json, os, sys, time, urllib.request, zlib
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
M26 = importlib.import_module("26_make_crops"); L = "local/capr/new_boxes.json"; OUT = "local/crops/new/"; U = "https://huggingface.co/datasets/iisc-aim/UVH-26/resolve/main/"
def side(photo, val): return "test" if val or zlib.crc32(photo.encode()) % 4 == 0 else "train"
if __name__ == "__main__":
    if sys.argv[1] == "list":
        used = set(os.listdir("local/img_more")) | set(os.listdir("local/old/uvh")) | set(os.listdir("local/img")) | set(json.load(open("local/capr/val_boxes.json"))); out = {}
        for f in ("local/old/sel.json", "local/sel2.json", "local/sel3.json", "local/sel4.json", "local/sel5.json"):
            d = json.load(open(f)); used |= set(d) | {k for v in d.values() if isinstance(v, dict) for k in v}
        paths = {p.split("/")[-1]: p for p in json.load(open("local/old/uvh_files.json"))}
        for n, val in (("st.json", False), ("st_val.json", True)):
            d = json.load(open("local/old/" + n)); name = {i["id"]: i["file_name"].split("/")[-1] for i in d["images"]}
            for x in d["annotations"]:
                f = name[x["image_id"]]
                if x["category_id"] == 8 and x["bbox"][3] >= 150 and f not in used and f in paths: out.setdefault(f, dict(path=paths[f], side=side(f, val), boxes=[]))["boxes"].append(x["bbox"])
        json.dump(out, open(L, "w")); print({s: (sum(v["side"] == s for v in out.values()), sum(len(v["boxes"]) for v in out.values() if v["side"] == s)) for s in ("train", "test")}, "photos, two-wheelers")
    else:
        B = json.load(open(L)); os.makedirs(OUT, exist_ok=True); P = "local/crops/new.json"; R = json.load(open(P)) if os.path.exists(P) else []; done = {r["group"] for r in R}; t0 = time.time()
        def get(f):
            for k in range(5):
                try: im = Image.open(io.BytesIO(urllib.request.urlopen(U + B[f]["path"], timeout=60).read())).convert("RGB"); break
                except Exception: time.sleep(2 * k + 1)
            else: return None
            out = []
            for n, b in enumerate(B[f]["boxes"]): c, box = M26.cut(im, b); q = f"{f[:-4]}_{n}.jpg"; c.save(OUT + q, quality=92); out.append(dict(file=q, src="new", group=f, who=f"new/{f}/{n}", box=box, h=round(b[3]), side=B[f]["side"]))
            return out
        todo = [f for f in B if f not in done]; bad = 0
        with ThreadPoolExecutor(20) as p:
            for i, r in enumerate(p.map(get, todo), 1):
                if r is None: bad += 1
                else: R += r
                if i % 200 == 0 or i == len(todo): json.dump(R, open(P + "w", "w")); os.replace(P + "w", P); print(i, "of", len(todo), len(R), "riders", bad, "failed", round(time.time() - t0), "s", flush=True)
        print("ALLDONE")
