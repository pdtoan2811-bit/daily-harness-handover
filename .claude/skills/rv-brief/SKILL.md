---
name: rv-brief
description: Start of any realistic AI video/commercial project. Turns an idea into a one-page brief that front-loads the mistakes the Higgsfield toothpaste-ad author only found by burning credits - mechanisms, text-in-frame, handedness, state changes, forbidden items. Use on "new video idea", "plan a commercial", "brief", "I want to make an ad about X".
---

# rv-brief

Output: `projects/<slug>/brief.md` (copy `templates/brief.md`). Ask the owner the missing items with **AskUserQuestion** (tappable), never as a prose list. Keep to a short spot first.

## Masters' front end (audit 2026-12-03)
Before concepting write the **single-minded proposition** (one sentence: customer outcome + proof), then a **treatment** (tone & structure, named reference films/ads for look and pacing, casting/performance, camera approach, sound & edit) and, for any new visual direction, a **moodboard of real researched references that waits for the owner's pick** (his Design rule). After the board comes an **animatic timed to scratch VO** (R1.5): judge VO fit, pacing, caption plan and hook before spending on video.

## Ground it in the real product first (measured failure: the bench's first brief was a generic man-with-a-laptop; the owner: "nothing to do with the brand")
Before any concept: read the product's own sources (your product notes, positioning copy, existing episodes/tours, real captures with their SOURCES). Write **what the product does in one sentence, the one tip/idea, and the proof (real numbers with sources)**. A brief with no product mechanism or proof is not done.
**Two tracks:** GENERATED = human beats only; REAL = product UI/screens/numbers captured, never generated (screens are the top slop risk F10/F32, and real UI is the proof); POST = VO, end card, music. Generate the fewest seconds that carry the human story; credits scale with generated seconds only.

## Interest gate (measured: a grounded brief can still be flat; the owner: "well grounded but not interesting")
Grounded (true, relevant) is necessary, not sufficient. Before any storyboard, **pitch 3 genuinely different concepts** and score each 0/1 on:
1. **Hook in 1 s**: a visual contradiction or a question, not a person sitting.
2. **Escalation**: the idea gets bigger in ≥ 3 steps (the toothpaste ad: tooth → towel → sneaker → floor → car → cat).
3. **Reversal/reveal**: one moment that changes what we thought (the twist is also the product proof).
4. **A want and an obstacle** the hero plays; a comic or emotional engine (commitment to an absurd idea, not mugging).
5. **A frame you'd screenshot**: one image strong enough to be the thumbnail.
6. **Product proof = the twist**: the real fact/number lands as the reveal, not as narration over a screen.
Pick the highest scorer, list its generation cost (generated seconds, props, hands, vehicles) and its top risks, and let the owner choose. Concepts scoring < 4/6 go back.

## Interview — one pass, only what you can't infer
1. **Length & format**: target seconds, aspect ratio, platform. Prefer ≤ 30 s for the first run (one generation).
2. **Product truth**: real product (ask for phone photos of every side, open + closed, in-hand) or fictional (decide name/slogan now; slogan lowercase/uppercase exact).
3. **Hero**: age, look, wardrobe in ≤ 2 outfits. Solid matte fabrics only (no stripes/checks/tiny prints — F08).
4. **Arc**: setup → escalation → payoff in ≤ 3 scenes. One joke/idea per scene.
5. **Locations**: ≤ 3, same "world" (palette words: material + colour, e.g. cream, sage, brass).
6. **Tone of acting**: what the hero *wants* (task), not how they feel.

## Then write these lists yourself (this is the value)
- **Mechanism list** — every object with a cap, hinge, pump, button, door, dial, drawer, zipper, lid: how it moves, which way, which hand. (F09, F28)
- **State-change list** — every before/after (dirty→clean, black→white, closed→open). Each needs two references and a **cut** to carry it; never on-screen. (F15, F22)
- **Text-in-frame list** — every piece of text the camera could see. Default: remove it. If needed: exact characters, bigger, fewer, or real photo reference. (F10, F14, F27)
- **Handedness / direction list** — driver side, left/right-handed actions, screen direction of travel, which side the door opens. (F13)
- **Colour-tone list** — anything "white/bright/clean/shiny": write as *tone, not exposure*. (F06, F26)
- **Forbidden list** — music, subtitles, watermarks, brand names in plates, extra people/animals.
- **Close-up list** — any macro of hands+object or face. These are the high-risk shots; give them a keyframe test (rv-asset-bible) before any video.
- **Risk register** — top 5 risks mapped to failure IDs in `research/SYNTHESIS.md`, each with the rung where you'll test it.

## Done when
Brief fits one page, every list is filled or explicitly "none", the owner confirmed arc + product truth. Next: `rv-storyboard`.


## Coverage note
Name each location and each camera direction the idea needs in the brief; `assets/coverage.md` is the next file after script approval (tools/covcheck.py).

## Shot table and Characters (the owner, 2026-12-04; enforced by tools/shotcheck.py)
- Shot table columns: `| # | s | grp | picture | line | camera | move | emotion |`. Plan the camera grammar FIRST with skill `camera-direction` (`python3 -I tools/shotplan.py --type <scene> --duration <s> --brief --fit`, record `SHOTPLAN: <type>` at the top of `brief.md`). Every generated shot fills **camera** (shot size + angle + ONE lens in mm), **move** (ONE motivated move with numbers or `drift`/`locked`/`rack`/`tilt` matching the shotplan recipe; calm motion is for real-screen inserts and cards only) and **emotion** (what the viewer feels in that shot, or the character's inner state). Inserts (I) may fill them too.
- A `## Characters` section before the shot list: who is in it, role in THIS story, how they are **dressed** (one outfit for the whole film, raccord), hands/handedness/props, and the emotion arc. A masked or faceless character (a faceless character) acts with the body only; write which body beats carry his feeling.

## Reference first (the owner 2026-12-05)
Before staging any action, light or prop in words, pull REAL reference images with `tools/refboard.py` (Pexels, film stills, Pinterest), write what they show (`refs/<topic>/observation.md`) and pick ≥3. Staging words come from the observation. Picked refs go to every storyboard, moodboard and asset generation as `--image-references` (composition, gesture, light; never faces or logos). Audit sheets and takes against them. Lights get heights in metres. Full step: `research/DIGEST-reference-first.md`; the prompts gate runs `refboard.py check`.

## Shots timed from the talk (the owner 2026-12-05; research/DIGEST-dialogue.md; enforced by tools/shotcheck.py)
- The brief's TAKE lines, in order, equal story.md `## DIALOGUE` (numbers may be digits in the brief). Change the talk there first.
- One speaker per generated shot; cut on every speaker change. A line may run over two shots of the same take when no other mouth is visible.
- Shot length >= words x 0.4 + 0.3 s of its own line (numbers count as spoken words), plus 0.6-0.8 s before a new speaker.
- Groups = continuous conversation in story order (A = lines 1-3, B = 4-8 ...). Never lines from different story moments in one take. A speaker in another room gets their own group (e.g. T, behind the glass). The no-mouth character speaks only in shots where nobody else's mouth is visible.
