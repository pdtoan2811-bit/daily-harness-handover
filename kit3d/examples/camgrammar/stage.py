#!/usr/bin/env python3
"""Camera-grammar gallery: one kit3d film whose every shot illustrates one entry of research/CAMERA-GRAMMAR.md (sections 1-5).
Regenerate everything (brief, build, PNGs, index.json):  python3 -I kit3d/examples/camgrammar/gallery.py
Scene only:  python3 -I kit3d/build.py kit3d/examples/camgrammar/stage.py --project projects/2026-12-11-camgrammar-gallery
Each example = one 2 s shot. Its camera line is a STRING (cams.<preset>(...) or st.cam(...)) evaluated here, so index.json quotes the exact
call that made the picture. Theo stands still at (-2, 0) facing WEST the whole film; Mira is parked inside the Emporium unless an example
needs a second figure. Writes brief.md (the shot table) and assets/blockout/gallery.json (example metadata) next to animatic.json."""
import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
from kit3d import Stage, cams
PROJ = sys.argv[1] if len(sys.argv) > 1 else "."
st = Stage(PROJ, note="camera-grammar gallery (kit3d/examples/camgrammar): one shot per dictionary entry")
street = st.scene("london_street")
DUR = 2.0
# lens-test backdrop: a row of lamp posts down the street behind Theo (so compression has something to compress)
st.cyl("lamprow", [2.0, -0.8, 1.75], 0.07, 3.5, "steel", rep=(5, 3.0, 0, 0))
st.ball("lamprow_head", [2.0, -0.8, 3.6], 0.16, "lamp", rep=(5, 3.0, 0, 0))
st.box("puddle", [-2.05, 0.0, 0.006], [0.9, 0.7, 0.012], "glass")          # "feet in wet ground" (section 5, duel)

T_POS = (-2.0, 0.0)                     # Theo, facing WEST (yaw 180; yaw 0 = EAST)
PARK = (0.0, 8.0, 0.0, 270)             # Mira offstage, inside the Emporium
EX = []                                  # one dict per example, in shot order
def ex(stem, group, name, call, see, mpos=PARK, kind="still", size="", angle="", lens_mm=None, move="locked", section="", notice="", tpose=None, msword="hip"):
    EX.append(dict(stem=stem, group=group, name=name, call=call, see=see, mpos=mpos, kind=kind, size=size, angle=angle, lens_mm=lens_mm, move=move,
                   section=section, notice=notice, tpose=tpose, msword=msword))

# ---------------- a) SHOT SIZES: Theo alone, camera due WEST of him, looking EAST
ex("size-ews", "size", "EWS (extreme wide)", 'st.cam({n}, "EWS-C{n}", "@extreme wide, the man tiny in the street", 24, [-15.4, -2.0, 3.0], [-2.0, 0.0, 1.0])',
   "theo.head", size="EWS", angle="slightly high", lens_mm=24, section="1. Shot sizes / EWS", notice="the figure is a speck; the street does the talking (isolation, awe)")
ex("size-ws", "size", "WS (wide / full figure)", 'st.cam({n}, "WS-C{n}", "@wide, full figure head to toe", 35, [-4.6, 0.0, 1.0], [-2.0, 0.0, 0.9])',
   "theo.head theo.torso", size="WS", angle="eye level (chest)", lens_mm=35, section="1. Shot sizes / WS", notice="whole body plus ground and street: how the person fits the place")
ex("size-ms", "size", "MS (medium, waist up)", 'st.cam({n}, "MS-C{n}", "@medium, waist up", 85, [-5.242, -1.18, 1.45], [-2.0, 0.0, 1.36])',
   "theo.torso", size="MS", angle="eye level", lens_mm=85, section="1. Shot sizes / MS", notice="cut at the belt; hands and hilt still in frame, street still readable behind")
ex("size-mcu", "size", "MCU (medium close-up, chest up)", 'st.cam({n}, "MCU-C{n}", "@medium close-up, chest up", 85, [-4.0, 0.0, 1.6], [-2.0, 0.0, 1.5])',
   "theo.face", size="MCU", angle="eye level", lens_mm=85, section="1. Shot sizes / MCU", notice="cut at the chest; the face leads but shoulders keep some distance")
