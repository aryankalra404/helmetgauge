"""Labels for the Indian video test, read by eye from enlarged crops, unclear heads a second time brightened. No model was used.
Driver first, then the passenger. H helmet, N none (caps, turbans, scarves and a helmet on the arm are N), ? cannot be read.
x = left out: an outline with no rider in it, or a rider already counted (cameras NoidaSW and SW_O1 share some clips)."""
import hashlib, json
from collections import Counter
L = """H H HN H HN H H H H ?? H HN ? ? NN H? H ? ? HN H ? ? H ? ?? ? H H H H N? H H H H HN ? H N? HH ? H? HN H N H? NN NN N NN H N? ?N N N N H? NN H
N H HN N x ? N N N N N ?? HN ?? N NN N N N H HN N ? H N H? N NN N N? x N N ? H NN N N N H? H NN H H ? ? H H H ? H ? H H H H? HN H H H H H?
HH H H H ? H H H H HH ? H H H H HH H ?? HN H H H H H H H H HH H ? NN H x HN x HN x N H x HN H H ? H HH H ?? N H H H HH ? H? HN HN N HN N NN N NN NN NN NN""".split()
R = json.load(open("local/india_video/riders.json")); assert len(L) == len(R), (len(L), len(R))
out = [dict(i=r["i"], clip=r["clip"], camera=r["camera"], box=r["box"], label=l) for r, l in zip(R, L)]
s = json.dumps(out, indent=0); open("data/test6_labels.json", "w").write(s)
read = [c for l in L if l != "x" for c in l]; c = Counter(read)
print(sum(l != "x" for l in L), "two-wheelers,", c, f"wearing rate {c['H'] / (c['H'] + c['N']):.1%}", "sha256", hashlib.sha256(s.encode()).hexdigest()[:8])
by = {}
for r in out:
    for k in r["label"]: by.setdefault(r["camera"], Counter())[k] += 1
print({k: dict(v) for k, v in by.items()})
