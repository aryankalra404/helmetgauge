"""Make the idea document and the pitch deck as PDFs. Every test number comes from data/test*_results.json.
Usage: python submission/build.py   (needs Google Chrome)"""
import json, re, shutil, subprocess, sys, tempfile
from pathlib import Path
from helmetgauge.project import need

HERE, ROOT = Path(__file__).parent, Path(__file__).parents[1]
A, B = (json.load(open(ROOT / f"data/test{k}_results.json")) for k in (2, 3))
def cell(r, k, text): return f'<td>{text} <span class="{"ok" if r[k]["passed"] else "bad"}">{"met" if r[k]["passed"] else "missed"}</span></td>'
rows = [("Wearing rate, computer alone", "within 5 points", "T1", lambda r: f'{abs(r["T1"]["error"])} off'),
        ("Single riders judged right (balanced)", "85% or more", "T2", lambda r: f'{r["T2"]["balanced"]}%'),
        ("With 100 checked: middle error", "3 points or less", "T3", lambda r: f'{r["T3"]["middle_error"]}'),
        ("No change: false alarms", "7.5% or less", "T4", lambda r: f'{r["T4"]["false_alarms"]}%'),
        ("A real 15-point rise is seen", "80% or more", "T5", lambda r: f'{r["T5"]["seen"]}%'),
        ("Passenger rate, computer alone", "within 10 points", "T6", lambda r: f'{abs(r["rate_passenger"]["error"])} off')]
table = "<table><tr><th>Test</th><th>Pass mark</th><th>Round 1, 160 pictures</th><th>Round 2, 240 new pictures</th></tr>" + "".join(
    f"<tr><td>{n}</td><td>{m}</td>" + (cell(A, k, f(A)) if k in A else f"<td>{f(A)} (no mark set)</td>") + cell(B, k, f(B)) + "</tr>" for n, m, k, f in rows) + "</table>"
text = dict(json.load(open(HERE / "src/words.json")), results_table=table, ex_rate="60", ex_need=f'{round(need(.6, .1, True)["by_hand"], -1):,}')
chrome = next((c for c in ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", shutil.which("google-chrome") or "", shutil.which("chromium") or "") if c and Path(c).exists()), None) or sys.exit("Google Chrome was not found")
for src, out in (("idea", "1-HelmetGauge-idea"), ("deck", "4-HelmetGauge-pitch-deck")):
    page = re.sub(r"\{\{(\w+)\}\}", lambda m: str(text[m[1]]), (HERE / f"src/{src}.html").read_text())
    f = HERE / f"src/_{src}.html"; f.write_text(page)
    with tempfile.TemporaryDirectory() as t:
        subprocess.run([chrome, "--headless", "--disable-gpu", f"--user-data-dir={t}", "--no-pdf-header-footer", "--virtual-time-budget=4000", f"--print-to-pdf={HERE / (out + '.pdf')}", f.as_uri()], check=True, capture_output=True, timeout=60)
    f.unlink(); print(out + ".pdf", round((HERE / (out + ".pdf")).stat().st_size / 1e6, 2), "MB")
