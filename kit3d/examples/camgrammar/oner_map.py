#!/usr/bin/env python3
"""Top-down path map of the camera-grammar ONER, drawn from the BUILT numbers (animatic.json shots + oner.json tracks), so it cannot disagree
with the frames.   python3 -I kit3d/examples/camgrammar/oner_map.py [PROJECT_DIR] [OUT.png]     (PIL only; called by oner_gallery.py)"""
import os, sys, json, math
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
PROJ = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "projects", "2026-12-11-camgrammar-oner")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "research", "camera-grammar", "img", "oner-path.png")
cfg = json.load(open(os.path.join(PROJ, "assets", "blockout", "animatic.json"))); on = json.load(open(os.path.join(PROJ, "assets", "blockout", "oner.json")))
X0, X1, Y0, Y1, S, PAD, LEG = -16.2, 5.2, -4.9, 4.9, 56, 24, 300            # world window (m), px per m, margin, legend height
W, H = int((X1 - X0) * S) + 2 * PAD, int((Y1 - Y0) * S) + 2 * PAD + LEG
def px(x, y): return (PAD + (x - X0) * S, PAD + (Y1 - y) * S)               # NORTH up
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
def F(n, bold=False):
    try: return ImageFont.truetype(FONT.replace("Sans.ttf", "Sans-Bold.ttf") if bold else FONT, n)
    except OSError: return ImageFont.load_default()
SEGC = ["#4e79a7", "#f28e2b", "#59a14f", "#b07aa1", "#e15759", "#76b7b2", "#edc948", "#9c755f", "#ff9da7"]   # segment 1..9
HERO, RIVAL, INK, MUTE = "#1d3557", "#9d0208", "#222222", "#8a8a8a"
im = Image.new("RGB", (W, H), "#f4f1ea"); d = ImageDraw.Draw(im)
def rect(x0, y0, x1, y1, **kw): a, b = px(x0, y1), px(x1, y0); d.rectangle([a, b], **kw)
# street: facades, pavements, kerbs, the Emporium opening, the fence posts, the puddle
rect(X0, -4.8, X1, -4.5, fill="#b9a89a"); rect(X0, 4.5, -1.6, 4.8, fill="#b9a89a"); rect(1.6, 4.5, X1, 4.8, fill="#b9a89a")
rect(-1.6, 4.55, 1.6, 4.7, fill="#cfe3ea", outline="#7a9aa6"); d.text(px(-1.5, 4.45), "Emporium front (the gate)", fill=MUTE, font=F(13))
rect(X0, -3.05, X1, -2.95, fill="#d8d2c6"); rect(X0, 2.95, X1, 3.05, fill="#d8d2c6")
d.text(px(X0 + 0.15, -4.05), "south facade", fill=MUTE, font=F(13)); d.text(px(X0 + 0.15, 4.4), "north facade", fill=MUTE, font=F(13))
for x in on["fence"]["x"]:
    c = px(x, on["fence"]["y"]); d.ellipse([c[0] - 5, c[1] - 5, c[0] + 5, c[1] + 5], fill="#555555")
d.text(px(on["fence"]["x"][0] + 0.2, on["fence"]["y"] - 0.15), "lamp row ('fence')", fill=MUTE, font=F(13))
M = on["M"]; rect(M[0] - 0.65, M[1] - 0.45, M[0] + 0.65, M[1] + 0.45, fill="#cfe3ea"); d.text(px(M[0] - 0.5, M[1] - 0.5), "puddle / M", fill=MUTE, font=F(12))
# men's tracks (thin, with second ticks every 5 s)
def poly(pts, col, w): d.line([px(*p) for p in pts], fill=col, width=w, joint="curve")
for key, col, lab in (("hero", HERO, "hero (Theo)"), ("rival", RIVAL, "rival (Mira)")):
    tr = on["tracks"][key]; poly([p[1:3] for p in tr], col, 3)
    for p in tr:
        if abs(p[0] % 5) < 1e-6:
            c = px(p[1], p[2]); d.ellipse([c[0] - 4, c[1] - 4, c[0] + 4, c[1] + 4], fill=col)
            if p[0] in (0, 15, 30, 45) or (key == "hero" and p[0] == 10): d.text((c[0] + 5, c[1] - 16 if key == "rival" else c[1] + 3), f"{p[0]:g}s", fill=col, font=F(12))
