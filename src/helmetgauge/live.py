"""Watch a camera or a video and count as it goes: the same finder, tracker and rider model as `count`. Nothing is kept unless somebody saves it."""
from __future__ import annotations

import io
import threading
import time
from collections import deque
from pathlib import Path

from PIL import Image

from .count import GROUP, is_dark, mark, rider_strip, vehicle_picture
from .riders import count_of, people, together
from .stats import wearing_rate
from .track import RATE, Camera, Tracker, best_looks, facts, moments, passing, real
from .vision import NO_HELMET_LINE, Vehicle

WIDE = 1280  # the picture on the page
ENOUGH = 10  # people, before a wearing rate is shown
KEEP = 6000  # two-wheelers with a picture for the human check, about 200 MB
SLOW = 3  # looks a second at a live camera. With fewer, riders pass between two looks and are missed
LOOK_AGAIN = (1, 3, 5)  # a rider in view is judged again when this many looks are in


def camera_moments(source, stop: threading.Event):
    """The newest picture from a camera, again and again. Old ones are dropped, so the view never falls behind."""
    import cv2

    v = cv2.VideoCapture(source)
    if not v.isOpened():
        raise ValueError("No camera answered with that number. 0 is the camera in this computer." if isinstance(source, int) else
                         "No video came from that link. It must be the camera's own video address, often starting with rtsp:// or ending in "
                         "/video or .m3u8. A web page such as YouTube does not work.")
    new, start, left = deque(maxlen=1), time.time(), threading.Event()

    def read():
        while not (stop.is_set() or left.is_set()):
            ok, im = v.read()
            if not ok:
                break
            new.append((time.time() - start, im))
        v.release()  # only here: closing a camera while it is being read crashes the whole app
        new.append(None)

    threading.Thread(target=read, daemon=True).start()
    last = -1.0
    try:
        while not stop.is_set():
            if not new or (new[0] is not None and new[0][0] - last < 1 / RATE):
                time.sleep(.004)
                continue
            if (q := new[0]) is None:
                break
            last = q[0]
            yield last, Image.fromarray(cv2.cvtColor(q[1], cv2.COLOR_BGR2RGB))
    finally:
        left.set()


def file_moments(path: Path):
    """Every moment of a video, never faster than it was filmed."""
    start = None
    for t, im in moments(path):
        start = time.time() - t if start is None else start
        time.sleep(max(0, start + t - time.time()))
        yield t, im


ONE = threading.Lock()  # the models look at one road at a time: a new one waits until the old one has let go


def still_there(k, p: dict) -> dict:
    """The answer to draw. Something that has not moved for two seconds is often a parked bike, so doubt it as the count does."""
    f = facts(k)
    return p | dict(ridden=passing(p["ridden"], f)) if f["still_long"] else p


