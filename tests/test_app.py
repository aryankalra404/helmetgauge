import json

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from helmetgauge.count import find_files, mark, vehicle_picture
from helmetgauge.project import Project, label_counts, need, pick_weights
from helmetgauge.riders import count_of, people
from helmetgauge.server import make_app
from helmetgauge.vision import Vehicle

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


def test_one_broken_picture_does_not_lose_the_count(tmp_path):
    pytest.importorskip("ultralytics")
    from PIL import Image

    from helmetgauge.count import count

    (tmp_path / "a.jpg").write_text("not a picture")
    Image.new("RGB", (640, 360)).save(tmp_path / "b.jpg")
    said, seen = [], []
    c = count([tmp_path / "a.jpg", tmp_path / "b.jpg"], tmp_path / "out", "x", say=said.append, eye=lambda im: seen.append(im.size) or [])
    assert c.units == [] and seen == [(640, 360)] and "could not be opened" in said[0]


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


def test_a_count_keeps_the_picking_rule_it_started_with(project):
    s = project.d["surveys"][0]
    new = pick_weights(s)
    old = pick_weights(dict(s, pick="unsure more often"))
    assert not np.allclose(new / new.sum(), old / old.sum())
    assert pick_weights({k: v for k, v in s.items() if k != "pick"}) is None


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


def chances(**kw):
    return dict(ridden=1.0, two=0.0, more=0.0, no_driver=0.0, no_behind=0.0, read_driver=1.0, read_behind=1.0) | kw


def test_a_doubtful_second_rider_counts_a_little():
    p = chances(two=.25, no_behind=1.0)
    assert count_of(p, "passenger") == pytest.approx((.25, .25)) and count_of(p) == pytest.approx((1.25, .25))
    assert count_of(p, "driver") == pytest.approx((1, 0)) and people(p) == pytest.approx(1.25)
    assert count_of(chances(ridden=0.0)) == (0, 0)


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
    assert np.asarray(mark(im, [Vehicle((100, 100, 200, 250), .9, chances(ridden=.1))])).min() == 255
    assert np.asarray(mark(im, [Vehicle((100, 100, 200, 250), .9, chances(no_driver=.9))])).min() < 100


def test_riders_per_hour_are_measured_when_the_count_is_long_enough(tmp_path):
    p = Project(tmp_path / "p")
    q = p.add_place("Gate", 500)
    units = [u | dict(riders=1.5) for u in camera_units(rate=.7, seed=4)]
    p.add_survey(q["id"], "2026-01-05", "camera", units, minutes=2)
    assert p.flow(q) == dict(flow=500, measured=0)
    p.add_survey(q["id"], "2026-01-06", "camera", units, minutes=30)
    assert p.flow(q)["flow"] == round(len(units) * 1.5 * 2) and p.state()["plan"][0]["name"] == q["id"]


def test_the_planner_shows_what_the_computer_saves():
    r = need(.6, .1)
    assert r["checks"] < .85 * r["by_hand"] and r["film"] > r["by_hand"]
    assert need(.6, .05)["by_hand"] > 3 * r["by_hand"]


def test_a_tiny_count_never_replaces_a_good_one(project):
    a = project.d["places"][0]["id"]
    good = project.newest(project.surveys(a))
    tiny = project.add_survey(a, "2030-01-01", "camera", camera_units(n=8, rate=.1))
    assert project.newest(project.surveys(a))["id"] == good["id"]
    assert next(o for o in project.state()["plan"] if o["name"] == a)["survey"] == good["id"]
    project.remove_survey(tiny["id"])
    assert [s["id"] for s in project.surveys(a)][-1] == good["id"]


def test_places_can_be_changed_and_removed(project):
    c = TestClient(make_app(project))
    a, b = [p["id"] for p in project.d["places"]][:2]
    assert c.post(f"/api/places/{a}", json=dict(name="New name", flow=300)).json()["ok"]
    assert project.place(a)["name"] == "New name" and project.place(a)["flow"] == 300
    assert c.post(f"/api/places/{a}", json=dict(name=" ", flow=300)).status_code == 400
    project.add_drive(b, "2026-01-05", [a])
    assert c.delete(f"/api/places/{a}").json()["ok"] and c.delete(f"/api/places/{a}").status_code == 404
    assert not project.surveys(a) and all(a not in d["others"] for d in project.d["drives"])
    assert c.delete(f"/api/drives/{b}/2026-01-05").json()["ok"] and not [d for d in project.d["drives"] if d["place"] == b]
    assert "tally" in c.get("/tally.html").text.lower()


