"""realscenes.py - the CODED scenes of a daily short (owner, 2026-12-04: "do the code part with high production value").
Real product reads staged on the film's own ground (dark felt, the amber lamp), animated ONLY with design-kit moves
(card-land, fig-odometer, annotate-circle, played by KitMoves.hyperframes on the composition's GSAP clock), calm timing.
Rules: no zoom/Ken Burns (the owner), no real people's faces (crop product pages to the info column), real numbers only,
labelled estimate. the brand accent (rings) marks the brand's read; amber is the film's lamp.

An insert in edit/inserts.json opts in with "scene": {...}; build(n, spec, a, d, media_dir) returns the clip HTML.
scene kinds:
  phone  {"src": png, "crop": [x,y,w,h], "tag": str}                         her phone, the real page on its screen
  card   {"src": png, "crop"?: [..], "w": px, "rings": [[x,y,w,h],..], "fig": str, "figk": str, "tag": str,
          "under": {"src","crop"} optional phone behind, "land": true}       a brand card lands, rings + a figure
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import hconf
from PIL import Image

CSS = """
.rs{position:absolute;inset:0;overflow:hidden;background:radial-gradient(760px 560px at 50% 18%,rgba(255,183,102,.32),transparent 70%),radial-gradient(1500px 1000px at 50% 115%,#0f3a33,transparent 70%),#071a1c}
.rs:after{content:"";position:absolute;inset:0;background:radial-gradient(130% 90% at 50% 45%,transparent 55%,rgba(0,0,0,.55));pointer-events:none}
.rs .rtag2{position:absolute;left:64px;top:74px;z-index:5;font-family:'Plex Mono',ui-monospace,monospace;font-size:24px;letter-spacing:.24em;text-transform:uppercase;color:#ffcf96;padding:12px 20px;border:1.5px solid rgba(255,207,150,.55);border-radius:999px;background:rgba(7,26,28,.55)}
.rs .phone{position:absolute;left:50%;top:150px;width:760px;height:1300px;margin-left:-380px;border-radius:84px;background:#0b0c0e;padding:20px;box-shadow:0 0 0 2px #2a2c30 inset,0 60px 120px -30px rgba(0,0,0,.85),0 0 160px -40px rgba(255,183,102,.35)}
.rs .phone .scr{position:relative;width:100%;height:100%;border-radius:66px;overflow:hidden;background:#fff}
.rs .phone .scr img{width:100%;display:block}
.rs .phone .scr:after{content:"";position:absolute;inset:0;background:linear-gradient(125deg,rgba(255,255,255,.16),transparent 38%),linear-gradient(to bottom,rgba(255,183,102,.10),transparent 30%)}
.rs .phone.back{top:120px;transform:scale(.86);transform-origin:50% 0;filter:brightness(.55)}
.rs .card{position:absolute;left:50%;border-radius:30px;box-shadow:0 50px 110px -30px rgba(0,0,0,.85),0 0 0 1px rgba(255,255,255,.06)}
.rs .card img{display:block;width:100%;border-radius:30px}
.rs .hit{position:absolute}
.rs.kitg:after{display:none}
.rs .win{position:absolute}
.rs .win img{display:block;width:100%;height:100%}
.rs .fact{position:absolute;left:110px;right:110px;display:flex;align-items:baseline;justify-content:space-between;border-bottom:1.5px solid rgba(243,239,230,.16);padding-bottom:26px}
.rs .fact b{font-family:'Instrument Serif',serif;font-style:italic;font-weight:400;font-size:150px;line-height:1;color:#f6f1e7}
.rs .fact span{font-family:'Plex Mono',ui-monospace,monospace;font-size:28px;letter-spacing:.22em;text-transform:uppercase;color:rgba(243,239,230,.78);text-align:right}
.rs .ring{position:absolute;inset:0;pointer-events:none}
.rs .fig{position:absolute;left:0;right:0;text-align:center;font-family:'Instrument Serif',serif;font-style:italic;font-size:210px;line-height:1;color:#f6f1e7;letter-spacing:-.01em;text-shadow:0 20px 60px rgba(0,0,0,.6)}
.rs.wk{background:radial-gradient(900px 700px at 50% 38%,rgba(255,183,102,.07),transparent 70%),#07090b}
.wk .wk-svg{position:absolute;inset:0;width:1080px;height:1920px}
.wk .wk-rule{stroke:rgba(243,239,230,.10);stroke-width:1.5}
.wk .wk-base{stroke:rgba(243,239,230,.32);stroke-width:2}
.wk .wk-ax{font-family:'Plex Mono',monospace;font-size:22px;fill:rgba(243,239,230,.45);letter-spacing:.08em}
.wk .wk-line{fill:none;stroke:#f3efe6;stroke-width:5;stroke-linecap:round;stroke-linejoin:round}
.wk .wk-pt{fill:#07090b;stroke:#f3efe6;stroke-width:3.5}
.wk .wk-peak{stroke:rgba(243,239,230,.28);stroke-width:2;stroke-dasharray:6 10}
.wk .wk-drop{stroke:#ffcf96;stroke-width:2.5;stroke-dasharray:4 8}
.wk .wk-k{position:absolute;left:130px;top:300px;font-family:'Plex Mono',monospace;font-size:26px;letter-spacing:.24em;text-transform:uppercase;color:rgba(243,239,230,.62)}
.wk .wk-fig{position:absolute;left:124px;top:350px;font-family:'Instrument Serif',serif;font-style:italic;font-size:200px;line-height:1;color:#f6f1e7;font-variant-numeric:tabular-nums;letter-spacing:-.01em}
.wk .wk-fig i{font-family:'Plex Mono',monospace;font-style:normal;font-size:28px;letter-spacing:.2em;color:rgba(243,239,230,.5);margin-left:22px;text-transform:uppercase}
.wk .wk-ride{position:absolute;transform:translate(-50%,-150%);font-family:'Plex Mono',monospace;font-size:26px;letter-spacing:.06em;color:#ffcf96;padding:6px 14px;border-radius:999px;background:rgba(7,9,11,.85);border:1.5px solid rgba(255,207,150,.5)}
.wk .wk-pill{position:absolute;top:1262px;width:120px;text-align:center;font-family:'Plex Mono',monospace;font-size:24px;letter-spacing:.2em;color:rgba(243,239,230,.7);padding:10px 0;border:1.5px solid rgba(243,239,230,.18);border-radius:999px}
.wk .wk-badge{position:absolute;width:300px;text-align:right;font-family:'Instrument Serif',serif;font-style:italic;font-size:92px;line-height:1;color:#ffcf96}
.wk .wk-badge small{display:block;margin-top:18px;line-height:1.5;font-family:'Plex Mono',monospace;font-style:normal;font-size:22px;letter-spacing:.2em;text-transform:uppercase;color:rgba(255,207,150,.7)}
.wk .wk-badge,.wk .wk-ride,.wk .wk-src,.wk .wk-peak,.wk .wk-drop{opacity:0}
.wk .wk-src{position:absolute;left:130px;top:1360px;font-family:'Plex Mono',monospace;font-size:21px;letter-spacing:.18em;text-transform:uppercase;color:rgba(243,239,230,.42)}
.rs.sw{background:radial-gradient(700px 520px at 50% 46%,rgba(255,183,102,.06),transparent 70%),#000}
.rs.sw:after{display:none}
.sw .sw-w{position:absolute;left:0;right:0;top:760px;text-align:center;font-family:'Instrument Serif',serif;font-style:italic;font-size:250px;line-height:1;color:#f6f1e7;letter-spacing:-.015em;opacity:0}
.sw .sw-w.acc{color:#ffcf96;text-shadow:0 0 80px rgba(255,183,102,.35)}
.sw .sw-m{position:absolute;left:0;right:0;top:790px;text-align:center;font-family:'Instrument Serif',serif;font-style:italic;font-size:190px;line-height:1;color:#f6f1e7;letter-spacing:-.01em;opacity:0}
.sw .sw-m b{font-weight:400;color:#ffcf96}
.sw .sw-rule{position:absolute;left:390px;width:300px;top:1030px;height:1.5px;background:rgba(243,239,230,.35);transform:scaleX(0)}
.sw .sw-k{position:absolute;left:0;right:0;top:1070px;text-align:center;font-family:'Plex Mono',monospace;font-size:34px;letter-spacing:.3em;text-transform:uppercase;color:rgba(243,239,230,.95);opacity:0}
.rs .figk{position:absolute;left:0;right:0;text-align:center;font-family:'Plex Mono',ui-monospace,monospace;font-size:30px;letter-spacing:.26em;text-transform:uppercase;color:rgba(243,239,230,.88)}
"""

LAND = """data-move-params='{"tilt":0,"extraTilt":0.6,"rise":56}'"""  # level cards: the felt is flat (QC 2026-12-04)

def _crop(media, src, crop, name):
    im = Image.open(os.path.expanduser(src))
    if crop: x, y, w, h = crop; im = im.crop((x, y, x + w, y + h))
    im.save(os.path.join(media, name)); return name, im.size

JS = []  # GSAP lines a scene adds to the composition timeline (autocut drains it after each build)

def _wake(n, sc, a, d):
    """Quiet-wake line (owner, 2026-12-04 at 0:37 "slop and plain" -> "quiet signal wake animation, niche line chart, a kinetic
    skill from online"). The kit workshop piece `quiet-wake` drawn as an instrument: ink line, hairline rules, neutral month
    pills, the film's amber kept for ONE thing (the tip and the drop). Kinetic, from the web's line-draw practice (svgator,
    framecn/remotion line charts): baseline first, stroke-dashoffset draw, a glowing leading dot whose LIVE COUNT rides the
    tip, the read (badge) only after the line stops. Real points only, labelled estimate."""
    pts = sc["points"]; labs = sc["labels"]; vmax = sc.get("vmax", 400000); step = sc.get("step", 100000)
    L, R, T, B = 130, 950, 660, 1220; W, Hh = R - L, B - T
    xy = [(L + W * i / (len(pts) - 1), B - Hh * v / vmax) for i, v in enumerate(pts)]
    path = f"M{xy[0][0]:.1f},{xy[0][1]:.1f}"
    for i in range(len(xy) - 1):  # catmull-rom -> bezier, a calm curve through the real points
        p0 = xy[max(0, i - 1)]; p1 = xy[i]; p2 = xy[i + 1]; p3 = xy[min(len(xy) - 1, i + 2)]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6); c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        path += f" C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"
    area = path + f" L{R},{B} L{L},{B} Z"
    g = "".join(f'<line class="wk-rule" x1="{L}" x2="{R}" y1="{B - Hh * v / vmax:.0f}" y2="{B - Hh * v / vmax:.0f}"/>'
                f'<text class="wk-ax" x="{R}" text-anchor="end" y="{B - Hh * v / vmax - 14:.0f}">{v // 1000}K</text>' for v in range(step, vmax + 1, step))
    pills = "".join(f'<div class="wk-pill" style="left:{x - 60:.0f}px">{lab}</div>' for (x, _), lab in zip(xy, labs))
    dots = "".join(f'<circle class="wk-pt" id="wk{n}p{i}" cx="{x:.1f}" cy="{y:.1f}" r="7"/>' for i, (x, y) in enumerate(xy))
    ex, ey = xy[-1]
    h = (f'<div class="clip rs kitg wk" id="wk{n}" data-start="{a}" data-duration="{d}" data-track-index="0" data-ground="dark">'
         + (f'<div class="rtag2">{sc["tag"]}</div>' if sc.get("tag") else "") +
         f'<div class="wk-k" id="wk{n}k">{sc["title"]}</div>'
         f'<div class="wk-fig" id="wk{n}f"><span id="wk{n}n">{pts[0]:,}</span><i>{sc.get("unit", "")}</i></div>'
         f'<svg class="wk-svg" viewBox="0 0 1080 1920"><defs><linearGradient id="wk{n}g" x1="0" y1="0" x2="0" y2="1">'
         f'<stop offset="0" stop-color="#f3efe6" stop-opacity=".09"/><stop offset="1" stop-color="#f3efe6" stop-opacity="0"/></linearGradient>'
         f'<filter id="wk{n}glow" x="-200%" y="-200%" width="500%" height="500%"><feGaussianBlur stdDeviation="14"/></filter></defs>'
         f'<g id="wk{n}rules">{g}<line class="wk-base" x1="{L}" x2="{R}" y1="{B}" y2="{B}"/></g>'
         f'<path id="wk{n}a" d="{area}" fill="url(#wk{n}g)" opacity="0"/>'
         f'<line id="wk{n}drop" class="wk-drop" x1="{ex:.1f}" x2="{ex:.1f}" y1="{xy[0][1]:.1f}" y2="{ey:.1f}"/>'
         f'<line id="wk{n}peak" class="wk-peak" x1="{xy[0][0]:.1f}" x2="{ex:.1f}" y1="{xy[0][1]:.1f}" y2="{xy[0][1]:.1f}"/>'
         f'<path id="wk{n}l" class="wk-line" d="{path}"/>{dots}'
         f'<circle id="wk{n}halo" cx="{xy[0][0]:.1f}" cy="{xy[0][1]:.1f}" r="26" fill="#ffb766" filter="url(#wk{n}glow)" opacity="0"/>'
         f'<circle id="wk{n}tip" cx="{xy[0][0]:.1f}" cy="{xy[0][1]:.1f}" r="11" fill="#ffcf96" opacity="0"/></svg>'
         f'<div class="wk-ride" id="wk{n}r" style="left:{xy[0][0]:.0f}px;top:{xy[0][1]:.0f}px"></div>'
         f'{pills}<div class="wk-badge" id="wk{n}b" style="top:{(sc["badge_at"][1] if sc.get("badge_at") else (xy[0][1] + ey) / 2 - 60):.0f}px;left:{(sc["badge_at"][0] if sc.get("badge_at") else ex - 440):.0f}px{";width:auto;white-space:nowrap;text-align:left" if sc.get("badge_at") else ""}">{sc["badge"]}<small>{sc.get("badgek", "")}</small></div>'
         f'<div class="wk-src" id="wk{n}s">{sc.get("source", "")}</div></div>')
    k = min(1.0, d / 2.9)   # a short insert plays the same draw on a faster clock (1.2 s inserts, 2026-12-05)
    s = lambda o: f"{a + o * k:.3f}"; I = "immediateRender:false"
    vals = json.dumps(pts); X0, X1 = xy[0][0], xy[-1][0]
    JS.extend([
        f'tl.fromTo("#wk{n}k,#wk{n}f",{{opacity:0,y:24}},{{opacity:1,y:0,duration:.6,ease:"expo.out",stagger:.08,{I}}},{s(.05)});',
        f'tl.fromTo("#wk{n}rules line,#wk{n}rules text",{{opacity:0}},{{opacity:1,duration:.5,ease:"power1.out",stagger:.05,{I}}},{s(.1)});',
        f'tl.fromTo("#wk{n} .wk-pill",{{opacity:0,y:14}},{{opacity:1,y:0,duration:.45,ease:"expo.out",stagger:.07,{I}}},{s(.25)});',
        f'tl.fromTo("#wk{n}tip,#wk{n}halo",{{opacity:0}},{{opacity:1,duration:.3,{I}}},{s(.45)});',
        # the draw: one proxy drives the dash, the tip, its halo and the live count (onUpdate runs on every seek)
        f'(function(){{const P=document.getElementById("wk{n}l"),Ln=P.getTotalLength(),tip=document.getElementById("wk{n}tip"),'
        f'halo=document.getElementById("wk{n}halo"),num=document.getElementById("wk{n}n"),ride=document.getElementById("wk{n}r"),V={vals},o={{p:0}};'
        f'P.style.strokeDasharray=Ln;P.style.strokeDashoffset=Ln;'
        f'const up=()=>{{const q=P.getPointAtLength(Ln*o.p);P.style.strokeDashoffset=Ln*(1-o.p);tip.setAttribute("cx",q.x);tip.setAttribute("cy",q.y);'
        f'halo.setAttribute("cx",q.x);halo.setAttribute("cy",q.y);const u=(q.x-{X0})/({X1}-{X0})*(V.length-1),i=Math.min(V.length-2,Math.floor(u)),f=u-i;'
        f'const v=Math.round(V[i]+(V[i+1]-V[i])*f);num.textContent=v.toLocaleString("en-US");ride.style.left=q.x+"px";ride.style.top=q.y+"px";'
        f'ride.textContent=Math.round(v/1000)+"K";for(let k=0;k<V.length;k++){{const c=document.getElementById("wk{n}p"+k);c.style.opacity=u>=k-0.02?1:0}}}};'
        f'up();tl.fromTo(o,{{p:0}},{{p:1,duration:{1.6 * k:.2f},ease:"power2.inOut",onUpdate:up,{I}}},{s(.55)});}})();',
        f'tl.fromTo("#wk{n}a",{{opacity:0}},{{opacity:1,duration:.7,ease:"power1.out",{I}}},{s(1.0)});',
        f'tl.fromTo("#wk{n}r",{{opacity:0}},{{opacity:1,duration:.25,{I}}},{s(.6)});',
        f'tl.to("#wk{n}r",{{opacity:0,duration:.25}},{s(2.15)});',
        f'tl.fromTo("#wk{n}peak,#wk{n}drop",{{opacity:0}},{{opacity:1,duration:.5,ease:"power1.out",{I}}},{s(2.15)});',
        f'tl.fromTo("#wk{n}b",{{opacity:0,y:20,scale:.96}},{{opacity:1,y:0,scale:1,duration:.5,ease:"expo.out",{I}}},{s(2.25)});',
        f'tl.fromTo("#wk{n}s",{{opacity:0}},{{opacity:1,duration:.4,{I}}},{s(2.45)});',
    ])
    return h

def _swap(n, sc, a, d):
    """End card, direction 4 of the moodboard (the owner picked "Kinetic word swap in film type", 2026-12-04; refs Uncut Gems,
    Vinyl): one word per beat in ONE slot, the film's own serif on black, the last word in the lamp's amber, then the line
    resolves into the mark. Calm clock: blur-up in 0.5 s expo.out, out 0.28 s, a beat of ~0.8 s each."""
    words = sc.get("words", ["Read.", "the.", "tell."]); beat = sc.get("beat", .8); t0 = .2
    h = [f'<div class="clip rs sw" id="sw{n}" data-start="{a}" data-duration="{d}" data-track-index="0" data-ground="dark">']
    for i, w in enumerate(words):
        acc = " acc" if i == len(words) - 1 else ""
        h.append(f'<div class="sw-w{acc}" id="sw{n}w{i}">{w}</div>')
    m = sc.get("mark", hconf.brand()["domain"]); dot = m.rfind(".")
    h.append(f'<div class="sw-k" id="sw{n}k">{sc.get("kicker", "Read the tell.")}</div>'
             f'<div class="sw-m" id="sw{n}m">{m[:dot]}<b>{m[dot:]}</b></div><div class="sw-rule" id="sw{n}r"></div></div>')
    s = lambda o: f"{a + o:.3f}"; I = "immediateRender:false"
    for i in range(len(words)):
        t = t0 + beat * i
        JS.append(f'tl.fromTo("#sw{n}w{i}",{{opacity:0,y:40,filter:"blur(14px)"}},{{opacity:1,y:0,filter:"blur(0px)",duration:.5,ease:"expo.out",{I}}},{s(t)});')
        out = t + max(beat - .3, .55) if i < len(words) - 1 else t0 + beat * len(words) + .35   # a word finishes arriving (0.5 s) before it leaves
        JS.append(f'tl.to("#sw{n}w{i}",{{opacity:0,y:-30,filter:"blur(10px)",duration:.3,ease:"power2.in"}},{s(out)});')
    r = t0 + beat * len(words) + sc.get("rest", .6)
    JS.extend([
        f'tl.fromTo("#sw{n}m",{{opacity:0,y:30,filter:"blur(16px)"}},{{opacity:1,y:0,filter:"blur(0px)",duration:.7,ease:"expo.out",{I}}},{s(r)});',
        f'tl.fromTo("#sw{n}r",{{scaleX:0}},{{scaleX:1,duration:.6,ease:"expo.out",{I}}},{s(r + .25)});',
        f'tl.fromTo("#sw{n}k",{{opacity:0,y:12}},{{opacity:1,y:0,duration:.5,ease:"expo.out",{I}}},{s(r + .4)});',
    ])
    return "".join(h)

def build(n, spec, a, d, media):
    sc = spec["scene"]; H = []; at = lambda o: f"{a + o:.3f}"
    if sc["kind"] == "wake": return _wake(n, sc, a, d)
    if sc["kind"] == "swap": return _swap(n, sc, a, d)
    if sc["kind"] == "shot":  # the kit's `Shot` browser frame around a store page (design-kit bin/still-frame.mjs), on the kit's own
        # dark ground; the window lands with card-land; rings map from SOURCE-CROP pixels through the measured img rect
        st = Image.open(os.path.expanduser(sc["still"])).convert("RGB"); mp = json.load(open(os.path.expanduser(sc["map"])))
        wx, wy, ww, wh = mp[".k-shot"]["rect"]; ix, iy, iw, ih = mp[".k-shot-body img"]["rect"]; nw, nh = mp[".k-shot-body img"]["natural"]
        k = max(iw / nw, ih / nh); ox = ix + (iw - nw * k) / 2; oy = iy + (ih - nh * k) / 2; M = 80
        bx, by = max(0, int(wx - M)), max(0, int(wy - M)); win = st.crop((bx, by, min(1080, int(wx + ww + M)), min(1920, int(wy + wh + M))))
        win.save(os.path.join(media, f"shot_{n}.png")); g = "#%02x%02x%02x" % st.getpixel((6, 6))
        land = f' data-move="card-land" data-move-at="{at(0)}" {LAND}' if sc.get("land", True) else ""
        hits = "".join(f'<div id="h{n}_{i}" class="hit" style="left:{ox + x * k - bx:.0f}px;top:{oy + y * k - by:.0f}px;width:{w * k:.0f}px;height:{h * k:.0f}px"><i data-target style="position:absolute;inset:0"></i></div>'
                       for i, (x, y, w, h) in enumerate(sc.get("rings", [])))
        rings = "".join(f'<div class="ring" data-move="annotate-circle" data-move-at="{at(.5 + .25 * i)}" data-scope="#h{n}_{i}" data-move-params=\'{{"lead":0,"hold":9}}\'></div>' for i in range(len(sc.get("rings", []))))
        tag = f'<div class="rtag2">{sc["tag"]}</div>' if sc.get("tag") else ""
        note = f'<div class="figk" style="top:{wy + wh + 50:.0f}px">{sc["note"]}</div>' if sc.get("note") else ""
        return (f'<div class="clip rs kitg" data-start="{a}" data-duration="{d}" data-track-index="0" data-ground="dark" style="background:{g}">{tag}'
                f'<div class="win" style="left:{bx}px;top:{by}px;width:{win.width}px;height:{win.height}px"{land}><img src="media/shot_{n}.png">{hits}{rings}</div>{note}</div>')
    if sc["kind"] == "clip":  # a REAL kit component rendered at its own motion (design-kit bin/clip-frames.mjs), played as footage
        import shutil; shutil.copy(os.path.expanduser(sc["src"]), os.path.join(media, f"kit_{n}.mp4"))
        return f'<video class="clip fill" data-start="{a}" data-duration="{d}" data-media-start="0" data-track-index="0" src="media/kit_{n}.mp4" muted playsinline></video>'
    if sc.get("tag"): H.append(f'<div class="rtag2">{sc["tag"]}</div>')
    if sc["kind"] == "phone" or sc.get("under"):
        u = sc if sc["kind"] == "phone" else sc["under"]
        img, _ = _crop(media, u["src"], u.get("crop"), f"rs_{n}_phone.png")
        back = " back" if sc["kind"] != "phone" else ""
        land = f' data-move="card-land" data-move-at="{at(0)}" {LAND}' if (sc["kind"] == "phone" and sc.get("land", True)) else ""
        H.append(f'<div class="phone{back}"{land}><div class="scr"><img src="media/{img}"></div></div>')
    if sc["kind"] == "fig":
        fs = sc.get("figsize", 230); fy = sc.get("figy", 560)
        # a count-up needs time: under 2 s it is caught mid-roll ("234" read "3 4 4", self-audit 2026-12-05), so short
        # inserts LAND the final figure instead
        mv = "fig-odometer" if d >= 2.0 and sc.get("count", True) else "card-land"
        H.append(f'<div class="fig" style="top:{fy}px;font-size:{fs}px" data-move="{mv}" data-move-at="{at(.05 if mv == "card-land" else .15)}"{" " + LAND if mv == "card-land" else ""}>{sc["fig"]}</div>')
        if sc.get("figk"): H.append(f'<div class="figk" style="top:{fy + fs * 1.12:.0f}px">{sc["figk"]}</div>')
    if sc["kind"] == "facts":   # the read as type: each real figure lands on the calm clock (card-land, 0.16 s apart)
        y = sc.get("top", 380)
        for i, (v, lab) in enumerate(sc["rows"]):
            H.append(f'<div class="fact" style="top:{y}px" data-move="card-land" data-move-at="{at(.1 + .16 * i)}" {LAND}><b>{v}</b><span>{lab}</span></div>')
            y += sc.get("step", 230)
    if sc["kind"] == "card":
        img, (iw, ih) = _crop(media, sc["src"], sc.get("crop"), f"rs_{n}_card.png")
        pad = sc.get("pad", 0); W = sc.get("w", 900); k = (W - 2 * pad) / iw; top = sc.get("top", 520)
        land = f' data-move="card-land" data-move-at="{at(0)}" {LAND}' if sc.get("land", True) else ""
        hits = "".join(f'<div id="h{n}_{i}" class="hit" style="left:{x*k + pad:.0f}px;top:{y*k + pad:.0f}px;width:{w*k:.0f}px;height:{h*k:.0f}px"><i data-target style="position:absolute;inset:0"></i></div>'
                       for i, (x, y, w, h) in enumerate(sc.get("rings", [])))
        rings = "".join(f'<div class="ring" data-move="annotate-circle" data-move-at="{at(.45 + .25 * i)}" data-scope="#h{n}_{i}" data-move-params=\'{{"lead":0,"hold":9}}\'></div>'
                        for i in range(len(sc.get("rings", []))))
        pad = sc.get("pad", 0)
        H.append(f'<div class="card" style="top:{top}px;width:{W}px;margin-left:-{W/2:.0f}px;{f"padding:{pad}px;background:#0a1114;border-radius:40px;box-shadow:0 0 0 1px rgba(255,255,255,.08),0 60px 120px -30px rgba(0,0,0,.9)" if pad else ""}"{land}><img src="media/{img}">{hits}{rings}</div>')
        if sc.get("fig"):
            fy = sc.get("figy", top + ih * k + 120)
            fs = sc.get("figsize", 210)
            H.append(f'<div class="fig" style="top:{fy:.0f}px;font-size:{fs}px" data-move="fig-odometer" data-move-at="{at(.3)}">{sc["fig"]}</div>')
            if sc.get("figk"): H.append(f'<div class="figk" style="top:{fy + fs * 1.12:.0f}px">{sc["figk"]}</div>')
        if sc.get("note"): H.append(f'<div class="figk" style="top:{top + ih * k + 2 * pad + 44:.0f}px">{sc["note"]}</div>')
    return f'<div class="clip rs" data-start="{a}" data-duration="{d}" data-track-index="0" data-ground="dark">{"".join(H)}</div>'