ex("size-cu", "size", "CU (close-up, face)", 'st.cam({n}, "CU-C{n}", "@close-up, the face", 85, [-3.3, 0.0, 1.66], [-2.0, 0.0, 1.6])',
   "theo.face", size="CU", angle="eye level", lens_mm=85, section="1. Shot sizes / CU", notice="head fills the frame, shoulders just in: emotion and reaction")
# the ECU / insert call is written after the rig exists (it needs the hand's world point): see HAND_T below

# ---------------- b) ANGLES: Mira faces Theo from the WEST; cameras swing to his 3/4 front-left (bearing 215)
M_ANG = (-4.2, 0.0, 0.0, 0)
ex("angle-eye", "angle", "Eye level", 'st.cam({n}, "EYE-C{n}", "@eye level on the man, three-quarter front", 50, [-4.376, -1.663, 1.62], [-2.0, 0.0, 1.35])',
   "theo.head", mpos=M_ANG, size="MS-WS", angle="eye level", lens_mm=50, section="2. Angles / Eye level", notice="lens at his eye line: neutral, the horizon sits at head height")
ex("angle-low", "angle", "Low angle", 'st.cam({n}, "LOW-C{n}", "@low on the man, three-quarter front", 35, [-4.376, -1.663, 0.35], [-2.0, 0.0, 1.55])',
   "theo.head", mpos=M_ANG, size="WS", angle="low", lens_mm=35, section="2. Angles / Low", notice="lens at knee height looking up: he towers, the facades lean in, sky behind the head (power)")
ex("angle-high", "angle", "High angle", 'st.cam({n}, "HIGH-C{n}", "@high on the man, three-quarter front", 35, [-4.376, -1.663, 3.4], [-2.0, 0.0, 0.9])',
   "theo.head", mpos=M_ANG, size="WS", angle="high", lens_mm=35, section="2. Angles / High", notice="looking down: the ground becomes the background, he reads small and pinned (vulnerable)")
ex("angle-pov", "angle", "POV (Mira's eyes)", 'st.cam({n}, "POV-C{n}", "@point of view, the woman looking at the man", 35, [-4.0, 0.0, 1.53], [-2.0, 0.0, 1.62])',
   "theo.head", mpos=M_ANG, size="WS", angle="eye level (her eye height)", lens_mm=35, section="2. Angles / POV", notice="lens where her eyes are: no shoulder in frame, exactly what she sees")
ex("angle-ots", "angle", "OTS (over the shoulder)", 'cams.ots(st, {n}, "OTS-C{n}", "@over the woman\'s shoulder onto the man", near="mira", far="theo", t={t}, h=1.5, shift=0.7, dist=2.0, lens=50)',
   "theo.head", mpos=M_ANG, size="MS", angle="eye level", lens_mm=50, section="2. Angles / OTS", notice="her shoulder and head blur one side of frame, he holds about 2/3: space and connection")

# ---------------- c) MOVEMENTS (3 frames each: start / middle / end of the same shot)
ex("move-pushin", "move", "Push in", 'st.cam({n}, "PUSHIN-C{n}", "@toward the man", 35, [-6.0, -0.6, 1.5], [-2.0, 0.0, 1.35], [-3.824, -0.274, 1.5], [-2.0, 0.0, 1.35])',
   "theo.head", kind="move", size="WS -> MS", angle="eye level", lens_mm=35, move="push in 2.2 m", section="3. Movements / Push in", notice="he grows from full figure to waist-up; the background grows more slowly than he does")
ex("move-pullout", "move", "Pull out", 'st.cam({n}, "PULLOUT-C{n}", "@away from the man", 35, [-3.6, -0.24, 1.5], [-2.0, 0.0, 1.35], [-6.6, -0.69, 1.5], [-2.0, 0.0, 1.35])',
   "theo.head", kind="move", size="MS -> WS", angle="eye level", lens_mm=35, move="pull back 3.0 m", section="3. Movements / Pull out", notice="the street and the lamp row arrive around him: context revealed, he gets smaller (isolation)")
ex("move-track", "move", "Track / truck (sideways)", 'st.cam({n}, "TRACK-C{n}", "@sideways past the man", 35, [-4.8, -0.5, 1.4], [-2.0, -0.5, 1.3], [-4.8, 0.5, 1.4], [-2.0, 0.5, 1.3])',
   "theo.head", kind="move", size="WS", angle="eye level", lens_mm=35, move="track 1.0 m sideways", section="3. Movements / Track", notice="camera slides NORTH while aiming EAST: he crosses the frame and the lamp row behind slides at a different speed (parallax)")
