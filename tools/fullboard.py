#!/usr/bin/env python3
"""fullboard.py - ONE storyboard image with EVERY brief shot in order: drawn panels cut from the B&W sheets and the real
screens (inserts, end card) interleaved where the edit puts them. Free, local (PIL).
owner, 2026-12-05 ("wrong tho - check intercut skills"): a board that shows only the drawn panels hides the intercut;
this one shows question -> real screen -> reaction as the viewer will see it.

  python3 -I tools/fullboard.py SLUG [--cols 9]      -> projects/SLUG/storyboard/00-board-full.png (sorts first on the review page)

Reads: shotcheck --json (shot n, seconds, group, picture, voice), prompts/storyboard.md '## Panel map' (panel -> sheet; the
panel's slot on its sheet = its order among that sheet's rows), storyboard/sheet<k>_*.png (equal-width panels side by side
under a number band), edit/inserts.json {"<n>": {"file": path, "box": [x,y,w,h], "scale": 2, "label": ...}} for real
screens (no file yet = a labelled REAL READ placeholder, filled in when the captures exist).
Also prints the intercut check: two real screens in a row is an error (weave-film)."""
import os, sys, json, re, glob, subprocess, textwrap
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
slug = sys.argv[1]; cols = int(sys.argv[sys.argv.index("--cols") + 1]) if "--cols" in sys.argv else 9
P = os.path.join(HERE, "..", "projects", slug)
rows = json.loads(subprocess.run([sys.executable, "-I", os.path.join(HERE, "shotcheck.py"), slug, "--json"], capture_output=True, text=True).stdout)["rows"]
sb = open(os.path.join(P, "prompts", "storyboard.md"), encoding="utf-8").read()
pmap = {int(m.group(1)): int(m.group(2)) for m in re.finditer(r"^\|\s*(\d+)\s*\|[^\n]*\|\s*(\d+)\s*\|\s*$", sb, re.M)}
slots = {}
for n in sorted(pmap): slots.setdefault(pmap[n], []).append(n)
ip = os.path.join(P, "edit", "inserts.json"); ins = json.load(open(ip)) if os.path.exists(ip) else {}
def font(sz, bold=True):
    f = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    return ImageFont.truetype(f, sz) if os.path.exists(f) else ImageFont.load_default()
