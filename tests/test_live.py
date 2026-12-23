"""The live view must count the same riders as the count of a recorded video."""
import time

import numpy as np
import pytest

cv2 = pytest.importorskip("cv2")
pytest.importorskip("torch")

from fastapi.testclient import TestClient  # noqa: E402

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
    s = web.get("/api/live").json()
    assert s["status"] == "Finished" and s["everyone"]["rate"] is None  # two people are too few for a rate
    assert web.get(f"/rider/{s['recent'][0]['id']}.jpg").headers["content-type"] == "image/jpeg"
    assert web.get("/rider/99.jpg").status_code == web.get("/app.js").status_code == 404


def test_a_missing_camera_says_so():
    live = Live("no-such-road.mp4", Eye()).start()
    time.sleep(.3)
    assert live.state["status"] == "Stopped" and "no-such-road.mp4" in live.state["error"]
