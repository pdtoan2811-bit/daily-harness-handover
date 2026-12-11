#!/usr/bin/env python3
"""takegen.py - Seedance takes for a project's AI groups through hfgen (spends credits: ask the owner first).

  python3 -I tools/takegen.py SLUG --cost [A B C]            price only (free)
  python3 -I tools/takegen.py SLUG --yes  [A B C] [--rung R3] run them in parallel

Reads projects/SLUG/takes.json: {"rung": {"R2": {...model args}, "R3": {...}}, "groups": {"A": {"dur": 6, "refs": [["@mira", "people/mira_sheet.png", "Mira character sheet"], ...]}}}
Binds each @tag to @imageN by load order (Seedance image_references), writes prompts/bound/g_X.md, saves takes/X/.
Needs gate 'assets' approved and gate-takes.md starting with GO.
Takes are Seedance 2.5 draft (R3) only: R2 / seedance_2_0 is retired (owner, 2026-12-05 "why keep asking for seedance 2.0"); --rung R2 is refused."""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import hconf
import re, subprocess, os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
HF = str(hconf.HFGEN)
slug = sys.argv[1]; P = os.path.join(HERE, "..", "projects", slug); A = os.path.join(P, "assets")
cfg = json.load(open(os.path.join(P, "takes.json")))
rung = sys.argv[sys.argv.index("--rung") + 1] if "--rung" in sys.argv else "R3"
if rung == "R2": sys.exit("refused: R2 (seedance_2_0) is retired; takes are Seedance 2.5 draft, --rung R3")
cost = "--cost" in sys.argv
# STANDARD (owner, 2026-12-07, "the Bridge setup is the official one"): takes = MAGI-2 1080p + the group's 3D camera reference
# edit/vref_<G>.mp4 (tools/vref.py SLUG --all). Seedance 2.5 draft / no 3D reference only by explicit flags and his word.
NO_VREF = "--no-vref" in sys.argv
VREF_ARG = sys.argv[sys.argv.index("--video-ref") + 1] if "--video-ref" in sys.argv else None
MODEL = sys.argv[sys.argv.index("--model") + 1] if "--model" in sys.argv else "magi_2"
def vref_of(g):
    if NO_VREF: return None
    v = (VREF_ARG or "edit/vref_{G}.mp4").replace("{G}", g)
    if not os.path.exists(os.path.join(P, v)): sys.exit(f"refused: no 3D camera reference {v}. Standard takes carry one: python3 -I tools/vref.py {slug} --all (or --no-vref with the owner's word)")
    return v
def suffix_of(g):
    return "".join(["-" + MODEL.split("_")[0] if MODEL and MODEL != "seedance_2_5" else "", "-vref" if vref_of(g) else ""])
MODEL_ARGS = {"wan3_0": ["--resolution", "480p"], "magi_2": ["--resolution", "1080p"], "seedance_2_5": None}
if MODEL and MODEL not in MODEL_ARGS: sys.exit(f"refused: --model {MODEL} not in {list(MODEL_ARGS)}")
only = [a for a in sys.argv[2:] if a in cfg["groups"]] or list(cfg["groups"])
if not cost:
    if "--yes" not in sys.argv: sys.exit("refused: --yes only after the owner approved count, model, credits")
    if subprocess.run([sys.executable, "-I", os.path.join(HERE, "gate.py"), "require", slug, rung]).returncode: sys.exit("refused: gate")
    # Ledger first (2026-12-06, The Chase: the ledger add was refused, the take still ran and spent 78 cr unlogged)
    import csv
    lp = os.path.join(P, "ledger.csv")
    rows = list(csv.DictReader(open(lp))) if os.path.exists(lp) else []
    if not [r for r in rows if r["rung"] == rung and r["est"] and not r["actual"]]: sys.exit(f"refused: no open {rung} ledger line (tools/ledger.py add --rung {rung} ... first)")
    g = os.path.join(P, "gate-takes.md")
    if not os.path.exists(g) or not open(g).read().lstrip().startswith("GO"): sys.exit("refused: gate-takes.md must start with GO (rv-slop-gate)")