ex("move-orbit", "move", "Orbit / arc", 'cams.orbit(st, {n}, "ORBIT-C{n}", "@round the man", center=[-2.0, 0.0], r=3.0, a0=150, a1=230, z=1.5, aim=[-2.0, 0.0, 1.3], lens=35)',
   "theo.head", kind="move", size="WS", angle="eye level", lens_mm=35, move="80 deg orbit at 3 m", section="3. Movements / Orbit", notice="he stays centred while the street wheels behind him: from his front-right to front-left")
ex("move-tiltup", "move", "Tilt up", 'cams.tilt(st, {n}, "TILT-C{n}", "@from the feet up to the face", [-4.2, -0.8, 1.2], [-2.0, 0.0, 1.66], -45, lens=50)',
   "theo.head^1", kind="move", size="MS", angle="low -> eye", lens_mm=50, move="45 deg tilt up", section="3. Movements / Tilt up", notice="locked tripod, the lens swings from his boots and the puddle up to his head: scale, dominance")
ex("move-craneup", "move", "Crane up", 'cams.crane(st, {n}, "CRANE-C{n}", "@rising over the man", [-5.0, -1.2, 0.8], [-2.0, 0.0, 1.2], 3.2, aim1=[-2.0, 0.0, 0.6], lens=35)',
   "theo.head", kind="move", size="WS", angle="low -> high", lens_mm=35, move="crane up 3.2 m", section="3. Movements / Crane", notice="the lens rises from knee height to above the lamp tops; the ground opens up under him (grandeur, establishing)")
ex("move-pan", "move", "Pan", 'st.cam({n}, "PAN-C{n}", "@pans from the man to the lamp row", 35, [-5.5, -3.6, 1.5], [-2.0, 0.0, 1.4], None, [8.0, -0.8, 1.8])',
   "theo.head^0 lamprow_3^1", kind="move", size="WS", angle="eye level", lens_mm=35, move="pan 34 deg (camera position locked)", section="3. Movements / Pan", notice="camera does not move, only turns: he slides out of frame left as the lamp row enters (reveal / follow)")

# ---------------- d) LENSES: same full figure (about 3/4 of the frame height), camera backs off as the lens lengthens (d = 0.066 x mm)
for mm in (18, 35, 50, 85, 200):
    d = round(0.066 * mm, 2)
    ex(f"lens-{mm}", "lens", f"{mm} mm", f'st.cam({{n}}, "LENS-C{{n}}", "@same full figure, lens test", {mm}, [{-2.0 - d:.2f}, 0.0, 0.95], [-2.0, 0.0, 0.92])',
       "theo.torso lamprow_0", size="WS (constant)", angle="eye level (hip)", lens_mm=mm, section="4. Lenses",
       notice={18: "camera 1.2 m away: the lamp row recedes fast and looks far and small, lots of street around him",
               35: "camera 2.3 m away: near-human perspective, the lamp row clearly behind him",
               50: "camera 3.3 m away: natural, background objects begin to grow",
               85: "camera 5.6 m away: lamps look big and close behind him, less street in frame",
               200: "camera 13.2 m away: lamp posts stack up right behind him, the background is flattened onto his back"}[mm])

# ---------------- e) SCENE RECIPES with two figures
M_DLG = (-3.7, 0.0, 0.0, 0)
ex("dlg-master", "recipe", "Dialogue: master WS", 'cams.two_shot(st, {n}, "MASTER-C{n}", "@master, both in the street", "mira", "theo", {t}, side="S", lens=24, min_lens=24)',
   "mira.head theo.head", mpos=M_DLG, size="WS", angle="eye level", lens_mm=24, section="5. Scene recipes / Normal dialogue", notice="both full figures side-on with the street: the geography first")
ex("dlg-ots-a", "recipe", "Dialogue: OTS A (over her onto him)", 'cams.ots(st, {n}, "OTSA-C{n}", "@over the woman onto the man", near="mira", far="theo", t={t}, h=1.5, shift=0.7, dist=2.0, lens=50)',
   "theo.head", mpos=M_DLG, size="MS", angle="eye level", lens_mm=50, section="5. Scene recipes / Normal dialogue", notice="her shoulder frame-left, his face takes about 2/3 of the frame")
