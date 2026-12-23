"""Turn the typed test labels into data/test4_labels.json. Round 3, India (120 new frames). Written before any model saw these frames.
One letter per person, driver first: H helmet, N no helmet, U cannot tell. Vehicles with nobody riding are "-"."""
import hashlib, json

V = json.load(open("local/test4_vehicles.json"))
L = dict(x.split() for line in open("local/test4_labels.txt") for x in line.strip().split(";") if x)
assert all(set(v) <= set("HNU") for v in L.values()) and max(map(int, L)) < len(V)
rows = [dict(i=v["i"], frame=v["img"], box=[round(x, 1) for x in v["box"]], label=L.get(str(v["i"]), "-")) for v in V]
s = json.dumps(rows, indent=0)
open("data/test4_labels.json", "w").write(s)
a = "".join(r["label"] for r in rows)
d = "".join(r["label"][0] for r in rows if r["label"] != "-"); p = "".join(r["label"][1:] for r in rows)
print("vehicles", len(rows), "ridden", sum(r["label"] != "-" for r in rows), "| people", {k: a.count(k) for k in "HNU"})
for n, t in (("everyone", a), ("drivers", d), ("passengers", p)):
    print(n, "wearing rate by eye %.1f%% of %d readable" % (100 * t.count("H") / (t.count("H") + t.count("N")), t.count("H") + t.count("N")))
print("sha256", hashlib.sha256(s.encode()).hexdigest())
