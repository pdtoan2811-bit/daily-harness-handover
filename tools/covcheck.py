#!/usr/bin/env python3
"""covcheck.py - raccord / coverage gate (F44). Free, local.

  python3 -I tools/covcheck.py SLUG            prompts mode: assets/coverage.md must exist and every prompt shot must name a camera position defined in it
  python3 -I tools/covcheck.py SLUG --assets   assets mode: every camera position needs a plate file assets/**/<id>*.png|jpg OR a labelled room/scene sheet
      declared in coverage.md as a line:  SHEET assets/rooms/warehouse.png covers W-C1 W-C2 W-C3 ...   (one image, many views: cheaper)

coverage.md must hold: a room plan per @loc (compass walls NORTH/SOUTH/EAST/WEST + where people and key props are),
camera positions as 'ID - looking DIRECTION ...' lines (ID like W-C1, V-C2), and a PEOPLE section with handedness.
Prompt rules (ERROR): each '- SHOT n -' line names a defined camera id; each @loc_ used is named in coverage.md;
each prompt points at coverage.md / ROOM PLAN. WARN: a shot using left/right with no compass word; two locations in one prompt (needs plates for both).
REFERENCE MAP (owner, 2026-12-06 "a lot of assets we interact with have no asset image"): coverage.md '## REFERENCE MAP' with one
  '@tag -> <file relative to the project> (I1 I6)' line per '@tag = ...' defined in prompts/g_*.md (people, places, props, vehicles), and
  'PROP SHEET <file> covers @tag @tag ...' (each object in its states on a neutral ground). Every I<n> must sit on a map line whose file is a
  PROP SHEET or a room SHEET (the object itself, not only the hands sheet). All modes: every @tag mapped. --plan (assetgen/R1 ledger): every mapped
  file exists OR has a '## SHEET n — <file>' block in assets/asset-prompts.md. --assets: every mapped file exists.
  python3 -I tools/covcheck.py SLUG --plan    the asset plan + prompt gate (run before quoting assets)
INTERACTIONS (2026-12-04): behaviour sheets cover every I<n> in --assets mode; '## INTERACTIONS' with '- I<n> ... REST: GRIP: FORCE: STAYS: END:' lines; a prompt shot whose action uses hands on an object must name its I-id.
Exit 1 on any ERROR."""
import re, sys, os, glob
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "projects", sys.argv[1])
errs, warns = [], []
cp = os.path.join(D, "assets", "coverage.md")
if not os.path.exists(cp): sys.exit("ERROR: assets/coverage.md missing. Write the floor plan, camera positions and pose panels BEFORE the prompts (rv-asset-bible, 'Coverage').")
cov = open(cp, encoding="utf-8").read()
ids = set(re.findall(r"^\s*-\s*((?:[A-Z]+-)?C\d+)\b", cov, re.M))
if not ids: errs.append("coverage.md defines no camera positions (lines like '- W-C1 ... looking NORTH')")
for w in ("NORTH", "SOUTH", "EAST", "WEST"):
    if w not in cov: errs.append(f"coverage.md has no {w} wall: describe every room by compass walls")
if not re.search(r"PEOPLE", cov) or not re.search(r"(?i)handed|LEFT hand|RIGHT hand", cov): errs.append("coverage.md needs a PEOPLE section with poses and handedness")
# INTERACTIONS (owner, 2026-12-04: "even stricter rule on how people interact with objects"): every hand-object action
# is specified once, physically, and every prompt shot with such an action names its id (I1, I2 ...).
inter = {}
im = re.search(r"^## INTERACTIONS(.*?)(?=^## |\Z)", cov, re.S | re.M)
if not im: errs.append("coverage.md has no '## INTERACTIONS' section (one '- I<n> ...' line per hand-object action: object rest state, grip/contact, force direction + speed, what does NOT move, end state)")
else:
    for m in re.finditer(r"^\s*-\s*(I\d+)\b(.*)$", im.group(1), re.M):
        inter[m.group(1)] = m.group(2)
        for k in ("REST", "GRIP", "FORCE", "STAYS", "END"):
            if k not in m.group(2): errs.append(f"interaction {m.group(1)}: missing {k}:")
