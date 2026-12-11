#!/usr/bin/env python3
"""shotcheck.py - strict lint of a brief's shot list (the cut-density gate). Free, local.

  python3 -I tools/shotcheck.py SLUG        reads projects/SLUG/brief.md
Reads the markdown table whose header has '#', 's', 'grp', 'picture', 'line'. Rows: | n | 0-1.5 | A or I | picture | line |
Rules (limits in LIMITS, one place; never relax to pass, fix the brief):
  avg shot <= 2.5 s | no shot > 4 s | no gaps/overlaps | one AI group <= 15 s | inserts (I) >= 25% of shots
  words (all 'line' cells) <= 2.7 per second | every shot has a picture | the first shot starts at 0 and has a picture at <= 1.5 s
  at most 25% of generated shots have a still move (locked/static/fixed) | every generated shot has camera | move | emotion columns (after 'line') | a '## Characters' section with wardrobe
  every number in a 'line' appears in the brief's 'Facts allowed' section (digits or spelled-out is not checked, digits only)
  projects from 2026-12-10: every Facts allowed bullet tagged [exact]/[estimate]/[story]; a creator's units/views/view-to-sales/category never [estimate]; "estimate" in a shot only on [estimate] numbers (claim-rules 10)
VOICE NOTATION (owner, 2026-12-05: "voice original", not ElevenLabs laid over). Every spoken line starts with WHO and WHERE IT COMES FROM:
  TAKE mira: "..."    DEFAULT. Spoken in the generated Seedance take (native audio), lips on camera when the mouth is seen.
                        antagonist_1 has no mouth: his voice comes from the take with no lip-sync (fine).
                        Same voice across takes = the same VOICE block (timbre, accent, pace) repeated in every group prompt.
  TAKE theo@5: "..."  a line heard over a real insert (I) or another shot is CARRIED from shot 5's take audio (J/L cut).
                        An insert has no audio of its own: TAKE on an I shot needs @<generated shot n>.
  VO mira: "..."      ElevenLabs voice-over: only when chosen on purpose (narrator, no take to carry it). Not the default.
  CARD: "..."           on-screen text only, not spoken. Combine with " · ", e.g.  TAKE mira: "Read it." · CARD: "acme.example"
  (sound)               take audio / SFX, not speech. An empty cell or "" = silence.
  SYNC = old name for TAKE. EAR = old ElevenLabs-earpiece tag, now an ERROR (use TAKE theo: and say "in her earpiece" in the picture).
Untagged speech is an ERROR (briefs with no tags at all = legacy, a warning only). Words/s counts spoken text only.
INTERCUT (weave-film; owner, 2026-12-04 "dont have 2 code scene in a row", 2026-12-05 "check intercut skills"): no two real inserts (I)
  adjacent (the end card may follow only a story shot too); each insert sits between story shots: question on a face -> the real
  screen -> the reaction. ANONYMISED rival: a line '## Facts allowed' ... 'Source brand (never shown): Name (domain)' bans that name
  and domain from every picture and line; no other domain tha brand domain (local/brand/brand.json) on screen.
DIALOGUE (research/DIGEST-dialogue.md, owner, 2026-12-05): story.md ## DIALOGUE must exist and the brief's TAKE lines, in order,
  must equal it | one speaker per generated shot | a shot lasts at least words x 0.4 + 0.6 s of its own line (0.2 lead + 0.3 tail + gap; prompts agent 2026-12-05 found + 0.3 left 0.3-0.5 s between speakers) | a group's lines
  are one continuous conversation (no line of one of its speakers from another group in between). dialcheck.py lints the talk.
Exit 1 on any ERROR.
"""
import re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hconf
BRAND = hconf.brand()
LIMITS = dict(avg=2.5, max_shot=4.0, group_max=15.0, insert_min=0.25, wps=2.7, first_max=1.5)
LIMITS.update({k: v for k, v in (hconf.taste("limits", {}) or {}).items() if k in LIMITS})   # local/taste/taste.json "limits" overlay
base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "projects")
slug = sys.argv[1]; p = os.path.join(base, slug, "brief.md")
t = open(p, encoding="utf-8").read()
errs = []
rows = []
for ln in t.splitlines():
    c = [x.strip() for x in ln.strip().strip("|").split("|")]
    if len(c) >= 5 and re.fullmatch(r"\d+", c[0]) and re.fullmatch(r"[\d.]+\s*-\s*[\d.]+", c[1]):
        a, b = [float(x) for x in re.split(r"\s*-\s*", c[1])]
        rows.append(dict(n=int(c[0]), a=a, b=b, g=c[2], pic=c[3], line=c[4], cam=c[5] if len(c)>5 else "", move=c[6] if len(c)>6 else "", emo=c[7] if len(c)>7 else ""))