def test_a_hand_count_of_every_second_rider_and_quiet_minutes(tmp_path):
    p = Project(tmp_path / "road")
    head = CSV.strip() + ",every\n"
    rows = "".join(f'"Gate ""2""",2026-12-24 10:{m:02d},{0 if m % 3 else 9},{0 if m % 3 else 3},0,0,2\n' for m in range(30))
    (s,) = p.import_tally(head + rows, "2026-12-24")
    assert p.d["places"][0]["name"] == 'Gate "2"' and s["minutes"] == 30
    assert p.flow(p.d["places"][0])["flow"] == 10 * 12 * 2 * 2 == 480
    assert abs(p.rate(s).rate - .75) < 1e-9
    with pytest.raises(ValueError):
        p.import_tally(head + "Gate,1,1,1,0,0,7\n", "2026-12-24")


def test_a_count_filmed_in_the_dark_says_so(project, tmp_path):
    from PIL import Image, ImageDraw

    from helmetgauge.count import count, is_dark

    day = Image.new("RGB", (640, 360), (180, 185, 190))
    ImageDraw.Draw(day).rectangle((0, 180, 640, 360), fill=(40, 40, 40))  # a dark road under a day sky
    night = Image.new("RGB", (640, 360), (25, 22, 20))
    ImageDraw.Draw(night).ellipse((300, 200, 360, 260), fill="white")  # a headlight does not make it day
    assert is_dark(night) and not is_dark(day)
    night.save(tmp_path / "a.jpg"), day.save(tmp_path / "b.jpg")
    c = count([tmp_path / "a.jpg", tmp_path / "b.jpg"], tmp_path / "pictures", "x", say=lambda m: None, eye=lambda im: [])
    assert c.share_dark == .5
    place = project.d["places"][0]["id"]
    u = [dict(id=f"q{k}", frame=str(k), img="", human=None, ai=dict(driver=[1, 0], passenger=[0, 0])) for k in range(40)]
    project.add_survey(place, "2026-12-01", "camera", u, dark=c.share_dark)
    project.add_survey(place, "2026-12-02", "camera", u)
    last = next(p for p in project.state()["places"] if p["id"] == place)["surveys"][-2:]
    assert [s["dark"] for s in last] == [True, False]


def test_a_list_of_danger_spots_waits_to_be_counted(tmp_path):
    j = Project(tmp_path)
    text = 'place,spot,riders_killed,why\nNorth Gate,"20.2577, 85.7867",4,On the 2021 list\nSouth Gate,,,\n'
    assert j.import_list(text) == dict(new=2, known=0)
    a, b = j.state()["places"]
    assert (a["deaths"], a["why"], a["spot"], a["surveys"]) == (4, "On the 2021 list", (20.2577, 85.7867), [])
    assert b["deaths"] is None and b["unknown"]  # empty is not the same as nobody killed
    assert j.state()["plan"] == []  # no advice without a count
    j.import_tally("place,minute,driver_helmet,driver_none,passenger_helmet,passenger_none\nSouth Gate,1,20,20,0,0\n", "2026-12-24")
    assert j.place("south-gate")["flow"] == 2400 and "unknown" not in j.place("south-gate")
    assert j.import_list(text) == dict(new=0, known=2) and len(j.surveys("south-gate")) == 1  # the count stays


def test_a_bad_list_changes_nothing(tmp_path):
    j = Project(tmp_path)
    for bad in ("name\nA\n", "place,riders_killed\nA,1\nB,many\n", "place,spot\nA,somewhere\n"):
        with pytest.raises(ValueError):
            j.import_list(bad)
    assert j.d["places"] == []


def test_the_web_app_takes_a_list_even_without_internet(tmp_path, monkeypatch):
    from helmetgauge import streets

    def offline(box):
        raise OSError("no internet")

    monkeypatch.setattr(streets, "fetch", offline)
    c = TestClient(make_app(Project(tmp_path)))
    r = c.post("/api/list", files=dict(file=("spots.csv", 'place,spot\nNorth Gate,"20.2577, 85.7867"\n'))).json()
    assert r == dict(new=1, known=0)
    assert c.get("/api/state").json()["places"][0]["surveys"] == []
    assert c.post("/api/list", files=dict(file=("spots.csv", "name\nA\n"))).status_code == 400


