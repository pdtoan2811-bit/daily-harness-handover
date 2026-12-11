#!/usr/bin/env python3
"""ftc_stage.py - Follow The Creator re-expressed on kit3d (scenes from the library, cast from cast.json, one Stage). SNAPSHOT of the 2026-12-09 23:30
stage.py (24 cameras); the live project has since gained cameras 4, 9, 11, 14, 18, 23, 25 and V1a/V1b holograms (not ported).
Regression: its output must equal the hand-written projects/2026-12-10-follow-the-creator/assets/blockout/stage.py (tests/test_kit3d.py).
  python3 -I kit3d/examples/ftc_stage.py [project_dir]        (default: the real project; the test passes a scratch copy)"""
import os, sys, math, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from kit3d import Stage, orbit_p, off, tilt_from, BC
from kit3d.stage import FAR
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
PD = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "projects", "2026-12-10-follow-the-creator")
st = Stage(PD, faceless=False, note="3D animatic for The Case of the Smiling Emporium (tools/animatic_hf.py). Written by assets/blockout/stage.py: edit that, not these keys. "
           "Metres, x = EAST, y = NORTH, z = UP; locations side by side along x (A street 0, B print-shop room 40, D stair 60, E cab 75, F/G back room 90). "
           "Faces are never modelled: blank heads, Smiley a yellow sphere with two dots and a curve; Nell only behind the glass.")
BLK = ("## BLOCKOUT (origin: the street centre at A; metres, x = EAST, y = NORTH, z = UP; every floor at z 0, locations side by side along x: "
       "A street + Emporium x -16..16, B print-shop room x 37..43, D stair x 58..64, E cab x 74..76, F/G back room x 87..93; written by assets/blockout/stage.py)")
street = st.scene("london_street", ox=0); room_b = st.scene("print_room", ox=40); stair = st.scene("stair_landing", ox=60)
cab_e = st.scene("cab_interior", ox=75); back = st.scene("back_room", ox=90)

# ---------------------------------------------------------------- people
M = st.cast("mira")
T = st.cast("theo")
S = st.cast("smiley")
N = st.cast("nell")
CROUCH = -0.45; SIT_M = -0.42; SIT_T = -0.42
# Mira: lamp post (A) -> window (B) -> handbill crouch -> window -> walks to the door -> cab (sits WEST) -> back room -> behind the bench (G)
(M.at(0, -2.5, -3.75, 0, 90, 0).at(8.6, -2.5, -3.75, 0, 90, 10).at(12.97, -2.5, -3.75, 0, 90, 10).at(13.02, -2.5, -3.75, 0, 0, 4).at(15.36, -2.5, -3.75, 0, 0, 4)
  .at(15.38, 37.8, 0.0, 0, 180, 0).at(27.76, 37.8, 0.0, 0, 180, 0)
  .at(27.78, 37.8, -0.5, CROUCH, 0, 75).at(30.3, 37.8, -0.5, CROUCH, 0, 75).at(30.9, 37.85, 0.1, 0, 180, 0).at(32.4, 37.85, 0.1, 0, 180, 0)
  .at(32.9, 37.95, 0.15, 0, 10, 0).at(34.55, 39.6, 0.45, 0, 10, 0)
  .at(34.58, 74.78, -0.4, SIT_M, 90, 0).at(46.2, 74.78, -0.4, SIT_M, 90, 0).at(46.4, 74.76, -0.4, SIT_M, 100, 6).at(48.6, 74.76, -0.4, SIT_M, 100, 6)
  .at(48.9, 74.78, -0.4, SIT_M, 90, 0).at(54.76, 74.78, -0.4, SIT_M, 90, 0)
  .at(54.78, 90.1, 0.3, 0, 90, 0).at(57.6, 90.1, 0.3, 0, 90, 0).at(60.36, 90.3, 0.3, 0, -95, 0).at(69.16, 90.3, 0.3, 0, -95, 0)
  .at(69.18, 89.5, 1.62, 0, -90, 10).at(70.4, 89.5, 1.62, 0, -90, 30).at(71.6, 89.5, 1.62, 0, -90, 40).at(78, 89.5, 1.62, 0, -90, 40))