s = on["tracks"]["hero"][0]; d.text((px(s[1], s[2])[0] - 4, px(s[1], s[2])[1] - 20), "hero (Theo) 0s", fill=HERO, font=F(13, True))
e = on["tracks"]["hero"][-1]; d.text((px(e[1], e[2])[0] - 128, px(e[1], e[2])[1] + 4), "hero stands", fill=HERO, font=F(13, True))
e = on["tracks"]["rival"][-1]; d.text((px(e[1], e[2])[0] + 10, px(e[1], e[2])[1] - 6), "rival falls 36s", fill=RIVAL, font=F(13, True))
s = on["tracks"]["rival"][0]; d.text((px(s[1], s[2])[0] - 150, px(s[1], s[2])[1] - 8), "rival (Mira) 0s", fill=RIVAL, font=F(13, True))
sd = px(*on["sword_drop"]); d.line([sd[0] - 10, sd[1] + 5, sd[0] + 10, sd[1] - 5], fill=RIVAL, width=3)
# camera path: sample every engine shot like the animatic (smoothstep, true arc for the orbit)
def ease(u): return u * u * (3 - 2 * u)
def campos(sh, u):
    e = ease(u); p = [sh["p0"][i] + (sh["p1"][i] - sh["p0"][i]) * e for i in range(3)]; o = sh.get("orbit")
    if o: a = math.radians(o["a0"] + (o["a1"] - o["a0"]) * e); p = [o["c"][0] + o["r"] * math.cos(a), o["c"][1] + o["r"] * math.sin(a), p[2]]
    return p
def camaim(sh, u): e = ease(u); return [sh["t0"][i] + (sh["t1"][i] - sh["t0"][i]) * e for i in range(3)]
seg_of = {str(n): s["seg"] for s in on["segments"] for n, a, b in s["shots"]}
for n, sh in sorted(cfg["shots"].items(), key=lambda kv: int(kv[0])):
    col = SEGC[seg_of[n] - 1]; pts = [campos(sh, i / 40)[:2] for i in range(41)]; poly(pts, col, 7)
    for u in (0.0, 1.0):                                                      # aim tick at each end of the shot (direction of view)
        p, a = campos(sh, u), camaim(sh, u); L = math.hypot(a[0] - p[0], a[1] - p[1]) or 1
        q = (p[0] + (a[0] - p[0]) / L * 0.9, p[1] + (a[1] - p[1]) / L * 0.9); d.line([px(*p[:2]), px(*q)], fill=col, width=2)
for s in on["segments"]:                                                      # segment number on its path middle
    n0 = str(s["shots"][0][0]); sh = cfg["shots"][n0]; p = campos(sh, 0.5)[:2]
    c = px(*p); r = 13; off = {4: (-24, 14), 7: (16, 0), 8: (14, -30), 6: (0, -30), 5: (-30, 0), 1: (0, 16), 2: (0, 18), 3: (-6, 18), 9: (18, 0)}.get(s["seg"], (0, 0))
    c = (c[0] + off[0], c[1] + off[1]); d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=SEGC[s["seg"] - 1], outline="white", width=2)
    d.text((c[0] - 5, c[1] - 9), str(s["seg"]), fill="white", font=F(15, True))
# boundaries: lens steps (small square) and the two hidden joins (star + label); film start and end
def bpos(t):
    for n, sh in cfg["shots"].items():
        s = next(x for x in on["segments"] if any(str(k) == n for k, *_ in x["shots"])); a, b = [ (a, b) for k, a, b in s["shots"] if str(k) == n][0]
        if abs(a - t) < 1e-6: return campos(sh, 0.0)
    return None
for t in on["lens_steps"]:
    p = bpos(t)
    if p: c = px(*p[:2]); d.rectangle([c[0] - 6, c[1] - 6, c[0] + 6, c[1] + 6], outline=INK, width=2)
