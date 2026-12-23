"""Riders in real rain: the whole rain drive of IDS-JODHA (Jodhpur, 4K, filmed from a car, CC BY 4.0), one picture a second, read piece by piece from the web.
Keeps a sharp cut-out of every two-wheeler that is big enough. The drive is split in time: first 45% may be used for training, last 45% only for the test, the part between is left out.
usage: 59_rain_riders.py FIRST_SECOND LAST_SECOND   -> local/crops/rain/, local/rain_rows_FIRST.json"""
import importlib, io, json, os, sys, time, zlib
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
J = importlib.import_module("21_jodhpur_clips"); M26 = importlib.import_module("26_make_crops")
if __name__ == "__main__":
    from helmetgauge.vision import Analyser
    I = json.load(open("local/jodhpur/rain_index.json")); a, b = int(sys.argv[1]), min(int(sys.argv[2]), len(I) // J.FPS); far = J.Far(J.BASE + J.FILE["rain"] + "/content"); os.makedirs("local/crops/rain", exist_ok=True); eye, out, t0 = Analyser().find, [], time.time()
    def get(s):
        n, off, size, ct = I[s * J.FPS]; d = far.get(f"{off}-{off + size + 400}")[0]; h = 30 + int.from_bytes(d[26:28], "little") + int.from_bytes(d[28:30], "little"); d = d[h:h + size]
        return s, Image.open(io.BytesIO(zlib.decompressobj(-15).decompress(d) if ct == 8 else d)).convert("RGB")
    with ThreadPoolExecutor(8) as p:
        for k in range(a, b, 24):
            for s, im in p.map(get, range(k, min(k + 24, b))):
                z = im.width / 1920; small = im.resize((1920, round(im.height / z)), Image.BILINEAR)
                for j, v in enumerate(eye.vehicles(small, min_height=65)):
                    c, box = M26.cut(im, [t * z for t in v.box]); f = f"{s:05d}_{j}.jpg"; c.save("local/crops/rain/" + f, quality=92); out.append(dict(file=f, src="rain", second=s, conf=round(v.conf, 2), box=box, h=round(v.box[3] * z), at=[round(t) for t in v.box]))
            json.dump(out, open(f"local/rain_rows_{a}.json", "w")); print(k, len(out), round(time.time() - t0), "s", flush=True)