(M.hand(0, "R", ("rest",)).hand(8.6, "R", ("rest",)).hand(9.2, "R", ("w", -2.49, -3.15, 1.5)).hand(12.97, "R", ("w", -2.49, -3.15, 1.5))
  .hand(13.02, "R", ("w", -2.18, -3.84, 1.22)).hand(15.36, "R", ("w", -2.18, -3.82, 1.24))
  .hand(15.38, "R", ("rel", 0.28, -0.06, 1.15)).hand(27.76, "R", ("rel", 0.28, -0.06, 1.15))
  .hand(27.78, "R", ("w", 38.57, -0.56, 0.14)).hand(30.3, "R", ("w", 38.57, -0.56, 0.14)).hand(30.9, "R", ("rest",))
  .hand(54.78, "R", ("rest",)).hand(60.36, "R", ("rest",))
  .hand(69.18, "R", ("rel", 0.3, -0.12, 1.1)).hand(70.4, "R", ("w", 89.45, 1.1, 0.93)).hand(71.2, "R", ("w", 89.45, 1.1, 0.93))
  .hand(71.6, "R", ("w", 89.25, 0.92, 1.06)).hand(72.3, "R", ("w", 89.25, 0.92, 1.06)).hand(72.7, "R", ("w", 89.45, 0.855, 0.975)).hand(78, "R", ("w", 89.45, 0.855, 0.975)))
(M.hand(0, "L", ("rest",)).hand(15.38, "L", ("rel", 0.25, 0.1, 1.1)).hand(27.76, "L", ("rel", 0.25, 0.1, 1.1))
  .hand(27.78, "L", ("w", 38.35, -0.3, 0.25)).hand(29.7, "L", ("w", 38.35, -0.3, 0.25)).hand(30.1, "L", ("w", 38.58, -0.44, 0.08)).hand(30.3, "L", ("w", 38.58, -0.44, 0.12))
  .hand(30.9, "L", ("rel", 0.3, 0.12, 1.25)).hand(34.55, "L", ("rel", 0.3, 0.12, 1.15))
  .hand(34.58, "L", ("w", 74.62, -0.25, 1.45)).hand(46.15, "L", ("w", 74.62, -0.25, 1.45)).hand(46.25, "L", ("w", 74.42, -0.16, 1.2)).hand(47.4, "L", ("w", 74.42, 0.02, 1.24)).hand(48.6, "L", ("w", 74.42, -0.1, 1.2))
  .hand(48.9, "L", ("rest",)).hand(54.76, "L", ("rest",))
  .hand(54.78, "L", ("w", 90.3, 0.58, 1.3)).hand(55.6, "L", ("w", 90.3, 0.58, 1.3)).hand(56.8, "L", ("w", 89.9, 0.45, 1.5)).hand(57.6, "L", ("rest",))
  .hand(69.18, "L", ("rest",)).hand(71.6, "L", ("w", 89.63, 1.0, 0.93)).hand(78, "L", ("w", 89.63, 1.0, 0.93)))
# Theo: kerb (A) -> Ledger cabinet (B) -> crank -> grabs the bag -> stair (D) -> cab (sits EAST) -> back room
(T.at(0, 0.6, -3.4, 0, 180, 0).at(2.6, 0.6, -3.4, 0, 180, 0).at(4.8, -1.4, -3.4, 0, 180, 0).at(12.6, -1.4, -3.4, 0, 180, 0)
  .at(12.98, -1.72, -3.75, 0, 180, 4).at(15.36, -1.72, -3.75, 0, 180, 4)
  .at(15.38, 40.2, 1.0, 0, 110, 15).at(18.4, 40.2, 1.0, 0, 110, 15).at(20.6, 40.85, 1.1, 0, 90, 25).at(22.0, 40.85, 1.1, 0, 90, 25)
  .at(24.0, 40.45, 1.05, 0, 110, 0).at(32.4, 40.45, 1.05, 0, 110, 0).at(33.1, 40.55, 1.15, 0, 0, 5).at(33.6, 40.55, 1.15, 0, 0, 5).at(34.4, 40.9, 0.95, 0, -10, 0).at(34.56, 40.9, 0.95, 0, -10, 0)
  .at(34.58, 59.75, 0.0, 0, 0, 8).at(36.0, 60.45, 0.0, -0.36, 0, 12).at(38.84, 60.45, 0.0, -0.36, 0, 12)
  .at(38.86, 75.25, -0.4, SIT_T, 90, 0).at(48.6, 75.25, -0.4, SIT_T, 90, -4).at(54.76, 75.25, -0.4, SIT_T, 90, -4)
  .at(54.78, 89.3, -0.9, 0, 60, 0).at(60.36, 89.3, -0.9, 0, 60, 0).at(60.38, 89.95, 1.62, 0, -55, 0).at(69.16, 89.95, 1.62, 0, -55, 0)
  .at(69.18, 91.7, -1.2, 0, 135, 0).at(78, 91.7, -1.2, 0, 135, 0))
