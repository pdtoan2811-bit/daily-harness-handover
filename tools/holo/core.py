"""holo core: pane markup, JS and composition generation. Pure python (no cv2). The pane CONTENT comes from the project's layers.json, the shots/timing from
holo-map.json, the look from holo-style.json (defaults in tools/holo/data), the tilt from track.json. Nothing film-specific lives here."""
import json, math, pathlib, random, re, subprocess
DATA = pathlib.Path(__file__).parent / 'data'
# per-shot `geo` (in holo-map.json) = pane rect x0,y0,x1,y1 in the tracked plane px, plane w,h, glass fraction the beam starts from, spill radius

def jload(p): return json.load(open(p))
def merge(a, b):
    for k, v in b.items(): a[k] = merge(a.get(k, {}), v) if isinstance(v, dict) and isinstance(a.get(k), dict) else v
    return a
def style_for(proj):
    st = jload(DATA / 'holo-style.json'); p = pathlib.Path(proj) / 'holo-style.json'
    return merge(st, jload(p)) if p.exists() else st
esc = lambda t: t.replace('&', '&amp;') if '&amp;' not in t else t

# ---------- smooth line (design-kit src/lib/spline.ts, monotone cubic, ported 1:1) ----------
def _slopes(P):
    n = len(P); d = [(P[i+1][1]-P[i][1])/(P[i+1][0]-P[i][0]) for i in range(n-1)]; m = [0.0]*n; m[0] = d[0]; m[-1] = d[-1]
    for i in range(1, n-1):
        a, b = d[i-1], d[i]
        if a == 0 or b == 0 or (a > 0) != (b > 0): m[i] = 0; continue
        h0 = P[i][0]-P[i-1][0]; h1 = P[i+1][0]-P[i][0]; w1 = 2*h1+h0; w2 = h1+2*h0; m[i] = (w1+w2)/(w1/a+w2/b)
    return m
def spline(P):
    m = _slopes(P); d = f'M {P[0][0]:.2f} {P[0][1]:.2f}'
    for i in range(len(P)-1):
        h = (P[i+1][0]-P[i][0])/3
        d += f' C {P[i][0]+h:.2f} {P[i][1]+m[i]*h:.2f}, {P[i+1][0]-h:.2f} {P[i+1][1]-m[i+1]*h:.2f}, {P[i+1][0]:.2f} {P[i+1][1]:.2f}'
    return d
def series(seed, y0, y1, power, amp, n=56, x0=44, x1=590):
    r = random.Random(seed); e = 0; out = []
    for k in range(n):
        u = k/(n-1); e = .55*e + r.uniform(-1, 1); out.append((x0+u*(x1-x0), y0+(y1-y0)*u**power + e*amp*(.35+u)))
    return out
def arc_table(P, K=160, sub=14):
    m = _slopes(P); pts = [(P[0][0], P[0][1])]
    for i in range(len(P)-1):
        h = (P[i+1][0]-P[i][0])/3; p1, p2 = P[i], P[i+1]; c1 = (p1[0]+h, p1[1]+m[i]*h); c2 = (p2[0]-h, p2[1]-m[i+1]*h)
        for j in range(1, sub+1):
            t = j/sub; u = 1-t
            pts.append((u**3*p1[0]+3*u*u*t*c1[0]+3*u*t*t*c2[0]+t**3*p2[0], u**3*p1[1]+3*u*u*t*c1[1]+3*u*t*t*c2[1]+t**3*p2[1]))
    cum = [0]
    for a, b in zip(pts, pts[1:]): cum.append(cum[-1]+math.dist(a, b))
    out = []; k = 0
    for q in range(K+1):
        tg = cum[-1]*q/K
        while k < len(cum)-2 and cum[k+1] < tg: k += 1
        f = (tg-cum[k])/((cum[k+1]-cum[k]) or 1); out.append([round(pts[k][0]+(pts[k+1][0]-pts[k][0])*f, 1), round(pts[k][1]+(pts[k+1][1]-pts[k][1])*f, 1)])
    return out