if not rows: sys.exit("ERROR: no shot table found (need rows | n | a-b | grp | picture | line |)")
dur = rows[-1]["b"]
if rows[0]["a"] != 0: errs.append("first shot must start at 0")
for i, r in enumerate(rows):
    d = r["b"] - r["a"]
    if d <= 0: errs.append(f"shot {r['n']}: non-positive length")
    if d > LIMITS["max_shot"]: errs.append(f"shot {r['n']}: {d:.1f}s > {LIMITS['max_shot']}s, cut it")
    if not r["pic"]: errs.append(f"shot {r['n']}: no picture")
    if r["g"] != "I":
        for k, lab in (("cam", "camera angle"), ("move", "camera movement"), ("emo", "emotion")):
            if not r[k]: errs.append(f"shot {r['n']}: no {lab} (owner, 2026-12-04: every generated shot names camera, movement, emotion)")
    if i and abs(r["a"] - rows[i - 1]["b"]) > 0.01: errs.append(f"shot {r['n']}: gap/overlap with previous")
TAG = re.compile(r"^\s*(TAKE|SYNC|VO|EAR)\s+([\w-]+)(?:@(\d+))?\s*:\s*(.*)$|^\s*(CARD)\s*:\s*(.*)$", re.S)
legacy = not any(TAG.match(part) for r in rows for part in r["line"].split(" · "))
for r in rows:
    r["voice"] = []; spoken = []
    for part in [x for x in r["line"].split(" · ") if x.strip() not in ("", '""')]:
        m = TAG.match(part)
        if m and m.group(1):
            kind, who, src, txt = ("TAKE" if m.group(1) == "SYNC" else m.group(1)), m.group(2).lower(), m.group(3), m.group(4).strip()
            r["voice"].append(dict(kind=kind, who=who, src=int(src) if src else None, text=txt.strip('"'))); spoken.append(txt)
            if kind == "EAR": errs.append(f"shot {r['n']}: EAR is retired (ElevenLabs earpiece): use TAKE {who}: and voice it in his take")
            if kind == "TAKE" and r["g"] == "I" and not src: errs.append(f"shot {r['n']}: TAKE on a real insert needs @<shot> (the take whose audio carries over it)")
        elif m: r["voice"].append(dict(kind="CARD", who="", text=m.group(6).strip().strip('"')))
        elif re.fullmatch(r"\(.*\)", part.strip()): r["voice"].append(dict(kind="SFX", who="", text=part.strip()[1:-1]))
        elif legacy: r["voice"].append(dict(kind="?", who="?", text=part.strip().strip('"'))); spoken.append(part)
        else: errs.append(f"shot {r['n']}: untagged line '{part.strip()[:40]}': start it with VO <who>: / EAR <who>: / SYNC <who>: / CARD:")
    r["spoken"] = " ".join(spoken)
if legacy and any(r["line"].strip() for r in rows): print("WARNING: no voice tags (legacy brief): source unknown, tag them TAKE/VO")
avg = dur / len(rows)
if avg > LIMITS["avg"]: errs.append(f"avg shot {avg:.2f}s > {LIMITS['avg']}s ({len(rows)} shots in {dur:.0f}s)")
groups = {}
for r in rows:
    if r["g"] != "I": groups[r["g"]] = groups.get(r["g"], 0) + r["b"] - r["a"]
for g, d in groups.items():
    if d > LIMITS["group_max"]: errs.append(f"AI group {g}: {d:.1f}s > {LIMITS['group_max']}s")
