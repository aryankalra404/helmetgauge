"""Copy the numbers of both test rounds from data/ into docs/RESULTS.md and README.md, so nobody retypes them.
The text between <!-- results --> and <!-- /results --> is replaced."""
import json, re
A, B = (json.load(open(f"data/test{k}_results.json")) for k in (2, 3))
sg = lambda x: f"{x:+.1f}"
rows = [("T1", "Wearing rate, computer alone", "within 5 points", lambda r: sg(r["T1"]["error"]) + " points"),
        ("T2", "Single riders judged right (balanced)", "85% or more", lambda r: f'{r["T2"]["balanced"]}%'),
        ("T3", "100 vehicles checked: middle error, and how often the range holds the truth", "3 points or less, 90% or more", lambda r: f'{r["T3"]["middle_error"]} points, {r["T3"]["holds_truth"]}%'),
        ("T4", "Nothing changed: false alarms", "7.5% or less", lambda r: f'{r["T4"]["false_alarms"]}%'),
        ("T5", "A real 15-point rise is seen", "80% or more", lambda r: f'{r["T5"]["seen"]}%'),
        ("T6", "Passenger rate, computer alone", "within 10 points", lambda r: sg(r["rate_passenger"]["error"]) + " points")]
res = lambda r, k, f: f(r) + (", **" + ("met" if r[k]["passed"] else "missed") + "**" if k in r else " (no mark set)")
main = "| | Test | Pass mark | Round 1, 160 pictures | Round 2, 240 new pictures |\n|---|---|---|---|---|\n" + "\n".join(f"| {k} | {n} | {m} | {res(A, k, f)} | {res(B, k, f)} |" for k, n, m, f in rows)
who = "| Round 2 | By eye | Computer alone | Difference (95% range) |\n|---|---|---|---|\n" + "\n".join(
    f'| {n} | {q["eye"]}% | {q["tool"]}% | {sg(q["error"])} ({sg(q["error_ci"][0])} to {sg(q["error_ci"][1])}) |' for n, q in (("Everyone", B["rate_all"]), ("Drivers", B["rate_driver"]), ("Passengers", B["rate_passenger"])))
for f in ("README.md", "docs/RESULTS.md"):
    s = open(f).read(); t = main if f == "README.md" else main + "\n\n" + who
    n = re.sub(r"<!-- results -->.*?<!-- /results -->", lambda _: f"<!-- results -->\n{t}\n<!-- /results -->", s, flags=re.S); assert "<!-- /results -->" in s, f; open(f, "w").write(n)
print(main, who, sep="\n\n")
