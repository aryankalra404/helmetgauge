"""Copy the numbers of all test rounds from data/ into docs/RESULTS.md, and a short table into README.md, so nobody retypes them.
The text between <!-- results --> and <!-- /results --> is replaced."""
import json, re
A, B, I = (json.load(open(f"data/test{k}_results.json")) for k in (2, 3, 4)); V = json.load(open("data/video_test_results.json"))
sg = lambda x: f"{x:+.1f}"
rows = [("T1", "Wearing rate, computer alone", "within 5 points", lambda r: sg(r["T1"]["error"]) + " points"),
        ("T2", "Single riders judged right (balanced)", "85% or more", lambda r: f'{r["T2"]["balanced"]}%'),
        ("T3", "100 vehicles checked: middle error, and how often the range holds the truth", "3 points or less, 90% or more", lambda r: f'{r["T3"]["middle_error"]} points, {r["T3"]["holds_truth"]}%'),
        ("T4", "Nothing changed: false alarms", "7.5% or less", lambda r: f'{r["T4"]["false_alarms"]}%'),
        ("T5", "A real 15-point rise is seen", "80% or more", lambda r: f'{r["T5"]["seen"]}%'),
        ("T6", "Passenger rate, computer alone", "within 10 points", lambda r: sg(r["rate_passenger"]["error"]) + " points")]
