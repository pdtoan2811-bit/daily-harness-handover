"""holo cutscene: CODED cutscenes (Victorian ink-and-brass line art, calm eased motion, no AI footage) as their OWN sub-compositions in the main film project.
Each cutscene = one entry of edit/<lab>/cutscenes.json -> compositions/cutscene-<id>.html + a host element. Two modes:
  replace  the cutscene REPLACES the take's picture for a window (the take's audio keeps playing; its video is simply covered): hosts sit above the take videos.
  behind   the cutscene plays BEHIND the people: host above the take, then a cut-out clip of the foreground (media/fg_<name>.webm, VP9 + alpha, made by holo.py matte) above the host.
           The cutscene dissolves in (in), holds, dissolves out (out_start, out_dur).
Params live in cutscenes.json so a retaken take only needs new take_start/take_end. Scene art = functions below (SCENES). Stack in main: take video < cutscene hosts (z 2) < fg cut-out (z 3) < hologram (z 4) < captions (z 5).
Toggle: html{--cutscenes:none} in index.html hides every cutscene (and the cut-out), or drop one host."""
import math, random
W, H = 1080, 1920
INK, CREAM, BRASS, BRASS_D, AMBER = '#0a1215', '#f1e3c8', '#c89b4a', '#7d5a22', '#ffb766'
FONT = "font-family:'Instrument Serif',Georgia,serif;font-style:italic"

