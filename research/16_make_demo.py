"""Build the example project that ships with the tool: real pictures and real tool output, made-up places and dates.
Pictures are sorted into the places on purpose so that the places differ. Usage: 16_make_demo.py LABELS PREDICTIONS OUT
Now: data/test3_labels.json, local/demo_predictions.json (made by 34_demo_predictions.py) and src/helmetgauge/demo"""
import json, random, shutil, sys
from pathlib import Path
from PIL import Image
from helmetgauge.count import vehicle_picture
from helmetgauge.project import Project
from helmetgauge.riders import count_of as ai_count
from helmetgauge.vision import Vehicle

labels, pred, out = json.load(open(sys.argv[1])), json.load(open(sys.argv[2])), Path(sys.argv[3])
P = [("market-circle", "Market Circle", 1450), ("college-gate", "College Gate", 760), ("station-road", "Station Road", 1180),
     ("temple-street", "Temple Street", 820), ("ring-road-junction", "Ring Road Junction", 1900), ("hospital-cross", "Hospital Cross", 540)]
#     place, day, share wearing we aim for, how many are already checked
S = [("market-circle", "2026-10-05", .52, 120), ("market-circle", "2026-11-02", .84, 120), ("temple-street", "2026-10-05", .72, 80), ("temple-street", "2026-11-02", .74, 80),
     ("college-gate", "2026-10-06", .66, 60), ("college-gate", "2026-11-03", .72, 60), ("station-road", "2026-11-04", .60, 0),
     ("ring-road-junction", "2026-11-05", .86, 50), ("hospital-cross", "2026-11-06", .78, 50)]
def iou(a, b):
    x = max(0, min(a[0]+a[2], b[0]+b[2]) - max(a[0], b[0])); y = max(0, min(a[1]+a[3], b[1]+b[3]) - max(a[1], b[1]))
    return x*y / (a[2]*a[3] + b[2]*b[3] - x*y)
frames = sorted(pred); random.Random(5).shuffle(frames); eye = {f: [r for r in labels if r["frame"] == f] for f in frames}
got = [[0, 0, []] for _ in S]; share = [{"station-road": 1.8, "market-circle": 1.7, "temple-street": 1.2}.get(s[0], 1) for s in S]; quota = [len(frames) * a / sum(share) for a in share]  # more pictures where the live check happens and where before and after are compared
for f in frames:
    t = "".join(r["label"] for r in eye[f]); h, n = t.count("H"), t.count("N")
    def cost(k):
        a, b, fs = got[k]; aim = S[k][2]; now = abs(a - aim * (a + b)); then = abs(a + h - aim * (a + b + h + n)); return then - now + .6 * len(fs) / quota[k]
    k = min((k for k in range(len(S)) if len(got[k][2]) < quota[k]), key=cost); got[k][0] += h; got[k][1] += n; got[k][2].append(f)
if out.exists(): shutil.rmtree(out)
ALL = {}
j = Project(out); (out / "pictures").mkdir(parents=True)
j.d.update(name="Example city", example=True, places=[dict(id=a, name=b, flow=c, deaths=n) for (a, b, c), n in zip(P, (4, 1, 5, 2, 7, 1))],
           note="Example. The places, dates, traffic and deaths are made up, and pictures were sorted into them to show how the tool works. The pictures are real.",
           credit="Traffic pictures: UVH-26, IISc Bengaluru, CC BY 4.0, cropped.")
for (pid, d, _, checks), (h, n, fs) in zip(S, got):
    units, truth = [], {}
    for f in fs:
        im = Image.open("local/img/" + f).convert("RGB")
        for v in pred[f]:
            u = f"{pid}-{d[5:]}-{len(units):03d}"; vehicle_picture(im, Vehicle(tuple(v["box"]), 1), 260).save(out / "pictures" / f"{u}.jpg", quality=78)
            units.append(dict(id=u, frame=f[:-4], img=u + ".jpg", human=None, ai={r: [round(x, 4) for x in ai_count(v, r)] for r in ("driver", "passenger")}))
            m = max(eye[f], key=lambda r: iou(r["box"], v["box"]), default=None); truth[u] = m["label"] if m and iou(m["box"], v["box"]) >= .5 else None
    ALL.update(truth)
    s = j.add_survey(pid, d, "camera", units); left = checks
    while left and (u := j.next_unit(s)):
        u["human"] = truth[u["id"]] or "-"; left -= 1
    r = j.rate(s); print(f"{pid:20s}{d} frames {len(fs)} vehicles {len(units)} eye {h/(h+n):.2f} (n={h+n}) tool {r.rate:.2f} [{r.low:.2f} {r.high:.2f}] {r.method}")
j.d["drives"] = [dict(place="market-circle", date="2026-10-12", others=["temple-street"]), dict(place="college-gate", date="2026-10-13", others=["temple-street"])]
j.save()
for d in j.d["drives"]: print(d["place"], j.prove(d)["result"])
json.dump(ALL, open("local/demo_truth.json", "w"))  # used only to answer the check correctly in the demo video
