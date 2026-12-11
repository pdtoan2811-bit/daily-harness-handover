#!/usr/bin/env python3
"""gate.py - the owner's stage approvals. Free, local. State: projects/<slug>/gates.json

Stages in order: topic -> script -> prompts -> moodboard -> 3d -> assets -> takes -> edit
  topic     story.md: the idea, trope, beat sheet, real data (storycheck.py must pass; the owner approves the topic before any shot list)
  script    the talk (story.md ## DIALOGUE, dialcheck.py) + shot list timed from it (shotcheck.py); both must pass
  prompts   image + take prompts (preflight.py clean; refboard.py check: real refs for every interaction + the light)
  moodboard storyboard sheets (gpt_image_2_6, storyboard/) + moodboard look stills (soul_cinematic, moodboard/) from approved prompts  (spend: rung M)
  3d        blockout + live 3D animatic (free, 0 cr): coverage words -> ## BLOCKOUT -> blockcheck.py exit 0 -> animatic.json -> edit/hf_animatic;
            the owner previews and comments on it (tools/studio.py --dir hf_animatic --port 3016). Needs moodboard approved. Not required
            (auto-approved) for projects whose assets/takes were approved before this stage existed, or with an empty file projects/<slug>/.no3d
  assets    character/location/prop stills        (spend: rung R1)  needs 3d approved (the room plate is repainted from the blockout layout sheet)
  takes     Seedance drafts and finals            (spend: R2/R3/R4) needs assets approved
  edit      cut, voice, music, captions, post

Spend rule (ledger.py add calls require()): M needs prompts approved; R1 needs 3d approved (NEEDS below is the truth); R2-R4 needs assets approved.

  python3 -I tools/gate.py status  S
  python3 -I tools/gate.py approve S STAGE [--note "..."]   (refuses if an earlier stage isn't approved, or script fails shotcheck)
  python3 -I tools/gate.py reject  S STAGE --note "what to change"   (also clears later approvals)
  python3 -I tools/gate.py require S RUNG                   exit 1 if the rung's gate is not approved
"""
import json, os, sys, subprocess, datetime
HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(HERE, "..", "projects")
STAGES = ["topic", "script", "prompts", "moodboard", "3d", "assets", "takes", "edit"]
NEEDS = {"M": "prompts", "R1": "3d", "R2": "assets", "R3": "assets", "R4": "assets"}

HAS = {"topic": ["story.md"], "script": ["brief.md"], "3d": ["assets/blockout/animatic.json"], "prompts": ["prompts/*.md", "prompts/*.txt"], "moodboard": ["moodboard/*.png", "moodboard/*.jpg", "storyboard/*.png", "storyboard/*.jpg"], "assets": ["assets/**/*.png", "assets/**/*.jpg"], "takes": ["takes/*.mp4"], "edit": ["edl.md", "final*.mp4", "edit/edl.md", "edit/final*.mp4"]}   # files that mean "this stage has something to review"
def has(slug, stage):
    import glob
    return any(glob.glob(os.path.join(BASE, slug, p), recursive=True) for p in HAS.get(stage, []))
def path(slug): return os.path.join(BASE, slug, "gates.json")
def load(slug):
    p = path(slug)
    if not os.path.exists(p): return {s: {"state": "pending"} for s in STAGES}
    g = json.load(open(p))
    if "topic" not in g: g["topic"] = {"state": "approved", "note": "legacy project (before the topic stage)"}  # projects made before 2026-12-05
    if "3d" not in g and (any(g.get(s, {}).get("state") == "approved" for s in ("assets", "takes", "edit")) or os.path.exists(os.path.join(BASE, slug, ".no3d"))):
        g["3d"] = {"state": "approved", "note": "not required (made before the 3d stage, or .no3d)"}  # 2026-12-08
    return g
def save(slug, g):
    os.makedirs(os.path.dirname(path(slug)), exist_ok=True)
    json.dump(g, open(path(slug), "w"), indent=1)
def ok(g, s): return g.get(s, {}).get("state") == "approved"

def require(slug, rung):
    need = NEEDS.get(rung)
    if need and not ok(load(slug), need):
        sys.exit(f"REFUSED: stage '{need}' is not approved for {slug} (gate.py approve {slug} {need}, or the owner clicks Approve in the review page)")
    if rung == "R1":  # owner, 2026-12-06: an asset request is refused until every @tag / handled object has an image planned
        import subprocess
        if subprocess.run([sys.executable, "-I", os.path.join(HERE, "covcheck.py"), slug, "--plan"]).returncode:
            sys.exit("REFUSED: covcheck --plan failed (an @tag or handled object has no asset image planned)")