ins = sum(1 for r in rows if r["g"] == "I") / len(rows)
# opt-in (owner, 2026-12-08, Marketing Museum "AI from start to end"): an empty file projects/<slug>/.allow-no-inserts waives the real-page-cut minimum; every other limit stays
if ins < LIMITS["insert_min"] and not os.path.exists(os.path.join(base, slug, ".allow-no-inserts")): errs.append(f"inserts {ins:.0%} < {LIMITS['insert_min']:.0%} real-page cuts")
words = sum(len(re.findall(r"[A-Za-z0-9$.,']+", r["spoken"])) for r in rows)
if words / dur > LIMITS["wps"]: errs.append(f"{words} words in {dur:.0f}s = {words/dur:.2f} w/s > {LIMITS['wps']}")
gen = [r for r in rows if r["g"] != "I"]
# camera-direction + shotplan.py lints (2026-12-11): applies to projects dated 2026-12-08 or later
has_shotplan = bool(re.search(r"(?im)^SHOTPLAN:\s*\S+", t))
if re.match(r"(\d{4}-\d{2}-\d{2})", slug) and re.match(r"(\d{4}-\d{2}-\d{2})", slug).group(1) >= "2026-12-08" and len(gen) >= 8:
    mv = [r["move"].lower() for r in gen]
    nh = sum("handheld" in m or "handheld" in r["cam"].lower() for m, r in zip(mv, gen))
    if nh > 1 or (not has_shotplan and nh != 1): errs.append(f"{nh} handheld shots: at most ONE, at the break (camera-direction)")
    pushes = [bool(re.search(r"\b(push|dolly in)\b", m)) for m in mv]
    for i in range(1, len(gen)):
        if pushes[i] and pushes[i - 1]: errs.append(f"shots {gen[i-1]['n']}-{gen[i]['n']}: two push-ins in a row (camera-direction)")
    for r, m in zip(gen, mv):
        if re.search(r"\b(slow|slowly|smooth|smoothly|gentle|gently|fast|dramatic|cinematic)\b", m): errs.append(f"shot {r['n']}: speed adjective in the move cell, use metres, degrees or a radius (camera-direction)")
    lens85 = [r["n"] for r in gen if re.search(r"\b(85|100) ?mm", r["cam"])]
    if not has_shotplan and len(lens85) > 3: errs.append(f"{len(lens85)} long-lens shots {lens85}: at most 3 without a SHOTPLAN: recipe")
    for r in gen:
        if not re.search(r"\d", r["move"]) and not re.search(r"(?i)locked|rack|handheld|tilt|drift", r["move"]): errs.append(f"shot {r['n']}: the move has no number (camera-direction)")
if re.match(r"\d{4}-\d{2}-\d{2}", slug) and slug[:10] >= "2026-12-12" and len(gen) >= 8 and not has_shotplan:
    errs.append("no 'SHOTPLAN: <scene|template>' line in brief.md: run tools/shotplan.py --type <scene> --duration <s> --brief --fit first (skill camera-direction)")
lk = [r["n"] for r in gen if re.fullmatch(r"(?i)\s*(locked|static|fixed)\s*", r.get("move", "") or "")]
if gen and len(lk) / len(gen) > 0.25: errs.append(f"{len(lk)} of {len(gen)} generated shots are locked/still ({lk}): max 25%, give each a motivated move (push, drift, arc, track, tilt, rack) (owner, 2026-12-04: no still shots)")
if not re.search(r"^## Characters", t, re.M): errs.append("no '## Characters' section (who is in it + how each is dressed in THIS story)")
m = re.search(r"## Facts allowed(.*?)(\n## |\Z)", t, re.S)
facts = m.group(1) if m else ""
for r in rows:
    for num in re.findall(r"\$?\d[\d,.]*K?", " ".join(v["text"] for v in r["voice"])):
        n = num.strip(".,")
        if n and n not in facts: errs.append(f"shot {r['n']}: number '{n}' not in Facts allowed")
