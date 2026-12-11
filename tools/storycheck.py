#!/usr/bin/env python3
"""storycheck.py - the story gate (tools/storycheck.py). Free, local.
  python3 -I tools/storycheck.py SLUG     reads projects/SLUG/story.md
ERROR when: a required heading is missing or empty; the analogy table has < 5 rows; Cast lists > 2 characters is not checked
(human) but 'VIEWER TEST: PASS' must be present. Exit 1 on any ERROR."""
import re, sys, os
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "projects", sys.argv[1], "story.md")
if not os.path.exists(p): sys.exit("ERROR: story.md missing. Run the story process (tools/storycheck.py) before the script.")
t = open(p, encoding="utf-8").read(); errs = []
H = ["Proposition", "Target", "Goal", "Obstacle", "Turn", "Payoff", "Genre trope", "Analogy table", "Cast and places", "Debate record", "Viewer test"]
for h in H:
    m = re.search(r"^#{1,3}\s*(?:\d+\.\s*)?\**" + re.escape(h) + r"[^\n]*\n(.*?)(?=^#{1,3}\s|\Z)", t, re.M | re.S | re.I)
    bullet = re.search(r"\*\*" + re.escape(h) + r"[^*]*\*\*[:\s]*(\S[^\n]{10,})", t, re.I)  # '- **Obstacle:** text' also counts
    if not ((m and len(m.group(1).strip()) >= 12) or bullet): errs.append(f"heading '{h}' missing or empty")
rows = [l for l in t.splitlines() if l.strip().startswith("|") and not re.match(r"^\|[\s:|-]+\|$", l.strip())]
if len(rows) - 1 < 5: errs.append(f"analogy table needs >= 5 rows (found {max(len(rows)-1,0)})")
if "VIEWER TEST: PASS" not in t: errs.append("no 'VIEWER TEST: PASS' line (fresh-agent test must pass)")
bs = re.search(r"^#{1,3}\s*(?:\d+\.\s*)?\**Beat sheet[^\n]*\n(.*?)(?=^#{1,3}\s|\Z)", t, re.M | re.S | re.I)
if not bs: errs.append("no 'Beat sheet' section (hook, want, obstacle, escalation, lowest point, reveal, climax, resolution, call to action, with seconds)")
else:
    b = bs.group(1).lower()
    keys = ("target", "terrain", "plant", "plan", "strike", "unexpected", "hardest hit", "exit", "cta") if re.search(r"ENGINE:\s*prepared-strike", t) else ("hook", "want", "obstacle", "escalation", "lowest", "reveal", "climax", "resolution", "call to action")
    for k in keys:
        if k not in b: errs.append(f"beat sheet has no '{k}' beat")
    eng = (re.search(r"ENGINE:\s*([\w-]+)", t) or [None, "try-fail-reveal"])[1].lower()
    if eng == "prepared-strike":
        plants = [float(x) for x in re.findall(r"PLANT:[^\n]*?(\d+(?:\.\d+)?)\s*s", t)]
        pays = [float(x) for x in re.findall(r"PAYOFF:[^\n]*?(\d+(?:\.\d+)?)\s*s", t)]
        if len(plants) < 2: errs.append("prepared-strike needs 2+ 'PLANT: ... <n> s' lines")
        if any(p > 15 for p in plants): errs.append("a PLANT lands after 15 s: plant early")
        if len(pays) < len(plants): errs.append("every PLANT needs a 'PAYOFF: ... <n> s' line")
        if any(p < 22 for p in pays): errs.append("a PAYOFF lands before 22 s: pay off after the unexpected")
    else:
        m = re.search(r"product appears[^\d]*(\d+(?:\.\d+)?)\s*s", b)
        if not m: errs.append("beat sheet needs a line 'PRODUCT APPEARS: <n> s'")
        elif float(m.group(1)) < 20: errs.append("the product appears before 20 s: the old way must fail first (try, fail, try, reveal)")
import os as _os
_slug = _os.path.basename(_os.path.dirname(p)) if "p" in dir() else ""
if _slug[:10] >= "2026-12-08" and _slug[:2] == "20":
    for _h, _m in (("CAMERA ARC", "write 'CAMERA ARC:' + a power-per-beat table in story.md (camera-direction sections 1-2): who holds power each beat and where the height flips"),
                   ("EMOTION ARC", "write '## EMOTION ARC' in story.md: each face's tactic and how it changes beat by beat (higgsfield-acting-director)")):
        if _h not in t: errs.append(f"no '{_h}': {_m}")
# 2026-12-09 VFX is a planning tool (the owner; tools/vfxcheck.py): from 2026-12-10 story.md needs a '## VFX PLAN' (table or 'NONE: why').
if _slug[:10] >= "2026-12-10" and _slug[:2] == "20":
    vm = re.search(r"^#{1,3}\s*(?:\d+\w*\.\s*)?\**VFX PLAN[^\n]*\n(.*?)(?=^#{1,3}\s|\Z)", t, re.M | re.S | re.I)
    if not vm: errs.append("no '## VFX PLAN': decide post-production effects with the story (see tools/vfxcheck.py) or write 'NONE: <why>'")
    else:
        body = vm.group(1)
        if not re.search(r"^\s*NONE\s*:\s*\S{8,}", body, re.M):
            vrows = [l for l in body.splitlines() if l.strip().startswith("|") and not re.match(r"^\|[\s:|-]+\|$", l.strip())]
            head = vrows[0].lower() if vrows else ""
            for col in ("effect", "shots", "needs", "anchor", "risk", "fallback"):
                if col not in head: errs.append(f"VFX PLAN table has no '{col}' column")
            data = vrows[1:]
            if not 1 <= len(data) <= 4: errs.append(f"VFX PLAN has {len(data)} effects: want 1-4 (scope: one idea per shot, Museum 2026-12-09)")
            seen = set()
            for r in data:
                cells = [c.strip() for c in r.strip().strip("|").split("|")]
                if len(cells) < 8 or any(not c for c in cells): errs.append(f"VFX PLAN row incomplete: {r.strip()[:50]}")
                low = r.lower()
                if not re.search(r"\b(plate|track|matte|depth)\b", low): errs.append(f"VFX PLAN row names no need (plate/track/matte/depth): {r.strip()[:40]}")
                if "depth" in low and "planned" not in low and "layer" not in low: print("WARN depth mask tool is NOT BUILT: say 'layers' or 'planned' and give a fallback:", r.strip()[:50])
                sh = re.findall(r"\d+", cells[3]) if len(cells) > 3 else []
                for x in sh:
                    if x in seen: errs.append(f"VFX PLAN: shot {x} carries two effects (one per shot)")
                    seen.add(x)
for e in errs: print("ERROR", e)
print(f"-- {len(errs)} error(s)"); sys.exit(1 if errs else 0)
