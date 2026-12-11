# kit3d - the 3D blockout kit (daily AI-realism harness)

A film's blockout = ONE scene file that calls library scenes, house cast and camera presets. Everything else (animatic.json, the coverage.md rows,
PEOPLE / INTERACTIONS / REFERENCE MAP, the checks, the frames) is generated. **Edit the scene file; never rebuild from scratch; never resume a
300k-token agent for a one-line fix.**

```
python3 -I kit3d/build.py projects/<slug>/assets/blockout/stage.py --shots 2,5          # the one command (about 20 s without Blender)
python3 -I kit3d/build.py ... --t 3.6,10 --blender --serve 3051 --strict               # more frames / Blender renders / Studio comment loop / WARN = FAIL
kit3d/frame --file projects/<slug>/edit/hf_animatic/index.html --out /tmp/fr 3.6        # ONE real frame (about 1.5 s), prints the shot + colour blocks
python3 -I tests/test_kit3d.py                                                          # the kit's own tests (about 15 s)
```
`build` = scene file -> blockcheck -> frame-coverage rule -> [blockout local] -> animatic_hf -> frames -> [serve]; prints about 15 lines, exit 1 on FAIL.
A scene file starts from `kit3d/examples/demo/stage.py` (6 shots, passes blockcheck AND covcheck as written).

## What is in it
| Piece | Where | Use |
|---|---|---|
| Scenes (geometry as JSON data: pieces, ROOM box, lights, named anchors) | `scenes/london_street, print_room, stair_landing, cab_interior, back_room .json` | `room = st.scene("print_room", ox=40)`; `room.P("window")` = world point |
| House cast (rigs: look, build, height, skin; faceless) | `cast.json` | `M = st.cast("mira").at(t, x, y, z, yaw, bend).hand(t, "R", ("rel", f, l, up))`; `.sit()` = the lowered-stand trick |
| Look + materials | `house.json` | amber key + fog ground = the house look; `Stage(faceless=True)` (default) drops eye dots |
| Camera presets | `cams.py` | `ots`, `two_shot`, `close_85`, `insert_push`, `orbit`, `crane`, `dolly_track`, `tilt`; pass words `"@lead"` and the blockcheck words are GENERATED from the numbers |
| Frame coverage rule | `cover.py` | per-actor % of the 9:16 frame (head / torso / legs / arms), near-body limits |
| Emit | `Stage.write()` | animatic.json, `## BLOCKOUT`, camera lines, `st.people / interaction / refmap / prop_sheet` |
| Frame CLI | `frame.mjs`, `frame` | seek the animatic (GSAP `__timelines.main` + `__draw`), show only the shot cards alive at t, one PNG |

## Framing guarantees (why a fix is a parameter)
- `ots(near, far, dist=2.3, limit=25)`: camera `dist` m behind `near`; auto-backs off until `near` fills <= 25 % of the frame; stays inside the room.
- `two_shot(a, b, side)`: distance solved from the lens so the pair spans 76 % of the width; widens the lens (to 24 mm) or flips side to stay in the room; records `fits_room`.
- `cover.check` (run by `build`): ERROR = a WANTED actor (named in SEE) fills > 40 % (not a hands-only macro; a face close-up needs a head >= 8 %); WARN = > 25 %, or an unwanted body > 25 %
  (occlusion is not modelled: look at the frame), or a wanted head within 6 % of the edge. Calibrated on Follow The Creator: S2 before its fix 78 % (Theo: "Confusing"), after 19 %; S5 41 % ERROR confirmed on the real frame.
- Words: `cam(..., "@lead")` -> `lead; looking NORTH-EAST and DOWN, 1.6 m high, 50 mm, push in 0.3 m`, so the `side` / `height` / `move` rules cannot disagree with the numbers.

## Add a scene or a cast member
Scenes: copy a file in `scenes/`; local metres around the scene origin (`ox`), `pieces` (`BOX n c s m` | `CYL` | `BALL`), `room_box`, `lights`, `anchors`.
Cast: one line in `cast.json`. Keep geometry in JSON, logic in code. Add a regression to `tests/test_kit3d.py` when a scene changes.

## Known limits
- One pose per actor in the animatic (seated / crouch = a lowered standing figure; `pose: "seated"` for a whole-film sit). No per-key poses yet.
- The frame-coverage rule ignores occlusion (a body hidden behind a wall still counts); the Blender sheet shows set only.
- `examples/ftc_stage.py` is a frozen port of Follow The Creator (24 cameras, byte-identical output to the hand-written stage); the live project has moved on.
