---
name: rv-asset-bible
description: Build and QC the reference assets for a realistic AI video - character sheets, location plates, prop sheets in every state - and run the cheap still-based pair/keyframe test before any video is generated. Use on "character sheet", "location plate", "prop sheet", "assets", "keep consistent", "wardrobe change", or when a take shows drift.
---

# rv-asset-bible

Assets are the product. Nearly all of the original author's expensive failures were *asset* defects found in video (F03, F06, F07, F09, F13). Find them here, in stills.

**Default asset set (an earlier project 2026-12-04):** one room sheet, one props sheet (REQUIRED whenever there is an I<n>; covcheck refuses without it), the behaviour sheets, 1–2 characters. NO per-shot keyframes (15 cr wasted) and NO wan stretch (18 cr wasted): short shots are solved in the voice-first edit, not by regenerating.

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
- **Default asset model = `seedream_5_5` at 2k, 1.5 cr (the owner 2026-12-06, after the skin test):** characters, rooms/locations, props, behaviour sheets; `tools/assetgen.py` uses it. Faces get the observable-skin + no-smoothing lines from `research/DIGEST-skin.md` (pores, vellus hair, uneven tone; no smoothing, beauty filter, waxy sheen; never "smooth/flawless"). Re-quote before every run.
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

## Every @tag has an image (the owner 2026-12-06, an earlier project: @binoculars, @tablet, @mic, @pickup, @convoy were named in the take prompts but had no asset image; only the hands sheet showed them incidentally)
- coverage.md `## REFERENCE MAP`: one `- @tag -> <file> (I-ids)` line for EVERY `@tag = ...` the g_*.md prompts define: people, places, props AND vehicles. A tag with no image is a text-only object, and Seedance invents it differently in every take.
- Every handled object (each `I<n>`) sits on a map line whose file is a **PROP SHEET** (`PROP SHEET <file> covers @a @b`: the object alone on a neutral ground, front/side/back, every state; a behaviour sheet showing hands is NOT enough) or a room SHEET (fixtures such as a steering wheel).
- Recurring vehicles get a vehicle sheet (3/4 front, sides, rear, top; antennas and doors on the right side; plates blank).
- Gates: `covcheck.py SLUG --plan` (every mapped file exists or has a `## SHEET n` prompt) runs inside `assetgen.py --cost/--yes` and the R1 ledger line; `--assets` (files exist) runs on assets approval; `takegen.py` refuses a prompt that USES an @tag its takes.json does not load.
- assetgen skips by prompt hash (`assets/.prompt-hashes.json`), so adding a sheet to asset-prompts.md does not re-spend the old ones; `--seal` records existing sheets.

## Naming
Save as Elements with letter-exact names (`char_hero`, `loc_bathroom`, `prop_tube_closed`, `prop_tube_open`, `prop_towel_dull`, `prop_towel_white` …) and keep the table in `projects/<slug>/assets/elements.md` (name → purpose → states → source job id). The prompt writer must use these exact names.

## Done when
Every asset: passes QC, has all states, appears in `audit.md`, and the keyframe tests for all high-risk shots pass. Next: `rv-slop-gate`.


## Asset budget by scene type (the owner, 2026-12-04: do not generate one image per camera; combine into ONE labelled sheet)
Example run: 14 plates + 7 retries = 21 gens (15.75 cr) for what 3 sheets (~2.25 cr) should cover. Rule: **one sheet per space, many views, labels on the sheet**, then a plate only for a view that is bad on the sheet.
| Scene type | One sheet holds | Gens |
|---|---|---|
| Interior room | 4 wall elevations labelled NORTH/EAST/SOUTH/WEST + a top-down floor plan with the compass and furniture positions + the key interactive props in place | 1 |
| Car / van / lift (small cabin) | front-seat view, rear-cabin view, driver side, passenger side, dashboard macro, top-down, each labelled with which seat is which | 1 |
| Vast scene (city, street, field, skyline) | one wide establishing + one top-down map with compass + one low forward view | 1 |
| Small objects we touch | the prop sheet: each prop in its states (closed/open, front/back), neutral ground | 1 |
| People | one 3-panel sheet per character (left: tight face close-up, centre: headless neck-down front outfit, right: head + outfit from behind, hands empty) from its Element / house cast sheet | 1 each |
Sheet rules: labels short and OUTSIDE the picture area (a caption strip under each panel) so they never sit in the scene; panels are screen-consistent ("cork wall on the RIGHT" in the panel facing south); one image, no collage ambiguity, generated once at the best size (use 2k for sheets with 6+ panels); declare it in coverage.md as `SHEET <file> covers <ids>`. Test first on ONE room, look, then do the rest. Labels are for us: when the sheet is passed to Seedance as a reference, check labels did not leak into the take.

