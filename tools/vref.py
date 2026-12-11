#!/usr/bin/env python3
"""Cut a take's camera reference video out of the clean 3D mockup render, re-timed to the take prompt's shot seconds.
  python3 -I tools/vref.py SLUG --all                     STANDARD: clean render of edit/hf_animatic + every group (0 cr, ~1 min)
  python3 -I tools/vref.py SLUG GROUP [--src edit/hf_animatic_ref/ref_full.mp4]
Brief seconds (mockup clock) come from brief.md rows of that group; prompt seconds from prompts/g_GROUP.md "a–b s — SHOT n".
Writes projects/SLUG/edit/vref_GROUP.mp4 (720x1280, 24 fps, no audio). 0 credits.
Opt-in: animatic.json "vref_hide_holograms": [shot n, ...] hides every holo3d object + "holo" actor in those shots of the reference render only;
"vref_patch" {"shots": {n: {t0, t1}}, "actors": {name: {gaze}}} overrides camera aims / gaze in the reference copy only (live animatic untouched)."""
import os, re, sys, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
if len(sys.argv) < 3: sys.exit(__doc__)
slug, grp = sys.argv[1], sys.argv[2]; P = os.path.join(HERE, "..", "projects", slug)
if grp == "--all":   # STANDARD (owner, 2026-12-07): clean grey render of the animatic, then one vref_<G>.mp4 per group of takes.json
    import json, shutil, re as _re
    src, dst = os.path.join(P, "edit", "hf_animatic"), os.path.join(P, "edit", "hf_animatic_ref")
    if not os.path.exists(os.path.join(src, "index.html")): sys.exit(f"refused: no {src}; run tools/animatic_hf.py {slug} first")
    shutil.rmtree(dst, ignore_errors=True); shutil.copytree(src, dst)
    h = open(os.path.join(dst, "index.html"), encoding="utf-8").read()
    h = h.replace("</style>", ".lab,.tag,.sub,.ctag,.cbody{display:none!important}</style>", 1)   # no labels, tags, subtitles, insert text
    # opt-in (2026-12-08 Marketing Museum vref-C): animatic.json "vref_hide_holograms": [shot n, ...] -> in THOSE shots of the reference
    # render only, every holo3d object and every "holo" actor (the smiley) is hidden, so a take generated as a plain conversation does not
    # reproduce AI holograms (they are added later as coded overlays). The live animatic (edit/hf_animatic) is not touched.
    AJ = json.load(open(os.path.join(P, "assets", "blockout", "animatic.json")))
    VH = [str(n) for n in (AJ.get("vref_hide_holograms") or [])]
    if AJ.get("vref_patch"):   # opt-in: {"shots": {"n": {t0, t1, ...}}, "actors": {"name": {"gaze": [...]}}} merged into the REFERENCE copy only
        anchor = "const C = window.ANIM,"
        if h.count(anchor) != 1: sys.exit("refused: vref_patch set but the config anchor is not in the animatic page")
        h = h.replace(anchor, "for (const [k, v] of Object.entries(" + json.dumps(AJ["vref_patch"]) + ")) for (const [n, o] of Object.entries(v)) Object.assign(window.ANIM[k][n], o);\n" + anchor, 1)
    if VH:
        anchor = "    renderer.render(scene, cam);\n"
        if h.count(anchor) != 1: sys.exit("refused: vref_hide_holograms set but the render anchor is not in the animatic page")
        h = h.replace(anchor, "    if (" + json.dumps(VH) + """.includes(String(sh.n))) { const off = [], hid = o => { if (o && o.isObject3D && o.visible) { o.visible = false; off.push(o); } };
      if (typeof H3L !== "undefined") for (const x of H3L) hid(x.root);
      for (const ac of Object.values(A)) if (ac.a.holo) for (const v of Object.values(ac)) { if (v && v.isObject3D) hid(v); else if (v && typeof v === "object") Object.values(v).forEach(hid); }
      renderer.render(scene, cam); off.forEach(o => o.visible = true); }
    else renderer.render(scene, cam);
""", 1)
    open(os.path.join(dst, "index.html"), "w", encoding="utf-8").write(h)
    # never rebuild/render over a Studio tab on this folder: it is its own folder (hf_animatic_ref), not the one he has open
    r = subprocess.run("npx --yes hyperframes@0.8.147 render --output ref_full.mp4", shell=True, cwd=dst, capture_output=True, text=True)
    if not os.path.exists(os.path.join(dst, "ref_full.mp4")): sys.exit("render failed:\n" + (r.stdout + r.stderr)[-600:])
    for g in json.load(open(os.path.join(P, "takes.json")))["groups"]:
        rr = subprocess.run([sys.executable, "-I", os.path.abspath(__file__), slug, g], capture_output=True, text=True)
        print(f"group {g}: " + (rr.stdout.strip().splitlines()[-1] if rr.returncode == 0 and rr.stdout.strip() else "SKIPPED " + (rr.stderr + rr.stdout).strip()[-160:]))
    sys.exit(0)
src = os.path.join(P, sys.argv[sys.argv.index("--src") + 1] if "--src" in sys.argv else "edit/hf_animatic_ref/ref_full.mp4")
brief = []
for line in open(os.path.join(P, "brief.md")):
    c = line.split("|")
    if line.startswith("| ") and c[1].strip().isdigit() and c[3].strip() == grp:
        a, b = c[2].strip().split("-"); brief.append((float(a), float(b)))
prompt = [(float(a), float(b)) for a, b in re.findall(r"^([\d.]+)–([\d.]+)s — SHOT \d+", open(os.path.join(P, "prompts", f"g_{grp}.md")).read(), re.M)]
if len(brief) != len(prompt): sys.exit(f"refused: {len(brief)} brief shots in group {grp} but {len(prompt)} prompt shots")
parts, labels = [], []
for i, ((a, b), (pa, pb)) in enumerate(zip(brief, prompt)):
    f = (pb - pa) / (b - a)
    parts.append(f"[0:v]trim={a}:{b},setpts=(PTS-STARTPTS)*{f:.4f},scale=720:1280,fps=24[v{i}]"); labels.append(f"[v{i}]")
    print(f"shot {i+1}: mockup {a}-{b}s -> prompt {pa}-{pb}s (x{f:.2f})")
fc = ";".join(parts) + ";" + "".join(labels) + f"concat=n={len(labels)}:v=1:a=0[out]"
out = os.path.join(P, "edit", f"vref_{grp}.mp4")
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", src, "-filter_complex", fc, "-map", "[out]", "-an", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", out], check=True)
print("wrote", out)
