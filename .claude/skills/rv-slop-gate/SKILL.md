---
name: rv-slop-gate
description: Mandatory pre-flight before spending video credits - lints the shot plan and prompt (tools/preflight.py) and audits reference images against the failure catalog F01-F29. Use before ANY Seedance generation, on "check this prompt", "is this ready", "preflight", "why does this look like slop", or after a bad take.
---

# rv-slop-gate

Nothing goes to R3 (draft) or above until this passes. It exists because the author's 5,800-credit run paid to discover failures a still or a text check would have shown.

## Step 1 — lint (free)
```
python3 tools/preflight.py projects/<slug>/prompts/<file>.md --shots projects/<slug>/shots.yaml
```
Hard errors block; warnings need a written reason in the ledger notes. It checks: timeline coverage (no gaps/overlaps, ends at total), END STATE per shot, ACTIVE REFERENCES present and each `@tag` used, tags not used in shots where the prop is absent (manual), superlative-colour words, "does not"/negative phrasing, shot-number references inside rules, mechanism words without a mechanism sentence, text-in-frame words, music, FOV off-table, HOLD block, action density, "zoom".

## Step 2 — reference audit (vision, still images only; cheap)
For each reference image the prompt uses, look at it (viewport-size, one image at a time) and answer yes/no, writing results to `projects/<slug>/assets/audit.md`:
- Face: clipped highlights? plastic skin at 200 %? teeth natural? fingers/hands fine? (F03 F06)
- Wardrobe: any stripes/checks/tiny prints/text? (F08)
- Location: tint matches palette? light source stated & visible? geography matches the script (left/right)? (F04 F17)
- Props: every state the script needs exists? mechanism shown open + closed? text correct? **handedness/direction matches the script?** (F07 F09 F10 F13)
- Same person/prop identity across sheets and states? (F21)
- Any reference carrying unwanted text/logos? (F27)

## Step 3 — risk walk
Take `brief.md` risk register; for each, name the rung where it was tested and the result. A risk that has only been tested in text (R0) and is a close-up/hands/text/mechanism item is **not** cleared — do the keyframe still (rv-asset-bible).

A hand-object or chip-mass shot is cleared ONLY if a behaviour-sheet panel shows that exact action (an earlier project: win beat failed repeatedly, 24–48 cr). No panel = rewrite the beat to something Seedance holds.

## Step 4 — verdict
Write `GO` / `NO-GO` with reasons at the top of `projects/<slug>/gate-<scene>.md`. `GO` needs: lint clean, audit clean, all high-risk shots keyframe-tested, ledger line opened for the next rung (rv-credit-ladder).

## After a bad take (post-mortem, 3 lines in the ledger)
1. Which failure ID? (add a new F-number to `research/SYNTHESIS.md` if none fits)
2. Which rung could have caught it?
3. What gate rule changes so it's caught there next time? (edit `preflight.py` or this skill)
This loop is how the harness compounds instead of the credits burning.

## Reference first (the owner 2026-12-05)
Before staging any action, light or prop in words, pull REAL reference images with `tools/refboard.py` (Pexels, film stills, Pinterest), write what they show (`refs/<topic>/observation.md`) and pick ≥3. Staging words come from the observation. Picked refs go to every storyboard, moodboard and asset generation as `--image-references` (composition, gesture, light; never faces or logos). Audit sheets and takes against them. Lights get heights in metres. Full step: `research/DIGEST-reference-first.md`; the prompts gate runs `refboard.py check`.
