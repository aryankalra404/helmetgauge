import json

import pytest

from helmetgauge import streets
from helmetgauge.project import Project

FOUND = dict(elements=[
    dict(tags=dict(highway="primary"), geometry=[dict(lat=12.93, lon=77.58), dict(lat=12.94, lon=77.59)]),
    dict(tags=dict(leisure="park"), geometry=[dict(lat=12.93, lon=77.58), dict(lat=12.931, lon=77.58), dict(lat=12.931, lon=77.581)]),
    dict(tags=dict(highway="footway"), geometry=[dict(lat=12.93, lon=77.58), dict(lat=12.94, lon=77.59)])])


def test_spots_are_read_from_numbers_or_a_google_link():
    assert streets.read_spot("12.9716, 77.5946") == (12.9716, 77.5946)
    assert streets.read_spot("https://www.google.com/maps/place/X/@12.9,77.5,17z/data=!3d12.97161!4d77.59462") == (12.97161, 77.59462)
    for bad in ("market", "95.1, 77.2", "12.9"):
        with pytest.raises(ValueError):
            streets.read_spot(bad)


def test_the_area_holds_every_place_with_room_around_it():
    spots = [(12.93, 77.57), (12.94, 77.61)]
    s, w, n, e = streets.area(spots)
    assert all(s + .001 < a < n - .001 and w + .001 < b < e - .001 for a, b in spots)
    with pytest.raises(ValueError):
        streets.area([(12.9, 77.5), (28.6, 77.2)])


def test_streets_are_fetched_once_and_only_for_the_area(tmp_path, monkeypatch):
    asked = []
    monkeypatch.setattr(streets, "fetch", lambda box: asked.append(box) or streets.shape(FOUND, box))
    j = Project(tmp_path)
    a, b = j.add_place("A", 100), j.add_place("B", 100)
    assert not j.state()["on_map"]
    j.put_spots({a["id"]: "12.93, 77.58", b["id"]: "12.94, 77.59"})
    j.save_streets()
    m = json.loads((tmp_path / "streets.json").read_text())
    assert j.state()["on_map"] and len(m["roads"]["3"]) == 1 and len(m["parks"]) == 1 and not m["roads"]["1"]
    j.put_spots({a["id"]: "12.931, 77.581"})  # still inside: nothing to fetch
    j.save_streets()
    assert len(asked) == 1
    j.put_spots({a["id"]: "12.99, 77.70"})  # outside: a new map
    j.save_streets()
    assert len(asked) == 2 and j.state()["on_map"]


def test_places_stay_saved_when_the_streets_cannot_be_fetched(tmp_path, monkeypatch):
    def fail(box):
        raise ValueError("no internet")
    monkeypatch.setattr(streets, "fetch", fail)
    j = Project(tmp_path)
    a = j.add_place("A", 100)
    j.put_spots({a["id"]: "12.93, 77.58"})
    with pytest.raises(ValueError):
        j.save_streets()
    assert Project(tmp_path).place(a["id"])["spot"] == [12.93, 77.58] and not j.state()["on_map"]


def test_pieces_of_a_street_are_joined_for_its_name():
    assert streets.join([[[0, 0], [1, 0]], [[2, 0], [3, 0]], [[2, 0], [1, 0]]])[0] in ([[0, 0], [1, 0], [2, 0], [3, 0]], [[3, 0], [2, 0], [1, 0], [0, 0]])
    assert len(streets.join([[[0, 0], [1, 0]], [[5, 5], [6, 6]]])) == 2
