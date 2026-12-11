#!/usr/bin/env python3
"""keygen.py - interaction KEYFRAME stills (owner, 2026-12-04: stricter assets for people interacting with objects).
For every '- I<n> shot <s>, ...' line in assets/coverage.md INTERACTIONS: a START still (REST + GRIP) and an END still
(END), framed as the brief's shot (camera column), gpt_image_2_6 9:16 with the character / room / props sheets as
image references. Output assets/keys/i<n>_start.png, i<n>_end.png (covcheck --assets needs them); prompts in
assets/keys/prompts.md. These frames then drive the video (Seedance refs or Wan 3.0 first/last frame).

  python3 -I tools/keygen.py SLUG --dry | --cost | --yes [--backend agy|hf] [--res 1k] [--only I3,I7]
People per shot come from assets/keys.json {"I3": ["mira", "antagonist_1"], ...} (who is in frame: name ONLY them)."""
import os, re, sys, json, glob, subprocess, shutil
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import imggen
slug = sys.argv[1]; P = os.path.join(HERE, "..", "projects", slug); A = os.path.join(P, "assets"); K = os.path.join(A, "keys")
mode = "dry" if "--dry" in sys.argv else "cost" if "--cost" in sys.argv else "yes" if "--yes" in sys.argv else sys.exit("pass --dry, --cost or --yes")
backend = sys.argv[sys.argv.index("--backend") + 1] if "--backend" in sys.argv else imggen.DEFAULT_BACKEND
force = "--force" in sys.argv
res = sys.argv[sys.argv.index("--res") + 1] if "--res" in sys.argv else "1k"
only = set(sys.argv[sys.argv.index("--only") + 1].split(",")) if "--only" in sys.argv else None
if mode == "yes" and subprocess.run([sys.executable, "-I", os.path.join(HERE, "gate.py"), "require", slug, "R1"]).returncode: sys.exit("refused: gate R1")
if mode == "yes" and backend == "agy":
    try: imggen.check_agy_quota(force=force)
    except RuntimeError as e: sys.exit(str(e))
cov = open(os.path.join(A, "coverage.md"), encoding="utf-8").read()
cfg = json.load(open(os.path.join(A, "keys.json")))
rows = {r["n"]: r for r in json.loads(subprocess.run([sys.executable, "-I", os.path.join(HERE, "shotcheck.py"), slug, "--json"], capture_output=True, text=True).stdout)["rows"]}
PEOPLE = cfg["people"]; REFS = cfg["refs"]
phys = re.search(r"Felt physics for all:(.*)", cov).group(1).strip()
jobs = []
for m in re.finditer(r"^- (I\d+) shot (\d+), ([^.(]*).*?REST:(.*?)GRIP:(.*?)FORCE:(.*?)STAYS:(.*?)END:(.*)$", cov, re.M):
    iid, shot, name, rest, grip, force, stays, end = [x.strip() for x in m.groups()]
    if only and iid not in only: continue
    r = rows[int(shot)]; who = cfg["shots"][iid]
    people = " ".join(PEOPLE[w] for w in who) if who else "No faces in frame."
    count = {0: "", 1: "Exactly ONE person in the frame, nobody else.", 2: "Exactly TWO people in the frame, nobody else."}[len(who)]
    base = (f"A photoreal 9:16 film still from a short film, the frame of one moment. CAMERA: {r['cam']}. ROOM: the private card room of the room reference sheet, "
            f"green felt oval table, one warm amber pendant lamp, teal-dark shadow. {count} {people} PROPS as on the props reference sheet: round poker chips "
            f"with a tiny shopping-bag emboss, cards with plain dark teal backs. PHYSICS: {phys} MUST NOT MOVE: {stays}")
    tail = (" Use the reference sheets for identity, room layout and objects only; never draw their panels, captions or labels. No text anywhere "
            "except exact strings printed on the props sheet cards. No money, no logos. Natural skin, real hands with five fingers.")
    jobs.append((f"{iid.lower()}_start", f"{base} THE MOMENT (start of shot {shot}, {name}): {rest} {grip}{tail}", who))
    # END = an EDIT of the START still (rv-asset-bible "changes by editing"): 2026-12-04 independent END frames lost the
    # chips, cards and camera of their START in 7 of 10 interactions.
    jobs.append((f"{iid.lower()}_end", f"Edit the first reference image (the START frame of this shot). Keep EXACTLY the same camera, framing, lens, light, people, wardrobe, table, chips and cards; change ONLY what this action moves: {force} The result must show: {end} Everything not moved by this action stays exactly where it is: {stays}. {phys}{tail}", who))
os.makedirs(K, exist_ok=True)
with open(os.path.join(K, "prompts.md"), "w") as f:
    f.write("# Interaction keyframes (tools/keygen.py), gpt_image_2_6 9:16\n\n" + "\n\n".join(f"## {n}\n{p}" for n, p, _ in jobs) + "\n")
print(len(jobs), "keyframes:", " ".join(n for n, _, _ in jobs))
if mode == "dry": sys.exit(0)

def run(j):
    name, prompt, who = j
    dst = os.path.join(K, name + ".png")
    if mode == "yes" and glob.glob(os.path.join(K, name + ".png")): return f"skip {name}"
    if name.endswith("_end") and mode == "yes" and not os.path.exists(os.path.join(K, name[:-4] + "_start.png")): return f"wait {name}: start frame missing, run again"
    refs = [os.path.join(A, REFS[w]) for w in who] + [os.path.join(A, REFS["room"]), os.path.join(A, REFS["props"])]
    if name.endswith("_end"): refs = [os.path.join(K, name[:-4] + "_start.png"), os.path.join(A, REFS["props"])]  # edit of the start
    ok, msg = imggen.generate(
        prompt=prompt, dst=dst, aspect="9:16", refs=refs, backend=backend,
        model="gpt_image_2_6", res=res, tag=f"{slug}:key-{name}", slug=slug,
        project_dir=P, cost=(mode == "cost"), max_cr="3", force=force, skip_quota_check=True,
    )
    return f"{name}: {msg}" if mode == "cost" else f"{name}: " + ("ok" if ok else msg)
par = 3 if backend == "agy" else 10
with ThreadPoolExecutor(par) as ex:
    for msg in ex.map(run, jobs[:2] if mode == "cost" else jobs): print(msg, flush=True)