T.d["parts"] = {"head": [[0, 0, 0], [64.6, 0, 0], [65.0, 0, 14], [65.5, 0, 0]]}
(T.hand(0, "L", ("rel", 0.32, 0.2, 1.08)).hand(12.6, "L", ("rel", 0.32, 0.2, 1.08)).hand(12.98, "L", ("w", -2.07, -3.8, 1.18)).hand(15.36, "L", ("w", -2.07, -3.8, 1.18))
  .hand(15.38, "L", ("w", 40.2, 1.42, 1.32)).hand(18.4, "L", ("w", 40.2, 1.42, 1.32)).hand(20.6, "L", ("w", 40.62, 1.55, 1.43)).hand(22.0, "L", ("w", 40.62, 1.55, 1.43))
  .hand(24.0, "L", ("rest",)).hand(32.4, "L", ("rest",)).hand(33.1, "L", ("w", 40.85, 1.72, 1.56)).hand(33.6, "L", ("w", 40.85, 1.72, 1.56)).hand(34.4, "L", ("rest",)).hand(34.56, "L", ("rest",))
  .hand(34.58, "L", ("rel", 0.3, 0.14, 1.0)).hand(36.0, "L", ("rel", 0.48, 0.1, 1.0)).hand(38.84, "L", ("rel", 0.48, 0.1, 1.0))
  .hand(38.86, "L", ("rest",)).hand(54.76, "L", ("rest",))
  .hand(54.78, "L", ("rest",)))
(T.hand(0, "R", ("rest",)).hand(2.6, "R", ("rest",)).hand(15.36, "R", ("rest",))
  .hand(15.38, "R", ("rest",)).hand(18.4, "R", ("rest",)).hand(20.6, "R", ("w", 40.95, 1.45, 0.85)).hand(22.0, "R", ("w", 40.95, 1.45, 0.85)).hand(24.0, "R", ("rest",))
  .hand(34.58, "R", ("rel", 0.34, 0.08, 1.04)).hand(36.0, "R", ("rel", 0.5, 0.03, 1.04)).hand(38.84, "R", ("rel", 0.5, 0.03, 1.04))
  .hand(38.86, "R", ("rest",)).hand(48.3, "R", ("rest",)).hand(48.6, "R", ("w", 75.3, 0.0, 0.78)).hand(54.76, "R", ("w", 75.3, 0.0, 0.78))
  .hand(54.78, "R", ("rest",)))
# Smiley: balcony (A) -> inside his carriage (G, rolls in from the NORTH and stops) -> behind his window (H)
(S.at(0, 0, 4.1, 5.0, -90, 0).at(63.86, 0, 4.1, 5.0, -90, 0).at(63.88, 85.0, 8.0, 0.5, 0, 0).at(66.8, 85.0, 0.0, 0.5, 0, 0).at(67.3, 85.0, 0.0, 0.5, 0, 0)
  .at(67.9, 85.95, 0.0, 0.35, 0, 12).at(69.3, 85.95, 0.0, 0.35, 0, 12).at(69.32, 0, 5.7, 0, -90, 0).at(78, 0, 5.7, 0, -90, 0))
(S.hand(0, "R", ("rel", 0.12, -0.12, 1.92)).hand(1.2, "R", ("rel", 0.12, -0.12, 1.92)).hand(2.2, "R", ("rel", 0.3, -0.2, 1.55)).hand(63.86, "R", ("rest",))
  .hand(63.88, "R", ("rest",)).hand(67.3, "R", ("rest",)).hand(67.9, "R", ("rel", 0.32, -0.2, 1.2)).hand(69.3, "R", ("rel", 0.32, -0.2, 1.2)).hand(69.32, "R", ("rest",)))
