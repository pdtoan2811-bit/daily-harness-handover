---
name: rv-blockout
description: Build or fix the 3D blockout + live animatic of a location seen from 2+ cameras, so every camera sees the named subject first time. Use on "3D blockout", "animatic", "camera positions in 3D", "the blockout looks weird", "fix the animatic", or before any take of a multi-camera location. Not for drawing a location sheet by an image model (never) or for the takes themselves (rv-seedance-timeline).
---

# rv-blockout: coverage words -> numbers -> a check -> pictures -> the animatic

owner, 2026-12-07 (The Interrogation v2): the first version was made fast from a script and he said "so weird". The audit
(`projects/2026-12-07-the-interrogation-v2/assets/blockout/AUDIT.md`) found 20 of 21 shots broken: folded stand-ins with arms
swinging at the lens, a solid 0.9 m table as a slab, guessed aim points (the named subject off frame or hidden), every second
camera position a fake "push in 0.3 m", opaque glass, a flush door. Nobody had MEASURED what each camera sees.
`tools/blockcheck.py` measures it for free in ~1 s. Follow the order; each step has a check.

## Where it sits in the stages (2026-12-08)
Stage `3d` = topic -> script -> prompts -> moodboard -> **3d** -> assets -> takes -> edit. Starts when the owner approves the moodboard, ends when he approves the animatic (`gate.py approve <slug> 3d`; refuses unless `blockcheck.py` exits 0 and `edit/hf_animatic/index.html` exists). Free (0 cr). He previews and comments in the Studio step "3D blockout + animatic" (button to the live animatic on :3016; comment mode posts into the chat bound in session.json) or on the review page panel. After approval: assets (the room plate = one gpt repaint of the layout sheet), then `vref.py` for the takes.

## Who builds it: Opus 5.5, for the BUILD only (owner, 2026-12-08, narrowed same day)
CREATING or rebuilding the animatic (blockout rows, animatic.json, rig, staging, hologram objects in the 3D world) is built by a fresh `general-purpose` agent on `model: "opus"` with `[3d]` in the description, brief in the prompt (never a fork: it inherits the session model, Sonnet in most chats). A Sonnet build gave stiff stand-ins, flat text cards, a dark scene and profile-view dialogue cameras. After the animatic is built (audits, asset prep, vref, prompts, takes, edits) work goes back to Sonnet 5.5 like any other task..

## USE THE KIT (kit3d, 2026-12-09): edit a scene file, never rebuild from scratch
`kit3d/README.md`. A blockout is ONE scene file (`projects/<slug>/assets/blockout/stage.py`) built from `kit3d` library scenes (`london_street, print_room, stair_landing, cab_interior, back_room`), house cast (`cast.json`) and camera presets (`ots, two_shot, close_85, insert_push, orbit, crane, dolly_track, tilt`; framing guarantees, words generated from the numbers). Start from `kit3d/examples/demo/stage.py`.
- Build + check + look: `python3 -I kit3d/build.py <stage.py> --shots 2,5` (about 20 s: blockcheck, the new frame-coverage rule, animatic, one PNG per shot). One frame: `kit3d/frame --file <edit/hf_animatic/index.html> --out /tmp/fr 3.6`.
- A FIX is one preset parameter or `cam(...)` line + that command, in the main thread or a fresh small agent pointed at the line. Do NOT resume a big `[3d]` agent for it. A first build of a new film should need about 60k tokens, a fix about 15k.
- The `[3d]` Opus agent builds/rebuilds (scene file + presets); frames are looked at with `frame`, not through a browser sub-agent.

## The order
1. **Coverage words first** (`assets/coverage.md`): room plan by compass walls, `- ID - looking DIR ...` camera lines with height,
   FOV, the subjects + their screen side, ONE move with a number (crane/track/orbit/push/pull back/tilt/whip-pan), `Shot n.`;
   the `Screen rules:` list. Read the words for contradictions before any number (rules 1-3 below).
2. **`## BLOCKOUT` rows** (metres, x EAST, y NORTH, z UP, say the origin): `FRAME 9:16`, `ROOM` volumes, the set as BOX/CYL/BALL
   (row format: `tools/blockout.py` docstring), one `CAM` row per id (= the first shot's start camera), then the checks:
   `SEE S<n> | subj subj@R subj^0 subj^1@L | -subj` from each camera's words, `AT` (where a prop/hand must be when), `NEAR` (a
   cuffed case), `ARC` (story.md CAMERA ARC heights, warning only). Every SEE subject must be physically possible: if the words ask
   for the impossible, say so in AUDIT/coverage and drop it, never fake it.
3. **`assets/blockout/animatic.json`**: actors with `pose: seated|stand`, `seat`, `hands.L/R` world targets `[t, x, y, z]`, keys
   `[t, x, y, z, yaw, bend]` (yaw 0 = EAST, 90 = NORTH, bend = forward lean); props with keys `[t, [x y z rx ry rz]]`
   (`notag`, `opacity`, `glass`, `lid` + `hinge`/`inner`/`flat_size`/`flat_z`); `set_override` (set rows replaced by a moving prop,
   e.g. a door that opens), `chains`; shots `p0 t0 -> p1 t1`, `lens`, `orbit {c, r, a0, a1}`, `shake`, built FROM THE MOVE WORDS.
