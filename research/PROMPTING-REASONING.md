# From his 29 mistakes to 10 prompting principles

The failure catalog (SYNTHESIS.md §2) is *what* broke. This is *why* — the reasoning classes behind it, so the harness handles failures nobody has seen yet (new product, new location, new model).

## The five root causes

| Class | Mechanism | His examples | General rule |
|---|---|---|---|
| **A. Closed-world gaps** | The model fills every unspecified visible thing, usually wrongly | washer labels = gibberish (F10), cap treated as screw (F09), unseen side of room invented (F17), license plate (F14) | Enumerate everything the camera can see: text, mechanisms, directions, hidden sides. If it isn't specified *or referenced*, it will be invented |
| **B. Unbounded intensifiers** | Words with no ceiling make the model overshoot | "very white teeth" → glow (F06), "white" objects clip (F26), "bright" room | Replace intensity with a bounded target: a reference shade + "white in tone, not exposure, texture readable" |
| **C. Reference defects & conflicts** | A reference outranks the text and its flaws reach every frame | blown forehead highlight → plastic skin (F03), right-hand-drive car vs "exit driver's side" (F13), front-on room (F17), no open-cap state (F09) | Audit references like code before use. Reference > text, so fix the reference, not the prompt. Provide every state the action needs |
| **D. Time & causality** | Model renders plausible frames, not guaranteed causes, state, or continuity | towel/car/cat change (F15/F22), action restarts after cut (F16), emotion lost across cut (F25), 14 beats in 30 s (F19) | Write cause→effect in physical order; give every shot an end state; state changes happen across a cut; one beat per ~2 s |
| **E. Hard-for-the-model things** | Some content is a known weak spot | hand+object (F28), thin stripes (F08), small text, glasses/reflections (new, F30), zoom vs dolly (F24), eyeline across heights (F20) | Avoid, simplify, fix in post, or give a dedicated reference/keyframe. Test these first, cheaply |

Plus a sixth, **process**, class (F-P): errors in how he spent credits, not in prompts.
- discovered defects in video that stills/text would show (late detection)
- batched to fix a systematic defect
- changed several variables per attempt
- regenerated whole takes for one bad detail
- no budget/ledger until the end

## The ten principles (what the skills enforce)

1. **Closed world.** List every visible thing and say how it looks/behaves or point to a reference. (`rv-brief` lists; `preflight` flags text/mechanism words with no spec.)
2. **Bounded targets, not intensifiers.** Shade by reference; "tone not exposure". (`preflight` F06 rule.)
3. **The reference is law.** If text and image disagree, the image wins. Audit handedness, direction, states, text on every reference. (`rv-asset-bible` audit.)
4. **Defects are inherited.** Anything in a reference — highlight, tint, stripe, face artifact — appears in every frame. QC at 200 % before it becomes an asset.
5. **State at every boundary.** START → action → END STATE, including emotion, prop state, positions; name what is omitted across the cut. (`preflight` ERROR if missing.)
6. **Observable over abstract.** Motive/goal/obstacle/tactic and physical verbs; no mood adjectives. (acting-director.)
7. **Don't make the model do the hard thing on screen.** Transformations → cut. Text → remove, composite in post, or repair frame. Fine patterns → solid fabric. Screens → composite in post. Music → post.
8. **Shift detection left.** A defect costs ≈1× in text, ≈ a few credits in a still, 3 cr/s in a 480p draft, 16 cr/s at 1080p. Test each risk at the lowest rung that can show it. (`rv-credit-ladder`.)
9. **One variable, a named cause — and one candidate by default.** More candidates is not a fix for an unspecified target; define the pass criteria, make one, QC it, retry with one named change.
   (Original wording:) **One variable, a named cause.** Before acting classify the defect as reference / prompt / luck. Same defect twice = not luck. (`ledger.py` enforces `--change`.)
10. **Salvage at the smallest unit.** Frame repair → shot regenerate → take. Pick shots across takes. (`rv-take-review`.)

## Defect → cause → fix (decision tree)

