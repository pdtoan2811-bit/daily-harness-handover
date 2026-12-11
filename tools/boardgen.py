#!/usr/bin/env python3
"""boardgen.py - run the Storyboard + Moodboard stage.

  python3 -I tools/boardgen.py SLUG --yes                      DEFAULT: agy native Banana 3 (0 cr): storyboard sheets (16:9) + 1 hero moodboard still (9:16, with refs)
  python3 -I tools/boardgen.py SLUG --backend hf --res 1k --yes  Higgsfield combo: storyboard (gpt_image_2_6, 16:9) + all moodboard stills (soul_cinematic, 9:16)
  python3 -I tools/boardgen.py SLUG --dry [--backend agy|hf]   print the assembled prompts only
  python3 -I tools/boardgen.py SLUG --cost [--backend agy|hf]  price every job (free)
  Flags: --all-moodboard (generate all moodboard stills under agy instead of 1 hero still), --par N, --force (ignore agy quota floor).

Reads prompts/storyboard.md (## CONTINUITY fenced block + one fenced block per '## SHEET n'; the line
'[CONTINUITY block above, verbatim]' is replaced by the block) and prompts/moodboard.md ('Shared look:' + numbered lines).
Picked refs (owner, 2026-12-05, reference first): a line 'REFS: topic, topic' right under a '## SHEET' heading, or a trailing
'[REFS: topic, topic]' on a moodboard line, sends up to 2 picked refs per topic (refs/<topic>/refs.json, max 6).
Sheets are saved as sheet<k>_panels_<first>-<last>.png.
Skips outputs that already exist. Needs the 'moodboard' gate's rung M (prompts approved)."""
import os, re, sys, subprocess, glob, shutil, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import imggen

slug = sys.argv[1]; D = os.path.join(HERE, "..", "projects", slug)
backend = sys.argv[sys.argv.index("--backend") + 1] if "--backend" in sys.argv else imggen.DEFAULT_BACKEND
res = sys.argv[sys.argv.index("--res") + 1] if "--res" in sys.argv else "1k"
dry = "--dry" in sys.argv; cost = "--cost" in sys.argv; force = "--force" in sys.argv
all_mb = "--all-moodboard" in sys.argv
if not dry and not cost:
    if "--yes" not in sys.argv: sys.exit("refused: pass --yes only after the owner approved count, model, credits")
    if subprocess.run([sys.executable, "-I", os.path.join(HERE, "gate.py"), "require", slug, "M"]).returncode: sys.exit("refused: gate M")
    if backend == "agy":
        try: imggen.check_agy_quota(force=force)
        except RuntimeError as e: sys.exit(str(e))

sb = open(os.path.join(D, "prompts", "storyboard.md"), encoding="utf-8").read()
cont = re.search(r"## CONTINUITY.*?```\n(.*?)```", sb, re.S).group(1).strip()
def picked(topics, cap=6):
    out = []; tps = [x.strip() for x in topics.split(",") if x.strip()]; per = max(1, cap // max(1, len(tps)))
    for tp in tps:
        f = os.path.join(D, "refs", tp, "refs.json")
        if not os.path.exists(f): sys.exit(f"refused: no refs for topic '{tp}'")
        out += [os.path.join(D, "refs", tp, r["file"]) for r in json.load(open(f)) if r.get("picked")][:per]
    return out[:cap]

jobs = []
for m in re.finditer(r"## SHEET (\d+) of \d+([^\n]*)\n(?:REFS:([^\n]*)\n)?```\n(.*?)```", sb, re.S):
    p = m.group(4).replace("[CONTINUITY block above, verbatim]", cont).strip()
    nums = re.findall(r"\d+", m.group(2).split("panels")[-1]) if "panels" in m.group(2) else []
    name = f"sheet{m.group(1)}_panels_{nums[0]}-{nums[-1]}" if nums else f"sheet-{m.group(1)}"
    refs = picked(m.group(3)) if m.group(3) else []
    jobs.append(("storyboard", name, "gpt_image_2_6", "16:9", p, refs))

mb = open(os.path.join(D, "prompts", "moodboard.md"), encoding="utf-8").read()
shared = re.search(r"^Shared look:(.*)$", mb, re.M).group(1).strip()
mb_matches = list(re.finditer(r"^(\d+)\.\s+([A-Z' ]+?)\s+—\s+(.*)$", mb, re.M))
# Under agy (owner, 2026-12-11): only ONE hero look still (with refs), no 6x soul_cinematic stills.
if backend == "agy" and not all_mb:
    mb_matches = mb_matches[:1]
for m in mb_matches:
    name = m.group(2).strip().lower().replace(" ", "-").replace("'", "")
    body = m.group(3); rm = re.search(r"\s*\[REFS:([^\]]*)\]\s*$", body)
    refs = picked(rm.group(1)) if (rm and backend == "agy") else []  # NEVER refs on soul_cinematic (hf); agy takes refs cleanly
    if rm: body = body[:rm.start()]
    suffix = "agy" if backend == "agy" else "soul_cinematic"
    jobs.append(("moodboard", f"{m.group(1)}-{name}-{suffix}", "soul_cinematic", "9:16", f"{body} {shared}", refs))

def run(job):
    folder, name, hf_model, aspect, prompt, refs = job
    out = os.path.join(D, folder); os.makedirs(out, exist_ok=True)
    if glob.glob(os.path.join(out, name + ".*")): return f"skip {folder} {name}"
    label = f"agy:banana3" if backend == "agy" else f"hf:{hf_model}"
    if dry:
        _, all_refs = imggen.resolve_tags(prompt, project_dir=D, extra_refs=refs) if backend == "agy" else (prompt, refs)
        return f"--- {folder}/{name} [{label}, {aspect}, {len(all_refs)} refs] {len(prompt.split())} words\n{prompt[:300]}...\n"
    dst = os.path.join(out, name + ".png")
    ok, msg = imggen.generate(
        prompt=prompt, dst=dst, aspect=aspect, refs=refs, backend=backend,
        model=hf_model, res=res, tag=f"{slug}:{name}", slug=slug, project_dir=D,
        cost=cost, max_cr="2", force=force, skip_quota_check=True,
    )
    if cost: return f"{folder}/{name} [{label}]: {msg}"
    return f"{'ok' if ok else 'FAIL'} {folder} {name} — {msg}"

from concurrent.futures import ThreadPoolExecutor
default_par = 3 if backend == "agy" else 6
par = int(sys.argv[sys.argv.index("--par") + 1]) if "--par" in sys.argv else default_par
with ThreadPoolExecutor(max_workers=1 if dry else par) as ex:
    for msg in ex.map(run, jobs): print(msg, flush=True)