## Interactions are assets (the owner, 2026-12-04 review of an earlier project: cards stood on edge, a push went sideways, a flip hid the card, the rake never happened)
- `assets/coverage.md` has `## INTERACTIONS`: one `- I<n> shot <n>, <name>. REST: GRIP: FORCE: STAYS: END:` line per hand-object action. Write the physics a child could check: what lies flat, which hand, which finger where, which DIRECTION the force goes (toward the pot / away from the body), what must NOT move, and that the end state leaves the key object fully visible.
- Felt/table physics by default: flat objects stay flat (a peek bends a corner like a hinge, never stands the card up), stacks slide, they are not carried; nothing moves without a hand.
- **Behaviour sheets, not per-shot keyframes** (the owner, 2026-12-04: "the start/end-frame approach doesn't use Seedance draft's capability; gen assets for objects and room that show the correct way things interact"). Seedance 2.5 omni_reference reads up to 30 images, so make ONE labelled photoreal sheet per object family that every take references: each object in every state and angle (chips: single / short stack / tall stack / small stack / mountain; cards: face down from above and at felt level, each face up, seen from across) AND how real people handle it, as panel sequences (shove start-middle-end with the palm behind the stack, all-in sweep, rake the pot to yourself; peek from the player's and from the opponent's view, reveal flip, revealed with the hand away, slide a card), plus one top-down BLOCKING sheet with arrows for who moves what which way. Declare in coverage.md `INTERACTION SHEET <file> covers I1 I2 …`; covcheck --assets refuses an interaction no sheet covers. Prompts name the panel ("As on @cards 'peek, player's view'").
- Every prompt shot with a hand action names its `I<n>` (covcheck) and pastes the physics line into the shot.

## Reference first (the owner 2026-12-05)
Before staging any action, light or prop in words, pull REAL reference images with `tools/refboard.py` (Pexels, film stills, Pinterest), write what they show (`refs/<topic>/observation.md`) and pick ≥3. Staging words come from the observation. Picked refs go to every storyboard, moodboard and asset generation as `--image-references` (composition, gesture, light; never faces or logos). Audit sheets and takes against them. Lights get heights in metres. Full step: `research/DIGEST-reference-first.md`; the prompts gate runs `refboard.py check`.

## Location plate = 3D blockout first (the owner 2026-12-06, an earlier project)
A place seen from 2+ camera ids gets its geometry from a FREE 3D blockout, not from an image model drawing each panel.
1. `## BLOCKOUT` in coverage.md: BOX/CYL/BALL rows in metres (x EAST, y NORTH, z UP, a named origin) + one `CAM id | x y z | tx ty tz | lens | sheet|close` per camera id + optional `MAP`. Model the silhouette of any landmark (a plain slab came back as a floating clock); key props that define direction (a painted line, a door, a window) are real shapes.
2. `python3 -I tools/blockout.py <slug> check` then `gen` -> `assets/blockout/scene.py` + `render_<k>.py` (5 renders per query).
3. In chat: `scene_builder_3d_create_project` -> `run_python(scene.py)` -> `query_python(render_k.py)` -> `get_artifact` -> curl to `assets/blockout/<id>.png` (0 cr).
4. `blockout.py compose` -> `layout_sheet.png`; LOOK at it: the line/lamps/landmark from every camera; aim wides low enough that the key prop is in frame; close framings stay `close` (they carry no geometry).
5. Asset sheet = `IMAGES: assets/blockout/layout_sheet.png` + a "repaint, keep every angle, change only the look" prompt on `gpt_image_2_6` high (2 cr). Flat clay light in, night/fog comes from the prompt.
Next to try: the same for props and blocking (cases on the line, top-down positions), where behaviour sheets kept drifting.