ex("dlg-ots-b", "recipe", "Dialogue: OTS B (over him onto her)", 'cams.ots(st, {n}, "OTSB-C{n}", "@over the man onto the woman", near="theo", far="mira", t={t}, h=1.55, shift=0.7, dist=2.0, lens=50)',
   "mira.head", mpos=M_DLG, size="MS", angle="eye level", lens_mm=50, section="5. Scene recipes / Normal dialogue", notice="the reverse: same side of the line, so she looks screen-right where he looked screen-left")
ex("dlg-twoshot", "recipe", "Dialogue: two-shot", 'st.cam({n}, "TWO-C{n}", "@two-shot, three-quarter", 35, [-5.26, -3.44, 1.5], [-2.85, 0.0, 1.35])',
   "mira.head theo.head", mpos=M_DLG, size="MS-WS", angle="eye level", lens_mm=35, section="5. Scene recipes / Normal dialogue", notice="both faces at a three-quarter angle, she is nearer: the relationship in one frame")
M_CON = (-3.2, 0.0, 0.0, 0)
ex("tense-low-dominant", "recipe", "Confrontation: low on the dominant", 'st.cam({n}, "DOM-C{n}", "@low on the man, past the woman", 35, [-3.3, -1.4, 0.5], [-2.0, 0.0, 1.66])',
   "theo.head", mpos=M_CON, size="MS", angle="low", lens_mm=35, section="5. Scene recipes / Tense", notice="from below her hip line up at him: he looms over her")
ex("tense-high-vulnerable", "recipe", "Confrontation: high on the vulnerable", 'st.cam({n}, "VUL-C{n}", "@high on the woman, past the man", 35, [-1.9, -1.1, 2.5], [-3.2, 0.0, 1.45])',
   "mira.head", mpos=M_CON, size="MS", angle="high", lens_mm=35, section="5. Scene recipes / Tense", notice="from above his shoulder down at her: she is pressed into the ground")
ex("tense-tight-ots", "recipe", "Confrontation: tight OTS", 'cams.ots(st, {n}, "TOTS-C{n}", "@tight over the man onto the woman", near="theo", far="mira", t={t}, h=1.55, dist=1.5, shift=0.6, lens=50)',
   "mira.head", mpos=M_CON, size="MCU", angle="eye level", lens_mm=50, section="5. Scene recipes / Tense", notice="1.2 m apart, longer lens: his shoulder crowds the frame edge, her face is close and cut tighter")
ex("think-mcu", "recipe", "Thinking: MCU, 85 mm, eye level", 'st.cam({n}, "THINK-C{n}", "@the man alone, thinking", 85, [-3.85, -0.75, 1.62], [-2.0, 0.0, 1.5])',
   "theo.face", size="MCU", angle="eye level", lens_mm=85, section="5. Scene recipes / Thinking", notice="chest-up three-quarter on a long lens, nothing else in frame: inward and still")
M_DUEL = (-6.0, 0.0, 0.0, 0)
ex("duel-establish", "recipe", "Samurai standoff: WS establish", 'st.cam({n}, "EST-C{n}", "@both fighters and the ground", 18, [-4.0, -4.1, 3.2], [-4.0, 0.0, 0.8])',
   "mira.head theo.head", mpos=M_DUEL, size="WS", angle="high", lens_mm=18, section="5. Scene recipes / Fight / duel: Establish", notice="high and wide from the side: 4 m of empty ground between them, the whole street")
ex("duel-tele-200", "recipe", "Samurai standoff: 200 mm two-shot (flattened)", 'st.cam({n}, "TELE-C{n}", "@both fighters down the street, flattened", 200, [-15.5, -1.6, 1.5], [-4.0, 0.0, 1.35])',
   "mira.torso theo.torso", mpos=M_DUEL, size="MS", angle="eye level", lens_mm=200, section="5. Scene recipes / Fight / duel: Standoff (+ 4. Lenses 135-200)", notice="the same 4 m gap now reads as an arm's length: telephoto stacks them together")