# ---------- the three pane layers, built from real kit parts (tools/holo/data/kit/README.md) ----------
VIS = {'P': 'lprof', 'A': 'lcat', 'B': 'lres', 'C': 'lsrch', 'C0': 'lsrch', 'S': 'lsold', 'D': 'lest', 'E': 'lcre'}   # pane state -> the layer shown first ('C0' = search bar still empty, typed by the typeC event)
def _items(B, cls):
    return ''.join(f'<div class="kp-stat-plain si"><span class="kp-stat-fig fw">{esc(f)}</span><div class="kp-stat-tag"><span class="kp-stat-label">{esc(n)}</span></div>'
                   f'<span class="kp-stat-delta kp-stat-note">{esc(note)}</span></div>' for f, n, note in zip(B['figs'] if 'figs' in B else [B['fig']]*len(B['items']), B['items'], B['notes'] if 'notes' in B else [B['note']]*len(B['items'])))
def av(layers, cls, px=None):
    """creator avatar = the project's prop picture (layers['avatar'], a circle PNG from assets/holo), inside the kit's Initial mark so the part stays the kit's; never a letter"""
    a = layers.get('avatar'); sz = f'width:{px}px;height:{px}px;' if px else ''
    return f'<span class="kp-initial holo-av {cls}" style="{sz}"><i class="av-glow"></i><span class="av-disc"><img class="avi" src="media/{a}" alt=""/><i class="av-lift"></i><i class="av-tint"></i><i class="av-scan"></i><i class="av-sweep"></i></span><i class="av-rim"></i></span>' if a else None
