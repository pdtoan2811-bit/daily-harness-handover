#!/usr/bin/env python3
"""assetgen.py - run the Assets stage (rung R1) from assets/asset-prompts.md.

  python3 -I tools/assetgen.py SLUG --cost [--backend agy|hf]    price every sheet (free)
  python3 -I tools/assetgen.py SLUG --yes [--backend agy|hf]     generate (needs 3d gate approved; default backend: agy, 0 cr)
  python3 -I tools/assetgen.py SLUG --yes --only 3,5             only these sheet numbers
  --backend agy (DEFAULT, Banana 3, 0 cr) | hf (Higgsfield combo: seedream_5_5 default)
  --model gpt_image_2_6 | nano_banana_pro | seedream_5_5 | --quality low|medium|high (hf only)
  --test   write to assets/_test/<backend>_<model>_<sheet>.png instead (A/B a model; never skips)
  --force  ignore agy 5-hour quota safety floor

asset-prompts.md: '## SHEET n — assets/<path>.png (...)', then optional 'REFS: topic, topic' (picked refs from
refs/<topic>/refs.json spread over the topics, max 6 refs in all) and 'IMAGES: path, path' (extra files relative to the
project, e.g. assets/props/props.png), then one fenced prompt. @tags in prompts auto-resolve via imggen.py."""
import os, re, sys, json, glob, shutil, subprocess, hashlib
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import imggen

a = sys.argv[1:]
if not a: sys.exit(__doc__)
slug = a[0]; D = os.path.join(HERE, "..", "projects", slug)
cost, yes, force = "--cost" in a, "--yes" in a, "--force" in a
backend = a[a.index("--backend") + 1] if "--backend" in a else imggen.DEFAULT_BACKEND
res = a[a.index("--res") + 1] if "--res" in a else "2k"
model = a[a.index("--model") + 1] if "--model" in a else "seedream_5_5"
quality = a[a.index("--quality") + 1] if "--quality" in a else ("high" if model == "gpt_image_2_6" else None)
test = "--test" in a
only = set(a[a.index("--only") + 1].split(",")) if "--only" in a else None
if not cost and not yes and "--seal" not in a: sys.exit("pass --cost, or --yes only after the owner approved count, model and credits")
if subprocess.run([sys.executable, "-I", os.path.join(HERE, "covcheck.py"), slug, "--plan"]).returncode:
    sys.exit("refused: covcheck --plan failed: plan an image for every @tag / handled object (coverage.md REFERENCE MAP + asset-prompts.md) first")
if yes and subprocess.run([sys.executable, "-I", os.path.join(HERE, "gate.py"), "require", slug, "R1"]).returncode: sys.exit("refused: gate R1")
if yes and backend == "agy":
    try: imggen.check_agy_quota(force=force)
    except RuntimeError as e: sys.exit(str(e))
src = os.path.join(D, "assets", "asset-prompts.md"); t = open(src, encoding="utf-8").read()

def picked(topics, cap=6):
    tps = [x.strip() for x in topics.split(",") if x.strip()]; per = max(1, cap // max(1, len(tps))); out = []
    for tp in tps:
        f = os.path.join(D, "refs", tp, "refs.json")
        if not os.path.exists(f): sys.exit(f"refused: no refs for topic '{tp}'")
        out += [os.path.join(D, "refs", tp, r["file"]) for r in json.load(open(f)) if r.get("picked")][:per]
    return out[:cap]

jobs = []
for m in re.finditer(r"## SHEET (\d+) — (assets/\S+\.png)[^\n]*\n((?:(?:REFS|IMAGES):[^\n]*\n)*)```\n(.*?)```", t, re.S):
    n, rel, meta, prompt = m.group(1), m.group(2), m.group(3), m.group(4).strip()
    if only and n not in only: continue
    refs = []
    for line in meta.splitlines():
        k, v = line.split(":", 1)
        refs += picked(v) if k == "REFS" else [os.path.join(D, x.strip()) for x in v.split(",") if x.strip()]
    for f in refs:
        if not os.path.exists(f): sys.exit(f"refused: missing image {f}")
    jobs.append((n, rel, prompt, refs))
if not jobs: sys.exit("no '## SHEET n — assets/...png' blocks found")

HF_FILE = os.path.join(D, "assets", ".prompt-hashes.json")
HASHES = json.load(open(HF_FILE)) if os.path.exists(HF_FILE) else {}
if "--seal" in a:
    for n, rel, prompt, refs in jobs:
        if os.path.exists(os.path.join(D, rel)): HASHES[rel] = hashlib.sha1((prompt + "|".join(refs)).encode()).hexdigest()[:12]
    json.dump(HASHES, open(HF_FILE, "w"), indent=1); sys.exit(f"sealed {len(HASHES)} sheets")

def run(j):
    n, rel, prompt, refs = j; dst = os.path.join(D, rel); base = os.path.basename(rel)[:-4]
    label = "agy" if backend == "agy" else f"{model}{'-' + quality if quality else ''}"
    if test:
        dst = os.path.join(D, "assets", "_test", f"{label}_{base}.png"); os.makedirs(os.path.dirname(dst), exist_ok=True)
    tag = f"{slug}:asset-{base}" + (f"-test-{label}" if test else "")
    h = hashlib.sha1((prompt + "|".join(refs)).encode()).hexdigest()[:12]
    if not cost and not test and os.path.exists(dst) and HASHES.get(rel) == h: return f"skip {rel} (prompt unchanged)"
    if not cost and not test and os.path.exists(dst) and rel not in HASHES and os.path.getmtime(dst) > os.path.getmtime(src): return f"skip {rel} (newer than the prompts)"
    ok, msg = imggen.generate(
        prompt=prompt, dst=dst, aspect="16:9", refs=refs, backend=backend,
        model=model, res=res, quality=quality, tag=tag, slug=slug, project_dir=D,
        cost=cost, max_cr="3", force=force, skip_quota_check=True,
    )
    if cost: return f"sheet {n} {rel} [{label}, {len(refs)} refs]: {msg}"
    if ok and not test:
        HASHES[rel] = h; json.dump(HASHES, open(HF_FILE, "w"), indent=1)
    return f"ok {rel} ({msg})" if ok else f"FAIL {rel} {msg}"

par = min(len(jobs), 3 if backend == "agy" else len(jobs))
with ThreadPoolExecutor(max_workers=max(1, par)) as ex:
    for msg in ex.map(run, jobs): print(msg, flush=True)