HANDS = re.compile(r"(?i)\b(push|pushes|pushing|lift|lifts|flip|flips|turn[s]? (?:his|her)|slide|slides|tap|taps|rake|rakes|sweep|sweeps|lays|picks? up|grab|holds?|scoop)\b")
sheets = {}
for m in re.finditer(r"^SHEET\s+(\S+)\s+covers\s+(.+)$", cov, re.M):
    for i in re.findall(r"(?:[A-Z]+-)?C\d+", m.group(2)): sheets[i] = m.group(1)
if "--assets" in sys.argv:
    # every interaction is covered by a BEHAVIOUR SHEET (objects in all states + how hands move them), declared as
    # 'INTERACTION SHEET <file> covers I1 I2 ...' (owner, 2026-12-04: guidance sheets for the video model, not per-shot keyframes)
    cover = {}
    for m in re.finditer(r"^INTERACTION SHEET\s+(\S+)\s+covers\s+(.+)$", cov, re.M):
        if not os.path.isfile(os.path.join(D, m.group(1))): errs.append(f"interaction sheet {m.group(1)} listed but the file is missing")
        for x in re.findall(r"I\d+", m.group(2)): cover[x] = m.group(1)
    for x in sorted(inter, key=lambda v: int(v[1:])):
        if x not in cover: errs.append(f"interaction {x}: no behaviour sheet covers it (coverage.md line 'INTERACTION SHEET assets/props/<sheet>.png covers {x} ...')")
    for i in sorted(ids):
        if i in sheets:
            if not os.path.isfile(os.path.join(D, sheets[i])): errs.append(f"{i}: sheet {sheets[i]} listed in coverage.md but the file is missing")
            continue
        if not [f for e in ("png", "jpg") for f in glob.glob(os.path.join(D, "assets", "**", i.lower() + "*." + e), recursive=True)]:
            errs.append(f"no plate for camera position {i}: name the file assets/.../{i.lower()}*.png")
else:
    for f in sorted(glob.glob(os.path.join(D, "prompts", "g_*.md"))):
        t = open(f, encoding="utf-8").read(); n = os.path.basename(f)
        if "coverage.md" not in t and "ROOM PLAN" not in t: errs.append(f"{n}: no pointer to coverage.md / ROOM PLAN")
        locs = set(re.findall(r"@(loc_\w+)", t))
        for l in locs:
            if l not in cov: errs.append(f"{n}: @{l} has no room plan in coverage.md")
        if len(locs - {"loc_city"}) > 1: warns.append(f"{n}: two locations in one generation ({', '.join(sorted(locs))}): needs plates for both and a clear cut")
        for ln in t.splitlines():
            m = re.search(r"— SHOT (\d+) —", ln)
            if not m: continue
            used = set(re.findall(r"\b((?:[A-Z]+-)?C\d+)\b", ln))
            if not (used & ids): errs.append(f"{n} shot {m.group(1)}: names no camera position from coverage.md ({', '.join(sorted(ids)) or 'none'})")
            elif used - ids: errs.append(f"{n} shot {m.group(1)}: unknown camera {', '.join(sorted(used - ids))}")
            act = re.sub(r"Camera move:[^.]*\.", "", ln)  # camera moves and eyelines are not hand actions
            act = re.sub(r'"[^"]*"', "", act)  # spoken dialogue inside quotes is not a hand-object action
            act = re.sub(r"(?i)\b(dolly|push(?:es)?|pull(?:s)?) (in|out|up|down)\b|\beyes (lift|lifts)\b|\bholds? (his|her|the) (gaze|breath)\b|\b(physical|slow) (push|pull)\b", "", act)
            if HANDS.search(act):
                iu = set(re.findall(r"\b(I\d+)\b", ln))
                if not iu: errs.append(f"{n} shot {m.group(1)}: hand-object action but no interaction id (I<n>) from coverage.md INTERACTIONS")
                elif iu - set(inter): errs.append(f"{n} shot {m.group(1)}: unknown interaction {', '.join(sorted(iu - set(inter)))}")
            if re.search(r"(?i)\b(left|right)\b", ln) and not re.search(r"NORTH|SOUTH|EAST|WEST|north|south|east|west", ln): warns.append(f"{n} shot {m.group(1)}: left/right with no compass word")