ex("duel-face-cu", "recipe", "Samurai standoff: face CU", 'cams.close_85(st, {n}, "FACE-C{n}", "@the woman\'s face, three-quarter front", "mira", {t}, az=-20, dist=1.9)',
   "mira.face", mpos=M_DUEL, size="CU", angle="eye level", lens_mm=85, section="5. Scene recipes / Fight / duel: Standoff", notice="her head fills the frame, his distant figure behind her shoulder")
# hilt insert + feet insert written after the rig (they need her hand point)
M_STRIKE = (-3.0, 0.0, 0.0, 0)
ex("strike-profile", "recipe", "Strike: profile mid-shot", 'st.cam({n}, "STRIKE-C{n}", "@both in profile, the cut", 50, [-1.6, 4.0, 1.35], [-2.6, 0.0, 1.3])',
   "mira.head theo.head", mpos=M_STRIKE, size="MS-WS", angle="eye level", lens_mm=50, section="5. Scene recipes / Fight / duel: Strike", notice="camera square to the line between them: the blade arc reads left to right (hook-style hit in profile)", msword="raised")
M_AFTER = (0.2, 0.3, 0.0, 0)
ex("duel-aftermath", "recipe", "Aftermath: wide", 'st.cam({n}, "AFTER-C{n}", "@the street after the cut", 24, [-8.5, -3.6, 2.6], [-1.0, 0.0, 0.7])',
   "mira.head theo.head", mpos=M_AFTER, size="WS", angle="high", lens_mm=24, section="5. Scene recipes / Fight / duel: Aftermath", notice="a wide with negative space: he is down on one knee, she stands beyond him with her back turned", tpose="down")

# insert the three rig-dependent inserts in shot order (ECU after CU; hilt and feet after the face CU)
def _pos(stem): return [i for i, e in enumerate(EX) if e["stem"] == stem][0] + 1
EX.insert(_pos("size-cu"), dict(stem="size-ecu", group="size", name="ECU / insert (hand on the hilt)", call=None, see="theo.handR", mpos=PARK, kind="still", size="ECU / insert",
          angle="eye level (hip)", lens_mm=85, move="locked", section="1. Shot sizes / ECU-insert", notice="one detail fills the frame: his hand closed on the hilt at the hip", tpose=None, msword="hip"))
k = _pos("duel-face-cu")
EX.insert(k, dict(stem="duel-hilt-insert", group="recipe", name="Samurai standoff: hand-on-hilt insert", call=None, see="mira.handR", mpos=M_DUEL, kind="still", size="ECU / insert",
          angle="eye level (hip)", lens_mm=85, move="slow push in 0.15 m", section="5. Scene recipes / Fight / duel: Standoff + Wind-up", notice="her hand on the hilt, a slow push: the one micro-movement before the strike", tpose=None, msword="hip"))
EX.insert(k + 1, dict(stem="duel-feet-insert", group="recipe", name="Samurai standoff: feet insert", call=None, see="puddle", mpos=M_DUEL, kind="still", size="insert", angle="ground level",
          lens_mm=50, move="locked", section="5. Scene recipes / Fight / duel: Standoff", notice="lens on the ground: his boots planted at the puddle edge, nothing above the knee", tpose=None, msword="hip"))
for i, e in enumerate(EX): e["n"] = i + 1; e["a"] = round(i * DUR, 2); e["b"] = round((i + 1) * DUR, 2)
N = len(EX)

# ---------------- the cast (teleports between shots: one key at the start and one just before the end of every shot)
T = st.cast("theo"); M = st.cast("mira")
for e in EX:
    a, b = e["a"], e["b"] - 0.02
    tz = -0.55 if e["tpose"] == "down" else 0.0
    T.at(a, T_POS[0], T_POS[1], tz, 180).at(b, T_POS[0], T_POS[1], tz, 180)
    x, y, z, yaw = e["mpos"]; M.at(a, x, y, z, yaw).at(b, x, y, z, yaw)
T.hand(0, "R", ("rel", 0.30, 0.10, 1.02))                    # right hand across to the hilt at the left hip, all film
mh = {}
for e in EX:                                                 # Mira: hand on her hilt, raised for the strike
    spec = ("rel", 0.35, -0.05, 1.6) if e["msword"] == "raised" else ("rel", 0.28, 0.10, 0.95)
    if mh.get("last") != spec: M.hand(e["a"], "R", spec); mh["last"] = spec

