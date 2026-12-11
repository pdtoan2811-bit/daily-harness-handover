#!/usr/bin/env python3
"""Camera-grammar gallery, worked example: a 45 s ONE-SHOT (oner) duel in london_street, built in kit3d (0 credits).
Regenerate (build + 29 frames + path map + index.json 'oner' entries):  python3 -I kit3d/examples/camgrammar/oner_gallery.py
Scene only:  python3 -I kit3d/build.py kit3d/examples/camgrammar/oner.py --project projects/2026-12-11-camgrammar-oner

The engine animates ONE camera p0 -> p1 per shot (smoothstep), so the oner = 11 chained shots in 9 story segments: every shot STARTS at
the exact position + aim the previous one ENDED on (C[k] / A[k] below are shared), only the lens may step at a boundary ('join').
Theo = the hero (walks in, wins), Mira = the rival (waits at the Emporium front, falls). M = the centre of the standoff.
Writes brief.md (11 shot rows), assets/blockout/animatic.json and assets/blockout/oner.json (segments, joins, frame times, tracks
for the path map). Metres, x = EAST, y = NORTH, z = UP."""
import os, sys, json, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
from kit3d import Stage, cams
from kit3d.stage import orbit_p, BC
PROJ = sys.argv[1] if len(sys.argv) > 1 else "."
st = Stage(PROJ, note="camera-grammar ONER (kit3d/examples/camgrammar/oner.py): one 45 s continuous camera path, 11 chained shots")
street = st.scene("london_street")
R = lambda v: [round(x, 3) for x in v]

# ---------------- set: the 'fence' (a lamp row the camera starts behind), the puddle at the centre of the standoff
FENCE_Y, FENCE_X = -2.6, [-15.0, -12.75, -10.5, -8.25, -6.0]
st.cyl("fence", [FENCE_X[0], FENCE_Y, 1.75], 0.07, 3.5, "steel", rep=(len(FENCE_X), 2.25, 0, 0))
st.ball("fence_head", [FENCE_X[0], FENCE_Y, 3.6], 0.16, "lamp", rep=(len(FENCE_X), 2.25, 0, 0))
M = (-1.0, 0.0)                                   # standoff centre
st.box("puddle", [M[0], M[1], 0.006], [1.3, 0.9, 0.012], "glass")
HALF = 1.5                                        # each man stands 1.5 m from M (3 m apart)

# ---------------- the camera chain: C[k] = position at boundary k, A[k] = aim at boundary k (shared by the shot that ends and the one that starts)
ORB_R, ORB_Z, REL = 4.2, 1.5, 195                 # orbit radius / height; camera bearing RELATIVE to the hero->rival axis (15 deg behind the hero's right)
C, A = {}, {}
C[0], A[0] = [-9.6, -4.0, 1.6], [-15.5, 0.0, 1.25]            # behind the fence, looking WEST-NORTH-WEST at the hero far left
C[6], A[6] = [-9.0, -2.3, 1.55], None                         # A[6] = the hero's head at 6 s (set after the rig)
C[15] = orbit_p(M, ORB_R, REL, ORB_Z)                          # orbit start (bearing 195 round M: axis is W->E)
C[22] = orbit_p(M, ORB_R, REL + 90, ORB_Z)                     # orbit end (bearing 285: the men have circled 90 deg too)
A[15], A[22] = [M[0] - 0.6, M[1], 1.35], [M[0], M[1] + 0.6, 1.35]
u15 = [(M[0] - C[15][0]) / ORB_R, (M[1] - C[15][1]) / ORB_R]
C[12], A[12] = R([C[15][0] - 1.3 * u15[0], C[15][1] - 1.3 * u15[1], 1.05]), A[15]   # 1.3 m push straight down the orbit's start line
C[30], A[30] = [2.4, -0.6, 1.45], [M[0], M[1] - 0.15, 1.45]                         # east of the N-S axis, square to the clash
C[36], A[36] = [4.3, 2.3, 1.3], [-0.9, 2.1, 1.1]
C[41] = None                                                                          # low, just past the fallen man's shoulder (set from HF / RF below)
C[44], A[44] = [2.2, 4.0, 3.6], [-0.45, 1.85, 0.5]                                # high behind the fallen man, the hero facing us                             # high and wide on the result

