---
name: rv-asset-bible
description: Build and QC the reference assets for a realistic AI video - character sheets, location plates, prop sheets in every state - and run the cheap still-based pair/keyframe test before any video is generated. Use on "character sheet", "location plate", "prop sheet", "assets", "keep consistent", "wardrobe change", or when a take shows drift.
---

# rv-asset-bible

Assets are the product. Nearly all of the original author's expensive failures were *asset* defects found in video (F03, F06, F07, F09, F13). Find them here, in stills.

## Coverage (raccord) — plan before generating anything
(F44, owner, 2026-12-03: raccord broke where there was no room image from the other side, and no front/back/profile/seated person images.)
1. **Floor plan first** in `assets/coverage.md`: walls N/E/S/W, door, window, desk, chair, where each interactive prop is, what the camera sees behind and in front of every position.
2. **Camera positions** (C1, C2 …) taken from the shot list, each with a look direction and the shots that use it. Every position gets a plate, or a panel on a room sheet generated from that direction, in every room state it appears in. No plate, no shot.
3. **People pose sheet**: standing front, back, 3/4 left, 3/4 right, profile, seated side, seated from behind with the chair, plus any pose the script uses; **full wardrobe head to toe** (shirt, trousers, shoes, accessories and which side). One panel per pose.
4. **Describe scenes with people in room coordinates**: where he sits/stands, which way he faces (a wall name), which side the window/door/desk is, which hand holds what, where the camera is. Screen words (left/right) only after the room words.
5. **Coverage matrix** table (shot x camera x pose x state x reference). Empty cells = defects; fix at R0.
6. **Reverse-shot test** (1 still each, 1.5 cr) for the two worst reverse angles before any video.
Template: `templates/coverage.md`.

## Character sheet
- **Model by job (measured):** Soul Cinema = text-to-image for rooms and *fictional* faces. Text-only it holds the 3-panel sheet layout 4/4 (measured). With one real photo as reference it returned a single portrait, kept the photo background and drifted identity (F34). It does not give a real person's likeness from a text prompt. Real person: Seedream 5.5 image edit from the cropped photo, or a trained Soul ID.
- **Layout**: neutral **gray** seamless background, soft even light; 3 panels: face close-up (left), front full-body (centre), back full-body (right). **Mask the head in the centre panel** (gray circle) so the portrait is the only identity source. (F18)
- **Expression** = the expression you want carried into acting (his sheet already smiled and the video inherited it).
- **Candidate count is price-aware.** Stills at ≤ 0.25 cr/image (Soul Cinema 0.12): batch 4 and pick; the cost is below the attention cost of a retry, and the author's "a few batches" assumed this. Stills ≥ 1 cr and every video rung: **1 candidate** by default, then QC it. Regenerate only after a *failed QC check*, with one named change (candidates are not a substitute for a spec — volume just moves the cost to your eyes and attention). Allowed exception: a *fictional* hero whose look is still a creative choice may use up to 3 candidates, once, at the pair-test stage. Real-person and real-product references: always 1. Define "striking enough" as written QC criteria in the brief, not by sampling more. (F05)
- Price: Soul Cinema ≈ 0.12 cr/image (the author's "1 credit = 8 photos"); Seedream 5.5 1.5; GPT Image 2.6 0.75; Nano Banana Pro 2 (quotes 2026-12-03, re-quote).
- **QC at 200 %**: no clipped highlights on forehead/nose/teeth, skin has pores, hands have 5 fingers, teeth are *individual teeth at natural enamel*, hair edges clean. A blown-out spot → plastic skin in every close-up. (F03, F06)
- Wardrobe: solid matte fabric, simple construction; no stripes, checks, tiny logos or text. (F08)
- **Changes by editing**, not regenerating: "Edit the sheet in @Image 1. Keep the same man and layout. Change only the clothes to …; preserve face, hair, expression, proportions, gray background." Then compare to the original side by side before spending video credits. (F21)
- Always add: "Preserve natural white tooth shade; no glow, halos, bloom, clipped highlights, artificial bleaching."

## Location plate
- Empty plate, no people, **3/4 angle** from a stated camera position at chest height, moderate-wide lens. Straight-on hides the layout; video models then invent the unseen side. (F17)
- Write the **GEOGRAPHY block** (locked for the whole film): what is left/right/behind of what, which side doors/windows are, where the key interactive object is (washer, drawer, door).
- Light: source, direction, colour temperature, shadow softness; "no stylised grade baked in".
- Palette words shared across all locations of the film (material + colour) — later plates take the first as a reference + "same house" language. (F04)
- Mirror: state what it reflects; "no camera, tripod or person in the reflection".
- `NEGATIVE: no people, no text, no logos, no brand labels, no watermarks, no fisheye, no CGI look.` (F27)
- Any location where an action needs a specific view (overhead, floor-level) gets a plate *from that view*.

## Prop sheet
- One sheet per prop **per state**: closed/open, dull/white, dirty/clean, before/after. Same framing, same lighting, only the changed attribute differs (edit prompt: "change ONLY X; everything else is an exact copy"). (F07, F15)
- **Mechanisms** (cap/hinge/pump/button/door): show open *and* closed on the sheet; write the movement in the prop notes ("hinged lid flips back, stays attached; never unscrewed"). (F09)
- **Handedness/direction audit** on every reference: steering wheel side, writing direction, which hand holds it, left/right of fixtures. If a reference contradicts the script, **fix the reference first** — a text prompt will not override it. Write this as `projects/<slug>/assets/audit.md`. (F13)
- **Text on props**: exact characters, as few as possible; do text swaps as image-to-image edits that lock everything else; license plates exact or blank. (F10, F14)
- Real products: phone photos from several angles + open state; use as references directly.

## Pair / keyframe test (R1, replaces his video pair test)
For each key shot (especially close-ups of hands+prop and any face close-up): generate **one still** with an image model using the same references the video will use: hero × location × prop in the shot's start state. Fail the still → fix the asset, not the prompt. Also test: a smile (teeth), the prop in hand (mechanism), the interactive fixture (panel/text).
Record pass/fail per failure ID in `projects/<slug>/assets/keyframe-tests.md`.

## Naming
Save as Elements with letter-exact names (`char_hero`, `loc_bathroom`, `prop_tube_closed`, `prop_tube_open`, `prop_towel_dull`, `prop_towel_white` …) and keep the table in `projects/<slug>/assets/elements.md` (name → purpose → states → source job id). The prompt writer must use these exact names.

## Done when
Every asset: passes QC, has all states, appears in `audit.md`, and the keyframe tests for all high-risk shots pass. Next: `rv-slop-gate`.
