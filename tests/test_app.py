import json

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from helmetgauge.count import find_files, mark, vehicle_picture
from helmetgauge.project import Project, label_counts
from helmetgauge.server import make_app
from helmetgauge.vision import Person, Vehicle, ai_count, order_people

CSV = "place,minute,driver_helmet,driver_none,passenger_helmet,passenger_none\n"


def camera_units(n=120, rate=.7, seed=0):
    rng, out = np.random.default_rng(seed), []
    for i in range(n):
        no = float(rng.random() > rate)
        out.append(dict(id=f"u{i}", frame=f"f{i // 3}", img=f"u{i}.jpg", human=None, truth="N" if no else "H",
                        ai=dict(driver=[1, .8 if no else .15], passenger=[0, 0])))
    return out


@pytest.fixture
def project(tmp_path):
    p = Project(tmp_path / "town")
    for name, flow, rate in (("Market", 1200, .5), ("Temple", 600, .8), ("School", 400, .9)):
        q = p.add_place(name, flow)
        p.add_survey(q["id"], "2026-01-05", "camera", camera_units(rate=rate, seed=flow))
    return p


def test_labels_count_drivers_and_passengers():
    assert label_counts("HNU", "all") == (2, 1)
    assert label_counts("HNU", "driver") == (1, 0)
    assert label_counts("HNU", "passenger") == (1, 1)
    assert label_counts("-", "all") == (0, 0)


def test_checking_moves_the_rate_to_the_truth_and_is_saved(project):
    s = project.d["surveys"][0]
    before = project.rate(s)
    assert before.method == "computer only"
    for _ in range(60):
        u = project.next_unit(s)
        project.check(s["id"], u["id"], u["truth"])
    after, truth = project.rate(s), np.mean([u["truth"] == "H" for u in s["units"]])
    assert after.method == "checked" and after.low <= truth <= after.high
    assert Project(project.dir).rate(s).rate == after.rate  # read back from disk
    project.check(s["id"], u["id"], None)
    assert project.next_unit(s)["id"] == u["id"]  # undo puts it back in the same spot


def test_an_unchecked_place_is_never_sent_a_drive(project):
    steps = project.state(1)["plan"]
    assert steps[0]["name"] == "market" and steps[0]["advice"] == "check first"


def test_tally_file(tmp_path):
    p = Project(tmp_path / "t")
    rows = "".join(f"Main Gate,{m},8,2,1,2\n" for m in range(30))
    (s,) = p.import_tally("\ufeff" + CSV + rows, "2026-02-01")
    r = p.rate(s)
    assert r.method == "hand count" and abs(r.rate - 9 / 13) < 1e-9 and p.place("main-gate")["flow"] == 780
    assert abs(p.rate(s, "passenger").rate - 1 / 3) < 1e-9
    for bad in ("nonsense", CSV + "A,1,x,0,0,0\n", CSV + "A,1,-1,0,0,0\n", CSV + ",1,1,0,0,0\n"):
        with pytest.raises(ValueError):
            p.import_tally(bad, "2026-02-01")
    assert len(p.d["surveys"]) == 1  # a bad file changes nothing


def test_before_and_after(project):
    m, t = "market", "temple"
    project.add_survey(m, "2026-03-05", "camera", camera_units(rate=.95, seed=9))
    project.add_survey(t, "2026-03-05", "camera", camera_units(rate=.8, seed=8))
    for s in project.d["surveys"]:
        for u in s["units"]:
            u["human"] = u["truth"]
    project.add_drive(m, "2026-02-01", [t, m])
    d = project.state()["drives"][0]
    assert d["others"] == [t] and d["result"]["verdict"] == "rose" and not d["result"]["needs_check"]
    project.add_drive("school", "2026-02-01")
    assert project.state()["drives"][1]["result"] is None  # no second count yet


