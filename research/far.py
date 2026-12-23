"""Read parts of a big file on the web without downloading all of it."""
import io, os, time, urllib.request, zlib

class Far(io.RawIOBase):
    """A file on the web, read in pieces."""
    def __init__(s, u, n=0): s.u, s.p, s.c = u, 0, (0, b""); s.n = n or int(s.get("0-0")[1].split("/")[1])
    def get(s, r):
        for k in range(4):
            try:
                q = urllib.request.urlopen(urllib.request.Request(s.u, headers={"Range": "bytes=" + r, "User-Agent": "dataset-reader/1.0"}), timeout=180); return q.read(), q.headers["Content-Range"]
            except Exception as e:
                if k == 3: raise
                wait = str(getattr(e, "headers", None) and e.headers.get("Retry-After") or "")  # do what the server asks
                time.sleep(min(int(wait), 900) + 1 if wait.isdigit() else 60 if getattr(e, "code", 0) == 429 else 3 * (k + 1))
    def seekable(s): return True
    def readable(s): return True
    def tell(s): return s.p
    def seek(s, o, w=0): s.p = [0, s.p, s.n][w] + o; return s.p
    def read(s, k=-1):
        k = s.n - s.p if k < 0 else k; a, b = s.c
        if not (a <= s.p and s.p + k <= a + len(b)): a = s.p; b = s.get(f"{a}-{min(s.n, a + max(k, 1 << 16)) - 1}")[0]; s.c = (a, b)
        o = b[s.p - a:s.p - a + k]; s.p += len(o); return o
    def readinto(s, b): d = s.read(len(b)); b[:len(d)] = d; return len(d)

def member(far, off, size, ct):
    """One file out of a zip on the web, from its place in the zip's own list."""
    d = far.get(f"{off}-{off + size + 600}")[0]
    h = 30 + int.from_bytes(d[26:28], "little") + int.from_bytes(d[28:30], "little"); d = d[h:h + size]
    if len(d) != size: raise OSError("a part is missing")
    return zlib.decompressobj(-15).decompress(d) if ct == 8 else d

def keep(path, data):
    """Write a file so that a stopped run never leaves half of one."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".part", "wb") as f: f.write(data)
    os.rename(path + ".part", path)
