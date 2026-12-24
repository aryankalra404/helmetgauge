"""Photos for round 9 (caps, scarves and turbans).
usage: 77_cap_photos.py bengaluru   -> local/capr/img/, unused UVH-26-Val photos with 2+ big two-wheelers (IISc, CC BY 4.0), test only, and local/capr/val_boxes.json
       77_cap_photos.py cut         -> local/capr/val/*.jpg, val.json: every one of those two-wheelers cut out
       77_cap_photos.py jodhpur A B -> local/capr/jodhpur/*.jpg, jodhpur_A.json: two-wheelers in seconds A to B of the dry drive (IDS-JODHA, CC BY 4.0), one picture every two seconds"""
import importlib, io, json, os, sys, time, urllib.request, zlib
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from PIL import Image
M26 = importlib.import_module("26_make_crops"); OUT = "local/capr/"; OLD = "local/old/"
def cut_one(a):
    f, B = a; im = Image.open(OUT + "img/" + f).convert("RGB"); out = []
    for n, b in enumerate(B): c, box = M26.cut(im, b); q = f"{f[:-4]}_{n}.jpg"; c.save(OUT + "val/" + q, quality=92); out.append(dict(file="val/" + q, src="val", group=f, who=f"val/{f}/{n}", box=box, h=round(b[3])))
    return out
if __name__ == "__main__":
    do = sys.argv[1]; [os.makedirs(OUT + d, exist_ok=True) for d in ("img", "val", "jodhpur")]
    if do == "bengaluru":
        U = "https://huggingface.co/datasets/iisc-aim/UVH-26/resolve/main/"; paths = {p.split("/")[-1]: p for p in json.load(open(OLD + "uvh_files.json")) if p.startswith("UVH-26-Val/")}
        L = OUT + "val_boxes.json"
        if os.path.exists(L): B = json.load(open(L))
        else:
            used = set(os.listdir("local/img_more")) | set(os.listdir(OLD + "uvh")) | set(os.listdir("local/img"))
            for f in ("local/old/sel.json", "local/sel2.json", "local/sel3.json", "local/sel4.json", "local/sel5.json"):
                d = json.load(open(f)); used |= set(d) | {k for v in d.values() if isinstance(v, dict) for k in v}
            d = json.load(open(OLD + "st_val.json")); name = {i["id"]: i["file_name"].split("/")[-1] for i in d["images"]}; B = {}
            for x in d["annotations"]:
                if x["category_id"] == 8 and x["bbox"][3] >= 150: B.setdefault(name[x["image_id"]], []).append(x["bbox"])
            B = {f: b for f, b in sorted(B.items()) if len(b) >= 2 and f in paths and f not in used}; print(len(B), "photos,", sum(map(len, B.values())), "two-wheelers", flush=True); json.dump(B, open(OUT + "val_boxes.json", "w"))
        if sys.argv[2:] == ["list"]: sys.exit()
        def get(k):
            p = OUT + "img/" + k
            if os.path.exists(p): return 0
            for _ in range(4):
                try: z = urllib.request.urlopen(U + paths[k], timeout=60).read(); open(p + ".tmp", "wb").write(z); os.rename(p + ".tmp", p); return len(z)
                except Exception: pass
            return -1
        with ThreadPoolExecutor(12) as e:
            r, t0 = [], time.time()
            for z in e.map(get, B):
                r.append(z)
                if len(r) % 100 == 0: print(len(r), round(sum(x for x in r if x > 0) / 1e6), "MB", round(time.time() - t0), "s", flush=True)
        print("failed", r.count(-1))
    elif do == "cut":
        with ProcessPoolExecutor(5) as p: R = [r for x in p.map(cut_one, json.load(open(OUT + "val_boxes.json")).items(), chunksize=16) for r in x]
        json.dump(R, open(OUT + "val.json", "w")); print(len(R))
    else:
        from helmetgauge.vision import Finder
        J = importlib.import_module("21_jodhpur_clips"); I = json.load(open("local/jodhpur/clear_index.json")); n = len(I) / J.FPS; a, b = int(sys.argv[2]), min(int(sys.argv[3]), int(n)); far = J.Far(J.BASE + J.FILE["clear"] + "/content"); eye, out, t0 = Finder(), [], time.time(); print("the drive is", round(n), "seconds", flush=True)
        def get(h):
            _, off, size, ct = I[int(h * J.FPS)]; d = far.get(f"{off}-{off + size + 400}")[0]; k = 30 + int.from_bytes(d[26:28], "little") + int.from_bytes(d[28:30], "little"); d = d[k:k + size]
            return h, Image.open(io.BytesIO(zlib.decompressobj(-15).decompress(d) if ct == 8 else d)).convert("RGB")
        with ThreadPoolExecutor(24) as p:
            for k in range(a, b, 48):
                for h, im in p.map(get, range(k, min(k + 48, b), 2)):
                    z = im.width / 1920; small = im.resize((1920, round(im.height / z)), Image.BILINEAR)
                    for j, v in enumerate(eye.vehicles(small, min_height=65)):
                        c, box = M26.cut(im, [t * z for t in v.box]); f = f"jodhpur/s{h:05d}_{j}.jpg"; c.save(OUT + f, quality=92); out.append(dict(file=f, src="jodhpur", second=h, group=f"jodhpur_dry/{h // 10}", who=f, conf=round(v.conf, 2), box=box, h=round(v.box[3] * z), at=[round(t) for t in v.box]))
                json.dump(out, open(OUT + f"jodhpur_{a}.json", "w")); print(k, len(out), round(time.time() - t0), "s", flush=True)
