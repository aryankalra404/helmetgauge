"""After the last tests: how does the app do on people in caps, scarves and turbans? Not a test, there was no mark. Every person without a helmet on a two-wheeler the app found in rounds 6a, 7, 7b, 7c and 8.
usage: 76_caps_look.py sheets   -> local/pass/cap_N.jpg, each head with a number and no model answer, and cap_order.json
       76_caps_look.py score    -> reads data/caps_look.json (number -> cap, scarf, turban, hair or ?), prints and writes data/caps_look_result.json"""
import importlib, json, os, sys
from collections import Counter, defaultdict
from PIL import Image, ImageDraw
from helmetgauge.vision import _iou
J = lambda f: json.load(open(f))
def people():
    """One entry per bare person: where the picture is, the head area, who, and the app's chance of no helmet."""
    out = []; S52 = importlib.import_module("52_run_india_video"); D = S52.D
    where = lambda c: next(f"{D}{p}/{c}" for p in ("FirstFrame_annotate-1", "Fully_annotate") if os.path.exists(f"{D}{p}/{c}/frame0.json"))
    def add(test, key, pic, box, label, p):
        if p is None or p["ridden"] < .5: return
        for role, l in zip(("driver", "behind"), label):
            if l == "N": out.append(dict(id=f"{test}/{key}/{role}", pic=pic, box=box, who=role, pair=len(label.strip("-")) > 1, no=p["no_" + role], round=test))
    def match(r, T): m, i = max(((_iou(r["box"], k["box"]), i) for i, k in enumerate(T)), default=(0, -1)); return T[i]["p"] if m > .4 else None
    T = J(S52.OUT)["tracks"]
    for i, r in enumerate(J("data/test6_labels.json")):
        if r["label"] != "x": add("6a", i, where(r["clip"]) + "/frame0.jpg", r["box"], r["label"], match(r, [k for k in T[r["clip"]] if k["start"] < .35]))
    for name, f, res, at, key in (("7", "data/test7_labels.json", "local/extra/result.json", "test_frames", "tracks"), ("7b", "data/test7b_labels.json", "local/extra/result_7b.json", "test2_frames", "pictures")):
        T = J(res)[key]
        for i, r in enumerate(J(f)):
            if r["label"] != "x" and r["box"][3] >= 140: add(name, i, f"local/extra/{at}/{r['clip']}_{r['t']:.2f}.jpg", r["box"], r["label"], match(r, T[f"{r['clip']}|{r['t']}"]))
    at = {r["file"]: r for r in J("local/rain_rows_0.json")}
    for i, r in enumerate(J("local/extra/rain_result.json")["rows"]): f = max(r["files"], key=lambda f: at[f]["h"]); add("7c", i, "local/crops/rain/" + f, at[f]["box"], r["label"], r["p"])
    S69 = importlib.import_module("69_police_cameras"); F = defaultdict(list); [F[r["file"]].append(r) for r in J(S69.OUT)["rows"] if r["p"]]
    for f, R in F.items():
        G, _ = S69.give([r["box"] for r in R], S69.heads(f))
        for i, (r, g) in enumerate(zip(R, G)):
            g = sorted(g, key=lambda h: h[2])[:2]; q = [r["p"]["no_driver"], r["p"]["no_behind"]][:len(g)]
            if len(g) == 2 and g[0][0] != g[1][0]: q = sorted(q, reverse=g[0][0] == "N")  # as in the test: which of the two is bare is not checked
            for j, (h, no) in enumerate(zip(g, q)):
                if h[0] == "N": out.append(dict(id=f"8/{f}/{i}/{j}", pic=S69.photo(f), head=h[1:], who="head", pair=len(g) > 1, no=no, round="8"))
    return out
if __name__ == "__main__":
    P = people(); print(len(P), Counter(p["round"] for p in P))
    if sys.argv[1] == "sheets":
        N, W, H = 40, 235, 250
        for s in range(0, len(P), N):
            G = Image.new("RGB", (8 * W, 5 * H), "white"); D = ImageDraw.Draw(G)
            for j, p in enumerate(P[s:s + N]):
                im = Image.open(p["pic"]).convert("RGB")
                if "head" in p: x, y, h = p["head"]; e = 2.6 * h; a, b = x - e / 2, y - e / 2
                else: x, y, w, h = p["box"]; e = max(.55 * h, .8 * w); a, b = x + w / 2 - e / 2, y - .1 * h
                c = im.crop((int(a), int(b), int(a + e), int(b + e))).resize((W - 5, W - 5), Image.LANCZOS); X, Y = j % 8 * W, j // 8 * H; G.paste(c, (X, Y + 15)); D.text((X + 2, Y), f"{s + j}  {p['round']}  {p['who']}{' of 2' if p['pair'] else ''}", fill="black", font_size=13)
            G.save(f"local/pass/cap_{s // N}.jpg", quality=90)
        json.dump([p["id"] for p in P], open("local/pass/cap_order.json", "w"))
    else:
        L = J("data/caps_look.json"); out = {}
        for name, keep in (("all", lambda p: True), ("rounds 6a, 7, 7b and 7c", lambda p: p["round"] != "8"), ("police cameras, round 8", lambda p: p["round"] == "8")):
            C = defaultdict(list); [C[L[p["id"]]].append(p["no"] > .5) for p in P if keep(p)]; C["any head cover"] = C["cap"] + C["scarf"] + C["turban"]; out[name] = {k: dict(people=len(v), right=sum(v)) for k, v in sorted(C.items()) if v}; print(name, out[name])
        json.dump(out, open("data/caps_look_result.json", "w"), indent=1)
