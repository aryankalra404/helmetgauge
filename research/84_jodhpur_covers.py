"""Round 9, training only: riders of the dry Jodhpur drive, seconds 0 to 1026 (the test of 81 uses 1112 onwards).
usage: 84_jodhpur_covers.py sheets A N  -> local/capr/jtA_N.jpg: N two-wheelers of jodhpur_A.json, put forward by SigLIP 2, best first (needs 78 score)
       84_jodhpur_covers.py save A...   -> reads local/capr/ans_jtA.txt, writes data/cover_jodhpur.json, local/crops/capj.json and the pictures"""
import importlib, json, os, re, shutil, sys
import numpy as np
S78 = importlib.import_module("78_find_covers"); D = "local/capr/"
if __name__ == "__main__":
    if sys.argv[1] == "sheets":
        a = sys.argv[2]; R = [r for r in json.load(open(f"{D}jodhpur_{a}.json")) if r["h"] >= 140]; s = np.load(f"{D}jodhpur_{a}.npz")["score"]; S78.sheet([R[i] for i in np.argsort(-s)[:int(sys.argv[3])]], D, "jt" + a)
    else:
        out, seen = [], []; os.makedirs("local/crops/capj", exist_ok=True)
        for a in sys.argv[2:]:
            J = {r["who"]: r for r in json.load(open(f"{D}jodhpur_{a}.json"))}; o = json.load(open(f"{D}jt{a}.json"))
            for i, t in re.findall(r"(\d+) ([NH?]\*?[NH?]?\*?)(?=[,\n])", open(f"{D}ans_jt{a}.txt").read()):
                r = J[o[int(i)]]; q = re.findall(r"[NH?]\*?", t); assert r["second"] < 1030; l = "".join(x[0] for x in q).replace("?", "U"); f = os.path.basename(r["file"]); shutil.copy(D + r["file"], "local/crops/capj/" + f)
                m = dict(file=f, src="capj", group=f"jodhpur_dry/{r['second'] // 60}", who="capj/" + f, box=r["box"], h=r["h"], label=l if len(q) > 1 else l + "?", cover=[w for w, x in zip(("driver", "behind"), q) if "*" in x]); out.append(m); seen.append(dict(who=m["who"], second=r["second"], label=m["label"], cover=m["cover"]))
        json.dump(out, open("local/crops/capj.json", "w")); json.dump(seen, open("data/cover_jodhpur.json", "w"), indent=0); print(len(out), "pictures,", sum(len(m["cover"]) for m in out), "covered heads,", sum(m["label"].count("H") for m in out), "helmets,", len({m["group"] for m in out if m["cover"]}), "different minutes")