def f_pane(i, init, layers, curves):
    if init not in VIS: raise SystemExit(f'holo: unknown pane state {init!r} (use one of {sorted(VIS)})')
    L1, L2, D1, D2 = curves; A, B, C = layers['A'], layers['B'], layers['C']; S, D, E, PF = layers.get('S'), layers.get('D'), layers.get('E'), layers.get('P')
    o = lambda k: 1 if VIS[init] == k else 0; oc = o('lsrch'); typed = 0 if init == 'C' else 100
    ill = f'<span class="kp-stat-note ill2">{esc(layers["ill"])}</span>'
    cat = (f'<!--kit:lcat--><div class="lay lcat" style="opacity:{o("lcat")};transform-origin:50% 38%">'
           f'<div class="hdr"><span class="ttl">{esc(A["title"])}</span><span class="kp-stat-label">{esc(A["sub"])}</span></div>'
           f'<svg width="640" height="400" viewBox="0 0 640 400"><line class="kp-cf-zero" x1="40" x2="600" y1="352" y2="352"/>'
           f'<path class="l1 kp-cf-median" pathLength="1" d="{D1}" stroke-dasharray="1" stroke-dashoffset="0"/>'
           f'<path class="l2 kp-cf-lit fx-glow" pathLength="1" d="{D2}" stroke-dasharray="1" stroke-dashoffset="0"/>'
           f'<circle class="dot d1 kp-cf-dot-lit" cx="{L1[-1][0]:.1f}" cy="{L1[-1][1]:.1f}" r="5" fill="var(--k-ink)"/>'
           f'<circle class="dot d2 kp-cf-dot-lit fx-glow" cx="{L2[-1][0]:.1f}" cy="{L2[-1][1]:.1f}" r="7"/>'
           f'<circle class="kp-cf-dot-lit" cx="44" cy="{L1[0][1]:.1f}" r="4" fill="var(--k-ink)"/><circle class="kp-cf-dot-lit" cx="44" cy="{L2[0][1]:.1f}" r="4"/>'
           f'<text class="kp-cf-tag-l tag t2" x="578" y="{L2[-1][1]-16:.0f}" text-anchor="end">{esc(A["l2"])}</text>'
           f'<text class="kp-cf-tag-l tag t1" x="578" y="{L1[-1][1]+44:.0f}" text-anchor="end">{esc(A["l1"])}</text></svg>{ill}</div><!--/kit:lcat-->')
    res = (f'<!--kit:lres--><div class="lay lres" style="opacity:{o("lres")}"><div class="hdr"><span class="ttl">{esc(B["title"])}</span><span class="kp-stat-label">{esc(B["sub"])}</span></div>'
           f'<div class="kp-stat-row resrow">{_items(B, "")}</div>{ill}</div><!--/kit:lres-->')
    srch = (f'<!--kit:lsrch--><div class="lay lsrch" style="opacity:{oc}"><div class="hdr"><span class="ttl">{esc(C["title"])}</span></div>'
            f'<div class="kp-sf-bar sbar"><span class="kp-sf-lens"><svg width="24" height="24" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"><circle cx="7" cy="7" r="4.6"/><path d="M10.6 10.6L14 14"/></svg></span>'
            f'<span class="kp-sf-field"><span class="typed" style="clip-path:inset(0 {typed if oc else 100}% 0 0)">{esc(C["query"])}</span><i class="kp-sf-caret"></i></span></div>'
            f'<div class="res" style="opacity:{0 if init == "C0" else oc}">{av(layers, "sv", 84) or f'<span class="kp-initial" style="width:60px;height:60px;font-size:26px">{esc(C["initial"])}</span>'}'
            f'<div class="resx"><span class="rname">{esc(C["result"])}</span><span class="kp-stat-label">{esc(C["result_sub"])}</span>'
            f'<span class="kp-stat-note brands">{esc(C["brands"])}</span></div></div>{ill}</div><!--/kit:lsrch-->')
    out = f'<div class="face" id="{i}">{cat}{res}{srch}'
    if PF:   # creator profile (shot 17/18): Initial mark + name + handle, then THREE PStat figures with one hairline accent; nothing else (owner, 2026-12-10: restrained, not slop)
        out += (f'<!--kit:lprof--><div class="lay lprof" style="opacity:{o("lprof")}"><div class="pf-head">{av(layers, "pf-av") or f'<span class="kp-initial pf-av">{esc(PF["initial"])}</span>'}'
                f'<div class="pf-id"><span class="rname">{esc(PF["name"])}</span><span class="kp-stat-label">{esc(PF["handle"])}</span></div></div>'
                f'<div class="kp-stat-row resrow pf-stats">{_items(PF, "")}</div>{ill}</div><!--/kit:lprof-->')
    if S:   # C -> sold-out campaign cards (shot 18): the same PStat row as the results layer
        out += (f'<!--kit:lsold--><div class="lay lsold" style="opacity:{o("lsold")}"><div class="hdr"><span class="ttl">{esc(S["title"])}</span><span class="kp-stat-label">{esc(S["sub"])}</span></div>'
                f'<div class="kp-stat-row resrow">{_items(S, "")}</div>{ill}</div><!--/kit:lsold-->')
    if D:   # creator card (shot 21/23): TikTok Shop data is EXACT (plain figures, no range). Reads like a product popup: product thumbnails (prop pictures: layers D.thumbs) beside two PStat figures; reveal verbs thumbs/count/land/cat (pane.js) sync to the spoken line.
        th = ''.join(f'<img class="th th{n+1}" src="media/{t}" alt=""/>' for n, t in enumerate(D.get('thumbs', [])))
        gal = f'<div class="gal">{th[:th.index("<img", 1)] if th else ""}<div class="thc">{th[th.index("<img", 1):] if th else ""}</div></div>' if th else ''
        rows_ = ''.join(f'<div class="kp-stat-plain si r{n+1}"><span class="kp-stat-fig fw">{esc(f)}</span><div class="kp-stat-tag"><span class="kp-stat-label">{esc(l)}</span></div><span class="kp-stat-delta kp-stat-note">{esc(nt)}</span></div>' for n, (f, l, nt) in enumerate(zip(D['figs'], D['items'], D['notes'])))
        out += (f'<!--kit:lest--><div class="lay lest" style="opacity:{o("lest")}"><div class="hdr"><span class="ttl">{esc(D["title"])}</span><span class="kp-stat-label cat">{esc(D["cat"])}</span></div>'
                f'{gal}<div class="kp-stat-row resrow">{rows_}</div>{ill}</div><!--/kit:lest-->')
    if E:   # winning creatives ranked (shot 25): the same PStat row, rank numerals as the figures
        out += (f'<!--kit:lcre--><div class="lay lcre" style="opacity:{o("lcre")}"><div class="hdr"><span class="ttl">{esc(E["title"])}</span><span class="kp-stat-label">{esc(E["sub"])}</span></div>'
                f'<div class="kp-stat-row resrow">{_items(E, "")}</div>{ill}</div><!--/kit:lcre-->')
    return out + '</div>'

