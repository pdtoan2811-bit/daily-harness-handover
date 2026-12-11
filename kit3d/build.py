#!/usr/bin/env python3
"""kit3d build - ONE command from a scene file to looked-at frames.
  python3 -I kit3d/build.py SCENE.py [--project DIR] [--shots 2,5] [--t 3.6,10] [--blender] [--serve PORT] [--strict] [--out DIR]
Steps: scene file (writes animatic.json + coverage.md BLOCKOUT/cameras/PEOPLE...) -> blockcheck -> frame-coverage rule -> [blockout local]
-> animatic_hf -> frames (one PNG per shot, mid-shot, or per --t) -> [serve]. Prints a short report; exit 1 on FAIL.
A fix cycle = edit ONE cam/preset line in the scene file + this command (about 20 s, about 1.5k tokens of output)."""
import os, sys, subprocess, time, json, io, contextlib
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, ROOT)
def arg(k, d=None): return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
def sh(cmd, **kw): return subprocess.run(cmd, capture_output=True, text=True, **kw)
def main():
    if len(sys.argv) < 2 or sys.argv[1].startswith("-"): sys.exit(__doc__)
    scene = os.path.abspath(sys.argv[1]); proj = os.path.abspath(arg("--project", os.path.join(os.path.dirname(scene), "..", "..")))
    if os.path.dirname(proj) != os.path.join(ROOT, "projects") or not os.path.isfile(os.path.join(proj, "brief.md")):
        sys.exit(f"{proj} is not a project folder (projects/<slug> with brief.md under {ROOT}): pass --project")
    t00 = time.time(); steps = []; fails = 0
    def step(name, t0, note=""): steps.append(f"{name:14s} {time.time() - t0:5.1f}s {note}")
    # 1 scene
    t0 = time.time(); r = sh([sys.executable, "-I", scene, proj])
    if r.returncode: print(f"SCENE FAILED\n{(r.stderr or r.stdout)[-1500:]}"); sys.exit(1)
    step("scene", t0, (r.stdout.strip().splitlines() or [""])[-1][:100])
    from kit3d import BC, cover
    slug = os.path.basename(proj)
    # 2 blockcheck (its own rules) -- quiet run, then the summary
    t0 = time.time(); buf = io.StringIO()
    with contextlib.redirect_stdout(buf): R, W, _ = BC.run(slug, quiet=True)
    bad = {k: v for k, v in R.items() if v}; fails += sum(len(v) for v in bad.values())
    step("blockcheck", t0, "PASS " + str(len(R)) + " rules" if not bad else "FAIL " + ", ".join(f"{k}({len(v)})" for k, v in bad.items()))
    for k, v in bad.items():
        for e in v[:6]: print(f"  blockcheck {k}: {e}")
    # 3 frame coverage
    t0 = time.time(); _, _, cfg, S2, _, _, bsh = BC.load(slug); see = {n: " ".join(v["want"]) for n, v in S2["see"].items()}
    probs, worst = cover.check(cfg, bsh, see); errs = [p for p in probs if p.startswith("ERROR")]; warns = [p for p in probs if p.startswith("WARN")]
    fails += len(errs) + (len(warns) if "--strict" in sys.argv else 0)
    step("frame-cover", t0, f"{len(errs)} ERROR, {len(warns)} WARN; worst fill " + (f"S{max(worst, key=worst.get)} {max(worst.values()):.0f}%" if worst else "-"))
    for p in errs + warns[:8]: print("  " + p[:210])
    # 4 blender (optional)
    if "--blender" in sys.argv:
        t0 = time.time(); r = sh([sys.executable, "-I", os.path.join(ROOT, "tools", "blockout.py"), slug, "local"], timeout=900); step("blender", t0, "ok" if r.returncode == 0 else "FAILED " + (r.stderr or r.stdout)[-200:])
    # 5 animatic
    t0 = time.time(); r = sh([sys.executable, "-I", os.path.join(ROOT, "tools", "animatic_hf.py"), slug]); idx = os.path.join(proj, "edit", "hf_animatic", "index.html")
    step("animatic_hf", t0, "ok" if r.returncode == 0 and os.path.exists(idx) else "FAILED " + (r.stderr or r.stdout)[-300:])
    if r.returncode: fails += 1
    # 6 frames
    ts = [float(x) for x in arg("--t", "").split(",") if x]
    for n in [x for x in arg("--shots", "").split(",") if x]: ts.append(round((bsh[n]["a"] + bsh[n]["b"]) / 2, 2)) if n in bsh else print(f"  no such shot {n}")
    if ts and os.path.exists(idx):
        t0 = time.time(); out = arg("--out", os.path.join(proj, "assets", "blockout", "frames")); r = sh(["node", os.path.join(HERE, "frame.mjs"), "--file", idx, "--out", out] + [str(t) for t in ts])
        step("frames", t0, f"{len(ts)} PNG in {os.path.relpath(out, ROOT)}"); print("\n".join("  " + l[:150] for l in r.stdout.splitlines()) or r.stderr[-300:])
    # 7 serve (optional): the Studio comment loop. The preview server reads the file live, so a running one needs no restart.
    port = arg("--serve")
    if port:
        import urllib.request
        t0 = time.time(); up = sh(["bash", "-c", f"ss -ltn | grep -q ':{port} '"]).returncode == 0
        if up:
            try: same = urllib.request.urlopen(f"http://127.0.0.1:{port}/api/projects/hf_animatic/preview/index.html", timeout=5).read() == open(idx, "rb").read()
            except Exception: same = False
            step("serve", t0, f"port {port} serves this file live (no restart needed)" if same else f"port {port} is up but serves ANOTHER project: pick a free port; never kill a server you did not start")
            if not same: fails += 1
        else:
            r = sh([sys.executable, "-I", os.path.join(ROOT, "tools", "studio.py"), slug, "--dir", "hf_animatic", "--port", port])
            step("serve", t0, f"started on {port}" if r.returncode == 0 else "FAILED " + (r.stderr or r.stdout)[-200:]); fails += r.returncode != 0
    print("\n".join(steps)); print(f"{'FAIL' if fails else 'OK'} {slug}  total {time.time() - t00:.1f}s"); sys.exit(1 if fails else 0)
main()
