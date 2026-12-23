"""Watch a camera or a video and count as it goes: the same finder, tracker and rider model as `count`. Nothing is saved."""
from __future__ import annotations

import io
import threading
import time
from collections import deque
from pathlib import Path

from PIL import Image

from .count import GROUP, mark, vehicle_picture
from .riders import count_of, people, together
from .stats import wearing_rate
from .track import RATE, Camera, Tracker, best_looks, facts, moments, passing, real
from .vision import NO_HELMET_LINE, Vehicle

WIDE = 1280  # the picture on the page
ENOUGH = 10  # people, before a wearing rate is shown
LOOK_AGAIN = (1, 3, 5)  # a rider in view is judged again when this many looks are in


def camera_moments(source, stop: threading.Event):
    """The newest picture from a camera, again and again. Old ones are dropped, so the view never falls behind."""
    import cv2

    v = cv2.VideoCapture(source)
    if not v.isOpened():
        raise ValueError(f"Could not open the camera {source!r}")
    new, start = deque(maxlen=1), time.time()

    def read():
        while not stop.is_set():
            ok, im = v.read()
            if not ok:
                break
            new.append((time.time() - start, im))
        new.append(None)

    threading.Thread(target=read, daemon=True).start()
    last = -1.0
    while not stop.is_set():
        if not new or (new[0] is not None and new[0][0] - last < 1 / RATE):
            time.sleep(.004)
            continue
        if (q := new[0]) is None:
            break
        last = q[0]
        yield last, Image.fromarray(cv2.cvtColor(q[1], cv2.COLOR_BGR2RGB))
    v.release()


def file_moments(path: Path):
    """Every moment of a video, never faster than it was filmed."""
    start = None
    for t, im in moments(path):
        start = time.time() - t if start is None else start
        time.sleep(max(0, start + t - time.time()))
        yield t, im