S.hand(0, "L", ("rest",))
# Nell: behind the glass at her bench, hands on the lantern and stencils; leaves the bench after shot 27
N.at(0, 90.65, 1.66, 0, -90, 0).at(66.58, 90.65, 1.66, 0, -90, 0).at(66.6, 92.05, 1.55, 0, -135, 0).at(78, 92.05, 1.55, 0, -135, 0)
N.hand(0, "R", ("w", 90.35, 1.32, 0.95)).hand(66.58, "R", ("w", 90.35, 1.32, 0.95)).hand(66.6, "R", ("rest",))
N.hand(0, "L", ("w", 90.95, 1.3, 0.96)).hand(66.58, "L", ("w", 90.95, 1.3, 0.96)).hand(66.6, "L", ("rest",))
# the sandwich-board column: 5 men marching WEST along the street, boards above their heads (faces hidden)
BX0, BV, BY = -3.5, 10.8, -1.6
for i in range(5):
    st.cast("sandwich_man", name=f"board{i + 1}") \
        .at(0, BX0 + 1.3 * i, BY, 0, 180, 0).at(12, BX0 + 1.3 * i - BV, BY, 0, 180, 0)

# ---------------------------------------------------------------- props
st.prop("pocket_ledger", [0.07, 0.04, 0.1], [0.62, 0.46, 0.2], [[0, "hand"], [48.5, "hand"], [48.6, [75.22, -0.08, 0.74, 0, 0, 90]], [54.76, [75.22, -0.08, 0.74, 0, 0, 90]], [54.78, "hand"], [78, "hand"]], follow="theo", hand="L")
st.prop("magnifier", [0.09, 0.012, 0.09], [0.72, 0.56, 0.22], [[0, "hand"], [69.0, "hand"], [69.1, FAR], [78, FAR]], follow="mira", hand="R", glass=True)
st.prop("handbill", [0.15, 0.21, 0.004], [0.93, 0.88, 0.74], [[0, [38.6, -0.5, 0.004, 0, 0, 0]], [30.1, [38.6, -0.5, 0.004, 0, 0, 0]], [30.3, "hand"], [34.55, "hand"], [34.57, FAR], [78, FAR]], follow="mira", hand="L")
def bag_at(t, side="L", dz=-0.2):
    b = T.body(t); h = b["hand" + side]; return [round(h[0], 3), round(h[1], 3), round(h[2] + dz, 3), 0, 0, round(b["yaw"], 1)]
st.prop("doctor_bag", [0.36, 0.18, 0.24], [0.16, 0.09, 0.05], [[0, [40.85, 1.75, 1.52, 0, 0, 10]], [33.4, [40.85, 1.75, 1.52, 0, 0, 10]], [34.4, bag_at(34.4)], [34.56, bag_at(34.56)],
     [34.58, bag_at(34.58)], [36.0, bag_at(36.0)], [38.84, bag_at(38.84)], [38.86, [75.42, 0.3, 0.12, 0, 0, 90]], [48.2, [75.42, 0.3, 0.12, 0, 0, 90]], [48.6, [75.22, -0.1, 0.62, 0, 0, 90]], [54.76, [75.22, -0.1, 0.62, 0, 0, 90]],
     [54.78, [89.6, -1.2, 0.12, 0, 0, 30]], [78, [89.6, -1.2, 0.12, 0, 0, 30]]])