def f_ghost(i, G):
    """Pepper's-ghost marmalade jar: a lit-line cylinder (kit lit-line strokes + glow), body tint in the hologram accent, label band; `jarSet`/`spin` (pane.js) slide the meridians and the label across it so it TURNS. R = 70 local px (pane.js jarSet uses the same R)."""
    cx, R = 320, 70; mer = ''.join(f'<line class="mer kp-cf-zero" data-a="{a}" x1="{cx}" x2="{cx}" y1="150" y2="334"/>' for a in range(0, 360, 36))
    body = f'M {cx-R} 150 L {cx-R} 334 A {R} 13 0 0 0 {cx+R} 334 L {cx+R} 150'
    return (f'<div class="face ghost" id="{i}"><svg width="640" height="400" viewBox="0 0 640 400">'
            f'<path class="jfill" d="{body} A {R} 13 0 0 0 {cx-R} 150 Z" fill="var(--fx-up)" fill-opacity=".30"/><g class="mers">{mer}</g>'
            f'<g class="jline"><path class="jo kp-cf-lit fx-glow" pathLength="1" d="{body}" stroke-dasharray="1" stroke-dashoffset="0"/>'
            f'<ellipse class="jo kp-cf-lit fx-glow" pathLength="1" cx="{cx}" cy="150" rx="{R}" ry="13" stroke-dasharray="1" stroke-dashoffset="0"/>'
            f'<path class="jo kp-cf-lit fx-glow" pathLength="1" d="M {cx-48} 150 L {cx-48} 124 M {cx+48} 150 L {cx+48} 124" stroke-dasharray="1" stroke-dashoffset="0"/>'
            f'<path class="jo kp-cf-lit fx-glow" pathLength="1" d="M {cx-52} 124 L {cx-52} 94 A 52 10 0 0 1 {cx+52} 94 L {cx+52} 124 A 52 10 0 0 1 {cx-52} 124 Z" stroke-dasharray="1" stroke-dashoffset="0"/></g>'
            f'<g class="jlabw"><g class="jlab"><rect class="jlr kp-cf-median" x="-42" y="206" width="84" height="84" fill="none"/><text class="jlt kp-cf-tag-l" x="0" y="242" text-anchor="middle">{esc(G["l1"])}</text>'
            f'<text class="jlt kp-cf-tag-l" x="0" y="266" text-anchor="middle">{esc(G["l2"])}</text></g></g></svg></div>')

def f_sign(i, G):
    """the gas sign: unlit-tube letters that glow amber, each a span so it can die on its own (flickerOut)"""
    ln = lambda s: ''.join(f'<span class="gl">{c}</span>' for c in s)
    return f'<div class="face sgn" id="{i}"><div class="halo"></div><div class="sl l1">{ln(G["line1"])}</div><div class="sl l2">{ln(G["line2"])}</div></div>'

def lightfx(geo, st, kind='pane', box=None):
    """beam + bloom for the one rise; a flat wide radial POOL of light under the pane (class spill is what the rise fades in), never a blob on a person"""
    if kind == 'ghost':   # no beam: a bloom at the jar's base and a RADIAL pool of light around the jar (a ghost floats in the glass, there is no surface under it)
        p = st['pool']; w = 140*p['width_x']; h = 300
        return (f'<div class="lightfx"><div class="spill pool" style="left:{320-w/2:.0f}px;top:{215-h/2:.0f}px;width:{w:.0f}px;height:{h}px;'
                f'background:radial-gradient(ellipse closest-side at 50% 50%,rgba(255,190,110,{p["core"]}) 0%,rgba(255,170,90,{p["mid"]}) 40%,rgba(255,150,80,0) 100%)"></div>'
                f'<div class="beam" style="display:none"></div><div class="bloom" style="left:210px;top:305px;width:220px;height:60px"></div></div>')
    x0, y0, x1, y1, pw, ph, gy, sr = geo; sc = 640/(x1-x0); gx = (pw/2-x0)*sc; gyl = 400+(ph*gy-y1)*sc
    bw = pw*.8*sc; bh = gyl-400+30
    bl = f'<div class="beam" style="left:{gx-bw/2:.0f}px;top:370px;width:{bw:.0f}px;height:{bh:.0f}px;clip-path:polygon(15% 100%,85% 100%,100% 0,0 0)"></div>'
    bloom = f'<div class="bloom" style="left:{gx-bw*.6:.0f}px;top:{gyl-40:.0f}px;width:{bw*1.2:.0f}px;height:80px"></div>'
    p = st['pool']; w = (box['w'] if box else 640)*p['width_x']; cy = min(gyl-p['above_glass_px'], (box['top']+box['h'] if box else 400)+p['max_below_pane_px'])   # box = a pane that fills a glass bigger than 640x400 local px (map key `fit`): the pool follows the glass, not the 640 frame
    pool = (f'<div class="spill pool" style="left:{gx-w/2:.0f}px;top:{cy-p["height_px"]/2:.0f}px;width:{w:.0f}px;height:{p["height_px"]}px;'
            f'background:radial-gradient(ellipse closest-side at 50% 50%,rgba(255,190,110,{p["core"]}) 0%,rgba(255,170,90,{p["mid"]}) 40%,rgba(255,150,80,0) 100%)"></div>')
    return f'<div class="lightfx">{pool}{bl}{bloom}</div>'

