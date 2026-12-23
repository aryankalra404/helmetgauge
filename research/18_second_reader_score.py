"""Compare the second reader's 50 answers with the first labels. Usage: 18_second_reader_score.py ANSWERS.txt
ANSWERS.txt holds the text copied from the page, like "448:HN 717:U". Writes data/second_reader.json"""
import json, sys

L = {r["i"]: r["label"] for r in json.load(open("data/test3_labels.json"))}
A = {int(k): v for k, v in (t.split(":") for t in open(sys.argv[1]).read().split())}
rows, same, both, table = [], 0, 0, {}
for i, b in A.items():
    a = L[i]; rows.append(dict(i=i, first=a, second=b))
    for x, y in zip(a[:2].ljust(2, "."), b[:2].ljust(2, ".")):  # driver with driver, passenger with passenger
        if x == y == ".": continue
        table[x + y] = table.get(x + y, 0) + 1
        if x in "HN" and y in "HN": both += 1; same += x == y
po = same / max(both, 1); h1 = sum(v for k, v in table.items() if k in ("HH", "HN")) / max(both, 1); h2 = sum(v for k, v in table.items() if k in ("HH", "NH")) / max(both, 1)
pe = h1 * h2 + (1 - h1) * (1 - h2); kappa = (po - pe) / (1 - pe) if pe < 1 else 1.0
res = dict(vehicles=len(A), heads_both_could_read=both, same_answer=same, agreement=round(100 * po, 1), kappa=round(kappa, 2), pairs_first_then_second=table, rows=rows)
json.dump(res, open("data/second_reader.json", "w"), indent=0); print({k: v for k, v in res.items() if k != "rows"})
