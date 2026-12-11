#!/usr/bin/env python3
"""Regenerate the ONER worked example of the camera-grammar gallery (0 credits):
  python3 -I kit3d/examples/camgrammar/oner_gallery.py [--keep-going]
(gallery.py runs this at its end, so `python3 -I kit3d/examples/camgrammar/gallery.py` regenerates both.)
1 builds kit3d/examples/camgrammar/oner.py into projects/2026-12-11-camgrammar-oner (exit 1 = stop), 2 renders 29 frames with kit3d/frame.mjs
into research/camera-grammar/img/oner-NN-<t>s.png (NN = story segment), 3 draws img/oner-path.png (oner_map.py), 4 replaces the group 'oner'
entries + the 'oner_path_map' key of research/camera-grammar/index.json (the other 52 entries are left as they are)."""
import os, sys, json, subprocess, shutil, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SLUG = "2026-12-11-camgrammar-oner"; PROJ = os.path.join(ROOT, "projects", SLUG)
OUT = os.path.join(ROOT, "research", "camera-grammar"); IMG = os.path.join(OUT, "img"); IDX = os.path.join(OUT, "index.json")
os.makedirs(PROJ, exist_ok=True)
if not os.path.exists(os.path.join(PROJ, "brief.md")): open(os.path.join(PROJ, "brief.md"), "w").write("# placeholder (oner.py rewrites this)\n")
r = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "kit3d", "build.py"), os.path.join(HERE, "oner.py"), "--project", PROJ], capture_output=True, text=True)
print("\n".join(r.stdout.strip().splitlines()[-8:]))
if r.returncode and "--keep-going" not in sys.argv: sys.exit("oner build FAILED: fix oner.py (no images written)")
ON = json.load(open(os.path.join(PROJ, "assets", "blockout", "oner.json"))); SEG = {s["seg"]: s for s in ON["segments"]}
tmp = tempfile.mkdtemp(prefix="oner-")
r = subprocess.run(["node", os.path.join(ROOT, "kit3d", "frame.mjs"), "--file", os.path.join(PROJ, "edit", "hf_animatic", "index.html"), "--out", tmp]
                   + [str(f["t"]) for f in ON["frames"]], capture_output=True, text=True)
if r.returncode: sys.exit("frame.mjs FAILED: " + r.stderr[-400:])
os.makedirs(IMG, exist_ok=True)
for f in os.listdir(IMG):
    if f.startswith("oner-"): os.remove(os.path.join(IMG, f))
entries = []
for f in ON["frames"]:
    s = SEG[f["seg"]]; fn = f'oner-{f["seg"]:02d}-{f["t"]:05.2f}s.png'
    shutil.move(os.path.join(tmp, f"t{f['t']:.2f}".replace(".", "_") + ".png"), os.path.join(IMG, fn))
    cfg_see = [ln for ln in open(os.path.join(PROJ, "assets", "coverage.md"), encoding="utf-8").read().splitlines() if ln.startswith(f"SEE S{f['shot']} ")]
    entries.append(dict(file=f"img/{fn}", group="oner", name=f'Oner {f["seg"]:02d}: {s["name"]} ({f["phase"]})', t=f["t"], t_start=s["t_start"], t_end=s["t_end"],
                        size=s["size"], angle=s["angle"], lens_mm=s["lens_mm"],
                        move=s["move"] + (f"; frame {f['phase']} at t={f['t']}s" if f["phase"] != "hold" else f"; the hold, frame at t={f['t']}s"),
                        join=s["join"], dictionary_section="Oner / long take (worked example)", what_to_notice=s["what_to_notice"], stage_call=s["stage_call"],
                        see=cfg_see[0].split("|", 1)[1].strip() if cfg_see else "", shot=f["shot"], segment=f["seg"]))
shutil.rmtree(tmp, ignore_errors=True)
r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "oner_map.py"), PROJ, os.path.join(IMG, "oner-path.png")], capture_output=True, text=True)
if r.returncode: sys.exit("oner_map FAILED: " + r.stderr[-400:])
idx = json.load(open(IDX)) if os.path.exists(IDX) else dict(_="", images=[])
idx["images"] = [e for e in idx.get("images", []) if e.get("group") != "oner"] + entries
idx["oner_path_map"] = dict(
    file="img/oner-path.png", regenerate="python3 -I kit3d/examples/camgrammar/oner_gallery.py (gallery.py also runs it)",
    scene="kit3d/examples/camgrammar/oner.py (project projects/2026-12-11-camgrammar-oner)",
    legend=("Plan view of london_street, NORTH up, metres. The thick line is the camera, coloured by the 9 story segments (numbered discs); the short tick at "
            "each shot end is where it looks. Blue = the hero's walk (Theo: in from the WEST, circles, drives the rival NORTH, stands), red = the rival "
            "(Mira: waits at the Emporium front, circles, charges, falls back onto the north pavement), dots every 5 s. Black stars = the two hidden joins "
            "(A at 15 s: a dark extra crosses 1 m in front of the lens as the push becomes the orbit; B at 30 s: the 50 -> 35 mm step on the sword clash); "
            "open squares = lens steps (12, 22, 27, 30, 36, 41 s); X = where an extra crosses the lens (lantern 8 s, crosser 15 s). Every shot starts at the "
            "exact position and aim the one before ended on, so the camera never jumps; only the lens steps."),
    engine_limits=["one camera move per shot, eased (smoothstep): the camera slows to a stop at every shot boundary, so a oner made of chained shots "
                   "'breathes' at each join instead of flowing at constant speed",
                   "the lens is fixed per shot: a lens change is an instant step at a boundary (no zoom ramp), most visible at 27 s (end of a hold)",
                   "no depth of field, no roll, no motion blur: the 1 m lens crossings are sharp silhouettes, not soft wipes",
                   "rule tension at 27 s: the 85 mm close-up needs the head >= 8 % (camera <= 2.2 m) while the same spot at 50 mm puts her at 30 % "
                   "(> 25 % WARN; the ERROR limit is 40 %). Kept as a WARN, not relaxed"])
json.dump(idx, open(IDX, "w"), indent=1, ensure_ascii=False)
big = [f for f in os.listdir(IMG) if f.startswith("oner-") and os.path.getsize(os.path.join(IMG, f)) > 150_000]
n_all = len(idx["images"])
print(f"{len(entries)} oner PNG + oner-path.png in {os.path.relpath(IMG, ROOT)}; index {n_all} images" + (f"; over 150 KB: {big}" if big else ""))