def pane(key, H, start, dur, face, st, geo, kind='pane', box=None, timed=True):   # timed=False: the wrapper carries NO data-start (a timed <video> inside a timed wrapper = lint error video_nested_in_timed_element); build.panes_and_js then shows/hides it from the paused timeline
    iv = ''.join(f'--m{j}:{v:.7g};' for j, v in enumerate(H[:8]))
    tm = f'class="clip pa" style="{iv}" data-start="{start:.3f}" data-duration="{dur:.3f}" data-track-index="5"' if timed else f'class="pa" style="{iv}"'
    return (f'<div id="{key}" {tm}>{lightfx(geo, st, kind, box) if kind != 'sign' else ''}<div class="pi" id="{key}_pi">'
            f'<div class="rot" id="{key}_rot"><div class="glass"><div class="gm">{face}<div class="sweep"></div></div></div></div></div></div>')   # sweep, gm, glass, rot, pi, pa

def css(st, extra_shots=''):
    f = st['feather_pct']; ease = lambda d: ','.join(f'rgba(0,0,0,{a}) {p*f:.1f}%' for a, p in ((.10, .2), (.45, .525), (.85, .825)))
    def band(dirn):
        lo = ease(0); hi = ','.join(f'rgba(0,0,0,{a}) {100-p*f:.1f}%' for a, p in ((.85, .825), (.45, .525), (.10, .2)))
        return f'linear-gradient(to {dirn},transparent 0,{lo},#000 {f}%,#000 {100-f}%,{hi},transparent 100%)'
    c = (DATA / 'pane.css').read_text().replace('__FEATHER_X__', band('right')).replace('__FEATHER_Y__', band('bottom'))
    c = c.replace('__CONTENT_SCALE__', str(st['content_scale'])).replace('__L1__', str(st['drawn_line']['l1_stroke'])).replace('__L2__', str(st['drawn_line']['l2_stroke']))
    av_ = st['avatar']; c = c.replace('__AV_GLOW__', str(av_['glow'])).replace('__AV_BFADE__', str(av_['bottom_fade'])).replace('__AV_TINT__', str(av_['tint_mix'])).replace('__AV_SCAN__', str(av_['scan_opacity'])).replace('__AV_PITCH__', str(av_['scan_pitch_px'])).replace('__AV_RIM__', str(av_['rim']))
    c = c.replace('__OP_BODY__', str(st['opacity']['body'])).replace('__OP_MEDIA__', str(st['opacity']['media'])).replace('__OP_TEXT__', str(st['opacity']['text']))
    co = st['colour']; c = c.replace('__INK_SOFT__', co['ink_soft']).replace('__INK__', co['ink']).replace('__ACCENT_GLOW__', co['accent_glow']).replace('__ACCENT__', co['accent']).replace('__SCRIM_K__', f"{co['scrim']['opacity_max']/0.6:.4f}").replace('__SCRIM__', co['scrim']['color'])
    kit = ''.join((DATA / 'kit' / 'css' / n).read_text() + '\n' for n in ('parts.css', 'stat.css', 'crowd-fan.css', 'search-field.css'))
    tok = (DATA / 'kit' / 'tokens.css').read_text().replace(':root:root{', '.pa{')
    return tok + kit + c + extra_shots

