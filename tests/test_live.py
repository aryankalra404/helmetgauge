"""The live view must count the same riders as the count of a recorded video."""
import time

import numpy as np
import pytest

cv2 = pytest.importorskip("cv2")
pytest.importorskip("torch")

from fastapi.testclient import TestClient  # noqa: E402
from PIL import Image  # noqa: E402

from helmetgauge.count import count  # noqa: E402
from helmetgauge.live import Live, make_app  # noqa: E402
from helmetgauge.vision import Vehicle  # noqa: E402


class Eye:
    """Sees grey blocks as two-wheelers. The bright ones have no helmet."""

    class find:
        @staticmethod
        def vehicles(im, min_height=60):
            a = np.asarray(im.convert("L"))
            n, _, s, _ = cv2.connectedComponentsWithStats((a > 60).astype("uint8"))
            return [Vehicle(tuple(float(t) for t in q[:4]), .9) for q in s[1:n] if q[3] >= min_height]

    class riders:
        fit = np.tile([1.0, 0.0, 0.0], (7, 1))

        def __call__(self, looks):
            z = []
            for im, (x, y, w, h) in looks:
                bright = np.asarray(im.convert("L"))[int(y + h / 2), int(x + w / 2)] > 160
                z.append([4, -4, -4, 4 if bright else -4, 0, 4, -4])
            return np.array(z, float).reshape(-1, 7)

    def __init__(self):
        self.riders = Eye.riders()


@pytest.fixture
def video(tmp_path):
    p = tmp_path / "road.mp4"
    v = cv2.VideoWriter(str(p), cv2.VideoWriter_fourcc(*"mp4v"), 10, (800, 450))
    for k in range(40):  # two riders pass, one after the other
        im = np.zeros((450, 800, 3), "uint8")
        for start, colour in ((0, 110), (18, 220)):
            x = (k - start) * 45
            if 0 <= x < 700:
                im[150:350, x:x + 100] = colour
        v.write(im)
    v.release()
    return p


def test_live_and_recorded_counts_agree(video, tmp_path):
    live = Live(str(video), Eye())
    live.run()
    file = count([video], tmp_path / "pictures", "a", say=lambda m: None, eye=Eye())
    assert len(live.units) == len(file.units) == 2
    for a, b in zip(live.units, file.units):
        assert a["driver"] == pytest.approx(b["ai"]["driver"], abs=1e-3)
    assert [r["driver"] for r in live.recent] == ["no helmet", "helmet"]
    web = TestClient(make_app(live))
    assert web.get("/last.jpg").content[:2] == b"\xff\xd8"  # a finished video keeps its last picture
    s = web.get("/api/live").json()
    assert s["status"] == "Finished" and s["everyone"]["rate"] is None  # two people are too few for a rate
    assert web.get(f"/rider/{s['recent'][0]['id']}.jpg").headers["content-type"] == "image/jpeg"
    assert web.get("/rider/99.jpg").status_code == web.get("/app.js").status_code == 404


def test_a_missing_camera_says_so():
    live = Live("no-such-road.mp4", Eye()).start()
    time.sleep(.3)
    assert live.state["status"] == "Stopped" and "no-such-road.mp4" in live.state["error"]


def test_a_watched_road_can_be_saved_and_checked(video, tmp_path):
    from helmetgauge.project import Project

    j = Project(tmp_path / "town")
    p = j.add_place("Market", 500)
    live = Live(str(video), Eye(), name="road", keep=True)
    live.place = p["id"]
    live.run()
    now = live.summary()  # the map draws a dot at this place for each rider without a helmet
    assert now["place"] == p["id"] and now["without"] == 1
    web = TestClient(make_app(live, lambda q, place, day: q.save(j, place, day)))
    assert web.get("/api/live").json()["can_save"]
    s = web.post("/save", json=dict(place=p["id"], day="2026-12-23")).json()
    file = count([video], tmp_path / "pictures", "a", say=lambda m: None, eye=Eye())
    assert [u["ai"] for u in s["units"]] == [u["ai"] for u in file.units]
    assert [u["frame"] for u in s["units"]] == [u["frame"] for u in file.units]
    assert all((j.dir / "pictures" / u["img"]).is_file() for u in s["units"])
    assert j.next_unit(j.survey(s["id"])) and not web.get("/api/live").json()["can_save"]


def test_the_app_only_watches_videos_and_cameras(tmp_path):
    from helmetgauge.project import Project
    from helmetgauge.server import make_app as whole_app

    web = TestClient(whole_app(Project(tmp_path)))
    assert web.get("/live/").status_code == 200 and web.get("/live/api/live").status_code == 404
    assert web.get("/api/state").json()["live"] is False
    assert web.post("/api/watch", data=dict(source="0", place="no-such-place")).status_code == 404
    for source in ("", "/etc/passwd", "file:///etc/passwd"):
        assert web.post("/api/watch", data=dict(source=source)).status_code == 400


def test_a_camera_the_computer_cannot_keep_up_with_says_so(monkeypatch):
    import helmetgauge.live as L

    class Eye:
        class find:
            wait = .5
            @classmethod
            def vehicles(cls, im, min_height):
                time.sleep(cls.wait)
                return []

    def pictures(source, stop):
        for i in range(9):
            yield i / 8, Image.new("RGB", (320, 180), (i * 9, 90, 90))

    monkeypatch.setattr(L, "camera_moments", pictures)
    for wait, missing in ((.4, True), (0, False)):
        Eye.find.wait = wait
        live = L.Live("rtsp://camera", Eye())
        live.run()
        assert live.state["missing"] is missing


def test_switching_cameras_never_closes_one_that_is_being_read(monkeypatch):
    import helmetgauge.live as L

    clash = []

    class Slow:
        reading = False
        def __init__(self, source): pass
        def isOpened(self): return True
        def read(self):
            self.reading = True
            time.sleep(.05)
            self.reading = False
            return True, np.zeros((90, 160, 3), np.uint8)
        def release(self): clash.append(self.reading)

    monkeypatch.setattr(cv2, "VideoCapture", Slow)
    for _ in range(6):
        live = L.Live("rtsp://camera", Eye()).start()
        time.sleep(.13)
        live.stop.set()
    time.sleep(.5)
    assert clash and not any(clash)