def bind(gname):
    gc = cfg["groups"][gname]; t = open(os.path.join(P, "prompts", f"g_{gname}.md"), encoding="utf-8").read()
    # Keep the prompt's own definitions (voice, wardrobe, lamp height): until 2026-12-05 they were dropped and replaced by the
    # short takes.json label, so the takes never got the VOICE lines or "the lamp hangs 1.3 m above the table".
    defs = {m.group(1): m.group(2).strip() for m in re.finditer(r"^(@\w+) = (.*)$", t, re.M)}
    missing = [tag for tag, _, _ in gc["refs"] if tag not in defs]
    if missing: sys.exit(f"refused: g_{gname}.md has no '@tag = ...' definition for {missing}")
    # Reverse (owner, 2026-12-06): every @tag the prompt USES must load an image, or Seedance invents the object from words.
    unbound = sorted(set(re.findall(r"@[a-z]\w*", t)) - {tag for tag, _, _ in gc["refs"]} - {"@image"})
    if unbound: sys.exit(f"refused: g_{gname}.md uses {unbound} but takes.json loads no image for them (add [tag, file, desc] to groups.{gname}.refs)")
    t = re.sub(r"^@\w+ = .*\n", "", t, flags=re.M)
    b = "ACTIVE REFERENCES (bound by load order)\n"
    for i, (tag, f, desc) in enumerate(gc["refs"], 1):
        t = re.sub(re.escape(tag) + r"\b", f"@image{i}", t)
        kind = ("(defines identity, wardrobe, voice; pose not inherited)" if "character" in desc
                else "(how hands and objects move; not framing)" if ("behaviour" in desc or "moves" in desc)
                else "(objects and printing)" if "prop" in desc.lower()
                else "(geometry and light)")
        b += f"@image{i} = {defs[tag]} {kind}\n"
    b += "The sheets are captioned charts: never render their panels, captions or text.\n"
    if vref_of(gname): b += "@video1 = a grey 3D blockout of THIS timeline: copy only its camera positions, camera moves, cut points and where each person stands; never its grey look, shapes, lighting or faces.\n"
    for i, (tag, f, desc) in enumerate(gc["refs"], 1): b = re.sub(re.escape(tag) + r"\b", f"@image{i}", b)
    t = t.replace("ACTIVE REFERENCES\n", b, 1)
    t = re.sub(r" ROOM PLAN and camera ids: assets/coverage\.md\.", "", t)
    import say; t = say.bind_prompt(t)   # brand words respelled as SPOKEN + a PRONOUNCE line (tools/say.py, owner, 2026-12-05)
    os.makedirs(os.path.join(P, "prompts", "bound"), exist_ok=True)
    open(os.path.join(P, "prompts", "bound", f"g_{gname}{suffix_of(gname)}.md"), "w").write(t)
    return t

MAX_WPS = 170  # owner, 2026-12-05 "learn from it + make it concrete": take A at 211 words/s delivered 4/8 shots, ~133 delivered 5/7
def density_gate(gname, text):
    m = re.findall(r"^\s*[\d.]+\s*[–-]\s*([\d.]+)\s*s\s*—\s*SHOT", text, re.M)
    end = float(m[-1]) if m else cfg["groups"][gname]["dur"]
    wps = len(text.split()) / end
    if wps > MAX_WPS: sys.exit(f"refused: bound g_{gname}.md is {len(text.split())} words = {wps:.0f} words/s (max {MAX_WPS}; author 111-156). Shorten the reference lines, guard and style first, never the timeline.")
    return wps

def run(gname):
    gc = cfg["groups"][gname]; t = bind(gname); wps = density_gate(gname, t)
    out = os.path.join(P, "takes", gname + suffix_of(gname))   # per-variant dir: parallel model runs shared takes/A and deleted each other's downloads (2026-12-06)
    if not cost: os.makedirs(out, exist_ok=True)
    model = MODEL or cfg["rung"][rung]["model"]; margs = MODEL_ARGS.get(MODEL) if MODEL else None
    cmd = ["node", HF, "cost" if cost else "create", model, "--prompt", t, *(margs if margs is not None else cfg["rung"][rung]["args"]),
           "--duration", str(gc["dur"]), "--aspect_ratio", "9:16"]
    for _, f, _ in gc["refs"]: cmd += ["--image-references", os.path.join(A, f)]
    if vref_of(gname): cmd += ["--video-references", os.path.join(P, vref_of(gname))]
    if not cost: cmd += ["--yes", "--max", "45", "--out", out, "--tag", f"{slug}-{rung}-{gname}{suffix_of(gname)}"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if not cost:  # review page reads takes/*.mp4: move the video up, drop the downloaded ref copies
        import glob, shutil
        vids = sorted(glob.glob(os.path.join(out, "*.mp4")), key=os.path.getsize, reverse=True)
        n = len(glob.glob(os.path.join(P, "takes", f"{gname}-{rung.lower()}{suffix_of(gname)}-t*.mp4"))) + 1
        if vids: shutil.move(vids[0], os.path.join(P, "takes", f"{gname}-{rung.lower()}{suffix_of(gname)}-t{n}.mp4"))
        shutil.rmtree(out, ignore_errors=True)
    return f"{gname} rc={r.returncode} " + (r.stdout + r.stderr).strip()[-300:].replace("\n", " ")

with ThreadPoolExecutor(len(only)) as ex:
    for m in ex.map(run, only): print(m, flush=True)