st.prop("dust_sheet", [1.12, 0.66, 0.62], [0.86, 0.82, 0.72], [[0, [90.6, 0.95, 1.22, 0, 0, 0]], [55.6, [90.6, 0.95, 1.22, 0, 0, 0]], [56.8, [90.0, 0.62, 1.05, 60, 0, 20]], [57.6, [89.75, 0.55, 0.4, 85, 0, 20]], [78, [89.75, 0.55, 0.4, 85, 0, 20]]])
st.prop("contract", [0.21, 0.3, 0.004], [0.95, 0.9, 0.78], [[0, FAR], [69.16, FAR], [69.18, "hand"], [70.3, "hand"], [70.9, [89.45, 0.95, 0.908, 0, 0, 0]], [78, [89.45, 0.95, 0.908, 0, 0, 0]]], follow="mira", hand="R")
st.prop("seal", [0.03, 0.03, 0.1], [0.72, 0.56, 0.22], [[0, FAR], [71.18, FAR], [71.2, "hand"], [78, "hand"]], follow="mira", hand="R")
st.prop("wax", [0.035, 0.035, 0.004], [0.85, 0.45, 0.08], [[0, FAR], [72.1, FAR], [72.12, [89.45, 0.855, 0.912, 0, 0, 0]], [78, [89.45, 0.855, 0.912, 0, 0, 0]]], notag=True)
st.prop("top_hat", [0.26, 0.26, 0.2], [0.03, 0.03, 0.03], [[0, "hand"], [78, "hand"]], follow="smiley", hand="R", notag=True)
st.prop("carriage", [1.4, 2.3, 1.9], [0.05, 0.05, 0.06], [[0, [85.0, 8.0, 1.45, 0, 0, 0]], [63.9, [85.0, 8.0, 1.45, 0, 0, 0]], [66.8, [85.0, 0.0, 1.45, 0, 0, 0]], [78, [85.0, 0.0, 1.45, 0, 0, 0]]])
st.prop("carriage_door", [0.05, 0.7, 1.3], [0.98, 0.8, 0.08], [[0, [85.73, 8.0, 1.25, 0, 0, 0]], [63.9, [85.73, 8.0, 1.25, 0, 0, 0]], [66.8, [85.73, 0.0, 1.25, 0, 0, 0]], [67.0, [85.73, 0.0, 1.25, 0, 0, 0]], [67.6, [86.05, 0.55, 1.25, 0, 0, 80]], [78, [86.05, 0.55, 1.25, 0, 0, 80]]], notag=True)
st.prop("shop_sign_out", [0.05, 0.9, 0.35], [0.85, 0.7, 0.35], [[0, [73.6, 3.0, 1.35, 0, 0, 0]], [46.4, [73.6, 3.0, 1.35, 0, 0, 0]], [48.4, [73.6, -2.5, 1.35, 0, 0, 0]], [78, [73.6, -2.5, 1.35, 0, 0, 0]]], notag=True)
for i in range(5):
    x0 = BX0 + 1.3 * i
    for side, dx in (("f", -0.2), ("b", 0.2)):
        st.prop(f"board{i + 1}{side}", [0.03, 0.62, 1.1], [0.93, 0.82, 0.42], [[0, [x0 + dx, BY, 1.3, 0, 0, 0]], [12, [x0 + dx - BV, BY, 1.3, 0, 0, 0]]], notag=(not (i == 2 and side == "f")))
HOLO = [dict(id="ghost_jar", kind="pane", tex="jar", color="#ffb35c", at=[90.6, 1.15, 1.3], yaw=90, size=[0.24, 0.3], opacity=0.85,
             fade=[[55.6, 0], [56.8, 1]], spin=[[63.0, 0], [66.6, 35]], on=[54.78, 73.4])]
# VFX anchor MOCKS (tools/vfxcheck.py; story.md VFX PLAN): placement only, appended AFTER ghost_jar (cam26 aims at HOLO[0])
HOLO += [dict(id="v2_anchor", kind="pane", vfx="V2", color="#ffb35c", at=[90.5, 1.133, 1.2], size=[0.33, 0.25], face=180, opacity=0.25, on=[54.8, 66.6]),
         dict(id="v3_anchor", kind="pane", vfx="V3", color="#ff6a3c", at=[0.0, 7.25, 2.45], size=[1.4, 0.4], face=180, opacity=0.25, on=[73.4, 76.6])]

# ---------------------------------------------------------------- cameras (one id per shot; words = the brief's camera + move)
CAMS = st.cams; cam = st.cam
def head(a, t): return st.actors[a].head(t)
def hand(a, side, t): return st.actors[a].handpos(side, t)
# A street
cam("1", "A-C1", "looking NORTH and UP at the Emporium balcony from the street, starts 3.0 m high, 35 mm, crane down 1.5 m from the bills to the balcony; Smiley tips his hat above the bill wall",
    35, [0.15, -1.0, 3.0], [0.0, 4.45, 3.5], [0.15, -1.0, 1.5], off(head("smiley", 2.5), [0, 0, -0.3]))
cam("2", "A-C2", "looking WEST along the kerb over Theo's LEFT shoulder with the camera 2.3 m behind him, 1.0 m high, 35 mm, track 2 m WEST with him and the marching boards; Theo frame RIGHT with the pocket Ledger in his left hand, Mira at the lamp ahead, the boards beyond",
    35, [2.9, -4.15, 1.0], [-3.5, -2.75, 1.25], [0.9, -4.15, 1.0], [-5.5, -2.75, 1.25])
