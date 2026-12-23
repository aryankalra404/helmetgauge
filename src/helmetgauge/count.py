"""Turn pictures or a video into survey units (needs the "vision" extra)."""
from __future__ import annotations

from pathlib import Path

from PIL import Image

PICTURES = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
VIDEOS = {".mp4", ".mov", ".avi", ".mkv", ".m4v"}


def frames(paths: list[Path], every: float = 4.0):
    """Yield (name, picture). Videos give one frame every few seconds, so the same rider is rarely counted twice."""
    for p in paths:
        if p.suffix.lower() in PICTURES:
            yield p.stem, Image.open(p).convert("RGB")
        elif p.suffix.lower() in VIDEOS:
            import cv2

            v = cv2.VideoCapture(str(p))
            fps = v.get(cv2.CAP_PROP_FPS) or 25
            k, step = 0, max(1, round(fps * every))
            while v.grab():
                if k % step == 0:
                    ok, im = v.retrieve()
                    if ok:
                        yield f"{p.stem}-{k / fps:.0f}s", Image.fromarray(cv2.cvtColor(im, cv2.COLOR_BGR2RGB))
                k += 1
            v.release()


def find_files(path: Path) -> list[Path]:
    files = [path] if path.is_file() else sorted(path.rglob("*"))
    return [f for f in files if f.suffix.lower() in PICTURES | VIDEOS and not f.name.startswith(".")]


def vehicle_picture(im: Image.Image, v, size: int = 360) -> Image.Image:
    """The vehicle for the human check. The part below the riders is blurred so that number plates cannot be read."""
    x, y, w, h = v.box
    c = im.crop((int(max(0, x - .08 * w)), int(max(0, y - .12 * h)), int(min(im.width, x + 1.08 * w)), int(min(im.height, y + 1.04 * h))))
    c.thumbnail((size, size), Image.LANCZOS)
    top = int(c.height * .56)
    low = c.crop((0, top, c.width, c.height))
    small = low.resize((max(1, low.width // 14), max(1, low.height // 14)), Image.BOX)
    c.paste(small.resize(low.size, Image.BICUBIC), (0, top))
    return c


def count(files: list[Path], pictures: Path, prefix: str, every: float = 4.0, say=print, eye=None) -> list[dict]:
    from .vision import Analyser, ai_count, to_json

    eye = eye or Analyser()
    pictures.mkdir(parents=True, exist_ok=True)
    units, n = [], 0
    for name, im in frames(files, every):
        n += 1
        vs = eye(im)
        for v, j in zip(vs, to_json(vs)):
            uid = f"{prefix}-{len(units):05d}"
            vehicle_picture(im, v).save(pictures / f"{uid}.jpg", quality=82)
            units.append(dict(id=uid, frame=name, img=f"{uid}.jpg", human=None,
                              ai={r: [round(float(t), 4) for t in ai_count(v, r)] for r in ("driver", "passenger")}, seen=j))
        say(f"{n} pictures read, {len(units)} two-wheelers found")
    return units