def approve(slug, stage, note=""):
    g = load(slug); i = STAGES.index(stage)
    for s in STAGES[:i]:
        if not ok(g, s): sys.exit(f"REFUSED: earlier stage '{s}' is not approved")
    import glob
    need = {"prompts": ["prompts/*.md", "prompts/*.txt"], "moodboard": ["moodboard/*.png", "moodboard/*.jpg", "storyboard/*.png", "storyboard/*.jpg"], "3d": ["assets/blockout/animatic.json"], "assets": ["assets/**/*.png", "assets/**/*.jpg"],
            "takes": ["takes/*.mp4"], "edit": ["edl.md", "final*.mp4", "edit/edl.md", "edit/final*.mp4"]}.get(stage)
    if need and not any(glob.glob(os.path.join(BASE, slug, p), recursive=True) for p in need):
        sys.exit(f"REFUSED: nothing to approve yet: no files for '{stage}' ({', '.join(need)})")
    # Stale guard (2026-12-05, The Interrogation): The owner approved 'prompts' while g_A/B/C still held the pre-redo text,
    # because files existed. The work of a stage must be newer than the approval of the stage before it.
    if i and need and isinstance(g.get(STAGES[i - 1]), dict) and g[STAGES[i - 1]].get("at"):
        prev_at = datetime.datetime.fromisoformat(g[STAGES[i - 1]]["at"]).timestamp()
        files = [f for p in need for f in glob.glob(os.path.join(BASE, slug, p), recursive=True) if not os.path.basename(f).startswith("_")]
        stale = [os.path.relpath(f, os.path.join(BASE, slug)) for f in files if os.path.getmtime(f) < prev_at]
        if stage == "prompts": stale = [f for f in stale if os.path.basename(f).startswith(("g_", "storyboard", "moodboard"))]
        if stale and (stage == "prompts" or len(stale) == len(files)):
            sys.exit(f"REFUSED: stale: {', '.join(stale[:4])} predate the '{STAGES[i-1]}' approval; redo from the approved {STAGES[i-1]} first")
    if stage == "topic" and not os.path.exists(os.path.join(BASE, slug, "story.md")):
        sys.exit("REFUSED: nothing to approve yet: no story.md")
    if stage in ("topic", "script"):
        r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "storycheck.py"), slug])
        if r.returncode: sys.exit("REFUSED: storycheck failed; run the story process (tools/storycheck.py) (target, analogy table, viewer test) first")
    if stage == "script":
        r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "shotcheck.py"), slug])
        if r.returncode: sys.exit("REFUSED: shotcheck failed; fix the shot list first")
        r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "dialcheck.py"), slug])
        if r.returncode: sys.exit("REFUSED: dialcheck failed; write the talk as one scene first (research/DIGEST-dialogue.md)")
    if stage == "3d":
        r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "blockcheck.py"), slug], capture_output=True, text=True)
        if r.returncode: sys.exit("REFUSED: blockcheck failed (what a camera really sees); fix it first: python3 -I tools/blockcheck.py " + slug + " --table\n" + "\n".join(l for l in r.stdout.splitlines() if "FAIL" in l)[:600])
        r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "vfxcheck.py"), slug], capture_output=True, text=True)   # 2026-12-09: the VFX plan must be shootable (anchor in frame, big enough, trackable, matte planned)
        if r.returncode: sys.exit("REFUSED: vfxcheck failed (the VFX plan cannot be shot as drawn); fix the mock or the plan: python3 -I tools/vfxcheck.py " + slug + " --table\n" + "\n".join(l for l in r.stdout.splitlines() if "FAIL" in l)[:700])
        if not os.path.exists(os.path.join(BASE, slug, "edit", "hf_animatic", "index.html")): sys.exit("REFUSED: no live animatic yet: python3 -I tools/animatic_hf.py " + slug)
    if stage == "moodboard":
        r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "fullboard.py"), slug])
        if r.returncode: sys.exit("REFUSED: fullboard failed: every brief shot needs a panel, and never two real screens in a row (weave-film intercut)")
    if stage == "prompts" and not os.path.exists(os.path.join(BASE, slug, ".legacy-norefs")):
        r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "refboard.py"), slug, "check"])
        if r.returncode: sys.exit("REFUSED: refcheck failed: every hand-object action and the room light need real reference images first (research/DIGEST-reference-first.md)")
    if stage in ("prompts", "assets"):
        r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "covcheck.py"), slug] + (["--assets"] if stage == "assets" else []))
        if r.returncode: sys.exit("REFUSED: covcheck failed (raccord coverage, F44); fix coverage.md / the shots first")
    if stage in ("prompts", "assets") and os.path.exists(os.path.join(BASE, slug, "assets", "blockout", "animatic.json")):
        # WARNING only (never refuses): the numeric 3D check, what each shot camera really sees (tools/blockcheck.py, skill rv-blockout)
        r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "blockcheck.py"), slug], capture_output=True, text=True)
        if r.returncode: print("WARN: blockcheck failed (3D blockout/animatic); run python3 -I tools/blockcheck.py " + slug + " --all\n" + "\n".join(l for l in r.stdout.splitlines() if "FAIL" in l))
    g[stage] = {"state": "approved", "at": datetime.datetime.now().isoformat(timespec="seconds"), "note": note}
    save(slug, g); print(f"approved {stage}")

def reject(slug, stage, note):
    g = load(slug); i = STAGES.index(stage)
    g[stage] = {"state": "changes", "at": datetime.datetime.now().isoformat(timespec="seconds"), "note": note}
    for s in STAGES[i + 1:]: g[s] = {"state": "pending"}
    save(slug, g); print(f"changes requested on {stage}; later stages reset")

if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2: sys.exit(__doc__)
    cmd, slug = a[0], a[1]; note = a[a.index("--note") + 1] if "--note" in a else ""
    if cmd == "status":
        g = load(slug)
        for s in STAGES: print(f"{s:10} {g.get(s, {}).get('state', 'pending'):9} {g.get(s, {}).get('note', '')}")
    elif cmd == "approve": approve(slug, a[2], note)
    elif cmd == "reject": reject(slug, a[2], note)
    elif cmd == "has":
        sys.exit(0 if has(slug, a[2]) else 1)
    elif cmd == "require": require(slug, a[2])
    else: sys.exit(__doc__)