def test_the_real_delhi_places_carry_no_helmet_numbers():
    from helmetgauge.cli import DEMO

    j = Project(DEMO.with_name("delhi"))
    assert len(j.d["places"]) == 7 and j.streets_fit() and not j.d.get("example")
    assert j.d["surveys"] == [] and all(p["deaths"] is None and p["why"] for p in j.d["places"])


def test_the_india_page_adds_up_to_the_government_total():
    from pathlib import Path

    import helmetgauge

    d = json.loads((Path(helmetgauge.__file__).parent / "web" / "india.json").read_text())
    assert len(d["states"]) == 36
    assert (sum(s["drivers"] for s in d["states"]), sum(s["passengers"] for s in d["states"])) == (43236, 15925)
    assert sum(s["riders"] for s in d["states"]) == 88070
    for s in d["states"]:
        assert s["drivers"] + s["passengers"] <= s["riders"]
        assert [len(a) // 2 for a in s["dots"]] == [round(s[k] / d["each"]) for k in ("drivers", "passengers")]


def test_the_map_has_all_its_own_parts():
    from helmetgauge.cli import DEMO

    c = TestClient(make_app(Project(DEMO)))
    page = c.get("/").text
    for f in ("maplibre-gl.js", "maplibre-gl.css", "map.js", "app.js"):
        assert f in page and c.get("/" + f).status_code == 200 and "<!doctype" not in c.get("/" + f).text[:200].lower()
    style = c.get("/map-style.json").json()
    ids = {x["id"] for x in style["layers"]}
    assert "highway_minor" in ids and not ids & {"boundary_disputed", "label_state"}  # borders as India draws them
    for font in ("Noto Sans Regular", "Noto Sans Bold"):  # the letters for the map without internet
        assert c.get(f"/{font}-0-255.pbf").status_code == 200
    assert c.get("/Noto Sans Bold-256-511.pbf").status_code == 404


def test_parked_bikes_are_not_counted_as_two_wheelers_on_the_road(tmp_path):
    j = Project(tmp_path)
    p = j.add_place("A", None)
    assert j.state()["places"][0]["unknown"]
    unit = lambda k, ridden, human=None: dict(id=f"u{k}", frame=str(k), img="", human=human, ai=dict(driver=[ridden, 0], passenger=[0, 0]), seen=dict(ridden=ridden), riders=ridden)
    j.add_survey(p["id"], "2026-12-24", "camera", [unit(1, 1.0), unit(2, 1.0), unit(3, 0.0), unit(4, 1.0, "-"), unit(5, 0.0, "H")], 2)
    a = j.state()["places"][0]
    assert a["surveys"][0]["vehicles"] == 3 and a["surveys"][0]["checked"] == 2  # two seen, one put right by a person
    assert a["flow"] == 90 and a["measured"] == 0 and a["rough"] == 2 and not a["unknown"]  # 3 riders in 2 minutes: rough
    j.change_place(p["id"], "A", 500)
    a = j.state()["places"][0]
    assert a["flow"] == 500 and "rough" not in a  # a person's own number beats a short video


def test_checks_on_a_very_short_video_are_explained_not_hidden(tmp_path):
    j = Project(tmp_path)
    a, b = j.add_place("A", 500), j.add_place("B", None)
    unit = lambda p, k, frame, human: dict(id=f"{p}{k}", frame=str(frame), img="", human=human, ai=dict(driver=[1, k % 3 == 0], passenger=[0, 0]))
    j.add_survey(a["id"], "2026-12-24", "camera", [unit("a", k, k % 3, "N" if k % 3 == 0 else "H") for k in range(40)])  # 3 moments only
    j.add_survey(b["id"], "2026-12-24", "camera", [unit("b", k, k % 20, "N" if k % 3 == 0 else "H") for k in range(40)])
    s = j.state()
    assert [p["surveys"][0]["short"] for p in s["places"]] == [True, False]
    says = {o["name"]: o["advice"] for o in s["plan"]}
    assert says["b"] == "say traffic" and says["a"] in ("film longer", "wait", "count more first")


def test_the_same_hand_count_is_not_added_twice(tmp_path):
    j = Project(tmp_path)
    text = "place,minute,driver_helmet,driver_none,passenger_helmet,passenger_none\nA,1,5,3,1,0\nA,2,4,4,0,2\n"
    j.import_tally(text, "2026-12-24")
    with pytest.raises(ValueError, match="already added"):
        j.import_tally(text, "2026-12-24")
    j.import_tally(text, "2026-12-25")  # another day is another count
    assert len(j.d["surveys"]) == 2 and len(j.d["places"]) == 1
