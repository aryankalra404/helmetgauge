"""Round 10: a page for a second person. It shows the test heads that were hard to read, one at a time and in mixed order, with no model answer and no first reading on it.
usage: 88_second_eye.py 19d,20p,...   -> local/second_eye.html (d = driver, p = passenger; numbers of sheet t2c)
       88_second_eye.py join            -> the copied line, saved in local/capr/ans_second.txt, joined with the first reading (first_t2c.txt) into ans_t2c.txt
Joining, fixed before the second person answered: where the first reader was unsure, the second person decides. Where both read a head and do not agree, it is left out."""
import base64, importlib, io, json, random, sys
from PIL import Image
S = importlib.import_module("87_cover_test2")
if sys.argv[1] == "join":
    import re
    A = {int(i): (re.findall(r"[NH?]\*?", a) + ["?"])[:2] for i, a in re.findall(r"(\d+) ([NH?]\*?[NH?]?\*?)(?=[,\n])", open(S.D + "first_t2c.txt").read())}; both = same = 0; out = []
    for i, q, v in re.findall(r"(\d+)([dp])([hcnu])", open(S.D + "ans_second.txt").read()):
        a, k, new = A.setdefault(int(i), ["?", "?"]), "dp".index(q), {"h": "H", "c": "N*", "n": "N", "u": "?"}[v]
        if a[k] != "?" and new != "?": both += 1; same += a[k][0] == new[0]; out += [f"{i}{q} {a[k]} {new}"] * (a[k] != new); new = a[k] if a[k] == new else "N" if a[k][0] == new[0] else "?"
        elif a[k] != "?": new = "?"
        a[k] = new
    open(S.D + "ans_t2c.txt", "w").write("".join(f"{i} {''.join(a)},\n" for i, a in sorted(A.items()) if a != ["?", "?"])); print("read by both", both, "same helmet answer", same, out); H = [h for a in A.values() for h in a]; print({k: H.count(k) for k in ("N*", "N", "H")}); sys.exit()
o, R = json.load(open(S.D + "t2c.json")), S.riders(); I = sys.argv[1].split(","); assert len(set(I)) == len(I); random.Random(10).shuffle(I); V = []
def pic(im): b = io.BytesIO(); im.save(b, "JPEG", quality=86); return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()
for k in I:
    r = R[o[int(k[:-1])]]; x, y, w, h = r["box"]; im = Image.open(S.N + r["file"]).convert("RGB"); e = max(1.12 * h, 1.12 * w); a = im.crop((int(x + w / 2 - e / 2), int(y - .06 * h), int(x + w / 2 + e / 2), int(y - .06 * h + e))).resize((300, 300), Image.LANCZOS); e = max(.5 * h, 1.02 * w); b = im.crop((int(x + w / 2 - e / 2), int(y - .08 * h), int(x + w / 2 + e / 2), int(y - .08 * h + e))).resize((460, 460), Image.LANCZOS); V.append([k, pic(a), pic(b)])
H = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>What is on the head?</title><style>
*{box-sizing:border-box}body{margin:0;font:16px/1.45 system-ui,sans-serif;color:#1c2430;background:#f4f5f7}main{max-width:820px;margin:0 auto;padding:16px}h1{font-size:20px;margin:0 0 4px}p{margin:0 0 12px;color:#4a5564}
.p{display:flex;gap:10px;align-items:flex-start}.p img{border-radius:6px;background:#ddd;min-width:0}.p img:first-child{width:60%}.p img:last-child{width:38%}
.w{font-size:18px;margin:12px 0}.b{display:grid;grid-template-columns:1fr 1fr;gap:8px}button{font:600 16px system-ui;padding:14px 10px;border:1px solid #b9c1cc;border-radius:8px;background:#fff;color:#1c2430;cursor:pointer}button:hover{background:#e9eef5}button:focus-visible{outline:3px solid #2f6fb5}
.r{display:flex;justify-content:space-between;align-items:center;margin-top:12px}.r button{padding:8px 14px;font-weight:500}progress{width:100%;height:6px}textarea{width:100%;height:150px;font:14px ui-monospace,monospace;padding:10px}</style></head><body><main>
<h1>What is on the head?</h1><p>Go with your eyes. If you really cannot tell, say so. Faces are blurred in the photos.</p><progress id="g" max="1" value="0"></progress>
<section id="q"><div class="p"><img id="b" alt="Close view of the head"><img id="a" alt="The whole two-wheeler"></div><div class="w" id="w"></div><div class="b"><button data-v="h">1 &nbsp;Helmet</button><button data-v="c">2 &nbsp;Cap, scarf, hood or turban</button><button data-v="n">3 &nbsp;Bare hair</button><button data-v="u">4 &nbsp;Can't tell</button></div><div class="r"><button id="z">Go back one</button><span id="n"></span></div></section>
<section id="d" hidden><p>Done, thank you. Copy this and paste it in the chat.</p><textarea id="t" readonly></textarea><div class="r"><button id="c">Copy</button><button id="y">Go back one</button></div></section>
</main><script>const V=__V__;const K="second_eye_10";let A=[];try{A=JSON.parse(localStorage.getItem(K))||[]}catch(e){}const $=i=>document.getElementById(i);
function show(){const i=A.length,e=i>=V.length;$("q").hidden=e;$("d").hidden=!e;$("g").value=i/V.length;if(e){$("t").value="caps "+V.map((v,j)=>v[0]+A[j]).join(" ");return}$("a").src=V[i][1];$("b").src=V[i][2];$("w").innerHTML="Look at the <b>"+(V[i][0].endsWith("p")?"passenger, at the back":"driver, in front")+"</b>";$("n").textContent=(i+1)+" of "+V.length}
function set(v){if(A.length<V.length){A.push(v);save()}}function back(){A.pop();save()}function save(){try{localStorage.setItem(K,JSON.stringify(A))}catch(e){}show()}
document.querySelectorAll("[data-v]").forEach(b=>b.onclick=()=>set(b.dataset.v));$("z").onclick=$("y").onclick=back;$("c").onclick=async()=>{try{await navigator.clipboard.writeText($("t").value)}catch(e){$("t").select();document.execCommand("copy")}$("c").textContent="Copied"};
onkeydown=e=>{const v={1:"h",2:"c",3:"n",4:"u"}[e.key];if(v)set(v);if(e.key=="Backspace")back()};show()</script></body></html>"""
open("local/second_eye.html", "w").write(H.replace("__V__", json.dumps(V))); print(len(V), "heads")
