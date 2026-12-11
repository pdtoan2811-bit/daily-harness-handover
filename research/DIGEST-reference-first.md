# DIGEST: reference first. Real images before any staging, moodboard or asset sheet

the owner, 2026-12-05 (an earlier project, after 108 cr of takes): "those scenes with photo on the table are tối nghĩa (unclear)
and cringe anyway, since it's not how people show images on an interrogation table. For the moodboard and assets planning,
a pinterest + google search images + pexels etc should be taken as ref to gen better assets and AI know how to show things
like that. Redo from first errors."

## What went wrong, traced to the first error
| Symptom in the takes | First stage that made it | Why nothing caught it |
|---|---|---|
| Photos glide across steel on their own, held at the corner, a 4x6 print the camera can't read | **script** (brief pictures: "slides photo 1 toward him") then **coverage I3-I5** (REST/GRIP/FORCE "slid NORTH and released") | The action was invented from words. Nobody looked at how a detective actually shows evidence. |
| Cone lamp ~40 cm over the table, in front of faces (11 of 22 shots) | **assets**: the room sheet asked for a lamp "low over the middle of the table" | No height in metres, and no real interrogation room to compare with. |
| The behaviour sheets drew the wrong action well | **assets**: sheets 3 and 5 rendered I3-I5 faithfully | A good drawing of a wrong action passes every check. |
| Frame repair couldn't save it | **takes** | Wan can repaint a print, but it can't fix the gesture. |

The rule that follows: **the first artefact of any staged action is a real photo, not a sentence.**

## The step (between the approved script and the prompts; gate: `refboard.py check` on prompts approval)
1. List what has to look real: every `I<n>` in coverage.md's INTERACTIONS (how a prop is shown, handled or passed) plus `light` (the room's light sources and their heights). Add wardrobe or a location if it's unusual.
2. Pull references with `tools/refboard.py SLUG add|search TOPIC`. **Order (the owner 2026-12-06: "browser harness and pinterest, since pexels is just fallback option"): Pinterest and film stills through the HARNESS browser FIRST; Pexels only to fill a topic that is still short.**
   - **Pexels** (`search`, API, credited): good for light, rooms, hands, props. It's staged stock, so it never decides a gesture alone.
   - **Film stills** (Google or Bing Images in the private Playwright browser; `add` keeps the page URL and the film): this is how cinema stages the action. **Prefer these for gestures and blocking.**
   - **Pinterest** (harness browser, logged in; read-only): mood and composition boards. Needs the shared Chrome on :9333.
   - Aim for 10-20 refs per topic, then `sheet` makes a numbered contact sheet.
3. **Observe, then pick.** Write `refs/<topic>/observation.md`: 3-6 lines of what is TRUE in most refs ("photos are laid down facing the suspect, side by side, one finger stays on the last one"; "light is a flat ceiling panel or a desk lamp at the table edge; any hanging shade is above head height"). Then `pick` 3-6 ids. The observation's words go into the brief, coverage.md and the prompts verbatim.
4. Map in coverage.md: `REF I3 I4 I5 -> show_photos`, `REF light -> room_light`. `refboard.py check` fails until every interaction and the light are covered, each with ≥3 picks and an observation.
5. **Feed the picks to the image model.** The storyboard sheets, soul_cinematic moodboard stills and gpt_image_2_6 asset and behaviour sheets get the picked refs as `--image-references`, for composition, gesture and light only (the sheet prompt says so). Never copy a face, an actor, a logo or a watermark.
6. **Audit against the refs** (rv-slop-gate step 2): put each behaviour-sheet panel beside its refs. If the panel's gesture isn't one the refs show, redraw before any take.

## Things the refs settle that words don't
- **How a thing is shown** (dealt, held up at eyeline, slapped down, pushed over with two fingers, fanned from a folder).
- **Light**: source type, height in metres, what it does to faces (flat panel = no drama; desk lamp low = under-light; blinds = stripes).
- **Scale and readability**: a 4x6 print reads only when held up or shot top-down tight. An 8x10 reads on the table.
- **Where the camera goes** in that scene type (over-shoulder of the one being shown, top-down insert, the suspect's eyeline).

## Slop fixes, later
A repair (rv-slopfix) can fix CONTENT on a correct gesture: the wrong print, a smear, a bad hand. It can't fix a wrong gesture or staging. If the refs say the action itself is wrong, go back to the stage that wrote it (script or coverage), redo the refs, and retake. Never patch shot by shot.