```
Wrong in EVERY take?
 ├─ yes → reference problem (C) or closed-world gap (A)
 │        audit refs first (handedness, state, text); add the missing state/spec; never reroll
 └─ no  → one-off?
          ├─ local detail (label, panel, button) → frame repair, bind to seconds
          ├─ action order/timing wrong → prompt (D): add the intermediate step, end state, split beats
          ├─ look overshoots (glow, plastic, tint) → intensifier (B) or asset defect (C): bounded wording / re-QC the sheet
          └─ model weak spot (hands, text, glasses) → simplify shot, closer keyframe, or post (E)
Costly to find? → add the check one rung lower next time (process)
```

## Novel risks the harness predicts for new projects (not in his ad)
- **Glasses**: lens reflections invent text/shapes; rim geometry drifts between shots (F30) → show glasses in all sheet views; matte-coated lens wording; avoid screen reflections in lenses.
- **Real-person likeness from one photo** (F31): identity drift in non-frontal angles → multi-angle sheet from the photo; test 3/4 profile and smile stills before video.
- **Screens/UI text** (F32): any monitor in frame invents UI → composite real recordings in post; generate monitors as plain soft glow.
- **Background people in the source photo** (F33): crop to the subject before upload (privacy + stops stray faces).
- **Earbud/accessories side** (F13 pattern): confirm left/right vs mirrored selfies.
- **Voice**: lip-sync lines add risk; prefer VO in post unless the story needs on-camera speech.

## Measured in the bench (2026-12-03, example-short, 1 candidate each)
- **F34 (revised after the 4-image diagnostic, 0.48 cr): the author was not wrong.** Same prompt, text-only, Soul Cinema gave the correct 3-panel sheet 4/4 (gray bg, head masked, navy band collar, browline glasses, white earbuds, freckles/pores). So the layout IS promptable; the failure came from adding the photo as the single reference. Lesson: test one variable at a time; my first run changed two (photo + my wording). Open: is the likeness of a text-only face close enough to the owner? (No, it is a lookalike, not him.)
- **F34 original note — Soul Cinema + a real-person photo as its single reference fails as a sheet generator.** Output was one cinematic portrait, not three panels; it kept the photo's office background ("not inherited" can't be enforced); likeness drifted (older face, rimless oval glasses instead of browline, black wired earbuds instead of white). Cause class: model choice (E) + reference inheritance (C). Soul Cinema = text-to-image rooms/fictional faces, as the author used it. For a real face from one photo: Seedream 5.5 image edit, or a trained Soul ID.
- **F35 — B&W storyboard passed composition and order but broke 4 written rules:** two hands in the trackpad panel, a tripod drawn inside the wide, shirt reads white (navy not rendered), screen direction differs from the plan (he faces camera-left in wides). Cause class: closed-world gap (A): the sheet prompt said "right-handed" and "tripod" without saying "one hand only" / "no camera or crew in frame" / "dark navy shirt". Fix in the *video prompt and sheet template*, not by regenerating (1.5 cr saved).
- Rule applied: one failed QC check → one named change → ask before the retry.

## Bench R1 results, second round (2026-12-03)
- **F34 confirmed with N=5:** Soul Cinema + photo reference = 0/5 usable sheets (single cinematic portraits, office background kept, identity drifts: rimless glasses, black wired earbuds, older faces). Soul text-only = 4/4 correct layout. Photo reference is what breaks it. Soul + photo reference is a "style from this photo" mode.
- **Seedream 5.5 edit from the photo = 1/1 sheet, strong likeness** (browline glasses, tousled hair, freckles, white earbuds, navy band collar, gray bg, 3 panels), 1.5 cr. Model by job: Soul text-only for fictional faces/rooms; Seedream edit for real faces from a photo.
- **F36 — the head mask failed:** the centre-panel "gray circle covering the head" rendered as a gray disc *behind* the head; the face stays visible. The mask trick only works if worded as an opaque flat gray circle drawn OVER the face; test it, don't assume it.