P3 = [-7.4, -3.45, 1.0]; E3 = [-5.6, -1.6, 1.02]
cam("3", "A-C3", "looking NORTH-EAST at the marching column from the kerb, 1.0 m high, 35 mm, 15° tilt up from the boots to the boards",
    35, P3, tilt_from(P3, E3, -15), None, E3)
cam("5", "A-C4", "looking NORTH behind Mira under the gas lamp, 1.6 m high, 50 mm, dolly in 0.5 m on her silhouette and the magnifier on the post bill",
    50, [-2.1, -4.42, 1.6], [-2.5, -3.1, 1.48], [-2.245, -3.94, 1.6], [-2.5, -3.1, 1.48])
C6 = [-2.5, -3.08]
cam("6", "A-C5", "looking NORTH through her magnifier at the post bill, 1.48 m high, 50 mm, 20° orbit at 0.3 m radius around the bill",
    50, orbit_p(C6, 0.3, -95, 1.48), [-2.5, -3.08, 1.49], orbit_p(C6, 0.3, -115, 1.48), [-2.5, -3.08, 1.49], orbit=dict(c=C6, r=0.3, a0=-95, a1=-115))
cam("7", "A-C6", "looking NORTH between them at chest height, 1.25 m high, 35 mm, push in 0.3 m on the pocket Ledger and her lowered magnifier",
    35, [-2.1, -4.45, 1.25], [-2.12, -3.8, 1.2], [-2.1, -4.15, 1.25], [-2.12, -3.8, 1.19])
# B rooms above the print shop
h8 = head("theo", 17.0); C8 = [h8[0], h8[1]]
cam("8", "B-C1", "looking EAST at Theo leaning to the Ledger cabinet glass, three-quarter front, 1.6 m high, 85 mm, 15° orbit at 1 m radius around him",
    85, orbit_p(C8, 1.0, 168, 1.6), off(h8, [0, 0, -0.03]), orbit_p(C8, 1.0, 183, 1.6), off(h8, [0, 0, -0.03]), orbit=dict(c=C8, r=1.0, a0=168, a1=183))
P10 = [38.3, 1.3, 1.2]; E10 = [40.95, 1.45, 0.86]
cam("10", "B-C2", "looking EAST from the side of the cabinet, 1.2 m high, 50 mm, 20° tilt down from the glass face to his hands on the crank",
    50, P10, tilt_from(P10, E10, 20), None, E10)
C12 = [37.8, 0.0]
cam("12", "B-C3", "looking WEST low behind Mira's shoulder at the print-shop window, 1.0 m high, 35 mm, 20° orbit at 1.5 m radius around her",
    35, orbit_p(C12, 1.5, -12, 1.0), [37.0, 0.05, 1.45], orbit_p(C12, 1.5, 8, 1.0), [37.0, -0.05, 1.45], orbit=dict(c=C12, r=1.5, a0=-12, a1=8))
cam("13", "B-C4", "top-down over the handbill on the floor by the window, 0.8 m high, 50 mm, push in 0.3 m on the magnifier",
    50, [38.6, -0.52, 0.8], [38.6, -0.5, 0.0], [38.6, -0.52, 0.5], [38.6, -0.5, 0.0])
cam("15", "B-C5", "looking WEST low from the EAST doorway, 0.8 m high, 35 mm, track 0.6 m SOUTH with her as she comes to the door; Theo snatches his bag frame RIGHT",
    35, [42.6, 1.0, 0.8], [39.0, 0.55, 1.2], [42.6, 0.4, 0.8], [39.6, 0.5, 1.2])
# D the stair
cam("16", "D-C1", "looking EAST and DOWN the stair over Theo's LEFT shoulder, 2.4 m high, 50 mm, track 0.4 m down the stairs with him",
    50, [58.3, 0.5, 2.4], [60.25, 0.1, 0.75], [58.65, 0.5, 2.2], [60.9, 0.1, 0.55])
E17 = off(hand("theo", "L", 37.5), [0, 0, 0.02]); P17 = off(E17, [0.15, 0.38, 0.55])
cam("17", "D-C2", "looking SOUTH and DOWN over his palm from his left side, the lens 0.7 m out from the palm, 50 mm, 15° tilt down onto the new row",
    50, P17, tilt_from(P17, E17, 15), None, E17)