# ---------------- the cast
T = st.cast("theo", stride=True); Mi = st.cast("mira", stride=True)
B = st.cast("sandwich_man", name="bearer")        # the lantern bearer: crosses 1 m in front of the lens at 8.0 s (segment 2)
N = st.cast("nell", name="crosser", stride=True)  # a dark figure: crosses 1 m in front of the lens at 15.0 s (JOIN A)
def ring(b, r=HALF): return [round(M[0] + r * math.cos(math.radians(b)), 3), round(M[1] + r * math.sin(math.radians(b)), 3)]
H0, R0 = ring(180), ring(0)                       # standoff marks: hero WEST of M, rival EAST
HF, RF = [M[0], 1.25], [0.3, 2.6]                # result: hero standing, rival fallen on the north pavement
# hero: one long eased walk EAST (0 -> 11.5 s), the circle (15 -> 22), steps in to the clash, drives the rival NORTH, stands over him
T.at(0, -15.5, 0, 0, 0).at(11.5, *H0, 0, 0).at(15, *H0, 0, 0)
for k, b in ((18.5, 225), (22, 270)): T.at(k, *ring(b), 0, b - 180)
T.at(27.6, *ring(270), 0, 90).at(29.7, M[0], -0.55, 0, 90).at(33.5, M[0], 1.0, 0, 90).at(35.6, *HF, 0, 85).at(45, *HF, 0, 85)
# rival: waits at the Emporium front facing SOUTH, walks to his mark (8 -> 11), turns WEST, circles, charges SOUTH, is driven back, falls
Mi.at(0, -0.5, 3.2, 0, 270).at(7.6, -0.5, 3.2, 0, 270).at(8.0, -0.5, 3.2, 0, 287).at(11.0, *R0, 0, 287).at(11.6, *R0, 0, 180).at(15, *R0, 0, 180)
for k, b in ((18.5, 45), (22, 90)): Mi.at(k, *ring(b), 0, b + 180)
Mi.at(27.0, *ring(90), 0, 270).at(29.7, M[0], 0.25, 0, 270).at(33.5, -0.6, 1.5, 0, 260).at(34.8, 0.0, 2.2, 0, 240).at(35.8, *RF, -0.55, 226).at(45, *RF, -0.55, 226)
# hands: on the hilt until the draw; rival raises at 26.8 (the turn), strikes at 29.7; hero guards at 28.6, points down at the end
HIP_T, HIP_M = ("rel", 0.30, 0.10, 1.02), ("rel", 0.28, 0.10, 0.95)
GUARD, RAISED, POINT = ("rel", 0.35, -0.05, 1.2), ("rel", 0.35, -0.05, 1.6), ("rel", 0.38, -0.05, 1.0)
T.hand(0, "R", HIP_T).hand(27.6, "R", HIP_T).hand(28.6, "R", GUARD).hand(35.6, "R", GUARD).hand(37.0, "R", POINT)
Mi.hand(0, "R", HIP_M).hand(26.0, "R", HIP_M).hand(26.8, "R", RAISED).hand(29.0, "R", RAISED).hand(29.7, "R", GUARD).hand(35.0, "R", GUARD).hand(35.8, "R", ("rest",))
# extras: a key pair per crossing, parked under the road (z -5) when not crossing (teleports happen out of frame)
def cross(a, P, t0, t1, d, yaw):
    """walk straight through point P at the middle time, d m each side, along the unit vector (dx, dy) = yaw; hidden before t0-0.1 and after t1+0.1."""
    dx, dy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); s = [P[0] - dx * d, P[1] - dy * d]; e = [P[0] + dx * d, P[1] + dy * d]
    a.at(0, *s, -5, yaw).at(t0 - 0.12, *s, -5, yaw).at(t0 - 0.1, *s, 0, yaw).at(t1, *e, 0, yaw).at(t1 + 0.1, *e, 0, yaw).at(t1 + 0.12, *e, -5, yaw).at(45, *e, -5, yaw)
    return s, e
