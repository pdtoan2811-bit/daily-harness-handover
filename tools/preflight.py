#!/usr/bin/env python3
"""preflight.py - free lint for a timed Seedance prompt (the R0 gate).

Usage: python3 -I tools/preflight.py PROMPT.md [--total SECONDS] [--shots shots.yaml]
Exit 1 if any ERROR. Warnings need a reason in the ledger notes.
Rules map to failure IDs in research/SYNTHESIS.md (F01-F29).
"""
import re, sys, argparse

FOV_OK = {8, 12, 18, 29, 47, 63, 84, 107, 180}
NEG_CTX = re.compile(r"(no|without|never|not|avoid|nor)\W+(\w+\W+){0,3}$", re.I)

def flat(t):
    return re.sub(r"\s+", " ", t)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("prompt")
    ap.add_argument("--total", type=float)
    ap.add_argument("--shots")
    a = ap.parse_args()
    raw = open(a.prompt, encoding="utf-8").read()
    t = flat(raw)
    errs, warns, info = [], [], []
    E = lambda m: errs.append(m)
    W = lambda m: warns.append(m)

    # --- timeline ---------------------------------------------------------
    st = re.compile(r"(\d+(?:\.\d+)?)\s*[–\-]\s*(\d+(?:\.\d+)?)\s*s\s*[—\-–]+\s*(?:SHOT|CUT)\s*(\d+)", re.I)
    stages = [(float(m.group(1)), float(m.group(2)), int(m.group(3)), m.start(), m.end()) for m in st.finditer(t)]
    if not stages:
        E("no timed stages found ('0–2.17s — SHOT 1 — ...'). Use the timeline format.")
    else:
        if abs(stages[0][0]) > 1e-6:
            E(f"timeline starts at {stages[0][0]}s, must start at 0")
        for (s1, e1, n1, *_), (s2, e2, n2, *_) in zip(stages, stages[1:]):
            if abs(e1 - s2) > 0.011:
                E(f"gap/overlap: shot {n1} ends {e1}s, shot {n2} starts {s2}s")
        total = a.total
        if total is None:
            m = re.search(r"end at (\d+(?:\.\d+)?)\s*s", t, re.I)
            total = float(m.group(1)) if m else None
        if total is not None and abs(stages[-1][1] - total) > 0.011:
            E(f"last stage ends {stages[-1][1]}s but total is {total}s")
        dur = stages[-1][1]
        if not (4 <= dur <= 30):
            W(f"total {dur}s outside Seedance 2.5 range 4-30s")
        if len(stages) / dur > 0.6:
            W(f"{len(stages)} shots in {dur}s ({len(stages)/dur:.2f}/s): action budget risk (F19)")
        for i, (s, e, n, b, end) in enumerate(stages):
            seg_end = stages[i + 1][3] if i + 1 < len(stages) else len(t)
            seg = t[end:seg_end]
            if i > 0 and not re.search(r"\b(hard cut|time cut|match cut|insert cut|whip|smash cut|cut to|after a time cut)\b", seg[:260], re.I):
                W(f"shot {n}: no cut type named ('Hard cut to…', 'Time cut', 'Match cut')")
            if not re.search(r"\d+\s*°", seg[:260]) :
                W(f"shot {n}: no FOV in degrees in the stage heading")
            if not re.search(r"\b(locked|fixed|handheld|dolly|dollies|slider|tripod|pans?|tilts?|push(es)?|drift|arcs?|tracks?|cranes?|rotation|pull|slide|trucks?|orbits?|jibs?|rises?)\b", seg, re.I):
                W(f"shot {n}: camera behaviour not stated (locked/fixed/handheld/dolly)")
            # MOVEMENT (owner, 2026-12-10, Follow The Creator take A shot 2): the 3D camera reference moves a one-pose mannequin
            # that SLIDES; MAGI-2 copies a slide unless the prompt says what each person is doing. Every cast person in a shot needs a
            # stated body action (walks / stands still / sits / leans / crouches ...); a walker needs the gait named (steps, boots, heels).
            ACT = re.compile(r"\b(walk\w*|strid\w*|march\w*|stand\w*|stood|sit\w*|seated|lean\w*|turn\w*|crouch\w*|kneel\w*|step\w*|stop\w*|halt\w*|pause\w*|climb\w*|ride\w*|rid\w+|swing\w*|lift\w*|lower\w*|bow\w*|tip\w*|still|rock\w*|sway\w*|snatch\w*|snap\w*|wipe\w*|lay\w*|press\w*|crank\w*)\b", re.I)
            seen = set()
            for pm in re.finditer(r"@((?:mira|theo|antagonist|smiley|nell|lawyer)\w*)", seg, re.I):
                if pm.group(1).lower() in seen: continue
                seen.add(pm.group(1).lower())
                clause = re.split(r"[;.]\s", seg[pm.start():pm.start() + 260])[0]   # the person's own clause
                if not ACT.search(clause):
                    E(f"shot {n}: @{pm.group(1)} has no body action in its clause (walks / stands still / sits / leans ...): the 3D reference slides its mannequin and the take copies the slide")
                elif re.search(r"\bwalk\w*|\bstrid\w*", clause, re.I) and not re.search(r"\b(steps?|boots?|heels?|feet|foot|soles?|gait|alternating)\b", clause, re.I):
                    W(f"shot {n}: @{pm.group(1)} walks but the gait is not named (alternating steps, boots on the cobbles): otherwise it glides")
            if e - s < 0.8:
                W(f"shot {n}: only {e-s:.2f}s long (F19)")
            if "END STATE" not in seg.upper().replace("END-STATE", "END STATE"):
                E(f"shot {n} ({s}-{e}s) has no END STATE (F25/F16)")

    # --- references -------------------------------------------------------
    ri = t.upper().find("ACTIVE REFERENCES")
    ti = stages[0][3] if stages else len(t)
    if ri < 0:
        E("no ACTIVE REFERENCES block (references must say what they define)")
    else:
        # defined = a reference LINE ("@image1 = ..." / "- @mira ..."), not any mention in the SCREEN RULE / GUARD
        # (2026-12-05 take T: "@mira frame LEFT" in the screen rule counted as defined; no sheet was bound and
        # Seedance invented two men behind the glass). A bound @imageN line also defines the name it describes.
        refs = set()
        rri = raw.upper().find("ACTIVE REFERENCES"); rst = st.search(raw, rri)   # t is flattened; lines live in raw
        for ln in raw[rri:(rst.start() if rst else len(raw))].splitlines():
            m = re.match(r"\s*(?:[-*]\s*)?@([A-Za-z_][\w]*(?: \d+)?)\s*(?:=|:|—|-)\s*(.*)", ln)
            if m:
                refs.add(m.group(1).strip())
                nm = re.match(r"([A-Z][a-z]+)\b", m.group(2))
                if nm: refs.add(nm.group(1).lower())
        used = set(m.group(1).strip() for m in re.finditer(r"@([A-Za-z_][\w]*(?: \d+)?)", t[ti:]))
        for u in sorted(used - refs):
            E(f"@{u} used in timeline but not defined in ACTIVE REFERENCES")
        for r in sorted(refs - used - {x for x in refs if x in t[ti:]}):
            W(f"@{r} defined but never used in the timeline")
        if not re.search(r"not inherited|defines|authoritative", t[ri:ti], re.I):
            W("references don't say what they define / what is not inherited")
        if "REFERENCE PRIORITY" not in t.upper() and len(refs) > 3:
            W("many references and no REFERENCE PRIORITY line")

    # --- wording ------------------------------------------------------------
    sup = re.compile(r"\b(very|extra|ultra|super|blinding|dazzling|sparkling|gleaming|glowing|radiant)\W+(\w+\W+){0,2}(white|teeth|bright|clean)\b|\bbright white\b", re.I)
    for m in sup.finditer(t):
        if not NEG_CTX.search(t[max(0, m.start() - 30):m.start()]):
            W(f"superlative colour wording '{m.group(0)}': use 'natural shade ... white in tone, not in exposure' (F06/F26)")
    if re.search(r"\b(very white|extra white|ultra[- ]white)\b", t, re.I):
        E("'very white'-type wording caused glowing teeth in the original run (F06)")
    if re.search(r"\bzoom", t, re.I) and not re.search(r"(no|without)\W+(\w+\W+){0,3}zoom", t, re.I):
        W("'zoom' without a physical-dolly / no-lens-zoom clause (F24)")
    for fov in set(int(x) for x in re.findall(r"(\d{1,3})\s*°", t)):
        if fov not in FOV_OK:
            W(f"FOV {fov}° not on the anchor table (8/12/18/29/47/63/84/107)")
    if re.search(r"\b(stripe|striped|checked|plaid|houndstooth|pinstripe|herringbone)\b", t, re.I):
        W("fine pattern on wardrobe/props shimmers into slop (F08)")

    # --- mechanisms & text --------------------------------------------------
    if re.search(r"\b(cap|lid|pump|zipper|dial|latch|drawer|hinge|button)\b", t, re.I):
        if not re.search(r"\b(hinge|flips?|stays attached|unscrew|twist|rotate|presses?|pull|slides?|swings?|snaps?)\b", t, re.I):
            W("object with a mechanism mentioned but no movement spelled out (F09/F28)")
    if re.search(r"\b(label|slogan|logo|lettering|printed|printing|plate|panel|sign|caption)\b", t, re.I):
        if not (re.search(r"[\"“][^\"”]{2,40}[\"”]", t) or re.search(r"preserve the (physical )?(printing|lettering)", t, re.I)):
            W("text-like objects present with no exact string and no 'preserve printing of @Image' line (F10/F14)")
    if not re.search(r"no subtitles|no captions|no watermark", t, re.I):
        W("no 'No subtitles/captions/watermarks' clause (F10)")

    # --- audio, hold, misc --------------------------------------------------
    if stages:
        wps = len(t.split()) / stages[-1][1]
        wpsh = len(t.split()) / len(stages)
        info.append(f"density: {wps:.0f} words/s, {wpsh:.0f} words/shot (author's three prompts: 111-156 words/s, 238-346 words/shot; avg shot 2.1-2.5 s)")
        if wps < 70:
            W(f"thin prompt: {wps:.0f} words/s vs author's 111-156. Add physical business, sub-second beats, audio events, per-beat acting (what the model would otherwise invent)")
        if wps > 170:
            # The Interrogation take A, 2026-12-05: the bound prompt at 211 words/s (2,532 words, 8 refs with full definitions)
            # delivered 4 of 8 shots; the same group at ~133 words/s delivered 5 of 7. Lint prompts/bound/*.md, not only the source.
            W(f"overloaded prompt: {wps:.0f} words/s vs author's 111-156. Cut repeated reference definitions and guard text first, never the timeline (per-shot framing and end states drift when it is crowded)")
    if not re.search(r"no music", t, re.I):
        W("no 'NO MUSIC' in AUDIO: music is added in post (F23)")
    if "HOLD FOR THE FULL TIMELINE" not in t.upper():
        W("no HOLD FOR THE FULL TIMELINE block")
    if "ACTING TASK" not in t.upper():
        info.append("no ACTING TASK block (fine for non-acting shots; F01 otherwise)")
    body = re.sub(st, "", t)
    if re.search(r"\bshot\s*\d+", body, re.I):
        W("shot numbers referenced inside rules; refer to moments by timestamp")
    negs = re.findall(r"\b(?:do not|does not|don't|doesn't)\b", t, re.I)
    if negs:
        info.append(f"{len(negs)} 'do not/does not' phrasings: prefer positive wording where you can")
    if re.search(r"\b(left|right)\b", t, re.I) and not re.search(r"(screen|camera|from the camera|frame)", t, re.I):
        W("left/right used without screen/camera frame of reference (F13/F20)")

    # --- shots.yaml cross-check --------------------------------------------
    if a.shots:
        try:
            y = open(a.shots, encoding="utf-8").read()
            n_y = len(re.findall(r"^\s{6,}-\s*id\s*:", y, re.M))
            if stages and n_y and n_y != len(stages):
                W(f"shots.yaml has {n_y} shots, prompt has {len(stages)}")
            for key in ("start_state", "end_state"):
                if y.count(key) < n_y:
                    W(f"shots.yaml: some shots lack {key} (F25)")
        except OSError as ex:
            W(f"cannot read shots file: {ex}")

    for m in errs: print("ERROR  ", m)
    for m in warns: print("WARN   ", m)
    for m in info: print("INFO   ", m)
    print(f"-- {len(errs)} error(s), {len(warns)} warning(s)")
    sys.exit(1 if errs else 0)

if __name__ == "__main__":
    main()