# REFERENCE MAP (2026-12-06): every @tag a take loads has an image, and every handled object has a clean prop image.
rm = re.search(r"^## REFERENCE MAP(.*?)(?=^## |\Z)", cov, re.S | re.M)
rmap = {}
if not rm: errs.append("coverage.md has no '## REFERENCE MAP' ('@tag -> assets/props/props.png (I1)' per @tag the take prompts define)")
else:
    for m in re.finditer(r"^\s*-?\s*(@\w+)\s*->\s*(\S+)(.*)$", rm.group(1), re.M): rmap[m.group(1)] = (m.group(2), set(re.findall(r"\bI\d+\b", m.group(3))))
propsheets = {m.group(1) for m in re.finditer(r"^PROP SHEET\s+(\S+)\s+covers\s+(.+)$", cov, re.M)}
roomsheets = {m.group(1) for m in re.finditer(r"^SHEET\s+(\S+)\s+covers", cov, re.M)}
for f in sorted(glob.glob(os.path.join(D, "prompts", "g_*.md"))):
    for tag in re.findall(r"^(@\w+) = ", open(f, encoding="utf-8").read(), re.M):
        if tag not in rmap: errs.append(f"{os.path.basename(f)}: {tag} has no image: add '{tag} -> <file>' to coverage.md REFERENCE MAP (and a sheet for it)")
for x in sorted(inter, key=lambda v: int(v[1:])):
    if not any(x in ids_ and fl in propsheets | roomsheets for fl, ids_ in rmap.values()):
        errs.append(f"interaction {x}: the object it handles has no prop image (put {x} on a REFERENCE MAP line pointing at a PROP SHEET or room SHEET)")
if rmap and not propsheets and inter: errs.append("no 'PROP SHEET <file> covers @tag ...' line: handled objects need a props sheet (rv-asset-bible default set)")
apf = os.path.join(D, "assets", "asset-prompts.md"); ap = open(apf, encoding="utf-8").read() if os.path.exists(apf) else ""
planned = set(re.findall(r"^## SHEET \d+ — (assets/\S+\.png)", ap, re.M))
for tag, (fl, _) in sorted(rmap.items()):
    have = os.path.isfile(os.path.normpath(os.path.join(D, fl)))
    if "--assets" in sys.argv and not have: errs.append(f"{tag}: image {fl} is missing")
    if "--plan" in sys.argv and not have and fl not in planned: errs.append(f"{tag}: {fl} neither exists nor has a '## SHEET n — {fl}' prompt in assets/asset-prompts.md")
if "--plan" in sys.argv:
    for fl in sorted(propsheets | roomsheets | set(re.findall(r"^INTERACTION SHEET\s+(\S+)", cov, re.M))):
        if not os.path.isfile(os.path.join(D, fl)) and fl not in planned: errs.append(f"sheet {fl} declared in coverage.md but no prompt block in asset-prompts.md")
    if os.path.isfile(os.path.join(D, "assets", "blockout", "animatic.json")):
        for fl in sorted(roomsheets):
            m = re.search(r"^## SHEET \d+ — " + re.escape(fl) + r"[^\n]*\n((?:(?:REFS|IMAGES):[^\n]*\n)*)", ap, re.M)
            if m and "layout_sheet" not in m.group(1):
                errs.append(f"room sheet {fl} must bind 'IMAGES: assets/blockout/layout_sheet*.png' (run kit3d/build.py --blender first and repaint the 3D layout sheet, never freehand)")
for w in warns: print("WARN ", w)
for e in errs: print("ERROR", e)
print(f"-- {len(errs)} error(s), {len(warns)} warning(s)"); sys.exit(1 if errs else 0)