4. **`python3 -I tools/blockcheck.py <slug> --table`** until exit 0 (`blockout.py <slug> check` runs it too). Rules: shots, room,
   frame, side, move (+-25 %), height (+-0.12 m), body (pose, reach <= 100 %, limb near the lens), props. `--shot N` for one shot,
   `--cov/--anim` to audit a frozen copy (keep `_before/` when you fix someone else's blockout).
5. **`python3 -I tools/blockout.py <slug> local`** (~30 s, local Blender 5.2.5, 0 cr): renders the `sheet` cameras 9:16, MAP,
   `layout_sheet.png`, `scene.glb` (the :8796 viewer serves it from disk).
6. **Look at the sheet via a subagent** (Sonnet, one image, verdict per panel; the main chat never opens renders). Before acting on
   "the camera is rolled", check Blender: camera right-vector z must be 0 (sloped walls in pitched views are perspective).
7. **`python3 -I tools/animatic_hf.py <slug>`** -> `edit/hf_animatic` (~1 s). Smoke it without a browser when the tool changed:
   node + a three.js stub calling `__draw(t)` over the film (see AUDIT notes; 0 errors, 0 NaN).
8. **Studio :3016** (`python3 -I tools/studio.py <slug> --dir hf_animatic --port 3016`, usually already running as a unit): tell
   the owner to hard-refresh. His comments -> edit animatic.json / BLOCKOUT rows -> steps 4 and 7 again.

## Rules (each one was a mistake here)
1. "Over X's LEFT shoulder" + "X on frame LEFT" is impossible: over the left shoulder puts X on frame RIGHT. Pick the SCREEN side
   (the prompts use it), move the camera to the other shoulder, flag the words.
2. 9:16 + lens on the frame HEIGHT is NARROW: 24 mm = 74 x 46 deg, 35 mm = 54 x 33, 50 mm = 40 x 23, 100 mm = 20 x 12. "Mirror at the
   right edge and door far left" from inside a 4 m room cannot fit; two people 1.6 m apart need ~3 m at 50 mm. Compute, then write the words.
3. Read the interactions against the cameras: a hinge, a lid, a cuff decide what each camera can see (I8 lid vs R-C21/R-C23).
4. Never auto-derive the second camera position. p1/t1 come from the written move: crane = z change, track/push/pull = travel,
   orbit = a true arc (`orbit`), tilt = pitch change, whip-pan = view-direction change. blockcheck compares each to the words.
5. Aim at the subject, not at a guess: the aim point is the named subject's head/hands/prop at that second, offset to put it on
   the written side. A top-down camera aims 2 cm NORTH of its point (a dead-vertical aim makes WEST the top of frame).
6. Model furniture as a top + legs, never a solid block: a solid 0.9 m table is a slab that fills close frames and swallows every
   "table level" camera. A standard table top is 0.76 m; "table level 0.9 m" in camera words is the LENS height.
7. Seated people use `pose: seated` (hips on the seat, thighs under the table, upright torso); never the legacy figure with a
   bend (straight standing legs + a 70 deg fold = lying on the table, arms swinging backward into the lens).
8. Hands are world targets with 2-bone arms; check reach. A seated person reaches ~0.59 m of palm (1.65 m tall): laying something
   across a 0.9 m table needs a 35-45 deg lean, not a stretched arm.
9. Glass that the story looks through is a see-through `glass` material and never an occluder; a door needs a frame in a contrasting
   tone, a frosted window and a handle, or it vanishes into the wall; a lit corridor behind makes a silhouette read.
10. A ceiling the camera sees but light passes (`ceiling_int*`), or every upward shot shows pale sky.
11. Blender CAM rows = the first shot's p0/t0 and the same lens (blockcheck `shots`), else the sheet shows another camera than the animatic.
12. The Blender sheet is the SET; people only exist in the animatic. Judge subjects by blockcheck numbers, not by the sheet.

## AUTONOMOUS (nightly / auto run)
- Do steps 1-7 in order with no human, 0 credits. Allowed: local Blender, node, python. NOT allowed: any Higgsfield call (3D Jutsu,
  repaint, takes), any booking, restarting services.
- BLOCKING: `blockcheck` exit 1 (any FAIL) stops the run before `local` and before any take is planned; `blockout.py check` exit 1;
  a smoke-test error/NaN after an animatic_hf.py change. Not blocking: ARC warnings and "words name no move" warnings (list them).
- Words that are impossible (rules 1-3, 2) are NOT silently fixed: write them under "Could not fix" in AUDIT.md / the run report
  with the choice made, and let the run continue with the screen-side choice.
- Output for the morning: AUDIT.md (before/after table, counts per rule), `blockcheck_after.txt`, the subagent's sheet verdict, a
  rebuilt `edit/hf_animatic`. The repaint of layout_sheet.png (2 cr) waits for the owner.

## MANUAL (the owner reviews)
Show, in this order, one link per message, and end the turn after the link (look first, ask second):
1. The audit table: `projects/<slug>/assets/blockout/AUDIT.md` on the review page http://127.0.0.1:8770 (LAN :8770),
   top causes + before/after counts + "Could not fix" (the questions for him).
2. The 3D set to orbit: http://127.0.0.1:8796/viewer.html (LAN :8796; serves scene.glb from disk, refresh only).
3. The live animatic in Studio: http://127.0.0.1:3016 (LAN :3016) - "hard-refresh (Ctrl/Cmd+Shift+R)", comment mode on; his
   comments land in this chat. Then the decision card on the "Could not fix" items (recommended option first).

## Last step: the 3D camera reference for the takes (standard since 2026-12-07)
After `animatic_hf.py` and a passing `blockcheck.py`: `python3 -I tools/vref.py SLUG --all` renders a clean grey copy of `edit/hf_animatic` (labels hidden, own folder `hf_animatic_ref`, safe with his Studio tab open) and cuts `edit/vref_<G>.mp4` per group, retimed to the prompt seconds. `takegen.py` loads it by default with `magi_2`. A changed animatic means rerunning this before any take.