class Live:
    def __init__(self, source: str, eye=None, name: str = "live", keep: bool = False):
        self.source, self.eye, self.name, self.keep = source, eye, name, keep  # keep: hold a picture of each, so the count can be saved
        self.place = ""  # where the camera stands, if it was said at the start: the map shows the count there as it grows
        self.saved, self.dark = False, [0, 0]  # dark: pictures too dark, pictures in all
        self.stop, self.lock = threading.Event(), threading.Condition()
        self.picture, self.units, self.recent, self.turn = b"", [], deque(maxlen=8), 0
        self.state = dict(status="Getting ready", error="", seconds=0.0, speed=None, missing=False)

    def start(self) -> Live:
        threading.Thread(target=self._safe, daemon=True).start()
        return self

    def _safe(self):
        try:
            with ONE:
                if not self.stop.is_set():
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
        looks = None if p.is_file() else deque(maxlen=20)  # only a live camera can run ahead of us
        self.state["status"] = "Watching"
        for t, im in pictures:
            if self.stop.is_set():
                break
            began = time.time() - t if began is None else began
            boxes = [(v.box, v.conf) for v in self.eye.find.vehicles(im, min_height=60)]
            done = T.step(t, boxes, im, C(im))
            self.dark = [self.dark[0] + is_dark(im), self.dark[1] + 1]
            seen = [k for k in T.live if k.times[-1] == t]
            self._judge([k for k in seen if k.looks and says.get(k.id, (0,))[0] < max((n for n in LOOK_AGAIN if n <= len(k.looks)), default=0)], says)
            self._count(done)
            self._show(im, [Vehicle(k.boxes[-1], k.confs[-1], still_there(k, says[k.id][1]) if k.id in says else None) for k in seen])
            if looks is not None:
                looks.append(time.time())
                if len(looks) >= 8:
                    self.state["missing"] = (len(looks) - 1) / (looks[-1] - looks[0]) < SLOW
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
            if self.keep and len(self.units) <= KEEP:
                b = io.BytesIO()
                rider_strip(Q).save(b, "JPEG", quality=82)
                self.units[-1].update(strip=b.getvalue(), time=round(k.times[-1], 1), seen={a: round(float(v), 4) for a, v in p.items()})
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
        mark(im, vehicles, 1.4, im.width * .075).save(b, "JPEG", quality=80)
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

    def save(self, project, place: str, day: str) -> dict:
        """Stop watching and put the count into the project, just as if the video had been counted there."""
        project.place(place)
        if not self.units:
            raise ValueError("Nobody has passed yet, so there is nothing to save.")
        self.stop.set()
        for _ in range(100):  # let it count the riders who are still in view
            if self.state["status"] in ("Finished", "Stopped"):
                break
            time.sleep(.1)
        units, prefix, folder = [], f"{place}-{day}-{int(time.time())}", project.dir / "pictures"
        folder.mkdir(parents=True, exist_ok=True)
        for u in [u for u in list(self.units) if "strip" in u]:
            uid = f"{prefix}-{len(units):05d}"
            (folder / f"{uid}.jpg").write_bytes(u["strip"])
            units.append(dict(id=uid, frame=f"{self.name}-{u['frame'] * int(GROUP)}s", img=f"{uid}.jpg", human=None,
                              ai={r: [round(float(t), 4) for t in u[r]] for r in ("driver", "passenger")}, seen=u["seen"], time=u["time"], riders=round(u["riders"], 3)))
        self.saved = True
        return project.add_survey(place, day, "camera", units, self.state["seconds"] / 60, self.dark[0] / max(self.dark[1], 1))

    def summary(self) -> dict:
        U, out = list(self.units), dict(self.state)
        out["two_wheelers"] = round(sum(u["ridden"] for u in U))
        out["per_hour"] = round(sum(u["ridden"] for u in U) / self.state["seconds"] * 3600) if self.state["seconds"] >= 60 else None
        for name, key in (("everyone", "ai"), ("drivers", "driver"), ("passengers", "passenger")):
            n = sum(u[key][0] for u in U)
            r = wearing_rate([u["frame"] for u in U], [u[key] for u in U]) if n >= ENOUGH else None
            out[name] = dict(people=round(n), rate=None if r is None else r.rate, low=None if r is None else r.low, high=None if r is None else r.high)
        out["place"], out["without"] = self.place, round(sum(u["ai"][1] for u in U))
        out["dark"] = self.dark[0] >= .3 * max(self.dark[1], 1) and self.dark[1] >= 8
        out["can_save"] = self.keep and not self.saved
        out["recent"] = [{a: b for a, b in r.items() if a != "picture"} for r in list(self.recent)]
        return out


def make_app(now, save=None):
    """now: a Live, or a function that gives the present one (or None). save(place, day) puts the count into a project."""
    from fastapi import FastAPI, HTTPException
    from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse

    web = Path(__file__).with_name("web")
    app = FastAPI(title="HelmetGauge live", docs_url=None, redoc_url=None)

    def live() -> Live:
        q = now if isinstance(now, Live) else now()
        if q is None:
            raise HTTPException(404, "Nothing is being watched")
        return q

    @app.exception_handler(ValueError)
    async def bad(_, e):
        return JSONResponse(dict(detail=str(e)), 400)

    @app.get("/view")
    def view():
        return StreamingResponse(live().frames(), media_type="multipart/x-mixed-replace; boundary=frame")

    @app.get("/last.jpg")
    def last():
        return Response(live().picture, media_type="image/jpeg", headers={"Cache-Control": "no-store"})

    @app.get("/api/live")
    def state():
        return live().summary()

    if save:
        @app.post("/save")
        def keep(q: dict):
            return save(live(), str(q.get("place", "")), str(q.get("day", "")))

    @app.get("/rider/{n}.jpg")
    def rider(n: int):
        r = next((r for r in list(live().recent) if r["id"] == n), None)
        if r is None:
            raise HTTPException(404, "Not found")
        return Response(r["picture"], media_type="image/jpeg")

    @app.get("/")
    def page():
        return FileResponse(web / "live.html", headers={"Cache-Control": "no-cache"})

    @app.get("/{name}")
    def part(name: str):
        if name != "style.css":
            raise HTTPException(404, "Not found")
        return FileResponse(web / name)

    return app
