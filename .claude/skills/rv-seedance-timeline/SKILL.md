---
name: rv-seedance-timeline
description: Write the timed Seedance 2.5 prompt for one generation (ACTIVE REFERENCES, timed shots with END STATE, acting task, audio, HOLD block) with the failure-catalog locks built in. Use on "write the video prompt", "prompt for Seedance", "fix this take", or after rv-asset-bible and rv-slop-gate pass. Wraps higgsfield-seedance-prompt-writer and higgsfield-acting-director.
---

# rv-seedance-timeline

First load **higgsfield-seedance-prompt-writer** (block order, FOV table, positive phrasing) and, for any acting beat, **higgsfield-acting-director**. This skill adds the production locks. Output: one standalone prompt in a code block, saved to `projects/<slug>/prompts/<scene>-v<N>.md`, then linted: `python3 tools/preflight.py <file> --shots projects/<slug>/shots.yaml`.

## Skeleton (his proven order)
```
<PROMPT n — SCENE NAME>
ACTIVE REFERENCES
@char_hero = Hero — face, hair, tooth shape and enamel shade from the PORTRAIT panel; build and wardrobe from FRONT/BACK. Reference poses, background and lighting are not inherited.
@loc_x = Location — geometry, materials, colours, fixtures. Camera positions and prop handling follow the timeline.
@prop_y_closed / @prop_y_open = Prop — exact body, printing, mechanism (how it moves). Two states of ONE object …
@Image N = corrected frame — authoritative ONLY for t1–t2s: …
REFERENCE PRIORITY: <which wins, for what, for which seconds>
STYLE, CAMERA AND CONTINUITY: <look in words; handheld vs fixed per shot; level horizon; where props start/end>
ACTING TASK — HERO: SCENE DIRECTION / MOTIVE / GOAL / OBSTACLE / TACTIC / PERFORMANCE CONTINUITY
ACTION TIMING
 0–2.17s — SHOT 1 — <size, FOV, camera>: <start, action in physical order> END STATE: <who/where/what changed/emotion>
 …(no gaps, no overlaps, last ends at total length)
AUDIO: NO MUSIC. [Physical sound] … [Text] none / exact strings
HOLD FOR THE FULL TIMELINE: 3–6 lines of invariants
```

## Depth ladder (measured on the author's 3 prompts: 3,334 / 1,099 / 3,460 words for 30 / 7 / 25 s)
His "script" is not a document apart from the prompt: the story idea is three sentences, and all detail lives at prompt level, ~110-156 words per generated second, ~240-350 words per shot, 2.1-2.5 s average shot, END STATE in every shot, sub-second beats ("7.20–7.65s: fingers rotate the handle to OFF"), one acting task per prompt, physical sounds tied to visible actions, a HOLD block. Climb the ladder, don't skip rungs: logline → beats (one line each, cause→effect) → business (hand by hand, object by object, which side) → timed stages with end states → audio events. `preflight.py` warns under 70 words/s. Density is not quality, but gaps are what the model fills in wrongly.

## Production locks to apply (each maps to a failure ID)
1. **Every shot has an END STATE**, including emotion; omitted actions across cuts are named. (F25, F16)
2. **References define, text details.** Say what each reference defines *only*. Don't re-describe what the image carries; do state what it can't (mechanism, small text, colour tone). (F09)
3. **Mechanism sentence** for every object with moving parts, in physical order, with which hand. "RIGHT thumb flips the hinged lid back; lid stays attached; never unscrewed." (F09, F28)
4. **Colour as tone, not exposure.** Never "very white / bright / glowing". Use "natural white enamel shade from the reference, no glow, halos, bloom or clipped highlights", "white in tone, not in exposure, texture readable". (F06, F26)
5. **State changes across a cut only**, with the exact second: "the washed towel changes appearance only across the cut at 22.00s, never on screen". Two references. (F15)
6. **Text:** quote exact strings or say "preserve the physical printing of @Image 1 as surface detail, labels do not retype/drift/morph". Else remove. Add "No subtitles, captions or watermarks." (F10, F14)
7. **Camera vs actor** separate. Dolly: "physical dolly-in, fixed focal length, follow focus, no lens zoom, no digital scaling, no crop animation". Lock-off: "LOCK THE CAMERA ON A TRIPOD: no pan, tilt, zoom, push, rise, reframing." Packshot: "ONE small lateral slider move, then hold 0.70 s; no rotation, opening, dispensing." (F11, F12, F24)
8. **Eyelines & distances** stated when levels differ ("looks DOWN-and-screen-RIGHT at the cat 4 m away below the curb"). Left/right is from the camera. (F20)
9. **Continuity of motion across angle changes**: "continue the SAME stroke toward the table at the SAME speed; only the viewpoint changes." (F16)
10. **Action budget** per rv-storyboard; if a shot has > 1 hand action per ~2 s, split. (F19)
11. **Audio**: `NO MUSIC` + list the physical sounds that match visible actions (latch click after visible closure); one spoken line only if the story needs it, with exact words and the second. Music in post. (F23)
12. **Handedness audit** line when a reference could mislead: "The car is LEFT-HAND DRIVE; this priority overrides opposite-side controls in a reference." (F13)
13. **First frame non-empty**, camera INSIDE/OUTSIDE the room stated, axis stated.
14. **Positive phrasing only**; FOV in the discrete steps (8/12/18/29/47/63/84/107°); no director/gear names.

## Fixing a take (R5) — one change per attempt
- Defect local (a label, a panel)? **Don't rewrite**: grab the frame (`tools/lastframe.sh`), fix only that detail in an image model ("change ONLY X, everything else an exact copy"), attach as `@Image N`, bind to the seconds.
- Defect in action order? Add the missing intermediate step in physical order; carry everything that worked word for word.
- Same defect in all takes? Stop batching — it's the prompt or a reference. Check the reference first (F13 pattern).
- Use `start_image`/`end_image` keyframes to pin a shot's first/last frame when the same shot keeps drifting.

## Model/params defaults (verify with `models_explore`, then quote)
`seedance_2_5`, `mode: omni_reference`, `draft: true` (480p), `aspect_ratio` per brief, `duration` = the scene length (4–30), `generate_audio: true` (free; check sound in review). `count` ≤ 2 per round. Finalize with `draft_job_id`. Prices and ladder: `rv-credit-ladder`.