# E the cab
cam("19", "E-C1", "looking WEST across the cab at Mira against the fogged window, knee height 0.6 m high, 35 mm, track 0.2 m with the cab's drift",
    35, [75.52, 0.05, 0.6], [74.7, -0.3, 1.12], [75.52, 0.25, 0.6], [74.7, -0.25, 1.12])
cam("20", "E-C2", "looking WEST behind Mira's right shoulder at the fogged window, 1.35 m high, 50 mm, push in 0.3 m on the cleared glass",
    50, [75.4, 0.35, 1.35], [74.4, -0.05, 1.22], [75.12, 0.24, 1.35], [74.4, -0.05, 1.22])
P21 = [75.45, 0.88, 1.6]; E21 = [75.22, -0.08, 0.72]
cam("21", "E-C3", "looking SOUTH and DOWN over the open bag on Theo's knee, 1.6 m high, 50 mm, 15° tilt down into the bag",
    50, P21, tilt_from(P21, E21, 15), None, E21)
cam("22", "E-C4", "looking SOUTH and DOWN at the pocket Ledger in the bag, the lens 0.3 m out, 60 mm macro, locked: rack focus from the crank to the ESTIMATE stamp",
    60, [75.22, 0.12, 0.96], [75.22, -0.08, 0.74])
# F/G Nell's back room
cam("24", "F-C1", "looking NORTH from the SOUTH doorway at the bench, starts 1.4 m high, 35 mm, crane up 0.4 m as the dust sheet lifts",
    35, [90.1, -1.85, 1.4], [90.4, 0.95, 1.15], [90.1, -1.85, 1.8], [90.4, 0.95, 1.15])
h26 = head("mira", 61.5); C26 = [h26[0], h26[1]]; A26 = [-118, -108]; W26 = 0.0
def cam26(a0, w):
    jar = HOLO[0]["at"]; aim = [round(h26[i] + w * (jar[i] - h26[i]), 3) for i in range(3)]
    return ("26", "F-C2", "looking NORTH-NORTH-EAST at Mira by the candle glass, three-quarter front, 1.52 m high, 85 mm, 10° orbit at 1 m radius around her; the ghost jar beside her face, frame RIGHT",
            85, orbit_p(C26, 1.0, a0, 1.52), aim, orbit_p(C26, 1.0, a0 + 10, 1.52), aim, dict(orbit=dict(c=C26, r=1.0, a0=a0, a1=a0 + 10)))
CAMS.append(cam26(A26[0], W26))
cam("27", "F-C3", "looking NORTH-WEST from beside the rig, 1.25 m high, 50 mm, track 0.4 m past the ghost glass; the turning jar, Theo's silhouette beyond",
    50, [91.62, 0.22, 1.25], [90.5, 1.2, 1.3], [91.34, -0.06, 1.25], [90.3, 1.25, 1.3])
cam("28", "G-C1", "looking WEST through the back-room window at Smiley's carriage, 1.6 m high, 50 mm, handheld with 0.3 m sway (the one handheld)",
    50, [88.4, 0.2, 1.6], [86.0, 0.05, 1.95], shake=0.1)
cam("29", "G-C2", "looking NORTH across the bench at Mira, 1.45 m high, 85 mm, dolly in 0.4 m as she lays the contract",
    85, [89.5, -0.72, 1.45], [89.5, 1.4, 1.38], [89.5, -0.32, 1.45], [89.5, 1.2, 1.11])
P30 = [89.45, 0.82, 1.3]; E30 = [89.45, 0.84, 0.908]
cam("30", "G-C3", "top-down over the bench at the signature and the seal, 1.3 m high, 60 mm macro, 30° tilt down from the signature to the seal",
    60, P30, tilt_from(P30, E30, 26), None, E30)
# H the Emporium window, from the street
cam("31", "H-C1", "looking NORTH into the Emporium window from the street, 1.8 m high, 50 mm, pull back 1 m from the flickering sign; Smiley small behind his glass",
    50, [0.0, 2.95, 1.8], [0.0, 5.7, 1.52], [0.0, 1.95, 1.8], [0.0, 5.7, 1.52])