for j in on["joins"]:
    p = bpos(j["t"]); c = px(*p[:2]); pts = []
    for k in range(10):
        r = 15 if k % 2 == 0 else 6; a = math.radians(-90 + k * 36); pts.append((c[0] + r * math.cos(a), c[1] + r * math.sin(a)))
    d.polygon(pts, fill="#111111"); d.text((c[0] + 12, c[1] + 6), f"{j['name']} {j['t']:g}s", fill=INK, font=F(14, True))
for k, v in on["crossings"].items():
    c = px(*v["at"][:2]); d.line([c[0] - 7, c[1] - 7, c[0] + 7, c[1] + 7], fill=INK, width=3); d.line([c[0] - 7, c[1] + 7, c[0] + 7, c[1] - 7], fill=INK, width=3)
    d.text((c[0] - 70, c[1] + 8) if k == "lantern" else (c[0] - 62, c[1] - 26), f"{k} {v['t']:g}s", fill=INK, font=F(12))
c0 = px(*cfg["shots"]["1"]["p0"][:2]); d.ellipse([c0[0] - 8, c0[1] - 8, c0[0] + 8, c0[1] + 8], outline=INK, width=3); d.text((c0[0] + 10, c0[1] - 6), "camera 0s", fill=INK, font=F(13, True))
ce = px(*cfg["shots"][str(len(cfg["shots"]))]["p1"][:2]); d.rectangle([ce[0] - 8, ce[1] - 8, ce[0] + 8, ce[1] + 8], fill=INK); d.text((ce[0] + 10, ce[1] - 6), "camera 45s (hold)", fill=INK, font=F(13, True))
# scale bar + north
sb = px(X1 - 3.3, Y0 + 0.15); d.line([sb, (sb[0] + 2 * S, sb[1])], fill=INK, width=3); d.text((sb[0], sb[1] - 18), "2 m", fill=INK, font=F(12))
nn = px(X1 - 0.6, Y0 + 0.3); d.line([nn, (nn[0], nn[1] - 30)], fill=INK, width=3); d.text((nn[0] - 5, nn[1] - 48), "N", fill=INK, font=F(14, True))
# legend
y = H - LEG + 6; d.text((PAD, y), "ONER: one 45 s camera path, london_street, plan view (metres, NORTH up). Thick = camera by segment; tick = view direction at each shot end.", fill=INK, font=F(14, True))
y += 26
for s in on["segments"]:
    col = SEGC[s["seg"] - 1]; cy = y + (s["seg"] - 1) * 19
    d.rectangle([PAD, cy + 3, PAD + 26, cy + 14], fill=col)
    d.text((PAD + 34, cy), f"{s['seg']}  {s['t_start']:g}-{s['t_end']:g} s  {s['lens_mm']} mm", fill=INK, font=F(13, True))
    d.text((PAD + 170, cy), f"{s['name']}: {s['move']}", fill=INK, font=F(13))
y += 9 * 19 + 6
d.text((PAD, y), "Black star = hidden join (A 15 s dark crossing, B 30 s lens step on the clash). Open square = lens step (12, 22, 27, 30, 36, 41 s). "
                 "X = an extra crosses 1 m in front of the lens.", fill=INK, font=F(13))
d.text((PAD, y + 20), "Blue = hero track, red = rival track, dots every 5 s. The camera stays on ONE side of the hero->rival line (his right) from 15 s on; "
                      "at 15-22 s camera and men circle together.", fill=INK, font=F(13))
d.text((PAD, y + 40), "Drawn by kit3d/examples/camgrammar/oner_map.py from animatic.json + oner.json (the same numbers the frames are rendered from).", fill=MUTE, font=F(12))
im = im.quantize(colors=64, method=Image.Quantize.MEDIANCUT); os.makedirs(os.path.dirname(OUT), exist_ok=True); im.save(OUT, optimize=True)
print(f"path map {os.path.relpath(OUT, ROOT)} {W}x{H} {os.path.getsize(OUT) // 1024} KB")