PW, PH, TOP, CAP, GAP = 240, 520, 46, 92, 14
COL = {"A": (58, 91, 217), "B": (108, 123, 214), "C": (201, 134, 58), "I": (20, 26, 33)}
sheets = {}
def sheet_img(k):
    if k not in sheets:
        fs = sorted(glob.glob(os.path.join(P, "storyboard", f"sheet{k}_*.png")))
        if not fs: sys.exit(f"no storyboard/sheet{k}_*.png for panel(s) {slots.get(k)}")
        im = Image.open(fs[0]).convert("RGB"); g = im.convert("L"); W, H = im.size
        dark = sum(im.getpixel((W // 2, 3))) / 3 < 128; band = int(H * 0.072)
        for y in range(int(H * 0.04), int(H * 0.25)):
            hits = sum(1 for x in range(0, W, 4) if (g.getpixel((x, y)) > 170 if dark else g.getpixel((x, y)) < 90))
            if hits > 0.5 * (W / 4): band = y; break
        sheets[k] = (im, band)
    return sheets[k]
def edges(k, n):
    """Real panel borders: gpt sheets draw uneven widths (The Bridge sheet 1: 307/244/238/266/256 px), so an equal split
    shows slivers of the neighbour. Find the brightest/darkest full-height gutter column near each equal split."""
    im, band = sheet_img(k); g = im.convert("L"); W, H = im.size; w = W / n
    ys = range(band + 10, H - 10, 6)
    def gut(x):  # share of rows where column x is gutter-white or border-black
        return sum(1 for y in ys if g.getpixel((x, y)) > 225 or g.getpixel((x, y)) < 25) / len(ys)
    cuts = [0]
    for j in range(1, n):
        lo, hi = int(j * w - w * 0.3), int(j * w + w * 0.3)
        best = max(range(lo, hi), key=lambda x: (gut(x), -abs(x - j * w)))
        cuts.append(best if gut(best) > 0.85 else int(j * w))
    return cuts + [W]
def drawn(n):
    k = pmap[n]; im, band = sheet_img(k); W, H = im.size; i = slots[k].index(n)
    c = edges(k, len(slots[k])); m = int((c[i + 1] - c[i]) * 0.02)
    return im.crop((c[i] + m, band + 2, c[i + 1] - m, H - 2))
def real(r):
    spec = ins.get(str(r["n"]), {}); panel = Image.new("RGB", (PW, PH), (13, 38, 44)); d = ImageDraw.Draw(panel)
    if spec.get("file") and os.path.exists(os.path.expanduser(spec["file"])):
        im = Image.open(os.path.expanduser(spec["file"])).convert("RGB"); sc = spec.get("scale", 2)
        if spec.get("box"):
            bx, by, bw, bh = spec["box"]; pad = spec.get("pad", 40)
            im = im.crop((max(0, (bx - pad) * sc), max(0, (by - pad) * sc), (bx + bw + pad) * sc, (by + bh + pad) * sc))
        im.thumbnail((PW - 20, PH - 80)); panel.paste(im, ((PW - im.width) // 2, (PH - im.height) // 2))
    else:
        y = 80
        for ln in textwrap.wrap(spec.get("label") or r["pic"], 22)[:14]: d.text((16, y), ln, fill=(230, 236, 233), font=font(16, False)); y += 22
        d.text((16, PH - 40), "capture at the edit stage", fill=(255, 183, 102), font=font(14, False))
    d.rectangle((10, 10, 150, 38), fill=(255, 183, 102)); d.text((18, 15), "REAL READ" if r["n"] != rows[-1]["n"] else "END CARD", fill=(20, 26, 33), font=font(16))
    return panel
n_rows = -(-len(rows) // cols); W = GAP + cols * (PW + GAP); H = n_rows * (TOP + PH + CAP + GAP) + GAP
board = Image.new("RGB", (W, H), (246, 245, 241)); d = ImageDraw.Draw(board); errs = []
for i, r in enumerate(rows):
    x = GAP + (i % cols) * (PW + GAP); y = GAP + (i // cols) * (TOP + PH + CAP + GAP)
    d.rectangle((x, y, x + PW, y + 6), fill=COL.get(r["g"], (0, 0, 0)))
    d.text((x, y + 12), f'{r["n"]}', fill=(20, 20, 20), font=font(24)); d.text((x + 44, y + 18), f'{r["a"]:g}-{r["b"]:g} s · {"REAL" if r["g"] == "I" else "AI " + r["g"]}', fill=(90, 90, 90), font=font(14, False))
    if r["g"] == "I": p = real(r)
    elif r["n"] in pmap: p = drawn(r["n"]); p.thumbnail((PW, PH)); q = Image.new("RGB", (PW, PH), (255, 255, 255)); q.paste(p, ((PW - p.width) // 2, (PH - p.height) // 2)); p = q
    else: p = Image.new("RGB", (PW, PH), (255, 230, 230)); errs.append(f"shot {r['n']}: no panel in the map")
    board.paste(p, (x, y + TOP)); d.rectangle((x, y + TOP, x + PW, y + TOP + PH), outline=(40, 40, 40), width=2)
    said = " · ".join(v["text"] for v in r.get("voice", []) if v["kind"] in ("TAKE", "VO", "CARD"))
    for k, ln in enumerate(textwrap.wrap(said, 26)[:4]): d.text((x, y + TOP + PH + 8 + k * 20), ln, fill=(30, 30, 30), font=font(15, False))
    if i and r["g"] == "I" and rows[i - 1]["g"] == "I": errs.append(f"shots {rows[i-1]['n']}-{r['n']}: two real screens in a row")
out = os.path.join(P, "storyboard", "00-board-full.png"); board.save(out)
print(f"wrote {out} ({len(rows)} panels, {sum(1 for r in rows if r['g'] == 'I')} real)")
for e in errs: print("ERROR:", e)
sys.exit(1 if errs else 0)