res = lambda r, k, f: f(r) + (", **" + ("met" if r[k]["passed"] else "missed") + "**" if k in r else " (no mark set)")
main = "**India, traffic pictures from Bengaluru**\n\n| | Test | Pass mark | Round 1, 160 pictures | Round 2, 240 new pictures | Round 3, 120 new pictures, new model |\n|---|---|---|---|---|---|\n" + "\n".join(f"| {k} | {n} | {m} | {res(A, k, f)} | {res(B, k, f)} | {res(I, k, f)} |" for k, n, m, f in rows)
P = V["places"]; med = lambda x: (sorted(x)[len(x) // 2 - 1] + sorted(x)[len(x) // 2]) / 2; ok = lambda b: "**met**" if b else "**missed**"
off = V["count"]["counted"] / V["count"]["labelled"] - 1; all_ = V["everyone"]["computer"] - V["everyone"]["labelled"]; e, h = med([q["error_checked"] for q in P.values()]), min(q["holds"] for q in P.values())
low = sorted(P, key=lambda q: P[q]["labelled"])[:2]; said = sorted(P, key=lambda q: P[q]["computer"])[:3]; assert len(P) == 8
video = f"""**Myanmar, roadside video, 8 places in 5 towns the tool had never seen**

| | Test | Pass mark | Round 3, {V["count"]["labelled"]} motorbikes |
|---|---|---|---|
| V1 | Two-wheelers counted once | within 10% | {100 * off:+.1f}%, {ok(abs(off) <= .1)} |
| V2 | Wearing rate, all places, computer alone | within 5 points | {all_:+.1f} points, {ok(abs(all_) <= 5)} |
| V3 | Wearing rate of each place, computer alone, middle error | 5 points or less | {V["middle_place_error"]:.1f} points, {ok(V["middle_place_error"] <= 5)} |
| V4 | After up to 100 checks: middle error, and how often the range holds the truth | 4 points or less, 90% or more | {e:.1f} points, {100 * h:.0f}% or more, {ok(e <= 4 and h >= .9)} |
| V5 | Single riders judged right (balanced) | 85% or more | {100 * V["single"]["balanced"]:.1f}%, {ok(V["single"]["balanced"] >= .85)} |
| V6 | The two places with the lowest wearing are in the tool's lowest three | both | {"both" if set(low) <= set(said) else "not both"}, {ok(set(low) <= set(said))} |"""
def who(r, B): return f"| {r} | By eye | Computer alone | Difference (95% range) |\n|---|---|---|---|\n" + "\n".join(
    f'| {n} | {q["eye"]}% | {q["tool"]}% | {sg(q["error"])} ({sg(q["error_ci"][0])} to {sg(q["error_ci"][1])}) |' for n, q in (("Everyone", B["rate_all"]), ("Drivers", B["rate_driver"]), ("Passengers", B["rate_passenger"])))
place = "| Video, place | Motorbikes | Counted | Wearing, labelled | Computer alone | Middle error after up to 100 checks |\n|---|---|---|---|---|---|\n" + "\n".join(
    f'| {n.replace("_", " ")} | {q["motorbikes"]} | {q["counted"]:.0f} | {q["labelled"]:.0f}% | {q["computer"]:.0f}% | {q["error_checked"]:.1f} points |' for n, q in sorted(P.items(), key=lambda t: t[1]["labelled"]))
K, N, D5 = json.load(open("data/rise_test_results.json")), json.load(open("data/test5_results.json")), json.load(open("data/advice_by_start.json"))
less = lambda r: 100 * (1 - r["new"]["error"] / r["older"]["error"]); n5, f5 = N["new"], N["following the advice"]; m5 = lambda v, b: f"{v}, {ok(b)}"
vm = K["video marks again"]; held = min(q["holds"] for q in K["halves"].values()); vgap = vm["everyone"]["computer"] - vm["everyone"]["labelled"]
rise = f"""**Seeing a rise, after changing which vehicles a person checks**

| Test | Pass mark | Round 4, Myanmar, {K["clips"]} new clips | Round 5, India, 240 new pictures |
|---|---|---|---|
| A 15-point rise is seen, 100 checks | 80% or more | {m5(f'{K["new"]["rise_seen"]:.1f}%', K["new"]["rise_seen"] >= 80)} | {m5(f'{n5["rise_seen"]:.1f}%', n5["rise_seen"] >= 80)} |
| The same, with as many checks and riders as the app advises | 80% or more | not tested | {m5(f'{f5["rise_seen"]:.1f}%', f5["rise_seen"] >= 80)} |
| Nothing changed: false alarms | 7.5% or less | {m5(f'{K["new"]["false_alarms"]:.1f}%', K["new"]["false_alarms"] <= 7.5)} | {m5(f'{max(n5["false_alarms"], f5["false_alarms"]):.1f}%', max(n5["false_alarms"], f5["false_alarms"]) <= 7.5)} |
| The range holds the truth | 92.5% or more | {m5(f'{K["new"]["range_holds"]:.1f}%', K["new"]["range_holds"] >= 92.5)} | {m5(f'{n5["range_holds"]:.1f}%', n5["range_holds"] >= 92.5)} |
| Typical error, against the older way of picking | 5% smaller or better | {m5(f'{less(K):.0f}% smaller', less(K) >= 5)} | {m5(f'{less(N):.0f}% smaller', less(N) >= 5)} |
| Earlier clips against later ones: the range holds the real change | 90% or more | {m5(f'{held:.1f}% or more in each of {len(K["halves"])} places', held >= 90)} | no times in this data |
| Wearing rate, computer alone | within 5 points | {vgap:+.1f} points (no mark set) | {m5(f'{N["everyone"]["error"]:+.1f} points', abs(N["everyone"]["error"]) <= 5)} |
| Single riders judged right (balanced) | 85% or more | {100 * vm["single"]["balanced"]:.1f}% (no mark set) | {m5(f'{N["single riders"]["balanced"]:.1f}%', N["single riders"]["balanced"] >= 85)} |
| 100 vehicles checked: middle error | 3 points or less | not tested | {m5(f'{N["after 100 checks"]["middle_error"]:.1f} points', N["after 100 checks"]["middle_error"] <= 3)} |"""
span = lambda a, k: (lambda q: f"{min(q):.0f}% to {max(q):.0f}%")([x[k] for x in D5 if x["start"] == a])
start = "| Wearing before the drive | Seen with 100 checks, 240 pictures | The app advises, per count | Seen when following that |\n|---|---|---|---|\n" + "\n".join(f'| {a}% | {span(a, "seen_100_checks_240_pictures")} | {next(x["checks"] for x in D5 if x["start"] == a)} checks, {next(x["riders"] for x in D5 if x["start"] == a)} riders | {span(a, "seen")} |' for a in (40, 50, 60, 70, 80))
L6, L7, L7b, L7c, L8 = (json.load(open(f"data/test{k}_results.json"))["score"] for k in ("6", "7", "7b", "7c", "8")); cl = json.load(open("data/caps_look_result.json"))["all"]
a6, a7, a8 = L6["all"], L7["all"], L8["all"]; w1 = [(L7[q]["found"], m) for q, m in (("night", 75), ("rain", 80), ("rural", 85))]; r3 = lambda r, k: f'{r["range"][k][0]:.0f} to {r["range"][k][1]:.0f}'
last = f"""**The last tests, final models: several Indian cities, night, rain, village roads**

| Test | Pass mark | Round 6, video from fixed cameras in Indian cities, {a6["two_wheelers"]:.0f} two-wheelers | Round 7, night, rain and village clips, {a7["two_wheelers"]:.0f} two-wheelers | Round 8, police cameras at night in Kerala, {a8["photos"]} photos |
|---|---|---|---|---|
| Riders found | 85 in 100 (round 7: night 75, rain 80, village 85) | {m5(f'{a6["found"]:.1f}', a6["found"] >= 85)} | {m5(f'night {w1[0][0]:.1f}, rain {w1[1][0]:.1f}, village {w1[2][0]:.1f}', all(v >= m for v, m in w1))} | {m5(f'{a8["found"]:.1f}', a8["found"] >= 85)} |
| Single people judged right (balanced) | 85% or more | {m5(f'{a6["average"]:.1f}%', a6["average"] >= 85)} | {m5(f'{a7["average"]:.1f}%', a7["average"] >= 85)} | {m5(f'{a8["average"]:.1f}%', a8["average"] >= 85)} |
| Its 95% range | | {r3(L6 | dict(range=L6["range"]), "average")} | {r3(a7, "average")} | {r3(a8, "average")} |
| Bare heads right, helmets right | no mark set | {a6["bare"]:.1f}%, {a6["helmets"]:.1f}% | {a7["bare"]:.1f}%, {a7["helmets"]:.1f}% | {a8["bare"]:.1f}%, {a8["helmets"]:.1f}% |
| Wearing rate, computer alone | within 7 points | {m5(f'{a6["off"]:+.1f} points', abs(a6["off"]) <= 7)} | {m5(f'{a7["off"]:+.1f} points', abs(a7["off"]) <= 7)} | {m5(f'{a8["off"]:+.1f} points', abs(a8["off"]) <= 7)} |"""
kinds = "| Round 7, by kind | Two-wheelers | Found | Bare heads right | Helmets right |\n|---|---|---|---|---|\n" + "\n".join(f'| {n} | {q["two_wheelers"]:.0f} | {q["found"]:.0f} in 100 | {q["bare"]:.0f}% of {q["bare_heads"]:.0f} | {q["helmets"]:.0f}% of {q["people"] - q["bare_heads"]:.0f} |' for n, q in (("Night", L7["night"]), ("Rain", L7["rain"]), ("Village roads", L7["rural"]), ("Smaller ones, 110 to 140 pixels", L7["smaller, 110 to 140 pixels"])))
g = lambda k: f'{cl[k]["right"]} of {cl[k]["people"]} ({100 * cl[k]["right"] / cl[k]["people"]:.0f}%)'
capt = "| Looked at after the tests, all five rounds together | Seen as \"no helmet\" |\n|---|---|\n" + "\n".join(f"| {n} | {g(k)} |" for n, k in (("Bare hair", "hair"), ("Any cap, scarf or turban", "any head cover"), ("of these: cap", "cap"), ("of these: scarf", "scarf"), ("of these: turban", "turban"), ("Cannot tell what is on the head", "?")))
main = last + "\n\n" + rise + "\n\n" + main + "\n\n" + video; full = main.replace(last, last + "\n\n" + kinds + "\n\n" + capt) + "\n\n**Worked out after round 5, so not a test: a 15-point rise from different starting rates**\n\n" + start + "\n\n" + place + "\n\n" + who("Round 3, India", I) + "\n\n" + who("Round 2, India", B)
row = lambda n, w, size, q: f'| {n} | {w} | {size} | {q["found"]:.0f} in 100 | {q["average"]:.0f}% |'
short = "**Finding and judging riders, final models**\n\n| Condition | Where | Size of the test | Riders found | People judged right* |\n|---|---|---|---|---|\n" + "\n".join((
    row("City video", "Fixed cameras, several Indian cities", f'{a6["two_wheelers"]:.0f} two-wheelers', a6), row("Night, police cameras", "Kerala", f'{a8["photos"]} photos', a8),
    row("Night, clips", "India and other Asian countries", f'{L7["night"]["two_wheelers"]:.0f} two-wheelers', L7["night"]), row("Rain, clips", "India and other Asian countries", f'{L7["rain"]["two_wheelers"]:.0f} two-wheelers', L7["rain"]),
    row("Village roads, clips", "India and other Asian countries", f'{L7["rural"]["two_wheelers"]:.0f} two-wheelers', L7["rural"]))) + f"""

*\\*The average of bare heads judged right and helmets judged right.*

**Measuring a road and seeing a change, 240 new Bengaluru pictures by day (round 5)**

| Question | Pass mark | Result |
|---|---|---|
| How far off is the helmet rate after a person checks 100 vehicles? | 3 points or less | {m5(f'{N["after 100 checks"]["middle_error"]:.1f} points', N["after 100 checks"]["middle_error"] <= 3)} |
| How far off is the computer alone? | 5 points or less | {m5(f'{abs(N["everyone"]["error"]):.1f} points', abs(N["everyone"]["error"]) <= 5)} |
| How often does it see a real 15-point rise? | 80% or more | {m5(f'{n5["rise_seen"]:.0f}%', n5["rise_seen"] >= 80)} |
| How often does it claim a change when there is none? | 7.5% or less | {m5(f'{max(n5["false_alarms"], f5["false_alarms"]):.1f}%', max(n5["false_alarms"], f5["false_alarms"]) <= 7.5)} |"""
for f in ("README.md", "docs/RESULTS.md"):
    s = open(f).read(); t = short if f == "README.md" else full
    n = re.sub(r"<!-- results -->.*?<!-- /results -->", lambda _: f"<!-- results -->\n{t}\n<!-- /results -->", s, flags=re.S); assert "<!-- /results -->" in s, f; open(f, "w").write(n)
print(full)
