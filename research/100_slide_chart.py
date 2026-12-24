"""One chart for the results slide, drawn from the test result files. Needs Chrome: uv run --no-project --with playwright python research/100_slide_chart.py"""
import json
from playwright.sync_api import sync_playwright

J = lambda p: json.load(open(f"data/{p}.json"))
S = {k: J(f"test{k}_results")["score"]["all"] for k in ("6", "7", "8")}; clear = J("clear_results")["old"][1]
caps = [clear["covered"]] + [[c["right"], c["of"]] for c in (J(f"test{k}_results")["fresh"]["final2"]["covered"] for k in ("9", "10"))]
right, of = (sum(c[i] for c in caps) for i in (0, 1))
rows = [("Night, rain and village clips", f"{S['7']['two_wheelers']:.0f} two-wheelers", S["7"]["average"], 0),
        ("Clear daytime photos, India", "201 two-wheelers", clear["balanced"], 0),
        ("Video from Indian city cameras", f"{S['6']['two_wheelers']:.0f} two-wheelers", S["6"]["average"], 0),
        ("Police cameras at night, Kerala", f"{S['8']['heads']:.0f} heads", S["8"]["average"], 0),
        ("Weak spot: caps, scarves, turbans", f"{of} people, {right} right", 100 * right / of, 1)]
print(rows)
bars = "".join(f'<div class="r"><div class="n"><b>{n}</b><span>{k}</span></div><div class="t"><i class="{"w" if w else ""}" style="width:{v}%"></i><em style="left:{v}%">{v:.0f}%</em></div></div>' for n, k, v, w in rows)
page = f"""<style>body{{margin:0;padding:44px 56px;width:1488px;background:#fff;color:#1b2430;font:22px Helvetica,Arial,sans-serif}}h1{{font-size:36px;margin:0 0 6px}}p{{margin:0;color:#56606c}}
.c{{position:relative;margin:58px 0 22px}}.r{{display:grid;grid-template-columns:430px 1fr;height:84px;align-items:center}}.n b{{display:block;font-size:23px}}.n span{{color:#56606c;font-size:19px}}
.t{{position:relative;height:40px;margin-right:80px;border-left:2px solid #9aa3ad}}.t i{{display:block;height:100%;background:#2f5fa8;border-radius:0 4px 4px 0}}.t i.w{{background:#c2571a}}.t em{{position:absolute;top:5px;margin-left:12px;font-style:normal;font-weight:700;font-size:25px}}
.m{{position:absolute;top:-8px;bottom:0;left:calc(430px + (100% - 510px) * .85);border-left:2px dashed #1b2430}}.m span{{position:absolute;bottom:100%;left:0;transform:translateX(-50%);white-space:nowrap;font-size:19px;padding-bottom:4px}}</style>
<h1>It judges about 9 in 10 riders right. Caps are the weak spot.</h1><p>Riders judged right, on pictures and video the model had never seen</p>
<div class="c">{bars}<div class="m"><span>Pass mark 85%</span></div></div>
<p>Blue bars: average of bare heads right and helmets right, for people who could be read. Guessing gives 50%. Orange: covered heads seen as "no helmet", from three tests. The 85% mark for the blue bars was written before each test.</p>"""
with sync_playwright() as pw:
    b = pw.chromium.launch(channel="chrome", headless=True); p = b.new_page(viewport=dict(width=1600, height=700), device_scale_factor=2)
    p.set_content(page); p.screenshot(path="docs/pictures/results.png", full_page=True); b.close()