SEE = {
 "1": "bills_N_hi^0 smiley.head^1 balcony^1",
 "2": "theo.head@R pocket_ledger mira.head BOARDS",
 "3": "BOARDS",
 "5": "mira.head^0@L bill_post magnifier",
 "6": "bill_post magnifier",
 "7": "pocket_ledger magnifier",
 "8": "theo.face",
 "10": "ledger_face^0 theo.handR^1 ledger_crank^1",
 "12": "mira.head window_B",
 "13": "handbill magnifier",
 "15": "mira.head theo.head@R",
 "16": "pocket_ledger doctor_bag",
 "17": "pocket_ledger theo.handR",
 "19": "mira.head window_E strap",
 "20": "window_E mira.handL",
 "21": "doctor_bag^1 pocket_ledger^1 theo.handR^1",
 "22": "pocket_ledger",
 "24": "rig_glass mira.head dust_sheet^0 ghost_jar^1 nell.head^1",
 "26": "mira.face ghost_jar@R",
 "27": "ghost_jar theo.head candle",
 "28": "smiley.head^1 carriage^0 window_F",
 "29": "mira.face contract^1",
 "30": "contract seal^1",
 "31": "smiley.head sign_30off poster^1",
}
AVOID = {"8": "-smiley", "26": "-nell", "29": "-theo -nell"}
AT = [
 "AT handbill | 27.8 30.0 | x 38.5 38.7 | y -0.6 -0.4 | z 0 0.02",
 "AT contract | 71.0 78 | x 89.3 89.6 | y 0.8 1.1 | z 0.9 0.92",
 "AT pocket_ledger | 48.7 54.7 | x 75.1 75.4 | y -0.2 0.05 | z 0.6 0.85",
 "AT ghost_jar | 55 73 | x 90.5 90.7 | y 1.05 1.25 | z 1.2 1.4",
 "NEAR magnifier mira.handR 0.02 | 0 69",
 "NEAR pocket_ledger theo.handL 0.02 | 0 48.5",
]
ARC = ["ARC smiley | shots 1-1 | 1.4 3.1 | up", "ARC smiley | shots 31-31 | 1.7 1.9 | any", "ARC mira | shots 26-29 | 1.4 1.6 | any"]

st.holo[:] = HOLO
st.see, st.avoid, st.at_rules, st.arc = SEE, AVOID, AT, ARC
BOARDS = [f"board{i + 1}{s}" for i in range(5) for s in "fb"]
SEE_AUTO = {k: v for k, v in SEE.items() if "BOARDS" in v}
for k in SEE_AUTO: SEE[k] = SEE_AUTO[k].replace("BOARDS", "").strip()
st.write(BLK)
for n in SEE_AUTO: st.see_best(n, SEE[n], BOARDS)
# shot 26: the orbit start bearing and the aim blend that put her face left of centre and the ghost jar frame RIGHT, both seen
_, _, cfg2x = None, None, None
cfg2, S2, bsh = st.measure(); best = None
for a0 in range(-150, -70, 2):
    for w in (0.0, 0.1, 0.2, 0.3, 0.4):
        CAMS[:] = [c for c in CAMS if c[0] != "26"] + [cam26(a0, w)]
        cf, _, _ = st.build(); c = cf["shots"]["26"]; o = c["orbit"]; ok = True; score = 0
        for a, tt in ((o["a0"], 60.45), (o["a1"], 62.95)):
            cm = BC.Cam(orbit_p(o["c"], o["r"], a, c["p0"][2]), c["t0"], c["lens"])
            J = BC.look(cf, S2, cm, "ghost_jar", tt); Hh = BC.look(cf, S2, cm, "mira.head", tt)
            fa = BC.face_angle(cf, "mira", tt, cm.p, "mira")
            if not (J and J["ok"] and Hh and Hh["ok"] and J["x"] > 55 and fa <= 70): ok = False; break
            score += abs(J["x"] - 78) + abs(Hh["x"] - 40)
        if ok and (best is None or score < best[0]): best = (score, a0, w)
if best: print(f"shot 26: orbit a0 {best[1]} aim blend {best[2]}"); CAMS[:] = [c for c in CAMS if c[0] != "26"] + [cam26(best[1], best[2])]
else: print("shot 26: no orbit puts the jar beside her face; kept the default")
cfg = st.write(BLK)
print(f"wrote animatic.json ({len(cfg['actors'])} actors, {len(cfg['props'])} props, {len(cfg['shots'])} shots)")