def gear(cx, cy, r, n, th, hole=0.28):
    pts = []
    for i in range(n):
        a0 = 2*math.pi*i/n
        for da, rr in ((0, r), (.18, r), (.30, r+th), (.52, r+th), (.64, r)):
            a = a0 + da*2*math.pi/n; pts.append((cx+rr*math.cos(a), cy+rr*math.sin(a)))
    d = 'M ' + ' L '.join(f'{x:.1f} {y:.1f}' for x, y in pts) + ' Z'
    sp = ''.join(f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{cx+r*.78*math.cos(k*math.pi/3):.1f}" y2="{cy+r*.78*math.sin(k*math.pi/3):.1f}" stroke="{BRASS}" stroke-width="5" opacity=".55"/>' for k in range(6))
    return (f'<path d="{d}" fill="url(#brassg)" fill-opacity=".30" stroke="{BRASS}" stroke-width="3.2" stroke-linejoin="round"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r*.74:.1f}" fill="none" stroke="{BRASS}" stroke-width="2" opacity=".6"/>{sp}'
            f'<circle cx="{cx}" cy="{cy}" r="{r*hole:.1f}" fill="{INK}" stroke="{BRASS}" stroke-width="3.2"/><circle cx="{cx}" cy="{cy}" r="{r*.08:.1f}" fill="{BRASS}"/>')

DEFS = (f'<defs><linearGradient id="brassg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#f3d28a"/><stop offset=".45" stop-color="{BRASS}"/><stop offset="1" stop-color="{BRASS_D}"/></linearGradient>'
        f'<linearGradient id="paperg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f4e8cf"/><stop offset="1" stop-color="#dcc9a0"/></linearGradient>'
        '<radialGradient id="lampg"><stop offset="0" stop-color="#ffd08a" stop-opacity=".95"/><stop offset=".35" stop-color="#ffb766" stop-opacity=".32"/><stop offset="1" stop-color="#ffb766" stop-opacity="0"/></radialGradient>'
        '<radialGradient id="vig" cx="50%" cy="46%" r="72%"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".62"/></radialGradient>'
        '<linearGradient id="fogg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2c5a5c" stop-opacity="0"/><stop offset=".5" stop-color="#2c5a5c" stop-opacity=".30"/><stop offset="1" stop-color="#2c5a5c" stop-opacity="0"/></linearGradient></defs>')

def ground(extra=''):
    return (f'<rect width="{W}" height="{H}" fill="url(#bgg)"/>' + extra)
BG = '<defs><radialGradient id="bgg" cx="50%" cy="40%" r="75%"><stop offset="0" stop-color="#1b4a4f"/><stop offset=".6" stop-color="#0f2c30"/><stop offset="1" stop-color="#071417"/></radialGradient></defs>'

# ---------------- scene 1: the crowd's noise, then the Ledger's empty "sold" column ----------------
def figure(x, y, s, kind, fill, board=False):
    hat = {0: '', 1: f'<rect x="{x-11*s:.1f}" y="{y-83*s:.1f}" width="{22*s:.1f}" height="{22*s:.1f}" rx="{2*s:.1f}"/><rect x="{x-17*s:.1f}" y="{y-62*s:.1f}" width="{34*s:.1f}" height="{3.5*s:.1f}" rx="{1.5*s:.1f}"/>',
           2: f'<path d="M {x-16*s:.1f} {y-66*s:.1f} Q {x:.1f} {y-92*s:.1f} {x+16*s:.1f} {y-66*s:.1f} Z"/>'}[kind % 3]
    b = (f'<g><rect x="{x-27*s:.1f}" y="{y-58*s:.1f}" width="{54*s:.1f}" height="{44*s:.1f}" fill="{CREAM}" fill-opacity=".92" stroke="{BRASS_D}" stroke-width="{1.2*s:.1f}"/>'
         f'<text x="{x:.1f}" y="{y-30*s:.1f}" text-anchor="middle" font-size="{14*s:.1f}" font-weight="700" fill="{INK}" style="font-family:Georgia,serif">30% OFF</text></g>') if board else ''
    return (f'<g class="fg" fill="{fill}" stroke="{CREAM}" stroke-opacity=".8" stroke-width="{1.5*s/1.6:.2f}">'
            f'<path d="M {x-17*s:.1f} {y:.1f} L {x-13*s:.1f} {y-40*s:.1f} Q {x:.1f} {y-54*s:.1f} {x+13*s:.1f} {y-40*s:.1f} L {x+17*s:.1f} {y:.1f} Z"/>'
            f'<circle cx="{x:.1f}" cy="{y-58*s:.1f}" r="{13*s:.1f}"/>{hat}</g>{b}')

def scene_crowd(t0, d, P):
    r = random.Random(11); fig = ''; rows = [(690, 1.75, 8, '#10272b'), (860, 2.35, 6, '#0d1f23'), (1020, 3.05, 4, INK)]; board_ids = {(0, 3), (1, 3), (2, 1), (1, 0), (0, 6)}
    ticks = ''; tk = []
    for ri, (y, s, n, fill) in enumerate(rows):
        for k in range(n):
            x = (k + .5) * W / n + r.uniform(-26, 26); y2 = y + r.uniform(-14, 14)
            fig += f'<g class="row row{ri}">{figure(x, y2, s, r.randrange(3), fill, (ri, k) in board_ids)}</g>'
            if r.random() < .5 and ri < 2: tk.append((x, y2 - 96 * s))
    for k, (x, y) in enumerate(tk):
        ticks += (f'<g class="tick tk{k}" opacity="0">' + ''.join(f'<line x1="{x+math.cos(a)*14:.1f}" y1="{y+math.sin(a)*14:.1f}" x2="{x+math.cos(a)*30:.1f}" y2="{y+math.sin(a)*30:.1f}" stroke="{AMBER}" stroke-width="3" stroke-linecap="round"/>'
                  for a in (-2.4, -1.57, -0.74)) + '</g>')
    cobble = ''.join(f'<path d="M {-40+k*130} 1110 Q {k*130+30} 1086 {k*130+100} 1110" fill="none" stroke="{CREAM}" stroke-opacity=".10" stroke-width="2"/>' for k in range(10))
    lamp = (f'<circle cx="505" cy="330" r="300" fill="url(#lampg)"/><line x1="505" y1="360" x2="505" y2="640" stroke="{CREAM}" stroke-opacity=".28" stroke-width="3"/>'
            f'<rect x="488" y="300" width="34" height="48" rx="6" fill="none" stroke="{BRASS}" stroke-width="3"/><circle cx="505" cy="326" r="9" fill="#ffe2a8"/>')
    # magnifier (brass ring, handle, glare), drawn around 0,0
    mag = (f'<g id="mag"><circle r="132" fill="#bfe6e6" fill-opacity=".08"/><circle r="132" fill="none" stroke="url(#brassg)" stroke-width="17"/><circle r="123" fill="none" stroke="{INK}" stroke-opacity=".5" stroke-width="2"/>'
           f'<path d="M -78 -64 A 100 100 0 0 1 -12 -102" fill="none" stroke="#fff" stroke-opacity=".55" stroke-width="7" stroke-linecap="round"/>'
           f'<line x1="96" y1="96" x2="236" y2="236" stroke="url(#brassg)" stroke-width="34" stroke-linecap="round"/><line x1="96" y1="96" x2="112" y2="112" stroke="{INK}" stroke-width="40" stroke-linecap="round" opacity=".4"/></g>')
    # ledger card: parchment page, brass frame, two columns (the crowd | sold), three rows, the sold column stays empty, an inked ?
    rowsvg = ''
    for k in range(3):
        y = 1160 + k * 74
        rowsvg += (f'<line x1="170" y1="{y+30}" x2="910" y2="{y+30}" stroke="{INK}" stroke-opacity=".30" stroke-width="2"/>'
                   f'<g class="rw rw{k}" opacity="0"><circle cx="214" cy="{y+4}" r="9" fill="{INK}"/><path d="M 198 {y+30} Q 214 {y+12} 230 {y+30} Z" fill="{INK}"/>'
                   f'<line class="ink" pathLength="1" x1="270" y1="{y+16}" x2="470" y2="{y+16}" stroke="{INK}" stroke-width="5" stroke-linecap="round" stroke-dasharray="1" stroke-dashoffset="1"/>'
                   f'<line class="dash" pathLength="1" x1="650" y1="{y+16}" x2="720" y2="{y+16}" stroke="{INK}" stroke-opacity=".5" stroke-width="5" stroke-linecap="round" stroke-dasharray="1" stroke-dashoffset="1"/></g>')
    card = (f'<g transform="translate(540 1390) scale(.84) translate(-540 -1390)"><g id="ledgercard" opacity="0"><rect x="120" y="990" width="840" height="400" rx="16" fill="url(#paperg)" stroke="url(#brassg)" stroke-width="9"/>'
            f'<rect x="136" y="1006" width="808" height="368" rx="8" fill="none" stroke="{INK}" stroke-opacity=".35" stroke-width="2"/>'
            f'<text x="170" y="1068" font-size="46" fill="{INK}" fill-opacity=".85" style="{FONT}">the crowd</text><text x="650" y="1068" font-size="46" fill="{INK}" fill-opacity=".85" style="{FONT}">sold</text>'
            f'<line x1="170" y1="1086" x2="910" y2="1086" stroke="{INK}" stroke-opacity=".55" stroke-width="3"/><line x1="560" y1="1040" x2="560" y2="1360" stroke="{INK}" stroke-opacity=".30" stroke-width="2"/>{rowsvg}'
            f'<path id="qmark" pathLength="1" d="M 812 1296 C 780 1236 872 1226 872 1286 C 872 1318 836 1322 836 1346" fill="none" stroke="#a3281f" stroke-width="9" stroke-linecap="round" stroke-dasharray="1" stroke-dashoffset="1"/>'
            f'<circle id="qdot" cx="836" cy="1370" r="8" fill="#a3281f" opacity="0"/></g></g>')
    link = f'<path id="link" pathLength="1" d="M 640 900 C 600 980 560 1010 560 1060" fill="none" stroke="{AMBER}" stroke-width="4" stroke-linecap="round" stroke-dasharray="1 .02" stroke-dashoffset="1" opacity=".9"/>'
    svg = (f'<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" style="position:absolute;left:0;top:0">{DEFS}{BG}{ground()}<rect y="520" width="{W}" height="560" fill="url(#fogg)"/>{lamp}{cobble}{fig}{ticks}{link}{card}{mag}<rect width="{W}" height="{H}" fill="url(#vig)"/></svg>')
    a = lambda s: f'{t0 + s:.3f}'
    js = (f"gsap.set('#cs_street_root',{{opacity:0}}); gsap.set('#cs_street_root .row',{{opacity:0,y:16}}); gsap.set('#mag',{{x:-170,y:330,rotation:-12,svgOrigin:'0 0',transformOrigin:'0 0'}});\n"
          f"tl.to('#cs_street_root',{{opacity:1,duration:.22,ease:'sine.inOut'}},{a(0)}).to('#cs_street_root',{{opacity:0,duration:.22,ease:'sine.in'}},{t0 + d - .22:.3f});\n"
          f"tl.to('#cs_street_root .row2',{{opacity:1,y:0,duration:.55,ease:'power2.out'}},{a(.05)}).to('#cs_street_root .row1',{{opacity:1,y:0,duration:.55,ease:'power2.out'}},{a(.2)}).to('#cs_street_root .row0',{{opacity:1,y:0,duration:.55,ease:'power2.out'}},{a(.35)});\n"
          f"document.querySelectorAll('#cs_street_root .tick').forEach((e,k)=>{{ const s={a(.3)}+k*.11; tl.fromTo(e,{{opacity:0,y:8}},{{opacity:.95,y:0,duration:.18,ease:'sine.out',immediateRender:false}},s).to(e,{{opacity:0,duration:.5,ease:'sine.inOut'}},s+.25); }});\n"
          f"tl.to('#mag',{{x:640,y:720,rotation:6,duration:1.0,ease:'power2.inOut'}},{a(.45)}).to('#mag',{{x:700,y:760,rotation:2,duration:1.4,ease:'sine.inOut'}},{a(1.45)});\n"
          f"tl.to('#link',{{strokeDashoffset:0,duration:.5,ease:'power2.inOut'}},{a(1.1)});\n"
          f"gsap.set('#ledgercard',{{y:200}}); tl.to('#ledgercard',{{opacity:1,y:0,duration:.6,ease:'power2.out'}},{a(1.15)});\n"
          f"document.querySelectorAll('#cs_street_root .rw').forEach((e,k)=>{{ const s={a(1.55)}+k*.2; tl.to(e,{{opacity:1,duration:.2}},s); tl.to(e.querySelector('.ink'),{{strokeDashoffset:0,duration:.35,ease:'power2.inOut'}},s); tl.to(e.querySelector('.dash'),{{strokeDashoffset:0,duration:.2,ease:'sine.out'}},s+.35); }});\n"
          f"tl.to('#qmark',{{strokeDashoffset:0,duration:.55,ease:'power2.inOut'}},{a(2.05)}).to('#qdot',{{opacity:1,duration:.15}},{a(2.55)});\n")
    return svg, js

# ---------------- scene 2: the Ledger speaks, behind the owner (brass machinery in the free zones: left strip + top band) ----------------
def scene_ledger(t0, d, P):
    gears = (f'<g id="g1">{gear(110, 120, 120, 14, 22)}</g><g id="g2">{gear(335, 78, 64, 10, 14)}</g><g id="g3">{gear(500, 150, 86, 12, 16)}</g><g id="g4">{gear(860, 70, 96, 12, 18)}</g><g id="g5">{gear(1010, 190, 56, 9, 12)}</g>'
             f'<g id="g6">{gear(460, 1290, 70, 10, 13)}</g><g id="g7">{gear(470, 1620, 96, 12, 16)}</g>')
    rail = f'<rect x="170" y="240" width="22" height="1180" fill="url(#brassg)" opacity=".5"/>' + ''.join(f'<circle cx="181" cy="{y}" r="6" fill="{INK}" stroke="{BRASS}" stroke-width="2"/>' for y in range(290, 1420, 110))
    # the Ledger instrument: brass box, glass lid, rows of cream cards that fill with ink as it "speaks"
    cards = ''; rows = 4; cols = 4
    for r in range(rows):
        for c in range(cols):
            x = 110 + c * 118; y = 950 + r * 68
            cards += (f'<g class="cd" opacity="0"><rect x="{x}" y="{y}" width="104" height="52" rx="4" fill="url(#paperg)" stroke="{INK}" stroke-opacity=".4" stroke-width="2"/>'
                      f'<line class="wr" pathLength="1" x1="{x+14}" y1="{y+22}" x2="{x+90}" y2="{y+22}" stroke="{INK}" stroke-width="4" stroke-linecap="round" stroke-dasharray="1" stroke-dashoffset="1"/>'
                      f'<line class="wr" pathLength="1" x1="{x+14}" y1="{y+38}" x2="{x+{0:62,1:76,2:48,3:70}[(r+c)%4]}" y2="{y+38}" stroke="{INK}" stroke-opacity=".6" stroke-width="3" stroke-linecap="round" stroke-dasharray="1" stroke-dashoffset="1"/></g>')
    box = ''   # 2026-12-10: no drawn Ledger box/label: the REAL cabinet stays in front (matte --cabinet); the cutscene is only gears + rail + dust beyond the wall
    beam = '<polygon points="0,0 560,0 330,1500 0,1500" fill="#ffd08a" fill-opacity=".07"/>'
    dust = ''.join(f'<circle class="dust" cx="{random.Random(k).uniform(20, 1060):.0f}" cy="{random.Random(k+99).uniform(100, 1800):.0f}" r="{random.Random(k+7).uniform(1.5, 4):.1f}" fill="#ffe2a8" opacity=".5"/>' for k in range(26))
    svg = f'<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" style="position:absolute;left:0;top:0">{DEFS}{BG}{ground()}{beam}{rail}{gears}{box}{dust}<rect width="{W}" height="{H}" fill="url(#vig)"/></svg>'
    a = lambda s: f'{t0 + s:.3f}'; o, od = P.get('out_start', d - .5), P.get('out_dur', .5); inn = P.get('in', .2)
    spin = ''.join(f"tl.to('#g{k}',{{rotation:{sgn*sp},svgOrigin:'{cx} {cy}',duration:{d:.2f},ease:'none'}},{a(0)});" for k, (cx, cy, sgn, sp) in {1: (110, 120, 1, 38), 2: (335, 78, -1, 62), 3: (500, 150, 1, 28), 4: (860, 70, -1, 30), 5: (1010, 190, 1, 55), 6: (460, 1290, -1, 34), 7: (470, 1620, 1, 30)}.items())
    js = (f"gsap.set('#cs_ledger_root',{{opacity:0}}); tl.to('#cs_ledger_root',{{opacity:1,duration:{inn},ease:'sine.inOut'}},{a(0)}).to('#cs_ledger_root',{{opacity:0,duration:{od},ease:'sine.in'}},{a(o)});\n{spin}\n"
          f"document.querySelectorAll('#cs_ledger_root .dust').forEach((e,k)=>tl.to(e,{{y:-60-(k%5)*14,opacity:.15,duration:{d:.2f},ease:'none'}},{a(0)}));\n")
    return svg, js

SCENES = {'crowd_sold': scene_crowd, 'ledger_speaks': scene_ledger}

def composition(cid, cfg, t0, d, total, w=W, h=H):
    """compositions/cutscene-<id>.html for one cutscene; t0 = its start on the film timeline, d = its length"""
    svg, js = SCENES[cfg['scene']](t0, d, cfg)
    rid = f'cs_{cid}_root'; svg = svg.replace('<svg ', f'<svg id="cs_{cid}_svg" ', 1)
    # root id used by the timeline code: scenes address '#cs_street_root' / '#cs_ledger_root'
    css = (f"@font-face{{font-family:'Instrument Serif';font-style:italic;src:url(fonts/instrumentserif-4.woff2) format('woff2')}}\n#{rid}{{position:absolute;left:0;top:0;width:{W}px;height:{H}px;overflow:hidden}}\n")
    return (f'<template id="cutscene-{cid}-template">\n<style>{css}</style>\n<div id="cs-{cid}-comp" data-composition-id="cutscene-{cid}" data-width="{W}" data-height="{H}" data-duration="{total}" style="position:absolute;left:0;top:0;width:{W}px;height:{H}px">\n'
            f'<div id="{rid}" class="clip" data-start="{t0:.3f}" data-duration="{d:.3f}" data-track-index="1">{svg}</div>\n</div>\n<script>\n(function(){{\nvar tl = gsap.timeline({{ paused: true }});\n{js}'
            f'tl.to({{}}, {{ duration: {total} }}, 0);\nwindow.__timelines = window.__timelines || {{}}; window.__timelines["cutscene-{cid}"] = tl;\n}})();\n</script>\n</template>\n')