def test_web_app(project, tmp_path):
    c = TestClient(make_app(project))
    assert "HelmetGauge" in c.get("/").text and c.get("/app.js").status_code == 200
    s = c.get("/api/state").json()
    assert len(s["places"]) == 3 and s["plan"]
    sid = s["places"][0]["surveys"][0]["id"]
    u = c.get(f"/api/check/{sid}").json()["unit"]["id"]
    assert c.post(f"/api/check/{sid}/{u}", json=dict(label="HN")).json()["survey"]["checked"] == 1
    assert c.post(f"/api/check/{sid}/{u}", json=dict(label="hello")).status_code == 400
    assert c.post("/api/check/none/none", json=dict(label="H")).status_code == 404
    assert c.get("/api/picture/..%2Fproject.json").status_code == 404
    assert c.post("/api/drives", json=dict(place="market", date="not a day")).status_code == 400
    assert c.post("/api/drives", json=dict(place="market", date="2026-02-01", others=["temple"])).status_code == 200
    assert c.get("/api/need?rate=0.6&change=0.1").json()["by_hand"] > 500
    r = c.post("/api/tally", data=dict(day="2026-04-01"), files=dict(file=("a.csv", CSV + "Bridge,1,3,1,0,0\n")))
    assert r.json()["added"] == ["bridge-2026-04-01"]


def _person(x, y, face=1):
    k = [[x, y, 0]] * 17
    k[5], k[6] = [x + 20 * face, y + 30, .9], [x - 20 * face, y + 30, .9]
    return Person((x, y, 30), (x - 25, y - 15, 50, 120), .9, k)


def test_driver_is_the_one_in_front():
    assert order_people([_person(100, 50), _person(100, 80)])[0] == 1  # facing us: lower in the picture is nearer
    assert order_people([_person(100, 50, -1), _person(100, 80, -1)])[0] == 0  # facing away: higher is further ahead


def test_a_doubtful_second_rider_counts_a_little():
    a, b = _person(100, 50), _person(120, 50)
    a.p_read = b.p_read = 1.0
    a.p_no, b.p_no, b.main, b.role = 0.0, 1.0, False, "passenger"
    v = Vehicle((0, 0, 200, 300), .9, [a, b], p_ridden=1.0, p_two=.25)
    assert ai_count(v, "passenger") == pytest.approx((.25, .25)) and ai_count(v) == pytest.approx((1.25, .25))
    a.main, b.main = False, True  # the clear person is the one behind: probably alone, so probably the driver
    assert ai_count(v, "driver") == pytest.approx((1, .75))


def test_plates_cannot_be_read_in_check_pictures(tmp_path):
    noise = Image.fromarray(np.random.default_rng(0).integers(0, 255, (600, 400, 3), np.uint8))
    a = np.asarray(vehicle_picture(noise, Vehicle((50, 50, 200, 400), 1)), float)
    n = a.shape[0]
    assert a[int(n * .6):].std() < .35 * a[: n // 2].std()
    noise.save(tmp_path / "x.jpg")
    (tmp_path / "notes.txt").write_text("hi")
    assert [f.name for f in find_files(tmp_path)] == ["x.jpg"]


def test_look_marks_only_riders_it_believes_in():
    im = Image.new("RGB", (400, 400), "white")
    p = _person(200, 200)
    p.p_no, p.p_read = .9, .9
    assert np.asarray(mark(im, [Vehicle((100, 100, 200, 250), .9, [p], p_ridden=.1)])).min() == 255
    assert np.asarray(mark(im, [Vehicle((100, 100, 200, 250), .9, [p], p_ridden=.9)])).min() < 100


def test_riders_per_hour_are_measured_when_the_count_is_long_enough(tmp_path):
    p = Project(tmp_path / "p")
    q = p.add_place("Gate", 500)
    units = [u | dict(riders=1.5) for u in camera_units(rate=.7, seed=4)]
    p.add_survey(q["id"], "2026-01-05", "camera", units, minutes=2)
    assert p.flow(q) == dict(flow=500, measured=0)
    p.add_survey(q["id"], "2026-01-06", "camera", units, minutes=30)
    assert p.flow(q)["flow"] == round(len(units) * 1.5 * 2) and p.state()["plan"][0]["name"] == q["id"]