def runtime_js(st, arc):
    return f'const HS={json.dumps(st)};\n' + (DATA / 'pane.js').read_text().replace('__ARC__', json.dumps(arc))

def curves_for(st, layers):
    n = st['drawn_line']['points']; A = layers['A']
    L1 = series(A.get('seed1', 7), 330, 208, 1.15, 2.2, n); L2 = series(A.get('seed2', 19), 332, 120, 1.9, 3.0, n)
    return (L1, L2, spline(L1), spline(L2)), {'1': arc_table(L1), '2': arc_table(L2)}


# ---------- FLY: a pane that leaves its anchor and travels toward the camera (owner, 2026-12-10, J shot 14: "move to show the search toward audience and Mira, like a game") ----------
def _solve(A, b):
    n = len(b); M = [r[:] + [b[i]] for i, r in enumerate(A)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(M[r][i])); M[i], M[p] = M[p], M[i]
        for r in range(n):
            if r != i:
                f = M[r][i] / M[i][i]; M[r] = [x - f * y for x, y in zip(M[r], M[i])]
    return [M[i][n] / M[i][i] for i in range(n)]
def homography(src, dst):
    """3x3 H (h8 = 1) mapping 4 src points to 4 dst points"""
    A = []; b = []
    for (x, y), (u, v) in zip(src, dst):
        A.append([x, y, 1, 0, 0, 0, -u*x, -u*y]); b.append(u); A.append([0, 0, 0, x, y, 1, -v*x, -v*y]); b.append(v)
    h = _solve(A, b); return [h[0:3], h[3:6], [h[6], h[7], 1.0]]
def apply_h(H, p):
    x, y = p; w = H[2][0]*x + H[2][1]*y + H[2][2]; return ((H[0][0]*x + H[0][1]*y + H[0][2]) / w, (H[1][0]*x + H[1][1]*y + H[1][2]) / w)
EASES = {'power2.inOut': lambda s: 2*s*s if s < .5 else 1 - (-2*s + 2)**2 / 2, 'power3.inOut': lambda s: 4*s**3 if s < .5 else 1 - (-2*s + 2)**3 / 2, 'sine.inOut': lambda s: -(math.cos(math.pi*s) - 1) / 2}
def fly_rows(rows, fly, t_shot0, loc=((0, 0), (640, 0), (640, 400), (0, 400))):
    """rows = tracked rows of the shot (t = take seconds, pc = the pane's 4 corners on screen, H = local 640x400 -> screen). From fly['at'] (s after the shot start) over fly['dur'] the pane's corners are blended
    from where the static-anchor track puts them to a PARKED face-on rectangle `to` {cx,cy,w} (aspect 640:400, so the scale is uniform, never stretched). The parked rectangle is carried by the same camera motion as the wall
    (quad-to-quad homography of the tracked pane at f0 -> now), so after the flight it still tracks the static anchors. Before `at` rows are untouched (the hold)."""
    to = fly['to']; w = to['w']; h = w * 400 / 640; T0 = [(to['cx']-w/2, to['cy']-h/2), (to['cx']+w/2, to['cy']-h/2), (to['cx']+w/2, to['cy']+h/2), (to['cx']-w/2, to['cy']+h/2)]
    ease = EASES[fly.get('ease', 'power2.inOut')]; pc0 = [tuple(p) for p in rows[0]['pc']]; out = []
    for r in rows:
        s = (r['t'] - t_shot0 - fly['at']) / fly['dur']
        if s <= 0: out.append(r); continue
        e = ease(min(1.0, s)); pc = [tuple(p) for p in r['pc']]; G = homography(pc0, pc); T = [apply_h(G, p) for p in T0]
        nc = [(a[0] + (b[0]-a[0])*e, a[1] + (b[1]-a[1])*e) for a, b in zip(pc, T)]; Hn = homography(loc, nc)
        out.append(dict(r, H=[Hn[0][0], Hn[0][1], Hn[0][2], Hn[1][0], Hn[1][1], Hn[1][2], Hn[2][0], Hn[2][1], 1.0], pc=[list(p) for p in nc]))
    return out

def kf_json(track_rows):
    r = track_rows; rows = r[::2] + ([r[-1]] if len(r) % 2 == 0 else [])
    return json.dumps([[round(x['t'], 3), [float(f'{v:.7g}') for v in x['H'][:8]]] for x in rows])