BEAR_T = (5.5, 10.5); JOIN_A_T = (12.8, 17.2)
B.hand(0, "R", ("rel", 0.32, -0.12, 0.95))

# ---------------- shots: one string per engine shot (evaluated below; index.json quotes it). {A6} etc. are filled after the rig exists.
SEG = []
def seg(n, a, b, name, size, angle, lens, move, notice, shots, join=None):
    SEG.append(dict(seg=n, t_start=a, t_end=b, name=name, size=size, angle=angle, lens_mm=lens, move=move, what_to_notice=notice, shots=shots, join=join))
def build_calls():
    c, a = {k: R(v) for k, v in C.items()}, {k: R(v) for k, v in A.items()}
    D = lambda i, j: f"{math.dist(C[i], C[j]):.1f}"; Z = lambda i, j: f"{abs(C[j][2] - C[i][2]):.1f}"
    seg(1, 0, 6, "behind the fence, the lone samurai", "WS", "eye level", 35, f"slow creep forward {D(0, 6)} m through the fence line, panning with him",
        "the lamp posts frame him like a fence; the camera creeps forward and pans as he walks left to right across the view toward the gate (the Emporium front)",
        [(1, 0, 6, f'cams.dolly_track(st, 1, "ONER-C1", "@creeps toward the fence, the man walking", {c[0]}, {c[6]}, {a[0]}, {a[6]}, lens=35)', "theo.head")])
    seg(2, 6, 12, "lateral track, the lantern crosses, rival revealed", "WS -> full figure", "slightly low", 35, f"lateral track {D(6, 12)} m EAST, dropping {Z(6, 12)} m, pan right",
        "the lantern bearer wipes through the lens at 8 s; the pan right finds the rival walking out from the Emporium front to his mark; the hero stops (11.5 s)",
        [(2, 6, 12, f'cams.dolly_track(st, 2, "ONER-C2", "@tracks beside the man, the rival revealed", {c[6]}, {c[12]}, {a[6]}, {a[12]}, lens=35)', "theo.head mira.head^1")],
        join="lens 35 mm at both ends (no step)")
    seg(3, 12, 15, "push through to the two-shot", "MS two-shot", "eye level", 50, f"push in {D(12, 15)} m, rising {Z(12, 15)} m to eye level",
        "lens steps 35 -> 50 at 12 s (a lens join); both men in frame, the hero big and near, the rival small and far: a down-the-line standoff",
        [(3, 12, 15, f'cams.dolly_track(st, 3, "ONER-C3", "@pushes in between the two men", {c[12]}, {c[15]}, {a[12]}, {a[15]}, lens=50)', "theo.head^0 mira.head^0")],
        join="12 s: lens step 35 -> 50 mm")
    seg(4, 15, 22, "the circling standoff (orbit)", "MS two-shot", "eye level", 50, f"90 deg orbit at {ORB_R} m round M; the men circle 90 deg with it",
        "JOIN A at 15 s: a dark figure crosses 1 m in front of the lens. Then the camera and the men circle together, so the camera stays 15 deg behind the hero's "
        "right shoulder (hero screen-left, rival screen-right, same side of the axis all the way) while the street wheels behind them",
        [(4, 15, 22, f'cams.orbit(st, 4, "ONER-C4", "@circles with the standoff", center={list(M)}, r={ORB_R}, a0={REL}, a1={REL + 90}, z={ORB_Z}, aim={a[15]}, aim1={a[22]}, lens=50)',
          "theo.head^1 mira.head^1")], join="JOIN A (15 s): dark crossing hides the push -> orbit change")
    seg(5, 22, 27, "the turn: close on the rival", "full figure -> CU", "slightly low", 85, f"push in {D(22, 25)} m past the hero's shoulder, dropping {Z(22, 25)} m; hold 2 s",
        "lens steps 50 -> 85 at 22 s; the push goes past the hero's right shoulder and lands on the rival alone; the hold is the turn: his hand leaves the hilt and rises (26-26.8 s)",
        [(5, 22, 25, f'cams.dolly_track(st, 5, "ONER-C5", "@pushes in on the rival", {c[22]}, {c[25]}, {a[22]}, {a[25]}, lens=85)', "mira.head"),
         (6, 25, 27, f'st.cam(6, "ONER-C6", "@holds on the rival", 85, {c[25]}, {a[25]})', "mira.head")], join="22 s: lens step 50 -> 85 mm")
    seg(6, 27, 30, "follow the sword: the charge", "MS -> MWS", "eye level", 50, f"dolly back EAST {D(25, 30)} m, rising {Z(25, 30)} m, panning onto the clash point",
        "lens steps 85 -> 50 at 27 s (a lens join at the end of a hold: the most visible step of the film); the camera backs out of the rival's path and follows "
        "the raised sword down to the clash at the puddle",
        [(7, 27, 30, f'cams.dolly_track(st, 7, "ONER-C7", "@follows the raised sword", {c[25]}, {c[30]}, {a[25]}, {a[30]}, lens=50)', "mira.head^0 theo.head^1 mira.head^1")],
        join="27 s: lens step 85 -> 50 mm")
    seg(7, 30, 36, "the clash across the yard", "MWS", "eye level", 35, f"fast lateral track {D(30, 36)} m NORTH-NORTH-EAST holding the axis",
        "JOIN B at 30 s (lens 50 -> 35 on the hit). The camera stays EAST of the fight line (hero screen-left, rival screen-right) while the hero drives the rival "
        "back NORTH across the street; the rival drops to his knees at 35.8 s",
        [(8, 30, 36, f'cams.dolly_track(st, 8, "ONER-C8", "@tracks the fight across the street", {c[30]}, {c[36]}, {a[30]}, {a[36]}, lens=35)', "theo.head mira.head")],
        join="JOIN B (30 s): lens step 50 -> 35 mm hidden in the clash")
    seg(8, 36, 41, "handoff: past the fallen man to the hero", "MWS -> MS", "low", 50, f"push in {D(36, 41)} m and down {Z(36, 41)} m, past the fallen man's shoulder",
        "lens steps 35 -> 50 at 36 s; the kneeling rival starts frame right; the lens drops to knee height and slides in past his shoulder (it ends as a dark foreground shape, bottom left) onto the hero looking down at him",
        [(9, 36, 41, f'cams.dolly_track(st, 9, "ONER-C9", "@pushes past the fallen man onto the hero", {c[36]}, {c[41]}, {a[36]}, {a[41]}, lens=50)', "theo.head mira.head^0")],
        join="36 s: lens step 35 -> 50 mm")
    seg(9, 41, 45, "the result, from above", "MS -> WS", "low -> high", 35, f"pull back {D(41, 44)} m while craning up {Z(41, 44)} m (3 s), then hold 1 s",
        "lens steps 50 -> 35 at 41 s; the lens backs away over the fallen man's back and rises: high and wide, the hero standing and facing us, the rival on his knees, his sword on the cobbles between them",
        [(10, 41, 44, f'cams.dolly_track(st, 10, "ONER-C10", "@pulls back and rises over the result", {c[41]}, {c[44]}, {a[41]}, {a[44]}, lens=35)', "theo.head mira.head^1"),
         (11, 44, 45, f'st.cam(11, "ONER-C11", "@holds on the result", 35, {c[44]}, {a[44]})', "theo.head mira.head")], join="41 s: lens step 50 -> 35 mm")

