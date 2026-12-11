#!/usr/bin/env python3
"""relabel_sheet.py - stamp the RIGHT panel numbers on a generated storyboard sheet (free, local, PIL).
gpt_image_2_6 mislabels or drops panel numbers on most sheets (The Tell 12-04, The Interrogation 12-05: sheets 2-4 of 4).
Re-rolling costs 0.75 cr a sheet; this costs nothing. Equal-width panels side by side, numbers in a band along the top.
  python3 -I tools/relabel_sheet.py SHEET.png 9,10,11,13,14 [--band 0.085]
--band = height of the number strip as a fraction of the sheet (default: detect the panel border; dark sheets need --band, e.g. 0.072).
Keeps a copy as storyboard/_raw/<name>.orig.png; the band is refilled with its own background colour, numbers in contrast."""
import sys, os, shutil
from PIL import Image, ImageDraw, ImageFont
a = sys.argv[1:]
if len(a) < 2: sys.exit(__doc__)
f, nums = a[0], a[1].split(",")
raw = os.path.join(os.path.dirname(os.path.abspath(f)), "_raw"); os.makedirs(raw, exist_ok=True)
bak = os.path.join(raw, os.path.basename(f).rsplit(".", 1)[0] + ".orig.png")
if not os.path.exists(bak): shutil.copy(f, bak)
im = Image.open(bak).convert("RGB"); W, H = im.size; g = im.convert("L")
bg = im.getpixel((W // 2 + 3, 3)); dark_bg = sum(bg) / 3 < 128
if "--band" in a: band = int(H * float(a[a.index("--band") + 1]))
else:
    band = None
    for y in range(int(H * 0.02), int(H * 0.25)):
        hits = sum(1 for x in range(0, W, 4) if (g.getpixel((x, y)) > 170 if dark_bg else g.getpixel((x, y)) < 90))
        if hits > 0.5 * (W / 4): band = y - 3; break
    if band is None or band < H * 0.04: sys.exit(f"could not find the number band in {f}: pass --band 0.07")
d = ImageDraw.Draw(im); d.rectangle([0, 0, W, band], fill=bg)
fs = int(band * 0.62)
try: font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", fs)
except OSError: font = ImageFont.load_default()
for i, n in enumerate(nums):
    cx = W * (2 * i + 1) / (2 * len(nums)); tw = d.textlength(n, font=font)
    d.text((cx - tw / 2, (band - fs) / 2 - 2), n, fill=(235, 235, 235) if dark_bg else (0, 0, 0), font=font)
im.save(f); print(f"{f}: band {band}px of {H}, numbers {nums}")
