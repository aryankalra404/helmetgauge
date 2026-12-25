"""Make the ZIP of the whole project from the last commit, and check every file to hand in. Usage: python submission/pack.py"""
import subprocess, sys
from pathlib import Path

HERE = Path(__file__).parent
PRIVATE = ("CLAUDE.md", "submission", "docs/PLAN.md", "docs/PITCH-FACTS.md", "docs/SLIDES.md")  # our own notes, and files handed in on their own
if subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True, cwd=HERE.parent).stdout.strip():
    sys.exit("Commit first: the ZIP is made from the last commit.")
z = HERE / "2-HelmetGauge-code.zip"
subprocess.run(["git", "archive", "--format=zip", "--prefix=helmetgauge/", "-o", str(z.resolve()), "HEAD", ".", *(f":!{x}" for x in PRIVATE)], check=True, cwd=HERE.parent)
for n, limit in (("1-HelmetGauge-idea.pdf", 50), ("2-HelmetGauge-code.zip", 150), ("3-HelmetGauge-demo-video.mp4", 200), ("4-HelmetGauge-pitch-deck.pdf", 50)):
    f = HERE / n; mb = f.stat().st_size / 1e6 if f.exists() else None
    print(f"{n:34s}", "MISSING" if mb is None else f"{mb:.1f} MB" + ("" if mb < limit else "  TOO BIG"))