# ---------------- rig-dependent numbers: aims on heads, crossing points 1 m in front of the lens
A[6] = T.head(6.0)
A[25] = A[41] = None
rh = Mi.head(25.0); A[25] = [rh[0], rh[1], round(rh[2] - 0.05, 3)]
d22 = [rh[0] - C[22][0], rh[1] - C[22][1]]; L22 = math.hypot(*d22); push = L22 - 2.1
C[25] = R([C[22][0] + d22[0] / L22 * push, C[22][1] + d22[1] / L22 * push, 1.2])
hh = T.head(41.0); A[41] = [hh[0], hh[1], round(hh[2] - 0.1, 3)]
_u = [RF[0] - HF[0], RF[1] - HF[1]]; _L = math.hypot(*_u); _u = [_u[0] / _L, _u[1] / _L]   # hero -> rival; camera 2.35 m out on that line, 0.35 m to its left
C[41] = R([HF[0] + _u[0] * 2.35 - _u[1] * 0.35, HF[1] + _u[1] * 2.35 + _u[0] * 0.35, 0.8])
def cam_at(c0, c1, a0, a1, a, b, t):
    u = BC.ease((t - a) / (b - a)); return BC.lerp(c0, c1, u), BC.lerp(a0, a1, u)
def front(p, aim, d=1.0):
    f = [aim[0] - p[0], aim[1] - p[1]]; L = math.hypot(*f); return [p[0] + f[0] / L * d, p[1] + f[1] / L * d], math.degrees(math.atan2(f[1], f[0]))
