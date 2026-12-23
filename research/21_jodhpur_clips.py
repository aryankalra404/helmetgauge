"""Short clips from IDS-JODHA (Jodhpur, filmed from a car, CC BY 4.0, zenodo.org/records/17258045), without downloading all 176 GB.
Clips are 15 seconds, at random places in the drive, 8.3 pictures a second, made 1920 wide. A clip is for practice or for the test, never both.
usage: 21_jodhpur_clips.py KIND FIRST LAST [WORKERS]   KIND: clear or rain   -> local/jodhpur/KIND_NN/*.jpg"""
import io, json, os, random, re, sys, time, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
from PIL import Image

class Far(io.RawIOBase):
    """A file on the web, read in pieces."""
    def __init__(s, u): s.u, s.p, s.c = u, 0, (0, b""); s.n = int(s.get("0-0")[1].split("/")[1])
    def get(s, r):
        for k in range(4):
            try:
                q = urllib.request.urlopen(urllib.request.Request(s.u, headers={"Range": "bytes=" + r, "User-Agent": "dataset-reader/1.0"}), timeout=60); return q.read(), q.headers["Content-Range"]
            except Exception:
                if k == 3: raise
                time.sleep(3 * (k + 1))
    def seekable(s): return True
    def readable(s): return True
    def tell(s): return s.p
    def seek(s, o, w=0): s.p = [0, s.p, s.n][w] + o; return s.p
    def read(s, k=-1):
        k = s.n - s.p if k < 0 else k; a, b = s.c
        if not (a <= s.p and s.p + k <= a + len(b)): a = s.p; b = s.get(f"{a}-{min(s.n, a + max(k, 1 << 16)) - 1}")[0]; s.c = (a, b)
        o = b[s.p - a:s.p - a + k]; s.p += len(o); return o
    def readinto(s, b): d = s.read(len(b)); b[:len(d)] = d; return len(d)

BASE = "https://zenodo.org/api/records/17258045/files/"; FILE = dict(clear="Multi-Modal%20Dataset.zip", rain="Monocular%20Rain%20Data.zip")
FPS, STEP, SECONDS = 25, 3, 15

def clips(n, kind, count):
    """Random starts, never overlapping. The order is fixed, so clip numbers always mean the same clip."""
    r, L, out = random.Random("jodhpur " + kind), SECONDS * FPS, []
    slots = list(range(0, n - L, L + 5 * FPS)); r.shuffle(slots); return sorted(slots[:0]) + slots[:count]

if __name__ == "__main__":
    kind, a, b, W = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 6
    url = BASE + FILE[kind] + "/content"; os.makedirs("local/jodhpur", exist_ok=True); idx = f"local/jodhpur/{kind}_index.json"
    if not os.path.exists(idx):
        z = zipfile.ZipFile(Far(url)); I = [(int(re.findall(r"(\d+)\.jpg$", i.filename)[0]), i.header_offset, i.compress_size, i.compress_type) for i in z.infolist() if "/video_frames/" in i.filename and i.filename.endswith(".jpg")]
        json.dump(sorted(I), open(idx, "w"))
    I = json.load(open(idx)); S = clips(len(I), kind, b); t0, got = time.time(), [0]
    far = Far(url)
    def one(job):
        c, k = job; out = f"local/jodhpur/{kind}_{c:02d}/{k:03d}.jpg"
        if os.path.exists(out): return
        n, off, size, ct = I[S[c] + k * STEP]; d = far.get(f"{off}-{off + size + 400}")[0]
        h = 30 + int.from_bytes(d[26:28], "little") + int.from_bytes(d[28:30], "little"); d = d[h:h + size]
        if ct == 8: import zlib; d = zlib.decompressobj(-15).decompress(d)
        im = Image.open(io.BytesIO(d)); im.draft("RGB", (1920, 1080)); im = im.convert("RGB"); im = im if im.width == 1920 else im.resize((1920, round(im.height * 1920 / im.width)), Image.LANCZOS)
        os.makedirs(os.path.dirname(out), exist_ok=True); im.save(out + ".part", "JPEG", quality=92); os.rename(out + ".part", out); got[0] += size
    jobs = [(c, k) for c in range(a, b) for k in range(SECONDS * FPS // STEP)]
    with ThreadPoolExecutor(W) as p: list(p.map(one, jobs))
    print(kind, a, b, len(I), "frames in all;", len(jobs), "pictures", round(got[0] / 1e6), "MB in", round(time.time() - t0), "s")