# swords: thin boxes (props), a world key at the start and end of every shot (teleport with their owner)
def sword_keys(owner_pos, yaw, raised=False, down=False, z_drop=0.0):
    import math
    x, y = owner_pos[0], owner_pos[1]; f = (math.cos(math.radians(yaw)), math.sin(math.radians(yaw))); l = (-f[1], f[0])
    if down: return [x + 0.45, y - 0.5, 0.02, 0, 0, 160]
    if raised: return [round(x + f[0] * 0.67, 3), round(y + f[1] * 0.67 - 0.05, 3), 1.92, 0, -45, yaw]
    tilt = 12 if yaw == 180 else -12
    return [round(x - f[0] * 0.15 + l[0] * 0.12, 3), round(y - f[1] * 0.15 + l[1] * 0.12, 3), round(0.92 + z_drop, 3), 0, tilt, yaw]
tk, mk = [], []
for e in EX:
    a, b = e["a"], e["b"] - 0.02
    vt = sword_keys(T_POS, 180, down=e["tpose"] == "down"); tk += [[a, vt], [b, vt]]
    vm = sword_keys(e["mpos"], e["mpos"][3], raised=e["msword"] == "raised", z_drop=-0.05); mk += [[a, vm], [b, vm]]
st.prop("katana_t", [0.95, 0.035, 0.035], [0.12, 0.1, 0.09], tk)
st.prop("katana_m", [0.92, 0.035, 0.035], [0.75, 0.72, 0.68], mk)

# ---------------- cameras: the rig-dependent inserts get literal numbers now, then every call string is evaluated
def mid(e): return round((e["a"] + e["b"]) / 2, 2)
for e in EX:
    if e["stem"] == "size-ecu":
        h = T.handpos("R", mid(e)); e["call"] = f'cams.insert_push(st, {{n}}, "ECU-C{{n}}", "@insert, the hand on the hilt", {h}, frm=215, d0=1.1, d1=1.1, lens=85)'
    if e["stem"] == "duel-hilt-insert":
        h = M.handpos("R", mid(e)); e["call"] = f'cams.insert_push(st, {{n}}, "HILT-C{{n}}", "@insert, her hand on the hilt", {h}, frm=50, d0=1.25, d1=1.1, lens=85)'
    if e["stem"] == "duel-feet-insert":
        e["call"] = 'st.cam({n}, "FEET-C{n}", "@insert, boots at the puddle", 50, [-2.9, -0.6, 0.18], [-2.0, 0.0, 0.12])'
    e["stage_call"] = e["call"].format(n=e["n"], t=mid(e))
    eval(e["stage_call"], {"st": st, "cams": cams})
    st.see_(e["n"], e["see"])

# ---------------- brief.md (the shot table blockcheck and the animatic read) + gallery.json (metadata for index.json)
rows = ["# Camera-grammar gallery (kit3d) - one 2 s shot per entry of research/CAMERA-GRAMMAR.md; throwaway, not on the post bench", "",
        "| # | Time | Grp | Picture | Take / VO | Camera | Move |", "|---|------|-----|---------|-----------|--------|------|"]
for e in EX:
    rows.append(f'| {e["n"]} | {e["a"]:.1f}-{e["b"]:.1f} | {e["group"].upper()} | {e["name"]} | VO gallery: "{e["name"]}" | {e["group"]} example, {e["lens_mm"]} mm | {e["move"]} |')
open(os.path.join(st.P, "brief.md"), "w", encoding="utf-8").write("\n".join(rows) + "\n")
st.people({"theo": ("stands still facing WEST, right hand on the hilt at his left hip; kneels for the aftermath", "RIGHT-handed"),
           "mira": ("offstage, or stands facing EAST toward Theo; sword raised for the strike", "RIGHT-handed")})
cfg = st.write()
os.makedirs(st.HERE, exist_ok=True)
json.dump([{k: v for k, v in e.items() if k not in ("call", "mpos", "tpose", "msword")} for e in EX], open(os.path.join(st.HERE, "gallery.json"), "w"), indent=1)
print(f"wrote animatic.json ({len(cfg['actors'])} actors, {len(cfg['props'])} props, {len(cfg['shots'])} shots, {N} examples)")