p8, a8 = cam_at(C[6], C[12], A[6], A[12], 6, 12, 8.0); P8, h8 = front(p8, a8)
BEAR = cross(B, P8, *BEAR_T, 3.4, h8 + 90)                   # bearer walks right-to-left across the lens (WEST-ish)
P15, h15 = front(C[15], A[15]); JA = cross(N, P15, *JOIN_A_T, 3.5, h15 + 90)
lant = []                                                     # the lantern: follows the bearer's right hand (under the road with him when parked)
for i in range(0, 451):
    hp = B.handpos("R", i / 10); lant.append([round(i / 10, 2), [hp[0], hp[1], round(hp[2] - 0.12, 3), 0, 0, 0]])
st.prop("lantern", [0.2, 0.2, 0.26], [1.0, 0.72, 0.3], lant)
build_calls()

# ---------------- swords: sampled from the owner's body every 0.25 s (props ease between keys, so a dense key list follows the walk)
def sword(actor, t, state):
    b = actor.body(t); x, y, z = BC.sample(sorted(actor.keys), t)[:3]; f = b["fwd"]; l = b["left"]; yaw = math.degrees(math.atan2(f[1], f[0]))
    if state == "hip": return [round(x - f[0] * 0.15 + l[0] * 0.12, 3), round(y - f[1] * 0.15 + l[1] * 0.12, 3), round(z + 0.92, 3), 0, 12, round(yaw, 1)]
    if state == "dropped": return [-0.4, 1.95, 0.02, 0, 0, 160]
    hp = actor.handpos("R", t); tip = {"guard": -10, "raised": -45, "point": 25}[state]; k = 0.42
    return [round(hp[0] + f[0] * k * math.cos(math.radians(tip)), 3), round(hp[1] + f[1] * k * math.cos(math.radians(tip)), 3),
            round(hp[2] - k * math.sin(math.radians(tip)), 3), 0, tip, round(yaw, 1)]
def t_state(t): return "hip" if t < 28.2 else "guard" if t < 36.6 else "point"
def m_state(t): return "hip" if t < 26.4 else "raised" if t < 29.3 else "guard" if t < 35.4 else "dropped"
st.prop("katana_t", [0.95, 0.035, 0.035], [0.12, 0.1, 0.09], [[i / 4, sword(T, i / 4, t_state(i / 4))] for i in range(181)])
st.prop("katana_m", [0.92, 0.035, 0.035], [0.75, 0.72, 0.68], [[i / 4, sword(Mi, i / 4, m_state(i / 4))] for i in range(181)])

