#!/usr/bin/env python3
"""inserts.py - start a film's product inserts from the approved template (lens + lifted kit parts, live Hyperframes code).
owner, 2026-12-06: "save the inserts into something the harness can pick out next time and do its adjustment".
  python3 -I tools/inserts.py new <slug>     copy templates/inserts-lens-lift -> projects/<slug>/edit/inserts_v2 (refuses to overwrite)
  python3 -I tools/inserts.py show           print the adjustment checklist (templates/inserts-lens-lift/ADJUST.md)
Then follow ADJUST.md: real readings in parts.mjs, alias + blurred pictures, INSERTS in build.py, parts.sh, v2:true in
edit/inserts.json, plan_cutaways.py --write, autocut.py (the cut), flashscan QC."""
import os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TPL = os.path.join(ROOT, "templates", "inserts-lens-lift")

a = sys.argv[1:]
if not a or a[0] not in ("new", "show"):
    sys.exit(__doc__)
if a[0] == "show":
    print(open(os.path.join(TPL, "ADJUST.md")).read()); sys.exit()
if len(a) < 2:
    sys.exit("usage: inserts.py new <slug>")
P = os.path.join(ROOT, "projects", a[1])
if not os.path.isdir(P):
    sys.exit(f"no project: {P}")
dst = os.path.join(P, "edit", "inserts_v2")
if os.path.exists(dst):
    sys.exit(f"exists: {dst} (adjust it in place, or move it aside first)")
shutil.copytree(TPL, dst, ignore=shutil.ignore_patterns("example", "example-bridge", "__pycache__"))
os.makedirs(os.path.join(dst, "hf", "parts"), exist_ok=True)
print(f"wrote {dst}\nnext: edit parts.mjs (real readings, alias) and build.py INSERTS, then  bash {os.path.relpath(dst, ROOT)}/tools/parts.sh"
      f"\nchecklist: python3 -I tools/inserts.py show   (the shipped example: templates/inserts-lens-lift/example/)")
