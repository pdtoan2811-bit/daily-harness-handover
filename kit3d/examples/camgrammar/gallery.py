#!/usr/bin/env python3
"""Regenerate the camera-grammar gallery in one command (0 credits):
  python3 -I kit3d/examples/camgrammar/gallery.py [--keep-going]
1 makes projects/2026-12-11-camgrammar-gallery (brief.md is rewritten by the scene file), 2 runs kit3d/build.py on stage.py (exit 1 = stop),
3 extracts one PNG per still / three per move (start, middle, end) with kit3d/frame.mjs into research/camera-grammar/img/NN-group-name.png,
4 writes research/camera-grammar/index.json (what future agents grep), 5 runs oner_gallery.py (the 45 s ONER worked example: oner.py ->
img/oner-*.png + img/oner-path.png + the 'oner' entries; skip with --no-oner)."""
import os, sys, json, subprocess, shutil, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
SLUG = "2026-12-11-camgrammar-gallery"; PROJ = os.path.join(ROOT, "projects", SLUG)
OUT = os.path.join(ROOT, "research", "camera-grammar"); IMG = os.path.join(OUT, "img")
os.makedirs(PROJ, exist_ok=True)
if not os.path.exists(os.path.join(PROJ, "brief.md")): open(os.path.join(PROJ, "brief.md"), "w").write("# placeholder (stage.py rewrites this)\n")
r = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "kit3d", "build.py"), os.path.join(HERE, "stage.py"), "--project", PROJ], capture_output=True, text=True)
print("\n".join(r.stdout.strip().splitlines()[-14:]))
if r.returncode and "--keep-going" not in sys.argv: sys.exit("build FAILED: fix the stage file (no images written)")
EX = json.load(open(os.path.join(PROJ, "assets", "blockout", "gallery.json")))
jobs = []                                   # (time, filename, example, phase)
for e in EX:
    base = f'{e["n"]:02d}-{e["stem"]}'
    if e["kind"] == "move":
        for ph, t in (("a", e["a"] + 0.05), ("b", (e["a"] + e["b"]) / 2), ("c", e["b"] - 0.05)): jobs.append((round(t, 2), f"{base}-{ph}.png", e, ph))
    else: jobs.append((round((e["a"] + e["b"]) / 2, 2), f"{base}.png", e, None))
tmp = tempfile.mkdtemp(prefix="camgrammar-")
idx = os.path.join(PROJ, "edit", "hf_animatic", "index.html")
r = subprocess.run(["node", os.path.join(ROOT, "kit3d", "frame.mjs"), "--file", idx, "--out", tmp] + [str(t) for t, *_ in jobs], capture_output=True, text=True)
if r.returncode: sys.exit("frame.mjs FAILED: " + r.stderr[-400:])
if os.path.isdir(IMG): shutil.rmtree(IMG)
os.makedirs(IMG)
index = []
PH = {"a": "start", "b": "middle", "c": "end"}
for t, fn, e, ph in jobs:
    shutil.move(os.path.join(tmp, f"t{t:.2f}".replace(".", "_") + ".png"), os.path.join(IMG, fn))
    index.append(dict(file=f"img/{fn}", group=e["group"], name=e["name"] + (f" ({PH[ph]})" if ph else ""), size=e["size"], angle=e["angle"], lens_mm=e["lens_mm"],
                      move=e["move"] + (f"; frame {PH[ph]} of 3 at t={t}s" if ph else ""), dictionary_section=e["section"], what_to_notice=e["notice"],
                      stage_call=e["stage_call"], see=e["see"], shot=e["n"]))
shutil.rmtree(tmp, ignore_errors=True)
json.dump(dict(_=("Camera-grammar gallery: kit3d blockout frames, one per entry of research/CAMERA-GRAMMAR.md sections 1-5. Regenerate: "
                  "python3 -I kit3d/examples/camgrammar/gallery.py. Scene file: kit3d/examples/camgrammar/stage.py (Theo stands at (-2, 0) facing WEST "
                  "in london_street; x = EAST, y = NORTH, z = UP, metres). stage_call = the exact line that made the camera ({n} = shot number)."),
               cannot_show=["Dutch angle: the animatic camera has no roll (camera.up is fixed to +Z and it uses lookAt); blockcheck's Cam has no roll either",
                            "Depth of field / shallow focus / rack focus / soft focus: the renderer is a pinhole camera, everything is sharp; lens frames show perspective and compression only",
                            "Dolly zoom: the lens is fixed per shot (no focal-length animation)",
                            "Handheld is only a position jitter (st.cam shake=); whip-pan speed blur is not rendered",
                            "Faces are faceless blockout heads: the eye line is implied by body yaw, not by eyes"],
               images=index), open(os.path.join(OUT, "index.json"), "w"), indent=1, ensure_ascii=False)
big = [f for f in os.listdir(IMG) if os.path.getsize(os.path.join(IMG, f)) > 300_000]
print(f"{len(index)} PNG in {os.path.relpath(IMG, ROOT)}; index {os.path.relpath(os.path.join(OUT, 'index.json'), ROOT)}" + (f"; over 300 KB: {big}" if big else ""))
if "--no-oner" not in sys.argv:                 # step 5: the ONER worked example (its own project + scene file), appended to the same index.json
    r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "oner_gallery.py")] + (["--keep-going"] if "--keep-going" in sys.argv else []))
    if r.returncode: sys.exit("oner_gallery.py FAILED")
