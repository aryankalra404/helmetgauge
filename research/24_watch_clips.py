"""Watch Myanmar clips the way the app does, and save every followed two-wheeler with what the model said about each look.
usage: 24_watch_clips.py practice|test [PART OF]   -> local/myanmar/watched/CLIP.pkl   (parts let two runs share the work)"""
import os, pickle, sys, time, importlib
from helmetgauge.track import best_looks, facts, follow, real
from helmetgauge.vision import Analyser
C = importlib.import_module("22_myanmar_clips"); pictures = importlib.import_module("23_follow_practice").pictures

if __name__ == "__main__":
    kind, a, n = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 0, int(sys.argv[3]) if len(sys.argv) > 3 else 1
    places = C.PRACTICE if kind == "practice" else C.TEST; W = C.D + os.environ.get("WATCHED", "watched"); os.makedirs(W, exist_ok=True); only = os.environ.get("ONLY", ""); seen = {f[:-4] for f in os.listdir(C.D + os.environ["NOT_IN"])} if "NOT_IN" in os.environ else ()
    todo = [c for c in sorted(os.listdir(C.D + "clips")) if c.rsplit("_", 1)[0] in places and c.startswith(only) and c not in seen][a::n]; A = Analyser()
    for c in todo:
        out = f"{W}/{c}.pkl"; t0 = time.time()
        if os.path.exists(out): continue
        K = [k for k in follow(pictures(c), A.find) if real(k)]; L = [best_looks(k) for k in K]; z = A.riders([(q.im, q.vehicle.box) for Q in L for q in Q]); R, at = [], 0
        for k, Q in zip(K, L): R.append(dict(times=k.times, boxes=k.boxes, confs=k.confs, moved=k.moved, facts=facts(k), looks=[(q.t, q.quality) for q in Q], z=z[at:at + len(Q)])); at += len(Q)
        pickle.dump(R, open(out + ".part", "wb")); os.rename(out + ".part", out); print(c, len(R), "followed", round(time.time() - t0, 1), "s", flush=True)
