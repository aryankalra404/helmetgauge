"""Builds the real-places project: seven of the accident spots Delhi Traffic Police listed for 2025, none counted yet.
Fatal crashes: The Hans India, 22 Oct 2026, and Construction World, 27 Oct 2026, both quoting Delhi Traffic Police.
They count crashes of all road users, not riders, so they are shown as words and never used in the sums.
Singhu Border (7) and the spots in south Delhi are left out: one street map holds about 30 km."""
import json, sys, time
from pathlib import Path
from helmetgauge.project import Project

OUT = Path("src/helmetgauge/delhi")
if __name__ == "__main__":
    (OUT / "project.json").unlink(missing_ok=True); j = Project(OUT); j.d.update(name="North Delhi", note="Real places, from the accident spots Delhi Traffic Police listed for 2025. No helmets have been counted here with this tool. "
        "The crashes are of all road users. We placed the spots on the map by hand, so some are approximate.")
    print(j.import_list((OUT / "places.csv").read_text()))
    for k in range(int(sys.argv[1]) if len(sys.argv) > 1 else 1):
        try: j.put_on_map({}); break
        except Exception as e: print(type(e).__name__, str(e)[:90], flush=True); time.sleep(25)
    print("streets", j.streets_fit(), (OUT / "streets.json").stat().st_size if (OUT / "streets.json").exists() else 0)
