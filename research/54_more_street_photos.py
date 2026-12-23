"""2,000 more UVH-26-Train photos (CC BY 4.0, IISc): the ones with cycles, and other busy ones. For caps, walkers and carts. No test photo can be in here.
usage: 54_more_street_photos.py        -> local/img_more/ and local/sel_more2.json
       54_more_street_photos.py third  -> 2,500 more of the busy ones, local/sel_more3.json"""
import json, os, random, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
B = "https://huggingface.co/datasets/iisc-aim/UVH-26/resolve/main/"; OLD, OUT = "local/old/", "local/img_more/"
paths = {p.split("/")[-1]: p for p in json.load(open(OLD + "uvh_files.json")) if p.startswith("UVH-26-Train/")}; first = set(json.load(open("local/sel_more.json")))
a, b = json.load(open(OLD + "sel.json")), json.load(open("local/sel2.json")); used = set(a["test"]) | set(a["train"]) | set(b["test2"]) | set(b["train2"]) | set(os.listdir(OLD + "uvh")) | first
val = {i["file_name"].split("/")[-1] for i in json.load(open(OLD + "st_val.json"))["images"]}; d = json.load(open(OLD + "st.json")); name = {i["id"]: i["file_name"].split("/")[-1] for i in d["images"]}; bikes, cycles = {}, set()
for x in d["annotations"]:
    f = name[x["image_id"]]
    if x["category_id"] == 8 and x["bbox"][3] >= 150: bikes.setdefault(f, []).append(x["bbox"])
    if x["category_id"] == 12 and x["bbox"][3] >= 110: cycles.add(f)
ok = sorted(f for f in bikes if f in paths and f not in used and f not in val); A = [f for f in ok if f in cycles]; R = random.Random(54); C = R.sample([f for f in ok if f not in cycles and len(bikes[f]) >= 2], max(0, 2000 - len(A))); pick = A + C
to = "local/sel_more2.json"
if sys.argv[1:] == ["third"]: A, C, to = [], random.Random(55).sample([f for f in ok if len(bikes[f]) >= 2 and f not in set(pick)], 2500), "local/sel_more3.json"; pick = C
print(len(A), "with cycles and", len(C), "others,", sum(len(bikes[f]) for f in pick), "two-wheelers", flush=True); json.dump({f: bikes[f] for f in pick}, open(to, "w"))
def get(k):
    p = OUT + k
    if os.path.exists(p): return 0
    for _ in range(4):
        try: z = urllib.request.urlopen(B + paths[k], timeout=60).read(); open(p + ".tmp", "wb").write(z); os.rename(p + ".tmp", p); return len(z)
        except Exception: pass
    return -1
with ThreadPoolExecutor(12) as e: r = list(e.map(get, pick))
print(round(sum(x for x in r if x > 0) / 1e9, 1), "GB; failed", r.count(-1), flush=True)
