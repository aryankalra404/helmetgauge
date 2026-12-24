"""Round 7 again from its saved answers, split into clips from India and from the other seven countries. Looked at after the test, so not a mark. -> data/test7_by_country.json"""
import importlib, json
W = importlib.import_module("66_run_weather"); R = json.load(open("data/test7_labels.json")); T = json.load(open("data/test7_results.json"))["tracks"]
out = {n: W.score([r for r in R if (r["country"] == "India") == yes], T) for n, yes in (("India", True), ("other countries", False))}
json.dump(out, open("data/test7_by_country.json", "w"), indent=1)
for n, S in out.items():
    for k, v in S.items(): print(n, k, {a: v[a] for a in ("clips", "two_wheelers", "found", "bare_heads", "bare", "helmets", "average", "off")}, v["range"]["average"])
