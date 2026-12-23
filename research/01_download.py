"""Pick and download UVH-26 frames (CC BY 4.0, IISc). Images already used in the first study are excluded.

train2: 700 frames from UVH-26-Train with 2+ two-wheelers at least 150 px high.
test2 : 160 frames from UVH-26-Val with 3+ such two-wheelers. This is the fresh test set.
"""
import json, os, random, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor

B = "https://huggingface.co/datasets/iisc-aim/UVH-26/resolve/main/"
OLD, OUT = "local/old/", "local/img/"
paths = {p.split("/")[-1]: p for p in json.load(open(OLD + "uvh_files.json"))}
used = json.load(open(OLD + "sel.json"))
used = set(used["test"]) | set(used["train"]) | set(os.listdir(OLD + "uvh"))
sel = {}
for split, f, least, n in (("test2", "st_val.json", 3, 160), ("train2", "st.json", 2, 700)):
    d = json.load(open(OLD + f))
    name = {i["id"]: i["file_name"].split("/")[-1] for i in d["images"]}
    boxes = {}
    for a in d["annotations"]:
        if a["category_id"] == 8 and a["bbox"][3] >= 150:
            boxes.setdefault(name[a["image_id"]], []).append(a["bbox"])
    ok = sorted(k for k, v in boxes.items() if len(v) >= least and k in paths and k not in used)
    pick = random.Random(20261223).sample(ok, n)
    sel[split] = {k: boxes[k] for k in pick}
    print(split, len(ok), "eligible;", sum(map(len, sel[split].values())), "boxes")
json.dump(sel, open("local/sel2.json", "w"))

def get(k):
    p = OUT + k
    if os.path.exists(p):
        return 0
    for _ in range(4):
        try:
            b = urllib.request.urlopen(B + paths[k], timeout=60).read()
            open(p + ".tmp", "wb").write(b); os.rename(p + ".tmp", p)
            return len(b)
        except Exception:
            pass
    return -1

with ThreadPoolExecutor(16) as e:
    r = list(e.map(get, list(sel["test2"]) + list(sel["train2"])))
print(sum(x for x in r if x > 0) / 1e6, "MB; failed", r.count(-1))
