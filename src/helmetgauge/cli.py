"""Command line: helmetgauge demo | open | count | live | look | tally | need"""
from __future__ import annotations

import argparse
import shutil
import sys
import threading
import webbrowser
from datetime import date
from pathlib import Path

from .project import ROLES, Project, in_the_dark, need

DEMO = Path(__file__).with_name("demo")


def serve(app, port: int, quiet: bool) -> None:
    import socket

    import uvicorn

    while port < 65000:  # take the next free port if this one is busy
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)):
                break
        port += 1
    url = f"http://127.0.0.1:{port}"
    print(f"HelmetGauge is open at {url}  (stop with Ctrl+C)", flush=True)
    if not quiet:
        threading.Timer(1, webbrowser.open, [url]).start()
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning", timeout_graceful_shutdown=1)


def serve_project(folder: Path, port: int, quiet: bool) -> None:
    from .server import make_app

    serve(make_app(Project(folder)), port, quiet)


def need_camera_part() -> None:
    from importlib.util import find_spec

    if not all(find_spec(m) for m in ("torch", "ultralytics", "transformers")):
        sys.exit("Reading pictures needs the camera part. Install it with: uv sync --extra vision")


def main(argv: list[str] | None = None) -> None:
    a = argparse.ArgumentParser(prog="helmetgauge", description="Find where riders go without helmets, choose where to act, prove if it worked.")
    s = a.add_subparsers(dest="do", required=True)
    for name, text in (("demo", "open the example project"), ("open", "open your own project folder")):
        p = s.add_parser(name, help=text)
        if name == "open":
            p.add_argument("folder", type=Path)
        else:
            p.add_argument("which", nargs="?", choices=["city", "delhi"], default="city", help="city: made-up places with counts. delhi: real accident spots, not counted yet")
            p.add_argument("--fresh", action="store_true", help="throw away changes made in the example")
        p.add_argument("--port", type=int, default=8017)
        p.add_argument("--no-browser", action="store_true")
    p = s.add_parser("count", help="count helmets in pictures or a video and save them as a survey")
    p.add_argument("input", type=Path)
    p.add_argument("--project", type=Path, required=True)
    p.add_argument("--place", required=True)
    p.add_argument("--flow", type=float, default=100, help="your guess of riders passing in an hour, used until a video or hand count has measured it")
    p.add_argument("--date", default=date.today().isoformat())
    p = s.add_parser("live", help="watch a camera or a video and count as it goes")
    p.add_argument("source", help="a video file, a camera number (0 is the built-in one) or a camera address (rtsp://...)")
    p.add_argument("--port", type=int, default=8018)
    p.add_argument("--no-browser", action="store_true")
    p = s.add_parser("look", help="draw what the computer sees on one picture")
    p.add_argument("picture", type=Path)
    p.add_argument("--out", type=Path, default=Path("look.jpg"))
    p = s.add_parser("tally", help="add a hand count made with tools/tally.html")
    p.add_argument("csv", type=Path)
    p.add_argument("--project", type=Path, required=True)
    p.add_argument("--date", default=date.today().isoformat())
    p = s.add_parser("places", help="add a list of places to count, such as a police list of accident spots")
    p.add_argument("csv", type=Path)
    p.add_argument("--project", type=Path, required=True)
    p = s.add_parser("need", help="how many riders must be counted to notice a change")
    p.add_argument("--rate", type=float, required=True, help="helmet wearing now, in percent")
    p.add_argument("--change", type=float, required=True, help="change you want to be able to see, in points")
    o = a.parse_args(argv)

    if o.do == "demo":
        folder = Path("helmetgauge-demo" if o.which == "city" else "helmetgauge-delhi")
        if o.fresh and (folder / "project.json").exists():
            if not Project(folder).d.get("example") if o.which == "city" else Project(folder).d["surveys"]:
                sys.exit(f"{folder} is not the example project, or holds your own counts, so it was left alone.")
            shutil.rmtree(folder)
        if not (folder / "project.json").exists():
            shutil.copytree(DEMO if o.which == "city" else DEMO.with_name("delhi"), folder, dirs_exist_ok=True)
        serve_project(folder, o.port, o.no_browser)
    elif o.do == "open":
        serve_project(o.folder, o.port, o.no_browser)
    elif o.do == "count":
        from .count import count, find_files

        files = find_files(o.input) if o.input.exists() else []
        if not files:
            sys.exit(f"No pictures or videos found in {o.input}")
        need_camera_part()
        j = Project(o.project)
        p = next((p for p in j.d["places"] if p["name"].lower() == o.place.lower()), None) or j.add_place(o.place, o.flow)
        c = count(files, j.dir / "pictures", f"{p['id']}-{o.date}")
        if not c.units:
            sys.exit("No two-wheelers were found.")
        show(j, j.add_survey(p["id"], o.date, "camera", c.units, c.minutes, c.share_dark), o.project)
    elif o.do == "live":
        need_camera_part()
        from .live import Live, make_app

        live = Live(o.source).start()
        try:
            serve(make_app(live), o.port, o.no_browser)
        finally:
            live.stop.set()
    elif o.do == "look":
        need_camera_part()
        from PIL import Image

        from .count import mark
        from .vision import Analyser

        im = Image.open(o.picture).convert("RGB")
        mark(im, Analyser()(im)).save(o.out, quality=92)
        print(f"Saved {o.out}")
    elif o.do == "tally":
        j = Project(o.project)
        try:
            new = j.import_tally(o.csv.read_text(), o.date)
        except (OSError, ValueError) as e:
            sys.exit(f"This file could not be used. {e}")
        for t in new:
            show(j, t, o.project)
    elif o.do == "places":
        try:
            n = Project(o.project).import_list(o.csv.read_text())
        except (OSError, ValueError) as e:
            sys.exit(f"This file could not be used. {e}")
        print(f"{n['new']} new places, {n['known']} already there. See them with: helmetgauge open {o.project}")
    else:
        for c, text in ((False, "without a comparison place"), (True, "with one comparison place")):
            print(f"{need(o.rate / 100, o.change / 100, c)['by_hand']:>6} riders before and again after, at each place, {text}")


def show(j: Project, s: dict, folder: Path) -> None:
    print(f"\n{j.place(s['place'])['name']}, {s['date']}")
    for r in ROLES:
        t = j.rate(s, r)
        if t.people:
            print(f"  {r:<10} {t.rate:.0%} wear a helmet (range {t.low:.0%} to {t.high:.0%}), {t.people} people, {t.method}")
    if in_the_dark(s):
        print("  Filmed in the dark: many riders are missed, so riders per hour is too low. Count by day if you can.")
    print(f"\nOpen it: helmetgauge open {folder}")


if __name__ == "__main__":
    main()