# ---------------- evaluate the camera calls; SEE lines; brief.md; oner.json
for s in SEG:
    s["stage_call"] = "; ".join(call for *_, call, _ in s["shots"])
    for n, a, b, call, see in s["shots"]:
        eval(call, {"st": st, "cams": cams}); st.see_(n, see)
rows = ["# Camera-grammar ONER (kit3d) - one 45 s continuous camera path in 11 chained shots / 9 segments; throwaway, not on the post bench", "",
        "| # | Time | Grp | Picture | Take / VO | Camera | Move |", "|---|------|-----|---------|-----------|--------|------|"]
for s in SEG:
    for n, a, b, call, see in s["shots"]:
        hold = call.startswith("st.cam(") and call.count("[") == 2
        rows.append(f'| {n} | {a:.1f}-{b:.1f} | ONER | Oner {s["seg"]:02d}: {s["name"]} | VO oner: "segment {s["seg"]}" | oner segment {s["seg"]}, {s["lens_mm"]} mm | {"locked (hold)" if hold else s["move"]} |')
open(os.path.join(st.P, "brief.md"), "w", encoding="utf-8").write("\n".join(rows) + "\n")
st.people({"theo": ("the hero: walks EAST into the street, circles, drives the rival back and stands over him, sword pointed down", "RIGHT-handed"),
           "mira": ("the rival: waits at the Emporium front, circles, charges with the sword raised, is driven back and falls to her knees", "RIGHT-handed"),
           "bearer": ("an extra with a lantern, crosses the lens once at 8 s", "RIGHT-handed"),
           "crosser": ("a dark extra, crosses the lens once at 15 s (JOIN A)", "RIGHT-handed")})
cfg = st.write()
# frames: 3 per moving shot (start / middle / end), 1 per hold; 0.05 s inside each boundary like gallery.py
frames = []
for s in SEG:
    for n, a, b, call, see in s["shots"]:
        hold = call.startswith("st.cam(") and call.count("[") == 2
        for ph, t in ((("hold", (a + b) / 2),) if hold else (("start", a + 0.05), ("middle", (a + b) / 2), ("end", b - 0.05))):
            frames.append(dict(seg=s["seg"], shot=n, phase=ph, t=round(t, 2)))
frames.insert([i for i, f in enumerate(frames) if f["t"] == 9.0][0], dict(seg=2, shot=2, phase="lantern crossing", t=8.0))   # the one lens crossing worth a frame
def track(actor, ts): return [[round(t, 2)] + [round(v, 3) for v in BC.sample(sorted(actor.keys), t)[:3]] for t in ts]
TS = [i / 4 for i in range(181)]
json.dump(dict(segments=[{k: v for k, v in s.items() if k != "shots"} | dict(shots=[[n, a, b] for n, a, b, *_ in s["shots"]]) for s in SEG],
               frames=frames, M=list(M), fence=dict(y=FENCE_Y, x=FENCE_X), joins=[dict(t=15.0, name="JOIN A", how="dark crossing 1 m in front of the lens"),
                                                                                  dict(t=30.0, name="JOIN B", how="lens step 50 -> 35 mm on the clash")],
               lens_steps=[12.0, 22.0, 27.0, 30.0, 36.0, 41.0], crossings=dict(lantern=dict(t=8.0, at=R(P8 + [0])), crosser=dict(t=15.0, at=R(P15 + [0]))),
               tracks=dict(hero=track(T, TS), rival=track(Mi, TS)), sword_drop=[-0.4, 1.95]),
          open(os.path.join(st.HERE, "oner.json"), "w"), indent=1)
print(f"wrote animatic.json ({len(cfg['actors'])} actors, {len(cfg['props'])} props, {len(cfg['shots'])} shots, {len(SEG)} segments, {len(frames)} frames)")
