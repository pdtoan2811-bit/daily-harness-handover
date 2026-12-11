#!/usr/bin/env python3
"""stretch.py - re-generate shots that Seedance made shorter than planned, with Wan 3.0 first/last-frame (cheap), so the
edit gets the planned length without a frozen hold. Spends credits: ask the owner first (owner, 2026-12-04: "regen them with wan 3.0").

  python3 -I tools/stretch.py SLUG --cost        list short shots + price (free)
  python3 -I tools/stretch.py SLUG --yes         generate in parallel -> projects/SLUG/takes/fix/shot_<n>.mp4

Reads projects/SLUG/edit/cuts.json (written by autocut.py). For each shot with short_by > 0.05 s:
start_image = the segment's first frame, end_image = its last frame, prompt = that shot's line from prompts/g_<G>.md
(the same action, one continuous shot), wan3_0 480p, 2 s (its minimum), no audio. autocut.py then trims the planned
length out of it (the window with the most motion)."""
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))); import hconf
import os, re, sys, json, glob, subprocess, shutil
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
HF = str(hconf.HFGEN)
slug = sys.argv[1]; P = os.path.join(HERE, "..", "projects", slug); FX = os.path.join(P, "takes", "fix")
cost = "--cost" in sys.argv
if not cost and "--yes" not in sys.argv: sys.exit("refused: --yes only after the owner approved count, model, credits")
if not cost:
    gp = os.path.join(P, "gate-wanfix.md")
    if not os.path.exists(gp) or not open(gp).read().lstrip().startswith("GO"): sys.exit("refused: gate-wanfix.md must start with GO")
rep = json.load(open(os.path.join(P, "edit", "cuts.json")))
jobs = []
for g, r in rep.items():
    if not r.get("take"): continue
    lines = [l for l in open(os.path.join(P, "prompts", f"g_{g}.md"), encoding="utf-8").read().splitlines() if re.search(r"— SHOT \d+ —", l)]
    style = "Photoreal, one continuous shot with no cuts, the same people, room, light and camera as the first and last frames; calm natural motion; no text, no music."
    for i, s in enumerate(r["shots"]):
        if s.get("short_by", 0) > 0.05 and "segment" in s and not os.path.exists(os.path.join(FX, f"shot_{s['n']}.mp4")):
            act = re.sub(r"^.*?— SHOT \d+ — [^:]*:\s*", "", lines[i]) if i < len(lines) else ""
            act = re.sub(r"\s*END STATE:.*$", "", act)
            act = re.sub(r"@\w+", lambda m: {"@mira": "the young woman", "@antagonist_1": "the man with the yellow smiley-sphere head"}.get(m.group(0), "the"), act)
            jobs.append(dict(n=s["n"], g=g, take=os.path.join(P, "takes", r["take"]), seg=s["segment"], prompt=f"{act} {style}"))
print(len(jobs), "short shots:", [j["n"] for j in jobs])

def run(j):
    os.makedirs(FX, exist_ok=True)
    a, b = j["seg"]; f0, f1 = os.path.join(FX, f"s{j['n']}_first.png"), os.path.join(FX, f"s{j['n']}_last.png")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a + 0.04:.3f}", "-i", j["take"], "-frames:v", "1", f0])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{b - 0.06:.3f}", "-i", j["take"], "-frames:v", "1", f1])
    out = os.path.join(FX, f"_tmp{j['n']}")
    cmd = ["node", HF, "cost" if cost else "create", "wan3_0", "--prompt", j["prompt"], "--duration", "2", "--resolution", "480p",
           "--generate_audio", "false", "--aspect_ratio", "9:16", "--start-image", f0, "--end-image", f1]
    if not cost: cmd += ["--yes", "--max", "4", "--out", out, "--tag", f"{slug}-wanfix-{j['n']}"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if not cost:
        v = glob.glob(os.path.join(out, "*.mp4"))
        if v: shutil.move(v[0], os.path.join(FX, f"shot_{j['n']}.mp4"))
        shutil.rmtree(out, ignore_errors=True)
        return f"shot {j['n']}: " + ("ok" if v else "FAIL " + (r.stdout + r.stderr)[-200:])
    return f"shot {j['n']}: " + (r.stdout + r.stderr).strip().splitlines()[-1]
with ThreadPoolExecutor(max(1, min(8, len(jobs)))) as ex:
    for m in ex.map(run, jobs): print(m, flush=True)
