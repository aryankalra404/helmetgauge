"""Riders in one real rain drive in Jodhpur (59). Minutes 0 to 4:30 are for training, from minute 5 on only for the test. The half minute between is left out.
usage: 71_rain_test.py sheets   -> local/pass/rn_train_N.jpg, rn_test_N.jpg for reading the heads by eye (no model answers shown), and rn_order.json
       71_rain_test.py final    -> the app's rider model on data/test7c_rain_labels.json, every rider once (best five pictures together); refuses to run twice"""
import json, sys
from PIL import Image, ImageDraw
def split(r): return "train" if r["second"] < 270 else "test" if r["second"] >= 300 else "between"
def big(r): return r["h"] >= (140 if split(r) == "train" else 200)  # pixels in the 4K picture
def run(eye):
    from helmetgauge.riders import together
    at = {r["file"]: r for r in json.load(open("local/rain_rows_0.json"))}; out = []
    for q in json.load(open("data/test7c_rain_labels.json")):
        F = sorted(q["files"], key=lambda f: -at[f]["h"])[:5]; p = together(eye([(Image.open("local/crops/rain/" + f).convert("RGB"), tuple(at[f]["box"])) for f in F]), eye.fit); out.append(q | dict(p={a: float(b) for a, b in p.items()}))
    H = [(l == "N", r["p"]["no_" + w]) for r in out for l, w in zip(r["label"], ("driver", "behind")) if l != "?"]; ok = lambda t: [(p > .5) == t for q, p in H if q == t]
    return out, dict(riders=len(out), people=len(H), bare=[sum(ok(True)), len(ok(True))], helmets=[sum(ok(False)), len(ok(False))], eye=100 - 100 * sum(q for q, _ in H) / len(H), computer=100 - 100 * sum(p for _, p in H) / len(H))
if __name__ == "__main__":
    if sys.argv[1] == "final":
        import os; from helmetgauge.vision import Analyser
        if os.path.exists("local/extra/rain_result.json"): sys.exit("This test has been run already.")
        R, q = run(Analyser().riders); json.dump(dict(score=q, rows=R), open("local/extra/rain_result.json", "w")); print(json.dumps(q)); sys.exit()
    R = [r for r in json.load(open("local/rain_rows_0.json")) if big(r)]; order = {}
    for part in ("train", "test"):
        P = order[part] = [r["file"] for r in R if split(r) == part]; at = {r["file"]: r for r in R}
        for s in range(0, len(P), 60):
            G = Image.new("RGB", (10 * 190, 6 * 205), "white"); D = ImageDraw.Draw(G)
            for j, f in enumerate(P[s:s + 60]):
                x, y, w, h = at[f]["box"]; im = Image.open("local/crops/rain/" + f).convert("RGB"); e = max(.66 * h, .9 * w); cx = x + w / 2; c = im.crop((int(cx - e / 2), int(y - .08 * h), int(cx + e / 2), int(y - .08 * h + e))).resize((188, 188), Image.LANCZOS)
                G.paste(c, (j % 10 * 190, j // 10 * 205 + 15)); D.text((j % 10 * 190 + 2, j // 10 * 205), f"{s + j}  {f[:-4]}  {at[f]['h']}", fill="black", font_size=12)
            G.save(f"local/pass/rn_{part}_{s // 60}.jpg", quality=88)
        print(part, len(P))
    json.dump(order, open("local/pass/rn_order.json", "w"))
