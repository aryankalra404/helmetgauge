"""Night, dusk and rain photos to teach the two-wheeler finder (ThirdEye Labs, Indian Road Dataset, CC BY 4.0).
Their boxes were made by a machine, so only photos where rider and bike boxes fit together are used, and only for learning. No drive that is in their benchmark is used.
Reads single photos out of the big files on the web, so 210 GB need not be downloaded.
usage: 61_night_finder_photos.py HOW_MANY [ROUNDS]   -> local/thirdeye/night/*.jpg, local/thirdeye/night.json
With ROUNDS (second batch, 24 Dec) it takes up to that many photos from every drive, well apart, and smaller riders too -> local/thirdeye/night_more.json"""
import collections, json, os, random, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from huggingface_hub import get_token
URL = "https://huggingface.co/datasets/thirdeyelabs/indian-road-dataset/resolve/main/data/train-{:05d}-of-00646.tar"; MB = 1 << 20
SIZE = {int(re.search(r"train-(\d+)", p).group(1)): s for p, s in json.load(open("local/thirdeye/full/files.json")) if p.startswith("data/")} if os.path.exists("local/thirdeye/full/files.json") else {}
FIRST = {int(k): v for k, v in json.load(open("local/pass/te_first.json")).items()} if os.path.exists("local/pass/te_first.json") else {}
AT = json.load(open("local/thirdeye/full/at.json")) if os.path.exists("local/thirdeye/full/at.json") else {}  # how many photos come before each drive
NAME = re.compile(rb"([0-9a-f-]{36})_(\d{4})\.jpg\0"); link = {}
if os.path.exists("local/finder/links.json"): link = {int(k): (v, time.time() + 1500) for k, v in json.load(open("local/finder/links.json")).items()}  # signed links made elsewhere, so this computer needs no login

def together(r, m):
    """Height of rider and bike together, when they plainly belong together. By eye, boxes like these are right; a lone rider box is often on nothing."""
    x = min(r[2], m[2]) - max(r[0], m[0]); y = min(r[3], m[3]) - max(r[1], m[1])
    return max(r[3], m[3]) - min(r[1], m[1]) if x > .6 * min(r[2] - r[0], m[2] - m[0]) and y > .1 * (r[3] - r[1]) and r[1] < m[1] else 0

def part(n, a, b):
    for k in range(4):
        try:
            if n not in link or time.time() - link[n][1] > 1500:  # the page sends us on to a signed address that works for a while
                q = urllib.request.Request(URL.format(n), headers={"Range": "bytes=0-0", "Authorization": "Bearer " + get_token()}); link[n] = urllib.request.urlopen(q, timeout=40).geturl(), time.time()
            return urllib.request.urlopen(urllib.request.Request(link[n][0], headers={"Range": f"bytes={a}-{b}"}), timeout=60).read()
        except Exception:
            link.pop(n, None); time.sleep(1 + k)
    raise OSError("no answer")

def photo(clip, frame):
    """Photos are in order of drive and frame, about 1,000 in each big file. Start where it should be, then move by how far off the first look was."""
    i = AT[clip] + frame; n = max(k for k, v in FIRST.items() if v <= clip); n += AT.get(FIRST.get(n), 0) + 1000 <= i and n + 1 in SIZE; k = i - 1000 * n
    for n, k in ((n, k), (n - 1, k + 1000), (n + 1, k - 1000)):
        if n not in SIZE or not -40 <= k < 1040: continue
        each, a = SIZE[n] / 1000, None; a = k * each - .3 * MB
        for _ in range(7):
            a = int(min(max(a, 0), SIZE[n] - 1024)) // 512 * 512; d = part(n, a, min(a + int(.7 * MB), SIZE[n]) - 1)
            H = [(m.start(), m[1].decode(), int(m[2])) for m in NAME.finditer(d) if m.start() % 512 == 0 and d[m.start() + 257:m.start() + 262] == b"ustar"]
            if not H: break
            for p, c, f in H:
                if (c, f) == (clip, frame):
                    size = int(d[p + 124:p + 135], 8); e = d[p + 512:p + 512 + size]
                    return e if len(e) == size else part(n, a + p + 512, a + p + 511 + size)
            p, c, f = H[len(H) // 2]; a = a + p + (i - AT[c] - f) * each - .3 * MB
    return None

if __name__ == "__main__":
    many = int(sys.argv[1]); more = int(sys.argv[2]) if len(sys.argv) > 2 else 0; LIST = "local/thirdeye/night_more.json" if more else "local/thirdeye/night.json"; os.makedirs("local/thirdeye/night", exist_ok=True); G = {}
    for name, when, sky, L in json.load(open("local/thirdeye/picked.json")):
        if when not in ("night", "dusk") and sky != "rainy": continue
        if any(c >= .6 and together(b, m) >= (90 if more else 120) for k, c, b in L if k == "rider" for q, e, m in L if q == "motorcycle" and e >= .5): G.setdefault(name.split("/")[0], []).append((name, when, sky, L))
    r = random.Random(5); C = sorted(G); r.shuffle(C); J = []
    for c in C: r.shuffle(G[c])
    if more:
        for c in C:
            keep = []
            for q in G[c]:
                if len(keep) < more and all(abs(int(q[0][-8:-4]) - int(o[0][-8:-4])) >= 5 for o in keep): keep.append(q)
            G[c] = keep
        J = [G[c][k] for k in range(more) for c in C if len(G[c]) > k]
    else:
      for k in range(3): J += [G[c][k] for c in C if len(G[c]) > 12 * k]  # a second and third photo only from long drives
    J = J[:many]; print(len(C), "drives,", len(J), "photos wanted", collections.Counter((j[1], j[2] == "rainy") for j in J), flush=True); out, t0 = [], time.time()
    def one(j):
        c, f = j[0].split("/"); f = int(f.split(".")[0]); p = f"local/thirdeye/night/{c}_{f:04d}.jpg"
        try:
            if not os.path.exists(p):
                d = photo(c, f)
                if not d or d[:2] != b"\xff\xd8": return None
                open(p, "wb").write(d)
            return dict(file=os.path.basename(p), group=c, when=j[1], sky=j[2], boxes=j[3])
        except Exception as e: return None
    with ThreadPoolExecutor(16) as p:
        for k, q in enumerate(p.map(one, J)):
            if q: out.append(q)
            if k % 50 == 49: print(k + 1, len(out), round(time.time() - t0), "s", flush=True); json.dump(out, open(LIST, "w"))
    json.dump(out, open(LIST, "w")); print("done", len(out))
