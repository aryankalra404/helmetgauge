"""Clips from the HELMET dataset (Myanmar 2016, fixed cameras, 10 pictures a second for 10 seconds, every motorbike followed and labelled
by the people who made it; Lin, Deng, Albers, Siebert 2020; CC BY 4.0; osf.io/4pwj8). Reads only the clips asked for.
Towns are kept apart: Mandalay and Nyaung-U are for practice and training. The other five towns (8 places) are only for the final test.
usage: 22_myanmar_clips.py practice|test CLIPS_FOR_EACH_PLACE [WORKERS] [SKIP]   -> local/myanmar/clips/NAME/N.jpg"""
import csv, json, os, random, re, sys, time, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
from far import Far, keep, member

D = "local/myanmar/"; PRACTICE = ("Mandalay_1", "Mandalay_2", "NyaungU_rural", "NyaungU_urban")
TEST = ("Bago_highway", "Bago_rural", "Bago_urban", "Naypyitaw_1", "Naypyitaw_2", "Pakokku_urban", "Pathein_rural", "Yangon_II")

def clips(place, n, skip=0):
    """The same random order every time."""
    L = sorted((r["video_id"] for r in csv.DictReader(open(D + "data_split.csv")) if re.sub(r"_\d+$", "", r["video_id"]) == place), key=lambda s: int(s.split("_")[-1]))
    random.Random("helmetgauge " + place).shuffle(L); return L[skip:skip + n]

class Block:
    def __init__(s, at, data): s.at, s.data = at, data
    def get(s, r): a, b = map(int, r.split("-")); return s.data[a - s.at:b + 1 - s.at], ""

if __name__ == "__main__":
    kind, n, W, skip = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 2, int(sys.argv[4]) if len(sys.argv) > 4 else 0
    F, I = json.load(open(D + "files.json")), json.load(open(D + "index.json")); t0 = time.time()
    where = {}
    for part, L in I.items():
        for m in L: where.setdefault(m[0].split("/")[1], (part, []))[1].append(m)
    jobs = [c for p in (PRACTICE if kind == "practice" else TEST) for c in clips(p, n, skip)]
    def one(c):
        """The pictures of a clip lie side by side in the zip, so one request brings them all."""
        out = D + "clips/" + c + "/"; part, L = where[c]
        if os.path.isdir(out) and len([f for f in os.listdir(out) if f.endswith(".jpg")]) == len(L): return
        a, b = min(m[1] for m in L), max(m[1] + m[2] for m in L) + 1000; d = Block(a, Far(F[part]["url"], F[part]["size"]).get(f"{a}-{b}")[0])
        for f, off, size, ct, _ in L: keep(out + os.path.basename(f).zfill(7), member(d, off, size, ct))
        print(c, round(time.time() - t0), "s", flush=True)
    with ThreadPoolExecutor(W) as p: list(p.map(one, jobs))
    print(kind, len(jobs), "clips;", round(time.time() - t0), "s")