## Bench lesson: relevance (2026-12-03)
- **F37 — generic concept, product absent.** First brief/storyboard: a man at a laptop, no brand mechanism or proof. Cause: brief written from the format, not the product (closed-world gap A applied to *story*). Fix: ground in the product's own sources first (positioning copy, spyglass episodes with sourced numbers, real UI captures), one tip, proof from real numbers, two tracks (generated human beats / real UI / post). Side effect: generated seconds fell 20 → 12, so draft cost 60 → 36 cr and the slop surface shrank (no screens, no text).
- **F38 — grounded but flat.** v2 concept was true and relevant but had no hook, escalation or reversal (tip over a tired man). Cause: optimised for correctness (A/C) and ignored narrative engine. Fix: interest gate in rv-brief (3 concepts scored on hook / escalation / reversal / want-obstacle / screenshot frame / proof-as-twist). The toothpaste ad's engine is escalation of one absurd commitment, with the product proof as each step.
- **F39 — thin script.** Our first Wall prompt: 49 words/s, 147 words/shot, script.md 265 words (logline level). Author: 111-156 words/s, 238-346 words/shot. Gap = business, sub-second beats, audio events, per-beat acting. Fix: depth ladder in rv-seedance-timeline; preflight density check.
- **F40 — weak value pick.** "28 cards, one picture" is true but trivia; it explains a feature, not a customer outcome. Rule: lead with the customer's outcome (time advantage, a move you can see before it lands), proven by one verified fact with date; features are the means. Run `brand-value` check: sourced? claims-safe (no "spy", no "daily", no spend/CTR, ranges for sales)? as-of date?
- **F41 — no cinematography.** Beat sheet named actions but no camera positions, lens, cut types, cut-on cues, VO sync or edit rhythm; the model (and the editor) would invent them. Fix: shot & cut sheet in rv-storyboard §0; preflight now warns per shot when cut type, FOV, or camera behaviour is missing (it flagged 4 shots of the old Wall prompt).

## Bench lesson: raccord / coverage (2026-12-03, the owner)
- **F44 — raccord breaks where the model has no reference for the view.** Our drafts held the room only from the one angle we had plates for (Frame A, facing the board). Any shot from another direction (reverse of Frame A, the side with the window, a seated figure with the window behind him) is invented, so the room, the window side, the mugs, the laptop and the man's clothes change between shots. Same for people: we had one front/back sheet, no profile, no seated, no 3/4-from-behind, and the lower body (trousers, shoes) was never specified, so it drifted ("navy or black?").
- **Cause class:** A (closed-world) + C (reference conflicts/gaps) applied to *space and body*: the model fills every unseen direction. A wide plate is not a room; a front/back sheet is not a person.
- **Rule 1, room coverage:** write a floor plan (walls N/E/S/W, door, window, desk, chair, where every interactive prop sits) and list every camera position the shot list uses (C1, C2 …) with its look direction. Every camera position gets a plate or a sheet panel from that direction, in every state it appears in (night/dawn, sparse/dense/bare). No plate, no shot (or change the shot).
- **Rule 2, people coverage:** hero pose sheet = standing front, back, 3/4 left, 3/4 right, profile, seated side, seated from behind (with the chair), plus full-body wardrobe head to toe (shirt, trousers, shoes, accessories, which ear/side). Add every pose the script uses (walking, arms raised, leaning back). Each pose is its own panel, not implied.
- **Rule 3, specific scene-with-people language:** describe positions in room coordinates ("he sits in the chair at the centre desk, back to camera, facing the north wall; the window is on his LEFT"), not in screen words alone; state which hand holds what, which way he faces, what is behind him, where the camera is relative to the room. One sentence per limb that matters.
- **Rule 4, coverage matrix** (`projects/<slug>/assets/coverage.md`): rows = shots, columns = camera position, subject pose, room state, reference image that covers it. Any empty cell is a defect found at R0 (free), not at R3.
- **Rule 5, reverse-shot test:** before video, generate (still, 1.5 cr) the two worst reverse angles with the hero seated and check window side, laptop side, shirt colour and trousers.

## F45 — camera words materialise as props (2026-12-03)
"locked tripod" in a Seedance shot spec made the model draw a film camera on a tripod standing in the room (visible in the wide shot of the payoff draft). Rule: never name camera hardware (tripod, dolly, rig, slider) in the prompt text; describe the move ("locked off, eye height, no movement") instead. QC every wide shot of a gen for stray production gear before it enters an edit.

## Process note — judge look at full size (2026-12-03)
Thumbnail contact sheets (270 px frames) hid every craft problem the owner saw ("slop"). For anything judged on aesthetics: build full-resolution style frames first, look at them at >=540 px wide, let the owner pick, only then animate.
