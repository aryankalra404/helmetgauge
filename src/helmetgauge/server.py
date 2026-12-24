"""The local web app. Runs on your own computer. Pictures and counts are sent nowhere; the browser only fetches the background of the map."""
from __future__ import annotations

import asyncio
import importlib.util
import shutil
import tempfile
import threading
from datetime import date
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

from .project import ROLES, Project, need

WEB = Path(__file__).with_name("web")
TALLY = Path(__file__).parents[2] / "tools" / "tally.html"  # the page for counting by hand
CAN_SEE = all(importlib.util.find_spec(m) for m in ("torch", "ultralytics", "transformers"))


class Place(BaseModel):
    name: str
    flow: float | None = None  # riders in an hour, if somebody knows
    deaths: int | None = None


class Change(BaseModel):
    name: str
    flow: float | None = None
    deaths: int | None = None


class Spots(BaseModel):
    spots: dict[str, str]


class Drive(BaseModel):
    place: str
    date: str
    others: list[str] = []


class Label(BaseModel):
    label: str | None


def make_app(project: Project) -> FastAPI:
    app = FastAPI(title="HelmetGauge", docs_url=None, redoc_url=None)
    job = dict(busy=False, text="", error="")

    @app.exception_handler(ValueError)
    async def bad(_, e):
        return JSONResponse(dict(detail=str(e)), 400)

    @app.exception_handler(StopIteration)
    @app.exception_handler(KeyError)
    async def gone(_, e):
        return JSONResponse(dict(detail="Not found"), 404)

    def find(f, *a):
        try:
            return f(*a)
        except (StopIteration, KeyError):
            raise HTTPException(404, "Not found") from None

    @app.get("/api/state")
    def state(drives: int = 2):
        return project.state(max(1, min(drives, 20))) | dict(can_see=CAN_SEE, live=bool(watching["live"] and watching["live"].place), today=date.today().isoformat(), job=job)

    @app.get("/api/check/{sid}")
    def check(sid: str):
        s = find(project.survey, sid)
        if s["kind"] != "camera":
            raise HTTPException(400, "Only camera counts need checking.")
        u = project.next_unit(s)
        return dict(unit=u and {k: u[k] for k in ("id", "img")}, left=sum(x.get("human") is None for x in s["units"]),
                    survey=project._brief(s))

    @app.post("/api/check/{sid}/{uid}")
    def set_label(sid: str, uid: str, body: Label):
        find(project.check, sid, uid, body.label)
        u = next(x for x in project.survey(sid)["units"] if x["id"] == uid)
        return check(sid) | dict(computer=u["ai"])

    @app.get("/api/picture/{name}")
    def picture(name: str):
        f = project.dir / "pictures" / Path(name).name
        if not f.is_file():
            raise HTTPException(404, "Not found")
        return FileResponse(f, headers={"Cache-Control": "max-age=3600"})

    @app.post("/api/places")
    def add_place(p: Place):
        if not p.name.strip():
            raise ValueError("Give the place a name.")
        return project.add_place(p.name, p.flow, p.deaths)

    @app.post("/api/places/{pid}")
    def change_place(pid: str, p: Change):
        find(project.change_place, pid, p.name, p.flow, p.deaths)
        return dict(ok=True)

    @app.delete("/api/places/{pid}")
    def remove_place(pid: str):
        find(project.remove_place, pid)
        return dict(ok=True)

    @app.delete("/api/counts/{sid}")
    def remove_count(sid: str):
        find(project.remove_survey, sid)
        return dict(ok=True)

    @app.delete("/api/drives/{pid}/{day}")
    def remove_drive(pid: str, day: str):
        project.remove_drive(pid, day)
        return dict(ok=True)

    def keep_streets():
        """In the background: the online map does not wait for it, and without internet it tries again next time."""
        def run():
            try:
                project.save_streets()
            except Exception:
                pass
        threading.Thread(target=run, daemon=True).start()

    @app.post("/api/map")
    def put_on_map(s: Spots):
        find(project.put_spots, s.spots)
        keep_streets()
        return dict(ok=True)

    @app.get("/api/streets")
    def streets():
        f = project.dir / "streets.json"
        if not f.is_file():
            raise HTTPException(404, "Not found")
        return FileResponse(f, media_type="application/json", headers={"Cache-Control": "no-cache"})

    @app.post("/api/drives")
    def add_drive(d: Drive):
        find(project.add_drive, d.place, d.date, d.others)
        return dict(ok=True)

    @app.get("/api/prove/{i}")
    def prove(i: int, role: str = "all"):
        if role not in ROLES or not 0 <= i < len(project.d["drives"]):
            raise HTTPException(404, "Not found")
        return project.prove(project.d["drives"][i], role)

    @app.get("/api/need")
    def needed(rate: float, change: float, comparison: bool = True):
        if not (0 < rate < 1 and .01 <= abs(change) < 1):
            raise ValueError("Rate must be between 0 and 1, and the change at least 1 point.")
        return need(rate, change, comparison)

    @app.post("/api/tally")
    async def tally(day: str = Form(...), file: UploadFile = File(...)):
        text = (await file.read(2_000_000)).decode("utf-8", "replace")
        return dict(added=[s["id"] for s in project.import_tally(text, day)])

    @app.post("/api/list")
    async def place_list(file: UploadFile = File(...)):
        out = project.import_list((await file.read(2_000_000)).decode("utf-8", "replace"))
        keep_streets()
        return out

    @app.post("/api/count")
    async def count_files(place: str = Form(...), day: str = Form(...), files: list[UploadFile] = File(...)):
        find(project.place, place)
        date.fromisoformat(day)
        if not CAN_SEE:
            raise ValueError("The camera reader is not installed. Run: uv sync --extra vision")
        if job["busy"]:
            raise ValueError("Another count is still running. Wait for it to finish.")
        tmp = Path(tempfile.mkdtemp(prefix="helmetgauge-"))
        saved = []
        for k, f in enumerate(files):  # keep only the ending of the sent name, so odd names cannot do harm
            t = tmp / f"{k:05d}{Path(f.filename or '').suffix.lower()[:6]}"
            with t.open("wb") as o:
                shutil.copyfileobj(f.file, o)
            saved.append(t)

        def work():
            from .count import count, find_files

            try:
                c = count([t for t in saved if t in find_files(tmp)], project.dir / "pictures", f"{place}-{day}",
                              say=lambda m: job.update(text=m))
                if not c.units:
                    raise ValueError("No two-wheelers were found in these files.")
                s = project.add_survey(place, day, "camera", c.units, c.minutes, c.share_dark)
                job.update(busy=False, text="Done", done=s["id"])
            except Exception as e:  # shown to the user in the app
                job.update(busy=False, text="", error=str(e))
            finally:
                shutil.rmtree(tmp, ignore_errors=True)

        job.update(busy=True, text="Loading the camera reader...", error="", done=None)
        threading.Thread(target=work, daemon=True).start()
        return dict(ok=True)

    @app.get("/api/job")
    def job_state():
        return job

    # ---- watch a camera or a video, and save what was counted

    watching = dict(live=None, eye=None, folder=None)

    def leave():
        if watching["live"]:
            watching["live"].stop.set()
        if watching["folder"]:
            shutil.rmtree(watching["folder"], ignore_errors=True)
        watching.update(live=None, folder=None)

    @app.post("/api/watch")
    async def watch(source: str = Form(""), file: UploadFile | None = File(None), place: str = Form("")):
        from .live import Live

        if not CAN_SEE:
            raise ValueError("The camera reader is not installed. Run: uv sync --extra vision")
        source, folder, name = source.strip(), None, "live"
        if place:
            find(project.place, place)
        if file is not None and file.filename:
            folder = Path(tempfile.mkdtemp(prefix="helmetgauge-"))
            t = folder / f"video{Path(file.filename).suffix.lower()[:6]}"
            with t.open("wb") as o:
                shutil.copyfileobj(file.file, o)
            source, name = str(t), Path(file.filename).stem[:40]
        elif not (source.isdigit() or source.startswith(("rtsp://", "http://", "https://"))):
            raise ValueError("Choose a video, or give a camera number (0 is the built-in one) or an address that starts with rtsp://")
        old = watching["live"]
        leave()
        if watching["eye"] is None and old is not None:
            watching["eye"] = old.eye  # the models are loaded only once
        live = Live(source, watching["eye"], name=name, keep=True)
        live.place = place
        watching.update(live=live.start(), folder=folder)
        return dict(ok=True)

    @app.delete("/api/watch")
    def stop_watching():
        """Stop, and keep nothing."""
        if watching["live"]:
            watching["eye"] = watching["live"].eye
        leave()
        return dict(ok=True)

    def keep(live, place: str, day: str):
        s = find(live.save, project, place, day)
        watching["eye"] = live.eye
        leave()
        return dict(survey=s["id"])

    from .live import make_app as live_app

    app.mount("/live", live_app(lambda: watching["live"], keep))

    @app.get("/tally.html")
    def tally_page():
        if not TALLY.is_file():
            raise HTTPException(404, "The tally page is in the tools folder of the project's code.")
        return FileResponse(TALLY)

    @app.get("/{name:path}")
    def page(name: str):
        if name.startswith("api/"):
            raise HTTPException(404, "Not found")
        f = WEB / (Path(name).name or "index.html")
        if name.endswith(".pbf") and not f.is_file():
            raise HTTPException(404, "Not found")
        return FileResponse(f if f.is_file() else WEB / "index.html", headers={"Cache-Control": "no-cache"})

    return app