def events_js(key, ev, t0):
    """map one shot's events (offsets in seconds from the shot start) to runtime calls; t0 = the shot's start on THIS timeline"""
    out = []
    for e in ev:
        a = e.get('at', 0); t = t0 + a; d = e['do']
        if d == 'rise':
            out.append(f"rise('{key}',{t:.3f},{e['dur']},null,{e.get('hang_to', 6)},{str(e.get('no_brightness', False)).lower()},{e.get('opacity', 'null')});")
            if 'fade_light_at' in e: out.append(f"fadeLight('{key}',{t0+e['fade_light_at']:.3f});")
        elif d == 'draw':
            (a1, d1), (a2, d2), (g1, g2) = e['l1'], e['l2'], e['tags']
            out.append(f"gsap.set('#{key} .l1,#{key} .l2',{{strokeDashoffset:1}}); gsap.set('#{key} .dot',{{opacity:0}});")
            out.append(f"drawLine('{key}',1,{t0+a1:.3f},{d1}); drawLine('{key}',2,{t0+a2:.3f},{d2});")
            out.append(f"gsap.set('#{key} .tag',{{opacity:0}}); tl.to('#{key} .t1',{{opacity:1,duration:.3}},{t0+g1:.3f}).to('#{key} .t2',{{opacity:1,duration:.3}},{t0+g2:.3f});")
        elif d == 'open': out.append(f"openNow('{key}');")
        elif d == 'show': out.append(f"showNow('{key}',{e.get('opacity', 1)});")
        elif d == 'typeC': out.append(f"typeC('{key}',{t:.3f});")
        elif d == 'leanCS': out.append(f"leanCS('{key}',{t:.3f});")
        elif d == 'rows': out.append(f"rows('{key}',{t:.3f});")
        elif d == 'stats': out.append(f"stats('{key}',{t:.3f}" + (f",'{e['layer']}'" if 'layer' in e else '') + ");")   # layer: which layer's .si/.fw land (default lprof)
        elif d == 'thumbs': out.append(f"thumbs('{key}',{t:.3f});")
        elif d == 'count': out.append(f"countUp('{key}',{t:.3f},{e['dur']},{e.get('row', 1)},{e['to']});")
        elif d == 'land': out.append(f"landRow('{key}',{t:.3f},{e.get('row', 2)});")
        elif d == 'cat': out.append(f"landCat('{key}',{t:.3f});")
        elif d == 'hide': out.append(f"hideRows('{key}',{e['rows']},{str(e.get('cat', False)).lower()},{str(e.get('thumbs', False)).lower()});")
        elif d == 'jarDraw': out.append(f"jarDraw('{key}',{t:.3f},{e['dur']});")
        elif d == 'spin': out.append(f"spin('{key}',{t:.3f},{t+e['dur']:.3f},{e['a0']},{e['a1']});")
        elif d == 'flickerOut': out.append(f"flickerOut('{key}',{t:.3f},{e['dur']});")
        elif d == 'leanAB': out.append(f"leanAB('{key}',{t:.3f});")
        elif d == 'leanBC': out.append(f"leanBC('{key}',{t:.3f});")
        else: raise SystemExit(f'holo: unknown event verb {d}')
    return '\n'.join(out)

def shot_css(m, shots):
    """per-shot box (glass rectangle on the tracked plane) and Wan face geometry, from holo-map.json"""
    out = ''
    for k, s in shots.items():
        if 'box' in s: b = s['box']; out += f"#{k} .glass{{inset:auto;left:{b['left']}px;top:{b['top']}px;width:{b['w']}px;height:{b['h']}px}}\n"
        if s.get('kind') == 'ghost': out += f"#{k} .gm{{background:none}}\n#{k} .gm::after{{display:none}}\n"   # a lit prop, not a glass pane: no dark body, no scanlines
        if 'css' in s: out += s['css'].replace('#K', '#' + k) + '\n'   # free per-shot CSS ('#K' = this shot's pane id)
        if 'wan' in s:
            w = s['wan']; out += f"#{k} .wan{{left:{w['left']}px;top:{w['top']}px;width:{w['w']}px;height:{w['h']}px;object-fit:fill}}\n#{k} .gm::after{{display:none}}\n"
    return out
