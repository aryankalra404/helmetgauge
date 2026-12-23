"""Watch Myanmar clips the way the app does, and save every followed two-wheeler with its judged looks.
usage: 24_watch_clips.py practice|test [PART OF]   -> local/myanmar/watched/CLIP.pkl   (parts let two runs share the work)"""
import os, pickle, sys, time, importlib
import numpy as np
from helmetgauge.track import best_looks, follow, real
from helmetgauge.vision import Analyser
C = importlib.import_module("22_myanmar_clips"); pictures = importlib.import_module("23_follow_practice").pictures

if __name__ == "__main__":
    kind, a, n = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 0, int(sys.argv[3]) if len(sys.argv) > 3 else 1
    places = C.PRACTICE if kind == "practice" else C.TEST; os.makedirs(C.D + "watched", exist_ok=True)
    todo = [c for c in sorted(os.listdir(C.D + "clips")) if c.rsplit("_", 1)[0] in places][a::n]
    A = Analyser(); say = A.describe; keep = {}
    def heads(crops): keep["heads"] = say(crops); return keep["heads"]
    heads.vehicles = lambda crops: keep.setdefault("veh", say.vehicles(crops)); A.describe = heads
    for c in todo:
        out = f"{C.D}watched/{c}.pkl"; t0 = time.time()
        if os.path.exists(out): continue
        K = [k for k in follow(pictures(c), A.find) if real(k)]; R = []
        for j in range(0, len(K), 8):
            part = [(k, best_looks(k)) for k in K[j:j + 8]]; keep.clear(); A.judge([(q.im, q.vehicle) for _, L in part for q in L]); h = v = 0
            for k, L in part:
                m = sum(len(q.vehicle.people) for q in L)
                R.append(dict(times=k.times, boxes=k.boxes, confs=k.confs, moved=k.moved, looks=[(q.t, q.quality, q.vehicle) for q in L],
                              heads={t: z[h:h + m].astype(np.float16) for t, z in keep.get("heads", {}).items()}, veh={t: z[v:v + len(L)].astype(np.float16) for t, z in keep.get("veh", {}).items()}))
                h += m; v += len(L)
        pickle.dump(R, open(out + ".part", "wb")); os.rename(out + ".part", out); print(c, len(R), "followed", round(time.time() - t0), "s", flush=True)