class Live:
    def __init__(self, source: str, eye=None):
        self.source, self.eye = source, eye
        self.stop, self.lock = threading.Event(), threading.Condition()
        self.picture, self.units, self.recent, self.turn = b"", [], deque(maxlen=8), 0
        self.state = dict(status="Getting ready", error="", seconds=0.0, speed=None)

    def start(self) -> Live:
        threading.Thread(target=self._safe, daemon=True).start()
        return self

    def _safe(self):
        try:
            self.run()
        except Exception as e:  # shown on the page; a broken camera must not look like an empty road
            self.state.update(status="Stopped", error=str(e) or type(e).__name__)

    def run(self):
        if self.eye is None:
            from .vision import Analyser

            self.eye = Analyser()
        p = Path(self.source)
        if p.is_file():
            pictures = file_moments(p)
        elif self.source.isdigit() or "://" in self.source:
            pictures = camera_moments(int(self.source) if self.source.isdigit() else self.source, self.stop)
        else:
            raise ValueError(f"No video or camera called {self.source}")
        T, C, says, began = Tracker(), Camera(), {}, None
        self.state["status"] = "Watching"
        for t, im in pictures:
            if self.stop.is_set():
                break
            began = time.time() - t if began is None else began
            boxes = [(v.box, v.conf) for v in self.eye.find.vehicles(im, min_height=60)]
            done = T.step(t, boxes, im, C(im))
            seen = [k for k in T.live if k.times[-1] == t]
            self._judge([k for k in seen if k.looks and says.get(k.id, (0,))[0] < max((n for n in LOOK_AGAIN if n <= len(k.looks)), default=0)], says)
            self._count(done)
            self._show(im, [Vehicle(k.boxes[-1], k.confs[-1], says[k.id][1] if k.id in says else None) for k in seen])
            self.state.update(seconds=round(t, 1), speed=round((t + .125) / max(time.time() - began, .125), 2))
        self._count(T.end())
        self.state["status"] = "Finished"

    def _says(self, tracks):
        L = [best_looks(k) for k in tracks]
        z, at = self.eye.riders([(q.im, q.vehicle.box) for Q in L for q in Q]), 0
        for k, Q in zip(tracks, L):
            yield k, Q, together(z[at:at + len(Q)], self.eye.riders.fit)
            at += len(Q)

    def _judge(self, tracks, says):
        """A first answer for riders still in view, for the picture only."""
        if tracks:
            for k, _, p in self._says(tracks):
                says[k.id] = len(k.looks), p

    def _count(self, done):
        """Riders who have left are counted once, exactly as in a recorded video."""
        done = [k for k in done if real(k)]
        if not done:
            return
        for k, Q, p in self._says(done):
            p["ridden"] = passing(p["ridden"], facts(k))
            self.units.append(dict(frame=int(k.times[-1] // GROUP), ai=count_of(p), driver=count_of(p, "driver"), passenger=count_of(p, "passenger"), ridden=p["ridden"], riders=people(p)))
            if p["ridden"] >= .5:
                word = lambda a: "can't tell" if p["read_" + a] < .5 else "no helmet" if p["no_" + a] > NO_HELMET_LINE else "helmet"
                b, q = io.BytesIO(), max(Q, key=lambda q: q.quality)
                vehicle_picture(q.im, q.vehicle, 260).save(b, "JPEG", quality=80)
                self.turn += 1
                self.recent.appendleft(dict(id=self.turn, picture=b.getvalue(), driver=word("driver"), passenger=word("behind") if p["two"] >= .5 else None))

    def _show(self, im, vehicles):
        k, b = min(1, WIDE / im.width), io.BytesIO()
        if k < 1:
            im = im.resize((WIDE, round(im.height * k)), Image.BILINEAR)
            vehicles = [Vehicle(tuple(t * k for t in v.box), v.conf, v.says) for v in vehicles]
        mark(im, vehicles, 1.5).save(b, "JPEG", quality=80)
        with self.lock:
            self.picture = b.getvalue()
            self.lock.notify_all()

    def frames(self):
        last = None
        while not self.stop.is_set():
            with self.lock:
                self.lock.wait_for(lambda: self.picture is not last, timeout=1)
                now = self.picture
            if now and now is not last:
                last = now
                yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + now + b"\r\n"

    def summary(self) -> dict:
        U, out = list(self.units), dict(self.state)
        out["two_wheelers"] = round(sum(u["ridden"] for u in U))
        out["per_hour"] = round(sum(u["ridden"] for u in U) / self.state["seconds"] * 3600) if self.state["seconds"] >= 60 else None
        for name, key in (("everyone", "ai"), ("drivers", "driver"), ("passengers", "passenger")):
            n = sum(u[key][0] for u in U)
            r = wearing_rate([u["frame"] for u in U], [u[key] for u in U]) if n >= ENOUGH else None
            out[name] = dict(people=round(n), rate=None if r is None else r.rate, low=None if r is None else r.low, high=None if r is None else r.high)
        out["recent"] = [{a: b for a, b in r.items() if a != "picture"} for r in list(self.recent)]
        return out


def make_app(live: Live):
    from fastapi import FastAPI, HTTPException
    from fastapi.responses import FileResponse, Response, StreamingResponse

    web = Path(__file__).with_name("web")
    app = FastAPI(title="HelmetGauge live", docs_url=None, redoc_url=None)

    @app.get("/view")
    def view():
        return StreamingResponse(live.frames(), media_type="multipart/x-mixed-replace; boundary=frame")

    @app.get("/api/live")
    def state():
        return live.summary()

    @app.get("/rider/{n}.jpg")
    def rider(n: int):
        r = next((r for r in list(live.recent) if r["id"] == n), None)
        if r is None:
            raise HTTPException(404, "Not found")
        return Response(r["picture"], media_type="image/jpeg")

    @app.get("/")
    def page():
        return FileResponse(web / "live.html", headers={"Cache-Control": "no-cache"})

    @app.get("/{name}")
    def part(name: str):
        if name not in ("style.css", "overpass.woff2"):
            raise HTTPException(404, "Not found")
        return FileResponse(web / name)

    return app
