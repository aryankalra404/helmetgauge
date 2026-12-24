"""Keep the answers read by eye from the sheets of 78 and 79. First letter the driver, second the passenger: N no helmet (hair, cap, scarf, turban), H helmet, ? not sure or nobody. * = the bare head wears a cap, scarf or turban.
usage: 80_cover_labels.py NAME < answers   (lines such as "25 N*" or "126 HN*")   -> adds to data/cover_labels.json"""
import json, os, re, sys
P = "data/cover_labels.json"; name = sys.argv[1]; order = json.load(open(f"local/capr/{name}.json")); L = {r["who"]: r for r in json.load(open(P))} if os.path.exists(P) else {}
for t in re.findall(r"(\d+) ([NH?]\*?[NH?]?\*?)", sys.stdin.read()):
    a = re.findall(r"[NH?]\*?", t[1]); L[order[int(t[0])]] = dict(who=order[int(t[0])], driver=a[0][0], behind=a[1][0] if len(a) > 1 else "?", cover=["driver"] * ("*" in a[0]) + ["behind"] * (len(a) > 1 and "*" in a[1]))
json.dump(list(L.values()), open(P, "w"), indent=0); v = L.values(); print(len(v), "two-wheelers;", "bare", sum((r["driver"] == "N") + (r["behind"] == "N") for r in v), "of them covered", sum(len(r["cover"]) for r in v), "helmets", sum((r["driver"] == "H") + (r["behind"] == "H") for r in v))
