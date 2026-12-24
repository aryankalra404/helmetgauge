"""Round 9: pick the training setting for the copy that learns caps, scarves and turbans. Only training pictures are used here, never the test of 81.
A quarter of the heads read by eye (80) was kept out of training (46 --hold-covers). Each copy is also mixed with the old model: keep = share of the old one.
Rule, fixed before the first copy was trained: helmets kept out not more than 2 points below the old model, police, clip and rain pictures (balanced) not more than 1 point below, then the most covered heads right; on a tie, more of the old model.
Round 10 (--ten): the used-up pictures of round 9 and the held-out quarter of the new labels are the practice. Same rule, but helmets not more than 1 point below the old model.
--clean: the copies never saw a Pexels picture, so they are mixed with clean_r (also never) and not with the old model, and the Pexels clips are no practice pictures.
usage: 82_choose_caps.py choose OLD NAME...     -> local/pass/caps_choice.json
       82_choose_caps.py mix OLD NAME KEEP OUT  -> local/rider/OUT.pt and OUT.safetensors, with the old model's chance setting"""
import importlib, json, os, sys, zlib
import numpy as np, torch
from PIL import Image
from safetensors import safe_open
from helmetgauge.riders import RiderModel, together
P28 = importlib.import_module("28_pack_rider_model"); F46 = importlib.import_module("46_train_further"); KEEP = (0, .25, .5)
def mix(old, new, keep, out):
    a, b = (torch.load(f"local/rider/{n}.pt", weights_only=True) for n in (old, new)); assert a["size"] == b["size"] and a["base"] == b["base"]
    b["state"] = {k: (keep * a["state"][k].float() + (1 - keep) * v.float()).half() if v.is_floating_point() else v for k, v in b["state"].items()}; torch.save(b, f"local/rider/{out}.pt")
    with safe_open(f"local/rider/{old}.safetensors", "pt") as f: fit = np.array(json.loads(f.metadata()["fit"]))
    P28.pack(out, fit, f"local/rider/{out}.safetensors")
def heads(name, R):
    m = RiderModel(f"local/rider/{name}.safetensors"); out = []
    for a in range(0, len(R), 128):
        q = R[a:a + 128]; out += [together([z], m.fit) for z in m([(Image.open(f"local/crops/{r['src']}/{r['file']}").convert("RGB"), r["box"]) for r in q])]
    return out
def right(P, L):
    """Share right of the known heads; L = lines (index, question, true letter)."""
    v = [(P[i]["no_" + q] >= .5) == (l == "N") for i, q, l in L]; return round(100 * float(np.mean(v)), 1) if v else None
if __name__ == "__main__":
    if sys.argv[1] == "mix": mix(sys.argv[2], sys.argv[3], float(sys.argv[4]), sys.argv[5]); print("wrote", sys.argv[5]); sys.exit()
    ten, clean = "--ten" in sys.argv, "--clean" in sys.argv; sys.argv = [a for a in sys.argv if a not in ("--ten", "--clean")]; old, names = sys.argv[2], sys.argv[3:]; J = lambda f: json.load(open(f"local/crops/{f}.json")); C = F46.covers()
    A = [m for f in ("more", "more3", "night_guess") for m in J(f) if m["who"] in C and F46.kept_out(m["group"])]
    for m in J("capj"):  # Jodhpur, whole minutes kept out
        if F46.kept_out(m["group"]): l = (m["label"].rstrip("?") + "U")[:2].replace("U", "?"); C[m["who"]] = dict(driver=l[0], behind=l[1], cover=m["cover"]); A.append(m)
    if ten:
        for r in [r for r in F46.fresh() if F46.kept_out(r["group"])] + F46.used_up(): C[r["who"]] = dict(driver=r["label"][0].replace("U", "?"), behind=r["label"][1], cover=r["cover"]); A.append(r)
    if ten and os.path.exists("local/crops/clearp.json"):  # sharp daytime riders (93, practice side)
        for r in J("clearp"): C[r["who"]] = dict(driver=r["label"][0].replace("U", "?"), behind=(r["label"] + "?")[1].replace("U", "?"), cover=r["cover"]); A.append(r)
    E = [r for f in (("police", "rainy") if clean else ("police", "clips", "rainy")) for r in J(f) if set(r["label"]) & set("NH") and len(r["label"]) <= 2 and (f != "police" or zlib.crc32(r["who"].encode()) % 3 == 0)]
    la = [(i, q, c[q], q in c["cover"]) for i, m in enumerate(A) for c in [C[m["who"]]] for q in ("driver", "behind") if c[q] != "?"]; le = [(i, q, l) for i, r in enumerate(E) for q, l in zip(("driver", "behind"), r["label"]) if l in "NH"]
    print("kept out:", sum(t[3] for t in la), "covered,", sum(t[2] == "N" and not t[3] for t in la), "bare,", sum(t[2] == "H" for t in la), "helmets; earlier pictures:", len(le), "heads", flush=True); T = {}
    for n, k in [(old, 1)] + [(n, k) for n in names for k in KEEP]:
        f = old if k == 1 else f"{n}_k{int(100 * k)}"
        if k != 1: mix("clean_r" if clean else old, n, k, f)
        p, e = heads(f, A), heads(f, E); T[f] = t = dict(name=n, keep=k, covered=right(p, [t[:3] for t in la if t[3]]), bare=right(p, [t[:3] for t in la if t[2] == "N" and not t[3]]), helmets=right(p, [t[:3] for t in la if t[2] == "H"]), earlier=round((right(e, [t for t in le if t[2] == "N"]) + right(e, [t for t in le if t[2] == "H"])) / 2, 1)); print(f, t, flush=True)
    o = T[old]; ok = [t for f, t in T.items() if f != old and t["helmets"] >= o["helmets"] - (1 if ten else 2) and t["earlier"] >= o["earlier"] - 1]; best = max(ok, key=lambda t: (t["covered"], t["keep"])) if ok else None
    json.dump(dict(table=T, best=best), open(f"local/pass/caps_choice{10 if ten else str()}.json", "w"), indent=1); print("best:", best)