# EXACT vs ESTIMATE (owner, 2026-12-10, Follow the Creator 0:54: "we know exact for creators"; facts/product.md
# "TikTok Shop creator data", claim-rules 10). Projects from 2026-12-10: every Facts allowed bullet is tagged [exact] / [estimate] / [story];
# a creator's units / sales / views / view-to-sales / category may not be [estimate]; a shot that says "estimate" (line or picture)
# needs an [estimate] bullet and may not carry a number that only an [exact] bullet holds.
if re.match(r"\d{4}-\d{2}-\d{2}", slug) and slug[:10] >= "2026-12-10" and facts:
    fb = [l.strip() for l in facts.splitlines() if l.strip().startswith("- ")]
    tag = {k: " ".join(l for l in fb if f"[{k}]" in l) for k in ("exact", "estimate", "story")}
    for l in fb:
        if not re.search(r"\[(exact|estimate|story)\]", l): errs.append(f"Facts allowed bullet without [exact]/[estimate]/[story]: '{l[:60]}' (claim-rules 10)")
        if "[estimate]" in l and re.search(r"(?i)creator", l) and re.search(r"(?i)units|sold|sales|views|conversion|view-to-sale|categor", l):
            errs.append(f"Facts allowed: a creator's units / views / view-to-sales / category are EXACT, not [estimate]: '{l[:60]}' (facts/product.md)")
    for r in rows:
        said = " ".join(v["text"] for v in r["voice"])
        if not re.search(r"(?i)estimat", re.sub(r"(?i)\b(no|not|never|nothing)\W+(\w+\W+){0,2}\W*estimat\w*", "", said + " " + r["pic"])): continue   # "no estimate" is not a claim
        if not tag["estimate"]: errs.append(f"shot {r['n']}: says 'estimate' but no Facts allowed bullet is tagged [estimate] (claim-rules 10)")
        for n in (x.strip(".,") for x in re.findall(r"\$?\d[\d,.]*K?", said)):
            if n and n in tag["exact"] and n not in tag["estimate"]: errs.append(f"shot {r['n']}: calls '{n}' an estimate but Facts allowed holds it as [exact]")
gen_n = {r["n"] for r in rows if r["g"] != "I"}
for r in rows:
    for v in r["voice"]:
        if v.get("src") and v["src"] not in gen_n: errs.append(f"shot {r['n']}: @{v['src']} is not a generated shot")
for i in range(1, len(rows)):
    if rows[i]["g"] == "I" and rows[i - 1]["g"] == "I": errs.append(f"shots {rows[i-1]['n']}-{rows[i]['n']}: two real inserts in a row: put a story shot between them (intercut rule)")
sb = re.search(r"Source brand \(never shown\):\s*([^(.\n]+?)\s*\(([^)\s]+)\)", t)
for r in rows:
    txt = (r["pic"] + " " + r["line"]).lower()
    if sb and (sb.group(1).strip().lower() in re.findall(r"[a-z0-9.'-]+", txt) or sb.group(2).lower() in txt): errs.append(f"shot {r['n']}: names the source brand '{sb.group(1).strip()}': anonymise it on screen")
    for dom in re.findall(r"\b[a-z0-9-]+\.(?:com|co|io|ai|net|shop|store)\b", txt):
        if dom != BRAND["domain"].lower(): errs.append(f"shot {r['n']}: domain '{dom}' on screen: only {BRAND['domain']} may appear")
# --- DIALOGUE (research/DIGEST-dialogue.md; owner, 2026-12-05 "adopt the method as the default") -------------
def _sw(t):
    n = 0
    for w in re.findall(r"[A-Za-z0-9'$.,-]+", t):
        d = re.sub(r"\D", "", w)
        n += (3 if len(d) >= 3 else 1) if d else (1 if re.search(r"[A-Za-z]", w) else 0)
    return n
# overhead per own-shot line: 0.6 s when another speaker follows (0.2 lead + 0.3 tail + 0.1 gap), 0.3 s when the SAME speaker continues in the next spoken shot (no gap to leave; owner, 2026-12-09 "denser lines": the check double-charged long lines cut across two shots)
_own = [(r["n"], v["who"]) for r in rows for v in r["voice"] if v["kind"] == "TAKE" and not v.get("src")]
def _ovh(n, who):
    i = max(k for k, x in enumerate(_own) if x[0] == n and x[1] == who)
    return 0.3 if i + 1 < len(_own) and _own[i + 1][1] == who else 0.6
for r in gen:
    who = {v["who"] for v in r["voice"] if v["kind"] == "TAKE" and not v.get("src")}
    if len(who) > 1: errs.append(f"shot {r['n']}: {len(who)} speakers {sorted(who)}: one speaker per shot, cut on the speaker change")
    need = sum(_sw(v["text"]) * 0.4 + _ovh(r["n"], v["who"]) + 0.3 * (v["text"].count("...") + v["text"].count("\u2026")) for v in r["voice"] if v["kind"] == "TAKE" and not v.get("src"))
    if need and r["b"] - r["a"] + 0.01 < need: errs.append(f"shot {r['n']}: line needs {need:.1f}s (words x 0.4 + 0.6 + 0.3 per '...' pause: 0.2 s lead, 0.3 s tail, room for the 0.6-0.8 s gap to the next speaker), shot is {r['b']-r['a']:.1f}s: time the shot from the line")
