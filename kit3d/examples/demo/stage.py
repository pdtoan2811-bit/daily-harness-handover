#!/usr/bin/env python3
"""A whole film's blockout on kit3d: library scenes + house cast + camera presets. This is all an agent writes for a new film.
  python3 -I kit3d/build.py kit3d/examples/demo/stage.py --project projects/<slug> --shots 1,3"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
from kit3d import Stage, cams
st = Stage(sys.argv[1] if len(sys.argv) > 1 else ".", note="kit3d demo film")
street = st.scene("london_street"); cab = st.scene("cab_interior")
SIT = -0.42
M = st.cast("mira").at(0, -1.0, 0.0, 0, 0).at(11.98, -1.0, 0.0, 0, 0).at(12.0, 74.78, -0.4, SIT, 90).at(18, 74.78, -0.4, SIT, 90)
T = st.cast("theo").at(0, 0.6, 0.0, 0, 180).at(11.98, 0.6, 0.0, 0, 180).at(12.0, 75.25, -0.4, SIT, 90).at(18, 75.25, -0.4, SIT, 90)
M.hand(0, "R", ("rel", 0.28, -0.06, 1.15))
st.prop("magnifier", [0.09, 0.012, 0.09], [0.72, 0.56, 0.22], [[0, "hand"], [18, "hand"]], follow="mira", hand="R", glass=True)
cams.two_shot(st, 1, "A-C1", "@Mira at the lamp, Theo beside her", "mira", "theo", 1.5, side="S", h=1.4, lens=28)
cams.ots(st, 2, "A-C2", "@Theo frame LEFT, Mira at the lamp ahead", near="theo", far="mira", t=4.5, track=(0.0, 1.0))
cams.close_85(st, 3, "A-C3", "@Mira's face, three-quarter front", "mira", 7.5, az=-45, az2=-35)
cams.insert_push(st, 4, "A-C4", "@the post bill under the lamp", [-0.45, 4.58, 0.85], frm=-90, d0=0.8, d1=0.5)
cams.dolly_track(st, 5, "E-C1", "@Mira against the fogged window", [75.52, 0.05, 0.6], [75.52, 0.25, 0.6], [74.7, -0.3, 1.12])
cams.crane(st, 6, "A-C5", "@the Emporium sign from the street", [0.0, 0.5, 3.0], [0.0, 4.45, 3.5], 1.0)
for n, w in {"1": "mira.head theo.head", "2": "mira.head", "3": "mira.face", "4": "poster", "5": "mira.head", "6": "emporium_sign"}.items(): st.see_(n, w)
st.people({"mira": ("stands at the lamp, sits WEST in the cab", "RIGHT-handed"), "theo": ("stands at the kerb, sits EAST in the cab", "RIGHT-handed; carries nothing")})
st.interaction("I1", "Mira raises the magnifier to the post bill", "magnifier hangs at her side", "thumb and two fingers on the rim", "hand lifts 0.3 m toward the bill, slowly", "the bill and the post", "magnifier held 0.2 m from the bill")
st.refmap("@magnifier", "assets/props/props.png", "I1"); st.prop_sheet("assets/props/props.png", ["@magnifier"])
cfg = st.write(); print(f"wrote animatic.json ({len(cfg['actors'])} actors, {len(cfg['props'])} props, {len(cfg['shots'])} shots)")
