#!/usr/bin/env python3 -I
"""Render research/CAMERA-GRAMMAR.md to research/camera-grammar.html (tiny md subset + a 60 s hold/cut timeline). Serve: python3 -m http.server 8780 -d research"""
import re, html, pathlib, json
R = pathlib.Path(__file__).resolve().parent.parent / "research"
def inl(s):
    s = html.escape(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    return re.sub(r"`(.+?)`", r"<code>\1</code>", s)
out, tbl, ul, ol = [], [], False, False
def flush():
    global tbl, ul, ol
    if tbl:
        rows = [r for r in tbl if not re.match(r"^\|[-| ]+\|$", r)]
        h = "<table>" + "".join(("<tr>" + "".join(f"<{'th' if i == 0 else 'td'}>{inl(c.strip())}</{'th' if i == 0 else 'td'}>" for c in r.strip("|").split("|")) + "</tr>") for i, r in enumerate(rows)) + "</table>"
        out.append(h); tbl = []
    if ul: out.append("</ul>"); ul = False
    if ol: out.append("</ol>"); ol = False
for ln in (R / "CAMERA-GRAMMAR.md").read_text().splitlines():
    if ln.startswith("|"): tbl.append(ln); continue
    flush()
    if ln.startswith("# "): out.append(f"<h1>{inl(ln[2:])}</h1>")
    elif ln.startswith("## "): out.append(f"<h2>{inl(ln[3:])}</h2>")
    elif ln.startswith("### "): out.append(f"<h3>{inl(ln[4:])}</h3>")
    elif ln.startswith("- "):
        out.append("<ul>"); ul = True; out.append(f"<li>{inl(ln[2:])}</li>")
    elif re.match(r"\d+\. ", ln):
        out.append("<ol>"); ol = True; out.append(f"<li>{inl(re.sub(r'^\d+\. ', '', ln))}</li>")
    elif ln.strip(): out.append(f"<p>{inl(ln)}</p>")
flush()
body = "\n".join(out).replace("</ul>\n<ul>", "").replace("</ol>\n<ol>", "")
# pacing view: every scene type, any duration, generated from grammar.json through tools/shotplan.py (nothing hand-drawn)
import importlib.util
_sp = importlib.util.spec_from_file_location("shotplan", pathlib.Path(__file__).resolve().parent / "shotplan.py"); SP = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(SP)
DATA = {m: {d: {k: [dict(a=x["t0"], b=x["t1"], beat=x["beat"], cut=x["cut"], size=x["size"]) for x in SP.plan(k, d, m, 15)["shots"]] for k in SP.G["recipes"]} for d in (15, 30, 45, 60, 90)} for m in ("cut", "hybrid", "oner")}
LAB = {k: r["label"] for k, r in SP.G["recipes"].items()}
tl = """<h2>Pacing at a glance: every scene type, any length</h2>
<p>Generated from <code>grammar.json</code> (nothing hand-drawn). Pick a length and a mode. <b style="color:#2f6f8f">Blue</b> = long hold, <b style="color:#8a7a3a">gold</b> = medium cuts, <b style="color:#b3402f">red</b> = rapid cuts, white ticks = cuts. <i>cut</i> = holds split to the 4 s limit; <i>hybrid</i> = holds stay one shot; <i>oner</i> = one camera path, no cuts (dashed lines = 15 s clip joins). Hover a segment for the beat and shot size.</p>
<div class="ctl">length <select id=pd><option>15<option>30<option>45<option selected>60<option>90</select> mode <select id=pm><option>cut<option>hybrid<option>oner</select></div><div id=pv></div>
<script>const D=""" + json.dumps(DATA) + """,L=""" + json.dumps(LAB) + """,C={hold:'#2f6f8f',mid:'#8a7a3a',short:'#b3402f'};
function draw(){const d=document.getElementById('pd').value,m=document.getElementById('pm').value,o=D[m][d];let h='';
for(const k in o){const S=o[k];h+=`<div class=row><div class=lb>${L[k]}</div><div class=bar>`;
for(const x of S){h+=`<div class=sg title="${x.beat} (${x.size}) ${x.a}-${x.b}s" style="left:${x.a/d*100}%;width:${(x.b-x.a)/d*100}%;background:${C[x.cut]}"></div>`}
if(m=='oner'){for(let j=15;j<d;j+=15)h+=`<div class=jn style="left:${j/d*100}%"></div>`}
h+=`</div><div class=n>${S.length} shot${S.length>1?'s':''}</div></div>`}
document.getElementById('pv').innerHTML=h}
pd.onchange=pm.onchange=draw;draw()</script>"""

DT = {m: {d: {k: [dict(a=x["t0"], b=x["t1"], beat=x["beat"], cut=x["cut"], size=x["energy"]) for x in SP.plan_template(k, d, m)["shots"]] for k in SP.G["templates"]} for d in (15, 30, 45, 60, 90)} for m in ("cut", "hybrid")}
LT = {k: r["label"] for k, r in SP.G["templates"].items()}
tl += """<h2>Whole-video templates at a glance (21)</h2><p>Same colours. Segments from <code>grammar.json</code> templates; hover for the segment and its energy (H/M/L). Pair each with a scene recipe above for the camera words.</p>
<div class="ctl">length <select id=qd><option>15<option>30<option>45<option selected>60<option>90</select> mode <select id=qm><option>cut<option>hybrid</select></div><div id=qv></div>
<script>const DT=""" + json.dumps(DT) + """,LT=""" + json.dumps(LT) + """;
function drawT(){const d=document.getElementById('qd').value,m=document.getElementById('qm').value,o=DT[m][d];let h='';
for(const k in o){const S=o[k];h+=`<div class=row><div class=lb>${LT[k]}</div><div class=bar>`;
for(const x of S){h+=`<div class=sg title="${x.beat} (energy ${x.size}) ${x.a}-${x.b}s" style="left:${x.a/d*100}%;width:${(x.b-x.a)/d*100}%;background:${C[x.cut]}"></div>`}
h+=`</div><div class=n>${S.length} shots</div></div>`}
document.getElementById('qv').innerHTML=h}
qd.onchange=qm.onchange=drawT;drawT()</script>"""
body = body.replace("<h2>6. Long scene", tl + "<h2>6. Long scene", 1)
css = """body{background:#14120f;color:#e8e2d4;font:16px/1.55 Georgia,serif;max-width:980px;margin:0 auto;padding:32px 20px}h1{font-size:30px}h2{margin-top:44px;border-bottom:1px solid #3a3429;padding-bottom:6px;color:#e6c27a}h3{color:#cdbd96}
table{border-collapse:collapse;width:100%;margin:12px 0;font:14px/1.45 system-ui,sans-serif}th,td{border:1px solid #3a3429;padding:7px 10px;vertical-align:top;text-align:left}th{background:#231f18;color:#e6c27a;white-space:nowrap}
code{background:#231f18;padding:1px 5px}.tl{position:relative;height:84px;background:#1c1914;margin:14px 0;border:1px solid #3a3429}.seg{position:absolute;top:0;bottom:0;color:#fff;font:12px system-ui;padding:6px;box-sizing:border-box;overflow:hidden;border-right:1px solid #14120f}.seg i{display:block;opacity:.8;margin-top:2px}.cut{position:absolute;top:0;bottom:0;width:2px;background:#fff}.k{font:13px system-ui}"""

import json
G = json.loads((R / "camera-grammar" / "index.json").read_text())
cards = {}
for e in G["images"]:
    cards.setdefault((e["group"], e["name"], e["shot"]), []).append(e)
titles = dict(size="Shot sizes", angle="Angles", move="Movements (start / middle / end)", lens="Same subject, lens 18 to 200 mm", recipe="Scene recipes", oner="The 45 s oner, segment by segment")
gal = "<h2>Examples: frames from our own kit3d engine</h2><p>Each card is one camera from <code>kit3d/examples/camgrammar/stage.py</code>. Machine index: <code>research/camera-grammar/index.json</code> (grep a name, get the exact <code>stage_call</code>). Regenerate: <code>python3 -I kit3d/examples/camgrammar/gallery.py</code>.</p>"
for g, t in titles.items():
    gal += f"<h3>{t}</h3>"
    if g == "oner" and "oner_path_map" in G:
        m = G["oner_path_map"]; gal += f"<img src='camera-grammar/{m['file']}' style='max-width:100%;border:1px solid #3a3429'><p>{html.escape(m.get('legend',''))}</p>"
    gal += "<div class=g>"
    for (gg, name, shot), es in cards.items():
        if gg != g: continue
        e = es[0]
        imgs = "".join(f"<img src='camera-grammar/{x['file']}' loading=lazy>" for x in es)
        gal += f"<div class=c><div class=im>{imgs}</div><b>{html.escape(name)}</b><br><small>{e.get('t_start','')}{'-'+str(e['t_end'])+' s · ' if 't_end' in e else ''}{e['lens_mm']} mm · {html.escape(str(e['angle']))} · {html.escape(str(e['move']))}</small><p>{html.escape(e['what_to_notice'])}</p></div>"
    gal += "</div>"
gal += "<h3>Cannot be shown by the engine (text only)</h3><ul>" + "".join(f"<li>{html.escape(x)}</li>" for x in G["cannot_show"]) + "</ul>"
body += gal
css += ".ctl{font:14px system-ui;margin:8px 0}.row{display:flex;align-items:center;gap:10px;margin:3px 0;font:12px system-ui}.lb{width:230px;color:#cdbd96}.bar{position:relative;flex:1;height:20px;background:#1c1914;border:1px solid #3a3429}.sg{position:absolute;top:0;bottom:0;box-shadow:inset -2px 0 #14120f}.jn{position:absolute;top:0;bottom:0;border-left:2px dashed #fff}.n{width:60px;color:#8c846f}.g{display:flex;flex-wrap:wrap;gap:14px}.c{width:300px;font:13px/1.4 system-ui}.c p{margin:4px 0;color:#bdb5a2}.im{display:flex;gap:2px}.im img{flex:1;min-width:0;width:100%;display:block;background:#000}small{color:#8c846f}"
(R / "camera-grammar.html").write_text(f"<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'><title>Camera grammar</title><style>{css}</style>{body}")
print("wrote", R / "camera-grammar.html")