# carried lines (TAKE who@n on an insert): the take n plus the insert it runs over must last as long as the line needs (honest length, nothing hidden)
_by = {r["n"]: r for r in rows}
for r in rows:
    for v in r["voice"]:
        if v["kind"] == "TAKE" and v.get("src") and v["src"] in _by:
            need = _sw(v["text"]) * 0.4 + 0.6 + 0.3 * (v["text"].count("...") + v["text"].count("\u2026"))
            win = (_by[v["src"]]["b"] - _by[v["src"]]["a"]) + (r["b"] - r["a"] if r["n"] != v["src"] else 0)
            if win + 0.01 < need: errs.append(f"shot {r['n']}: carried line (take @{v['src']}) needs {need:.1f}s but take + insert last {win:.1f}s")
seq = [(r["g"], v["who"], v["text"]) for r in rows if r["g"] != "I" for v in r["voice"] if v["kind"] == "TAKE" and not v.get("src")]
for g in sorted({x[0] for x in seq}):
    idx = [i for i, x in enumerate(seq) if x[0] == g]; mine = {seq[i][1] for i in idx}
    for i in range(idx[0], idx[-1] + 1):
        if seq[i][0] != g and seq[i][1] in mine:
            errs.append(f"group {g}: its lines are not one continuous conversation ({seq[i][1]}'s \"{seq[i][2][:30]}\" from group {seq[i][0]} sits between them): group takes by conversation in story order")
            break
sp = os.path.join(base, slug, "story.md")
st = open(sp, encoding="utf-8").read() if os.path.exists(sp) else ""
dm = re.search(r"^## DIALOGUE\b[^\n]*\n(.*?)(?=^## |\Z)", st, re.S | re.M)
if dm:
    norm = lambda x: re.sub(r"[^a-z0-9 ]", "", re.sub(r"\s+", " ", x.lower())).split()
    ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
    TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
    def n2w(n):
        if n < 20: return ONES[n]
        if n < 100: return TENS[n // 10] + (ONES[n % 10] if n % 10 else "")
        if n < 1000: return ONES[n // 100] + " hundred" + (" " + n2w(n % 100) if n % 100 else "")
        return n2w(n // 1000) + " thousand" + (" " + n2w(n % 1000) if n % 1000 else "")
    def spell(x):
        return " ".join(n2w(int(w)) if w.isdigit() else w for w in norm(x.replace(",", ""))).replace(" and ", " ")
    want = spell(" ".join(re.findall(r'^\s*-\s*[\w-]+\s*\[[^\]]*\]\s*(?:\([^)]*\)\s*)?:\s*"(.+)"\s*$', dm.group(1), re.M)))
    # a line CARRIED over an insert (TAKE who@n) is part of the talk too, in picture order (owner, 2026-12-09)
    seq_all = [(r["g"], v["who"], v["text"]) for r in rows for v in r["voice"] if v["kind"] == "TAKE"]
    got = spell(" ".join(x[2] for x in seq_all))
    if want != got:
        import difflib
        d = [w for w in difflib.ndiff(want.split(), got.split()) if w[0] in "+-"][:8]
        errs.append(f"the brief's spoken lines differ from story.md ## DIALOGUE (the talk is written first; change it there): {' '.join(d)}")
else:
    errs.append("story.md has no ## DIALOGUE: write the talk as one scene first and pass tools/dialcheck.py (research/DIGEST-dialogue.md)")
if "--json" in sys.argv:
    import json
    print(json.dumps(dict(shots=len(rows), dur=dur, avg=round(avg,2), groups={k: round(v,1) for k,v in groups.items()}, inserts=round(ins,2), words=words, wps=round(words/dur,2), errors=errs, limits=LIMITS, rows=rows)))
    sys.exit(1 if errs else 0)
print(f"{len(rows)} shots, {dur:.0f}s, avg {avg:.2f}s, groups {({k: round(v,1) for k,v in groups.items()})}, inserts {ins:.0%}, {words} words")
for e in errs: print("ERROR:", e)
sys.exit(1 if errs else 0)
