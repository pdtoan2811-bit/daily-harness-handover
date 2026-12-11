#!/usr/bin/env python3
"""realboard.py - the REAL track of the storyboard (rv-storyboard 2a, two-track board). Free, local.

  python3 -I tools/realboard.py SLUG     -> projects/SLUG/storyboard/real-<first>-<last>.png, one sheet per run of
                                            consecutive real-page shots (grp I), panels numbered by brief shot

Generated panels come from the B&W sheets; real-page shots (captures, end card) are never drawn by an image model,
so they are composed here from edit/inserts.json crops, each with its shot number, time, line and source.
owner, 2026-12-04: "why missing 5 6 7 8?" - a board must show EVERY shot of the brief, in order."""
import os, sys, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import hconf
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
slug = sys.argv[1]; P = os.path.join(HERE, "..", "projects", slug)
rows = json.loads(subprocess.run([sys.executable, "-I", os.path.join(HERE, "shotcheck.py"), slug, "--json"], capture_output=True, text=True).stdout)["rows"]
ins = json.load(open(os.path.join(P, "edit", "inserts.json")))
def font(sz):
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"):
        if os.path.exists(f): return ImageFont.truetype(f, sz)
    return ImageFont.load_default()
runs, cur = [], []
for r in rows:
    if r["g"] == "I": cur.append(r)
    elif cur: runs.append(cur); cur = []
if cur: runs.append(cur)
PW, PH, TOP, CAP = 300, 534, 70, 150
for run in runs:
    W = 30 + len(run) * (PW + 30); H = TOP + PH + CAP
    sheet = Image.new("RGB", (W, H), (245, 243, 238)); d = ImageDraw.Draw(sheet)
    for k, r in enumerate(run):
        x = 30 + k * (PW + 30); n = r["n"]
        d.text((x + PW // 2 - 20, 14), str(n), fill=(20, 20, 20), font=font(40))
        panel = Image.new("RGB", (PW, PH), (13, 38, 44))
        spec = ins.get(str(n), {})
        if spec.get("file"):
            im = Image.open(os.path.expanduser(spec["file"])).convert("RGB"); sc = spec.get("scale", 2)
            if spec.get("box"):
                bx, by, bw, bh = spec["box"]; pad = spec.get("pad", 40)
                im = im.crop((max(0, (bx - pad) * sc), max(0, (by - pad) * sc), (bx + bw + pad) * sc, (by + bh + pad) * sc))
            im.thumbnail((PW - 30, PH - 120)); panel.paste(im, ((PW - im.width) // 2, (PH - im.height) // 2))
        else:
            pd = ImageDraw.Draw(panel); pd.text((30, PH // 2 - 40), "Read the tell.", fill=(243, 239, 230), font=font(30)); pd.text((30, PH // 2 + 5), hconf.brand()["domain"], fill=(255, 183, 102), font=font(30))
        pd = ImageDraw.Draw(panel); pd.rectangle((14, 14, 200, 46), fill=(255, 183, 102)); pd.text((22, 20), "REAL READ", fill=(20, 26, 33), font=font(20))
        sheet.paste(panel, (x, TOP)); d.rectangle((x, TOP, x + PW, TOP + PH), outline=(30, 30, 30), width=2)
        txt = f'{r["a"]:g}-{r["b"]:g} s · {spec.get("label", "end card")}'
        line = r["line"].strip('"')
        d.text((x, TOP + PH + 12), txt[:44], fill=(60, 60, 60), font=font(16)); d.text((x, TOP + PH + 40), line[:30], fill=(20, 20, 20), font=font(20)); d.text((x, TOP + PH + 68), line[30:60], fill=(20, 20, 20), font=font(20))
    # name it after the generated sheet that holds the shot just before, so the review page (sorted by name) reads in shot order
    import re
    sb = open(os.path.join(P, "prompts", "storyboard.md"), encoding="utf-8").read(); pan = {}
    for m in re.finditer(r"^\|\s*(\d+)\s*\|[^\n]*\|\s*(\d+)\s*\|\s*$", sb, re.M): pan[int(m.group(1))] = int(m.group(2))
    prev = max([n for n in pan if n < run[0]["n"]], default=None)
    tag = f"sheet-{pan[prev]}b" if prev else "sheet-0"
    out = os.path.join(P, "storyboard", f"{tag}-real-{run[0]['n']:02d}-{run[-1]['n']:02d}.png"); sheet.save(out); print("wrote", out)
