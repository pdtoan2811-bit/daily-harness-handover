---
name: rv-storyboard
description: Turn a brief into the shot plan (start state, action, end state, camera, eyeline) and B&W storyboard sheet prompts, before any video credit is spent. Use on "storyboard", "shot list", "split into generations", "plan the shots", or after rv-brief.
---

# rv-storyboard

The storyboard is where camera angle and action are *decided*; the video prompt later only adds timing and detail (his rule: "the storyboard decides the shots; the prompt decides the timing and the action inside them").

## 0. Cinematography sheet (measured gap: our beat sheet had no camera/cut logic; the author's prompts state size, FOV, height, movement, cut type and cut-on action for every shot)
Before storyboard sheets, write a **shot & cut sheet** (see `projects/example-short/script.md` v5): camera language rationale (what is locked, what moves once and why), **frame callbacks** (same locked frame repeated for rule-of-three gags / state changes), screen direction (never cross the axis), shot table (size · FOV · position/height · move+motive · composition · cut-in type · cut-out cue · VO sync · sound), **edit logic** (rhythm in seconds, J/L-cuts, cut on action, only hard/time/insert/match cuts), and the generation plan. Motivate every move; deadpan comedy = locked frames; accelerate into the payoff; hold the last frame.

## 1. Shot plan (`projects/<slug>/shots.yaml`, template `templates/shots.yaml`)
For each shot: `id, size (ECU/CU/MCU/MS/WS), fov, camera (fixed/handheld/dolly/slider + height + side), start_state, action (physical order, one hand action per beat), end_state, eyeline, props_in_frame, refs, seconds, cut_in (hard/match/time-cut)`.

Rules:
- **Start → action → end state.** The end state of shot N is written into the start state of N+1 (position, hand contents, prop state, emotion). Items omitted across a cut are named ("opening the lid is omitted across the cut").
- **Action budget:** ≈ 1 distinct action per 1.5–2 s inside a multi-shot timeline, max 1 per 4–5 s inside a *single* shot. If it doesn't fit, split generations. Group generations by location, not by story beat (his bathroom=30 s, kitchen=8 s, outdoor=25 s).
- **Same action, two angles** → continue the same motion at the same speed across the cut, anchored to room geometry ("toward the table"). (F16)
- **Reaction shots**: separate camera from actor. Physical dolly-in, fixed focal length, actor stays put. (F24)
- **Packshot**: closed product, static, one small slider move then hold ≥ 0.7 s, readable label, no dispensing. (F11, F12)
- **Transformations** go across a hard/time cut; mark them `state_change: across_cut`. (F15)
- **Eyelines** with distances and heights when two things are at different levels. (F20)
- **Plan alternates for pickup**: for each scene, shoot the same shots from the same angles each take so shots can be picked across takes (his edit method). Add an empty-frame second where you may stitch.

## 2. Storyboard sheets (R1)
Generate with an image model (his: Seedream 5.5, 16:9, one sheet per call, ~8 sheets). Prompt = continuity block + sheet content:
```
Create a black-and-white storyboard sheet for <project>. 16:9. Clean pencil/ink drawings, simple grayscale shading, numbered panels, clear compositions. Keep the same character, room layout and props throughout.
STORY AND CONTINUITY: <hero + wardrobe; room geography (what is left/right of what); prop rules (cap stays attached; gel transparent); handedness; state-change rules; cut conventions>
SHEET n — <name>: Shots a–b: <one line per panel with camera size/angle>.
Keep every camera angle and action in this order. Exactly the hands each panel needs (say 'one hand only' for hand close-ups). No camera, tripod or crew inside any panel. Name garment tone ('dark navy: drawn as dark gray'). State which way the hero faces in every wide. No colour, extra characters, decorative captions or invented scenes.
```
Preserve shot numbers even when a shot is dropped (he skipped #6 on purpose) so the plan and sheets stay aligned.

## 2a. Two-track boards (product videos)
When the product is software/UI, the board has GENERATED panels and REAL-UI panels. Compose it locally (`bench/make_board.py`): pencil/generated panels + real captures cropped to the phone frame, each with time, track tag, VO line and source. Real-UI panels name their capture file and the exact numbers' source. Don't ask an image model to draw UI or numbers.

## 2b. Storyboard management (measured against the author's: 27 panels for 28 prompt shots, 8 sheets, ≤5 panels per sheet, ~2.1 s average shot)
- **1 panel = 1 prompt shot**, same number everywhere (panel ID = `shots.yaml` id = prompt `SHOT n`). Skipped numbers stay skipped (he kept #6 missing on purpose) and are listed.
- **One sheet per generation call, ≤ 5 panels, grouped by location/generation.** Don't ask for 8 sheets in one call.
- **Per-panel line carries start state, end state and the rule that matters** ("Keep Mike on the left and the washer on the right", "he must not turn the dial"). Without these the sheet only checks framing.
- **Keep a map table** in `storyboard.md`: panel · prompt window · start→end · risk IDs · QC verdict · action. Re-lint it against the prompt: panel count must equal shot count (`bench/score.py` checks).
- **Longer only where risk is**: add a start/end pair sheet for hand-object or face close-ups *if their keyframe stills fail*; otherwise the stills do that job. Longer ≠ better: density target is the prompt's shot density.
- **Sheet-prompt rules learned:** hand close-ups say "one hand only"; "no camera, tripod or crew inside any panel"; name garment tone; state facing direction in wides.

See `templates/storyboard-fanout.md` for the author's multi-sheet method (fan-out of one-call-per-sheet with a repeated continuity block) and why it yields detail.

## 3. Check before any further spend
- Every panel is one readable composition with the screen direction consistent (axis not flipped).
- Props appear in the states the plan expects.
- Ask the owner to approve the sheets (look first, then card). Then `rv-asset-bible`.

Cost: images only; quote with `estimate_image_cost` first and log it with `rv-credit-ladder`.


## Coverage gate (F44)
Before writing any prompt, write `assets/coverage.md` (room plan by compass walls, camera ids per shot, PEOPLE poses + handedness). Run `python3 -I tools/covcheck.py <slug>`; every shot must name a camera id. See CLAUDE.md.

## Daily harness (the owner, 2026-12-04)
The storyboard is part of the review stage **Storyboard + Moodboard** (stage id `moodboard`), right after prompts are approved. Prompts live in `prompts/storyboard.md` (a `## Panel map` table: panel = brief shot, prompt window, camera id from coverage.md, start → end, risk, sheet; then one fenced prompt per sheet). Model: **`gpt_image_2_6`** (not Seedream) for the sheets, images saved in `storyboard/`; the look stills stay on `soul_cinematic` in `moodboard/`. Quote both, one ledger line (rung M), ask before spend.

## Reference first (the owner 2026-12-05)
Before staging any action, light or prop in words, pull REAL reference images with `tools/refboard.py` (Pexels, film stills, Pinterest), write what they show (`refs/<topic>/observation.md`) and pick ≥3. Staging words come from the observation. Picked refs go to every storyboard, moodboard and asset generation as `--image-references` (composition, gesture, light; never faces or logos). Audit sheets and takes against them. Lights get heights in metres. Full step: `research/DIGEST-reference-first.md`; the prompts gate runs `refboard.py check`.
