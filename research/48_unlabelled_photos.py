"""More Bengaluru photos to learn from, with no labels of ours: UVH-26-Train (CC BY 4.0, IISc), 2+ two-wheelers at least 150 px high.
The test photos all come from UVH-26-Val, so no test photo can be in here. usage: 48_unlabelled_photos.py HOW_MANY  -> local/img_more/"""
import json, os, random, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
B = "https://huggingface.co/datasets/iisc-aim/UVH-26/resolve/main/"; OLD, OUT = "local/old/", "local/img_more/"; os.makedirs(OUT, exist_ok=True)
full = {p.split("/")[-1]: p for p in json.load(open(OLD + "uvh_files.json"))}; paths = {k: p for k, p in full.items() if p.startswith("UVH-26-Train/")}
a, b = json.load(open(OLD + "sel.json")), json.load(open("local/sel2.json")); used = set(a["test"]) | set(a["train"]) | set(b["test2"]) | set(b["train2"]) | set(os.listdir(OLD + "uvh"))
val = {i["file_name"].split("/")[-1] for i in json.load(open(OLD + "st_val.json"))["images"]}
d = json.load(open(OLD + "st.json")); name = {i["id"]: i["file_name"].split("/")[-1] for i in d["images"]}; boxes = {}
for x in d["annotations"]:
    if x["category_id"] == 8 and x["bbox"][3] >= 150: boxes.setdefault(name[x["image_id"]], []).append(x["bbox"])
ok = sorted(k for k, v in boxes.items() if len(v) >= 2 and k in paths and k not in used and k not in val); pick = random.Random(48).sample(ok, min(int(sys.argv[1]), len(ok)))
print(len(ok), "eligible, taking", len(pick), "with", sum(len(boxes[k]) for k in pick), "two-wheelers", flush=True); json.dump({k: boxes[k] for k in pick}, open("local/sel_more.json", "w"))
def get(k):
    p = OUT + k
    if os.path.exists(p): return 0
    for _ in range(4):
        try: z = urllib.request.urlopen(B + paths[k], timeout=60).read(); open(p + ".tmp", "wb").write(z); os.rename(p + ".tmp", p); return len(z)
        except Exception: pass
    return -1
with ThreadPoolExecutor(12) as e: r = list(e.map(get, pick))
print(round(sum(x for x in r if x > 0) / 1e9, 1), "GB; failed", r.count(-1))
